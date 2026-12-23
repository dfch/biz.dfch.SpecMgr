---
classification: null
created: '2026-12-23T06:54:38.771+01:00'
id: feat-322-license
status: done
type: feat
updated: '2026-12-23T09:53:21.254+01:00'
version: 1.0.0
---

# Feature: Correct and unify license information (AGPL-3.0-only, two-line SPDX headers)

## Plan

### Overview

Correct the project license from AGPL-3.0-or-later to AGPL-3.0-only everywhere it is declared, and replace the 16-line GNU license notice of every Python file with two SPDX lines. Every Python file gets the header, including the files that have none today. The root `LICENSE` and the license text in `LICENSES/` become byte-identical, and `REUSE.toml` keeps covering every non-code file (specmgr documents included) as it does today. GitHub issue #322.

### Requirements

- REQ-001: The project license is `AGPL-3.0-only` in `pyproject.toml` (`license`), `REUSE.toml` (the project annotation, the `**/*.py` annotation, and `AGPL-3.0-only AND MIT` for the harness bundle), `NOTICE`, `README.md`, `CONTRIBUTING.md`, `SpecMgr-An-Introduction.md`, `AGENTS.md` and `evals/c4-skills/results/provenance.md`. Past `CHANGELOG.md` entries, session transcripts and accepted DECs stay unchanged.
- REQ-002: `LICENSES/` holds `AGPL-3.0-only.txt` and no `AGPL-3.0-or-later.txt`; `LICENSES/AGPL-3.0-only.txt` is byte-identical to the root `LICENSE` (the FSF text with `https` URLs that GitHub recognizes).
- REQ-003: Every tracked `.py` file starts with exactly these two lines (after a shebang line, if present), followed by a blank line before the rest of the file, and contains no other GNU license notice line: `# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch` and `# SPDX-License-Identifier: AGPL-3.0-only`. This holds for `src/`, `tests/`, `scripts/`, `evals/`, `.specmgr/` and `whitelist.py`, for the files with a header today (both copyright variants) and for the files without one (empty `__init__.py` files included).
- REQ-004: `reuse lint` passes, and every tracked non-empty file other than `LICENSE`, `LICENSES/*` and `REUSE.toml` is in the `reuse spdx` listing with `AGPL-3.0-only` (or its third-party license) and the project copyright, as today: no specmgr document gets an SPDX line (DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c, REQ-006 of feat-318-reuse).
- REQ-005: A test pins REQ-002 and REQ-003 and the `pyproject.toml` license, so a new Python file without the header, or a diverging license text, fails the suite.
- REQ-006: A DEC records the change from or-later to only and amends DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c; `.specmgr/conventions.md` describes the header, and `CHANGELOG.md` has an `[Unreleased]` entry.

### Acceptance Criteria

- [x] ACC-001: `git grep -n 'or-later\|any later version'` finds only the hits that remain on purpose: the session transcripts `.specmgr/feat/*/session-*.md`, the accepted DECs (c7fd27ef and a19d1390), the past `CHANGELOG.md` entries and the feat-322 `[Unreleased]` entry, this plan, the feat-318-reuse plan, the feat-250-c4-structurizr-skills plan (left for that open branch), the license text in `LICENSE` and `LICENSES/AGPL-3.0-only.txt`, the "never `-or-later`" rule in `AGENTS.md`, the SPDX identifier list of `scripts/check_notice.py`, and the check data of `scripts/check_license_headers.py` and `tests/test_license_headers.py`; `git grep -c 'SPDX-License-Identifier: AGPL-3.0-only' -- '*.py'` equals the number of tracked `.py` files.
- [x] ACC-002: `cmp LICENSE LICENSES/AGPL-3.0-only.txt` exits 0 and `LICENSES/AGPL-3.0-or-later.txt` does not exist.
- [x] ACC-003: `uv run --frozen reuse lint` exits 0 with `Used licenses: AGPL-3.0-only, CC-BY-4.0, MIT`; the `reuse spdx` listing covers every tracked non-empty file except `LICENSE`, `LICENSES/*` and `REUSE.toml`, and shows `AGPL-3.0-only` with the project copyright for a sample of `docs/` documents, feature READMEs, `README.md` and the `.svg` files.
- [x] ACC-004: The new test fails for a Python file without the header, for a file that keeps a GNU notice line, and for a `LICENSES/AGPL-3.0-only.txt` that differs from `LICENSE`, and passes on the branch.
- [x] ACC-005: ruff, vulture, `scripts/check_notice.py`, `specmgr docs`/`mcp-docs`/`harness-bundle` (no drift after regeneration), `specmgr lint --all` and the full test suite pass.

### Scope

#### Included

- `pyproject.toml`, `REUSE.toml`, `LICENSES/`, `NOTICE`, the root markdown files named in REQ-001, `AGENTS.md`, `.specmgr/conventions.md`, `CHANGELOG.md`.
- The header of every tracked `.py` file.
- A header test, a new DEC, regenerated `docs/api/`, `docs/GENERATED.md` and harness bundle where they change.

#### Explicitly Out Of Scope

- SPDX headers in specmgr documents, markdown, `.svg` or data files (covered by `REUSE.toml`, DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c).
- Headers in shell scripts and other non-Python code (covered by `REUSE.toml`).
- Rewriting session transcripts, past changelog entries or accepted DECs.
- Releases already published: they stay under AGPL-3.0-or-later.

### Dependencies

#### Depends On

- feat-318-reuse (done): `REUSE.toml`, `LICENSES/`, the `reuse` hooks and CI steps.

### Design Notes

The AGPL text is the same for `-only` and `-or-later`; the choice is made by the notices around it. Until now every notice said or-later: `pyproject.toml` since the first commit, `REUSE.toml`, `LICENSES/AGPL-3.0-or-later.txt`, `NOTICE`, the README and every Python header.

`reuse download` gives one SPDX text for both identifiers (34,020 bytes, `http` URLs, reflowed), while the root `LICENSE` is the FSF original (34,523 bytes, `https` URLs). The two have the same words. The FSF original is kept in both places, so `LICENSE` stays the file GitHub and PyPI show, and `LICENSES/AGPL-3.0-only.txt` is a byte copy of it; `reuse lint` does not compare license texts with the SPDX list.

Header rewrite, a one-off script not committed: in a file with the old notice, the block from `# Copyright (C) 2026 ...` through `# SPDX-License-Identifier: AGPL-3.0-or-later` (16 lines in every file; the 21 headers without "d-fens GmbH" differ only in the copyright holder, and one test file, `tests/uc/tools/test_plantuml_encode.py`, had a variant warranty line) is replaced by the two lines; a file without a header gets the two lines and a blank line inserted after the shebang line, if any, else at the top. An empty file becomes the two lines. The script refuses a file whose notice block does not have one of the known shapes, so nothing is rewritten by guess.

The `**/*.py` annotation of `REUSE.toml` uses `closest` (Phase 130; it was `aggregate`): a Python file's own header decides, and the annotation applies only to a Python file without one. With `aggregate`, every Python file had its header's license and copyright plus the annotation's in the `reuse spdx` listing (two copyright entries per file); with `closest` it has one of each. A header with another license is still never masked: it is what the listing shows, and the header check rejects it.

Baseline measured on dev 63aef305 (reuse 6.3.0): 1,389 tracked `.py` files, 1,239 with the old notice (1,218 with "d-fens GmbH", 21 without), 150 without a header; `reuse lint` compliant, 3,522 of 3,522 files covered; the 144 tracked files outside the listing are `LICENSE`, `LICENSES/*`, `REUSE.toml` and empty files.

### Related Decisions

- DEC a19d1390-b71d-41f3-99a9-3dce605f81b1: License the project under AGPL-3.0-only with two-line SPDX headers in every Python file.
- DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c: Declare license and copyright with REUSE.toml, check with reuse lint, publish the SPDX listing per release.

### Task List

#### Phase 100: License declaration

- [x] Task 100.100: Write the DEC (AGPL-3.0-only, two-line SPDX headers; amends DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c) and link it here: DEC a19d1390-b71d-41f3-99a9-3dce605f81b1.
- [x] Task 100.110: Copy `LICENSE` to `LICENSES/AGPL-3.0-only.txt`, remove `LICENSES/AGPL-3.0-or-later.txt`; change `pyproject.toml`, `REUSE.toml`, `NOTICE` (REQ-001, REQ-002).

#### Phase 110: Python headers

- [x] Task 110.100: Rewrite the headers of every tracked `.py` file with the one-off script of Design Notes (REQ-003).
- [x] Task 110.110: Add the header test (REQ-005, ACC-004).

#### Phase 120: Documentation and checks

- [x] Task 120.100: Update `README.md`, `CONTRIBUTING.md`, `SpecMgr-An-Introduction.md`, `AGENTS.md`, `evals/c4-skills/results/provenance.md`, `.specmgr/conventions.md` and `CHANGELOG.md` (REQ-001, REQ-006).
- [x] Task 120.110: Regenerate `docs/`, `docs/GENERATED.md` and the harness bundle; run every check of ACC-001 to ACC-005.

#### Phase 130: Review fixes

- [x] Task 130.100: G1 -- the header check accepts a file without a final newline whose third line is code (`len(lines) > 3`); require a blank third line whenever there is one, and add the case without a final newline to the checker tests.
- [x] Task 130.110: G2 -- the header check misses a further `SPDX-` tag line or a `Copyright` line (any case) in the leading comment block, and a GNU notice after the module docstring; reject both, and add a test case for each.
- [x] Task 130.120: G3 -- a headerless `.py` file outside `src/`, `tests/` and `evals/` (e.g. `scripts/`, `.specmgr/feat/*/bin/`, `whitelist.py`) passes every local hook, since the `pytest` hook is scoped and `REUSE.toml` covers `**/*.py`; add a fast local pre-commit hook over every staged `.py` file that runs the same checker as the test (one implementation, no duplicated logic), and document it in AGENTS.md.
- [x] Task 130.130: S1 -- narrow the `REUSE-IgnoreStart`/`REUSE-IgnoreEnd` regions of the header test (or of the shared checker) to the test data that needs them, so a real tag elsewhere in the module is not ignored; `reuse lint` stays compliant.
- [x] Task 130.140: I1 and D4 -- change the `**/*.py` annotation of `REUSE.toml` from `aggregate` to `closest`, so a file's own header decides and the SPDX listing has one license and one copyright entry per Python file; correct the Design Notes and the `REUSE.toml`/AGENTS.md wording about `aggregate`; verify with `reuse lint` and `reuse spdx`.
- [x] Task 130.150: S2 -- quote the two header lines in AGENTS.md as a fenced code block, not as inline code wrapped across lines.
- [x] Task 130.160: D1 -- reword ACC-001 so its exception list names every hit that remains on purpose (the license text in `LICENSE` and `LICENSES/AGPL-3.0-only.txt`, the "never `-or-later`" rule in AGENTS.md, the feat-250-c4-structurizr-skills plan, `scripts/check_notice.py`'s identifier list, the header test data and the CHANGELOG entry).
- [x] Task 130.170: D3 -- correct the Design Notes: every old notice block was 16 lines; the 21 differing headers differ only in the copyright holder, and one test file had a variant warranty line.
- [x] Task 130.180: D5 -- the new CHANGELOG entry must not say a file is replaced that no release shipped (`LICENSES/` is unreleased); reword it.
- [x] Task 130.190: I3 -- the README badge says AGPL-3.0-only.
- [x] Task 130.200: D2 -- set the plan status to `review` with the specmgr tools (generic `set_status`, `type="feat"`), never by hand; record the phase in Updates; regenerate `docs/GENERATED.md` if the test count changes; run ruff, vulture, `reuse lint`, `check_notice.py`, `specmgr lint` on the changed documents and the full test suite.

## Progress

### Current Status

**As of 2026-12-23**: Closed out to `done`. PR #324 was merged to `dev` as squash `3cbbd442` (tree identical to the branch head `4eb1c542`); GitHub issue #322 is closed. The push run of "Lint and Test" on `3cbbd442` passed, including `reuse lint`, the header test and `lint-corpus`, and so did "Commit messages". The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the v0.41.0 release window. The historical record lives in the dated Updates entries below; nothing remains in this feature.

### Updates

#### 2026-12-23 09:53:21.254+01:00 - Closeout: PR #324 merged to dev, status review -> done, issue #322 closed

PR #324 (`feat-322-license` into `dev`) was squash-merged on 2026-12-23 as `3cbbd442`; `git diff 4eb1c542 3cbbd442` is empty, and issue #322 was closed by the merge. On the PR, every check passed after dev was merged into the branch; the CodeQL gate reported two alerts that already existed on `dev` (#3 `tests/evals/agent_test/test_opencode.py`, #2 `src/biz/dfch/specmgr/svg/tools/_content.py`), shown as new only because the shorter header moved their lines, and both were dismissed as false positives by decision of the owner. The push run of "Lint and Test" on `3cbbd442` (run 51287478644) succeeded: `build` 3.11/3.12/3.13, `plantuml-parser` and `lint-corpus`; "Commit messages" (run 51287478609) succeeded. Every task and acceptance criterion is ticked. The branch name equals the folder id, so the release precheck's closeout gate attributes the delivery to this folder.

#### 2026-12-23 08:15:25.000+01:00 - dev merged into the branch for PR #324

CI on PR #324 failed on the merge with dev: feat-306 (25bcdd0c) added `tests/general/test_update_recovery_stop_rule.py` with the old or-later header (`reuse lint`, the header test) and one test file (`docs/GENERATED.md` count). Merged origin/dev, gave that file the two-line header, regenerated `docs/GENERATED.md`, and moved the feat-322 CHANGELOG entry under the existing `[Unreleased]` Changed heading.

#### 2026-12-23 07:47:20.000+01:00 - Phase 130 review fixes, status review

The header check moved to `scripts/check_license_headers.py`, the one implementation that `tests/test_license_headers.py` imports and the new pre-commit hook `license-headers` (after `check-notice`, every staged `.py` file) runs; it now rejects code directly after the header without a final newline (G1), a further SPDX tag or copyright line in the leading comment block and the GNU notice text in the module docstring (G2), with a test case for each. The REUSE-Ignore regions hold only the check data (S1). `REUSE.toml` `**/*.py` uses `closest`: the `reuse spdx` listing has one license and one copyright entry for each of the 1,391 Python files (with `aggregate` it had two of each). AGENTS.md (header as a code block, the hook, `closest`), ACC-001, Design Notes, the CHANGELOG entry and the README badge are corrected. ruff, vulture, `reuse lint` (3,618 of 3,618 files), `check_notice.py`, the header check (1,391 files), `specmgr docs`/`harness-bundle` (no drift), `pre-commit run` over the changed files and the suite (8,172 passed, 18 skipped) pass.

#### 2026-12-23 07:11:15.000+01:00 - Implemented, all checks green

1,389 Python headers rewritten (1,239 replaced, 150 added, including empty files); `LICENSES/AGPL-3.0-only.txt` is a byte copy of `LICENSE`; `pyproject.toml`, `REUSE.toml`, `NOTICE` and the documentation declare AGPL-3.0-only; `tests/test_license_headers.py` added (wrapped in REUSE-IgnoreStart/End, since its test data holds SPDX lines). `reuse lint` compliant (3,617 of 3,617 files; the 52 tracked files outside the listing are `LICENSE`, `LICENSES/*`, `REUSE.toml` and 47 empty files); ruff, vulture, `check_notice.py`, `specmgr lint --all` (206) and the suite (8,164 passed, 18 skipped) pass. The or-later statement in the feat-250-c4-structurizr-skills plan is left for that open branch.

#### 2026-12-23 06:54:38.771+01:00 - Created

Plan created from the inventory on dev 63aef305 (GitHub issue #322).

### Decisions Made

#### 2026-12-23 07:40:00.000+01:00 - Review findings fixed in Phase 130, I2 and I4 not fixed

The implementation review (feat-reviewer over the staged change against dev 63aef305) found no errors; Phase 130 fixes G1-G3, D1-D5, S1, S2, I1 and I3. Not fixed: I2 (CRLF/BOM-specific messages; no such file in the tree) and I4 (NOTICE wording).

#### 2026-12-23 06:54:38.771+01:00 - FSF license text in LICENSE and LICENSES

`LICENSES/AGPL-3.0-only.txt` is a byte copy of the root `LICENSE` (the FSF original), not the reflowed SPDX text, so the two cannot drift and a test can pin them.
