---
created: '2026-12-10T06:47:33.405Z'
id: feat-297-no-claude-co-author
status: done
type: feat
updated: '2026-12-26T23:59:43.133+01:00'
version: 1.0.0
---

# Feature: Block Co-authored-by Claude Trailers in Commit Messages

## Plan

### Overview

Nothing in this repository checks commit messages. `.pre-commit-config.yaml` holds only file hooks (no `commit-msg` stage), the installed hooks are `pre-commit` only, and CI has no commit-message step. The only thing that keeps a `Co-authored-by: Claude ...` trailer out of a commit is a per-user Claude Code setting (`attribution.commit = ""` in `~/.claude/settings.json`), which the repository does not enforce.

Trailers got through: the squash-merge commits `a902bd72` (PR #287, six trailers) and `d4b561b3` (PR #268, two trailers) on `dev` carried them until the history rewrite of 2026-12-26 (see the Updates entry of 2026-12-26), in both spellings (`Co-Authored-By`, `Co-authored-by`) and with the names `Claude` and `Claude Opus 5.5`. A squash merge copies the branch commits' messages into the merge commit, so a PR-only check is not enough.

This feature ports the check of the sibling repository SpecVwr (`~/src/biz.dfch.SpecVwr`: the `no-claude-co-author` hook in `.pre-commit-config.yaml`, `scripts/check-commit-messages.sh`, `.github/workflows/commit-messages.yml`) and adapts it to this repository (pre-commit is a `uv` dev dependency here, not a `uv tool`).

### Requirements

- REQ-001: A local `commit-msg` pre-commit hook `no-claude-co-author` rejects a commit message that holds a line matching `^\s*co-authored-by:\s*claude`, case-insensitive (`language: pygrep`, `args: [--ignore-case]`, `stages: [commit-msg]`).
- REQ-002: `.pre-commit-config.yaml` sets `default_install_hook_types: [pre-commit, commit-msg]`, so one `pre-commit install` installs both hook types and the existing file hooks stay installed.
- REQ-003: `scripts/check-commit-messages.sh <revision range>` runs the commit-msg hooks of `.pre-commit-config.yaml` over the message of every commit in the range, reports each failing commit (short SHA, subject, hook output) and one summary line, and exits non-zero if any commit fails. It is the single implementation the CI check uses, so local and CI checks cannot drift.
- REQ-004: A CI workflow `.github/workflows/commit-messages.yml` runs the script on `pull_request` (range `base..head`) and on `push` to `dev` and `main` (range `before..after`; only the pushed commit for a new branch, where `before` is all zeros). The push check covers the squash-merge commit message, which the PR check never sees.
- REQ-005: The check blocks only Claude co-author trailers: other co-authors (`Ronald Rink`, `dependabot[bot]`, a future bot identity per feat-148 whose name does not start with `claude`) and other mentions of the word (`CLAUDE.md`, `claude` in the subject or body prose) pass.
- REQ-006: The existing history on `dev` (including `a902bd72` and `d4b561b3`) is never re-checked, and this feature does not rewrite history. (Amended 2026-12-26: by a later maintainer decision the history was rewritten once, on 2026-12-26, which removed these trailers; TXT 7cd46dd3-3d30-4755-a60d-4f5945704d45.)
- REQ-007: AGENTS.md and README.md say that every clone, and the main repository whose `.git/hooks` the worktrees share, must re-run `uv run --frozen pre-commit install` once to get the `commit-msg` hook.

### Acceptance Criteria

- [x] ACC-001: `pre-commit run --hook-stage commit-msg --commit-msg-filename <file>` fails for messages holding `Co-authored-by: Claude <noreply@anthropic.com>`, `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, `CO-AUTHORED-BY: claude`, and an indented trailer, and passes for `Co-authored-by: Ronald Rink <...>`, `Co-authored-by: dependabot[bot] <...>`, a message mentioning `CLAUDE.md`, and a message without trailers (REQ-001, REQ-005).
- [x] ACC-002: After `uv run --frozen pre-commit install`, `.git/hooks/commit-msg` exists and `.git/hooks/pre-commit` still runs the file hooks; a real `git commit` with a Claude trailer is rejected (REQ-001, REQ-002).
- [x] ACC-003: `scripts/check-commit-messages.sh` on a throwaway range holding one good and one bad commit exits 1 and names the bad commit; on `origin/dev~5..origin/dev` (after this feature merges) it exits 0 (REQ-003, REQ-006). Met with one deviation: that window holds `063c1f6c` (feat-307, PR #308, merged 2026-12-15, before the hook existed, two Claude trailers), so it exits 1 on that old commit; the range after it, `063c1f6c..origin/dev`, exits 0 (see the closeout entry).
- [x] ACC-004: The workflow passes on this feature's own PR, and a test push of a bad commit to a scratch PR branch makes it fail (REQ-004).
- [x] ACC-005: A pytest test pins the hook (id, entry, args, stage, `default_install_hook_types`) and runs the pygrep regex over the ACC-001 message table, so a config edit that weakens the rule fails the suite (REQ-001, REQ-002, REQ-005).
- [x] ACC-006: AGENTS.md (Developer Commands and the pre-commit paragraph) and README.md (contributor setup) document the hook, the script, the workflow and the one-time re-install (REQ-007).

### Scope

#### Included

- The `no-claude-co-author` commit-msg hook and `default_install_hook_types`.
- `scripts/check-commit-messages.sh`.
- `.github/workflows/commit-messages.yml`.
- A pytest test for the hook config and regex.
- AGENTS.md, README.md and CHANGELOG.md `[Unreleased]` updates.

#### Explicitly Out Of Scope

- Rewriting history to remove the trailers from `a902bd72` and `d4b561b3` (done later, outside this feature, on 2026-12-26: TXT 7cd46dd3-3d30-4755-a60d-4f5945704d45).
- Checking PR titles/bodies through the GitHub API (the squash-merge commit is checked on push instead).
- Other commit-message rules (Conventional Commits format, sign-off); the hook layout leaves room for them later.
- The feat-148 agent identity work (bot account, `GH_TOKEN`).
- Repository rulesets / branch protection that make the new check required (a manual GitHub setting; noted as a follow-up for the owner).

### Dependencies

#### Depends On

- The sibling repository SpecVwr's implementation as the reference (read-only).

#### Blocks

- None.

### Design Notes

- **Regex**: `^\s*co-authored-by:\s*claude` with `--ignore-case`. Git and GitHub read trailer keys case-insensitively, so both observed spellings must be caught. Anchoring at line start limits the match to trailer lines; prose such as `CLAUDE.md` passes. pygrep fails the hook on any match.
- **pre-commit version**: this repository locks pre-commit 4.6.1 (`uv.lock`), SpecVwr pins 4.7.0. `commit-msg` stages and `default_install_hook_types` exist since 2.x, so no upgrade is needed; set `minimum_pre_commit_version` only if a 4.7-only feature is used.
- **CI install**: use the repository's own locked pre-commit (`uv sync --frozen` then `uv run --frozen pre-commit`), not `uv tool install`, consistent with `ci.yml`. Pin `actions/checkout`/`astral-sh/setup-uv` to the same commit SHAs `ci.yml` uses, `persist-credentials: false`, `permissions: contents: read`, `fetch-depth: 0` (the range needs history).
- **Known commits**: SpecVwr's `--allow-known` list exists for pre-hook commits on an open PR. This repository has no such open PR, and `dev`'s old commits are never in a checked range (PR: `base..head`; push: `before..after`), so the script starts without a `KNOWN` list. Add the option only if an open PR turns out to need it at implementation time (check `gh pr list` then).
- **Shared hooks across worktrees**: worktrees share the main repository's `.git/hooks`. Per AGENTS.md, a dangling `INSTALL_PYTHON` must not be repaired from within a worktree; the re-install is a step for the owner in the main repository (`~/src/biz.dfch.SpecMgr`, `dev`).
- **Hook placement**: put the hook first in the local repo block (it runs only at the `commit-msg` stage, so it does not slow the file hooks; `stages: [commit-msg]` keeps it out of `pre-commit run --all-files`).

### Related Decisions

- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: enforce checks locally via pre-commit hook, not just CI.
- feat-148-agent-identity Task 110.120: an optional bot `Co-authored-by:` trailer must not start with `claude`.

### Task List

#### Phase 100: Local commit-msg hook

- [x] Task 100.100: Add `default_install_hook_types: [pre-commit, commit-msg]` and the `no-claude-co-author` pygrep hook (with an explanatory comment) to `.pre-commit-config.yaml`.
- [x] Task 100.110: Add a pytest test (`tests/test_commit_msg_hook.py`) that loads `.pre-commit-config.yaml`, pins the hook fields and `default_install_hook_types`, and runs the entry regex over the ACC-001 message table (ACC-005).
- [x] Task 100.120: Verify ACC-001 with `pre-commit run --hook-stage commit-msg --commit-msg-filename` over the message table.

#### Phase 105: Keep file hooks out of the commit-msg stage

- [x] Task 105.100: Add top-level `default_stages: [pre-commit]` (with an explanatory comment) to `.pre-commit-config.yaml`, so hooks without their own `stages` (notably the `always_run` hook `specmgr-docs-test-count`) no longer run again at the `commit-msg` stage.
- [x] Task 105.110: Pin `default_stages` in `tests/test_commit_msg_hook.py`, and verify with `pre-commit run --hook-stage commit-msg` that only `no-claude-co-author` runs at that stage.

#### Phase 110: Range check script and CI workflow

- [x] Task 110.100: Add `scripts/check-commit-messages.sh` (executable, `set -euo pipefail`, temp dir with trap, `git rev-list <range>`, per-commit `pre-commit run --hook-stage commit-msg`, `::error::` annotations, summary line, exit status) running pre-commit via `uv run --frozen`.
- [x] Task 110.110: Add `.github/workflows/commit-messages.yml` (PR and push to `dev`/`main` triggers, SHA-pinned actions as in `ci.yml`, `fetch-depth: 0`, `persist-credentials: false`, `permissions: contents: read`, range selection incl. the new-branch case).
- [x] Task 110.120: Verify ACC-003 on a throwaway local branch with one good and one bad commit; delete the branch afterwards.

#### Phase 120: Documentation

- [x] Task 120.100: Update AGENTS.md (Developer Commands, the pre-commit paragraph: the new hook, the script, the workflow, the one-time re-install incl. the shared-worktree-hooks note).
- [x] Task 120.110: Update README.md's contributor setup near `uv run --frozen pre-commit install`.
- [x] Task 120.120: Add a CHANGELOG.md `[Unreleased]` entry; regenerate `docs/GENERATED.md` (`specmgr docs`) for the new test file count.

#### Phase 130: Verification and rollout

- [x] Task 130.100: Run the full quality gate (ruff, vulture, pytest, pre-commit on all files).
- [x] Task 130.110: Open the PR; confirm the new workflow passes on it (ACC-004) and that the squash-merge commit message holds no Claude trailer.
- [x] Task 130.120: Owner step after merge: re-run `uv run --frozen pre-commit install` in the main repository; verify ACC-002; optionally add the check to the `dev`/`main` ruleset as a required status.

## Progress

### Current Status

**As of 2026-12-20**: Closed out to `done`. PR #311 was merged to `dev` as squash `4f92fd17` (tree identical to the branch head `5535f27c`); GitHub issue #297 is closed. The "Commit messages" check is required on `dev` and `main` (ruleset 30049580, repository-admin bypass). The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the v0.41.0 release window. The historical record lives in the dated Updates entries below; nothing remains in this feature.

**As of 2026-12-26**: The history was rewritten on 2026-12-26 to remove the older trailers (TXT 7cd46dd3-3d30-4755-a60d-4f5945704d45); REQ-006 is amended, and the hook, the script and the workflow are unchanged. See the Updates entry of 2026-12-26.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-26T23:59:43.133+01:00 - History rewritten: the older trailers are removed, REQ-006 amended

By maintainer decision (TXT 7cd46dd3-3d30-4755-a60d-4f5945704d45) the repository history was rewritten on 2026-12-26 to remove every `Co-authored-by: Claude` trailer. The three squash-merge commits that predate the check lost their trailer lines; every commit from the squash commit of PR #268 on, `main` and the tags `v0.39.0`/`v0.40.0` have new SHAs with unchanged trees. `scripts/check-commit-messages.sh dev` on the rewritten history reports `checked: 700, failed: 0`, and the "Commit messages" run of the forced push to `dev` passed (`checked: 53, failed: 0`, run 52021056013).

In this document every SHA of a rewritten commit was replaced by its new SHA (the TXT holds the old -> new map). The statements in the plan and in the older entries below that such a commit carries a trailer, or that the check fails on it, describe the commit before the rewrite: the commits these SHAs name now hold no trailer. REQ-006 is amended: this feature does not rewrite history, and the rewrite was a separate, later decision. The hook, the script and the workflow are unchanged.

#### 2026-12-20T15:22:28.726+01:00 - Closeout: PR #311 merged to dev, status progress -> done, issue #297 closed

- PR #311 was squash-merged to `dev` as `4f92fd17` (2026-12-20 14:20:42 UTC, every check green on the branch head `5535f27c`, "No Co-authored-by trailer for Claude" included; ACC-004 first half). The squash message was set explicitly and holds no Claude trailer. `git diff 5535f27c 4f92fd17` is empty. The push-to-`dev` run of "Commit messages" on `4f92fd17` succeeded. The branch name equals the folder id, so the release precheck attributes the delivery to this folder. GitHub issue #297 is closed.
- ACC-004 second half: scratch PR #312 (branch `scratch-feat-297-acc-004`, one empty commit `7668220e` with `Co-authored-by: Claude <noreply@anthropic.com>`) failed only "No Co-authored-by trailer for Claude" (`checked: 8, failed: 1`, naming `7668220e`); every other check passed. The PR was closed and the branch deleted.
- Task 130.120 / ACC-002: the main checkout (`dev`, fast-forwarded to `4f92fd17`) ran `uv run --frozen pre-commit install`, which installed `pre-commit`, `pre-push` and `commit-msg` (all pointing at the main checkout's `.venv`). In a temporary detached worktree off `dev` (after `uv sync --all-extras`), `git commit` with `Co-Authored-By: Claude Opus 5.5 <...>` was rejected by `no-claude-co-author` (exit 1, HEAD unchanged; the file hooks ran first and passed), and one with a `Ronald Rink` co-author was accepted; the worktree was removed. Observation: in a fresh worktree without `uv sync --all-extras`, the pre-existing `specmgr-docs-test-count` hook fails first (`uv run --frozen` builds a base-only `.venv`, no `typer`); not feat-297's to fix.
- ACC-003 second half: `origin/dev~5..origin/dev` exits 1 on `063c1f6c` (feat-307, PR #308, squash-merged 2026-12-15 before this hook existed, two Claude trailers) -- old history, never re-checked by the workflow and not rewritten (REQ-006). `063c1f6c..origin/dev` exits 0 (`checked: 1, failed: 0`).
- Task 130.120 (optional part): ruleset 30049580 "Commit messages required (dev, main)" (active, `refs/heads/dev` and `refs/heads/main`) requires the status check "No Co-authored-by trailer for Claude" (GitHub Actions, integration 15368), non-strict; the repository-admin role bypasses always (owner decision), so direct pushes by the owner (this bookkeeping push, SOP 1e6d965c step 6, `scripts/release.sh`) keep working and are logged as bypasses.

#### 2026-12-20T14:02:27.231Z - Task 130.100 done: full gate; PR #257 trailers removed

- Merged `origin/dev` again (`c2068c88`, feat-307 schema version; the plan still lints). Full gate green: `pre-commit run --all-files` (incl. `specmgr lint`, pytest), ruff, vulture; `scripts/check-commit-messages.sh origin/dev..HEAD` checked 6, failed 0.
- PR #257 (`feat-250-c4-structurizr-skills`): the seven commits with a Claude trailer were rebuilt with `git commit-tree` (same trees, authors, committers and dates; only the trailer line and its blank separator removed), verified (tip tree identical, per-commit tree/identity equal, the check script 45 checked / 0 failed vs 7 failed before) and pushed with `--force-with-lease` (`c2309270` -> `a62d4577`). The local and the sys1 copies of the branch were fast-forwarded; no ref holds the old commits. The open question of the Phase 110 entry is closed without a `KNOWN` list.

#### 2026-12-14T14:12:35.863Z - Phase 120 done: documentation; dev merged in

- Merged `origin/dev` (10 commits, incl. feat-240-full-corpus-lint): `.pre-commit-config.yaml` conflict resolved by combining both sides -- `minimum_pre_commit_version: '3.2.0'` (feat-240) and `default_install_hook_types: [pre-commit, pre-push, commit-msg]`, one merged header comment. REQ-002's list `[pre-commit, commit-msg]` is therefore now a subset of the configured list. `tests/test_commit_msg_hook.py` expects the three types; feat-240's pins in `tests/commands/test_lint.py` updated (install types; `test_no_other_hook_declares_stages` now allows `no-claude-co-author` besides `specmgr-corpus-sweep`). `docs/GENERATED.md` regenerated (572 test files).
- AGENTS.md: Developer Commands (install comment names the commit-msg hook; `scripts/check-commit-messages.sh` line), the pre-commit paragraph (three hook types, the stale-pointer note covers `.git/hooks/commit-msg`), and a new paragraph on the commit-msg stage (hook, script, workflow, squash-merge coverage, untouched history, the one-time re-install from the main checkout).
- README.md: the contributor setup lists the commit-msg hook, the re-install for existing clones, the CI workflow, and the local range check.
- CHANGELOG.md: `[Unreleased]` / Added entry.
- Gate: ruff format/check, `pytest -n auto` (8005 passed, 18 skipped) green.

#### 2026-12-10 07:19:07.199Z - Phase 110 done: range check script and CI workflow

- `scripts/check-commit-messages.sh` (mode 755): SpecVwr port without `--allow-known`/`KNOWN`; runs `uv run --frozen pre-commit run --hook-stage commit-msg --commit-msg-filename` per commit of `git rev-list <range>`, prints `::error::` + short SHA/subject + indented hook output per failing commit, a `checked: N, failed: M` summary, exits 1 on any failure. Departs from SpecVwr in one point: the range is resolved into a file before the loop (not process substitution), so an invalid range fails the script (git's exit 128) instead of checking nothing.
- `.github/workflows/commit-messages.yml`: `pull_request` and `push` to `dev`/`main`, `permissions: contents: read`, the `actions/checkout`/`astral-sh/setup-uv` SHAs of `ci.yml` (setup-uv with `enable-cache`, Python 3.13.13 as in ci.yml's pinned job), checkout `fetch-depth: 0` + `persist-credentials: false`, `uv sync --frozen --python 3.13.13 --extra dev` (pre-commit is in the `dev` extra, an optional-dependencies entry here, not a dependency group; the extra pulls in cli/mcp/test/similarity too), range `base..head` / `before..after` / `after^!` for a new branch, event values via `env:` only. No `concurrency` cancel (a cancelled push check would leave a pushed range unchecked).
- `tests/test_check_commit_messages.py`: pins triggers, permissions, the checkout options, the action SHAs equal to `ci.yml`'s, the env-only event values and the three range forms, the script's executable bit and pre-commit call; runs the script end to end in a throwaway repository (a fake `uv` running this environment's pre-commit, the real `no-claude-co-author` hook copied from `.pre-commit-config.yaml`): good+bad range exit 1 naming only the bad commit, good-only exit 0, `<sha>^!` checks one commit, unknown revision fails.
- ACC-003 (Task 110.120) on unreferenced `git commit-tree` objects off HEAD (no branch, no worktree; config staged in a temporary `GIT_INDEX_FILE` copy, real index unchanged): `HEAD..<bad>` exit 1, names only the bad commit (`checked: 2, failed: 1`); `HEAD..<good>` exit 0; `<bad>^!` exit 1. `origin/dev~5..origin/dev` exit 0 (`checked: 5, failed: 0`; `a902bd72` is six commits back, outside that range); `a902bd72^!` exit 1 with its six trailer lines, as expected for old history (REQ-006: never in a checked range).
- Open PRs (`gh pr list --state open`): #293 and #140 have no Claude trailer; #257 (`feat-250-c4-structurizr-skills`) has seven (`Co-Authored-By: Claude Opus 5.5`), so the workflow will fail on its next run. No `KNOWN` list added; left for the owner to decide (reword those commits, or accept the red check, since a squash merge would copy the trailers into `dev`).
- Lint: `actionlint` (via `uvx --from actionlint-py`) and `shellcheck` (via `uvx --from shellcheck-py`) clean.
- `docs/GENERATED.md` regenerated (test files 547 -> 548). Gate: ruff format/check, vulture, `check_generated_test_count.py`, `pytest -n auto` (7217 passed, 18 skipped) green.

#### 2026-12-10 07:14:52.667Z - Phase 105 done: default_stages

- `.pre-commit-config.yaml`: top-level `default_stages: [pre-commit]` with a comment, closing the open observation of Phase 100.
- `tests/test_commit_msg_hook.py`: a new test pins `default_stages` (9 passed).
- Verified with `pre-commit run --hook-stage commit-msg` (temporary index): only `no-claude-co-author` runs at that stage; a `Ronald Rink` trailer passes, a `Claude` trailer fails.

#### 2026-12-10 07:04:10.332Z - Phase 100 done: local commit-msg hook

- `.pre-commit-config.yaml`: a header comment, top-level `default_install_hook_types: [pre-commit, commit-msg]`, and the `no-claude-co-author` pygrep hook (entry `^\s*co-authored-by:\s*claude`, `args: [--ignore-case]`, `stages: [commit-msg]`, SpecVwr comment adapted) as the first hook of the local repo block. No `minimum_pre_commit_version`.
- `tests/test_commit_msg_hook.py` (ACC-005): pins id/language/entry/args/stages, no file filter on the hook, and `default_install_hook_types`; applies the configured entry with pygrep's per-line semantics over the ACC-001 table.
- ACC-001 verified with `uv run --frozen pre-commit run --hook-stage commit-msg --commit-msg-filename <tmpfile>` (config staged in a temporary `GIT_INDEX_FILE` copy, the real index untouched): the four Claude-trailer messages fail the hook (exit 1), the four other messages pass (exit 0).
- `docs/GENERATED.md` regenerated (`specmgr docs`, test files 546 -> 547; part of Task 120.120, done now for the `specmgr-docs-test-count` hook).
- Observation: the existing hooks have no `stages`, so they are also eligible at the `commit-msg` stage. The file-filtered hooks skip (the message file matches no pattern), but `specmgr-docs-test-count` (`always_run`) runs a second time at that stage. Harmless (cheap, same result); a top-level `default_stages: [pre-commit]` would remove it -- left open for the owner.
- Gate: ruff format/check, vulture, the new test, and the full suite (`pytest -n auto`: 7203 passed, 18 skipped) green.

#### 2026-12-10 06:47:33.405Z - Created

Plan created from the analysis of the missing commit-message check and the SpecVwr reference implementation.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10 07:14:52.667Z - Set default_stages to pre-commit

Departs from SpecVwr (which has only the commit-msg hook): this repository's file hooks have no `stages`, so with `commit-msg` installed they were also considered at that stage, and the `always_run` hook `specmgr-docs-test-count` ran twice per commit and could fail the message check on a stale count. Owner decision: add `default_stages: [pre-commit]` as its own mini phase (Phase 105).

#### 2026-12-10 06:47:33.405Z - Check the push to dev, not only the PR

Squash merges copy branch commit messages into the merge commit (the origin of the trailers in `a902bd72` and `d4b561b3`), so the workflow also runs on push to `dev`/`main`, as in SpecVwr.

### Related PRs / Commits

- Issue #297.
- `a902bd72` (PR #287) and `d4b561b3` (PR #268): the commits on `dev` that carried the trailer until the history rewrite of 2026-12-26.

### More Information

Reference implementation: SpecVwr `.pre-commit-config.yaml` (hook `no-claude-co-author`), `scripts/check-commit-messages.sh`, `.github/workflows/commit-messages.yml`.
