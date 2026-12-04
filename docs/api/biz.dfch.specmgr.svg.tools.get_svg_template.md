# `biz.dfch.specmgr.svg.tools.get_svg_template`

``@mcp.tool()`` wrapper: get_svg_template (feat-275-svg Phase 120, REQ-014).

Returns the ``svg`` authoring template as raw SVG text: the packaged
``svg/data/svg_template.svg`` (every part present, placeholder content), read fresh on every
call through the shared ``general.tools._packaged_data`` helper.

## Functions

### `get_svg_template() -> 'str'`

Return the packaged ``svg`` template's full text, verbatim.

Returns
-------
str
    The template document's raw SVG text, including its specmgr block.

