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

"""Tests for :func:`parse_tsk`: the `TskDocument`-level `from_text` entry point."""

from __future__ import annotations

import textwrap
import unittest
from pathlib import Path

from pydantic import ValidationError

from biz.dfch.specmgr.tsk.models.v1 import TskDocument
from biz.dfch.specmgr.tsk.models.v1.parser import parse_tsk

_REFERENCE_PATH = (
    Path(__file__).resolve().parents[4]
    / ".specmgr"
    / "feat"
    / "feat-10-add-artifact-type-tasklist"
    / "tsk_reference.md"
)

_MINIMAL_DOC = textwrap.dedent(
    """\
    ---
    id: tsk-001
    type: tsk
    version: 1.0.0
    status: draft
    created: '2026-08-16T00:00:00.000Z'
    updated: '2026-08-16T00:00:00.000Z'
    ---

    # Simple Task List

    - [ ] Do the first thing

    ## Recent Updates

    ### 2026-08-16 00:00:00.000Z - Kickoff

    Started the task list.
    """
)


class TestParseTsk(unittest.TestCase):
    """Tests for `parse_tsk`."""

    def test_parses_minimal_document(self) -> None:
        """A minimal, valid document parses into a TskDocument with the expected shape."""
        document = parse_tsk(_MINIMAL_DOC)

        self.assertIsInstance(document, TskDocument)
        self.assertEqual(document.frontmatter.id, "tsk-001")
        self.assertEqual(document.frontmatter.status, "draft")
        self.assertEqual(document.body.text, "Simple Task List")
        self.assertIsNone(document.body.comment)
        self.assertEqual(
            [(item.checked, item.description) for item in document.body.items],
            [(False, "Do the first thing")],
        )
        self.assertEqual(
            [(entry.title, entry.content.text) for entry in document.body.recent_updates.updates],
            [("Kickoff", "Started the task list.\n")],
        )

    def test_parses_full_reference_document(self) -> None:
        """The feature's own reference document round-trips through parse_tsk."""
        text = _REFERENCE_PATH.read_text(encoding="utf-8")

        document = parse_tsk(text)

        self.assertEqual(document.frontmatter.id, "deaddead-face-face-face-deaddeadface")
        self.assertEqual(document.frontmatter.status, "active")
        self.assertEqual(document.body.text, "Migrate Widgets to the New Registry")
        self.assertIsNotNone(document.body.comment)
        self.assertEqual(
            [(item.checked, item.description) for item in document.body.items],
            [
                (True, "Inventory existing widgets and their registrations"),
                (False, "Migrate each widget to WidgetRegistryV2"),
                (False, "Remove the deprecated WidgetRegistryV1 shim"),
            ],
        )
        self.assertEqual(
            [(entry.title, entry.content.text) for entry in document.body.recent_updates.updates],
            [
                ("Migration in progress", "Migrated 5 of 12 widgets so far; no regressions found.\n"),
                (
                    "Kickoff",
                    "Started the migration; inventoried 12 widgets currently registered against WidgetRegistryV1.\n",
                ),
            ],
        )

    def test_rejects_document_without_frontmatter_block(self) -> None:
        """A document without a frontmatter block has no `version` key and is rejected on read (feat-307 REQ-002)."""
        text = "\n".join(_MINIMAL_DOC.splitlines()[8:]) + "\n"

        with self.assertRaises(ValidationError) as caught:
            parse_tsk(text)

        self.assertIn(
            "frontmatter is missing or empty: add a '---' delimited frontmatter block holding version: '1.0.0'",
            str(caught.exception),
        )

    def test_invalid_status_raises_validation_error(self) -> None:
        """A frontmatter `status` outside TskFrontmatter's closed set fails validation."""
        text = _MINIMAL_DOC.replace("status: draft", "status: not-a-real-status")

        with self.assertRaises(ValidationError):
            parse_tsk(text)

    def test_missing_recent_updates_section_raises_assertion_error(self) -> None:
        """A missing mandatory `## Recent Updates` section is a structural failure."""
        text = textwrap.dedent(
            """\
            ---
            version: 1.0.0
            ---

            # Simple Task List

            - [ ] Do the first thing
            """
        )

        with self.assertRaises(AssertionError):
            parse_tsk(text)

    def test_missing_items_raises_assertion_error(self) -> None:
        """A missing mandatory checklist (no `- [ ]`/`- [x]` items at all) is a structural failure."""
        text = textwrap.dedent(
            """\
            ---
            version: 1.0.0
            ---

            # Simple Task List

            ## Recent Updates

            ### 2026-08-16 00:00:00.000Z - Kickoff

            Started the task list.
            """
        )

        with self.assertRaises(AssertionError):
            parse_tsk(text)

    def test_recent_updates_with_multiple_entries_round_trips(self) -> None:
        """A `## Recent Updates` section with several entries parses correctly (non-empty case)."""
        text = textwrap.dedent(
            """\
            ---
            id: tsk-001
            type: tsk
            version: 1.0.0
            status: draft
            created: '2026-08-16T00:00:00.000Z'
            updated: '2026-08-16T00:00:00.000Z'
            ---

            # Simple Task List

            - [ ] Do the first thing

            ## Recent Updates

            ### 2026-08-17 00:00:00.000Z - Follow-up

            Made more progress.

            ### 2026-08-16 00:00:00.000Z - Kickoff

            Started the task list.
            """
        )

        document = parse_tsk(text)

        self.assertEqual(
            [(entry.title, entry.content.text) for entry in document.body.recent_updates.updates],
            [("Follow-up", "Made more progress.\n"), ("Kickoff", "Started the task list.\n")],
        )

    def test_recent_updates_with_zero_entries_raises_assertion_error(self) -> None:
        """A `## Recent Updates` heading present but with zero `### ` entries is a structural failure.

        Confirms the Phase 1 finding (see this feature's README "Recent Updates"/2026-08-16 entry):
        `RecentUpdates.updates` is declared `list[UpdateEntry]` (mandatory, not `list[UpdateEntry] | None`),
        so `models/md`'s generic `process_list_field` engine requires at least one matched `### ` entry when
        parsing from text and raises `AssertionError` otherwise -- only direct Python construction
        (`RecentUpdates(updates=[])`) allows a truly empty list; a *persisted* document cannot have a
        `## Recent Updates` section with zero entries and still parse.
        """
        text = textwrap.dedent(
            """\
            ---
            version: 1.0.0
            ---

            # Simple Task List

            - [ ] Do the first thing

            ## Recent Updates
            """
        )

        with self.assertRaises(AssertionError):
            parse_tsk(text)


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
        text = _MINIMAL_DOC.replace("created: '2026-08-16T00:00:00.000Z'", "created: 2026-08-16T00:00:00.000Z").replace(
            "updated: '2026-08-16T00:00:00.000Z'", "updated: 2026-08-16 00:00:00.000Z"
        )
        document = parse_tsk(text)
        self.assertEqual(document.frontmatter.created, "2026-08-16T00:00:00.000Z")
        self.assertEqual(document.frontmatter.updated, "2026-08-16T00:00:00.000Z")

        with self.assertRaises(ValidationError):
            parse_tsk(text.replace("created: 2026-08-16T00:00:00.000Z", "created: 2026-08-16"))


if __name__ == "__main__":
    unittest.main()
