---
classification: null
created: '2026-12-13T15:32:16.744+01:00'
id: feat-306-update-recovery-exit
status: review
type: feat
updated: '2026-12-22T18:30:20.332+01:00'
version: 1.0.0
---

# Feature: Update-Prompt Recovery Blocks Get an Exit and a Route for Other Parse Failures

## Plan

### Overview

The `update_req` and `update_prb` MCP prompts each carry a recovery block in step 1 that repairs one known legacy defect with the host's own file-read/file-write tools: `update_req`'s "Legacy `## Level` value recovery." and `update_prb`'s "Old-shape recovery." (the `problem_statement` lead sentence). The review of FEAT feat-273-req-update-prompt-preamble (GitHub issue #273, PR #300) found two gaps that both blocks share, deferred here as GitHub issue #306:

- G1 -- no exit from the dry-run loop. The block tells the agent to call `validate(type=..., content=<the full raw file text>, full=True)` and, while it returns `valid: false`, "apply the smallest fix" until it returns `valid: true`. The same block and the preamble forbid any change to the frontmatter block except its `version:` line. When `validate` reports any other frontmatter defect, the two instructions conflict; when the fixes do not converge, nothing tells the agent to stop.
- I3 -- no route for other parse failures. Step 1 enters the block only when the `get_<d>(id)` parse failure names the recovered field (`## Level` / `problem_statement`). The parser stops at the first defect, so the parse-failure `error` names only that one, and a document whose first reported defect is another one never enters the block.

FEAT feat-307-per-type-schema-version (PR #308, merged after this plan was first written) changed both recovery blocks: they are also entered on an error that names the field `version`, the one frontmatter line they may set or add, and the loop is told to fix the first reported error and call `validate` again. It also closed I3: after the recovery block, both prompts (like 12 sibling update prompts) say "If `get_<d>(id)` returns any other `ParseFailureResult` ... repair the document first with the `repair` prompt (`type=...`, `id=$id`), then start again with step 1.", pinned by `test_any_other_parse_failure_goes_to_the_repair_prompt` in both prompt tests. G1 stays open: the loop still has no limit, and a frontmatter defect other than `version` still has no exit.

Nothing is written until `validate` passes, so neither gap can corrupt a document; the risk is wasted effort or an unguided report.

### Requirements

- REQ-001: In both recovery blocks, the agent stops the dry-run loop when `validate` reports a frontmatter defect that is not a `version` error alone -- an `errors[].message` that names another frontmatter field (with or without `version`), a YAML or frontmatter-delimiter error, or a line inside the frontmatter block -- or when three `validate` calls in total have returned `valid: false`; the count starts again with each pass through the recovery block. When the `get_<d>(id)` error that enters the block already names another frontmatter field, or is a YAML or frontmatter-delimiter error, the agent stops at once, without a `validate` call. In each case it writes nothing, reports the last error and its proposed fix to the user, and hands the document to the `repair` prompt (`type="req"`/`"prb"`, `id=$id`) with the same "repair the document first ..., then start again with step 1" wording as the existing route for other parse failures.
- REQ-002: The route for other parse failures stays as FEAT feat-307-per-type-schema-version wrote it (after the recovery block, the wording shared with the sibling update prompts); this feature does not change it. The REQ-001 stop rule refers to it rather than repeating it.
- REQ-003: The two prompts keep reading the same: the added sentences use the same wording in both, adapted only for the domain name (`req`/`prb`, `get_req`/`get_prb`) and the recovered field (`## Level` / `problem_statement`).
- REQ-004: `tests/req/prompts/test_update_req.py` and `tests/prb/prompts/test_update_prb.py` pin the stop rule inside the recovery-block slice (the bold lead-in to the "returns any other `ParseFailureResult`" paragraph).
- REQ-005: `CHANGELOG.md` `[Unreleased]` has a `Fixed` entry naming issue #306.

### Acceptance Criteria

- [x] ACC-001: Both rendered recovery blocks contain the stop rule of REQ-001: the frontmatter-defect test ("not a `version` error alone", another frontmatter field with or without `version`), the limit of three `validate` calls in total returning `valid: false` with the count starting again with each pass through the block, the stop at once without a `validate` call on an entering `get_<d>(id)` error that already names another frontmatter field or is a YAML or frontmatter-delimiter error, "write nothing", and the hand-off to the `repair` prompt followed by "then start again with step 1". A test per prompt asserts it inside the recovery-block slice, and asserts that the stop rule comes after the sentence that sets or adds the `version:` line.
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

## Progress

### Current Status

**As of 2026-12-22**: Phase 100 (8a2b91da), the status change to `review` (8ecb1402) and Phase 110 (37fc9239) are committed on PR #317. Phase 120 (second review fixes) is implemented and not yet committed: the first loop sentence of sub-step 4 applies to a `version` error or a body error only, the stop rule restarts its count with each pass through the recovery block, stops on a message that names another frontmatter field next to `version`, and stops at once on an entering `get_<d>(id)` error that already names another frontmatter field; both prompt tests pin the loop qualifiers and the new wording, and a shared test compares the whole of sub-step 4. The phase-end gate is green. Every Task and ACC is checked; the feature awaits review.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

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
- PR #317 -- this feature.
- GitHub issue #316 -- follow-up: the unbounded loop of the `repair` prompt and the `AGENTS.md` `prb/` "until valid" clause.

### More Information

GitHub issue #306: "update_req/update_prb recovery: exit for frontmatter or non-converging defects; route other parse failures to repair".
