---
classification: null
created: '2026-12-01T01:01:20.507+01:00'
id: feat-285-prompt-quality-review
status: planning
type: feat
updated: '2026-12-01T01:01:20.507+01:00'
version: 1.0.0
---

# Feature: MCP Prompt Modules — Quality Review and Optimization Pass

## Plan

### Overview

Split out of feat-7-various-improvements (GitHub issue #7) on 2026-12-01: this feature carries feat-7's REQ-003/004 and ACC-003 — a documented, criteria-based review of every MCP prompt module, a recorded keep/changed/retired outcome per module, and the resulting optimizations — under its own issue (#285), because it is cross-cutting across all 14 whole-body domains plus `general` and outgrows feat-7's "small concerns only" charter. The original six-module target list (`create_adr`, `update_adr`, `create_adr_test`, `update_adr_test`, `create_req`, `update_req`) is obsolete: the four `adr` modules (including both `_test` step-gated variants) were removed with the `adr` domain (feat-46-remove-adr), and feat-7's REQ-004 "fate of the `_test` variants" question is answered by that removal ("retired with the domain; nothing to apply"). The surviving work is real and untouched: today's surface is ~30 prompt modules whose authoring quality has never been systematically reviewed. Relationship to #277 (pre-release agent acceptance test): complementary, not overlapping — #277 exercises every registered prompt functionally in a container before release, this feature judges their authoring quality; ideally this review lands before the first #277 run so the acceptance test verifies the optimized text, and #277 then acts as the regression net.

### Requirements

- REQ-001: An inventory of every currently registered MCP prompt module (`<domain>/prompts/*.py` across req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set plus `general/prompts/*.py`) is recorded in this plan's Design Notes as a table with, per module: prompt name, `@mcp.prompt()` signature, instruction source (packaged data file name vs inline), instruction length (chars/words), step-gating style (narrated vs step-gated), read-first resource conventions, and error-recovery directives.
- REQ-002: A documented set of prompt-quality criteria is recorded in this plan before any per-module outcome is written, covering at least: length/token budget, redundancy (guidance that duplicates packaged resources/templates/examples the agent already fetches), step-gating style, clarity of the tool-call sequence driven (correct tool names/parameters, the generic-dispatch `type=<d>` vocabulary), read-first conventions, cross-domain consistency (the packaged-instructions-file convention of feat-7 Task 100.280), and currency (no references to removed surfaces — the exact failure mode that obsoleted the original feat-7 target list).
- REQ-003: Every prompt module in the inventory receives exactly one recorded outcome — kept as-is / changed / retired — with rationale against the REQ-002 criteria, recorded in this plan's Decisions Made log; a "kept as-is" outcome must still name that the criteria were checked.
- REQ-004: Approved changes are applied to the prompt modules and their packaged instruction data files; a prompt's public `@mcp.prompt()` signature is not changed without a recorded decision; every changed module's own prompt tests are updated/extended (key-instruction assertions, fresh-read-per-call/missing-file coverage for packaged instructions).
- REQ-005: `docs/api/` + `docs/GENERATED.md` (`specmgr docs`), `docs/MCP.md` (`specmgr mcp-docs`), `server.py`'s module docstring, and `AGENTS.md` stay in sync with the changes (drift checks green), and the quality gate (`ruff format --check`, `ruff check`, `vulture`, full `pytest` suite) passes at every phase end.

### Acceptance Criteria

- [ ] ACC-001: The inventory table covers 100% of the registered prompts — verified against `server.py`'s docstring registration list and each domain's `prompts/__init__.py` — and every row carries the REQ-001 fields.
- [ ] ACC-002: The criteria record (REQ-002) exists in Design Notes/Decisions Made before the first per-module outcome, and names the currency check with its list of known removed surfaces (`adr` domain + prompts, `*_list` resources, per-domain `validate_<d>`/`update_<d>`/`set_status_<d>`/`delete_<d>` tools, `_test` variants, the former `webfetch` naming).
- [ ] ACC-003: Every prompt module in the inventory has exactly one recorded outcome (kept/changed/retired) with rationale; retire outcomes additionally record that no `.opencode/` agent/command/skill and no harness-bundle entry references the prompt.
- [ ] ACC-004: After the apply phase, no prompt module or packaged instruction file references a removed surface (the REQ-002 currency list, grep-verifiable) and the full `pytest` suite is green.
- [ ] ACC-005: Every changed module's test file asserts on its key instruction content per the existing convention (fresh-read-per-call + missing-file `FileNotFoundError` pair for packaged-instructions modules), and the `specmgr docs`/`mcp-docs` drift checks pass.
- [ ] ACC-006: The final phase records a traceability list verifying ACC-001 through ACC-005.

### Scope

#### Included

- The inventory, the criteria record, the per-module review outcomes, and the approved prompt/instruction-data-file optimizations.
- The prompt test updates for every changed module.
- The docs sync (`specmgr docs`, `specmgr mcp-docs`, `server.py` docstring, `AGENTS.md`) and the phase-end quality gates.

#### Explicitly Out Of Scope

- The `_test` prompt variants (obsolete — removed with the `adr` domain, feat-46-remove-adr).
- Behavioral round-trip optimization of create/update flows (done: feat-189-reduce-agent-round-trips).
- Functional, pre-release acceptance testing of prompts in a container (issue #277 — complementary).
- Authoring new prompts for new workflows (domain work, not this review).
- Prompt modules of removed domains (there are none to review — the `adr` domain is gone).

### Dependencies

#### Depends On

- feat-7-various-improvements (GitHub issue #7) — origin of REQ-003/004 + ACC-003; closed 2026-12-01 with the split-out recorded in its Decisions Made log.
- GitHub issue #285 (this feature's issue).

#### Blocks

- None. Soft ordering preference: complete before the first issue-#277 acceptance-test run so that run verifies the optimized prompt text.

### Design Notes

Method: per-module review, not a bulk rewrite — each module is read, measured against the REQ-002 criteria, and gets one recorded outcome; only "changed"/"retired" outcomes produce code/doc edits. Phases: 100 (inventory + criteria, read-only), 110 (per-module review outcomes, grouped by domain), 120 (apply approved changes + tests), 130 (docs sync + gates + traceability).

Length budget: instruction lengths are measured from the packaged data files (chars and words) in Phase 100; the actual budget is decided at criteria time against the measured distribution, not fixed in this plan (avoiding a criterion invented before seeing the data).

Currency check: the failure mode that obsoleted the original feat-7 list (it named modules that no longer existed) is automated in Phase 100 as a grep over the prompt modules + packaged instruction files for the known removed-surface strings (the list in ACC-002), so the review starts from a verified-currency baseline and the post-apply state is re-checked the same way (ACC-004).

Retire rule: a prompt may be retired only if nothing references it — the `.opencode/{agent,command,skill}/` tree, the packaged harness bundle (`general/data/general_harness_bundle.json`), `server.py`'s docstring, tests, and other prompts' instruction text — and the retirement is recorded with that evidence (ACC-003).

Change discipline: every applied change travels through the usual phase discipline — full quality gate + docs sync at the phase end; no public `@mcp.prompt()` signature change without a recorded decision (REQ-004).

### Related Decisions

- The split-out decision (why this work left feat-7, and what is obsolete vs. surviving) is recorded in feat-7-various-improvements' own Decisions Made log (the 2026-11-30 entry "feat-7 close-out dispositions"), not in a DEC, since it is scoped to feat-7's close-out.
- No DEC is planned for this feature unless a review outcome reverses an architecture-level prompt pattern (e.g. the packaged-instructions-file convention itself).

### Task List

#### Phase 100: Inventory and Criteria

- [ ] Task 100.100: Build the inventory table of every registered MCP prompt module (cross-checked against `server.py`'s docstring and each domain's `prompts/__init__.py`), with the REQ-001 fields, and record it in Design Notes.
- [ ] Task 100.110: Define the documented review criteria (REQ-002) — including the measured length budget and the known-removed-surfaces currency list — and record them in Design Notes + Decisions Made.

#### Phase 110: Review

- [ ] Task 110.100: Review the prompt modules of req/uc/tsk/qa/prb/gol against the criteria and record one outcome per module (REQ-003) in Decisions Made.
- [ ] Task 110.110: Review the prompt modules of rsk/dec/sop/vcr/sysrs/txt/set against the criteria and record one outcome per module (REQ-003) in Decisions Made.
- [ ] Task 110.120: Review the feat/ and general/ prompt modules (create_feat/update_feat/refine_feat/implement_feat/review_feat; compact_history/repair/translate_artifact) against the criteria and record one outcome per module (REQ-003) in Decisions Made.

#### Phase 120: Apply

- [ ] Task 120.100: Apply the approved "changed" outcomes to the prompt modules and their packaged instruction data files, and execute the recorded "retired" removals (registration, data files, tests, harness bundle).
- [ ] Task 120.110: Update/extend every changed module's prompt tests per REQ-004/ACC-005 (key-instruction assertions; fresh-read-per-call + missing-file pair for packaged-instructions modules).

#### Phase 130: Verify and Close

- [ ] Task 130.100: Sync the docs (`specmgr docs`, `specmgr mcp-docs`, `server.py` docstring, `AGENTS.md` where a changed prompt is named) and run the full quality gate (`ruff format --check`, `ruff check`, `vulture`, full `pytest` suite).
- [ ] Task 130.110: Record the traceability list verifying ACC-001 through ACC-005, refresh Current Status, and advance the feature status through the FSM to done once every gate is green.

## Progress

### Current Status

**As of 2026-12-01**: Planned. Created 2026-12-01 as the split-out of feat-7's prompt-quality-review cluster (issue #285); no review work has started. Phase 100 (inventory + criteria) is the entry point.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-01 00:45:00.000+01:00 - Created

Feature folder created from GitHub issue #285, split out of feat-7-various-improvements (issue #7) during its 2026-11-30/12-01 close-out: feat-7's REQ-003/004 + ACC-003 (the criteria-based review of every MCP prompt module with a recorded keep/changed/retired outcome per module) never started, the original six-module target list is obsolete (the four `adr` prompt modules — including both `_test` step-gated variants — were removed with the `adr` domain, feat-46-remove-adr), and the surviving concern is cross-cutting across all 14 whole-body domains + `general`, which outgrows feat-7's small-concerns charter. The relationship to issue #277 (pre-release agent acceptance test) is recorded in the Overview and the issue body: complementary, with a soft preference that this review lands before the first #277 run.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-01 00:45:00.000+01:00 - Review method: per-module outcome record, criteria before outcomes, budget measured not assumed

Chosen over a bulk rewrite or a criteria-free "clean up while you're in there" pass: (1) the criteria (REQ-002) are recorded before the first outcome so every outcome is checkable against them (ACC-002/ACC-003); (2) the length budget is decided from Phase 100's measured distribution rather than fixed now, so the criterion cannot be wrong-by-assumption; (3) the currency check (grep over the known removed-surface list) runs at the start (baseline) and the end (ACC-004) because exactly that failure mode — a plan referencing surfaces that no longer exist — is what made the original feat-7 list obsolete.

### Related PRs / Commits

- None yet.

### More Information

- Related GitHub issue: #285.
- Origin: split out of feat-7-various-improvements (GitHub issue #7) — REQ-003/004, ACC-003, and Tasks 100.430/110.110/120.120/130.100 of that plan; the split-out is recorded in feat-7's Decisions Made log (2026-11-30 entry).
- Precedents for the split-out itself: feat-13 (#13), feat-27 (#27), feat-28 (#28), feat-29 (#29), feat-198 (#198).
