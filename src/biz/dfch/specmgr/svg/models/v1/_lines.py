# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Map the lines of a composed text back to the lines of the caller's text (feat-275-svg Task 190.130).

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
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["LineEdit", "LineMap", "line_breaks", "line_edit"]

_FIRST_LINE = 1


@dataclass(frozen=True)
class LineEdit:
    """One replaced span of a text, counted in lines.

    Attributes:
        line: The 1-based line of the text before the edit on which the replaced span starts.
        removed: The number of line breaks in the removed span.
        inserted: The number of line breaks in the inserted span.
        start: The byte index at which the replaced span starts (the same in both texts).
        removed_bytes: The length of the removed span in bytes.
        inserted_bytes: The length of the inserted span in bytes.
    """

    line: int
    removed: int
    inserted: int
    start: int = 0
    removed_bytes: int = 0
    inserted_bytes: int = 0

    def __post_init__(self) -> None:
        """Assert the shape: a 1-based line and counts that are not negative."""
        assert self.line >= _FIRST_LINE, self.line
        assert self.removed >= 0, self.removed
        assert self.inserted >= 0, self.inserted
        assert self.start >= 0, self.start
        assert self.removed_bytes >= 0, self.removed_bytes
        assert self.inserted_bytes >= 0, self.inserted_bytes

    def back(self, line: int, index: int | None = None) -> tuple[int, int | None]:
        """Return the position in the text before the edit for a position in the text after it.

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
        """
        assert line >= _FIRST_LINE, line
        assert index is None or index >= 0, index

        if index is not None:
            if index < self.start:
                result_before = (line, index)
                return result_before
            inserted_end = self.start + self.inserted_bytes
            if index >= inserted_end:
                result_after = (line - self.inserted + self.removed, index - self.inserted_bytes + self.removed_bytes)
                return result_after
            result_inside = (self.line, self.start)
            return result_inside
        if line <= self.line:
            result = (line, None)
        elif line > self.line + self.inserted:
            result = (line - self.inserted + self.removed, None)
        else:
            result = (self.line, None)
        return result


def line_breaks(data: str | bytes, start: int = 0, end: int | None = None) -> int:
    """Return the number of line breaks in ``data[start:end]``, counted as expat counts them.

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
    """
    assert isinstance(data, (str, bytes)), type(data)
    stop = len(data) if end is None else end
    assert 0 <= start <= stop <= len(data), (start, stop, len(data))

    result = _breaks_before(data, stop) - _breaks_before(data, start)
    return result


def _breaks_before(data: str | bytes, index: int) -> int:
    """Return the number of line breaks (expat's count) in ``data[:index]``."""
    if isinstance(data, bytes):
        result_bytes = data.count(b"\n", 0, index) + data.count(b"\r", 0, index) - data.count(b"\r\n", 0, index)
        return result_bytes
    result = data.count("\n", 0, index) + data.count("\r", 0, index) - data.count("\r\n", 0, index)
    return result


def line_edit(data: bytes, start: int, end: int, inserted: bytes) -> LineEdit:
    """Return the :class:`LineEdit` of replacing ``data[start:end]`` with ``inserted``.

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
    """
    assert isinstance(data, bytes), type(data)
    assert 0 <= start <= end <= len(data), (start, end, len(data))
    assert isinstance(inserted, bytes), type(inserted)

    result = LineEdit(
        line=_FIRST_LINE + line_breaks(data, 0, start),
        removed=line_breaks(data, start, end),
        inserted=line_breaks(inserted),
        start=start,
        removed_bytes=end - start,
        inserted_bytes=len(inserted),
    )
    return result


@dataclass(frozen=True)
class LineMap:
    """The edits from the caller's text to a checked text, in the order they were made.

    Calling the map with a line of the checked text returns the line of the caller's text. The
    empty map is the identity.

    Attributes:
        edits: The edits, the first one made on the caller's text.
    """

    edits: tuple[LineEdit, ...] = ()

    def then(self, edit: LineEdit | None) -> LineMap:
        """Return the map extended by ``edit`` (made on the text this map leads to); ``None`` is no edit.

        Parameters
        ----------
        edit:
            The next edit, or ``None``.

        Returns
        -------
        LineMap
            The extended map.
        """
        assert edit is None or isinstance(edit, LineEdit), type(edit)

        result = self if edit is None else LineMap(edits=(*self.edits, edit))
        return result

    def __call__(self, line: int, index: int | None = None) -> int:
        """Return the 1-based line of the caller's text for ``line`` of the checked text.

        ``index``, the byte index of the finding in the checked text, places a finding on a line
        that a removal joined (Task 200.120); without it, such a finding maps to the line the
        removal starts on.
        """
        assert isinstance(line, int) and line >= _FIRST_LINE, line
        assert index is None or (isinstance(index, int) and index >= 0), index

        result = line
        position = index
        for edit in reversed(self.edits):
            result, position = edit.back(result, position)
        return result
