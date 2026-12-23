---
classification: null
created: '2026-12-23T11:32:01.918+01:00'
id: feat-325-hooks-all-extras
status: done
type: feat
updated: '2026-12-23T11:32:23.138+01:00'
version: 1.0.0
---

# Feature: Run every local pre-commit hook with uv run --all-extras

## Plan

### Overview

After feat-318-reuse added `reuse` to the `test` extra, the `reuse-lint-file` and `reuse-lint` pre-commit hooks failed with "Failed to spawn: reuse" in every clone and worktree synced before that change. The hooks ran `uv run --frozen <tool>`, and `uv run` without `--all-extras` does not install extras. The other local hooks (vulture and pytest from the `test` extra; specmgr, which needs `cli`/`mcp`) had the same gap and only worked because their tools had been installed long before. This feature makes every local hook run `uv run --frozen --all-extras ...`, so uv installs a tool added to an extra by itself, pins the rule with a test, and aligns the release precheck, the release SOP and the developer documentation.

This plan is a retroactive record: the work was done on the branch `feat-0-hooks-all-extras` without an issue or a plan, and merged as PR #325. The feature id uses the PR number, since no issue exists for the work; the follow-ups are GitHub issue #327.

### Requirements

- REQ-001: Every local pre-commit hook that runs a tool through uv must use `uv run --frozen --all-extras`, so uv installs a tool added to an extra without a manual `uv sync`.
- REQ-002: A test must fail when a local hook runs uv without `--frozen` and `--all-extras`, with `--no-sync`, through `uvx`, or through another uv subcommand, and it must not skip a uv call it cannot parse.
- REQ-003: The `reuse lint` step of `scripts/release.sh precheck` and its manual fallback in the release SOP 98537416 must use `--all-extras`.
- REQ-004: The developer commands in `README.md`, `AGENTS.md` and `CONTRIBUTING.md` and the fix hints of the generated-documentation checks that run a tool from an extra must use `--all-extras`; a command that needs no extra says why.
- REQ-005: The change must be recorded in `CHANGELOG.md` under `[Unreleased]`.

### Acceptance Criteria

- [x] ACC-001: With `reuse` uninstalled, `uv run --frozen reuse` fails to spawn, and the `reuse-lint` hook still passes and installs `reuse` again.
- [x] ACC-002: `tests/test_pre_commit_all_extras.py` passes on the repository's `.pre-commit-config.yaml` and fails when a real hook drops the flag (checked on `vulture` and on the second call of the coverage-badge `bash -c` entry).
- [x] ACC-003: The checker in `tests/test_pre_commit_all_extras.py` accepts 9 correct and rejects 13 incorrect sample hooks, each rejection for the intended reason.
- [x] ACC-004: `scripts/release.sh precheck` runs `uv run --frozen --all-extras reuse lint`, its fake-`uv` test in `tests/test_release_sh.py` matches, and the release SOP fallback names the same command.
- [x] ACC-005: All pre-commit hooks, including the full test suite, pass on every commit of the branch, and CI passes on Python 3.11, 3.12 and 3.13.

### Scope

#### Included

- The `entry` of every local hook in `.pre-commit-config.yaml` (30 uv calls in 29 hooks, including the `license-headers` hook feat-322 added), and a comment above the local hooks that states the rule, its test and its side effects.
- `tests/test_pre_commit_all_extras.py`, the rule test with its own accepted and rejected sample hooks.
- `scripts/release.sh` precheck `reuse lint`, its test, and the manual fallback in SOP 98537416 (with an Updates entry).
- The developer commands in `README.md`, `AGENTS.md`, `CONTRIBUTING.md` (which now runs `pytest`, like CI), the hints in `scripts/check_generated_test_count.py` and the `docs/GENERATED.md` header written by `commands/docs.py`.
- The `CHANGELOG.md` `[Unreleased]` `Fixed` entry.

#### Explicitly Out Of Scope

- Every item of GitHub issue #327: `pre-commit install` without the flag (the CHANGELOG entry overclaims there; to fix before the next release), the same flag in SOP 1e6d965c and SOP f772476e and in the `REUSE.toml` comment, the harness agents `phase-implementer`/`phase-orchestrator` (with a harness-bundle regeneration), `scripts/check-commit-messages.sh`, the outdated hints in `coverage_badge.py`, `unused_code.py` and `list_feat.py`, hardening of the rule test (`UV_NO_SYNC=1`, `--no-extra`, odd quoting, shell and uv options with values), its convention items, and the `unittest` prerequisite line in `CONTRIBUTING.md`.
- The eval runner `evals/agent-test/run.py`: it imports only the standard library on the host (`mcp` only inside the container), so it needs no extra; `AGENTS.md` says so.
- CI workflows: they run `uv sync --frozen --all-extras` before every plain `uv run --frozen`, and `uv run` never removes extras.

### Dependencies

#### Depends On

- FEAT feat-318-reuse: added `reuse` to the `test` extra and the `reuse` hooks whose failure started this work.
- FEAT feat-322-license: added the `license-headers` hook and the two-line SPDX header, merged into the branch before PR #325.

### Design Notes

The flag goes on every local uv hook, not only the two `reuse` hooks, because every one of them runs a tool from an extra; a hook without it fails the first time its extra gains a tool. `uv run --all-extras` syncs inexactly: it installs what is missing and never removes anything, so a fully synced checkout is unchanged and pays only a short check. In a checkout never synced with all extras, the first hook run installs every extra, `similarity` (fastembed) and `dev` included; `dev` puts its own `uv` into `.venv/bin`.

The rule test splits each local hook's command line (`entry` plus `args`, and the script of a `bash -c`/`sh -c`) into shell words with `shlex` and checks every `uv`/`uvx` word: a uv call must be `uv run` with `--frozen` and `--all-extras` and without `--no-sync`; `uvx` and other subcommands are rejected. It also counts the `uv`/`uvx` words in the raw text and fails when the split finds fewer calls, so a spelling it cannot parse fails instead of being skipped. The checker is tested on its own accepted and rejected samples. Known limits (issue #327): a spelling that hides the word `uv` from the raw scan, environment variables such as `UV_NO_SYNC`, and `--no-extra` are not caught; shell options before `-c` and uv options with a value are rejected with a misleading message.

### Related Decisions

- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: enforce doc generation, lint and tests locally via pre-commit hooks, not just CI.
- DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c: REUSE compliance (feat-318), which put `reuse` into the `test` extra.
- DEC e369ee2e-3353-4f92-991c-6367d76d832e: one feature folder per GitHub issue; this plan uses the PR number instead, since the work had no issue.

### Task List

#### Phase 100: Hook rule

- [x] Task 100.100: Add `--all-extras` to the `uv run --frozen` call of every local hook in `.pre-commit-config.yaml`, and a comment above the local hooks stating the rule (commit a2c4bdf4).
- [x] Task 100.110: Update the hook entry pinned in `tests/commands/test_harness_bundle.py`.
- [x] Task 100.120: Verify with `reuse` uninstalled that the `reuse-lint` hook installs it again (ACC-001).

#### Phase 110: First review fixes

- [x] Task 110.100: First `/review-feature` pass on a2c4bdf4: no errors; G1, G2, D1, D2, S1, I1 raised.
- [x] Task 110.110: G1 -- `scripts/release.sh` precheck runs `reuse lint` with `--all-extras`; update the fake-`uv` test (commit b329e8e1).
- [x] Task 110.120: G2 -- add `tests/test_pre_commit_all_extras.py` to pin the rule.
- [x] Task 110.130: D1 -- correct the config comment about specmgr (it needs `cli`/`mcp` and fails with a missing module without them).
- [x] Task 110.140: D2 and S1 -- the developer commands in `README.md`/`AGENTS.md`, the `check_generated_test_count.py` hints and the `docs/GENERATED.md` header use `--all-extras`.
- [x] Task 110.150: I1 -- add the `CHANGELOG.md` `[Unreleased]` `Fixed` entry.
- [x] Task 110.160: Remove the stale local `src/biz/dfch/specmgr/models/adr/` folder (cached `.pyc` files only) that made `specmgr docs` list `adr` among the models.

#### Phase 120: Merge dev (feat-306)

- [x] Task 120.100: Merge `origin/dev` into the branch after CI failed on the test-file count (feat-306 added a test file; commit 621a5607).
- [x] Task 120.110: Regenerate `docs/GENERATED.md` (579 test files; commit 3de973d4).

#### Phase 130: Second review fixes

- [x] Task 130.100: Second `/review-feature` pass: no errors; all first-pass items fixed; G1, G2, D1 to D4, S1, S2, I1, I2 raised.
- [x] Task 130.110: G1, G2, S1, S2, I1 -- rewrite the rule test to split each hook's command line into shell words, check every uv call, forbid `--no-sync`, `uvx` and other subcommands, compare raw uv words with parsed calls, and test the checker on accepted and rejected samples (commit a097ddfd).
- [x] Task 130.120: D1 -- the release SOP 98537416 manual fallback runs `reuse lint` with `--all-extras`, edited with the specmgr `edit` tool, with an Updates entry.
- [x] Task 130.130: D2 -- note in `AGENTS.md` that the eval runner needs no extra (standard library only on the host).
- [x] Task 130.140: D3 -- `CONTRIBUTING.md` commands use `--all-extras` and run `pytest`.
- [x] Task 130.150: D4 and I2 -- exact CHANGELOG wording; the config comment names the `dev` extra.
- [x] Task 130.160: Replace a sample hook that contained a full-corpus sweep command, which `TestLintNoSweepOnCommitPath` forbids in `tests/`.

#### Phase 140: Merge dev (feat-322)

- [x] Task 140.100: Merge `origin/dev` with feat-322 into the branch (commit d9ae34df).
- [x] Task 140.110: Give the new test file the two-line `AGPL-3.0-only` SPDX header (commit 18970c73).
- [x] Task 140.120: Add `--all-extras` to the new `license-headers` hook, which the rule test flagged after the merge.
- [x] Task 140.130: Regenerate `docs/GENERATED.md` (580 test files).

#### Phase 150: Third review, scope and merge

- [x] Task 150.100: Third `/review-feature` pass on a097ddfd and 18970c73: no errors; recommendation "merge after fixes".
- [x] Task 150.110: Decide to merge without further commits and move every third-pass finding into GitHub issue #327.
- [x] Task 150.120: Update the PR #325 description (what, scope, verification, link to #327).
- [x] Task 150.130: PR #325 merged to `dev` as squash 27f48639, identical to the branch head 18970c73.

#### Phase 160: Retroactive documentation

- [x] Task 160.100: Write this plan as `feat-325-hooks-all-extras`, with the PR number as the feature id.
- [x] Task 160.110: Close the plan out to `done` with the generic `set_status` tool once the `dev` push run of "Lint and Test" on 27f48639 passes.

## Progress

### Current Status

**As of 2026-12-23**: Closed out to `done`. Merged as PR #325 (squash 27f48639 on `dev`, identical to the branch head 18970c73); the `dev` push run of "Lint and Test" on 27f48639 passed, including `lint-corpus`, and so did "Commit messages". Every phase is complete. The follow-ups are GitHub issue #327; its first item (the CHANGELOG overclaim about `pre-commit install`) should be fixed before the next release.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-23 11:32:16.137+01:00 - Closeout: status planning -> done

The `dev` push run of "Lint and Test" (run 51306646742) on squash 27f48639 passed on 3.11, 3.12 and 3.13, `plantuml-parser` and `lint-corpus`. The status went planning -> progress -> review -> done with the generic `set_status` tool, following the feat state machine.

#### 2026-12-23 11:32:01.918+01:00 - Retroactive plan written

This plan records the work done on the branch `feat-0-hooks-all-extras` and merged as PR #325, which had neither an issue nor a plan. The id uses the PR number. Phases 100 to 150 describe the work in the order it happened, with the commits.

#### 2026-12-23 11:13:20.000+01:00 - PR #325 merged

PR #325 was merged to `dev` as squash 27f48639; its tree is identical to the branch head 18970c73.

#### 2026-12-23 11:10:13.000+01:00 - Third review; follow-ups in issue #327

The third review found no errors and recommended "merge after fixes". The decision was to merge without further commits; every finding went into GitHub issue #327, and the PR description was updated with the scope.

#### 2026-12-23 10:07:25.000+01:00 - feat-322 merged in, license-headers hook fixed

The merge of `dev` brought in feat-322. The new test file got the two-line SPDX header, and the rule test flagged the new `license-headers` hook, which now uses `--all-extras`. CI passed on 3.11, 3.12 and 3.13.

#### 2026-12-23 10:00:06.000+01:00 - Second review fixes

The rule test was rewritten to parse each hook's command line; the release SOP, `CONTRIBUTING.md`, `AGENTS.md`, the CHANGELOG and the config comment were corrected.

#### 2026-12-23 08:36:08.000+01:00 - dev (feat-306) merged in

CI failed on the test-file count after `dev` gained a test file; `dev` was merged in and `docs/GENERATED.md` regenerated.

#### 2026-12-23 08:00:13.000+01:00 - First review fixes

The release precheck, the rule test, the config comment, the developer commands, the hints and the CHANGELOG entry were added or corrected after the first review.

#### 2026-12-23 07:02:26.000+01:00 - Hook rule implemented

Every local hook runs `uv run --frozen --all-extras`; verified with `reuse` uninstalled.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-23 11:32:01.918+01:00 - Feature id from the PR number

The work had no GitHub issue, so the retroactive plan uses the PR number: `feat-325-hooks-all-extras`. GitHub numbers issues and pull requests in one sequence, so 325 never names an issue too.

#### 2026-12-23 11:10:13.000+01:00 - Merge without the third review's fixes

None of the third review's findings is a defect introduced by this feature: they were already there or harden the new test. They went into GitHub issue #327 instead of another commit and CI round.

#### 2026-12-23 10:00:06.000+01:00 - Eval runner stays without --all-extras

`evals/agent-test/run.py` imports only the standard library on the host, so it needs no extra; `AGENTS.md` says so on its line, and `evals/agent-test/README.md` stays consistent.

#### 2026-12-23 07:02:26.000+01:00 - Every local uv hook, not only the reuse hooks

Every local hook runs a tool from an extra, so each would fail the first time its extra gains a tool; the flag goes on all of them, in the form the `check-notice`, `specmgr-lint` and pre-push hooks already used.

### Related PRs / Commits

- PR #325: build(hooks): run every local uv hook with --all-extras (squash 27f48639 on `dev`).
- Branch commits: a2c4bdf4, b329e8e1, 621a5607 (merge), 3de973d4, a097ddfd, d9ae34df (merge), 18970c73.
- Issue #327: follow-ups to the --all-extras hook rule.
