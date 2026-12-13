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

"""Tests for the ``get_feat`` ``@mcp.tool()`` wrapper (Task 2.3)."""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.feat.models.v1 import FeatDocument
from biz.dfch.specmgr.feat.tools._paths import FEAT_DIR_ENV_VAR, FeatNotFoundError
from biz.dfch.specmgr.feat.tools.create_feat import create_feat
from biz.dfch.specmgr.feat.tools.get_feat import get_feat
from biz.dfch.specmgr.feat.tools.list_feat import list_feat
from biz.dfch.specmgr.general.models import ParseFailureResult
from biz.dfch.specmgr.general.tools._splice import body_text
from biz.dfch.specmgr.general.tools.update import update

_MINIMAL_BODY = textwrap.dedent(
    """\
    # Feature: Example Widget

    ## Plan

    ### Overview

    Short description.

    ### Requirements

    - REQ-001: The widget must render within 200ms.

    ### Acceptance Criteria

    - [ ] ACC-001: Render time stays below 200ms.

    ### Scope

    #### Included

    - The widget component itself.

    #### Explicitly Out Of Scope

    - Mobile touch gestures.

    ### Task List

    #### Phase 100: Scaffolding

    - [x] Task 100.100: Create branch and package skeleton

    ## Progress

    ### Current Status

    **As of 2026-08-30**: free-form narrative.

    ### Updates

    #### 2026-08-30 16:47:59.981Z - Paused for review

    Free-form prose describing what happened in this update.
    """
)


class TestGetFeat(unittest.TestCase):  # pylint: disable=too-many-public-methods
    """Tests for the get_feat tool (one method per read path x outcome; the feat-150 parse-failure,
    feat-153 numbered, and feat-162 byte-identical-error test groups together push the class past
    pylint's default of 20 public methods)."""

    def setUp(self) -> None:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.feat_root = tmp / "feat"
        self.enterContext(mock.patch.dict("os.environ", {FEAT_DIR_ENV_VAR: str(self.feat_root)}))

    def test_returns_matching_document(self) -> None:
        """get_feat must return the full FeatDocument for a matching id."""
        created = create_feat(_MINIMAL_BODY)

        result = get_feat(created.id)

        self.assertIsInstance(result, FeatDocument)
        self.assertEqual(result.frontmatter.id, created.id)
        self.assertEqual(result.body.text, "Feature: Example Widget")

    def test_raises_not_found_for_unknown_id(self) -> None:
        """get_feat must raise FeatNotFoundError for an id with no matching folder."""
        create_feat(_MINIMAL_BODY)

        with self.assertRaises(FeatNotFoundError) as ctx:
            get_feat("feat-99-no-such-id")
        message = str(ctx.exception)
        self.assertIn("does not exist", message)

    def _doc_path(self, id_: str) -> Path:
        """The document's on-disk README.md path, for a given id."""
        result = self.feat_root / id_ / "README.md"
        return result

    def test_raw_returns_body_text_via_shared_helper(self) -> None:
        """raw=True must return the frontmatter-stripped body text, byte-identical to the shared body_text helper's output."""
        created = create_feat(_MINIMAL_BODY)

        result = get_feat(created.id, raw=True)

        self.assertIsInstance(result, str)
        self.assertEqual(result, body_text(self._doc_path(created.id)))

    def test_raw_line_coordinates_index_into_the_splice_target(self) -> None:
        """The line numbers from a raw read must index byte-for-byte into the text the update splice targets (ACC-003/ACC-004)."""
        created = create_feat(_MINIMAL_BODY)
        lines = get_feat(created.id, raw=True).splitlines()
        k = lines.index("Short description.") + 1
        replacement = "Updated short description."

        update(id=created.id, type="feat", content=replacement, offset=k, limit=1)

        new_lines = get_feat(created.id, raw=True).splitlines()
        self.assertEqual(new_lines[k - 1], replacement)
        self.assertEqual(new_lines[: k - 1] + new_lines[k:], lines[: k - 1] + lines[k:])
        self.assertEqual(len(new_lines), len(lines))

    def test_raw_windowed_read_returns_the_requested_slice(self) -> None:
        """raw=True with offset/limit must return exactly the requested body window, each line
        keeping its trailing newline."""
        created = create_feat(_MINIMAL_BODY)
        doc_id = created.id
        lines = get_feat(doc_id, raw=True).splitlines()

        result = get_feat(doc_id, raw=True, offset=2, limit=3)

        self.assertIsInstance(result, str)
        self.assertEqual(result, "\n".join(lines[1:4]) + "\n")

    def test_raw_windowed_read_clamps_out_of_range_coordinates(self) -> None:
        """raw=True: an offset past the last body line returns the empty string, and a limit
        larger than the remaining lines caps at them."""
        created = create_feat(_MINIMAL_BODY)
        doc_id = created.id
        lines = get_feat(doc_id, raw=True).splitlines()

        self.assertEqual(get_feat(doc_id, raw=True, offset=len(lines) + 1), "")
        self.assertEqual(get_feat(doc_id, raw=True, offset=len(lines) + 10, limit=5), "")
        self.assertEqual(get_feat(doc_id, raw=True, offset=2, limit=len(lines) + 10), "\n".join(lines[1:]) + "\n")

    def test_coordinates_with_raw_false_raise_value_error(self) -> None:
        """offset/limit with raw=False must raise ValueError (naming raw), before any file access."""
        created = create_feat(_MINIMAL_BODY)

        with self.assertRaises(ValueError) as ctx:
            get_feat(created.id, raw=False, offset=2, limit=3)
        message = str(ctx.exception)
        self.assertIn("raw", message)
        self.assertIn("offset", message)
        with self.assertRaises(ValueError):
            get_feat(created.id, raw=False, limit=3)

    def test_numbered_raw_read_prefixes_absolute_line_numbers(self) -> None:
        """numbered=True must prefix every body line with ``"<n>: "`` (1-based absolute numbers, single trailing
        newline), and numbered=False must stay byte-identical to today's raw=True output (ACC-004; feat-153
        Task 5.3 cross-domain matrix)."""
        created = create_feat(_MINIMAL_BODY)
        doc_id = created.id
        unnumbered = get_feat(doc_id, raw=True)

        self.assertEqual(get_feat(doc_id, raw=True, numbered=False), unnumbered)

        lines = unnumbered.splitlines()
        expected = "".join(f"{n}: {line}\n" for n, line in enumerate(lines, start=1))
        numbered = get_feat(doc_id, raw=True, numbered=True)
        self.assertEqual(numbered, expected)
        self.assertEqual(numbered.splitlines()[1], "2: ")  # the empty body line: trailing space, no special case
        # A numbered no-window read equals the numbered whole-body-equivalent windowed read (byte-identical
        # contract).
        self.assertEqual(numbered, get_feat(doc_id, raw=True, numbered=True, offset=1))

    def test_numbered_windowed_read_starts_at_clamped_offset_and_never_restarts(self) -> None:
        """A windowed numbered read numbers from the clamped offset (absolute, not window-relative;
        ACC-011): a k < 1 window starts at 1, a k > N window is empty and prints no numbers."""
        created = create_feat(_MINIMAL_BODY)
        doc_id = created.id
        lines = get_feat(doc_id, raw=True).splitlines()
        k, m = 5, 3

        window = get_feat(doc_id, raw=True, numbered=True, offset=k, limit=m)

        self.assertEqual(window, "".join(f"{k + i}: {lines[k - 1 + i]}\n" for i in range(m)))
        self.assertEqual(
            get_feat(doc_id, raw=True, numbered=True, offset=0, limit=2), f"1: {lines[0]}\n2: {lines[1]}\n"
        )
        self.assertEqual(get_feat(doc_id, raw=True, numbered=True, offset=len(lines) + 1), "")

    def test_numbered_with_raw_false_raises_value_error_before_any_file_access(self) -> None:
        """numbered=True with raw=False must raise ValueError (ACC-005) -- even for a document that fails to
        parse: the guard fires before the feat-150 parse-failure channel."""
        created = create_feat(_MINIMAL_BODY)
        self._doc_path(created.id).write_text(
            "---\nversion: 1.0.0\n---\n\nnot a valid document, no headings at all\n", encoding="utf-8"
        )

        with self.assertRaises(ValueError) as ctx:
            get_feat(created.id, raw=False, numbered=True)
        message = str(ctx.exception)
        self.assertIn("numbered", message)
        self.assertIn("raw", message)

    def test_numbered_raw_read_of_broken_document_returns_parse_failure_result(self) -> None:
        """A numbered raw read of a document that exists but fails to parse must return the feat-150
        ParseFailureResult channel, never numbered text (ACC-004's third clause, REQ-004)."""
        created = create_feat(_MINIMAL_BODY)
        self._doc_path(created.id).write_text(
            "---\nversion: 1.0.0\n---\n\nnot a valid document, no headings at all\n", encoding="utf-8"
        )

        result = get_feat(created.id, raw=True, numbered=True)

        self.assertIsInstance(result, ParseFailureResult)
        self.assertNotIsInstance(result, str)
        self.assertEqual(result.id, created.id)

    def test_raw_no_window_read_is_byte_identical_for_a_body_without_trailing_newline(self) -> None:
        """The unnumbered no-window raw read must return the frontmatter-stripped body verbatim even when the
        body has no trailing newline -- the no-window path bypasses window_body, which would add one
        (ACC-004's byte-identity; feat-153 Task 5.2's no-trailing-newline fixture); the numbered read of the
        same body still normalizes to exactly one trailing newline."""
        created = create_feat(_MINIMAL_BODY)
        path = self._doc_path(created.id)
        path.write_text(path.read_text(encoding="utf-8").rstrip("\n"), encoding="utf-8")
        body = body_text(path)
        self.assertFalse(body.endswith("\n"))

        self.assertEqual(get_feat(created.id, raw=True), body)
        self.assertEqual(get_feat(created.id, raw=True, numbered=False), body)

        lines = body.splitlines()
        expected = "".join(f"{n}: {line}\n" for n, line in enumerate(lines, start=1))
        self.assertEqual(get_feat(created.id, raw=True, numbered=True), expected)

    def test_windowed_raw_read_coordinates_index_into_the_splice_target(self) -> None:
        """The coordinates of a windowed raw read must splice at exactly those lines, unchanged
        regions byte-identical (ACC-003 windowed)."""
        created = create_feat(_MINIMAL_BODY)
        doc_id = created.id
        lines = get_feat(doc_id, raw=True).splitlines()
        k, m = 5, 3
        window = get_feat(doc_id, raw=True, offset=k, limit=m)
        self.assertEqual(window, "\n".join(lines[k - 1 : k - 1 + m]) + "\n")
        replacement = "### Overview\n\nUpdated short description."

        update(id=doc_id, type="feat", content=replacement, offset=k, limit=m)

        new_lines = get_feat(doc_id, raw=True).splitlines()
        self.assertEqual(new_lines[k - 1 : k - 1 + m], replacement.splitlines())
        self.assertEqual(new_lines[: k - 1] + new_lines[k - 1 + m :], lines[: k - 1] + lines[k - 1 + m :])
        self.assertEqual(len(new_lines), len(lines))

    def test_raw_false_returns_parsed_document_as_before(self) -> None:
        """raw=False (explicit) must return the parsed document, exactly as the default call does."""
        created = create_feat(_MINIMAL_BODY)

        result = get_feat(created.id, raw=False)
        default = get_feat(created.id)

        self.assertIsInstance(result, FeatDocument)
        self.assertEqual(result, default)

    def test_raw_unknown_id_raises_not_found_in_both_modes(self) -> None:
        """raw=True and raw=False must both raise FeatNotFoundError for an unknown id, windowed raw
        reads included."""
        create_feat(_MINIMAL_BODY)

        with self.assertRaises(FeatNotFoundError):
            get_feat("feat-99-no-such-id", raw=True)
        with self.assertRaises(FeatNotFoundError):
            get_feat("feat-99-no-such-id", raw=True, offset=2, limit=3)
        with self.assertRaises(FeatNotFoundError):
            get_feat("feat-99-no-such-id", raw=False)

    def test_broken_document_returns_parse_failure_result(self) -> None:
        """get_feat must return a ParseFailureResult (not raise) for an id whose on-disk file fails to parse."""
        created = create_feat(_MINIMAL_BODY)
        self._doc_path(created.id).write_text(
            "---\nversion: 1.0.0\n---\n\nnot a valid document, no headings at all\n", encoding="utf-8"
        )

        result = get_feat(created.id)

        self.assertIsInstance(result, ParseFailureResult)
        self.assertEqual(result.id, created.id)
        self.assertEqual(result.path, str(self._doc_path(created.id).resolve()))
        self.assertTrue(result.error)
        self.assertNotIsInstance(result, FeatDocument)

    def test_broken_document_raw_true_returns_parse_failure_result_never_str(self) -> None:
        """raw=True on a broken document must return a ParseFailureResult, never a raw str."""
        created = create_feat(_MINIMAL_BODY)
        self._doc_path(created.id).write_text(
            "---\nversion: 1.0.0\n---\n\nnot a valid document, no headings at all\n", encoding="utf-8"
        )

        result = get_feat(created.id, raw=True)

        self.assertIsInstance(result, ParseFailureResult)
        self.assertNotIsInstance(result, str)

    def test_broken_document_error_matches_list_failed_row_get_first(self) -> None:
        """ParseFailureResult.error must be byte-identical to list_feat's failed-row error for the same broken
        file, in cold-get-then-warm-list read order (REQ-003)."""
        created = create_feat(_MINIMAL_BODY)
        self._doc_path(created.id).write_text(
            "---\nversion: 1.0.0\n---\n\nnot a valid document, no headings at all\n", encoding="utf-8"
        )

        get_result = get_feat(created.id)
        failed = [summary for summary in list_feat().results if summary.title == "<failed to parse>"]

        self.assertIsInstance(get_result, ParseFailureResult)
        self.assertEqual(len(failed), 1)
        self.assertEqual(get_result.error, failed[0].error)
        # The core defect content (this fixture's structural parse failure) must be present in both texts.
        self.assertIn("Token[0]: expected 'heading_open', got 'paragraph_open'.", get_result.error)
        self.assertIn("Token[0]: expected 'heading_open', got 'paragraph_open'.", failed[0].error)

    def test_broken_document_error_matches_list_failed_row_list_first(self) -> None:
        """ParseFailureResult.error converges to list_feat's failed-row error for the same broken file.

        feat-187-list-feat-timeout (DEC 3982712a-a46b-4b2b-809f-9c6925a49b44): this fixture (no
        headings at all) is a tier-2 defect -- a cold list_feat call resolves it via the dirty
        (frontmatter-stage) cache, whose own H1 scan raises a dirty-stage-specific error that does
        NOT yet match get_feat's full-parse (clean-stage) error text; the two converge to
        byte-identical only once a clean-stage read (e.g. this very get_feat call) has passed this
        file -- the three-tier contract's documented, deliberate exception to the pre-existing
        list/get byte-identity property (DEC 9080b37c), time-qualified for `feat` by this feature.
        """
        created = create_feat(_MINIMAL_BODY)
        self._doc_path(created.id).write_text(
            "---\nversion: 1.0.0\n---\n\nnot a valid document, no headings at all\n", encoding="utf-8"
        )

        pre_convergence = [summary for summary in list_feat().results if summary.title == "<failed to parse>"]
        self.assertEqual(len(pre_convergence), 1)
        self.assertNotIn("heading_open", pre_convergence[0].error)  # dirty-stage text, not yet converged

        get_result = get_feat(created.id)
        self.assertIsInstance(get_result, ParseFailureResult)
        self.assertIn("Token[0]: expected 'heading_open', got 'paragraph_open'.", get_result.error)

        post_convergence = [summary for summary in list_feat().results if summary.title == "<failed to parse>"]
        self.assertEqual(len(post_convergence), 1)
        self.assertEqual(get_result.error, post_convergence[0].error)
        self.assertIn("Token[0]: expected 'heading_open', got 'paragraph_open'.", post_convergence[0].error)

    def test_broken_document_list_error_is_stable_across_repeated_calls(self) -> None:
        """list_feat()'s row error text must be byte-identical across repeated calls (REQ-004)."""
        created = create_feat(_MINIMAL_BODY)
        self._doc_path(created.id).write_text(
            "---\nversion: 1.0.0\n---\n\nnot a valid document, no headings at all\n", encoding="utf-8"
        )

        first_call = [s for s in list_feat().results if s.title == "<failed to parse>"]
        second_call = [s for s in list_feat().results if s.title == "<failed to parse>"]

        self.assertEqual(len(first_call), 1)
        self.assertEqual(len(second_call), 1)
        self.assertEqual(first_call[0].error, second_call[0].error)

    def test_invalid_id_shape_raises_value_error(self) -> None:
        """An id that is not a well-formed feat-NNN-slug must raise ValueError before any file access."""
        with self.assertRaises(ValueError):
            get_feat("not-a-feat-id")


if __name__ == "__main__":
    unittest.main()
