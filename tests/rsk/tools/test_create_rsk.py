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

"""Tests for the ``create_rsk`` ``@mcp.tool()`` wrapper (Task 3.3)."""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS
from biz.dfch.specmgr.rsk.models.v1 import RskFrontmatter as _SchemaFrontmatter
from biz.dfch.specmgr.rsk.models.v1 import RskDocument, RskFrontmatter, parse_rsk
from biz.dfch.specmgr.rsk.tools._paths import rsk_base_dir
from biz.dfch.specmgr.rsk.tools.create_rsk import create_rsk
from biz.dfch.specmgr.rsk.tools.get_rsk import get_rsk

from ._helpers import MANDATORY_SOURCE

_MINIMAL_BODY = (
    textwrap.dedent(
        """\
        # Sample Risk

        ## Cause

        A root condition.

        ## Trigger

        An event that sets the risk in motion.

        ## Consequence

        A bounded consequence.

        ## Scope

        - Sample subsystem

        ## Initial Assessment

        ### Probability 4

        ### Impact 3

        ## Strategy

        reduce

        ## Mitigation

        Sample treatment measures.

        ## Residual Assessment

        ### Probability 2

        ### Impact 3
        """
    )
    + MANDATORY_SOURCE
)

_MALFORMED_BODY = "# Title\n\nJust a paragraph, no recognized risk sections.\n"

_INVALID_STRATEGY_BODY = _MINIMAL_BODY.replace("reduce\n", "tolerate\n")

_OUT_OF_RANGE_PROBABILITY_BODY = _MINIMAL_BODY.replace("### Probability 4", "### Probability 6")

_ZERO_SCOPE_BODY = _MINIMAL_BODY.replace("- Sample subsystem\n", "")


class TempRskDirTestCase(unittest.TestCase):
    """Common fixture: a temp dir set as the docs root via SPECMGR_DOCS_DIR."""

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: str(self.docs_root)}))


class TestCreateRsk(TempRskDirTestCase):
    """Tests for the create_rsk tool."""

    def test_builds_frontmatter_and_returns_document(self) -> None:
        """create_rsk must build the entire frontmatter itself (id/type/status/timestamps/version)."""
        result = create_rsk(_MINIMAL_BODY)

        self.assertIsInstance(result, RskFrontmatter)
        self.assertNotIsInstance(result, RskDocument)
        self.assertFalse(hasattr(result, "body"))
        self.assertIsNotNone(result.id)
        self.assertEqual(result.type, "rsk")
        self.assertEqual(result.status, "open")
        self.assertIsNotNone(result.created)
        self.assertEqual(result.created, result.updated)
        self.assertEqual(result.version, _SchemaFrontmatter.SCHEMA_VERSION)
        self.assertEqual(result.version, "2.0.0" if result.type in ("uc", "qa") else "1.0.0")

        fetched = get_rsk(result.id)
        self.assertEqual(fetched.body.text, "Sample Risk")

    def test_writes_expected_filename(self) -> None:
        """create_rsk must write the prefix-less f'{id}-{slug}.md' in the id's shard dir under docs/rsk/en/,
        leaving nothing directly under docs/rsk/ or docs/rsk/en/ (feat-245, ACC-001)."""
        result = create_rsk(_MINIMAL_BODY)

        expected_path = rsk_base_dir("en") / result.id[:2] / f"{result.id}-sample-risk.md"
        self.assertTrue(expected_path.exists())
        self.assertEqual(list((self.docs_root / "rsk").glob("*.md")), [])
        self.assertEqual(list((self.docs_root / "rsk" / "en").glob("*.md")), [])

    def test_written_file_round_trips_via_parse_rsk(self) -> None:
        """The written file must parse back into an equivalent document."""
        result = create_rsk(_MINIMAL_BODY)

        expected_path = rsk_base_dir("en") / result.id[:2] / f"{result.id}-sample-risk.md"
        on_disk = parse_rsk(expected_path.read_text(encoding="utf-8"))

        self.assertEqual(on_disk.frontmatter.id, result.id)
        self.assertEqual(on_disk.frontmatter.status, "open")
        self.assertEqual(on_disk.body.text, "Sample Risk")
        self.assertEqual(on_disk.body.initial_assessment.level, "high")
        self.assertEqual(on_disk.body.residual_assessment.level, "medium")
        self.assertEqual(on_disk.body.strategy.value.text, "reduce")
        self.assertEqual([item.text for item in on_disk.body.scope.items], ["Sample subsystem"])

    def test_creates_base_dir_if_missing(self) -> None:
        """create_rsk must create the risk base directory if it does not exist yet."""
        self.assertFalse(rsk_base_dir().exists())

        create_rsk(_MINIMAL_BODY)

        self.assertTrue(rsk_base_dir().is_dir())

    def test_invalid_content_returns_validate_result_and_writes_nothing(self) -> None:
        """A structurally invalid body must return ``ValidateResult(valid=False, ...)`` and write no
        file at all (feat-204-create-error, Phase 110)."""
        result = create_rsk(_MALFORMED_BODY)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertTrue(message)
        self.assertIn("rsk create_rsk (body): ", message)
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertFalse(rsk_base_dir().exists())

    def test_invalid_strategy_word_returns_validate_result_and_writes_nothing(self) -> None:
        """A `## Strategy` word outside the TARA closed set must return ``ValidateResult(valid=False, ...)``
        and write nothing (feat-204-create-error, Phase 110)."""
        result = create_rsk(_INVALID_STRATEGY_BODY)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertTrue(message)
        self.assertIn("rsk create_rsk (body): ", message)
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertFalse(rsk_base_dir().exists())

    def test_out_of_range_assessment_heading_returns_validate_result_and_writes_nothing(self) -> None:
        """An assessment heading value outside 1..5 (e.g. `### Probability 6`) must return
        ``ValidateResult(valid=False, ...)`` and write nothing (feat-204-create-error, Phase 110)."""
        result = create_rsk(_OUT_OF_RANGE_PROBABILITY_BODY)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertTrue(message)
        self.assertIn("rsk create_rsk (body): ", message)
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertFalse(rsk_base_dir().exists())

    def test_zero_scope_entries_returns_validate_result_and_writes_nothing(self) -> None:
        """A `## Scope` section with zero list entries must return ``ValidateResult(valid=False, ...)``
        and write nothing (feat-204-create-error, Phase 110)."""
        result = create_rsk(_ZERO_SCOPE_BODY)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertTrue(message)
        self.assertIn("rsk create_rsk (body): ", message)
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertFalse(rsk_base_dir().exists())


if __name__ == "__main__":
    unittest.main()
