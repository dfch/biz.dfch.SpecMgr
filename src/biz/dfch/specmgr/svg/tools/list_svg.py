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

"""``@mcp.tool()`` wrapper: list_svg (feat-275-svg Phase 120, REQ-014, REQ-016).

A paged ``@mcp.tool()`` from day one (DEC ec9f5262-9912-49d0-903f-fcfb54f28c13), mirroring
``set.tools.list_set``: the sharded ``*.svg`` files of one language directory, read through the
cache with the full parse (``read_svg``), routed through the shared
``general.tools._listing.build_summaries``. A file that fails to parse is a failed row (marker
``title``/``status``, ``ref``, ``path`` and ``error``) and counts in ``error_count``; a file at a
shard position without a specmgr block is such a row, its ``error`` naming ``adopt_svg``
(REQ-016) and byte-identical to ``get_svg``'s ``ParseFailureResult`` for the same file.

The optional ``glob`` filters the rows by id (feat-200-list), and the optional ``language``
selects the language directory (feat-197-i18n; one language per call, no "all languages"
mode), both exactly as for ``list_set``. The language is checked with the registry-aware
``guard_language`` (``svg.tools._content.check_language``), before any file access.
"""

from __future__ import annotations

from pathlib import Path

from ...general.models import PagedResult
from ...general.tools._listing import build_summaries, default_failed_summary, filter_summaries_by_glob
from ...general.tools._paging import normalize_paging, paginate
from ...general.tools._path_safety import DEFAULT_LANGUAGE
from ...server import mcp
from ..models.v1 import SvgDocument, SvgSummary
from ._cache import read_svg, reconcile_svg_cache
from ._content import check_language
from ._paths import iter_all_svg_paths, iter_svg_paths


def _to_summary(doc: SvgDocument, path: Path) -> SvgSummary:
    result = SvgSummary(
        id=doc.frontmatter.id,
        title=doc.title,
        status=doc.frontmatter.status,
        ref=path.stem,
        path=str(path.resolve()),
    )
    return result


def _to_failed_summary(path: Path, error: Exception) -> SvgSummary:
    result = default_failed_summary(SvgSummary, path, error)
    return result


@mcp.tool(
    name="list_svg",
    title="List svg documents",
    description=(
        "Ids, titles (the root `title` text), statuses, and refs of svg documents in the configured svg base "
        "directory, one page at a time, for context before addressing one by id. Only the `.svg` files at a "
        "shard position (docs/svg/<language>/<id[:2]>/) are listed. A file that fails to parse appears inline "
        "as a failed row (`id` null, `error` set, `path` its absolute path) and counts in `error_count`; a file "
        "without a specmgr block is such a row whose `error` names the fix (`adopt_svg` with the file's own "
        "path and, to keep the document's id, the id from its file name). 'ref' is an opaque, extensionless "
        "identifier -- not a filename to read from disk; use the get_svg tool with the id instead. An optional "
        "glob pattern (e.g. 'dead*') filters the listing to the svg documents whose id matches it, "
        "case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. "
        "max_results/offset control paging (default page size 25, capped at 100); out-of-range values are "
        "clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: "
        "omitted/'en' = the docs/svg/en/ sharded directory; any other ISO 639-1-shaped lowercase two-letter "
        "code (e.g. 'de') = only that language's docs/svg/{language}/ sharded directory (there is deliberately "
        "no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped "
        "value is a ValueError), and a shape-valid language without a packaged heading-mapping table is "
        "rejected up front with an actionable ValueError."
    ),
)
def list_svg(
    max_results: int | None = None,
    offset: int | None = None,
    glob: str | None = None,
    language: str = DEFAULT_LANGUAGE,
) -> PagedResult[SvgSummary]:
    """Return one page of one-line ``svg`` summaries from the configured base directory.

    Parameters
    ----------
    max_results:
        Maximum number of summaries in this page (default and clamping as for every
        ``list_<d>``).
    offset:
        Zero-based index of the first summary in this page; negative values floor to 0.
    glob:
        Optional case-insensitive glob over the document ids; ``None`` lists everything.
    language:
        The language whose directory to list (default ``"en"``).

    Returns
    -------
    PagedResult[SvgSummary]
        One entry per sharded ``*.svg`` file within the requested page, successes and failed
        rows both, in path-sorted order; ``total`` and ``error_count`` cover the whole listing.

    Raises
    ------
    ValueError
        ``language`` is not an ISO 639-1-shaped lowercase two-letter code, or a non-default
        ``language`` has no packaged heading-mapping table (both before any file access).
    """
    check_language(language)

    paths = list(iter_svg_paths(language))
    # Reconcile against the domain-wide live listing, never just the scanned language directory,
    # or listing one language would evict the other languages' cached entries (the set shape).
    reconcile_svg_cache(list(iter_all_svg_paths()))
    summaries, error_count = build_summaries(paths, read_svg, _to_summary, _to_failed_summary)

    if glob is not None:
        summaries, error_count = filter_summaries_by_glob(summaries, glob)

    return paginate(summaries, *normalize_paging(max_results, offset), error_count=error_count)
