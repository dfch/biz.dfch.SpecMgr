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

"""The line-range splice of an ``svg`` body for the generic ``update`` tool (feat-275-svg Task 150.100).

The coordinates are the ones of every other domain: the lines of ``str.splitlines()`` of the body
that ``get_svg(raw=True)`` returns (the same lines ``get_svg(raw=True, numbered=True)`` numbers),
and the coordinate checks and their messages are those of the shared
``general.tools._splice.splice_body``. The one difference is what happens to the lines outside the
range. The markdown splice rejoins every line with ``"\\n"`` and ends the body with one line break;
for an ``svg`` body that would change characters outside the addressed range whenever the body does
not end with a line break (most diagram exports end directly after ``</svg>``) or a line ends with
another line terminator ``splitlines`` knows (U+0085, U+2028, U+2029, which XML allows in text).
REQ-005 P2 and ACC-010 require that only the addressed part of the body changes, so
:func:`splice_svg_body` keeps every line outside the range with its own terminator and keeps the
body's final line break, or its absence, as it was.

:func:`changed_range` gives the range a snippet describes when the stored body differs from the
splice result by more than the range: a specmgr block in the submitted fragment is removed after
the splice (REQ-012), so the stored body is then the splice result without that block.
"""

from __future__ import annotations

from ...general.tools._splice import splice_body

__all__ = ["changed_range", "splice_svg_body"]

#: The 1-based first body line.
_MIN_LINE = 1

#: The line break an inserted line ends with (the shared splice's join string).
_LINE_BREAK = "\n"


def _terminator(line: str) -> str:
    """Return the line terminator of ``line`` (one element of ``splitlines(keepends=True)``), or ``""``."""
    content = line.splitlines()[0] if line else ""
    result = line[len(content) :]
    return result


def splice_svg_body(current_body: str, offset: int, limit: int | None, content: str) -> str:
    """Replace the body-line range ``offset..offset + limit - 1`` of ``current_body`` with ``content``.

    The range contract of ``general.tools._splice.splice_body`` (``limit`` omitted = through the
    last line, ``0`` = a pure insert, ``offset = N + 1`` = append, an empty ``content`` deletes the
    range); the inserted lines are ``content.splitlines()``, each ended with ``"\\n"``. Every line
    outside the range keeps its own terminator, and the result ends with a line break exactly when
    ``current_body`` does (see the module docstring).

    Parameters
    ----------
    current_body:
        The stored body (the text ``get_svg(raw=True)`` returns).
    offset:
        The 1-based first line of the range; allowed ``1..N + 1``.
    limit:
        The number of lines of the range, ``0`` for a pure insert, or ``None`` for through the last
        line.
    content:
        The replacement fragment.

    Returns
    -------
    str
        The spliced body.

    Raises
    ------
    ValueError
        Misused coordinates, with the messages of the shared ``splice_body``.
    """
    assert isinstance(current_body, str), type(current_body)
    assert isinstance(offset, int), type(offset)
    assert limit is None or isinstance(limit, int), type(limit)
    assert isinstance(content, str), type(content)

    # The coordinate checks and their messages are the shared ones; its result is not used.
    splice_body(current_body, offset, limit, content)

    lines = current_body.splitlines(keepends=True)
    drop_count = limit if limit is not None else len(lines) - offset + _MIN_LINE
    before = lines[: offset - _MIN_LINE]
    after = lines[offset - _MIN_LINE + drop_count :]
    merged = before + [f"{line}{_LINE_BREAK}" for line in content.splitlines()] + after
    # Only the stored last line can lack a terminator; it needs one when lines follow it (append).
    for index in range(len(merged) - 1):
        if not _terminator(merged[index]):
            merged[index] = f"{merged[index]}{_LINE_BREAK}"
    ends_without_break = bool(lines) and not _terminator(lines[-1])
    if not after and merged and ends_without_break:
        last = merged[-1]
        merged[-1] = last[: len(last) - len(_terminator(last))]
    result = "".join(merged)
    return result


def changed_range(pre_body: str, post_body: str) -> tuple[int, int]:
    """Return the smallest line range of ``pre_body`` whose replacement gives ``post_body``.

    The lines are ``splitlines()`` lines, as for every coordinate of ``update``: the range starts
    after the longest common leading run of lines and ends before the longest common trailing run
    that does not overlap it.

    Parameters
    ----------
    pre_body:
        The body before the change.
    post_body:
        The body after the change.

    Returns
    -------
    tuple[int, int]
        ``(offset, limit)`` in the coordinates of ``update`` on ``pre_body``; ``limit`` may be ``0``
        (a pure insert).
    """
    assert isinstance(pre_body, str), type(pre_body)
    assert isinstance(post_body, str), type(post_body)

    pre_lines = pre_body.splitlines()
    post_lines = post_body.splitlines()
    shortest = min(len(pre_lines), len(post_lines))
    leading = 0
    while leading < shortest and pre_lines[leading] == post_lines[leading]:
        leading += 1
    trailing = 0
    while trailing < shortest - leading and pre_lines[-1 - trailing] == post_lines[-1 - trailing]:
        trailing += 1
    result = (leading + _MIN_LINE, len(pre_lines) - leading - trailing)
    return result
