---
classification: null
created: '2026-12-13T15:32:16.744+01:00'
id: feat-306-update-recovery-exit
status: planning
type: feat
updated: '2026-12-13T15:32:16.744+01:00'
version: 1.0.0
---

# Feature: Update-Prompt Recovery Blocks Get an Exit and a Route for Other Parse Failures

## Plan

### Overview

The `update_req` and `update_prb` MCP prompts each carry a recovery block in step 1 that repairs one known legacy defect with the host's own file-read/file-write tools: `update_req`'s "Legacy `## Level` value recovery." and `update_prb`'s "Old-shape recovery." (the `problem_statement` lead sentence). The review of FEAT feat-273-req-update-prompt-preamble (GitHub issue #273, PR #300) found two gaps that both blocks share, deferred here as GitHub issue #306:

- G1 -- no exit from the dry-run loop. The block tells the agent to call `validate(type=..., content=<the full raw file text>, full=True)` and, while it returns `valid: false`, "apply the smallest fix" until it returns `valid: true`. The same block and the preamble forbid any change to the frontmatter block. When `validate` reports a frontmatter defect, the two instructions conflict; when the fixes do not converge, nothing tells the agent to stop.
- I3 -- no route for other parse failures. Step 1 enters the block only when the `get_<d>(id)` parse failure names the recovered field (`## Level` / `problem_statement`). The parse error is a single message capped at 300 characters, so a document whose first reported defect is another one never enters the block, and step 1 gives no instruction for that case.

Nothing is written until `validate` passes, so neither gap can corrupt a document; the risk is wasted effort or an unguided report.

### Requirements

- REQ-001: In both recovery blocks, when `validate` reports a defect in the frontmatter block, or the dry-run loop does not reach `valid: true` within a small, stated number of attempts, the agent stops, reports the error and its proposed fix to the user, writes nothing, and points to the generic `repair` prompt (`/repair <type> <id>`).
- REQ-002: In both prompts, step 1 tells the agent that a `get_<d>(id)` parse failure the recovery block does not recover goes to the generic `repair` prompt, and that the requested update continues once `get_<d>(id)` parses.
- REQ-003: The two prompts keep reading the same: the added sentences use the same wording in both, adapted only for the domain name and the recovered field.
- REQ-004: `tests/req/prompts/test_update_req.py` and the `update_prb` prompt test pin the new sentences, scoped to the recovery block or step 1 as in the feat-273 slice tests.
- REQ-005: `CHANGELOG.md` `[Unreleased]` has a `Fixed` entry naming issue #306.

### Acceptance Criteria

- [ ] ACC-001: Both rendered recovery blocks contain the stop rule of REQ-001 (frontmatter defect or attempt limit; report, write nothing, point to `repair`); a test per prompt asserts it inside the recovery-block slice.
- [ ] ACC-002: Both rendered prompts route an unrecovered parse failure to `repair` in step 1 (REQ-002); a test per prompt asserts it.
- [ ] ACC-003: The added lines contain none of `previously`, `now`, `instead of`, `formerly`, `used to be`, and new prompt lines wrap at 78 columns.
- [ ] ACC-004: Every existing test of both prompts still passes, updated only where an asserted phrase is intentionally reworded.
- [ ] ACC-005: `CHANGELOG.md` `[Unreleased]` `Fixed` names issue #306 (REQ-005).
- [ ] ACC-006: The phase-end gate is green: `ruff format --check`, `ruff check`, `vulture`, the full `pytest -n auto` suite, and the `specmgr docs`/`specmgr mcp-docs`/`specmgr harness-bundle` drift checks.

### Scope

#### Included

- The step 1 recovery blocks of `src/biz/dfch/specmgr/req/data/req_update_instructions.md` and `src/biz/dfch/specmgr/prb/data/prb_update_instructions.md`.
- The tests of both prompts.
- The module docstrings and `@mcp.prompt` descriptions of `update_req.py`/`update_prb.py` only if a sentence there names the changed behaviour; then the regenerated docs.
- A `CHANGELOG.md` `[Unreleased]` entry.

#### Explicitly Out Of Scope

- The generic `repair` prompt and the `doc-repairer` agent (used as they are).
- Every other domain's update prompt (none has a recovery block).
- Any change to tools or models.

### Dependencies

#### Depends On

- FEAT feat-273-req-update-prompt-preamble (PR #300): the `update_req` recovery block this feature extends.

### Design Notes

Decide the attempt limit once and use it in both prompts (for example three `validate` calls without progress). Keep each addition to about one sentence per block. The route in REQ-002 belongs in step 1 next to the recovery block's trigger, not inside the block.

### Related Decisions

- DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c -- `get_<d>` non-raising `ParseFailureResult` channel.
- DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- why `update`/`edit` cannot repair a document that fails to parse.

### Task List

#### Phase 100: Recovery exit, parse-failure route, and tests

- [ ] Task 100.100: Add the stop rule (REQ-001) to both recovery blocks.
- [ ] Task 100.110: Add the parse-failure route (REQ-002) to step 1 of both prompts.
- [ ] Task 100.120: Extend both prompt tests (REQ-004, ACC-001..ACC-004).
- [ ] Task 100.130: Add the `CHANGELOG.md` entry (REQ-005, ACC-005).
- [ ] Task 100.140: Run the phase-end gate and record the results in `### Updates` (ACC-006).

## Progress

### Current Status

**As of 2026-12-13**: Planned from the feat-273 review findings G1 and I3; implementation not started.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-13T14:32:16.744Z - Created

Feature plan created for GitHub issue #306 from findings G1 and I3 of the FEAT feat-273-req-update-prompt-preamble review.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-13T14:32:16.744Z - Fix both prompts together

Both gaps exist in `update_req` and `update_prb`; fixing them in one feature keeps the two recovery blocks reading the same, which feat-273 established.

### Related PRs / Commits

- PR #300 -- feat-273-req-update-prompt-preamble, whose review found G1 and I3.

### More Information

GitHub issue #306: "update_req/update_prb recovery: exit for frontmatter or non-converging defects; route other parse failures to repair".
