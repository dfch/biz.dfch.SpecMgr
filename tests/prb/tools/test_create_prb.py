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

"""Tests for the ``create_prb`` ``@mcp.tool()`` wrapper (Task 3.3)."""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS
from biz.dfch.specmgr.prb.models.v1 import PrbFrontmatter as _SchemaFrontmatter
from biz.dfch.specmgr.prb.models.v1 import PrbDocument, PrbFrontmatter, parse_prb
from biz.dfch.specmgr.prb.tools._paths import prb_base_dir
from biz.dfch.specmgr.prb.tools.create_prb import create_prb
from biz.dfch.specmgr.prb.tools.get_prb import get_prb

_MINIMAL_BODY = textwrap.dedent(
    """\
    # Simple Problem Statement

    The current process is causing delays, for users because of missing automation.

    ## Current State

    ### Summary

    Something is wrong.

    ## Gap

    There is a gap.

    ## Future State

    It will be fixed.
    """
)

_MALFORMED_BODY = "# Title\n\nJust a paragraph, no recognized problem statement sections.\n"

_MISSING_FUTURE_STATE_BODY = textwrap.dedent(
    """\
    # Simple Problem Statement

    The current process is causing delays, for users because of missing automation.

    ## Current State

    ### Summary

    Something is wrong.

    ## Gap

    There is a gap.
    """
)


class TempPrbDirTestCase(unittest.TestCase):
    """Common fixture: a temp dir set as the docs root via SPECMGR_DOCS_DIR."""

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: str(self.docs_root)}))


class TestCreatePrb(TempPrbDirTestCase):
    """Tests for the create_prb tool."""

    def test_builds_frontmatter_and_returns_document(self) -> None:
        """create_prb must build the entire frontmatter itself (id/type/status/timestamps/version)."""
        result = create_prb(_MINIMAL_BODY)

        self.assertIsInstance(result, PrbFrontmatter)
        self.assertNotIsInstance(result, PrbDocument)
        self.assertFalse(hasattr(result, "body"))
        self.assertIsNotNone(result.id)
        self.assertEqual(result.type, "prb")
        self.assertEqual(result.status, "draft")
        self.assertIsNotNone(result.created)
        self.assertEqual(result.created, result.updated)
        self.assertEqual(result.version, _SchemaFrontmatter.SCHEMA_VERSION)
        self.assertEqual(result.version, "2.0.0" if result.type in ("uc", "qa") else "1.0.0")

        fetched = get_prb(result.id)
        self.assertEqual(fetched.body.text, "Simple Problem Statement")

    def test_writes_expected_filename(self) -> None:
        """create_prb must write the prefix-less f'{id}-{slug}.md' in the id's shard dir under docs/prb/en/,
        leaving nothing directly under docs/prb/ or docs/prb/en/ (feat-245, ACC-001)."""
        result = create_prb(_MINIMAL_BODY)

        expected_path = prb_base_dir("en") / result.id[:2] / f"{result.id}-simple-problem-statement.md"
        self.assertTrue(expected_path.exists())
        self.assertEqual(list((self.docs_root / "prb").glob("*.md")), [])
        self.assertEqual(list((self.docs_root / "prb" / "en").glob("*.md")), [])

    def test_written_file_round_trips_via_parse_prb(self) -> None:
        """The written file must parse back into an equivalent document."""
        result = create_prb(_MINIMAL_BODY)

        expected_path = prb_base_dir("en") / result.id[:2] / f"{result.id}-simple-problem-statement.md"
        on_disk = parse_prb(expected_path.read_text(encoding="utf-8"))

        self.assertEqual(on_disk.frontmatter.id, result.id)
        self.assertEqual(on_disk.frontmatter.status, "draft")
        self.assertEqual(on_disk.body.text, "Simple Problem Statement")
        self.assertIn("Something is wrong.", on_disk.body.current_state.summary.text)

    def test_creates_base_dir_if_missing(self) -> None:
        """create_prb must create the problem statement base directory if it does not exist yet."""
        self.assertFalse(prb_base_dir().exists())

        create_prb(_MINIMAL_BODY)

        self.assertTrue(prb_base_dir().is_dir())

    def test_invalid_content_returns_validate_result_and_writes_nothing(self) -> None:
        """A structurally invalid body must return ``ValidateResult(valid=False, ...)`` and write no
        file at all (feat-204-create-error, Phase 110)."""
        result = create_prb(_MALFORMED_BODY)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertTrue(message)
        self.assertIn("prb create_prb (body): ", message)
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertFalse(prb_base_dir().exists())

    def test_missing_mandatory_section_returns_validate_result_and_writes_nothing(self) -> None:
        """A body missing the mandatory `## Future State` section must return
        ``ValidateResult(valid=False, ...)`` and write nothing (feat-204-create-error, Phase 110)."""
        result = create_prb(_MISSING_FUTURE_STATE_BODY)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertTrue(message)
        self.assertIn("prb create_prb (body): ", message)
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertFalse(prb_base_dir().exists())


if __name__ == "__main__":
    unittest.main()
