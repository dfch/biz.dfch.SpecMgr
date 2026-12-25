# `biz.dfch.specmgr.models.md.schema_history`

The schema history of a doc type: format, parser and lazy, cached loader (feat-326 REQ-012/REQ-015).

Every doc type ships a packaged schema history, ``<domain>/data/<d>_schema_history.md``. It is the one
source of the versions a type accepts on read (the versions it lists for the current major; DEC
e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919), of the
JSON-schema ``enum`` of ``version`` and of the conversion steps an agent follows for a document at an
older major or an unlisted version.

The format (checked by :func:`parse_schema_history`, so a broken packaged file fails on its first load and
in the format test):

- the first line is an H1 (``# <title>``);
- then one ``## <version>`` entry per schema version, newest first (strictly descending, no duplicate), each
  version matching :data:`SCHEMA_VERSION_PATTERN` (``<major>.<minor>.0``, no patch level);
- each entry holds exactly the sub-headings :data:`ENTRY_SECTIONS`, in that order, each with non-empty text;
- the ``### Conversion`` text of every entry starts with :data:`CONVERSION_FIRST_STEP` (set only ``version``
  to the current value and run ``validate(full=True)``; convert the body only if that fails) and names no literal
  version to set (:data:`LITERAL_VERSION_TO_SET`);
- headings inside a fenced code block are text, not structure.

The loader is standard-library only and lives in the models layer, because the frontmatter validator needs
the accepted versions and ``models.md`` must not import ``general``. It reads the packaged file through
:mod:`importlib.resources` (the ``general/models/heading_table.py`` precedent) lazily, never at class
definition (a domain package is only partly initialized then), and caches the parsed history per
``(package, file name)`` under a lock. A failed load is never cached.

## Classes

### `SchemaHistory`

A parsed schema history.

Attributes
----------
title:
    The text of the H1.
entries:
    The entries, newest first.

**Methods:**

- `versions_of_major(self, major: 'int') -> 'tuple[str, ...]'`
  The listed versions whose major is ``major``, newest first (the accepted versions, REQ-012).


### `SchemaHistoryEntry`

One ``## <version>`` entry of a schema history.

Attributes
----------
version:
    The schema version the entry describes, e.g. ``"1.1.0"``.
sections:
    The text of each sub-heading of :data:`ENTRY_SECTIONS` (stripped), keyed by the sub-heading. A read-only
    mapping: the parsed history is cached and shared process-wide (feat-326 Phase 190, S2).


## Functions

### `_structural_lines(text: 'str') -> 'list[tuple[int, str, bool]]'`

Return ``(1-based line, line, inside a fence)`` for every line of ``text``.


### `load_schema_history(package: 'str', file_name: 'str') -> 'SchemaHistory'`

Load and parse the packaged schema history ``<package>/data/<file_name>``, once per process.

Parameters
----------
package:
    The domain package that holds the file in its ``data/`` directory, e.g. ``"biz.dfch.specmgr.req"``.
file_name:
    The file name, e.g. ``"req_schema_history.md"``.

Returns
-------
SchemaHistory
    The parsed history.

Raises
------
ValueError
    The file is missing or breaks the format.


### `parse_schema_history(text: 'str', source: 'str' = 'schema history') -> 'SchemaHistory'`

Parse and check the text of a schema history (the format of the module docstring).

Parameters
----------
text:
    The markdown text of the history file.
source:
    A name for the text in error messages (e.g. the file name).

Returns
-------
SchemaHistory
    The parsed history, entries newest first.

Raises
------
ValueError
    The text breaks the format; the message names ``source``, the line and the rule.


### `parse_schema_version(value: 'str') -> 'tuple[int, int]'`

Return ``(major, minor)`` of a schema version, or raise ``ValueError`` when it breaks the grammar.

Parameters
----------
value:
    A version that should match :data:`SCHEMA_VERSION_PATTERN`.

Returns
-------
tuple[int, int]
    The major and the minor component.

Raises
------
ValueError
    ``value`` is not a string matching :data:`SCHEMA_VERSION_PATTERN`.


### `reset_schema_history_cache() -> 'None'`

Clear the cache (test-only hook).


### `schema_history_path(package: 'str', file_name: 'str') -> 'Traversable'`

Return the packaged ``<package>/data/<file_name>`` (nothing is read; the seam tests patch).

