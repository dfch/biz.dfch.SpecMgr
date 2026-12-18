# `biz.dfch.specmgr.svg.tools._content`

Argument checks and body preparation shared by ``create_svg`` and ``adopt_svg`` (feat-275-svg Phase 120).

Two kinds of checks, on two channels (REQ-012, REQ-015, ACC-011):

- **Caller usage**, before any file access, raised as ``ValueError``: the shape of ``id`` and
  ``language`` and the feat-197 rule for them (:func:`check_id_and_language`), and a ``title``
  parameter that cannot be written as XML (:func:`check_title_argument`: the CDATA end marker
  ``]]>``, a character XML 1.0 does not allow, or a blank value). The generic
  ``set_status``/``set_classification`` tools use :func:`check_xml_writable` and
  :func:`check_block_size` (a frontmatter whose specmgr block would exceed
  ``MAX_BLOCK_BYTES``, feat-275 Task 250.110) on the same channel. Since ``svg`` is in the domain
  registry (feat-275 Task 130.125) the registry-aware checks of every other domain are used:
  ``validate_id("svg", ...)`` for the id and ``guard_language("svg", ...)`` for the language
  (REQ-019: a language is valid for ``svg`` exactly when a packaged heading table exists,
  although ``svg`` applies no heading mapping; ``guard_language`` resolves the table for every
  non-default language of a language-aware domain).
- **Content**, raised in the shared channels and returned by the tools as the non-raising
  ``ValidateResult``: :func:`prepare_body` removes one specmgr block from the submitted content
  without reading it and applies the title rules of REQ-012; :func:`validate_body` is the
  ``validate(type="svg", full=False)`` check of a body (REQ-015). Both report every rejection
  with the line of the submitted content, not of the text composed from it (feat-275-svg Task
  190.130, the ``LineMap`` of ``_write.submitted_body``).

``guard_language`` is imported inside :func:`check_language`, not at module level: its module
imports the domain registry, which imports this package's ``_io`` module, and the first import of
any ``svg.tools`` module runs this package's ``__init__`` (every tool, and so this module) -- a
module-level import here would be an import cycle whenever the registry is imported first (the
reason ``_path_safety`` defers its own registry import).

## Functions

### `check_block_size(frontmatter_: 'SvgFrontmatter', fix: 'str') -> 'None'`

Raise ``ValueError`` when the specmgr block of ``frontmatter_`` would exceed ``MAX_BLOCK_BYTES``.

feat-275-svg Task 250.110 (full review G1): the size is the one ``_block.single_block`` measures
for the canonical block, the block in its written form (``_block.render_block`` over
:func:`~._write.frontmatter_text`) plus the one line break that precedes it, in UTF-8 bytes. The
generic ``set_status``/``set_classification`` tools call it before any file access with a
provisional frontmatter (the caller's values, every other field at its written length) and
again with the exact new frontmatter before the file is read for the rewrite, so an oversized
block is a caller-usage error and never an ``SvgBlockError`` raised from inside the write.

Parameters
----------
frontmatter_:
    The frontmatter to measure (its values already writable as XML, :func:`check_xml_writable`).
fix:
    The fix the message names.

Raises
------
ValueError
    The block would be larger than ``MAX_BLOCK_BYTES``.


### `check_id(id_: 'str') -> 'None'`

Raise ``ValueError`` for an ``id`` that is not a bare canonical UUID, before any file access.

Parameters
----------
id_:
    The caller-supplied id.

Raises
------
ValueError
    ``id_`` is empty, carries a path separator or a ``..`` sequence, or is not a canonical
    lowercase-hex UUID (the messages of ``validate_id``).


### `check_id_and_language(id_: 'str | None', language: 'str') -> 'None'`

Apply the feat-197 ``id``/``language`` rule of ``create_svg``, before any file access.

A non-default ``language`` requires the shared ``id`` of the EN source; the default
language forbids it (a new EN document always gets a fresh id).

Parameters
----------
id_:
    The caller-supplied ``id``, or ``None``.
language:
    The caller-supplied ``language``, already checked by :func:`check_language`.

Raises
------
ValueError
    ``id_`` is missing for a non-default ``language``, given for the default language, or
    not a well-formed id.


### `check_language(language: 'str') -> 'None'`

Raise ``ValueError`` for a ``language`` that is not valid for ``svg``, before any file access (REQ-019).

Parameters
----------
language:
    The caller-supplied ``language`` parameter.

Raises
------
ValueError
    ``language`` is not an ISO 639-1-shaped lowercase two-letter code, or a non-default
    ``language`` has no packaged heading-mapping table (the markdown domains' wording).


### `check_title_argument(title: 'str | None') -> 'None'`

Raise ``ValueError`` for a ``title`` parameter that cannot be inserted as the root ``title``.

Parameters
----------
title:
    The caller-supplied ``title`` parameter, or ``None`` when it was not passed.

Raises
------
ValueError
    ``title`` is blank, contains ``]]>``, or contains a character XML 1.0 does not allow.


### `check_xml_writable(name: 'str', value: 'str') -> 'None'`

Raise ``ValueError`` when ``value`` cannot be written into an ``svg`` file as XML text.

Parameters
----------
name:
    The parameter name, named in the message.
value:
    The caller-supplied value.

Raises
------
ValueError
    ``value`` contains the CDATA end marker ``]]>`` or a character XML 1.0 does not allow.


### `prepare_body(content: 'str', title: 'str | None', *, fallback_title: 'str | None' = None) -> 'tuple[str, LineMap]'`

Return the body to compose: the content without its block, with the title rules applied (REQ-012).

1. One specmgr block in ``content`` is removed without reading it; two blocks, or
   ``id="specmgr"`` on another element, are a content failure (REQ-004).
2. When the body has no root ``title`` element, the ``title`` parameter (or, for
   ``adopt_svg``'s import-again case, the stored document's title in ``fallback_title``) is
   inserted as one, XML-escaped, as the first child of the root; with neither, the content
   fails and the message names the ``title`` parameter.
3. A ``title`` parameter for a body that already has a root ``title`` is a content failure.

An empty root ``title`` is left to the full validation of the composed text, which rejects
it.

Parameters
----------
content:
    The submitted SVG text.
title:
    The ``title`` parameter, already checked by :func:`check_title_argument`, or ``None``.
fallback_title:
    The title to insert when the body has no root ``title`` and ``title`` is ``None``.

Returns
-------
tuple[str, LineMap]
    The body, and the map from its lines to the lines of ``content`` (for
    ``compose_document``'s ``line_map``).

Raises
------
SvgParseError
    A content failure (see above, and the input-form checks of the pre-check and the root);
    its line is a line of ``content``.


### `provisional_frontmatter(id_: 'str', status: 'str | None', classification: 'str | None') -> 'SvgFrontmatter'`

Return the frontmatter a write would carry, built before any file access (feat-275 Task 250.110).

The caller's values, every field that is read from the stored file only at its written length:
``created`` and ``updated`` the current timestamp, ``version`` the type's schema version
``SvgFrontmatter.SCHEMA_VERSION``, and, when ``status`` is ``None``, the longest status of the
closed vocabulary. Used only to measure the specmgr block (:func:`check_block_size`); never
written.

Parameters
----------
id_:
    The document id (already checked by ``validate_id``).
status:
    The new status, or ``None`` when the status is the stored one.
classification:
    The new classification, or ``None`` when the classification is the stored one or none.

Returns
-------
SvgFrontmatter
    The provisional frontmatter.


### `validate_body(content: 'str') -> 'None'`

Check ``content`` as an ``svg`` body: the ``validate(type="svg", full=False)`` check (REQ-015).

One specmgr block in ``content`` is removed without reading it (the rule of REQ-012:
two blocks, or ``id="specmgr"`` on another element, are a content failure); the body is then
composed with a fresh placeholder frontmatter and validated in full like every write
(REQ-008 to REQ-010: input form, security profile, a non-empty root ``title``). The accepted
set is therefore exactly what ``create_svg`` accepts without a ``title`` parameter. Nothing is
read from or written to disk.

Parameters
----------
content:
    The submitted SVG text.

Raises
------
SvgParseError
    ``content`` is not an acceptable body.
pydantic.ValidationError
    Never expected (the placeholder frontmatter is valid); part of the shared channels.

