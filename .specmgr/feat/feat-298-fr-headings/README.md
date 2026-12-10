---
classification: null
created: '2026-12-10T17:53:51.738+01:00'
id: feat-298-fr-headings
status: review
type: feat
updated: '2026-12-10T21:16:44.573Z'
version: 1.0.0
---

# Feature: French (fr) Heading-Mapping Table for Language Variants

## Plan

### Overview

specmgr cannot create or read French language variants: `create_<d>(language="fr", id=<EN id>)` fails with "no heading-mapping table for language 'fr' (no packaged file at general/data/headings/fr.json)". The only packaged table is `general/data/headings/de.json`, so every language-aware whole-body domain (req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg) is unusable in French. Use case (GitHub issue #298): a project whose working language is French (public sector, Geneva) keeps its documents in English and needs French variants of some of them, for example a `txt` with an English source for review and a French variant that is sent. Per DEC 38efdb66, adding a language means adding one table file with no code or guard change. This feature ships `fr.json`, gives it the same behaviour as `de`, moves the tests that use `fr` as their "language without a table" example to an unassigned code, and adjusts the table drift test so a table may contain an entry whose translated heading is spelled like the English one (no production code change).

### Requirements

- REQ-001: The package ships `general/data/headings/fr.json`, a flat `<French heading> -> <canonical English heading>` object that covers exactly the model-derived heading set the drift test computes (one French key per canonical heading, no two canonical headings sharing a key; `de.json`'s value set is only the starting point for drafting). A French heading spelled exactly like its English heading (for example `Description`, `Introduction`, `Source`, `Confirmation`, `Impact`, `Notes`) is listed as an identity entry (`"Description": "Description"`).
- REQ-002: French variants behave exactly like German variants: create, get, list, update, edit, set_status, set_classification, delete, list_languages and check_translation_drift work for `language="fr"` in every language-aware domain; `specmgr lint` lints documents under `docs/<type>/fr/`; and a heading left in English in a French variant is passed through unchanged, as for `de`.
- REQ-003: French typography in the table keys: a normal space (U+0020) before `?` in the seven PRB 5W2H question headings; the ASCII apostrophe (U+0027) for every elision (for example `Critères d'acceptation`); accented capitals keep their accent (`État`, not `Etat`); sentence case (only the first word and proper nouns capitalized); every key in Unicode NFC. No code change to heading lookup is made: a heading written with a no-break space (U+00A0 or U+202F), a typographic apostrophe (U+2019), an unaccented capital or a decomposed (NFD) accent is not mapped.
- REQ-004: Every test that uses `fr` as the example of a shape-valid language without a table uses the unassigned ISO 639-1 code `zz` instead, so the suite keeps testing the no-table path.
- REQ-005: The `translate_artifact` prompt, `specmgr://i18n` and the OpenCode translation surfaces name `fr` next to `de` as an example language (no enumerated list of shipped tables), `specmgr://i18n` documents the typography rules of REQ-003 and the one-spelling-per-heading limit, and the `translate_artifact` instructions tell the translator to copy each heading character for character from `specmgr://i18n/headings/<language>`. The table contract described in the repository `README.md` ("Adding a language") and in the `AGENTS.md` feat-197 paragraph is updated to allow identity entries and to name the new table checks of REQ-007.
- REQ-006: The French heading terms are drafted by the implementer and reviewed and approved by the owner before the feature is done.
- REQ-007: The table drift test accepts identity entries (key equal to its value), and every shipped table is additionally checked for duplicate JSON keys in the raw file, for NFC keys, and for keys free of U+00A0, U+202F and U+2019. A duplicate-key failure names the duplicated key and every canonical heading mapped to it in the raw file.

### Acceptance Criteria

- [x] ACC-001: `tests/general/models/test_heading_table_drift.py` passes for `fr.json` (covers exactly the derived set, no missing or surplus entries, identity entries allowed, no duplicate raw JSON keys, NFC keys, none of U+00A0/U+202F/U+2019 in a key) and `load_heading_table("fr")` succeeds; the drift test still passes for `de.json`; a test pins that a raw table with a duplicate key fails with a message naming the key and both canonical headings.
- [x] ACC-002: For each of the fourteen language-aware domains, a French variant of an EN source can be created, read, listed, updated, edited, status-changed, classified and deleted, and `list_languages` reports `fr` for it. For the thirteen markdown domains this is pinned by the all-domain suite parametrized over `de` and `fr`, including that the parsed model equals the canonical document; for `svg` it is pinned by `fr` counterparts of the `de` cases in the `tests/svg/tools/` modules (create, get/list, update/edit, set_status/set_classification, delete).
- [x] ACC-003: For the thirteen markdown domains, `check_translation_drift(type, id, "fr")` reports `in_sync` for a fresh, complete French variant and reports `missing`/`extra`/`reordered` findings for a deliberately drifted one. For `svg`, it reports no structural finding, reports staleness when the EN source is newer, and reports `unparseable` for a French variant that fails to parse.
- [x] ACC-004: `specmgr lint` passes for well-formed documents under `docs/<type>/fr/<xx>/` and reports a parse failure for a broken one.
- [x] ACC-005: A PRB French variant whose question headings use a normal space before `?` parses. Each of the following is not mapped, so the heading reaches the parser untranslated and the variant fails to parse; each test pins that `get_<d>(language="fr")` returns a `ParseFailureResult` (no change to the error text): (a) a PRB question heading with U+00A0 before `?`; (b) the same with U+202F; (c) a mandatory heading whose `fr.json` key contains an elision (for example VCR `Critères d'acceptation`), written with U+2019 instead of U+0027; (d) a mandatory heading whose `fr.json` key contains an accented capital or accented letter, written once without the accent (for example `Etat`) and once in NFD. The test cases select their headings from `fr.json` (a key containing `'`, a key containing a non-ASCII letter), not from hard-coded strings.
- [x] ACC-006: A French variant that keeps one heading in English parses exactly as the same case does for `de`; this includes the identity-entry headings (`## Description` in a French variant maps to itself).
- [x] ACC-007: No test uses `fr` as a table-less language any more; the no-table tests pass with `zz`.
- [x] ACC-008: `specmgr://i18n`, the `translate_artifact` instructions and the `.opencode` translate/translation-status command and skill files name `fr`; a test pins that `specmgr://i18n` documents the REQ-003 typography rules (normal space before `?`, ASCII apostrophe, no-break spaces and U+2019 not mapped) and the one-spelling-per-heading limit, and that the `translate_artifact` instructions tell the translator to copy each heading character for character from `specmgr://i18n/headings/<language>`; the resource template `specmgr://i18n/headings/fr` returns the `fr.json` table (pinned by a test); the repository `README.md` "Adding a language" and the `AGENTS.md` feat-197 paragraph describe identity entries and the new table checks; the harness bundle, `docs/MCP.md` and `docs/GENERATED.md` are regenerated without drift.
- [x] ACC-009: The owner has reviewed and approved the French terms in `fr.json`; the approval is recorded as a dated entry in Decisions Made that names the approved `fr.json` commit.

### Scope

#### Included

- The packaged `general/data/headings/fr.json` (all model-derived headings, including the fixed sections such as `## Updates`, the DEC section headings and the PRB question headings).
- The drift-test changes of REQ-007 (test code only).
- Tests for `fr` mirroring the `de` coverage, across all fourteen language-aware domains (`svg` included), including `check_translation_drift`, the `specmgr://i18n/headings/fr` resource and `specmgr lint`.
- Moving the existing "no table" test fixtures off `fr`.
- Documentation and prompt/skill/command updates naming `fr`, and the table-contract text in the repository `README.md` and `AGENTS.md`.

#### Explicitly Out Of Scope

- Any change to heading lookup, such as folding no-break spaces, typographic apostrophes, case or Unicode form (decided: exact match only).
- Any change to the loader's behaviour or new hints in parse error messages (for example a hint about no-break spaces). Correcting the inverted wording of the loader's duplicate-value docstring and error message is in scope (Phase 150, Task 150.190).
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

- **Table construction**: the completeness authority is the model-derived heading set the drift test computes; `de.json`'s canonical value set (115 entries today) is the starting point for drafting, one French key per canonical value. Note the direction of the loader's pairwise-distinct rule: it rejects two French keys for one canonical heading, but it cannot see one French key used for two canonical headings, because `json.loads` silently keeps the last of two duplicate keys and the drift test then reports the lost heading as MISSING. REQ-007 adds a raw duplicate-key check (`object_pairs_hook`) to the drift test for this reason; its failure message names the key and both canonical headings, so the fix is clear from the message alone.
- **Collision-prone groups**: these canonical headings tend to get the same or a near-synonym French word and need distinct, clearly different keys. This list is the one handed to the owner in Task 110.120:
  - `Safety`/`Security` (for example `Sûreté`/`Sécurité`)
  - `Safety`/`Safety and Precautions`
  - `Owner`/`Responsible`/`Accountable`
  - `Requirements`/`Raw Requirements`
  - `Purpose`/`System Purpose`/`Goals`
  - `Consequence`/`Consequences`
  - `Updates`/`Recent Updates`
  - `Verification`/`Verifies`
  - `Scope`/`System Scope`
  - `Characteristics`/`Characteristic Information`/`Physical Characteristics`
  - `Notes`/`More Information`/`Related Information`
  - `Decisions`/`Decision Outcome`
  - `Cause`/`Trigger`
  - the RASCI headings (`Responsible`, `Accountable`, `Support`, `Consulted`, `Informed`), which follow the owner's preferred French convention
- **Identity entries**: French uses the English word for several headings (at least `Description`, `Introduction`, `Source`, `Confirmation`, `Impact`, `Notes`). The drift test's identity check (`test_no_translated_key_shadows_a_canonical_heading`) currently rejects `key == value`, and `test_every_canonical_heading_has_exactly_one_translation` requires `len(table) == len(fixed)`, so such a heading can be neither left out nor listed. The test is relaxed to allow identity entries; the shadowing check (a key equal to a *different* canonical heading) stays. An identity entry is a no-op at lookup, and `specmgr://i18n` already states that a canonical English heading is always valid in a variant. The docstrings and assert messages of these two tests mention German or forbid identity entries (`test_heading_table_drift.py:197` "two German spellings", `:241-252`); they are made language-neutral and describe identity entries as allowed.
- **Task 110.090 numbering**: Task 110.090 is placed before Task 110.100 on purpose: the drift test must accept identity entries before `fr.json` can pass it.
- **Typography**: French writes a space before `?`. Lookup is an exact match on the stripped heading text, so the table uses a normal space (U+0020) and authors must type a normal space. mdformat keeps U+00A0, U+202F and U+2019 unchanged, so a no-break space or a typographic apostrophe (both often inserted by editors, and Swiss French typography often uses a thin no-break space or no space before `?`) does not map. Each canonical heading has exactly one key, so only one spelling can map; `specmgr://i18n` states this limit and the `translate_artifact` instructions tell the translator to copy headings from `specmgr://i18n/headings/fr`. Only the seven PRB question headings contain `?`; no canonical heading contains `:`, `;` or `!`. Whether a PRB question heading contains an elision depends on the drafted terms, so the U+2019 negative case uses a heading whose key contains `'` (for example VCR `Critères d'acceptation`), separate from the PRB `?` cases.
- **Test fixtures that use `fr`**: the grep `"fr"`/`'fr'`/`/fr/` under `tests/` hits 19 test modules plus `tests/fixtures/parse-perf/feat-l-1.mdtxt`. The fixture belongs to the frozen parse-perf corpus whose bytes `tests/test_parse_perf_corpus.py` pins, and it is not edited (its `fr` is unrelated text). The uses fall into three kinds, and one module can contain more than one kind: (1) `fr` as the example of a language without a table, to move to `zz` (among them `tests/general/models/test_heading_table.py`, `tests/general/resources/test_i18n.py`, `tests/general/tools/test_language_guard.py`, `tests/dec/models/v1/test_parser.py`, `tests/dec/tools/test_i18n_language.py`, `tests/dec/tools/test_i18n_write.py`, `tests/general/prompts/test_translate_artifact.py`, `tests/general/prompts/test_translate_artifact_flow.py`, `tests/general/tools/test_list_languages.py`, `tests/general/tools/test_i18n_all_domains.py`); (2) `fr` as a third language redirected to a copy of `de.json` (`tests/general/tools/test_i18n_three_languages.py`, the third-language case of `tests/general/tools/test_check_translation_drift.py`); (3) `fr` only as a shape-valid code or a directory name, which need no change (`tests/general/tools/test__path_safety.py:151`, `tests/general/tools/test_sharded_doc_paths.py`, `tests/general/tools/test__doc_paths.py`, `tests/general/tools/test_doc_paths_suffix.py`, `tests/commands/test_lint.py:2219`, `tests/commands/test_lint_suffix.py`, `tests/svg/tools/test_i18n_read_surfaces_svg.py:170`, and the lock-key comparisons `de` vs `fr` in `tests/dec/tools/test_i18n_write.py:518` and `tests/general/tools/test_i18n_all_domains.py:811`). Task 100.100 confirms the classification of every hit.
- **Tests that would stay green for the wrong reason**: `tests/general/tools/test_list_languages.py:88-101` copies a German document into `fr/` and expects `parseable=False` "because there is no heading table"; once `fr.json` exists the file still fails, but because of its German headings. `tests/general/prompts/test_translate_artifact.py:70-77` asserts "only `de` ships a table today". Both move to `zz` (kind 1) and their comments are corrected.
- **The table-less code `zz`**: ISO 639-1 reserves no private-use range (ISO 639-2 has `qaa`-`qtz`, three letters, which the `^[a-z]{2}$` guard rejects), so any unassigned two-letter code could be assigned some day. `zz` is the conventional choice and is unassigned; `test__path_safety.py:151` already uses it as a shape-valid example. The third-language redirection uses `xx` (also unassigned) during Phase 100, so `zz` keeps meaning "no table" throughout.
- **Third-language tests**: in Phase 100 the redirected third language moves from `fr` to `xx` (still a copy of `de.json`, German fixture bodies), so the suite is green before `fr.json` exists. In Phase 120 they switch to the real `fr` table with French fixture bodies, which removes the loader-seam redirection.
- **Generic test pattern**: `test_i18n_all_domains.py` derives the German body by reverse-mapping `de.json`. Parametrize the language (`de`, `fr`) instead of copying the suite. Every Phase 120 fixture (the all-domain suite, the third-language tests of Task 120.140, the typography tests of Task 120.120) builds its French body or picks its French heading by reverse-mapping or searching `fr.json`, never from hard-coded French heading strings, so owner corrections from Task 110.120 that arrive after Phase 120 need no test rewrite.
- **Quality gate per phase**: every phase that adds, removes or renames a test file regenerates `docs/GENERATED.md` (`specmgr docs`), since the `specmgr-docs-test-count` pre-commit hook fails on a stale test-file count.

### Related Decisions

- DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772: i18n of the same artifact; adding a language means adding `general/data/headings/<language>.json` with no code or guard change.

### Task List

#### Phase 100: Free the fr code in the test suite

- [x] Task 100.100: Classify every hit of the grep `"fr"`, `'fr'`, `/fr/` under `tests/` into the three kinds of the Design Notes (leave `tests/fixtures/parse-perf/` untouched), and move every kind-1 use to `zz`, correcting comments that say `fr` has no table (`test_list_languages.py:88-101`, `test_translate_artifact.py:70-77`).
- [x] Task 100.110: Move the third-language tests (`test_i18n_three_languages.py`, the `test_check_translation_drift.py` third-language case) from `fr` to `xx`, still redirected to a copy of `de.json`.
- [x] Task 100.120: Run the full suite, regenerate `docs/GENERATED.md` if the test-file count changed, and confirm the suite is green before `fr.json` exists.

#### Phase 110: French heading table

- [x] Task 110.090: Change `tests/general/models/test_heading_table_drift.py` per REQ-007: allow identity entries (keep the shadowing check), and add per-table checks for duplicate raw JSON keys (`object_pairs_hook`, the failure message naming the key and every canonical heading mapped to it), NFC keys, and keys without U+00A0, U+202F or U+2019; add a test that a raw table with a duplicate key fails with that message. Make the docstrings and assert messages of `test_every_canonical_heading_has_exactly_one_translation` (`:197`, "two German spellings") and `test_no_translated_key_shadows_a_canonical_heading` (`:241-252`) language-neutral and describe identity entries as allowed. Confirm it passes for `de.json`.
- [x] Task 110.100: Draft `general/data/headings/fr.json` covering the model-derived set, following the typography rules of REQ-003 (normal space before `?`, ASCII apostrophe, accented capitals, sentence case, NFC) and using identity entries where the French word equals the English one.
- [x] Task 110.110: Run the heading-table and drift tests for `fr`, then the full suite, so a misclassified `fr` use from Task 100.100 (for example a test that expects `fr` to be rejected or unparseable) fails in this phase.
- [x] Task 110.120: Submit the French terms to the owner for review, listing the identity entries and the collision-prone groups of the Design Notes (the list there, unchanged) and asking for the preferred RASCI terms; apply the corrections, and record the approval as a dated Decisions Made entry naming the approved `fr.json` commit (ACC-009).

#### Phase 120: Behavioural tests for fr

- [x] Task 120.100: Parametrize the `de` all-domain i18n suite over `de` and `fr` (create, get, list, update, edit, set_status, set_classification, delete, list_languages), building the French bodies by reverse-mapping `fr.json`.
- [x] Task 120.110: Add `check_translation_drift` tests for `fr`: in sync and drifted (`missing`/`extra`/`reordered`) for the markdown domains; for `svg`, no structural finding, staleness, and `unparseable` (ACC-003).
- [x] Task 120.120: Add the typography tests of ACC-005: the PRB normal-space `?` heading maps; U+00A0 and U+202F before `?` (PRB), U+2019 in an elision (a heading whose `fr.json` key contains `'`, for example VCR), and an accented heading written without the accent and in NFD do not map, and each variant returns a `ParseFailureResult`. Add the English-heading-left test, including an identity-entry heading.
- [x] Task 120.130: Add `specmgr lint` tests for `docs/<type>/fr/<xx>/` documents, and the svg read-surface case for `fr`.
- [x] Task 120.135: Add `fr` counterparts of the `de` `svg` write cases in `tests/svg/tools/` (`test_create_svg.py`, `test_update_edit_svg.py`, `test_set_status_classification_svg.py`, `test_delete_lint_config_svg.py`) (ACC-002).
- [x] Task 120.140: Switch the third-language tests from the redirected `xx` to the real `fr` table with French fixture bodies built by reverse-mapping `fr.json`, and remove the loader-seam redirection.
- [x] Task 120.150: Add a test that `specmgr://i18n/headings/fr` returns the `fr.json` table.
- [x] Task 120.160: Regenerate `docs/GENERATED.md` and run the full suite.

#### Phase 130: Documentation and host surfaces

- [x] Task 130.100: Update `general/data/general_i18n.md` (`fr` next to `de` as an example, the typography rules of REQ-003, the one-spelling-per-heading limit) and the `translate_artifact` instructions (copy headings character for character from `specmgr://i18n/headings/<language>`), and add a test pinning both contents (ACC-008).
- [x] Task 130.105: Update the table contract in the repository `README.md` ("Adding a language") and the `AGENTS.md` feat-197 paragraph ("To add a language, ..."): identity entries allowed, and the duplicate-key, NFC and forbidden-character checks.
- [x] Task 130.110: Update the `.opencode` translate/translation-status commands and skills to name `fr`, then regenerate the harness bundle.
- [x] Task 130.120: Regenerate `docs/` (`specmgr docs`, `specmgr mcp-docs`), add a CHANGELOG `[Unreleased]` entry, and run the full quality gate.

#### Phase 140: Post-implementation review fixes

- [x] Task 140.100: In `tests/general/models/test_heading_table.py`, drop the identity assertion of the `de.json` integrity test (identity entries are allowed), keep the data-carrying-prefix check, and update its name and docstring (D1).
- [x] Task 140.110: Correct the Updates and Decisions Made timestamps of this plan that hold local times labelled `Z` to real UTC, consistent with the commit times and newest-first order (D2).
- [x] Task 140.120: Rename the German-specific names and comments in the parametrized code paths of `tests/general/tools/test_i18n_all_domains.py` to neutral `variant_*` names, keeping `translate_to_de`/`de_body` for their other importers (S1).
- [x] Task 140.130: Rename the German-specific test names and variables in `tests/svg/tools/test_create_svg.py` and `tests/svg/tools/test_i18n_read_surfaces_svg.py`, and build the `get_svg`/`list_svg` surface labels from the class language (S2).
- [x] Task 140.140: Use a language-neutral unknown heading for the `extra` drift case in `tests/general/tools/test_check_translation_drift.py`, and pin that no table maps it (S3).
- [x] Task 140.150: Move the language-independent table-less tests out of the parametrized classes in `tests/general/tools/test_i18n_all_domains.py`, `tests/svg/tools/test_update_edit_svg.py` and `tests/svg/tools/test_set_status_classification_svg.py`, so each runs once (S4).
- [x] Task 140.160: Remove the duplicate typographic-apostrophe key test from `tests/general/tools/test_i18n_fr_typography.py`; the per-table check in `test_heading_table_drift.py` covers it (S5).
- [x] Task 140.170: Add a `fr`-only test in `tests/general/tools/test_i18n_fr_typography.py` that pins sentence case and accented capitals in the `fr.json` keys (I1). Note (Task 160.110): what is checked for accented capitals is the first word of each key, by the table-consistency checks and the French spelling rule of Task 160.100, not every accented capital.
- [x] Task 140.180: Name `fr` next to `de` in the repository `README.md` "Reading and writing" item and point to `specmgr://i18n` section 3.1 for the French typography rules, with no list of shipped languages (I2).
- [x] Task 140.190: Make `TestVariantLanguagesAreCovered` in `tests/general/tools/test_i18n_all_domains.py` discover the parametrized classes instead of listing them (I3).
- [x] Task 140.200: Move the table-less language of the `svg` tests under `tests/svg/` and of `tests/general/tools/test__doc_paths.py` from `xx` to `zz`, leaving the synthetic `xx.json` table files unchanged (I4).
- [x] Task 140.210: Add `fr` subclasses for the PRB problem-statement exemption, the variant-exists guard, the title-equals-table-key and the `DocCache` classes in `tests/general/tools/test_i18n_all_domains.py` (I5).
- [x] Task 140.220: Run the full quality gate and regenerate `docs/` and the harness bundle.

#### Phase 150: Second review fixes

- [x] Task 150.100: Replace the hard-coded French words of `TestFrKeyCapitalization` in `tests/general/tools/test_i18n_fr_typography.py` with checks derived from `fr.json` (no two keys differ only by accents; no key starts with a bare `E`/`A` word whose accented spelling `É`/`À` is a word in the table's keys), and remove the test that requires specific words in the table (D1).
- [x] Task 150.110: Make `TestInSyncBaseline` and the other parametrized classes of `tests/general/tools/test_check_translation_drift.py` language-neutral (`variant_*` names, no `de.json` in docstrings) (D2).
- [x] Task 150.120: Align the creation-time Updates and Decisions Made timestamps of this plan with the frontmatter `created` (16:53:51.738Z) (D3).
- [x] Task 150.130: Rename the local `de` of `TestParseToolPathDerivedLanguageAllDomains` in `tests/general/tools/test_i18n_all_domains.py` to `variant`, and check the module for other German-specific names in parametrized paths (S1).
- [x] Task 150.140: Move `test_lock_keys_are_per_language` in `tests/general/tools/test_i18n_all_domains.py` to a single-run class listed in `_LANGUAGE_INDEPENDENT_CLASSES` (S2).
- [x] Task 150.150: Move the five language-independent tests of `tests/svg/tools/test_i18n_read_surfaces_svg.py` into single-run classes (S3).
- [x] Task 150.160: In `tests/svg/tools/test_delete_lint_config_svg.py`, use `other_language`/`other_path` and assert that the other variant still exists after the delete (S4).
- [x] Task 150.170: Reword the identity-heading comment in `tests/general/tools/test_i18n_fr_typography.py`: renaming the heading proves it is mandatory, not that it is mapped (S5).
- [x] Task 150.180: Re-wrap the test lines added by this feature that are longer than 120 characters (S6).
- [x] Task 150.190: Correct the inverted wording of the loader's duplicate-value docstring and error message in `general/models/heading_table.py` (two translated headings for one canonical heading), with no behaviour change, and update the tests that pin the old text (I1).
- [x] Task 150.200: Add a dated Updates entry to DEC 38efdb66 recording the feat-298 table contract (identity entries, the duplicate-raw-key, NFC and forbidden-character checks) and the clarified duplicate rule of item 4(b) (I2).
- [x] Task 150.210: Run the `_UNMAPPED_HEADING` check of `tests/general/tools/test_check_translation_drift.py` once over every shipped table (I3).
- [x] Task 150.220: Replace the real code `bg` used as a table-less language in `tests/general/tools/test_list_languages.py` with an unassigned code, and report other real codes used as table-less languages (I4).
- [x] Task 150.230: Write the French and German problem-statement prose of `tests/general/tools/test_i18n_all_domains.py` with proper accents and umlauts (I5).
- [x] Task 150.240: Add `tests/general/tools/test_i18n_fr_typography.py` to the i18n test list in `AGENTS.md` (I6).
- [x] Task 150.250: Run the full quality gate, regenerate `docs/` and the harness bundle, and lint this plan and the DEC.

#### Phase 160: Third review fixes

- [x] Task 160.100: Add a French spelling rule to `TestFrKeyCapitalization` in `tests/general/tools/test_i18n_fr_typography.py`, with no hard-coded French heading: flag a first word that starts with a bare `E` followed by exactly one consonant other than `x` and then a vowel (accented vowels included), and a first word that is exactly `A`; keep the table-consistency checks; add a permanent mutation test that strips the accent of the first letter of each `fr.json` key starting with an accented capital (also with a hyphenated first word) and asserts that at least one check flags it (G1, option A).
- [x] Task 160.110: Make the module and class docstrings of `test_i18n_fr_typography.py` describe exactly what is checked (the table-consistency checks plus the spelling rule), and add a note to Task 140.170 of this plan (D1).
- [x] Task 160.120: Correct the feat-298 Updates entry of DEC 38efdb66 to "items 3 and 4" and say that the drift test, not the loader, rejects a key equal to a different canonical heading; bump the DEC's `updated` and lint it (D2).
- [x] Task 160.130: Make `TestLockKeysArePerLanguageAllDomains` in `tests/general/tools/test_i18n_all_domains.py` subclass `unittest.TestCase` (S1).
- [x] Task 160.140: Re-wrap the loader module docstring paragraph of `general/models/heading_table.py` and the feat-298 CHANGELOG entry to the line length of the surrounding text, and regenerate `docs/api/` (S2).
- [x] Task 160.150: Narrow the first-word accent-pair check to pairs where one first word is the other with only its first letter's accent removed, so valid homographs such as `Où`/`Ou` are not flagged, and say why in the docstring (I1).
- [x] Task 160.160: Split the first word with the same `[\s'-]+` splitting as the other words, so a hyphenated first word is checked, and cover it in the mutation test (I2).
- [x] Task 160.170: Run the full quality gate, regenerate `docs/` and the harness bundle, and lint this plan and the DEC.

## Progress

### Current Status

**As of 2026-12-10**: Implementation is complete: Phases 100 to 160 are done. `fr` variants are pinned across all fourteen language-aware domains, and the documentation and host surfaces name `fr` next to `de` (`specmgr://i18n` with the French typography rules and the one-spelling-per-heading limit, the `translate_artifact` instructions, the `.opencode` translate/translation-status command and skill files, the repository `README.md`, `AGENTS.md`, the CHANGELOG). The full quality gate is green and the generated files show no drift. The owner reviewed the French terms and the approval is recorded in Decisions Made (Task 110.120, ACC-009; approved `fr.json` in commit 216128bd). Phase 140 addressed every finding of the post-implementation review (test naming and scope, the table-less test code, the discovery of the parametrized classes, the `fr` key capitalization test, the README, and the plan timestamps). Phase 150 addressed every finding of the second review: table-derived `fr` key-spelling checks, language-neutral names and single-run classes for the language-independent tests, the corrected wording of the loader's duplicate-value docstring and error message (behaviour unchanged, owner decision), a dated Updates entry in DEC 38efdb66, and the AGENTS.md test list. Phase 160 addressed every finding of the third review: a French spelling rule for an unaccented initial `E`/`A` and a permanent mutation test over every `fr.json` key that starts with an accented capital, docstrings that describe exactly what is checked, a narrowed accent-pair check and one word splitting for every check, the corrected item numbers of the DEC 38efdb66 Updates entry, a single-run lock-key class on `unittest.TestCase`, and re-wrapped docstring and CHANGELOG text; the gate is green again. The feature is ready for review.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T21:16:44.573Z - Phase 160 done: third review fixes

Task 160.100: `tests/general/tools/test_i18n_fr_typography.py` gains `_unaccented_capital_by_spelling` (a first word that is exactly `A`, or that starts with a bare `E` + exactly one consonant other than `x` + a vowel, accented vowels included; no French heading hard-coded) next to the two table-consistency checks, which are now pure functions over a table (`_first_letter_accent_pairs`, `_unaccented_capital_in_table`); the approved `fr.json` passes all three (for example `Exigences`, `Extensions`, `Emballage`, `Efficacité`). The new `TestFrAccentMutation` derives the mutations from `fr.json`: for each of the 9 keys that start with `É`/`À`, the key without that accent, and (for the 7 keys with a space) the same with the first space replaced by a hyphen; each of the 16 mutated tables is flagged by at least one check. `Ecart`, `Eléments` and `Etapes de test` (and `Etapes-de test`) are caught only by the new spelling rule, the other mutations also by the table-consistency checks. Task 160.110: the module docstring and the `TestFrKeyCapitalization` docstring name the checks and say that they do not prove a general accent rule; Task 140.170 carries a note (the Phase 150 Updates entry is unchanged). Task 160.120: the feat-298 Updates entry of DEC 38efdb66 now says "items 3 and 4" (item 5 unchanged) and that the drift test rejects a key equal to a different canonical heading; the DEC's `updated` is bumped to 21:14:57.189Z; `specmgr lint` clean. Task 160.130: `TestLockKeysArePerLanguageAllDomains` subclasses `unittest.TestCase`; the `_LANGUAGE_INDEPENDENT_CLASSES` checks pass. Task 160.140: the loader module docstring paragraph of `general/models/heading_table.py` (the `assert_language` reference is no longer split over two lines) and the feat-298 CHANGELOG entry are re-wrapped; `specmgr docs` changed only the `heading_table` API page. Task 160.150: the accent-pair check compares a first word with the other first words with only the first letter's accent removed, so homographs such as `Où`/`Ou` are not flagged. Task 160.160: every check takes the first word with the `[\s'-]+` splitting of the other words (`_words`/`_first_word`). Task 160.170: ruff format/check, vulture and the full suite (7309 passed, 18 skipped) are green; `specmgr mcp-docs` and `specmgr harness-bundle` show no drift; `specmgr lint` is clean on this plan and the DEC.

#### 2026-12-10T20:57:25.493Z - Phase 150 done: second review fixes

Task 150.100: `TestFrKeyCapitalization` no longer hard-codes French words; `test_no_two_first_words_differ_only_by_accents` (no two first words equal once accents are stripped) and `test_no_key_starts_with_an_unaccented_capital` (a bare `E`/`A` first word is flagged when its `É`/`À` spelling is a word of the table's keys) are derived from `fr.json`, and the test that required specific words is removed. Task 150.110: `TestInSyncBaseline` uses `variant_file`/`_variant_file` and a language-neutral docstring, and the module docstring names "the variant's table" instead of `de.json`. Task 150.120: the creation-time Updates and Decisions Made entries now read 16:53:51.738Z, the frontmatter `created` in UTC. Task 150.130: `TestParseToolPathDerivedLanguageAllDomains` uses `variant`; no other German-specific name remains in a parametrized path (the remaining `de` literals are in `translate_to_de`/`de_body`, the per-language statement table and the single-run lock-key test). Task 150.140: `TestLockKeysArePerLanguageAllDomains` (single run, listed in `_LANGUAGE_INDEPENDENT_CLASSES`). Task 150.150: `TestSvgLanguageVariantsOnce` (unknown id, adapter suffix, unknown language) and `TestSvgTranslationDriftOnce` (result model, description and rulebook) in `tests/svg/tools/test_i18n_read_surfaces_svg.py`; the stray-file test uses the class language. Task 150.160: the `svg` delete-variant test places fresh variants per subtest and asserts that `other_path` still exists byte-unchanged and that `get_svg` still reads it in `other_language`. Task 150.170: the identity-heading comment says the rename proves the heading is mandatory. Task 150.180: the 131-character docstring line is re-wrapped; no added test line is longer than 120 characters. Task 150.190: the module docstring, the `Raises` section and the error message of `load_heading_table` describe the real case (two translated headings for one canonical heading); the message now reads "two translated headings 'A' and 'B' map to the same canonical heading 'C' -- each canonical heading has exactly one translation (values must be pairwise distinct)"; behaviour is unchanged; `test_duplicate_values_are_rejected`, the `de.json` pairwise test docstring and the `test_i18n.py` resource test docstring are updated; README, AGENTS.md and `general_i18n.md` already described the check correctly; `docs/api/` regenerated; the CHANGELOG feat-298 entry mentions the wording fix. Task 150.200: DEC 38efdb66 gains a dated Updates entry (identity entries, the duplicate-raw-key/NFC/forbidden-character checks, and item 4(b)'s duplicate rule stated the right way round; the accepted body is left unchanged, as the earlier DEC 9abe91e7 refinement did; status unchanged; `specmgr lint` clean). Task 150.210: `TestUnmappedHeadingIsInNoTable` runs once over every shipped table (`shipped_languages()` from `test_heading_table_drift.py`). Task 150.220: `test_list_languages.py` uses the unassigned `bb` instead of `bg` (still sorted before `de`); the other real codes in `tests/` (`pt` in `test_list_languages.py` and `test__doc_paths.py`) are directory names holding no document and assert nothing about a table, so they stay. Task 150.230: the French and German problem-statement prose has proper accents and umlauts (NFC). Task 150.240: `AGENTS.md` lists `test_i18n_fr_typography.py`. Task 150.250: ruff, vulture and the full suite are green; `specmgr docs` changed only the `heading_table` API page; `specmgr mcp-docs` and `specmgr harness-bundle` show no drift.

#### 2026-12-10T20:10:27.000Z - Phase 140 done: post-implementation review fixes

Task 140.100: the `de.json` integrity test is now `test_no_data_carrying_heading_is_mapped` (no identity assertion). Task 140.110: the Updates entries of Phases 120 and 130 and of the owner approval, and the owner-approval Decisions Made entry, held local times labelled `Z`; they now hold UTC (18:49, 19:27, 19:37, matching commits 8255a9b0, 266992df, eb6ed8eb). Task 140.120: `seed` and the parametrized classes use `variant_*` names and neutral comments; `translate_to_de` and `DomainSpec.de_body` stay for their importers. Task 140.130: `test_a_variant_lives_under_the_same_file_name`, `test_a_variant_lives_under_the_en_file_name_and_is_listed`, and the surface labels `get_svg <language>`/`list_svg <language>`. Task 140.140: the `extra` case adds `## Unmapped Extra Section 42`, and `test_the_unmapped_heading_is_in_no_table` pins that the class language's table maps it neither as key nor as value. Task 140.150: new `TestParseToolTablelessLanguageAllDomains` and, in both `svg` write modules, `TestLanguageGuard` (each runs once; the table-less code is `zz`). Task 140.160: the duplicate apostrophe test is removed. Task 140.170: `TestFrKeyCapitalization` (every key starts upper case; no later word, split at spaces, hyphens and apostrophes, is capitalized unless it is an all-capital acronym; no key starts with `Etat`, `Ecart`, `Evaluation`, `Enonce`, `Elements`, `Etapes` or `A quelle`, and each has its accented spelling in the table). Task 140.180: the README "Reading and writing" item names `list_<d>(language="fr")` and points to `specmgr://i18n` section 3.1. Task 140.190: `TestVariantLanguagesAreCovered` discovers every `TestCase` class of the module with `language == "de"` and requires a subclass in every language of `VARIANT_LANGUAGES`; the language-independent classes are listed in `_LANGUAGE_INDEPENDENT_CLASSES` (a second test checks that each listed class exists and has no subclass). Task 140.200: the table-less `xx` uses in `tests/svg/tools/` (`test_adopt_svg.py`, `test_create_svg.py`, `test_delete_lint_config_svg.py`, `test_get_list_svg.py`, `test_i18n_read_surfaces_svg.py`, `test_registry_checks.py`, `test_set_status_classification_svg.py`, `test_update_edit_svg.py`) and `test__doc_paths.py` are now `zz`; the synthetic `xx.json` table files in `test_heading_table.py`, `tests/general/resources/test_i18n.py` and `test_heading_table_drift.py`, and the `<xx>` shard placeholder in a `test_lint.py` docstring, stay. Task 140.210: `TestPrbProblemStatementExemption` (with a French translated statement), `TestVariantExistsGuardIsByIdAllDomains`, `TestTitleEqualToTableKeyIsNeverMapped` (titles from the language's `Source`/`More Information` keys) and `TestDocCacheGeneralizationAllDomains` read the class language and have `...Fr` subclasses. Task 140.220: ruff, vulture and the full suite are green; `specmgr docs`, `specmgr mcp-docs` and `specmgr harness-bundle` show no drift (no test file added or removed). No production code changed.

#### 2026-12-10T19:37:00.000Z - Phase 110 done: owner approved the French terms

Task 110.120: the owner reviewed the drafted French terms on 2026-12-10. Two corrections were applied to `general/data/headings/fr.json` (keys renamed in place, values and key order unchanged): `Safety and Precautions` is now `Sûreté et précautions` (was `Sécurité et précautions`), and `Purpose`/`System Purpose` are now `Objet`/`Objet du système` (were `Finalité`/`Finalité du système`). No test, document or example used the old keys; the tests build their French text from `fr.json`, so none changed. The full quality gate is green (ruff, vulture, the full suite) and `specmgr docs`, `specmgr mcp-docs` and `specmgr harness-bundle` show no drift. The approved table is commit 216128bd. ACC-001 to ACC-008 are ticked as delivered by Phases 100 to 130, and ACC-009 by this task.

#### 2026-12-10T19:27:00.000Z - Phase 130 done: documentation and host surfaces

Task 130.100: `general/data/general_i18n.md` names `fr` next to `de` as an example, states the one-spelling-per-heading limit and the exact-match lookup, allows identity entries, and gains section 3.1 "French typography (`fr`)" (normal space before `?`, ASCII apostrophe, accented capitals, sentence case, NFC, and the spellings that are not mapped: U+00A0, U+202F, U+2019, an unaccented capital, NFD); the former reading paragraph is now section 3.2. The `translate_artifact` instructions (step 5) tell the translator to copy each heading character for character from `specmgr://i18n/headings/<language>`. The `language` docstrings of the `translate_artifact` prompt and the `specmgr://i18n/headings/{language}` resource name `fr` too. Pinned by `TestI18nDocumentsFrenchTypography` in `tests/general/resources/test_i18n.py` (its examples must be keys of `fr.json`) and a new test in `tests/general/prompts/test_translate_artifact.py`. Task 130.105: the repository `README.md` "Adding a language" and the `AGENTS.md` feat-197 sentence describe identity entries and the duplicate-key, NFC and forbidden-character checks. Task 130.110: the `.opencode` translate/translation-status command and skill files name `de` or `fr` (pinned by `TestNamesFrenchAsAnExampleLanguage` in both `tests/opencode/test_skill_translat*.py` modules); the harness bundle is regenerated. Task 130.120: `docs/api/` regenerated (two docstrings changed; `docs/GENERATED.md` and `docs/MCP.md` unchanged), a CHANGELOG `[Unreleased]` `### Added` entry, and the full quality gate is green.

#### 2026-12-10T18:49:00.000Z - Phase 120 done: behavioural tests for fr

Task 120.100: `tests/general/tools/test_i18n_all_domains.py` gains `translate(text, language)`, `heading_for(language, canonical)` and `DomainSpec.variant_body(language)` (`translate_to_de`/`de_body` stay as thin wrappers for the other importers); `_TempDocsMixin` carries a `language` class attribute (`de`) that `seed` uses. The create/get/list/write/delete/parse classes read it, and a `...Fr` subclass of each reruns them in `fr`; a new `TestListLanguagesAllDomains` (plus its `fr` subclass) covers `list_languages`, and `TestVariantLanguagesAreCovered` pins that every parametrized class runs in `de` and `fr`. Task 120.110: `TestInSyncBaseline` and `TestStructuralDriftEveryDomain` in `test_check_translation_drift.py` get `fr` subclasses (the `vcr` reorder case finds its end heading with `heading_for`); `TestSvgTranslationDrift` in `tests/svg/tools/test_i18n_read_surfaces_svg.py` gets one too (no structural finding, staleness, `unparseable`). Task 120.120: new `tests/general/tools/test_i18n_fr_typography.py`. The PRB question keys are the `fr.json` keys whose canonical heading ends in `?`; the PRB question sections are optional, so their precondition is that an unknown heading in their position fails and the canonical one parses; the U+2019 case and the accent cases (unaccented, NFD) pick the first `fr.json` key with `'` or an accented capital that heads a MANDATORY section (asserted: the variant fails to parse without it; today `qa` `Capacité d'interaction` and `prb` `Écart`). Each negative case pins `get_<d>(language="fr")` returning a `ParseFailureResult`. The English-heading-left test compares `de` and `fr` with the EN parse for every domain (also through `create`/`get`), and the identity-entry test parses every identity heading found in a template. Task 120.130: `TestLintFrenchVariants` in `tests/commands/test_lint.py` (clean and broken `fr` variants of the thirteen markdown domains in one path-mode run, a German body under `fr/` fails, the `--type` sweep lints `en`/`de`/`fr`, a flat `fr` file is a layout violation); `_de_variant_text` now wraps `_variant_text(doc_type, language)`; the svg read-surface class has a `fr` subclass. Task 120.135: `fr` subclasses of `TestCreateSvgVariant`, both `TestLanguageVariants` classes, and a `de`/`fr` loop in the `svg` delete-variant test. Task 120.140: `test_i18n_three_languages.py` and `TestSourceLanguage` use the real `de` and `fr` tables (bodies reverse-mapped); the loader-seam redirection to `xx` is removed (the remaining `xx` uses in `tests/` are older synthetic-table and table-less-language cases). The `test_list_languages.py` EN/`de`/`fr` case now creates a real French variant and asserts every entry parseable. Task 120.150: `specmgr://i18n/headings/fr` returns `fr.json`. Task 120.160: `docs/GENERATED.md` regenerated (one new test file); ruff, vulture and the full suite are green. No production code changed.

#### 2026-12-10T18:21:50.000Z - Phase 110 drafted: fr.json and drift-test checks

`tests/general/models/test_heading_table_drift.py` now allows identity entries (the shadowing check stays), and checks every shipped table for duplicate raw JSON keys (read with `object_pairs_hook`; the failure names the key and every canonical heading mapped to it), NFC keys, and keys without U+00A0, U+202F or U+2019. A new test pins the duplicate-key message with a raw table that maps one key to `Safety` and `Security`. The docstrings and assert messages are language-neutral. The drafted `general/data/headings/fr.json` has 115 entries in `de.json`'s value order, the same formatting (indent 2, non-ASCII characters written as is, trailing newline), and 8 identity entries (`Cause`, `Confirmation`, `Description`, `Extensions`, `Impact`, `Introduction`, `Notes`, `Source`). The package-data glob `data/headings/*.json` already covers it. The drift test passes for `de` and `fr`, and the full suite is green with `fr.json` present, so no `fr` use from Task 100.100 was misclassified. `specmgr docs` shows no drift (no test file added). Task 110.120 (owner review) is pending.

#### 2026-12-10T18:12:12.000Z - Phase 100 done: fr freed in the test suite

Every hit of the grep `"fr"`/`'fr'`/`/fr/` under `tests/` (the frozen `tests/fixtures/parse-perf/` excluded) was classified. Kind 1 (table-less example, moved to `zz`): `tests/dec/models/v1/test_parser.py`, `tests/dec/tools/test_i18n_language.py`, `tests/dec/tools/test_i18n_write.py` (the create rejection, not the lock-key line), `tests/general/models/test_heading_table.py`, `tests/general/prompts/test_translate_artifact.py` (the stubbed non-default source language too, its input `FR` now `ZZ`, comment corrected), `tests/general/prompts/test_translate_artifact_flow.py`, `tests/general/resources/test_i18n.py`, `tests/general/tools/test_check_translation_drift.py` (the table-less guard case), `tests/general/tools/test_i18n_all_domains.py` (the unusable-language and table-less-directory cases), `tests/general/tools/test_language_guard.py`, `tests/general/tools/test_list_languages.py` (the sorted-order case, comment corrected, and the table-less flagging case). Kind 2 (third language, moved to `xx`, still a copy of `de.json`): `tests/general/tools/test_i18n_three_languages.py` and `TestSourceLanguage` in `tests/general/tools/test_check_translation_drift.py`. Kind 3 (unchanged): `test__path_safety.py:151`, `test_sharded_doc_paths.py`, `test__doc_paths.py`, `test_doc_paths_suffix.py`, `test_lint.py:2219`, `test_lint_suffix.py`, `test_i18n_read_surfaces_svg.py:170`, the lock-key comparisons in `test_i18n_write.py:518` and `test_i18n_all_domains.py:811`, and two `test_list_languages.py` cases that only list a copied file (`test_en_de_and_fr_list_each_language_exactly_once`, the read-only snapshot) and assert nothing about its parseability. The test-file count is unchanged; `specmgr docs` shows no drift; the full suite is green.

#### 2026-12-10T17:57:26.000Z - Plan refined (second review)

The plan was refined after a second `feat-refiner` review. Changes: REQ-001 refers to the model-derived set, with `de.json` only the starting point; ACC-002 says how `svg` is covered and Task 120.135 adds the `svg` `fr` write cases; ACC-003 states the `svg` drift result; ACC-005 and Task 120.120 cover U+202F, the unaccented capital and NFD, and the U+2019 case uses a heading with an elision (for example VCR), separate from the PRB `?` cases; ACC-008 pins the typography and copy-headings content and the README/AGENTS.md table contract (Task 130.105); ACC-009 says where the approval is recorded; the duplicate-key failure names both canonical headings (REQ-007, ACC-001); Task 110.090 covers the German-specific drift-test docstrings and the ordering of 110.090 is explained; Task 110.110 runs the full suite; the collision-prone list is extended and is the single list Task 110.120 uses; Phase 120 fixtures reverse-map `fr.json`.

#### 2026-12-10T17:39:02.000Z - Plan refined

The plan was refined after a `feat-refiner` review. Changes: identity entries are allowed in heading tables and the drift test gains duplicate-key, NFC and special-character checks (REQ-007, Task 110.090); the typography rules now cover the apostrophe, accented capitals, sentence case and NFC (REQ-003); the `fr` test-fixture inventory is classified into three kinds and the frozen parse-perf fixture is excluded; the third-language tests move to `xx` in Phase 100 and to the real `fr` table in Phase 120 (Task 120.140); ACC-002, ACC-005 and ACC-008 were made precise; the `specmgr://i18n/headings/fr` resource is tested (Task 120.150); `docs/GENERATED.md` is regenerated in every phase gate; the dependencies are tagged references, and feat-245-shard-docs is listed.

#### 2026-12-10T16:53:51.738Z - Created

The plan was created from GitHub issue #298. Finding: many tests use `fr` as the example of a language without a table and must move to an unassigned code before `fr.json` can ship.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10T20:52:41.238Z - Inverted loader wording fixed in this feature

Owner decision (2026-12-10): the inverted loader wording is fixed in this feature (Phase 150); loader behaviour stays unchanged. The scope bullet about the loader is narrowed accordingly.

#### 2026-12-10T20:10:27.000Z - Parametrized classes are discovered, with an explicit language-independent list

`TestVariantLanguagesAreCovered` treats every test class of `test_i18n_all_domains.py` with the default `language = "de"` as parametrized, so a new class without a `...Fr` subclass fails. The classes that test rejected or table-less languages are named in `_LANGUAGE_INDEPENDENT_CLASSES` and run once. `TestDocCacheGeneralizationAllDomains` was parametrized instead of being listed, because it only hard-coded `de`.

#### 2026-12-10T19:37:00.000Z - Owner approved the French heading terms

The owner reviewed the French terms of `fr.json` on 2026-12-10 and made two corrections. `Safety and Precautions` is `Sûreté et précautions`, consistent with Safety = `Sûreté` (Security stays `Sécurité`); this supersedes the `Sécurité et précautions` of the draft entry "Draft French terms for RASCI, Owner and Safety/Security" below. `Purpose` is `Objet` and `System Purpose` is `Objet du système` (were `Finalité`/`Finalité du système`). The RASCI terms (`Réalisateur`, `Approbateur`, `Soutien`, `Consulté`, `Informé`) and Owner = `Propriétaire` of that draft entry are approved as drafted, and all other terms are approved as drafted. The approved `fr.json` is commit 216128bdb975ab901b1bbe84b7e5e8cc896ebefa (216128bd).

#### 2026-12-10T18:21:50.000Z - Draft French terms for RASCI, Owner and Safety/Security (pending owner review)

Draft only, to be confirmed in Task 110.120. RASCI follows the common French RACI terms: `Réalisateur` (Responsible), `Approbateur` (Accountable), `Soutien` (Support), `Consulté` (Consulted), `Informé` (Informed). `Responsable` is not used, because it reads as both Responsible and Accountable and is close to Owner; Owner is `Propriétaire` (as in "propriétaire du risque"). Safety is `Sûreté` and Security is `Sécurité` (ISO/IEC 25010 French usage for Security); `Safety and Precautions` is `Sécurité et précautions`, the usual wording in a French procedure.

#### 2026-12-10T17:57:26.000Z - All negative typography spellings are tested

Every spelling that REQ-003 lists as not mapped (U+00A0, U+202F, U+2019, an unaccented capital, NFD) gets its own negative test, instead of narrowing REQ-003 to the tested cases. The cases are cheap and pin the exact-match decision.

#### 2026-12-10T17:39:02.000Z - fr named as an example, no list of shipped languages

The documentation and host surfaces name `fr` next to `de` as an example language. They do not get an enumerated list of shipped tables, which would need an edit for every new language.

#### 2026-12-10T17:39:02.000Z - ASCII apostrophe, accented capitals, sentence case, NFC

The owner chose the ASCII apostrophe (U+0027) for elisions in the table keys, because keyboards and LLM translators usually produce it. Accented capitals keep their accent, headings use sentence case, and keys are NFC. Lookup stays an exact match; a typographic apostrophe (U+2019) is not mapped, and `specmgr://i18n` says so.

#### 2026-12-10T17:39:02.000Z - Identity entries allowed in heading tables

The owner chose to allow table entries whose translated heading equals the canonical English one (for example `"Description": "Description"`), instead of inventing artificial French terms. The drift test's identity check is relaxed; the shadowing check stays. This is a test change only; the loader and lookup are unchanged.

#### 2026-12-10T17:39:02.000Z - zz as the table-less test code

`zz` replaces `fr` as the example of a shape-valid language without a table: it is unassigned in ISO 639-1, conventional, and already used in `test__path_safety.py`. `xx` is used for the redirected third language until the real `fr` table replaces it.

#### 2026-12-10T16:53:51.738Z - Terms drafted by the implementer, reviewed by the owner

The implementer drafts the French heading terms. The owner's review and approval is a required task before the feature is done.

#### 2026-12-10T16:53:51.738Z - Headings left in English behave as for de

A French variant may keep a heading in English. The parser passes it through unchanged, the same as for `de`. The table itself covers the full model-derived set, as the drift test requires.

#### 2026-12-10T16:53:51.738Z - Normal space before question marks

The table uses a normal space (U+0020) before `?`. Heading lookup stays an exact match and gets no space-folding change. A heading with a no-break space is not mapped. This is documented in `specmgr://i18n`. Swiss French typography often uses a thin no-break space or no space before `?`; since each heading has exactly one key, only the normal-space spelling maps, and `specmgr://i18n` states this limit.

### Related PRs / Commits

- GitHub issue #298: French (fr) heading-mapping table for language variants.
- Commit 216128bd: the owner-approved `fr.json` (Task 110.120, ACC-009).
