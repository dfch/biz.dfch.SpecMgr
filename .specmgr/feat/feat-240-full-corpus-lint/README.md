---
classification: null
created: '2026-12-12T10:03:46.365+01:00'
id: feat-240-full-corpus-lint
status: planning
type: feat
updated: '2026-12-12T10:27:54.153+01:00'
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

- [ ] ACC-001: `.github/workflows/ci.yml` has a `lint-corpus` job whose `if:` admits exactly `push` to `refs/heads/dev` and `workflow_dispatch`, with `timeout-minutes`, and whose step runs `specmgr lint --all` on Python 3.13.13 (REQ-001, REQ-002, REQ-003).
- [ ] ACC-002: The workflow's concurrency group contains `github.event_name`, and `cancel-in-progress` is false for `refs/heads/dev` and true elsewhere (REQ-011).
- [ ] ACC-003: A manual run of the workflow on the feature branch runs the `lint-corpus` job, which ends green with a `summary: linted=N failed=0` line; the pull-request run of the same branch shows the job as skipped, and `gh pr checks <n>` exits 0 once every other check has passed (REQ-002, REQ-003).
- [ ] ACC-004: A manual run on a throw-away scratch branch with one unparseable document (never merged, deleted afterwards) ends with a red `lint-corpus` job whose log carries the document's path, its parse error and its repair pointer; the same commit locally gives `specmgr lint --all` exit 1 (REQ-004).
- [ ] ACC-005: `.pre-commit-config.yaml` declares `minimum_pre_commit_version`, `default_install_hook_types: [pre-commit, pre-push]` and `default_stages: [pre-commit]`, and a `specmgr-corpus-sweep` hook (the last hook of the file) with `stages: [pre-push]`, `always_run: true` and `pass_filenames: false` (REQ-005, REQ-009, REQ-010).
- [ ] ACC-006: A local walkthrough against a local bare remote (never `origin`): `uv run --frozen pre-commit install` reports that it installed `.git/hooks/pre-push`; a push of a non-`dev` branch skips the sweep; a push of `HEAD` to `dev` runs it; a push of another commit to `dev` is refused with the REQ-007 message; `SKIP=specmgr-corpus-sweep` skips it; a `.env` that points `SPECMGR_DOCS_DIR` elsewhere does not change what is swept (REQ-005 to REQ-008, REQ-010, REQ-012).
- [ ] ACC-007: The amended REQ-011 pin passes on the new configuration and fails when a sweep invocation is added to the pull-request step, to any pre-commit-stage hook, or to any file under `tests/` (REQ-013).
- [ ] ACC-008: A pin over `scripts/release.sh` asserts that the `stage_commit_push` push to `dev` carries `SKIP=specmgr-corpus-sweep` (REQ-012).
- [ ] ACC-009: `grep -in nightly AGENTS.md` finds no statement that a nightly sweep is remaining or follow-up work; README.md, CHANGELOG.md `[Unreleased]` and DEC 9c687bb1 describe the dev-only sweep; the dated CHANGELOG release sections are unchanged (REQ-014).
- [ ] ACC-010: The quality gates pass: `ruff format --check`, `ruff check`, `vulture`, `pytest -n auto`, `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` byte-stable.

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
        name: specmgr lint --all (pre-push, dev only)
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

- [ ] Task 100.100: Add `workflow_dispatch` to the triggers of `.github/workflows/ci.yml`.
- [ ] Task 100.110: Change the concurrency group and `cancel-in-progress` per Design Notes (REQ-011).
- [ ] Task 100.120: Add the `lint-corpus` job per the Design Notes sketch (modelled on `plantuml-parser`, job `env`, `timeout-minutes: 20`), with a comment that names this feature and the release gating in words, never quoting the sweep command.
- [ ] Task 100.130: Confirm against `release.sh` that a manual run is never selected by `latest_dev_run_tsv`/`wait_for_dev_ci` (event filter `push`) and can no longer cancel a push run (concurrency group); record the result in Decisions Made.

#### Phase 110: Dev-only pre-push hook

- [ ] Task 110.100: Add `scripts/pre_push_dev_only.sh` per Design Notes (executable, `set -euo pipefail`, the three steps, messages naming the fix).
- [ ] Task 110.110: Add `minimum_pre_commit_version: '3.2.0'`, `default_install_hook_types: [pre-commit, pre-push]` and `default_stages: [pre-commit]` to `.pre-commit-config.yaml`.
- [ ] Task 110.120: Add the `specmgr-corpus-sweep` hook as the last hook of the file, with a description in the house style (purpose, dev-only, `HEAD`-only, no local configuration, the limitations).
- [ ] Task 110.130: Change the `stage_commit_push` push in `scripts/release.sh` to `SKIP=specmgr-corpus-sweep git push origin dev`, with a comment: CI runs the sweep on the bump commit, and `wait_for_dev_ci` waits for it.
- [ ] Task 110.140: Verify stage isolation with `pre-commit run --hook-stage pre-push --all-files`: only `specmgr-corpus-sweep` runs. With `--all-files` no remote branch is set, so it exits 0 at once; this result shows stage isolation only, not a sweep.
- [ ] Task 110.150: Local walkthrough for ACC-006 against a local bare remote, never `origin`; record it in Updates.

#### Phase 120: Pins

- [ ] Task 120.100: Amend `TestLintNoSweepOnCommitPath` per Design Notes (YAML structure for the two allowed places, the text scan over everything); update its docstring to name this feature as the amendment of feat-218 REQ-011.
- [ ] Task 120.110: Add negative pins: a sweep added to the pull-request step, to a pre-commit-stage hook, in a comment, or to a test file fails the check (fixtures built in memory from `_LINT_CMD`/`_SWEEP_FLAGS` parts, never written to tracked files).
- [ ] Task 120.120: Add structural pins for ACC-001, ACC-002 and ACC-005 (job `if:`, `timeout-minutes`, command; concurrency group and `cancel-in-progress`; hook `stages`, `always_run`, `pass_filenames`, position as last hook; `default_stages`; `default_install_hook_types`; `minimum_pre_commit_version`), built from parts where they name the sweep command.
- [ ] Task 120.130: Switch the prefix lookups of the `specmgr-lint` hook to exact-id matches (`test_lint.py` `_hook_files_pattern` and the presence assert, `test_harness_bundle.py`'s ordering test, `test_lint_wrong_suffix.py` through `_hook_files_pattern`), following `test_harness_bundle._hook_block` and `tests/test_parse_perf_corpus.py`.
- [ ] Task 120.140: Add a pin for ACC-008 (the `release.sh` push carries `SKIP=specmgr-corpus-sweep`) and unit tests for `scripts/pre_push_dev_only.sh` (non-`dev` exits 0 and runs nothing; a non-`HEAD` push exits 1 with the message; a `dev` push of `HEAD` runs the arguments with `SPECMGR_DOCS_DIR=docs` and `SPECMGR_FEAT_DIR=.specmgr/feat`, also when the caller's environment sets other values), run in a temporary git repository.

#### Phase 130: Documentation

- [ ] Task 130.100: AGENTS.md: rewrite the first "Still genuinely missing" bullet (the gap is closed by the dev-only sweep); rewrite the `specmgr lint` CLI bullet's "NO hook/CI/test file invokes a sweep" statement and its "Accepted limitation" sentence (line 2078 area); extend the pre-commit paragraph (the pre-push stage, the hook, its limitations, the reinstall from the main checkout, `git push --no-verify`, the `INSTALL_PYTHON` note now covering `.git/hooks/pre-push`); update the `# one-time: enable pre-commit hooks` comment in Developer Commands.
- [ ] Task 130.110: README.md: the "Install pre-commit hooks (one-time)" section (the pre-push hook, the reinstall).
- [ ] Task 130.130: CHANGELOG.md `[Unreleased]`: a `### Changed` entry (CI job and concurrency, pre-push hook and its limitations, `release.sh` skip, rerun `pre-commit install` once from the main checkout). The dated release sections stay unchanged.
- [ ] Task 130.140: DEC 9c687bb1: add a dated Updates entry via the generic `update` tool.

#### Phase 140: Verification and close-out

- [ ] Task 140.100: Full local quality gate (ACC-010) and `specmgr lint --all` green.
- [ ] Task 140.110: Push the branch, open the pull request (closes #240), run the workflow manually on the branch, and record ACC-003: the job green on the manual run, skipped on the pull-request run, and the exit code of `gh pr checks <n>` once every other check has passed. If a skipped check makes it exit non-zero, stop and fix `wait_for_pr_checks` before merge.
- [ ] Task 140.120: ACC-004: create a throw-away scratch branch with one unparseable document, confirm locally that `specmgr lint --all` exits 1 with the path and repair pointer, push the scratch branch, run the workflow manually on it, record the red job and its log excerpt, then delete the branch locally and on the remote. Never merged.
- [ ] Task 140.130: After merge: confirm the first push-to-`dev` run includes a green `lint-corpus` job; close out this plan to `done`.

## Progress

### Current Status

**As of 2026-12-12**: Plan written and refined; no implementation yet. Worktree `feat-240-full-corpus-lint` created from `origin/dev` at `484d3938` (v0.40.0); the first plan commit is `e5b1b0fc`. Issue #240 carries a short rescoping comment that points here. The feat-refiner findings (E1-E3, G1-G7, D1-D5, I1-I10) are folded into the plan; see Updates.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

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
- e5b1b0fc: first plan commit.
