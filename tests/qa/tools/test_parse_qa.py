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

"""Tests for the ``parse_qa`` ``@mcp.tool()`` wrapper."""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS
from biz.dfch.specmgr.qa.models.v2 import QaDocument
from biz.dfch.specmgr.qa.tools.parse_qa import parse_qa

_VALID_DOC = textwrap.dedent(
    """\
    ---
    id: qa-001
    type: qa
    version: 2.0.0
    status: draft
    ---

    # Some QA Title

    ## General

    ### Introduction

    Some intro text.

    ### Raw Requirements

    Some raw requirements text.

    ## Elicitation Context

    ## Functional Suitability

    > **1.0010**: Is this acceptable?

    Yes, it is acceptable.

    ## Performance Efficiency

    ## Compatibility

    ## Interaction Capability

    ## Reliability

    ## Security

    ## Maintainability

    ## Flexibility

    ## Safety

    ## More Information

    This optional section can contain additional information.
    """
)

_NON_PARAGRAPH_INTRO_DOC = textwrap.dedent(
    """\
    ---
    id: qa-002
    type: qa
    version: 2.0.0
    status: draft
    ---

    # Some QA Title

    ## General

    ### Introduction

    <!-- filled in during the kickoff interview -->

    - Stakeholder: Product Management
    - Constraint: Must support 500 req/s

    ### Raw Requirements

    Some raw requirements text.

    ## Elicitation Context

    ## Functional Suitability

    ## Performance Efficiency

    ## Compatibility

    ## Interaction Capability

    ## Reliability

    ## Security

    ## Maintainability

    ## Flexibility

    ## Safety

    ## More Information

    This optional section can contain additional information.
    """
)

_V1_SHAPED_DOC = textwrap.dedent(
    """\
    ---
    id: qa-001
    type: qa
    version: 2.0.0
    status: draft
    ---

    # Some QA Title

    ## General

    ### Introduction

    Some intro text.

    ### Raw Requirements

    Some raw requirements text.

    ## Functional Suitability

    ### What must happen?

    > **1.0010**: Is this acceptable?

    Yes, it is acceptable.

    ## Performance Efficiency

    ## Compatibility

    ## Interaction Capability

    ## Reliability

    ## Security

    ## Maintainability

    ## Flexibility

    ## Safety

    ## More Information

    This optional section can contain additional information.
    """
)


class TestParseQaTool(unittest.TestCase):
    """Tests for the parse_qa tool."""

    def test_returns_parsed_document(self) -> None:
        """parse_qa must return the parsed, validated QaDocument for a valid file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(_VALID_DOC, encoding="utf-8")

            result = parse_qa(str(path))

            self.assertIsInstance(result, QaDocument)
            self.assertEqual(result.frontmatter.id, "qa-001")
            self.assertEqual(result.body.text, "Some QA Title")

    def test_model_dump_surfaces_markdownparagraph_backed_fields(self) -> None:
        """Regression test: `model_dump()` must surface real content for
        `Introduction`'s `body` field, not an empty object -- exactly the path
        an MCP server uses to transmit a tool's return value over the wire.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(_VALID_DOC, encoding="utf-8")

            result = parse_qa(str(path))
            dump = result.model_dump(mode="json")

            body = dump["body"]
            self.assertEqual(body["general"]["introduction"]["body"]["text"], "Some intro text.\n")

    def test_model_dump_surfaces_leaf_section_body_content(self) -> None:
        """Regression test: `model_dump()` must surface the full body prose --
        not just the heading -- for `RawRequirements`/`MoreInformation`/
        `QaAnswer`, the bare leaf classes in `qa.models.v2.body` that declare
        no field of their own to hold their content.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(_VALID_DOC, encoding="utf-8")

            result = parse_qa(str(path))
            dump = result.model_dump(mode="json")

            body = dump["body"]
            self.assertIn("Some raw requirements text.", body["general"]["raw_requirements"]["text"])
            self.assertIn("additional information", body["more_information"]["text"])
            item = body["functional_suitability"]["questions"][0]
            self.assertIn("Yes, it is acceptable.", item["answer"]["text"])
            self.assertIn("**1.0010**: Is this acceptable?", item["question"]["text"])

    def test_model_dump_surfaces_non_paragraph_introduction_body_content(self) -> None:
        """Regression test: `model_dump()` must surface real bullet-list content for a
        non-paragraph `Introduction.body`, not an empty object -- exactly the path an
        MCP server uses to transmit a tool's return value over the wire (ACC-004).
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(_NON_PARAGRAPH_INTRO_DOC, encoding="utf-8")

            result = parse_qa(str(path))
            dump = result.model_dump(mode="json")

            introduction = dump["body"]["general"]["introduction"]
            self.assertIsNotNone(introduction["comment"])
            self.assertIn("Stakeholder: Product Management", introduction["body"]["text"])
            self.assertIn("Constraint: Must support 500 req/s", introduction["body"]["text"])

    def test_invalid_frontmatter_returns_validate_result(self) -> None:
        """parse_qa must return the non-raising ``ValidateResult(valid=False, ...)`` for a
        frontmatter validation failure (feat-204-create-error, Phase 120)."""
        text = _VALID_DOC.replace("status: draft", "status: not-a-real-status")

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(text, encoding="utf-8")

            result = parse_qa(str(path))

            self.assertIsInstance(result, ValidateResult)
            self.assertFalse(result.valid)
            self.assertEqual(len(result.errors), 1)
            message = result.errors[0].message
            self.assertTrue(message)
            self.assertIn("qa parse_qa: ", message)
            self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))

    def test_malformed_structure_returns_validate_result(self) -> None:
        """parse_qa must return the non-raising ``ValidateResult(valid=False, ...)`` for a
        structural parse failure (feat-204-create-error, Phase 120)."""
        text = "# Title\n\nJust a paragraph, no recognized QA sections.\n"

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(text, encoding="utf-8")

            result = parse_qa(str(path))

            self.assertIsInstance(result, ValidateResult)
            self.assertFalse(result.valid)
            self.assertEqual(len(result.errors), 1)
            message = result.errors[0].message
            self.assertTrue(message)
            self.assertIn("qa parse_qa: ", message)
            self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))

    def test_raises_for_nonexistent_file(self) -> None:
        """parse_qa must raise FileNotFoundError for a nonexistent path."""
        with self.assertRaises(FileNotFoundError):
            parse_qa("/nonexistent/path/to/file.md")

    def test_unreadable_file_raises_permission_error(self) -> None:
        """parse_qa must raise PermissionError for an unreadable path -- ``Path.read_text()``
        sits outside the tool's own catch, so the unreadable half of the "truly-absent or
        unreadable path" file-access contract (feat-204-create-error REQ-002/ACC-002) is never
        intercepted by the non-raising ``ValidateResult`` branch (Phase 150)."""
        with mock.patch.object(Path, "read_text", side_effect=PermissionError("permission denied")):
            with self.assertRaises(PermissionError):
                parse_qa("/path/to/file.md")

    def test_v1_shaped_document_returns_validate_result(self) -> None:
        """A v1-shaped document (per-question `### {heading}` sub-sections, no
        `## Elicitation Context`) must fail with the same structural
        `AssertionError`/`pydantic.ValidationError` that
        `qa.models.v2.parser.parse_qa`/`Qa.from_text` raise on their own --
        there is no version gate and no silent fallback to v1 parsing (ACC-005,
        REQ-004 revised 2026-08-23) -- surfaced since
        feat-204-create-error (Phase 120) as the non-raising
        ``ValidateResult(valid=False, ...)``.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(_V1_SHAPED_DOC, encoding="utf-8")

            result = parse_qa(str(path))

            self.assertIsInstance(result, ValidateResult)
            self.assertFalse(result.valid)
            self.assertEqual(len(result.errors), 1)
            message = result.errors[0].message
            self.assertTrue(message)
            self.assertIn("qa parse_qa: ", message)
            self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
            self.assertTrue(message.endswith("... (truncated)"), message)

    def test_unnumbered_question_returns_validate_result(self) -> None:
        """A v2-shaped document whose question lacks the bold `**<d>.<NNNN>**: ` number
        prefix (feat-156) must fail with the validator's own actionable
        `pydantic.ValidationError` -- surfaced since feat-204-create-error
        (Phase 120) as the non-raising ``ValidateResult(valid=False, ...)`` whose
        message keeps the domain/tool label (feat-156 ACC-001). The message is
        capped at `_MAX_VALIDATE_ERROR_CHARS` via `snippet` plus the
        `"... (truncated)"` suffix -- the surviving substrings are asserted
        past the cap (mirroring its own `validate`/`update` tests).
        """
        text = _VALID_DOC.replace("> **1.0010**: Is this acceptable?", "> Is this acceptable?")

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test.md"
            path.write_text(text, encoding="utf-8")

            result = parse_qa(str(path))

            self.assertIsInstance(result, ValidateResult)
            self.assertFalse(result.valid)
            self.assertEqual(len(result.errors), 1)
            message = result.errors[0].message
            self.assertTrue(message)
            self.assertIn("qa parse_qa", message)
            self.assertIn("question must start with the bold question-number prefix", message)
            self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
            self.assertTrue(message.endswith("... (truncated)"), message)


if __name__ == "__main__":
    unittest.main()
