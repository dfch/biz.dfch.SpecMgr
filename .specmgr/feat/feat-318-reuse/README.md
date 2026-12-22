---
classification: null
created: '2026-12-22T17:13:32.710+01:00'
id: feat-318-reuse
status: planning
type: feat
updated: '2026-12-22T17:26:49.790+01:00'
version: 1.0.0
---

# Feature: REUSE compliance with reuse lint on pre-commit and CI and an SPDX listing on every release

## Plan

### Overview

Make the repository REUSE compliant (https://reuse.software/) without changing any specmgr document: a hand-written `REUSE.toml` declares license and copyright by glob, `reuse lint` checks every file on pre-commit and in CI and fails on any gap, and `reuse spdx` writes the SPDX listing in the release workflow and attaches it to every GitHub release. GitHub issue #318; decision DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c.

### Requirements

- REQ-001: The repository root holds a hand-written `REUSE.toml` (`version = 1`, `precedence = "aggregate"`) and `LICENSES/AGPL-3.0-or-later.txt`, and every tracked file is covered by its own SPDX header or a `REUSE.toml` glob. Explicitly covered by globs, with no header written into the file: `AGENTS.md`, `README.md`, `CHANGELOG.md` and every other markdown or text file, every specmgr document, and every `.svg` file (the `docs/svg/` documents and the non-document images such as the coverage badge). Files with a different license or copyright (third-party or vendored content) get their own annotation, never a catch-all glob.
- REQ-002: `reuse` is a dev dependency pinned in `uv.lock`, so the pre-commit hook, CI and the release workflow run the same version via `uv run --frozen reuse`.
- REQ-003: A pre-commit hook runs `reuse lint` and fails the commit on any finding (missing license or copyright, invalid SPDX identifier, missing or unused license text, malformed `REUSE.toml`).
- REQ-004: The "Lint and Test" CI workflow runs `reuse lint` on every pull request and every push to `dev`/`main` and fails on any finding.
- REQ-005: The `create-github-release` job of `publish.yml` generates the SPDX listing with `reuse spdx` and uploads it to the GitHub release; the listing is never committed.
- REQ-006: No specmgr document is modified, and `reuse annotate` is never run on `docs/` or `.specmgr/`.
- REQ-007: AGENTS.md, README, CHANGELOG and the release SOP 98537416-0e6e-4a02-925f-974a17bfa10a describe the setup.
- REQ-008: A check script (`scripts/check_notice.py`) compares the third-party dependencies in scope (the base dependencies and the `cli`/`mcp`/`similarity` extras, resolved from `uv.lock`; direct only or transitive too, decided in Phase 135) with the entries of `NOTICE`, and fails, naming each package, when a package is missing from `NOTICE`, when `NOTICE` lists a package that is no longer a dependency, or when an entry's license differs from the license the installed package declares. It runs as a pre-commit hook (scoped to `pyproject.toml`, `uv.lock` and `NOTICE`), as a CI step, and in the pre-release checks of `scripts/release.sh`.
- REQ-009: `NOTICE` is complete for the scope of REQ-008 (including `fastembed`, Apache-2.0, with any NOTICE text its license requires to be passed on) and ships in the wheel and the sdist (`license-files = ["LICENSE", "NOTICE"]`).
- REQ-010: Third-party content in the repository (for example the MIT-licensed text adapted under `.opencode/skill/structurizr-validate-loop/`) carries its own license and copyright in `REUSE.toml`, never the project's AGPL annotation, and its license text is in `LICENSES/`.

### Acceptance Criteria

- [ ] ACC-001: `uv run --frozen reuse lint` exits 0 on the feature branch, and the `LICENSES/` and `REUSE.toml` files exist as REQ-001 states.
- [ ] ACC-002: `uv run --frozen reuse --version` reports the version pinned in `uv.lock`.
- [ ] ACC-003: A commit that adds a file outside every `REUSE.toml` glob and without an SPDX header is rejected by the pre-commit hook; covering the file makes it pass.
- [ ] ACC-004: The CI `reuse lint` step fails on a pull request that adds such a file, and passes on the feature PR and on the push to `dev` after the merge.
- [ ] ACC-005: The next release has a `.spdx` file attached to its GitHub release that lists every tracked file with its license; no `.spdx` file is tracked in git, and neither the PyPI upload nor the wheel or sdist contains it. Before the merge, the exact `reuse spdx` command of `publish.yml` runs successfully on the feature branch.
- [ ] ACC-006: `git diff dev -- docs/ .specmgr/feat/` shows no change other than this feature's README and the DEC, and `specmgr lint --all` passes.
- [ ] ACC-007: AGENTS.md (Developer Commands, pre-commit section, CI / Release), README contributor setup, CHANGELOG `[Unreleased]` and the release SOP (the `check_notice.py` check in Step 2, the attached `.spdx` check in Step 9, plus an Updates entry) describe the setup, including the `reuse lint` and `check-notice` hooks and the rule never to run `reuse annotate` on `docs/` or `.specmgr/`.
- [ ] ACC-008: The SPDX listing from `uv run --frozen reuse spdx` shows `AGPL-3.0-or-later` and the project copyright for `AGENTS.md`, `README.md`, `CHANGELOG.md`, the coverage badge `docs/coverage.svg`, the packaged `src/biz/dfch/specmgr/svg/data/svg_example.svg` and the feature images under `.specmgr/feat/*/img/*.svg` (a `docs/svg/` document too, once one exists; the `**/*.svg` glob covers it in advance), and none of these files contains an SPDX line.
- [ ] ACC-009: `scripts/check_notice.py` exits 0 on the feature branch; adding a dependency to `pyproject.toml` without a `NOTICE` entry, removing one while keeping its entry, or changing an entry's license so it differs from the installed package's declared license, makes it, the pre-commit hook, CI and the `release.sh` pre-release checks fail with the package named.
- [ ] ACC-010: `NOTICE` lists `fastembed` and every other package in scope, and the built wheel and sdist (`uv build`) contain `NOTICE`.
- [ ] ACC-011: The `reuse spdx` listing shows `MIT` and the upstream copyright for the adapted third-party files, such as those under `.opencode/skill/structurizr-validate-loop/`, and `LICENSES/MIT.txt` exists.

### Scope

#### Included

- `REUSE.toml`, `LICENSES/`, the `reuse` dev dependency.
- The `reuse lint` pre-commit hook and CI step.
- The `reuse spdx` step in `publish.yml`.
- Documentation: AGENTS.md, README, CHANGELOG, the release SOP, the DEC.

#### Explicitly Out Of Scope

- A per-document license (optional SPDX frontmatter fields): not needed while every document shares one license; a later feature under a new DEC if it ever is.
- An SPDX comment header in any specmgr document, and `reuse annotate` on `docs/` or `.specmgr/`.
- Committing the SPDX listing or a drift check on it.
- Changes to the existing AGPL headers of the Python sources.
- A legal review of the license compatibility of the dependencies; the check only keeps `NOTICE` consistent with what is declared.
- The licenses of the test-only and dev-only dependencies (`test`/`dev` groups), which are not distributed.
- The embedding model `fastembed` downloads at runtime (not distributed by this package).

### Dependencies

#### Depends On

- The REUSE tool (`reuse` on PyPI) and the SPDX license list.

### Design Notes

`REUSE.toml` is a rule file, not a listing: each `[[annotations]]` entry maps globs to `SPDX-FileCopyrightText` and `SPDX-License-Identifier`, so a new document under `docs/` is covered without regeneration. `precedence = "aggregate"` combines a file's own header (the Python sources) with the annotation.

The first `reuse lint` run gives the inventory of uncovered files; expected groups: `docs/**` and `.specmgr/**` documents (including `.svg`), generated files (`docs/api/`, `docs/MCP.md`, `docs/GENERATED.md`, the harness bundle JSON, the coverage badge), test fixtures, `.opencode/`, `evals/`, configuration files (`pyproject.toml`, `uv.lock`, workflows, `.pre-commit-config.yaml`), binary files. Check whether `reuse lint` reports the root `LICENSE`; it stays for GitHub's license detection.

Globs rather than in-file headers for `AGENTS.md`, `README.md`, `CHANGELOG.md` and the other markdown/text files: a header there would be noise in every agent's context (`AGENTS.md`) and in the PyPI page (`README.md` is the long description), while the package metadata already carries the license. For `.svg`: the specmgr metadata block must stay the only specmgr-managed content and an XML comment falls under the security allowlist's comment rules, so a glob is the only option that does not touch the file. Prefer explicit globs per group (`*.md`, `docs/**`, `.specmgr/**`, `**/*.svg`, ...) over a catch-all `**`, so a third-party file the first `reuse lint` run finds is not claimed as AGPL by accident.

The pre-commit hook is a local hook (`entry: uv run --frozen reuse lint`, `pass_filenames: false`, `always_run: true`) rather than the upstream `fsfe/reuse-tool` hook, so the version comes from `uv.lock` (REQ-002) and is not pinned twice. Place it before the `pytest` hook so it fails early. If the repo has tests that pin the hook list or order of `.pre-commit-config.yaml`, extend them.

`reuse spdx` output holds a creation timestamp, a fresh document namespace and a checksum per file, so it changes on every run: it is generated in `publish.yml` only. In the `create-github-release` job, write it next to the downloaded `dist/*` before the existing `gh release upload ${VERSION} dist/* --clobber`, named `biz-dfch-specmgr-${VERSION}.spdx`; make sure no PyPI publish job picks it up. The job needs the repository checkout and `uv sync --frozen` (or `uv run --frozen` with the dev group) to run `reuse`.

### Related Decisions

- DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c: Declare license and copyright with REUSE.toml, check with reuse lint, publish the SPDX listing per release.
- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: Enforce doc generation, lint, and tests locally via pre-commit hook, not just CI.

### Task List

#### Phase 100: Baseline and REUSE.toml

- [ ] Task 100.100: Add `reuse` as a dev dependency (`uv add --dev reuse`), commit `pyproject.toml` and `uv.lock`.
- [ ] Task 100.110: Run `uv run --frozen reuse download AGPL-3.0-or-later` to create `LICENSES/AGPL-3.0-or-later.txt`.
- [ ] Task 100.120: Run `uv run --frozen reuse lint` and record the inventory of uncovered files in this plan's More Information.
- [ ] Task 100.130: Write `REUSE.toml` with globs for every group of the inventory; run `reuse lint` until it exits 0.
- [ ] Task 100.135: Verify ACC-008 with `uv run --frozen reuse spdx` for `AGENTS.md`, `README.md`, `CHANGELOG.md` and the `.svg` files ACC-008 names.
- [ ] Task 100.140: Confirm no document changed and `uv run --frozen specmgr lint --all` passes (ACC-006).

#### Phase 110: Pre-commit hook

- [ ] Task 110.100: Add the local `reuse-lint` hook to `.pre-commit-config.yaml` before the `pytest` hook.
- [ ] Task 110.110: Extend any test that pins the hook list or order of `.pre-commit-config.yaml`.
- [ ] Task 110.120: Verify ACC-003 with a throwaway commit of an uncovered file, then remove it.

#### Phase 120: CI step

- [ ] Task 120.100: Add a `reuse lint` step to "Lint and Test" in `.github/workflows/ci.yml` (one Python version is enough).
- [ ] Task 120.110: Verify ACC-004 on the feature PR.

#### Phase 130: SPDX listing in the release workflow

- [ ] Task 130.100: In the `create-github-release` job of `publish.yml`, generate `biz-dfch-specmgr-${VERSION}.spdx` with `reuse spdx` before the `gh release upload` step, with the checkout and `uv` setup it needs.
- [ ] Task 130.110: Confirm no PyPI or MCP Registry job uploads the `.spdx` file, and add `*.spdx` to `.gitignore`.

#### Phase 135: NOTICE and third-party licenses

- [ ] Task 135.100: Decide the scope of `NOTICE`: direct runtime dependencies only (today's scope) or the full transitive runtime set from `uv.lock`; record it in Decisions Made.
- [ ] Task 135.110: Write `scripts/check_notice.py` (REQ-008): read the packages in scope from `uv.lock`, the declared license from the installed package metadata, and the entries from `NOTICE`; report every missing, surplus or mismatched entry; exit 1 on any finding.
- [ ] Task 135.120: Bring `NOTICE` up to date (at least `fastembed`, with the NOTICE text Apache-2.0 requires to be passed on), and add `NOTICE` to `license-files` in `pyproject.toml`.
- [ ] Task 135.130: Add the `check-notice` pre-commit hook (scoped to `pyproject.toml`, `uv.lock`, `NOTICE`), the CI step, and the call in the pre-release checks of `scripts/release.sh`; add tests for the script.
- [ ] Task 135.140: Annotate the third-party content (REQ-010) in `REUSE.toml` and add `LICENSES/MIT.txt` (`reuse download MIT`).
- [ ] Task 135.150: Add a step to the pre-release checks (Step 2) of the release SOP 98537416-0e6e-4a02-925f-974a17bfa10a: `check_notice.py` passes and `NOTICE` is current; verify ACC-009 to ACC-011.

#### Phase 140: Documentation and closeout

- [ ] Task 140.100: Update AGENTS.md: the `reuse lint` command in Developer Commands, the hook in the pre-commit section, the CI step and the release asset in CI / Release, and the rule never to run `reuse annotate` on `docs/` or `.specmgr/`.
- [ ] Task 140.110: Update the README contributor setup and the CHANGELOG `[Unreleased]` section.
- [ ] Task 140.120: Add a check of the attached `.spdx` file to Step 9 of the release SOP 98537416-0e6e-4a02-925f-974a17bfa10a, with an Updates entry.
- [ ] Task 140.130: Verify ACC-005 at the next release (the DEC was accepted at planning time).

## Progress

### Current Status

**As of 2026-12-22**: Planned on branch `feat-318-reuse` (worktree `biz.dfch.SpecMgr.tree/feat-318-reuse`). GitHub issue #318 created; DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c accepted; no implementation yet.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-22 17:26:45.000+01:00 - NOTICE phase added, acceptance criteria completed, DEC accepted

Added Phase 135 (NOTICE check script, `fastembed` entry, `NOTICE` in the wheel and sdist, third-party annotations in `REUSE.toml`) with REQ-008 to REQ-010 and ACC-009 to ACC-011; covered the remaining gaps of the REQ to ACC mapping (push to `dev`, the `.spdx` file not in the PyPI upload, a pre-merge run of the `reuse spdx` command, the license-mismatch case, the documentation of the hooks). The DEC was accepted.

#### 2026-12-22 17:12:32.875+01:00 - Created

Created from the discussion of an SPDX header for specmgr documents, which settled on `REUSE.toml` plus `reuse lint` and a per-release SPDX listing (GitHub issue #318).

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-22 17:12:32.875+01:00 - SPDX listing generated in publish.yml, not committed

The `reuse spdx` output changes on every run (timestamp, namespace, per-file checksums), so it is attached to the GitHub release by the `create-github-release` job instead of being committed with a drift check; the release SOP only checks that it is attached.

#### 2026-12-22 17:12:32.875+01:00 - Local pre-commit hook on the uv.lock version

The `reuse lint` hook runs `uv run --frozen reuse lint` rather than the upstream `fsfe/reuse-tool` hook, so pre-commit, CI and the release workflow use the one version pinned in `uv.lock`.
