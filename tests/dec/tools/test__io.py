# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for ``dec.tools._io`` (thin file read helpers)."""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path

from biz.dfch.specmgr.dec.models.v1 import DecDocument
from biz.dfch.specmgr.dec.tools._io import load_by_id, read_dec
from biz.dfch.specmgr.dec.tools._paths import DecNotFoundError

from ._helpers import MANDATORY_ROLES_AND_SOURCE

_DOC_TEMPLATE = (
    textwrap.dedent(
        """\
        ---
        id: {id}
        type: dec
        version: 1.0.0
        status: draft
        created: '2026-08-26T00:00:00.000Z'
        updated: '2026-08-26T00:00:00.000Z'
        ---

        # Choose a Document Store

        ## Context and Problem Statement

        The current store cannot serve the dashboard read path.

        ## Decision Outcome

        We chose the document store.
        """
    )
    + MANDATORY_ROLES_AND_SOURCE
)


def _dec_text(id_: str) -> str:
    """Render a minimal, valid decision document's text for the given id."""
    return _DOC_TEMPLATE.format(id=id_)


class TestReadDec(unittest.TestCase):
    """Tests for read_dec."""

    def test_reads_and_parses_a_real_file(self) -> None:
        """read_dec must return a DecDocument matching the file's own content."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            path.write_text(_dec_text("some-id"), encoding="utf-8")

            document = read_dec(path)

            self.assertIsInstance(document, DecDocument)
            self.assertEqual(document.frontmatter.id, "some-id")
            self.assertEqual(document.body.text, "Choose a Document Store")


class TestLoadById(unittest.TestCase):
    """Tests for load_by_id."""

    def test_returns_path_and_parsed_dec(self) -> None:
        """load_by_id must return both the resolved path and the parsed document."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            expected_path = base / "ef" / "doc.md"
            expected_path.parent.mkdir()
            expected_path.write_text(_dec_text("ef-the-id"), encoding="utf-8")

            path, document = load_by_id(base, "ef-the-id")

            self.assertEqual(path, expected_path)
            self.assertEqual(document.frontmatter.id, "ef-the-id")

    def test_raises_not_found_for_unknown_id(self) -> None:
        """load_by_id must raise DecNotFoundError for an id with no matching file."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with self.assertRaises(DecNotFoundError):
                load_by_id(base, "does-not-exist")


if __name__ == "__main__":
    unittest.main()
