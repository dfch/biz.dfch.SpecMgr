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

"""Tests for the PrbFrontmatter Pydantic model."""

import unittest

from pydantic import ValidationError

from biz.dfch.specmgr.prb.models.v1.frontmatter import _ALLOWED_STATUSES, _STATUS_TRANSITIONS, PrbFrontmatter

#: The locked problem-statement status state machine (feat-108-fsm Phase 120, the feature
#: plan's Design Notes table): current status -> the allowed target statuses. This domain
#: has no terminal state (every current status carries at least one allowed target).
_EXPECTED_TRANSITIONS = {
    "draft": frozenset({"active", "cancelled"}),
    "active": frozenset({"resolved", "cancelled", "draft"}),
    "resolved": frozenset({"active", "cancelled"}),
    "cancelled": frozenset({"draft", "active"}),
}


class TestPrbFrontmatter(unittest.TestCase):
    """Tests for the PrbFrontmatter Pydantic model."""

    def test_type_defaults_to_prb(self):
        sut = PrbFrontmatter()

        self.assertEqual(sut.type, "prb")

    def test_version_defaults_to_current_schema_version(self):
        sut = PrbFrontmatter(status="active")

        self.assertEqual(sut.version, PrbFrontmatter.SCHEMA_VERSION)
        self.assertEqual(sut.version, "1.0.0")

    def test_version_rejects_same_major_with_different_minor_patch(self):
        """The version must be exactly SCHEMA_VERSION; a hand-changed minor/patch is rejected (feat-307)."""
        for value in ("1.4.2", "1.0.1", "1.1.0"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                PrbFrontmatter(version=value)

    def test_version_accepts_exactly_the_schema_version(self):
        """SCHEMA_VERSION is derived from SCHEMA_COMMENT_VERSION and accepted verbatim (feat-307)."""
        self.assertEqual(PrbFrontmatter.SCHEMA_VERSION, "1.0.0")
        self.assertEqual(PrbFrontmatter(version="1.0.0").version, "1.0.0")

    def test_version_rejects_mismatched_major(self):
        with self.assertRaises(ValidationError):
            PrbFrontmatter(version="2.0.0")

    def test_accepts_all_four_statuses(self):
        for status in ("draft", "active", "resolved", "cancelled"):
            with self.subTest(status=status):
                self.assertEqual(PrbFrontmatter(status=status).status, status)

    def test_rejects_unknown_status(self):
        with self.assertRaises(ValidationError):
            PrbFrontmatter(status="in-review")

    def test_status_defaults_to_draft(self):
        sut = PrbFrontmatter()

        self.assertEqual(sut.status, "draft")

    def test_blank_status_defaults_to_draft(self):
        self.assertEqual(PrbFrontmatter.model_validate({"status": None}).status, "draft")
        self.assertEqual(PrbFrontmatter.model_validate({"status": "   "}).status, "draft")

    def test_optional_fields_default_to_none(self):
        sut = PrbFrontmatter(status="active")

        self.assertIsNone(sut.id)
        self.assertIsNone(sut.created)
        self.assertIsNone(sut.updated)


class TestPrbStatusTransitions(unittest.TestCase):
    """feat-108-fsm Phase 120 (REQ-001, ACC-001's prb pin): the problem-statement status
    state machine owned next to ``_ALLOWED_STATUSES``, golden-pinned -- the full 4x4
    transition matrix over the vocabulary is classified exactly as the locked table says."""

    def test_table_equals_the_locked_design(self):
        self.assertEqual(_STATUS_TRANSITIONS, _EXPECTED_TRANSITIONS)

    def test_no_state_is_terminal(self):
        """This domain has no terminal state: every current status carries at least one allowed
        target (the locked table's explicit property, distinct from the terminal-bearing
        req/uc/dec/gol machines)."""
        for current, targets in _STATUS_TRANSITIONS.items():
            with self.subTest(current=current):
                self.assertTrue(targets)

    def test_keys_cover_exactly_the_closed_status_vocabulary(self):
        """Full vocabulary coverage: every status is a key exactly once, so a document's on-disk
        status is always a key and the "current not a key" case is structurally unreachable."""
        self.assertEqual(set(_STATUS_TRANSITIONS), _ALLOWED_STATUSES)

    def test_every_target_is_in_the_closed_status_vocabulary(self):
        for current, targets in _STATUS_TRANSITIONS.items():
            with self.subTest(current=current):
                self.assertTrue(targets <= _ALLOWED_STATUSES, targets)

    def test_full_four_by_four_matrix_is_pinned(self):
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
