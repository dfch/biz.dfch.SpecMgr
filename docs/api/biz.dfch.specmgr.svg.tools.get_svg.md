# `biz.dfch.specmgr.svg.tools.get_svg`

``@mcp.tool()`` wrapper: get_svg (feat-275-svg Phase 120, REQ-014, REQ-016).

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

## Functions

### `get_svg(id: 'str', raw: 'bool' = False, offset: 'int | None' = None, limit: 'int | None' = None, numbered: 'bool' = False, language: 'str' = 'en') -> 'SvgDocument | str | ParseFailureResult'`

Read and return the ``svg`` document identified by ``id``.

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

