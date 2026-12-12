---
classification: null
created: '2026-08-05T00:14:23.000+02:00'
id: 9c687bb1-8ee7-41c8-84ec-07606356bc73
status: accepted
type: dec
updated: '2026-12-12T19:08:31.717+01:00'
version: 1.0.0
---

# Enforce doc generation, lint, and tests locally via pre-commit hook, not just CI

## Context and Problem Statement

Code quality checks (linting, formatting, tests) and documentation generation can be enforced in two places: (1) CI only (GitHub Actions, GitLab CI), which is slow feedback (developers push, then wait for CI to fail), or (2) locally via pre-commit hooks (before the commit is created), which is fast feedback. The trade-off is that CI still needs the same checks as a safety net (in case a developer bypasses hooks).

## Decision Drivers

Fast developer feedback; catching issues locally before pushing; preventing broken commits from reaching the repository; consistency with sibling-project conventions (already using pre-commit for ruff format/check).

## Considered Options

Pre-commit hooks vs. CI-only enforcement.

## Decision Outcome

Register a `.pre-commit-config.yaml` hook that runs before every commit: (1) `ruff format --check` and `ruff check` for style/lint; (2) full `unittest` suite (scoped to changed Python files under src/ and tests/); (3) `specmgr docs` to validate generated documentation is not stale (docs/api/, docs/GENERATED.md). If any check fails, the commit is blocked with a clear error message, and the developer must fix the issue and try committing again. The same checks remain in CI as a final safety net, but local pre-commit enforcement provides immediate feedback during development.

### Consequences

Developers see failures immediately (seconds) instead of waiting for CI (minutes). Broken tests and documentation drift are caught before pushing. Trade-off: developers must fix issues locally; they cannot commit with broken tests or stale docs (by design). The pre-commit hook can be temporarily disabled with `--no-verify` if absolutely necessary, but this is a rare escape hatch, not the default path.

### Confirmation

Verify `.pre-commit-config.yaml` is registered and enabled locally via `pre-commit install` (one-time setup per clone); verify a broken test or linting violation blocks a commit; verify `specmgr docs` drift is caught and blocks commits.

## Roles and Responsibilities

### Accountable

dfch

### Responsible

- dfch

## Source

dfch

## More Information

.pre-commit-config.yaml defines the hooks and their scope (src/**/*.py, tests/**/*.py changes only). See AGENTS.md for the one-time setup command: `uv run --frozen pre-commit install`.

## Updates

### 2026-12-12T17:49:33.409+01:00 - Pre-push stage and dev-only full-corpus lint sweep

Extended by FEAT feat-240-full-corpus-lint (GitHub issue #240), which amends FEAT feat-218-in-tree-spec-artifact-parseability-gate REQ-011 (the full sweep kept off the commit path) without reversing it. The change-scoped `specmgr lint` gates (the staged artifacts at the pre-commit stage, the changed artifacts in the CI pull-request step) are joined by the full-corpus sweep `specmgr lint --all` on every push to `dev`: in CI as the `lint-corpus` job of "Lint and Test" (push to `dev` and manual `workflow_dispatch` only; skipped for pull requests, other branches and tags; the authoritative gate, which `scripts/release.sh` waits for on its bump commit), and locally as the `specmgr-corpus-sweep` hook, the only hook at the new pre-push stage. `.pre-commit-config.yaml` now declares `default_install_hook_types: [pre-commit, pre-push]` (so `uv run --frozen pre-commit install` installs both hooks; existing clones run it once again, from the main checkout), `default_stages: [pre-commit]` (every other hook stays at the pre-commit stage) and `minimum_pre_commit_version: '3.2.0'`. The hook runs through `scripts/pre_push_dev_only.sh`: no-op for any branch except `dev`, a push to `dev` of a commit other than the checked-out `HEAD` refused, and the repository's own `docs/` and `.specmgr/feat/` swept whatever the environment or a local `.env` says; `git push --no-verify` bypasses it, and `release.sh` skips it for its own push (`SKIP=specmgr-corpus-sweep`). The full sweep stays off the pre-commit stage, the pull-request step and the test suite. A scheduled (nightly) sweep was rejected: it finds a defect up to a day late and without the commit that caused it. The local hook's known limitations (pre-commit checks one ref per push, the first one, in the order git passes them, that is not a deletion and has something new to check, so `dev` is pushed on its own; a push that creates `dev` on a remote at commits the remote already has runs no pre-push check, while a fast-forward of an existing `dev` is checked; untracked documents and staged but uncommitted changes are swept too; a stale `INSTALL_PYTHON` pointer now also breaks `.git/hooks/pre-push`) are listed in AGENTS.md; CI covers each of them.

### 2026-08-05T00:14:23.000+02:00 - Converted from ADR

Converted from ADR 9c687bb1-8ee7-41c8-84ec-07606356bc73 per the "Convert an ADR to a DEC" SOP (GitHub issue #46).
