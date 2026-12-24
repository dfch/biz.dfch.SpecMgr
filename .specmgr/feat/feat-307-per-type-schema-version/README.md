---
classification: null
created: '2026-12-13T20:51:53.518+01:00'
id: feat-307-per-type-schema-version
status: done
type: feat
updated: '2026-12-24T21:27:22.557+01:00'
version: 1.0.0
---

# Feature: Per-Type Frontmatter Schema Version

## Plan

### Overview

The frontmatter `version` of a specmgr doc is the schema version of its doc type, not a revision of the doc. Today it is one global constant (`CURRENT_SCHEMA_VERSION = "1.0.0"`, `models/md/_util.py`), and `validate_schema_version()` checks only the format and the major component `1`. Agents that edit a doc by hand often change the value (for example `1.0.0` to `1.0.1`), and SpecMgr accepts it. UC and QA use the v2 models (`SCHEMA_COMMENT_VERSION = "v2"`), but their docs and generated schemas say `1.0.0`.

This feature derives a schema version per doc type from its `SCHEMA_COMMENT_VERSION`, rejects a doc on read whose `version` is different, blank, not a string or missing, with an actionable error message, and always writes the correct value. This is a BREAKING change for three kinds of docs: UC and QA docs that carry `1.0.0`, docs of any v1 type with a hand-changed `1.x.y` other than `1.0.0`, and docs of any type without a `version` key. GitHub issue #307.

### Requirements

- REQ-001: Each of the 15 doc types has a schema version derived from its `SCHEMA_COMMENT_VERSION` (`"vN"` gives `N.0.0`), exposed as `SCHEMA_VERSION` (ClassVar) on its `<Type>Frontmatter`, which redeclares its `version` field with `SCHEMA_VERSION` as the default. The plain `MarkdownFrontmatter` base class keeps `SCHEMA_VERSION = "1.0.0"`.
- REQ-002: On read, a doc (EN or language variant) whose frontmatter `version` is not exactly the `SCHEMA_VERSION` of its doc type fails validation; this includes a blank `version:` (YAML null) and a value that is not a string, which get the same message as a wrong value, not pydantic's generic type error. On read, every domain's `_stringify_metadata` turns a YAML scalar such as `version: 2` into the string `'2'` (a wrong value), so only a blank reaches the non-string branch there; the other non-string values are exercised at model level (Phase 150, D3). A doc without a `version` key fails validation too: `version` is mandatory in every frontmatter that is read. Only the write path (an object built by a SpecMgr tool) takes `SCHEMA_VERSION` as the default.
- REQ-003: The error message of REQ-002 names the doc type and, for a present key, the line (both from the existing enrichment prefix), the expected value, the value found (formatted with `!r`, so a value with line breaks stays on one line), says that `version` is the schema version of the doc type and not a doc revision, and tells the reader to fix only this line by hand (change nothing else). The validator's own text does not repeat the doc type and puts the expected value and the fix instruction first and the found value last. Only `validate(full=True)` and `parse_<type>` carry this error through the 300-character cap of `ValidateResult.errors[].message`; there the cap may cut only the tail (the found value and pydantic's `input_value` echo), never the expected value or the fix instruction, for any found value; for a found value of up to 10 characters, the found value in the validator text survives too (only the echo may be cut). Every other channel (`get_<type>`, `update`/`edit`/`set_status`/`set_classification`, the `list_<type>` row, `specmgr lint`) carries the message uncapped. For a missing key, the error is an error of the field `version` too (Phase 130, I1): the message names the doc type, the frontmatter block and `field 'version'` (no line: the key has none), the expected value, says that `version` is mandatory and is the schema version of the doc type, and tells the reader to add `version: '<expected>'` by hand and change nothing else; it does not mask the other field errors of the same frontmatter. For a frontmatter that is missing or empty (no key at all), the message tells the reader to add a `---` delimited frontmatter block holding `version: '<expected>'` (Phase 130, G1).
- REQ-004: On write, SpecMgr always writes the `SCHEMA_VERSION` of the doc type, independent of the value in the frontmatter object (defence in depth: a validated object already holds it). For svg the override is in `frontmatter_text()`.
- REQ-005: `mdformat` keeps the `version` as it is and only formats (regression guard; the tool does not build a frontmatter model today).
- REQ-006: `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` and `validate_schema_version()` are removed; no create tool, `adopt_svg` or `svg/tools/_content.py` passes `version` explicitly.
- REQ-007: The generated JSON schemas carry the per-type value for `version` as `default` and as `const`, and list `version` in `required`; their `$comment` values do not change.
- REQ-008: Every workflow text that tells the agent to keep the frontmatter byte-for-byte names one exception: setting the `version:` line to the expected value, or adding it when it is missing. These texts are the repair workflow (the `repair` prompt and its data, the `repair` skill, the `doc-repairer` agent, the `/repair` command, the AGENTS.md `general/` bullet's description of the `repair` prompt) and the domain recovery flows of `update_req` (legacy `## Level`) and `update_prb` (old-shape PRB). The update prompts that have no general `ParseFailureResult` step (those of dec, feat, gol, qa, rsk, set, sop, sysrs, tsk, txt, uc and vcr, and, after their defect-specific recovery flows, req and prb; svg routes every block defect in its own step) gain a step that sends a `ParseFailureResult` to the `repair` prompt, because a missing `version` key or a hand-changed `1.x.y` breaks a doc of any type. The req and prb recovery flows are entered on an error of the field `version` too (`field 'version'`): the frontmatter is parsed before the body, so a doc with both the legacy body defect and a wrong or missing `version` reports only the `version` error first, and the flow continues with the body defect that `validate` reports after the `version:` fix (Phase 160, E1/G1). For svg, a `version`-only defect (wrong, blank, not a string or missing; recognized by an error of the field `version`, `field 'version'` in the message, the missing-key message included; a `'version'` only in pydantic's `input_value` echo of the whole frontmatter after another field's error does not count, Phase 130 E1) is fixed by hand in the block, not with `adopt_svg`: only the `version:` line is set or added, so `status` and `classification` are kept. Every svg text that routes a frontmatter-block or frontmatter-field error to `adopt_svg` or forbids a hand edit of the block names this one exception: the svg rulebook, the svg update prompt data, the `specmgr-svg` skill, the `/repair` command, the svg repair data, the svg routes of the `repair` skill and the `doc-repairer` agent, the `repair` prompt's description and its `_TYPE_ROUTES` comment, and the AGENTS.md svg bullet.
- REQ-009: In the same PR, every doc, packaged template/example, test fixture and `evals/agent-test` plan and fixture in this repository carries the per-type version, so `specmgr lint --all`, the pinned fixture tests and the agent acceptance test stay green.

### Acceptance Criteria

- [x] ACC-001: For each of the 15 doc types, `SCHEMA_VERSION` equals the value derived from its `SCHEMA_COMMENT_VERSION` (uc and qa `2.0.0`, all others `1.0.0`), and the `version` default equals it; `schema_version_from_token()` returns `N.0.0` for `v1`/`v2`/`v10` and raises for malformed tokens (`""`, `"1"`, `"v"`, `"v0"`, `"v00"`, `"v01"`, `"v1.0"`, `"V2"`, `"v-1"`), tested directly, not by reloading a module.
- [x] ACC-002: For each doc type, on the EN path and on a language variant path, a doc with a wrong `version` (for example `1.0.1`; `2.0.0` for a v1 type; `1.0.0` for uc/qa) gives `valid=False` from `validate(type=…, full=True)`, a `ValidateResult` from `parse_<type>`, a `ParseFailureResult` from `get_<type>` and from `update`/`edit`/`set_status`/`set_classification` (nothing written), exit 1 from `specmgr lint`, a failed row counted in `error_count` from `list_<type>` (for feat: the tier-1 row of the dirty stage, byte-identical to `get_feat`), `parseable=False` from `list_languages`, and an `unparseable` finding from `check_translation_drift`. A doc with a blank `version:` or a YAML `version: 2` (read as the wrong string `'2'`) and a doc without a `version` key give the same results on every channel; a frontmatter object built by a SpecMgr write tool without a `version` keyword still takes the `SCHEMA_VERSION` of its type.
- [x] ACC-003: The error message has all parts of REQ-003. A test pins the capped worst case (`sysrs` through `parse_sysrs` and `validate(type="sysrs", full=True)`): with a 5-character and a 10-character found value, everything up to and including the found value in the validator text survives the cap; with a 200-character found value and with a found value that contains a line break, the expected value and the fix instruction survive the cap. The same test checks that `get_sysrs` and `update`/`set_classification` (`ParseFailureResult.error`, uncapped) carry the full message, and that the missing-key message is complete on all of these channels. The file path is in the result wherever the tool knows the path (every `ParseFailureResult`; `ValidateResult` has no path field, Phase 130 G4).
- [x] ACC-004: A doc written by any SpecMgr write tool, on the EN path and on a variant path, has `version` equal to the `SCHEMA_VERSION` of its type; the frontmatter returned by `create_<type>` equals the one on disk (uc and qa `2.0.0`).
- [x] ACC-005: `mdformat` on a doc with a wrong `version` leaves the value unchanged.
- [x] ACC-006: No module in `src/` or `tests/` references `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` or `validate_schema_version`, and no create tool, `adopt_svg` or `svg/tools/_content.py` passes a `version` keyword (AST test).
- [x] ACC-007: The regenerated `docs/<type>_schema.json` and the packaged copies are in sync; `version` has `default` and `const` equal to `SCHEMA_VERSION` (uc and qa `2.0.0`) and is in `required`, and no existing `required` entry is dropped (svg's `SvgFrontmatter.required` is `["id", "version"]`, the other 14 are `["version"]`); `$comment` values are unchanged; the schema marker tests stay green.
- [x] ACC-008: Every site of REQ-008 (the repair prompt (including its description and `_TYPE_ROUTES` comment) and its data, the svg repair data, the `repair` skill and the `doc-repairer` agent (the generic byte-for-byte texts and their svg routes), the `/repair` command, the AGENTS.md `general/` bullet's `repair` text, `req_update_instructions.md`, `prb_update_instructions.md`, the `<type>_update_instructions.md` of dec, feat, gol, qa, rsk, set, sop, sysrs, tsk, txt, uc and vcr, `svg_rules.md`, `svg_update_instructions.md`, the `specmgr-svg` skill, the AGENTS.md svg bullet) names the `version` exception (set or add the `version:` line), the svg hand-fix (including the missing-key case, which is not routed to `adopt_svg`) or the `repair` step of REQ-008; the harness bundle and `docs/MCP.md` are regenerated and in sync.
- [x] ACC-009: `specmgr lint --all` passes on this repository; the parse-perf corpus hash and goldens are re-pinned under the DEC of Task 100.100; deliberately broken fixtures (in `tests/` and in `evals/agent-test/plans/fixtures/parse-failure/`) still fail for their intended reason; the uc/qa assertions of `evals/agent-test/plans/uc.toml` (lines 188, 409), `qa.toml` (lines 207, 428) and `i18n.toml` (line 170, the `create_uc` German variant, and line 303, the `create_qa` German variant) expect `2.0.0`.
- [x] ACC-010: The DEC of Task 100.100 is accepted and amends only DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29; DEC bc5e18ad, DEC 3c744957-494c-4afe-8490-f28c867357d7 and DEC e369ee2e-3353-4f92-991c-6367d76d832e each get one Updates entry that only points to the new DEC (no change to their decision text); DEC bbf412a7-965e-4435-8669-c338407d73b7 is unchanged (cited as background only); AGENTS.md describes `version` as the schema version of the doc type; the `CHANGELOG.md` `[Unreleased]` BREAKING entry names all three broken cases of the Overview (uc/qa `1.0.0`, a v1 `1.x.y` other than `1.0.0`, a missing key); `docs/api/`, `docs/GENERATED.md` and `docs/MCP.md` are regenerated.
- [x] ACC-011: The full test suite, ruff, vulture and the coverage gate pass.

### Scope

#### Included

- Per-type `SCHEMA_VERSION` for the 15 doc types (dec, feat, gol, prb, qa, req, rsk, set, sop, svg, sysrs, tsk, txt, uc, vcr), on the EN path and on language variants.
- The strict version check on read (wrong, blank, non-string and missing `version`) and its two error messages.
- The version override in the 14 `write_<type>_file()` functions and in svg's `frontmatter_text()`.
- The create tools, `adopt_svg`, `svg/tools/_content.py`, `models/md/__init__.py`, `whitelist.py`.
- The repair workflow texts, the req/prb recovery flows, the uc/qa update prompts, the svg texts of REQ-008 and the regenerated harness bundle.
- The hand repair of this repository's docs, packaged templates/examples, test fixtures and `evals/agent-test` plans and fixtures, with the re-pinned parse-perf corpus and goldens.
- The generated JSON schemas, `docs/api/`, `docs/GENERATED.md`, `docs/MCP.md`, AGENTS.md, `CHANGELOG.md`, the tests.
- A DEC for the per-type schema version, and one pointer-only Updates entry each on DEC bc5e18ad, DEC 3c744957 and DEC e369ee2e.

#### Explicitly Out Of Scope

- Migration of docs outside this repository (no migration tool). With the error message, an agent or a person repairs an incorrect `version` by hand. In consumer projects, UC and QA docs with `1.0.0`, v1 docs with a hand-changed `1.x.y`, and docs without a `version` key fail after this change until they are repaired.
- Parser dispatch by version: one model per doc type stays. The legacy `uc/models/v1/` (`UseCaseFrontmatter(BaseModel)`, not a `MarkdownFrontmatter`) is not one of the 15 and does not change.
- Any change to `mdformat`.

### Dependencies

#### Depends On

- None.

#### Blocks

- None.

### Design Notes

- Helper in `models/md/_util.py`: `schema_version_from_token(token: str) -> str` accepts only `^v[1-9][0-9]*$` (a major of at least 1, no leading zero; Phase 140, I2) and returns `N.0.0`; any other token raises `ValueError`. Each frontmatter module calls it once at class definition, so a malformed token fails at import; ACC-001 tests the function directly.
- svg keeps its `SCHEMA_COMMENT_VERSION` in `svg/models/v1/document.py`, which imports `.frontmatter`. To avoid an import cycle, move the token into a new `svg/models/v1/_util.py` (like the other 14 domains), import it in `document.py`, and keep the re-export in `svg/models/v1/__init__.py` (line 45, now from `._util`), because `commands/schema.py:75` and `tests/svg/tools/test_parse_and_packaged.py:31` import it from the package.
- Base class: only `tests/models/md/test_frontmatter.py` creates a `MarkdownFrontmatter` directly. The base keeps `SCHEMA_VERSION: ClassVar[str] = "1.0.0"`, and its single `field_validator("version", mode="before")` compares the raw input with `cls.SCHEMA_VERSION` before pydantic's `str` check, so a blank (`None`) or non-string value gets the version message of REQ-003, not "Input should be a valid string". A ClassVar on a subclass does not change the base field's default, so each `<Type>Frontmatter` redeclares `version: str = SCHEMA_VERSION`. If the validator is renamed or moved, update `whitelist.py` (it lists `_._validate_version`).
- The error is raised as a `ValueError` in the validator, so the existing enrichment in `models/md/_frontmatter_parse.py` adds the doc type, field and line. Measured on the current code, `validate(type="sysrs", full=True)` with a wrong `version` gives 284 characters (sysrs is the worst of the 15 types), 203 of them fixed overhead around the validator text: the pydantic header (`1 validation error for SysrsFrontmatter` and the field), the enrichment and `wrap_tool_errors` prefix, and the suffix `[type=…, input_value='…', input_type=str]`, which echoes the found value a second time; `parse_sysrs` adds 3 characters; there is no pydantic documentation footer on the `ValidateResult` channel. The cap applies only there: `get_<type>`, `update`/`edit`/`set_status`/`set_classification` (a frontmatter failure on load returns the uncapped `ParseFailureResult`, `update.py:1221-1227`, `set_classification.py:717-725`; their capped `ValidateResult` wraps only the submitted body), the `list_<type>` row and `specmgr lint` carry the full message. So the validator text leaves out the doc type (the prefix names it) and puts the expected value and the fix first and the found value (`!r`) last, so the cap can cut only the tail; the whole message need not survive. Draft for a wrong value (105 characters for a 5-character found value, about 311 on `parse_sysrs`, so the cap cuts only part of the `input_value` echo): `must be '2.0.0', the type's schema version, not a doc revision; fix only this line by hand. Found '1.0.1'`. Draft for a missing key (108 characters, superseded): `mandatory: add version: '2.0.0' ...`; the implemented text starts with `version is mandatory: add version: '<expected>' ...` (Decisions Made, Phase 100), and Phase 130 added a separate text for a missing or empty frontmatter, `version is mandatory and the frontmatter is missing or empty: add a '---' delimited frontmatter block holding version: '<expected>' (the type's schema version) at the top by hand`. The exact wording is pinned by the ACC-003 test and the model tests.
- `list_<type>` has no warnings: a doc that fails to parse is a failed row (marker `title`/`status`, `error`, `path`) counted in `error_count`. For feat the dirty stage runs the same `parse_frontmatter`, so the row is tier-1, byte-identical to `get_feat`. `update`/`edit`/`set_status`/`set_classification` return the non-raising `ParseFailureResult` (DEC 519d1206-4d2a-4500-9046-6db635209996 chain); nothing is written.
- Write override: `frontmatter_.model_dump() | {"version": type(frontmatter_).SCHEMA_VERSION}` in each of the 14 markdown `write_<type>_file()` functions. svg's `write_svg_file(path, text)` takes finished text; the block is serialized in `svg/tools/_write.frontmatter_text()` (`model_dump()`, line 106), so the override goes there (`type(frontmatter_).SCHEMA_VERSION`, the idiom of the 14 markdown writers). `compose_document` compared only the parsed-back `id` before feat-307; since Phase 130 (D3) it asserts that the parsed-back frontmatter's `model_dump()` equals that of `frontmatter_` with the overridden `version`, so the whole written block is checked. The override is defence in depth: a validated object always holds `SCHEMA_VERSION`; today only `model_copy(update=...)` in `svg/tools/adopt_svg.py:291` builds an object without validation, and it updates only `updated`. The ACC-004 tests check the outcome and do not depend on the override.
- The constants are removed together with every importer in Phase 100 (Task 100.110 and Task 100.115), because `create_uc`/`create_qa` would fail the strict check with an explicit `version="1.0.0"`, and any remaining import would fail. Sites: `models/md/__init__.py` (re-export and `__all__`), `models/md/frontmatter.py`, the 15 `create_<type>.py` tools (13 with two sites each, the EN path and `_create_variant`; `create_feat` one site; `svg/tools/create_svg.py:146` one site), `svg/tools/adopt_svg.py:196`, `svg/tools/_content.py:148,376` (line 376 is the `validate` placeholder), and the test files that import them.
- Missing key: pydantic does not validate a default, so a field validator never sees a missing `version`, and a required field (no default) would force every write path to pass `version` again (against REQ-006). Every read goes through one call, `frontmatter_cls.model_validate(metadata)` in `models/md/_frontmatter_parse.parse_frontmatter` (line 327; the 15 domain parsers, svg's block, `validate`, the `DocCache` and feat's dirty stage all use it). So `parse_frontmatter` passes a validation context (for example `context={"read": True}`), and a `model_validator(mode="before")` on `MarkdownFrontmatter` acts when that context is set and `version` is not in the data. Keyword construction on the write path has no context and keeps the default. Phase 100 raised a model-level `ValueError` there (empty `loc`: the enrichment named only "`<type>` frontmatter block", and the error masked every other field error). Since Phase 130 (I1) the model validator does not raise: it puts a private marker (`_AbsentVersion`, `repr` `<no version key>`; one instance for a frontmatter with keys, one for a missing or empty frontmatter) under `version`, and the `mode="before"` field validator `_validate_version` rejects it with the missing-key (or the missing-block) message. So the error has `loc=('version',)`, the enrichment names `field 'version'` (no line: `_field_line` finds no `version:` key, and since Phase 130 it finds no line at all when the text has no frontmatter block, so a body line that starts with `version:` is never named), pydantic reports the other field errors in the same pass, and the marker never reaches a model, `model_dump` or a JSON schema. The svg routing of REQ-008 keys on `field 'version'`. The `input_value` echo is the marker's `repr` and comes last, so the cap cuts it first. UC v1's `UseCaseFrontmatter` is not a `MarkdownFrontmatter` and ignores the context. Add the validator to `whitelist.py` if vulture reports it.
- JSON schema: set `json_schema_extra={"const": SCHEMA_VERSION}` on each redeclared `version` field, and add `version` to the schema's `required` list through a callable `json_schema_extra` in the class's `model_config` that appends `version` to the generated list (creating it when absent). A dict would not do: pydantic applies a dict with `json_schema.update(extra)`, which replaces the generated `required`, and svg's `SvgFrontmatter` already has `required: ["id"]` (its `id` has no default), so a dict `{"required": ["version"]}` would silently drop `id`. ACC-007 pins svg's `["id", "version"]`. With `const` and `required`, a consumer project (for example SpecVwr) can check presence and value from the schema alone.
- Repair workflow sites: `general/data/general_repair_instructions.md:77`, `general/prompts/repair.py:52,125` (line 125 is the prompt description, which `specmgr mcp-docs` copies into `docs/MCP.md:1843,2035`), AGENTS.md `general/` bullet (lines 1289-1291, "preserving the frontmatter `id`/`created`/`status`/`version` byte-for-byte"), `.opencode/skill/repair/SKILL.md:70`, `.opencode/agent/doc-repairer.md:113`, `.opencode/command/repair.md:23`, `general/data/general_repair_svg_instructions.md` (it says "NEVER write or edit the block by hand" and states the fresh block has version `1.0.0`). Domain recovery flows that keep the frontmatter byte-for-byte: `req/data/req_update_instructions.md:30-32` (legacy `## Level`, #273) and `prb/data/prb_update_instructions.md:56-57` (old-shape PRB); without the exception a doc with both that defect and a wrong `version` never reaches a green `validate` loop, because the frontmatter error comes first. The update instructions of dec, feat, gol, qa, rsk, set, sop, sysrs, tsk, txt, uc and vcr (`<type>/data/<type>_update_instructions.md`) have no `ParseFailureResult` step (req and prb have only their defect-specific recovery flows, and svg routes block defects in its own step); every `1.0.0` UC/QA doc of a consumer project returns one, and so does a doc of any type without a `version` key or with a hand-changed `1.x.y`, so all 12 gain a step that sends it to the `repair` prompt, and req and prb gain the same step after their recovery flows (Phase 160, G1). The req/prb recovery flows' trigger also names `field 'version'`, since the frontmatter error hides the body defect until the `version:` line is fixed (Phase 160, E1). svg sites that route a frontmatter-field error to `adopt_svg`, forbid a hand edit or keep the block byte-for-byte: the svg step of `.opencode/agent/doc-repairer.md:84-106` (`:89` byte-for-byte, `:94` "NEVER write or edit the block by hand", `:99` the fresh block's version `1.0.0`, `:106` "leave the block byte-for-byte unchanged"), the svg step of `.opencode/skill/repair/SKILL.md:45-60` (`:52` "do not write or edit the block by hand", `:60` byte-for-byte), `general/prompts/repair.py:132` (the prompt description, "never by writing a block by hand", copied into `docs/MCP.md`) and its `_TYPE_ROUTES` comment at `repair.py:95-97`, `svg/data/svg_rules.md:460`, `svg/data/svg_update_instructions.md:16-25` (any error that names "a frontmatter field" goes to `adopt_svg`, which drops `status`/`classification`), `.opencode/skill/specmgr-svg/SKILL.md:31`, `.opencode/command/repair.md:23`, the AGENTS.md svg bullet ("routes a missing or invalid block to `adopt_svg` … never a hand edit"). For svg, a `version`-only defect is the one case where the block is edited by hand (only the `version:` line is set or added); every other block defect still goes to `adopt_svg`. The routing in `svg_update_instructions.md` and `svg_rules.md` must check for this exception before its "names the block or a frontmatter field" rule, because a `version` error names a frontmatter field too; the trigger is `field 'version'` (Phase 130 E1), never a `'version'` in the `input_value` echo of another field's error.
- Data to repair by hand in this PR: the 4 packaged uc/qa templates and examples (`uc/data/uc_template.md`, `uc_example.md`, `qa/data/qa_template.md`, `qa_example.md`); the 5 QA docs under `docs/qa/en/`; `tests/fixtures/parse-perf/` (8 uc/qa docs; its bytes are pinned by `tests/test_parse_perf_corpus.py` and its goldens by `tests/test_parse_perf_golden.py`, re-recorded only by a recorded decision, the DEC of Task 100.100); `tests/fixtures/uc-diagrams/package/*` (4 files); `tests/fixtures/reference-graphs/wide/uc-u001.md`; the uc/qa test modules with inline docs at `1.0.0`; `evals/agent-test/plans/uc.toml:188,409`, `qa.toml:207,428` and `i18n.toml:170,303` (the `create_uc` and `create_qa` German variants) (assertions `version equals '1.0.0'` on what `create_uc`/`create_qa` return) and the deliberately broken `evals/agent-test/plans/fixtures/parse-failure/{uc,qa}/*.md` (they must keep failing on their body defect, not on the frontmatter). Today every domain doc and fixture under `docs/`, `.specmgr/feat/`, `tests/fixtures/` and `evals/agent-test/plans/fixtures/` has a `version` key (the eval fixtures without one are not specmgr docs: `README.md`, `non-canonical.md` and the two block-free SVGs to adopt), so the missing-key repair is expected to find only inline test docs, if any. Any golden that renders the frontmatter (for example the uc-diagram goldens) is re-recorded if it changes. Deliberately broken fixtures (for example `tests/fixtures/uc-diagrams/package/broken.md`) get the correct `version` too, so they keep failing for their intended body reason, since the frontmatter is parsed before the body. The test inventory is grep-driven, not a description: today 72 test modules contain an inline `version: 1.0.0` (about 12 of them uc/qa) and 44 contain a `"1.0.0"`/`'1.0.0'` literal (for example assertions on what `create_uc`/`create_qa` return); Task 100.135 runs `git grep -nE "version: ?['\"]?1\.0\.0|['\"]1\.0\.0['\"]" -- tests evals` and checks every uc/qa hit, and finds the inline test docs of any type without a `version` key by running the suite after Task 100.120 (a grep cannot find an absent key).
- Existing version tests that depend on the old "any `1.x.x`" rule: `test_version_accepts_matching_major_with_different_minor_patch` in `tests/<d>/models/vN/test_frontmatter.py` of 14 domains (asserts `1.4.2` is accepted; uc through `CURRENT_SCHEMA_VERSION` at `tests/uc/models/v2/test_frontmatter.py:98-103`), `tests/qa/models/v2/test_frontmatter.py:67` (asserts `2.0.0` is rejected, which becomes the correct value), `tests/models/md/test_frontmatter.py:56-71` (arithmetic on `SCHEMA_MAJOR_VERSION`), and `test_version_defaults_to_current_schema_version` in `tests/models/md/test_frontmatter.py` (imports the removed constants) and its 15 per-domain copies (for example `tests/req/models/v1/test_frontmatter.py:47`; the uc and qa copies assert `1.0.0`). They are rewritten to the exact-match rule (Task 100.137).
- Pre-commit hooks: changes to `models/md/*.py` and any `*/models/vN/frontmatter.py` trigger the `specmgr-schema` hook, the 15 `specmgr-schema-<type>-package` hooks (`.pre-commit-config.yaml:113-328`) and `specmgr-docs`; changes under `.opencode/{agent,command,skill}/` trigger `specmgr-harness-bundle`; any `src/**/*.py` change triggers `specmgr-mcp-docs` (`.pre-commit-config.yaml:79-94`, and the CI parity step), which fails when a tool/prompt/resource description changes without `docs/MCP.md` being regenerated (Task 110.115 edits the `repair` prompt description). Every phase regenerates what its own changes touch before its commit (Task 100.150, Task 110.115, Task 120.110), so no phase-end commit is blocked.
- About 0.25 us for the check against about 5.6 ms for a full `parse_req`: no measurable cost.
- Consumer note: a repository check of the frontmatter version per doc type in consumer projects (for example SpecVwr) can use the `const` of REQ-007; it is tracked there, not here.

### Related Decisions

- DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29 (the current single-constant schema version rule of `models/md/`; amended by the DEC of Task 100.100, and gets one Updates entry that points to it, following the precedent of DEC 38efdb66's "Item 1 refined by DEC 9abe91e7").
- DEC 3c744957-494c-4afe-8490-f28c867357d7 (the parse-perf render cache; its corpus and goldens are re-pinned under the DEC of Task 100.100, and it gets one Updates entry that points to it, following the feat-288 precedent of recording a golden change there).
- DEC bbf412a7-965e-4435-8669-c338407d73b7 (background only: it introduced `version` for the former ADR frontmatter, and its point that each doc carries the schema version it was written with, enabling future migrations, still holds and is not amended; feat-307 makes the value exact and per type, which a future migration tool needs).
- DEC 832cd6c1-ef8a-4bfc-990e-a610823f61ae (generic heading-mapped markdown-to-Pydantic parsing; cited by the `models/md/_util.py` comment, which is corrected to cite bc5e18ad).
- DEC e369ee2e-3353-4f92-991c-6367d76d832e (the `.specmgr/feat/` convention; its line 91 defines the feat frontmatter `version` as "semver, starts at `1.0.0`", which reads as a revision that gets bumped; its decision text is not changed, and it gets one Updates entry that only points to the new DEC, like DEC bc5e18ad).
- DEC 519d1206-4d2a-4500-9046-6db635209996 (the non-raising structured-result chain: `ParseFailureResult` and `ValidateResult` on the failure paths of ACC-002).

### Task List

#### Phase 100: Per-Type Schema Version, Read Check and Repository Data

- [x] Task 100.100: Write a narrow DEC that amends only DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29: `version` is the per-type schema version derived from `SCHEMA_COMMENT_VERSION`, must match exactly and be present on read, is always written correctly by SpecMgr (default and override on the write path), is published as `const` and `required` in the schemas, and is not migrated automatically (hand repair; no migration tool in scope). It is also the recorded decision for the re-pinned parse-perf corpus and goldens, accepted before Task 100.135 re-records them. Implementation details (error message wording, the repair-workflow exception, the svg hand-fix) stay in this plan. Add one Updates entry each to DEC bc5e18ad, DEC 3c744957-494c-4afe-8490-f28c867357d7 and DEC e369ee2e-3353-4f92-991c-6367d76d832e (whose "`version` (semver, starts at `1.0.0`)" wording the new DEC clarifies) that only points to the new DEC (their decision text does not change). DEC bbf412a7-965e-4435-8669-c338407d73b7 is cited as background only and is not changed.
- [x] Task 100.110: Add `schema_version_from_token()`; move svg's `SCHEMA_COMMENT_VERSION` into `svg/models/v1/_util.py`, imported by `document.py` and re-exported from `svg/models/v1/__init__.py`; remove `CURRENT_SCHEMA_VERSION`/`SCHEMA_MAJOR_VERSION`/`validate_schema_version()` and their imports in `models/md/__init__.py`, `models/md/frontmatter.py` and the tests.
- [x] Task 100.115: Remove the explicit `version=` from the 15 create tools (13 with the EN path and `_create_variant`, `create_feat`, `svg/tools/create_svg.py:146`), `adopt_svg` and `svg/tools/_content.py` (both sites).
- [x] Task 100.120: Add `SCHEMA_VERSION` and the redeclared `version` field (default and `const`) to the 15 `<Type>Frontmatter` classes; give the base class `SCHEMA_VERSION = "1.0.0"`; make the base validator a `mode="before"` validator that compares with `cls.SCHEMA_VERSION`; add the read-context missing-key `model_validator` to the base and pass the context from `parse_frontmatter`; add `version` to each schema's `required` with a callable `json_schema_extra` that appends to the generated list (svg keeps `id`); update `whitelist.py` if a validator name changes or vulture reports the new one.
- [x] Task 100.130: Write the two error messages of REQ-003 (wrong/blank/non-string value and missing key; no doc type, expected value and fix first, found value `!r` last); pin ACC-003 in a test (capped: `parse_sysrs` and `validate(full=True)` with a 5-, a 10- and a 200-character found value and one with a line break; uncapped: the full message in the `ParseFailureResult` of `get_sysrs` and `update`/`set_classification`), and verify that the tool wrappers add the path.
- [x] Task 100.135: Repair this repository's data by hand: add `version` to every doc, packaged template/example, test fixture and inline test doc of any doc type whose frontmatter has no `version` key (except the tests that assert the missing-key error); the 4 packaged uc/qa templates and examples, the 5 QA docs under `docs/qa/en/`, the uc/qa test fixtures (deliberately broken ones included, so they keep failing for their intended reason), the uc/qa assertions and broken fixtures of `evals/agent-test/plans/`, and the inline test docs and `"1.0.0"` literals found by the `git grep` of the Design Notes (`-- tests evals`); re-pin the parse-perf corpus hash and goldens and any other affected golden; run `specmgr lint --all`.
- [x] Task 100.137: Rewrite the existing version tests to the exact-match rule: `test_version_accepts_matching_major_with_different_minor_patch` in the 14 domain `test_frontmatter.py` modules and its uc counterpart (`tests/uc/models/v2/test_frontmatter.py:98-103`), `tests/qa/models/v2/test_frontmatter.py:67`, `tests/models/md/test_frontmatter.py:56-71`, and `test_version_defaults_to_current_schema_version` in `tests/models/md/test_frontmatter.py` and its 15 per-domain copies (now: the default equals the type's `SCHEMA_VERSION`).
- [x] Task 100.140: Tests per doc type for ACC-001 to ACC-003 and ACC-006, on EN and variant paths, including `list_<type>`, `list_languages`, `check_translation_drift` and the blank, non-string and missing-`version`-key cases of ACC-002.
- [x] Task 100.150: Regenerate the JSON schemas and their packaged copies (`specmgr schema`), `docs/api/` and `docs/GENERATED.md` (`specmgr docs`) for the Phase 100 model and docstring changes, so the phase-end commit passes the pre-commit hooks.

#### Phase 110: Write Override and Repair Workflow

- [x] Task 110.100: Override `version` in the 14 markdown `write_<type>_file()` functions and in svg's `frontmatter_text()`, keeping the `compose_document` assertion consistent.
- [x] Task 110.115: Update every site of REQ-008: `general_repair_instructions.md`, `general_repair_svg_instructions.md`, `general/prompts/repair.py` (the byte-for-byte text, the description and the `_TYPE_ROUTES` comment), `.opencode/skill/repair/SKILL.md` and `.opencode/agent/doc-repairer.md` (the generic byte-for-byte text and the svg step), `.opencode/command/repair.md`, `req_update_instructions.md`, `prb_update_instructions.md`, the update instructions of dec, feat, gol, qa, rsk, set, sop, sysrs, tsk, txt, uc and vcr (new `repair` step), `svg_rules.md`, `svg_update_instructions.md` (the `version` exception, missing key included, checked before the `adopt_svg` routing), `.opencode/skill/specmgr-svg/SKILL.md`; regenerate the harness bundle, `docs/MCP.md` (`specmgr mcp-docs`, for the changed `repair` prompt description) and, if a docstring changed, `docs/api/`.
- [x] Task 110.120: Tests for ACC-004, ACC-005 and ACC-008.

#### Phase 120: Schemas, Documentation and Gate

- [x] Task 120.100: Check ACC-007 on the schemas regenerated in Task 100.150 (and again after Task 120.110).
- [x] Task 120.110: Update the docs that mention the schema version: AGENTS.md (including the feature frontmatter text "`version` (semver, starts at `1.0.0`)", the svg bullet's "never a hand edit" text and the `general/` bullet's `repair` text of REQ-008), the docstrings of `models/md/frontmatter.py`, `models/md/_util.py` (and its comment that cites DEC 832cd6c1), the `<Type>Frontmatter` classes, `qa/models/v2/parser.py:23`, `svg/tools/create_svg.py:22`, the feat templates/examples where they mention it; add the BREAKING entry to `CHANGELOG.md` `[Unreleased]` (naming the three broken cases of the Overview); regenerate the JSON schemas, `docs/api/`, `docs/GENERATED.md` and `docs/MCP.md` for the changed docstrings.
- [x] Task 120.120: Run `specmgr lint --all`, the full test suite, ruff, vulture and the coverage gate.

#### Phase 130: Post-Implementation Review Fixes

- [x] Task 130.100: I1: report a missing `version` key as an error of the field `version`: the read-context `model_validator` puts a private marker under the missing key, which `_validate_version` (`mode="before"`) rejects with the missing-key message, so the error has `loc=('version',)` and pydantic collects the other field errors in the same pass; the enrichment names no line for it (and none when the text has no frontmatter block); the marker never reaches a model, `model_dump` or a schema; update `whitelist.py`, REQ-003, the Design Notes and the ACC-003 tests.
- [x] Task 130.110: E1: key the svg `version` hand fix on the error of the field `version` (`field 'version'`; `must be '<expected>', the type's schema version` or `version is mandatory`), not on any `version` in the message (pydantic's `input_value` echo of the whole frontmatter holds `'version'`), in every svg route and generic `version`-exception text, `repair.py` (description, `_TYPE_ROUTES` comment, docstring) and AGENTS.md; regenerate the harness bundle, `docs/MCP.md` and `docs/api/`; update the text pins and add a test that an svg block without `id` does not match the signature while a wrong or missing `version` does.
- [x] Task 130.120: G1: give a missing or empty frontmatter its own message (add a `---` delimited block holding `version: '<expected>'`), name the case in `general_repair_instructions.md` step 3 and the other add-line texts, and test it through `parse_sysrs`, `get_sysrs` and `specmgr lint`.
- [x] Task 130.130: G2: test that a `req` frontmatter without `version` and with a bad `status` reports both errors (`get_req`, `parse_req`); correct the Phase 100 Decisions Made entry that recorded the masking; make `svg_update_instructions.md` and `svg_rules.md` say that a block defect `validate` names after the `version` fix follows the `adopt_svg` route.
- [x] Task 130.140: G3: correct the docstring of `tests/general/tools/test_schema_version_read_check.py` and the `CHANGELOG.md` wording: a YAML `version: 2` is stringified to `'2'` before validation, so on read it is a wrong string value; the non-string branch is pinned by the model tests only.
- [x] Task 130.150: G4: `ValidateResult` has no path field; pin that in the ACC-003 test and state it in its docstring (the path is checked in every `ParseFailureResult`).
- [x] Task 130.160: D1: fill in Current Status and Related PRs / Commits (61b73102, 1601e3b8, 1f648388, b2db89e9, PR #308).
- [x] Task 130.170: D2: mark the Design Notes' missing-key draft as superseded and give the implemented wording.
- [x] Task 130.180: D3 (and S1): `compose_document` asserts that the parsed-back frontmatter equals the written one (`model_dump()` of `frontmatter_` with the overridden `version`) instead of the `version` assertion that could not fail; correct the Design Note.
- [x] Task 130.190: D4: the AGENTS.md `prb` bullet names the `version:` line exception of the old-shape PRB recovery.
- [x] Task 130.200: D5: the Updates headings added in Phase 100 to DEC bc5e18ad, e369ee2e, 3c744957 and c9bd618f use the separator style of their DEC's other headings (`T` for bc5e18ad and e369ee2e, a space for 3c744957; `T` for the new c9bd618f) and are not later than the DEC's `updated`.
- [x] Task 130.210: D6: svg's `frontmatter_text()` uses `type(frontmatter_).SCHEMA_VERSION`, like the 14 markdown writers.
- [x] Task 130.220: Run the phase-end gate: ruff, vulture, the full test suite with coverage, `specmgr schema`/`docs`/`mcp-docs`/`harness-bundle` without drift, the generated-test-count check and `specmgr lint --all`.

#### Phase 140: Remaining Review Items

- [x] Task 140.100: S2: `tests/general/test_schema_version_workflow_texts.py` checks the `repair` prompt's registered description (`mcp.list_prompts()`), the module docstring (`importlib.import_module`) and the `_TYPE_ROUTES` comment whitespace-flattened, not the Python source formatting of `repair.py`, so a re-wrap without a change of meaning does not fail.
- [x] Task 140.110: S3: `tests/general/tools/test_schema_version_read_check.py` asserts the escaped one-line `!r` form (`Found '1.0\n1'`, a literal backslash-n) on the capped `validate(full=True)` and `parse_sysrs` channels, where it survives the cap, instead of a form nobody produces.
- [x] Task 140.120: S4: the svg fresh-block texts (`svg_rules.md`, `svg_update_instructions.md`, `general_repair_svg_instructions.md`, `doc-repairer`, `specmgr-svg`) say "the type's schema version" without a hard-coded value; `tests/opencode/test_skill_svg.py` pins it; the harness bundle is regenerated.
- [x] Task 140.130: I2: `schema_version_from_token()` accepts only `^v[1-9][0-9]*$` (a major of at least 1, no leading zero), so `v0`, `v00` and `v01` fail; docstring, ACC-001 and the malformed-token test updated.
- [x] Task 140.140: I3: the module docstring of `tests/models/md/test_schema_version.py` says that a plain `git grep` for the removed names also hits the frozen parse-perf corpus prose `tests/fixtures/parse-perf/feat-m-1.mdtxt` (DEC 3c744957), which is expected (the fixture is not changed).
- [x] Task 140.150: I4: the repair texts (`general_repair_instructions.md` step 4, `general_repair_svg_instructions.md`, the `repair` skill, the `doc-repairer` agent, the `/repair` command, the req/prb recovery flows) say that the capped `validate` message can cut off later frontmatter errors (the `version` error and its expected value included), so the agent fixes the first reported error and calls `validate` again until it passes, and never guesses an expected value from a cut-off message; pinned by `TestCappedValidateLoop`; the harness bundle is regenerated. No change to the error wrapper.
- [x] Task 140.160: D5: every Updates heading feat-307 added to DEC bc5e18ad, e369ee2e, 3c744957 and c9bd618f uses the canonical `T` separator (3c744957's heading changed from a space) and is not later than its DEC's `updated`.
- [x] Task 140.170: Run the phase-end gate: ruff, vulture, the full test suite with coverage, `specmgr schema`/`docs`/`mcp-docs`/`harness-bundle` without drift, the generated-test-count check and `specmgr lint --all`.

#### Phase 150: Re-Review Fixes

- [x] Task 150.100: G1 and D2: the `/repair` command, the `repair` prompt's docstring and description, and the AGENTS.md `general/` bullet's `repair` text say what to do when there is no frontmatter block (add a `---` delimited block holding `version: '<expected>'`) and that a `'version'` only in pydantic's `input_value` echo does not count; the AGENTS.md bullet names the `field 'version'` trigger; `docs/MCP.md`, `docs/api/` and the harness bundle are regenerated; the pins in `tests/general/test_schema_version_workflow_texts.py` are extended.
- [x] Task 150.110: G2: the decoy `version:` line of `test_document_without_frontmatter_block_is_told_to_add_the_block` moves to document line 3 (after the H1, before any thematic break), where the scan before the Phase 130 fix looked; new direct tests of `_frontmatter_content_lines`/`_field_line` for a text without a block (`TestFrontmatterContentLines` in `tests/models/md/test_frontmatter_errors.py`); both fail against the pre-fix logic.
- [x] Task 150.120: G3: `svg_rules.md` section 7 and the `specmgr-svg` skill's `version` hand fix carry the capped-`validate` loop sentence (an `id` error comes before the `version` error); pinned by `TestCappedValidateLoop.test_svg_version_hand_fix_loops`; the harness bundle is regenerated.
- [x] Task 150.130: D1: Current Status and Related PRs / Commits name Phase 140 (2dc9e78e) and Phase 150.
- [x] Task 150.140: D3: REQ-002, ACC-002 and the AGENTS.md feat-307 paragraph no longer use `version: 2` as an unqualified non-string example: on read it is the wrong string `'2'`, only a blank reaches the non-string branch.
- [x] Task 150.150: D4: the Phase 110 Decisions Made entries on the `compose_document` assertion and on reading `repair.py` as a file are marked as superseded (by Phase 130 D3 and Phase 140 S2).
- [x] Task 150.160: S1: `_frontmatter_content_lines` tests the stripped opening line, so a field error of a text whose opening `---` has leading whitespace (which `frontmatter.loads` accepts) still names its line; regression tests in `TestFrontmatterContentLines`.
- [x] Task 150.170: S2: `test_missing_version_marker_never_reaches_a_model_a_dump_or_a_schema` (renamed) checks the read context too: a frontmatter with a `version` key holds no marker, one without (with keys or empty) never returns a model and raises with `loc=('version',)`.
- [x] Task 150.180: S3: `tests/general/tools/test_schema_version_read_check.py` uses one module-level `_SYSRS_EXPECTED = SysrsFrontmatter.SCHEMA_VERSION` instead of two class constants.
- [x] Task 150.190: I4: the `version_missing_message` docstring names `field 'version'` as the trigger and the message text as the second part of the signature; `docs/api/` is regenerated.
- [x] Task 150.200: Run the phase-end gate: ruff, vulture, the full test suite with coverage, `specmgr schema`/`docs`/`mcp-docs`/`harness-bundle` without drift, the generated-test-count check and `specmgr lint --all`.

#### Phase 160: Third Review Fixes

- [x] Task 160.100: E1 and G1: the req and prb recovery flows (`req/data/req_update_instructions.md`, `prb/data/prb_update_instructions.md`) are reachable when the `version` error comes first. The frontmatter is parsed before the body, so a document with both a legacy body defect (`## Level` for req, a missing `problem_statement` for prb) and a wrong or missing `version` reports only `field 'version'`. Widen each recovery step's trigger so a `field 'version'` error also enters it: set or add only the `version:` line, call `validate(full=True)` again, and continue with the body defect if one is then reported. Add, after the defect-specific step, the generic step the 12 sibling update prompts have (any other `ParseFailureResult` goes to the `repair` prompt, then restart step 1). Correct REQ-008 and the Design Notes, which say req and prb already had a general `ParseFailureResult` step, and the AGENTS.md `req`/`prb` bullets if they name the trigger. Pin the new routing in `tests/general/test_schema_version_workflow_texts.py` and `tests/req/prompts/test_update_req.py` (and the prb prompt test).
- [x] Task 160.110: Behaviour test for E1: for req and prb, a document with the legacy body defect and a wrong `version` (and one with no `version` key) makes `validate(type=..., full=True)` report `field 'version'` and not the body defect; after only the `version` line is fixed, `validate` reports the body defect. Assert that the recovery flow's trigger, as written in the registered prompt text, covers the first error the agent sees in both cases.
- [x] Task 160.120: D1: the `qa/models/v2/__init__.py` module docstring no longer says that `QaFrontmatter.version` encodes the shared engine's schema version and that no major-2 dispatch is possible; reword it like `qa/models/v2/parser.py` (the per-type schema version, `2.0.0`).
- [x] Task 160.130: D2: the `_stringify_metadata` docstrings of every domain parser no longer use `version:` as the example of an empty key that keeps an optional field optional (`version` is mandatory); use an optional field (`classification:`) or say that the `None` reaches the field's own validator. Then run a search over `src/` docstrings and `src/**/data/*.md` for other stale claims (`version` optional, an engine-wide version, a `1.x.x` major-only rule, the removed `CURRENT_SCHEMA_VERSION`/`SCHEMA_MAJOR_VERSION`/`validate_schema_version`) and fix every hit outside the frozen parse-perf corpus.
- [x] Task 160.140: D3: Current Status and Related PRs / Commits name Phase 150 (b24ac74a) and Phase 160.
- [x] Task 160.150: Run the phase-end gate: ruff, vulture, the full test suite with coverage, `specmgr schema`/`docs`/`mcp-docs`/`harness-bundle` without drift, the generated-test-count check and `specmgr lint --all`.

#### Phase 170: Phase 160 Follow-Up

- [x] Task 170.100: Related PRs / Commits and Current Status name the Phase 160 commit (df89788b).
- [x] Task 170.110: The `update_req` and `update_prb` prompt descriptions name the wrong or missing frontmatter `version` repair next to the legacy `## Level` / old-shape repair; `docs/MCP.md` is regenerated; the Phase 160 decision to keep them unchanged is marked as superseded.
- [x] Task 170.120: Run the phase-end gate (the pre-commit hooks, including the full test suite and `specmgr mcp-docs`).

#### Phase 180: Fourth Review Fixes

- [x] Task 180.100: D1 (fourth review, fa743e07..cb2f8db2; this phase fixes D1, D2, G1, S1 and S2, not I1-I3): the `create_<type>` docstrings of req, uc, qa, dec, gol, prb, rsk, set, sop, sysrs, tsk, txt, vcr and feat no longer say that `version` is "the current `models.md` schema version"; reword each in the `create_svg` style (the doc type's schema version, `<Type>Frontmatter.SCHEMA_VERSION`). Give `svg/tools/_content.py` ("the current schema version") the same wording. Search `src/` again for "models.md schema version" and "current schema version" and fix every hit outside the frozen parse-perf corpus. Regenerate `docs/api/`.
- [x] Task 180.110: G1: pin the Phase 170 wording: assert that the registered `update_req` and `update_prb` prompt descriptions (via `mcp.list_prompts()`, as for `repair`) name the wrong or missing frontmatter `version` repair, in `tests/general/test_schema_version_workflow_texts.py`.
- [x] Task 180.120: S1: `rsk/tools/_sentinel.py` no longer writes the schema version by hand: derive the sentinel's `version` from `RskFrontmatter.SCHEMA_VERSION` (or assert at import that the parsed sentinel's `version` equals it), with a test.
- [x] Task 180.130: S2: remove `SCHEMA_COMMENT_VERSION` from `svg/models/v1/document.py`'s `__all__` and import if nothing imports it from `document` (check `src/` and `tests/`); regenerate `docs/api/` if it changes.
- [x] Task 180.140: D2: correct the plan bookkeeping. The frontmatter `updated` and the Phase 170 Updates heading are not later than the Phase 170 commit (cb2f8db2, 2026-12-14 15:30:42 +01:00). Related PRs / Commits names cb2f8db2 for Phase 170 and lists Phase 180 without a hash ("Phase 180 (fourth review fixes): hash recorded at merge"). Current Status names cb2f8db2 for Phase 170, describes Phase 180 without "not committed" or any other wording that the commit makes false, and no longer says "Phase 160-170 delta only". The Phase 180 Updates entry and the new `updated` use the time of writing, which is before the commit. No follow-up phase records this phase's commit: every text written in this phase stays true after the commit, and the hash is recorded only in the merge bookkeeping (SOP 1e6d965c).
- [x] Task 180.150: Run the phase-end gate: ruff, vulture, the full test suite with coverage, `specmgr schema`/`docs`/`mcp-docs`/`harness-bundle` without drift, the generated-test-count check and `specmgr lint --all`.

## Progress

### Current Status

**As of 2026-12-24**: Closed out to `done`. PR #308 was merged to `dev` as squash `286a8bae` (tree identical to the branch head `c4d04c99`); GitHub issue #307 is closed. The push run of "Lint and Test" on `286a8bae` passed. The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the v0.41.0 release window. The exact version check of this feature is amended, before any release, by FEAT feat-326-related-artifacts (a history-based read rule); both ship in the same release. The historical record lives in the dated Updates entries below; nothing remains in this feature.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-24T21:27:22.557+01:00 - Closeout: PR #308 merged to dev, status review -> done, issue #307 closed

PR #308 (`feat-307-per-type-schema-version` into `dev`) was squash-merged on 2026-12-15 as `286a8bae`; `git diff c4d04c99 286a8bae` is empty, and issue #307 is closed. The push run of "Lint and Test" on `286a8bae` (run 49551523809) succeeded. Every task of the plan is ticked; nothing is deferred. The branch name equals the folder id, so the release precheck attributes the delivery to this folder. Not yet released (latest tag v0.40.0): FEAT feat-326-related-artifacts (GitHub issue #326) replaces the exact version check with a rule over the versions of the type's schema history and must ship in the same release, so the exact check never reaches users.

#### 2026-12-15T11:05:00.000+01:00 - Phase 180 implemented

Phase 180 fixes the findings D1, D2, G1, S1 and S2 of the fourth review (fa743e07..cb2f8db2; Tasks 180.100 to 180.150):
- D1: the `create_<type>` docstrings of req, uc, qa, dec, gol, prb, rsk, set, sop, sysrs, tsk, txt, vcr and feat and the `provisional_frontmatter` docstring of `svg/tools/_content.py` say that `version` is the type's schema version `<Type>Frontmatter.SCHEMA_VERSION`; a new search of `src/` finds no other "models.md schema version" or "current schema version"; `docs/api/` is regenerated.
- G1: `TestReqPrbUpdatePromptDescriptions` in `tests/general/test_schema_version_workflow_texts.py` pins the wrong or missing frontmatter `version` repair in the registered `update_req`/`update_prb` descriptions (via `mcp.list_prompts()`).
- S1: `rsk/tools/_sentinel.py` writes `RskFrontmatter.SCHEMA_VERSION` into the sentinel text; `tests/rsk/tools/test__sentinel.py` checks the value and reloads the module under a changed `SCHEMA_VERSION`.
- S2: `svg/models/v1/document.py` no longer imports or exports `SCHEMA_COMMENT_VERSION` (nothing imported it from `document`); `docs/api/` did not change.
- D2: the frontmatter `updated`, the Phase 170 Updates heading, Current Status and Related PRs / Commits are corrected; Phase 180 is listed without a hash, which the merge bookkeeping records (SOP 1e6d965c).
- The gate is green: ruff, vulture, 8095 tests passed (18 skipped) with coverage, no drift of `specmgr schema`/`docs`/`mcp-docs`/`harness-bundle`, the generated-test-count check and `specmgr lint --all`.

#### 2026-12-14T15:30:00.000+01:00 - Phase 170 implemented

Phase 170 records the Phase 160 commit (df89788b) and names the wrong or missing frontmatter `version` repair in the `update_req`/`update_prb` prompt descriptions; `docs/MCP.md` is regenerated.

#### 2026-12-14T15:11:47.000+01:00 - Phase 160 implemented

Phase 160 fixes the findings of the third review (Tasks 160.100 to 160.150):
- E1/G1: `req_update_instructions.md` and `prb_update_instructions.md` enter their recovery flow on a `field 'version'` error too (the frontmatter is parsed before the body, so the `version` error hides the `## Level`/`problem_statement` defect), continue with the body defect `validate` reports after the `version:` fix, and send any other `ParseFailureResult` to the `repair` prompt, then restart step 1; REQ-008, the Design Notes and the AGENTS.md `prb` bullet are corrected.
- Tests: `TestReqPrbRecoveryRouting` and `TestReqPrbRecoveryOnRealErrors` (the packaged req example with `## Level` `Must`, the packaged prb example without its lead paragraph, each with `version: 1.0.1` and without the key: `validate(full=True)` and `get_<type>` report `field 'version'` and not the body defect; with the `version` fixed, `validate` reports the body defect; the registered prompt's trigger names both) in `tests/general/test_schema_version_workflow_texts.py`; new pins in `tests/req/prompts/test_update_req.py` and `tests/prb/prompts/test_update_prb.py`.
- D1: the `qa/models/v2/__init__.py` docstring describes `version` as the per-type schema version (`2.0.0`).
- D2: the 14 `_stringify_metadata` docstrings use `classification:` as the empty-key example, say that a blank `version:` gets the `version` error, and say that the inherited fields are `str` or `str | None`; a search of `src/` docstrings and `src/**/data/*.md` found no other stale claim (the legacy `uc/models/v1/` is out of scope).
- Regenerated: `docs/api/` (15 modules); `docs/MCP.md`, `docs/GENERATED.md`, the harness bundle and the schemas have no drift.
- Gate: ruff, vulture, the full suite with coverage (99%, badge unchanged), the drift checks, the generated-test-count check and `specmgr lint --all` pass.

#### 2026-12-14T10:50:00.000+01:00 - Phase 150 implemented

Phase 150 fixes the approved findings of the re-review of Phases 130-140 (Tasks 150.100 to 150.200):
- G1/D2: the `/repair` command, the `repair` prompt (docstring and description) and the AGENTS.md `general/` bullet name the missing-block case and the `input_value` echo rule; the AGENTS.md bullet names `field 'version'`.
- G2/S1: the missing-block test's decoy sits where the pre-fix scan looked; new `TestFrontmatterContentLines`; an opening `---` with leading whitespace opens a block for the line lookup too.
- G3: the svg hand-fix texts (`svg_rules.md`, `specmgr-svg`) carry the capped-`validate` loop sentence.
- D1/D3/D4: Current Status and commits; REQ-002, ACC-002 and AGENTS.md qualify `version: 2`; two Phase 110 decisions marked as superseded.
- S2/S3/I4: the marker test covers the read context; one `_SYSRS_EXPECTED` constant; the `version_missing_message` docstring names the trigger.
- Regenerated: the harness bundle, `docs/MCP.md`, `docs/api/`.

#### 2026-12-14T07:12:15.000+01:00 - Phase 140 implemented

Phase 140 implements the remaining review items (Tasks 140.100 to 140.170):
- S2/S3: the workflow-text test checks the registered `repair` description, the module docstring and the flattened `_TYPE_ROUTES` comment instead of `repair.py`'s source formatting; the cap test asserts the escaped `Found '1.0\n1'` on both capped channels.
- S4: the svg fresh-block texts say "the type's schema version" without a value.
- I2: `schema_version_from_token()` rejects `v0` and a leading zero (`^v[1-9][0-9]*$`).
- I3: the `test_schema_version.py` docstring names the expected `git grep` hit in the frozen parse-perf corpus.
- I4: the repair texts tell the agent to fix the first reported error and call `validate` again when the capped message cuts off later frontmatter errors, and never to guess an expected value from a cut-off message.
- D5: DEC 3c744957's feat-307 heading uses the canonical `T` separator, like the other three.
- Regenerated: the harness bundle, `docs/api/`, `docs/GENERATED.md`.

#### 2026-12-14 05:18:00.000Z - Phase 130 implemented

Phase 130 fixes the approved findings of the feature review (Tasks 130.100 to 130.220):
- I1/G2: a missing `version` key is an error of the field `version` (a private marker that `_validate_version` rejects), so it names `field 'version'` and no longer masks the other frontmatter errors; `whitelist.py` lists `_._mark_missing_version_on_read`; the enrichment names no line for a text without a frontmatter block.
- G1: a missing or empty frontmatter gets its own message (add a `---` delimited block holding `version`); the repair instructions, the `repair` skill, the `doc-repairer` agent and the req/prb recovery flows name the case.
- E1: every svg route and every generic `version`-exception text keys on `field 'version'` and says that a `'version'` in the `input_value` echo of the whole frontmatter does not count; `svg_rules.md` and `svg_update_instructions.md` send a block defect found after the `version` fix to `adopt_svg`.
- G3/G4: the read-check test docstring and `CHANGELOG.md` say that a YAML `version: 2` is read as the string `'2'`; the ACC-003 test pins that `ValidateResult` has no path field.
- D1-D6: Current Status, Related PRs / Commits, the Design Notes (missing-key draft, `compose_document`), the AGENTS.md `prb` bullet and feat-307 paragraph, the four DEC Updates headings, svg's `type(frontmatter_).SCHEMA_VERSION`.
- New tests: `TestMissingVersionAndFrontmatter` (G1, G2) and `test_validate_result_has_no_path_field` (G4) in `tests/general/tools/test_schema_version_read_check.py`, `TestSvgVersionSignatureOnRealErrors` (E1) in `tests/general/test_schema_version_workflow_texts.py`, three model tests in `tests/models/md/test_frontmatter.py`.
- Regenerated: the harness bundle, `docs/MCP.md`, `docs/api/`, `docs/GENERATED.md`.

#### 2026-12-13 23:44:17.000Z - Phase 120 implemented

Phase 120 is implemented (Tasks 120.100 to 120.120):
- ACC-007 checked on the regenerated schemas against the pre-feature baseline (`61b73102~1`): all 15 `docs/<type>_schema.json` equal their packaged copies; `version` has `default` and `const` equal to `SCHEMA_VERSION` (uc and qa `2.0.0`); `required` is `["version"]` (svg `["id", "version"]`); no `required` entry of any `$defs` entry is dropped; the `$comment` values are unchanged.
- AGENTS.md: a new `feat-307-per-type-schema-version` paragraph describes `version` as the schema version of the doc type; the `.specmgr/` Frontmatter bullet no longer says "semver, starts at `1.0.0`"; the `general/` bullet's `repair` text names the `version` exception; the svg bullet names the `version`-only hand fix (missing key included). `tests/general/test_schema_version_workflow_texts.py` pins the two REQ-008 sites and the schema-version wording (`TestAgentsMdSites`).
- Docstrings: the module docstring of `models/md/frontmatter.py`, the `version` attribute of the 15 `<Type>Frontmatter` classes (uc gained one; `version` dropped from their "All other fields ... inherited" lists, since every class redeclares it), `svg/tools/create_svg.py`. `models/md/_util.py` and `qa/models/v2/parser.py` were already correct after Phase 100; the feat template and example carry only `version: 1.0.0` frontmatter, no prose about it.
- The svg fresh-block sentences (`svg_rules.md`, `svg_update_instructions.md`, `general_repair_svg_instructions.md`, `doc-repairer`, `specmgr-svg`) say "version `1.0.0` (the type's schema version)"; `tests/opencode/test_skill_svg.py` pins the new phrase.
- `CHANGELOG.md` `[Unreleased]` `### Changed`: the BREAKING entry (the three broken cases, a doc with no frontmatter block included, the hand repair, the schemas' `const`/`required`, the removed and added names, DEC c9bd618f).
- Regenerated: the 15 schemas and their packaged copies, `docs/api/`, `docs/GENERATED.md`, `docs/MCP.md` (no change), the harness bundle; a second run of each shows no drift.
- Gate: ruff, vulture, the full suite with coverage, the coverage badge, `specmgr lint --all` and the generated-test-count check pass.

#### 2026-12-13 23:23:24.000Z - Phase 110 implemented

Phase 110 is implemented (Tasks 110.100 to 110.120):
- The 14 markdown `write_<type>_file()` functions write `frontmatter_.model_dump() | {"version": type(frontmatter_).SCHEMA_VERSION}`; svg's `frontmatter_text()` writes `SvgFrontmatter.SCHEMA_VERSION`, and `compose_document` also asserts that the parsed-back `version` is `SCHEMA_VERSION` (it compared only the `id` before).
- REQ-008 texts: the generic exception (set the `version:` line to the expected value the error names, or add `version: '<expected>'` when the key is missing) in `general_repair_instructions.md` step 3, the `repair` prompt's docstring and description, the `repair` skill, the `doc-repairer` agent, the `/repair` command, and the req/prb recovery flows (preamble and recovery block). The svg hand fix (an error that names `version`, the `version is mandatory` missing-key error included, is fixed by hand and not sent to `adopt_svg`, keeping `status`/`classification`) is checked before the `adopt_svg` route in `general_repair_svg_instructions.md` (a new first-match case; `version` removed from the `adopt_svg` case's field list), the svg routes of the skill and agent, the `/repair` command, the prompt description and `_TYPE_ROUTES` comment, `svg_rules.md` section 7, `svg_update_instructions.md` step 1 and preamble, and the `specmgr-svg` skill. The update instructions of dec, feat, gol, qa, rsk, set, sop, sysrs, tsk, txt, uc and vcr gained a step-1 paragraph that sends a `ParseFailureResult` to the `repair` prompt.
- Regenerated: the harness bundle, `docs/MCP.md`, `docs/api/biz.dfch.specmgr.general.prompts.repair.md`, `docs/GENERATED.md` (test count).
- New tests: `tests/general/tools/test_schema_version_write.py` (ACC-004 on disk for every write tool, EN and `de` variant, `create_<type>`'s returned frontmatter equal to the parsed stored one; `adopt_svg` new/again/variant and `set_feat_id`; the override itself with a `model_construct` object; ACC-005 `mdformat`) and `tests/general/test_schema_version_workflow_texts.py` (ACC-008 for every non-AGENTS.md site, the bundle and the `docs/MCP.md` `repair` row). `tests/req/prompts/test_update_req.py` pins the changed req preamble.

#### 2026-12-13 22:52:54.000Z - Phase 100 implemented

Phase 100 is implemented (Tasks 100.100 to 100.150):
- DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 ("Per-type frontmatter schema version, exact on read, mandatory, written by SpecMgr") is accepted and amends only DEC bc5e18ad; DEC bc5e18ad, DEC 3c744957 and DEC e369ee2e each have one pointer-only Updates entry.
- `models/md/_util.py` has `schema_version_from_token()` (re-exported from `models.md`) and the two message builders `version_mismatch_message()`/`version_missing_message()`; `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` and `validate_schema_version()` are removed with every importer. svg's `SCHEMA_COMMENT_VERSION` moved to the new `svg/models/v1/_util.py`.
- `MarkdownFrontmatter` has `SCHEMA_VERSION = "1.0.0"`, a `mode="before"` `_validate_version` that requires exactly `cls.SCHEMA_VERSION`, the read-context `model_validator` `_require_version_on_read` (context `{"read": True}`, set by `parse_frontmatter`), and a callable `json_schema_extra` that appends `version` to `required`. The 15 `<Type>Frontmatter` classes have `SCHEMA_VERSION` and redeclare `version` with default and `const`. No create tool, `adopt_svg` or `svg/tools/_content.py` passes `version`.
- Data repaired by hand: the 4 packaged uc/qa templates/examples, the 5 QA docs, the uc/qa fixtures (parse-perf, uc-diagrams, reference-graphs, the 2 broken eval fixtures), the 3 uc/qa reference copies under `.specmgr/feat/` (a test reads one), the uc/qa assertions of `evals/agent-test/plans/{uc,qa,i18n}.toml`, and the inline test docs; the parse-perf `MANIFEST.json` hashes and the 8 uc/qa model goldens are re-pinned under DEC c9bd618f (only `fixture_sha256` and `model_dump_sha256` changed; the error golden is unchanged).
- New tests: `tests/models/md/test_schema_version.py` (ACC-001, ACC-006, the schema `const`/`required`) and `tests/general/tools/test_schema_version_read_check.py` (ACC-002 on every channel for the 15 types, EN and `de` variant, wrong/other-major/blank/non-string/missing; ACC-003 on `sysrs`). The existing version tests are rewritten to the exact-match rule.
- `specmgr schema` (docs and the 15 packaged copies), `specmgr docs` regenerated; `docs/MCP.md` and the harness bundle have no drift.

#### 2026-12-13 21:59:36.000Z - Plan refined a fourth time

The error and the gaps of the fourth `feat-refiner` review were applied:
- E1: `version` is added to the schemas' `required` with a callable `json_schema_extra` that appends to the generated list; a dict would replace it and drop svg's `id`. ACC-007 pins svg's `["id", "version"]` (Design Notes, Task 100.120).
- G1: The svg routes of the `repair` skill, the `doc-repairer` agent and the `repair` prompt (description and `_TYPE_ROUTES` comment) are added to REQ-008's svg list, ACC-008, the Design Notes and Task 110.115.
- G2: The `repair` step goes into every update prompt that has none (dec, feat, gol, qa, rsk, set, sop, sysrs, tsk, txt, uc, vcr), not only uc/qa.
- G3: `evals/agent-test/plans/i18n.toml:170,303` are added to ACC-009 and the Design Notes.
- G4: DEC e369ee2e is added to Related Decisions and gets a pointer-only Updates entry (ACC-010, Scope, Task 100.100).

The discrepancies and improvements of that review (D1-D4, I1-I5) are not applied yet.

#### 2026-12-13 21:28:12.000Z - Plan refined a third time

All findings of the third `feat-refiner` review, which focused on the earlier refinements, were applied:
- The 300-character cap of REQ-003/ACC-003 now applies only to the channels that have it (`validate(full=True)`, `parse_<type>`); every other channel is uncapped. The draft message now includes "fix only this line", and the "whole message survives" promise is dropped. The measured numbers are corrected (203 characters of overhead; a missing-key draft added).
- A blank or non-string `version` gets the version message (a `mode="before"` validator).
- The missing-key case is carried into REQ-008/ACC-008 and the svg routing, the Overview, Scope, Out Of Scope and Design Notes. The missing-key error names no line.
- `docs/MCP.md`, the `evals/agent-test` plans and fixtures, the AGENTS.md `repair` text and the `test_version_defaults_to_current_schema_version` tests are added.
- DEC bc5e18ad and DEC 3c744957 each get a pointer-only Updates entry, and DEC 3c744957 is added to Related Decisions.
- The timestamps of the two previous entries, which were later than their commit, are set to the commit time.

#### 2026-12-13 21:12:44.000Z - Narrow DEC

The DEC of Task 100.100 is narrowed: it amends only DEC bc5e18ad, records the per-type, exact, mandatory-on-read schema version and the parse-perf re-pin, and leaves DEC bbf412a7 unchanged as background (ACC-010, Task 100.100, Related Decisions).

#### 2026-12-13 21:12:43.000Z - Missing version key rejected

On the maintainer's review, a doc without a `version` key is now rejected on read (REQ-002, REQ-003, ACC-002, ACC-003), via a read-context `model_validator` on `MarkdownFrontmatter` that `parse_frontmatter` triggers; the write path keeps the default. The JSON schemas list `version` in `required` (REQ-007, ACC-007). Task 100.135 adds `version` to every doc and fixture that lacks it.

#### 2026-12-13 21:03:48.000Z - Plan refined again

All findings of the second `feat-refiner` review, which focused on the first refinement, were applied: the error message of REQ-003 is redesigned for the measured overhead of about 201 characters (no doc type, expected value and fix first, found value last, worst case pinned in a test); schemas, `docs/api/` and `docs/GENERATED.md` are regenerated in Phase 100 (new Task 100.150), so the phase-end commit passes the hooks; REQ-008 covers the svg texts that forbid a hand edit, the `/repair` command, the req/prb recovery flows and a new `repair` step in the uc/qa update prompts; the existing "any `1.x.x`" tests are rewritten (new Task 100.137); a missing `version` key is decided; `create_svg.py` is named among the 15 create tools; the svg re-export site, the DEC bbf412a7 relation and the full DEC 519d1206 id are corrected; ACC-001/ACC-002/Task 100.135 are made testable (direct token tests, `full=True`, a grep-driven inventory, broken fixtures keep failing for their own reason).

#### 2026-12-13 20:32:17.000Z - Plan refined

All findings of the `feat-refiner` review were applied: the constant removal and every importer move into Phase 100 (new Task 100.115, former Task 110.110 dropped); the repository data, packaged uc/qa templates/examples and test fixtures are repaired in Phase 100 (new Task 100.135); svg's write override moves to `frontmatter_text()` and its token to a new `_util.py`; the repair workflow gets a `version` exception (REQ-008, new Task 110.115); new REQ-008/REQ-009 and ACC-006 to ACC-011; ACC-002 names the real failure results, language variants and the list/drift tools; the 300-character cap, `whitelist.py`, CHANGELOG, `docs/api/`, AGENTS.md and the DEC references (bc5e18ad, bbf412a7) are covered; the schemas get a `const`; the Blocks entry moved to Design Notes; the base-class case is decided.

#### 2026-12-13 19:51:24.000Z - Created

The feature was created from GitHub issue #307.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-15T11:05:00.000+01:00 - Phase 180 review-fix choices

- **Sentinel version derived, not asserted**: the rsk sentinel text is an f-string that holds `RskFrontmatter.SCHEMA_VERSION`, so a schema version change cannot break the sentinel parse; the test reloads the module with a patched `SCHEMA_VERSION`, which a hand-typed value would fail.
- **No hash-recording phase**: Phase 180 is listed in Related PRs / Commits without a hash, and no text of this phase depends on the commit; the hash is recorded at merge (SOP 1e6d965c).

#### 2026-12-14T15:11:47.000+01:00 - Phase 160 review-fix choices

- **One recovery block, widened trigger**: the req/prb recovery block keeps its name and its sub-steps; its trigger adds "or names the field `version`", a `version` error fixes only the `version:` line (req: sub-step 1 reads `specmgr://iso29148` only for a `## Level` error; prb: a `version` error skips the lead-sentence work), and the `validate` loop (sub-step 4) continues with the body defect it then reports. No separate version-only block, so the preamble and its pinned wording stay unchanged.
- **Generic step after the block**: "any other `ParseFailureResult`" (an error that names neither the body defect nor `field 'version'`) goes to the `repair` prompt, then step 1 starts again, with the sibling prompts' wording.
- **Prompt descriptions unchanged** (superseded by Phase 170): the `update_req`/`update_prb` descriptions ("if needed, repairing a legacy `## Level` value" / "an old-shape document") stay as they are, so `docs/MCP.md` does not change.
- **`_stringify_metadata`**: besides the empty-key example, the "every inherited field is `str | None`" sentence says `str` or `str | None`, since `version` is a `str`.

#### 2026-12-14T10:50:00.000+01:00 - Phase 150 re-review choices

- **Scope**: the maintainer approved G1, G2, G3, D1, D2, D3, D4, S1, S2, S3 and I4 of the re-review; I1, I2, I3 and D5 were left out by the maintainer's decision.
- **`svg_update_instructions.md` (G3)**: unchanged; its `version` case follows the `repair` prompt's raw-file route, whose text already carries the capped-`validate` loop sentence, so it runs no `validate` loop of its own.
- **Indented opening delimiter (S1)**: `_frontmatter_content_lines` tests the opening line with `lstrip()`, the same view `frontmatter.loads` (which strips the text) and `frontmatter_opening_line` take; the closing delimiter is matched unchanged, as `frontmatter.loads` does.
- **Constant (S3)**: one module-level `_SYSRS_EXPECTED = SysrsFrontmatter.SCHEMA_VERSION`, since both test classes use `sysrs`.

#### 2026-12-14T07:12:15.000+01:00 - Phase 140 decisions of the maintainer

- **Schema token (I2)**: the major must be at least 1 and has no leading zero (`^v[1-9][0-9]*$`); `v0`, `v00` and `v01` are malformed.
- **Cut-off errors (I4)**: texts only: the repair texts describe the fix-first-error-and-revalidate loop; the error wrapper and its cap are not changed, and no follow-up issue is opened.
- **Empty svg block**: the behaviour for an empty specmgr block is left as it is.
- **DEC headings (D5)**: every Updates heading feat-307 added uses the canonical `T` separator; this supersedes the per-DEC separator style of the Phase 130 entry (DEC 3c744957's heading had a space).
- **svg fresh-block texts (S4)**: they name "the type's schema version" without a value; this supersedes the Phase 120 choice to keep `1.0.0` in them.

#### 2026-12-14 05:18:00.000Z - Phase 130 review-fix choices

- **Missing-key marker (I1)**: the read-context `model_validator` does not raise; it inserts a private `_AbsentVersion` instance under `version` (`repr` `<no version key>`, so pydantic's `input_value` echo is short and names the cause), and `_validate_version` rejects it. The marker exists only in the read context and is always rejected, so no model, `model_dump` or JSON schema ever holds it (pinned by a model test). The missing-key text keeps its `version is mandatory: ...` wording, now behind `field 'version'`.
- **Missing or empty frontmatter (G1)**: a read frontmatter with no key at all gets its own marker and the text `version is mandatory and the frontmatter is missing or empty: add a '---' delimited frontmatter block holding version: '<expected>' (the type's schema version) at the top by hand`; it does not list other mandatory fields, since pydantic reports each of them as an error of its own in the same pass (for example svg's `id`). `_frontmatter_content_lines` returns no lines when the text has no opening `---`, so no body line is named. `validate(full=True)` rejects a text without a block before any model runs (the unchanged shape `ValueError`), so G1 is tested through `parse_sysrs`, `get_sysrs` and `specmgr lint`.
- **Version trigger (E1)**: `field 'version'` in the message, followed by `must be '<expected>', the type's schema version` or `version is mandatory`; the texts say that a `'version'` in the `input_value` echo does not count.
- **`compose_document` (D3)**: compares the `model_dump()` of the parsed-back frontmatter with that of `frontmatter_` with the overridden `version` (it holds on the whole suite), not the objects, so a difference in pydantic's fields-set bookkeeping cannot fail it.
- **DEC headings (D5)**: each heading follows the separator style of its own DEC (bc5e18ad, e369ee2e: `T`; 3c744957: a space; c9bd618f, which had no other heading: the canonical `T`); the pointer entries are `23:25:20.000+01:00` and c9bd618f's own entry is its `created` time, so no heading is later than its DEC's `updated`. The headings were fixed directly in the files (no `updated` bump).

#### 2026-12-13 23:44:17.000Z - Phase 120 implementation choices

- **AGENTS.md wording**: the `general/` bullet keeps its "preserving ... `version` byte-for-byte" text and adds "with one exception: setting the `version:` line to the expected value the error names, or adding `version: '<expected>'` when the key is missing"; the svg bullet adds the hand fix after the `adopt_svg` route; the feat frontmatter bullet says "the schema version of the `feat` document type, `1.0.0` -- not a revision of the feature". The general description is its own paragraph next to the other cross-cutting `models/md` paragraphs (after feat-27-validation).
- **svg fresh-block texts keep `1.0.0`** and add "(the type's schema version)", since the value is correct for svg and the users read it from the stored file.
- **CHANGELOG entry under `### Changed`**, following the repo's BREAKING-entry precedent (for example the `## Level` entry of 0.39.0).
- **`tests/fixtures/parse-perf/feat-m-1.mdtxt`** stays unchanged (frozen corpus prose, not a module).

#### 2026-12-13 23:23:24.000Z - Phase 110 implementation choices

- **One wording across the sites**: generic: "set the `version:` line to the expected value the error names, or add `version: '<expected>'` when the key is missing", plus "`version` is the schema version of the document type, not a revision"; svg: "an error that names `version` (a wrong, blank or non-string value, or `version is mandatory` for a missing key, although that error names only the frontmatter block) ... the one case where the block is edited by hand ... do not call `adopt_svg`", which keeps `status` and `classification`.
- **The svg version case is its own first-match case** in the svg repair route, `svg_rules.md` and `svg_update_instructions.md`, placed before the `adopt_svg` case, which now lists the other fields only and refers back to it; if `validate` then names another block defect, the `adopt_svg` case applies.
- **The repair step of the 12 update prompts** is a paragraph at the end of step 1 (no renumbering of their steps): a `ParseFailureResult` from `get_<type>(id)` goes to the `repair` prompt (`type`, `id`), then step 1 starts again.
- **The `compose_document` assertion** (superseded by Phase 130, D3: it compares the whole parsed-back frontmatter) now also checks `version` against `SvgFrontmatter.SCHEMA_VERSION` (it compares fields, not the whole object, so it stays consistent with the override).
- **The write override is a comment, not a docstring change**, so `docs/api/` changes only for the `repair` prompt module.
- **The ACC-008 test reads `repair.py` as a file** (superseded by Phase 140, S2: it checks the registered description, the module docstring and the flattened `_TYPE_ROUTES` comment): `biz.dfch.specmgr.general.prompts.repair` resolves to the function, not the module, through the package re-export.

#### 2026-12-13 22:52:54.000Z - Phase 100 implementation choices

- **Wrong-value message** (validator text, after pydantic's `Value error, `): `must be '<expected>', the type's schema version, not a doc revision; fix only this line by hand. Found <found!r>`. On `validate(type="sysrs", full=True)` and `parse_sysrs` a found value of up to 10 characters survives the cap; the cap cuts only the `input_value` echo.
- **Missing-key message**: `version is mandatory: add version: '<expected>' (the type's schema version, not a doc revision) by hand; change nothing else`. It starts with `version` (the plan draft started with `mandatory:`), because the model-level error names no field (since Phase 130 it is an error of the field `version` and keeps this wording). It fits the cap in full.
- **A document without a frontmatter block** has no `version` key and is rejected on read, like a block without the key (the read-context validator sees empty metadata). The former `test_defaults_frontmatter_when_absent` tests now assert this rejection, and the parser tests that passed body-only text to `parse_<type>` got a minimal frontmatter block. Body-only validation (`validate(full=False)`, the create tools) does not read a frontmatter and is unchanged.
- **Order of frontmatter errors** (superseded by Phase 130, I1/G2): the missing-key check was a `mode="before"` model validator that raised, so it ran before the field validators and a frontmatter without `version` and with another bad field reported only the missing key. Since Phase 130 the missing key is a field error and every frontmatter error is reported in the same pass.
- **Helper names**: `schema_version_from_token()` is re-exported from `biz.dfch.specmgr.models.md`; the message builders stay private in `models/md/_util.py`; the read-context key is `READ_CONTEXT_KEY = "read"` in `models/md/frontmatter.py`; the `required` hook is `_add_version_to_required`, set once in `MarkdownFrontmatter.model_config` and inherited by the 15 subclasses; `whitelist.py` lists `_._require_version_on_read`.
- **Left unchanged**: the `mdformat` tests' inline frontmatter inputs (formatter input, never read through a model), and `tests/fixtures/parse-perf/feat-m-1.mdtxt`, a frozen corpus document whose prose mentions `CURRENT_SCHEMA_VERSION` (not a module; a plain `git grep` over `tests` lists it).

#### 2026-12-13 21:59:36.000Z - Fourth refinement choices

- **`repair` step in every update prompt:** Since the missing-key decision, a doc of any type can fail on its `version`, so every update prompt without a `ParseFailureResult` step gains one, not only uc/qa.
- **DEC e369ee2e:** It gets a pointer-only Updates entry instead of being left alone, because its "starts at `1.0.0`" wording reads as a bumped revision, which this feature forbids. Its decision text is unchanged, so the new DEC still amends only DEC bc5e18ad.

#### 2026-12-13 21:28:12.000Z - Third refinement choices

- **Error-message cap:** The cap guarantee is limited to the capped channels, with a 10-character found-value threshold. This replaces the 100-character limit and the "whole message survives" promise, which could not both hold together with "change nothing else".
- **Blank or non-string `version`:** It gets the version message, not pydantic's type error.
- **Missing-key enrichment:** The missing-key error keeps the unchanged enrichment, which gives no line number.
- **Pointer entries:** DEC bc5e18ad and DEC 3c744957 each get one Updates entry that only points to the new DEC, following the repo's precedent (DEC 38efdb66, feat-288 on DEC 3c744957). Their decision text stays unchanged, so this is consistent with the narrow-DEC choice below.

#### 2026-12-13 21:12:44.000Z - Narrow DEC, DEC bbf412a7 not amended

The maintainer chose a narrow new DEC over Updates entries on existing DECs: the change of the frontmatter contract for all 15 doc types (BREAKING for consumer projects) gets its own DEC that amends only DEC bc5e18ad and is also the recorded decision for the parse-perf re-pin. DEC bbf412a7 is not amended or replaced: rejecting a non-current version on read does not stop a future migration tool from reading it, and an exact per-type value serves that purpose better. This reverses the DEC bbf412a7 part of the "Second refinement choices" entry below.

#### 2026-12-13 21:12:43.000Z - A missing version key is invalid

The maintainer decided: a doc whose frontmatter has no `version` attribute is not valid. This reverses the missing-key part of the "Second refinement choices" entry below. The check runs on read only (a validation context set by `parse_frontmatter`), so the write tools still build frontmatter without a `version` keyword (REQ-006 unchanged).

#### 2026-12-13 21:03:48.000Z - Second refinement choices

A doc without a `version` key is accepted and gets the key on its next write (today's behaviour; the maintainer asked to reject a wrong value, not a missing one). The error message keeps the expected value and fix instruction in front of the found value instead of limiting REQ-003 to short found values, so the cap can only cut the tail. For `models/md`, the new DEC replaces the "enabling future migrations" rationale of DEC bbf412a7 with "reject on read, repair by hand".

#### 2026-12-13 20:32:17.000Z - Plan refinement choices

The base class keeps `SCHEMA_VERSION = "1.0.0"` and each subclass redeclares `version`; the constants are removed in Phase 100 together with every importer (no deprecated aliases, because an explicit `1.0.0` would fail for uc/qa); the schemas carry `const` as well as `default`; this repository's own docs and fixtures are repaired by hand in the same PR; for svg, a `version`-only defect is fixed by hand in the block instead of with `adopt_svg`, so `status` and `classification` are kept.

#### 2026-12-13 19:51:24.000Z - Derive the version, strict read, override on write, no migration

The maintainer decided: the per-type version is derived from `SCHEMA_COMMENT_VERSION`; a wrong version is an error on read with a meaningful message; on write SpecMgr only makes sure that it writes the correct version; `mdformat` keeps the version as it is; existing docs are not migrated, an agent repairs them by hand with the help of the error message.

### Related PRs / Commits

- PR #308: https://github.com/dfch/biz.dfch.SpecMgr/pull/308
- 61b73102: Phase 100 (per-type frontmatter schema version, exact and mandatory on read)
- 1601e3b8: Phase 110 (write override, version exception in the repair workflows)
- 1f648388: Phase 120 (documentation, CHANGELOG BREAKING entry)
- b2db89e9: feature status set to `review`
- 03376591: Phase 130 (post-implementation review fixes)
- 2dc9e78e: Phase 140 (remaining review items)
- b24ac74a: Phase 150 (re-review fixes)
- df89788b: Phase 160 (third review fixes)
- cb2f8db2: Phase 170 (follow-up)
- Phase 180 (fourth review fixes): hash recorded at merge
