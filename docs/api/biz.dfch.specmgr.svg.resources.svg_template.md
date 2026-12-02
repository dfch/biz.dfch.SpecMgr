# `biz.dfch.specmgr.svg.resources.svg_template`

Resource: specmgr://svg/template (feat-275-svg Phase 120, REQ-014).

The read-only, addressable counterpart of the ``get_svg_template`` tool, for a host that wants the
text as context without an explicit tool call. Like every domain's resources, it reads the
packaged data file through the shared ``general.tools._packaged_data`` helper directly and does
not import from ``svg.tools``.

## Functions

### `svg_template() -> 'str'`

Return the packaged ``svg/data/svg_template.svg`` text, verbatim.

Returns
-------
str
    The packaged file's text, exactly as committed on disk.

