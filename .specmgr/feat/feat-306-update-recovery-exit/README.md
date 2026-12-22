---
classification: null
created: '2026-12-13T15:32:16.744+01:00'
id: feat-306-update-recovery-exit
status: review
type: feat
updated: '2026-12-22T22:23:42.873+01:00'
version: 1.0.0
---

# Feature: Update-Prompt Recovery Blocks Get an Exit and a Route for Other Parse Failures

## Plan

### Overview

The `update_req` and `update_prb` MCP prompts each carry a recovery block in step 1 that repairs one known legacy defect with the host's own file-read/file-write tools: `update_req`'s "Legacy `## Level` value recovery." and `update_prb`'s "Old-shape recovery." (the `problem_statement` lead sentence). The review of FEAT feat-273-req-update-prompt-preamble (GitHub issue #273, PR #300) found two gaps that both blocks share, deferred here as GitHub issue #306:

- G1 -- no exit from the dry-run loop. The block tells the agent to call `validate(type=..., content=<the full raw file text>, full=True)` and, while it returns `valid: false`, "apply the smallest fix" until it returns `valid: true`. The same block and the preamble forbid any change to the frontmatter block except its `version:` line. When `validate` reports any other frontmatter defect, the two instructions conflict; when the fixes do not converge, nothing tells the agent to stop.
- I3 -- no route for other parse failures. Step 1 enters the block only when the `get_<d>(id)` parse failure names the recovered field (`## Level` / `problem_statement`). The parser stops at the first defect, so the parse-failure `error` names only that one, and a document whose first reported defect is another one never enters the block.

FEAT feat-307-per-type-schema-version (PR #308, merged after this plan was first written) changed both recovery blocks: they are also entered on an error that names the field `version`, the one frontmatter line they may set or add, and the loop is told to fix the first reported error and call `validate` again. It also closed I3: after the recovery block, both prompts (like 12 sibling update prompts) say "If `get_<d>(id)` returns any other `ParseFailureResult` ... repair the document first with the `repair` prompt (`type=...`, `id=$id`), then start again with step 1.", pinned by `test_any_other_parse_failure_goes_to_the_repair_prompt` in both prompt tests. G1 stays open: the loop still has no limit, and a frontmatter defect other than `version` still has no exit.

Nothing is written until `validate` passes, so the unbounded loop by itself cannot corrupt a document; the risk is wasted effort or an unguided report. One path could corrupt a document while `validate` passes: a frontmatter block without its closing `---` gives the "missing or empty" `version` error, a new block added on top leaves the old one in the body, and deleting the lines above the H1 to clear the body error that follows yields a valid document without its `id`, `created`, `status` and `updated`. Phase 130 guards that path (REQ-001).

### Requirements

- REQ-001: In both recovery blocks, the agent stops, writes nothing, reports the last error and its proposed fix to the user, and hands the document to the `repair` prompt (`type="req"`/`"prb"`, `id=$id`) with the same "repair the document first ..., then start again with step 1" wording as the existing route for other parse failures, in these cases: (a) before any edit, when the `get_<d>(id)` error that enters the block also names a frontmatter field other than `version`; (b) before any edit, when the error says the frontmatter is missing or empty and the raw text already starts with a `---` line or holds frontmatter keys (`id:`, `created:`, `status:`) above the H1, since the block is then damaged, not missing (the guard begins with this condition, so it never applies to a healthy frontmatter with a wrong `version` value, and the proposed fix names the most likely defect, a missing closing `---` line); (c) in the `validate` dry-run loop, when `validate` reports an error that names a frontmatter field other than `version` (with or without `version`), a YAML error (one the agent's own edit of the `version:` line can cause), or a body error whose fix would delete or move lines above the H1, which the agent never does, or when the `validate` call fails with "no frontmatter block was found" (it raises, a tool error, and returns no `valid: false` result; the agent's own edit removed or broke a `---` line); (d) when three `validate` calls in total, those spent on a `version` error included, have returned `valid: false` in one pass, where a pass is one entry into the block from step 1 and going back to an earlier sub-step does not start a new one. A `version` error alone continues the loop. The "missing or empty" error is handled only at entry: `validate(full=True)` raises for a text without a usable frontmatter block, so the agent adds a block that holds `version` in sub-step 3 (subject to case (b)) before the first `validate` call. The stop in case (a) comes before the sub-steps, so the agent meets it before it edits anything; the stops of cases (a) and (b) summarize the hand-off in a short parenthetical, and the full hand-off sentence stays at the end of sub-step 4.
- REQ-002: The route for other parse failures stays as FEAT feat-307-per-type-schema-version wrote it (after the recovery block, the wording shared with the sibling update prompts); this feature does not change it. The REQ-001 stop rule refers to it rather than repeating it.
- REQ-003: The two prompts keep reading the same: the added sentences use the same wording in both, adapted only for the domain name (`req`/`prb`, `get_req`/`get_prb`) and the recovered field (`## Level` / `problem_statement`).
- REQ-004: `tests/req/prompts/test_update_req.py` and `tests/prb/prompts/test_update_prb.py` pin the stop rule inside the recovery-block slice (the bold lead-in to the "returns any other `ParseFailureResult`" paragraph).
- REQ-005: `CHANGELOG.md` `[Unreleased]` has a `Fixed` entry naming issue #306.

### Acceptance Criteria

- [x] ACC-001: Both rendered recovery blocks state the four stop cases of REQ-001 and the continue case: the entry-time stop before sub-step 1, the damaged-block guard right after the sentence that adds a missing block, the rule never to delete or move lines above the H1 right after the first loop sentence, and the stop rule at the end of sub-step 4 with its categories (a frontmatter field other than `version`, named by its real signature `frontmatter block, field '<name>'`; a YAML error, named by `in "the frontmatter block"`; a body error that would need lines above the H1 deleted or moved; a `validate` call that fails with "no frontmatter block was found"), the limit of three `validate` calls in total per pass with the pass defined, "write nothing", and the hand-off to the `repair` prompt followed by "then start again with step 1". A test per prompt asserts this inside the recovery-block slice and its order; `tests/general/test_update_recovery_stop_rule.py` checks on real `get_<d>(id)` and `validate(full=True)` errors of broken copies of the packaged examples that a `version`-only error matches no stop category, a `version`-plus-`status` error matches the entry-time stop and the loop category, a frontmatter without its closing `---` meets the damaged-block guard through its `---` first line and `id:`, one without its opening `---` through `id:`, an empty `---`/`---` block through its `---` first line, a text without frontmatter does not meet it, `validate(full=True)` raises "no frontmatter block was found" for every text without a usable frontmatter block (an edit that drops the closing `---` included), and a YAML error names no field.
- [x] ACC-002: The existing `test_any_other_parse_failure_goes_to_the_repair_prompt` of both prompt tests passes unchanged (REQ-002).
- [x] ACC-003: From the start of the prompt to `\n## 2.`, neither prompt contains `previously`, `now`, `instead of`, `formerly` or `used to be`: the req test's existing `test_no_change_history_wording_in_recovery_and_preamble` passes, and the prb test gains the same test. Every line this feature adds to both instruction files wraps at 78 columns (the lines that were already longer than 78 columns and the headings are out of scope); a test per prompt checks that every line of sub-step 4 of the recovery block, the stop rule included, is at most 78 columns wide.
- [x] ACC-004: Every existing test of both prompts still passes, updated only where an asserted phrase is intentionally reworded; the preamble test `test_preamble_names_legacy_level_recovery_as_the_one_exception` and both `version`-error tests (`test_legacy_level_recovery_is_entered_on_a_version_error`, `test_old_shape_recovery_is_entered_on_a_version_error`) pass unchanged.
- [x] ACC-005: `CHANGELOG.md` `[Unreleased]` `Fixed` names issue #306 (REQ-005).
- [x] ACC-006: The phase-end gate is green: `ruff format --check`, `ruff check`, `vulture`, the full `pytest -n auto` suite, and the `specmgr docs`/`specmgr mcp-docs`/`specmgr harness-bundle` drift checks.
- [x] ACC-007: The stop-rule sentences added under REQ-001 read the same in both prompts (REQ-003): a test extracts them from both rendered prompts, replaces the domain name and the recovered field with placeholders, normalizes whitespace, and asserts the results are equal.
- [x] ACC-008: The module docstrings of `update_req.py`/`update_prb.py`, and their `@mcp.prompt` descriptions where they describe the recovery loop, name the stop rule instead of "until it is valid", and `docs/api/` is regenerated with `specmgr docs`.

### Scope

#### Included

- The step 1 recovery blocks of `src/biz/dfch/specmgr/req/data/req_update_instructions.md` and `src/biz/dfch/specmgr/prb/data/prb_update_instructions.md` (sub-step 4, the dry-run loop).
- The tests of both prompts.
- The module docstrings of `update_req.py`/`update_prb.py` (both say the loop runs "until it is valid"), their `@mcp.prompt` descriptions where they describe the loop, and the regenerated `docs/api/`.
- A `CHANGELOG.md` `[Unreleased]` entry.

#### Explicitly Out Of Scope

- The generic `repair` prompt and the `doc-repairer` agent (used as they are; the unbounded loop in `repair` is a known limitation, see Decisions Made).
- The `prb/` bullet of `AGENTS.md`, which describes the recovery flow ("until valid") in one clause (see Decisions Made).
- The route for other parse failures after the recovery block and its wording, which FEAT feat-307-per-type-schema-version shares with the sibling update prompts.
- The preamble of both prompts (its "with one exception ... except its `version:` line" statement stays true).
- Every other domain's update prompt (none has a recovery block).
- Any change to tools or models.

### Dependencies

#### Depends On

- FEAT feat-273-req-update-prompt-preamble (PR #300): the `update_req` recovery block this feature extends.
- FEAT feat-248-249-stale-docs: last reworked the `update_prb` "Old-shape recovery." block (introduced by FEAT feat-132-prb-update, REQ-008) this feature extends.
- FEAT feat-307-per-type-schema-version (PR #308): the `version` exception in both recovery blocks and the route for other parse failures that this feature builds on.

### Design Notes

The attempt limit is three `validate` calls that return `valid: false`, the same in both prompts; a plain count, so a test can pin it. The count includes the calls spent on a `version` error; three calls cover the case feat-307 describes (a `version` fix revealing the hidden body defect, then the body fix). Add the stop rule as the last sentence of sub-step 4, after feat-307's "If `validate` then names ..." sentence, so the `version` handling reads first. Keep it to about two sentences. The hand-off reuses the existing route's wording ("repair the document first with the `repair` prompt (...), then start again with step 1"), so the prompts name one repair route, not two (see Decisions Made). The budget of three calls is tight for prb: when a `version` fix reveals the `problem_statement` defect, one retry remains after the question-tool work of sub-steps 2 and 3, so a sentence that misses the template once ends the update. That is safe, since nothing is written, and the restart at step 1 after the `repair` prompt gives a fresh count, since the count starts again with each pass through the recovery block.

### Related Decisions

- DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c -- `get_<d>` non-raising `ParseFailureResult` channel.
- DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- why `update`/`edit` cannot repair a document that fails to parse.

### Task List

#### Phase 100: Recovery exit, parse-failure route, and tests

- [x] Task 100.100: Add the stop rule (REQ-001) to both recovery blocks.
- [x] Task 100.110: Add the parse-failure route (REQ-002) to step 1 of both prompts. Done by FEAT feat-307-per-type-schema-version (PR #308); no change here.
- [x] Task 100.115: Update the module docstrings and, where they describe the loop, the `@mcp.prompt` descriptions of `update_req.py`/`update_prb.py`; regenerate `docs/api/` with `specmgr docs` (ACC-008).
- [x] Task 100.120: Extend both prompt tests (REQ-004, ACC-001..ACC-004, ACC-007): the stop rule in the recovery-block slice, a new change-history-word test in `tests/prb/prompts/test_update_prb.py`, and the same-wording test.
- [x] Task 100.130: Add the `CHANGELOG.md` entry (REQ-005, ACC-005).
- [x] Task 100.140: Run the phase-end gate and record the results in `### Updates` (ACC-006).

#### Phase 110: Review fixes

- [x] Task 110.100: In sub-step 4 of both recovery blocks, qualify the loop sentences by the stop rule: "until it returns `valid: true` or the stop rule below applies", and "for a `version` error or a body error, fix the first reported error, call `validate` again, and repeat until it passes or the stop rule below applies" (D3, REQ-003).
- [x] Task 110.110: In the stop rule of both blocks, make the count unambiguous: "three `validate` calls in total" (I3).
- [x] Task 110.120: In the module docstrings of `update_req.py`/`update_prb.py`, name the feat-307 `version:` line exception and "then starts again with step 1", reflow the recovery paragraphs at about 78 columns, and regenerate `docs/api/` with `specmgr docs` (I1, S1).
- [x] Task 110.130: Reword the 78-column sentence of ACC-003 to the lines this feature adds, and add a sub-step 4 line-width test to both prompt tests (D1, G1).
- [x] Task 110.140: State in the docstring of the same-wording test that the field and `get_<domain>` substitutions only guard against future drift, and move the test to the shared module `tests/general/test_update_recovery_stop_rule.py` (I2, S2).
- [x] Task 110.150: Correct the Decisions Made entry on the long lines (step 4 of `update_req`, step 9 of `update_prb`) (D2).
- [x] Task 110.160: Update Current Status, add commit 8a2b91da and PR #317 to Related PRs / Commits (D4).
- [x] Task 110.170: Run the phase-end gate and record the results in `### Updates`.

#### Phase 120: Second review fixes

- [x] Task 120.100: In sub-step 4 of both recovery blocks, limit the first loop sentence ("apply the smallest fix") to a `version` error or a body error, as the second one is, so an agent reading in order edits no other frontmatter line before it reaches the stop rule (I1, REQ-003).
- [x] Task 120.110: In the stop rule of both blocks, state that the three-call count starts again with each pass through the recovery block, for example after the restart at step 1 (I2).
- [x] Task 120.120: In the stop rule of both blocks, stop on a message that names another frontmatter field also when it names `version` too, and stop at once, without a `validate` call, when the `get_<d>(id)` error that enters the block already names another frontmatter field or is a YAML or frontmatter-delimiter error (I3, REQ-003, at most 78 columns per line).
- [x] Task 120.130: Pin both Phase 110 loop qualifiers and the I1/I2/I3 wording in `test_recovery_block_stop_rule` of both prompt tests, update the exact stop-rule strings, and add a whole-sub-step-4 same-wording test to `tests/general/test_update_recovery_stop_rule.py` (G1).
- [x] Task 120.140: Add a sentence on the three-call budget to the Design Notes (I4).
- [x] Task 120.150: Correct Current Status and Related PRs / Commits, and record the issue #316 follow-up under the known-limitations decision (D1, D2); reword REQ-001 and ACC-001 to the stop rule as implemented in Phase 120.
- [x] Task 120.160: Update the module docstrings of `update_req.py`/`update_prb.py` and the `CHANGELOG.md` #306 entry where the stop-rule summary became inaccurate; regenerate `docs/api/` with `specmgr docs`.
- [x] Task 120.170: Run the phase-end gate and record the results in `### Updates`.

#### Phase 130: Third review fixes

- [x] Task 130.100: Narrow the stop categories of sub-step 4 in both blocks to the real error shapes: an error that names a frontmatter field other than `version` (`frontmatter block, field '<name>'`), with or without `version`, and a YAML error (`in "the frontmatter block"`), which the agent's own edit can cause; a `version` error alone, the "missing or empty" one included, continues; the unreachable delimiter category and "a line inside the frontmatter block" removed (E1, D1).
- [x] Task 130.110: Guard the data-loss path of a frontmatter without its closing `---`: (a) in the sub-step 3 frontmatter rule, add a block only to a text without one, and stop at once when the raw text starts with a `---` line or holds `id:`/`created:`/`status:` above the H1; (b) never fix a body error by deleting or moving lines above the H1, and stop on such an error (G1).
- [x] Task 130.120: Move the entry-time stop out of sub-step 4 to the end of the entry paragraph, before sub-step 1, the same sentence in both files (I1).
- [x] Task 130.130: Define a pass: one entry into the block from step 1; going back to an earlier sub-step does not start a new one (I2).
- [x] Task 130.140: Add tests on real error texts to `tests/general/test_update_recovery_stop_rule.py` and pin the new wording, both guards, the pass definition and the moved entry-time stop in both prompt tests; extend the same-wording and the 78-column checks to the moved text (G2).
- [x] Task 130.150: Correct the `CHANGELOG.md` #306 entry to the final rule (D2).
- [x] Task 130.160: Update the first sentence of the `test_recovery_block_stop_rule` docstrings in both prompt tests (D3).
- [x] Task 130.170: Reflow the 119-column docstring lines of `update_req.py`/`update_prb.py`, update both module docstrings to the final rule, and regenerate `docs/api/` with `specmgr docs` (S1).
- [x] Task 130.180: Reword REQ-001 and ACC-001 to the intended behaviour, qualify the Overview's no-corruption claim, update Current Status, Related PRs / Commits and Decisions Made (I3, D4).
- [x] Task 130.190: Run the phase-end gate and record the results in `### Updates`.

#### Phase 140: Fourth review fixes

- [x] Task 140.100: In sub-step 4 of both blocks, state that a `version` error alone continues and that the "missing or empty" error is handled at entry only, by the sub-step 3 rule; add the stop category for a `validate` call that fails with "no frontmatter block was found" (a raised tool error, not `valid: false`); let the `validate` helper of `tests/general/test_update_recovery_stop_rule.py` observe the raised `ValueError`, add real-error tests for it, and update `test_prompts_name_the_real_signatures` (E1, S2).
- [x] Task 140.110: Begin the damaged-block guard of sub-step 3 with its condition (the "missing or empty" error and a `---` first line or frontmatter keys above the H1), and name the likely missing closing `---` line as the proposed fix; same text in both files (D1, part of G1).
- [x] Task 140.120: Add real-error tests for a frontmatter without its opening `---` (the guard fires through `id:`) and an empty `---`/`---` block (it fires through the `---` first line) (G2).
- [x] Task 140.130: Anchor the sub-step 1 position check of both `test_recovery_block_stop_rule` tests to the sub-step's own text (S1).
- [x] Task 140.140: Summarize the hand-off in a parenthetical where the entry-time stop and the damaged-block guard refer to the end of sub-step 4 (I1).
- [x] Task 140.150: Reword the opening of the prb sub-step 3 frontmatter rule so it reads correctly for both lead-paragraph cases and for the `version` path; update the feat-248-249 pins of "In both cases" in `test_mentions_old_shape_recovery_via_host_file_repair` and the width-test slice (I2).
- [x] Task 140.160: Update Current Status, Related PRs / Commits (8c4054be, #321), Decisions Made, REQ-001 and ACC-001 (D2, D3, G3).
- [x] Task 140.170: Update the module docstrings of `update_req.py`/`update_prb.py` and the `CHANGELOG.md` #306 entry to the new stop category; regenerate `docs/api/` with `specmgr docs`.
- [x] Task 140.180: Run the phase-end gate and record the results in `### Updates`.

## Progress

### Current Status

**As of 2026-12-22**: Phase 100 (8a2b91da), the status change to `review` (8ecb1402), Phase 110 (37fc9239), Phase 120 (228c222d) and Phase 130 (8c4054be) are committed on PR #317. Phase 140 (fourth review fixes) is implemented and not yet committed: the loop has a stop category for a `validate` call that fails with "no frontmatter block was found", the "missing or empty" error is handled at entry only, the damaged-block guard begins with its condition and names the likely missing closing `---` line, both earlier stops summarize the hand-off, and the prb frontmatter rule reads correctly for the `version` path. The phase-end gate is green. Every Task and ACC is checked; the feature awaits review.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-22T21:23:42.873Z - Phase 140 implemented

Tasks 140.100 to 140.180 done. Read-only probes (`validate(full=True)` and `get_<d>(id)` over broken copies of the packaged req/prb examples) confirmed E1: for no block, an empty `---`/`---` block, no closing `---`, no opening `---`, and a block holding only a comment, `null`, `~` or `{}`, `get_<d>(id)` returns the "missing or empty" `version` error and `validate(full=True)` raises `ValueError: full=True requires 'content' to be a complete document ... -- no frontmatter block was found`. In `req_update_instructions.md` and `prb_update_instructions.md` (same wording except `type="req"`/`type="prb"`, `get_req`/`get_prb` and the existing domain-specific sentences): the entry-time stop and the damaged-block guard end with "hand off as the end of sub-step 4 says (write nothing, report the error and the proposed fix, then the `repair` prompt and step 1)"; the guard begins "When the error says the frontmatter is missing or empty and the raw text already starts with a `---` line or holds frontmatter keys ..." and ends "The proposed fix names the most likely defect, a missing closing `---` line."; the stop rule adds "Stop it as well when the `validate` call fails with "no frontmatter block was found" -- the call raises or returns a tool error, not `valid: false`, since your edit removed or broke a `---` line." and says "A `version` error alone does not stop the loop; the "missing or empty" one is handled at entry only, by the sub-step 3 rule that adds a block or stops for a damaged one."; the prb frontmatter rule opens "For either case above and for a `version` error, leave the frontmatter block ...". Module docstrings of `update_req.py`/`update_prb.py` and the `CHANGELOG.md` #306 entry name the new category; `docs/api/` regenerated. Tests: `test_recovery_block_stop_rule` (both) pins the new wording and anchors the sub-step 1 position to `1. If the error names` (req) / `1. No specmgr read returns` (prb); `test_mentions_old_shape_recovery_via_host_file_repair` (prb, feat-248-249) and the prb width-test slice follow the reworded opening; `tests/general/test_update_recovery_stop_rule.py`: `_validate_message` returns a raised `ValueError` after a `ValueError: ` prefix, `test_prompts_name_the_real_signatures` pins the new category, the continue sentence and the guard conditions, and `test_no_usable_block_raises_in_validate`, `test_delimiter_breaking_edit_raises_and_the_prompts_name_it`, `test_missing_opening_delimiter_meets_the_guard_through_id` and `test_empty_block_meets_the_guard_through_the_first_line` are added. Every feat-307 test, `TestCappedValidateLoop`, `TestReqPrbRecoveryOnRealErrors`, `test_any_other_parse_failure_goes_to_the_repair_prompt` (both), the preamble test and both `version`-error tests pass unchanged. Gate: `ruff format --check` (2689 files already formatted), `ruff check` (All checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0), `pytest -n auto --cov=src --cov-report=` (8135 passed, 18 skipped), `specmgr docs` (only the two `update_req`/`update_prb` API pages changed), `specmgr mcp-docs` and `specmgr harness-bundle` (no diff), `specmgr lint` on this README (linted=1 failed=0).

#### 2026-12-22T19:55:27.500Z - Phase 130 implemented

Tasks 130.100 to 130.190 done. In `req_update_instructions.md` and `prb_update_instructions.md` (same wording except `type="req"`/`type="prb"`, `get_req`/`get_prb` and the body-defect sentence): the entry paragraph ends with the entry-time stop ("If the `get_<d>(id)` error that enters this block also names a frontmatter field other than `version` (`frontmatter block, field '<name>'`), stop at once, without editing or calling `validate`, and hand off as the end of sub-step 4 says."); the sub-step 3 frontmatter rule adds the damaged-block guard after the sentence that adds a missing block; sub-step 4 adds "Never fix a body error by deleting or moving lines above the H1." after the first loop sentence, and its stop rule names the real categories (another frontmatter field, a YAML error, a body error whose fix would delete or move lines above the H1), says a `version` error alone continues, and defines a pass; the hand-off sentence is unchanged. Module docstrings of `update_req.py`/`update_prb.py` reflowed and reworded, `CHANGELOG.md` #306 entry rewritten, `docs/api/` regenerated. Tests: `test_recovery_block_stop_rule` (both) pins the new wording, both guards, the pass and the order; `test_recovery_sub_step_4_wraps_at_78_columns` (both) is replaced by `test_recovery_stop_rule_lines_wrap_at_78_columns`, which also covers the entry-time stop and the sub-step 3 frontmatter rule; `tests/general/test_update_recovery_stop_rule.py` gains `test_entry_stop_and_damaged_block_guard_read_the_same` and `TestStopCategoriesOnRealErrors` (six tests on real errors). Every feat-307 test, `test_any_other_parse_failure_goes_to_the_repair_prompt` (both), the preamble test and both `version`-error tests pass unchanged. Gate: `ruff format --check` (2689 files already formatted), `ruff check` (All checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0), `pytest -n auto --cov=src --cov-report=` (8131 passed, 18 skipped), `specmgr docs` (only the two `update_req`/`update_prb` API pages changed), `specmgr mcp-docs` and `specmgr harness-bundle` (no diff), `specmgr lint` on this README (linted=1 failed=0).

#### 2026-12-22T17:30:20.332Z - Phase 120 implemented

Tasks 120.100 to 120.170 done. Sub-step 4 of `req_update_instructions.md` and `prb_update_instructions.md` reads the same in both files (except `type="req"`/`type="prb"`, `get_req`/`get_prb` and the body-defect sentence): "read the `errors[].message`; for a `version` error or a body error, apply the smallest fix and call `validate` again, until it returns `valid: true` or the stop rule below applies"; the stop rule stops on "a frontmatter defect that is not a `version` error alone -- an `errors[].message` that names another frontmatter field (with or without `version`) ...", says "The count starts again with each pass through this block, for example after the restart at step 1.", and "If the `get_<d>(id)` error that enters this block already names another frontmatter field, or is a YAML or frontmatter-delimiter error, stop at once, without a `validate` call. In each case, write nothing, ...". The entry condition is unchanged. REQ-001 and ACC-001 are reworded to this stop rule. The module docstrings of `update_req.py`/`update_prb.py` and the `CHANGELOG.md` #306 entry are reworded; `docs/api/` regenerated. Tests: `test_recovery_block_stop_rule` (both) pins the new stop rule, both loop qualifiers and the absence of the unqualified "apply the smallest fix"; `test_recovery_sub_step_4_wraps_at_78_columns` (both) and `test_legacy_level_recovery_block_rules_order_and_absences` (req) updated to the reworded text; `test_sub_step_4_reads_the_same_in_update_req_and_update_prb` added to `tests/general/test_update_recovery_stop_rule.py`. `test_any_other_parse_failure_goes_to_the_repair_prompt` (both), `test_preamble_names_legacy_level_recovery_as_the_one_exception`, both `version`-error tests and `TestCappedValidateLoop` pass unchanged. Gate: `ruff format --check` (2689 files already formatted), `ruff check` (All checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0), `pytest -n auto --cov=src --cov-report=` (8124 passed, 18 skipped), `specmgr docs` (only the two `update_req`/`update_prb` API pages changed), `specmgr mcp-docs` and `specmgr harness-bundle` (no diff), `specmgr lint` on this README (linted=1 failed=0).

#### 2026-12-22T14:59:35.680Z - Phase 110 implemented

Tasks 110.100 to 110.170 done. Sub-step 4 of `req_update_instructions.md` and `prb_update_instructions.md` reads the same in both files (except `type="req"`/`type="prb"` and the recovered field): "until it returns `valid: true` or the stop rule below applies", "for a `version` error or a body error, fix the first reported error, call `validate` again, and repeat until it passes or the stop rule below applies", and "three `validate` calls in total". The module docstrings of `update_req.py`/`update_prb.py` are reworded and reflowed; `docs/api/` regenerated. Tests: `test_recovery_sub_step_4_wraps_at_78_columns` added to both prompt tests; `test_recovery_block_stop_rule` (both) and `test_legacy_level_recovery_block_rules_order_and_absences` (req) updated to the reworded text; `test_stop_rule_reads_the_same_in_update_req_and_update_prb` moved to `tests/general/test_update_recovery_stop_rule.py`. `test_any_other_parse_failure_goes_to_the_repair_prompt`, `test_preamble_names_legacy_level_recovery_as_the_one_exception` and both `version`-error tests pass unchanged. Gate: `ruff format --check` (2689 files already formatted), `ruff check` (All checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0), `pytest -n auto --cov=src --cov-report=` (8123 passed, 18 skipped), `specmgr docs` (the two `update_req`/`update_prb` API pages and the test-file count in `docs/GENERATED.md`, 576 to 577, changed), `specmgr mcp-docs` and `specmgr harness-bundle` (no diff), `specmgr lint` on this README (linted=1 failed=0).

#### 2026-12-22T14:38:07.328Z - Phase 100 implemented

Tasks 100.100, 100.115, 100.120, 100.130 and 100.140 done (100.110 was done by feat-307). The stop rule is the last paragraph of sub-step 4 in `req_update_instructions.md` and `prb_update_instructions.md` (identical except `type="req"`/`type="prb"`, wrapped at 78 columns). The module docstrings of `update_req.py`/`update_prb.py` name the stop rule in place of "until it is valid"; `docs/api/` regenerated. New tests: `test_recovery_block_stop_rule` in both prompt tests (ACC-001), `test_no_change_history_wording_in_recovery_and_preamble` in the prb test (ACC-003), `test_stop_rule_reads_the_same_in_update_req_and_update_prb` in the req test (ACC-007); no existing test changed (ACC-002, ACC-004). Gate: `ruff format --check` (2688 files already formatted), `ruff check` (All checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0), `pytest -n auto --cov=src --cov-report=` (8121 passed, 18 skipped), `specmgr docs` (only the two `update_req`/`update_prb` API pages changed), `specmgr mcp-docs` and `specmgr harness-bundle` (no diff), `specmgr lint` on this README (linted=1 failed=0).

#### 2026-12-22T14:30:52.870Z - Plan revised after feat-307

Rebased onto `dev` after FEAT feat-307-per-type-schema-version (PR #308), which changed both recovery blocks: a `version` error enters the block and may set or add the `version:` line, and a route after the block sends any other parse failure to the `repair` prompt ("then start again with step 1"), the same wording as 12 sibling update prompts. REQ-001 now excludes `version` errors from the frontmatter stop rule and reuses that route's wording; REQ-002 is satisfied by feat-307 (Task 100.110 checked, no change); ACC-002 pins the existing route test; ACC-004 names the `version`-error tests; the Design Notes place the stop rule at the end of sub-step 4; feat-307 added to Depends On; the decision "The agent does not run the repair" is superseded.

#### 2026-12-16T10:27:44.583Z - Plan refined

Refinement review addressed: the Overview's reason for I3 corrected (the parse-failure `error` has no 300-character cap; the parser stops at the first defect); the hand-off to `repair` decided (the agent reports and ends the update, the user runs `repair`), so REQ-001 and REQ-002 agree; the attempt limit fixed at three `validate` calls; the frontmatter-defect test defined; the position of the REQ-002 route and the test slices stated; ACC-003 restated as a slice-scoped regex check; ACC-007 (same wording) and ACC-008 (docstrings, regenerated docs) added with Task 100.115; feat-248-249-stale-docs added to Depends On; two known limitations recorded.

#### 2026-12-13T14:32:16.744Z - Created

Feature plan created for GitHub issue #306 from findings G1 and I3 of the FEAT feat-273-req-update-prompt-preamble review.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-22T21:23:42.873Z - Phase 140: `validate(full=True)` raises for a text without a usable block

`validate(full=True)` never returns the "missing or empty" `version` error: for a text without a usable frontmatter block (no block, an empty `---`/`---` block, no closing or no opening `---`, a block holding only a comment, `null`, `~` or `{}`) it raises `ValueError: full=True requires 'content' to be a complete document ... -- no frontmatter block was found`, while `get_<d>(id)` reports the "missing or empty" error for the same texts (E1, probed). So that error is handled only at entry, in sub-step 3 (a block is added, or the damaged-block guard stops), and inside the loop a `version` error alone continues. An edit in the loop that removes or breaks a `---` line meets the raised error, which an MCP client sees as a tool error, not `valid: false`; it is a stop category of its own, named by its real wording "no frontmatter block was found", with the same hand-off. The damaged-block guard begins with its condition (the "missing or empty" error), so it never applies to a healthy frontmatter with a wrong `version` value (D1); the proposed fix names the most likely defect, a missing closing `---` line. The entry-time stop and the guard summarize the hand-off in a parenthetical, and the one full hand-off sentence stays at the end of sub-step 4 (I1). The prb frontmatter rule opens "For either case above and for a `version` error", since the `version` path jumps to it past the lead-paragraph cases (I2); the "In both cases" pins were in the feat-248-249 test `test_mentions_old_shape_recovery_via_host_file_repair` and this feature's width test, neither protected, so both are updated as an intentional rewording. Follow-ups: GitHub issue #316 also covers G1 (the `repair` flow has no damaged-block guard) and G3 (the cycle "stop, then `repair`, then restart" has no limit across passes); the new GitHub issue #321 covers the parser's missing "frontmatter block not closed" message (a block without its closing `---` reads as "missing or empty").

#### 2026-12-22T19:55:27.500Z - Phase 130: categories from probes, guards, placement

Read-only probes over broken copies of the packaged req/prb examples (`get_<d>(id)` and `validate(full=True)`) settled the stop categories. Every frontmatter field error reads `<d> frontmatter block, field '<f>' (document line N): ...`, the `version` error included, so "a line inside the frontmatter block" matched every `version` error and is removed; the other-field category names the real signature `frontmatter block, field '<name>'`. A YAML error reads `... in "the frontmatter block", line N` and names no field, so it never enters the block and takes the route for other parse failures; a missing frontmatter, an empty one and one without its closing `---` all give `field 'version'`: `version is mandatory and the frontmatter is missing or empty`, so no delimiter error exists and that category is removed. A YAML error can still reach `validate` in the loop when the agent's own edit of the `version:` line breaks the YAML (an unclosed quote or a wrong indent, probed), and the loop sentences allow fixes for a `version` error or a body error only, so the YAML category stays, named by `in "the frontmatter block"`. For `version` plus `status`, both `get_<d>(id)` and the capped `validate` message show `status` first. Guards: a frontmatter without its closing `---`, with a new block added on top, fails with a body error (`Token[0]: expected 'heading_open', got 'hr'`) whose only fix deletes the old block -- `id`, `created`, `status`, `updated` -- while the result validates; a text without frontmatter with a new block is valid. So the guard on a damaged block sits in the sub-step 3 frontmatter rule, right after the sentence that adds a missing block (prb reaches that rule directly for a `version` error), and the rule never to delete or move lines above the H1 follows the first loop sentence and is a stop category. The entry-time stop is the last sentence of the entry paragraph, before sub-step 1: req's sub-step 1 opening is pinned by `test_legacy_level_recovery_is_entered_on_a_version_error`, so it cannot be its first sentence; the entry condition and the route for other parse failures stay unchanged. Both earlier stops hand off "as the end of sub-step 4 says", so the hand-off wording stays in one place. A pass is one entry into the block from step 1, worded without a sub-step number so both files read the same.

#### 2026-12-22T17:30:20.332Z - Phase 120: the entry-time stop is in the stop rule

The stop for an entering `get_<d>(id)` error that already names another frontmatter field is a sentence of the stop rule in sub-step 4, not a change of the entry condition. The entry condition ("names the field `version`") and the route for other parse failures ("names neither ... nor the field `version`") split every parse failure in two and are pinned unchanged; narrowing the entry condition would leave an error that names `version` and another field in neither branch. In the stop rule, the entry-time stop shares the hand-off sentence ("In each case, write nothing, ...") and the same-wording test. An agent reading in order may read the raw file and fix the `version:` line in memory before it reaches the stop rule; nothing is written before sub-step 5, so this costs one file read. The "line inside the frontmatter block" case is read under "a frontmatter defect that is not a `version` error alone", so a `version` error that names its document line does not stop the loop. The whole-sub-step-4 same-wording test replaces the one sentence that differs by design (the body defect the `version` error hid) with a placeholder, so the two loop sentences are compared too.

#### 2026-12-22T14:59:35.680Z - Phase 110 review-fix details

The phrase "fix the first reported error, call `validate` again, and repeat until it passes" stays whole in sub-step 4: `TestCappedValidateLoop` in `tests/general/test_schema_version_workflow_texts.py` (feat-307) pins it in the req/prb prompts, the `repair` prompt and the svg texts. So the limit to a `version` error or a body error is a leading "for a `version` error or a body error," and the stop rule is added as "or the stop rule below applies" after the phrase. The same-wording test compares two domains' prompts, so it moved to the shared module `tests/general/test_update_recovery_stop_rule.py`, next to the other cross-domain workflow-text test; the line-width tests stay in each prompt test, since each checks one file.

#### 2026-12-22T14:38:07.328Z - Phase 100 implementation details

The `@mcp.prompt` descriptions of `update_req`/`update_prb` stay unchanged: they say "validating" but do not describe the recovery loop, so ACC-008 asks for no change there. The stop rule names no recovered field (it applies to any frontmatter defect and to any three failed calls), so the two prompts differ only in `type="req"`/`type="prb"`; the same-wording test still substitutes the recovered field for robustness. The 78-column rule of ACC-003 is applied to the added lines; lines that were longer before this feature (the `update_prb` derive-mapping and template lines in sub-step 2, and two lines of each file's "Check the schema only for structural changes" step -- its heading and its `validate(..., full=False)` line: step 4 of `update_req`, lines 130 and 138, and step 9 of `update_prb`, lines 197 and 206, as of Phase 110) are left as they are. Corrected in Phase 110: this entry first named step 3.

#### 2026-12-22T14:30:52.870Z - One repair route, the feat-307 wording

Supersedes "The agent does not run the repair" (2026-12-16). FEAT feat-307-per-type-schema-version gave 14 of the 15 update prompts the same route for a document that fails to parse: "repair the document first with the `repair` prompt (...), then start again with step 1". A different "report and end the update" wording in two prompts would give the agent two repair routes and break that shared wording. So the REQ-001 stop hands off with the same wording. How a host carries out that sentence (the user runs `repair`, or a `doc-repairer` subagent does) is a property of the shared wording across all update prompts, not of this feature. The preamble stays true: the recovery block remains the only host-file-tool path in these prompts, since the `repair` prompt is a separate flow.

#### 2026-12-16T10:27:44.583Z - Known limitations: repair loop and AGENTS.md

The generic `repair` prompt has the same unbounded dry-run loop ("Repeat until it returns `valid: true`", `general_repair_instructions.md` section 4). It stays out of scope here, since it is a different prompt with its own tests and agent; it is to be filed as a follow-up GitHub issue. The `prb/` bullet of `AGENTS.md` describes the recovery flow in one summary clause ("until valid"); it stays unchanged, since it summarizes the happy path and the prompt text is the authority for the stop rule. Follow-up (2026-12-22): the `repair`-loop limitation is filed as GitHub issue #316, and the `AGENTS.md` `prb/` "until valid" clause was added to #316 by a comment.

#### 2026-12-16T10:27:44.583Z - The agent does not run the repair

Superseded on 2026-12-22 by "One repair route, the feat-307 wording". An agent cannot invoke an MCP prompt (OpenCode exposes no prompt surface to the agent), and delegating to a subagent or following the repair procedure inline would add a second host-file-tool path, which makes the preamble's "with one exception" statement false. So every hand-off to `repair` -- the REQ-001 stop and the REQ-002 route -- ends the update: the agent reports the error, the `path` and the proposed fix, writes nothing, and points the user to the `repair` prompt and to re-running the update. The preamble and its test stay unchanged.

#### 2026-12-13T14:32:16.744Z - Fix both prompts together

Both gaps exist in `update_req` and `update_prb`; fixing them in one feature keeps the two recovery blocks reading the same, which feat-273 established.

### Related PRs / Commits

- PR #300 -- FEAT feat-273-req-update-prompt-preamble, whose review found G1 and I3.
- PR #308 -- FEAT feat-307-per-type-schema-version, which closed I3 and added the `version` exception to both recovery blocks.
- Commit 8a2b91da -- Phase 100: the stop rule in both recovery blocks.
- Commit 8ecb1402 -- status change to `review`.
- Commit 37fc9239 -- Phase 110: review fixes for the stop rule.
- Commit 228c222d -- Phase 120: second review fixes for the stop rule.
- Commit 8c4054be -- Phase 130: third review fixes, the stop rule grounded in real error texts.
- PR #317 -- this feature.
- GitHub issue #316 -- follow-up: the unbounded loop of the `repair` prompt, the `AGENTS.md` `prb/` "until valid" clause, the missing damaged-block guard of the `repair` flow (G1) and the unlimited "stop, then `repair`, then restart" cycle across passes (G3).
- GitHub issue #321 -- follow-up: the parser reports a frontmatter block without its closing `---` as "missing or empty" and has no "frontmatter block not closed" message.

### More Information

GitHub issue #306: "update_req/update_prb recovery: exit for frontmatter or non-converging defects; route other parse failures to repair".
