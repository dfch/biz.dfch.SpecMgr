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

"""``@mcp.tool()`` wrapper: edit (feat-159-edit, GitHub issue #159).

The generic, cross-domain, surgical exact-match string-replacement tool for
the frontmatter-stripped body of the whole-body document types
(``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/
``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``). It dispatches on the explicit ``type``
parameter to a private per-domain adapter (``_edit_<d>``), each mirroring
the generic ``update`` tool's own adapter shape (same domain lock, same
``load_by_id``, same frontmatter carry-over with only ``updated`` bumped,
same verbatim persistence via the domain's own ``write_<d>_file``, same
domain ``XNotFoundError``, same doc-cache warm) with a different in-lock
sequence: the domain lock is held **across the entire read -> match ->
validate -> write**, because the match runs against *on-disk* content
(unlike ``update``'s whole-body mode, which validates client-supplied
content before taking the lock) -- reading the body outside the lock would
be a TOCTOU race.

``feat`` is the one domain whose adapter (``_edit_feat``) diverges from
every other domain's identical shape in how it resolves ``id``: via
``feat.tools._paths``'s bespoke folder-per-document shortcut, not a
file-per-document directory scan (see
``.specmgr/feat/feat-31-feature/README.md`` Design Notes, "Addressing").

The ``svg`` adapter (``_edit_svg``, feat-275-svg Task 150.110) has the shape of
every UUID domain's adapter, but the body it matches against is the SVG file
without the specmgr ``metadata`` block (the text ``get_svg(raw=True)``
returns), so ``old_str`` never matches inside the block (``old_str=
'id="specmgr"'`` finds no match); stage 2 removes one block the replacement
may have brought in unread (feat-275 REQ-012), composes the edited body with
the carried-over frontmatter in the canonical block and validates the complete
text in full (a result without a root ``title`` is a ``ValidateResult``), and
only then is the file replaced atomically (feat-275 REQ-005, REQ-015,
ACC-010).

The signature and the stage-1 runtime error strings mirror the OpenCode
``edit`` tool (parity pinned to opencode dev commit
``236cfcbbc31530fde6a9e65318703f40adad8455``,
``packages/opencode/src/tool/edit.ts`` ``replace()``; see the feature
README's Design Notes): the exact-match semantics, the optional
``replace_all`` flag, and the four verbatim stage-1 messages (the
identical-input guard, the empty-``old_str`` guard -- OC's ``write``
reference adapted to specmgr's ``update`` --, the not-found message, and
the multiple-matches message). OC's 9-stage fuzzy matcher chain -- and its
``isDisproportionateMatch`` refusal guard, which exists only to police
those fuzzy stages -- is deliberately not replicated: this tool is
exact-match only.

**2-fold contract (REQ-003).** The edited document is written to disk only
if both stages pass: stage 1 (match) counts exact ``old_str`` occurrences
in the on-disk body -- zero -> the OC not-found ``ValueError``, more than
one without ``replace_all`` -> the OC multiple-matches ``ValueError`` --
then stage 2 validates the *edited* body as a whole document via
``<Domain>.from_text(format_text(edited))`` under ``wrap_tool_errors``.
The disk write via ``write_<d>_file`` happens strictly after stage 2
succeeds; on any failure (either stage) nothing is written and the file is
byte-unchanged.

**Stage-1 errors are plain ``ValueError``s (REQ-002/REQ-008, D3).** The
four stage-1 failures (identical input, empty ``old_str``, not found,
multiple matches) each raise a plain ``ValueError`` carrying the OC message
verbatim with **no** ``domain tool (channel)`` wrap prefix -- they are
client-controlled-input guards (the ``update`` tool's coordinate-guard
precedent), not document-structure failures; ``wrap_tool_errors`` applies
to stage 2 only, exactly as in ``update``. The two match-stage strings,
quoted verbatim from the pinned commit (parity targets the *runtime*
strings -- OC's own tool description text promises different messages that
its runtime never throws)::

    Could not find oldString in the file. It must match exactly, including whitespace, indentation, and line endings.
    Found multiple matches for oldString. Provide more surrounding context to make the match unique.

**Byte-exact matching (REQ-009, D2).** Matching is pure byte-exact over
the frontmatter-stripped body text the shared ``body_text`` helper returns
(the same text ``get_<d>(id, raw=True)`` returns): no line-ending
normalization (OC's file-dominant-EOL conversion is deliberately not
replicated -- an ``old_str`` containing a ``\\n`` will not match a CRLF
body), no BOM handling (UTF-8, like every other tool), no fuzzy/regex
fallback. ``replace_all`` rewrites every exact occurrence; an empty
``new_str`` (a pure deletion, REQ-001, D1) is legal iff stage 2 validates
the result.

**Explicit type check (REQ-004, D4).** Unlike ``update``/``delete``/
``set_classification`` -- whose dispatch-table lookup raises a
``KeyError`` for an unknown ``type`` -- the public :func:`edit` raises an
explicit ``ValueError`` for an unknown ``type`` before dispatch, following
the generic ``validate`` tool's own precedent (DEC
078bf395-0a5f-4afd-84f6-b7a2191a00e6).

**Persistence (REQ-006).** On success the existing frontmatter is carried
over with only ``updated`` bumped (via ``now_timestamp()``), the edited
body is persisted verbatim via the domain's own ``write_<d>_file`` (no
mdformat reformat on write -- ``format_text`` is applied during validation
only, exactly like ``update``; "verbatim" is additionally modulo the
python-frontmatter ``YAMLHandler``'s trailing-whitespace strip on
serialization, the inherited ``_write.py`` caveat identical to
``update``), the domain doc cache is warmed via the domain's own
``read_<d>`` (the feat-107-doc-cache precedent), and the updated
frontmatter only is returned (no body).

**Non-raising failure channels (feat-170-update-edit-parse-failure, GitHub
issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of the DEC
519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
workaround chain).** Two failures now return a structured result instead
of raising, with nothing written in either case. (1) On a target ``id``
whose only matching on-disk file fails to parse, every adapter returns the
non-raising :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
(``error``/``path``/``id``) instead of raising the domain's own
``XNotFoundError``: the adapter catches the ``load_by_id`` failure (inside
the domain lock, before the match stage ever runs), probes the domain's
existing parse-failure lookup (:func:`general.tools._doc_paths.
find_parse_failure` for every whole-body domain except ``feat``, called with the domain's
own cache-backed ``read_<d>`` as ``read_fn``;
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
unchanged. (2) A stage-2 content-validation failure on the *edited* body
returns the non-raising :class:`~biz.dfch.specmgr.general.models.
ValidateResult` (``valid=False``, ``errors=[...]``) instead of raising
``AssertionError``/``pydantic.ValidationError`` -- the single
``errors[].message`` is the enriched exception text capped exactly as the
generic ``validate`` tool caps it (300 chars via
:func:`models.md._markdown.snippet`, feat-110), mirroring ``validate``
exactly (the shared ``_CAUGHT_EXCEPTIONS`` tuple defined in
:mod:`~biz.dfch.specmgr.general.models.validate_result` and re-exported by
``general.tools.validate``). Stage-1's OC-parity ``ValueError``s (identical input, empty
``old_str``, not found, multiple matches) and every pre-dispatch
caller-usage ``ValueError`` (invalid ``id`` shape, unknown ``type``)
are never caught and still raise exactly as before.

**Safety (REQ-005).** The public :func:`edit` validates ``id`` via
``_path_safety.validate_id`` before any filesystem access (a
``ValueError`` before any file access -- mirroring the generic ``update``
tool's own guard), and every adapter confines the resolved path to the
domain's own base directory with ``_path_safety.assert_within`` after
``load_by_id``, inside the domain lock.

OC's read-before-edit enforcement is a *client* session-state convention
in OC; no server-side counterpart is replicated (nothing is enforced
here), and the tool description instead documents the convention to read
the current body via ``get_<d>(id, raw=True)`` before editing.

The parameter is intentionally named ``type`` (it matches the frontmatter
field vocabulary the client already knows); no enabled ruff rule objects
to the builtin shadow. The union return type is annotation-only -- the
MCP input schema is built from the parameters, and the SDK serializes
whichever concrete frontmatter model is returned.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal, TypeAlias

from ...dec.models.v1 import DecFrontmatter, parse_dec_body
from ...dec.tools._io import load_by_id as load_dec_by_id
from ...dec.tools._io import read_dec
from ...dec.tools._lock import dec_lock, dec_lock_key
from ...dec.tools._paths import DecNotFoundError, dec_base_dir
from ...dec.tools._write import write_dec_file
from ...feat.models.v1 import FeatFrontmatter, Feature
from ...feat.tools._cache import read_feat
from ...feat.tools._io import load_by_id as load_feat_by_id
from ...feat.tools._lock import feat_lock
from ...feat.tools._paths import FeatNotFoundError, feat_base_dir, find_feat_parse_failure
from ...feat.tools._write import write_feat_file
from ...gol.models.v1 import GolFrontmatter, parse_gol_body
from ...gol.tools._io import load_by_id as load_gol_by_id
from ...gol.tools._io import read_gol
from ...gol.tools._lock import gol_lock, gol_lock_key
from ...gol.tools._paths import GolNotFoundError, gol_base_dir
from ...gol.tools._write import write_gol_file
from ...models.md._errors import BODY_CHANNEL, wrap_tool_errors
from ...models.md._markdown import format_text, snippet
from ...prb.models.v1 import PrbFrontmatter, parse_prb_body
from ...prb.tools._io import load_by_id as load_prb_by_id
from ...prb.tools._io import read_prb
from ...prb.tools._lock import prb_lock, prb_lock_key
from ...prb.tools._paths import PrbNotFoundError, prb_base_dir
from ...prb.tools._write import write_prb_file
from ...qa.models.v2 import QaFrontmatter, parse_qa_body
from ...qa.tools._io import load_by_id as load_qa_by_id
from ...qa.tools._io import read_qa
from ...qa.tools._lock import qa_lock, qa_lock_key
from ...qa.tools._paths import QaNotFoundError, qa_base_dir
from ...qa.tools._write import write_qa_file
from ...req.models.v1 import ReqFrontmatter, parse_req_body
from ...req.tools._io import load_by_id as load_req_by_id
from ...req.tools._io import read_req
from ...req.tools._lock import req_lock, req_lock_key
from ...req.tools._paths import ReqNotFoundError, req_base_dir
from ...req.tools._write import write_req_file
from ...rsk.models.v1 import RskFrontmatter, parse_rsk_body
from ...rsk.tools._io import load_by_id as load_rsk_by_id
from ...rsk.tools._io import read_rsk
from ...rsk.tools._lock import rsk_lock, rsk_lock_key
from ...rsk.tools._paths import RskNotFoundError, rsk_base_dir
from ...rsk.tools._write import write_rsk_file
from ...server import mcp
from ...sop.models.v1 import SopFrontmatter, parse_sop_body
from ...sop.tools._io import load_by_id as load_sop_by_id
from ...sop.tools._io import read_sop
from ...sop.tools._lock import sop_lock, sop_lock_key
from ...sop.tools._paths import SopNotFoundError, sop_base_dir
from ...sop.tools._write import write_sop_file
from ...sysrs.models.v1 import SysrsFrontmatter, parse_sysrs_body
from ...sysrs.tools._io import load_by_id as load_sysrs_by_id
from ...sysrs.tools._io import read_sysrs
from ...sysrs.tools._lock import sysrs_lock, sysrs_lock_key
from ...sysrs.tools._paths import SysrsNotFoundError, sysrs_base_dir
from ...sysrs.tools._write import write_sysrs_file
from ...svg.models.v1 import SvgFrontmatter
from ...svg.models.v1._block import discard_block
from ...svg.tools._io import load_by_id as load_svg_by_id
from ...svg.tools._io import read_svg
from ...svg.tools._lock import svg_lock, svg_lock_key
from ...svg.tools._paths import SVG_SUFFIX, SvgNotFoundError, svg_base_dir
from ...svg.tools._write import compose_body, stored_body, write_svg_file
from ...tsk.models.v1 import TskFrontmatter, parse_tsk_body
from ...tsk.tools._io import load_by_id as load_tsk_by_id
from ...tsk.tools._io import read_tsk
from ...tsk.tools._lock import tsk_lock, tsk_lock_key
from ...tsk.tools._paths import TskNotFoundError, tsk_base_dir
from ...tsk.tools._write import write_tsk_file
from ...txt.models.v1 import TxtFrontmatter, parse_txt_body
from ...txt.tools._io import load_by_id as load_txt_by_id
from ...txt.tools._io import read_txt
from ...txt.tools._lock import txt_lock, txt_lock_key
from ...txt.tools._paths import TxtNotFoundError, txt_base_dir
from ...txt.tools._write import write_txt_file
from ...set.models.v1 import SetFrontmatter, parse_set_body
from ...set.tools._io import load_by_id as load_set_by_id
from ...set.tools._io import read_set
from ...set.tools._lock import set_lock, set_lock_key
from ...set.tools._paths import SetNotFoundError, set_base_dir
from ...set.tools._write import write_set_file
from ...uc.models.v2 import UcFrontmatter, parse_uc_body
from ...uc.tools._io import load_by_id as load_uc_by_id
from ...uc.tools._io import read_uc
from ...uc.tools._lock import uc_lock, uc_lock_key
from ...uc.tools._paths import UcNotFoundError, uc_base_dir
from ...uc.tools._write import write_uc_file
from ...vcr.models.v1 import VcrFrontmatter, parse_vcr_body
from ...vcr.tools._io import load_by_id as load_vcr_by_id
from ...vcr.tools._io import read_vcr
from ...vcr.tools._lock import vcr_lock, vcr_lock_key
from ...vcr.tools._paths import VcrNotFoundError, vcr_base_dir
from ...vcr.tools._write import write_vcr_file
from ..models import ParseFailureResult, ValidateResult, ValidationErrorEntry
from ._doc_paths import find_parse_failure
from ._domains import integrated_domains, reject_pending_domain
from ._language_guard import LANGUAGE_AWARE_DOMAINS, guard_language
from ._path_safety import DEFAULT_LANGUAGE, assert_within, validate_id
from ._splice import body_text
from ._timestamps import now_timestamp
from .validate import _CAUGHT_EXCEPTIONS, _MAX_VALIDATE_ERROR_CHARS

__all__ = ["edit"]

#: The generic tool's return union -- annotation-only (see module docstring).
_EditFrontmatter = (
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
    | ValidateResult
)


def _match_and_replace(body: str, old_str: str, new_str: str, replace_all: bool) -> str:
    """Stage 1 of the 2-fold edit contract: byte-exact match and replace (REQ-009, D2).

    Domain-agnostic: the per-domain ``_edit_<d>`` adapters call this on the
    on-disk body text (:func:`body_text`'s result -- the same text
    ``get_<d>(id, raw=True)`` returns) and stage-2-validate, persist, and
    cache-warm the returned edited body themselves.

    Counts exact ``old_str`` occurrences in ``body``: zero occurrences
    raises the OC not-found ``ValueError`` verbatim (REQ-002, the pinned
    string quoted in the module docstring); more than one occurrence
    without ``replace_all`` raises the OC multiple-matches ``ValueError``
    verbatim. Matching is pure byte-exact -- no line-ending normalization
    (an ``old_str`` containing a ``\\n`` will not match a CRLF body), no
    BOM handling, no fuzzy/regex fallback. A successful match is applied
    via ``str.replace`` (``count=1`` for the single rewrite, no ``count``
    for ``replace_all``); an empty ``new_str`` (a pure deletion, REQ-001)
    is legal here -- its validity is stage 2's job. The raised
    ``ValueError``s are plain, with no ``domain tool (channel)`` wrap
    prefix (D3).

    Parameters
    ----------
    body:
        The current frontmatter-stripped on-disk body text.
    old_str:
        The exact text to find (byte-exact; never empty -- the public
        :func:`edit` guard rejects an empty ``old_str`` before dispatch).
    new_str:
        The replacement text; the empty string deletes the match(es).
    replace_all:
        ``True``: rewrite every exact occurrence. ``False``: the match must
        be unique (exactly one occurrence), else the multiple-matches
        error.

    Returns
    -------
    str
        The edited body text (one replacement applied, or all of them when
        ``replace_all``).

    Raises
    ------
    ValueError
        ``old_str`` is not found at all, or is found more than once while
        ``replace_all`` is ``False`` -- the OC message verbatim, plain (no
        wrap prefix), nothing written.
    """
    assert isinstance(body, str), type(body)
    assert isinstance(old_str, str), type(old_str)
    assert isinstance(new_str, str), type(new_str)
    assert isinstance(replace_all, bool), type(replace_all)

    count = body.count(old_str)
    if count == 0:
        raise ValueError(
            "Could not find oldString in the file. It must match exactly, including whitespace, "
            "indentation, and line endings."
        )
    if count > 1 and not replace_all:
        raise ValueError(
            "Found multiple matches for oldString. Provide more surrounding context to make the match unique."
        )
    result = body.replace(old_str, new_str) if replace_all else body.replace(old_str, new_str, 1)
    return result


def _edit_req(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> ReqFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the requirement identified by ``id_``.

    Mirror of the generic ``update`` tool's own ``_update_req`` adapter
    shape (same ``req_lock``, ``load_by_id``, frontmatter carry-over with
    only ``updated`` bumped, ``write_req_file``, ``ReqNotFoundError``) with
    the edit-specific in-lock sequence (see the module docstring): the
    domain lock is held across the entire read -> match -> validate ->
    write, stage 1 is the domain-agnostic :func:`_match_and_replace` over
    :func:`body_text(path)`, and stage 2 validates the *edited* body as a
    whole document before the verbatim persist and the cache warm. Failure
    returns (see the module docstring): a target ``id`` whose only matching
    on-disk file fails to parse yields the non-raising ``ParseFailureResult``
    instead of ``ReqNotFoundError`` (a truly-absent id still raises), and a
    stage-2 content-validation failure of the edited body yields the
    non-raising ``ValidateResult(valid=False, ...)`` instead of
    ``AssertionError``/``pydantic.ValidationError``.

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``req_base_dir(language)``, the lock is the
    variant's own (``req_lock(req_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.req.models.v1.parse_req_body`), and only that one file
    is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
    non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="req", tool="edit", channel=BODY_CHANNEL):
                parse_req_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = ReqFrontmatter(**fm_data)
        write_req_file(path, new_frontmatter, edited)
        read_req(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_uc(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> UcFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the use case identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``uc_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_uc_file``,
    ``UcNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``uc_base_dir(language)``, the lock is the
    variant's own (``uc_lock(uc_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.uc.models.v2.parse_uc_body`), and only that one file is
    written -- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
    ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="uc", tool="edit", channel=BODY_CHANNEL):
                parse_uc_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = UcFrontmatter(**fm_data)
        write_uc_file(path, new_frontmatter, edited)
        read_uc(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_tsk(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> TskFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the task list identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``tsk_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_tsk_file``,
    ``TskNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``tsk_base_dir(language)``, the lock is the
    variant's own (``tsk_lock(tsk_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.tsk.models.v1.parse_tsk_body`), and only that one file
    is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
    non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="tsk", tool="edit", channel=BODY_CHANNEL):
                parse_tsk_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = TskFrontmatter(**fm_data)
        write_tsk_file(path, new_frontmatter, edited)
        read_tsk(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_qa(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> QaFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the QA document identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``qa_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_qa_file``,
    ``QaNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``qa_base_dir(language)``, the lock is the
    variant's own (``qa_lock(qa_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.qa.models.v2.parse_qa_body`), and only that one file is
    written -- the EN document (bytes, ``updated``, cache entry) is never touched by a non-default
    ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="qa", tool="edit", channel=BODY_CHANNEL):
                parse_qa_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = QaFrontmatter(**fm_data)
        write_qa_file(path, new_frontmatter, edited)
        read_qa(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_prb(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> PrbFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the problem statement identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``prb_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_prb_file``,
    ``PrbNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``prb_base_dir(language)``, the lock is the
    variant's own (``prb_lock(prb_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.prb.models.v1.parse_prb_body`), and only that one file
    is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
    non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="prb", tool="edit", channel=BODY_CHANNEL):
                parse_prb_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = PrbFrontmatter(**fm_data)
        write_prb_file(path, new_frontmatter, edited)
        read_prb(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_gol(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> GolFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the goal identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``gol_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_gol_file``,
    ``GolNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``gol_base_dir(language)``, the lock is the
    variant's own (``gol_lock(gol_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.gol.models.v1.parse_gol_body`), and only that one file
    is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
    non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="gol", tool="edit", channel=BODY_CHANNEL):
                parse_gol_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = GolFrontmatter(**fm_data)
        write_gol_file(path, new_frontmatter, edited)
        read_gol(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_rsk(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> RskFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the risk identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``rsk_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_rsk_file``,
    ``RskNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``rsk_base_dir(language)``, the lock is the
    variant's own (``rsk_lock(rsk_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.rsk.models.v1.parse_rsk_body`), and only that one file
    is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
    non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="rsk", tool="edit", channel=BODY_CHANNEL):
                parse_rsk_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = RskFrontmatter(**fm_data)
        write_rsk_file(path, new_frontmatter, edited)
        read_rsk(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_dec(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> DecFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the decision identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``dec_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_dec_file``,
    ``DecNotFoundError``).

    **Language variants (feat-197-i18n Phase 120, DEC 38efdb66 items 2/5).**
    ``language`` (the caller's already-guarded value; default ``"en"``,
    byte-identical to the pre-i18n adapter) selects the variant file: the
    id is scanned for in ``dec_base_dir(language)``, the lock is the
    variant's own (``dec_lock(dec_lock_key(id_, language))``), the stage-1 match runs
    against that variant's on-disk body, the stage-2 validation of the
    edited body goes through the variant's heading table
    (:func:`~biz.dfch.specmgr.dec.models.v1.parse_dec_body`), and only that
    one file is written -- the EN document stays untouched.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="dec", tool="edit", channel=BODY_CHANNEL):
                parse_dec_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = DecFrontmatter(**fm_data)
        write_dec_file(path, new_frontmatter, edited)
        read_dec(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_feat(
    id_: str, old_str: str, new_str: str, replace_all: bool
) -> FeatFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the feature identified by ``id_``.

    Mirror of :func:`_edit_dec`'s shape (same ``feat_lock``, ``load_by_id``,
    ``write_feat_file``, ``FeatNotFoundError``) with one feat-only
    divergence (see the module docstring): ``id_`` resolves via
    ``feat.tools._paths``'s bespoke folder-per-document shortcut (through
    ``load_by_id``/``feat_base_dir``), not a file-per-document directory scan.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="feat", tool="edit", channel=BODY_CHANNEL):
                Feature.from_text(format_text(edited))
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = FeatFrontmatter(**fm_data)
        write_feat_file(path, new_frontmatter, edited)
        read_feat(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_sop(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> SopFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the SOP identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``sop_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_sop_file``,
    ``SopNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sop_base_dir(language)``, the lock is the
    variant's own (``sop_lock(sop_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.sop.models.v1.parse_sop_body`), and only that one file
    is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
    non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="sop", tool="edit", channel=BODY_CHANNEL):
                parse_sop_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = SopFrontmatter(**fm_data)
        write_sop_file(path, new_frontmatter, edited)
        read_sop(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_vcr(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> VcrFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the verification case record identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``vcr_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_vcr_file``,
    ``VcrNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``vcr_base_dir(language)``, the lock is the
    variant's own (``vcr_lock(vcr_lock_key(id_, language))``), the stage-1 match runs against that
    variant's on-disk body, the stage-2 validation of the edited body goes through the variant's
    heading table (:func:`~biz.dfch.specmgr.vcr.models.v1.parse_vcr_body`), and only that one file
    is written -- the EN document (bytes, ``updated``, cache entry) is never touched by a
    non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="vcr", tool="edit", channel=BODY_CHANNEL):
                parse_vcr_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = VcrFrontmatter(**fm_data)
        write_vcr_file(path, new_frontmatter, edited)
        read_vcr(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_sysrs(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> SysrsFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the System Requirements Specification for ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``sysrs_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped,
    ``write_sysrs_file``, ``SysrsNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``sysrs_base_dir(language)``, the lock is the
    variant's own (``sysrs_lock(sysrs_lock_key(id_, language))``), the stage-1 match runs against
    that variant's on-disk body, the stage-2 validation of the edited body goes through the
    variant's heading table (:func:`~biz.dfch.specmgr.sysrs.models.v1.parse_sysrs_body`), and only
    that one file is written -- the EN document (bytes, ``updated``, cache entry) is never touched
    by a non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="sysrs", tool="edit", channel=BODY_CHANNEL):
                parse_sysrs_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = SysrsFrontmatter(**fm_data)
        write_sysrs_file(path, new_frontmatter, edited)
        read_sysrs(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_txt(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> TxtFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the free-form text document identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``txt_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_txt_file``,
    ``TxtNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``txt_base_dir(language)``, the lock is the
    variant's own (``txt_lock(txt_lock_key(id_, language))``), the stage-1 match runs against
    that variant's on-disk body, the stage-2 validation of the edited body goes through the
    variant's heading table (:func:`~biz.dfch.specmgr.txt.models.v1.parse_txt_body`), and only
    that one file is written -- the EN document (bytes, ``updated``, cache entry) is never touched
    by a non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="txt", tool="edit", channel=BODY_CHANNEL):
                parse_txt_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = TxtFrontmatter(**fm_data)
        write_txt_file(path, new_frontmatter, edited)
        read_txt(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_set(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> SetFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the set document identified by ``id_``.

    Mirror of :func:`_edit_req`'s shape (same ``set_lock``, ``load_by_id``,
    frontmatter carry-over with only ``updated`` bumped, ``write_set_file``,
    ``SetNotFoundError``).

    **Language variants (feat-197-i18n Phase 125, DEC 38efdb66 items 2/5).** ``language`` (the
    caller's already-guarded value; default ``"en"``, byte-identical to the pre-i18n adapter)
    selects the variant file: the id is scanned for in ``set_base_dir(language)``, the lock is the
    variant's own (``set_lock(set_lock_key(id_, language))``), the stage-1 match runs against
    that variant's on-disk body, the stage-2 validation of the edited body goes through the
    variant's heading table (:func:`~biz.dfch.specmgr.set.models.v1.parse_set_body`), and only
    that one file is written -- the EN document (bytes, ``updated``, cache entry) is never touched
    by a non-default ``language`` call.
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
        edited = _match_and_replace(body_text(path), old_str, new_str, replace_all)
        try:
            with wrap_tool_errors(domain="set", tool="edit", channel=BODY_CHANNEL):
                parse_set_body(edited, language=language)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        new_frontmatter = SetFrontmatter(**fm_data)
        write_set_file(path, new_frontmatter, edited)
        read_set(path)  # warm the cache (feat-107-doc-cache, REQ-006)
    return new_frontmatter


def _edit_svg(
    id_: str, old_str: str, new_str: str, replace_all: bool, language: str = DEFAULT_LANGUAGE
) -> SvgFrontmatter | ParseFailureResult | ValidateResult:
    """Surgically replace exact occurrences of ``old_str`` in the body of the ``svg`` document ``id_``.

    The shape of :func:`_edit_set` (same lock, ``load_by_id``, ``ParseFailureResult`` channel,
    stage-1 match, frontmatter carry-over with only ``updated`` bumped, ``ValidateResult``
    channel, cache warming), with the differences the ``svg`` format forces (feat-275-svg Task
    150.110, REQ-003, REQ-005, REQ-012, REQ-015): stage 1 matches against the stored body, the file
    without its specmgr block (``svg.tools._write.stored_body``, the text ``get_svg(raw=True)``
    returns), so ``old_str`` never matches inside the block; stage 2 removes one block the edited
    body may hold unread (two blocks, or ``id="specmgr"`` on another element, are a content
    failure, exactly as for ``update``), composes the body with the new frontmatter in the
    canonical block and validates the complete text in full (``svg.tools._write.compose_body``);
    only then is the file replaced atomically (``write_svg_file``). The file differs from its
    previous text only in the block and in the replaced text (ACC-010).

    **Language variants (feat-197-i18n, REQ-019).** ``language`` (the caller's already-guarded
    value; default ``"en"``) selects the variant file: the id is scanned for in
    ``svg_base_dir(language)``, the lock is the variant's own, the match runs against that
    variant's body, and only that one file is written. ``svg`` applies no heading mapping.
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
        edited = _match_and_replace(stored_body(path), old_str, new_str, replace_all)
        now = now_timestamp()
        fm_data = existing.frontmatter.model_dump()
        fm_data["updated"] = now
        try:
            with wrap_tool_errors(domain="svg", tool="edit", channel=BODY_CHANNEL):
                new_frontmatter = SvgFrontmatter(**fm_data)
                text = compose_body(discard_block(edited), new_frontmatter)
        except _CAUGHT_EXCEPTIONS as ex:
            message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
            return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
        write_svg_file(path, text)
        read_svg(path)  # warm the cache with this write's own validated content
    return new_frontmatter


#: The domains the ``edit`` tool supports: the registry minus the domains pending for its
#: integration group (feat-275-svg Task 130.110, ``general.tools._domains._INTEGRATION_PENDING``),
#: so a domain registered before its adapter exists is absent from the adapter asserts, the
#: ``type`` ``Literal`` and the behavior. Task 180.120 restores the shared registry derivation.
_EDIT_DOMAINS: tuple[str, ...] = integrated_domains("edit")

#: The language-aware subset of :data:`_EDIT_DOMAINS` (the ``_LANGUAGE_ADAPTERS`` keys).
_EDIT_LANGUAGE_DOMAINS: tuple[str, ...] = integrated_domains("edit", LANGUAGE_AWARE_DOMAINS)

#: The ``type`` parameter annotation: the ``Literal`` over :data:`_EDIT_DOMAINS` (feat-275-svg
#: Task 130.110; the shared ``WholeBodyType`` would put every registered domain into the schema).
_EditType: TypeAlias = Literal[_EDIT_DOMAINS]


#: Dispatch table mapping the ``type`` value to its private adapter.
_ADAPTERS: dict[str, Callable[[str, str, str, bool], _EditFrontmatter]] = {
    "req": _edit_req,
    "uc": _edit_uc,
    "tsk": _edit_tsk,
    "qa": _edit_qa,
    "prb": _edit_prb,
    "gol": _edit_gol,
    "rsk": _edit_rsk,
    "dec": _edit_dec,
    "sop": _edit_sop,
    "feat": _edit_feat,
    "vcr": _edit_vcr,
    "sysrs": _edit_sysrs,
    "txt": _edit_txt,
    "set": _edit_set,
    "svg": _edit_svg,
}

assert set(_ADAPTERS) == set(_EDIT_DOMAINS), (
    "_ADAPTERS keys drifted from the shared general.tools._domains.WHOLE_BODY_DOMAINS source -- add or "
    "remove the domain in both places (feat-159-edit, GitHub issue #159)"
)

#: The adapters that honor a non-default ``language`` (feat-197-i18n Phases 120/125: every whole-body
#: domain except ``feat``). Called with the language as a 5th positional
#: argument, only for a non-default language -- the default language always goes through
#: :data:`_ADAPTERS` unchanged.
_LANGUAGE_ADAPTERS: dict[str, Callable[[str, str, str, bool, str], _EditFrontmatter]] = {
    "req": _edit_req,
    "uc": _edit_uc,
    "tsk": _edit_tsk,
    "qa": _edit_qa,
    "prb": _edit_prb,
    "gol": _edit_gol,
    "rsk": _edit_rsk,
    "dec": _edit_dec,
    "sop": _edit_sop,
    "vcr": _edit_vcr,
    "sysrs": _edit_sysrs,
    "txt": _edit_txt,
    "set": _edit_set,
    "svg": _edit_svg,
}

assert set(_LANGUAGE_ADAPTERS) == set(_EDIT_LANGUAGE_DOMAINS), (
    "_LANGUAGE_ADAPTERS keys drifted from general.tools._language_guard.LANGUAGE_AWARE_DOMAINS -- the guard "
    "and the dispatch must agree on which domains honor a non-default language (feat-197-i18n Phase 120)"
)


@mcp.tool(
    name="edit",
    title="Edit document",
    description=(
        "Surgical, exact-match string replacement of an existing document's frontmatter-stripped body "
        f"across the whole-body domains (`type` is one of {', '.join(_EDIT_DOMAINS)}). "
        "Read the current body via the corresponding `get_<d>(id, raw=True)` first -- the read-before-edit "
        "step is a client convention, not server-enforced. Use `edit` for a surgical string replacement "
        "within an existing body; use the generic `update` tool for a whole-body or line-range replacement "
        "instead. The YAML frontmatter is never addressable (body only). The edit is 2-fold: stage 1 "
        "requires `old_str` to match the on-disk body byte-exactly -- uniquely, unless `replace_all` is "
        "`true`, in which case every exact occurrence is rewritten -- and stage 2 validates the *edited* "
        "body as a whole document; the document is written to disk only if both stages pass, and nothing "
        "is written on any failure (the file stays byte-unchanged). An empty `new_str` is a pure deletion "
        "(legal iff stage 2 validates). Matching is pure byte-exact with no line-ending normalization (an "
        "`old_str` containing `\\n` will not match a CRLF body), no BOM handling, and no fuzzy/regex "
        "fallback. For `svg` the body is the SVG text of the file without its specmgr metadata block "
        "(the text `get_svg(raw=True)` returns), so `old_str` never matches inside the block; one "
        'specmgr block the replacement brings in is removed unread, two blocks or `id="specmgr"` on '
        "another element are a content failure, and the edited result must keep a non-empty root "
        "`title`. A document that exists but fails to parse returns a `ParseFailureResult` "
        "(`error`/`path`/`id`) instead of raising the domain's not-found error -- its `error` text "
        "is byte-identical to the domain's `list_<d>` failed row's `error` for the same file "
        "(identical field path and cause, including the trailing pydantic documentation line; "
        "DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- and a truly-absent id still raises the domain's "
        "not-found error. A stage-2 content-validation "
        "failure on the post-edit result returns a non-raising `ValidateResult` (`valid=False`, "
        "`errors=[{message}]`) with the message capped at 300 chars as the generic `validate` tool "
        "caps it, instead of raising `AssertionError`/`pydantic.ValidationError` (DEC "
        "b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 "
        "non-raising-structured-result workaround chain). Stage-1's not-found/multiple-matches guards "
        "and every caller-usage `ValueError` (invalid `id` shape, unknown `type`, identical "
        "input, empty `old_str`) still raise. An invalid `id` (path-injection attempt or wrong format "
        "for `type`) is a `ValueError` raised before any file access. Returns the updated frontmatter "
        "only (no body; `updated` bumped) on success; use the corresponding `get_<d>` tool to fetch "
        "the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) "
        "selects the language variant to edit: omitted/'en' = the default-language document in the "
        "`en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase "
        "two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ "
        "sharded directory (found by id-scan of that directory), matched against and written to that "
        "file ONLY -- the EN file's content and "
        "`updated` timestamp stay untouched -- with the stage-2 validation going through that "
        "language's heading-mapping table. "
        "Every whole-body type except `feat` supports a non-default language; for `feat` (always "
        "English) a non-default `language` raises a `ValueError`, as does a malformed `language` or "
        "one with no packaged heading-mapping table -- all raised before any file access."
    ),
)
def edit(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    id: str,
    type: _EditType,
    old_str: str,
    new_str: str,
    replace_all: bool = False,
    language: str = DEFAULT_LANGUAGE,
) -> _EditFrontmatter:
    """Surgically replace a byte-exact occurrence of ``old_str`` in an existing document's body.

    Cross-domain generic for the whole-body document types
    (``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``dec``/``sop``/
    ``feat``/``vcr``/``sysrs``/``txt``/``set``/``svg``; for ``svg`` the body is the file without its
    specmgr block, see the module docstring); dispatches on ``type`` to the domain's own
    private adapter (same lock, same id resolution, same frontmatter
    carry-over, same verbatim persistence, same domain not-found error).
    The signature and the stage-1 runtime error strings mirror the
    OpenCode ``edit`` tool (parity pinned in the module docstring).

    **Stage 1 (match).** ``old_str`` is counted byte-exactly in the
    current frontmatter-stripped on-disk body (the text
    ``get_<d>(id, raw=True)`` returns): no line-ending normalization, no
    BOM handling, no fuzzy/regex fallback. Zero occurrences raise the OC
    not-found ``ValueError`` verbatim; more than one occurrence raises the
    OC multiple-matches ``ValueError`` verbatim unless ``replace_all`` is
    ``True``, in which case every exact occurrence is rewritten. An empty
    ``new_str`` (a pure deletion, REQ-001) is legal iff stage 2 validates
    the result.

    **Stage 2 (validate).** The *edited* body is validated as a whole
    document via the domain body model's ``from_text(format_text(edited))``
    under ``wrap_tool_errors``; a structural (``AssertionError``) or
    field/cross-field (``pydantic.ValidationError``) failure returns the
    non-raising ``ValidateResult(valid=False, ...)`` (the single
    ``errors[].message`` capped at 300 chars exactly as the generic
    ``validate`` tool caps it, feat-110 -- feat-170-update-edit-parse-
    failure, GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f,
    case 4 of the DEC 519d1206 chain), with nothing written in either case.

    **2-fold write (REQ-003).** The disk write happens strictly after both
    stages pass: the domain lock is held across the entire read -> match ->
    validate -> write sequence (the match is against on-disk content, so
    reading it outside the lock would be a TOCTOU race -- unlike
    ``update``'s whole-body mode, which validates client-supplied content
    before taking the lock), the existing frontmatter is carried over with
    every field preserved except ``updated`` (bumped to the current
    date+time timestamp, via ``general.tools._timestamps.now_timestamp()``),
    the edited body is persisted verbatim (no mdformat reformat on write --
    ``format_text`` is applied during validation only, exactly like
    ``update``), the domain doc cache is warmed via the domain's own
    ``read_<d>`` (the feat-107-doc-cache precedent), and the updated
    frontmatter only is returned (no body). On any failure (either stage)
    nothing is written and the file is byte-unchanged.

    Safety (REQ-005): ``id`` is validated via ``_path_safety.validate_id``
    **before** any filesystem access, so a path-injection attempt or a
    wrong-format id is a ``ValueError`` raised before dispatch; an unknown
    ``type`` is likewise an explicit ``ValueError`` before dispatch
    (REQ-004, D4 -- the generic ``validate`` tool's precedent, a deliberate
    divergence from ``update``'s inherited ``KeyError``); the
    identical-input and empty-``old_str`` guards (the OC messages verbatim,
    plain ``ValueError``s with no wrap prefix, REQ-008) fire after them and
    still before any filesystem access. Each adapter additionally confines
    the resolved path to the domain's own base directory with
    ``_path_safety.assert_within`` inside the lock -- defense-in-depth
    against any future gap in the id validation.

    OC's read-before-edit enforcement is a client session-state convention
    (no server-side counterpart is replicated): read the current body via
    the corresponding ``get_<d>(id, raw=True)`` before calling this tool.
    The YAML frontmatter is never addressable (body only); use the generic
    ``update`` tool for a whole-body or line-range replacement instead.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier.
    type:
        The document type / domain: one of ``req``, ``uc``, ``tsk``,
        ``qa``, ``prb``, ``gol``, ``rsk``, ``dec``, ``sop``, ``feat``,
        ``vcr``, ``sysrs``, ``txt``, ``set``, ``svg``.
    old_str:
        The exact text to find in the current frontmatter-stripped on-disk
        body (byte-exact, including whitespace, indentation, and line
        endings); never empty (the empty-``old_str`` guard) and never
        identical to ``new_str`` (the identical-input guard).
    new_str:
        The replacement text; the empty string is a pure deletion (legal
        iff the edited body still validates as a whole document).
    replace_all:
        ``False`` (default): ``old_str`` must match exactly once (multiple
        matches are an error). ``True``: every exact occurrence is
        rewritten.
    language:
        The language variant to edit (feat-197-i18n Phase 120, DEC
        38efdb66 items 1/2/5/6): ``"en"`` (the default, same as omitting
        it) edits the document of the default language (``en``), in the
        ``docs/<type>/en/<shard>/`` directory; any other ISO 639-1-shaped lowercase two-letter code
        (e.g. ``"de"``) edits that language's variant, located by id-scan
        of ``docs/<type>/{language}/``: ``old_str`` is matched against that
        variant's own on-disk body, the edited body is validated through
        that language's heading-mapping table, and only that one file is
        written -- the EN document's bytes, ``updated`` timestamp, and
        cache entry stay untouched. Shape-guarded before any filesystem
        access (like ``id``). Every whole-body ``type`` except ``feat`` supports a non-default language
        (``feat`` is always English: a non-default language for it raises a
        ``ValueError``).

    Returns
    -------
    ReqFrontmatter | UcFrontmatter | TskFrontmatter | QaFrontmatter | PrbFrontmatter |
    GolFrontmatter | RskFrontmatter | DecFrontmatter | FeatFrontmatter | SopFrontmatter |
    VcrFrontmatter | SysrsFrontmatter | TxtFrontmatter | SetFrontmatter | SvgFrontmatter |
    ParseFailureResult | ValidateResult
        On success, the updated document's frontmatter only (no body) of the
        dispatched domain type (``updated`` bumped); use the corresponding
        ``get_<d>`` tool to fetch the full document afterward. On a target
        ``id`` whose only matching on-disk file fails to parse, a non-raising
        :class:`~biz.dfch.specmgr.general.models.ParseFailureResult`
        (``error``/``path``/``id``) instead of the domain's not-found error --
        ``error`` is byte-identical to the domain's ``list_<d>`` failed row's
        ``error`` for the same file (identical field path and cause, including
        the trailing pydantic documentation line; DEC
        9080b37c-82b3-4f63-81f1-79641d0bf14c). On a stage-2 content-validation
        failure of the edited body, a non-raising
        :class:`~biz.dfch.specmgr.general.models.ValidateResult`
        (``valid=False``, ``errors=[{message}]``) with the single
        ``errors[].message`` capped at 300 chars exactly as the generic
        ``validate`` tool caps it (feat-110), instead of
        ``AssertionError``/``pydantic.ValidationError``. Nothing is written in
        either failure case (feat-170-update-edit-parse-failure, GitHub issue
        #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of the DEC
        519d1206-4d2a-4500-9046-6db635209996 non-raising, structured-result
        workaround chain).

    Raises
    ------
    ValueError
        ``id`` is a path-injection attempt or not in the dispatched
        domain's own format (raised before any filesystem access);
        ``type`` is not one of the supported domains
        (raised before dispatch, REQ-004 -- any
        unknown type is rejected first by ``validate_id``'s own
        message); ``old_str`` is
        identical to ``new_str`` or empty (raised before any filesystem
        access); or the stage-1 match fails -- ``old_str`` not found, or
        multiple matches without ``replace_all`` (raised under the domain
        lock after the on-disk body is read). All four guard/stage-1
        ``ValueError``s carry the OC message verbatim with no
        ``domain tool (channel)`` wrap prefix (REQ-002/REQ-008). Nothing
        is written in any of these cases. Also raised, before any filesystem
        access, for a malformed ``language`` (not an ISO 639-1-shaped
        lowercase two-letter code), a non-default ``language`` with ``type`` ``feat`` (always English), or a non-
        default ``language`` without a packaged heading-mapping table.
    ReqNotFoundError / UcNotFoundError / TskNotFoundError / QaNotFoundError /
    PrbNotFoundError / GolNotFoundError / RskNotFoundError / DecNotFoundError /
    FeatNotFoundError / SopNotFoundError / VcrNotFoundError / SysrsNotFoundError /
    TxtNotFoundError / SetNotFoundError / SvgNotFoundError
        The target id is truly absent (no file on disk matches it at all) --
        the domain's own not-found error, unchanged from the per-domain tools.
        An existing-but-broken document returns the non-raising
        ``ParseFailureResult`` instead, and a stage-2 content-validation
        failure of the edited body returns the non-raising ``ValidateResult``
        instead (both see Returns).
    """
    # feat-275-svg Task 130.110: a domain pending for this tool is rejected like an unknown type.
    reject_pending_domain("edit", type)
    # REQ-005: validate before any filesystem access (injection prevention).
    validate_id(type, id)
    # REQ-004: explicit type check before dispatch (the `validate` tool's
    # precedent). Defensive: `validate_id` (above) already rejects every type
    # outside the whole-body domains, so this only fires for a type that slips
    # past it.
    if type not in _ADAPTERS:
        raise ValueError(f"unknown document type {type!r}; expected one of {', '.join(_EDIT_DOMAINS)}")
    # feat-197-i18n Phase 120: shape + support + table guard, still before any filesystem access.
    guard_language(type, language)
    # REQ-008: the identical-input and empty-`old_str` guards fire before any filesystem access.
    if old_str == new_str:
        raise ValueError("No changes to apply: oldString and newString are identical.")
    if old_str == "":
        raise ValueError(
            "oldString cannot be empty when editing an existing file. "
            "Provide the exact text to replace, "
            "or use update for an intentional full-file replacement."
        )

    if language == DEFAULT_LANGUAGE:
        result = _ADAPTERS[type](id, old_str, new_str, replace_all)
    else:
        result = _LANGUAGE_ADAPTERS[type](id, old_str, new_str, replace_all, language)
    return result
