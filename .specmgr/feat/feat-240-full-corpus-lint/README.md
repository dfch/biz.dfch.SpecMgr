---
classification: null
created: '2026-12-12T10:03:46.365+01:00'
id: feat-240-full-corpus-lint
status: planning
type: feat
updated: '2026-12-12T10:03:46.365+01:00'
version: 1.0.0
---

# Feature: Full-corpus specmgr lint on dev (CI on push, dev-only pre-push hook)

## Plan

### Overview

feat-218 made `specmgr lint` the parseability gate for spec artifacts, at change scope only: the pre-commit hook lints the staged artifacts, and the CI pull-request step lints the artifacts changed against the base branch. The full sweep, `specmgr lint --all`, is CLI-only. So a schema or parser change under `src/` can break documents nobody touched without failing any gate. Issue #240 owns that limitation and proposed a nightly workflow.

This feature closes the gap without a nightly run. The full sweep runs on every push to `dev`, in CI and in a local pre-push hook that is active only for `dev`. A nightly run was rejected because it finds a defect up to a day late, after more commits, and without naming the commit that caused it. A push-triggered run checks every change that reaches `dev`, because on `dev` documents and parser code change only through pushes (squash merges on github.com included).

A release needs no change of its own. `scripts/release.sh` already waits for the "Lint and Test" run on the pushed `dev` commit to pass before it opens the pull request to `main` (`wait_for_dev_ci` in `stage_commit_push`, and `stage_precheck` requires the latest dev push run to be green). When the sweep is a job of that workflow, a broken document cannot reach `main`.

Measured on 2026-12-12 on the primary dev machine: `specmgr lint --all` over the current tree takes 3 min 42 s wall time (193 documents, `linted=193 failed=0 skipped=0 layout=0`, about 140 MB peak memory).

### Requirements

- REQ-001: When a commit is pushed to `dev`, the CI workflow "Lint and Test" shall run `specmgr lint --all` over the whole repository tree in a separate job, pinned to Python 3.13.13, with `uv sync --frozen --all-extras`.
- REQ-002: The CI full-sweep job shall not run for pull requests, for pushes to any branch other than `dev`, or for tags.
- REQ-003: The CI workflow shall also accept a manual trigger (`workflow_dispatch`), and the full-sweep job shall run for a manual trigger on any branch, so the job can be verified before merge.
- REQ-004: The CI full-sweep job shall fail with the command's own report when a document fails to parse or violates the layout (exit 1 or 2), and when the sweep finds no document at all (exit 2).
- REQ-005: When a push to `dev` is made from a local clone with the hooks installed, a pre-push hook shall run `specmgr lint --all` and block the push when the command exits non-zero.
- REQ-006: The pre-push hook shall do nothing and exit 0 when the pushed remote branch is not `dev`.
- REQ-007: Every pre-existing pre-commit hook shall keep running at the pre-commit stage only; no pre-existing hook shall start to run at the pre-push stage.
- REQ-008: `uv run --frozen pre-commit install` shall install both the pre-commit and the pre-push hook, with no extra flag.
- REQ-009: The full sweep shall stay out of the pre-commit stage and out of the CI pull-request step; the feat-218 REQ-011 pin shall be amended to allow a sweep only in the dev-gated CI job and the pre-push hook, and to fail on a sweep anywhere else.
- REQ-010: AGENTS.md, CHANGELOG.md and DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73 shall describe the dev-only full sweep, and shall no longer describe a nightly sweep as the remaining work.

### Acceptance Criteria

- [ ] ACC-001: `.github/workflows/ci.yml` has a `lint-corpus` job whose `if:` admits exactly `push` to `refs/heads/dev` and `workflow_dispatch`, and whose step runs `specmgr lint --all` on Python 3.13.13 (REQ-001, REQ-002, REQ-003).
- [ ] ACC-002: A manual run of the workflow on the feature branch runs the `lint-corpus` job, which ends green with a `summary: linted=N failed=0` line; the pull-request run of the same branch shows the job as skipped (REQ-002, REQ-003).
- [ ] ACC-003: With one document made unparseable on a scratch commit (never pushed to `dev`), a local `specmgr lint --all` exits 1 with the document's path and repair pointer; the CI job step is the same command, so its exit code is the job result (REQ-004).
- [ ] ACC-004: `.pre-commit-config.yaml` declares `default_install_hook_types: [pre-commit, pre-push]` and `default_stages: [pre-commit]`, and a `specmgr-lint-corpus` hook with `stages: [pre-push]`, `always_run: true` and `pass_filenames: false` (REQ-005, REQ-007, REQ-008).
- [ ] ACC-005: A local walkthrough with the pre-push hook installed: a push of a non-`dev` branch skips the sweep (exit 0, no lint output); a push to `dev` runs it (tested with `git push --dry-run` or a local bare remote, never a real push to `origin/dev`) (REQ-005, REQ-006).
- [ ] ACC-006: The amended REQ-011 pin passes on the new configuration and fails when a sweep invocation is added to the pull-request step, to any pre-commit-stage hook, or to any file under `tests/` (REQ-009).
- [ ] ACC-007: AGENTS.md and CHANGELOG.md `[Unreleased]` describe the dev-only sweep; DEC 9c687bb1 carries a dated Updates entry; `grep -i nightly AGENTS.md` finds no remaining "nightly sweep is the remaining work" statement (REQ-010).
- [ ] ACC-008: The quality gates pass: `ruff format --check`, `ruff check`, `vulture`, `pytest -n auto`, `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` byte-stable.

### Scope

#### Included

- A new `lint-corpus` job in `.github/workflows/ci.yml` and a `workflow_dispatch` trigger for the workflow.
- A dev-only `specmgr-lint-corpus` pre-push hook in `.pre-commit-config.yaml`, plus `default_stages` and `default_install_hook_types`.
- The amended feat-218 REQ-011 pin in `tests/commands/test_lint.py` and new structural pins for the job and the hook.
- AGENTS.md, CHANGELOG.md, DEC 9c687bb1 Updates entry; the README developer setup if it names the hook installation.
- Closing issue #240 with the merge.

#### Explicitly Out Of Scope

- A nightly (`schedule`) workflow: rejected, see Overview and Decisions Made.
- Running the full sweep on pull requests into `dev`: that is every pull request, and the change-scoped step already lints the changed artifacts.
- Changes to `scripts/release.sh`: the release is already gated by the dev CI run (see Overview).
- Making the sweep faster: tracked by GitHub issue #289 (structural parser fix).
- Decoupling `specmgr lint` from the `mcp` extra: issue #238.

### Dependencies

#### Depends On

- feat-218-in-tree-spec-artifact-parseability-gate: the `specmgr lint` command and its `--all` sweep.

#### Blocks

- None.

### Design Notes

CI job sketch (the step mirrors the docs-drift steps' pinned Python):

```yaml
  lint-corpus:
    if: (github.event_name == 'push' && github.ref == 'refs/heads/dev') || github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
    - checkout, setup-uv (pinned SHAs as in the build job), python 3.13.13
    - run: uv sync --frozen --python 3.13.13 --all-extras
    - run: uv run --frozen --all-extras --python 3.13.13 specmgr lint --all
```

It is a separate job, so it runs in parallel with the `build` matrix and adds no wall time. It is part of the "Lint and Test" workflow, so `release.sh` gates on it through the existing run lookups (`CI_WORKFLOW="Lint and Test"`, event `push`). A `workflow_dispatch` run has event `workflow_dispatch`, so it never satisfies or blocks the release lookup. The workflow's `concurrency` group with `cancel-in-progress` cancels an older dev run when a newer push arrives; the newest commit is always checked.

Pre-push hook sketch:

```yaml
default_install_hook_types: [pre-commit, pre-push]
default_stages: [pre-commit]
...
      - id: specmgr-lint-corpus
        name: specmgr lint (full corpus, dev only)
        entry: bash -c '[ "${PRE_COMMIT_REMOTE_BRANCH:-}" = "refs/heads/dev" ] || exit 0; exec uv run --frozen --all-extras specmgr lint --all'
        language: system
        stages: [pre-push]
        pass_filenames: false
        always_run: true
```

- The branch test uses `PRE_COMMIT_REMOTE_BRANCH`, which pre-commit sets at the pre-push stage to the pushed remote ref. The pushed branch is what matters, not the checked-out branch (`git push origin HEAD:dev` from a worktree is a push to `dev`).
- `default_stages: [pre-commit]` is required: a hook without `stages` runs at every installed stage, so without it every existing hook (the full pytest run included) would also run on push.
- The hooks directory is shared by every worktree of the clone. The pre-push hook is therefore installed for all worktrees, and the branch test makes it a no-op for every push except one to `dev`.
- Existing clones must run `uv run --frozen pre-commit install` once again to get the pre-push hook. This goes into the CHANGELOG entry.

REQ-011 pin amendment: the scan of `tests/commands/test_lint.py` (`TestLintNoSweepOnCommitPath`) stays continuation-aware and word-boundary based. It is changed from "no sweep anywhere in the hook config and CI file" to a structural check: read `.pre-commit-config.yaml` and `ci.yml` as YAML; a sweep invocation is allowed only in the `entry` of a hook whose `stages` is exactly `[pre-push]` and whose entry carries the `refs/heads/dev` test, and only in a step of the `lint-corpus` job whose `if:` is the dev-push/dispatch condition. Everywhere else (every other hook, the `build` job and its pull-request step, every file under `tests/`) a sweep remains a violation.

### Related Decisions

- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: Enforce doc generation/lint/tests locally via pre-commit hook, not just CI. This feature adds the pre-push stage and a dev-only CI job; an Updates entry records it.
- feat-218-in-tree-spec-artifact-parseability-gate: REQ-011 (sweep kept off the commit path) is amended, not reversed: the sweep stays off the pre-commit stage and the pull-request step.

### Task List

#### Phase 100: CI full-sweep job

- [ ] Task 100.100: Add `workflow_dispatch` to the triggers of `.github/workflows/ci.yml`.
- [ ] Task 100.110: Add the `lint-corpus` job (separate job, pinned action SHAs as in `build`, Python 3.13.13, the dev-push/dispatch `if:`), with a comment that names this feature and the release gating.
- [ ] Task 100.120: Confirm that a `workflow_dispatch` run does not change what `release.sh` `latest_dev_run_tsv`/`wait_for_dev_ci` select (event filter `push`); record the result in Decisions Made.

#### Phase 110: Dev-only pre-push hook

- [ ] Task 110.100: Add `default_install_hook_types: [pre-commit, pre-push]` and `default_stages: [pre-commit]` to `.pre-commit-config.yaml`.
- [ ] Task 110.110: Add the `specmgr-lint-corpus` hook (`stages: [pre-push]`, `always_run`, `pass_filenames: false`, the `PRE_COMMIT_REMOTE_BRANCH` test), with a description in the house style.
- [ ] Task 110.120: Verify that every pre-existing hook still runs only at the pre-commit stage (`pre-commit run --hook-stage pre-push --all-files` runs only the new hook).
- [ ] Task 110.130: Local walkthrough for ACC-005 (non-`dev` push skips; `dev` push runs), against a local bare remote, never `origin/dev`; record it in Updates.

#### Phase 120: Pins

- [ ] Task 120.100: Amend `TestLintNoSweepOnCommitPath` per Design Notes (structural allow-list for the dev-gated job and the pre-push hook only; everything else a violation).
- [ ] Task 120.110: Add negative pins: a sweep added to the pull-request step, to a pre-commit-stage hook, or to a test file fails the check (built in-memory, never written to the tracked files).
- [ ] Task 120.120: Add structural pins for ACC-001 and ACC-004 (the job's `if:` and command; the hook's `stages`, `always_run`, `pass_filenames`, branch test; `default_stages`; `default_install_hook_types`).
- [ ] Task 120.130: Check existing pins over `.pre-commit-config.yaml` (hook order, harness-bundle hook ordering, the `pytest`/`coverage-badge` last-two rule) and re-anchor them if the new hook or top-level keys affect them.

#### Phase 130: Documentation

- [ ] Task 130.100: AGENTS.md: rewrite the first "Still genuinely missing" bullet (gap closed by the dev-only sweep), the `specmgr lint` CLI bullet's "Accepted limitation" sentence and its "NO hook/CI/test file invokes a sweep" statement, and the pre-commit paragraph (the pre-push stage, the reinstall).
- [ ] Task 130.110: CHANGELOG.md `[Unreleased]`: a `### Changed` entry (CI job, pre-push hook, rerun `pre-commit install` once).
- [ ] Task 130.120: README.md: update the developer setup if it describes the hook installation.
- [ ] Task 130.130: DEC 9c687bb1: add a dated Updates entry via the generic `update` tool.

#### Phase 140: Verification and close-out

- [ ] Task 140.100: Full local quality gate (ACC-008) and `specmgr lint --all` green.
- [ ] Task 140.110: Push the branch, open the pull request (closes #240), run the workflow manually on the branch, and record ACC-002 (job green on dispatch, skipped on the pull-request run).
- [ ] Task 140.120: After merge: confirm the first push-to-`dev` run includes a green `lint-corpus` job; close out this plan to `done`.

## Progress

### Current Status

**As of 2026-12-12**: Plan written; no implementation yet. Worktree `feat-240-full-corpus-lint` created from `origin/dev` at `484d3938` (v0.40.0). Issue #240 carries a short rescoping comment that points here.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-12 09:02:54.319Z - Created

Plan created from the 2026-12-12 discussion. The owner decided against a nightly run in favor of a push-to-`dev` CI job and a dev-only pre-push hook. A release precheck step was proposed and then dropped from scope once `release.sh` turned out to gate on the dev CI run already.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-12 09:02:54.319Z - No release.sh change

The release is already gated: `stage_commit_push` waits through `wait_for_dev_ci` for the "Lint and Test" push run on the bump commit to pass, and `stage_precheck` requires the latest dev push run to be green. A `lint-corpus` job in that workflow is therefore part of the release gate. A separate `specmgr lint --all` in `release.sh` would only repeat the same 4-minute check.

#### 2026-12-12 09:02:54.319Z - Pre-push stage, not pre-commit, for the local hook

Owner decision. The sweep takes about 4 minutes, so it runs once per push to `dev`, not on every release-bump or close-out commit.

#### 2026-12-12 09:02:54.319Z - No nightly run

Owner decision. A nightly-only run finds a defect up to a day late and without the causing commit. A push-triggered run checks every change on `dev`, so a nightly run would only repeat a check of an unchanged tree (dependencies are pinned by `uv --frozen`, the job pins Python 3.13.13).

### Related PRs / Commits

- Issue #240: https://github.com/dfch/biz.dfch.SpecMgr/issues/240 (rescoping comment 2026-12-12).
- Issue #218 / feat-218-in-tree-spec-artifact-parseability-gate (the `specmgr lint` command).
