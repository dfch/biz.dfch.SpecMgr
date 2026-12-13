---
classification: null
created: '2026-12-13T20:51:53.518+01:00'
id: feat-307-per-type-schema-version
status: planning
type: feat
updated: '2026-12-13T22:40:00.000+01:00'
version: 1.0.0
---

# Feature: Per-Type Frontmatter Schema Version

## Plan

### Overview

The frontmatter `version` of a specmgr doc is the schema version of its doc type, not a revision of the doc. Today it is one global constant (`CURRENT_SCHEMA_VERSION = "1.0.0"`, `models/md/_util.py`), and `validate_schema_version()` checks only the format and the major component `1`. Agents that edit a doc by hand often change the value (for example `1.0.0` to `1.0.1`), and SpecMgr accepts it. UC and QA use the v2 models (`SCHEMA_COMMENT_VERSION = "v2"`), but their docs and generated schemas say `1.0.0`.

This feature derives a schema version per doc type from its `SCHEMA_COMMENT_VERSION`, rejects a doc with a different `version` on read with an actionable error message, and always writes the correct value. This is a BREAKING change for UC and QA docs that carry `1.0.0`. GitHub issue #307.

### Requirements

- REQ-001: Each of the 15 doc types has a schema version derived from its `SCHEMA_COMMENT_VERSION` (`"vN"` gives `N.0.0`), exposed as `SCHEMA_VERSION` (ClassVar) on its `<Type>Frontmatter`, which redeclares its `version` field with `SCHEMA_VERSION` as the default. The plain `MarkdownFrontmatter` base class keeps `SCHEMA_VERSION = "1.0.0"`.
- REQ-002: On read, a doc (EN or language variant) whose frontmatter `version` is not exactly the `SCHEMA_VERSION` of its doc type fails validation. A doc without a `version` key fails validation too: `version` is mandatory in every frontmatter that is read. Only the write path (an object built by a SpecMgr tool) takes `SCHEMA_VERSION` as the default.
- REQ-003: The error message of REQ-002 names the doc type and the line (both from the existing enrichment prefix), the expected value, the value found, says that `version` is the schema version of the doc type and not a doc revision, and tells the reader to set the expected value by hand and change nothing else. The validator's own text does not repeat the doc type, puts the expected value and the fix instruction first and the found value last, and is at most 100 characters for a found value of up to 10 characters. The 300-character cap of `ValidateResult.errors[].message` may cut only the tail (the found value and pydantic's `input_value` echo), never the expected value or the fix instruction, for any found value and the longest domain/tool/channel prefix. For a missing key, the message names the doc type and the frontmatter block, the expected value, says that `version` is mandatory and is the schema version of the doc type, and tells the reader to add `version: '<expected>'` by hand and change nothing else.
- REQ-004: On write, SpecMgr always writes the `SCHEMA_VERSION` of the doc type, independent of the value in the frontmatter object (defence in depth: a validated object already holds it). For svg the override is in `frontmatter_text()`.
- REQ-005: `mdformat` keeps the `version` as it is and only formats (regression guard; the tool does not build a frontmatter model today).
- REQ-006: `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` and `validate_schema_version()` are removed; no create tool, `adopt_svg` or `svg/tools/_content.py` passes `version` explicitly.
- REQ-007: The generated JSON schemas carry the per-type value for `version` as `default` and as `const`, and list `version` in `required`; their `$comment` values do not change.
- REQ-008: Every workflow text that tells the agent to keep the frontmatter byte-for-byte names setting `version` to the expected value as the one exception: the repair workflow (the `repair` prompt and its data, the `repair` skill, the `doc-repairer` agent, the `/repair` command) and the domain recovery flows of `update_req` (legacy `## Level`) and `update_prb` (old-shape PRB). The `update_uc` and `update_qa` prompts gain a step that sends a `ParseFailureResult` to the `repair` prompt. For svg, a `version`-only defect is fixed by hand in the block (only the `version:` line), not with `adopt_svg`, so `status` and `classification` are kept; every svg text that routes a frontmatter-field error to `adopt_svg` or forbids a hand edit of the block (the svg rulebook, the svg update prompt data, the `specmgr-svg` skill, the `/repair` command, the svg repair data, the AGENTS.md svg bullet) names this one exception.
- REQ-009: In the same PR, every doc, packaged template/example and test fixture in this repository carries the per-type version, so `specmgr lint --all` and the pinned fixture tests stay green.

### Acceptance Criteria

- [ ] ACC-001: For each of the 15 doc types, `SCHEMA_VERSION` equals the value derived from its `SCHEMA_COMMENT_VERSION` (uc and qa `2.0.0`, all others `1.0.0`), and the `version` default equals it; `schema_version_from_token()` returns `N.0.0` for `v1`/`v2`/`v10` and raises for malformed tokens (`""`, `"1"`, `"v"`, `"v1.0"`, `"V2"`, `"v-1"`), tested directly, not by reloading a module.
- [ ] ACC-002: For each doc type, on the EN path and on a language variant path, a doc with a wrong `version` (for example `1.0.1`; `2.0.0` for a v1 type; `1.0.0` for uc/qa) gives `valid=False` from `validate(type=…, full=True)`, a `ValidateResult` from `parse_<type>`, a `ParseFailureResult` from `get_<type>` and from `update`/`edit`/`set_status`/`set_classification` (nothing written), exit 1 from `specmgr lint`, a failed row counted in `error_count` from `list_<type>` (for feat: the tier-1 row of the dirty stage, byte-identical to `get_feat`), `parseable=False` from `list_languages`, and an `unparseable` finding from `check_translation_drift`. A doc without a `version` key gives the same results on every channel; a frontmatter object built by a SpecMgr write tool without a `version` keyword still takes the `SCHEMA_VERSION` of its type.
- [ ] ACC-003: The error message has all parts of REQ-003; a test pins the worst case (`sysrs` through `parse_sysrs`, and the longest `update`/`set_classification` prefix) with a short found value (the whole message survives the cap) and with a 200-character found value (the expected value and the fix instruction survive the cap), and the missing-key message of the same worst case is complete; the file path is in the result wherever the tool knows the path.
- [ ] ACC-004: A doc written by any SpecMgr write tool, on the EN path and on a variant path, has `version` equal to the `SCHEMA_VERSION` of its type; the frontmatter returned by `create_<type>` equals the one on disk (uc and qa `2.0.0`).
- [ ] ACC-005: `mdformat` on a doc with a wrong `version` leaves the value unchanged.
- [ ] ACC-006: No module in `src/` or `tests/` references `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` or `validate_schema_version`, and no create tool, `adopt_svg` or `svg/tools/_content.py` passes a `version` keyword (AST test).
- [ ] ACC-007: The regenerated `docs/<type>_schema.json` and the packaged copies are in sync; `version` has `default` and `const` equal to `SCHEMA_VERSION` (uc and qa `2.0.0`) and is in `required`; `$comment` values are unchanged; the schema marker tests stay green.
- [ ] ACC-008: Every site of REQ-008 (the repair prompt and its data, the svg repair data, the `repair` skill, the `doc-repairer` agent, the `/repair` command, `req_update_instructions.md`, `prb_update_instructions.md`, `uc_update_instructions.md`, `qa_update_instructions.md`, `svg_rules.md`, `svg_update_instructions.md`, the `specmgr-svg` skill, the AGENTS.md svg bullet) names the `version` exception, the svg hand-fix or the `repair` step of REQ-008; the harness bundle is regenerated and in sync.
- [ ] ACC-009: `specmgr lint --all` passes on this repository; the parse-perf corpus hash and goldens are re-pinned under the DEC of Task 100.100; deliberately broken fixtures still fail for their intended reason.
- [ ] ACC-010: The DEC of Task 100.100 is accepted, amends only DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29 and leaves DEC bbf412a7-965e-4435-8669-c338407d73b7 unchanged (cited as background only); AGENTS.md describes `version` as the schema version of the doc type; `CHANGELOG.md` `[Unreleased]` has a BREAKING entry; `docs/api/` and `docs/GENERATED.md` are regenerated.
- [ ] ACC-011: The full test suite, ruff, vulture and the coverage gate pass.

### Scope

#### Included

- Per-type `SCHEMA_VERSION` for the 15 doc types (dec, feat, gol, prb, qa, req, rsk, set, sop, svg, sysrs, tsk, txt, uc, vcr), on the EN path and on language variants.
- The strict version check on read and the error message.
- The version override in the 14 `write_<type>_file()` functions and in svg's `frontmatter_text()`.
- The create tools, `adopt_svg`, `svg/tools/_content.py`, `models/md/__init__.py`, `whitelist.py`.
- The repair workflow texts, the req/prb recovery flows, the uc/qa update prompts, the svg texts of REQ-008 and the regenerated harness bundle.
- The hand repair of this repository's docs, packaged templates/examples and test fixtures, with the re-pinned parse-perf corpus and goldens.
- The generated JSON schemas, `docs/api/`, `docs/GENERATED.md`, AGENTS.md, `CHANGELOG.md`, the tests.
- A DEC for the per-type schema version.

#### Explicitly Out Of Scope

- Migration of docs outside this repository (no migration tool). With the error message, an agent or a person repairs an incorrect `version` by hand. UC and QA docs with `1.0.0` in consumer projects fail after this change until they are repaired.
- Parser dispatch by version: one model per doc type stays. The legacy `uc/models/v1/` (`UseCaseFrontmatter(BaseModel)`, not a `MarkdownFrontmatter`) is not one of the 15 and does not change.
- Any change to `mdformat`.

### Dependencies

#### Depends On

- None.

#### Blocks

- None.

### Design Notes

- Helper in `models/md/_util.py`: `schema_version_from_token(token: str) -> str` accepts only `^v\d+$` and returns `N.0.0`; any other token raises `ValueError`. Each frontmatter module calls it once at class definition, so a malformed token fails at import; ACC-001 tests the function directly.
- svg keeps its `SCHEMA_COMMENT_VERSION` in `svg/models/v1/document.py`, which imports `.frontmatter`. To avoid an import cycle, move the token into a new `svg/models/v1/_util.py` (like the other 14 domains), import it in `document.py`, and keep the re-export in `svg/models/v1/__init__.py` (line 45, now from `._util`), because `commands/schema.py:75` and `tests/svg/tools/test_parse_and_packaged.py:31` import it from the package.
- Base class: only `tests/models/md/test_frontmatter.py` creates a `MarkdownFrontmatter` directly. The base keeps `SCHEMA_VERSION: ClassVar[str] = "1.0.0"`, and its single `field_validator("version")` compares with `cls.SCHEMA_VERSION`. A ClassVar on a subclass does not change the base field's default, so each `<Type>Frontmatter` redeclares `version: str = SCHEMA_VERSION`. If the validator is renamed or moved, update `whitelist.py` (it lists `_._validate_version`).
- The error is raised as a `ValueError` in the validator, so the existing enrichment in `models/md/_frontmatter_parse.py` adds the doc type, field and line. Measured on the current code, `validate(type="sysrs", full=True)` with a wrong `version` gives 284 characters, about 201 of them fixed overhead: the pydantic header (`1 validation error for SysrsFrontmatter` and the field), the enrichment and `wrap_tool_errors` prefix, and the suffix `[type=…, input_value='…', input_type=str]`, which echoes the found value a second time; `parse_sysrs` adds 3 characters; there is no pydantic documentation footer on the `ValidateResult` channel. So the validator text leaves out the doc type (the prefix names it), puts the expected value and the fix first and the found value last, so the cap can cut only the tail. Draft (91 characters for a 5-character found value): `must be '2.0.0', the type's schema version, not a doc revision; set it by hand. Found '1.0.0'` (exact wording to be pinned by the ACC-003 test).
- `list_<type>` has no warnings: a doc that fails to parse is a failed row (marker `title`/`status`, `error`, `path`) counted in `error_count`. For feat the dirty stage runs the same `parse_frontmatter`, so the row is tier-1, byte-identical to `get_feat`. `update`/`edit`/`set_status`/`set_classification` return the non-raising `ParseFailureResult` (DEC 519d1206-4d2a-4500-9046-6db635209996 chain); nothing is written.
- Write override: `frontmatter_.model_dump() | {"version": type(frontmatter_).SCHEMA_VERSION}` in each of the 14 markdown `write_<type>_file()` functions. svg's `write_svg_file(path, text)` takes finished text; the block is serialized in `svg/tools/_write.frontmatter_text()` (`model_dump()`, line 106), so the override goes there, and the assertion `doc.frontmatter == frontmatter_` in `compose_document` compares with the overridden object. The override is defence in depth: a validated object always holds `SCHEMA_VERSION`; today only `model_copy(update=...)` in `svg/tools/adopt_svg.py:291` builds an object without validation, and it updates only `updated`. The ACC-004 tests check the outcome and do not depend on the override.
- The constants are removed together with every importer in Phase 100 (Task 100.110 and Task 100.115), because `create_uc`/`create_qa` would fail the strict check with an explicit `version="1.0.0"`, and any remaining import would fail. Sites: `models/md/__init__.py` (re-export and `__all__`), `models/md/frontmatter.py`, the 15 `create_<type>.py` tools (13 with two sites each, the EN path and `_create_variant`; `create_feat` one site; `svg/tools/create_svg.py:146` one site), `svg/tools/adopt_svg.py:196`, `svg/tools/_content.py:148,376` (line 376 is the `validate` placeholder), and the test files that import them.
- Missing key: pydantic does not validate a default, so a field validator never sees a missing `version`, and a required field (no default) would force every write path to pass `version` again (against REQ-006). Every read goes through one call, `frontmatter_cls.model_validate(metadata)` in `models/md/_frontmatter_parse.parse_frontmatter` (line 327; the 15 domain parsers, svg's block, `validate`, the `DocCache` and feat's dirty stage all use it). So `parse_frontmatter` passes a validation context (for example `context={"read": True}`), and a `model_validator(mode="before")` on `MarkdownFrontmatter` raises a `ValueError` when that context is set and `version` is not in the data. Keyword construction on the write path has no context and keeps the default. The error rides the existing `ValidationError` enrichment; it has no field line, so the enrichment names the frontmatter block (its opening line). UC v1's `UseCaseFrontmatter` is not a `MarkdownFrontmatter` and ignores the context. Add the validator to `whitelist.py` if vulture reports it.
- JSON schema: set `json_schema_extra={"const": SCHEMA_VERSION}` on each redeclared `version` field, and add `version` to the schema's `required` list through the class's `model_config` `json_schema_extra`, so a consumer project (for example SpecVwr) can check presence and value from the schema alone.
- Repair workflow sites: `general/data/general_repair_instructions.md:77`, `general/prompts/repair.py:52,125`, `.opencode/skill/repair/SKILL.md:70`, `.opencode/agent/doc-repairer.md:99,113`, `.opencode/command/repair.md:23`, `general/data/general_repair_svg_instructions.md` (it says "NEVER write or edit the block by hand" and states the fresh block has version `1.0.0`). Domain recovery flows that keep the frontmatter byte-for-byte: `req/data/req_update_instructions.md:30-32` (legacy `## Level`, #273) and `prb/data/prb_update_instructions.md:56-57` (old-shape PRB); without the exception a doc with both that defect and a wrong `version` never reaches a green `validate` loop, because the frontmatter error comes first. `uc/data/uc_update_instructions.md` and `qa/data/qa_update_instructions.md` have no `ParseFailureResult` step yet; every `1.0.0` UC/QA doc of a consumer project returns one, so they gain a step that sends it to the `repair` prompt. svg sites that route a frontmatter-field error to `adopt_svg` or forbid a hand edit: `svg/data/svg_rules.md:460`, `svg/data/svg_update_instructions.md:16-25` (any error that names "a frontmatter field" goes to `adopt_svg`, which drops `status`/`classification`), `.opencode/skill/specmgr-svg/SKILL.md:31`, `.opencode/command/repair.md:23`, the AGENTS.md svg bullet ("routes a missing or invalid block to `adopt_svg` … never a hand edit"). For svg, a `version`-only defect is the one case where the block is edited by hand (only the `version:` line); every other block defect still goes to `adopt_svg`.
- Data to repair by hand in this PR: the 4 packaged uc/qa templates and examples (`uc/data/uc_template.md`, `uc_example.md`, `qa/data/qa_template.md`, `qa_example.md`); the 5 QA docs under `docs/qa/en/`; `tests/fixtures/parse-perf/` (8 uc/qa docs; its bytes are pinned by `tests/test_parse_perf_corpus.py` and its goldens by `tests/test_parse_perf_golden.py`, re-recorded only by a recorded decision, the DEC of Task 100.100); `tests/fixtures/uc-diagrams/package/*` (4 files); `tests/fixtures/reference-graphs/wide/uc-u001.md`; the uc/qa test modules with inline docs at `1.0.0`. Any golden that renders the frontmatter (for example the uc-diagram goldens) is re-recorded if it changes. Deliberately broken fixtures (for example `tests/fixtures/uc-diagrams/package/broken.md`) get the correct `version` too, so they keep failing for their intended body reason, since the frontmatter is parsed before the body. The test inventory is grep-driven, not a description: today 72 test modules contain an inline `version: 1.0.0` (about 12 of them uc/qa) and 44 contain a `"1.0.0"`/`'1.0.0'` literal (for example assertions on what `create_uc`/`create_qa` return); Task 100.135 runs `git grep -nE "version: ?['\"]?1\.0\.0|['\"]1\.0\.0['\"]" -- tests` and checks every uc/qa hit.
- Existing version tests that depend on the old "any `1.x.x`" rule: `test_version_accepts_matching_major_with_different_minor_patch` in `tests/<d>/models/vN/test_frontmatter.py` of 14 domains (asserts `1.4.2` is accepted; uc through `CURRENT_SCHEMA_VERSION` at `tests/uc/models/v2/test_frontmatter.py:98-103`), `tests/qa/models/v2/test_frontmatter.py:67` (asserts `2.0.0` is rejected, which becomes the correct value), and `tests/models/md/test_frontmatter.py:56-71` (arithmetic on `SCHEMA_MAJOR_VERSION`). They are rewritten to the exact-match rule (Task 100.137).
- Pre-commit hooks: changes to `models/md/*.py` and any `*/models/vN/frontmatter.py` trigger the `specmgr-schema` hook, the 15 `specmgr-schema-<type>-package` hooks (`.pre-commit-config.yaml:113-328`) and `specmgr-docs`; changes under `.opencode/{agent,command,skill}/` trigger `specmgr-harness-bundle`. Every phase regenerates what its own changes touch before its commit (Task 100.150, Task 110.115, Task 120.110), so no phase-end commit is blocked.
- About 0.25 us for the check against about 5.6 ms for a full `parse_req`: no measurable cost.
- Consumer note: a repository check of the frontmatter version per doc type in consumer projects (for example SpecVwr) can use the `const` of REQ-007; it is tracked there, not here.

### Related Decisions

- DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29 (the current single-constant schema version rule of `models/md/`; amended by the DEC of Task 100.100).
- DEC bbf412a7-965e-4435-8669-c338407d73b7 (background only: it introduced `version` for the former ADR frontmatter, and its point that each doc carries the schema version it was written with, enabling future migrations, still holds and is not amended; feat-307 makes the value exact and per type, which a future migration tool needs).
- DEC 832cd6c1-ef8a-4bfc-990e-a610823f61ae (generic heading-mapped markdown-to-Pydantic parsing; cited by the `models/md/_util.py` comment, which is corrected to cite bc5e18ad).
- DEC 519d1206-4d2a-4500-9046-6db635209996 (the non-raising structured-result chain: `ParseFailureResult` and `ValidateResult` on the failure paths of ACC-002).

### Task List

#### Phase 100: Per-Type Schema Version, Read Check and Repository Data

- [ ] Task 100.100: Write a narrow DEC that amends only DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29: `version` is the per-type schema version derived from `SCHEMA_COMMENT_VERSION`, must match exactly and be present on read, is always written correctly by SpecMgr (default and override on the write path), is published as `const` and `required` in the schemas, and is not migrated automatically (hand repair; no migration tool in scope). It is also the recorded decision for the re-pinned parse-perf corpus and goldens. Implementation details (error message wording, the repair-workflow exception, the svg hand-fix) stay in this plan. DEC bbf412a7-965e-4435-8669-c338407d73b7 is cited as background only and is not amended; DEC 3c744957-494c-4afe-8490-f28c867357d7 gets no Updates entry.
- [ ] Task 100.110: Add `schema_version_from_token()`; move svg's `SCHEMA_COMMENT_VERSION` into `svg/models/v1/_util.py`, imported by `document.py` and re-exported from `svg/models/v1/__init__.py`; remove `CURRENT_SCHEMA_VERSION`/`SCHEMA_MAJOR_VERSION`/`validate_schema_version()` and their imports in `models/md/__init__.py`, `models/md/frontmatter.py` and the tests.
- [ ] Task 100.115: Remove the explicit `version=` from the 15 create tools (13 with the EN path and `_create_variant`, `create_feat`, `svg/tools/create_svg.py:146`), `adopt_svg` and `svg/tools/_content.py` (both sites).
- [ ] Task 100.120: Add `SCHEMA_VERSION` and the redeclared `version` field (default and `const`) to the 15 `<Type>Frontmatter` classes; give the base class `SCHEMA_VERSION = "1.0.0"`; make the base validator compare with `cls.SCHEMA_VERSION`; add the read-context missing-key `model_validator` to the base and pass the context from `parse_frontmatter`; add `version` to each schema's `required`; update `whitelist.py` if a validator name changes or vulture reports the new one.
- [ ] Task 100.130: Write the error message of REQ-003 (no doc type, expected value and fix first, found value last); pin the worst case of ACC-003 (`sysrs` through `parse_sysrs`, the longest `update`/`set_classification` prefix, a short and a 200-character found value) in a test, and verify that the tool wrappers add the path.
- [ ] Task 100.135: Repair this repository's data by hand: add `version` to every doc, packaged template/example, test fixture and inline test doc of any doc type whose frontmatter has no `version` key (except the tests that assert the missing-key error); the 4 packaged uc/qa templates and examples, the 5 QA docs under `docs/qa/en/`, the uc/qa test fixtures (deliberately broken ones included, so they keep failing for their intended reason) and the inline test docs and `"1.0.0"` literals found by the `git grep` of the Design Notes; re-pin the parse-perf corpus hash and goldens and any other affected golden; run `specmgr lint --all`.
- [ ] Task 100.137: Rewrite the existing version tests to the exact-match rule: `test_version_accepts_matching_major_with_different_minor_patch` in the 14 domain `test_frontmatter.py` modules and its uc counterpart (`tests/uc/models/v2/test_frontmatter.py:98-103`), `tests/qa/models/v2/test_frontmatter.py:67` and `tests/models/md/test_frontmatter.py:56-71`.
- [ ] Task 100.140: Tests per doc type for ACC-001 to ACC-003 and ACC-006, on EN and variant paths, including `list_<type>`, `list_languages`, `check_translation_drift` and the missing-`version`-key case of ACC-002.
- [ ] Task 100.150: Regenerate the JSON schemas and their packaged copies (`specmgr schema`), `docs/api/` and `docs/GENERATED.md` (`specmgr docs`) for the Phase 100 model and docstring changes, so the phase-end commit passes the pre-commit hooks.

#### Phase 110: Write Override and Repair Workflow

- [ ] Task 110.100: Override `version` in the 14 markdown `write_<type>_file()` functions and in svg's `frontmatter_text()`, keeping the `compose_document` assertion consistent.
- [ ] Task 110.115: Update every site of REQ-008: `general_repair_instructions.md`, `general_repair_svg_instructions.md`, `general/prompts/repair.py`, `.opencode/skill/repair/SKILL.md`, `.opencode/agent/doc-repairer.md`, `.opencode/command/repair.md`, `req_update_instructions.md`, `prb_update_instructions.md`, `uc_update_instructions.md` and `qa_update_instructions.md` (new `repair` step), `svg_rules.md`, `svg_update_instructions.md`, `.opencode/skill/specmgr-svg/SKILL.md`; regenerate the harness bundle and, if a docstring changed, `docs/api/`.
- [ ] Task 110.120: Tests for ACC-004, ACC-005 and ACC-008.

#### Phase 120: Schemas, Documentation and Gate

- [ ] Task 120.100: Check ACC-007 on the schemas regenerated in Task 100.150 (and again after Task 120.110).
- [ ] Task 120.110: Update the docs that mention the schema version: AGENTS.md (including the feature frontmatter text "`version` (semver, starts at `1.0.0`)" and the svg bullet's "never a hand edit" text of REQ-008), the docstrings of `models/md/frontmatter.py`, `models/md/_util.py` (and its comment that cites DEC 832cd6c1), the `<Type>Frontmatter` classes, `qa/models/v2/parser.py:23`, `svg/tools/create_svg.py:22`, the feat templates/examples where they mention it; add the BREAKING entry to `CHANGELOG.md` `[Unreleased]`; regenerate the JSON schemas, `docs/api/` and `docs/GENERATED.md` for the changed docstrings.
- [ ] Task 120.120: Run `specmgr lint --all`, the full test suite, ruff, vulture and the coverage gate.

## Progress

### Current Status

**As of 2026-12-13**: Planning. The plan was refined after two `feat-refiner` reviews; nothing is implemented.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-13 21:40:00.000Z - Narrow DEC

The DEC of Task 100.100 is narrowed: it amends only DEC bc5e18ad, records the per-type, exact, mandatory-on-read schema version and the parse-perf re-pin, and leaves DEC bbf412a7 unchanged as background (ACC-010, Task 100.100, Related Decisions).

#### 2026-12-13 21:20:00.000Z - Missing version key rejected

On the maintainer's review, a doc without a `version` key is now rejected on read (REQ-002, REQ-003, ACC-002, ACC-003), via a read-context `model_validator` on `MarkdownFrontmatter` that `parse_frontmatter` triggers; the write path keeps the default. The JSON schemas list `version` in `required` (REQ-007, ACC-007). Task 100.135 adds `version` to every doc and fixture that lacks it.

#### 2026-12-13 21:03:48.000Z - Plan refined again

All findings of the second `feat-refiner` review, which focused on the first refinement, were applied: the error message of REQ-003 is redesigned for the measured overhead of about 201 characters (no doc type, expected value and fix first, found value last, worst case pinned in a test); schemas, `docs/api/` and `docs/GENERATED.md` are regenerated in Phase 100 (new Task 100.150), so the phase-end commit passes the hooks; REQ-008 covers the svg texts that forbid a hand edit, the `/repair` command, the req/prb recovery flows and a new `repair` step in the uc/qa update prompts; the existing "any `1.x.x`" tests are rewritten (new Task 100.137); a missing `version` key is decided; `create_svg.py` is named among the 15 create tools; the svg re-export site, the DEC bbf412a7 relation and the full DEC 519d1206 id are corrected; ACC-001/ACC-002/Task 100.135 are made testable (direct token tests, `full=True`, a grep-driven inventory, broken fixtures keep failing for their own reason).

#### 2026-12-13 20:32:17.000Z - Plan refined

All findings of the `feat-refiner` review were applied: the constant removal and every importer move into Phase 100 (new Task 100.115, former Task 110.110 dropped); the repository data, packaged uc/qa templates/examples and test fixtures are repaired in Phase 100 (new Task 100.135); svg's write override moves to `frontmatter_text()` and its token to a new `_util.py`; the repair workflow gets a `version` exception (REQ-008, new Task 110.115); new REQ-008/REQ-009 and ACC-006 to ACC-011; ACC-002 names the real failure results, language variants and the list/drift tools; the 300-character cap, `whitelist.py`, CHANGELOG, `docs/api/`, AGENTS.md and the DEC references (bc5e18ad, bbf412a7) are covered; the schemas get a `const`; the Blocks entry moved to Design Notes; the base-class case is decided.

#### 2026-12-13 19:51:24.000Z - Created

The feature was created from GitHub issue #307.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-13 21:40:00.000Z - Narrow DEC, DEC bbf412a7 not amended

The maintainer chose a narrow new DEC over Updates entries on existing DECs: the change of the frontmatter contract for all 15 doc types (BREAKING for consumer projects) gets its own DEC that amends only DEC bc5e18ad and is also the recorded decision for the parse-perf re-pin. DEC bbf412a7 is not amended or replaced: rejecting a non-current version on read does not stop a future migration tool from reading it, and an exact per-type value serves that purpose better. This reverses the DEC bbf412a7 part of the "Second refinement choices" entry below.

#### 2026-12-13 21:20:00.000Z - A missing version key is invalid

The maintainer decided: a doc whose frontmatter has no `version` attribute is not valid. This reverses the missing-key part of the "Second refinement choices" entry below. The check runs on read only (a validation context set by `parse_frontmatter`), so the write tools still build frontmatter without a `version` keyword (REQ-006 unchanged).

#### 2026-12-13 21:03:48.000Z - Second refinement choices

A doc without a `version` key is accepted and gets the key on its next write (today's behaviour; the maintainer asked to reject a wrong value, not a missing one). The error message keeps the expected value and fix instruction in front of the found value instead of limiting REQ-003 to short found values, so the cap can only cut the tail. For `models/md`, the new DEC replaces the "enabling future migrations" rationale of DEC bbf412a7 with "reject on read, repair by hand".

#### 2026-12-13 20:32:17.000Z - Plan refinement choices

The base class keeps `SCHEMA_VERSION = "1.0.0"` and each subclass redeclares `version`; the constants are removed in Phase 100 together with every importer (no deprecated aliases, because an explicit `1.0.0` would fail for uc/qa); the schemas carry `const` as well as `default`; this repository's own docs and fixtures are repaired by hand in the same PR; for svg, a `version`-only defect is fixed by hand in the block instead of with `adopt_svg`, so `status` and `classification` are kept.

#### 2026-12-13 19:51:24.000Z - Derive the version, strict read, override on write, no migration

The maintainer decided: the per-type version is derived from `SCHEMA_COMMENT_VERSION`; a wrong version is an error on read with a meaningful message; on write SpecMgr only makes sure that it writes the correct version; `mdformat` keeps the version as it is; existing docs are not migrated, an agent repairs them by hand with the help of the error message.

### Related PRs / Commits

- None yet.
