# `biz.dfch.specmgr.svg.tools._write`

Compose, validate and write an ``svg`` document (feat-275-svg Phase 120, REQ-005).

Every write of an ``svg`` document has the same three steps, and this module is the one place
that does them, for ``create_svg`` and ``adopt_svg`` now and for the generic tools' ``svg``
adapters later:

1. :func:`frontmatter_text` serializes the frontmatter exactly as the markdown domains do
   (``python-frontmatter``'s YAML handler over ``model_dump()``, ``set.tools._write``), so the
   YAML in the specmgr block is the same text a markdown document carries.
2. :func:`compose_document` puts the block, in its one canonical form, into the body
   (``_block.compose``: the first child of the root, preceded by one line break) and validates
   the complete new text in full with ``parse_svg`` (REQ-009, REQ-010). A failure raises in the
   shared channels (``SvgParseError``, ``pydantic.ValidationError``, ``yaml.YAMLError``) and
   nothing is written.
3. :func:`write_svg_file` replaces the file. The text is written with the markdown domains'
   ``write_text(text, encoding="utf-8")`` (so line endings are handled identically), into a
   temporary file next to the target that is then renamed over it with ``os.replace``: a reader
   never sees a half-written image, and a write that fails leaves the old file in place. The
   temporary name does not end in ``.svg``, so no listing ever picks it up.

## Functions

### `compose_document(body: 'str', frontmatter_: 'SvgFrontmatter') -> 'tuple[str, SvgDocument]'`

Compose the complete file text from ``body`` and ``frontmatter_`` and validate it in full.

Parameters
----------
body:
    The body: the text of an ``svg`` file without a specmgr block.
frontmatter_:
    The frontmatter to write into the block.

Returns
-------
tuple[str, SvgDocument]
    The complete file text and the document ``parse_svg`` parsed from it.

Raises
------
SvgParseError
    The composed text is not accepted (input form, security profile, root ``title``).
pydantic.ValidationError
    A frontmatter value fails validation when the text is parsed back.
yaml.YAMLError
    The frontmatter cannot be read back (never expected for a serialized model).


### `frontmatter_text(frontmatter_: 'SvgFrontmatter') -> 'str'`

Serialize ``frontmatter_`` as the ``---`` delimited YAML text of the specmgr block.

Parameters
----------
frontmatter_:
    The already-constructed, already-validated frontmatter.

Returns
-------
str
    The ``---`` delimited YAML, without whitespace around it (the form
    ``_block.render_block`` takes).


### `write_svg_file(path: 'Path', text: 'str') -> 'None'`

Replace the file at ``path`` with ``text`` (see the module docstring for the temporary file).

Parameters
----------
path:
    The destination file path; its directory exists.
text:
    The complete, already validated file text (from :func:`compose_document`).

