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
starts on, the line of the root start tag; a line that a removal joined maps to the line the
removal starts on.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["LineEdit", "LineMap", "line_edit"]

_LINE_BREAK = b"\n"
_FIRST_LINE = 1


@dataclass(frozen=True)
class LineEdit:
    """One replaced span of a text, counted in lines.

    Attributes:
        line: The 1-based line of the text before the edit on which the replaced span starts.
        removed: The number of line breaks in the removed span.
        inserted: The number of line breaks in the inserted span.
    """

    line: int
    removed: int
    inserted: int

    def __post_init__(self) -> None:
        """Assert the shape: a 1-based line and counts that are not negative."""
        assert self.line >= _FIRST_LINE, self.line
        assert self.removed >= 0, self.removed
        assert self.inserted >= 0, self.inserted

    def back(self, line: int) -> int:
        """Return the line of the text before the edit for ``line`` of the text after it.

        Parameters
        ----------
        line:
            A 1-based line of the text after the edit.

        Returns
        -------
        int
            The 1-based line of the text before the edit.
        """
        assert line >= _FIRST_LINE, line

        if line <= self.line:
            result = line
        elif line > self.line + self.inserted:
            result = line - self.inserted + self.removed
        else:
            result = self.line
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
        line=_FIRST_LINE + data.count(_LINE_BREAK, 0, start),
        removed=data.count(_LINE_BREAK, start, end),
        inserted=inserted.count(_LINE_BREAK),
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

    def __call__(self, line: int) -> int:
        """Return the 1-based line of the caller's text for ``line`` of the checked text."""
        assert isinstance(line, int) and line >= _FIRST_LINE, line

        result = line
        for edit in reversed(self.edits):
            result = edit.back(result)
        return result
