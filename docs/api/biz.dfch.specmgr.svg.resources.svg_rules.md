# `biz.dfch.specmgr.svg.resources.svg_rules`

Resource: specmgr://svg/rules (feat-275-svg Phase 120, REQ-010, REQ-014, REQ-016, REQ-017).

The ``svg`` domain rulebook, raw markdown domain-knowledge guidance in the ``specmgr://uc/plantuml``
shape: the body model, the accepted input form, the closed security allowlist (its lists equal
the packaged ``svg/data/svg_allowlist.json`` the parser reads, pinned by a test), the text set,
the language variants and the recovery of a file whose specmgr block another tool removed. It
reads the packaged ``svg/data/svg_rules.md`` through the shared
``general.tools._packaged_data`` helper.

## Functions

### `svg_rules() -> 'str'`

Return the packaged ``svg/data/svg_rules.md`` text, verbatim.

Returns
-------
str
    The packaged file's text, exactly as committed on disk.

