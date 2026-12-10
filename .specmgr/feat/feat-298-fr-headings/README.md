---
classification: null
created: '2026-12-10T17:53:51.738+01:00'
id: feat-298-fr-headings
status: planning
type: feat
updated: '2026-12-10T17:53:51.738+01:00'
version: 1.0.0
---

# Feature: French (fr) Heading-Mapping Table for Language Variants

## Plan

### Overview

specmgr cannot create or read French language variants: `create_<d>(language="fr", id=<EN id>)` fails with "no heading-mapping table for language 'fr' (no packaged file at general/data/headings/fr.json)". The only packaged table is `general/data/headings/de.json`, so every language-aware whole-body domain (req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg) is unusable in French. Use case (GitHub issue #298): a project whose working language is French (public sector, Geneva) keeps its documents in English and needs French variants of some of them, for example a `txt` with an English source for review and a French variant that is sent. Per DEC 38efdb66, adding a language means adding one table file with no code or guard change. This feature ships `fr.json`, gives it the same behaviour as `de`, and moves the tests that use `fr` as their "language without a table" example to an unassigned code.

### Requirements

- REQ-001: The package ships `general/data/headings/fr.json`, a flat `<French heading> -> <canonical English heading>` object that covers exactly the model-derived heading set (the same canonical values as `de.json`, French keys, pairwise distinct).
- REQ-002: French variants behave exactly like German variants: create, get, list, update, edit, set_status, set_classification, delete, list_languages, check_translation_drift and `specmgr lint` work for `language="fr"` in every language-aware domain, and a heading left in English in a French variant is passed through unchanged, as for `de`.
- REQ-003: Headings that end in `?` (the seven PRB 5W2H question headings) use French typography with a normal space (U+0020) before the `?` in the table keys; no code change to heading lookup is made, and a heading written with a no-break space (U+00A0 or U+202F) is not mapped.
- REQ-004: Every test that uses `fr` as the example of a shape-valid language without a table uses an unassigned ISO 639-1 code instead, so the suite keeps testing the no-table path.
- REQ-005: The `translate_artifact` prompt, `specmgr://i18n` and the OpenCode translation surfaces name `fr` as an available language, and `specmgr://i18n` documents the normal-space rule of REQ-003.
- REQ-006: The French heading terms are drafted by the implementer and reviewed and approved by the owner before the feature is done.

### Acceptance Criteria

- [ ] ACC-001: `tests/general/models/test_heading_table_drift.py` passes for `fr.json` (covers exactly the derived set, no missing or surplus entries) and `load_heading_table("fr")` succeeds.
- [ ] ACC-002: For each of the fourteen language-aware domains, a French variant of an EN source can be created, read, listed, updated, status-changed, classified and deleted, and its parsed model equals the canonical document (the same properties the `de` suites pin).
- [ ] ACC-003: `check_translation_drift(type, id, "fr")` reports `in_sync` for a fresh, complete French variant and reports `missing`/`extra`/`reordered` findings for a deliberately drifted one.
- [ ] ACC-004: `specmgr lint` passes for well-formed documents under `docs/<type>/fr/<xx>/` and reports a parse failure for a broken one.
- [ ] ACC-005: A PRB French variant whose question headings use a normal space before `?` parses; one using U+00A0 before `?` does not map that heading (pinned by a test).
- [ ] ACC-006: A French variant that keeps one heading in English parses exactly as the same case does for `de`.
- [ ] ACC-007: No test uses `fr` as a table-less language any more; the no-table tests pass with the replacement code.
- [ ] ACC-008: `specmgr://i18n`, the `translate_artifact` instructions and the `.opencode` translate/translation-status command and skill files name `fr`; the harness bundle, `docs/MCP.md` and `docs/GENERATED.md` are regenerated without drift.
- [ ] ACC-009: The owner has reviewed and approved the French terms in `fr.json`.

### Scope

#### Included

- The packaged `general/data/headings/fr.json` (all model-derived headings, including the fixed sections such as `## Updates`, the DEC section headings and the PRB question headings).
- Tests for `fr` mirroring the `de` coverage, across all fourteen language-aware domains, including `check_translation_drift` and `specmgr lint`.
- Moving the existing "no table" test fixtures off `fr`.
- Documentation and prompt/skill/command updates naming `fr`.

#### Explicitly Out Of Scope

- Any change to heading lookup, such as folding no-break spaces (decided: normal space only).
- Flagging headings left in English as drift (decided: same behaviour as `de`).
- Translating closed-vocabulary tokens or anything on the never-translate list (unchanged, DEC 38efdb66 / REQ-010 of feat-197).
- `feat` documents (permanently English only).
- Translating any existing repository document into French.
- Languages other than `fr`.

### Dependencies

#### Depends On

- feat-197-i18n (done): the i18n machinery, the heading-table loader and the drift test.

#### Blocks

- None known.

### Design Notes

- **Table construction**: start from the canonical value set of `de.json` (115 entries) and write one French key per canonical value. The drift test is the completeness check, and the loader's pairwise-distinct rule prevents two French keys for one canonical heading.
- **Typography**: French writes a space before `?`. Lookup is an exact match on the stripped heading text, so the table uses a normal space (U+0020) and authors must type a normal space. A no-break space, which some editors insert automatically, does not map; `specmgr://i18n` says so. Only the seven PRB question headings contain `?`; no canonical heading contains `:`, `;` or `!`.
- **Test fixtures that use `fr`**: about a dozen modules use `fr` as the example of a language without a table, among them `tests/general/models/test_heading_table.py`, `tests/general/resources/test_i18n.py`, `tests/general/tools/test_language_guard.py`, `tests/general/tools/test_check_translation_drift.py` (whose third-language test copies `de.json` as `fr`), `tests/dec/models/v1/test_parser.py` and `tests/general/tools/test_i18n_three_languages.py` (which redirects `fr` to a copy of `de.json`). Move the no-table cases to an unassigned code (for example `zz`). The third-language tests can use the real `fr` table, which removes the loader-seam redirection.
- **Generic test pattern**: `test_i18n_all_domains.py` derives the German body by reverse-mapping `de.json`. Parametrize the language (`de`, `fr`) instead of copying the suite.

### Related Decisions

- DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772: i18n of the same artifact; adding a language means adding `general/data/headings/<language>.json` with no code or guard change.

### Task List

#### Phase 100: Free the fr code in the test suite

- [ ] Task 100.100: Find every test that uses `fr` as a table-less language (grep `"fr"`, `'fr'`, `/fr/` under `tests/`) and move it to an unassigned code such as `zz`.
- [ ] Task 100.110: Rework the third-language tests (`test_i18n_three_languages.py`, the `test_check_translation_drift.py` third-language case) so they keep passing once a real `fr` table exists.
- [ ] Task 100.120: Run the full suite and confirm it is green before `fr.json` exists.

#### Phase 110: French heading table

- [ ] Task 110.100: Draft `general/data/headings/fr.json` covering the model-derived set, with a normal space before `?` in the PRB question headings.
- [ ] Task 110.110: Run the heading-table and drift tests for `fr`.
- [ ] Task 110.120: Submit the French terms to the owner for review and apply the corrections (ACC-009).

#### Phase 120: Behavioural tests for fr

- [ ] Task 120.100: Parametrize the `de` all-domain i18n suite over `de` and `fr` (create, get, list, update, edit, set_status, set_classification, delete, list_languages).
- [ ] Task 120.110: Add `check_translation_drift` tests for `fr` (in sync and drifted).
- [ ] Task 120.120: Add the PRB typography test (normal space maps, U+00A0 does not) and the English-heading-left test.
- [ ] Task 120.130: Add `specmgr lint` tests for `docs/<type>/fr/<xx>/` documents, and the svg read-surface case for `fr`.

#### Phase 130: Documentation and host surfaces

- [ ] Task 130.100: Update `general/data/general_i18n.md` (available languages, the normal-space rule) and the `translate_artifact` instructions.
- [ ] Task 130.110: Update the `.opencode` translate/translation-status commands and skills to name `fr`, then regenerate the harness bundle.
- [ ] Task 130.120: Regenerate `docs/` (`specmgr docs`, `specmgr mcp-docs`), add a CHANGELOG `[Unreleased]` entry, and run the full quality gate.

## Progress

### Current Status

**As of 2026-12-10**: Planned. Nothing is implemented yet. The open points of issue #298 are decided (see Decisions Made).

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T16:53:18.868Z - Created

The plan was created from GitHub issue #298. Finding: many tests use `fr` as the example of a language without a table and must move to an unassigned code before `fr.json` can ship.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T16:53:18.868Z - Terms drafted by the implementer, reviewed by the owner

The implementer drafts the French heading terms. The owner's review and approval is a required task before the feature is done.

#### 2026-12-10T16:53:18.868Z - Headings left in English behave as for de

A French variant may keep a heading in English. The parser passes it through unchanged, the same as for `de`. The table itself covers the full model-derived set, as the drift test requires.

#### 2026-12-10T16:53:18.868Z - Normal space before question marks

The table uses a normal space (U+0020) before `?`. Heading lookup stays an exact match and gets no space-folding change. A heading with a no-break space is not mapped. This is documented in `specmgr://i18n`.

### Related PRs / Commits

- GitHub issue #298: French (fr) heading-mapping table for language variants.
