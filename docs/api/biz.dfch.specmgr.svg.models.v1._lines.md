# `biz.dfch.specmgr.svg.models.v1._lines`

Map the lines of a composed text back to the lines of the caller's text (feat-275-svg Task 190.130).

The write tools do not check the text the caller submitted as it is: they remove one specmgr
block from it, may insert a root ``title`` and then insert the canonical block, and the complete
result is checked. Each of these steps replaces one contiguous span of the text (a removal or an
insertion), recorded as one :class:`LineEdit`. A :class:`LineMap` is the sequence of edits from
the caller's text to the checked text; called with a line of the checked text it returns the line
of the caller's text, so a rejection names the line the caller sees (REQ-009, REQ-010, REQ-015).

A line that the edits inserted (the new block or the new title) maps to the line the insertion
starts on, the line of the root start tag. A line that a removal joined holds the text before the
removed span and the text after it: called with the byte index of the finding as well, the map
returns the line the removed span ends on for a finding after the span, and the line it starts on
for one before it (feat-275-svg Task 200.120); called with the line alone, it returns the line the
removal starts on.

Lines are counted as expat counts them, because expat reports the line of every finding: ``CRLF``,
a lone ``CR`` and ``LF`` are one line break each (feat-275-svg Task 210.120).

## Classes

### `LineEdit`

One replaced span of a text, counted in lines.

Attributes:
    line: The 1-based line of the text before the edit on which the replaced span starts.
    removed: The number of line breaks in the removed span.
    inserted: The number of line breaks in the inserted span.
    start: The byte index at which the replaced span starts (the same in both texts).
    removed_bytes: The length of the removed span in bytes.
    inserted_bytes: The length of the inserted span in bytes.

**Methods:**

- `back(self, line: 'int', index: 'int | None' = None) -> 'tuple[int, int | None]'`
  Return the position in the text before the edit for a position in the text after it.

  Parameters
  ----------
  line:
      A 1-based line of the text after the edit.
  index:
      The byte index on that line in the text after the edit, or ``None`` when only the line
      is known.

  Returns
  -------
  tuple[int, int | None]
      The 1-based line and the byte index (``None`` when ``index`` is) in the text before the
      edit. A position inside the inserted span maps to the start of the span.


### `LineMap`

The edits from the caller's text to a checked text, in the order they were made.

Calling the map with a line of the checked text returns the line of the caller's text. The
empty map is the identity.

Attributes:
    edits: The edits, the first one made on the caller's text.

**Methods:**

- `then(self, edit: 'LineEdit | None') -> 'LineMap'`
  Return the map extended by ``edit`` (made on the text this map leads to); ``None`` is no edit.

  Parameters
  ----------
  edit:
      The next edit, or ``None``.

  Returns
  -------
  LineMap
      The extended map.


## Functions

### `_breaks_before(data: 'str | bytes', index: 'int') -> 'int'`

Return the number of line breaks (expat's count) in ``data[:index]``.


### `line_breaks(data: 'str | bytes', start: 'int' = 0, end: 'int | None' = None) -> 'int'`

Return the number of line breaks in ``data[start:end]``, counted as expat counts them.

``CRLF``, a lone ``CR`` and ``LF`` are one line break each. The count is the difference of the
counts before ``end`` and before ``start``, so a ``CRLF`` that ``start`` or ``end`` cuts is one
line break in total, counted where its ``CR`` is.

Parameters
----------
data:
    A text, as ``str`` or as UTF-8 ``bytes``.
start:
    The index at which the counted span starts.
end:
    The index after the counted span, or ``None`` for the end of ``data``.

Returns
-------
int
    The number of line breaks.


### `line_edit(data: 'bytes', start: 'int', end: 'int', inserted: 'bytes') -> 'LineEdit'`

Return the :class:`LineEdit` of replacing ``data[start:end]`` with ``inserted``.

Parameters
----------
data:
    The text before the edit, as UTF-8 bytes.
start:
    The byte index at which the replaced span starts.
end:
    The byte index after the replaced span (``start`` for a pure insertion).
inserted:
    The inserted bytes (empty for a pure removal).

Returns
-------
LineEdit
    The edit, counted in lines.

