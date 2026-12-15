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

"""Tests for :func:`parse_req`: the `ReqDocument`-level `from_text` entry point."""

from __future__ import annotations

import textwrap
import unittest
from pathlib import Path

from pydantic import ValidationError

from biz.dfch.specmgr.req.models.v1 import ReqDocument
from biz.dfch.specmgr.req.models.v1.body import _LEVEL_PATTERN
from biz.dfch.specmgr.req.models.v1.parser import parse_req

_REFERENCE_PATH = (
    Path(__file__).resolve().parents[4] / ".specmgr" / "feat" / "feat-6-requirement-artifact" / "req_reference.md"
)

_MINIMAL_DOC = textwrap.dedent(
    """\
    ---
    id: req-001
    type: req
    version: 1.0.0
    status: draft
    created: '2026-08-05T00:00:00.000Z'
    updated: '2026-08-05T00:00:00.000Z'
    ---

    # Maximum Engine Temperature

    WHILE the engine is running, THE temperature must be a maximum of 80 \u00b0C.

    ## Description

    If the engine becomes too hot, the lifetime of the system decreases.

    ## Characteristics

    1. Safety
    1. Reliability

    ## Level

    SyRS

    ## Source

    The International Safety Board Association (TISBA)
    """
)


class TestParseReq(unittest.TestCase):
    """Tests for `parse_req`."""

    def test_parses_minimal_document(self) -> None:
        """A minimal, valid document parses into a ReqDocument with the expected shape."""
        document = parse_req(_MINIMAL_DOC)

        self.assertIsInstance(document, ReqDocument)
        self.assertEqual(document.frontmatter.id, "req-001")
        self.assertEqual(document.frontmatter.status, "draft")
        self.assertEqual(document.body.text, "Maximum Engine Temperature")
        self.assertEqual(
            document.body.statement.text,
            "WHILE the engine is running, THE temperature must be a maximum of 80 \u00b0C.",
        )
        self.assertEqual([item.text for item in document.body.characteristics.items], ["Safety", "Reliability"])
        self.assertIsNone(document.body.priority)
        self.assertIsNone(document.body.tags)
        self.assertIsNone(document.body.related_artifacts)
        self.assertIsNone(document.body.more_information)
        self.assertIsNone(document.body.notes)

    def test_parses_full_reference_document(self) -> None:
        """The feature's own reference document round-trips through parse_req."""
        text = _REFERENCE_PATH.read_text(encoding="utf-8")

        document = parse_req(text)

        self.assertEqual(document.frontmatter.id, "deaddead-dead-dead-dead-deaddeaddead")
        self.assertEqual(document.body.text, "Maximum Engine Temperature")
        self.assertEqual([item.text for item in document.body.characteristics.items], ["Safety", "Reliability"])
        self.assertEqual(document.body.level.value.text, "SyRS")
        self.assertIsNotNone(document.body.priority)
        self.assertEqual(document.body.priority.value.text, "50")
        self.assertIsNotNone(document.body.tags)
        self.assertEqual([item.text for item in document.body.tags.items], ["Combustion Engines", "Vehicles"])
        self.assertEqual(document.body.source.value.text, "The International Safety Board Association (TISBA)")

        related_artifacts = document.body.related_artifacts
        self.assertIsNotNone(related_artifacts)
        self.assertEqual(
            [item.text for item in related_artifacts.requirements.items],
            ["REQ f04dc881-ec40-4072-9a75-35002fca2bd7: Maximum temperatures of running engines in civil vehicles"],
        )
        self.assertEqual(
            [item.text for item in related_artifacts.decisions.items],
            ["DEC 8502621c-177a-4e76-9bf2-d79b4e960b2c: Usage of metal conductors in moving engine parts"],
        )
        self.assertEqual(
            [item.text for item in related_artifacts.goals.items],
            ["GOL 115fa636-2b33-4baa-be66-52bcbb8eaa7c: Competitive Engines in Consumer Vehicles"],
        )
        self.assertEqual(
            [item.text for item in related_artifacts.risks.items],
            ["RSK 7d310eed-1eeb-4820-bc79-03bc5ac4612c: Sensor Drift Under Sustained High-Temperature Operation"],
        )
        self.assertIsNotNone(document.body.more_information)
        self.assertIsNotNone(document.body.notes)

    def test_level_accepts_every_iso_29148_kind(self) -> None:
        """Each of the four ISO/IEC/IEEE 29148:2018 requirement specification kinds parses
        as the `## Level` value."""
        for kind in ["BRS", "StRS", "SyRS", "SRS"]:
            with self.subTest(kind=kind):
                text = _MINIMAL_DOC.replace("SyRS", kind)

                document = parse_req(text)

                self.assertEqual(document.body.level.value.text, kind)

    def test_level_rejects_out_of_set_values_with_the_pattern_in_the_error(self) -> None:
        """Values outside the four ISO 29148 kinds -- the RFC 2119 obligation words,
        lowercase spellings, and extra-whitespace spellings -- fail validation, and the
        rejection error carries `_LEVEL_PATTERN`."""
        for bad in [
            "MUST",
            "SHOULD",
            "MUST NOT",
            "SHOULD NOT",
            "MAY",
            "must",
            "should",
            "may",
            "brs",
            "stRs",
            "srs",
            "S R S",
            "SRS SRS",
        ]:
            with self.subTest(bad=bad):
                text = _MINIMAL_DOC.replace("SyRS", bad)

                with self.assertRaises(ValidationError) as ctx:
                    parse_req(text)

                self.assertIn(f"value must match pattern {_LEVEL_PATTERN!r}", str(ctx.exception))

    def test_rejects_document_without_frontmatter_block(self) -> None:
        """A document without a frontmatter block has no `version` key and is rejected on read (feat-307 REQ-002)."""
        text = "\n".join(_MINIMAL_DOC.splitlines()[8:]) + "\n"

        with self.assertRaises(ValidationError) as caught:
            parse_req(text)

        self.assertIn(
            "frontmatter is missing or empty: add a '---' delimited frontmatter block holding version: '1.0.0'",
            str(caught.exception),
        )

    def test_invalid_status_raises_validation_error(self) -> None:
        """A frontmatter `status` outside ReqFrontmatter's closed set fails validation."""
        text = _MINIMAL_DOC.replace("status: draft", "status: not-a-real-status")

        with self.assertRaises(ValidationError):
            parse_req(text)

    def test_priority_out_of_range_raises_validation_error(self) -> None:
        """A `## Priority` value outside 0-99 fails validation (regression: was only checking digits-only, not the range)."""
        text = _MINIMAL_DOC.replace("## Source", "## Priority\n\n100\n\n## Source")

        with self.assertRaises(ValidationError):
            parse_req(text)

    def test_priority_upper_bound_is_accepted(self) -> None:
        """`## Priority` value 99 (the documented upper bound) is accepted."""
        text = _MINIMAL_DOC.replace("## Source", "## Priority\n\n99\n\n## Source")

        document = parse_req(text)

        self.assertEqual(document.body.priority.value.text, "99")

    def test_malformed_structure_raises_assertion_error(self) -> None:
        """A missing mandatory section (no Description) is a structural failure."""
        text = textwrap.dedent(
            """\
            ---
            version: 1.0.0
            ---

            # Maximum Engine Temperature

            WHILE the engine is running, THE temperature must be a maximum of 80 \u00b0C.

            ## Characteristics

            1. Safety
            """
        )

        with self.assertRaises(AssertionError):
            parse_req(text)


class TestUnquotedTimestampNormalization(unittest.TestCase):
    """The `_stringify_metadata` datetime-coercion branch (feat-146 REQ-006/REQ-003).

    An unquoted frontmatter `created`/`updated` timestamp is coerced by PyYAML to a
    `datetime` before this domain's own `_stringify_metadata` runs -- such a value
    must parse and converge to the `T`-canonical form, and an unquoted date-only
    value must still be rejected by the frontmatter's own date+time pattern.
    """

    def test_unquoted_timestamps_converge_to_t_canonical_form(self) -> None:
        """Unquoted `T`- and space-separated timestamps parse and converge to the `T`-canonical
        form; an unquoted date-only value still fails the frontmatter pattern."""
        text = _MINIMAL_DOC.replace("created: '2026-08-05T00:00:00.000Z'", "created: 2026-08-05T00:00:00.000Z").replace(
            "updated: '2026-08-05T00:00:00.000Z'", "updated: 2026-08-05 00:00:00.000Z"
        )
        document = parse_req(text)
        self.assertEqual(document.frontmatter.created, "2026-08-05T00:00:00.000Z")
        self.assertEqual(document.frontmatter.updated, "2026-08-05T00:00:00.000Z")

        with self.assertRaises(ValidationError):
            parse_req(text.replace("created: 2026-08-05T00:00:00.000Z", "created: 2026-08-05"))


if __name__ == "__main__":
    unittest.main()
