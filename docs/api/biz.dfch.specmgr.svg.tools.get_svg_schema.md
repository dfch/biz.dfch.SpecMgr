# `biz.dfch.specmgr.svg.tools.get_svg_schema`

``@mcp.tool()`` wrapper: get_svg_schema (feat-275-svg Phase 120, REQ-014).

Returns the ``svg`` domain's generated JSON Schema (2020-12 dialect) as raw text, read from the
packaged copy ``svg/data/svg_schema.json``. It describes :class:`SvgDocument`: the
``SvgFrontmatter`` fields plus ``title``, ``desc`` and the text set -- the parsed view of a
document, which holds no body. The packaged copy is kept in sync with ``docs/svg_schema.json``
by the ``specmgr-schema-svg-package`` pre-commit hook and its CI step (the same ``specmgr
schema`` generator, a second ``--output-dir``), like every other domain's copy (DEC
112b6498-078b-4a59-88b8-8ffb7a5041b3).

## Functions

### `get_svg_schema() -> 'str'`

Return the packaged ``svg`` JSON Schema's raw text, verbatim.

Returns
-------
str
    The packaged JSON Schema document's raw text, exactly as committed on disk.

