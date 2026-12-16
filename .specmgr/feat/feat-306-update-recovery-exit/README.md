---
classification: null
created: '2026-12-13T15:32:16.744+01:00'
id: feat-306-update-recovery-exit
status: planning
type: feat
updated: '2026-12-16T11:27:44.580+01:00'
version: 1.0.0
---

# Feature: Update-Prompt Recovery Blocks Get an Exit and a Route for Other Parse Failures

## Plan

### Overview

The `update_req` and `update_prb` MCP prompts each carry a recovery block in step 1 that repairs one known legacy defect with the host's own file-read/file-write tools: `update_req`'s "Legacy `## Level` value recovery." and `update_prb`'s "Old-shape recovery." (the `problem_statement` lead sentence). The review of FEAT feat-273-req-update-prompt-preamble (GitHub issue #273, PR #300) found two gaps that both blocks share, deferred here as GitHub issue #306:

- G1 -- no exit from the dry-run loop. The block tells the agent to call `validate(type=..., content=<the full raw file text>, full=True)` and, while it returns `valid: false`, "apply the smallest fix" until it returns `valid: true`. The same block and the preamble forbid any change to the frontmatter block. When `validate` reports a frontmatter defect, the two instructions conflict; when the fixes do not converge, nothing tells the agent to stop.
- I3 -- no route for other parse failures. Step 1 enters the block only when the `get_<d>(id)` parse failure names the recovered field (`## Level` / `problem_statement`). The parser stops at the first defect, so the parse-failure `error` names only that one, and a document whose first reported defect is another one never enters the block, and step 1 gives no instruction for that case.

Nothing is written until `validate` passes, so neither gap can corrupt a document; the risk is wasted effort or an unguided report.

### Requirements

- REQ-001: In both recovery blocks, the agent stops when `validate` reports a frontmatter defect -- an `errors[].message` that names a frontmatter field or a YAML/frontmatter-delimiter error, or that cites a line inside the frontmatter block -- or when three `validate` calls have returned `valid: false`. It then reports the last error and its proposed fix to the user, writes nothing, and ends the update. It points the user to the generic `repair` MCP prompt with `type="req"`/`"prb"` and the `id` (on OpenCode, for example, `/repair req <id>`), and to re-running the update once `get_<d>(id)` parses.
- REQ-002: In both prompts, step 1 tells the agent that a `get_<d>(id)` parse failure that does not name the recovered field (`## Level` / `problem_statement`) is not handled by the recovery block: the agent reports the `error` and `path` to the user, writes nothing, ends the update, and points to the generic `repair` MCP prompt and to re-running the update afterwards, in the same terms as REQ-001. The agent does not run the repair itself (an agent cannot invoke an MCP prompt; the user runs it), so the preamble's "with one exception" statement stays true unchanged.
- REQ-003: The two prompts keep reading the same: the added sentences use the same wording in both, adapted only for the domain name (`req`/`prb`, `get_req`/`get_prb`) and the recovered field (`## Level` / `problem_statement`).
- REQ-004: `tests/req/prompts/test_update_req.py` and `tests/prb/prompts/test_update_prb.py` pin the new sentences: the stop rule inside the existing recovery-block slice (bold lead-in to `\n## 2. If no change was specified`), and the parse-failure route inside a new step-1 slice that ends at the recovery block's bold lead-in.
- REQ-005: `CHANGELOG.md` `[Unreleased]` has a `Fixed` entry naming issue #306.

### Acceptance Criteria

- [ ] ACC-001: Both rendered recovery blocks contain the stop rule of REQ-001: the frontmatter-defect test, the limit of three `validate` calls returning `valid: false`, "writes nothing", and the pointer to the `repair` prompt and to re-running the update. A test per prompt asserts it inside the recovery-block slice.
- [ ] ACC-002: Both rendered prompts route a parse failure that does not name the recovered field to the `repair` prompt in step 1, before the recovery block's bold lead-in and after the first `get_<d>(id)` mention (REQ-002). A test per prompt asserts it inside the step-1 slice that ends at the lead-in, and the existing prb assertion that `get_prb(id)` comes before the recovery block still holds.
- [ ] ACC-003: Inside the slice from `## 1.` to `\n## 2.`, neither prompt contains `previously`, `now`, `instead of`, `formerly` or `used to be` (a regex check per prompt test, as feat-273's ACC-006; the prb test gains this as a new test), and every line of both instruction files wraps at 78 columns.
- [ ] ACC-004: Every existing test of both prompts still passes, updated only where an asserted phrase is intentionally reworded; the preamble test `test_preamble_names_legacy_level_recovery_as_the_one_exception` passes unchanged.
- [ ] ACC-005: `CHANGELOG.md` `[Unreleased]` `Fixed` names issue #306 (REQ-005).
- [ ] ACC-006: The phase-end gate is green: `ruff format --check`, `ruff check`, `vulture`, the full `pytest -n auto` suite, and the `specmgr docs`/`specmgr mcp-docs`/`specmgr harness-bundle` drift checks.
- [ ] ACC-007: The sentences added under REQ-001 and REQ-002 read the same in both prompts (REQ-003): a test extracts them from both rendered prompts, replaces the domain name and the recovered field with placeholders, normalizes whitespace, and asserts the results are equal.
- [ ] ACC-008: The module docstrings of `update_req.py`/`update_prb.py`, and their `@mcp.prompt` descriptions where they describe the recovery loop, name the stop rule instead of "until it is valid", and `docs/api/` is regenerated with `specmgr docs`.

### Scope

#### Included

- Step 1 of `src/biz/dfch/specmgr/req/data/req_update_instructions.md` and `src/biz/dfch/specmgr/prb/data/prb_update_instructions.md`: the recovery block and the text before its bold lead-in.
- The tests of both prompts.
- The module docstrings of `update_req.py`/`update_prb.py` (both say the loop runs "until it is valid"), their `@mcp.prompt` descriptions where they describe the loop, and the regenerated `docs/api/`.
- A `CHANGELOG.md` `[Unreleased]` entry.

#### Explicitly Out Of Scope

- The generic `repair` prompt and the `doc-repairer` agent (used as they are; the unbounded loop in `repair` is a known limitation, see Decisions Made).
- The `prb/` bullet of `AGENTS.md`, which describes the recovery flow ("until valid") in one clause (see Decisions Made).
- Every other domain's update prompt (none has a recovery block).
- Any change to tools or models.

### Dependencies

#### Depends On

- FEAT feat-273-req-update-prompt-preamble (PR #300): the `update_req` recovery block this feature extends.
- FEAT feat-248-249-stale-docs: last reworked the `update_prb` "Old-shape recovery." block (introduced by FEAT feat-132-prb-update, REQ-008) this feature extends.

### Design Notes

The attempt limit is three `validate` calls that return `valid: false`, the same in both prompts; a plain count, so a test can pin it. Keep each addition to about one sentence per place. The REQ-002 route goes in step 1 between the "Never assume prior state" paragraph and the recovery block's bold lead-in (`**Legacy ...` / `**Old-shape recovery.**`), so it stays outside the recovery-block slice and after the first `get_<d>(id)` mention. Every hand-off to `repair` ends the update: the agent reports and writes nothing, and the user runs the `repair` prompt and re-runs the update (see Decisions Made).

### Related Decisions

- DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c -- `get_<d>` non-raising `ParseFailureResult` channel.
- DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- why `update`/`edit` cannot repair a document that fails to parse.

### Task List

#### Phase 100: Recovery exit, parse-failure route, and tests

- [ ] Task 100.100: Add the stop rule (REQ-001) to both recovery blocks.
- [ ] Task 100.110: Add the parse-failure route (REQ-002) to step 1 of both prompts, at the position the Design Notes name.
- [ ] Task 100.115: Update the module docstrings and, where they describe the loop, the `@mcp.prompt` descriptions of `update_req.py`/`update_prb.py`; regenerate `docs/api/` with `specmgr docs` (ACC-008).
- [ ] Task 100.120: Extend both prompt tests (REQ-004, ACC-001..ACC-004, ACC-007): the stop rule in the recovery-block slice, the route in a new step-1 slice, a new change-history-word test in `tests/prb/prompts/test_update_prb.py`, and the same-wording test.
- [ ] Task 100.130: Add the `CHANGELOG.md` entry (REQ-005, ACC-005).
- [ ] Task 100.140: Run the phase-end gate and record the results in `### Updates` (ACC-006).

## Progress

### Current Status

**As of 2026-12-16**: Planned from the feat-273 review findings G1 and I3 and refined; implementation not started.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-16T10:27:44.583Z - Plan refined

Refinement review addressed: the Overview's reason for I3 corrected (the parse-failure `error` has no 300-character cap; the parser stops at the first defect); the hand-off to `repair` decided (the agent reports and ends the update, the user runs `repair`), so REQ-001 and REQ-002 agree; the attempt limit fixed at three `validate` calls; the frontmatter-defect test defined; the position of the REQ-002 route and the test slices stated; ACC-003 restated as a slice-scoped regex check; ACC-007 (same wording) and ACC-008 (docstrings, regenerated docs) added with Task 100.115; feat-248-249-stale-docs added to Depends On; two known limitations recorded.

#### 2026-12-13T14:32:16.744Z - Created

Feature plan created for GitHub issue #306 from findings G1 and I3 of the FEAT feat-273-req-update-prompt-preamble review.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-16T10:27:44.583Z - Known limitations: repair loop and AGENTS.md

The generic `repair` prompt has the same unbounded dry-run loop ("Repeat until it returns `valid: true`", `general_repair_instructions.md` section 4). It stays out of scope here, since it is a different prompt with its own tests and agent; it is to be filed as a follow-up GitHub issue. The `prb/` bullet of `AGENTS.md` describes the recovery flow in one summary clause ("until valid"); it stays unchanged, since it summarizes the happy path and the prompt text is the authority for the stop rule.

#### 2026-12-16T10:27:44.583Z - The agent does not run the repair

An agent cannot invoke an MCP prompt (OpenCode exposes no prompt surface to the agent), and delegating to a subagent or following the repair procedure inline would add a second host-file-tool path, which makes the preamble's "with one exception" statement false. So every hand-off to `repair` -- the REQ-001 stop and the REQ-002 route -- ends the update: the agent reports the error, the `path` and the proposed fix, writes nothing, and points the user to the `repair` prompt and to re-running the update. The preamble and its test stay unchanged.

#### 2026-12-13T14:32:16.744Z - Fix both prompts together

Both gaps exist in `update_req` and `update_prb`; fixing them in one feature keeps the two recovery blocks reading the same, which feat-273 established.

### Related PRs / Commits

- PR #300 -- FEAT feat-273-req-update-prompt-preamble, whose review found G1 and I3.

### More Information

GitHub issue #306: "update_req/update_prb recovery: exit for frontmatter or non-converging defects; route other parse failures to repair".
