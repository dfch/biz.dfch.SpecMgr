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

"""The raw-text pre-check of an ``svg`` file or body (feat-275-svg Phase 100, REQ-009).

The pre-check works on the ``str`` (from a file read, or the content a tool receives) and runs
before any XML parsing. It removes the two classic XML attacks without a third-party package:
with no ``<!DOCTYPE`` and no ``<!ENTITY`` in the text there is no DTD, so no external entity can
be fetched and no entity can expand (only the five predefined entities exist).

What it checks, in this order:

1. The text can be encoded as UTF-8 (a lone surrogate cannot).
2. The encoded text is not larger than the body limit and the block limit together. The limits
   themselves are on the two parts and are checked once the parts are known
   (:func:`check_body_size`, and the block limit in ``_block``).
3. The text holds no ``<!DOCTYPE`` and no ``<!ENTITY`` (a plain scan of the whole text).
4. An XML declaration, when present, names no encoding other than UTF-8. A leading byte order
   mark (U+FEFF) is kept and accepted.

The sizes are measured as ``len(text.encode("utf-8"))``. The limits are module constants; there
is no environment variable for them.
"""

from __future__ import annotations

import re

from ._errors import SvgPrecheckError, describe
from ._lines import line_breaks

__all__ = [
    "ENCODING",
    "MAX_BLOCK_BYTES",
    "MAX_BODY_BYTES",
    "check_body_size",
    "check_raw_size",
    "precheck",
]

#: The one accepted encoding, as Python names it.
ENCODING = "utf-8"

#: The largest accepted body (the file text without the specmgr block): 4 MiB of UTF-8.
MAX_BODY_BYTES = 4 * 1024 * 1024

#: The largest accepted specmgr block: 64 KiB of UTF-8.
MAX_BLOCK_BYTES = 64 * 1024

#: The byte order mark as a character; a leading one is kept.
_BOM = "\ufeff"

#: The markers that are rejected anywhere in the raw text.
_FORBIDDEN_MARKERS = ("<!DOCTYPE", "<!ENTITY")

#: The XML declaration at the very start of the text (after an optional byte order mark).
_XML_DECLARATION = re.compile(r"<\?xml\s[^>]*\?>")

#: The ``encoding`` pseudo-attribute inside an XML declaration.
_ENCODING_ATTRIBUTE = re.compile(r"""\sencoding\s*=\s*(["'])([^"']*)\1""")

_NOT_FOUND = -1
_FIRST_LINE = 1


def precheck(text: str) -> bytes:
    """Check the raw text of an ``svg`` file or body before any XML parsing.

    Parameters
    ----------
    text:
        The complete text, as read from a file or received by a tool.

    Returns
    -------
    bytes
        The UTF-8 encoding of ``text``: the bytes every later step parses and slices.

    Raises
    ------
    SvgPrecheckError
        The text cannot be encoded as UTF-8, is larger than both limits together, holds a
        ``<!DOCTYPE`` or ``<!ENTITY``, or declares another encoding.
    """
    assert isinstance(text, str), type(text)

    try:
        result = text.encode(ENCODING)
    except UnicodeEncodeError as error:
        cause = f"the text cannot be encoded as UTF-8 (character at index {error.start})"
        raise SvgPrecheckError(describe(cause, "save the file as UTF-8 text")) from error

    check_raw_size(len(result))

    for marker in _FORBIDDEN_MARKERS:
        index = text.find(marker)
        if index != _NOT_FOUND:
            line = _FIRST_LINE + line_breaks(text, 0, index)
            cause = f"the text contains `{marker}`; a DOCTYPE and entity declarations are not accepted"
            fix = "remove the `<!DOCTYPE ...>` declaration (SVG needs none) and write its entities as plain text"
            raise SvgPrecheckError(describe(cause, fix, line=line))

    _check_encoding_declaration(text)
    return result


def check_raw_size(size: int, what: str = "the text") -> None:
    """Reject a raw text (or file) larger than the body limit and the block limit together.

    ``adopt_svg`` calls it with the size of the source file from ``stat()`` before it reads the
    file into memory (feat-275-svg Task 190.160); :func:`precheck` with the size of the text.

    Parameters
    ----------
    size:
        The size in bytes.
    what:
        What is measured, named in the message (``"the text"`` or ``"the file"``).

    Raises
    ------
    SvgPrecheckError
        ``size`` is larger than :data:`MAX_BODY_BYTES` and :data:`MAX_BLOCK_BYTES` together.
    """
    assert isinstance(size, int), type(size)
    assert size >= 0, size
    assert isinstance(what, str) and what.strip(), what

    if size > MAX_BODY_BYTES + MAX_BLOCK_BYTES:
        cause = (
            f"{what} is {size} bytes, more than the limits of the body ({MAX_BODY_BYTES} bytes) and "
            f"the specmgr block ({MAX_BLOCK_BYTES} bytes) together"
        )
        fix = "reduce the image, for example embed smaller raster images or simplify the paths"
        raise SvgPrecheckError(describe(cause, fix))


def check_body_size(size: int) -> None:
    """Reject a body that is larger than :data:`MAX_BODY_BYTES`.

    Parameters
    ----------
    size:
        The size of the body (the text without the specmgr block) in UTF-8 bytes.

    Raises
    ------
    SvgPrecheckError
        ``size`` is larger than the limit.
    """
    assert isinstance(size, int), type(size)
    assert size >= 0, size

    if size > MAX_BODY_BYTES:
        cause = (
            f"the image (the file without the specmgr block) is {size} bytes, more than the limit of "
            f"{MAX_BODY_BYTES} bytes"
        )
        fix = "reduce the image, for example embed smaller raster images or simplify the paths"
        raise SvgPrecheckError(describe(cause, fix))


def _check_encoding_declaration(text: str) -> None:
    """Reject an XML declaration that names an encoding other than UTF-8."""
    start = len(_BOM) if text.startswith(_BOM) else 0
    declaration = _XML_DECLARATION.match(text, start)
    if declaration is None:
        return
    encoding = _ENCODING_ATTRIBUTE.search(declaration.group(0))
    if encoding is None:
        return
    name = encoding.group(2)
    if name.lower() != ENCODING:
        cause = f"the XML declaration names the encoding `{name}`; only UTF-8 is accepted"
        fix = 'save the file as UTF-8 and write `encoding="UTF-8"` in the XML declaration, or remove the declaration'
        raise SvgPrecheckError(describe(cause, fix, line=_FIRST_LINE))
