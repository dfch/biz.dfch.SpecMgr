---
classification: null
created: '2026-12-27T08:43:24.000Z'
id: feat-345-publish-spdx-all-extras
status: done
type: feat
updated: '2026-12-27T14:20:42.000+01:00'
version: 1.0.0
---

# Feature: The SPDX Steps in publish.yml and ci.yml Run `reuse` with `--all-extras`

## Plan

### Overview

The v0.41.0 release (2026-12-27) was the first-ever execution of the "Generate the SPDX listing (feat-318)" step it triggered, and that step failed. The `create-github-release` job of `.github/workflows/publish.yml` runs `uv run --frozen reuse spdx ...` without `--all-extras`, while `reuse` lives in the `test` extra. The release job syncs its venv with `uv sync --frozen --all-extras --python "3.11"` (the Python comes from `actions/setup-python`), but the step's `uv run` carries no uv-level pin — no `UV_PYTHON` export, no `--python` argument, no `python-version:` input on `setup-uv`, unlike ci.yml's matrix jobs, which export `UV_PYTHON` through that input — so `uv run` fell back to the repository's `.python-version` (`3.14` since feat-338), found the 3.11 venv mismatched, removed and recreated it with base+dev dependencies only — `reuse` was gone: `error: Failed to spawn: reuse`, the job failed, and the workflow never created the v0.41.0 GitHub Release. The release was completed manually under the SOP (the release exists with the sdist, the wheel and the SPDX listing; TestPyPI, PyPI and the MCP Registry publications were green). The ci.yml smoke step ("Generate the SPDX listing as publish.yml does") runs the same invocation (output path excepted) but cannot catch this class: there `UV_PYTHON` matches the matrix-synced venv, so the bare command passes. This is the defect class feat-325 (issue #325) and feat-327 (issue #327) fixed for the local hooks and repository commands, and the one the release SOP's 2026-12-23 Updates entry fixed in `scripts/release.sh precheck`. GitHub issue #345 tracks it; the fix serves the next release.

### Requirements

- REQ-001: The SPDX step of `.github/workflows/publish.yml` invokes the tool through `uv run --frozen --all-extras reuse spdx ...`, so the `test` extra is installed by the call itself and the step succeeds regardless of an interpreter-pin mismatch between the job's venv and `.python-version`.
- REQ-002: The smoke step of `.github/workflows/ci.yml` carries the same `reuse spdx` invocation — identical up to the output-path argument, which differs by design (`-o "$out"` against the `dist/` path), so the "keep the two commands identical" rule stays true for the parts that must be identical — and also gains `--all-extras`.
- REQ-003: A guard test pins both commands: the two `reuse spdx` invocations are identical up to (not including) the `-o` output-path argument, and each carries `--all-extras`. The extraction anchors on the invocation lines (`uv run ... reuse spdx ...`), so the `::error::` echo line in ci.yml's `run` block — which mentions `reuse spdx` but is not an invocation — is not picked up. The smoke step alone cannot catch drift in this class (its `UV_PYTHON` pin masks the venv-recreation hazard), so the pin is static.
- REQ-004: The fix is verified under the release-job conditions, as an explicit sequence with `UV_PYTHON` unset throughout: (1) sync a 3.11 venv with all extras; (2) the bare command fails with `Failed to spawn: reuse` — uv recreates the venv on `.python-version`'s 3.14, base+dev only, which is the release-job failure reproduced; (3) the fixed command exits 0 on that same 3.14 venv and writes a listing that passes the smoke assertion (`FileName: ./README.md`) — the fix's property is that it works whatever venv state uv lands on; (4) the worktree's `.venv` is restored afterwards (`uv sync --frozen --all-extras`).
- REQ-005: The pull request adds a `Fixed` entry for the defect to the `[Unreleased]` section of `CHANGELOG.md`.
- REQ-006: The quality gate (the full local suite via pre-commit) is green on the branch, the pull request merges into `dev`, and issue #345 closes.

### Acceptance Criteria

- [ ] ACC-001: `grep -nE 'uv run .*reuse spdx' .github/workflows/publish.yml .github/workflows/ci.yml` shows exactly the two commands, each now `uv run --frozen --all-extras reuse spdx ...` (the grep anchors on the invocation, so ci.yml's `::error::` echo line — which mentions `reuse spdx` but is not a command — does not match), and the guard test of REQ-003 passes.
- [ ] ACC-002: The local reproduction of REQ-004 is recorded in the Progress updates (before: `Failed to spawn: reuse`; after: exit 0 with a passing smoke assertion).
- [ ] ACC-003: The `[Unreleased]` section of `CHANGELOG.md` carries the `Fixed` entry of REQ-005.
- [ ] ACC-004: The full quality gate is green on the branch; the pull request merges into `dev`; issue #345 is closed.

### Scope

#### Included

- The two `reuse spdx` commands: `.github/workflows/publish.yml` (the "Generate the SPDX listing (feat-318)" step of the `create-github-release` job) and `.github/workflows/ci.yml` (the "Generate the SPDX listing as publish.yml does (feat-318)" smoke step), each gaining `--all-extras`; the "keep the two commands identical" comments stay true of the invocation prefix (the `-o` output targets differ by design) and are unchanged.
- The guard test pinning the identity of the two invocations up to their `-o` argument and the presence of `--all-extras` in each (new focused test file, in the style of `tests/test_ci_workflow_pins.py`); the new `.py` file carries the two-line SPDX header (`license-headers` hook) and `docs/GENERATED.md` is regenerated (`specmgr docs`) in the same commit, so the test-file count is not stale (`specmgr-docs-test-count` hook).
- The `Fixed` entry in `CHANGELOG.md`'s `[Unreleased]` section.
- The local reproduction run of REQ-004 as recorded evidence.

#### Explicitly Out Of Scope

- Hardening the other bare `uv run` calls in ci.yml that invoke extra tools (`ruff`, `pylint`, `vulture`, `reuse lint`, `pytest`): they are protected by the `UV_PYTHON` pin `setup-uv` exports for the matrix jobs; hardening them is a separate decision (see Decisions Made).
- Adding an interpreter pin (`UV_PYTHON` or `--python "3.11"`) to publish.yml's steps: unnecessary once both commands carry `--all-extras` (the fix removes the pin dependency instead); noted as the considered alternative.
- The v0.41.0 release mechanics and its failed publication run: the release is complete (manual completion under the SOP), and the red run stays as history.
- Re-running the failed publish job on the v0.41.0 tag: a re-run uses the workflow file of the tag's commit (`d45a9135`), which contains the broken command, and the SOP forbids re-tagging.
- `scripts/release.sh`: its `precheck` already runs `reuse lint` with `--all-extras` (the SOP's 2026-12-23 Updates entry).

### Dependencies

#### Depends On

- None (the defect is merged on `dev`; the fix branches from `origin/dev`).

#### Blocks

- A healthy next release: its "Make GitHub Release" job needs the fixed workflow file.

### Design Notes

Mechanism of the failure, for the record: `uv run` selects its interpreter in the order `--python` flag, `UV_PYTHON`, `.python-version`, `requires-python`; when the existing `.venv` does not match the selection, uv removes it and recreates it with exactly the requested dependency set — the base dependencies plus the PEP 735 `dev` dependency group when the project defines one; this project defines none (its `dev` is an *extra*, installed only on request), so the default set here is base only (the reproduction's 13 packages, no `reuse`), extras only when `--all-extras` (or `--extra`) is given. In ci.yml every matrix job pins `UV_PYTHON` (via `setup-uv`'s `python-version:` input), the venv is synced on the same matrix version with `--all-extras`, so the venv always matches and survives with its extras. In publish.yml's release job nothing pins the interpreter, so `uv run` fell back to `.python-version` = `3.14` (feat-338) against a 3.11 venv and recreated it without the `test` extra. With `--all-extras` on the command itself, the recreated (or reused) venv always carries `reuse`, whatever interpreter uv picks — the feat-325/327 rule applied to the workflows.

Guard-test shape: read both workflow YAML files, extract the `reuse spdx` invocation lines from the two steps' `run` blocks — anchored on the `uv run` lines, so ci.yml's `::error::` echo line (which mentions the command but is not an invocation) is skipped — strip each line's `-o ...` argument, and assert (a) the two remaining prefixes are identical and (b) each full line contains `--all-extras`; the test fails with the file and line it rejected. The `-o` targets differ by design (`dist/biz-dfch-specmgr-${VERSION#v}.spdx` against `"$out"`), so identity is compared up to that argument only. `tests/test_ci_workflow_pins.py` is the precedent for pinning workflow content from Python tests.

Reproduction sequence: exactly the four steps of REQ-004; the venv transition between them is part of the demonstration — step (2) leaves the venv recreated on 3.14, and step (3) must exit 0 on it, which is the fix's venv-state independence — and step (4) restores the worktree's `.venv` for the quality gate.

### Related Decisions

- FEAT feat-318-reuse (DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c) — introduced the SPDX steps and the `reuse spdx` command.
- FEAT feat-325-hooks-all-extras (GitHub issue #325) and FEAT feat-327-all-extras-followups (GitHub issue #327) — the `--all-extras` rule for hooks and repository commands this fix extends to the workflows.
- The release SOP's 2026-12-23 Updates entry ("`reuse lint` runs with `--all-extras`") — the same defect fixed in `scripts/release.sh precheck`.

### Task List

#### Phase 100: Fix and Guard

- [x] Task 100.100: Add `--all-extras` to the SPDX step's command in `.github/workflows/publish.yml`.
- [x] Task 100.110: Mirror the same invocation (output path excepted, with `--all-extras`) in the smoke step of `.github/workflows/ci.yml`.
- [x] Task 100.120: Add the guard test pinning the identity of the two `reuse spdx` invocations up to their `-o` argument and the presence of `--all-extras` in each; the new test file carries the two-line SPDX header, and `docs/GENERATED.md` is regenerated (`specmgr docs`) in the same commit.
- [x] Task 100.130: Run the local reproduction under the release-job conditions as the REQ-004 sequence (3.11 venv with all extras, `UV_PYTHON` unset): record the bare command's `Failed to spawn: reuse`, the fixed command's exit 0 plus the passing smoke assertion, and the venv restore, in the Progress updates.
- [x] Task 100.140: Add the `Fixed` entry to the `[Unreleased]` section of `CHANGELOG.md`.
- [x] Task 100.150: Run the quality gate (the full local suite via pre-commit), open the pull request into `dev`, and close issue #345. (Completed at closeout: the gate ran green on the branch; PR #346 opened and merged to `dev` as `c49d49fb`; issue #345 closed on merge.)

## Progress

### Current Status

**As of 2026-12-27**: Phase 100 complete and gate-green (the implementation, the REQ-004 reproduction evidence and the full quality gate are recorded in the Updates entries below), the post-implementation feat-reviewer pass exited clean (no Errors, Gaps, or Discrepancies; its one Improvement, I1, applied in commit `6817c450`), and the feature closed out to `done` — the status was set at the review-loop exit, before the merge, per the orchestrator protocol. PR #346 was merged to `dev` on 2026-12-27 (squash commit `c49d49fb`), and GitHub issue #345 closed on merge. The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the release window since `v0.41.0` (the branch was named exactly like the folder id, so the gate attributes the delivery, and `status: done` satisfies it); nothing remains in this feature.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-27 13:20:42.000Z - Closeout: PR #346 merged to dev, status done (set pre-merge), issue #345 closed

PR #346 was merged to `dev` on 2026-12-27 (merged_at 2026-12-27T13:18:55Z) as squash commit `c49d49fb6f85b7d657a0aa1d78e0a99244e82ad9`; the squash tree is byte-identical to the branch head `6817c450` (empty `git diff 6817c450 c49d49fb --stat`), and `dev` carries `c49d49fb` at its tip. GitHub issue #345 closed on merge (`state_reason: completed`) via the PR body's `Closes #345`. The frontmatter `status` was already `done` — set at the review-loop exit (the feat-reviewer report carried no Errors, Gaps, or Discrepancies) before the merge, per the orchestrator protocol — so no status transition accompanies this bookkeeping. The branch was named exactly like the folder id (`feat-345-publish-spdx-all-extras`), so the release precheck attributes the delivery to this folder and the closeout gate is satisfied. Task 100.150 ticked at closeout (its quality-gate, PR and issue-closure clauses all complete). Nothing remains in this feature.

#### 2026-12-27 11:00:12.808Z - Applied review improvement I1 (venv-recreation wording)

Post-review improvement I1 was applied: the Design Notes paragraph and the `CHANGELOG.md` `Fixed` entry now say the recreated venv was base-only (the project defines no PEP 735 `dev` group; its `dev` is an extra that uv does not install by default), removing the misreading that the `dev` extra was present; no code change.

#### 2026-12-27 10:42:43.219Z - Phase 100 implemented: `--all-extras` on both SPDX commands, guarded and reproduced

Tasks 100.100-100.140 done (100.150's quality-gate part ran; its PR/issue clauses stay with the orchestrator per the phase instruction — no push, no PR, no issue edit). Changed: `.github/workflows/publish.yml` (the "Generate the SPDX listing (feat-318)" step, line 138) and `.github/workflows/ci.yml` (the smoke step, line 113) each gained `--all-extras`; new guard test `tests/test_spdx_workflow_pins.py` (two-line SPDX header) pins the two invocations as identical up to their `-o` argument and each carrying `--all-extras`, anchored on the `uv run` lines so ci.yml's `::error::` echo line is skipped, failures naming file and line; `CHANGELOG.md`'s `[Unreleased]` gained the `Fixed` entry; `docs/GENERATED.md` regenerated (test files 596 -> 597, `docs/api/` unchanged — no `src/` change). ACC-001's grep shows exactly the two commands, each `uv run --frozen --all-extras reuse spdx ...`.

The REQ-004 reproduction (ACC-002), `UV_PYTHON` unset throughout, in the worktree:

1. `uv sync --frozen --python 3.11 --all-extras` — exit 0; `.venv` on Python 3.11.15 with all extras.
2. Bare command `uv run --frozen reuse spdx --creator-person "Ronald Rink" --creator-organization "d-fens GmbH" -o /tmp/opencode/spdx-before.spdx` — exit 2, the release-job failure reproduced verbatim:

   ```text
   Using CPython 3.14.11
   Removed virtual environment at: .venv
   Creating virtual environment at: .venv
   Installed 13 packages in 11ms
   error: Failed to spawn: reuse
     cause: No such file or directory (os error 2)
   ```

   No listing written (`/tmp/opencode/spdx-before.spdx` does not exist); `.venv` now on 3.14.11, base+dev only.
3. Fixed command `uv run --frozen --all-extras reuse spdx ... -o /tmp/opencode/spdx-after.spdx` on that same 3.14.11 venv — `Installed 104 packages in 48ms`, exit 0; the smoke assertion `grep -q '^FileName: ./README.md$' /tmp/opencode/spdx-after.spdx` exits 0 (listing: 3671 files) — the fix's venv-state independence.
4. `uv sync --frozen --all-extras` — exit 0; `.venv` restored on Python 3.14.11 with all extras (`reuse` importable).

Guard-test negative checks (scratch copies, the real files untouched): a copy of ci.yml without `--all-extras` fails the all-extras test, and a copy with a drifted `--creator-organization` fails the identity test, both naming `file:line`.

Quality gate on the restored venv, all green: `ruff format --check` (2749 files already formatted), `ruff check` (All checks passed!), `vulture src/ whitelist.py --min-confidence 60` (exit 0), `reuse lint` (3671/3671 compliant), `python scripts/check_notice.py` (exit 0), `pytest -n auto --cov=src --cov-report=` (8487 passed, 18 skipped, including the two new guard tests), `specmgr lint` on this README, `specmgr docs` drift check (only `docs/GENERATED.md` differs).

#### 2026-12-27 10:32:45.000Z - Refined per the feat-refiner report

The plan was refined against the `feat-refiner` report (117-node transitive graph walk; this plan's only direct reference, DEC c7fd27ef, resolves; no cycle involves this plan): the guard-test pin is redefined as identity up to the `-o` argument — the two invocations' output targets differ by design, so the old "identical lines" wording could never pass (E1, D1) — and both it and ACC-001's grep now anchor on the invocation lines, skipping ci.yml's `::error::` echo (I3). The new test file's per-commit obligations are named: two-line SPDX header and the `docs/GENERATED.md` test-count regeneration in the same commit (G1). The reproduction is specified as an explicit four-step sequence, including the venv transition and the final `.venv` restore (G2). The Overview's pinning claim is narrowed to "no uv-level pin" (I1), the FEAT precedents are tagged for traceability (I4), and the evidence citation names the job key and display name. Refinement I2 was checked and rejected: the job's display name is "Make GitHub Release" (the `create-github-release` job's `name:` key), so the original citation was correct. The walk also found 7 unresolved references deep in the transitive closure (e.g. `feat-999-*` walkthrough placeholders, bare `feat-42`/`feat-43`, two stale `tsk` ids, `sop 81d73e92`) — pre-existing, none cited by this plan; left untouched, a separate chore if wanted (D2).

#### 2026-12-27 08:43:24.000Z - Created

The v0.41.0 release exposed the defect: the publication run's "Make GitHub Release" job failed at "Generate the SPDX listing (feat-318)" with `error: Failed to spawn: reuse` (run https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/52077562138), because the step's `uv run --frozen reuse spdx ...` lacks `--all-extras` and the release job's `uv run` has no interpreter pin, so uv recreated the 3.11 venv on `.python-version`'s 3.14 without the `test` extra. The release itself was completed manually under the SOP (the GitHub Release exists with the sdist, the wheel and the SPDX listing: https://github.com/dfch/biz.dfch.SpecMgr/releases/tag/v0.41.0); this feature carries the workflow fix for the next release. Issue #345 filed; worktree and plan created.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-27 08:43:24.000Z - Scope: the SPDX command pair only

The fix touches exactly the two `reuse spdx` commands (publish.yml plus its identical ci.yml smoke copy), because that pair is what failed and what the "keep the two commands identical" rule couples. The other bare `uv run` calls in ci.yml that invoke extra tools (ruff, pylint, vulture, `reuse lint`, pytest) are protected by the `UV_PYTHON` pin `setup-uv` exports for the matrix jobs; hardening them with `--all-extras` too is a separate decision, deliberately deferred. Pinning the interpreter in publish.yml instead was considered and rejected: `--all-extras` removes the dependency on the pin, matches the feat-325/327 rule, and keeps both commands byte-identical. A static guard test is in scope because the existing smoke step cannot catch this drift class (its `UV_PYTHON` pin masks the venv-recreation hazard).

### Related PRs / Commits

- GitHub issue #345 (this feature's tracking issue).
- PR #346 (squash-merged to `dev` as `c49d49fb` on 2026-12-27; closes issue #345).
- Branch and worktree `feat-345-publish-spdx-all-extras`, from `origin/dev` (`d45a9135`).

### More Information

Evidence: the failed publication run https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/52077562138 (job `create-github-release`, display name "Make GitHub Release", step "Generate the SPDX listing (feat-318)"); the completed release https://github.com/dfch/biz.dfch.SpecMgr/releases/tag/v0.41.0 (manual completion under the release SOP); the green dev CI run of the release commit https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/52072525973. The first release cut after this fix records its "Make GitHub Release" verdict in the Progress updates as the follow-up acceptance.
