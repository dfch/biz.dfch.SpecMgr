---
classification: null
created: '2026-12-31T15:47:21.000Z'
id: feat-349-de-ss
status: done
type: feat
updated: '2026-12-31T22:20:10.575+01:00'
version: 1.0.0
---

# Feature: The German Heading Table Uses "ss" Instead of the Sharp S

## Plan

### Overview

The German heading table `src/biz/dfch/specmgr/general/data/headings/de.json` spells one key with the sharp s: `"Sicherheit und Vorsichtsmaßnahmen": "Safety and Precautions"` (the `sop` H2 `## Safety and Precautions`). The heading lookup is an exact match, so a German `sop` variant must write `Vorsichtsmaßnahmen` to parse. Repositories that adopt SpecMgr spell their German documentation with "ss" (Swiss Standard German orthography, which has no ß; biz.dfch.CiGateCi feat-4, decision D21), and the `ß` key forces them to keep this one heading in a spelling they do not use anywhere else. The table must use "ss": the key becomes `"Sicherheit und Vorsichtsmassnahmen"`. GitHub issue #349 tracks it; this plan is the source of truth for the scope.

A heading table maps each translated heading to exactly one canonical heading, and its values must be pairwise distinct (`general/models/heading_table.py`), so the table cannot accept both spellings. The change is therefore BREAKING in both directions for a German `sop` variant with this heading: after the change a document with the `ß` heading fails to parse until the heading is renamed (or replaced by the canonical English heading, which a variant always accepts), and a document with the new "ss" heading fails to parse under SpecMgr 0.41.1 and older. This repository holds no German document (`docs/*/de/` does not exist), so no in-tree document changes.

### Requirements

- REQ-001: `de.json` maps `"Sicherheit und Vorsichtsmassnahmen"` to `"Safety and Precautions"`, and no `de.json` key contains `ß` (U+00DF) or `ẞ` (U+1E9E). Every other entry is unchanged.
- REQ-002: `tests/general/models/test_heading_table_drift.py` enforces a per-language key rule next to the global `_FORBIDDEN_KEY_CHARACTERS` (which stays global and unchanged): a mapping `language -> {forbidden character: fix text}` holding `de -> {ß, ẞ}` with the "ss" fix, and a pure helper `language_key_failures(language, table)` returning one message per offending key, naming the key and the "ss" fix. Committed tests cover it: every shipped table passes; an inline table with the `ß` key fails with a message naming the key and the "ss" fix; the rule does not fire for `fr`; every language in the mapping is a shipped table (a mistyped language cannot disable the rule silently). The four places that list the drift test's key rules name the new rule: the test file's module docstring, the AGENTS.md feat-197-i18n paragraph ("rejects ... a key containing U+00A0, U+202F or U+2019 (feat-298)"), the repo-root `README.md` "Adding a language." bullet ("It also rejects ... a typographic apostrophe (U+2019)"), and DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772, which gains an Updates entry recording the `de` key rule and the BREAKING key change, as feat-298 recorded its key rule there ("Heading-table contract clarified by feat-298").
- REQ-003: The new test file `tests/general/tools/test_i18n_de_spelling.py` (two-line SPDX header; `docs/GENERATED.md` regenerated in the same commit) proves the change for a German `sop` variant built with `_TempDocsMixin`/`SPECS_BY_NAME` of `test_i18n_all_domains.py`, following `test_i18n_fr_typography.py`. The "ss" heading is selected with `heading_for("de", "Safety and Precautions")`, never hard-coded; the `ß` spelling is derived from it with `.replace("ss", "ß")`, and the test asserts that the key contains exactly one "ss" and that the derived spelling is neither a `de.json` key nor a canonical heading. At the model level (`parse_sop_body(..., language="de")`): the variant with the "ss" heading parses, and its `body.safety_and_precautions` is not `None` and equals the EN document's section. Through the tool (`get_sop(id, language="de")`): the control variant, seeded with `_TempDocsMixin.seed()` (which goes through `create_sop`), parses; then the variant file is overwritten on disk with the `ß` spelling (`create_sop` would reject that body, so it cannot be seeded directly; `DocCache` re-validates the content hash, so no stale entry), and `get_sop` returns a `ParseFailureResult` (error text not pinned). Precondition, so the optional section cannot pass for the wrong reason: an unknown H2 in that position fails while the canonical `## Safety and Precautions` parses. The AGENTS.md i18n test list ("The tests: ...") names the new file (the `de` spelling rule, feat-349).
- REQ-004: The `specmgr://i18n` resource (`src/biz/dfch/specmgr/general/data/general_i18n.md`) gains the subsection `` ### 3.2 German spelling (`de`) `` directly after `` ### 3.1 French typography (`fr`) ``: German headings copied from the table use "ss", never `ß`/`ẞ`, with the example `Sicherheit und Vorsichtsmassnahmen`; a heading written with `ß` is not mapped; the rule applies to the fixed-text headings the table maps only: a free heading (in a `txt` body or a `set` `## Description`) is not checked against the table, so a free heading with `ß` is accepted (in a `set`, a free heading that equals a table key is read as its canonical heading in the parsed model, the file keeps it as written), and prose keeps the document's own orthography. `### 3.2 Reading a table` becomes `### 3.3 Reading a table`. No cross-reference changes: every reference to a `specmgr://i18n` section in `src/`, `tests/`, `.opencode/`, `AGENTS.md`, the repo-root `README.md` and `docs/` names only section 3.1 or 5.3, never 3.2, and `tests/general/resources/test_i18n.py` selects sections by heading text; `CHANGELOG.md` history entries are never renumbered. The general key-rule bullet of section 3 ("A table key is in Unicode NFC ...") gains a pointer that the language subsections hold language-specific key rules.
- REQ-005: A test class `TestI18nDocumentsGermanSpelling` in `tests/general/resources/test_i18n.py`, mirroring `TestI18nDocumentsFrenchTypography`, asserts that section 3.2 states the "ss, never ß/ẞ" rule and that its example is a `de.json` key that contains "ss" and no `ß`/`ẞ`.
- REQ-006: The translator guidance `src/biz/dfch/specmgr/general/data/general_translate_artifact_instructions.md` (the `translate_artifact` prompt) points to section 3.2 for `de` next to its section 3.1 pointer for `fr`, and its "differs in one character" examples gain "`ß` in place of `ss` in `de`"; `tests/general/prompts/test_translate_artifact.py` pins both next to the existing pins.
- REQ-007: The repo-root `README.md` i18n user text, which today says "For the French typography rules of the headings ... see `specmgr://i18n` section 3.1", also says that German headings use "ss" (never `ß`), see section 3.2.
- REQ-008: `CHANGELOG.md` `[Unreleased]` gains, before the existing `### Fixed` and in the order of the 0.41.0 section, an `### Upgrade notes` section and a `### Changed` section, both citing feat-349 / GitHub issue #349. `### Changed` holds the entry marked **BREAKING**: a German `sop` variant with the `ß` heading must rename it to `## Sicherheit und Vorsichtsmassnahmen` or use the canonical `## Safety and Precautions`; it quotes the error a user sees without its document-dependent line numbers (`expected Procedure (heading 'Procedure'), found no match; ... begins with:`, with the heading `## Sicherheit und Vorsichtsmaßnahmen` on the next line, quoted as two lines in a code block), so the error is traced to this entry and never "repaired" by deleting the section. `### Upgrade notes` says: upgrade every SpecMgr install that reads or writes German `sop` documents together, since a document with the "ss" heading fails under 0.41.1 and older with the mirror error, the same text naming `## Sicherheit und Vorsichtsmassnahmen`; while versions are mixed, use the canonical `## Safety and Precautions`; do not repair such a document with an older SpecMgr.
- REQ-009: The quality gate is green on the branch, each command exiting 0 as written: `uv run --frozen --all-extras ruff format --check`, `uv run --frozen --all-extras ruff check`, `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60`, `uv run --frozen --all-extras reuse lint`, `uv run --frozen --all-extras pytest -n auto`, `uv run --frozen --all-extras specmgr lint .specmgr/feat/feat-349-de-ss/README.md docs/dec/en/38/38efdb66-8025-45c5-bbe8-45b25fc7a772-multi-language-artifact-variants-directory-layout-heading-ma.md` (the plan and the DEC changed by Task 100.110), `uv run --frozen --all-extras specmgr docs` followed by `git diff --exit-code docs/`, `uv run --frozen --all-extras python scripts/check_generated_test_count.py` and `uv run --frozen --all-extras python scripts/check_license_headers.py tests/general/tools/test_i18n_de_spelling.py` (the `pytest` pre-commit hook does not run for a data-only commit, so the suite runs explicitly). The plan's status moves `planning -> progress -> review -> done`; the pull request merges into `dev`, issue #349 closes, and the post-merge bookkeeping follows SOP 1e6d965c-5c24-4337-9a3b-830f4c30d5d6.

### Acceptance Criteria

- [x] ACC-001: `git grep -n -e "ß" -e "ẞ" -- src/biz/dfch/specmgr/general/data/headings/` finds nothing (locale-independent: no bracket expression), `de.json` holds `"Sicherheit und Vorsichtsmassnahmen": "Safety and Precautions"`, and `git diff --numstat f771c446 -- src/biz/dfch/specmgr/general/data/headings/de.json` (the recorded branch point) prints `1` added and `1` deleted line (one replaced line).
- [x] ACC-002: The REQ-002 tests pass, including the inline-table failure that names the key and the "ss" fix, the `fr` no-op and the shipped-language check; the drift-test docstring, the AGENTS.md paragraph and the `README.md` "Adding a language." bullet name the rule, and DEC 38efdb66 holds the Updates entry.
- [x] ACC-003: `tests/general/tools/test_i18n_de_spelling.py` passes with every REQ-003 assertion (derivation checks, model-level parse and section equality, tool-level `ParseFailureResult`, precondition); `scripts/check_license_headers.py` on it and `scripts/check_generated_test_count.py` exit 0; the AGENTS.md test list names the file.
- [x] ACC-004: `specmgr://i18n` holds `` ### 3.2 German spelling (`de`) `` with the "ss, never ß/ẞ" rule for the fixed-text headings the table maps (free headings not checked against the table, as REQ-004 states) and `### 3.3 Reading a table`, the section 3 key-rule bullet points to the language subsections, and no cross-reference to a `specmgr://i18n` section number changed.
- [x] ACC-005: `TestI18nDocumentsGermanSpelling` passes, asserting the rule sentence and that the example is a `de.json` key with "ss" and no `ß`/`ẞ`.
- [x] ACC-006: The `translate_artifact` prompt carries the section 3.2 pointer for `de` and the `ß`-for-`ss` example, both pinned by `test_translate_artifact.py`.
- [x] ACC-007: The repo-root `README.md` names the German "ss" rule and section 3.2 next to the French section 3.1 pointer.
- [x] ACC-008: `CHANGELOG.md` `[Unreleased]` reads `### Upgrade notes`, `### Changed`, `### Fixed` in that order; the BREAKING entry names both fixes and quotes, as two lines in a code block, `expected Procedure (heading 'Procedure'), found no match; ... begins with:` and the next line `## Sicherheit und Vorsichtsmaßnahmen`; the upgrade note names the mirror error with `Vorsichtsmassnahmen`; the upgrade note covers upgrading together, the canonical heading for mixed versions and no repair with an older SpecMgr; both cite feat-349 / #349.
- [x] ACC-009: Every gate command of REQ-009 exits 0 on the branch (recorded in Updates), including `specmgr lint` over the plan and DEC 38efdb66; the pull request is merged into `dev`, issue #349 is closed, the squash and its tree identity are verified and recorded per SOP 1e6d965c Steps 1-7, and the status is `done`.

### Scope

#### Included

- The one `de.json` key; the `de`-only key guard with its committed tests and the four key-rule listings (DEC 38efdb66 Updates entry included); the `sop` behavior test file and its AGENTS.md listing; the `specmgr://i18n` subsection and its pin test; the `translate_artifact` pointer and example with their pins; the repo-root `README.md` pointer; the CHANGELOG upgrade note and BREAKING entry; the gate and the post-merge bookkeeping.

#### Explicitly Out Of Scope

- Accepting both spellings (an alias or a lookup that folds `ß` to "ss"): the table values must be pairwise distinct and the lookup is an exact match by design (feat-197-i18n, feat-298-fr-headings); folding would be a lookup change for every language.
- `ß` in non-heading text (body prose, titles, test data such as `Grüße` in `tests/test_textio.py`): only heading-table keys are in scope.
- A migration tool for adopting repositories: the CHANGELOG entry names the one-line fix.
- A release: the change ships with the next regular release under SOP 98537416-0e6e-4a02-925f-974a17bfa10a, which this feature does not run.

### Dependencies

#### Depends On

- None (branches from `dev` at `f771c446`).

#### Blocks

- biz.dfch.CiGateCi feat-4 (decision D21, an external repository, not a resolvable reference here): its German `sop` variants can use "ss" once a release carries this change.

### Design Notes

The guard of REQ-002 follows the duplicate-key precedent of the drift test (`raw_duplicate_key_failures` and `test_a_raw_duplicate_key_fails_naming_the_key_and_both_canonical_headings`): a pure helper over a table dict, tested on the shipped tables and on an inline failing table, so the negative case is committed and repeatable rather than a one-off scratch-copy check. A later language-specific spelling rule is one more mapping entry. The table-drift test already proves the value set is unchanged; ACC-001's one-line diff proves the keys are.

`## Safety and Precautions` is optional in an SOP (`sop/models/v1/body.py`), so the negative case of REQ-003 needs the precondition that an unmapped heading fails for the right reason (the precedent is the PRB question-heading case of `test_i18n_fr_typography.py`). The second refinement confirmed it with today's table: the `ß` heading and the canonical heading parse, an unknown heading and the "ss" spelling fail with `Sop > Procedure: expected Procedure (heading 'Procedure'), found no match; remaining text starts at line N of the normalized body (M line(s)) and begins with:` followed by the heading line; after the change the two spellings swap.

The new subsection is numbered 3.2 because no cross-reference anywhere names 3.2 today (only 3.1 and 5.3 are cited), so inserting it there moves no referenced section number.

The mirror break (an "ss" document under an older SpecMgr) is a body error about an unknown section; under the feat-326 repair rules an older repair flow could be led to remove the section, which is why the upgrade note says not to repair such a document with an older SpecMgr.

### Related Decisions

- FEAT feat-197-i18n (DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772) — the heading tables and their exact-match lookup.
- FEAT feat-298-fr-headings — the precedent for a language-specific spelling rule (`fr` typography), its guard, its `specmgr://i18n` subsection, its pin test and its `translate_artifact` pointer.
- SOP 1e6d965c-5c24-4337-9a3b-830f4c30d5d6 — the post-merge feature bookkeeping.

### Task List

#### Phase 100: Table, Guards and Documentation

- [x] Task 100.100: Set the status to `progress`, and change the `de.json` key to `"Sicherheit und Vorsichtsmassnahmen"` (REQ-001, ACC-001).
- [x] Task 100.110: Add the per-language key rule, `language_key_failures` and its committed tests to `tests/general/models/test_heading_table_drift.py`; update its module docstring, the AGENTS.md feat-197-i18n paragraph and the `README.md` "Adding a language." bullet, and add the Updates entry to DEC 38efdb66 through the generic `edit`/`update` tool (`type="dec"`): a `### <ISO 8601 timestamp with T> - <title>` heading placed directly below `## Updates` (newest first, enforced by `validate_newest_first`), in the form of the feat-298 entry (REQ-002, ACC-002).
- [x] Task 100.120: Add `tests/general/tools/test_i18n_de_spelling.py` (SPDX header) with every REQ-003 assertion, add it to the AGENTS.md i18n test list, and regenerate `docs/GENERATED.md` in the same commit (REQ-003, ACC-003).
- [x] Task 100.130: Add `` ### 3.2 German spelling (`de`) `` to `general_i18n.md`, renumber `Reading a table` to 3.3, add the pointer to the section 3 key-rule bullet, and add `TestI18nDocumentsGermanSpelling` to `tests/general/resources/test_i18n.py` (REQ-004, REQ-005, ACC-004, ACC-005).
- [x] Task 100.140: Add the section 3.2 pointer and the `ß`-for-`ss` example to `general_translate_artifact_instructions.md` and pin both in `tests/general/prompts/test_translate_artifact.py` (REQ-006, ACC-006).
- [x] Task 100.150: Add the German "ss" pointer to the repo-root `README.md` (REQ-007, ACC-007).
- [x] Task 100.160: Add `### Upgrade notes` and `### Changed` (BREAKING) before `### Fixed` in `CHANGELOG.md` `[Unreleased]` (REQ-008, ACC-008).
- [x] Task 100.170: Run every gate command of REQ-009 and record the results; set the status to `review`; open the pull request into `dev` (REQ-009, ACC-009).
- [x] Task 100.180: After the merge, follow SOP 1e6d965c Steps 1-7 in full (verify the merge, tree identity, bookkeeping kind and gate attribution, edit the plan, lint the plan, commit and push the plan alone to `dev`, report); in addition to the SOP, confirm issue #349 is closed (REQ-009, ACC-009). Done 2026-12-31: SOP 1e6d965c Steps 1-7 followed (PR #350 merged as squash `91be91dd`, tree identity verified, closeout, plan edited and linted); issue #349 closed on merge.

## Progress

### Current Status

**As of 2026-12-31**: Closed out. PR #350 was merged to `dev` on 2026-12-31 (squash commit `91be91dd`), GitHub issue #349 closed on merge, and the status moved `review -> done`; every task and acceptance criterion is ticked and nothing remains in this feature. The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the release window since `v0.41.1` (the branch was named exactly like the folder id, so the gate attributes the delivery, and `status: done` satisfies it). The historical record lives in the dated Updates entries below.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-31 21:20:10.575Z - Closeout: PR #350 merged to dev, status review -> done, issue #349 closed

PR #350 was merged to `dev` on 2026-12-31 (merged_at 2026-12-31T21:18:59Z) as squash commit `91be91dd9ab8de09c42377c7d285147f93d145aa`, which is the tip of `origin/dev` (`git ls-remote origin dev`); the branch head was `5cefc38c8b1822a8cd18c864b0245986d8ebe6b8`. GitHub issue #349 closed on merge (2026-12-31T21:19:00Z) via the PR body's `Closes #349`.

Tree identity: `git diff 5cefc38c 91be91dd --stat` is not empty; it shows only `.specmgr/feat/feat-148-agent-identity/README.md`. The cause is `d3f6ef36` ("docs: close feat-148-agent-identity without implementation"), which landed on `dev` after the branch point `f771c446`, so the parent of the squash already carried it. The squash commit's own diff (`git diff 91be91dd^ 91be91dd`) is byte-identical to the branch diff (`git diff f771c446 5cefc38c`), so this is neither a manual merge nor a stale head.

CI on the final head `5cefc38c` was green: build (3.11) pass 14m35s, build (3.12) pass 24m9s, build (3.13) pass 21m49s, build (3.14) pass 12m49s, plantuml-parser pass 6m30s, CodeQL/Analyze pass, "No Co-authored-by trailer for Claude" pass, lint-corpus skipped (dev push only). Commits on the PR: `796de53f` (plan), `8b5c26a5` (Phase 100), `c125cf0a` (status `review`), `8b57a31c` (first review fixes), `6a90318d` (second review fixes), `5cefc38c` (third review fixes); three feat-reviewer passes found no error.

Bookkeeping kind: closeout (with Task 100.180 ticked, every task is ticked and no phase is deferred); the status moved `review -> done`, and ACC-009 and Task 100.180 are ticked. The branch was named exactly like the folder id (`feat-349-de-ss`), so the release precheck attributes the delivery to this folder, and the closeout satisfies the feat-closeout gate for the release window since `v0.41.1`. What landed on `dev`: the German heading table spelled with `ss` instead of `ß`, the guards and tests of Phase 100, and the documentation updates. Nothing remains in this feature.

#### 2026-12-31 20:46:02.660Z - Third review findings applied (Task 100.170 follow-up)

CI of PR #350 is green on head `6a90318d` (the second review fixes): build (3.11) pass 18m26s, build (3.12) pass 17m19s, build (3.13) pass 18m11s, build (3.14) pass 12m57s, plantuml-parser pass 4m50s, CodeQL/Analyze pass, "No Co-authored-by trailer for Claude" pass, lint-corpus skipped (dev push only); merge state CLEAN.

A third, focused feat-reviewer pass over `8b57a31c..6a90318d` found no errors; every finding is applied. D1: the claim that the drift check compares free headings "as-is" was wrong: `heading_skeleton` (`general/models/translation_drift.py`) maps every H2-H6 heading through the document language's table, free headings included. The `txt` and `set` rows of the `specmgr://i18n` section 5.2 table and the AGENTS.md `txt/` bullet now say that the drift check maps a free heading through the table like any other heading, so a free heading that equals a table key matches the source heading that equals its canonical heading, and any other renamed free heading is reported as `missing` + `extra` drift; both rows keep the advice to keep free headings exactly as in the source (the `set` row no longer calls its rule "the `txt` opaque-body rule", since the two parsers differ). The docstring of `TestTxtFreeHeadingDrift` (`tests/txt/models/v1/test_parser_language.py`) made the same claim and is corrected; the class gained a test for a table-key free heading. No other such claim exists in `src/`, `tests/`, `.opencode/`, `README.md`, `AGENTS.md` or `docs/*.md`. Verified with `heading_skeleton` and `compare_skeletons` and the `de` table, an EN `### Safety and Precautions` against a `de` variant: `### Sicherheit und Vorsichtsmassnahmen` (a table key) gives no finding, `### Sicherheitshinweise` (no key) gives `missing` + `extra`, for both a `set` (`## Description`) and a `txt` body. I1: "is not checked against the table" is now "needs no table entry" in section 3.2, the repo-root `README.md` and AGENTS.md; `TestI18nDocumentsGermanSpelling` pins the new sentence and the absence of the old one. I2: a new test in `TestI18nDocumentsGermanSpelling` pins the section 5.2 `set` row (the "reads one that equals a table key as its canonical heading" clause and the drift wording) and the `txt` row drift wording. I3: the redundant `assertFalse(_parses(body))` before the `assertRaises` block in `tests/general/tools/test_i18n_de_spelling.py` is removed (`_parses` is still used by the precondition test). D2: Current Status, this entry, `6a90318d` in Related PRs / Commits.

Gate on the working tree: `uv run --frozen --all-extras ruff format --check` (2751 files already formatted, exit 0); `uv run --frozen --all-extras ruff check` (exit 0); `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` (exit 0); `uv run --frozen --all-extras reuse lint` (3673/3673 compliant, exit 0); `uv run --frozen --all-extras pytest -n auto` (8508 passed, 18 skipped, exit 0); `uv run --frozen --all-extras specmgr docs` (exit 0) then `git diff --stat docs/` (empty); `uv run --frozen --all-extras python scripts/check_generated_test_count.py` (exit 0); `uv run --frozen --all-extras specmgr lint` over the plan and DEC 38efdb66 (exit 0, run after this entry was written).

#### 2026-12-31 19:12:00.000Z - Second review findings applied (Task 100.170 follow-up)

CI of PR #350 is green on head `8b57a31c` (the first review fixes): build (3.11) pass 14m18s, build (3.12) pass 15m36s, build (3.13) pass 20m39s, build (3.14) pass 13m55s, plantuml-parser pass 4m21s, CodeQL/Analyze pass, "No Co-authored-by trailer for Claude" pass, lint-corpus skipped (dev push only); merge state CLEAN.

A second feat-reviewer pass found no errors; every finding is applied. D1: the sentence that a free heading "needs no table entry and stays as written" was exact for `txt` only (`txt/models/v1/parser.py` maps only `## Updates`), while `set/models/v1/parser.py` runs `normalize_heading_lines` over the whole body, so a free heading in `## Description` that equals a table key is read as its canonical heading in the parsed model (checked: `### Sicherheit` -> `### Safety`, `### Straße` stays; the file is unchanged). The new wording says a free heading is not checked against the table, so a free heading with `ß` is accepted, and, in a `set` document, one that equals a table key is read as its canonical heading in the parsed model: `specmgr://i18n` section 3.2 and the `set` row of the never-translate table (`general_i18n.md`, which said "the parser accepts them verbatim"), the repo-root `README.md` pointer and the AGENTS.md feat-197-i18n paragraph; `TestI18nDocumentsGermanSpelling` pins the new sentences (no other test pinned the old `set` row text). S1: the AGENTS.md parenthesis uses a semicolon in place of the comma splice. I1: REQ-004 and ACC-004 name the fixed-text headings the table maps and the free-heading behaviour, as shipped; ACC-004 stays ticked. I2: the model-level `ß` test in `tests/general/tools/test_i18n_de_spelling.py` also asserts that the `parse_sop_body` error names the derived `ß` heading (checked, wording not pinned). D2: Current Status and this entry. D3: `8b57a31c` in Related PRs / Commits.

Gate on the working tree: `uv run --frozen --all-extras ruff format --check` (2751 files already formatted, exit 0); `uv run --frozen --all-extras ruff check` (exit 0); `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` (exit 0); `uv run --frozen --all-extras reuse lint` (3673/3673 compliant, exit 0); `uv run --frozen --all-extras pytest -n auto` (8506 passed, 18 skipped, exit 0); `uv run --frozen --all-extras specmgr docs` (exit 0) then `git diff --stat docs/` (empty); `uv run --frozen --all-extras python scripts/check_generated_test_count.py` (exit 0); `uv run --frozen --all-extras python scripts/check_license_headers.py tests/general/tools/test_i18n_de_spelling.py` (no problem, exit 0); `uv run --frozen --all-extras specmgr lint` over the plan and DEC 38efdb66 (exit 0, run after this entry was written).

#### 2026-12-31 18:36:25.702Z - Status review, PR #350 opened, review findings applied (Task 100.170)

Phase 100 was committed as `8b5c26a5` and the status set to `review` (`c125cf0a`, through `set_status`). PR #350 (https://github.com/dfch/biz.dfch.SpecMgr/pull/350, against `dev`, closes #349) is open; its CI on head `c125cf0a` is green: build 3.11/3.12/3.13 pass, build 3.14 pass (the `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` drift checks and the pull-request `specmgr lint` step), plantuml-parser, CodeQL and the commit-message check pass, lint-corpus skipped (dev push only), mergeable. The gate is green on the committed tree: the orchestrator re-ran ruff format/check, vulture, `reuse lint`, `pytest -n auto` (8506 passed, 18 skipped) and `specmgr lint` over the plan and DEC 38efdb66 on `c125cf0a`, all exit 0; and on the clean `c125cf0a` tree, before the edits below, `uv run --frozen --all-extras specmgr docs` (exit 0) followed by `git diff --exit-code docs/` exited 0, which closes the exit 1 the previous entry recorded before the commit.

The feat-reviewer report found no errors; every finding is applied in this commit. D1-D4: this Current Status, this entry, PR #350 and the commits in Related PRs / Commits, ACC-001 to ACC-008 and Task 100.170 ticked (ACC-009 and Task 100.180 stay open until after the merge). S1: the repo-root `README.md` "Adding a language." bullet lists the key rules with one "and", as AGENTS.md does. S2: `_parses` in `tests/general/tools/test_i18n_de_spelling.py` has a docstring and returns `result`. I1: the tool-level test also asserts that the `ParseFailureResult` error contains the derived `ß` heading (it is in the error's "begins with:" excerpt; checked, wording not pinned). I2: the German rule names the fixed-text headings the table maps, and a free heading in a `txt` body or a `set` `## Description` stays as written: `specmgr://i18n` section 3.2 (`general_i18n.md`), the repo-root `README.md` pointer and the AGENTS.md feat-197-i18n paragraph; `TestI18nDocumentsGermanSpelling` pins the new sentences. I3: the capital-sharp-s drift test asserts the full fix text `write "SS" or "ss"`.

Gate after the fixes, on the working tree: `uv run --frozen --all-extras ruff format --check` (2751 files already formatted, exit 0); `uv run --frozen --all-extras ruff check` (exit 0); `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` (exit 0); `uv run --frozen --all-extras reuse lint` (compliant, exit 0); `uv run --frozen --all-extras pytest -n auto` (8506 passed, 18 skipped, exit 0); `uv run --frozen --all-extras specmgr docs` (exit 0) then `git diff --stat docs/` (empty); `uv run --frozen --all-extras python scripts/check_generated_test_count.py` (exit 0); `uv run --frozen --all-extras python scripts/check_license_headers.py tests/general/tools/test_i18n_de_spelling.py` (no problem, exit 0); `uv run --frozen --all-extras specmgr lint` over the plan and DEC 38efdb66 (exit 0, run after this entry was written).

#### 2026-12-31 17:34:29.757Z - Phase 100 implemented (Tasks 100.100-100.160) and the gate run

Status set to `progress`. Task 100.100: `de.json` line 86 now reads `"Sicherheit und Vorsichtsmassnahmen": "Safety and Precautions"`; no other entry changed. Task 100.110: `tests/general/models/test_heading_table_drift.py` gained `_LANGUAGE_FORBIDDEN_KEY_CHARACTERS` (`de -> {U+00DF, U+1E9E}` with the "ss" fix text), the pure helper `language_key_failures(language, table)` and five tests (every shipped table passes; an inline `de` table with the `ß` key fails naming the key and `write "ss"`; the capital sharp s fails; the rule does not fire for `fr`; every language in the mapping is a shipped table); the module docstring, the AGENTS.md feat-197-i18n paragraph and the `README.md` "Adding a language." bullet name the rule; DEC 38efdb66 gained the Updates entry `2026-12-31T17:29:57.702Z - German key spelling and a per-language key rule added by feat-349` through the generic `edit` tool (the write moved the DEC's frontmatter `version` from `1.0.0` to the current dec schema version `1.1.0`, as every SpecMgr write does). Task 100.120: `tests/general/tools/test_i18n_de_spelling.py` (SPDX header, five tests: derivation checks, the precondition, model-level parse and section equality, the model-level `ß` failure, and the tool-level `ParseFailureResult` after overwriting the seeded control variant); listed in the AGENTS.md i18n test list; `docs/GENERATED.md` regenerated (597 -> 598 test files). Against the old table, the new file's tests and the drift test's shipped-table key rule fail (checked by temporarily restoring the `f771c446` table, then restoring the new one). Task 100.130: `specmgr://i18n` section `3.2 German spelling (de)`, `3.3 Reading a table`, the key-rule bullet's pointer, and `TestI18nDocumentsGermanSpelling` (four tests). Task 100.140: the `translate_artifact` instructions name `ß` in place of `ss` in `de` and the section 3.2 pointer, pinned by `test_the_german_spelling_rule_is_named`. Task 100.150: the repo-root `README.md` German pointer next to the French one. Task 100.160: `CHANGELOG.md` `[Unreleased]` reads `### Upgrade notes`, `### Changed` (BREAKING, the two-line error quote verified against the parser's actual output), `### Fixed`.

Gate (REQ-009), run on the uncommitted working tree: `uv run --frozen --all-extras ruff format --check` (2751 files already formatted, exit 0); `uv run --frozen --all-extras ruff check` (all checks passed, exit 0); `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` (exit 0); `uv run --frozen --all-extras reuse lint` (3673/3673 compliant, exit 0); `uv run --frozen --all-extras pytest -n auto` (8506 passed, 18 skipped, exit 0); `uv run --frozen --all-extras specmgr lint .specmgr/feat/feat-349-de-ss/README.md docs/dec/en/38/38efdb66-8025-45c5-bbe8-45b25fc7a772-multi-language-artifact-variants-directory-layout-heading-ma.md` (exit 0, recorded after this entry was written); `uv run --frozen --all-extras specmgr docs` (exit 0) then `git diff --exit-code docs/` (exit 1 before the commit: it shows only the intended `docs/GENERATED.md` test count change and the DEC 38efdb66 entry; a second `specmgr docs` run changes nothing further); `uv run --frozen --all-extras python scripts/check_generated_test_count.py` (exit 0); `uv run --frozen --all-extras python scripts/check_license_headers.py tests/general/tools/test_i18n_de_spelling.py` (no problem, exit 0). ACC-001: `git grep -n -e "ß" -e "ẞ" -- src/biz/dfch/specmgr/general/data/headings/` finds nothing (exit 1) and `git diff --numstat f771c446 -- src/biz/dfch/specmgr/general/data/headings/de.json` prints `1 1`. Every `specmgr://i18n` section 3.2 reference in `src/`, `tests/`, `.opencode/`, AGENTS.md, README.md and `docs/` is a new one of this phase.

#### 2026-12-31 17:26:02.000Z - Refined per the focused fourth feat-refiner report

The focused fourth pass found no errors; every finding was applied. G1: the gate lints DEC 38efdb66 together with the plan (REQ-009, ACC-009). D1: the quoted error is two lines, the heading following `begins with:` on the next line (REQ-008, ACC-008, the third-pass entry). D2: Task 100.180 lists the seven SOP 1e6d965c steps as they are, and the issue check is marked as this plan's own addition. I1: ACC-001 uses `git diff --numstat` (one added, one deleted line). I2: Task 100.110 names the DEC entry's heading form and position. The pass dry-ran the DEC entry through `validate(type="dec", full=True)` (valid), confirmed `seed()` returns the variant path, and confirmed SOP 1e6d965c has Steps 1-7.

#### 2026-12-31 17:18:10.000Z - Refined per the focused third feat-refiner report

The focused third pass reviewed only the items the second refinement changed; it found no errors, and every finding was applied. G1: DEC 38efdb66 gets an Updates entry as the fourth key-rule listing, as feat-298 did (REQ-002, Task 100.110). D1: the repo-root `README.md` key rules are in the "Adding a language." bullet, not "Headings.". D2: the quoted error is now the text the parser emits (`expected Procedure (heading 'Procedure'), found no match; ... begins with:`, the heading on the next line), without document-dependent line numbers (REQ-008, ACC-008, Design Notes). I1: the `ß` variant is written over the seeded control file, since `create_sop` rejects it (REQ-003). I2: ACC-001 diffs against the recorded branch point `f771c446`. I3: the gate commands are written as run, with `uv run --frozen --all-extras`. I4: Task 100.180 names SOP 1e6d965c Steps 1-7 and the tree-identity check. The pass confirmed empirically that the model-level section equality holds and the precondition is true; all five direct references resolve.

#### 2026-12-31 17:11:40.000Z - Refined per the second feat-refiner report

Every finding of the second `feat-refiner` report was applied; the plan now has nine requirements and nine acceptance criteria (ACC-NNN verifies REQ-NNN). G1: the break in the other direction (an "ss" document under 0.41.1 and older) gets an `### Upgrade notes` section and the BREAKING entry quotes the error shape (REQ-008). G2: the repo-root `README.md` "Headings" bullet names the rule (REQ-002). G3: the repo-root `README.md` gets a German pointer (new REQ-007). G4: the AGENTS.md i18n test list names the new file (REQ-003). G5: the SPDX header and the `docs/GENERATED.md` regeneration are in REQ-003/ACC-003. D1: the precondition is part of REQ-003. D2: the `ß` spelling is derived from the table key with checks. I1: the guard's negative case is a committed test over a pure helper. I2: ACC-005 states what the test asserts. I3: ACC-001 checks a one-line diff. I4: section 3.2 covers heading text only, and the prompt gets the `ß`-for-`ss` example. I5: REQ-003 separates the model-level and tool-level assertions. I6: REQ-009 names the gate commands, the status transitions and SOP 1e6d965c. I7: the CHANGELOG cites feat-349 / #349. I8: grammar fixed. The report found every reference resolved and confirmed the precondition empirically.

#### 2026-12-31 17:10:00.000Z - One acceptance criterion per requirement

The acceptance criteria were renumbered so that ACC-NNN verifies REQ-NNN, eight each: the former ACC-004 (which covered REQ-004 and REQ-005) was split into ACC-004 and ACC-005, and the later ones shifted by one; the task references follow.

#### 2026-12-31 16:58:43.000Z - Refined per the feat-refiner report

Every finding of the `feat-refiner` report was applied. E1: ACC-001's check no longer uses a locale-dependent bracket expression. G1: the new subsection is pinned by `TestI18nDocumentsGermanSpelling` (REQ-005). G2/D1: the subsection is fixed as 3.2 and no cross-reference changes, with the repo-root `README.md` in the sweep and `CHANGELOG.md` history excluded. G3: the drift-test docstring and AGENTS.md name the new rule. G4: the `translate_artifact` prompt points to section 3.2 for `de` (REQ-006). D2: ACC-002 checks the "ss" fix text. I1: the behavior test gets its own file. I2: the CHANGELOG entry names the canonical-heading alternative and its `### Changed` placement. I3: a pointer in the section 3 key-rule bullet. I4: a release is out of scope. I5: "Swiss Standard German orthography". The report's reference-graph walk found all direct references resolved.

#### 2026-12-31 15:47:21.000Z - Created

Issue #349 filed on 2026-12-28; worktree and branch `feat-349-de-ss` created from `dev` (`f771c446`) and this plan written. The issue body was reduced to a pointer to this plan, which is the source of truth.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-31 17:34:29.757Z - The German key rule also forbids the capital sharp s, and the new test reuses the fr helpers

`_LANGUAGE_FORBIDDEN_KEY_CHARACTERS["de"]` holds U+00DF and U+1E9E (REQ-002), each with its own fix text (`write "ss"`; `write "SS" or "ss"`), and each is tested. `test_i18n_de_spelling.py` imports `_heading_lines`, `_rename_heading` and `_rewrite_body` from `test_i18n_fr_typography.py` rather than copying them, as that file imports `_TempDocsMixin` from `test_i18n_all_domains.py`.

#### 2026-12-31 17:11:40.000Z - An upgrade note for the mirror break

The change breaks in both directions, so the CHANGELOG gets an `### Upgrade notes` section following the 0.41.0 precedent, and the BREAKING entry quotes the error a user sees, so the error is traced to this change instead of being repaired by deleting the section.

#### 2026-12-31 16:58:43.000Z - The translate prompt points to the German rule

The `translate_artifact` prompt gets a section 3.2 pointer for `de`, like the existing section 3.1 pointer for `fr`, because translators follow the prompt, not the resource alone; the pin test is extended accordingly.

#### 2026-12-31 15:47:21.000Z - One spelling, no folding

The table carries the "ss" key only. Keeping the `ß` key next to it is impossible (one translation per canonical heading, values pairwise distinct), and folding `ß` to "ss" at lookup would change the exact-match lookup for every language. The break for a German `ß` heading is accepted and named in the CHANGELOG.

### Related PRs / Commits

- GitHub issue #349 (this feature's tracking issue).
- Branch and worktree `feat-349-de-ss`, from `dev` (`f771c446`).
- PR #350 (against `dev`, closes #349), squash-merged to `dev` as `91be91dd` on 2026-12-31: https://github.com/dfch/biz.dfch.SpecMgr/pull/350.
- `796de53f` (plan), `8b5c26a5` (Phase 100, Tasks 100.100-100.160), `c125cf0a` (status `review`), `8b57a31c` (first review fixes), `6a90318d` (second review fixes), `5cefc38c` (third review fixes).

### More Information

- None.
