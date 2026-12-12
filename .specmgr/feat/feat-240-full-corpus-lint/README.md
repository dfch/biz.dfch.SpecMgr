---
classification: null
created: '2026-12-12T10:03:46.365+01:00'
id: feat-240-full-corpus-lint
status: done
type: feat
updated: '2026-12-12T21:06:02.000+01:00'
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
- REQ-011: The CI workflow shall never cancel a run on `dev`, neither by `cancel-in-progress` nor by a newer pending run of the same concurrency group, and a manual run shall never cancel a push run (or the reverse) on any branch.
- REQ-012: `scripts/release.sh` shall push its bump commit to `dev` with the pre-push sweep skipped (`SKIP=specmgr-corpus-sweep`); every other pre-push hook still runs.
- REQ-013: The full sweep shall stay out of the pre-commit stage, the CI pull-request step and the test suite; the feat-218 REQ-011 pin shall be amended to allow a sweep only in the dev-gated CI job and the pre-push hook, and to fail on a sweep anywhere else in the hook configuration, the CI workflows, `scripts/` and `tests/`.
- REQ-014: AGENTS.md, README.md, CHANGELOG.md `[Unreleased]` and DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73 shall describe the dev-only full sweep, and AGENTS.md shall no longer describe a nightly sweep as remaining or follow-up work.

### Acceptance Criteria

- [x] ACC-001: `.github/workflows/ci.yml` has a `lint-corpus` job whose `if:` admits exactly `push` to `refs/heads/dev` and `workflow_dispatch`, with `timeout-minutes`, and whose step runs `specmgr lint --all` on Python 3.13.13 (REQ-001, REQ-002, REQ-003).
- [x] ACC-002: The workflow's concurrency group contains `github.event_name`, and `cancel-in-progress` is false for `refs/heads/dev` and true elsewhere (REQ-011). Amended 2026-12-12 (Phase 150, E1): for `refs/heads/dev` the group contains `github.run_id` in place of `github.ref`, so every run on `dev` is alone in its group and no newer pending run can cancel it.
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
  group: ${{ github.workflow }}-${{ github.event_name }}-${{ github.ref == 'refs/heads/dev' && github.run_id || github.ref }}
  cancel-in-progress: ${{ github.ref != 'refs/heads/dev' }}
```

- Amended 2026-12-12 (Phase 150, E1): GitHub keeps at most one running and one pending run per concurrency group and cancels an older pending run when a newer one arrives, whatever `cancel-in-progress` says. With `github.ref` in the group, three quick pushes to `dev` would cancel the middle run (for example the release bump's run, which `wait_for_dev_ci` then sees as cancelled). Every run on `dev` therefore gets a group of its own (`github.run_id`); every other ref keeps one group per event and ref.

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
2. If `PRE_COMMIT_TO_REF` is set and is not `git rev-parse HEAD`, exit 1 with a message: the sweep reads the working tree, so check out the commit you push to `dev`, or bypass with `git push --no-verify` (REQ-007). Amended 2026-12-12 (Phase 150, E2): when `PRE_COMMIT_TO_REF` is empty or unset (pre-commit's whole-history branch, e.g. `dev` pushed to an empty remote, sets the remote branch only), there is nothing to compare, and the guard goes on to step 3 with the working tree as it is. Amended 2026-12-12 (Task 150.230, owner decision): in that case the guard takes the pushed commit from `PRE_COMMIT_LOCAL_BRANCH` (the local side of the refspec as git passes it: `refs/heads/dev`, `HEAD`, a raw sha, or an expression such as `HEAD~1`); when `git rev-parse --verify --quiet "$PRE_COMMIT_LOCAL_BRANCH^{commit}"` resolves to a commit other than `HEAD`, it refuses with the REQ-007 message (naming the pushed ref, its commit and `HEAD`); when it resolves to `HEAD`, is unset or empty, or cannot be resolved, it goes on to step 3.
3. Otherwise `exec env SPECMGR_DOCS_DIR=docs SPECMGR_FEAT_DIR=.specmgr/feat "$@"` (REQ-008). `load_dotenv` never overrides a variable that is already set, so a local `.env` cannot redirect the sweep. Hooks run from the repository root, so the relative values resolve to the repository's own tree, the same tree CI sweeps by default. `SPECMGR_TESTS_NO_DOTENV` is deliberately not used: it is a test-only sentinel (feat-185-uc-diagrams Phase 145, amendment C), documented as never set outside test runs.

The sweep command stays in the hook entry, not in the script, so the REQ-011 pin sees and checks it.

- The id is `specmgr-corpus-sweep`, not `specmgr-lint-...`: existing pins find the `specmgr-lint` hook by prefix (`test_lint.py` `_hook_files_pattern` and the `id: specmgr-lint` presence assert, `test_harness_bundle.py`'s ordering test), and a second id with that prefix would break or weaken them. Task 120.130 switches them to exact-id matches anyway.
- `default_stages: [pre-commit]` is required: a hook without `stages` runs at every installed stage, so without it every existing hook (the full pytest run included) would also run on push. No existing hook declares `stages`. `minimum_pre_commit_version: '3.2.0'` because the stage names `pre-commit`/`pre-push` need pre-commit 3.2 or later (locked: 4.6.1).
- The hooks directory is shared by every worktree. The pre-push hook is therefore installed for all worktrees, and the branch test makes it a no-op for every push except one to `dev`.

Known limitations of the pre-push hook, documented in AGENTS.md; CI is the authoritative gate:

- pre-commit checks one ref per push: in the order git passes the refs to the hook (not the command-line order), it skips deletions and refs with nothing new to check, and checks the first remaining ref only. In a push of several refs (`git push origin feat-x dev`, `--all`, `--mirror`) `dev` may therefore go unchecked; push `dev` on its own. (Corrected 2026-12-12, Phase 150 D1; the earlier text said the first ref of the command line.)
- A push that creates `dev` on a remote (no remote `dev` yet) at commits the remote already has under another branch runs no pre-push hook at all, because pre-commit sees nothing new to push; it is not swept locally, and CI still sweeps it (found in Task 110.150). A fast-forward of an existing remote `dev`, even to a commit the remote already has, is checked as usual. (Corrected 2026-12-12, Phase 150 D1; the earlier text said any push of a commit the remote already has.)
- The sweep reads the working tree: an untracked document under `docs/` or `.specmgr/feat/` is swept too, and so are staged but uncommitted changes: pre-commit stashes only unstaged changes to tracked files and restores them after the push (Phase 150 G1, documented, not guarded). A whole-history push is run with nothing stashed, so its unstaged changes are swept too.
- Every push, to any branch, fails while `.pre-commit-config.yaml` has unstaged changes or the index has unmerged paths (pre-commit's own rule, now also at the pre-push stage).
- A stale `INSTALL_PYTHON` pointer in the shared hooks now also breaks `.git/hooks/pre-push`, for pushes to any branch. The reinstall runs from the main checkout (`~/src/biz.dfch.SpecMgr`, branch `dev`), as AGENTS.md already says for the pre-commit hook; `git push --no-verify` is the emergency bypass.
- Existing clones must run `uv run --frozen pre-commit install` once again, from the main checkout, to get the pre-push hook.

REQ-011 pin amendment (`tests/commands/test_lint.py`, `TestLintNoSweepOnCommitPath`): two layers.

1. Structure from YAML. `.pre-commit-config.yaml` and `ci.yml` are loaded as YAML to find the allowed places: the `entry` of the hook whose `id` is `specmgr-corpus-sweep` and whose `stages` is exactly `[pre-push]`; the `run` strings of the job `lint-corpus` whose `if:` is the dev-push/dispatch condition.
2. Text over everything. The existing continuation-aware, word-boundary text scan (`_logical_lines` plus `_line_carries_sweep_flag`) still runs over the raw text of both files, comments included, and of every file under `tests/` (since Phase 150 G2 also of every `.github/workflows/*.yml` and every file under `scripts/`). A sweep invocation on a logical line is a violation unless that line is part of one of the allowed strings. A comment that quotes the sweep command is therefore a violation; the job and hook comments describe the sweep in words.

3. Commands from YAML (Phase 150 G2). Every hook's `entry` joined with its `args`, and every workflow step's parsed `run` value (a folded block scalar arrives joined; a literal block is folded at backslash continuations only), are checked with the same matcher, the two allowed places exempt, so a sweep split across `entry` and `args` or over the lines of a folded `run:` scalar is caught.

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
- [x] Task 140.130: After merge: confirm the first push-to-`dev` run includes a green `lint-corpus` job; close out this plan to `done`. Done 2026-12-12: run 49018866727 on squash `93d4995b`, `lint-corpus` green (`linted=194 failed=0 skipped=0 layout=0`).

#### Phase 150: Review fixes

- [x] Task 150.100: E1: give every run on `dev` its own concurrency group (`github.run_id` in place of `github.ref` for `refs/heads/dev`, the event kept in the group), because GitHub keeps at most one running and one pending run per group and cancels an older pending run whatever `cancel-in-progress` says; update the `ci.yml` comment, the ACC-002 pin, ACC-002 (dated amendment), REQ-011, Design Notes, AGENTS.md, CHANGELOG.md and the DEC text that explains the concurrency.
- [x] Task 150.110: E2: when `PRE_COMMIT_TO_REF` is empty or unset for a push to `dev` (pre-commit's whole-history branch, which sets only the remote branch), the guard runs the command instead of refusing; change the empty-`to_ref` case of the refusal test, add a test for this case, and update the descriptions that name it.
- [x] Task 150.120: G1 (document only, owner choice): staged but uncommitted changes are swept too (pre-commit stashes only unstaged changes); document it in AGENTS.md, README.md, CHANGELOG.md `[Unreleased]`, the hook description and the Design Notes limitations.
- [x] Task 150.130: G2: widen the REQ-013 text scan to every `.github/workflows/*.yml` and every file under `scripts/`, and add a YAML-level check (each hook's `entry` plus `args`, each workflow step's parsed `run` value) with the two allowed places exempt; negative in-memory fixtures for `args: [...]` and a folded block `run:` scalar.
- [x] Task 150.140: D1: correct the "first pushed ref" wording (pre-commit skips deletions and refs with nothing new to check and checks the first remaining ref, in the order git passes them, not the command-line order) and the "commit the remote already has" limitation (only a push that creates `dev` at commits the remote already has runs no hook; a fast-forward of an existing `dev` is checked) in AGENTS.md, README.md, CHANGELOG.md, the hook description, Design Notes and the DEC 9c687bb1 Updates entry; keep "push `dev` on its own".
- [x] Task 150.150: D2: move the "gap is closed" bullet out of AGENTS.md "Still genuinely missing / not yet done".
- [x] Task 150.160: S1: move `_clean_git_env` into the shared test-support module `tests/_git_env.py` and import it from both test files.
- [x] Task 150.170: S2: make `test_no_unskipped_push_to_dev` a regex over `git push ... dev` forms (flags, a variable remote, `HEAD:dev`, `refs/heads/dev`), excluding `--delete`.
- [x] Task 150.180: I1: the refusal test also asserts the refused SHA in the message.
- [x] Task 150.190: I2: CHANGELOG.md `[Unreleased]`: the new capabilities under `### Added`, the concurrency change and the `release.sh` skip under `### Changed`.
- [x] Task 150.200: I3: "about 4 minutes" becomes "about 3 to 4 minutes" (measured 2026-12-12) wherever the sweep duration is stated so.
- [x] Task 150.210: I4: a `ci.yml` comment that `lint-corpus` runs in parallel with `build` (no `needs:`) so the release wait is not lengthened.
- [x] Task 150.220: Phase-end gate and Progress update.
- [x] Task 150.230: E2 safe variant (owner decision): in the whole-history case, compare `PRE_COMMIT_LOCAL_BRANCH` (when set and resolvable to a commit) with `HEAD` and refuse a different commit; run as before when it resolves to `HEAD`, is unset or empty, or cannot be resolved. Verify what `PRE_COMMIT_LOCAL_BRANCH` holds (pre-commit 4.6.1 source and a local bare remote), add tests, update the descriptions of the case.

#### Phase 160: Second review fixes (re-review of `3fd2f089..HEAD`)

- [x] Task 160.100: D1: AGENTS.md, the "No table-of-contents generation for `.specmgr/` content" bullet: replace the stale reference to the "Still genuinely missing" section above with a reference to the parseability paragraph under "Developer Commands" (moved there by Task 150.150).
- [x] Task 160.110: D2: plan "Current Status": state that Task 150.230 is committed (`4161cfbf`) and pushed, that Phase 160 is done, and that only Task 140.130 remains.
- [x] Task 160.120: D3: plan "Related PRs / Commits": add `3fd2f089` (ACC-003/ACC-004 record), `bea82552` (Phase 150), `4161cfbf` (Task 150.230), the Phase 160 plan commit and the Phase 160 implementation commit.
- [x] Task 160.130: D4: plan "Decisions Made": add a dated "amended by Phase 150 E1 (run id in the group)" note to "Manual runs are invisible to the release gate (Task 100.130)" (the statement that a later push cannot cancel it is wrong: a newer pending run cancels an older pending run in the same group) and to "No cancellation on dev; event in the concurrency group", in the style of the existing superseded notes.
- [x] Task 160.140: G1: `tests/test_pre_push_dev_only_sh.py`: pin that `PRE_COMMIT_TO_REF` wins over `PRE_COMMIT_LOCAL_BRANCH` whenever it is set: `TO_REF` resolving to `HEAD` with `LOCAL_BRANCH` naming another commit runs the command; `TO_REF` naming another commit with `LOCAL_BRANCH=HEAD` is refused, the message naming the `TO_REF` commit.
- [x] Task 160.150: G2: `tests/test_release_sh.py`: make `_is_push_to_dev` / `test_no_unskipped_push_to_dev` see backslash-continued commands (join continuation lines into logical lines, reusing or sharing the continuation-aware helper of `tests/commands/test_lint.py` where practical), and add a table case with the `dev` refspec on a continuation line.
- [x] Task 160.160: S1: `tests/test_pre_push_dev_only_sh.py`: remove the duplication between `test_a_push_to_dev_without_a_pushed_commit_runs_the_command` and `test_a_whole_history_push_with_an_unset_or_unresolvable_local_side_runs_the_command` (fold the empty/unset `TO_REF` variants into the newer test, or reduce the older one to the no-local-side case), and make its docstring state the Task 150.230 rule.
- [x] Task 160.170: I1: `scripts/pre_push_dev_only.sh`: separate stderr notes for "the local side resolves to HEAD" and "no comparable pushed commit (unset, empty or unresolvable)"; adjust tests that assert the note.
- [x] Task 160.180: I2: README.md: the whole-history run cases name "unset or empty" too, matching AGENTS.md, the script header and Design Notes.
- [x] Task 160.190: I3: `tests/commands/test_lint.py`: drop the redundant `assertIn` on the concurrency group (implied by the exact `assertEqual`) and put the explanation in a comment on the constant.
- [x] Task 160.200: Phase-end gate (ruff format/check, vulture, `pytest -n auto`, `specmgr docs`/`mcp-docs`/`harness-bundle` no diff, `specmgr lint` of this README) and Progress update.

## Progress

### Current Status

**As of 2026-12-12**: Closed out to `done`. PR #302 was merged to `dev` as squash `93d4995b` (tree identical to the branch head `ad977665`); GitHub issue #240 is closed. The first push-to-`dev` run of "Lint and Test" on `93d4995b` (run 49018866727) ran the `lint-corpus` job green (`linted=194 failed=0 skipped=0 layout=0`), which completes Task 140.130. The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the v0.41.0 release window. The historical record lives in the dated Updates entries below; nothing remains in this feature.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-12T20:06:02.000Z - Closeout: PR #302 merged to dev, status review -> done, issue #240 closed

- Merge: `gh pr view 302` reports `MERGED`, squash `93d4995b38d6d34dafdaeb027507593e075efed8`; `git ls-remote origin dev` showed `93d4995b` at the tip; `git diff ad977665 93d4995b --stat` was empty (the squash carries the branch head's tree).
- Task 140.130: the push to `dev` started "Lint and Test" run 49018866727 on `93d4995b`; its `lint-corpus` job ran 2026-12-12 19:53:24Z to 19:56:54Z (about 3.5 minutes) and passed with `summary: linted=194 failed=0 skipped=0 layout=0`. `plantuml-parser` and `build (3.13)` were green at the time of this record; `build (3.11)` and `build (3.12)` were still running.
- Gate attribution: the branch `feat-240-full-corpus-lint` matches the folder id exactly, so the release precheck attributes PR #302 to this folder.
- After Phase 160, `ad977665` reflowed the README.md pre-push paragraph and named feat-218 as the origin in the `tests/_shell_lines.py` docstring (no behaviour change).
- The PR was merged by the agent session on the owner's explicit instruction (SOP 1e6d965c names the merge a user action; deviation reported to the owner).

#### 2026-12-12 19:10:15.000Z - Phase 160 done: second review fixes

- D1 (Task 160.100): AGENTS.md, the "No table-of-contents generation for `.specmgr/` content" bullet now points at the parseability paragraph ("The in-tree spec artifacts are checked for parseability") under "Developer Commands" instead of the "Still genuinely missing" section.
- D2 (Task 160.110): Current Status names `4161cfbf` as committed and pushed, Phase 160 as done, and Task 140.130 as the only remaining task.
- D3 (Task 160.120): Related PRs / Commits lists `3fd2f089`, `bea82552`, `4161cfbf`, `c7a147dc` and the Phase 160 implementation commit.
- D4 (Task 160.130): dated "Amended on 2026-12-12 18:20:00.000Z by Phase 150 E1 (run id in the group)" notes on "Manual runs are invisible to the release gate (Task 100.130)" and "No cancellation on dev; event in the concurrency group": a newer pending run cancels an older pending run in the same group whatever `cancel-in-progress` says, so only the run id in the group keeps every run on `dev`.
- G1 (Task 160.140): new `test_the_pushed_commit_wins_over_the_local_side` in `tests/test_pre_push_dev_only_sh.py`: `PRE_COMMIT_TO_REF` at `HEAD` with `PRE_COMMIT_LOCAL_BRANCH` at another commit runs the command (no whole-history note); `TO_REF` at another commit with `LOCAL_BRANCH=HEAD` exits 1 naming the `TO_REF` commit. Verified by a temporary swap (the local side read whenever set): the test failed, then the script was restored. The helper `_whole_history_push` is now `_push_to_dev`, since it also serves this case.
- G2 (Task 160.150): the continuation fold moved from `tests/commands/test_lint.py` to the new support module `tests/_shell_lines.py` (`logical_line_spans`, `logical_lines`; not a `test_*.py` file, so the `docs/GENERATED.md` count is unchanged); `tests/test_release_sh.py` gains `_dev_pushes` (logical lines, comments excluded), used by `test_no_unskipped_push_to_dev` and `test_the_dev_push_matcher`, which has two new cases with the `dev` refspec on a continuation line.
- S1 (Task 160.160): `test_a_push_to_dev_without_a_pushed_commit_runs_the_command` removed; its cases (empty and unset `PRE_COMMIT_TO_REF`, a redirecting `SPECMGR_DOCS_DIR`) are folded into `test_a_whole_history_push_with_an_unset_or_unresolvable_local_side_runs_the_command` (2 x 3 subtests), whose docstring states the Task 150.230 rule.
- I1 (Task 160.170): `scripts/pre_push_dev_only.sh` prints one note when the local side resolves to `HEAD` (`... its local side <ref> is the checked-out HEAD; checking the working tree.`) and another when there is no comparable pushed commit (`... names no comparable pushed commit (local side unset, empty or unresolvable); checking the working tree.`); the header says a note names which case applies and that `PRE_COMMIT_LOCAL_BRANCH` is read only when `PRE_COMMIT_TO_REF` is unset or empty. Both tests assert their note and the absence of the other. No description quoted the old note verbatim, so none other changed.
- I2 (Task 160.180): README.md: "when it is `HEAD`, is unset or empty, or cannot be resolved".
- I3 (Task 160.190): `test_concurrency_group_carries_the_event_and_dev_is_never_cancelled` keeps only the exact `assertEqual`; the comment on `_CI_CONCURRENCY_GROUP` explains the event and the dev run id.
- Gate (Task 160.200): `ruff format --check` (2602 files already formatted), `ruff check` (all checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0); `pytest -n auto --cov=src --cov-report=`: 7351 passed, 18 skipped, 15860 subtests passed, 0 failed; `specmgr docs`, `mcp-docs`, `harness-bundle` left no diff; `bash -n scripts/pre_push_dev_only.sh` ok; `specmgr lint` of this README: `linted=1 failed=0`.

#### 2026-12-12 19:00:00.000Z - Task 150.230 done: E2 safe variant

- Source (pre-commit 4.6.1, `pre_commit/commands/hook_impl.py` `_pre_push_ns`): each line of git's pre-push stdin is split as `local_branch, local_sha, remote_branch, remote_sha`, and the whole-history branch passes `local_branch` unchanged to `_ns`; `run.py` exports it as `PRE_COMMIT_LOCAL_BRANCH` (together with the remote branch, name and URL). So it holds the local side of the refspec exactly as git passes it, not a resolved commit.
- Empirical, against a local bare remote, re-created empty before each push, with a pre-push hook printing the variables: `git push r dev` gave `LOCAL=refs/heads/dev`; `git push r HEAD:dev` gave `LOCAL=HEAD`; `git push r <sha>:refs/heads/dev` gave `LOCAL=<sha>`; `git push r HEAD~1:refs/heads/dev` gave `LOCAL=HEAD~1`; every case had `REMOTE=refs/heads/dev` and no `PRE_COMMIT_TO_REF`. Every one of these resolves with `git rev-parse --verify --quiet "<value>^{commit}"`.
- `scripts/pre_push_dev_only.sh`: in the whole-history case it resolves `PRE_COMMIT_LOCAL_BRANCH` (`... || local_commit=""`, so an unresolvable name cannot abort the script under `set -euo pipefail`; stderr of `rev-parse` discarded). A commit other than `HEAD` is refused, exit 1, with `refusing to push <ref> (<commit>) to dev: it is not the checked-out HEAD (<head>).` and the existing fix lines; `HEAD`, unset, empty or unresolvable run the command with the existing stderr note. Header comment updated.
- End to end with real pre-commit 4.6.1 and the guard as hook entry (an empty bare remote each time): on `dev`, `git push r dev` and `git push r HEAD:dev` ran the command; `git push r <HEAD~1 sha>:refs/heads/dev` was refused (`Failed`, the message naming the sha and `HEAD`); on another branch with a newer commit, `git push r dev` was refused (`refusing to push refs/heads/dev (<sha>) to dev ...`).
- Tests (`tests/test_pre_push_dev_only_sh.py`, 3 new, branch `pushed` instead of `dev` so a machine whose `init.defaultBranch` is `dev` cannot break `git branch -f`): local side resolving to `HEAD` (`refs/heads/pushed`, `HEAD`, the sha) runs; resolving to another commit (`refs/heads/pushed`, `HEAD~1`, the sha) exits 1 with the ref, its commit and `HEAD` named, nothing run; unset, empty and `refs/heads/no-such` run. The earlier no-`LOCAL_BRANCH` test stays green.
- Docs: AGENTS.md (step 2 of the guard), README.md, CHANGELOG.md `[Unreleased]` `### Added`, the hook description in `.pre-commit-config.yaml` (no line with the lint command and a sweep flag), Design Notes step 2 (dated amendment). The DEC 9c687bb1 Updates entry does not mention the whole-history case and is unchanged.
- Gate: `ruff format --check` (2601 files already formatted), `ruff check` (all checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0); `pytest -n auto --cov=src --cov-report=`: 7351 passed, 18 skipped, 15857 subtests passed, 0 failed; `pre-commit validate-config` ok; `pre-commit run --hook-stage pre-push --all-files` ran only `specmgr full-corpus lint sweep (pre-push, dev only)...Passed`; `bash -n scripts/pre_push_dev_only.sh` ok; `specmgr docs`, `mcp-docs`, `harness-bundle` left no diff; `specmgr lint` of this README and the DEC: `linted=2 failed=0`.

#### 2026-12-12 18:20:00.000Z - Phase 150 done: review fixes

Every finding was checked against the code first; all were confirmed, and D1 turned up a second wrong statement that is corrected with it.

- E1 (Task 150.100): confirmed (GitHub keeps one running and one pending run per concurrency group and cancels an older pending run whatever `cancel-in-progress` says). `ci.yml` group is now `${{ github.workflow }}-${{ github.event_name }}-${{ github.ref == 'refs/heads/dev' && github.run_id || github.ref }}`, `cancel-in-progress` unchanged; comment rewritten. Pin `_CI_CONCURRENCY_GROUP` plus an assert on the `run_id` part (`tests/commands/test_lint.py`); REQ-011 reworded, ACC-002 amended in place with a dated note, Design Notes amended; AGENTS.md (new full-corpus paragraph, see D2) and CHANGELOG.md `### Changed` explain it. The DEC 9c687bb1 entry does not describe the concurrency, so nothing changed there for E1.
- E2 (Task 150.110): confirmed in `pre_commit/commands/hook_impl.py` (4.6.1, `_pre_push_ns`): when the first new ancestor is a root commit, pre-commit calls `_ns(all_files=True, remote_branch=..., local_branch=..., remote_name=..., remote_url=...)` with no `from_ref`/`to_ref`; `run.py` then sets `PRE_COMMIT_REMOTE_BRANCH`/`LOCAL_BRANCH`/`REMOTE_NAME`/`REMOTE_URL` but not `PRE_COMMIT_FROM_REF`/`TO_REF`, and (`all_files`) stashes nothing. Reproduced with pre-commit 4.6.1 against a local bare remote: `git push r HEAD:refs/heads/dev` to an empty remote gave `REMOTE=refs/heads/dev TO=unset FROM=unset`. `scripts/pre_push_dev_only.sh` now runs the command (with a one-line note on stderr) when `PRE_COMMIT_TO_REF` is empty or unset; the refusal message names the refused commit unconditionally. `tests/test_pre_push_dev_only_sh.py`: the empty-`to_ref` subcase left the refusal test; new `test_a_push_to_dev_without_a_pushed_commit_runs_the_command` (empty and unset, with a redirecting `SPECMGR_DOCS_DIR`). Script header, hook description, AGENTS.md, README.md, CHANGELOG.md and Design Notes describe the case.
- G1 (Task 150.120): confirmed (`staged_files_only._unstaged_changes_cleared` diffs the working tree against `git write-tree`, i.e. stashes unstaged changes only). Documented, not guarded (see Decisions Made): AGENTS.md, README.md, CHANGELOG.md `[Unreleased]`, the hook description and the Design Notes limitations.
- G2 (Task 150.130): confirmed (the scan read only `.pre-commit-config.yaml`, `ci.yml` and `tests/`). New `_sweep_scan_targets` adds every `.github/workflows/*.yml`/`*.yaml` (only `ci.yml` has an allowed place) and every file under `scripts/` (no `__pycache__`); new YAML-level layer `_hook_sweep_violations` (each hook's `entry` plus `args`) and `_workflow_sweep_violations` (each step's parsed `run` value, logical lines), both exempting the allowed places by YAML position (`_yaml_position`, since two compositions build different node objects). A literal block's newlines are not folded (they separate shell commands; folding them would join a lint line with an unrelated flag), only its backslash continuations; a folded `>` scalar arrives joined from the parser. New tests: `test_the_scan_covers_every_workflow_scripts_and_tests`, and 7 negatives/controls (`args: [--all]` on the `specmgr-lint` hook, `run: >` and `run: >-` split over two lines, the literal-block control, the allowed hook with extra args, the sweep job in another workflow, a sweep in a script), fixtures in memory from `_LINT_CMD`/`_SWEEP_FLAGS`. REQ-013 now names the scanned places.
- D1 (Task 150.140): confirmed and widened. `_pre_push_ns` skips a deletion (`local_sha == Z40`) and, for a new remote branch (or an old remote commit missing locally), a ref with no commit absent from the remote-tracking refs; it returns the first remaining ref. The order is git's, not the command line's: with `aaa` and `dev` both updated, `git push r HEAD:aaa HEAD:dev` and `git push r HEAD:dev HEAD:aaa` both checked `refs/heads/aaa`. The same experiment showed the Phase 110 limitation was overstated: a fast-forward of an existing remote `dev` to an already pushed commit IS checked (`REMOTE=refs/heads/dev TO=<sha> FROM=<sha>`); only creating `dev` at commits the remote already has runs no hook (reproduced: `HEAD:refs/heads/dev2` at a pushed commit, no hook output). Both statements corrected in AGENTS.md, README.md, CHANGELOG.md, the hook description, Design Notes (dated notes) and the DEC 9c687bb1 Updates entry (generic `edit`, `type="dec"`; the change shows in this worktree's `git status`). "Push `dev` on its own" kept.
- D2 (Task 150.150): the "gap is closed" bullet left "Still genuinely missing / not yet done" (only the `ac` bullet remains); its content is a new paragraph in the pre-commit section of AGENTS.md, ahead of the pre-push paragraph, now with the concurrency note.
- S1 (Task 150.160): `_clean_git_env` moved to `tests/_git_env.py` as public `clean_git_env` (docstring kept); `tests/test_release_sh.py` and `tests/test_pre_push_dev_only_sh.py` import it. Not a `test_*.py` file, so the `docs/GENERATED.md` count (548) is unchanged; `specmgr docs` left no diff.
- S2 (Task 150.170): `test_no_unskipped_push_to_dev` uses `_is_push_to_dev`: a `git push` up to the end of the shell command, tokens unquoted, a refspec `\+?(?:[^:\s]+:)?(?:refs/heads/)?dev` (so `dev`, `HEAD:dev`, `refs/heads/dev`, `+dev`, any flags, a variable remote), `--delete`/`-d`/`:dev` excluded. New `test_the_dev_push_matcher` (6 positive, 9 negative lines, including the release's `main` and tag pushes and the `--delete` cleanup). `release.sh` still yields exactly the skipped push.
- I1 (Task 150.180): the refusal test asserts `refusing to push <first sha> to dev`.
- I2 (Task 150.190): CHANGELOG.md `[Unreleased]` now has `### Added` (the `lint-corpus` job, the `workflow_dispatch` trigger, the pre-push hook and guard with its limitations, the action for existing clones) and `### Changed` (the concurrency change, the `release.sh` skip); every diff hunk ends before `## [0.40.0] - 2026-12-12`.
- I3 (Task 150.200): "about 3 to 4 minutes ... measured 2026-12-12" in AGENTS.md and in the Decisions Made entry of this plan; no other occurrence.
- I4 (Task 150.210): the `lint-corpus` comment says the job has no `needs:` on purpose and runs in parallel with `build`, so the release wait is not lengthened; no comment quotes the sweep command.
- Gate (Task 150.220): `ruff format --check` (2601 files already formatted), `ruff check` (all checks passed), `vulture src/ whitelist.py --min-confidence 60` (exit 0); `pytest -n auto --cov=src --cov-report=`: 7348 passed, 18 skipped, 15848 subtests passed, 0 failed; `specmgr docs`, `mcp-docs`, `harness-bundle` left no diff; `pre-commit validate-config` ok; `pre-commit run --hook-stage pre-push --all-files` ran only `specmgr full-corpus lint sweep (pre-push, dev only)...Passed`; `ci.yml` parses with `yaml.safe_load`; `bash -n scripts/pre_push_dev_only.sh` ok; `specmgr lint` of this README and the DEC: `linted=2 failed=0`; `grep -in nightly AGENTS.md` finds nothing.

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

#### 2026-12-12 19:00:00.000Z - Whole-history push to dev: compare the local side with HEAD (E2, safe variant)

Owner decision; supersedes "Whole-history push to dev is swept, not refused (E2)". When pre-commit names no pushed commit, the guard compares the local side of the refspec (`PRE_COMMIT_LOCAL_BRANCH`) with `HEAD`: a commit other than `HEAD` is refused with the REQ-007 message, so pushing another branch or commit to an empty remote's `dev` no longer sweeps the wrong tree. Only when the local side resolves to `HEAD`, is unset or empty, or cannot be resolved does the guard sweep the working tree as it is; refusing in those cases would block a correct push on information pre-commit does not give.

#### 2026-12-12 18:20:00.000Z - Staged but uncommitted changes: documented, not guarded (G1)

Owner decision. pre-commit stashes only unstaged changes, so the pre-push sweep also reads staged but uncommitted changes and can pass or fail on content that is not pushed. The guard does not refuse such a push; the behaviour is documented as a known limitation (AGENTS.md, README.md, CHANGELOG.md, the hook description, Design Notes). CI, which sweeps the pushed commit, stays the authoritative gate.

#### 2026-12-12 18:20:00.000Z - Whole-history push to dev is swept, not refused (E2)

Superseded on 2026-12-12 19:00:00.000Z by "Whole-history push to dev: compare the local side with HEAD (E2, safe variant)". Owner decision. When pre-commit names no pushed commit (a push carrying the remote's whole history), the guard cannot compare with `HEAD` and runs the sweep on the working tree as it is, with a one-line note on stderr. A stricter variant (comparing `PRE_COMMIT_LOCAL_BRANCH` with `HEAD`) was not built, since the owner asked to run the sweep in this case.

#### 2026-12-12 18:20:00.000Z - YAML-level run check folds literal blocks at continuations only (G2)

The parsed `run` value is checked per logical line, not with every newline folded: a folded `>` scalar arrives joined from the parser, so a command split over its lines is caught, while the lines of a literal `|` block are separate shell commands, and joining them would flag a lint line next to an unrelated flag of another command. Pinned by `test_a_literal_block_run_scalar_is_folded_at_continuations_only`.

#### 2026-12-12 16:41:18.841Z - One combined commit for Phases 100 to 120

Owner decision. The feat-218 REQ-011 pin rejected the two new sweep invocations (the `lint-corpus` step and the `specmgr-corpus-sweep` hook entry), so a commit of Phase 100 or 110 alone would have carried a red test suite and failed the pre-commit `pytest` hook. Phases 100, 110 and 120 therefore stay uncommitted until the amended pin is in place and go into one commit after Phase 120.

#### 2026-12-12 16:41:18.841Z - Allowed places matched by YAML node position, not by string

The amended pin allows a sweep line only when it lies inside the YAML scalar node of an allowed place (by the node's start and end marks), not when its text equals an allowed string. A string match would accept the allowed run line copied into another job or a comment that repeats the allowed line verbatim; the position match rejects both, and a trailing comment after an allowed value that quotes the sweep is rejected by checking the text outside the node on the same line.

#### 2026-12-12 16:33:05.988Z - Hook name describes the sweep in words; guard rejects an empty command

The Design Notes sketch named the hook after the sweep command itself. That name line carries the command and a sweep flag, and the Phase 120 text scan treats every such line outside the two allowed strings as a violation, so the hook is named `specmgr full-corpus lint sweep (pre-push, dev only)`; the id and entry are unchanged. The guard also exits 2 with a usage message when it is called without a command, so a broken entry fails loudly instead of running `env` with no arguments (which would print the environment and exit 0).

#### 2026-12-12 16:00:27.722Z - Manual runs are invisible to the release gate (Task 100.130)

Amended on 2026-12-12 18:20:00.000Z by Phase 150 E1 (run id in the group). This entry's statement that, with `cancel-in-progress` false on `dev`, a later push cannot cancel the bump commit's run is wrong: GitHub keeps at most one running and one pending run per concurrency group and cancels an older pending run when a newer one arrives, whatever `cancel-in-progress` says. Since Phase 150 every run on `dev` has a group of its own (`github.run_id` in place of the ref), so no run on `dev` is ever cancelled; the rest of this entry (run selection by `release.sh`, the event in the group, the timeout) stands. Confirmed against `scripts/release.sh`: `latest_dev_run_tsv` selects only runs with `headBranch == "dev"`, `name == "Lint and Test"` and `event == "push"`, and it is the only run lookup behind `wait_for_dev_ci` (`stage_commit_push`), the `stage_precheck` green check and the status report. A manual run has event `workflow_dispatch` and is never selected, so it can neither satisfy nor fail the gate. With `github.event_name` in the concurrency group, a manual run and a push run on the same ref are in different groups, so a manual run on `dev` can no longer cancel the bump commit's push run (which `wait_for_run` would report as failed with conclusion `cancelled`), and with `cancel-in-progress` false on `dev` a later push cannot cancel it either. The job's `timeout-minutes: 20` stays inside `DEV_CI_TIMEOUT_MIN=40`. No `release.sh` change is needed for this; the Phase 110 `SKIP=specmgr-corpus-sweep` change is unrelated to run selection.

#### 2026-12-12 09:23:43.156Z - Hook sweeps without local configuration

The pre-push hook sets `SPECMGR_DOCS_DIR=docs` and `SPECMGR_FEAT_DIR=.specmgr/feat` explicitly, so neither the environment nor a local `.env` (which `load_dotenv` never lets override an already-set variable) can make it sweep a different tree than CI. The test-only `SPECMGR_TESTS_NO_DOTENV` sentinel was considered and rejected: it exists for the coverage-badge hook's source-less test re-run (feat-185-uc-diagrams Phase 145, amendment C) and is documented as never set outside test runs, and reusing it would have required rewording its description in `_envregistry.py`, `server.json` and README.md. Owner decision.

#### 2026-12-12 09:23:43.156Z - Refuse a push to dev of a commit other than HEAD

The sweep reads the working tree. Checking it against a different pushed commit would report on the wrong content, so the guard refuses with a message instead of skipping silently. `git push origin HEAD:dev` from a worktree is unaffected, and `git push --no-verify` stays the bypass.

#### 2026-12-12 09:23:43.156Z - No cancellation on dev; event in the concurrency group

Amended on 2026-12-12 18:20:00.000Z by Phase 150 E1 (run id in the group). `cancel-in-progress: false` alone does not keep every run on `dev`: GitHub keeps at most one running and one pending run per group and cancels an older pending run when a newer one arrives. The group therefore carries `github.run_id` in place of the ref for `dev`, so every run on `dev` is alone in its group and is never cancelled; the event stays in the group. Every push to `dev` keeps its own complete run, so a defect is reported on the commit that caused it, and the release bump's run cannot be cancelled by a later push or by a manual run. The cost is one extra run per closely spaced push to `dev`, which is rare.

#### 2026-12-12 09:23:43.156Z - release.sh skips the local sweep

Supersedes the earlier "No release.sh change" decision. The release push would otherwise run the sweep twice (locally, then in CI), and a local failure after the commit would leave a bump that `stage_commit_push` cannot resume from. CI runs the sweep on the bump commit and `wait_for_dev_ci` waits for it, so the skip loses no coverage.

#### 2026-12-12 09:02:54.319Z - No release.sh change

Superseded on 2026-12-12 09:23:43.156Z by "release.sh skips the local sweep". The release is gated: `stage_commit_push` waits through `wait_for_dev_ci` for the "Lint and Test" push run on the bump commit to pass, and `stage_precheck` requires the latest dev push run to be green. A `lint-corpus` job in that workflow is therefore part of the release gate, and no separate sweep step is needed in `release.sh`.

#### 2026-12-12 09:02:54.319Z - Pre-push stage, not pre-commit, for the local hook

Owner decision. The sweep takes about 3 to 4 minutes (measured 2026-12-12), so it runs once per push to `dev`, not on every commit. A release's own push skips it (see "release.sh skips the local sweep").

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
- 3fd2f089: Tasks 140.110/140.120 record (ACC-003/ACC-004 CI evidence).
- bea82552: Phase 150 (post-implementation review fixes).
- 4161cfbf: Task 150.230 (whole-history push to `dev` of a commit other than `HEAD` refused).
- c7a147dc: Phase 160 plan (second review fixes).
- 8c1c8461: Phase 160 implementation (second review fixes).
- ad977665: README.md reflow and `tests/_shell_lines.py` docstring origin.
- 93d4995b: squash merge of PR #302 into `dev`.
