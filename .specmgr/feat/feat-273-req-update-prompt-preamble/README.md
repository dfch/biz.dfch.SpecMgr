---
classification: null
created: '2026-12-10T21:33:20.608+01:00'
id: feat-273-req-update-prompt-preamble
status: done
type: feat
updated: '2026-12-13T19:22:25.000+01:00'
version: 1.0.0
---

# Feature: REQ Update Prompt Preamble Names the Legacy Level Recovery Exception

## Plan

### Overview

The `update_req` MCP prompt (`src/biz/dfch/specmgr/req/data/req_update_instructions.md`) opens with an absolute rule of two clauses: "Do not write raw markdown yourself beyond the body content you pass to `update` -- every change to the document goes through the specmgr MCP tools listed below." Its own "Legacy `## Level` value recovery." block in step 1 then tells the agent to read the raw file and write a raw `## Level` line back with the host's own file-read/file-write tools, which breaks both clauses. A literal-minded agent sees two conflicting instructions.

FEAT feat-248-249-stale-docs (PR #271, issue #248) fixed the same contradiction in the PRB update prompt and deferred the `req` prompt to GitHub issue #273 (its finding G1). This feature applies the PRB fix to `req`: the preamble names the recovery block as the one exception to both clauses, and the recovery block gains the PRB block's frontmatter rule and `validate(full=True)` dry run before the write-back.

### Requirements

- REQ-001: The preamble of `req_update_instructions.md` names the "Legacy `## Level` value recovery." block in step 1 as the one exception to both of its clauses (no raw markdown beyond the `update` content, and every change through the specmgr MCP tools): that block repairs a document that fails to parse with the host's own file-read/file-write tools and leaves its frontmatter block byte-for-byte unchanged.
- REQ-002: The recovery block tells the agent to leave the frontmatter block byte-for-byte unchanged -- `id`, `created`, `status`, `version`, and `updated` included -- because a repair is not an edit. Its confirm step adds that the originally requested change then follows the tool mapping in step 3, and that each of those write tools bumps `updated` itself (new text, not in the current block).
- REQ-003: Before the write-back, the recovery block tells the agent to dry-run the repaired full raw file text with `validate(type="req", content=<the full raw file text>, full=True)` and, while it returns `valid: false`, to read `errors[].message`, apply the smallest fix, and call `validate` again until it returns `valid: true`; only the `validate`-green text is written back to the same `path`.
- REQ-004: The rest of the recovery block keeps its meaning: `specmgr://iso29148` first, the raw read at the parse-failure result's `path` (never a `get_req(id, raw=True)` read), the write-back with the host's own file-write tool (never `update`/`edit`), and a confirming `get_req(id)` call before the originally requested change.
- REQ-005: `tests/req/prompts/test_update_req.py` pins the preamble exception, the frontmatter rule, the `validate(full=True)` dry run, the order dry run -> write-back -> confirming `get_req(id)`, and the absence of `get_req(id, raw=True)` and `update(id, type="req", content)` inside the recovery block.
- REQ-006: The module docstring and the `@mcp.prompt` `description` of `src/biz/dfch/specmgr/req/prompts/update_req.py` name the legacy `## Level` repair with the host's own file-read/file-write tools, as `update_prb.py` does for its old-shape recovery; the regenerated `docs/api/` page and `docs/MCP.md` carry the change.
- REQ-007: `CHANGELOG.md` `[Unreleased]` has a `Fixed` entry naming issue #273.

### Acceptance Criteria

- [x] ACC-001: The rendered `update_req` prompt's preamble names the Legacy `## Level` value recovery block as the one exception to both clauses, says it uses the host's own file-read/file-write tools, and says it leaves the frontmatter byte-for-byte unchanged; a test asserts this text.
- [x] ACC-002: The rendered recovery block contains the frontmatter rule (`id`, `created`, `status`, `version`, `updated`; "a repair is not an edit"), the `validate(type="req", content=<the full raw file text>, full=True)` loop, and the statement that the requested change follows step 3 and each write tool bumps `updated`; a test asserts all three.
- [x] ACC-003: A test slices the recovery block from `**Legacy `## Level` value recovery.**` to `"\n## 2. If no change was specified"` (the heading, not an inline mention) and, inside that slice, asserts the order: the `validate(type="req", ...` dry run comes before the host file-write sub-step, which comes before the confirming `get_req(id)` call. Each order check anchors on a full phrase that occurs only once in the slice -- never on bare `get_req(id)` (first seen in step 1) or bare "file-write tool" (also in the preamble).
- [x] ACC-004: The same slice contains neither `get_req(id, raw=True)` nor `update(id, type="req", content)`; a test asserts both absences.
- [x] ACC-005: Every existing test in `tests/req/prompts/test_update_req.py` still passes, updated only where an asserted phrase is intentionally reworded. The expected rewordings in `test_mentions_legacy_level_recovery_directive` are the assertions at lines 71 (`"write the file back with"`), 73 (`"... -- it must now parse"`), and 74 (`"before proceeding with the originally requested"`).
- [x] ACC-006: The lines this feature adds or rewrites in `req_update_instructions.md` and `update_req.py` contain none of `previously`, `now`, `instead of`, `formerly`, `used to be` (present tense, no change history; the same check as feat-248's ACC-001); a test or a recorded grep in `### Updates` shows it.
- [x] ACC-007: `CHANGELOG.md` `[Unreleased]` `Fixed` names issue #273 (REQ-007).
- [x] ACC-008: The phase-end gate is green: `ruff format --check`, `ruff check`, `vulture`, the full `pytest -n auto` suite, and the `specmgr docs`/`specmgr mcp-docs`/`specmgr harness-bundle` drift checks (the regenerated `docs/api/biz.dfch.specmgr.req.prompts.update_req.md` and `docs/MCP.md` committed, no other diff).

### Scope

#### Included

- The preamble and the step 1 "Legacy `## Level` value recovery." block of `src/biz/dfch/specmgr/req/data/req_update_instructions.md`.
- The module docstring and the `@mcp.prompt` `description` of `src/biz/dfch/specmgr/req/prompts/update_req.py`, and the regenerated `docs/api/` page and `docs/MCP.md`.
- `tests/req/prompts/test_update_req.py`.
- A `CHANGELOG.md` `[Unreleased]` entry.

#### Explicitly Out Of Scope

- The PRB update prompt (already fixed by FEAT feat-248-249-stale-docs).
- Every other domain's update prompt; none of them combines the absolute preamble with a host-file recovery block.
- Any change to tools, models, or the generic `repair` prompt.
- Steps 2-4 of the `req` update prompt (tool mapping, schema check), except where an anchor phrase must move. Their existing lines longer than 78 columns stay as they are.

### Dependencies

#### Depends On

- FEAT feat-248-249-stale-docs (merged to `dev` as `703b2e97`): the PRB wording this feature mirrors.

### Design Notes

Reuse the PRB wording (`src/biz/dfch/specmgr/prb/data/prb_update_instructions.md`, preamble and step 1 sub-steps 1 and 3-6) as closely as the `req` recovery allows, so the two prompts read the same. The `req` recovery is a single-value fix (the `## Level` line), so the PRB's lead-paragraph sub-steps and its "In both cases, ..." paragraph do not apply.

Preamble: use the PRB sentence shape, where "with one exception" follows both clauses joined by "and", so the exception covers both (REQ-001).

The recovery block's sub-steps become:

1. Read `specmgr://iso29148` and choose the kind (unchanged).
2. Raw read at the parse-failure result's `path` with the host's file-read tool; the raw text starts with the YAML frontmatter block, followed by the body (the PRB sentence).
3. Replace the `## Level` value in that raw text with the chosen kind, leaving the frontmatter block byte-for-byte unchanged -- `id`, `created`, `status`, `version`, and `updated` included: a repair is not an edit. The frontmatter rule belongs to this sub-step.
4. Dry-run with `validate(type="req", content=<the full raw file text>, full=True)` until `valid: true` (the PRB sub-step 4 wording).
5. Write the `validate`-green text back to the same `path` with the host's file-write tool; `update`/`edit` cannot repair a document that fails to parse.
6. Confirm with a real `get_req(id)` call -- it must parse successfully -- before proceeding to step 2 below with the originally requested change; that change follows the tool mapping in step 3, and each of those write tools bumps `updated` itself.

Sub-step 6 must not copy the PRB's inline "`## 2. If no change was specified`" heading text: name the step another way (for example "step 2 below") so the heading text stays unique for the tests' slice end.

A legacy REQ may carry defects other than the `## Level` value. The dry-run loop fixes whatever `validate` reports, as the PRB loop does: the goal of the recovery is a document that parses before the requested change, and the generic `repair` prompt is not involved.

Wrap new and rewritten lines at 78 columns.

### Related Decisions

- DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c -- `get_<d>` non-raising `ParseFailureResult` channel (the parse-failure result whose `path` the recovery reads).
- DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- generic `update`/`edit` non-raising parse-failure channel (why `update`/`edit` cannot repair a broken document).

### Task List

#### Phase 100: Preamble exception, recovery hardening, and tests

- [x] Task 100.100: Rewrite the preamble of `req_update_instructions.md` to name the "Legacy `## Level` value recovery." block as the one exception to both clauses (host file-read/file-write tools, frontmatter byte-for-byte unchanged), mirroring the PRB preamble (REQ-001).
- [x] Task 100.110: Rewrite the recovery block into the six sub-steps of the Design Notes: the raw-read note on the frontmatter block, the `## Level` replacement with the frontmatter rule (REQ-002), the `validate(type="req", content=<the full raw file text>, full=True)` loop (REQ-003), the write-back of the `validate`-green text to the same `path`, and the confirming `get_req(id)` with the step 3 tool-mapping sentence (REQ-002, REQ-004).
- [x] Task 100.115: Rewrite the module docstring and the `@mcp.prompt` `description` of `update_req.py` to name the legacy `## Level` repair with the host's own file-read/file-write tools; regenerate with `specmgr docs` and `specmgr mcp-docs` (REQ-006).
- [x] Task 100.120: Extend `tests/req/prompts/test_update_req.py` with the preamble-exception, frontmatter-rule, dry-run, slice-based order, and slice-based absence assertions (ACC-001..ACC-004), using unique full-phrase anchors. Reword the existing assertions at lines 71, 73, and 74 of `test_mentions_legacy_level_recovery_directive` to the new phrases; these failures are expected, not regressions (ACC-005). Add the change-history word check (ACC-006) (REQ-005).
- [x] Task 100.130: Add a `CHANGELOG.md` `[Unreleased]` entry (Fixed) naming issue #273 (REQ-007, ACC-007).
- [x] Task 100.140: Run the phase-end gate and record the results in `### Updates` (ACC-008).

## Progress

### Current Status

**As of 2026-12-13**: Closed out to `done`. PR #300 was merged to `dev` as squash `4b290d3d` (tree identical to the branch head `62d8dae2`); GitHub issue #273 is closed. The push-to-`dev` run of "Lint and Test" on `4b290d3d` (run 49146322980) was in progress at closeout time. The review findings G1 and I3 moved to GitHub issue #306 (FEAT feat-306-update-recovery-exit). The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the v0.41.0 release window. The historical record lives in the dated Updates entries below; nothing remains in this feature.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-13T18:22:25.000Z - Closeout: PR #300 merged to dev, status review -> done, issue #273 closed

PR #300 was squash-merged to `dev` as `4b290d3d` (2026-12-13 18:21:49 UTC, after every check passed on the branch head `62d8dae2`). `git diff 62d8dae2 4b290d3d` is empty. The push-to-`dev` run of "Lint and Test" on `4b290d3d` (run 49146322980) was in progress at closeout time. The branch name equals the folder id, so the release precheck attributes the delivery to this folder. GitHub issue #273 is closed. The squash also carries the plan of the follow-up FEAT feat-306-update-recovery-exit (GitHub issue #306, review findings G1 and I3).

#### 2026-12-11T07:28:18.000Z - Post-review fixes

Applied the feat-reviewer findings: G2 (`### Related PRs / Commits` lists PR #300 and the implementation commit `e645379d`); D1 (`### Current Status` states the committed state, status `review`, and the open PR #300); D2 (the "Phase 100 complete" entry is dated at the implementation commit's author time, 21:16:25Z, and the "Created" entry and its "Mirror the full PRB recovery" decision at the frontmatter `created`, 20:33:20.608Z); I1 (the `update_req.py` module docstring sentence on the `specmgr://req/{id}` resource is in present tense, modeled on `update_prb.py`, and `docs/api/biz.dfch.specmgr.req.prompts.update_req.md` is regenerated); I2 (recovery sub-step 6 says each write tool bumps `updated` itself when it writes; the matching assertion in `tests/req/prompts/test_update_req.py` follows). G1 and I3 (a dry-run loop exit for frontmatter or non-converging defects, and guidance for parse failures other than the `## Level` value, both shared with the PRB prompt) are deferred to GitHub issue #306 (FEAT feat-306-update-recovery-exit). I4 (the CHANGELOG entry length) is left as is.

#### 2026-12-10T21:16:25.000Z - Phase 100 complete

Rewrote the preamble of `req/data/req_update_instructions.md` (PRB sentence shape: both clauses joined by "and", then "with one exception" naming the "Legacy `## Level` value recovery" block, the host's own file-read/file-write tools, and the byte-for-byte unchanged frontmatter) and the recovery block into the six Design Notes sub-steps; sub-step 6 says "step 2 below", so the `## 2. If no change was specified` heading text occurs once. Rewrote the `update_req.py` module docstring (new "Legacy `## Level` value recovery" paragraph) and the `@mcp.prompt` `description`; regenerated `docs/api/biz.dfch.specmgr.req.prompts.update_req.md` and `docs/MCP.md`. Added three tests to `tests/req/prompts/test_update_req.py` (preamble exception, ACC-001; recovery-block slice with frontmatter rule, dry-run loop, step 3 sentence, unique-anchor order and absences, ACC-002..ACC-004; change-history word check on the rendered preamble and recovery block, ACC-006) and reworded the three expected assertions of `test_mentions_legacy_level_recovery_directive` (ACC-005). Added the `CHANGELOG.md` `[Unreleased]` `Fixed` entry for issue #273 (ACC-007).

Gate (ACC-008): `uv run --frozen ruff format --check` (2597 files already formatted) and `uv run --frozen ruff check` (All checks passed); `uv run --frozen vulture src/ whitelist.py --min-confidence 60` (rc 0, no output); `uv run --frozen pytest -n auto --cov=src --cov-report=` (7198 passed, 18 skipped); `uv run --frozen specmgr docs`, `specmgr mcp-docs`, `specmgr harness-bundle` (diff limited to `docs/api/biz.dfch.specmgr.req.prompts.update_req.md` and `docs/MCP.md`; `docs/GENERATED.md` and the harness bundle unchanged); `uv run --frozen specmgr lint` on this README (green). ACC-006 recorded grep: `git diff -U0 -- src/ | grep '^+' | grep -inwE 'previously|now|instead of|formerly|used to be'` -- no matches.

#### 2026-12-10T20:43:06.000Z - Plan refined

Applied the `/refine-feature` findings: E1 (REQ-004 no longer says the change goes through `update`; step 3's tool mapping), G1 (`update_req.py` docstring and description in scope, REQ-006), G2 (expected rewordings named in ACC-005 and Task 100.120), G3 (change-history word check, ACC-006), G4 (CHANGELOG traced by REQ-007/ACC-007), D1 (the new `updated` clause moved to REQ-002 and labeled new), D2 (78-column wrap limited to new and rewritten lines), D3 (the exception covers both preamble clauses), I1 (slice-based order checks with unique anchors, ACC-003), I2 (slice-based absence checks, ACC-004), I3 (`FEAT` tag on the dependency), I4 (six sub-steps in Design Notes), I5 (non-Level defects handled by the dry-run loop). The docstring task is inserted as Task 100.115; every other task keeps its number.

#### 2026-12-10T20:33:20.608Z - Created

Feature plan created from GitHub issue #273 (finding G1 of the feat-248-249-stale-docs review, deferred there as out of scope). Scope decisions recorded under `### Decisions Made`.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T20:43:06.000Z - Refinement decisions: module docstring in scope, exception covers both clauses, loop fixes every defect

Decided while applying the refinement findings, each following the PRB precedent of PR #271: (1) `update_req.py`'s module docstring and `@mcp.prompt` `description` change, as `update_prb.py`'s did, so the two prompts and their generated docs read the same; (2) the preamble's exception covers both clauses, because the recovery writes raw markdown as well as bypassing the MCP tools; (3) the `validate` dry-run loop fixes every defect it reports, not only the `## Level` value, and does not hand off to the generic `repair` prompt.

#### 2026-12-10T20:33:20.608Z - Mirror the full PRB recovery, not only the preamble

The user decided to add both items the issue calls optional or leaves unstated: the `validate(type="req", full=True)` dry run before the write-back, and the PRB frontmatter rule (frontmatter byte-for-byte unchanged, `updated` included; a repair is not an edit). The two recovery blocks then follow the same safety steps.

### Related PRs / Commits

- PR #271 (`703b2e97`) -- feat-248-249-stale-docs, the PRB fix this feature mirrors.
- PR #300 -- this feature, open against `dev`.
- `e645379d` -- Phase 100 implementation commit.

### More Information

GitHub issue #273: "req update prompt: preamble contradicts the host-file-tool legacy Level recovery".
