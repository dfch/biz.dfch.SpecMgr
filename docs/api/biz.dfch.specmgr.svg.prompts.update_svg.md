# `biz.dfch.specmgr.svg.prompts.update_svg`

``@mcp.prompt()``: update_svg (feat-275-svg Phase 120, REQ-014).

Returns instructional text -- not itself a tool call -- that guides an LLM through revising an
existing ``svg`` document by id: reading it with ``get_svg``, importing a regenerated image
again with ``adopt_svg(path, id=...)``, and changing the body, the status or the
classification through the generic ``update``/``edit``/``set_status``/``set_classification``
tools with ``type="svg"`` (dispatch-only, DEC 36905d5b-8057-4294-8665-c7eed5534db0;
``set_status``/``set_classification`` accept ``type="svg"`` since Phase 140 of feat-275-svg,
``update``/``edit`` from Phase 150 on). Like every markdown
domain's update prompt it accepts an optional ``instructions`` argument; when absent the text
tells the LLM to ask the user first. The text lives in the packaged
``svg/data/svg_update_instructions.md``, read fresh on every call (``string.Template``).

## Functions

### `update_svg(id: 'str', instructions: 'str | None' = None) -> 'str'`

Return instructional text for revising the ``svg`` document identified by ``id``.

Parameters
----------
id:
    The existing document's specmgr-assigned identifier.
instructions:
    Free-text description of the requested change; when absent, the text tells the LLM to
    ask the user first.

Returns
-------
str
    Instructional text (auto-wrapped as a single ``UserMessage`` by the MCP SDK).

