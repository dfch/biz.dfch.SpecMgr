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

"""``@mcp.tool()`` wrapper: set_classification (feat-56-classification, Phase 2).

The generic, cross-domain classification-change tool for the
whole-body document types
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``).

It dispatches on the explicit ``type`` parameter to a private per-domain
adapter (``_set_classification_<d>``), each shaped exactly like
``set_status.py``'s corresponding ``_set_status_<d>`` adapter (same domain
lock, same ``load_by_id``, same ``_path_safety.assert_within`` guard, same
raw-body re-read via the established ``frontmatter.loads(...).content``
mechanism and verbatim re-persistence) but replacing ``classification``
instead of ``status`` in the reconstructed frontmatter. ``sop`` is built
dispatch-only from day one (DEC 36905d5b-8057-4294-8665-c7eed5534db0), so
its ``_set_classification_sop`` adapter was written directly in this shape
rather than ported from any retired per-domain tool -- true of every
adapter in this module, since ``set_classification`` itself is new
(there was never a per-domain ``set_classification_<d>`` tool to port).

The ``feat`` adapter (``_set_classification_feat``) diverges from every
other whole-body domain's identical shape in the same way
``_update_feat``/``_set_status_feat`` do: it resolves ``id`` via
``feat.tools._paths``'s bespoke folder-per-document shortcut, not a
file-per-document directory scan (see ``.specmgr/feat/feat-31-feature/README.md``
Design Notes). It bumps ``updated`` to the same shared date+time timestamp
(via ``general.tools._timestamps.now_timestamp()``) as every other domain.

The ``svg`` adapter (``_set_classification_svg``, feat-275-svg Task 140.110)
rewrites the specmgr ``metadata`` block of the SVG file only, exactly like
``set_status``'s ``_set_status_svg``, so the body stays byte-identical; a
``classification`` that cannot be written into an SVG file as XML (the CDATA
end marker ``]]>``, or a character XML 1.0 does not allow) is a caller-usage
``ValueError`` raised by :func:`set_classification` before any file access
(feat-275 REQ-015, ACC-011), as is one that would make the specmgr block larger
than its limit of 64 KiB (feat-275 Task 250.110: measured with a provisional
frontmatter before any file access, and again with the exact new frontmatter
before the stored file is read for the rewrite).

The parameter is intentionally named ``type`` (it matches the frontmatter
field vocabulary the client already knows); no enabled ruff rule objects
to the builtin shadow. The union return type is annotation-only -- the MCP
input schema is built from the parameters, and the SDK serializes
whichever concrete document is returned.

Blank/whitespace-only ``classification`` values clear the field back to
``None``/absent automatically: the domain's ``XFrontmatter`` inherits the
shared ``MarkdownFrontmatter``'s own blank-to-``None`` validator
(feat-56-classification Phase 1), so the raw string is passed through to
the ``XFrontmatter(**fm_data)`` reconstruction unmodified -- no
special-casing for blank input lives in this module.

No ``create_<d>`` tool accepts a ``classification`` argument (explicitly
rejected in favor of this single generic tool, per the feature's Scope
section) -- ``set_classification`` is the sole classification-change entry
point for every domain.

An existing-but-broken document (feat-170-update-edit-parse-failure,
GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of
the DEC 519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
workaround chain): on a target ``id`` whose only matching on-disk file
fails to parse, every adapter now returns the non-raising
:class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
(``error``/``path``/``id``) instead of raising the domain's own
``XNotFoundError`` -- the adapter catches the ``load_by_id`` failure
(inside the domain lock, before any write), probes the domain's existing
parse-failure lookup (:func:`general.tools._doc_paths.find_parse_failure`,
called with the domain's own cache-backed ``read_<d>`` as ``read_fn``;
:func:`feat.tools._paths.find_feat_parse_failure` for ``feat``), and
returns the result when the probe finds a name-matching broken file (the
probed path passes the same ``_path_safety.assert_within`` guard the
primary load path applies, mirroring every ``get_<d>``'s own branch). The
``error`` text is byte-identical to the domain's ``list_<d>`` failed row's
``error`` for the same file (identical field path and cause, including the
trailing pydantic documentation line -- feat-162-doc-cache-exception-footer,
GitHub issue #162, fixed ``DocCache``'s exception reconstruction to preserve
that footer on a warm re-raise). A truly-absent ``id`` (no file on
disk matches at all) still raises the domain's own not-found error
unchanged.

Safety (mirroring ``set_status``'s/``update``'s/``delete``'s own REQ-009/
REQ-003): the public :func:`set_classification` validates ``id`` via
``_path_safety.validate_id`` before dispatch (a ``ValueError`` before any
filesystem access), and every adapter confines the resolved path to the
domain's own base directory with ``_path_safety.assert_within`` after
``load_by_id``, inside the domain lock.

Since feat-27-validation added ``wrap_tool_errors``/``FRONTMATTER_CHANNEL``
(``models/md/_errors.py``) and already applies it to every ``set_status.py``
adapter around its ``XFrontmatter(**fm_data)`` reconstruction call, every
adapter here wraps its own reconstruction the same way (``domain="<d>"``,
``tool="set_classification"``, ``channel=FRONTMATTER_CHANNEL``) -- per the
feature's own Design Notes, skipping this would regress this tool's errors
to a pre-feat-27 bare/unhelpful shape while every sibling tool has the
enriched (field path + line reference + fix hint) shape.
"""

from __future__ import annotations

from collections.abc import Callable

import frontmatter

from ...dec.models.v1 import DecFrontmatter
from ...dec.tools._io import load_by_id as load_dec_by_id
from ...dec.tools._io import read_dec
from ...dec.tools._lock import dec_lock, dec_lock_key
from ...dec.tools._paths import DecNotFoundError, dec_base_dir
from ...dec.tools._write import write_dec_file
from ...feat.models.v1 import FeatFrontmatter
from ...feat.tools._cache import read_feat, read_feat_dirty
from ...feat.tools._io import load_by_id as load_feat_by_id
from ...feat.tools._lock import feat_lock
from ...feat.tools._paths import FeatNotFoundError, feat_base_dir, find_feat_parse_failure
from ...feat.tools._write import write_feat_file
from ...gol.models.v1 import GolFrontmatter
from ...gol.tools._io import load_by_id as load_gol_by_id
from ...gol.tools._io import read_gol
from ...gol.tools._lock import gol_lock, gol_lock_key
from ...gol.tools._paths import GolNotFoundError, gol_base_dir
from ...gol.tools._write import write_gol_file
from ...models.md._errors import FRONTMATTER_CHANNEL, wrap_tool_errors
from ...prb.models.v1 import PrbFrontmatter
from ...prb.tools._io import load_by_id as load_prb_by_id
from ...prb.tools._io import read_prb
from ...prb.tools._lock import prb_lock, prb_lock_key
from ...prb.tools._paths import PrbNotFoundError, prb_base_dir
from ...prb.tools._write import write_prb_file
from ...qa.models.v2 import QaFrontmatter
from ...qa.tools._io import load_by_id as load_qa_by_id
from ...qa.tools._io import read_qa
from ...qa.tools._lock import qa_lock, qa_lock_key
from ...qa.tools._paths import QaNotFoundError, qa_base_dir
from ...qa.tools._write import write_qa_file
from ...req.models.v1 import ReqFrontmatter
from ...req.tools._io import load_by_id as load_req_by_id
from ...req.tools._io import read_req
from ...req.tools._lock import req_lock, req_lock_key
from ...req.tools._paths import ReqNotFoundError, req_base_dir
from ...req.tools._write import write_req_file
from ...rsk.models.v1 import RskFrontmatter
from ...rsk.tools._io import load_by_id as load_rsk_by_id
from ...rsk.tools._io import read_rsk
from ...rsk.tools._lock import rsk_lock, rsk_lock_key
from ...rsk.tools._paths import RskNotFoundError, rsk_base_dir
from ...rsk.tools._write import write_rsk_file
from ...server import mcp
from ...sop.models.v1 import SopFrontmatter
from ...sop.tools._io import load_by_id as load_sop_by_id
from ...sop.tools._io import read_sop
from ...sop.tools._lock import sop_lock, sop_lock_key
from ...sop.tools._paths import SopNotFoundError, sop_base_dir
from ...sop.tools._write import write_sop_file
from ...sysrs.models.v1 import SysrsFrontmatter
from ...sysrs.tools._io import load_by_id as load_sysrs_by_id
from ...sysrs.tools._io import read_sysrs
from ...sysrs.tools._lock import sysrs_lock, sysrs_lock_key
from ...sysrs.tools._paths import SysrsNotFoundError, sysrs_base_dir
from ...sysrs.tools._write import write_sysrs_file
from ...tsk.models.v1 import TskFrontmatter
from ...tsk.tools._io import load_by_id as load_tsk_by_id
from ...tsk.tools._io import read_tsk
from ...tsk.tools._lock import tsk_lock, tsk_lock_key
from ...tsk.tools._paths import TskNotFoundError, tsk_base_dir
from ...tsk.tools._write import write_tsk_file
from ...txt.models.v1 import TxtFrontmatter
from ...txt.tools._io import load_by_id as load_txt_by_id
from ...txt.tools._io import read_txt
from ...txt.tools._lock import txt_lock, txt_lock_key
from ...txt.tools._paths import TxtNotFoundError, txt_base_dir
from ...txt.tools._write import write_txt_file
from ...set.models.v1 import SetFrontmatter
from ...set.tools._io import load_by_id as load_set_by_id
from ...set.tools._io import read_set
from ...set.tools._lock import set_lock, set_lock_key
from ...set.tools._paths import SetNotFoundError, set_base_dir
from ...set.tools._write import write_set_file
from ...svg.models.v1 import SvgFrontmatter
from ...svg.tools._content import check_block_size, check_xml_writable, provisional_frontmatter
from ...svg.tools._io import load_by_id as load_svg_by_id
from ...svg.tools._io import read_svg
from ...svg.tools._lock import svg_lock, svg_lock_key
from ...svg.tools._paths import SVG_SUFFIX, SVG_TYPE_NAME, SvgNotFoundError, svg_base_dir
from ...svg.tools._write import recompose_stored, write_svg_file
from ...uc.models.v2 import UcFrontmatter
from ...uc.tools._io import load_by_id as load_uc_by_id
from ...uc.tools._io import read_uc
from ...uc.tools._lock import uc_lock, uc_lock_key
from ...uc.tools._paths import UcNotFoundError, uc_base_dir
from ...uc.tools._write import write_uc_file
from ...vcr.models.v1 import VcrFrontmatter
from ...vcr.tools._io import load_by_id as load_vcr_by_id
from ...vcr.tools._io import read_vcr
from ...vcr.tools._lock import vcr_lock, vcr_lock_key
from ...vcr.tools._paths import VcrNotFoundError, vcr_base_dir
from ...vcr.tools._write import write_vcr_file
from ..models import ParseFailureResult
from ._doc_paths import find_parse_failure
from ._domains import WHOLE_BODY_DOMAINS, WholeBodyType
from ._language_guard import LANGUAGE_AWARE_DOMAINS, guard_language
from ._path_safety import DEFAULT_LANGUAGE, assert_within, validate_id
from ._timestamps import now_timestamp

__all__ = ["set_classification"]

#: The fix an ``svg`` block-size rejection names (feat-275-svg Task 250.110).
_SVG_BLOCK_SIZE_FIX = "shorten the classification (the specmgr block holds the frontmatter only)"

#: The generic tool's return union -- annotation-only (see module docstring).
_SetClassificationFrontmatter = (
    ReqFrontmatter
    | UcFrontmatter
    | TskFrontmatter
    | QaFrontmatter
    | PrbFrontmatter
    | GolFrontmatter
    | RskFrontmatter
    | DecFrontmatter
    | FeatFrontmatter
    | SopFrontmatter
    | VcrFrontmatter
    | SysrsFrontmatter
    | TxtFrontmatter
    | SetFrontmatter
    | SvgFrontmatter
    | ParseFailureResult
)


def _set_classification_req(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> ReqFrontmatter | ParseFailureResult:
    """Replace the classification of the requirement identified by ``id_``.

    Shaped exactly like :func:`~.set_status._set_status_req` (same
    ``req_lock``, ``load_by_id``, raw-body re-read via the established
    ``frontmatter.loads(...).content`` mechanism and verbatim
    re-persistence, frontmatter reconstructed through :class:`ReqFrontmatter`'s
    own constructor, ``write_req_file``, ``ReqNotFoundError``), replacing
    ``classification`` instead of ``status``. Failure return (see the module
    docstring): a target ``id`` whose only matching on-disk file fails to
    parse yields the non-raising ``ParseFailureResult`` instead of
    ``ReqNotFoundError`` (a truly-absent id still raises).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``req_base_dir(language)``, the lock is the
    variant's own (``req_lock(req_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = req_base_dir(language)
    with req_lock(req_lock_key(id_, language)):
        try:
            path, existing = load_req_by_id(base_dir, id_)
        except ReqNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_req)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="req", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = ReqFrontmatter(**fm_data)
        write_req_file(path, new_frontmatter, raw_body)
        read_req(path)  # warm the cache (feat-107-doc-cache Phase 3, REQ-003)
    return new_frontmatter


def _set_classification_uc(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> UcFrontmatter | ParseFailureResult:
    """Replace the classification of the use case identified by ``id_``.

    See :func:`_set_classification_req` for the full semantics (same
    ``uc_lock``, ``load_by_id``, ``write_uc_file``, ``UcNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``uc_base_dir(language)``, the lock is the
    variant's own (``uc_lock(uc_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = uc_base_dir(language)
    with uc_lock(uc_lock_key(id_, language)):
        try:
            path, existing = load_uc_by_id(base_dir, id_)
        except UcNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_uc)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="uc", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = UcFrontmatter(**fm_data)
        write_uc_file(path, new_frontmatter, raw_body)
        read_uc(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_tsk(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> TskFrontmatter | ParseFailureResult:
    """Replace the classification of the task list identified by ``id_``.

    See :func:`_set_classification_req` for the full semantics (same
    ``tsk_lock``, ``load_by_id``, ``write_tsk_file``, ``TskNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``tsk_base_dir(language)``, the lock is the
    variant's own (``tsk_lock(tsk_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = tsk_base_dir(language)
    with tsk_lock(tsk_lock_key(id_, language)):
        try:
            path, existing = load_tsk_by_id(base_dir, id_)
        except TskNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_tsk)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="tsk", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = TskFrontmatter(**fm_data)
        write_tsk_file(path, new_frontmatter, raw_body)
        read_tsk(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_qa(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> QaFrontmatter | ParseFailureResult:
    """Replace the classification of the QA document identified by ``id_``.

    See :func:`_set_classification_req` for the full semantics (same
    ``qa_lock``, ``load_by_id``, ``write_qa_file``, ``QaNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``qa_base_dir(language)``, the lock is the
    variant's own (``qa_lock(qa_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = qa_base_dir(language)
    with qa_lock(qa_lock_key(id_, language)):
        try:
            path, existing = load_qa_by_id(base_dir, id_)
        except QaNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_qa)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="qa", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = QaFrontmatter(**fm_data)
        write_qa_file(path, new_frontmatter, raw_body)
        read_qa(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_prb(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> PrbFrontmatter | ParseFailureResult:
    """Replace the classification of the problem statement identified by ``id_``.

    See :func:`_set_classification_req` for the full semantics (same
    ``prb_lock``, ``load_by_id``, ``write_prb_file``, ``PrbNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``prb_base_dir(language)``, the lock is the
    variant's own (``prb_lock(prb_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = prb_base_dir(language)
    with prb_lock(prb_lock_key(id_, language)):
        try:
            path, existing = load_prb_by_id(base_dir, id_)
        except PrbNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_prb)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="prb", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = PrbFrontmatter(**fm_data)
        write_prb_file(path, new_frontmatter, raw_body)
        read_prb(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_gol(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> GolFrontmatter | ParseFailureResult:
    """Replace the classification of the goal identified by ``id_``.

    See :func:`_set_classification_req` for the full semantics (same
    ``gol_lock``, ``load_by_id``, ``write_gol_file``, ``GolNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``gol_base_dir(language)``, the lock is the
    variant's own (``gol_lock(gol_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = gol_base_dir(language)
    with gol_lock(gol_lock_key(id_, language)):
        try:
            path, existing = load_gol_by_id(base_dir, id_)
        except GolNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_gol)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="gol", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = GolFrontmatter(**fm_data)
        write_gol_file(path, new_frontmatter, raw_body)
        read_gol(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_rsk(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> RskFrontmatter | ParseFailureResult:
    """Replace the classification of the risk identified by ``id_``.

    See :func:`_set_classification_req` for the full semantics (same
    ``rsk_lock``, ``load_by_id``, ``write_rsk_file``, ``RskNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``rsk_base_dir(language)``, the lock is the
    variant's own (``rsk_lock(rsk_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = rsk_base_dir(language)
    with rsk_lock(rsk_lock_key(id_, language)):
        try:
            path, existing = load_rsk_by_id(base_dir, id_)
        except RskNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_rsk)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="rsk", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = RskFrontmatter(**fm_data)
        write_rsk_file(path, new_frontmatter, raw_body)
        read_rsk(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_dec(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> DecFrontmatter | ParseFailureResult:
    """Replace the classification of the decision identified by ``id_``.

    See :func:`_set_classification_req` for the full semantics (same
    ``dec_lock``, ``load_by_id``, ``write_dec_file``, ``DecNotFoundError``).

    **Language variants (feat-197-i18n Phase 120, DEC 38efdb66 item 2).**
    ``language`` (the caller's already-guarded value; default ``"en"``,
    byte-identical to the pre-i18n adapter) selects the variant file: the
    id is scanned for in ``dec_base_dir(language)``, the lock is the
    variant's own (``dec_lock(dec_lock_key(id_, language))``), and only that one file is
    written -- the EN document (bytes, ``updated``, cache entry) stays
    untouched.
    """
    base_dir = dec_base_dir(language)
    with dec_lock(dec_lock_key(id_, language)):
        try:
            path, existing = load_dec_by_id(base_dir, id_)
        except DecNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_dec)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="dec", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = DecFrontmatter(**fm_data)
        write_dec_file(path, new_frontmatter, raw_body)
        read_dec(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_feat(id_: str, classification: str) -> FeatFrontmatter | ParseFailureResult:
    """Replace the classification of the feature identified by ``id_``.

    Mirrors :func:`_set_classification_dec`'s shape (same ``feat_lock``,
    ``load_by_id``, ``write_feat_file``, ``FeatNotFoundError``) -- see
    :func:`_set_classification_req` for the full semantics -- with the same
    feat-only divergence ``_update_feat``/``_set_status_feat`` document:
    ``id_`` resolves via ``feat.tools._paths``'s bespoke folder-per-document
    shortcut, not a file-per-document directory scan. ``updated`` is bumped to the
    same shared date+time timestamp as every other domain.
    """
    base_dir = feat_base_dir()
    with feat_lock(id_):
        try:
            path, existing = load_feat_by_id(base_dir, id_)
        except FeatNotFoundError:
            parse_failure = find_feat_parse_failure(base_dir, id_)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="feat", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = FeatFrontmatter(**fm_data)
        write_feat_file(path, new_frontmatter, raw_body)
        read_feat(path)  # warm the clean cache (feat-107-doc-cache Phase 4, REQ-003)
        read_feat_dirty(path)  # warm the dirty cache too (feat-187-list-feat-timeout, Task 110.130)
    return new_frontmatter


def _set_classification_sop(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> SopFrontmatter | ParseFailureResult:
    """Replace the classification of the SOP identified by ``id_``.

    Verbatim-shape port of :func:`_set_classification_dec` (same
    ``sop_lock``, ``load_by_id``, ``write_sop_file``, ``SopNotFoundError``;
    ``sop`` is the first domain built dispatch-only from day one per DEC
    36905d5b, so this adapter was written directly in this shape) -- see
    :func:`_set_classification_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sop_base_dir(language)``, the lock is the
    variant's own (``sop_lock(sop_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = sop_base_dir(language)
    with sop_lock(sop_lock_key(id_, language)):
        try:
            path, existing = load_sop_by_id(base_dir, id_)
        except SopNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_sop)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="sop", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SopFrontmatter(**fm_data)
        write_sop_file(path, new_frontmatter, raw_body)
        read_sop(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_vcr(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> VcrFrontmatter | ParseFailureResult:
    """Replace the classification of the verification case record identified by ``id_``.

    Mirrors :func:`_set_classification_dec`'s shape (same ``vcr_lock``,
    ``load_by_id``, ``write_vcr_file``, ``VcrNotFoundError``) -- see
    :func:`_set_classification_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``vcr_base_dir(language)``, the lock is the
    variant's own (``vcr_lock(vcr_lock_key(id_, language))``), and only that one file is written --
    the EN document (bytes, ``updated``, cache entry) is never touched by a non-default ``language``
    call.
    """
    base_dir = vcr_base_dir(language)
    with vcr_lock(vcr_lock_key(id_, language)):
        try:
            path, existing = load_vcr_by_id(base_dir, id_)
        except VcrNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_vcr)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="vcr", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = VcrFrontmatter(**fm_data)
        write_vcr_file(path, new_frontmatter, raw_body)
        read_vcr(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_sysrs(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> SysrsFrontmatter | ParseFailureResult:
    """Replace the classification of the System Requirements Specification identified by ``id_``.

    Mirrors :func:`_set_classification_sop`'s shape (same ``sysrs_lock``,
    ``load_by_id``, ``write_sysrs_file``, ``SysrsNotFoundError``; ``sysrs``
    is dispatch-only from day one per DEC 36905d5b, so this adapter was
    written directly in this shape) -- see :func:`_set_classification_req`
    for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sysrs_base_dir(language)``, the lock is the
    variant's own (``sysrs_lock(sysrs_lock_key(id_, language))``), and only that one file is written
    -- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
    ``language`` call.
    """
    base_dir = sysrs_base_dir(language)
    with sysrs_lock(sysrs_lock_key(id_, language)):
        try:
            path, existing = load_sysrs_by_id(base_dir, id_)
        except SysrsNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_sysrs)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="sysrs", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SysrsFrontmatter(**fm_data)
        write_sysrs_file(path, new_frontmatter, raw_body)
        read_sysrs(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_txt(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> TxtFrontmatter | ParseFailureResult:
    """Replace the classification of the free-form text document identified by ``id_``.

    Mirrors :func:`_set_classification_sysrs`'s shape (same ``txt_lock``,
    ``load_by_id``, ``write_txt_file``, ``TxtNotFoundError``; ``txt`` is
    dispatch-only from day one per DEC 36905d5b, so this adapter was
    written directly in this shape) -- see :func:`_set_classification_req`
    for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``txt_base_dir(language)``, the lock is the
    variant's own (``txt_lock(txt_lock_key(id_, language))``), and only that one file is written
    -- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
    ``language`` call.
    """
    base_dir = txt_base_dir(language)
    with txt_lock(txt_lock_key(id_, language)):
        try:
            path, existing = load_txt_by_id(base_dir, id_)
        except TxtNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_txt)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="txt", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = TxtFrontmatter(**fm_data)
        write_txt_file(path, new_frontmatter, raw_body)
        read_txt(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_set(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> SetFrontmatter | ParseFailureResult:
    """Replace the classification of the set document identified by ``id_``.

    Mirrors :func:`_set_classification_sysrs`'s shape (same ``set_lock``,
    ``load_by_id``, ``write_set_file``, ``SetNotFoundError``; ``set`` is
    dispatch-only from day one per DEC 36905d5b, so this adapter was
    written directly in this shape) -- see :func:`_set_classification_req`
    for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``set_base_dir(language)``, the lock is the
    variant's own (``set_lock(set_lock_key(id_, language))``), and only that one file is written
    -- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
    ``language`` call.
    """
    base_dir = set_base_dir(language)
    with set_lock(set_lock_key(id_, language)):
        try:
            path, existing = load_set_by_id(base_dir, id_)
        except SetNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_set)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="set", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SetFrontmatter(**fm_data)
        write_set_file(path, new_frontmatter, raw_body)
        read_set(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_classification_svg(
    id_: str, classification: str, language: str = DEFAULT_LANGUAGE
) -> SvgFrontmatter | ParseFailureResult:
    """Replace the classification of the ``svg`` document identified by ``id_`` (feat-275-svg Task 140.110).

    The shape of :func:`_set_classification_set` (same lock, ``load_by_id``,
    ``ParseFailureResult`` channel and cache warming; see :func:`_set_classification_req` for the
    full semantics), with the block-only rewrite of :func:`~.set_status._set_status_svg`: the
    stored file is split into its block and its body, the unchanged body is composed with the new
    frontmatter in the canonical block, the complete text is validated in full
    (``svg.tools._write.recompose_stored``, REQ-005), and only then is the file replaced
    atomically. The body stays byte-identical (ACC-011). The public :func:`set_classification`
    has already rejected a value that cannot be written as XML (``]]>``, or a character XML 1.0
    does not allow) or that makes the block too large before any file access (REQ-015); the
    block size of the exact new frontmatter is checked again before the rewrite (Task 250.110,
    a ``ValueError``). A blank value clears the field, as for every domain.

    **Language variants (feat-197-i18n, REQ-019).** ``language`` (the caller's already-guarded
    value; default ``"en"``) selects the variant file: the id is scanned for in
    ``svg_base_dir(language)``, the lock is the variant's own, and only that one file is written.
    """
    base_dir = svg_base_dir(language)
    with svg_lock(svg_lock_key(id_, language)):
        try:
            path, existing = load_svg_by_id(base_dir, id_)
        except SvgNotFoundError:
            parse_failure = find_parse_failure(base_dir, id_, read_svg, suffix=SVG_SUFFIX)
            if parse_failure is None:
                raise
            failure_path, failure_error = parse_failure
            assert_within(base_dir, failure_path)
            return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id_)
        assert_within(base_dir, path)

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["classification"] = classification
        fm_data["updated"] = now
        with wrap_tool_errors(domain="svg", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SvgFrontmatter(**fm_data)
        # the exact block, before the stored file is read for the rewrite (Task 250.110)
        check_block_size(new_frontmatter, _SVG_BLOCK_SIZE_FIX)
        with wrap_tool_errors(domain="svg", tool="set_classification", channel=FRONTMATTER_CHANNEL):
            text = recompose_stored(path, new_frontmatter, id_)
        if isinstance(text, ParseFailureResult):
            return text
        write_svg_file(path, text)
        read_svg(path)  # warm the cache with this write's own validated content
    return new_frontmatter


#: Dispatch table mapping the ``type`` value to its private adapter.
_ADAPTERS: dict[str, Callable[[str, str], _SetClassificationFrontmatter]] = {
    "req": _set_classification_req,
    "uc": _set_classification_uc,
    "tsk": _set_classification_tsk,
    "qa": _set_classification_qa,
    "prb": _set_classification_prb,
    "gol": _set_classification_gol,
    "rsk": _set_classification_rsk,
    "dec": _set_classification_dec,
    "sop": _set_classification_sop,
    "feat": _set_classification_feat,
    "vcr": _set_classification_vcr,
    "sysrs": _set_classification_sysrs,
    "txt": _set_classification_txt,
    "set": _set_classification_set,
    "svg": _set_classification_svg,
}

assert set(_ADAPTERS) == set(WHOLE_BODY_DOMAINS), (
    "_ADAPTERS keys drifted from the shared general.tools._domains.WHOLE_BODY_DOMAINS source -- add or "
    "remove the domain in both places (feat-125-domain-lists, REQ-006)"
)

#: The adapters that honor a non-default ``language`` (feat-197-i18n Phases 120/125: every whole-body
#: domain except ``feat``). Called with the language as the last positional
#: argument, only for a non-default language -- the default language always goes through
#: :data:`_ADAPTERS` unchanged.
_LANGUAGE_ADAPTERS: dict[str, Callable[[str, str, str], _SetClassificationFrontmatter]] = {
    "req": _set_classification_req,
    "uc": _set_classification_uc,
    "tsk": _set_classification_tsk,
    "qa": _set_classification_qa,
    "prb": _set_classification_prb,
    "gol": _set_classification_gol,
    "rsk": _set_classification_rsk,
    "dec": _set_classification_dec,
    "sop": _set_classification_sop,
    "vcr": _set_classification_vcr,
    "sysrs": _set_classification_sysrs,
    "txt": _set_classification_txt,
    "set": _set_classification_set,
    "svg": _set_classification_svg,
}

assert set(_LANGUAGE_ADAPTERS) == set(LANGUAGE_AWARE_DOMAINS), (
    "_LANGUAGE_ADAPTERS keys drifted from general.tools._language_guard.LANGUAGE_AWARE_DOMAINS -- the guard "
    "and the dispatch must agree on which domains honor a non-default language (feat-197-i18n Phase 120)"
)


@mcp.tool(
    name="set_classification",
    title="Set document classification",
    description=(
        "Replace the free-text `classification` frontmatter field of an existing document across "
        f"the whole-body domains (`type` is one of {', '.join(WHOLE_BODY_DOMAINS)}), "
        "also bumping `updated` and leaving the body and every other frontmatter field untouched (for `svg` "
        "only the specmgr metadata block is rewritten, in its canonical form, and the SVG body stays "
        "byte-identical). "
        "`classification` is fully free-text -- no closed "
        "vocabulary; a blank or whitespace-only value clears it back to `None`/absent. No `create_*` "
        "tool accepts a `classification` argument at all -- this is the sole classification-change "
        "entry point. A document that exists but fails to parse returns a `ParseFailureResult` "
        "(`error`/`path`/`id`) instead of raising the domain's not-found error (a truly-absent id "
        "still raises) -- its `error` text is byte-identical to the domain's `list_<d>` failed "
        "row's `error` for the same file (identical field path and cause, including the trailing "
        "pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c; DEC "
        "b8c9bfea-6dcf-4158-bfc5-4e17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 "
        "non-raising-structured-result workaround chain). An invalid `id` "
        "(path-injection attempt or wrong format for `type`) or an unknown `type` is a `ValueError` "
        "raised before any file access, as is, for `svg`, a `classification` that cannot be written "
        "into an SVG file as XML (it contains `]]>` or a character XML 1.0 does not allow) or that would make "
        "the specmgr block larger than 64 KiB. Returns the "
        "updated frontmatter only (no body) on success; use the "
        "corresponding `get_<d>` tool to fetch the full document afterward. "
        "The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to "
        "act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly "
        "the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = "
        "that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan "
        "of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp "
        "stay untouched. "
        "Every whole-body type except `feat` supports a non-default language; for `feat` (always "
        "English) a non-default `language` raises a `ValueError`, as does a malformed `language` or "
        "one with no packaged heading-mapping table -- all raised before any file access."
    ),
)
def set_classification(
    id: str,
    type: WholeBodyType,
    classification: str,
    language: str = DEFAULT_LANGUAGE,
) -> _SetClassificationFrontmatter:
    """Replace the ``classification`` frontmatter field of an existing document.

    Cross-domain generic for the whole-body document types
    (``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``);
    dispatches on ``type`` to the domain's own adapter (same lock, same id
    resolution, same body handling, same domain not-found error).

    The existing file's frontmatter is carried over with every field
    preserved except ``classification`` (replaced) and ``updated`` (bumped
    to the current date+time timestamp, via
    ``general.tools._timestamps.now_timestamp()``); the body is never
    touched -- its raw, on-disk markdown (not a render of the parsed
    model) is re-read and re-persisted verbatim.

    ``classification`` is fully free-text: the domain's shared
    ``MarkdownFrontmatter`` base normalizes a blank/whitespace-only value to
    ``None`` (feat-56-classification Phase 1) when the frontmatter is
    reconstructed through the domain's own ``XFrontmatter`` constructor, so
    passing ``""`` or whitespace here clears the field back to
    ``None``/absent in the rendered YAML.

    Safety (mirroring ``set_status``'s/``update``'s/``delete``'s own
    REQ-009/REQ-003): ``id`` is validated via ``_path_safety.validate_id``
    (no ``/``, no ``\\``, no ``..``, plus the dispatched domain's own
        format -- canonical lowercase-hex UUID for every domain other than
        ``feat``, ``feat-NNN-slug`` for ``feat``) **before** any filesystem access, so a
    path-injection attempt, a wrong-format id, or an unknown ``type``
    is a ``ValueError`` raised before dispatch. Each adapter additionally
    confines the resolved path to the domain's own base directory with
    ``_path_safety.assert_within`` inside the lock -- defense-in-depth
    against any future gap in the id validation.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier.
    type:
        The document type / domain: one of ``req``, ``uc``, ``tsk``,
        ``qa``, ``prb``, ``gol``, ``rsk``, ``dec``, ``sop``, ``feat``,
        ``vcr``, ``sysrs``, ``txt``, ``set``, ``svg``.
    classification:
        The new classification value. Fully free-text; a blank or
        whitespace-only value clears the field back to ``None``/absent.
        For ``svg`` it must be writable as XML: no ``]]>`` and no character
        XML 1.0 does not allow; and the specmgr block it makes must not
        exceed 64 KiB.
    language:
        The language variant to act on (feat-197-i18n Phase 120, DEC
        38efdb66 items 1/2/6): ``"en"`` (the default, same as omitting
        it) acts on the document of the default language (``en``), in the
        ``docs/<type>/en/<shard>/`` directory; any other ISO 639-1-shaped lowercase two-letter code
        (e.g. ``"de"``) acts on that language's variant, located by
        id-scan of ``docs/<type>/{language}/`` (the variant's basename is
        never re-derived); only that one file is touched: the EN
        document's bytes, ``updated`` timestamp, and cache entry stay
        untouched. Shape-guarded before any filesystem access (like
        ``id``). Every whole-body ``type`` except ``feat`` supports a non-default language
        (``feat`` is always English: a non-default language for it raises a
        ``ValueError``).

    Returns
    -------
    ReqFrontmatter | UcFrontmatter | TskFrontmatter | QaFrontmatter | PrbFrontmatter |
    GolFrontmatter | RskFrontmatter | DecFrontmatter | FeatFrontmatter | SopFrontmatter |
    VcrFrontmatter | SysrsFrontmatter | TxtFrontmatter | SetFrontmatter | SvgFrontmatter |
    ParseFailureResult
        On success, the updated document's frontmatter only (no body) of the
        dispatched domain type; use the corresponding ``get_<d>`` tool to
        fetch the full document afterward. On a target ``id`` whose only
        matching on-disk file fails to parse, a non-raising
        :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
        (``error``/``path``/``id``) instead of the domain's not-found error
        -- ``error`` is byte-identical to the domain's ``list_<d>`` failed
        row's ``error`` for the same file (identical field path and cause,
        including the trailing pydantic documentation line; DEC
        9080b37c-82b3-4f63-81f1-79641d0bf14c) (feat-170-update-edit-parse-
        failure, GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f
        -- case 4 of the DEC 519d1206-4d2a-4500-9046-6db635209996
        non-raising, structured-result workaround chain).

    Raises
    ------
    ValueError
        ``id`` is a path-injection attempt or not in the dispatched
        domain's own format, or ``type`` is an unknown document type
        (raised before any filesystem access; nothing is written). Also
        raised, before any filesystem access, for a malformed ``language``
        (not an ISO 639-1-shaped lowercase two-letter code), a non-default
        ``language`` with ``type`` ``feat`` (always English), or a non-default
        ``language`` without a packaged heading-mapping table, and for
        ``type`` ``svg`` a ``classification`` containing ``]]>`` or a
        character XML 1.0 does not allow, or one that makes the specmgr
        block exceed 64 KiB (also checked with the exact new frontmatter
        after the lookup, before the file is read for the rewrite; nothing
        is written).
    ReqNotFoundError / UcNotFoundError / TskNotFoundError / QaNotFoundError /
    PrbNotFoundError / GolNotFoundError / RskNotFoundError / DecNotFoundError /
    FeatNotFoundError / SopNotFoundError / VcrNotFoundError / SysrsNotFoundError /
    TxtNotFoundError / SetNotFoundError / SvgNotFoundError
        The target id is truly absent (no file on disk matches it at all) --
        the domain's own not-found error, unchanged from the sibling generic
        tools. An existing-but-broken document returns the non-raising
        ``ParseFailureResult`` instead (see Returns).
    """
    # Mirrors set_status's/update's own REQ-009 guard: validate before any
    # filesystem access (injection prevention); an unknown `type` also
    # raises ValueError here, before dispatch.
    validate_id(type, id)
    # feat-197-i18n Phase 120: shape + support + table guard, still before any filesystem access.
    guard_language(type, language)
    # feat-275-svg Task 140.110 (REQ-015, ACC-011): an svg classification that cannot be written as
    # XML (`]]>`, or a character XML 1.0 does not allow) is a caller-usage error, before any file access;
    # so is one that makes the specmgr block exceed its size limit (Task 250.110).
    if type == SVG_TYPE_NAME:
        check_xml_writable("classification", classification)
        check_block_size(provisional_frontmatter(id, None, classification), _SVG_BLOCK_SIZE_FIX)

    if language == DEFAULT_LANGUAGE:
        result = _ADAPTERS[type](id, classification)
    else:
        result = _LANGUAGE_ADAPTERS[type](id, classification, language)
    return result
