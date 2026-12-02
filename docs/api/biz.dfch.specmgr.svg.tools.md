# `biz.dfch.specmgr.svg.tools`

MCP tool wrappers for ``svg`` documents (feat-275-svg Phase 120, REQ-014).

``create_svg`` stores SVG text as a new document; ``adopt_svg`` does the same for an SVG file
on disk, or imports a file again for an existing document's ``id``; ``parse_svg`` parses an SVG
file from any path; ``list_svg`` lists the sharded documents one page at a time; ``get_svg``
reads one document by id (``raw=True`` returns the body); ``get_svg_example``,
``get_svg_template`` and ``get_svg_schema`` return the packaged example, template and generated
JSON Schema. There is no per-domain mutation tool (dispatch-only, DEC
36905d5b-8057-4294-8665-c7eed5534db0): the generic tools of ``general.tools`` gain their ``svg``
adapters in Phases 130 to 160 of feat-275-svg. Import this package to register all ``svg`` tools
at once::

    from biz.dfch.specmgr.svg import tools  # noqa: F401 (side-effects only)
