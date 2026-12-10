---
classification: null
created: '2026-12-10T21:33:20.608+01:00'
id: feat-273-req-update-prompt-preamble
status: planning
type: feat
updated: '2026-12-10T21:33:20.608+01:00'
version: 1.0.0
---

# Feature: REQ Update Prompt Preamble Names the Legacy Level Recovery Exception

## Plan

### Overview

The `update_req` MCP prompt (`src/biz/dfch/specmgr/req/data/req_update_instructions.md`) opens with an absolute rule: "Do not write raw markdown yourself beyond the body content you pass to `update` -- every change to the document goes through the specmgr MCP tools listed below." Its own "Legacy `## Level` value recovery." block in step 1 then tells the agent to read and write the raw file with the host's own file-read/file-write tools. A literal-minded agent sees two conflicting instructions.

feat-248-249-stale-docs (PR #271, issue #248) fixed the same contradiction in the PRB update prompt and deferred the `req` prompt to GitHub issue #273 (its finding G1). This feature applies the PRB fix to `req`: the preamble names the recovery block as the one exception, and the recovery block gains the PRB block's frontmatter rule and `validate(full=True)` dry run before the write-back.

### Requirements

- REQ-001: The preamble of `req_update_instructions.md` names the "Legacy `## Level` value recovery." block in step 1 as the one exception to "every change to the document goes through the specmgr MCP tools": that block repairs a document that fails to parse with the host's own file-read/file-write tools and leaves its frontmatter block byte-for-byte unchanged.
- REQ-002: The recovery block tells the agent to leave the frontmatter block byte-for-byte unchanged -- `id`, `created`, `status`, `version`, and `updated` included -- because a repair is not an edit.
- REQ-003: Before the write-back, the recovery block tells the agent to dry-run the repaired full raw file text with `validate(type="req", content=<the full raw file text>, full=True)` and, while it returns `valid: false`, to read `errors[].message`, apply the smallest fix, and call `validate` again until it returns `valid: true`; only the `validate`-green text is written back to the same `path`.
- REQ-004: The rest of the recovery block keeps its meaning: `specmgr://iso29148` first, the raw read at the parse-failure result's `path`, the write-back with the host's own file-write tool (never `update`/`edit`), and a confirming `get_req(id)` call before the originally requested change; the change itself still goes through `update`, which bumps `updated`.
- REQ-005: `tests/req/prompts/test_update_req.py` pins the preamble exception, the frontmatter rule, the `validate(full=True)` dry run, and the order dry run -> write-back -> confirming `get_req(id)`.

### Acceptance Criteria

- [ ] ACC-001: The rendered `update_req` prompt's preamble names the Legacy `## Level` value recovery block as the one exception, says it uses the host's own file-read/file-write tools, and says it leaves the frontmatter byte-for-byte unchanged; a test asserts this text.
- [ ] ACC-002: The rendered recovery block contains the frontmatter rule (`id`, `created`, `status`, `version`, `updated`; "a repair is not an edit") and the `validate(type="req", content=<the full raw file text>, full=True)` loop; a test asserts both.
- [ ] ACC-003: A test asserts the order inside the rendered prompt: the `validate` dry run comes before the host file-write step, which comes before the confirming `get_req(id)` call, which comes before `## 2. If no change was specified`.
- [ ] ACC-004: Every existing test in `tests/req/prompts/test_update_req.py` still passes, updated only where an asserted phrase is intentionally reworded.
- [ ] ACC-005: The phase-end gate is green: `ruff format --check`, `ruff check`, `vulture`, the full `pytest -n auto` suite, and the `specmgr docs`/`specmgr mcp-docs`/`specmgr harness-bundle` drift checks (no unexpected diff).

### Scope

#### Included

- The preamble and the step 1 "Legacy `## Level` value recovery." block of `src/biz/dfch/specmgr/req/data/req_update_instructions.md`.
- `tests/req/prompts/test_update_req.py`.
- A `CHANGELOG.md` `[Unreleased]` entry.

#### Explicitly Out Of Scope

- The PRB update prompt (already fixed by feat-248-249-stale-docs).
- Every other domain's update prompt; none of them combines the absolute preamble with a host-file recovery block.
- Any change to tools, models, or the generic `repair` prompt.
- Steps 2-4 of the `req` update prompt (tool mapping, schema check), except where an anchor phrase must move.

### Dependencies

#### Depends On

- feat-248-249-stale-docs (merged to `dev` as `703b2e97`): the PRB wording this feature mirrors.

### Design Notes

Reuse the PRB wording (`src/biz/dfch/specmgr/prb/data/prb_update_instructions.md`, preamble and step 1 sub-steps 3-6) as closely as the `req` recovery allows, so the two prompts read the same. The `req` recovery is a single-value fix (the `## Level` line), so the PRB's lead-paragraph sub-steps do not apply; only the frontmatter rule, the `validate(full=True)` loop, and the write-back/confirm order carry over. Keep the prompt's lines wrapped at 78 columns, like the rest of the file.

### Related Decisions

- DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c -- `get_<d>` non-raising `ParseFailureResult` channel (the parse-failure result whose `path` the recovery reads).
- DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- generic `update`/`edit` non-raising parse-failure channel (why `update`/`edit` cannot repair a broken document).

### Task List

#### Phase 100: Preamble exception, recovery hardening, and tests

- [ ] Task 100.100: Rewrite the preamble of `req_update_instructions.md` to name the "Legacy `## Level` value recovery." block as the one exception (host file-read/file-write tools, frontmatter byte-for-byte unchanged), mirroring the PRB preamble (REQ-001).
- [ ] Task 100.110: Split the recovery block's write step into: edit the `## Level` value in the raw text leaving the frontmatter byte-for-byte unchanged (REQ-002); dry-run with `validate(type="req", content=<the full raw file text>, full=True)` until `valid: true` (REQ-003); write the `validate`-green text back to the same `path` with the host's own file-write tool; confirm with `get_req(id)` (REQ-004).
- [ ] Task 100.120: Extend `tests/req/prompts/test_update_req.py` with the preamble-exception, frontmatter-rule, dry-run, and order assertions; adjust existing assertions only where a phrase was intentionally reworded (REQ-005, ACC-001..ACC-004).
- [ ] Task 100.130: Add a `CHANGELOG.md` `[Unreleased]` entry (Fixed) naming issue #273.
- [ ] Task 100.140: Run the phase-end gate and record the results in `### Updates` (ACC-005).

## Progress

### Current Status

**As of 2026-12-10**: Planned. Worktree `feat-273-req-update-prompt-preamble` created from `origin/dev` (`5bbac530`); implementation not started.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T20:32:54.778Z - Created

Feature plan created from GitHub issue #273 (finding G1 of the feat-248-249-stale-docs review, deferred there as out of scope). Scope decisions recorded under `### Decisions Made`.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T20:32:54.778Z - Mirror the full PRB recovery, not only the preamble

The user decided to add both items the issue calls optional or leaves unstated: the `validate(type="req", full=True)` dry run before the write-back, and the PRB frontmatter rule (frontmatter byte-for-byte unchanged, `updated` included; a repair is not an edit). The two recovery blocks then follow the same safety steps.

### Related PRs / Commits

- PR #271 (`703b2e97`) -- feat-248-249-stale-docs, the PRB fix this feature mirrors.

### More Information

GitHub issue #273: "req update prompt: preamble contradicts the host-file-tool legacy Level recovery".
