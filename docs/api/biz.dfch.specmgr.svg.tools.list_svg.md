# `biz.dfch.specmgr.svg.tools.list_svg`

``@mcp.tool()`` wrapper: list_svg (feat-275-svg Phase 120, REQ-014, REQ-016).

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

## Functions

### `_to_failed_summary(path: 'Path', error: 'Exception') -> 'SvgSummary'`


### `_to_summary(doc: 'SvgDocument', path: 'Path') -> 'SvgSummary'`


### `list_svg(max_results: 'int | None' = None, offset: 'int | None' = None, glob: 'str | None' = None, language: 'str' = 'en') -> 'PagedResult[SvgSummary]'`

Return one page of one-line ``svg`` summaries from the configured base directory.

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

