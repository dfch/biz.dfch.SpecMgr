# `biz.dfch.specmgr.svg.prompts`

MCP prompt wrappers for ``svg`` documents (feat-275-svg Phase 120, REQ-014).

Each returns plain instructional text that guides an LLM through the ``svg`` tool surface in
the right order -- one module per prompt, like every markdown domain. Import this package to
register both prompts::

    from biz.dfch.specmgr.svg import prompts  # noqa: F401 (side-effects only)
