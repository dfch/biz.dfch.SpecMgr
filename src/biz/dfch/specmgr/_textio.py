# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Private, stdlib-only text-file writer with LF line endings on every platform (feat-331).

Every file that specmgr writes from text goes through ``write_text_lf``
(REQ-003). ``Path.write_text`` without ``newline=`` translates every ``\\n``
to the platform's line separator (``\\r\\n`` on Windows), and it opens and
truncates the file before it encodes the text, so an encoding failure (for
example a lone surrogate) leaves an empty file. ``write_text_lf`` instead
replaces every ``\\r\\n`` and every lone ``\\r`` with ``\\n``, encodes the
whole text as UTF-8 and only then writes the bytes with ``Path.write_bytes``:
no newline translation layer is involved, the bytes on disk do not depend on
the platform or on how the text arrived, and an encoding failure raises
``UnicodeEncodeError`` before the target file is opened, so an existing file
keeps its bytes.

Placement and import constraints: this module is top-level, a sibling of
``_paths.py`` and ``_envregistry.py``, and imports nothing beyond the
standard library, so the CLI commands can use it in a ``[cli]``-only install
(``general/tools/__init__.py`` imports every ``@mcp.tool()`` module and so the
third-party ``mcp`` package). ``tests/test_textio.py`` pins the stdlib-only
import graph with an AST walk, and ``tests/test_text_write_guard.py`` scans
``src/`` for the common text-write forms (``write_text``, a text-mode
``open``), so that a new one fails the suite (REQ-004); it is a lint, not a
proof that no code writes text any other way.
"""

from __future__ import annotations

from pathlib import Path

#: The line ending that ``write_text_lf`` writes.
LINE_FEED = "\n"

#: The Windows line ending that ``write_text_lf`` replaces with ``LINE_FEED``.
CARRIAGE_RETURN_LINE_FEED = "\r\n"

#: The lone carriage return that ``write_text_lf`` replaces with ``LINE_FEED``.
CARRIAGE_RETURN = "\r"

#: The encoding of every file that ``write_text_lf`` writes.
ENCODING = "utf-8"


def write_text_lf(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` as UTF-8 with LF line endings only, on every platform.

    Every ``\\r\\n`` and every lone ``\\r`` in ``text`` becomes ``\\n``. The
    whole text is encoded before the file is opened, so an encoding failure
    leaves an existing file unchanged.

    Args:
        path: The file to write; created if missing, replaced if present.
        text: The text to write.

    Raises:
        UnicodeEncodeError: ``text`` holds a character that UTF-8 cannot
            encode (a lone surrogate); the file is not opened.
    """
    assert isinstance(path, Path), type(path)
    assert isinstance(text, str), type(text)

    data = text.replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED).replace(CARRIAGE_RETURN, LINE_FEED).encode(ENCODING)
    path.write_bytes(data)
