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

"""The failure exceptions of the ``svg`` parser (feat-275-svg Phase 100).

The shared failure channels (``_CAUGHT_EXCEPTIONS`` in ``general/models/validate_result.py``, the
``DocCache`` failure caching, the ``list_<d>`` failed rows) catch ``AssertionError``,
``pydantic.ValidationError`` and ``yaml.YAMLError``. They are not changed for ``svg``. Instead,
every failure of the ``svg`` parser that is not a frontmatter error is raised as a subclass of one
:class:`SvgParseError`, which is an ``AssertionError``.

``DocCache`` re-raises a cached failure as a fresh exception built with ``type(exc)(*exc.args)``.
Every class here is therefore constructible from its message alone: no class adds an
``__init__`` parameter, and no class keeps state outside ``args``. :class:`SvgSyntaxError`
carries the expat error only through ``__cause__`` and copies the line and the column into its
message.

Every message has the same shape, built by :func:`describe`: what was found, where (a 1-based
file line, when one is known), and the fix. A message is never longer than
:data:`MAX_MESSAGE_CHARS`, so the 300-character cap of the non-raising ``ValidateResult`` (with
the longest tool label in front) never cuts into the line or the fix (feat-275-svg Task 190.140):
when a cause is too long (an element name or a URL of the content), the cause is shortened, never
the line or the fix.

The line is the line of the text the caller submitted. A tool that composes a new text from it
(removes one specmgr block, inserts a root ``title``, inserts the block) before the checks run
reports through :func:`reported_lines`: inside that context every line :func:`describe` writes is
mapped back to the caller's text (feat-275-svg Task 190.130). The mapping is a context variable,
so concurrent tool calls in other threads are not affected.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from xml.parsers import expat

__all__ = [
    "MAX_MESSAGE_CHARS",
    "SvgBlockError",
    "SvgNotAdoptedError",
    "SvgParseError",
    "SvgPrecheckError",
    "SvgRootError",
    "SvgSecurityError",
    "SvgSyntaxError",
    "SvgTitleError",
    "describe",
    "reported_line",
    "reported_lines",
    "syntax_error",
]

#: The first file line; line references are 1-based.
_FIRST_LINE = 1

#: The longest message :func:`describe` builds. The generic ``validate`` tool and every tool that
#: returns a ``ValidateResult`` cap its message at 300 characters. The longest tool label on such a
#: capped path is ``"svg create_svg (body): "`` (23 characters; ``"svg adopt_svg (body): "`` 22,
#: ``"svg validate (body): "`` 21, ``"svg update (body): "`` 19,
#: ``"svg edit (body): "`` 17), so 260 keep every message whole with room to spare.
#: ``set_status``/``set_classification`` (label ``"svg set_classification (frontmatter): "``, 38)
#: raise and are not capped (feat-275-svg Task 250.110, full review D7).
MAX_MESSAGE_CHARS = 260

_PREFIX = "svg: "
_FIX_SEPARATOR = "; fix: "
_ELLIPSIS = "..."

#: The shortest cause :func:`describe` keeps when it has to shorten one.
_MIN_CAUSE_CHARS = 40

#: The mapping from a line of the checked text to a line of the caller's text, when one is active.
_LINE_MAP: ContextVar[Callable[[int, int | None], int] | None] = ContextVar("svg_line_map", default=None)


@contextmanager
def reported_lines(line_map: Callable[[int, int | None], int] | None) -> Iterator[None]:
    """Map every line :func:`describe` writes inside the context through ``line_map`` (Task 190.130).

    Parameters
    ----------
    line_map:
        Maps a 1-based line of the text being checked (and the byte index of the cause, when
        known) to the 1-based line of the text the caller submitted; ``None`` reports the lines
        unchanged.

    Yields
    ------
    None
        The context in which the mapping is active.
    """
    token = _LINE_MAP.set(line_map)
    try:
        yield
    finally:
        _LINE_MAP.reset(token)


def reported_line(line: int, index: int | None = None) -> int:
    """Return ``line`` as it is reported: mapped by the active :func:`reported_lines` context, if any.

    Parameters
    ----------
    line:
        A 1-based line of the text being checked.
    index:
        The byte index of the cause in the text being checked, or ``None``; it places a cause on a
        line from which a block was removed (feat-275-svg Task 200.120).

    Returns
    -------
    int
        The 1-based line of the caller's text.
    """
    assert isinstance(line, int) and line >= _FIRST_LINE, line
    assert index is None or (isinstance(index, int) and index >= 0), index

    line_map = _LINE_MAP.get()
    result = line if line_map is None else line_map(line, index)
    assert result >= _FIRST_LINE, result
    return result


class SvgParseError(AssertionError):
    """An ``svg`` file or body is not accepted; the message names the cause and the fix."""


class SvgPrecheckError(SvgParseError):
    """The text is not in the accepted input form: its encoding, a DOCTYPE or an entity, or its size."""


class SvgSyntaxError(SvgParseError):
    """The text is not well-formed XML; the expat error is the ``__cause__``."""


class SvgRootError(SvgParseError):
    """The root element is not an unprefixed ``svg`` element with content in the SVG namespace."""


class SvgBlockError(SvgParseError):
    """The specmgr block is present but not accepted (count, element, content, size)."""


class SvgNotAdoptedError(SvgParseError):
    """The file has no specmgr block: it is an SVG file, but not a specmgr document yet."""


class SvgSecurityError(SvgParseError):
    """The content is not within the closed security allowlist."""


class SvgTitleError(SvgParseError):
    """The root ``title`` element is missing, empty, or present where none may be."""


def describe(cause: str, fix: str, *, line: int | None = None, index: int | None = None, note: str = "") -> str:
    """Build one failure message: the cause, the file line when known, and the fix.

    The message is at most :data:`MAX_MESSAGE_CHARS` long: a cause that does not fit is shortened
    (ending in ``...``); ``note``, the line and the fix are always kept whole. The line is mapped by
    the active :func:`reported_lines` context, if any.

    Parameters
    ----------
    cause:
        What was found, as one clause without a final full stop.
    fix:
        What the author does about it, as one clause without a final full stop.
    line:
        The 1-based line the cause is on in the checked text, or ``None`` when no single line
        applies.
    index:
        The byte index of the cause in the checked text, or ``None``; passed on to
        :func:`reported_line` with ``line``.
    note:
        A remark kept whole after the cause (for example the number of further findings).

    Returns
    -------
    str
        ``"svg: {cause}{note} (file line {line}); fix: {fix}"``, without the line part when
        ``line`` is ``None``.
    """
    assert isinstance(cause, str) and cause.strip(), cause
    assert isinstance(fix, str) and fix.strip(), fix
    assert line is None or (isinstance(line, int) and line >= _FIRST_LINE), line
    assert isinstance(note, str), type(note)

    where = "" if line is None else f" (file line {reported_line(line, index)})"
    tail = f"{note}{where}{_FIX_SEPARATOR}{fix}"
    room = MAX_MESSAGE_CHARS - len(_PREFIX) - len(tail)
    assert room >= _MIN_CAUSE_CHARS, (room, tail)
    if len(cause) > room:
        cause = cause[: room - len(_ELLIPSIS)].rstrip() + _ELLIPSIS
    result = f"{_PREFIX}{cause}{tail}"
    return result


def syntax_error(error: expat.ExpatError, *, index: int | None = None) -> SvgSyntaxError:
    """Build the :class:`SvgSyntaxError` for an expat error (raise it ``from`` that error).

    The expat error itself is not kept on the result: its text, line and column are copied into
    the message, so the result is rebuilt unchanged by ``type(exc)(*exc.args)``.

    Parameters
    ----------
    error:
        The error ``xml.parsers.expat`` raised for text that is not well-formed XML.
    index:
        The byte index of the error (the parser's ``ErrorByteIndex``), or ``None``.

    Returns
    -------
    SvgSyntaxError
        The failure to raise.
    """
    assert isinstance(error, expat.ExpatError), type(error)

    reason = expat.ErrorString(error.code)
    cause = f"the text is not well-formed XML: {reason}, at column {error.offset + 1}"
    fix = "export the image again, or repair the file; a truncated file ends before the closing `</svg>`"
    position = None if index is None or index < 0 else index
    result = SvgSyntaxError(describe(cause, fix, line=error.lineno, index=position))
    return result
