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

"""Tests for ``SvgFrontmatter`` and the ``svg`` status state machine (REQ-006, REQ-007, ACC-003)."""

from __future__ import annotations

import unittest

from pydantic import ValidationError

from biz.dfch.specmgr.svg.models.v1.frontmatter import _ALLOWED_STATUSES, _STATUS_TRANSITIONS, SvgFrontmatter

from ._fixtures import SAMPLE_ID

#: The state machine REQ-007 fixes: current status -> the allowed target statuses.
_EXPECTED_TRANSITIONS = {
    "draft": frozenset({"review"}),
    "review": frozenset({"draft", "final"}),
    "final": frozenset({"draft"}),
}

_TIMESTAMP = "2026-11-28T07:00:00.000+01:00"


class TestSvgFrontmatter(unittest.TestCase):
    """Tests for the ``SvgFrontmatter`` model."""

    def test_valid_frontmatter_is_accepted_with_defaults(self) -> None:
        sut = SvgFrontmatter(id=SAMPLE_ID)

        self.assertEqual(sut.type, "svg")
        self.assertEqual(sut.status, "draft")
        self.assertEqual(sut.version, "1.0.0")
        self.assertIsNone(sut.classification)

    def test_type_rejects_other_document_types(self) -> None:
        for other in ("set", "req", "txt", "SVG", ""):
            with self.subTest(other=other):
                with self.assertRaises(ValidationError):
                    SvgFrontmatter(id=SAMPLE_ID, type=other)

    def test_id_is_mandatory(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            SvgFrontmatter()

        self.assertIn("id", str(ctx.exception))

    def test_id_rejects_a_non_canonical_uuid(self) -> None:
        for value in (
            "0F3A9C1E-5B7D-4E2A-9C41-7D1E2F3A4B5C",
            "0f3a9c1e5b7d4e2a9c417d1e2f3a4b5c",
            "{0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c}",
            "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5",
            "svg-001",
            f"{SAMPLE_ID}\n",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError) as ctx:
                    SvgFrontmatter(id=value)

                self.assertIn("canonical lowercase-hex UUID", str(ctx.exception))

    def test_status_accepts_exactly_the_closed_set(self) -> None:
        self.assertEqual(_ALLOWED_STATUSES, frozenset({"draft", "review", "final"}))
        for status in sorted(_ALLOWED_STATUSES):
            with self.subTest(status=status):
                self.assertEqual(SvgFrontmatter(id=SAMPLE_ID, status=status).status, status)

    def test_status_rejects_an_out_of_vocabulary_value(self) -> None:
        for status in ("done", "progress", "accepted", "Draft"):
            with self.subTest(status=status):
                with self.assertRaises(ValidationError) as ctx:
                    SvgFrontmatter(id=SAMPLE_ID, status=status)

                self.assertIn("status must be one of ['draft', 'final', 'review']", str(ctx.exception))

    def test_blank_status_defaults_to_draft(self) -> None:
        self.assertEqual(SvgFrontmatter(id=SAMPLE_ID, status=None).status, "draft")

    def test_version_must_be_exactly_the_schema_version(self) -> None:
        self.assertEqual(SvgFrontmatter.SCHEMA_VERSION, "1.0.0")
        self.assertEqual(SvgFrontmatter(id=SAMPLE_ID).version, SvgFrontmatter.SCHEMA_VERSION)
        self.assertEqual(SvgFrontmatter(id=SAMPLE_ID, version="1.0.0").version, "1.0.0")
        for version in ("1.0", "v1.0.0", "2.0.0", "one", "1.4.2", "1.0.1"):
            with self.subTest(version=version):
                with self.assertRaises(ValidationError):
                    SvgFrontmatter(id=SAMPLE_ID, version=version)

    def test_timestamps_must_be_iso_8601_date_times(self) -> None:
        sut = SvgFrontmatter(id=SAMPLE_ID, created=_TIMESTAMP, updated=_TIMESTAMP)
        self.assertEqual(sut.created, _TIMESTAMP)

        for value in ("2026-11-28", "2026-11-28T07:00:00+01:00", "2026-11-28T07:00:00.000", "yesterday"):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    SvgFrontmatter(id=SAMPLE_ID, created=value)
                with self.assertRaises(ValidationError):
                    SvgFrontmatter(id=SAMPLE_ID, updated=value)

    def test_a_value_with_the_cdata_end_marker_is_rejected_in_every_field(self) -> None:
        for field in ("classification", "status", "version", "created", "id", "unknown_key"):
            with self.subTest(field=field):
                data = {"id": SAMPLE_ID, field: "a ]]> b"}

                with self.assertRaises(ValidationError) as ctx:
                    SvgFrontmatter.model_validate(data)

                self.assertIn("]]>", str(ctx.exception))
                self.assertIn("remove ']]>' from the value", str(ctx.exception))

    def test_a_classification_without_the_marker_is_kept(self) -> None:
        sut = SvgFrontmatter(id=SAMPLE_ID, classification="internal ]] > x")

        self.assertEqual(sut.classification, "internal ]] > x")

    def test_schema_documents_the_status_enum_and_the_id_pattern(self) -> None:
        schema = SvgFrontmatter.model_json_schema()

        self.assertEqual(schema["properties"]["status"]["enum"], ["draft", "final", "review"])
        self.assertIn("pattern", schema["properties"]["id"])
        self.assertIn("id", schema["required"])


class TestSvgStatusTransitions(unittest.TestCase):
    """Tests for the ``svg`` status state machine table (REQ-007)."""

    def test_table_is_exactly_the_four_transitions(self) -> None:
        self.assertEqual(_STATUS_TRANSITIONS, _EXPECTED_TRANSITIONS)
        self.assertEqual(sum(len(targets) for targets in _STATUS_TRANSITIONS.values()), 4)

    def test_table_covers_exactly_the_status_vocabulary(self) -> None:
        self.assertEqual(set(_STATUS_TRANSITIONS), _ALLOWED_STATUSES)

    def test_draft_to_final_is_not_allowed(self) -> None:
        self.assertNotIn("final", _STATUS_TRANSITIONS["draft"])

    def test_there_is_no_terminal_state(self) -> None:
        for current, targets in _STATUS_TRANSITIONS.items():
            with self.subTest(current=current):
                self.assertTrue(targets)
                self.assertTrue(targets <= _ALLOWED_STATUSES)
                self.assertNotIn(current, targets)

    def test_every_entry_is_a_frozenset(self) -> None:
        for targets in _STATUS_TRANSITIONS.values():
            self.assertIsInstance(targets, frozenset)


if __name__ == "__main__":
    unittest.main()
