---
created: '2026-12-27T08:43:24.000Z'
id: feat-345-publish-spdx-all-extras
status: planning
type: feat
updated: '2026-12-27T08:43:24.000Z'
version: 1.0.0
---

# Feature: The SPDX Steps in publish.yml and ci.yml Run `reuse` with `--all-extras`

## Plan

### Overview

The v0.41.0 release (2026-12-27) was the first-ever execution of the "Generate the SPDX listing (feat-318)" step it triggered, and that step failed. The `create-github-release` job of `.github/workflows/publish.yml` runs `uv run --frozen reuse spdx ...` without `--all-extras`, while `reuse` lives in the `test` extra. The release job syncs its venv with `uv sync --frozen --all-extras --python "3.11"`, but the step's `uv run` carries no interpreter pin (ci.yml's matrix jobs export `UV_PYTHON` through `setup-uv`'s `python-version:` input; publish.yml has none), so `uv run` fell back to the repository's `.python-version` (`3.14` since feat-338), found the 3.11 venv mismatched, removed and recreated it with base+dev dependencies only — `reuse` was gone: `error: Failed to spawn: reuse`, the job failed, and the workflow never created the v0.41.0 GitHub Release. The release was completed manually under the SOP (the release exists with the sdist, the wheel and the SPDX listing; TestPyPI, PyPI and the MCP Registry publications were green). The ci.yml smoke step ("Generate the SPDX listing as publish.yml does") runs the identical command but cannot catch this class: there `UV_PYTHON` matches the matrix-synced venv, so the bare command passes. This is the defect class feat-325 (issue #325) and feat-327 (issue #327) fixed for the local hooks and repository commands, and the one the release SOP's 2026-12-23 Updates entry fixed in `scripts/release.sh precheck`. GitHub issue #345 tracks it; the fix serves the next release.

### Requirements

- REQ-001: The SPDX step of `.github/workflows/publish.yml` invokes the tool through `uv run --frozen --all-extras reuse spdx ...`, so the `test` extra is installed by the call itself and the step succeeds regardless of an interpreter-pin mismatch between the job's venv and `.python-version`.
- REQ-002: The smoke step of `.github/workflows/ci.yml` carries the byte-identical command (the "keep the two commands identical" rule both files state), i.e. also with `--all-extras`.
- REQ-003: A guard test pins both commands: the two `reuse spdx` invocations are identical to each other and both carry `--all-extras`. The smoke step alone cannot catch drift in this class (its `UV_PYTHON` pin masks the venv-recreation hazard), so the pin is static.
- REQ-004: The fix is verified under the release-job conditions: a 3.11 venv with all extras and `UV_PYTHON` unset — the bare command fails with `Failed to spawn: reuse`, the fixed command exits 0 and writes a listing that passes the smoke assertion (`FileName: ./README.md`).
- REQ-005: The pull request adds a `Fixed` entry for the defect to the `[Unreleased]` section of `CHANGELOG.md`.
- REQ-006: The quality gate (the full local suite via pre-commit) is green on the branch, the pull request merges into `dev`, and issue #345 closes.

### Acceptance Criteria

- [ ] ACC-001: `grep -n 'reuse spdx' .github/workflows/publish.yml .github/workflows/ci.yml` shows both commands as `uv run --frozen --all-extras reuse spdx ...`, and the guard test of REQ-003 passes.
- [ ] ACC-002: The local reproduction of REQ-004 is recorded in the Progress updates (before: `Failed to spawn: reuse`; after: exit 0 with a passing smoke assertion).
- [ ] ACC-003: The `[Unreleased]` section of `CHANGELOG.md` carries the `Fixed` entry of REQ-005.
- [ ] ACC-004: The full quality gate is green on the branch; the pull request merges into `dev`; issue #345 is closed.

### Scope

#### Included

- The two `reuse spdx` commands: `.github/workflows/publish.yml` (the "Generate the SPDX listing (feat-318)" step of the `create-github-release` job) and `.github/workflows/ci.yml` (the "Generate the SPDX listing as publish.yml does (feat-318)" smoke step), each gaining `--all-extras`; the "keep the two commands identical" comments stay true and unchanged.
- The guard test pinning the identity of the two commands and the presence of `--all-extras` (new focused test file, in the style of `tests/test_ci_workflow_pins.py`).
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

Mechanism of the failure, for the record: `uv run` selects its interpreter in the order `--python` flag, `UV_PYTHON`, `.python-version`, `requires-python`; when the existing `.venv` does not match the selection, uv removes it and recreates it with exactly the requested dependency set — base plus the `dev` group by default, extras only when `--all-extras` (or `--extra`) is given. In ci.yml every matrix job pins `UV_PYTHON` (via `setup-uv`'s `python-version:` input), the venv is synced on the same matrix version with `--all-extras`, so the venv always matches and survives with its extras. In publish.yml's release job nothing pins the interpreter, so `uv run` fell back to `.python-version` = `3.14` (feat-338) against a 3.11 venv and recreated it without the `test` extra. With `--all-extras` on the command itself, the recreated (or reused) venv always carries `reuse`, whatever interpreter uv picks — the feat-325/327 rule applied to the workflows.

Guard-test shape: read both workflow YAML files, extract the `reuse spdx` invocation lines from the two steps' `run` blocks, and assert (a) the two lines are identical and (b) each contains `--all-extras`; the test fails with the file and line it rejected. `tests/test_ci_workflow_pins.py` is the precedent for pinning workflow content from Python tests.

### Related Decisions

- DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c (feat-318-reuse) — introduced the SPDX steps and the `reuse spdx` command.
- feat-325-hooks-all-extras (GitHub issue #325) and feat-327-all-extras-followups (GitHub issue #327) — the `--all-extras` rule for hooks and repository commands this fix extends to the workflows.
- The release SOP's 2026-12-23 Updates entry ("`reuse lint` runs with `--all-extras`") — the same defect fixed in `scripts/release.sh precheck`.

### Task List

#### Phase 100: Fix and Guard

- [ ] Task 100.100: Add `--all-extras` to the SPDX step's command in `.github/workflows/publish.yml`.
- [ ] Task 100.110: Mirror the identical command in the smoke step of `.github/workflows/ci.yml`.
- [ ] Task 100.120: Add the guard test pinning the identity of the two `reuse spdx` commands and the presence of `--all-extras` in each.
- [ ] Task 100.130: Run the local reproduction under the release-job conditions (3.11 venv with all extras, `UV_PYTHON` unset): record the bare command's `Failed to spawn: reuse` and the fixed command's exit 0 plus the passing smoke assertion in the Progress updates.
- [ ] Task 100.140: Add the `Fixed` entry to the `[Unreleased]` section of `CHANGELOG.md`.
- [ ] Task 100.150: Run the quality gate (the full local suite via pre-commit), open the pull request into `dev`, and close issue #345.

## Progress

### Current Status

**As of 2026-12-27**: Planned. GitHub issue #345 filed; worktree and branch `feat-345-publish-spdx-all-extras` created from `origin/dev` (`d45a9135`); plan drafted from the release-session diagnosis. Implementation not started.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-27 08:43:24.000Z - Created

The v0.41.0 release exposed the defect: the publication run's "Make GitHub Release" job failed at "Generate the SPDX listing (feat-318)" with `error: Failed to spawn: reuse` (run https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/52077562138), because the step's `uv run --frozen reuse spdx ...` lacks `--all-extras` and the release job's `uv run` has no interpreter pin, so uv recreated the 3.11 venv on `.python-version`'s 3.14 without the `test` extra. The release itself was completed manually under the SOP (the GitHub Release exists with the sdist, the wheel and the SPDX listing: https://github.com/dfch/biz.dfch.SpecMgr/releases/tag/v0.41.0); this feature carries the workflow fix for the next release. Issue #345 filed; worktree and plan created.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-27 08:43:24.000Z - Scope: the SPDX command pair only

The fix touches exactly the two `reuse spdx` commands (publish.yml plus its identical ci.yml smoke copy), because that pair is what failed and what the "keep the two commands identical" rule couples. The other bare `uv run` calls in ci.yml that invoke extra tools (ruff, pylint, vulture, `reuse lint`, pytest) are protected by the `UV_PYTHON` pin `setup-uv` exports for the matrix jobs; hardening them with `--all-extras` too is a separate decision, deliberately deferred. Pinning the interpreter in publish.yml instead was considered and rejected: `--all-extras` removes the dependency on the pin, matches the feat-325/327 rule, and keeps both commands byte-identical. A static guard test is in scope because the existing smoke step cannot catch this drift class (its `UV_PYTHON` pin masks the venv-recreation hazard).

### Related PRs / Commits

- GitHub issue #345 (this feature's tracking issue).
- Branch and worktree `feat-345-publish-spdx-all-extras`, from `origin/dev` (`d45a9135`).

### More Information

Evidence: the failed publication run https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/52077562138 (job "Make GitHub Release", step "Generate the SPDX listing (feat-318)"); the completed release https://github.com/dfch/biz.dfch.SpecMgr/releases/tag/v0.41.0 (manual completion under the release SOP); the green dev CI run of the release commit https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/52072525973. The first release cut after this fix records its "Make GitHub Release" verdict in the Progress updates as the follow-up acceptance.
