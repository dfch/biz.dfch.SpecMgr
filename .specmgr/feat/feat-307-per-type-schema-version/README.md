---
classification: null
created: '2026-12-13T20:51:53.518+01:00'
id: feat-307-per-type-schema-version
status: planning
type: feat
updated: '2026-12-13T21:32:17.000+01:00'
version: 1.0.0
---

# Feature: Per-Type Frontmatter Schema Version

## Plan

### Overview

The frontmatter `version` of a specmgr doc is the schema version of its doc type, not a revision of the doc. Today it is one global constant (`CURRENT_SCHEMA_VERSION = "1.0.0"`, `models/md/_util.py`), and `validate_schema_version()` checks only the format and the major component `1`. Agents that edit a doc by hand often change the value (for example `1.0.0` to `1.0.1`), and SpecMgr accepts it. UC and QA use the v2 models (`SCHEMA_COMMENT_VERSION = "v2"`), but their docs and generated schemas say `1.0.0`.

This feature derives a schema version per doc type from its `SCHEMA_COMMENT_VERSION`, rejects a doc with a different `version` on read with an actionable error message, and always writes the correct value. This is a BREAKING change for UC and QA docs that carry `1.0.0`. GitHub issue #307.

### Requirements

- REQ-001: Each of the 15 doc types has a schema version derived from its `SCHEMA_COMMENT_VERSION` (`"vN"` gives `N.0.0`), exposed as `SCHEMA_VERSION` (ClassVar) on its `<Type>Frontmatter`, which redeclares its `version` field with `SCHEMA_VERSION` as the default. The plain `MarkdownFrontmatter` base class keeps `SCHEMA_VERSION = "1.0.0"`.
- REQ-002: On read, a doc (EN or language variant) whose frontmatter `version` is not exactly the `SCHEMA_VERSION` of its doc type fails validation.
- REQ-003: The error message of REQ-002 names the doc type, the value found, the expected value and the line, says that `version` is the schema version of the doc type and not a doc revision, and tells the reader to set the expected value by hand and change nothing else. The complete message, fix instruction included, survives the 300-character cap of `ValidateResult.errors[].message`.
- REQ-004: On write, SpecMgr always writes the `SCHEMA_VERSION` of the doc type, independent of the value in the frontmatter object (defence in depth: a validated object already holds it). For svg the override is in `frontmatter_text()`.
- REQ-005: `mdformat` keeps the `version` as it is and only formats (regression guard; the tool does not build a frontmatter model today).
- REQ-006: `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` and `validate_schema_version()` are removed; no create tool, `adopt_svg` or `svg/tools/_content.py` passes `version` explicitly.
- REQ-007: The generated JSON schemas carry the per-type value for `version` as `default` and as `const`; their `$comment` values do not change.
- REQ-008: The repair workflow (the `repair` prompt and its data, the `repair` skill, the `doc-repairer` agent) names setting `version` to the expected value as the one exception to keeping the frontmatter byte-for-byte. For svg, a wrong `version` is fixed by hand in the block, not with `adopt_svg`, so `status` and `classification` are kept.
- REQ-009: In the same PR, every doc, packaged template/example and test fixture in this repository carries the per-type version, so `specmgr lint --all` and the pinned fixture tests stay green.

### Acceptance Criteria

- [ ] ACC-001: For each of the 15 doc types, `SCHEMA_VERSION` equals the value derived from its `SCHEMA_COMMENT_VERSION` (uc and qa `2.0.0`, all others `1.0.0`), and the `version` default equals it; a malformed token fails at import.
- [ ] ACC-002: For each doc type, on the EN path and on a language variant path, a doc with a wrong `version` (for example `1.0.1`; `2.0.0` for a v1 type; `1.0.0` for uc/qa) gives `valid=False` from `validate`, a `ValidateResult` from `parse_<type>`, a `ParseFailureResult` from `get_<type>` and from `update`/`edit`/`set_status`/`set_classification` (nothing written), exit 1 from `specmgr lint`, a failed row counted in `error_count` from `list_<type>` (for feat: the tier-1 row of the dirty stage, byte-identical to `get_feat`), `parseable=False` from `list_languages`, and an `unparseable` finding from `check_translation_drift`.
- [ ] ACC-003: The error message has all parts of REQ-003 and is not truncated by the 300-character cap for the longest domain/tool/channel prefix; the file path is in the result wherever the tool knows the path.
- [ ] ACC-004: A doc written by any SpecMgr write tool, on the EN path and on a variant path, has `version` equal to the `SCHEMA_VERSION` of its type; the frontmatter returned by `create_<type>` equals the one on disk (uc and qa `2.0.0`).
- [ ] ACC-005: `mdformat` on a doc with a wrong `version` leaves the value unchanged.
- [ ] ACC-006: No module in `src/` or `tests/` references `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` or `validate_schema_version`, and no create tool, `adopt_svg` or `svg/tools/_content.py` passes a `version` keyword (AST test).
- [ ] ACC-007: The regenerated `docs/<type>_schema.json` and the packaged copies are in sync; `version` has `default` and `const` equal to `SCHEMA_VERSION` (uc and qa `2.0.0`); `$comment` values are unchanged; the schema marker tests stay green.
- [ ] ACC-008: The repair prompt and its data, the `repair` skill and the `doc-repairer` agent name the `version` exception and the svg hand-fix of REQ-008; the harness bundle is regenerated and in sync.
- [ ] ACC-009: `specmgr lint --all` passes on this repository; the parse-perf corpus hash and goldens are re-pinned under the DEC of Task 100.100.
- [ ] ACC-010: The DEC of Task 100.100 is accepted and amends DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29; AGENTS.md describes `version` as the schema version of the doc type; `CHANGELOG.md` `[Unreleased]` has a BREAKING entry; `docs/api/` and `docs/GENERATED.md` are regenerated.
- [ ] ACC-011: The full test suite, ruff, vulture and the coverage gate pass.

### Scope

#### Included

- Per-type `SCHEMA_VERSION` for the 15 doc types (dec, feat, gol, prb, qa, req, rsk, set, sop, svg, sysrs, tsk, txt, uc, vcr), on the EN path and on language variants.
- The strict version check on read and the error message.
- The version override in the 14 `write_<type>_file()` functions and in svg's `frontmatter_text()`.
- The create tools, `adopt_svg`, `svg/tools/_content.py`, `models/md/__init__.py`, `whitelist.py`.
- The repair workflow texts and the regenerated harness bundle.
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

- Helper in `models/md/_util.py`: `schema_version_from_token(token: str) -> str` accepts only `^v\d+$` and returns `N.0.0`; any other token raises at import.
- svg keeps its `SCHEMA_COMMENT_VERSION` in `svg/models/v1/document.py`, which imports `.frontmatter`. To avoid an import cycle, move the token into a new `svg/models/v1/_util.py` (like the other 14 domains) and re-export it from `document.py`, because `commands/schema.py` and `tests/test_schema_metadata_content.py` import it from there.
- Base class: only `tests/models/md/test_frontmatter.py` creates a `MarkdownFrontmatter` directly. The base keeps `SCHEMA_VERSION: ClassVar[str] = "1.0.0"`, and its single `field_validator("version")` compares with `cls.SCHEMA_VERSION`. A ClassVar on a subclass does not change the base field's default, so each `<Type>Frontmatter` redeclares `version: str = SCHEMA_VERSION`. If the validator is renamed or moved, update `whitelist.py` (it lists `_._validate_version`).
- The error is raised as a `ValueError` in the validator, so the existing enrichment in `models/md/_frontmatter_parse.py` adds the doc type, field and line. The enrichment prefix, the `wrap_tool_errors` prefix and pydantic's footer come before and after it, and the generic tools cap the message at 300 characters, so keep the validator text short. Draft: `version '1.0.0' is wrong for uc: it is the uc schema version, not a doc revision. Set it to '2.0.0' by hand; change nothing else.`
- `list_<type>` has no warnings: a doc that fails to parse is a failed row (marker `title`/`status`, `error`, `path`) counted in `error_count`. For feat the dirty stage runs the same `parse_frontmatter`, so the row is tier-1, byte-identical to `get_feat`. `update`/`edit`/`set_status`/`set_classification` return the non-raising `ParseFailureResult` (DEC 519d1206 chain); nothing is written.
- Write override: `frontmatter_.model_dump() | {"version": type(frontmatter_).SCHEMA_VERSION}` in each of the 14 markdown `write_<type>_file()` functions. svg's `write_svg_file(path, text)` takes finished text; the block is serialized in `svg/tools/_write.frontmatter_text()` (`model_dump()`, line 106), so the override goes there, and the assertion `doc.frontmatter == frontmatter_` in `compose_document` compares with the overridden object. The override is defence in depth: a validated object always holds `SCHEMA_VERSION`; today only `model_copy(update=...)` in `svg/tools/adopt_svg.py:291` builds an object without validation, and it updates only `updated`. The ACC-004 tests check the outcome and do not depend on the override.
- The constants are removed together with every importer in Phase 100 (Task 100.110 and Task 100.115), because `create_uc`/`create_qa` would fail the strict check with an explicit `version="1.0.0"`, and any remaining import would fail. Sites: `models/md/__init__.py` (re-export and `__all__`), `models/md/frontmatter.py`, the 14 `create_<type>.py` tools (two sites each, the EN path and `_create_variant`; `create_feat` one site; svg through `create_svg.py`), `svg/tools/adopt_svg.py:196`, `svg/tools/_content.py:148,376` (line 376 is the `validate` placeholder), and the test files that import them.
- JSON schema: set `json_schema_extra={"const": SCHEMA_VERSION}` on each redeclared `version` field, so a consumer project (for example SpecVwr) can check the value from the schema alone.
- Repair workflow sites: `general/data/general_repair_instructions.md:77`, `general/prompts/repair.py:52,125`, `.opencode/skill/repair/SKILL.md:70`, `.opencode/agent/doc-repairer.md:99,113`, `general/data/general_repair_svg_instructions.md` (it says "NEVER write or edit the block by hand" and states the fresh block has version `1.0.0`). For svg, a `version`-only defect is the one case where the block is edited by hand (only the `version:` line); every other block defect still goes to `adopt_svg`.
- Data to repair by hand in this PR: the 4 packaged uc/qa templates and examples (`uc/data/uc_template.md`, `uc_example.md`, `qa/data/qa_template.md`, `qa_example.md`); the 5 QA docs under `docs/qa/en/`; `tests/fixtures/parse-perf/` (8 uc/qa docs; its bytes are pinned by `tests/test_parse_perf_corpus.py` and its goldens by `tests/test_parse_perf_golden.py`, re-recorded only by a recorded decision, the DEC of Task 100.100); `tests/fixtures/uc-diagrams/package/*` (4 files); `tests/fixtures/reference-graphs/wide/uc-u001.md`; the uc/qa test modules with inline docs at `1.0.0`. Any golden that renders the frontmatter (for example the uc-diagram goldens) is re-recorded if it changes.
- About 0.25 us for the check against about 5.6 ms for a full `parse_req`: no measurable cost.
- Consumer note: a repository check of the frontmatter version per doc type in consumer projects (for example SpecVwr) can use the `const` of REQ-007; it is tracked there, not here.

### Related Decisions

- DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29 (the current single-constant schema version rule of `models/md/`; amended by the DEC of Task 100.100).
- DEC bbf412a7-965e-4435-8669-c338407d73b7 (the origin of that rule).
- DEC 832cd6c1-ef8a-4bfc-990e-a610823f61ae (generic heading-mapped markdown-to-Pydantic parsing; cited by the `models/md/_util.py` comment, which is corrected to cite bc5e18ad).
- DEC 519d1206 (the non-raising structured-result chain: `ParseFailureResult` and `ValidateResult` on the failure paths of ACC-002).

### Task List

#### Phase 100: Per-Type Schema Version, Read Check and Repository Data

- [ ] Task 100.100: Write the DEC for the per-type schema version (derivation from `SCHEMA_COMMENT_VERSION`, strict read, write override, `const` in the schemas, no migration outside this repository, the repair-workflow exception, the re-pinned parse-perf corpus and goldens); it amends DEC bc5e18ad.
- [ ] Task 100.110: Add `schema_version_from_token()`; move svg's `SCHEMA_COMMENT_VERSION` into `svg/models/v1/_util.py` with a re-export from `document.py`; remove `CURRENT_SCHEMA_VERSION`/`SCHEMA_MAJOR_VERSION`/`validate_schema_version()` and their imports in `models/md/__init__.py`, `models/md/frontmatter.py` and the tests.
- [ ] Task 100.115: Remove the explicit `version=` from the 14 create tools (EN path and `_create_variant`), `adopt_svg` and `svg/tools/_content.py` (both sites).
- [ ] Task 100.120: Add `SCHEMA_VERSION` and the redeclared `version` field (default and `const`) to the 15 `<Type>Frontmatter` classes; give the base class `SCHEMA_VERSION = "1.0.0"`; make the base validator compare with `cls.SCHEMA_VERSION`; update `whitelist.py` if the validator name changes.
- [ ] Task 100.130: Write the error message of REQ-003; verify that it survives the 300-character cap for the longest prefix and that the tool wrappers add the path.
- [ ] Task 100.135: Repair this repository's data by hand: the 4 packaged uc/qa templates and examples, the 5 QA docs under `docs/qa/en/`, the uc/qa test fixtures and inline test docs; re-pin the parse-perf corpus hash and goldens and any other affected golden; run `specmgr lint --all`.
- [ ] Task 100.140: Tests per doc type for ACC-001 to ACC-003 and ACC-006, on EN and variant paths, including `list_<type>`, `list_languages` and `check_translation_drift`.

#### Phase 110: Write Override and Repair Workflow

- [ ] Task 110.100: Override `version` in the 14 markdown `write_<type>_file()` functions and in svg's `frontmatter_text()`, keeping the `compose_document` assertion consistent.
- [ ] Task 110.115: Update the repair workflow (REQ-008) in `general_repair_instructions.md`, `general_repair_svg_instructions.md`, `general/prompts/repair.py`, `.opencode/skill/repair/SKILL.md` and `.opencode/agent/doc-repairer.md`; regenerate the harness bundle.
- [ ] Task 110.120: Tests for ACC-004, ACC-005 and ACC-008.

#### Phase 120: Schemas, Documentation and Gate

- [ ] Task 120.100: Regenerate the JSON schemas and the packaged copies (`specmgr schema`); check ACC-007.
- [ ] Task 120.110: Update the docs that mention the schema version: AGENTS.md (including the feature frontmatter text "`version` (semver, starts at `1.0.0`)"), the docstrings of `models/md/frontmatter.py`, `models/md/_util.py` (and its comment that cites DEC 832cd6c1), the `<Type>Frontmatter` classes, `qa/models/v2/parser.py:23`, `svg/tools/create_svg.py:22`, the feat templates/examples where they mention it; add the BREAKING entry to `CHANGELOG.md` `[Unreleased]`; regenerate `docs/api/` and `docs/GENERATED.md`.
- [ ] Task 120.120: Run `specmgr lint --all`, the full test suite, ruff, vulture and the coverage gate.

## Progress

### Current Status

**As of 2026-12-13**: Planning. The plan was refined after a `feat-refiner` review; nothing is implemented.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-13 20:32:17.000Z - Plan refined

All findings of the `feat-refiner` review were applied: the constant removal and every importer move into Phase 100 (new Task 100.115, former Task 110.110 dropped); the repository data, packaged uc/qa templates/examples and test fixtures are repaired in Phase 100 (new Task 100.135); svg's write override moves to `frontmatter_text()` and its token to a new `_util.py`; the repair workflow gets a `version` exception (REQ-008, new Task 110.115); new REQ-008/REQ-009 and ACC-006 to ACC-011; ACC-002 names the real failure results, language variants and the list/drift tools; the 300-character cap, `whitelist.py`, CHANGELOG, `docs/api/`, AGENTS.md and the DEC references (bc5e18ad, bbf412a7) are covered; the schemas get a `const`; the Blocks entry moved to Design Notes; the base-class case is decided.

#### 2026-12-13 19:51:24.000Z - Created

The feature was created from GitHub issue #307.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-13 20:32:17.000Z - Plan refinement choices

The base class keeps `SCHEMA_VERSION = "1.0.0"` and each subclass redeclares `version`; the constants are removed in Phase 100 together with every importer (no deprecated aliases, because an explicit `1.0.0` would fail for uc/qa); the schemas carry `const` as well as `default`; this repository's own docs and fixtures are repaired by hand in the same PR; for svg, a `version`-only defect is fixed by hand in the block instead of with `adopt_svg`, so `status` and `classification` are kept.

#### 2026-12-13 19:51:24.000Z - Derive the version, strict read, override on write, no migration

The maintainer decided: the per-type version is derived from `SCHEMA_COMMENT_VERSION`; a wrong version is an error on read with a meaningful message; on write SpecMgr only makes sure that it writes the correct version; `mdformat` keeps the version as it is; existing docs are not migrated, an agent repairs them by hand with the help of the error message.

### Related PRs / Commits

- None yet.
