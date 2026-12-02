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

"""``@mcp.tool()`` wrapper: set_status (feat-22-consolidate-mutation-tools, Phase 4).

The generic, cross-domain status-change tool for every document type
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``).
It dispatches on the explicit ``type`` parameter to a private per-domain
adapter (``_set_status_<d>``), each a **verbatim port** of the
corresponding per-domain status tool's function body (same domain lock,
same ``load_by_id``, same raw-body re-read and verbatim re-persistence,
same frontmatter reconstruction through the domain's own
``XFrontmatter`` constructor -- so the domain's closed status vocabulary
validates -- and the same domain ``XNotFoundError``; those per-domain
tools were retired in feat-22 Phase 4). ``sop`` is the first domain
built dispatch-only from day one (DEC 36905d5b): its ``_set_status_sop``
adapter was written directly in this shape rather than ported from a
retired per-domain tool.

The ``feat`` adapter (``_set_status_feat``) diverges from every other
whole-body domain's identical shape in the same way ``_update_feat``
(in ``update.py``) does: it resolves ``id`` via
``feat.tools._paths``'s bespoke folder-per-document shortcut, not a
file-per-document directory scan (see
``.specmgr/feat/feat-31-feature/README.md`` Design Notes). It bumps
``updated`` to the same shared date+time timestamp (via
``general.tools._timestamps.now_timestamp()``) as every other domain --
an earlier, deliberate divergence (a plain ``YYYY-MM-DD`` date) was
reversed for cross-domain consistency; see that feature's Decisions Made.

The ``svg`` adapter (``_set_status_svg``, feat-275-svg Task 140.100) has the
shape of every UUID domain's adapter, but its frontmatter is the specmgr
``metadata`` block of an SVG file, not a leading YAML block: it rewrites the
block only (the stored file split into block and body, the unchanged body
composed with the new frontmatter in the canonical block, the complete text
validated in full, then the file replaced atomically), so the body stays
byte-identical (feat-275 REQ-005, REQ-015, ACC-011). A new frontmatter whose
specmgr block would exceed its 64 KiB limit is a caller-usage ``ValueError``
(feat-275 Task 250.110, the guard of ``set_classification``: checked with a
provisional frontmatter before any file access, and with the exact new
frontmatter before the stored file is read for the rewrite; nothing written).

The parameter is intentionally named ``type`` (it matches the frontmatter
field vocabulary the client already knows); no enabled ruff rule objects
to the builtin shadow. The union return type is annotation-only -- the
MCP input schema is built from the parameters, and the SDK
serializes whichever concrete document is returned.

Neither any ``create_<d>`` tool nor the generic :func:`update` tool
accepts a ``status`` argument at all -- this tool is the sole
status-change entry point for every domain.

No-op on an unchanged status (GitHub issue #109): each ``_set_status_<d>``
adapter compares the requested ``status`` against the document's current
on-disk status -- plainly ``existing.frontmatter.status == status`` --
immediately after ``assert_within`` and before any write. When they are
equal, the adapter returns the already-loaded value unchanged: no write to
disk, no ``updated`` bump, and no cache re-warm (there is nothing new to
warm the cache with). This is a success, not an error, and returns the
exact same value shape (the domain's own ``XFrontmatter``) a changed-status
call would return. The pre-dispatch out-of-vocabulary
``InvalidStatusResult`` check below still runs first, unaffected -- the
no-op check only ever applies to an already-valid ``status``.

An out-of-vocabulary ``status`` for the dispatched ``type`` (DEC
b399f1ce-ed42-4929-b01c-7a57d18e8014, "Extend the non-raising
structured-result workaround to set_status's invalid-status case") is
pre-checked by the public :func:`set_status` against a private,
module-scope ``_ALLOWED_STATUSES_BY_TYPE`` mapping (built from each
domain's own ``_ALLOWED_STATUSES``/``_FIXED_STATUSES`` constant, imported
directly from its ``models/v{N}/frontmatter.py`` submodule) **before**
dispatching to any ``_set_status_<d>`` adapter -- so before any domain
lock is taken or any file is read -- and returns a structured, non-raising
:class:`~biz.dfch.specmgr.general.models.InvalidStatusResult` instead of
letting ``pydantic.ValidationError`` propagate from the adapter's
``XFrontmatter`` reconstruction. This is a narrow, additive exception to
this tool's otherwise raise-based contract (mirroring the generic
``validate`` tool's own non-raising workaround, DEC
519d1206-4d2a-4500-9046-6db635209996) -- every other failure mode (a
truly-absent id, path-injection/wrong-shape id) still raises exactly as
before.

An existing-but-broken document (feat-170-update-edit-parse-failure,
GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of
the DEC 519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
workaround chain): on a target ``id`` whose only matching on-disk file
fails to parse, each of the 15 whole-body adapters now returns the
non-raising :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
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
unchanged. The pre-dispatch out-of-vocabulary ``InvalidStatusResult``
check runs first and is unaffected -- an out-of-vocabulary ``status``
against a broken existing document still returns ``InvalidStatusResult``
(that check never reaches ``load_by_id``).

Per-domain status state machine (feat-108-fsm, GitHub issue #108, DEC
a79608e4-88cd-498f-8ca1-445df4d04f92): each
whole-body ``_set_status_<d>`` adapter additionally runs the shared, pure
:func:`general.tools._status_fsm.check_status_transition` check --
immediately after its own unchanged-status no-op comparison and before the
raw-body re-read (so a rejection is pre-write: nothing is persisted and
``updated`` is not bumped) -- against the dispatched domain's own
``_STATUS_TRANSITIONS`` state machine, aggregated centrally in
``general.tools._status_fsm._STATUS_TRANSITIONS_BY_TYPE`` (keyed to the
``general.tools._domains`` registry). This is the tool's
second, post-load error surface, distinct from the pre-dispatch, pre-load
out-of-vocabulary ``InvalidStatusResult`` check above (which still runs
first and is unchanged): a transition the domain's machine does not allow
returns the non-raising
:class:`~biz.dfch.specmgr.general.models.InvalidStatusTransitionResult`
(``valid``/``type``/``from_status``/``to_status``/``allowed_values``/
``message``, where ``allowed_values`` are the targets allowed from the
document's current state, sorted -- never the domain's full flat vocabulary;
an empty list marks a terminal current state) instead of writing -- case 6
of the DEC 519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-
result workaround chain. The rollout is complete as of Phase 120: every
whole-body domain's own table has landed and is enforced (``req`` first, in
Phase 110; the remaining whole-body domains in Phase 120); the no-op,
out-of-vocabulary, ``ParseFailureResult``, and path-safety order is
untouched.

Safety (REQ-009, feat-38-39-41-43-44 Phase 4): the public
:func:`set_status` validates ``id`` via ``_path_safety.validate_id``
before dispatch (a ``ValueError`` before any filesystem access --
mirroring the generic ``delete`` tool's own REQ-003), and every adapter
confines the resolved path to the domain's own base directory with
``_path_safety.assert_within`` after ``load_by_id``, inside the domain
lock.
"""

from __future__ import annotations

from collections.abc import Callable

import frontmatter

from ...dec.models.v1 import DecFrontmatter
from ...dec.models.v1.frontmatter import _ALLOWED_STATUSES as _DEC_ALLOWED_STATUSES
from ...dec.tools._io import load_by_id as load_dec_by_id
from ...dec.tools._io import read_dec
from ...dec.tools._lock import dec_lock, dec_lock_key
from ...dec.tools._paths import DecNotFoundError, dec_base_dir
from ...dec.tools._write import write_dec_file
from ...feat.models.v1 import FeatFrontmatter
from ...feat.models.v1.frontmatter import _ALLOWED_STATUSES as _FEAT_ALLOWED_STATUSES
from ...feat.tools._cache import read_feat, read_feat_dirty
from ...feat.tools._io import load_by_id as load_feat_by_id
from ...feat.tools._lock import feat_lock
from ...feat.tools._paths import FeatNotFoundError, feat_base_dir, find_feat_parse_failure
from ...feat.tools._write import write_feat_file
from ...general.models import InvalidStatusResult, InvalidStatusTransitionResult, ParseFailureResult
from ...gol.models.v1 import GolFrontmatter
from ...gol.models.v1.frontmatter import _ALLOWED_STATUSES as _GOL_ALLOWED_STATUSES
from ...gol.tools._io import load_by_id as load_gol_by_id
from ...gol.tools._io import read_gol
from ...gol.tools._lock import gol_lock, gol_lock_key
from ...gol.tools._paths import GolNotFoundError, gol_base_dir
from ...gol.tools._write import write_gol_file
from ...models.md._errors import FRONTMATTER_CHANNEL, wrap_tool_errors
from ...prb.models.v1 import PrbFrontmatter
from ...prb.models.v1.frontmatter import _ALLOWED_STATUSES as _PRB_ALLOWED_STATUSES
from ...prb.tools._io import load_by_id as load_prb_by_id
from ...prb.tools._io import read_prb
from ...prb.tools._lock import prb_lock, prb_lock_key
from ...prb.tools._paths import PrbNotFoundError, prb_base_dir
from ...prb.tools._write import write_prb_file
from ...qa.models.v2 import QaFrontmatter
from ...qa.models.v2.frontmatter import _ALLOWED_STATUSES as _QA_ALLOWED_STATUSES
from ...qa.tools._io import load_by_id as load_qa_by_id
from ...qa.tools._io import read_qa
from ...qa.tools._lock import qa_lock, qa_lock_key
from ...qa.tools._paths import QaNotFoundError, qa_base_dir
from ...qa.tools._write import write_qa_file
from ...req.models.v1 import ReqFrontmatter
from ...req.models.v1.frontmatter import _ALLOWED_STATUSES as _REQ_ALLOWED_STATUSES
from ...req.tools._io import load_by_id as load_req_by_id
from ...req.tools._io import read_req
from ...req.tools._lock import req_lock, req_lock_key
from ...req.tools._paths import ReqNotFoundError, req_base_dir
from ...req.tools._write import write_req_file
from ...rsk.models.v1 import RskFrontmatter
from ...rsk.models.v1.frontmatter import _ALLOWED_STATUSES as _RSK_ALLOWED_STATUSES
from ...rsk.tools._io import load_by_id as load_rsk_by_id
from ...rsk.tools._io import read_rsk
from ...rsk.tools._lock import rsk_lock, rsk_lock_key
from ...rsk.tools._paths import RskNotFoundError, rsk_base_dir
from ...rsk.tools._write import write_rsk_file
from ...server import mcp
from ...sop.models.v1 import SopFrontmatter
from ...sop.models.v1.frontmatter import _ALLOWED_STATUSES as _SOP_ALLOWED_STATUSES
from ...sop.tools._io import load_by_id as load_sop_by_id
from ...sop.tools._io import read_sop
from ...sop.tools._lock import sop_lock, sop_lock_key
from ...sop.tools._paths import SopNotFoundError, sop_base_dir
from ...sop.tools._write import write_sop_file
from ...sysrs.models.v1 import SysrsFrontmatter
from ...sysrs.models.v1.frontmatter import _ALLOWED_STATUSES as _SYSRS_ALLOWED_STATUSES
from ...sysrs.tools._io import load_by_id as load_sysrs_by_id
from ...sysrs.tools._io import read_sysrs
from ...sysrs.tools._lock import sysrs_lock, sysrs_lock_key
from ...sysrs.tools._paths import SysrsNotFoundError, sysrs_base_dir
from ...sysrs.tools._write import write_sysrs_file
from ...tsk.models.v1 import TskFrontmatter
from ...tsk.models.v1.frontmatter import _ALLOWED_STATUSES as _TSK_ALLOWED_STATUSES
from ...tsk.tools._io import load_by_id as load_tsk_by_id
from ...tsk.tools._io import read_tsk
from ...tsk.tools._lock import tsk_lock, tsk_lock_key
from ...tsk.tools._paths import TskNotFoundError, tsk_base_dir
from ...tsk.tools._write import write_tsk_file
from ...txt.models.v1 import TxtFrontmatter
from ...txt.models.v1.frontmatter import _ALLOWED_STATUSES as _TXT_ALLOWED_STATUSES
from ...txt.tools._io import load_by_id as load_txt_by_id
from ...txt.tools._io import read_txt
from ...txt.tools._lock import txt_lock, txt_lock_key
from ...txt.tools._paths import TxtNotFoundError, txt_base_dir
from ...txt.tools._write import write_txt_file
from ...set.models.v1 import SetFrontmatter
from ...set.models.v1.frontmatter import _ALLOWED_STATUSES as _SET_ALLOWED_STATUSES
from ...set.tools._io import load_by_id as load_set_by_id
from ...set.tools._io import read_set
from ...set.tools._lock import set_lock, set_lock_key
from ...set.tools._paths import SetNotFoundError, set_base_dir
from ...set.tools._write import write_set_file
from ...svg.models.v1 import SvgFrontmatter
from ...svg.models.v1.frontmatter import _ALLOWED_STATUSES as _SVG_ALLOWED_STATUSES
from ...svg.tools._io import load_by_id as load_svg_by_id
from ...svg.tools._io import read_svg
from ...svg.tools._lock import svg_lock, svg_lock_key
from ...svg.tools._paths import SVG_SUFFIX, SvgNotFoundError, svg_base_dir
from ...svg.tools._content import check_block_size, provisional_frontmatter
from ...svg.tools._paths import SVG_TYPE_NAME
from ...svg.tools._write import recompose_stored, write_svg_file
from ...uc.models.v2 import UcFrontmatter
from ...uc.models.v2.frontmatter import _ALLOWED_STATUSES as _UC_ALLOWED_STATUSES
from ...uc.tools._io import load_by_id as load_uc_by_id
from ...uc.tools._io import read_uc
from ...uc.tools._lock import uc_lock, uc_lock_key
from ...uc.tools._paths import UcNotFoundError, uc_base_dir
from ...uc.tools._write import write_uc_file
from ...vcr.models.v1 import VcrFrontmatter
from ...vcr.models.v1.frontmatter import _ALLOWED_STATUSES as _VCR_ALLOWED_STATUSES
from ...vcr.tools._io import load_by_id as load_vcr_by_id
from ...vcr.tools._io import read_vcr
from ...vcr.tools._lock import vcr_lock, vcr_lock_key
from ...vcr.tools._paths import VcrNotFoundError, vcr_base_dir
from ...vcr.tools._write import write_vcr_file
from ._doc_paths import find_parse_failure
from ._domains import ALL_DOMAINS, WholeBodyType
from ._language_guard import LANGUAGE_AWARE_DOMAINS, guard_language
from ._path_safety import DEFAULT_LANGUAGE, assert_within, validate_id
from ._status_fsm import check_status_transition
from ._timestamps import now_timestamp

__all__ = ["set_status"]

#: The fix an ``svg`` block-size rejection names (feat-275-svg Task 250.110).
_SVG_BLOCK_SIZE_FIX = (
    "shorten the classification with set_classification first (the specmgr block holds the frontmatter only)"
)

#: The generic tool's return union -- annotation-only (see module docstring).
_SetStatusFrontmatter = (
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
    | InvalidStatusTransitionResult
)

#: Each whole-body domain's own closed status vocabulary, keyed by ``type``
#: (DEC b399f1ce-ed42-4929-b01c-7a57d18e8014). Reuses each domain's existing
#: ``_ALLOWED_STATUSES``/``_FIXED_STATUSES`` constant directly -- no new
#: duplicated list.
_ALLOWED_STATUSES_BY_TYPE: dict[str, frozenset[str]] = {
    "req": _REQ_ALLOWED_STATUSES,
    "uc": _UC_ALLOWED_STATUSES,
    "tsk": _TSK_ALLOWED_STATUSES,
    "qa": _QA_ALLOWED_STATUSES,
    "prb": _PRB_ALLOWED_STATUSES,
    "gol": _GOL_ALLOWED_STATUSES,
    "rsk": _RSK_ALLOWED_STATUSES,
    "dec": _DEC_ALLOWED_STATUSES,
    "sop": _SOP_ALLOWED_STATUSES,
    "feat": _FEAT_ALLOWED_STATUSES,
    "vcr": _VCR_ALLOWED_STATUSES,
    "sysrs": _SYSRS_ALLOWED_STATUSES,
    "txt": _TXT_ALLOWED_STATUSES,
    "set": _SET_ALLOWED_STATUSES,
    "svg": _SVG_ALLOWED_STATUSES,
}

assert set(_ALLOWED_STATUSES_BY_TYPE) == set(ALL_DOMAINS), (
    "_ALLOWED_STATUSES_BY_TYPE keys drifted from the shared general.tools._domains.ALL_DOMAINS source -- "
    "add or remove the domain in both places (feat-125-domain-lists, REQ-006)"
)


def _check_status_allowed(type_: str, status: str) -> InvalidStatusResult | None:
    """Pre-check ``status`` against ``type_``'s own closed vocabulary; ``None`` if valid.

    Valid iff ``status`` is a member of ``_ALLOWED_STATUSES_BY_TYPE[type_]``.

    Called before any domain lock is taken or file is read (DEC
    b399f1ce-ed42-4929-b01c-7a57d18e8014's Decision Outcome, point 3). Returns an
    :class:`InvalidStatusResult` (never raises) on a miss, or ``None`` when ``status`` is valid.
    """
    allowed = _ALLOWED_STATUSES_BY_TYPE[type_]
    if status in allowed:
        return None
    allowed_values = sorted(allowed)

    return InvalidStatusResult(
        valid=False,
        type=type_,
        status=status,
        allowed_values=allowed_values,
        message=f"Invalid status '{status}' for type '{type_}'. Allowed values: {', '.join(allowed_values)}",
    )


def _set_status_req(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> ReqFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the requirement identified by ``id_``.

    Verbatim port of the previous per-domain requirement status tool's
    function body (same ``req_lock``, ``load_by_id``, raw-body re-read via
    the established ``frontmatter.loads(...).content`` mechanism and
    verbatim re-persistence, frontmatter reconstructed through
    :class:`ReqFrontmatter`'s own constructor so the closed status
    vocabulary validates, ``write_req_file``, ``ReqNotFoundError``; that
    per-domain tool was retired in feat-22 Phase 4). Failure return (see
    the module docstring): a target ``id`` whose only matching on-disk file
    fails to
    parse yields the non-raising ``ParseFailureResult`` instead of
    ``ReqNotFoundError`` (a truly-absent id still raises).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``req_base_dir(language)``, the lock is the
    variant's own (``req_lock(req_lock_key(id_, language))``), and only that one file is written,
    the unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("req", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="req", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = ReqFrontmatter(**fm_data)
        write_req_file(path, new_frontmatter, raw_body)
        read_req(path)  # warm the cache (feat-107-doc-cache Phase 3, REQ-003)
    return new_frontmatter


def _set_status_uc(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> UcFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the use case identified by ``id_``.

    Verbatim port of the previous per-domain use-case status tool's
    function body (same ``uc_lock``, ``load_by_id``, ``write_uc_file``,
    ``UcNotFoundError``; that per-domain tool was retired in feat-22
    Phase 4) -- see :func:`_set_status_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``uc_base_dir(language)``, the lock is the
    variant's own (``uc_lock(uc_lock_key(id_, language))``), and only that one file is written, the
    unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("uc", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="uc", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = UcFrontmatter(**fm_data)
        write_uc_file(path, new_frontmatter, raw_body)
        read_uc(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_tsk(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> TskFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the task list identified by ``id_``.

    Verbatim port of the previous per-domain task list status tool's
    function body (same ``tsk_lock``, ``load_by_id``, ``write_tsk_file``,
    ``TskNotFoundError``; that per-domain tool was retired in feat-22
    Phase 4) -- see :func:`_set_status_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``tsk_base_dir(language)``, the lock is the
    variant's own (``tsk_lock(tsk_lock_key(id_, language))``), and only that one file is written,
    the unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("tsk", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="tsk", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = TskFrontmatter(**fm_data)
        write_tsk_file(path, new_frontmatter, raw_body)
        read_tsk(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_qa(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> QaFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the QA document identified by ``id_``.

    Verbatim port of the previous per-domain QA document status tool's
    function body (same ``qa_lock``, ``load_by_id``, ``write_qa_file``,
    ``QaNotFoundError``; that per-domain tool was retired in feat-22
    Phase 4) -- see :func:`_set_status_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``qa_base_dir(language)``, the lock is the
    variant's own (``qa_lock(qa_lock_key(id_, language))``), and only that one file is written, the
    unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("qa", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="qa", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = QaFrontmatter(**fm_data)
        write_qa_file(path, new_frontmatter, raw_body)
        read_qa(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_prb(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> PrbFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the problem statement identified by ``id_``.

    Verbatim port of the previous per-domain problem statement status
    tool's function body (same ``prb_lock``, ``load_by_id``,
    ``write_prb_file``, ``PrbNotFoundError``; that per-domain tool was
    retired in feat-22 Phase 4) -- see :func:`_set_status_req` for the
    full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``prb_base_dir(language)``, the lock is the
    variant's own (``prb_lock(prb_lock_key(id_, language))``), and only that one file is written,
    the unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("prb", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="prb", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = PrbFrontmatter(**fm_data)
        write_prb_file(path, new_frontmatter, raw_body)
        read_prb(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_gol(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> GolFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the goal identified by ``id_``.

    Verbatim port of the previous per-domain goal status tool's function
    body (same ``gol_lock``, ``load_by_id``, ``write_gol_file``,
    ``GolNotFoundError``; that per-domain tool was retired in feat-22
    Phase 4) -- see :func:`_set_status_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``gol_base_dir(language)``, the lock is the
    variant's own (``gol_lock(gol_lock_key(id_, language))``), and only that one file is written,
    the unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("gol", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="gol", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = GolFrontmatter(**fm_data)
        write_gol_file(path, new_frontmatter, raw_body)
        read_gol(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_rsk(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> RskFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the risk identified by ``id_``.

    Verbatim port of the previous per-domain risk status tool's function
    body (same ``rsk_lock``, ``load_by_id``, ``write_rsk_file``,
    ``RskNotFoundError``; that per-domain tool was retired in feat-22
    Phase 4) -- see :func:`_set_status_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``rsk_base_dir(language)``, the lock is the
    variant's own (``rsk_lock(rsk_lock_key(id_, language))``), and only that one file is written,
    the unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("rsk", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="rsk", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = RskFrontmatter(**fm_data)
        write_rsk_file(path, new_frontmatter, raw_body)
        read_rsk(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_dec(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> DecFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the decision identified by ``id_``.

    Verbatim port of the previous per-domain decision status tool's
    function body (same ``dec_lock``, ``load_by_id``, ``write_dec_file``,
    ``DecNotFoundError``; that per-domain tool was retired in feat-22
    Phase 8, when the DEC domain -- merged from dev while still on the
    old per-domain mechanism -- was converted to the generic tools) --
    see :func:`_set_status_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 120, DEC 38efdb66 item 2).**
    ``language`` (the caller's already-guarded value; default ``"en"``,
    byte-identical to the pre-i18n adapter) selects the variant file: the
    id is scanned for in ``dec_base_dir(language)``, the lock is the
    variant's own (``dec_lock(dec_lock_key(id_, language))``), and only that one file is
    written -- the EN document (bytes, ``updated``, cache entry) stays
    untouched, and the unchanged-status no-op compares against the
    variant's own current status.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("dec", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="dec", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = DecFrontmatter(**fm_data)
        write_dec_file(path, new_frontmatter, raw_body)
        read_dec(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_feat(id_: str, status: str) -> FeatFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the feature identified by ``id_``.

    Mirrors :func:`_set_status_dec`'s shape (same ``feat_lock``,
    ``load_by_id``, ``write_feat_file``, ``FeatNotFoundError``) -- see
    :func:`_set_status_req` for the full semantics -- with the same
    feat-only divergence ``_update_feat`` (in ``update.py``) documents:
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("feat", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="feat", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = FeatFrontmatter(**fm_data)
        write_feat_file(path, new_frontmatter, raw_body)
        read_feat(path)  # warm the clean cache (feat-107-doc-cache Phase 4, REQ-003)
        read_feat_dirty(path)  # warm the dirty cache too (feat-187-list-feat-timeout, Task 110.130)
    return new_frontmatter


def _set_status_sop(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> SopFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the SOP identified by ``id_``.

    Verbatim-shape port of :func:`_set_status_dec` (same ``sop_lock``,
    ``load_by_id``, ``write_sop_file``, ``SopNotFoundError``; ``sop`` is the
    first domain built dispatch-only from day one per DEC 36905d5b, so there
    was never a per-domain ``set_status_sop`` tool to port -- this adapter
    was written directly in this shape) -- see :func:`_set_status_req` for
    the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sop_base_dir(language)``, the lock is the
    variant's own (``sop_lock(sop_lock_key(id_, language))``), and only that one file is written,
    the unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("sop", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="sop", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SopFrontmatter(**fm_data)
        write_sop_file(path, new_frontmatter, raw_body)
        read_sop(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_vcr(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> VcrFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the verification case record identified by ``id_``.

    Mirrors :func:`_set_status_dec`'s shape (same ``vcr_lock``,
    ``load_by_id``, ``write_vcr_file``, ``VcrNotFoundError``) -- see
    :func:`_set_status_req` for the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``vcr_base_dir(language)``, the lock is the
    variant's own (``vcr_lock(vcr_lock_key(id_, language))``), and only that one file is written,
    the unchanged-status no-op compares against the variant's own current status -- the EN document
    (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("vcr", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="vcr", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = VcrFrontmatter(**fm_data)
        write_vcr_file(path, new_frontmatter, raw_body)
        read_vcr(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_sysrs(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> SysrsFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the System Requirements Specification identified by ``id_``.

    Verbatim-shape port of :func:`_set_status_sop` (same ``sysrs_lock``,
    ``load_by_id``, ``write_sysrs_file``, ``SysrsNotFoundError``; ``sysrs``
    is dispatch-only from day one per DEC 36905d5b, so this adapter was
    written directly in this shape) -- see :func:`_set_status_req` for
    the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sysrs_base_dir(language)``, the lock is the
    variant's own (``sysrs_lock(sysrs_lock_key(id_, language))``), and only that one file is
    written, the unchanged-status no-op compares against the variant's own current status -- the EN
    document (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("sysrs", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="sysrs", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SysrsFrontmatter(**fm_data)
        write_sysrs_file(path, new_frontmatter, raw_body)
        read_sysrs(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_txt(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> TxtFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the free-form text document identified by ``id_``.

    Mirrors :func:`_set_status_sysrs`'s shape (same ``txt_lock``,
    ``load_by_id``, ``write_txt_file``, ``TxtNotFoundError``; ``txt`` is
    dispatch-only from day one per DEC 36905d5b, so this adapter was
    written directly in this shape) -- see :func:`_set_status_req` for
    the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``txt_base_dir(language)``, the lock is the
    variant's own (``txt_lock(txt_lock_key(id_, language))``), and only that one file is
    written, the unchanged-status no-op compares against the variant's own current status -- the EN
    document (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    The allowed-status set is language-invariant (``status`` is a closed
    vocabulary value, never translated, REQ-010).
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("txt", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="txt", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = TxtFrontmatter(**fm_data)
        write_txt_file(path, new_frontmatter, raw_body)
        read_txt(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_set(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> SetFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the set document identified by ``id_``.

    Mirrors :func:`_set_status_sysrs`'s shape (same ``set_lock``,
    ``load_by_id``, ``write_set_file``, ``SetNotFoundError``; ``set`` is
    dispatch-only from day one per DEC 36905d5b, so this adapter was
    written directly in this shape) -- see :func:`_set_status_req` for
    the full semantics.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``set_base_dir(language)``, the lock is the
    variant's own (``set_lock(set_lock_key(id_, language))``), and only that one file is
    written, the unchanged-status no-op compares against the variant's own current status -- the EN
    document (bytes, ``updated``, cache entry) is never touched by a non-default ``language`` call.
    The allowed-status set is language-invariant (``status`` is a closed
    vocabulary value, never translated, REQ-010).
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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("set", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result
        raw_body = frontmatter.loads(path.read_text(encoding="utf-8")).content  # type: ignore[union-attr]

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="set", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SetFrontmatter(**fm_data)
        write_set_file(path, new_frontmatter, raw_body)
        read_set(path)  # warm the cache (feat-107-doc-cache Phase 4, REQ-003)
    return new_frontmatter


def _set_status_svg(
    id_: str, status: str, language: str = DEFAULT_LANGUAGE
) -> SvgFrontmatter | ParseFailureResult | InvalidStatusTransitionResult:
    """Replace the status of the ``svg`` document identified by ``id_`` (feat-275-svg Task 140.100).

    The shape of :func:`_set_status_set` (same lock, ``load_by_id``, ``ParseFailureResult``
    channel, no-op comparison, state-machine check and cache warming; see
    :func:`_set_status_req` for the full semantics), with the one difference the ``svg`` format
    forces: the frontmatter is not a leading YAML block but the specmgr ``metadata`` block, so the
    stored file is re-read and split into its block and its body, the body is composed with the
    new frontmatter in the canonical block and the complete text is validated in full
    (``svg.tools._write.recompose_stored``, REQ-005), and only then is the file replaced
    atomically (``write_svg_file``). The body stays byte-identical (REQ-005 P2, ACC-011); a block
    another tool rewrote, moved or pretty-printed becomes canonical on this write. On any failure
    nothing is written.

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
        if existing.frontmatter.status == status:
            return existing.frontmatter
        transition_result = check_status_transition("svg", existing.frontmatter.status, status)
        if transition_result is not None:
            return transition_result

        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["status"] = status
        fm_data["updated"] = now
        with wrap_tool_errors(domain="svg", tool="set_status", channel=FRONTMATTER_CHANNEL):
            new_frontmatter = SvgFrontmatter(**fm_data)
        # the exact block, before the stored file is read for the rewrite (Task 250.110)
        check_block_size(new_frontmatter, _SVG_BLOCK_SIZE_FIX)
        with wrap_tool_errors(domain="svg", tool="set_status", channel=FRONTMATTER_CHANNEL):
            text = recompose_stored(path, new_frontmatter, id_)
        if isinstance(text, ParseFailureResult):
            return text
        write_svg_file(path, text)
        read_svg(path)  # warm the cache with this write's own validated content
    return new_frontmatter


#: Dispatch table mapping the ``type`` value to its private adapter.
_ADAPTERS: dict[str, Callable[[str, str], _SetStatusFrontmatter]] = {
    "req": _set_status_req,
    "uc": _set_status_uc,
    "tsk": _set_status_tsk,
    "qa": _set_status_qa,
    "prb": _set_status_prb,
    "gol": _set_status_gol,
    "rsk": _set_status_rsk,
    "dec": _set_status_dec,
    "sop": _set_status_sop,
    "feat": _set_status_feat,
    "vcr": _set_status_vcr,
    "sysrs": _set_status_sysrs,
    "txt": _set_status_txt,
    "set": _set_status_set,
    "svg": _set_status_svg,
}

assert set(_ADAPTERS) == set(ALL_DOMAINS), (
    "_ADAPTERS keys drifted from the shared general.tools._domains.ALL_DOMAINS source -- add or "
    "remove the domain in both places (feat-125-domain-lists, REQ-006)"
)

#: The adapters that honor a non-default ``language`` (feat-197-i18n Phases 120/125: every whole-body
#: domain except ``feat``). Called with the language as the last positional
#: argument, only for a non-default language -- the default language always goes through
#: :data:`_ADAPTERS` unchanged.
_LANGUAGE_ADAPTERS: dict[str, Callable[[str, str, str], _SetStatusFrontmatter]] = {
    "req": _set_status_req,
    "uc": _set_status_uc,
    "tsk": _set_status_tsk,
    "qa": _set_status_qa,
    "prb": _set_status_prb,
    "gol": _set_status_gol,
    "rsk": _set_status_rsk,
    "dec": _set_status_dec,
    "sop": _set_status_sop,
    "vcr": _set_status_vcr,
    "sysrs": _set_status_sysrs,
    "txt": _set_status_txt,
    "set": _set_status_set,
    "svg": _set_status_svg,
}

assert set(_LANGUAGE_ADAPTERS) == set(LANGUAGE_AWARE_DOMAINS), (
    "_LANGUAGE_ADAPTERS keys drifted from general.tools._language_guard.LANGUAGE_AWARE_DOMAINS -- the guard "
    "and the dispatch must agree on which domains honor a non-default language (feat-197-i18n Phase 120)"
)


@mcp.tool(
    name="set_status",
    title="Set document status",
    description=(
        "Replace the status of an existing document across every domain (`type` is one of "
        f"{', '.join(ALL_DOMAINS)}), also bumping `updated` (the whole-body domains) and leaving the "
        "body untouched (for `svg` only the specmgr metadata block is rewritten, in its canonical form, and "
        "the SVG body stays byte-identical). When `status` already equals the "
        "document's current status, this is a no-op -- no write, no `updated` bump -- and still "
        "returns the same value shape a changed-status call would (issue #109). The new `status` "
        "must be one of the domain's own closed vocabulary values (see the domain's "
        "`XFrontmatter.status` field); an out-of-vocabulary `status` does NOT raise -- it returns a "
        "structured, non-raising `InvalidStatusResult` ({valid: false, type, status, allowed_values, "
        "message}) instead, so the allowed-values detail survives MCP clients that truncate error "
        "content. A document that exists "
        "but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of "
        "raising the domain's not-found error (a truly-absent id still raises, and the "
        "out-of-vocabulary-status `InvalidStatusResult` check above still runs first, "
        "pre-lock/pre-load) -- its `error` text is byte-identical to the domain's `list_<d>` "
        "failed row's `error` for the same file (identical field path and cause, including the "
        "trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c; DEC "
        "b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 "
        "non-raising-structured-result workaround chain). Neither `create_*` nor "
        "the generic `update` tool accepts a `status` argument at all -- this is the sole "
        "status-change entry point. An invalid `id` (path-injection attempt or wrong format "
        "for `type`) is a `ValueError` raised before any file access. Returns the updated "
        "frontmatter only (no body) on success; use the "
        "corresponding `get_<d>` tool to fetch the full document afterward. "
        "The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to "
        "act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly "
        "the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = "
        "that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan "
        "of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp "
        "stay untouched. "
        "Every whole-body type except `feat` supports a non-default language; for `feat` "
        "(always English) a non-default `language` raises a `ValueError`, as does a malformed "
        "`language` or one with no packaged heading-mapping table -- all raised before any file "
        "access. "
        "Per-domain status state machine (feat-108-fsm, GitHub issue #108, DEC "
        "a79608e4-88cd-498f-8ca1-445df4d04f92): each whole-body domain's own `_STATUS_TRANSITIONS` "
        "table (current status -> allowed target statuses, defined next to the domain's own "
        "`_ALLOWED_STATUSES` in its frontmatter module) is enforced post-load/pre-write, immediately "
        "after the unchanged-status no-op comparison and before any write: a transition the machine "
        "does not allow returns a non-raising `InvalidStatusTransitionResult` (`{valid: false, type, "
        "from_status, to_status, allowed_values, message}`) instead of writing -- `allowed_values` "
        "are the targets allowed FROM THE CURRENT STATE, sorted, never the domain's full flat "
        "vocabulary, and an empty `allowed_values` marks a terminal current state, whose message "
        "reads `... Status '{from_status}' is terminal (no outgoing transitions).` -- and nothing is "
        "persisted (the `updated` timestamp is not bumped). This is the tool's second, post-load "
        "error surface, distinct from the pre-dispatch/pre-load out-of-vocabulary "
        "`InvalidStatusResult` above (case 2 of the DEC 519d1206-4d2a-4500-9046-6db635209996 "
        "non-raising-structured-result chain, still running first, unchanged): the transition check "
        "is case 6 of the same chain, so the current-state-relative detail survives MCP clients that "
        "truncate error content."
    ),
)
def set_status(
    id: str,
    type: WholeBodyType,
    status: str,
    language: str = DEFAULT_LANGUAGE,
) -> _SetStatusFrontmatter | InvalidStatusResult:
    """Replace the status of an existing document, across every domain.

           Cross-domain generic for every document type
           (``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/``feat``/
           ``vcr``/``sysrs``/``txt``/``set``/``svg``);
           dispatches on ``type`` to the domain's own ported adapter (same lock,
           same id resolution, same body handling, same domain not-found error).

           For the whole-body domains the existing file's frontmatter is
           carried over with every field preserved except ``status`` (replaced)
           and ``updated`` (bumped to the current date+time timestamp, via
           ``general.tools._timestamps.now_timestamp()``); the
           body is never touched -- its raw, on-disk markdown (not a render of
           the parsed model) is re-read and re-persisted verbatim.

           No-op on an unchanged status (issue #109): when the requested
           ``status`` already equals the document's current on-disk status,
           nothing is written and ``updated`` is not bumped -- the already-loaded
           value is returned as-is. This is a success, not an error, and returns
           the exact same value shape a changed-status call would (the domain's
           own ``XFrontmatter``).

           The new ``status`` must be in the domain's own closed vocabulary: the
           frontmatter is reconstructed through the domain's own
           ``XFrontmatter`` constructor, so the domain's own validator enforces
           its set. Where that set lives is documented per domain -- see each
           ``XFrontmatter.status`` field (each whole-body domain's own
           ``models/<v>/frontmatter.py``) rather than any list in this docstring.

           Safety (REQ-009, feat-38-39-41-43-44 Phase 4, mirroring ``delete``'s
           own REQ-003): ``id`` is validated via ``_path_safety.validate_id`` (no
           ``/``, no ``\\``, no ``..``, plus the dispatched domain's own format --
           canonical lowercase-hex UUID for every domain other than ``feat``,
           ``feat-NNN-slug`` for ``feat``) **before** any filesystem
           access, so a path-injection attempt or a wrong-format id is a
           ``ValueError`` raised before dispatch. Each adapter additionally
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
           status:
               The new status. Must be one of the dispatched domain's own
               accepted values (see its ``XFrontmatter.status`` field).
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
                (``feat`` is always English: a non-default language for it
                raises a ``ValueError``).

            Returns
            -------
        ReqFrontmatter | UcFrontmatter | TskFrontmatter | QaFrontmatter | PrbFrontmatter |
        GolFrontmatter | RskFrontmatter | DecFrontmatter | FeatFrontmatter | SopFrontmatter |
    VcrFrontmatter | SysrsFrontmatter | TxtFrontmatter | SetFrontmatter | SvgFrontmatter |
    InvalidStatusResult | ParseFailureResult | InvalidStatusTransitionResult
            On success, the updated document's frontmatter only (no body) of the
             dispatched domain type. Use the corresponding ``get_<d>`` tool to
             fetch the full document afterward. When the requested
           target status already equals the document's current status, the same
           value shape is returned unchanged, with no write and no ``updated``
           bump (issue #109's no-op case). When ``status`` is not in the
           dispatched domain's closed vocabulary, returns an
           :class:`~biz.dfch.specmgr.general.models.InvalidStatusResult` instead
           (DEC b399f1ce-ed42-4929-b01c-7a57d18e8014) -- see the Raises section
           below for why this one case no longer raises. When the target
           ``id``'s only matching on-disk file fails to parse (the whole-body
           domains), a non-raising
           :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
           (``error``/``path``/``id``) is returned instead of the domain's
           not-found error -- ``error`` is byte-identical to the domain's
           ``list_<d>`` failed row's ``error`` for the same file (identical
           field path and cause, including the trailing pydantic documentation
           line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- with a truly-absent
           id still raising the domain's own not-found error
            (feat-170-update-edit-parse-failure, GitHub issue
            #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of the DEC
            519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
            workaround chain). For the whole-body domains, a transition the
            dispatched domain's own ``_STATUS_TRANSITIONS`` state machine does not
            allow (checked post-load, pre-write, immediately after the no-op
            comparison) returns a non-raising
            :class:`~biz.dfch.specmgr.general.models.InvalidStatusTransitionResult`
            (``allowed_values`` are the targets allowed from the document's current
            state, sorted; an empty list marks a terminal current state) instead of
        writing -- case 6 of the same chain (feat-108-fsm, GitHub issue #108,
        DEC a79608e4-88cd-498f-8ca1-445df4d04f92; see the module docstring).
        The rollout is complete as of Phase 120 (every whole-body domain's
        own table has landed and is enforced).

           Raises
           ------
            ValueError
                ``id`` is a path-injection attempt or not in the dispatched
                domain's own format (raised before any filesystem access; nothing
                is written). Also raised, before any filesystem access, for a
                malformed ``language`` (not an ISO 639-1-shaped lowercase two-letter
                code), a non-default ``language`` with ``type`` ``feat`` (always
                English), or a non-default ``language`` without a packaged
                heading-mapping table. For ``type`` ``svg``, also raised when the
                new frontmatter would make the specmgr block exceed 64 KiB
                (after the lookup, before the rewrite; nothing is written).
            pydantic.ValidationError
                Does **not** raise for an out-of-vocabulary ``status`` -- that
                one case is pre-checked before dispatch (see Returns above) and
                returns an ``InvalidStatusResult`` instead (DEC
                b399f1ce-ed42-4929-b01c-7a57d18e8014), a deliberate, narrow
                exception to this tool's otherwise raise-based contract. No
                other path in this function still raises
                ``pydantic.ValidationError``: every other frontmatter field
                carried into the domain's ``XFrontmatter`` reconstruction is
                either preserved unchanged from the existing, already-valid
                document or (``updated``) a well-formed timestamp generated
                internally, so nothing else in the reconstructed model can fail
                validation in practice.
            ReqNotFoundError / UcNotFoundError / TskNotFoundError / QaNotFoundError /
            PrbNotFoundError / GolNotFoundError / RskNotFoundError / DecNotFoundError /
            FeatNotFoundError / SopNotFoundError / VcrNotFoundError / SysrsNotFoundError /
            TxtNotFoundError / SetNotFoundError / SvgNotFoundError
                The target id is truly absent (no file on disk matches it at all)
                -- the domain's own not-found error, unchanged from the per-domain
                tools. An existing-but-broken document returns the non-raising
                ``ParseFailureResult`` instead (see Returns).
    """
    # REQ-009: validate before any filesystem access (injection prevention).
    validate_id(type, id)

    # feat-197-i18n Phase 120: shape + support + table guard, still before any filesystem access.
    guard_language(type, language)

    # DEC b399f1ce-ed42-4929-b01c-7a57d18e8014: pre-check status before any domain lock/file I/O.
    invalid_status_result = _check_status_allowed(type, status)
    if invalid_status_result is not None:
        return invalid_status_result

    # feat-275-svg Task 250.110: the svg block-size guard of set_classification, before any file
    # access (the stored classification is unknown here; the adapter checks the exact block again).
    if type == SVG_TYPE_NAME:
        check_block_size(provisional_frontmatter(id, status, None), _SVG_BLOCK_SIZE_FIX)

    if language == DEFAULT_LANGUAGE:
        result = _ADAPTERS[type](id, status)
    else:
        result = _LANGUAGE_ADAPTERS[type](id, status, language)
    return result
