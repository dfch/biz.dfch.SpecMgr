# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the LF text writer ``_textio.write_text_lf`` (feat-331-line-endings, Task 100.110).

ACC-002: the bytes on disk are the UTF-8 encoding of the text with every
``\\r\\n`` and every lone ``\\r`` replaced by ``\\n``, for LF, CRLF, lone CR
and mixed input, with and without a final line break, for an empty text and
for non-ASCII text. The helper writes bytes, so the result does not depend on
the platform and the tests need no patching. A text with a lone surrogate
raises ``UnicodeEncodeError`` before the file is opened, so an existing target
file keeps its bytes.

ACC-001: the module's import graph is the standard library only, pinned with
the shared AST helper ``tests/_import_graph.py`` (also used by
``tests/test_envregistry.py``).
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from biz.dfch.specmgr import _textio
from biz.dfch.specmgr._textio import write_text_lf
from tests._import_graph import non_stdlib_imports

#: ``(name, text, expected bytes)``: every case of ACC-002.
_CASES: tuple[tuple[str, str, bytes], ...] = (
    ("LF with final line break", "a\nb\n", b"a\nb\n"),
    ("LF without final line break", "a\nb", b"a\nb"),
    ("CRLF with final line break", "a\r\nb\r\n", b"a\nb\n"),
    ("CRLF without final line break", "a\r\nb", b"a\nb"),
    ("lone CR with final line break", "a\rb\r", b"a\nb\n"),
    ("lone CR without final line break", "a\rb", b"a\nb"),
    ("mixed with final line break", "a\r\nb\rc\nd\r\n", b"a\nb\nc\nd\n"),
    ("mixed without final line break", "a\nb\r\nc\rd", b"a\nb\nc\nd"),
    ("CR before CRLF", "a\r\r\nb", b"a\n\nb"),
    ("CRLF reversed (LF CR)", "a\n\rb", b"a\n\nb"),
    ("empty text", "", b""),
    ("only line breaks", "\r\n\r\n\n", b"\n\n\n"),
    ("non-ASCII with CRLF", "Grüße\r\n日本語\r\n€\n", "Grüße\n日本語\n€\n".encode()),
    ("non-ASCII outside the BMP", "emoji \U0001f600\r", "emoji \U0001f600\n".encode()),
)


class TestWriteTextLf(unittest.TestCase):
    """The bytes on disk for every input shape of ACC-002."""

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        self.addCleanup(self._directory.cleanup)
        self.path = Path(self._directory.name) / "document.md"

    def test_bytes_on_disk(self) -> None:
        for name, text, expected in _CASES:
            with self.subTest(name):
                write_text_lf(self.path, text)

                self.assertEqual(expected, self.path.read_bytes())

    def test_replaces_an_existing_file(self) -> None:
        self.path.write_bytes(b"old\r\ncontent that is longer than the new one\r\n")

        write_text_lf(self.path, "new\r\n")

        self.assertEqual(b"new\n", self.path.read_bytes())

    def test_creates_a_missing_file(self) -> None:
        self.assertFalse(self.path.exists())

        write_text_lf(self.path, "x\n")

        self.assertEqual(b"x\n", self.path.read_bytes())

    def test_lone_surrogate_raises_and_keeps_the_existing_file(self) -> None:
        original = b"---\nid: x\n---\n\n# Kept\r\n"
        self.path.write_bytes(original)

        with self.assertRaises(UnicodeEncodeError):
            write_text_lf(self.path, "# Title\n\nbroken \ud800 body\n")

        self.assertEqual(original, self.path.read_bytes())

    def test_lone_surrogate_does_not_create_a_missing_file(self) -> None:
        with self.assertRaises(UnicodeEncodeError):
            write_text_lf(self.path, "\udfff")

        self.assertFalse(self.path.exists())

    def test_rejects_a_non_path(self) -> None:
        with self.assertRaises(AssertionError):
            write_text_lf(str(self.path), "x")  # type: ignore[arg-type]

    def test_rejects_non_text(self) -> None:
        with self.assertRaises(AssertionError):
            write_text_lf(self.path, b"x")  # type: ignore[arg-type]


class TestImportGraphPin(unittest.TestCase):
    """ACC-001: ``_textio`` is stdlib-only, so a ``[cli]``-only install can import it."""

    def test_every_import_resolves_to_a_stdlib_module(self) -> None:
        offenders = non_stdlib_imports(Path(_textio.__file__), _textio.__package__ or "")

        self.assertEqual([], offenders, "non-stdlib imports in _textio.py:\n" + "\n".join(offenders))


if __name__ == "__main__":
    unittest.main()
