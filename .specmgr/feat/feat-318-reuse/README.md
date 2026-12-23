---
classification: null
created: '2026-12-22T17:13:32.710+01:00'
id: feat-318-reuse
status: done
type: feat
updated: '2026-12-23T06:20:05.186+01:00'
version: 1.0.0
---

# Feature: REUSE compliance with reuse lint on pre-commit and CI and an SPDX listing on every release

## Plan

### Overview

Make the repository REUSE compliant (https://reuse.software/) without writing a license header into any specmgr document: a hand-written `REUSE.toml` declares license and copyright by glob, `reuse lint` checks the files on pre-commit and every file in CI and fails on any gap, and `reuse spdx` writes the SPDX listing in the release workflow and attaches it to every GitHub release. `NOTICE` is brought up to date, shipped in the package and kept current by a check script. GitHub issue #318; decision DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c.

### Requirements

- REQ-001: The repository root holds a hand-written `REUSE.toml` (`version = 1`) and the license texts in `LICENSES/` (`AGPL-3.0-or-later.txt`, `MIT.txt`, `CC-BY-4.0.txt`), and every file `reuse lint` checks (every file git does not ignore) is covered by its own SPDX header or a `REUSE.toml` annotation. Covered by annotations, with no header written into the file: `AGENTS.md`, `README.md`, `CHANGELOG.md` and every other markdown or text file, every specmgr document, and every `.svg` file (the `docs/svg/` documents and the non-document images such as the coverage badge). The project copyright is `SPDX-FileCopyrightText = "2026 Ronald Rink, d-fens GmbH, http://d-fens.ch"` (the text of `NOTICE` and the Python headers; the year of first publication, never bumped). Files with a different license or copyright get their own annotation (REQ-010).
- REQ-002: `reuse` is added to the `test` extra in `pyproject.toml` (`uv add --optional test reuse`) and pinned in `uv.lock`, so the pre-commit hook, CI and the release workflow (all of which sync with `--all-extras`) run the same version via `uv run --frozen reuse`.
- REQ-003: A pre-commit hook runs `reuse` and fails the commit on any finding (missing license or copyright, invalid SPDX expression, missing or unused license text, malformed `REUSE.toml`); an untracked file in the working tree never blocks a commit by itself (see Design Notes).
- REQ-004: The "Lint and Test" CI workflow runs `reuse lint` over the whole checkout on every pull request and every push to `dev`/`main` and fails on any finding.
- REQ-005: The `create-github-release` job of `publish.yml` generates the SPDX listing with the command of Design Notes and uploads it to the GitHub release as `biz-dfch-specmgr-<version>.spdx`, before `gh release create`; the listing is never committed (`*.spdx` in `.gitignore`), and CI runs the same command on every run so it cannot break unnoticed between releases.
- REQ-006: No specmgr document gets an SPDX line or a license comment, and `reuse annotate` is never run on `docs/` or `.specmgr/`. Content changes to documents made by this feature (the release SOP, this plan, `docs/GENERATED.md`) are allowed.
- REQ-007: AGENTS.md, README (contributor setup, "Make a Release"), CHANGELOG, `.opencode/command/release.md` and the release SOP 98537416-0e6e-4a02-925f-974a17bfa10a (Steps 2, 8, 9, Informed) describe the setup.
- REQ-008: A check script (`scripts/check_notice.py`) compares the third-party dependencies in scope (the scope decided in Task 135.100 over the base dependencies and the `cli`/`mcp`/`similarity` extras, resolved from `uv.lock`, excluding the package itself) with the entries of `NOTICE`, and fails, naming each package, when a package is missing from `NOTICE`, when `NOTICE` lists a package that is not in scope, or when an entry's license differs from the license the installed package declares, or when that license cannot be determined. It runs as a pre-commit hook, as a CI step, and in the pre-release checks of `scripts/release.sh`.
- REQ-009: `NOTICE` is complete for the scope of REQ-008 (including `fastembed`, Apache-2.0, with any NOTICE text its license requires to be passed on), has a section for the third-party content bundled in the package (the MIT-licensed Structurizr skill text inside the harness bundle), and ships in the wheel and the sdist (`license-files = ["LICENSE", "NOTICE"]`).
- REQ-010: Third-party content in the repository carries its own license and copyright in `REUSE.toml`, never the project's AGPL annotation alone: the MIT-licensed text adapted under `.opencode/skill/structurizr-validate-loop/` (MIT, Benjamin Turner and the project), `CODE_OF_CONDUCT.md` (the Contributor Covenant 2.0, CC-BY-4.0), the harness bundle `src/biz/dfch/specmgr/general/data/general_harness_bundle.json` that contains it (`AGPL-3.0-or-later AND MIT`), and every further group the inventory of Task 100.120 classifies as third-party.
- REQ-011: `scripts/release.sh` runs `reuse lint` in its pre-release checks, and its `release-notes` and `status` stages require the `.spdx` asset on the GitHub release (in addition to the sdist and the wheel).

### Acceptance Criteria

- [x] ACC-001: `uv run --frozen reuse lint` exits 0 in a clean checkout of the feature branch, and `REUSE.toml`, `LICENSES/AGPL-3.0-or-later.txt`, `LICENSES/MIT.txt` and `LICENSES/CC-BY-4.0.txt` exist.
- [x] ACC-002: `reuse` is listed in the `test` extra, `uv.lock` pins it, `pyproject.toml` has no `[dependency-groups]` table, and `uv run --frozen reuse --version` reports the pinned version.
- [x] ACC-003: A commit that stages a file outside every annotation and without an SPDX header is rejected by the pre-commit hook, and covering the file makes it pass; an untracked, uncovered file in the working tree does not block a commit of other files.
- [x] ACC-004: The CI `reuse lint` step fails on a throwaway draft pull request that adds an uncovered file, and passes on the feature PR and on the push to `dev` after the merge.
- [x] ACC-005: The CI smoke step runs the exact `reuse spdx` command of `publish.yml` and succeeds on the feature PR, and its output lists every tracked file with its license; `git status` shows no `.spdx` file after it, and neither the wheel nor the sdist from `uv build` contains one.
- [x] ACC-006: No file under `docs/` or `.specmgr/` contains an SPDX line added by this feature; `git diff dev --stat -- docs/ .specmgr/` lists only this plan, the DEC, the release SOP and `docs/GENERATED.md`; `specmgr lint --all` passes.
- [x] ACC-007: The documentation of REQ-007 describes the setup, including the `reuse` and `check-notice` hooks, the CI steps, the `.spdx` release asset, the `check_notice.py` and `reuse lint` pre-release checks, and the rule never to run `reuse annotate` on `docs/` or `.specmgr/`; the harness bundle is regenerated after the change to `.opencode/command/release.md`.
- [x] ACC-008: The SPDX listing shows `AGPL-3.0-or-later` and the project copyright of REQ-001 for `AGENTS.md`, `README.md`, `CHANGELOG.md`, the coverage badge `docs/coverage.svg`, the packaged `src/biz/dfch/specmgr/svg/data/svg_example.svg` and the feature images under `.specmgr/feat/*/img/*.svg`, and none of these files contains an SPDX line.
- [x] ACC-009: `scripts/check_notice.py` exits 0 on the feature branch; its tests show that a dependency without a `NOTICE` entry, an entry without a dependency in scope, an entry whose license differs from the declared one, and a dependency whose license cannot be determined each make it exit 1 with the package named; the pre-commit hook and the CI step run it; a test of `scripts/release.sh` with a `uv` stub that fails the check shows the pre-release checks stop.
- [x] ACC-010: `NOTICE` lists `fastembed` and every other package in scope, one entry per distribution in the format of Design Notes, plus the bundled third-party content section; the wheel and the sdist from `uv build` contain `NOTICE`.
- [x] ACC-011: The SPDX listing shows `MIT` and the upstream copyright for the adapted files under `.opencode/skill/structurizr-validate-loop/`, `AGPL-3.0-or-later AND MIT` for the harness bundle, and the license and copyright decided in Task 100.120 for every other third-party group.
- [x] ACC-012: Tests of `scripts/release.sh` show that the pre-release checks stop when `reuse lint` fails, and that `release-notes` and `status` report a GitHub release without a `.spdx` asset as incomplete.

### Scope

#### Included

- `REUSE.toml`, `LICENSES/` (`AGPL-3.0-or-later`, `MIT`, `CC-BY-4.0`), `reuse` in the `test` extra.
- The `reuse` pre-commit hook, the CI `reuse lint` step and the CI `reuse spdx` smoke step.
- The `reuse spdx` step in `publish.yml` and `*.spdx` in `.gitignore`.
- `NOTICE` brought up to date (dependencies and bundled third-party content) and added to `license-files`.
- `scripts/check_notice.py` with its tests, its pre-commit hook and CI step.
- `scripts/release.sh`: `check_notice.py` and `reuse lint` in the pre-release checks, the `.spdx` asset in `release-notes`/`status`, with tests.
- The annotations of third-party content in `REUSE.toml`.
- Documentation: AGENTS.md, README, CHANGELOG, `.opencode/command/release.md` (and the regenerated harness bundle), the release SOP, `docs/GENERATED.md`, the DEC.

#### Explicitly Out Of Scope

- A per-document license (optional SPDX frontmatter fields): not needed while every document shares one license; a later feature under a new DEC if it ever is.
- An SPDX comment header in any specmgr document, and `reuse annotate` on `docs/` or `.specmgr/`.
- Committing the SPDX listing or a drift check on it.
- Changes to the existing AGPL headers of the Python sources.
- A legal review of the license compatibility of the dependencies; the check only keeps `NOTICE` consistent with what is declared.
- The licenses of the packages that are only in the `test` extra or only in the build and tooling part of the `dev` extra (twine, build, uv, types-PyYAML, pre-commit): they are not distributed.
- The embedding model `fastembed` downloads at runtime (not distributed by this package).

### Dependencies

#### Depends On

- The REUSE tool (`reuse` on PyPI) and the SPDX license list.

### Design Notes

`REUSE.toml` is a rule file, not a listing: each `[[annotations]]` entry maps globs to `SPDX-FileCopyrightText` and `SPDX-License-Identifier`, so a new document under `docs/` is covered without regeneration. When several annotations match a file, the last one in `REUSE.toml` wins. As implemented (Phase 100), `REUSE.toml` has five annotations in this order: (1) the project's own files, every tracked root file by name plus the trees `.github/`, `.opencode/`, `.specmgr/`, `.vscode/`, `docs/`, `evals/`, `scripts/`, `src/`, `tests/`, with `precedence = "override"`; (2) `**/*.py` with `precedence = "aggregate"`, so a Python header is combined with the annotation and a header with another license is never masked; (3) `CODE_OF_CONDUCT.md`, CC-BY-4.0; (4) the two adapted Structurizr reference files, MIT; (5) the harness bundle, `AGPL-3.0-or-later AND MIT`. The per-tree globs are acceptable because the inventory of Task 100.120 classified every group inside them; a new top-level file or directory is not covered and fails `reuse lint` until it is classified.

`override` on the project's own files is needed because many of them quote tags or copyright lines that are not their own: the session transcripts (`.specmgr/feat/*/session-*.md`) quote the Python headers, two of them in a JSON-escaped form that `reuse` reads as an invalid expression; prose that names the SPDX tag followed by a colon (this plan's own Design Notes were read as an invalid expression); `NOTICE` holds the dependencies' copyright lines; the ISO/IEC 25010 paraphrase holds an ISO/IEC copyright line; the eval results quote the MIT upstream skills. With `override`, `reuse` ignores what is inside these files and applies the annotation; no file is edited (REQ-006).

Pre-commit runs on the staged files only, like the `specmgr lint` hook: the hook `reuse-lint-file` runs `reuse lint-file` (present in 6.3.0) with `pass_filenames: true`, so an untracked scratch file (session transcripts, handoff notes) never blocks a commit; a change to `REUSE.toml` or `LICENSES/` additionally runs the full `reuse lint` (hook `reuse-lint`, scoped to those paths), which reads the working tree, so an untracked uncovered file fails it (documented in the hook comment and in AGENTS.md). Measured on 2026-12-22: the full `reuse lint` over the tree takes about 1 s, `lint-file` over 200 files under 1 s. The full check over the whole tree is CI's, which runs in a clean checkout and is authoritative. The hook is a local hook (`uv run --frozen ...`) rather than the upstream `fsfe/reuse-tool` hook, so the version comes from `uv.lock` (REQ-002); it is placed after `no-claude-co-author` (the first hook of the local block) and before the `pytest` hook. No test pins the hook order or list (`tests/test_commit_msg_hook.py` looks hooks up by id; `TestLintNoSweepOnCommitPath` only bans `specmgr lint --all` outside its two places).

The SPDX listing command, used in `publish.yml` and in the CI smoke step: `uv run --frozen reuse spdx --creator-person "Ronald Rink" --creator-organization "d-fens GmbH" -o "dist/biz-dfch-specmgr-${VERSION#v}.spdx"` with `VERSION` the tag (`${VERSION#v}` drops its `v`, giving `biz-dfch-specmgr-X.Y.Z.spdx`); the smoke step writes to a temporary file and runs on Python 3.11 (the release job's interpreter) and 3.13. Its output holds a creation timestamp, a fresh document namespace and a checksum per file, so it changes on every run and is never committed. The `create-github-release` job already has the checkout, Python, `uv` and `uv sync --frozen --all-extras` it needs; only the command is added, before `gh release create`, so the existing `gh release upload ${VERSION} dist/* --clobber` uploads it. The PyPI and TestPyPI jobs build their own `dist/` on their own runners, so the `.spdx` file can never reach PyPI. The release job runs after the PyPI upload, which cannot be undone: a failure of the command fails the job, which is re-run after the fix (`gh release create ... || true` and `--clobber` make it repeatable); `reuse lint` in the `release.sh` pre-release checks (REQ-011) and the CI smoke step make such a failure unlikely.

`NOTICE` format, which `check_notice.py` parses: entries separated by a line of dashes; an entry's first line is one distribution name as in `uv.lock`, optionally followed by ` (optional "<extra>" extra)`; then `Copyright ...`, `License: <SPDX expression>`, the URL and the license text. One distribution per entry (the current combined `mcp / mcp-types` entry is split or reduced to the scope of Task 135.100). A final section, headed `BUNDLED THIRD-PARTY CONTENT`, lists third-party content inside the package (REQ-009); the script does not check it.

Declared license, read by `check_notice.py` from the installed package metadata (`importlib.metadata`, run with `uv run --frozen --all-extras`): `License-Expression` first; else `License` when every identifier in it is in the script's allowlist of known SPDX identifiers (`_KNOWN_SPDX_IDS`; `UNKNOWN`, `BSD`, `GPL`, `Apache` or a lowercase `mit` are not); else one `License :: OSI Approved :: ...` classifier through a small mapping table in the script (MIT, Apache-2.0, ISC, MPL-2.0, PSF-2.0; the ambiguous `BSD License` is deliberately not mapped); else a finding "license cannot be determined" with the fix (add the identifier or the classifier to the tables). A package in scope that is not installed is a finding of its own ("not installed", run with `--all-extras`). The `License:` line of an entry is read from the entry's header only (the lines after the name line up to the first blank line, so any number of copyright lines fits), never from its license text; a valid name line without a header `License:` line is reported, and the block before the first line of dashes (the project's own header) is never an entry. A `License` metadata value must be a well-formed expression (identifiers and parenthesized expressions joined by `AND`/`OR`, an identifier optionally followed by `WITH` and an exception) of known identifiers only. Current sources: `License-Expression` for pydantic, fastembed, typer, mdformat, python-frontmatter; only `License` for python-dotenv, rich, mcp, mcp-types; only a classifier for markdown-it-py, mdformat-simple-breaks.

### Related Decisions

- DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c: Declare license and copyright with REUSE.toml, check with reuse lint, publish the SPDX listing per release.
- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: Enforce doc generation, lint, and tests locally via pre-commit hook, not just CI.

### Task List

#### Phase 100: Baseline and REUSE.toml

- [x] Task 100.100: Add `reuse` to the `test` extra (`uv add --optional test reuse`), commit `pyproject.toml` and `uv.lock` (ACC-002).
- [x] Task 100.110: Run `uv run --frozen reuse download AGPL-3.0-or-later MIT CC-BY-4.0` to create the three files in `LICENSES/`.
- [x] Task 100.120: Run `uv run --frozen reuse lint` and record the inventory of uncovered files in this plan's More Information, each group classified as own, third-party or unclear; candidates to check: the session transcripts, `.specmgr/feat/feat-32-sysrs/iso-29148-*-example.md`, the `tsk_reference.md`/`qa_reference.md` reference copies, `evals/c4-skills/results/**`, `tests/fixtures/plantuml/*.svg` (embedded PlantUML logos), `tests/fixtures/svg/**`. Ask the owner about each unclear group and record the answer in Decisions Made.
- [x] Task 100.130: Write `REUSE.toml` (the own-files override first, the Python aggregate, the third-party annotations last); run `reuse lint` until it exits 0 (ACC-001).
- [x] Task 100.135: Verify ACC-008 and ACC-011 with `uv run --frozen reuse spdx`.
- [x] Task 100.140: Verify ACC-006: no SPDX line added under `docs/` or `.specmgr/`, `uv run --frozen specmgr lint --all` passes.

#### Phase 110: Pre-commit hook

- [x] Task 110.100: Check whether the pinned `reuse` has `lint-file`; add the local hook(s) to `.pre-commit-config.yaml` after `no-claude-co-author` and before `pytest` as Design Notes describe; measure both forms on the tree and record the decision and the times in Design Notes and Decisions Made.
- [x] Task 110.110: No test pins the hook order or list (verified during planning); confirm the suite still passes.
- [x] Task 110.120: Verify ACC-003 with a throwaway commit of an uncovered file and with an untracked uncovered file, then remove both.

#### Phase 120: CI steps

- [x] Task 120.100: Add a `reuse lint` step to "Lint and Test" in `.github/workflows/ci.yml`, one Python version, before the test step, and the `reuse spdx` smoke step with the command of Design Notes writing to a temporary file.
- [x] Task 120.110: Verify ACC-004: open a throwaway draft PR from a scratch branch that adds an uncovered file, see the step fail, close the PR and delete the branch; see the step pass on the feature PR.

#### Phase 130: SPDX listing in the release workflow

- [x] Task 130.100: In the `create-github-release` job of `publish.yml`, add the `reuse spdx` command of Design Notes before `gh release create`.
- [x] Task 130.110: Add `*.spdx` to `.gitignore`; verify ACC-005 (smoke step, `git status`, `uv build` contents).
- [x] Task 130.120: In `scripts/release.sh`, add `reuse lint` to the pre-release checks and require the `.spdx` asset in `release-notes` (today `assets >= 2`, "expected sdist + wheel") and `status`; add tests to `tests/test_release_sh.py` (ACC-012).

#### Phase 135: NOTICE and third-party licenses

- [x] Task 135.100: Decide the scope of `NOTICE` and record it in Decisions Made: direct runtime dependencies of the base and the `cli`/`mcp`/`similarity` extras (today's scope, recommended), or the transitive runtime set from `uv.lock` (cost: `fastembed` alone brings `onnxruntime`, `numpy`, `tokenizers`, `huggingface-hub` and more, each with its own notice duties, and every lock update can add entries).
- [x] Task 135.110: Write `scripts/check_notice.py` (REQ-008) with the `NOTICE` format and the license lookup of Design Notes; exclude the package's own self-references (`biz-dfch-specmgr[...]`); report every missing, surplus, mismatched or undeterminable entry; exit 1 on any finding. Add its tests; add it to `whitelist.py` only if vulture reports it.
- [x] Task 135.120: Bring `NOTICE` up to date in that format (at least `fastembed`, with the NOTICE text Apache-2.0 requires to be passed on; the `mcp / mcp-types` entry split or reduced; the bundled third-party content section with the MIT text and copyright of the Structurizr skill); add `NOTICE` to `license-files` in `pyproject.toml` (ACC-010).
- [x] Task 135.130: Add the `check-notice` pre-commit hook (`uv run --frozen --all-extras python scripts/check_notice.py`, scoped to `pyproject.toml`, `uv.lock`, `NOTICE` and `scripts/check_notice.py`), the CI step, and the call in the pre-release checks of `scripts/release.sh`, with a `release.sh` test whose `uv` stub fails the check (ACC-009). Regenerate `docs/GENERATED.md` (`uv run --frozen specmgr docs`) for the new test files.
- [x] Task 135.140: Annotate the third-party content of REQ-010 in `REUSE.toml` (ACC-011).

#### Phase 140: Documentation and closeout

- [x] Task 140.100: Update AGENTS.md: the `reuse` and `check_notice.py` commands in Developer Commands; the hooks in the pre-commit section (including the hook-position wording "every hook except the first and the last one", and the untracked-file behaviour if the full-lint form was chosen); the CI steps and the `.spdx` release asset in CI / Release; the rule never to run `reuse annotate` on `docs/` or `.specmgr/`.
- [x] Task 140.110: Update README (contributor setup, "Make a Release") and the CHANGELOG `[Unreleased]` section.
- [x] Task 140.120: Update the release SOP 98537416-0e6e-4a02-925f-974a17bfa10a: Step 2 (the `check_notice.py` and `reuse lint` checks as new sub-items), Step 8 (the job attaches the `.spdx` file), Step 9 (the `.spdx` asset), Informed (the artifacts), plus an Updates entry; update `.opencode/command/release.md` ("six standing checks") to match and regenerate the harness bundle (`uv run --frozen specmgr harness-bundle`).
- [x] Task 140.130: Verify ACC-006 and ACC-007; after the merge, close the plan to `done` per the post-merge SOP 1e6d965c. The first release after the merge is checked by `release.sh` itself (REQ-011), so this plan does not stay open for it.

## Progress

### Current Status

**As of 2026-12-23**: Closed out to `done`. PR #319 was merged to `dev` as squash `b4f24824` (tree identical to the branch head `544fe060`); GitHub issue #318 is closed. The push run of "Lint and Test" on `b4f24824` passed, including the REUSE, `NOTICE` and SPDX steps and `lint-corpus`, and so did "Commit messages". The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the v0.41.0 release window. The first release after the merge attaches the SPDX listing, which `release.sh` checks (REQ-011). The historical record lives in the dated Updates entries below; nothing remains in this feature.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-23 06:20:05.186+01:00 - Closeout: PR #319 merged to dev, status progress -> done, issue #318 closed

PR #319 (`feat-318-reuse` into `dev`) was squash-merged on 2026-12-22 as `b4f24824` after every check on its head `544fe060` passed; `git diff 544fe060 b4f24824` is empty, and issue #318 was closed by the merge. The push run of "Lint and Test" on `b4f24824` (run 51177617952) succeeded: `build (3.13)` ran "Check REUSE compliance", the `NOTICE` check and the SPDX smoke step, `build (3.11)` the SPDX smoke step, and `lint-corpus` passed; "Commit messages" (run 51177617687) succeeded. That completes ACC-004 and Task 140.130; every task and acceptance criterion is ticked. The branch name equals the folder id, so the release precheck's closeout gate attributes the delivery to this folder. The first release after the merge carries the SPDX listing, checked by `release.sh` `release-notes`/`status`.

#### 2026-12-22 22:23:32.496+01:00 - PR #319 green; ACC-004 negative case and ACC-005 verified in CI

PR #319 (`feat-318-reuse` into `dev`): every check passes. In "Lint and Test", `build (3.13)` ran "Check REUSE compliance", the `NOTICE` check and the SPDX smoke step, all successful; `build (3.11)` ran the SPDX smoke step successfully (the other two steps skipped by design); `build (3.12)` skipped all three by design. The throwaway draft PR #320 (base `feat-318-reuse`, one file `zz-acc004/uncovered.txt`, committed with only `reuse-lint-file` skipped) made "Check REUSE compliance" fail on `build (3.13)`, naming the file (job 158036999783); `build (3.11)`/`(3.12)` were cancelled by the matrix fail-fast. #320 is closed and its branch deleted on both sides. Tasks 120.110 and 130.110 and ACC-005 done; ACC-004 waits for the push to `dev` after the merge.

#### 2026-12-22 21:45:55.646+01:00 - Second review findings fixed

The second `feat-reviewer` pass (range `ac5d134b..b9068975`) confirmed every first-review finding resolved and found no blocking defect; its findings are fixed. D1: `src/biz/dfch/specmgr/models/iso25010.py` has no REUSE markers any more: the field description "Copyright notice.", which `reuse` read as a holder named "notice.", now reads "The copyright notice." (docstring and `Field(description=...)`; `docs/api` regenerated), and the listing shows only the project's copyright for it; `src/` holds no REUSE markers. D2: the count of short-form `uc` headers corrected to 21. S1: `is_known_spdx_expression` parses the expression (alternating terms and `AND`/`OR`, `WITH` exceptions, balanced parentheses), so `AND MIT`, `MIT MIT` or `(MIT` are rejected. I1: the header of a `NOTICE` entry ends at the first blank line instead of a fixed four lines, a valid name line without a header `License:` line is reported, and the block before the first line of dashes is the project's own header; tests for three copyright lines, a missing `License:` line and the project header. I2: the `release.sh` test's `uv` stub prints a marker that must appear on stderr. I3: the two CI steps that stay on Python 3.13 say why. Open by design: ACC-004, the CI half of ACC-005 and Task 140.130.

#### 2026-12-22 20:58:07.491+01:00 - Implementation review findings fixed

The `feat-reviewer` review (range `ac5d134b..819e7c81`) found no blocking defect; every finding was fixed. E1: `check_notice.py` trusted any SPDX-shaped `License` value (`UNKNOWN`, `BSD`, `Apache`); it now accepts only known SPDX identifiers (`_KNOWN_SPDX_IDS`) and otherwise falls back to the classifier. E2: the `**/*.py` aggregate put copyright text quoted in code into the SPDX listing (`Benjamin Turner`, `ISO/IEC`, sample lines); those lines are now inside `REUSE-IgnoreStart`/`REUSE-IgnoreEnd` comments (the sample line of `tests/test_check_notice.py` is one constant), and the docstring of `check_notice.py` no longer starts a line with "Copyright"; no `.py` entry of the listing has a foreign copyright left (21 `uc` files, 11 under `src/` and 10 under `tests/`, carry their own header in the short form "Ronald Rink, http://d-fens.ch", which is correct). G1: `main()` takes the repository root and is tested for exit 1 with the package named and exit 0. G2: the hook comments and AGENTS.md say that a commit that only deletes a license text or `NOTICE` runs neither hook (CI is the authority). G3 and S1: the `License:` line is read from the entry header only; tests for a dash line and a `License:` line inside a license text. S2: a package that is not installed is its own finding. D1: the CI step runs with `--all-extras`. I1: the `release.sh` message names the untracked-file case and shows the end of the `reuse` output. I2: `libmagic` noted in README and AGENTS.md. I3: the CI smoke step also runs on Python 3.11, the release job's interpreter. I4, D2, D3, D5 to D7: wording in this plan, the README and the DEC. 25 tests in `tests/test_check_notice.py`.

#### 2026-12-22 19:12:47.360+01:00 - Phase 140 documentation done

AGENTS.md: the `reuse lint` and `check_notice.py` commands, a paragraph on the three hooks and `REUSE.toml` (including the untracked-file behaviour of `reuse-lint` and the rule never to run `reuse annotate` on `docs/` or `.specmgr/`), the CI steps, and the release asset and pre-release checks under CI / Release. README: the hooks under "Install pre-commit hooks", the two commands under "Run linters", the release checks and the `.spdx` asset under "Make a Release", and the REUSE/`NOTICE` paragraph under "License". CHANGELOG `[Unreleased]` entry. Release SOP: Step 2 sub-items (e1) `reuse lint` and (e2) `check_notice.py` (lettered so the cited (f)–(h) stay unchanged) with their manual fallback, Step 8 and Step 9 (the `.spdx` asset), Informed, and an Updates entry. `.opencode/command/release.md` updated and the harness bundle regenerated. ACC-006 and ACC-007 verified; `reuse lint` still compliant.

#### 2026-12-22 19:05:36.432+01:00 - Phase 135 done

`scripts/check_notice.py` (stdlib only) reads the direct runtime dependencies from the package's own entry in `uv.lock` (10 packages: the six base dependencies plus `rich`, `typer`, `mcp`, `fastembed`), parses `NOTICE` up to the `BUNDLED THIRD-PARTY CONTENT` heading, and compares each entry's `License:` with the installed package's declared license (`License-Expression`, else a plain-SPDX `License`, else one mapped classifier). The `BSD License` classifier is deliberately not mapped (BSD-2 or BSD-3), so such a package is reported rather than guessed. Its first run found the combined `mcp / mcp-types` entry and the missing `fastembed`. `NOTICE` now has a `mcp` entry, a `fastembed` entry (its own NOTICE file, as Apache-2.0 section 4(d) asks, and the Apache-2.0 text) and the bundled-content section for the adapted Structurizr text (MIT); `license-files` is `["LICENSE", "NOTICE"]`, and the wheel and sdist from `uv build` contain both. Hook `check-notice`, a CI step, and the call in the `release.sh` pre-release checks; 16 tests in `tests/test_check_notice.py`, one more in `tests/test_release_sh.py`; a wrong license in `NOTICE` was shown to fail the hook. `docs/GENERATED.md` regenerated (577 test files). The fastembed NOTICE names optional models under non-commercial or Gemma terms; they are downloaded at runtime and out of scope.

#### 2026-12-22 18:57:38.156+01:00 - Phase 120 implemented, Phase 130 done

`ci.yml` ("Lint and Test", Python 3.13, before the tests): the full `reuse lint` and the `reuse spdx` smoke step, writing to `$RUNNER_TEMP` and checking that `./README.md` is listed; run locally with the same command. `publish.yml` (`create-github-release`): `reuse spdx` writes `dist/biz-dfch-specmgr-<version>.spdx` (the tag without its `v`) after `uv build`, so the existing `gh release upload ... dist/*` attaches it. `*.spdx` in `.gitignore`; `uv build` puts no `.spdx` file into the wheel or the sdist. `scripts/release.sh`: `reuse lint` in the pre-release checks after `uv lock --check`; `release-notes` requires three assets, one of them a `.spdx` file; `status` marks a release without one. Three new tests in `tests/test_release_sh.py` (ACC-012); the release-notes fixture now carries the `.spdx` asset.

#### 2026-12-22 18:55:14.254+01:00 - Phase 110 done

Two local hooks directly after `no-claude-co-author`: `reuse-lint-file` (`uv run --frozen reuse lint-file` over the staged files, `require_serial`) and `reuse-lint` (the full `reuse lint`, only when `REUSE.toml` or `LICENSES/` change). ACC-003 verified with `pre-commit run`: a staged uncovered file fails `reuse-lint-file` and passes once annotated; an untracked uncovered file does not affect it, but fails the full `reuse-lint` (documented). The 213 tests of the five test files that read `.pre-commit-config.yaml` pass unchanged.

#### 2026-12-22 18:55:00.000+01:00 - Phase 100 done

`reuse` 6.3.0 added to the `test` extra (it brings `python-magic`, which needs the system `libmagic`; to watch in CI). `LICENSES/` holds `AGPL-3.0-or-later`, `MIT` and `CC-BY-4.0`. The inventory is in More Information; the unclear groups were decided by dfch. `REUSE.toml` makes the project compliant with REUSE 3.3 (3,520 of 3,520 files); ACC-001, ACC-002, ACC-008 and ACC-011 verified; `specmgr lint --all` passes (204 documents); no SPDX line was written into any file. `reuse lint-file` exists in 6.3.0, and a full `reuse lint` takes about 1 s, which Task 110.100 weighs.

#### 2026-12-22 18:35:14.450+01:00 - Plan refined

Applied every finding of the `feat-refiner` review (4 errors, 11 gaps, 6 discrepancies, 8 improvements): `reuse` in the `test` extra instead of a new dependency group; REQ-006 and ACC-006 limited to license headers, so the SOP and `docs/GENERATED.md` changes are allowed; the release-time check moved into `release.sh` (REQ-011, ACC-012), so the plan closes at the merge; staged-files pre-commit hook so untracked files do not block commits; the override annotation for the session transcripts; the harness bundle as `AGPL-3.0-or-later AND MIT` and a bundled-content section in `NOTICE`; the classification of third-party candidates; the `NOTICE` format and the license lookup order of `check_notice.py`; the knock-on edits in the SOP, `.opencode/command/release.md`, the README and `docs/GENERATED.md`; the exact `reuse spdx` command and a CI smoke step; the project copyright text; the scope list.

#### 2026-12-22 17:26:45.000+01:00 - NOTICE phase added, acceptance criteria completed, DEC accepted

Added Phase 135 (NOTICE check script, `fastembed` entry, `NOTICE` in the wheel and sdist, third-party annotations in `REUSE.toml`) with REQ-008 to REQ-010 and ACC-009 to ACC-011; covered the remaining gaps of the REQ to ACC mapping (push to `dev`, the `.spdx` file not in the PyPI upload, a pre-merge run of the `reuse spdx` command, the license-mismatch case, the documentation of the hooks). The DEC was accepted.

#### 2026-12-22 17:12:32.875+01:00 - Created

Created from the discussion of an SPDX header for specmgr documents, which settled on `REUSE.toml` plus `reuse lint` and a per-release SPDX listing (GitHub issue #318).

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-22 18:55:00.000+01:00 - Classification of the unclear groups

Decided by dfch (Task 100.120): (1) the ISO/IEC 25010 paraphrase (`general_iso25010.md`, `product-quality-model.md`, the generated API page) is the project's own paraphrase, AGPL-3.0-or-later with the project copyright; the ISO/IEC notice stays in the files as text. (2) The two adapted Structurizr reference files are MIT, copyright Benjamin Turner and the project (the project's adaptations contributed under MIT); the harness bundle is `AGPL-3.0-or-later AND MIT`. (3) The captured PlantUML-server SVG fixtures are the project's test data, AGPL-3.0-or-later. (4) The session transcripts and the eval results are the project's working records, AGPL-3.0-or-later with `override`. `CODE_OF_CONDUCT.md` is the Contributor Covenant 2.0 and is annotated CC-BY-4.0 without a separate decision, since its license is stated by its upstream.

#### 2026-12-22 18:55:00.000+01:00 - override for the project's own files, aggregate for Python

The project's own files are annotated with `precedence = "override"`, since many of them quote tags or copyright lines that are not theirs (Design Notes); the Python sources keep `aggregate`, so a header with a different license would still show up.

#### 2026-12-22 18:45:00.000+01:00 - NOTICE lists direct dependencies only

Decided by dfch (Task 135.100): `NOTICE` and `check_notice.py` cover the direct runtime dependencies of the base and the `cli`/`mcp`/`similarity` extras only, not the transitive set from `uv.lock`. The package installs its dependencies rather than bundling them, and a transitive scope would change with every lock update. The combined `mcp / mcp-types` entry is reduced to `mcp` (`mcp-types` is transitive).

#### 2026-12-22 18:35:14.450+01:00 - Bundled third-party content attributed in NOTICE, not through LICENSES in the package

The wheel ships MIT-licensed text inside the harness bundle. Its attribution and license text go into the bundled third-party content section of `NOTICE`, which ships through `license-files`; `LICENSES/*.txt` stays a repository-only REUSE directory, so `license-files` is `["LICENSE", "NOTICE"]`.

#### 2026-12-22 18:35:14.450+01:00 - Release-time check in release.sh, plan closes at the merge

The `.spdx` asset is required by `release.sh` `release-notes`/`status` (REQ-011) instead of being a manual check at the next release, so the plan is closed to `done` after the merge and does not block the next release through the closeout check of the pre-release checks.

#### 2026-12-22 18:35:14.450+01:00 - reuse in the test extra, not a dependency group

`pyproject.toml` declares `dev` and `test` as extras and has no `[dependency-groups]`; `uv add --dev` would add a second, separate `dev` group that `pip install -e ".[dev]"` does not install. `reuse` goes into the `test` extra, which CI, the release job and the `dev` extra already install.

#### 2026-12-22 17:12:32.875+01:00 - SPDX listing generated in publish.yml, not committed

The `reuse spdx` output changes on every run (timestamp, namespace, per-file checksums), so it is attached to the GitHub release by the `create-github-release` job instead of being committed with a drift check; the release SOP only checks that it is attached.

#### 2026-12-22 17:12:32.875+01:00 - Local pre-commit hook on the uv.lock version

The `reuse lint` hook runs `uv run --frozen reuse lint` rather than the upstream `fsfe/reuse-tool` hook, so pre-commit, CI and the release workflow use the one version pinned in `uv.lock`.

### More Information

#### Inventory (Task 100.120, reuse 6.3.0, 2026-12-22)

The first `reuse lint` found 2,252 of 3,520 files without copyright or license information (one full run takes about 1 s), one invalid SPDX expression (this plan's own Design Notes) and the unused `MIT` text. Groups and classification:

- Own (AGPL-3.0-or-later, project copyright): the root files except `CODE_OF_CONDUCT.md`; `.github/`, `.vscode/`; `.opencode/` except the two adapted Structurizr reference files; `.specmgr/` (feature plans, session transcripts, results, evidence, the `tsk_reference.md`/`qa_reference.md` copies, the ISO/IEC/IEEE 29148 outline examples, the feature images); `docs/` (specmgr documents, generated `docs/api/`, `docs/MCP.md`, `docs/GENERATED.md`, the JSON schemas, `docs/archive/`, the coverage badge); `evals/` (agent-test plans and fixtures, the c4-skills run results); `scripts/`; `src/` (58 headerless Python files under `uc/models/v1` and elsewhere, the packaged data including the ISO/IEC 25010 paraphrase); `tests/` (fixtures including the SVG attack corpus and the captured PlantUML-server SVGs).
- Third-party: `CODE_OF_CONDUCT.md` (Contributor Covenant 2.0, CC-BY-4.0); `.opencode/skill/structurizr-validate-loop/references/validate-vs-inspect.md` and `dsl-gotchas.md` (adapted from passionsplay/structurizr-skill, MIT); the harness bundle, which contains them (`AGPL-3.0-or-later AND MIT`).
- Own, ideas only (no text copied): `.opencode/agent/feat-reviewer.md` names Google's "What to look for in a code review" (CC-BY-3.0) as the source of its checklist ideas (found by the implementation review).
- Unclear, decided by dfch: the ISO/IEC 25010 paraphrase, the Structurizr adaptations, the PlantUML fixtures, and the transcripts and eval results (see Decisions Made).
