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

"""Tests for the ``update_req`` ``@mcp.prompt()`` (Task 3.19)."""

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.tools import _packaged_data
from biz.dfch.specmgr.req.prompts.update_req import update_req


class TestUpdateReqPrompt(unittest.TestCase):
    """Tests for the update_req prompt."""

    def test_mentions_id(self):
        """The id argument must be interpolated into the returned text."""
        result = update_req("abc-123")
        self.assertIn("abc-123", result)

    def test_mentions_get_req_tool_first(self):
        """The prompt must instruct the LLM to call get_req first,
        before the generic `update` write call."""
        result = update_req("abc-123")
        self.assertIn("get_req(id)", result)
        self.assertLess(result.index("get_req(id)"), result.index('update(id, type="req", content)'))

    def test_mentions_both_generic_mutation_tools(self):
        """Both the generic `update` (type="req") and `set_status`
        (type="req") call shapes must be named."""
        result = update_req("abc-123")
        for tool in ('update(id, type="req", content)', 'set_status(id, type="req", status)'):
            self.assertIn(tool, result)

    def test_mentions_legacy_level_recovery_directive(self):
        """The prompt must carry the present-tense recovery directive: a
        get_req parse failure naming the ## Level value leads to reading
        specmgr://iso29148, repairing the file with the host's own
        file-read/file-write tools (no specmgr read returns the body of a
        document that fails to parse, and the generic update/edit tools
        cannot repair one), and a confirming get_req(id) call before
        proceeding with the requested change."""
        result = update_req("abc-123")
        self.assertIn("**Legacy `## Level` value recovery.**", result)
        self.assertIn("If `get_req(id)` returns a parse", result)
        self.assertIn("failure whose error names the `## Level` value", result)
        flat = " ".join(result.split())
        self.assertIn(
            "read the cross-cutting `specmgr://iso29148` resource to confirm the four kinds (BRS, StRS, SyRS, SRS)",
            flat,
        )
        for kind in ("BRS", "StRS", "SyRS", "SRS"):
            with self.subTest(kind=kind):
                self.assertIn(kind, result)
        self.assertIn("No specmgr read returns the body of a document that fails to parse", result)
        self.assertIn("read the raw file with the host's own file-read tool at", result)
        self.assertIn("the `path` the parse-failure result carries", result)
        self.assertIn("Write the `validate`-green text back to the same `path` with", result)
        self.assertIn("the host's own file-write tool -- the generic `update`/`edit` tools", result)
        self.assertIn("Confirm the repair with a real `get_req(id)` call -- it must parse", result)
        self.assertIn("before proceeding to step 2 below with the originally", result)
        self.assertLess(
            result.index("**Legacy `## Level` value recovery.**"),
            result.index("## 2. If no change was specified"),
        )

    def test_preamble_names_legacy_level_recovery_as_the_one_exception(self):
        """The preamble must name the Legacy `## Level` value recovery block
        as the one exception to both of its clauses (no raw markdown beyond
        the `update` content, and every change through the specmgr MCP
        tools): that block uses the host's own file-read/file-write tools
        and leaves the frontmatter byte-for-byte unchanged (ACC-001)."""
        result = update_req("abc-123")
        preamble = result[: result.index("\n## 1. Read current state first")]
        flat = " ".join(preamble.split())
        self.assertIn(
            "Do not write raw markdown yourself beyond the body content you pass to `update`, and every change "
            "to the document goes through the specmgr MCP tools listed below -- with one exception: the "
            '"Legacy `## Level` value recovery" block in step 1 repairs a document that fails to parse with '
            "the host's own file-read/file-write tools and leaves its frontmatter block byte-for-byte unchanged, "
            "except its `version:` line (see step 1).",
            flat,
        )

    def test_legacy_level_recovery_block_rules_order_and_absences(self):
        """Inside the recovery-block slice (from the bold block lead-in to
        the `## 2. If no change was specified` heading line, not an inline
        mention), the block must carry the frontmatter rule, the
        `validate(full=True)` dry-run loop, and the step 3 tool-mapping
        sentence (ACC-002); order the dry run before the host file-write
        sub-step before the confirming `get_req(id)` call, each anchored on a
        phrase unique in the slice (ACC-003); and contain neither a
        `get_req(id, raw=True)` read nor an `update(id, type="req", content)`
        call (ACC-004)."""
        result = update_req("abc-123")
        start = result.index("**Legacy `## Level` value recovery.**")
        end = result.index("\n## 2. If no change was specified")
        self.assertLess(start, end)
        block = result[start:end]
        flat = " ".join(block.split())
        self.assertIn(
            "Leave the frontmatter block byte-for-byte unchanged -- `id`, `created`, `status`, `version`, and "
            "`updated` included: a repair is not an edit.",
            flat,
        )
        validate_call = 'validate(type="req", content=<the full raw file text>, full=True)'
        self.assertIn(validate_call, block)
        self.assertIn(
            "While it returns `valid: false`, read the `errors[].message`; for a `version` error or a body error, "
            "apply the smallest fix and call `validate` again, until it returns `valid: true` or the stop rule "
            "below applies.",
            flat,
        )
        self.assertIn(
            "That change follows the tool mapping in step 3, and each of those write tools bumps `updated` itself "
            "when it writes.",
            flat,
        )
        anchors = (
            validate_call,
            "Write the `validate`-green text back to the same `path` with",
            "Confirm the repair with a real `get_req(id)` call -- it must parse",
        )
        for anchor in anchors:
            with self.subTest(anchor=anchor):
                self.assertEqual(1, block.count(anchor))
        positions = [block.index(anchor) for anchor in anchors]
        self.assertEqual(sorted(positions), positions)
        self.assertNotIn("get_req(id, raw=True)", block)
        self.assertNotIn('update(id, type="req", content)', block)

    def test_legacy_level_recovery_is_entered_on_a_version_error(self):
        """The frontmatter is parsed before the body, so a document with a
        legacy `## Level` value and a wrong or missing `version` reports only
        `field 'version'`: the recovery block's trigger names that error too,
        `## Level`-only sub-step 1 is conditional, and the `validate` loop
        continues with the `## Level` error the `version` error hid
        (feat-307 Phase 160, E1)."""
        result = update_req("abc-123")
        block = result[result.index("**Legacy `## Level` value recovery.**") : result.index("\n## 2. If no change")]
        flat = " ".join(block.split())
        self.assertIn(
            "If `get_req(id)` returns a parse failure whose error names the `## Level` value (the value does not "
            "match one of the four ISO 29148 kinds) or names the field `version` (`field 'version'`), do not treat "
            "this as a fatal error.",
            flat,
        )
        self.assertIn("1. If the error names the `## Level` value, read the cross-cutting `specmgr://iso29148`", flat)
        self.assertIn("for a `version` error, set or add only the `version:` line", flat)
        self.assertIn(
            "If `validate` then names the `## Level` value (the body defect the `version` error hid), choose the "
            "kind as in sub-step 1 and fix it in the same raw text before you call `validate` again.",
            flat,
        )

    def test_any_other_parse_failure_goes_to_the_repair_prompt(self):
        """After the recovery block, any other `ParseFailureResult` goes to
        the `repair` prompt, then step 1 starts again, like in the sibling
        update prompts (feat-307 Phase 160, G1)."""
        result = update_req("abc-123")
        step = result[result.index("## 1. Read current state first") : result.index("\n## 2. If no change")]
        flat = " ".join(step.split())
        self.assertIn(
            "If `get_req(id)` returns any other `ParseFailureResult` (`error`/`path`/`id`) -- an error that names "
            "neither the `## Level` value nor the field `version` -- the stored file fails to parse for another "
            'reason. Do not work around it: repair the document first with the `repair` prompt (`type="req"`, '
            "`id=abc-123`), then start again with step 1.",
            flat,
        )
        self.assertLess(
            flat.index("Confirm the repair with a real `get_req(id)` call"),
            flat.index("returns any other `ParseFailureResult`"),
        )

    def test_recovery_block_stop_rule(self):
        """Inside the recovery-block slice (from the bold lead-in to the
        "returns any other `ParseFailureResult`" paragraph), sub-step 4 ends
        with the stop rule: a frontmatter defect other than one that names the
        field `version`, or three `validate` calls returning `valid: false`,
        ends the loop; nothing is written, and the document goes to the
        `repair` prompt with the wording of the route for other parse
        failures. The stop rule follows the sentence that sets or adds the
        `version:` line and the `version`-hidden body-defect sentence
        (feat-306-update-recovery-exit, REQ-001, ACC-001). A message that
        names another frontmatter field stops the loop even if it names
        `version` too, the count starts again with each pass through the
        block, and an entering `get_<d>(id)` error that already names
        another frontmatter field stops at once; both loop sentences before
        the stop rule are limited to a `version` error or a body error and
        name the stop rule (Phase 110 and Phase 120)."""
        result = update_req("abc-123")
        start = result.index("**Legacy `## Level` value recovery.**")
        end = result.index("\nIf `get_req(id)` returns any other `ParseFailureResult`")
        self.assertLess(start, end)
        flat = " ".join(result[start:end].split())
        stop_rule = (
            "Stop the loop when `validate` reports a frontmatter defect that is not a `version` error alone -- an "
            "`errors[].message` that names another frontmatter field (with or without `version`), a YAML or "
            "frontmatter-delimiter error, or a line inside the frontmatter block -- or when three `validate` calls in "
            "total have returned `valid: false`, the calls spent on a `version` error included. The count starts "
            "again with each pass through this block, for example after the restart at step 1. If the "
            "`get_req(id)` error that enters this block already names another frontmatter field, or is a YAML or "
            "frontmatter-delimiter error, stop at once, without a `validate` call. In each case, write nothing, "
            "report the last error and its proposed fix to the user, and repair the document first with the "
            '`repair` prompt (`type="req"`, `id=abc-123`), then start again with step 1.'
        )
        self.assertEqual(1, flat.count(stop_rule))
        stop = flat.index(stop_rule)
        # Phase 110/120: both loop sentences name the stop rule, and the first one, like the second, applies to a
        # `version` error or a body error only, so an agent reading in order fixes no other frontmatter line.
        loop_sentences = (
            "While it returns `valid: false`, read the `errors[].message`; for a `version` error or a body error, "
            "apply the smallest fix and call `validate` again, until it returns `valid: true` or the stop rule "
            "below applies.",
            "for a `version` error or a body error, fix the first reported error, call `validate` again, and "
            "repeat until it passes or the stop rule below applies;",
        )
        for sentence in loop_sentences:
            with self.subTest(sentence=sentence):
                self.assertEqual(1, flat.count(sentence))
                self.assertLess(flat.index(sentence), stop)
        self.assertNotIn("`errors[].message`, apply the smallest fix", flat)
        self.assertLess(flat.index("or add `version: '<expected>'` when the key is missing"), stop)
        self.assertLess(flat.index("If `validate` then names the"), stop)
        self.assertLess(stop, flat.index("Write the `validate`-green text back to the same `path`"))

    def test_recovery_sub_step_4_wraps_at_78_columns(self):
        """Every line of sub-step 4 of the recovery block in the packaged
        instruction file -- the dry-run loop and its stop rule -- is at most
        78 columns wide (feat-306-update-recovery-exit, ACC-003)."""
        text = _packaged_data.read_packaged_text("req", "update_instructions", "md")
        start = text.index("\n4. Dry-run the repaired text with") + 1
        end = text.index("\n5. Write the `validate`-green text back", start)
        lines = text[start:end].splitlines()
        self.assertIn("   Stop the loop when `validate` reports a frontmatter defect that is not", lines)
        for number, line in enumerate(lines, start=1):
            with self.subTest(line=number):
                self.assertLessEqual(len(line), 78, line)

    def test_no_change_history_wording_in_recovery_and_preamble(self):
        """The preamble and the recovery block state the present behavior
        only: no `previously`, `now`, `instead of`, `formerly`, or
        `used to be` (ACC-006)."""
        result = update_req("abc-123")
        text = result[: result.index("\n## 2. If no change was specified")].lower()
        for pattern in (r"\bpreviously\b", r"\bnow\b", r"\binstead of\b", r"\bformerly\b", r"\bused to be\b"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, text))

    def test_mentions_range_update_flow(self):
        """The prompt must teach the line-range flow: read the exact body
        via get_req(id, raw=True, numbered=True), identify the 1-based line to start at
        and how many lines to replace (N+1 is end-of-body), call
        `update` with offset/limit passing only the replacement lines;
        whole-body for multi-section or uncertain changes."""
        result = update_req("abc-123")
        self.assertIn("get_req(id, raw=True, numbered=True)", result)
        self.assertIn("1-based line to start at and how many", result)
        self.assertIn("offset = N+1", result)
        self.assertIn('update(id, type="req", content, offset=..., limit=...)', result)
        self.assertIn("multi-section change, or whenever you are", result)
        self.assertIn("byte-identical", result)
        self.assertLess(
            result.index("get_req(id, raw=True, numbered=True)"),
            result.index('update(id, type="req", content, offset=..., limit=...)'),
        )

    def test_instructions_interpolated_when_given(self):
        """A given instructions string must appear verbatim in the returned text."""
        result = update_req("abc-123", instructions="Change the status to accepted.")
        self.assertIn("Change the status to accepted.", result)

    def test_prompts_for_input_when_instructions_absent(self):
        """Absent instructions must tell the LLM to ask the user, not guess."""
        result = update_req("abc-123")
        self.assertIn("ask the user", result)

    def test_mentions_whole_body_replace_warning(self):
        """The whole-body-replace caveat for the generic `update` tool must be present."""
        result = update_req("abc-123")
        self.assertIn("whole-body replace", result)

    def test_mentions_status_never_via_update(self):
        """The prompt must clarify that the generic `update` tool never changes status."""
        result = update_req("abc-123")
        self.assertIn("`update` never accepts or changes `status`", result)

    def test_instructions_loaded_from_packaged_data_file(self):
        """The instructional text must come from req/data/req_update_instructions.md,
        not an inline Python string -- reads fresh on every call, no cache."""
        with tempfile.TemporaryDirectory() as tmp:
            instructions_path = Path(tmp) / "req_update_instructions.md"
            instructions_path.write_text("first $id / $instructions", encoding="utf-8")

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=instructions_path):
                first = update_req("abc-123", instructions="Change the status to accepted.")
                instructions_path.write_text("second $id / $instructions", encoding="utf-8")
                second = update_req("abc-123", instructions="Change the status to accepted.")

            self.assertEqual(first, "first abc-123 / Change the status to accepted.")
            self.assertEqual(second, "second abc-123 / Change the status to accepted.")

    def test_raises_file_not_found_when_instructions_missing(self):
        """A missing packaged instructions file must propagate FileNotFoundError uncaught."""
        with tempfile.TemporaryDirectory() as tmp:
            missing_path = Path(tmp) / "does-not-exist.md"

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=missing_path):
                with self.assertRaises(FileNotFoundError):
                    update_req("abc-123")


if __name__ == "__main__":
    unittest.main()
