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

"""Tests for the SetFrontmatter Pydantic model (ACC-003, REQ-005)."""

import unittest

from pydantic import ValidationError

from biz.dfch.specmgr.set.models.v1.frontmatter import _ALLOWED_STATUSES, _STATUS_TRANSITIONS, SetFrontmatter

#: The locked set status state machine (feat-108-fsm Phase 120, the feature plan's
#: Design Notes table): current status -> the allowed target statuses. This domain has no
#: terminal state (every current status carries at least one allowed target).
_EXPECTED_TRANSITIONS = {
    "draft": frozenset({"progress", "review"}),
    "progress": frozenset({"review", "done", "draft"}),
    "review": frozenset({"done", "progress"}),
    "done": frozenset({"progress", "review"}),
}


class TestSetFrontmatter(unittest.TestCase):
    """Tests for the SetFrontmatter Pydantic model."""

    def test_type_defaults_to_set(self) -> None:
        sut = SetFrontmatter()

        self.assertEqual(sut.type, "set")

    def test_type_rejects_other_document_types(self) -> None:
        for other in ("req", "gol", "dec", "vcr", "sop"):
            with self.subTest(other=other):
                with self.assertRaises(ValidationError):
                    SetFrontmatter(type=other)

    def test_version_defaults_to_current_schema_version(self) -> None:
        sut = SetFrontmatter(status="progress")

        self.assertEqual(sut.version, SetFrontmatter.SCHEMA_VERSION)
        self.assertEqual(sut.version, "1.0.0")

    def test_version_rejects_same_major_with_different_minor_patch(self) -> None:
        """The version must be exactly SCHEMA_VERSION; a hand-changed minor/patch is rejected (feat-307)."""
        for value in ("1.4.2", "1.0.1", "1.1.0"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                SetFrontmatter(version=value)

    def test_version_accepts_exactly_the_schema_version(self) -> None:
        """SCHEMA_VERSION is derived from SCHEMA_COMMENT_VERSION and accepted verbatim (feat-307)."""
        self.assertEqual(SetFrontmatter.SCHEMA_VERSION, "1.0.0")
        self.assertEqual(SetFrontmatter(version="1.0.0").version, "1.0.0")

    def test_version_rejects_mismatched_major(self) -> None:
        with self.assertRaises(ValidationError):
            SetFrontmatter(version="2.0.0")

    def test_accepts_exactly_the_four_statuses(self) -> None:
        for status in ("draft", "progress", "done", "review"):
            with self.subTest(status=status):
                self.assertEqual(SetFrontmatter(status=status).status, status)

    def test_rejects_unknown_status(self) -> None:
        with self.assertRaises(ValidationError):
            SetFrontmatter(status="in-review")

    def test_rejects_vcr_only_statuses(self) -> None:
        # "complete"/"approved" belong to VCR's four-value verification
        # lifecycle, not set's own four-value set.
        for status in ("complete", "approved"):
            with self.subTest(status=status):
                with self.assertRaises(ValidationError):
                    SetFrontmatter(status=status)

    def test_rejects_dec_only_statuses(self) -> None:
        # "accepted"/"proposed"/etc. belong to DEC's six-value set, not set's four.
        for status in ("accepted", "proposed", "rejected", "superseded", "deprecated"):
            with self.subTest(status=status):
                with self.assertRaises(ValidationError):
                    SetFrontmatter(status=status)

    def test_rejects_feat_only_status(self) -> None:
        # "planning" belongs to the feature-README status set, not set's four.
        with self.assertRaises(ValidationError):
            SetFrontmatter(status="planning")

    def test_status_defaults_to_draft(self) -> None:
        sut = SetFrontmatter()

        self.assertEqual(sut.status, "draft")

    def test_blank_status_defaults_to_draft(self) -> None:
        self.assertEqual(SetFrontmatter.model_validate({"status": None}).status, "draft")
        self.assertEqual(SetFrontmatter.model_validate({"status": "   "}).status, "draft")

    def test_optional_fields_default_to_none(self) -> None:
        sut = SetFrontmatter(status="progress")

        self.assertIsNone(sut.id)
        self.assertIsNone(sut.created)
        self.assertIsNone(sut.updated)
        self.assertIsNone(sut.classification)

    def test_classification_is_optional_free_text(self) -> None:
        sut = SetFrontmatter(classification="internal")

        self.assertEqual(sut.classification, "internal")


class TestSetStatusTransitions(unittest.TestCase):
    """feat-108-fsm Phase 120 (REQ-001, ACC-001's set pin): the set status state
    machine owned next to ``_ALLOWED_STATUSES``, golden-pinned -- the full 4x4 transition
    matrix over the vocabulary is classified exactly as the locked table says."""

    def test_table_equals_the_locked_design(self) -> None:
        self.assertEqual(_STATUS_TRANSITIONS, _EXPECTED_TRANSITIONS)

    def test_no_state_is_terminal(self) -> None:
        """This domain has no terminal state: every current status carries at least one allowed
        target (the locked table's explicit property, distinct from the terminal-bearing
        req/uc/dec/gol machines)."""
        for current, targets in _STATUS_TRANSITIONS.items():
            with self.subTest(current=current):
                self.assertTrue(targets)

    def test_keys_cover_exactly_the_closed_status_vocabulary(self) -> None:
        """Full vocabulary coverage: every status is a key exactly once, so a document's on-disk
        status is always a key and the "current not a key" case is structurally unreachable."""
        self.assertEqual(set(_STATUS_TRANSITIONS), _ALLOWED_STATUSES)

    def test_every_target_is_in_the_closed_status_vocabulary(self) -> None:
        for current, targets in _STATUS_TRANSITIONS.items():
            with self.subTest(current=current):
                self.assertTrue(targets <= _ALLOWED_STATUSES, targets)

    def test_full_four_by_four_matrix_is_pinned(self) -> None:
        """Every (current, target) pair of the four-value vocabulary classifies allowed iff the
        locked table says so (the matrix the generic ``set_status`` tool enforces end-to-end)."""
        for current in _ALLOWED_STATUSES:
            for target in _ALLOWED_STATUSES:
                with self.subTest(current=current, target=target):
                    self.assertEqual(
                        target in _STATUS_TRANSITIONS[current],
                        target in _EXPECTED_TRANSITIONS[current],
                    )


if __name__ == "__main__":
    unittest.main()
