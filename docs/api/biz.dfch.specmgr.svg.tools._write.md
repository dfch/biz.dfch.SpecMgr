# `biz.dfch.specmgr.svg.tools._write`

Compose, validate and write an ``svg`` document (feat-275-svg Phase 120, REQ-005).

Every write of an ``svg`` document has the same three steps, and this module is the one place
that does them, for ``create_svg``, ``adopt_svg`` and the generic tools' ``svg`` adapters
(``set_status`` and ``set_classification`` since feat-275 Phase 140, through
:func:`recompose_stored`; ``update`` and ``edit`` since Phase 150, through :func:`compose_body`):

1. :func:`frontmatter_text` serializes the frontmatter exactly as the markdown domains do
   (``python-frontmatter``'s YAML handler over ``model_dump()``, ``set.tools._write``), so the
   YAML in the specmgr block is the same text a markdown document carries.
2. :func:`compose_document` puts the block, in its one canonical form, into the body
   (``_block.compose_edit``: the first child of the root, preceded by one line break) and validates
   the complete new text in full with ``parse_svg`` (REQ-009, REQ-010). A failure raises in the
   shared channels (``SvgParseError``, ``pydantic.ValidationError``, ``yaml.YAMLError``) and
   nothing is written.
3. :func:`write_svg_file` replaces the file. The text is written with the markdown domains'
   :func:`~biz.dfch.specmgr._textio.write_text_lf` (UTF-8, LF line endings only: every ``\r\n``
   and lone ``\r`` becomes ``\n``, feat-331; XML normalizes line endings when it parses, so the
   meaning is unchanged), into a temporary file next to the target that is then renamed over it
   with ``os.replace``: a reader never sees a half-written image, and a write that fails (an
   encoding failure included, which the helper raises before it opens the temporary file) leaves
   the old file in place. The temporary name does not end in ``.svg``, so no listing ever picks it
   up.

:func:`recompose_stored` is the block-only rewrite of a stored document (feat-275 Task 140.100,
REQ-005, REQ-015): it re-reads the stored file, splits it into its block and its body, and composes
the unchanged body with a new frontmatter (step 2). The body is therefore never re-rendered: P2 of
REQ-005 holds character for character, and a block that another tool rewrote (escaped text,
another position, pretty-printed) is put into the canonical form by this write.

:func:`compose_body` is step 2 with the P1 check, for a new body (the generic ``update`` and ``edit``
tools' ``svg`` adapters, feat-275 Tasks 150.100 and 150.110), and :func:`stored_body` is the body of
a stored file, the text those two tools address (the text ``get_svg(raw=True)`` returns).

**The caller's lines (feat-275 Task 190.130).** A rejection names the line of the text the caller
submitted, not of the composed text: :func:`submitted_body` removes one block from submitted
content and returns the :class:`~..models.v1._lines.LineMap` of that removal, the content tools
extend it by the inserted root ``title``, and :func:`compose_document` checks the body and the
composed text inside ``reported_lines`` with the map extended by the inserted block.

**One read (Task 190.170).** :func:`stored_body` reads the stored file once and validates exactly
that text through the cache before it splits it, so a file that changed after the caller's lookup
is the non-raising ``ParseFailureResult`` (its ``error`` the ``list_svg`` failed row's), never a
bare ``SvgParseError``.

## Functions

### `compose_body(body: 'str', frontmatter_: 'SvgFrontmatter', *, line_map: 'LineMap | None' = None) -> 'str'`

Return the complete file text of ``body`` with ``frontmatter_`` in the canonical block, validated in full.

:func:`compose_document` plus the stronger P1 check of REQ-005: the composed text parses back to
exactly ``frontmatter_`` (not only to the same ``id``). Nothing is written.

Parameters
----------
body:
    The body: the text of an ``svg`` file without a specmgr block.
frontmatter_:
    The frontmatter to write into the block, already constructed and validated.
line_map:
    The map from the lines of ``body`` to the lines of the caller's text (see
    :func:`submitted_body`); ``None`` when ``body`` is the caller's text.

Returns
-------
str
    The complete new file text, for :func:`write_svg_file`.

Raises
------
SvgParseError
    The composed text is not accepted (input form, security profile, root ``title``, a block
    inside ``body``).
pydantic.ValidationError
    A frontmatter value fails validation when the composed text is parsed back.
yaml.YAMLError
    The frontmatter cannot be read back (never expected for a serialized model).
AssertionError
    The composed text does not give back ``frontmatter_`` with the type's current ``version`` (REQ-005 P1;
    every write writes ``SCHEMA_VERSION``, so a document at an older accepted version moves to the current
    version, feat-326 REQ-012).


### `compose_document(body: 'str', frontmatter_: 'SvgFrontmatter', *, line_map: 'LineMap | None' = None) -> 'tuple[str, SvgDocument]'`

Compose the complete file text from ``body`` and ``frontmatter_`` and validate it in full.

Parameters
----------
body:
    The body: the text of an ``svg`` file without a specmgr block.
frontmatter_:
    The frontmatter to write into the block.
line_map:
    The map from the lines of ``body`` to the lines of the caller's text (see
    :func:`submitted_body`); ``None`` when ``body`` is the caller's text. Every rejection
    names a line of the caller's text.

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


### `recompose_stored(path: 'Path', frontmatter_: 'SvgFrontmatter', id_: 'str') -> 'str | ParseFailureResult'`

Return the new text of the stored file at ``path``: its body unchanged, ``frontmatter_`` in the block.

The file is read once like every read surface (``read_text(encoding="utf-8")``), split into
its block and its body (:func:`stored_body`), and the body is composed with ``frontmatter_``
and validated in full (:func:`compose_document`). The old block is discarded whatever form it
had; the body is not changed by one character (REQ-005 P2). Nothing is written.

Parameters
----------
path:
    The stored file of an existing ``svg`` document (already resolved and confined by the
    caller, inside the document lock).
frontmatter_:
    The new frontmatter, already constructed and validated.
id_:
    The document's id, for the ``ParseFailureResult``.

Returns
-------
str | ParseFailureResult
    The complete new file text, for :func:`write_svg_file`; or, when the stored file no longer
    parses (it changed after the caller read it), the non-raising ``ParseFailureResult``.

Raises
------
SvgParseError
    The composed text is not accepted.
pydantic.ValidationError
    A frontmatter value fails validation when the composed text is parsed back.
yaml.YAMLError
    The frontmatter cannot be read back (never expected for a serialized model).


### `stored_body(path: 'Path', id_: 'str') -> 'str | ParseFailureResult'`

Return the body of the stored file at ``path``: its text without the specmgr block (REQ-003).

The file is read once like every read surface (``read_text(encoding="utf-8")``), that text is
validated through the cache (``_cache.read_svg_text``) and then split with ``_block.split``;
the result is the text ``get_svg(raw=True)`` returns, so the generic ``update`` tool's
coordinates and the generic ``edit`` tool's ``old_str`` address exactly this text and never
the block.

Parameters
----------
path:
    The stored file of an existing ``svg`` document (already resolved and confined by the
    caller, inside the document lock).
id_:
    The document's id, for the ``ParseFailureResult``.

Returns
-------
str | ParseFailureResult
    The body; or, when the file no longer parses (it changed after the caller's lookup), the
    non-raising ``ParseFailureResult`` whose ``error`` is the ``list_svg`` failed row's; a file
    that is no longer valid UTF-8 is a ``ParseFailureResult`` whose ``error`` is the text of
    the ``UnicodeDecodeError`` (Task 200.130).


### `submitted_body(content: 'str') -> 'tuple[str, LineMap]'`

Return the body of submitted content (one specmgr block removed unread) and the map of its lines.

Parameters
----------
content:
    The submitted SVG text (``create_svg``/``adopt_svg``/``update``/``validate`` content, or
    the result of an ``edit`` or of an ``update`` line-range splice).

Returns
-------
tuple[str, LineMap]
    The body and the :class:`~..models.v1._lines.LineMap` from the body's lines to the lines
    of ``content``.

Raises
------
SvgParseError
    As ``_block.discard_block_edit`` (its lines are lines of ``content``).


### `write_svg_file(path: 'Path', text: 'str') -> 'None'`

Replace the file at ``path`` with ``text`` (see the module docstring for the temporary file).

Parameters
----------
path:
    The destination file path; its directory exists.
text:
    The complete, already validated file text (from :func:`compose_document`).

