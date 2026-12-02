# `biz.dfch.specmgr.svg.models.v1`

SVG (``svg``) models v1 -- the frontmatter model, the document model and the parser.

The modules, in the order a parse runs through them:

- ``_errors``: the ``SvgParseError(AssertionError)`` hierarchy every failure is raised as.
- ``_precheck``: the raw-text pre-check that runs before any XML parsing.
- ``_block``: the specmgr block and the body (``locate``, ``split``, ``compose_edit``,
  ``insert_title_edit``, ``discard_block_edit``), located by byte span with ``xml.parsers.expat``.
- ``_security``: the closed security allowlist (``svg/data/svg_allowlist.json``).
- ``_text``: the text set used by the similarity search and the reference scan.
- ``frontmatter``: ``SvgFrontmatter`` and the status state machine.
- ``document`` / ``parser``: ``SvgDocument`` and ``parse_svg``.
- ``summary`` / ``adopt_result``: the ``list_svg`` row and the ``adopt_svg`` result
  (feat-275-svg Phase 120).
