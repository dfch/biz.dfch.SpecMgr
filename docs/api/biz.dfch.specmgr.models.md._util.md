# `biz.dfch.specmgr.models.md._util`

Shared, private validation helpers for the ``models.md`` subpackage.

Per DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29, ``models.md`` owns its own small validator helpers;
the schema version helpers follow DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919.

## Functions

### `blank_to_none(value: 'str | None') -> 'str | None'`

Normalize a blank/whitespace-only string to ``None``.

Used by optional frontmatter fields (``created``, ``updated``) so that
"absent" and "whitespace-only" are treated as the same state.


### `default_if_blank(value: 'object', default: 'str') -> 'object'`

Normalize a blank/whitespace-only (or ``None``) value to ``default``.

Used as a ``mode="before"`` validator for mandatory-but-defaulted string
fields (``MarkdownFrontmatter.status``) so an explicit but empty YAML key
is treated the same as the key being absent entirely, rather than
reaching the field's own validation with a blank value.


### `schema_version_from_token(token: 'str') -> 'str'`

Derive a doc type's frontmatter schema version from its ``SCHEMA_COMMENT_VERSION`` token.

The frontmatter ``version`` is the schema version of the doc type, not a revision of the
doc (DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919, amending DEC
bc5e18ad-6bbf-4265-bae4-3e34984a2d29). Each ``<Type>Frontmatter`` calls this once at class
definition, so a malformed token fails at import.

Parameters
----------
token:
    The ``SCHEMA_COMMENT_VERSION`` token of the doc type, ``"v"`` followed by a major version
    of at least 1 without a leading zero (e.g. ``"v1"``, ``"v2"``, ``"v10"``).

Returns
-------
str
    ``"N.0.0"`` for the token ``"vN"``.

Raises
------
ValueError
    If ``token`` is not a string of the shape ``v<major>`` with a major of at least 1 and no
    leading zero (e.g. ``""``, ``"1"``, ``"v"``, ``"v0"``, ``"v00"``, ``"v01"``, ``"v1.0"``,
    ``"V2"``, ``"v-1"``).


### `version_mismatch_message(expected: 'str', found: 'object') -> 'str'`

Return the validator text for a ``version`` that is not the doc type's schema version.

The text leaves out the doc type and the line (the enrichment prefix of
``_frontmatter_parse`` names them) and puts the expected value and the fix first and the
found value (``!r``, so a value with line breaks stays on one line) last, so the
300-character cap of ``ValidateResult`` can cut only the tail (feat-307 REQ-003).


### `version_missing_message(expected: 'str') -> 'str'`

Return the validator text for a frontmatter that is read without a ``version`` key.

The error is an error of the field ``version`` (the enrichment prefix names the doc type and
``field 'version'``, but no line, since the key has none). The svg repair route keys on that
field, ``field 'version'``; the text, which starts with ``version is mandatory``, is the
second part of the signature (feat-307 REQ-003).


### `version_no_frontmatter_message(expected: 'str') -> 'str'`

Return the validator text for a document read with a missing or empty frontmatter.

A ``version:`` line alone, without the ``---`` delimiters, is not a frontmatter block, so the
text tells the reader to add the whole block (feat-307 REQ-003). It starts with
``version is mandatory``, like :func:`version_missing_message`.

