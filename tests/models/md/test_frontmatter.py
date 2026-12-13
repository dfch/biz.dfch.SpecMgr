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

"""Tests for the MarkdownFrontmatter Pydantic model."""

import unittest
from typing import Literal

from pydantic import ValidationError

from biz.dfch.specmgr.models.md import MarkdownFrontmatter


class _UcFrontmatter(MarkdownFrontmatter):
    """A concrete document-type subclass narrowing `type` to a fixed Literal, per the decision."""

    type: Literal["uc"] = "uc"


class TestMarkdownFrontmatter(unittest.TestCase):
    """Tests for the MarkdownFrontmatter Pydantic model."""

    def test_type_is_mandatory(self):
        """The base model requires `type` -- there is no accept-anything default."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter()

    def test_type_rejects_blank(self):
        """A blank/whitespace-only `type` must be rejected."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="   ")

    def test_type_accepts_explicit_value(self):
        """An explicit, non-blank `type` must be accepted verbatim."""
        frontmatter = MarkdownFrontmatter(type="uc")
        self.assertEqual(frontmatter.type, "uc")

    def test_base_schema_version_is_1_0_0(self):
        """The plain base class keeps SCHEMA_VERSION = "1.0.0" (feat-307 REQ-001)."""
        self.assertEqual(MarkdownFrontmatter.SCHEMA_VERSION, "1.0.0")

    def test_version_defaults_to_current_schema_version(self):
        """Omitting version on construction (the write path) defaults to the class's SCHEMA_VERSION."""
        frontmatter = MarkdownFrontmatter(type="uc")
        self.assertEqual(frontmatter.version, MarkdownFrontmatter.SCHEMA_VERSION)

    def test_version_accepts_exact_schema_version(self):
        """Exactly SCHEMA_VERSION is accepted (feat-307 REQ-002)."""
        frontmatter = MarkdownFrontmatter(type="uc", version="1.0.0")
        self.assertEqual(frontmatter.version, "1.0.0")

    def test_version_rejects_same_major_with_different_minor_patch(self):
        """A hand-changed minor/patch is no longer accepted: the version must match exactly (feat-307)."""
        for value in ("1.4.2", "1.0.1", "1.1.0"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                MarkdownFrontmatter(type="uc", version=value)

    def test_version_rejects_mismatched_major(self):
        """A version whose major component doesn't match must be rejected."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="uc", version="2.0.0")

    def test_version_rejects_non_semver_string(self):
        """A malformed version string must be rejected."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="uc", version="not-a-version")

    def test_version_rejects_blank_and_non_string_with_the_version_message(self):
        """A blank (None) or non-string version gets the version message, not pydantic's type error."""
        for value in (None, "", 1, 1.0):
            with self.subTest(value=value), self.assertRaises(ValidationError) as caught:
                MarkdownFrontmatter.model_validate({"type": "uc", "version": value})
            self.assertIn("must be '1.0.0', the type's schema version", str(caught.exception))
            self.assertNotIn("valid string", str(caught.exception))

    def test_missing_version_key_rejected_only_with_read_context(self):
        """A missing version key is rejected on read (the read context) and defaulted otherwise."""
        frontmatter = MarkdownFrontmatter.model_validate({"type": "uc"})
        self.assertEqual(frontmatter.version, "1.0.0")
        with self.assertRaises(ValidationError) as caught:
            MarkdownFrontmatter.model_validate({"type": "uc"}, context={"read": True})
        self.assertIn("version is mandatory: add version: '1.0.0'", str(caught.exception))
        frontmatter = MarkdownFrontmatter.model_validate({"type": "uc", "version": "1.0.0"}, context={"read": True})
        self.assertEqual(frontmatter.version, "1.0.0")

    def test_subclass_schema_version_drives_the_check(self):
        """The base validator compares with cls.SCHEMA_VERSION, so a subclass override takes effect."""

        class _V2Frontmatter(MarkdownFrontmatter):
            SCHEMA_VERSION = "2.0.0"
            type: Literal["uc"] = "uc"
            version: str = "2.0.0"

        self.assertEqual(_V2Frontmatter().version, "2.0.0")
        self.assertEqual(_V2Frontmatter(version="2.0.0").version, "2.0.0")
        with self.assertRaises(ValidationError):
            _V2Frontmatter(version="1.0.0")

    def test_status_defaults_to_draft(self):
        """Omitting status must default to 'draft'."""
        frontmatter = MarkdownFrontmatter(type="uc")
        self.assertEqual(frontmatter.status, "draft")

    def test_status_blank_or_none_defaults_to_draft(self):
        """An explicit but blank/None status must also default to 'draft'."""
        self.assertEqual(MarkdownFrontmatter.model_validate({"type": "uc", "status": None}).status, "draft")
        self.assertEqual(MarkdownFrontmatter.model_validate({"type": "uc", "status": "   "}).status, "draft")

    def test_status_accepts_arbitrary_free_form_value(self):
        """Unlike a domain frontmatter with a closed status vocabulary, status is not restricted to a fixed enum here."""
        frontmatter = MarkdownFrontmatter(type="uc", status="in-review")
        self.assertEqual(frontmatter.status, "in-review")

    def test_id_defaults_to_none(self):
        """id must default to None -- existing/hand-authored files without one still parse."""
        frontmatter = MarkdownFrontmatter(type="uc")
        self.assertIsNone(frontmatter.id)

    def test_id_accepts_explicit_string(self):
        """id must accept an explicit string."""
        frontmatter = MarkdownFrontmatter(type="uc", id="11111111-1111-1111-1111-111111111111")
        self.assertEqual(frontmatter.id, "11111111-1111-1111-1111-111111111111")

    def test_created_and_updated_default_to_none(self):
        """created/updated default to None when omitted."""
        frontmatter = MarkdownFrontmatter(type="uc")
        self.assertIsNone(frontmatter.created)
        self.assertIsNone(frontmatter.updated)

    def test_created_and_updated_accept_explicit_values(self):
        """created/updated must accept explicit conforming date+time strings verbatim."""
        frontmatter = MarkdownFrontmatter(
            type="uc", created="2026-08-05T00:00:00.000Z", updated="2026-08-11T00:00:00.000Z"
        )
        self.assertEqual(frontmatter.created, "2026-08-05T00:00:00.000Z")
        self.assertEqual(frontmatter.updated, "2026-08-11T00:00:00.000Z")

    def test_blank_created_and_updated_normalize_to_none(self):
        """A whitespace-only created/updated value must normalize to None."""
        frontmatter = MarkdownFrontmatter(type="uc", created="   ", updated="\t")
        self.assertIsNone(frontmatter.created)
        self.assertIsNone(frontmatter.updated)

    def test_created_and_updated_reject_date_only(self):
        """A date-only value (no time component) must be rejected (D5)."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="uc", created="2026-08-05")

    def test_created_and_updated_reject_six_digit_microseconds(self):
        """A six-digit-fraction (microsecond) value must be rejected."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="uc", created="2026-08-05 12:00:00.123456Z")

    def test_created_and_updated_accept_t_separator(self):
        """A ``T``-separated value must be accepted (feat-146) -- it is the machine-written
        canonical form, and both separators parse."""
        frontmatter = MarkdownFrontmatter(type="uc", created="2026-08-05T12:00:00.000Z")
        self.assertEqual(frontmatter.created, "2026-08-05T12:00:00.000Z")

    def test_created_and_updated_accept_space_separator(self):
        """A space-separated value must still be accepted (feat-146) -- the space separator
        remains valid; existing space-form values keep parsing until their next write
        converges them to the ``T`` form."""
        frontmatter = MarkdownFrontmatter(type="uc", created="2026-08-05 12:00:00.000Z")
        self.assertEqual(frontmatter.created, "2026-08-05 12:00:00.000Z")

    def test_created_and_updated_reject_timezone_less(self):
        """A value with no ``Z``/offset suffix at all must be rejected."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="uc", created="2026-08-05 12:00:00.000")

    def test_created_and_updated_reject_two_millisecond_digits(self):
        """A value with only two millisecond digits must be rejected."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="uc", created="2026-08-05 12:00:00.12Z")

    def test_created_and_updated_reject_four_millisecond_digits(self):
        """A value with four millisecond digits must be rejected."""
        with self.assertRaises(ValidationError):
            MarkdownFrontmatter(type="uc", created="2026-08-05 12:00:00.1234Z")

    def test_created_and_updated_accept_z_variant(self):
        """The exact ``Z`` (zero UTC offset) date+time variant must be accepted."""
        frontmatter = MarkdownFrontmatter(type="uc", created="2026-08-05 12:00:00.000Z")
        self.assertEqual(frontmatter.created, "2026-08-05 12:00:00.000Z")

    def test_created_and_updated_accept_signed_offset_variant(self):
        """The exact signed ``±HH:mm`` offset date+time variant must be accepted."""
        frontmatter = MarkdownFrontmatter(type="uc", created="2026-08-05 12:00:00.000+02:00")
        self.assertEqual(frontmatter.created, "2026-08-05 12:00:00.000+02:00")

        frontmatter_negative = MarkdownFrontmatter(type="uc", updated="2026-08-05 12:00:00.000-05:00")
        self.assertEqual(frontmatter_negative.updated, "2026-08-05 12:00:00.000-05:00")

    def test_created_and_updated_blank_still_becomes_none_and_passes(self):
        """A blank string must still become None via the before-validator, and pass this after-validator."""
        frontmatter = MarkdownFrontmatter(type="uc", created="   ")
        self.assertIsNone(frontmatter.created)

    def test_created_and_updated_explicit_none_passes(self):
        """An explicit None value must pass through unchanged."""
        frontmatter = MarkdownFrontmatter(type="uc", created=None, updated=None)
        self.assertIsNone(frontmatter.created)
        self.assertIsNone(frontmatter.updated)

    def test_classification_defaults_to_none(self):
        """classification must default to None when omitted."""
        frontmatter = MarkdownFrontmatter(type="uc")
        self.assertIsNone(frontmatter.classification)

    def test_classification_accepts_explicit_value(self):
        """An explicit, non-blank classification value must round-trip verbatim."""
        frontmatter = MarkdownFrontmatter(type="uc", classification="Confidential")
        self.assertEqual(frontmatter.classification, "Confidential")

    def test_classification_blank_normalizes_to_none(self):
        """An empty-string classification value must normalize to None."""
        frontmatter = MarkdownFrontmatter(type="uc", classification="")
        self.assertIsNone(frontmatter.classification)

    def test_classification_whitespace_only_normalizes_to_none(self):
        """A whitespace-only classification value must normalize to None."""
        frontmatter = MarkdownFrontmatter(type="uc", classification="   \t")
        self.assertIsNone(frontmatter.classification)

    def test_classification_absent_key_still_parses(self):
        """A pre-feature-style frontmatter dict without a classification key still parses (ACC-004)."""
        frontmatter = MarkdownFrontmatter.model_validate({"type": "uc", "status": "draft"})
        self.assertIsNone(frontmatter.classification)


class TestMarkdownFrontmatterSubclassing(unittest.TestCase):
    """Tests for the document-type subclassing pattern (DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29)."""

    def test_subclass_defaults_type_to_its_own_literal_value(self):
        """A subclass narrowing `type` to a Literal with a default needs no explicit `type=`."""
        frontmatter = _UcFrontmatter()
        self.assertEqual(frontmatter.type, "uc")

    def test_subclass_rejects_mismatched_type(self):
        """A subclass's Literal-narrowed `type` must reject any other value."""
        with self.assertRaises(ValidationError):
            _UcFrontmatter(type="req")

    def test_subclass_inherits_core_field_defaults(self):
        """A subclass must still inherit status/version defaults from the base model."""
        frontmatter = _UcFrontmatter()
        self.assertEqual(frontmatter.status, "draft")
        self.assertEqual(frontmatter.version, MarkdownFrontmatter.SCHEMA_VERSION)

    def test_subclass_accepts_its_own_additional_fields(self):
        """A subclass may declare further fields beyond the core set."""

        class _WithExtra(MarkdownFrontmatter):
            type: Literal["uc"] = "uc"
            decision_makers: str | None = None

        frontmatter = _WithExtra(decision_makers="Alice, Bob")
        self.assertEqual(frontmatter.decision_makers, "Alice, Bob")


if __name__ == "__main__":
    unittest.main()
