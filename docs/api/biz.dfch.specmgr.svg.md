# `biz.dfch.specmgr.svg`

SVG (``svg``) domain -- an SVG image that carries the specmgr frontmatter inside the SVG itself.

This is a domain-first package (per DEC ece4554b-725c-4f76-bc04-5d2b760363d2) and the first
non-markdown document type (DEC 917cd16a-6509-4428-b196-a3f250b379ca). An ``svg`` document is
one SVG file with two parts: the specmgr block (the one ``metadata`` element in the SVG
namespace whose ``id`` attribute is ``specmgr``; its character data is the YAML frontmatter) and
the body (the text of the file with the block removed). specmgr never draws the image; it
stores, validates and maintains SVG files that other tools produce.

Only the pure library exists so far (feat-275-svg Phase 100): ``svg.models.v1`` (the
frontmatter model, the raw-text pre-check, the block operations, the security profile, the text
set and the parser) and the packaged ``svg/data/svg_allowlist.json``. The package registers no
tool, resource or prompt, and it is not in the domain registry: nothing imports it from
``server.py`` yet, so importing this package has no side effect.
