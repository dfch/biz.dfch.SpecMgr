# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the ``update_prb`` ``@mcp.prompt()`` (Task 3.15; feat-132-prb-update
Phase 2, ACC-007).

``update_prb`` (the prompt) only ever returns instructional text -- it never
calls ``get_prb``/``question``/``update``/``set_status`` (the tools) itself
-- so these are string-content/ordering assertions on the narrated text
confirming every required step from the feature README's Design Notes is
actually present, in the right order.
"""

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.tools import _packaged_data
from biz.dfch.specmgr.prb.prompts.update_prb import update_prb


class TestUpdatePrbPrompt(unittest.TestCase):
    """Tests for the update_prb prompt."""

    def test_mentions_id(self):
        """The id argument must be interpolated into the returned text."""
        result = update_prb("abc-123")
        self.assertIn("abc-123", result)

    def test_mentions_get_prb_tool_first(self):
        """The prompt must instruct the LLM to call get_prb first,
        before the generic `update` write call."""
        result = update_prb("abc-123")
        self.assertIn("get_prb(id)", result)
        self.assertLess(result.index("get_prb(id)"), result.index('update(id, type="prb", content)'))

    def test_mentions_old_shape_recovery_via_host_file_repair(self):
        """The prompt must carry the present-tense recovery directive: a
        get_prb(id) parse failure whose error names the `problem_statement`
        field (the body missing the mandatory lead sentence under the H1, or
        the first paragraph not matching the template) leads to repairing the
        file with the host's own file-read/file-write tools (no specmgr read
        returns the body of a document that fails to parse, and the generic
        update/edit tools cannot repair one), leaving the frontmatter
        byte-unchanged, a full-text validate(full=True) dry-run before the
        write-back, and a confirming get_prb(id) call before proceeding with
        the requested change, in that order (file-read < insert < replace <
        validate < file-write < confirming get_prb(id)). Both trigger cases are
        covered: a missing lead paragraph gets the sentence inserted under the
        H1, and a non-template first paragraph is derive input for the 4 blanks
        and, after a `question`-tool check whether its uncaptured content moves
        to `## More Information`, is replaced by the sentence (never kept as a
        second paragraph). The frontmatter rule follows the second case bullet
        after a blank line, indented as a paragraph of sub-step 3, so CommonMark
        renders it for both cases, not as a lazy continuation of that bullet. The
        negative assertions run on the recovery-block slice only: the rest of
        the prompt legitimately keeps `update(id, type="prb", content)` and
        `get_prb(id, raw=True, numbered=True)`. The slice ends at the
        `## 2. If no change was specified` heading line itself, not at the
        block's own backticked reference to it."""
        result = update_prb("abc-123")
        start = result.index("**Old-shape recovery.**")
        end = result.index("\n## 2. If no change was specified")
        self.assertLess(result.index("get_prb(id)"), start)
        self.assertLess(start, end)
        block = result[start:end]
        self.assertIn("If `get_prb(id)` returns a parse failure", block)
        self.assertIn("missing the mandatory lead sentence", block)
        self.assertIn("problem_statement", block)
        self.assertIn("No specmgr read returns the body of a document that fails to parse", block)
        self.assertIn("read the raw file with the host's own file-read tool at", block)
        self.assertIn("the `path` the parse-failure result carries", block)
        self.assertIn("For either case above and for a `version` error, leave the frontmatter", block)
        # A blank line, then a 3-space indent: a paragraph of sub-step 3, outside both nested case bullets.
        self.assertIn(
            "before the sub-step 4 `validate` dry-run.\n\n   For either case above and for a `version` error, leave the",
            block,
        )
        self.assertIn("`updated` included: a repair is", block)
        self.assertIn("file-write tool -- the generic `update`/`edit` tools re-parse the", block)
        self.assertIn("cannot repair one", block)
        self.assertIn("Confirm the repair with a real `get_prb(id)` call -- it must parse", block)
        self.assertIn("which bumps `updated`", block)
        # The two-case wording is asserted wrap-independently on the whitespace-normalized slice.
        flat = " ".join(block.split())
        self.assertIn(
            "If the first paragraph under the H1 does not match the template, read that existing paragraph "
            "as well: it is derive input for the same 4 blanks.",
            flat,
        )
        self.assertIn("- If the lead paragraph is missing: Insert the confirmed sentence", flat)
        self.assertIn(
            "- If the first paragraph under the H1 does not match the template: First use the `question` tool "
            "to ask whether content of the existing paragraph that the confirmed sentence does not capture "
            "moves to the PRB's `## More Information` section (confirm the exact heading with "
            "`get_prb_schema` or `get_prb_template` first). Then replace that paragraph with the confirmed "
            "sentence. Do not add the sentence as a second paragraph above it. On a yes to that question, append "
            "that content under `## More Information`, adding the heading as the last section of the body (after "
            "`## References`) if the PRB has none, in the same raw-file edit and before the sub-step 4 `validate` "
            "dry-run.",
            flat,
        )
        validate_call = 'validate(type="prb", content=<the full raw file text>, full=True)'
        self.assertIn(validate_call, block)
        file_read = block.index("read the raw file with the host's own file-read tool at")
        insert = block.index("Insert the confirmed sentence as its own paragraph directly under the")
        validate = block.index(validate_call)
        replace = block.index("replace that paragraph with the confirmed sentence")
        move = block.index("append that content under `## More Information`")
        file_write = block.index("file-write tool -- the generic `update`/`edit` tools re-parse the")
        confirm = block.index("Confirm the repair with a real `get_prb(id)` call -- it must parse")
        self.assertLess(file_read, insert)
        self.assertLess(insert, replace)
        self.assertLess(replace, move)
        self.assertLess(move, validate)
        self.assertLess(validate, file_write)
        self.assertLess(file_write, confirm)
        self.assertNotIn("get_prb(id, raw=True)", block)
        self.assertNotIn('update(id, type="prb", content)', block)

    def test_old_shape_recovery_is_entered_on_a_version_error(self):
        """The frontmatter is parsed before the body, so an old-shape PRB with
        a wrong or missing `version` reports only `field 'version'`: the
        recovery block's trigger names that error too, a `version` error skips
        the lead-sentence work, and the `validate` loop continues with the
        `problem_statement` error the `version` error hid (feat-307 Phase 160,
        E1)."""
        result = update_prb("abc-123")
        block = result[result.index("**Old-shape recovery.**") : result.index("\n## 2. If no change")]
        flat = " ".join(block.split())
        self.assertIn(
            "or the first paragraph does not match the template) or names the field `version` (`field 'version'`), "
            "do not treat this as a fatal error.",
            flat,
        )
        self.assertIn(
            "For a `version` error, skip the lead-sentence work of sub-steps 2 and 3 and set or add only the "
            "`version:` line",
            flat,
        )
        self.assertIn(
            "If `validate` then names the `problem_statement` field (the body defect the `version` error hid), do "
            "sub-steps 2 and 3 for it in the same raw text before you call `validate` again.",
            flat,
        )

    def test_any_other_parse_failure_goes_to_the_repair_prompt(self):
        """After the recovery block, any other `ParseFailureResult` goes to
        the `repair` prompt, then step 1 starts again, like in the sibling
        update prompts (feat-307 Phase 160, G1)."""
        result = update_prb("abc-123")
        step = result[result.index("## 1. Read current state first") : result.index("\n## 2. If no change")]
        flat = " ".join(step.split())
        self.assertIn(
            "If `get_prb(id)` returns any other `ParseFailureResult` (`error`/`path`/`id`) -- an error that names "
            "neither the `problem_statement` field nor the field `version` -- the stored file fails to parse for "
            'another reason. Do not work around it: repair the document first with the `repair` prompt (`type="prb"`, '
            "`id=abc-123`), then start again with step 1.",
            flat,
        )
        self.assertLess(
            flat.index("Confirm the repair with a real `get_prb(id)` call"),
            flat.index("returns any other `ParseFailureResult`"),
        )

    def test_recovery_block_stop_rule(self):
        """Inside the recovery-block slice (from the bold lead-in to the
        "returns any other `ParseFailureResult`" paragraph), sub-step 4 ends
        with the stop rule, whose categories follow the real error shapes
        (feat-306-update-recovery-exit, REQ-001, ACC-001, Phase 130 and
        Phase 140): an error that names a frontmatter field other than
        `version` (`frontmatter block, field '<name>'`), with or without
        `version`, a YAML error (`in "the frontmatter block"`), a body error
        whose fix would delete or move lines above the H1, or a `validate`
        call that fails with "no frontmatter block was found" stops the
        loop; a `version` error alone does not, and three `validate` calls
        in total returning `valid: false` stop it too; the count belongs to
        one pass, one entry into the block from step 1. Nothing is written,
        and the document goes to the `repair` prompt with the wording of the
        route for other parse failures. The entry-time stop comes before
        sub-step 1. For the "missing or empty" error, the sub-step 3
        frontmatter rule adds a block to a text without one, fills an empty
        block in place, and otherwise stops for a damaged block, with a
        proposed fix that names what the raw text shows (Phase 150); both
        stops summarize the hand-off. The guard against
        deleting or moving lines above the H1 follows the first loop
        sentence; both loop sentences are limited to a `version` error or a
        body error and name the stop rule (Phase 110 and Phase 120)."""
        result = update_prb("abc-123")
        start = result.index("**Old-shape recovery.**")
        end = result.index("\nIf `get_prb(id)` returns any other `ParseFailureResult`")
        self.assertLess(start, end)
        flat = " ".join(result[start:end].split())
        entry_stop = (
            "If the `get_prb(id)` error that enters this block also names a frontmatter field other than `version` "
            "(`frontmatter block, field '<name>'`), stop at once, without editing or calling `validate`, and hand "
            "off as the end of sub-step 4 says (write nothing, report the error and the proposed fix, then the "
            "`repair` prompt and step 1)."
        )
        missing_block = (
            "When the error ends with `Found no frontmatter` (the frontmatter is missing or empty), look at the "
            "lines above the H1. With no `---` line and no frontmatter key there, add a `---` delimited frontmatter "
            "block that holds it at the top."
        )
        empty_block = (
            "With an empty block -- a `---` line first (after any blank lines), then only blank lines, a comment, "
            "`null`, `~` or `{}`, then a second `---` line -- put the `version:` line between the two `---` lines, "
            "in place of a `null`, `~` or `{}` line."
        )
        damaged_block = (
            "Otherwise the frontmatter block is damaged, not missing: stop at once, before any edit or `validate` "
            "call, and hand off as the end of sub-step 4 says (write nothing, report the error and the proposed "
            "fix, then the `repair` prompt and step 1). The proposed fix names what the raw text shows: a missing "
            "closing `---` line, a missing opening `---` line above keys such as `id:`, `created:` or `status:`, or "
            "a block that is not a YAML mapping."
        )
        above_h1 = "Never fix a body error by deleting or moving lines above the H1."
        stop_rule = (
            "Stop the loop when `validate` reports an error that names a frontmatter field other than `version` "
            "(`frontmatter block, field '<name>'`), with or without `version`; a YAML error "
            '(`in "the frontmatter block"`); or a body error whose fix would delete or move lines above the H1. Stop '
            'it as well when the `validate` call fails with "no frontmatter block was found" -- the call raises or '
            "returns a tool error, not `valid: false`, since your edit left no usable frontmatter block (a `---` "
            "line removed or broken, or a block that is not a YAML mapping). A `version` error with "
            "`not a version in the schema history` alone does not stop the loop; the `Found no frontmatter` one is "
            "handled at entry only, by the sub-step 3 rule that adds or fills a block or stops for a damaged one. Stop it too when three `validate` calls in total have "
            "returned `valid: false`, the calls spent on a `version` error included. The count belongs to one "
            "pass, one entry into this block from step 1: it starts again only when step 1 enters this block again "
            "after the restart, and going back to an earlier sub-step inside the loop does not start a new pass. In "
            "each case, write nothing, report the last error and its "
            'proposed fix to the user, and repair the document first with the `repair` prompt (`type="prb"`, '
            "`id=abc-123`), then start again with step 1."
        )
        for sentence in (entry_stop, missing_block, empty_block, damaged_block, above_h1, stop_rule):
            with self.subTest(sentence=sentence[:40]):
                self.assertEqual(1, flat.count(sentence))
        stop = flat.index(stop_rule)
        # The entry-time stop comes before the first sub-step, so the agent meets it before it edits anything.
        self.assertLess(flat.index(entry_stop), flat.index("1. No specmgr read returns"))
        # Phase 150: a missing block is added, an empty block is filled in place, and guard (a) stops for any other
        # block; all three come before the dry run.
        self.assertLess(flat.index(missing_block), flat.index(empty_block))
        self.assertLess(flat.index(empty_block), flat.index(damaged_block))
        self.assertLess(flat.index(damaged_block), flat.index("4. Dry-run the repaired text with"))
        # Phase 110/120: both loop sentences name the stop rule, and the first one, like the second, applies to a
        # `version` error or a body error only, so an agent reading in order fixes no other frontmatter line.
        loop_sentences = (
            "While it returns `valid: false`, read the `errors[].message`; for a `version` error or a body error, "
            "apply the smallest fix and call `validate` again, until it returns `valid: true` or the stop rule "
            "below applies. " + above_h1,
            "for a `version` error or a body error, fix the first reported error, call `validate` again, and "
            "repeat until it passes or the stop rule below applies;",
        )
        for sentence in loop_sentences:
            with self.subTest(sentence=sentence):
                self.assertEqual(1, flat.count(sentence))
                self.assertLess(flat.index(sentence), stop)
        self.assertNotIn("`errors[].message`, apply the smallest fix", flat)
        # Phase 130: the categories that matched no real error, or every `version` error, are gone.
        # Phase 140: the "missing or empty" error never reaches the loop (`validate(full=True)` raises for it).
        removed_phrases = (
            "frontmatter-delimiter",
            "a line inside the frontmatter block",
            "not a `version` error alone",
            'the "missing or empty" one included',
            "Add that block only to a text without one",
            "the most likely defect",
            "already starts with a `---` line",
        )
        for removed in removed_phrases:
            with self.subTest(removed=removed):
                self.assertNotIn(removed, flat)
        self.assertLess(flat.index("or add `version: '<expected>'` when the key is missing"), stop)
        self.assertLess(flat.index("If `validate` then names the"), stop)
        self.assertLess(stop, flat.index("Write the `validate`-green text back to the same `path`"))

    def test_recovery_block_branches_on_the_version_signatures(self):
        """feat-326 ACC-012 (REQ-014): inside the recovery-block slice, an error
        that carries `written with a newer schema version` stops at once and
        asks the user with the `question` tool (upgrade SpecMgr, a hand edit
        of the `version:` line, or write nothing), at the entry and in the
        loop, where that `validate` call does not count toward the feat-306
        limit; an error that carries `not a version in the schema history`
        is fixed by the `version:` line with `specmgr://schema-history/prb`;
        a body error about an unknown section is never fixed by deleting a
        reference section; the feat-307 wording is gone."""
        result = update_prb("abc-123")
        start = result.index("**Old-shape recovery.**")
        end = result.index("\nIf `get_prb(id)` returns any other `ParseFailureResult`")
        flat = " ".join(result[start:end].split())
        self.assertIn("If that error carries `written with a newer schema version`", flat)
        self.assertIn("ask the user with the `question` tool whether a newer SpecMgr wrote it", flat)
        self.assertIn("tell the user to upgrade SpecMgr", flat)
        self.assertIn("Unsure: write nothing.", flat)
        self.assertIn("(that call does not count toward the limit below)", flat)
        self.assertIn("when an error carries `not a version in the schema history`", flat)
        self.assertIn("`specmgr://schema-history/prb` holds the conversion steps", flat)
        self.assertIn("never delete a reference section only to make `validate` pass", flat)
        for removed in ("`version is mandatory`", "the error says the frontmatter is missing or empty"):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, flat)
        self.assertLess(
            flat.index("written with a newer schema version"), flat.index("set or add only the `version:` line")
        )

    def test_recovery_stop_rule_lines_wrap_at_78_columns(self):
        """Every line of the entry-time stop, of the sub-step 3 frontmatter
        rule (the damaged-block guard included), and of sub-step 4 of the
        recovery block in the packaged instruction file -- the dry-run loop
        and its stop rule -- is at most 78 columns wide
        (feat-306-update-recovery-exit, ACC-003, Phase 130)."""
        text = _packaged_data.read_packaged_text("prb", "update_instructions", "md")
        slices = {
            "entry stop": (
                "\nIf the `get_prb(id)` error that enters this block",
                "\nFor a `version` error, skip the lead-sentence work",
            ),
            "frontmatter rule": (
                "\n\n   For either case above and for a `version` error",
                "\n4. Dry-run the repaired text with",
            ),
            "sub-step 4": ("\n4. Dry-run the repaired text with", "\n5. Write the `validate`-green text back"),
        }
        for name, (first, last) in slices.items():
            start = text.index(first) + 1
            end = text.index(last, start)
            lines = text[start:end].splitlines()
            self.assertTrue(lines, name)
            for number, line in enumerate(lines, start=1):
                with self.subTest(slice=name, line=number):
                    self.assertLessEqual(len(line), 78, line)
        sub_step_4 = text[text.index("\n4. Dry-run the repaired text with") :]
        self.assertIn("   Stop the loop when `validate` reports an error that names a\n", sub_step_4)

    def test_no_change_history_wording_in_recovery_and_preamble(self):
        """The preamble and step 1 (the recovery block included) state the
        present behavior only: no `previously`, `now`, `instead of`,
        `formerly`, or `used to be` (feat-306-update-recovery-exit,
        ACC-003)."""
        result = update_prb("abc-123")
        text = result[: result.index("\n## 2. If no change was specified")].lower()
        for pattern in (r"\bpreviously\b", r"\bnow\b", r"\binstead of\b", r"\bformerly\b", r"\bused to be\b"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, text))

    def test_mentions_deriving_or_eliciting_lead_sentence_blanks(self):
        """The recovery flow must instruct deriving/confirming (or eliciting)
        the lead sentence's 4 blanks, mirroring create_prb's own flow (REQ-006)."""
        result = update_prb("abc-123")
        self.assertIn("create_prb", result)
        self.assertIn("derive-then-confirm", result)
        self.assertIn("`What` -> both `[Current state]` and", result)
        self.assertIn("`Who` -> `[stakeholder]`", result)
        self.assertIn("`Why` ->", result)
        self.assertIn("[underlying cause]", result)

    def test_mentions_inserting_sentence_under_h1_then_proceeding(self):
        """The recovery flow must instruct inserting the composed sentence
        directly under the H1, then proceeding with the originally requested
        change once the document parses again."""
        result = update_prb("abc-123")
        self.assertIn("Insert the confirmed sentence as its own paragraph directly under the", result)
        self.assertIn("H1 title", result)
        self.assertIn("proceeding to `## 2. If no change was specified`", result)
        self.assertIn("below with the originally requested change", result)

    def test_mentions_both_generic_mutation_tools(self):
        """Both the generic `update` (type="prb") and `set_status`
        (type="prb") call shapes must be named."""
        result = update_prb("abc-123")
        for tool in ('update(id, type="prb", content)', 'set_status(id, type="prb", status)'):
            self.assertIn(tool, result)

    def test_mentions_range_update_flow(self):
        """The prompt must teach the line-range flow: read the exact body
        via get_prb(id, raw=True, numbered=True), identify the 1-based line to start at
        and how many lines to replace (N+1 is end-of-body), call
        `update` with offset/limit passing only the replacement lines;
        whole-body for multi-section or uncertain changes."""
        result = update_prb("abc-123")
        self.assertIn("get_prb(id, raw=True, numbered=True)", result)
        self.assertIn("1-based line to start at and how many", result)
        self.assertIn("offset = N+1", result)
        self.assertIn('update(id, type="prb", content, offset=..., limit=...)', result)
        self.assertIn("multi-section change, or whenever you are", result)
        self.assertIn("byte-identical", result)
        self.assertLess(
            result.index("get_prb(id, raw=True, numbered=True)"),
            result.index('update(id, type="prb", content, offset=..., limit=...)'),
        )

    def test_mentions_showing_which_questions_are_answered(self):
        """The prompt must instruct showing which of the 7 questions are already answered."""
        result = update_prb("abc-123")
        self.assertIn("already have answers", result)
        for heading in (
            "What Is the Problem?",
            "Why Is It a Problem?",
            "Where Is the Problem Observed?",
            "Who Is Impacted?",
            "When Was the Problem First Observed?",
            "How Is the Problem Observed?",
            "How Often Is the Problem Observed?",
        ):
            self.assertIn(heading, result)

    def test_mentions_full_resynthesis_not_append(self):
        """The prompt must call out that Summary regeneration is a full re-synthesis, not an append."""
        result = update_prb("abc-123")
        self.assertIn("full re-synthesis", result)
        self.assertIn("not an append", result)

    def test_mentions_redrafting_and_confirming_gap(self):
        """The prompt must instruct re-drafting Gap and confirming it via the question tool."""
        result = update_prb("abc-123")
        self.assertIn("Re-draft", result)
        self.assertIn("confirm", result)

    def test_instructions_interpolated_when_given(self):
        """A given instructions string must appear verbatim in the returned text."""
        result = update_prb("abc-123", instructions="Add a new Impact statement.")
        self.assertIn("Add a new Impact statement.", result)

    def test_prompts_for_input_when_instructions_absent(self):
        """Absent instructions must tell the LLM to ask the user, not guess."""
        result = update_prb("abc-123")
        self.assertIn("ask the user", result)

    def test_mentions_whole_body_replace_warning(self):
        """The whole-body-replace caveat for the generic `update` tool must be present."""
        result = update_prb("abc-123")
        self.assertIn("whole-body replace", result)

    def test_mentions_status_never_via_update(self):
        """The prompt must clarify that the generic `update` tool never changes status."""
        result = update_prb("abc-123")
        self.assertIn("`update` never accepts or changes `status`", result)

    def test_mentions_set_status_as_separate_optional_followup(self):
        """The generic `set_status` tool (type="prb") must be framed as a
        separate, optional follow-up."""
        result = update_prb("abc-123")
        self.assertIn("separate, optional", result)

    def test_instructions_loaded_from_packaged_data_file(self):
        """The instructional text must come from prb/data/prb_update_instructions.md,
        not an inline Python string -- reads fresh on every call, no cache."""
        with tempfile.TemporaryDirectory() as tmp:
            instructions_path = Path(tmp) / "prb_update_instructions.md"
            instructions_path.write_text("first $id / $instructions", encoding="utf-8")

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=instructions_path):
                first = update_prb("abc-123", instructions="Add a new Impact statement.")
                instructions_path.write_text("second $id / $instructions", encoding="utf-8")
                second = update_prb("abc-123", instructions="Add a new Impact statement.")

            self.assertEqual(first, "first abc-123 / Add a new Impact statement.")
            self.assertEqual(second, "second abc-123 / Add a new Impact statement.")

    def test_raises_file_not_found_when_instructions_missing(self):
        """A missing packaged instructions file must propagate FileNotFoundError uncaught."""
        with tempfile.TemporaryDirectory() as tmp:
            missing_path = Path(tmp) / "does-not-exist.md"

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=missing_path):
                with self.assertRaises(FileNotFoundError):
                    update_prb("abc-123")


if __name__ == "__main__":
    unittest.main()
