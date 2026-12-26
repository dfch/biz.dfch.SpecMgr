# `biz.dfch.specmgr.models.md._util`

Shared, private validation helpers for the ``models.md`` subpackage.

Per DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29, ``models.md`` owns its own small validator helpers;
the schema version helpers follow DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 (amending DEC
c9bd618f-8cf6-4edf-a759-fd81da4c4919).

## Classes

### `SchemaVersionNewerError`

The version validator's error for a version newer than the running SpecMgr knows (REQ-013 case 2).

A plain ``ValueError`` subclass, so pydantic renders it exactly like the other version errors (the text,
:func:`version_newer_message`, is unchanged); its type is what lets ``specmgr lint`` and ``adopt_svg``
recognise the newer case structurally, through :func:`is_schema_version_newer`, without matching text
(feat-326 REQ-014).

**Methods:**

- `add_note(self, object, /)`
  Exception.add_note(note) --
  add a note to the exception

- `with_traceback(self, object, /)`
  Exception.with_traceback(tb) --
  set self.__traceback__ to tb and return self.


## Functions

### `_history_head(expected: 'str', doc_type: 'str') -> 'str'`

The signature, the expected version and the URI that start every history message.


### `blank_to_none(value: 'str | None') -> 'str | None'`

Normalize a blank/whitespace-only string to ``None``.

Used by optional frontmatter fields (``created``, ``updated``) so that
"absent" and "whitespace-only" are treated as the same state.


### `checked_schema_version(version: 'str', token: 'str') -> 'str'`

Return a doc type's explicit current schema version after checking it against its schema token.

Replaces feat-307's ``schema_version_from_token`` (DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC
c9bd618f-8cf6-4edf-a759-fd81da4c4919): the version is declared explicitly per type, since a minor
bump does not change the ``SCHEMA_COMMENT_VERSION`` token (``vN``), and only its major is tied to the
token. Each ``<Type>Frontmatter`` calls this once at class definition, so a mismatch fails at import.

Parameters
----------
version:
    The type's current schema version, ``<major>.<minor>.0`` (no patch level, no leading zero).
token:
    The ``SCHEMA_COMMENT_VERSION`` token of the doc type, ``"v"`` followed by a major of at least 1
    without a leading zero (e.g. ``"v1"``, ``"v2"``, ``"v10"``).

Returns
-------
str
    ``version`` unchanged.

Raises
------
ValueError
    ``token`` is not of the shape ``v<major>``, ``version`` breaks the ``<major>.<minor>.0`` grammar, or
    the major of ``version`` is not the major of ``token``.


### `default_if_blank(value: 'object', default: 'str') -> 'object'`

Normalize a blank/whitespace-only (or ``None``) value to ``default``.

Used as a ``mode="before"`` validator for mandatory-but-defaulted string
fields (``MarkdownFrontmatter.status``) so an explicit but empty YAML key
is treated the same as the key being absent entirely, rather than
reaching the field's own validation with a blank value.


### `is_schema_version_newer(error: 'BaseException') -> 'bool'`

Return whether ``error`` is, or was caused by, a :class:`SchemaVersionNewerError` (feat-326 REQ-014).

Walks ``error`` and its ``__cause__``/``__context__`` chain: the parse paths re-raise the enriched
``ValidationError`` (and the tool wrapping) ``from`` the original one, whose line error keeps the raised
exception in its ``ctx["error"]``. A failure reconstructed by the read cache has no chain, so a caller
that needs the answer parses the text itself (``specmgr lint`` and ``adopt_svg`` do).


### `version_history_message(expected: 'str', doc_type: 'str', found: 'object') -> 'str'`

Return the validator text for a ``version`` value of the history case (REQ-013 cases 1 and 3).

The signature, the expected (current) version, the schema history URI and the fix come first and the
found value (``!r``, so a value with line breaks stays on one line) last, so the 300-character cap of
``ValidateResult`` can cut only the tail. The text is frozen by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2.


### `version_missing_message(expected: 'str', doc_type: 'str') -> 'str'`

Return the validator text for a frontmatter that is read without a ``version`` key (history case).

The error is an error of the field ``version`` (the enrichment prefix names the doc type and
``field 'version'``, but no line, since the key has none). Frozen by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2.


### `version_newer_message(expected: 'str', found: 'object') -> 'str'`

Return the validator text for a version newer than the running SpecMgr knows (REQ-013 case 2).

Either a newer SpecMgr wrote the document (upgrade, touch nothing) or the version was raised by hand
(ask the user; on confirmation set the line to the current version). Frozen by DEC
e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2.


### `version_no_frontmatter_message(expected: 'str', doc_type: 'str') -> 'str'`

Return the validator text for a document read with a missing or empty frontmatter (history case).

A ``version:`` line alone, without the ``---`` delimiters, is not a frontmatter block, so the text tells
the reader to add the whole block. Frozen by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 (shortened by three
characters in feat-326 Phase 190, I1, for a margin under the 300-character cap).

