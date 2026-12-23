# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for ``dec.tools._write.write_dec_file`` (shared create/update write helper)."""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path

from biz.dfch.specmgr.dec.models.v1 import DecFrontmatter, parse_dec
from biz.dfch.specmgr.dec.tools._write import write_dec_file

from ._helpers import MANDATORY_ROLES_AND_SOURCE

_BODY = (
    textwrap.dedent(
        """\
        # Choose a Document Store

        ## Context and Problem Statement

        The current store cannot serve the dashboard read path.

        ## Decision Outcome

        We chose the document store.
        """
    )
    + MANDATORY_ROLES_AND_SOURCE
)


class TestWriteDecFile(unittest.TestCase):
    """Tests for write_dec_file."""

    def test_writes_frontmatter_and_body_that_round_trips(self) -> None:
        """The written file must parse back into an equivalent document."""
        frontmatter = DecFrontmatter(
            id="some-id",
            type="dec",
            status="draft",
            created="2026-08-14T10:00:00.000Z",
            updated="2026-08-14T10:00:00.000Z",
            version="1.0.0",
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            write_dec_file(path, frontmatter, _BODY)

            self.assertTrue(path.exists())
            document = parse_dec(path.read_text(encoding="utf-8"))
            self.assertEqual(document.frontmatter.id, "some-id")
            self.assertEqual(document.frontmatter.status, "draft")
            self.assertEqual(document.body.text, "Choose a Document Store")

    def test_file_ends_with_exactly_one_trailing_newline(self) -> None:
        """The written file must end with exactly one trailing newline."""
        frontmatter = DecFrontmatter(id="some-id")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.md"
            write_dec_file(path, frontmatter, _BODY)

            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.endswith("\n"))
            self.assertFalse(text.endswith("\n\n"))


if __name__ == "__main__":
    unittest.main()
