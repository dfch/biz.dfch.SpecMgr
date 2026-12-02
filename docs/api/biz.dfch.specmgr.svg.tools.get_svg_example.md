# `biz.dfch.specmgr.svg.tools.get_svg_example`

``@mcp.tool()`` wrapper: get_svg_example (feat-275-svg Phase 120, REQ-014).

Returns a complete, valid sample ``svg`` document as raw SVG text: the packaged
``svg/data/svg_example.svg``, read fresh on every call through the shared
``general.tools._packaged_data`` helper, like every domain's ``get_<d>_example``.

## Functions

### `get_svg_example() -> 'str'`

Return the packaged ``svg`` example's full text, verbatim.

Returns
-------
str
    The example document's raw SVG text, including its specmgr block.

