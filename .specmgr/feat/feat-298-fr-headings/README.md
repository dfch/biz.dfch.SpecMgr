---
classification: null
created: '2026-12-10T17:53:51.738+01:00'
id: feat-298-fr-headings
status: planning
type: feat
updated: '2026-12-10T18:39:02.000+01:00'
version: 1.0.0
---

# Feature: French (fr) Heading-Mapping Table for Language Variants

## Plan

### Overview

specmgr cannot create or read French language variants: `create_<d>(language="fr", id=<EN id>)` fails with "no heading-mapping table for language 'fr' (no packaged file at general/data/headings/fr.json)". The only packaged table is `general/data/headings/de.json`, so every language-aware whole-body domain (req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg) is unusable in French. Use case (GitHub issue #298): a project whose working language is French (public sector, Geneva) keeps its documents in English and needs French variants of some of them, for example a `txt` with an English source for review and a French variant that is sent. Per DEC 38efdb66, adding a language means adding one table file with no code or guard change. This feature ships `fr.json`, gives it the same behaviour as `de`, moves the tests that use `fr` as their "language without a table" example to an unassigned code, and adjusts the table drift test so a table may contain an entry whose translated heading is spelled like the English one (no production code change).

### Requirements

- REQ-001: The package ships `general/data/headings/fr.json`, a flat `<French heading> -> <canonical English heading>` object that covers exactly the model-derived heading set (the same canonical values as `de.json`, one French key per canonical value, no two canonical values sharing a key). A French heading spelled exactly like its English heading (for example `Description`, `Introduction`, `Source`, `Confirmation`, `Impact`, `Notes`) is listed as an identity entry (`"Description": "Description"`).
- REQ-002: French variants behave exactly like German variants: create, get, list, update, edit, set_status, set_classification, delete, list_languages and check_translation_drift work for `language="fr"` in every language-aware domain; `specmgr lint` lints documents under `docs/<type>/fr/`; and a heading left in English in a French variant is passed through unchanged, as for `de`.
- REQ-003: French typography in the table keys: a normal space (U+0020) before `?` in the seven PRB 5W2H question headings; the ASCII apostrophe (U+0027) for every elision (for example `Critères d'acceptation`); accented capitals keep their accent (`État`, not `Etat`); sentence case (only the first word and proper nouns capitalized); every key in Unicode NFC. No code change to heading lookup is made: a heading written with a no-break space (U+00A0 or U+202F), a typographic apostrophe (U+2019), an unaccented capital or a decomposed (NFD) accent is not mapped.
- REQ-004: Every test that uses `fr` as the example of a shape-valid language without a table uses the unassigned ISO 639-1 code `zz` instead, so the suite keeps testing the no-table path.
- REQ-005: The `translate_artifact` prompt, `specmgr://i18n` and the OpenCode translation surfaces name `fr` next to `de` as an example language (no enumerated list of shipped tables), `specmgr://i18n` documents the typography rules of REQ-003 and the one-spelling-per-heading limit, and the `translate_artifact` instructions tell the translator to copy each heading character for character from `specmgr://i18n/headings/<language>`.
- REQ-006: The French heading terms are drafted by the implementer and reviewed and approved by the owner before the feature is done.
- REQ-007: The table drift test accepts identity entries (key equal to its value), and every shipped table is additionally checked for duplicate JSON keys in the raw file, for NFC keys, and for keys free of U+00A0, U+202F and U+2019.

### Acceptance Criteria

- [ ] ACC-001: `tests/general/models/test_heading_table_drift.py` passes for `fr.json` (covers exactly the derived set, no missing or surplus entries, identity entries allowed, no duplicate raw JSON keys, NFC keys, none of U+00A0/U+202F/U+2019 in a key) and `load_heading_table("fr")` succeeds; the drift test still passes for `de.json`.
- [ ] ACC-002: For each of the fourteen language-aware domains, a French variant of an EN source can be created, read, listed, updated, edited, status-changed, classified and deleted, `list_languages` reports `fr` for it, and its parsed model equals the canonical document (the same properties the `de` suites pin).
- [ ] ACC-003: `check_translation_drift(type, id, "fr")` reports `in_sync` for a fresh, complete French variant and reports `missing`/`extra`/`reordered` findings for a deliberately drifted one.
- [ ] ACC-004: `specmgr lint` passes for well-formed documents under `docs/<type>/fr/<xx>/` and reports a parse failure for a broken one.
- [ ] ACC-005: A PRB French variant whose question headings use a normal space before `?` parses. One that uses U+00A0 before `?` does not map that heading, so the heading reaches the PRB parser untranslated and the variant fails to parse; the test pins that `get_prb(language="fr")` returns a `ParseFailureResult` (no change to the error text). The same is pinned for a heading with a typographic apostrophe (U+2019) instead of U+0027.
- [ ] ACC-006: A French variant that keeps one heading in English parses exactly as the same case does for `de`; this includes the identity-entry headings (`## Description` in a French variant maps to itself).
- [ ] ACC-007: No test uses `fr` as a table-less language any more; the no-table tests pass with `zz`.
- [ ] ACC-008: `specmgr://i18n`, the `translate_artifact` instructions and the `.opencode` translate/translation-status command and skill files name `fr`; the resource template `specmgr://i18n/headings/fr` returns the `fr.json` table (pinned by a test); the harness bundle, `docs/MCP.md` and `docs/GENERATED.md` are regenerated without drift.
- [ ] ACC-009: The owner has reviewed and approved the French terms in `fr.json`.

### Scope

#### Included

- The packaged `general/data/headings/fr.json` (all model-derived headings, including the fixed sections such as `## Updates`, the DEC section headings and the PRB question headings).
- The drift-test changes of REQ-007 (test code only).
- Tests for `fr` mirroring the `de` coverage, across all fourteen language-aware domains, including `check_translation_drift`, the `specmgr://i18n/headings/fr` resource and `specmgr lint`.
- Moving the existing "no table" test fixtures off `fr`.
- Documentation and prompt/skill/command updates naming `fr`.

#### Explicitly Out Of Scope

- Any change to heading lookup, such as folding no-break spaces, typographic apostrophes, case or Unicode form (decided: exact match only).
- Any change to the loader or to parse error messages (for example a hint about no-break spaces).
- Flagging headings left in English as drift (decided: same behaviour as `de`).
- Translating closed-vocabulary tokens or anything on the never-translate list (unchanged, DEC 38efdb66 / REQ-010 of feat-197).
- `feat` documents (permanently English only).
- Translating any existing repository document into French.
- Editing the frozen parse-perf corpus (`tests/fixtures/parse-perf/`).
- Languages other than `fr`.

### Dependencies

#### Depends On

- FEAT feat-197-i18n (done): the i18n machinery, the heading-table loader and the drift test.
- FEAT feat-245-shard-docs: the sharded `docs/<type>/<language>/<xx>/` layout that ACC-004 and Task 120.130 use. Its plan is still in `review`, but the layout is merged on `dev` and described as landed in `AGENTS.md`; this is not a blocker.

#### Blocks

- None known.

### Design Notes

- **Table construction**: start from the canonical value set of `de.json` (115 entries) and write one French key per canonical value. The drift test is the completeness check. Note the direction of the loader's pairwise-distinct rule: it rejects two French keys for one canonical heading, but it cannot see one French key used for two canonical headings, because `json.loads` silently keeps the last of two duplicate keys and the drift test then reports the lost heading as MISSING. REQ-007 adds a raw duplicate-key check (`object_pairs_hook`) to the drift test for this reason.
- **Collision-prone pairs**: these canonical headings tend to get the same French word and need distinct keys: `Safety`/`Security` (for example `Sûreté`/`Sécurité`), `Owner`/`Responsible`/`Accountable`, `Requirements`/`Raw Requirements`, `Purpose`/`System Purpose`/`Goals`, `Consequence`/`Consequences`, `Safety`/`Safety and Precautions`. The RASCI headings (`Responsible`, `Accountable`, `Support`, `Consulted`, `Informed`) follow the owner's preferred French convention.
- **Identity entries**: French uses the English word for several headings (at least `Description`, `Introduction`, `Source`, `Confirmation`, `Impact`, `Notes`). The drift test's identity check (`test_no_translated_key_shadows_a_canonical_heading`) currently rejects `key == value`, and `test_every_canonical_heading_has_exactly_one_translation` requires `len(table) == len(fixed)`, so such a heading can be neither left out nor listed. The test is relaxed to allow identity entries; the shadowing check (a key equal to a *different* canonical heading) stays. An identity entry is a no-op at lookup, and `specmgr://i18n` already states that a canonical English heading is always valid in a variant.
- **Typography**: French writes a space before `?`. Lookup is an exact match on the stripped heading text, so the table uses a normal space (U+0020) and authors must type a normal space. mdformat keeps U+00A0, U+202F and U+2019 unchanged, so a no-break space or a typographic apostrophe (both often inserted by editors, and Swiss French typography often uses a thin no-break space or no space before `?`) does not map. Each canonical heading has exactly one key, so only one spelling can map; `specmgr://i18n` states this limit and the `translate_artifact` instructions tell the translator to copy headings from `specmgr://i18n/headings/fr`. Only the seven PRB question headings contain `?`; no canonical heading contains `:`, `;` or `!`.
- **Test fixtures that use `fr`**: the grep `"fr"`/`'fr'`/`/fr/` under `tests/` hits 19 test modules plus `tests/fixtures/parse-perf/feat-l-1.mdtxt`. The fixture belongs to the frozen parse-perf corpus whose bytes `tests/test_parse_perf_corpus.py` pins, and it is not edited (its `fr` is unrelated text). The uses fall into three kinds, and one module can contain more than one kind: (1) `fr` as the example of a language without a table, to move to `zz` (among them `tests/general/models/test_heading_table.py`, `tests/general/resources/test_i18n.py`, `tests/general/tools/test_language_guard.py`, `tests/dec/models/v1/test_parser.py`, `tests/dec/tools/test_i18n_language.py`, `tests/dec/tools/test_i18n_write.py`, `tests/general/prompts/test_translate_artifact.py`, `tests/general/prompts/test_translate_artifact_flow.py`, `tests/general/tools/test_list_languages.py`, `tests/general/tools/test_i18n_all_domains.py`); (2) `fr` as a third language redirected to a copy of `de.json` (`tests/general/tools/test_i18n_three_languages.py`, the third-language case of `tests/general/tools/test_check_translation_drift.py`); (3) `fr` only as a shape-valid code or a directory name, which need no change (`tests/general/tools/test__path_safety.py:151`, `tests/general/tools/test_sharded_doc_paths.py`, `tests/general/tools/test__doc_paths.py`, `tests/general/tools/test_doc_paths_suffix.py`, `tests/commands/test_lint.py:2219`, `tests/commands/test_lint_suffix.py`, `tests/svg/tools/test_i18n_read_surfaces_svg.py:170`, and the lock-key comparisons `de` vs `fr` in `tests/dec/tools/test_i18n_write.py:518` and `tests/general/tools/test_i18n_all_domains.py:811`). Task 100.100 confirms the classification of every hit.
- **Tests that would stay green for the wrong reason**: `tests/general/tools/test_list_languages.py:88-101` copies a German document into `fr/` and expects `parseable=False` "because there is no heading table"; once `fr.json` exists the file still fails, but because of its German headings. `tests/general/prompts/test_translate_artifact.py:70-77` asserts "only `de` ships a table today". Both move to `zz` (kind 1) and their comments are corrected.
- **The table-less code `zz`**: ISO 639-1 reserves no private-use range (ISO 639-2 has `qaa`-`qtz`, three letters, which the `^[a-z]{2}$` guard rejects), so any unassigned two-letter code could be assigned some day. `zz` is the conventional choice and is unassigned; `test__path_safety.py:151` already uses it as a shape-valid example. The third-language redirection uses `xx` (also unassigned) during Phase 100, so `zz` keeps meaning "no table" throughout.
- **Third-language tests**: in Phase 100 the redirected third language moves from `fr` to `xx` (still a copy of `de.json`, German fixture bodies), so the suite is green before `fr.json` exists. In Phase 120 they switch to the real `fr` table with French fixture bodies, which removes the loader-seam redirection.
- **Generic test pattern**: `test_i18n_all_domains.py` derives the German body by reverse-mapping `de.json`. Parametrize the language (`de`, `fr`) instead of copying the suite.
- **Quality gate per phase**: every phase that adds, removes or renames a test file regenerates `docs/GENERATED.md` (`specmgr docs`), since the `specmgr-docs-test-count` pre-commit hook fails on a stale test-file count.

### Related Decisions

- DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772: i18n of the same artifact; adding a language means adding `general/data/headings/<language>.json` with no code or guard change.

### Task List

#### Phase 100: Free the fr code in the test suite

- [ ] Task 100.100: Classify every hit of the grep `"fr"`, `'fr'`, `/fr/` under `tests/` into the three kinds of the Design Notes (leave `tests/fixtures/parse-perf/` untouched), and move every kind-1 use to `zz`, correcting comments that say `fr` has no table (`test_list_languages.py:88-101`, `test_translate_artifact.py:70-77`).
- [ ] Task 100.110: Move the third-language tests (`test_i18n_three_languages.py`, the `test_check_translation_drift.py` third-language case) from `fr` to `xx`, still redirected to a copy of `de.json`.
- [ ] Task 100.120: Run the full suite, regenerate `docs/GENERATED.md` if the test-file count changed, and confirm the suite is green before `fr.json` exists.

#### Phase 110: French heading table

- [ ] Task 110.090: Change `tests/general/models/test_heading_table_drift.py` per REQ-007: allow identity entries (keep the shadowing check), and add per-table checks for duplicate raw JSON keys (`object_pairs_hook`), NFC keys, and keys without U+00A0, U+202F or U+2019. Confirm it passes for `de.json`.
- [ ] Task 110.100: Draft `general/data/headings/fr.json` covering the model-derived set, following the typography rules of REQ-003 (normal space before `?`, ASCII apostrophe, accented capitals, sentence case, NFC) and using identity entries where the French word equals the English one.
- [ ] Task 110.110: Run the heading-table and drift tests for `fr`.
- [ ] Task 110.120: Submit the French terms to the owner for review, listing the identity entries and the collision-prone pairs of the Design Notes (Safety/Security, Owner/Responsible/Accountable, Requirements/Raw Requirements, Purpose/System Purpose/Goals, Consequence/Consequences) and asking for the preferred RASCI terms; apply the corrections (ACC-009).

#### Phase 120: Behavioural tests for fr

- [ ] Task 120.100: Parametrize the `de` all-domain i18n suite over `de` and `fr` (create, get, list, update, edit, set_status, set_classification, delete, list_languages).
- [ ] Task 120.110: Add `check_translation_drift` tests for `fr` (in sync and drifted).
- [ ] Task 120.120: Add the PRB typography tests (normal space maps; U+00A0 before `?` and U+2019 in an elision do not, and the variant returns a `ParseFailureResult`) and the English-heading-left test, including an identity-entry heading.
- [ ] Task 120.130: Add `specmgr lint` tests for `docs/<type>/fr/<xx>/` documents, and the svg read-surface case for `fr`.
- [ ] Task 120.140: Switch the third-language tests from the redirected `xx` to the real `fr` table with French fixture bodies, and remove the loader-seam redirection.
- [ ] Task 120.150: Add a test that `specmgr://i18n/headings/fr` returns the `fr.json` table.
- [ ] Task 120.160: Regenerate `docs/GENERATED.md` and run the full suite.

#### Phase 130: Documentation and host surfaces

- [ ] Task 130.100: Update `general/data/general_i18n.md` (`fr` next to `de` as an example, the typography rules of REQ-003, the one-spelling-per-heading limit) and the `translate_artifact` instructions (copy headings character for character from `specmgr://i18n/headings/<language>`).
- [ ] Task 130.110: Update the `.opencode` translate/translation-status commands and skills to name `fr`, then regenerate the harness bundle.
- [ ] Task 130.120: Regenerate `docs/` (`specmgr docs`, `specmgr mcp-docs`), add a CHANGELOG `[Unreleased]` entry, and run the full quality gate.

## Progress

### Current Status

**As of 2026-12-10**: Planned and refined. Nothing is implemented yet. The open points of issue #298 and of the plan refinement are decided (see Decisions Made).

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T17:39:02.000Z - Plan refined

The plan was refined after a `feat-refiner` review. Changes: identity entries are allowed in heading tables and the drift test gains duplicate-key, NFC and special-character checks (REQ-007, Task 110.090); the typography rules now cover the apostrophe, accented capitals, sentence case and NFC (REQ-003); the `fr` test-fixture inventory is classified into three kinds and the frozen parse-perf fixture is excluded; the third-language tests move to `xx` in Phase 100 and to the real `fr` table in Phase 120 (Task 120.140); ACC-002, ACC-005 and ACC-008 were made precise; the `specmgr://i18n/headings/fr` resource is tested (Task 120.150); `docs/GENERATED.md` is regenerated in every phase gate; the dependencies are tagged references, and feat-245-shard-docs is listed.

#### 2026-12-10T16:53:18.868Z - Created

The plan was created from GitHub issue #298. Finding: many tests use `fr` as the example of a language without a table and must move to an unassigned code before `fr.json` can ship.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T17:39:02.000Z - fr named as an example, no list of shipped languages

The documentation and host surfaces name `fr` next to `de` as an example language. They do not get an enumerated list of shipped tables, which would need an edit for every new language.

#### 2026-12-10T17:39:02.000Z - ASCII apostrophe, accented capitals, sentence case, NFC

The owner chose the ASCII apostrophe (U+0027) for elisions in the table keys, because keyboards and LLM translators usually produce it. Accented capitals keep their accent, headings use sentence case, and keys are NFC. Lookup stays an exact match; a typographic apostrophe (U+2019) is not mapped, and `specmgr://i18n` says so.

#### 2026-12-10T17:39:02.000Z - Identity entries allowed in heading tables

The owner chose to allow table entries whose translated heading equals the canonical English one (for example `"Description": "Description"`), instead of inventing artificial French terms. The drift test's identity check is relaxed; the shadowing check stays. This is a test change only; the loader and lookup are unchanged.

#### 2026-12-10T17:39:02.000Z - zz as the table-less test code

`zz` replaces `fr` as the example of a shape-valid language without a table: it is unassigned in ISO 639-1, conventional, and already used in `test__path_safety.py`. `xx` is used for the redirected third language until the real `fr` table replaces it.

#### 2026-12-10T16:53:18.868Z - Terms drafted by the implementer, reviewed by the owner

The implementer drafts the French heading terms. The owner's review and approval is a required task before the feature is done.

#### 2026-12-10T16:53:18.868Z - Headings left in English behave as for de

A French variant may keep a heading in English. The parser passes it through unchanged, the same as for `de`. The table itself covers the full model-derived set, as the drift test requires.

#### 2026-12-10T16:53:18.868Z - Normal space before question marks

The table uses a normal space (U+0020) before `?`. Heading lookup stays an exact match and gets no space-folding change. A heading with a no-break space is not mapped. This is documented in `specmgr://i18n`. Swiss French typography often uses a thin no-break space or no space before `?`; since each heading has exactly one key, only the normal-space spelling maps, and `specmgr://i18n` states this limit.

### Related PRs / Commits

- GitHub issue #298: French (fr) heading-mapping table for language variants.
