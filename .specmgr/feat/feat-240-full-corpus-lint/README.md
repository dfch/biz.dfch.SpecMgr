---
classification: null
created: '2026-12-12T10:03:46.365+01:00'
id: feat-240-full-corpus-lint
status: review
type: feat
updated: '2026-12-12T18:16:03.000+01:00'
version: 1.0.0
---

# Feature: Full-corpus specmgr lint on dev (CI on push, dev-only pre-push hook)

## Plan

### Overview

FEAT feat-218-in-tree-spec-artifact-parseability-gate made `specmgr lint` the parseability gate for spec artifacts, at change scope only: the pre-commit hook lints the staged artifacts, and the CI pull-request step lints the artifacts changed against the base branch. The full sweep, `specmgr lint --all`, is CLI-only. So a schema or parser change under `src/` can break documents nobody touched without failing any gate. Issue #240 owns that limitation and proposed a nightly workflow.

This feature closes the gap without a nightly run. The full sweep runs on every push to `dev`, in CI and in a local pre-push hook that is active only for `dev`. A nightly run was rejected because it finds a defect up to a day late, after more commits, and without naming the commit that caused it. A push-triggered run checks every change that reaches `dev`, because on `dev` documents and parser code change only through pushes (squash merges on github.com included). So that every push to `dev` gets its own complete run, this feature also stops CI from cancelling an older `dev` run when a newer push arrives.

A release is gated through CI: `scripts/release.sh` waits for the "Lint and Test" run on the pushed bump commit to pass before it opens the pull request to `main` (`wait_for_dev_ci` in `stage_commit_push`), and `stage_precheck` requires the latest dev push run to be green. When the sweep is a job of that workflow, a broken document cannot reach `main`. The one `release.sh` change is that its own push to `dev` skips the local pre-push sweep, so a release runs the sweep once (in CI), not twice.

Measured on 2026-12-12 on the primary dev machine: `specmgr lint --all` over the current tree takes 3 min 42 s wall time (193 documents, `linted=193 failed=0 skipped=0 layout=0`, about 140 MB peak memory).

### Requirements

- REQ-001: When a commit is pushed to `dev`, the CI workflow "Lint and Test" shall run `specmgr lint --all` over every registered domain's base directory (the sharded documents under `docs/` and the feature READMEs under `.specmgr/feat/`) in a separate job, pinned to Python 3.13.13, with `uv sync --frozen --all-extras`.
- REQ-002: The CI full-sweep job shall not run for pull requests, for pushes to any branch other than `dev`, or for tags.
- REQ-003: The CI workflow shall also accept a manual trigger (`workflow_dispatch`), and the full-sweep job shall run for a manual trigger on any branch, so the job can be verified before merge.
- REQ-004: The CI full-sweep job shall fail with the command's own report when a document fails to parse (exit 1), and when the sweep finds no document at all (exit 2). Layout violations are not in the sweep's reach (`--all` only enumerates correctly placed documents); they stay guarded by the `specmgr-lint` pre-commit hook, the CI pull-request step and `tests/test_repo_doc_layout.py`.
- REQ-005: When a push to `dev` is made from a local clone with the hooks installed, a pre-push hook shall run `specmgr lint --all` and block the push when the command exits non-zero.
- REQ-006: The pre-push hook shall do nothing and exit 0 when the pushed remote branch is not `dev`.
- REQ-007: The pre-push hook shall refuse (exit non-zero, with a message naming the fix) a push to `dev` of a commit other than the checked-out `HEAD`, because the sweep reads the working tree, not the pushed commit.
- REQ-008: The pre-push hook shall sweep the repository's own tree regardless of local configuration: it shall set `SPECMGR_DOCS_DIR=docs` and `SPECMGR_FEAT_DIR=.specmgr/feat` explicitly, so neither the environment nor a local `.env` can point the sweep elsewhere.
- REQ-009: Every pre-existing pre-commit hook shall keep running at the pre-commit stage only; no pre-existing hook shall start to run at the pre-push stage.
- REQ-010: `uv run --frozen pre-commit install` shall install both the pre-commit and the pre-push hook, with no extra flag.
- REQ-011: The CI workflow shall never cancel a run on `dev`, and a manual run shall never cancel a push run (or the reverse) on any branch.
- REQ-012: `scripts/release.sh` shall push its bump commit to `dev` with the pre-push sweep skipped (`SKIP=specmgr-corpus-sweep`); every other pre-push hook still runs.
- REQ-013: The full sweep shall stay out of the pre-commit stage, the CI pull-request step and the test suite; the feat-218 REQ-011 pin shall be amended to allow a sweep only in the dev-gated CI job and the pre-push hook, and to fail on a sweep anywhere else.
- REQ-014: AGENTS.md, README.md, CHANGELOG.md `[Unreleased]` and DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73 shall describe the dev-only full sweep, and AGENTS.md shall no longer describe a nightly sweep as remaining or follow-up work.

### Acceptance Criteria

- [x] ACC-001: `.github/workflows/ci.yml` has a `lint-corpus` job whose `if:` admits exactly `push` to `refs/heads/dev` and `workflow_dispatch`, with `timeout-minutes`, and whose step runs `specmgr lint --all` on Python 3.13.13 (REQ-001, REQ-002, REQ-003).
- [x] ACC-002: The workflow's concurrency group contains `github.event_name`, and `cancel-in-progress` is false for `refs/heads/dev` and true elsewhere (REQ-011).
- [x] ACC-003: A manual run of the workflow on the feature branch runs the `lint-corpus` job, which ends green with a `summary: linted=N failed=0` line; the pull-request run of the same branch shows the job as skipped, and `gh pr checks <n>` exits 0 once every other check has passed (REQ-002, REQ-003).
- [x] ACC-004: A manual run on a throw-away scratch branch with one unparseable document (never merged, deleted afterwards) ends with a red `lint-corpus` job whose log carries the document's path, its parse error and its repair pointer; the same commit locally gives `specmgr lint --all` exit 1 (REQ-004).
- [x] ACC-005: `.pre-commit-config.yaml` declares `minimum_pre_commit_version`, `default_install_hook_types: [pre-commit, pre-push]` and `default_stages: [pre-commit]`, and a `specmgr-corpus-sweep` hook (the last hook of the file) with `stages: [pre-push]`, `always_run: true` and `pass_filenames: false` (REQ-005, REQ-009, REQ-010).
- [x] ACC-006: A local walkthrough against a local bare remote (never `origin`): `uv run --frozen pre-commit install` reports that it installed `.git/hooks/pre-push`; a push of a non-`dev` branch skips the sweep; a push of `HEAD` to `dev` runs it; a push of another commit to `dev` is refused with the REQ-007 message; `SKIP=specmgr-corpus-sweep` skips it; a `.env` that points `SPECMGR_DOCS_DIR` elsewhere does not change what is swept (REQ-005 to REQ-008, REQ-010, REQ-012).
- [x] ACC-007: The amended REQ-011 pin passes on the new configuration and fails when a sweep invocation is added to the pull-request step, to any pre-commit-stage hook, or to any file under `tests/` (REQ-013).
- [x] ACC-008: A pin over `scripts/release.sh` asserts that the `stage_commit_push` push to `dev` carries `SKIP=specmgr-corpus-sweep` (REQ-012).
- [x] ACC-009: `grep -in nightly AGENTS.md` finds no statement that a nightly sweep is remaining or follow-up work; README.md, CHANGELOG.md `[Unreleased]` and DEC 9c687bb1 describe the dev-only sweep; the dated CHANGELOG release sections are unchanged (REQ-014).
- [x] ACC-010: The quality gates pass: `ruff format --check`, `ruff check`, `vulture`, `pytest -n auto`, `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` byte-stable.

### Scope

#### Included

- `.github/workflows/ci.yml`: a `workflow_dispatch` trigger, the `lint-corpus` job, and the concurrency change.
- `.pre-commit-config.yaml`: `minimum_pre_commit_version`, `default_stages`, `default_install_hook_types`, and the `specmgr-corpus-sweep` pre-push hook.
- `scripts/pre_push_dev_only.sh`: the generic guard the hook runs (dev-only, `HEAD`-only, no local configuration), followed by the sweep command named in the hook entry.
- `scripts/release.sh`: the `SKIP=specmgr-corpus-sweep` push.
- Tests: the amended REQ-011 pin, exact-id hook lookups in the existing pins, structural pins for the job, the hook, the guard script and the release push.
- AGENTS.md, README.md, CHANGELOG.md `[Unreleased]`, a dated Updates entry on DEC 9c687bb1.
- Closing issue #240 with the merge.

#### Explicitly Out Of Scope

- A nightly (`schedule`) workflow: rejected, see Overview and Decisions Made.
- Running the full sweep on pull requests into `dev`: that is every pull request, and the change-scoped step already lints the changed artifacts.
- Gating the `build` matrix and the `plantuml-parser` job away from manual runs: a manual run is rare and the extra cost (the normal CI duration) is accepted.
- Editing FEAT feat-218-in-tree-spec-artifact-parseability-gate: its README (status `done`) stays unchanged. Its REQ-011/ACC-014 are amended by this plan, the `TestLintNoSweepOnCommitPath` docstring and the DEC 9c687bb1 Updates entry, which point a later reader here.
- Making the sweep faster: GitHub issue #289 (structural parser fix).
- Decoupling `specmgr lint` from the `mcp` extra: issue #238.

### Dependencies

#### Depends On

- FEAT feat-218-in-tree-spec-artifact-parseability-gate: the `specmgr lint` command and its `--all` sweep.

#### Blocks

- None.

### Design Notes

CI job sketch, modelled on the `plantuml-parser` job (which already pins 3.13.13), with the same pinned action SHAs and the job-level `env` of the existing jobs:

```yaml
  lint-corpus:
    if: (github.event_name == 'push' && github.ref == 'refs/heads/dev') || github.event_name == 'workflow_dispatch'
    env:
      FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: true
    permissions:
      contents: read
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
    - checkout, setup-uv with python-version "3.13.13" (as in plantuml-parser)
    - run: uv sync --frozen --python 3.13.13 --all-extras
    - run: uv run --frozen --all-extras --python 3.13.13 specmgr lint --all
```

Concurrency (REQ-011):

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.event_name }}-${{ github.ref }}
  cancel-in-progress: ${{ github.ref != 'refs/heads/dev' }}
```

- With the event in the group, a manual run and a push run never share a group, so neither cancels the other (the refiner's E1: a manual run on `dev` could otherwise cancel the release bump's push run, and `wait_for_run`/`stage_precheck` stop on `cancelled`).
- Without cancellation on `dev`, every push to `dev` gets a complete run, so a defect is reported on the commit that caused it, and the release bump's run cannot be cancelled by a later push. Pull-request and feature-branch runs still cancel their older runs.
- The job is part of "Lint and Test", so `release.sh` gates on it through the existing lookups (workflow name, branch `dev`, event `push`). A manual run has event `workflow_dispatch` and is never selected by them. A skipped job counts as success for the workflow conclusion.
- Every pull-request run, the release pull request `dev`→`main` included, shows `lint-corpus` as skipped. `wait_for_pr_checks` relies on `gh pr checks` exiting 0 when every check passed; whether the installed gh (2.4.0) counts a skipped check as passed is verified on this feature's own pull request (Task 140.110).

Pre-push hook sketch (placed as the last hook of the file, after `specmgr-coverage-badge`; stage order makes the position irrelevant to the pre-commit stage):

```yaml
minimum_pre_commit_version: '3.2.0'
default_install_hook_types: [pre-commit, pre-push]
default_stages: [pre-commit]
...
      - id: specmgr-corpus-sweep
        name: specmgr full-corpus lint sweep (pre-push, dev only)
        entry: scripts/pre_push_dev_only.sh uv run --frozen --all-extras specmgr lint --all
        language: system
        stages: [pre-push]
        pass_filenames: false
        always_run: true
```

`scripts/pre_push_dev_only.sh` is a generic guard that runs its arguments only for a push of `HEAD` to `dev`:

1. If `PRE_COMMIT_REMOTE_BRANCH` is not `refs/heads/dev`, exit 0 without output.
2. If `PRE_COMMIT_TO_REF` is not `git rev-parse HEAD`, exit 1 with a message: the sweep reads the working tree, so check out the commit you push to `dev`, or bypass with `git push --no-verify` (REQ-007).
3. Otherwise `exec env SPECMGR_DOCS_DIR=docs SPECMGR_FEAT_DIR=.specmgr/feat "$@"` (REQ-008). `load_dotenv` never overrides a variable that is already set, so a local `.env` cannot redirect the sweep. Hooks run from the repository root, so the relative values resolve to the repository's own tree, the same tree CI sweeps by default. `SPECMGR_TESTS_NO_DOTENV` is deliberately not used: it is a test-only sentinel (feat-185-uc-diagrams Phase 145, amendment C), documented as never set outside test runs.

The sweep command stays in the hook entry, not in the script, so the REQ-011 pin sees and checks it.

- The id is `specmgr-corpus-sweep`, not `specmgr-lint-...`: existing pins find the `specmgr-lint` hook by prefix (`test_lint.py` `_hook_files_pattern` and the `id: specmgr-lint` presence assert, `test_harness_bundle.py`'s ordering test), and a second id with that prefix would break or weaken them. Task 120.130 switches them to exact-id matches anyway.
- `default_stages: [pre-commit]` is required: a hook without `stages` runs at every installed stage, so without it every existing hook (the full pytest run included) would also run on push. No existing hook declares `stages`. `minimum_pre_commit_version: '3.2.0'` because the stage names `pre-commit`/`pre-push` need pre-commit 3.2 or later (locked: 4.6.1).
- The hooks directory is shared by every worktree. The pre-push hook is therefore installed for all worktrees, and the branch test makes it a no-op for every push except one to `dev`.

Known limitations of the pre-push hook, documented in AGENTS.md; CI is the authoritative gate:

- pre-commit reads only the first pushed ref. A push of several refs (`git push origin feat-x dev`, `--all`, `--mirror`) is checked only when `dev` comes first; push `dev` on its own.
- A push to `dev` of a commit the remote already has (for example a fast-forward of `dev` to the commit of an already pushed branch) runs no pre-push hook at all, because git and pre-commit see nothing new to push; it is not swept locally, and CI still sweeps it (found in Task 110.150).
- The sweep reads the working tree: an untracked document under `docs/` or `.specmgr/feat/` is swept too. Unstaged changes to tracked files are stashed and restored around the push.
- Every push, to any branch, fails while `.pre-commit-config.yaml` has unstaged changes or the index has unmerged paths (pre-commit's own rule, now also at the pre-push stage).
- A stale `INSTALL_PYTHON` pointer in the shared hooks now also breaks `.git/hooks/pre-push`, for pushes to any branch. The reinstall runs from the main checkout (`~/src/biz.dfch.SpecMgr`, branch `dev`), as AGENTS.md already says for the pre-commit hook; `git push --no-verify` is the emergency bypass.
- Existing clones must run `uv run --frozen pre-commit install` once again, from the main checkout, to get the pre-push hook.

REQ-011 pin amendment (`tests/commands/test_lint.py`, `TestLintNoSweepOnCommitPath`): two layers.

1. Structure from YAML. `.pre-commit-config.yaml` and `ci.yml` are loaded as YAML to find the allowed places: the `entry` of the hook whose `id` is `specmgr-corpus-sweep` and whose `stages` is exactly `[pre-push]`; the `run` strings of the job `lint-corpus` whose `if:` is the dev-push/dispatch condition.
2. Text over everything. The existing continuation-aware, word-boundary text scan (`_logical_lines` plus `_line_carries_sweep_flag`) still runs over the raw text of both files, comments included, and of every file under `tests/`. A sweep invocation on a logical line is a violation unless that line is part of one of the allowed strings. A comment that quotes the sweep command is therefore a violation; the job and hook comments describe the sweep in words.

New pins and their in-memory negative fixtures live under `tests/` and build the command from `_LINT_CMD`/`_SWEEP_FLAGS` parts, never as a literal.

### Related Decisions

- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: Enforce doc generation/lint/tests locally via pre-commit hook, not just CI. This feature adds the pre-push stage and a dev-only CI job; an Updates entry records it and points to this plan.
- FEAT feat-218-in-tree-spec-artifact-parseability-gate: REQ-011 (sweep kept off the commit path) is amended, not reversed: the sweep stays off the pre-commit stage, the pull-request step and the test suite.

### Task List

#### Phase 100: CI full-sweep job

- [x] Task 100.100: Add `workflow_dispatch` to the triggers of `.github/workflows/ci.yml`.
- [x] Task 100.110: Change the concurrency group and `cancel-in-progress` per Design Notes (REQ-011).
- [x] Task 100.120: Add the `lint-corpus` job per the Design Notes sketch (modelled on `plantuml-parser`, job `env`, `timeout-minutes: 20`), with a comment that names this feature and the release gating in words, never quoting the sweep command.
- [x] Task 100.130: Confirm against `release.sh` that a manual run is never selected by `latest_dev_run_tsv`/`wait_for_dev_ci` (event filter `push`) and can no longer cancel a push run (concurrency group); record the result in Decisions Made.

#### Phase 110: Dev-only pre-push hook

- [x] Task 110.100: Add `scripts/pre_push_dev_only.sh` per Design Notes (executable, `set -euo pipefail`, the three steps, messages naming the fix).
- [x] Task 110.110: Add `minimum_pre_commit_version: '3.2.0'`, `default_install_hook_types: [pre-commit, pre-push]` and `default_stages: [pre-commit]` to `.pre-commit-config.yaml`.
- [x] Task 110.120: Add the `specmgr-corpus-sweep` hook as the last hook of the file, with a description in the house style (purpose, dev-only, `HEAD`-only, no local configuration, the limitations).
- [x] Task 110.130: Change the `stage_commit_push` push in `scripts/release.sh` to `SKIP=specmgr-corpus-sweep git push origin dev`, with a comment: CI runs the sweep on the bump commit, and `wait_for_dev_ci` waits for it.
- [x] Task 110.140: Verify stage isolation with `pre-commit run --hook-stage pre-push --all-files`: only `specmgr-corpus-sweep` runs. With `--all-files` no remote branch is set, so it exits 0 at once; this result shows stage isolation only, not a sweep.
- [x] Task 110.150: Local walkthrough for ACC-006 against a local bare remote, never `origin`; record it in Updates.

#### Phase 120: Pins

- [x] Task 120.100: Amend `TestLintNoSweepOnCommitPath` per Design Notes (YAML structure for the two allowed places, the text scan over everything); update its docstring to name this feature as the amendment of feat-218 REQ-011.
- [x] Task 120.110: Add negative pins: a sweep added to the pull-request step, to a pre-commit-stage hook, in a comment, or to a test file fails the check (fixtures built in memory from `_LINT_CMD`/`_SWEEP_FLAGS` parts, never written to tracked files).
- [x] Task 120.120: Add structural pins for ACC-001, ACC-002 and ACC-005 (job `if:`, `timeout-minutes`, command; concurrency group and `cancel-in-progress`; hook `stages`, `always_run`, `pass_filenames`, position as last hook; `default_stages`; `default_install_hook_types`; `minimum_pre_commit_version`), built from parts where they name the sweep command.
- [x] Task 120.130: Switch the prefix lookups of the `specmgr-lint` hook to exact-id matches (`test_lint.py` `_hook_files_pattern` and the presence assert, `test_harness_bundle.py`'s ordering test, `test_lint_wrong_suffix.py` through `_hook_files_pattern`), following `test_harness_bundle._hook_block` and `tests/test_parse_perf_corpus.py`.
- [x] Task 120.140: Add a pin for ACC-008 (the `release.sh` push carries `SKIP=specmgr-corpus-sweep`) and unit tests for `scripts/pre_push_dev_only.sh` (non-`dev` exits 0 and runs nothing; a non-`HEAD` push exits 1 with the message; a `dev` push of `HEAD` runs the arguments with `SPECMGR_DOCS_DIR=docs` and `SPECMGR_FEAT_DIR=.specmgr/feat`, also when the caller's environment sets other values), run in a temporary git repository.

#### Phase 130: Documentation

- [x] Task 130.100: AGENTS.md: rewrite the first "Still genuinely missing" bullet (the gap is closed by the dev-only sweep); rewrite the `specmgr lint` CLI bullet's "NO hook/CI/test file invokes a sweep" statement and its "Accepted limitation" sentence (line 2078 area); extend the pre-commit paragraph (the pre-push stage, the hook, its limitations, the reinstall from the main checkout, `git push --no-verify`, the `INSTALL_PYTHON` note now covering `.git/hooks/pre-push`); update the `# one-time: enable pre-commit hooks` comment in Developer Commands.
- [x] Task 130.110: README.md: the "Install pre-commit hooks (one-time)" section (the pre-push hook, the reinstall).
- [x] Task 130.130: CHANGELOG.md `[Unreleased]`: a `### Changed` entry (CI job and concurrency, pre-push hook and its limitations, `release.sh` skip, rerun `pre-commit install` once from the main checkout). The dated release sections stay unchanged.
- [x] Task 130.140: DEC 9c687bb1: add a dated Updates entry via the generic `update` tool.

#### Phase 140: Verification and close-out

- [x] Task 140.100: Full local quality gate (ACC-010) and `specmgr lint --all` green.
- [x] Task 140.110: Push the branch, open the pull request (closes #240), run the workflow manually on the branch, and record ACC-003: the job green on the manual run, skipped on the pull-request run, and the exit code of `gh pr checks <n>` once every other check has passed. If a skipped check makes it exit non-zero, stop and fix `wait_for_pr_checks` before merge.
- [x] Task 140.120: ACC-004: create a throw-away scratch branch with one unparseable document, confirm locally that `specmgr lint --all` exits 1 with the path and repair pointer, push the scratch branch, run the workflow manually on it, record the red job and its log excerpt, then delete the branch locally and on the remote. Never merged.
- [ ] Task 140.130: After merge: confirm the first push-to-`dev` run includes a green `lint-corpus` job; close out this plan to `done`.

## Progress

### Current Status

**As of 2026-12-12**: Implementation complete; status `review`. Phases 100 to 120 committed (`0758c2a6`), Phase 130 committed (`817717b5`), Task 140.100 recorded (`4bdedff3`), status set to `review` (`66d338de`). PR #302 (closes #240) is open against `dev`. Tasks 140.110 (ACC-003) and 140.120 (ACC-004) are done; every acceptance criterion is checked. Remaining: Task 140.130 only, after merge (first push-to-`dev` run with a green `lint-corpus` job, then close out to `done`). Worktree `feat-240-full-corpus-lint` created from `origin/dev` at `484d3938` (v0.40.0); the first plan commit is `e5b1b0fc`.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-12 17:16:03.000Z - Tasks 140.110 and 140.120 done: ACC-003 and ACC-004 verified on GitHub

- Task 140.110: branch pushed, PR #302 opened against `dev` (https://github.com/dfch/biz.dfch.SpecMgr/pull/302, "Closes #240"), head `66d338de`.
- ACC-003, manual run: `gh workflow run "Lint and Test" --ref feat-240-full-corpus-lint` (accepted although `dev`'s `ci.yml` has no `workflow_dispatch` yet) gave run 49000855991, event `workflow_dispatch`, conclusion success; `lint-corpus` (job 150717033271), build 3.11/3.12/3.13 and `plantuml-parser` all success. `lint-corpus` log: `summary: linted=194 failed=0 skipped=0 layout=0`.
- ACC-003, pull-request run: run 49000849112, event `pull_request`, conclusion success; `lint-corpus` skipped (job 150717005724), every other job success.
- ACC-003, release gate: `gh pr checks 302` (gh 2.4.0) lists `lint-corpus` as `skipping` and exits 0 once every other check passed, so `wait_for_pr_checks` needs no fix.
- Task 140.120 / ACC-004: scratch branch `scratch/feat-240-acc004-broken-doc`, commit `b3ae1668` (on `66d338de`, committed with `--no-verify`), removed the mandatory `## Level` section (3 lines) from `docs/req/en/10/10b78b36-abad-4bfe-9281-f75677ff7d09-verification-case-record-document-management.md`.
- ACC-004, local: `uv run --frozen --all-extras specmgr lint --all` in a temporary worktree exited 1 with `✗ docs/req/en/10/10b78b36-...-verification-case-record-document-management.md (req): Requirement > Level: expected Level (heading 'Level'), found no match; ...`, `repair via: /repair req 10b78b36-abad-4bfe-9281-f75677ff7d09` and `summary: linted=194 failed=1 skipped=0 layout=0`.
- ACC-004, manual run: run 49001300769 on the scratch branch, `lint-corpus` job 150718448329 conclusion failure; its log carries the same `✗` line, the same repair pointer, `summary: linted=194 failed=1 skipped=0 layout=0` and `##[error]Process completed with exit code 1.` The rest of that run was cancelled after the job result was recorded.
- Clean-up: the scratch branch was deleted on `origin` and locally and the temporary worktree removed; never merged.
- Note: gh 2.4.0 has no `jobs` JSON field on `gh run view`; job details were read with `gh api repos/dfch/biz.dfch.SpecMgr/actions/runs/<id>/jobs`.

#### 2026-12-12 16:57:35.712Z - Task 140.100 done: full local gate and full sweep green

- Quality gate (ACC-010) on the clean tree at `817717b5`: `ruff format --check` (2600 files already formatted), `ruff check` (all checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0); `pytest -n auto --cov=src --cov-report=`: 7338 passed, 18 skipped, 15829 subtests passed, 0 failed (55 s).
- Drift: `specmgr docs`, `specmgr mcp-docs`, the 16 `specmgr schema` invocations of `.pre-commit-config.yaml` (the base one and the 15 package copies with `--type T --output-dir src/biz/dfch/specmgr/T/data`) and `specmgr harness-bundle` all exited 0; afterwards `git status --short` and `git diff --stat` were empty (byte-stable).
- `time uv run --frozen --all-extras specmgr lint --all`: `summary: linted=194 failed=0 skipped=0 layout=0`, exit 0, wall time 2 min 56.5 s.
- ACC-001: `lint-corpus` in `.github/workflows/ci.yml` (the Design Notes `if:`, `timeout-minutes: 20`, `python-version: "3.13.13"`, `uv sync --frozen --python 3.13.13 --all-extras`, then the sweep); pinned by `TestCorpusSweepPlacementPins.test_ci_triggers_include_the_manual_trigger`, `test_lint_corpus_job_condition_timeout_and_command`, `test_the_sweep_runs_in_the_lint_corpus_job_only`.
- ACC-002: group `${{ github.workflow }}-${{ github.event_name }}-${{ github.ref }}`, `cancel-in-progress: ${{ github.ref != 'refs/heads/dev' }}`; pinned by `TestCorpusSweepPlacementPins.test_concurrency_group_carries_the_event_and_dev_is_never_cancelled`.
- ACC-005: `minimum_pre_commit_version: '3.2.0'`, `default_install_hook_types: [pre-commit, pre-push]`, `default_stages: [pre-commit]`; `specmgr-corpus-sweep` is the last of the 27 hooks with `stages: [pre-push]`, `pass_filenames: false`, `always_run: true`; pinned by `TestCorpusSweepPlacementPins.test_pre_commit_top_level_settings`, `test_corpus_sweep_hook_is_the_last_hook_with_its_shape`, `test_no_other_hook_declares_stages`.
- ACC-006: checked on the Phase 110 Updates entry (Task 110.150), which records all six items: the install message for `.git/hooks/pre-push`, the non-`dev` skip, the run on a push of `HEAD` to `dev`, the REQ-007 refusal, the `SKIP=specmgr-corpus-sweep` skip and the `.env` that does not change the swept tree.
- ACC-007: `TestLintNoSweepOnCommitPath.test_no_sweep_invocation_in_hook_ci_or_tests` and `test_the_two_allowed_places_are_found_structurally` pass on the new configuration; `TestLintNoSweepOnCommitPathNegatives` (11 tests) fails the check for a sweep in the pull-request step (`test_a_sweep_added_to_the_pull_request_step_is_a_violation`), in a pre-commit-stage hook (`test_a_sweep_added_to_a_pre_commit_stage_hook_is_a_violation`, `test_the_corpus_sweep_hook_moved_to_the_pre_commit_stage_is_a_violation`, `test_the_corpus_sweep_hook_without_stages_is_a_violation`) and in a test file (`test_a_sweep_in_a_test_file_is_a_violation`).
- ACC-008: `scripts/release.sh` line 946 `SKIP=specmgr-corpus-sweep git push origin dev`; pinned by `ReleaseShCorpusSweepSkipTestCase.test_stage_commit_push_pushes_dev_with_the_sweep_skipped` and `test_no_unskipped_push_to_dev` (`tests/test_release_sh.py`).
- ACC-009: `grep -in nightly AGENTS.md` finds nothing; README.md ("Install pre-commit hooks (one-time)"), CHANGELOG.md `[Unreleased]` `### Changed` and the DEC 9c687bb1 Updates entry describe the dev-only sweep; `git diff 484d3938 -- CHANGELOG.md` is one additive hunk (no removed line) ending before `## [0.40.0] - 2026-12-12`.
- ACC-003 and ACC-004 stay open (Tasks 140.110 and 140.120).

#### 2026-12-12 16:49:54.000Z - Phase 130 done: documentation

- Task 130.100: AGENTS.md. The first "Still genuinely missing" bullet now records the gap as closed at change scope and at full-corpus scope (the CI `lint-corpus` job and the dev-only pre-push hook), with the rejected scheduled run; it no longer names a nightly sweep as remaining or follow-up work. The `specmgr lint` CLI bullet: the "no hook/CI/test file invokes a sweep" statement now names the two allowed places (the dev-gated CI job and the pre-push hook) and the amended `TestLintNoSweepOnCommitPath` pin; the "Accepted limitation" sentence is replaced by the push-to-`dev` sweep and the note that layout violations stay with the change-scoped gates. The pre-commit paragraph: both installed hook types, `default_stages`, the `INSTALL_PYTHON` note extended to `.git/hooks/pre-push` with `git push --no-verify` as the bypass, and a new paragraph on the pre-push stage (the hook, its guard and three steps, the usage exit 2, CI as authoritative gate, the `release.sh` skip, the shared hooks directory, the reinstall from the main checkout) with the five known limitations. The Developer Commands comment reads `one-time (from the main checkout): enable the pre-commit + pre-push hooks`.
- Task 130.110: README.md "Install pre-commit hooks (one-time)": the two installed hooks, what the pre-push hook does and when, CI as the authoritative gate, the reinstall from the main checkout for existing clones, the limitations and `git push --no-verify`.
- Task 130.130: CHANGELOG.md `[Unreleased]`: one `### Changed` entry (CI job, manual trigger and concurrency; the pre-push hook, its guard and limitations; the `release.sh` skip; the action required for existing clones). The dated release sections are unchanged (`git diff CHANGELOG.md` touches `[Unreleased]` only).
- Task 130.140: DEC 9c687bb1: a dated Updates entry, newest first, added with the generic `update` tool (line-range insert); the MCP server resolved this worktree's file (the change shows in this worktree's `git status`, the main checkout stays clean).
- The Phase 110 finding (a push of a commit the remote already has runs no pre-push hook) is added to the Design Notes limitations, to the hook description in `.pre-commit-config.yaml`, AGENTS.md, README.md, CHANGELOG.md and the DEC entry; the Design Notes hook sketch carries the real hook name.
- Gate: `ruff format --check` (2600 files already formatted), `ruff check` (all checks passed), `vulture` (exit 0); `pytest tests/commands/test_lint.py` after the hook description edit: 149 passed; `pytest -n auto --cov=src --cov-report=`: 7338 passed, 18 skipped, 0 failed; `specmgr docs`, `mcp-docs` and `harness-bundle` left no diff; `specmgr lint` of this README and the DEC: `linted=2 failed=0`; `grep -in nightly AGENTS.md` finds nothing; `git diff CHANGELOG.md` is one hunk inside `[Unreleased]`.

#### 2026-12-12 16:41:18.841Z - Phase 120 done: pins

- Task 120.100: `TestLintNoSweepOnCommitPath` (`tests/commands/test_lint.py`) amended to the two layers of Design Notes. Layer 1 composes both files with `yaml.compose` (PyYAML 6.0.3, already a locked dependency through pre-commit and used by `tests/test_parse_perf_corpus.py`) and takes the YAML scalar nodes of the allowed places: the `entry` of the hook whose `id` is exactly `specmgr-corpus-sweep` and whose `stages` is exactly `[pre-push]` (`_allowed_hook_sweep_nodes`), and the step `run` strings of the job `lint-corpus` whose `if:` is exactly the dev-push/dispatch condition (`_allowed_ci_sweep_nodes`). Layer 2 (`_sweep_violations`) keeps the continuation-aware, word-boundary scan over the raw text of both files, comments included, and of every file under `tests/`; a flagged logical line is allowed only when all its physical lines lie inside an allowed node (by the node's start/end marks) and the text of those lines outside the node carries no lint command, so a comment or a trailing comment that quotes the sweep is a violation. `_logical_lines` became a wrapper over the new `_logical_line_spans` (first and last physical line). The docstring names this feature as the amendment of feat-218 REQ-011. A second test asserts that layer 1 finds exactly the hook entry and the job's sweep step, so the scan cannot be green because the allowed places vanished.
- Task 120.110: `TestLintNoSweepOnCommitPathNegatives`, 11 tests, every fixture the real file text changed in memory and built from `_LINT_CMD`/`_SWEEP_FLAGS`: the unchanged files give no violation; each of these gives exactly one: the sweep flag added to the pull-request step (reported at the first line of the continuation-folded pipeline, ci.yml:357), the allowed run line copied into another job, the job `if:` widened to pull requests, a comment quoting the sweep in ci.yml, a trailing comment on the allowed line, the sweep added to the `specmgr-lint` (pre-commit-stage) hook entry, the corpus-sweep hook at `[pre-commit]`, `[pre-commit, pre-push]` or `[pre-push, pre-commit]`, the hook without `stages`, a comment quoting the hook entry in `.pre-commit-config.yaml`, and three test-file shapes (a call, a comment, a continuation-split command with the type flag).
- Task 120.120: `TestCorpusSweepPlacementPins` (7 tests, `yaml.safe_load`): triggers include `workflow_dispatch` (the YAML 1.1 `on` key read as `True` handled); `lint-corpus` `if:`, `timeout-minutes: 20`, `permissions`, the two run steps (`uv sync ... --all-extras` and the sweep, built from parts) and the single `python-version: 3.13.13`; the sweep runs in `lint-corpus` only; concurrency group and `cancel-in-progress` exactly as in Design Notes; `minimum_pre_commit_version`, `default_install_hook_types`, `default_stages`; the corpus-sweep hook is the last hook with entry, `language`, `stages`, `always_run`, `pass_filenames` and the guard file present; no other hook declares `stages` (REQ-009).
- Task 120.130: `_hook_files_pattern` now loads the YAML and selects the hook whose id equals `specmgr-lint` (new helper `_lint_hooks`, the `tests/test_parse_perf_corpus.py` precedent; `test_lint_wrong_suffix.py` uses it unchanged); the presence assert checks exactly one such hook; `test_harness_bundle.py`'s ordering test indexes exact stripped `- id: ...` lines (the `_hook_block` precedent).
- Task 120.140: `ReleaseShCorpusSweepSkipTestCase` in `tests/test_release_sh.py` (ACC-008): the only `git push` in `stage_commit_push` and the only push to `dev` in the file is `SKIP=specmgr-corpus-sweep git push origin dev`. New `tests/test_pre_push_dev_only_sh.py` (8 tests), each in its own throwaway `tempfile` git repository with `GIT_*`/`PRE_COMMIT_*` removed from the environment and a `sh -c` probe as the command: the script is executable; no command exits 2; a non-`dev` branch (`main`, `feat-x`, `dev-x`, `refs/tags/dev`, bare `dev`, empty) or no branch exits 0 with no output and runs nothing; a push to `dev` of `HEAD~1` or of no commit exits 1 with the message (naming `HEAD`, `HEAD:dev`, `git push --no-verify`) and runs nothing; a push of `HEAD` runs the command with `SPECMGR_DOCS_DIR=docs` and `SPECMGR_FEAT_DIR=.specmgr/feat`, also when the caller sets other values, and passes its exit code on (7).
- No defect found in `ci.yml`, `.pre-commit-config.yaml` or the scripts; none was changed. `docs/GENERATED.md` test-file count 547 to 548 (the new test file), regenerated with `specmgr docs`.
- Gate: `ruff format --check` (2600 files already formatted), `ruff check` (all checks passed), `vulture` (exit 0); `pytest -n auto --cov=src --cov-report=`: 7338 passed, 18 skipped, 0 failed; `specmgr docs` byte-stable on a second run; `specmgr lint` of this README and `pre-commit run --files` over every changed and new file passed.

#### 2026-12-12 16:33:05.988Z - Phase 110 done: dev-only pre-push hook

- Task 110.100: `scripts/pre_push_dev_only.sh` (mode 755, `set -euo pipefail`): not `refs/heads/dev` exits 0 without output; a `PRE_COMMIT_TO_REF` other than `git rev-parse HEAD` exits 1 with a message naming the fix (push `HEAD:dev`, or `git push --no-verify`); otherwise `exec env SPECMGR_DOCS_DIR=docs SPECMGR_FEAT_DIR=.specmgr/feat "$@"`. A call without a command exits 2 with a usage message (see Decisions Made).
- Task 110.110: `minimum_pre_commit_version: '3.2.0'`, `default_install_hook_types: [pre-commit, pre-push]`, `default_stages: [pre-commit]` at the top of `.pre-commit-config.yaml`, each with a comment naming its reason.
- Task 110.120: `specmgr-corpus-sweep` appended as the last hook, entry exactly as in Design Notes, `stages: [pre-push]`, `pass_filenames: false`, `always_run: true`; the description covers purpose, dev-only, `HEAD`-only, no local configuration, CI as the authoritative gate, the release skip and the five limitations, and describes the sweep in words. The hook name differs from the sketch (see Decisions Made).
- Task 110.130: `stage_commit_push` pushes with `SKIP=specmgr-corpus-sweep git push origin dev`, with a comment that CI runs the sweep on the bump commit and `wait_for_dev_ci` waits for it.
- Task 110.140: `uv run --frozen pre-commit run --hook-stage pre-push --all-files` ran exactly one hook (`specmgr full-corpus lint sweep (pre-push, dev only)...Passed`, exit 0); no other hook, the remote ruff hooks included, runs at the pre-push stage. As planned, this shows stage isolation only.
- Task 110.150 (ACC-006): walkthrough in a throw-away clone under `/tmp` (its `origin` removed, a local bare repository as remote `bare`, the working-tree changes committed in the clone only, its own `.venv`); the shared `.git/hooks` of the real repository were not touched. (1) `uv run --frozen pre-commit install` printed `pre-commit installed at .git/hooks/pre-commit` and `pre-commit installed at .git/hooks/pre-push`. (2) `git push bare HEAD:feat-x`: hook `Passed` in 3.3 s, no sweep. (3) A side commit (not `HEAD`, not on the remote) pushed to `dev`: hook `Failed`, exit 1, the REQ-007 message (`refusing to push <sha> to dev: it is not the checked-out HEAD (<sha>)` plus the fix lines), the push rejected. (4) `SKIP=specmgr-corpus-sweep git push bare HEAD:dev`: hook `Skipped`, 0.2 s, pushed. (5) `git push bare HEAD:dev` of a new `HEAD`: hook `Passed` after 3 min 12 s (the sweep), pushed. (6) With a `.env` and exported variables pointing `SPECMGR_DOCS_DIR`/`SPECMGR_FEAT_DIR` at a tree with one broken REQ: the unguarded sweep as control gave `linted=1 failed=1`, exit 1; the push of a new `HEAD` to `dev` passed after 2 min 56 s; the guard called directly with the same environment printed `summary: linted=194 failed=0 skipped=0 layout=0`, exit 0, i.e. the repository's own tree.
- Finding for Phase 130: pre-commit runs no pre-push hook at all when the pushed commit is already on the remote (nothing new to push). A first attempt at step (3) pushed `HEAD~1`, already on the remote under `feat-x`, to `dev` and passed with no hook output. So a push to `dev` of a commit the remote already has (for example a fast-forward of `dev` to an already pushed branch) is not swept locally; CI still sweeps it. This belongs in the documented known limitations.
- Gate: `ruff format --check` (2599 files already formatted), `ruff check` (all checks passed), `vulture` (exit 0), `bash -n` on both scripts (ok; shellcheck is not installed), `pre-commit validate-config` (ok). `pytest -n auto --cov=src --cov-report=`: 1 failed, 7308 passed, 18 skipped; the one failure is the expected `TestLintNoSweepOnCommitPath::test_no_sweep_invocation_in_hook_ci_or_tests`, naming exactly `.pre-commit-config.yaml` (the hook entry) and `.github/workflows/ci.yml` (the `lint-corpus` step), amended in Phase 120. No hook-ordering or `_hook_files_pattern` pin failed.

#### 2026-12-12 16:00:27.722Z - Phase 100 done: CI full-sweep job

- Task 100.100: `workflow_dispatch` added to the triggers of `.github/workflows/ci.yml`.
- Task 100.110: concurrency group `${{ github.workflow }}-${{ github.event_name }}-${{ github.ref }}`, `cancel-in-progress: ${{ github.ref != 'refs/heads/dev' }}`, with a comment naming REQ-011.
- Task 100.120: `lint-corpus` job appended after `plantuml-parser`: the exact `if:` of the Design Notes, job `env` (`FORCE_JAVASCRIPT_ACTIONS_TO_NODE24`), `permissions: contents: read`, `timeout-minutes: 20`, the pinned checkout/setup-uv SHAs and the 3.13.13 pin of `plantuml-parser`, `uv sync --frozen --python 3.13.13 --all-extras`, then the sweep step. The job comment describes the sweep and the release gating in words; the only sweep invocation in the file is the step's `run` line.
- Task 100.130: see Decisions Made.
- Gate: `ruff format --check` (2599 files already formatted), `ruff check` (all checks passed), `vulture` (exit 0); `pytest -n auto --cov=src --cov-report=`: 1 failed, 7308 passed, 18 skipped. The one failure is the expected `TestLintNoSweepOnCommitPath::test_no_sweep_invocation_in_hook_ci_or_tests`, which names only the job's `run` line (no comment), and is amended in Phase 120. `ci.yml` parses with `yaml.safe_load` (triggers `push`/`pull_request`/`workflow_dispatch`); actionlint is not installed locally, so the workflow syntax is checked by the first manual run (Task 140.110).

#### 2026-12-12 09:23:43.156Z - Refinement findings applied

The feat-refiner review found 3 errors, 7 gaps, 5 discrepancies and 10 improvements; all are applied:

- E1 (a manual run could cancel the release's push run): the event joins the concurrency group (REQ-011).
- E2 (the release push ran the sweep locally and could leave a committed-but-unpushed bump): `release.sh` pushes with `SKIP=specmgr-corpus-sweep` (REQ-012).
- E3 (the hook checks the working tree): the guard refuses a push to `dev` of a commit other than `HEAD` (REQ-007).
- G1, G3: documented limitations. G2: `gh pr checks` with a skipped check, verified in Task 140.110. G4: the hook id is `specmgr-corpus-sweep`, placed last, and the prefix lookups become exact-id matches (Task 120.130). G5: pins built from parts. G6: Task 140.120. G7: ACC-006 observes the install.
- D1: REQ-004 reworded (`--all` does not see layout violations); REQ-001 names the base directories. D2: no cancellation on `dev` (REQ-011). D3: resolved by E2. D4: the two-layer pin design. D5: REQ-014/ACC-009 name AGENTS.md and leave the dated CHANGELOG sections alone.
- I1: Task 130.110. I2: the job sketch. I3: Task 140.120. I4: out of scope, accepted. I5: `minimum_pre_commit_version`. I6: REQ-008. I7: documented limitations. I8: `FEAT` tags. I9: out-of-scope bullet. I10: Task 110.140 wording.

#### 2026-12-12 09:02:54.319Z - Created

Plan created from the 2026-12-12 discussion. The owner decided against a nightly run in favor of a push-to-`dev` CI job and a dev-only pre-push hook. A release precheck step was proposed and then dropped from scope once `release.sh` turned out to gate on the dev CI run already.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-12 16:41:18.841Z - One combined commit for Phases 100 to 120

Owner decision. The feat-218 REQ-011 pin rejected the two new sweep invocations (the `lint-corpus` step and the `specmgr-corpus-sweep` hook entry), so a commit of Phase 100 or 110 alone would have carried a red test suite and failed the pre-commit `pytest` hook. Phases 100, 110 and 120 therefore stay uncommitted until the amended pin is in place and go into one commit after Phase 120.

#### 2026-12-12 16:41:18.841Z - Allowed places matched by YAML node position, not by string

The amended pin allows a sweep line only when it lies inside the YAML scalar node of an allowed place (by the node's start and end marks), not when its text equals an allowed string. A string match would accept the allowed run line copied into another job or a comment that repeats the allowed line verbatim; the position match rejects both, and a trailing comment after an allowed value that quotes the sweep is rejected by checking the text outside the node on the same line.

#### 2026-12-12 16:33:05.988Z - Hook name describes the sweep in words; guard rejects an empty command

The Design Notes sketch named the hook after the sweep command itself. That name line carries the command and a sweep flag, and the Phase 120 text scan treats every such line outside the two allowed strings as a violation, so the hook is named `specmgr full-corpus lint sweep (pre-push, dev only)`; the id and entry are unchanged. The guard also exits 2 with a usage message when it is called without a command, so a broken entry fails loudly instead of running `env` with no arguments (which would print the environment and exit 0).

#### 2026-12-12 16:00:27.722Z - Manual runs are invisible to the release gate (Task 100.130)

Confirmed against `scripts/release.sh`: `latest_dev_run_tsv` selects only runs with `headBranch == "dev"`, `name == "Lint and Test"` and `event == "push"`, and it is the only run lookup behind `wait_for_dev_ci` (`stage_commit_push`), the `stage_precheck` green check and the status report. A manual run has event `workflow_dispatch` and is never selected, so it can neither satisfy nor fail the gate. With `github.event_name` in the concurrency group, a manual run and a push run on the same ref are in different groups, so a manual run on `dev` can no longer cancel the bump commit's push run (which `wait_for_run` would report as failed with conclusion `cancelled`), and with `cancel-in-progress` false on `dev` a later push cannot cancel it either. The job's `timeout-minutes: 20` stays inside `DEV_CI_TIMEOUT_MIN=40`. No `release.sh` change is needed for this; the Phase 110 `SKIP=specmgr-corpus-sweep` change is unrelated to run selection.

#### 2026-12-12 09:23:43.156Z - Hook sweeps without local configuration

The pre-push hook sets `SPECMGR_DOCS_DIR=docs` and `SPECMGR_FEAT_DIR=.specmgr/feat` explicitly, so neither the environment nor a local `.env` (which `load_dotenv` never lets override an already-set variable) can make it sweep a different tree than CI. The test-only `SPECMGR_TESTS_NO_DOTENV` sentinel was considered and rejected: it exists for the coverage-badge hook's source-less test re-run (feat-185-uc-diagrams Phase 145, amendment C) and is documented as never set outside test runs, and reusing it would have required rewording its description in `_envregistry.py`, `server.json` and README.md. Owner decision.

#### 2026-12-12 09:23:43.156Z - Refuse a push to dev of a commit other than HEAD

The sweep reads the working tree. Checking it against a different pushed commit would report on the wrong content, so the guard refuses with a message instead of skipping silently. `git push origin HEAD:dev` from a worktree is unaffected, and `git push --no-verify` stays the bypass.

#### 2026-12-12 09:23:43.156Z - No cancellation on dev; event in the concurrency group

Every push to `dev` keeps its own complete run, so a defect is reported on the commit that caused it, and the release bump's run cannot be cancelled by a later push or by a manual run. The cost is one extra run per closely spaced push to `dev`, which is rare.

#### 2026-12-12 09:23:43.156Z - release.sh skips the local sweep

Supersedes the earlier "No release.sh change" decision. The release push would otherwise run the sweep twice (locally, then in CI), and a local failure after the commit would leave a bump that `stage_commit_push` cannot resume from. CI runs the sweep on the bump commit and `wait_for_dev_ci` waits for it, so the skip loses no coverage.

#### 2026-12-12 09:02:54.319Z - No release.sh change

Superseded on 2026-12-12 09:23:43.156Z by "release.sh skips the local sweep". The release is gated: `stage_commit_push` waits through `wait_for_dev_ci` for the "Lint and Test" push run on the bump commit to pass, and `stage_precheck` requires the latest dev push run to be green. A `lint-corpus` job in that workflow is therefore part of the release gate, and no separate sweep step is needed in `release.sh`.

#### 2026-12-12 09:02:54.319Z - Pre-push stage, not pre-commit, for the local hook

Owner decision. The sweep takes about 4 minutes, so it runs once per push to `dev`, not on every commit. A release's own push skips it (see "release.sh skips the local sweep").

#### 2026-12-12 09:02:54.319Z - No nightly run

Owner decision. A nightly-only run finds a defect up to a day late and without the causing commit. A push-triggered run checks every change on `dev`, so a nightly run would only repeat a check of an unchanged tree (dependencies are pinned by `uv --frozen`, the job pins Python 3.13.13).

### Related PRs / Commits

- Issue #240: https://github.com/dfch/biz.dfch.SpecMgr/issues/240 (rescoping comment 2026-12-12).
- Issue #218 / FEAT feat-218-in-tree-spec-artifact-parseability-gate (the `specmgr lint` command).
- PR #302: https://github.com/dfch/biz.dfch.SpecMgr/pull/302 (closes #240, open against `dev`).
- e5b1b0fc: first plan commit.
- 0758c2a6: Phases 100 to 120 (CI job, pre-push hook, pins).
- 817717b5: Phase 130 (AGENTS, README, CHANGELOG, DEC 9c687bb1).
- 4bdedff3: Task 140.100 record (local gate and full sweep).
- 66d338de: status set to `review`.
