# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

# pylint: disable=redefined-builtin  # id/type intentionally shadow the builtins: public tool API, issue #41

"""``@mcp.tool()`` wrapper: delete (feat-36-delete, Phase 2).

The generic, cross-domain hard-delete tool for the whole-body
document types (``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/
``dec``/``sop``/``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``). It dispatches on the explicit ``type``
parameter to a private per-domain adapter (``_delete_<d>``), each of which
resolves the document by ``id`` through the domain's own ``load_by_id``
(guaranteeing a valid, parseable document of that domain with that exact
``id`` before anything is removed -- the parsed document is discarded, only
the path is needed), takes the domain's own per-id lock around the whole
resolve-then-delete sequence (the very lock the generic ``update`` and
``set_status`` tools take for the same id, so a concurrent same-id mutation
cannot interleave with the delete), and hard-deletes the document from
disk: the single ``*.md`` file (``*.svg`` for ``svg``) for every single-file domain (i.e. every
whole-body domain except ``feat``)
(``Path.unlink``), or the entire ``<base>/<id>/`` folder for ``feat``
(``shutil.rmtree`` -- deleting ``README.md``, any ``history.md``, and any
session transcripts in that folder; ``feat`` is folder-per-document, DEC
8cf940c5). On success the adapter returns the deleted path as a ``str``
(the file path for the single-file domains, the folder path for ``feat``).

Safety (REQ-003): the public :func:`delete` validates ``id`` via
:func:`_path_safety.validate_id` (no ``/``, no ``\\``, no ``..``, plus the
domain's own format -- canonical lowercase-hex UUID for every domain
other than ``feat``, ``feat-NNN-slug`` for ``feat``) **before** any filesystem access,
so a path-injection attempt or a wrong-format id is a ``ValueError`` raised
before dispatch. Each adapter additionally confines the resolved path to
the domain's own base directory with :func:`_path_safety.assert_within`
inside the lock -- defense-in-depth against any future gap in the id
validation (it needs the resolved path, available only there).

Error contract (REQ-005): a missing document raises the domain's own
``XNotFoundError`` (propagated unchanged from ``load_by_id`` -- the
adapter does not catch it); an I/O failure during the actual
``unlink``/``rmtree`` (``OSError``/``PermissionError``/race) is caught and
re-raised as :class:`DeleteError` carrying the resolved path and the
underlying ``OSError`` as ``__cause__``.

Empty directories left behind (feat-245 Phase 180, I2 -- documented, not
pruned): deleting the last document of a shard (or of a language) leaves
the empty ``docs/<type>/<lang>/<shard>/`` (or ``<lang>/``) directory in
place. That is expected and harmless: git does not track empty
directories, every read path treats an empty directory as no files, and
pruning would race a concurrent ``create_<d>`` of a DIFFERENT id in the
same shard (the locks are per id, not per shard).

The parameter is intentionally named ``type`` (it matches the frontmatter
field vocabulary the client already knows); no enabled ruff rule objects
to the builtin shadow.
"""

from __future__ import annotations

from typing import Literal, TypeAlias

import shutil
from collections.abc import Callable

from ...dec.tools._cache import invalidate_dec_cache
from ...dec.tools._io import load_by_id as load_dec_by_id
from ...dec.tools._lock import dec_lock, dec_lock_key
from ...dec.tools._paths import dec_base_dir
from ...feat.tools._cache import invalidate_feat_cache, invalidate_feat_dirty_cache
from ...feat.tools._io import load_by_id as load_feat_by_id
from ...feat.tools._lock import feat_lock
from ...feat.tools._paths import feat_base_dir
from ...gol.tools._cache import invalidate_gol_cache
from ...gol.tools._io import load_by_id as load_gol_by_id
from ...gol.tools._lock import gol_lock, gol_lock_key
from ...gol.tools._paths import gol_base_dir
from ...prb.tools._cache import invalidate_prb_cache
from ...prb.tools._io import load_by_id as load_prb_by_id
from ...prb.tools._lock import prb_lock, prb_lock_key
from ...prb.tools._paths import prb_base_dir
from ...qa.tools._cache import invalidate_qa_cache
from ...qa.tools._io import load_by_id as load_qa_by_id
from ...qa.tools._lock import qa_lock, qa_lock_key
from ...qa.tools._paths import qa_base_dir
from ...req.tools._cache import invalidate_req_cache
from ...req.tools._io import load_by_id as load_req_by_id
from ...req.tools._lock import req_lock, req_lock_key
from ...req.tools._paths import req_base_dir
from ...rsk.tools._cache import invalidate_rsk_cache
from ...rsk.tools._io import load_by_id as load_rsk_by_id
from ...rsk.tools._lock import rsk_lock, rsk_lock_key
from ...rsk.tools._paths import rsk_base_dir
from ...server import mcp
from ...sop.tools._cache import invalidate_sop_cache
from ...sop.tools._io import load_by_id as load_sop_by_id
from ...sop.tools._lock import sop_lock, sop_lock_key
from ...sop.tools._paths import sop_base_dir
from ...sysrs.tools._cache import invalidate_sysrs_cache
from ...sysrs.tools._io import load_by_id as load_sysrs_by_id
from ...sysrs.tools._lock import sysrs_lock, sysrs_lock_key
from ...sysrs.tools._paths import sysrs_base_dir
from ...tsk.tools._cache import invalidate_tsk_cache
from ...tsk.tools._io import load_by_id as load_tsk_by_id
from ...tsk.tools._lock import tsk_lock, tsk_lock_key
from ...tsk.tools._paths import tsk_base_dir
from ...txt.tools._cache import invalidate_txt_cache
from ...txt.tools._io import load_by_id as load_txt_by_id
from ...txt.tools._lock import txt_lock, txt_lock_key
from ...txt.tools._paths import txt_base_dir
from ...set.tools._cache import invalidate_set_cache
from ...set.tools._io import load_by_id as load_set_by_id
from ...set.tools._lock import set_lock, set_lock_key
from ...set.tools._paths import set_base_dir
from ...svg.tools._cache import invalidate_svg_cache
from ...svg.tools._io import load_by_id as load_svg_by_id
from ...svg.tools._lock import svg_lock, svg_lock_key
from ...svg.tools._paths import svg_base_dir
from ...uc.tools._cache import invalidate_uc_cache
from ...uc.tools._io import load_by_id as load_uc_by_id
from ...uc.tools._lock import uc_lock, uc_lock_key
from ...uc.tools._paths import uc_base_dir
from ...vcr.tools._cache import invalidate_vcr_cache
from ...vcr.tools._io import load_by_id as load_vcr_by_id
from ...vcr.tools._lock import vcr_lock, vcr_lock_key
from ...vcr.tools._paths import vcr_base_dir
from ._domains import integrated_domains, reject_pending_domain
from ._embedding_cache import invalidate_embedding_cache
from ._language_guard import LANGUAGE_AWARE_DOMAINS, guard_language
from ._path_safety import DEFAULT_LANGUAGE, assert_within, validate_id

__all__ = ["delete"]


class DeleteError(OSError):
    """A delete failed at the filesystem layer (I/O error, permission, or race).

    Carries the resolved path and the underlying ``OSError`` as
    ``__cause__`` so the MCP host can surface a meaningful message to the
    caller (REQ-005).
    """


def _delete_req(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the requirement ``id_`` from disk (REQ-001/004/005/006).

    Resolves the document via the domain's own ``load_req_by_id`` (the
    parsed document is discarded -- only the path is needed; this also
    guarantees a valid, parseable document before removal), takes
    ``req_lock`` around the whole resolve-then-delete sequence, confines
    the resolved path to the requirement base directory, and removes the
    single ``*.md`` file. The domain's own ``ReqNotFoundError`` propagates
    unchanged; an ``unlink`` I/O failure re-raises as
    :class:`DeleteError`. On a successful ``unlink``, the cache entry for
    ``path`` is invalidated immediately (feat-107-doc-cache Phase 3,
    REQ-004) -- not invalidated at all if ``unlink`` itself raises, since
    the file is still on disk in that case -- and the document's own
    embedding-cache entry for ``(req, path)`` is invalidated in the same
    spot (feat-134 Phase 3, Task 3.6, REQ-008), so a deleted document's
    stale vector is never served.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``req_base_dir(language)``, the lock is the
    variant's own (``req_lock(req_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = req_base_dir(language)
    with req_lock(req_lock_key(id_, language)):  # REQ-004
        path, _existing = load_req_by_id(base_dir, id_)  # resolves + ReqNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_req_cache(path)  # feat-107-doc-cache Phase 3, REQ-004
        invalidate_embedding_cache("req", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_uc(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the use case ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``uc_base_dir(language)``, the lock is the
    variant's own (``uc_lock(uc_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = uc_base_dir(language)
    with uc_lock(uc_lock_key(id_, language)):  # REQ-004
        path, _existing = load_uc_by_id(base_dir, id_)  # resolves + UcNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_uc_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("uc", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_tsk(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the task list ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``tsk_base_dir(language)``, the lock is the
    variant's own (``tsk_lock(tsk_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = tsk_base_dir(language)
    with tsk_lock(tsk_lock_key(id_, language)):  # REQ-004
        path, _existing = load_tsk_by_id(base_dir, id_)  # resolves + TskNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_tsk_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("tsk", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_qa(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the QA document ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``qa_base_dir(language)``, the lock is the
    variant's own (``qa_lock(qa_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = qa_base_dir(language)
    with qa_lock(qa_lock_key(id_, language)):  # REQ-004
        path, _existing = load_qa_by_id(base_dir, id_)  # resolves + QaNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_qa_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("qa", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_prb(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the problem statement ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``prb_base_dir(language)``, the lock is the
    variant's own (``prb_lock(prb_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = prb_base_dir(language)
    with prb_lock(prb_lock_key(id_, language)):  # REQ-004
        path, _existing = load_prb_by_id(base_dir, id_)  # resolves + PrbNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_prb_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("prb", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_gol(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the goal ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``gol_base_dir(language)``, the lock is the
    variant's own (``gol_lock(gol_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = gol_base_dir(language)
    with gol_lock(gol_lock_key(id_, language)):  # REQ-004
        path, _existing = load_gol_by_id(base_dir, id_)  # resolves + GolNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_gol_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("gol", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_rsk(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the risk ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``rsk_base_dir(language)``, the lock is the
    variant's own (``rsk_lock(rsk_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = rsk_base_dir(language)
    with rsk_lock(rsk_lock_key(id_, language)):  # REQ-004
        path, _existing = load_rsk_by_id(base_dir, id_)  # resolves + RskNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_rsk_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("rsk", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_dec(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the decision ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 120, DEC 38efdb66 items 2/9).**
    ``language`` (the caller's already-guarded value; default ``"en"``,
    byte-identical to the pre-i18n adapter) selects the variant file: the
    id is scanned for in ``dec_base_dir(language)``, the lock is the
    variant's own (``dec_lock(dec_lock_key(id_, language))``), and only that one variant
    file is unlinked -- only that file's own path-keyed cache entries (the
    document cache and the embedding cache) are invalidated, so the EN
    document (file, cache entry) is untouched.
    """
    base_dir = dec_base_dir(language)
    with dec_lock(dec_lock_key(id_, language)):  # REQ-004
        path, _existing = load_dec_by_id(base_dir, id_)  # resolves + DecNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_dec_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("dec", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_sop(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the SOP ``id_`` from disk (REQ-001/004/005/006) -- see :func:`_delete_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sop_base_dir(language)``, the lock is the
    variant's own (``sop_lock(sop_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = sop_base_dir(language)
    with sop_lock(sop_lock_key(id_, language)):  # REQ-004
        path, _existing = load_sop_by_id(base_dir, id_)  # resolves + SopNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_sop_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("sop", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_feat(id_: str) -> str:
    """Hard-delete the feature ``id_`` from disk (REQ-001/004/005/006).

    ``feat`` is folder-per-document (DEC 8cf940c5), so the deletion target
    is the entire containing ``<base>/<id_>/`` folder (removed via
    ``shutil.rmtree`` -- deleting ``README.md``, any ``history.md``, and
    any session transcripts in that folder), not the ``README.md`` file,
    and the folder path is what is returned -- see :func:`_delete_req` for
    the shared resolve/lock/safety semantics. On a successful ``rmtree``,
    the cache entry for ``path`` (the ``README.md`` file, the ``feat``
    cache's own key -- not the folder ``rmtree`` actually removed) is
    invalidated immediately (feat-107-doc-cache Phase 4, Task 4.1a,
    REQ-004) -- not invalidated at all if ``rmtree`` itself raises, since
    the folder is still on disk in that case -- and the feature's own
    embedding-cache entry for ``(feat, path)`` (the same ``README.md``
    key, not the removed folder) is invalidated in the same spot
    (feat-134 Phase 3, Task 3.6, REQ-008), so a deleted feature's stale
    vector is never served.
    """
    base_dir = feat_base_dir()
    with feat_lock(id_):  # REQ-004
        path, _existing = load_feat_by_id(base_dir, id_)  # resolves + FeatNotFoundError (<base>/<id>/README.md)
        folder = path.parent
        assert_within(base_dir, folder)  # REQ-003 defense-in-depth
        try:
            shutil.rmtree(folder)  # REQ-006: whole folder
        except OSError as ex:
            raise DeleteError(f"failed to delete {folder}: {ex}") from ex  # REQ-005
        invalidate_feat_cache(path)  # feat-107-doc-cache Phase 4, Task 4.1a, REQ-004
        invalidate_feat_dirty_cache(path)  # feat-187-list-feat-timeout, Task 110.130
        invalidate_embedding_cache("feat", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(folder)  # REQ-001


def _delete_vcr(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the verification case record ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``vcr_base_dir(language)``, the lock is the
    variant's own (``vcr_lock(vcr_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = vcr_base_dir(language)
    with vcr_lock(vcr_lock_key(id_, language)):  # REQ-004
        path, _existing = load_vcr_by_id(base_dir, id_)  # resolves + VcrNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_vcr_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("vcr", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_sysrs(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the System Requirements Specification ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sysrs_base_dir(language)``, the lock is the
    variant's own (``sysrs_lock(sysrs_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = sysrs_base_dir(language)
    with sysrs_lock(sysrs_lock_key(id_, language)):  # REQ-004
        path, _existing = load_sysrs_by_id(base_dir, id_)  # resolves + SysrsNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_sysrs_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("sysrs", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_txt(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the free-form text document ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``txt_base_dir(language)``, the lock is the
    variant's own (``txt_lock(txt_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = txt_base_dir(language)
    with txt_lock(txt_lock_key(id_, language)):  # REQ-004
        path, _existing = load_txt_by_id(base_dir, id_)  # resolves + TxtNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_txt_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("txt", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_set(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the set document ``id_`` from disk (REQ-001/004/005/006).

    Same resolve/lock/safety semantics as :func:`_delete_req`.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``set_base_dir(language)``, the lock is the
    variant's own (``set_lock(set_lock_key(id_, language))``), and only that one variant file is
    unlinked (only that file's own path-keyed cache entries are invalidated) -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    """
    base_dir = set_base_dir(language)
    with set_lock(set_lock_key(id_, language)):  # REQ-004
        path, _existing = load_set_by_id(base_dir, id_)  # resolves + SetNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_set_cache(path)  # feat-107-doc-cache Phase 4, REQ-004
        invalidate_embedding_cache("set", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


def _delete_svg(id_: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Hard-delete the SVG document ``id_`` from disk (REQ-001/004/005/006; feat-275-svg Task 160.100).

    Same resolve/lock/safety semantics as :func:`_delete_req`: the id is resolved by the
    content-based ``svg`` lookup (``svg.tools._io.load_by_id``, which parses the file and so
    guarantees a valid ``svg`` document with that ``id``), the per-id ``svg`` lock is held around
    the whole resolve-then-delete sequence, the resolved path is confined to the language's
    ``svg`` base directory, and the single ``*.svg`` file is removed. On success the document cache
    entry and the ``(svg, path)`` embedding-cache entry are invalidated, like every other adapter.

    **Language variants (feat-197-i18n, feat-275-svg REQ-019).** ``language`` (the caller's
    already-guarded value; default ``"en"``) selects the variant file: the id is scanned for in
    ``svg_base_dir(language)``, the lock is the variant's own (``svg_lock(svg_lock_key(id_,
    language))``), and only that one variant file is unlinked -- the EN document is never touched by
    a non-default ``language`` call.
    """
    base_dir = svg_base_dir(language)
    with svg_lock(svg_lock_key(id_, language)):  # REQ-004
        path, _existing = load_svg_by_id(base_dir, id_)  # resolves + SvgNotFoundError
        assert_within(base_dir, path)  # REQ-003 defense-in-depth
        try:
            path.unlink()  # REQ-006
        except OSError as ex:
            raise DeleteError(f"failed to delete {path}: {ex}") from ex  # REQ-005
        invalidate_svg_cache(path)  # feat-107-doc-cache, REQ-004
        invalidate_embedding_cache("svg", path)  # feat-134 Phase 3, Task 3.6, REQ-008
    return str(path)  # REQ-001


#: The domains the ``delete`` tool supports: the registry minus the domains pending for its
#: integration group (feat-275-svg Task 130.110, ``general.tools._domains._INTEGRATION_PENDING``),
#: so a domain registered before its adapter exists is absent from the adapter asserts, the
#: ``type`` ``Literal`` and the behavior. Task 180.120 restores the shared registry derivation.
_DELETE_DOMAINS: tuple[str, ...] = integrated_domains("delete")

#: The language-aware subset of :data:`_DELETE_DOMAINS` (the ``_LANGUAGE_ADAPTERS`` keys).
_DELETE_LANGUAGE_DOMAINS: tuple[str, ...] = integrated_domains("delete", LANGUAGE_AWARE_DOMAINS)

#: The ``type`` parameter annotation: the ``Literal`` over :data:`_DELETE_DOMAINS` (feat-275-svg
#: Task 130.110; the shared ``WholeBodyType`` would put every registered domain into the schema).
_DeleteType: TypeAlias = Literal[_DELETE_DOMAINS]


#: Dispatch table mapping the ``type`` value to its private adapter.
_ADAPTERS: dict[str, Callable[[str], str]] = {
    "req": _delete_req,
    "uc": _delete_uc,
    "tsk": _delete_tsk,
    "qa": _delete_qa,
    "prb": _delete_prb,
    "gol": _delete_gol,
    "rsk": _delete_rsk,
    "dec": _delete_dec,
    "sop": _delete_sop,
    "feat": _delete_feat,
    "vcr": _delete_vcr,
    "sysrs": _delete_sysrs,
    "txt": _delete_txt,
    "set": _delete_set,
    "svg": _delete_svg,
}

assert set(_ADAPTERS) == set(_DELETE_DOMAINS), (
    "_ADAPTERS keys drifted from the shared general.tools._domains.WHOLE_BODY_DOMAINS source -- add or "
    "remove the domain in both places (feat-125-domain-lists, REQ-006)"
)

#: The adapters that honor a non-default ``language`` (feat-197-i18n Phases 120/125: every whole-body
#: domain except ``feat``). Called with the language as the last positional
#: argument, only for a non-default language -- the default language always goes through
#: :data:`_ADAPTERS` unchanged.
_LANGUAGE_ADAPTERS: dict[str, Callable[[str, str], str]] = {
    "req": _delete_req,
    "uc": _delete_uc,
    "tsk": _delete_tsk,
    "qa": _delete_qa,
    "prb": _delete_prb,
    "gol": _delete_gol,
    "rsk": _delete_rsk,
    "dec": _delete_dec,
    "sop": _delete_sop,
    "vcr": _delete_vcr,
    "sysrs": _delete_sysrs,
    "txt": _delete_txt,
    "set": _delete_set,
    "svg": _delete_svg,
}

assert set(_LANGUAGE_ADAPTERS) == set(_DELETE_LANGUAGE_DOMAINS), (
    "_LANGUAGE_ADAPTERS keys drifted from general.tools._language_guard.LANGUAGE_AWARE_DOMAINS -- the guard "
    "and the dispatch must agree on which domains honor a non-default language (feat-197-i18n Phase 120)"
)


@mcp.tool(
    name="delete",
    title="Delete document",
    description=(
        "Permanently delete an existing document from disk across the whole-body "
        f"domains (`type` is one of {', '.join(_DELETE_DOMAINS)}). Resolves "
        "the document by `id`, takes the domain lock, "
        "and removes it: the single `*.md` file (`*.svg` for `svg`) for every single-file domain (every "
        "whole-body domain except `feat`), or the entire "
        "`<base>/<id>/` folder for `feat`. Returns the deleted path as a string. "
        "An invalid `id` (path-injection attempt or wrong format) is a `ValueError` "
        "raised before any file access; a missing document is the domain's own "
        "`XNotFoundError`; an I/O failure is a `DeleteError`. This is the sole "
        "delete entry point -- the former per-domain `delete_<d>` tools are removed. "
        "The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to "
        "delete: omitted/'en' = the default-language document in the `en/` sharded directory, exactly "
        "the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = "
        "that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan "
        "of that directory), deleting that variant file ONLY -- the EN file stays untouched. "
        "Every whole-body type except `feat` supports a non-default language; for `feat` (always "
        "English) a non-default `language` raises a `ValueError`, as does a malformed `language` or "
        "one with no packaged heading-mapping table -- all raised before any file access."
    ),
)
def delete(
    id: str,
    type: _DeleteType,
    language: str = DEFAULT_LANGUAGE,
) -> str:
    """Permanently delete an existing document from disk, across the whole-body domains.

    Cross-domain generic for every whole-body document type
    (``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/
    ``sop``/``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``); dispatches on ``type`` to the domain's own
    private adapter (same id resolution via the domain's ``load_by_id``,
    same per-id domain lock around the whole resolve-then-delete sequence,
    same domain not-found error). Every single-file domain (every whole-body domain
    except ``feat``) removes its single
    ``*.md`` file (``*.svg`` for ``svg``); ``feat`` removes its entire ``<base>/<id>/`` folder
    (``README.md``, any ``history.md``, any session transcripts --
    folder-per-document, DEC 8cf940c5). An emptied shard or language
    directory is left in place (expected and harmless -- see the module
    docstring; pruning would race a concurrent create in the same shard).

    The ``id`` is validated before any filesystem access: a path-injection
    attempt (``/``, ``\\``, or ``..``) or a wrong-format id (not a canonical
    lowercase-hex UUID for every domain other than ``feat``, or not a
    ``feat-NNN-slug`` for ``feat``) is a ``ValueError`` raised before
    dispatch. The resolved path is additionally confined to the domain's
    own base directory (defense-in-depth) inside the lock.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier (the ``feat-NNN-slug``
        folder name for ``feat``).
    type:
        The document type / domain: one of ``req``, ``uc``, ``tsk``,
        ``qa``, ``prb``, ``gol``, ``rsk``, ``dec``, ``sop``, ``feat``,
        ``vcr``, ``sysrs``, ``txt``, ``set``, ``svg``.
    language:
        The language variant to delete (feat-197-i18n Phase 120, DEC
        38efdb66 items 1/2/6): ``"en"`` (the default, same as omitting
        it) deletes the document of the default language (``en``), in the
        ``docs/<type>/en/<shard>/`` directory; any other ISO 639-1-shaped lowercase two-letter code
        (e.g. ``"de"``) deletes that language's variant, located by
        id-scan of ``docs/<type>/{language}/`` (the variant's basename is
        never re-derived); only that one variant file is removed (and
        only its own cache entries invalidated): the EN document stays
        untouched. Shape-guarded before any filesystem access (like
        ``id``). Every whole-body ``type`` except ``feat`` supports a non-default language
        (``feat`` is always English: a non-default language for it raises a
        ``ValueError``).

    Returns
    -------
    str
        The deleted path: the ``*.md`` (``*.svg`` for ``svg``) file path for every single-file domain
        (every whole-body domain except ``feat``), the folder path for ``feat``.

    Raises
    ------
    ValueError
        ``id`` is a path-injection attempt or not in the dispatched
        domain's own format (raised before any filesystem access; nothing
        is deleted). Also raised, before any filesystem access, for a
        malformed ``language`` (not an ISO 639-1-shaped lowercase
        two-letter code), a non-default ``language`` with ``type`` ``feat`` (always English), or a non-
        default ``language`` without a packaged heading-mapping table.
    ReqNotFoundError / UcNotFoundError / TskNotFoundError /
    QaNotFoundError / PrbNotFoundError / GolNotFoundError /
    RskNotFoundError / DecNotFoundError / SopNotFoundError /
    FeatNotFoundError / VcrNotFoundError / SysrsNotFoundError /
    TxtNotFoundError / SetNotFoundError / SvgNotFoundError
        No document of the dispatched ``type`` has this id -- the
        domain's own not-found error, propagated unchanged from the
        domain's own ``load_by_id``.
    DeleteError
        The filesystem ``unlink``/``rmtree`` itself failed (I/O error,
        permission, or race); wraps the underlying ``OSError`` as
        ``__cause__`` and names the resolved path.
    """
    # feat-275-svg Task 130.110: a domain pending for this tool is rejected like an unknown type.
    reject_pending_domain("delete", type)
    # REQ-003: validate before any filesystem access (injection prevention).
    validate_id(type, id)
    # feat-197-i18n Phase 120: shape + support + table guard, still before any filesystem access.
    guard_language(type, language)

    if language == DEFAULT_LANGUAGE:
        result = _ADAPTERS[type](id)
    else:
        result = _LANGUAGE_ADAPTERS[type](id, language)
    return result
