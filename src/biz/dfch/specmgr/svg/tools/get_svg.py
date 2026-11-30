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

"""``@mcp.tool()`` wrapper: get_svg (feat-275-svg Phase 120, REQ-014, REQ-016).

Mirrors ``set.tools.get_set``: the sole id-based read path of the domain (no
``specmgr://svg/{id}`` resource, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614), a thin
id-lookup adapter over the cache-backed ``load_by_id``.

- ``raw=False`` returns the parsed :class:`SvgDocument`: the frontmatter, the title, the
  ``desc`` and the text set, never the body (the model holds no body).
- ``raw=True`` returns the body: the file text with the specmgr block removed (REQ-003), split
  from the file text again (``_write.stored_body``: one read, validated through the cache, so a
  file that changed after the lookup is the ``ParseFailureResult`` below, feat-275-svg Task
  190.170), with the ``offset``/``limit`` windowing and the
  ``numbered`` prefixes of every other ``get_<d>`` (the shared ``window_body``). The body is
  the text the generic ``update``/``edit`` tools address for ``svg`` (since Phase 150).
- A document that exists but fails to parse returns the non-raising ``ParseFailureResult``
  (``error``/``path``/``id``); its ``error`` is byte-identical to ``list_svg``'s failed row for
  the same file (DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). For a file without a specmgr block it
  names ``adopt_svg`` (REQ-016).
- ``language`` selects the language variant (feat-197-i18n).

The id and language are checked with the registry-aware ``validate_id``/``guard_language``
(``svg.tools._content``), before any file access.
"""

from __future__ import annotations

from ...general.models import ParseFailureResult
from ...general.tools._doc_paths import find_parse_failure
from ...general.tools._path_safety import DEFAULT_LANGUAGE, assert_within
from ...general.tools._splice import validate_read_args, window_body
from ...server import mcp
from ..models.v1 import SvgDocument
from ._content import check_id, check_language
from ._io import load_by_id, read_svg
from ._paths import SVG_SUFFIX, SvgNotFoundError, svg_base_dir
from ._write import stored_body


@mcp.tool(
    name="get_svg",
    title="Get svg",
    description=(
        "Read and parse an svg document by its id and return its frontmatter, its title (the root `title` "
        "text), its `desc` (the root `desc` text) and its text set -- never the image body. Pass raw=True to "
        "return the body instead: the SVG text of the file with the specmgr frontmatter block removed, the "
        "text the generic `update`/`edit` tools address. With raw=True, optional read-style `offset`/`limit` "
        "window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line "
        "count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the "
        "empty string), and coordinates with raw=False raise ValueError. With raw=True, an optional "
        '`numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` '
        "form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped "
        "offset and never restart at 1, so a number seen in the output can be fed straight back into the "
        "generic `update` tool's `offset`; combining it with raw=False raises ValueError. Numbered output must "
        'never be fed back verbatim as content -- strip the `"<n>: "` prefix from each line first (it is likewise '
        "never a valid `edit` `old_str`). A document that exists but fails to parse returns a "
        "`ParseFailureResult` (`error`/`path`/`id`) instead of raising, also for raw=True; its `error` text is "
        "byte-identical to the `list_svg` failed row for the same file (DEC "
        "9080b37c-82b3-4f63-81f1-79641d0bf14c); for a file without a specmgr block it names the fix "
        "(`adopt_svg` with the file's own path and the document's id). An invalid id (path-injection attempt or "
        "wrong format) is a ValueError, raised before any file access. The optional `language` parameter "
        "(default 'en') selects the language variant to read: omitted/'en' = the sharded docs/svg/en/ document; "
        "any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at "
        "docs/svg/{language}/<id[:2]>/. The language is shape-validated before any file access, and a "
        "shape-valid language without a packaged heading-mapping table is rejected up front with an actionable "
        "ValueError."
    ),
)
def get_svg(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    id: str,  # pylint: disable=redefined-builtin
    raw: bool = False,
    offset: int | None = None,
    limit: int | None = None,
    numbered: bool = False,
    language: str = DEFAULT_LANGUAGE,
) -> SvgDocument | str | ParseFailureResult:
    """Read and return the ``svg`` document identified by ``id``.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier.
    raw:
        ``False`` (the default) returns the parsed document without the body; ``True`` returns
        the body text (the file without the specmgr block), optionally windowed.
    offset:
        With ``raw=True`` only: the 1-based first body line of the window (clamped).
    limit:
        With ``raw=True`` only: the number of body lines of the window (clamped).
    numbered:
        With ``raw=True`` only: prefix every returned line with its 1-based absolute body-line
        number in the ``"<n>: "`` form.
    language:
        The language variant to read (default ``"en"``).

    Returns
    -------
    SvgDocument | str | ParseFailureResult
        The parsed document, the body text (or its window), or, for a document that exists but
        fails to parse, the non-raising ``ParseFailureResult``.

    Raises
    ------
    ValueError
        ``id`` or ``language`` is invalid, or ``offset``/``limit``/``numbered`` are given with
        ``raw=False`` (all before any file access).
    SvgNotFoundError
        No ``svg`` document has this id.
    """
    check_id(id)
    check_language(language)
    validate_read_args(raw, offset, limit, numbered)

    base_dir = svg_base_dir(language)
    try:
        path, doc = load_by_id(base_dir, id)
    except SvgNotFoundError:
        parse_failure = find_parse_failure(base_dir, id, read_svg, suffix=SVG_SUFFIX)
        if parse_failure is None:
            raise
        failure_path, failure_error = parse_failure
        assert_within(base_dir, failure_path)
        return ParseFailureResult(error=failure_error, path=str(failure_path.resolve()), id=id)
    assert_within(base_dir, path)
    if raw:
        body = stored_body(path, id)
        if isinstance(body, ParseFailureResult):
            return body
        if offset is None and limit is None and not numbered:
            result: SvgDocument | str = body
            return result
        result = window_body(body, 1 if offset is None else offset, limit, numbered=numbered)
        return result
    result = doc
    return result
