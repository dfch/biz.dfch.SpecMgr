---
created: '2026-12-23T10:04:10.738Z'
id: feat-326-related-artifacts
status: planning
type: feat
updated: '2026-12-23T11:54:39.229Z'
version: 1.0.0
---

# Feature: Related Artifacts for more types, every type a reference tag, minor schema versions with a schema history

## Plan

### Overview

Today a cross-reference between SpecMgr artifacts is validated only under a heading for its target type: `## Related Artifacts` holds `### Requirements`, `### Decisions`, `### Goals` and `### Risks` in `req`, `gol`, `dec` and `sop` (plus `### Sops` in `sop`). A reference to any other type (UC, PRB, QA, VCR, SYSRS, TXT, SVG, FEAT) has no structured place, and `rsk`, `prb`, `uc` and `vcr` have no structured reference section at all. Every new artifact type raises the question whether each holder needs one more sub-section.

This feature adds one shared, optional catch-all sub-section `### Other Artifacts` that accepts every reference tag, and an optional `## Related Artifacts` to four more types. The change is additive only: no section is replaced and every existing document still parses. The reference-tag vocabulary gets a single source and gains `SOP`, `TSK` and `SET`, so every artifact type can be referenced; a test keeps it complete for every future type. Because the schemas change, the changed types get a minor schema version (`1.0.0` -> `1.1.0`); for that, the exact version check of feat-307 becomes a semver read rule (same major, minor up to the current one), and every type gets a schema history resource that tells an agent what changed per version and how to convert a document. GitHub issue #326.

### Requirements

- REQ-001: One shared reference-tag vocabulary (the tag, the target domain and the id shape: UUID for every tag except `FEAT`) lives in `models/md/` and is the single source for the reference scanner (`general/tools/_references.py`), `set`'s `## Items` pattern, the new `### Other Artifacts` pattern and the `list_references` tool description. No code lists the tags by hand.
- REQ-002: `SOP`, `TSK` and `SET` are reference tags: the scanner extracts `SOP <uuid>`, `TSK <uuid>` and `SET <uuid>`, `list_references` resolves each to the target document's title and path (or a not-found row), the reference graph draws the edge to the target node with the palette entry the type already has as a source (`SOP` PowderBlue, `TSK` Honeydew, `SET` Wheat; the `specmgr://reference-graph` rulebook amended with a dated note), and `set`'s `## Items` accepts all three. This reverses feat-173 REQ-007 ("`SET` is not added to the shared reference-tag vocabulary"); a set item still never needs to point back to its set, and a set may list itself (no check).
- REQ-003: A test fails when a domain of the shared domain registry (`general/tools/_domains.py`) is neither in the reference-tag vocabulary nor in an explicit opt-out list in `models/md/` that names a reason per entry. After this feature the opt-out list is empty: all 15 types are reference tags.
- REQ-004: Every text that names the tags or their count follows the vocabulary: `server.py`'s docstring, the `set` model/tool/data texts (incl. `set_template.md`, `set_create_instructions.md` "a reference target for no one", `set_update_instructions.md`), `_reference_graph.py`, `general_reference_graph.md`, the `specmgr-refs` and `specmgr-set` skills and the `ref-finder` agent (and so the harness bundle), `README.md` and `AGENTS.md`. `tests/test_domain_count_wording.py` anchors the count at 15, also matches the `N-tag` and `N UUID tags` forms, and covers the markdown files named here; every prose list of the tags is pinned to the vocabulary by a test.
- REQ-005: A shared `OtherArtifactsBase` and `RelatedArtifactsBase` live in `models/md/common_sections.py`. `RelatedArtifactsBase` holds the optional sub-sections `### Requirements`, `### Decisions`, `### Goals`, `### Risks` and `### Other Artifacts`, in this order. Each domain declares its own concrete `OtherArtifacts` and `RelatedArtifacts` and re-declares every field with its own concrete sub-section classes (the RASCI precedent: headings derive from the runtime class name, so a field typed with a `...Base` class would look for "Requirements Base"); pydantic keeps the parent field order, which puts `sop`'s `### Sops` after `### Other Artifacts`.
- REQ-006: `### Other Artifacts` is a bullet list of `<TAG> <id>: <title>` items with optional notes and at least one item; the tag is uppercase and any tag of the REQ-001 vocabulary (including the tags that have their own sub-section); `FEAT` takes the full `feat-NNN-slug` or the bare `feat-NNN` (as `set`'s `## Items`); a duplicate `(tag, id)` within the list is rejected; the same reference in a typed sub-section is allowed. The error text names the item and the accepted tags (not the regex), and fits the 300-character `ValidateResult` cap with the item intact.
- REQ-007: `req`, `gol`, `dec` and `sop` gain the optional `### Other Artifacts` in their existing `## Related Artifacts`. Every existing document of these types parses unchanged.
- REQ-008: `rsk`, `prb`, `uc` (v2 only) and `vcr` gain an optional `## Related Artifacts` built on the same base, at a fixed position: `rsk` after `## Source`, before `## More Information`; `prb` after `## References`, before `## More Information`; `uc` after `## Open Issues`, before `## Related Information`; `vcr` after `## Acceptance Criteria`, before `## More Information`. `prb`'s free-form `## References` and `uc`'s `### Related Use Cases` stay unchanged.
- REQ-009: No other type gets a section: `sysrs`, `qa`, `tsk`, `txt`, `set` (apart from REQ-002), `svg` and `feat`.
- REQ-010: The heading tables `de.json` and `fr.json` translate `Other Artifacts` (`Weitere Artefakte`, `Autres artefacts`); the heading-table drift test and the closed-vocabulary tests stay green. The `specmgr://i18n` per-domain never-translate list names the reference-tag lines of `## Related Artifacts` for `rsk`, `prb`, `uc` and `vcr` and of `### Other Artifacts` for all eight types, with the closed-vocabulary test tokens.
- REQ-011: The templates, examples and `create_<d>`/`update_<d>` prompts of the eight section types show and explain the section (prefer a typed sub-section when one exists; use `### Other Artifacts` for every other type); the `set` prompts, template and example say that `SOP`, `TSK` and `SET` are accepted.
- REQ-012: Schema version rule (a new DEC amending DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919): a schema version is `MAJOR.MINOR.0` (no patch level). Each `<Type>Frontmatter` declares its current version explicitly; its major is checked at import against the type's `SCHEMA_COMMENT_VERSION` (`vN`), which stays `vN` across a minor bump (the schema `$comment` does not change). On read, a `version` with the same major and a minor up to the current one is accepted. Every SpecMgr write writes the current version (unchanged: each domain's `_write.py` already overrides `version`). The JSON schema of each type carries an `enum` of the accepted versions, derived from the schema history (REQ-015), instead of a `const`. `schema_version_from_token` is replaced; the decision on its name is recorded in the DEC.
- REQ-013: The version errors carry frozen text signatures, so a route can tell them apart (every one is still an error of `field 'version'`): a newer minor of the same major starts with `written with a newer schema version` and says to upgrade SpecMgr and not to edit the document, unless no newer SpecMgr wrote it (a hand edit), in which case set the line to the current version; a different major, a non-zero patch, a malformed, blank or missing value names the expected version and `specmgr://schema-history/{type}`. Every message has the fix first and the found value last, and fits the 300-character cap with the fix intact.
- REQ-014: Every place that gives version advice branches on the REQ-013 signatures, not on `field 'version'` alone: the `repair` prompt (`general_repair_instructions.md`, `general_repair_svg_instructions.md`), the `update_req`/`update_prb` recovery flows, `svg_update_instructions.md` and `svg_rules.md`, the OpenCode `doc-repairer` agent, `/repair` command, `repair` skill and `specmgr-svg` skill, `specmgr lint` (which prints `upgrade SpecMgr` instead of a `/repair` pointer for a newer-minor document), and `adopt_svg` (which refuses a stored file with a newer-minor error instead of writing a fresh block). `AGENTS.md`'s feat-307 paragraph and `.specmgr/conventions.md` describe the new rule.
- REQ-015: Every type has a packaged schema history (`<domain>/data/<d>_schema_history.md`, one entry per schema version, newest first: the version, what changed, which sections it introduced, whether an existing document must change, and the conversion steps), served by the resource template `specmgr://schema-history/{type}` (`text/markdown`) for all 15 types. Every conversion starts with: set only `version` to the current value and run `validate(full=True)`; convert the body only if that fails (pre-feat-307 documents carry revision-style versions such as `1.0.1`, and `uc`/`qa` documents may carry `1.0.0` with a body that already parses as v2). The history starts with the current versions (`1.0.0`; `uc` and `qa` `2.0.0` with their v1 -> v2 conversion). A test fails when a type's current version has no entry, or the entries are not newest first.
- REQ-016: The schema version of `req`, `gol`, `dec`, `sop`, `rsk`, `prb`, `vcr` and `set` becomes `1.1.0`, and of `uc` `2.1.0`, each with a schema history entry ("no change needed; the version is updated on the next write"), and the frontmatter of their packaged templates and examples moves to the new version. `sysrs`, `qa`, `tsk`, `txt`, `svg` and `feat` keep their version. Existing documents are not converted: a `1.0.0` document stays valid and moves to the new version on its next SpecMgr write. The version does not gate content: a `1.0.0` document that already uses a new section is accepted.
- REQ-017: `CHANGELOG.md`: the `[Unreleased]` feat-307 entry is amended in place (exact check -> semver read rule, `const` -> `enum`, the replaced `schema_version_from_token`), and an explicit "Upgrade notes" block (which `scripts/release.sh release-notes` carries into the GitHub release notes) says: upgrade every SpecMgr install (MCP servers included) together; a document that uses the new sections fails in SpecMgr 0.40.0 and older with a body-structure error (and a `uc` document at `2.1.0` with a version error, as `2.0.0` already does) and must not be repaired with such a release; the new `SOP`/`TSK`/`SET` tags also match path-like tokens such as `tsk-<uuid>`, as `dec-<uuid>` already does.

### Acceptance Criteria

- [ ] ACC-001: (REQ-001) A test proves that the scanner's tag group, `set`'s `## Items` patterns, the `### Other Artifacts` pattern and the `list_references` tool description are derived from the one vocabulary; an AST check finds no hand-listed tag alternation (regex or tuple) in `src/` outside the vocabulary module.
- [ ] ACC-002: (REQ-002) For each of `SOP`, `TSK`, `SET`: `list_references` on a document holding `<TAG> <uuid>` returns a resolved row for an existing target and a not-found row for a missing one; `get_reference_diagram` draws the edge to the target node in the type's palette colour; `parse_set` accepts an item with the tag.
- [ ] ACC-003: (REQ-003) The completeness test passes on the branch and fails when a domain is added to the registry without a vocabulary entry or an opt-out entry (checked with a monkeypatched registry); an opt-out entry without a reason fails it too.
- [ ] ACC-004: (REQ-004) `tests/test_domain_count_wording.py` anchors 15 and fails on a planted "12-tag" / "eleven UUID tags" text in a covered `.py` and `.md` file; the prose-list pins pass; `tests/opencode/test_skill_set.py` and `test_skill_specmgr_refs.py` pin the new wording.
- [ ] ACC-005: (REQ-005, REQ-006, REQ-007) For each of `req`, `gol`, `dec`, `sop`: a document with `### Other Artifacts` holding mixed tags (UUID tags, full and bare `FEAT` ids) parses; a malformed item, an unknown tag, a lowercase tag, a duplicate `(tag, id)` and an empty list are rejected with an error that names the item and fits the cap; every document of the type in `docs/` and every packaged example parses unchanged.
- [ ] ACC-006: (REQ-008) For each of `rsk`, `prb`, `uc`, `vcr`: a document with `## Related Artifacts` at the defined position parses, the section at another position is rejected, and a document without it parses as before.
- [ ] ACC-007: (REQ-009, REQ-016) The JSON schemas of `sysrs`, `qa`, `tsk`, `txt`, `svg` and `feat` differ from `dev` only in the `version` property (`enum` in place of `const`), and their `SCHEMA_VERSION` is unchanged.
- [ ] ACC-008: (REQ-010) A `de` and an `fr` variant using `### Weitere Artefakte` / `### Autres artefacts` parse to the canonical model; the heading-table drift test and the closed-vocabulary tests pass with the new never-translate entries.
- [ ] ACC-009: (REQ-011) The packaged templates and examples of the eight section types contain the section and parse; the prompt texts name `### Other Artifacts`; the `set` texts name the three new tags.
- [ ] ACC-010: (REQ-012) For one type of each major (`req`, `uc`): the current version and every older minor parse; every write tool writes the current version to a document that had an older minor (`update`, `edit`, `set_status` with a status change, `set_classification`, each also for a language variant); a major/token mismatch fails at import; the schema `enum` equals the versions of the schema history.
- [ ] ACC-011: (REQ-013) A newer minor fails with the `written with a newer schema version` signature; another major, `1.1.1`, a malformed, blank and missing version fail with the schema-history signature; every message keeps its fix within the 300-character cap (on every channel: `validate`, `get_<d>`, `list_<d>`, `parse_<d>`).
- [ ] ACC-012: (REQ-014) The text pins of every route named in REQ-014 carry the signature branches; no text tells an agent to set an older-minor `version` to the current one; `specmgr lint` prints `upgrade SpecMgr` for a newer-minor document; `adopt_svg` refuses a stored file with a newer-minor block and leaves it unchanged.
- [ ] ACC-013: (REQ-015) `specmgr://schema-history/{type}` returns the history for each of the 15 types and is an error for an unknown type; the completeness test fails for a type whose current version has no entry (checked with a monkeypatched version); each entry with conversion steps starts with the set-version-and-validate step.
- [ ] ACC-014: (REQ-016) The nine bumped types report the new version in their schema, templates and examples and write it; every document in `docs/` and `.specmgr/feat/` parses unchanged (`specmgr lint --all`).
- [ ] ACC-015: (REQ-017) The `[Unreleased]` section holds the amended feat-307 entry and the "Upgrade notes" block; at the release, the GitHub release notes carry the block.
- [ ] ACC-016: Quality gate: ruff, vulture (`whitelist.py` updated where needed), `reuse lint`, `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` (no drift after regeneration), `specmgr lint --all` and the full test suite pass; the eval plans under `evals/agent-test/plans/` expect the new versions.

### Scope

#### Included

- The shared tag vocabulary and its completeness test, `SOP`/`TSK`/`SET` as reference tags, every text that names the tags.
- The shared `RelatedArtifactsBase` and `### Other Artifacts`; `req`, `gol`, `dec`, `sop` (new sub-section); `rsk`, `prb`, `uc` v2, `vcr` (new section).
- The semver read rule for schema versions and its error signatures (new DEC), the adjusted version advice in every route, the schema history resource for all 15 types, the minor bumps of nine types.
- Templates, examples, prompts, de/fr heading tables, `specmgr://i18n`, the reference-graph rulebook, generated docs, the affected tests, goldens and eval plans.

#### Explicitly Out Of Scope

- `sysrs` (owner decision 2026-12-23), `qa`, `tsk`, `txt`, `svg` and `feat` get no section; `set` gets none either (it only accepts `SOP`/`TSK`/`SET` items).
- Replacing or removing any existing reference section.
- Converting the existing documents to the new versions (they convert on their next write).
- A conversion tool, and converting a document down to an older version.
- Gating content by version (a `1.0.0` document may use a new section).
- A check against a set that lists itself (risk accepted).
- Rewriting the existing path-like tokens (`tsk-<uuid>`, `sop-<uuid>`) that the new tags match.
- `uc` v1 (legacy schema).
- Fixing the `feat` example's `<uuid> (DEC)` format that the scanner cannot read (a separate issue).

### Dependencies

#### Depends On

- feat-307-per-type-schema-version (in review, merged to `dev`, not released): the per-type schema version that this feature turns into a semver rule. feat-307 and this feature must ship in the same release, so the exact check never reaches users; this feature must merge before the next release.
- feat-135-related-artifacts-risks (done): the shared cross-reference base classes and `validate_cross_reference_items`.
- feat-144-ref-artifact and feat-177-list-ref-feat (done): the reference scanner and the tag vocabulary.
- feat-197-i18n (done): the heading tables.

#### Blocks

- The next release (see feat-307 above).

### Design Notes

**Why the catch-all is a sub-section, not a second H2.** `req`, `gol`, `dec` and `sop` already have `## Related Artifacts`; a second H2 of the same name cannot exist. A new H3 inside it is the same additive step feat-135 took for `### Risks`. The four new holders get the same section shape, so one base class, one template snippet and one prompt instruction serve all eight types.

**Why `### Other Artifacts` accepts every tag.** Rejecting `REQ`/`DEC`/`GOL`/`RSK` in the catch-all would only make authors move lines. The prompts recommend the typed sub-section where one exists. A future tag is accepted without a schema change in any holder. The item rules (FEAT id shapes, duplicate check within the list) follow `set`'s `## Items`. The combined UUID-or-FEAT pattern needs a new builder next to `build_cross_reference_pattern`, which builds UUID tags only.

**Why the tag vocabulary lacks `SOP`, `TSK` and `SET` today.** feat-144 built the vocabulary from the tags the `sysrs`/`vcr` structured patterns validate as targets, plus `SYSRS`; it named `SOP`/`TSK` as "plausible future tag additions" that were never made. `TXT`, `SVG` and `FEAT` were added later by their own features. `SET` was left out on purpose by feat-173 (REQ-007): a set bundles items by forward references only, and nothing points back to a set. This feature adds all three: `sop` documents already write `SOP <uuid>` links (`### Sops`) that the graph cannot see, and a type that cannot be referenced at all is a gap, not a design. For `SET` the forward-only design stays: items still do not point back to a set, but any document may now name a set, and a set may list another set or itself (a self-loop is drawn as a cycle). The palette already has entries for all three (as source nodes), so no colour is added. The completeness test makes "every type is a tag" the default for every future type; a type that must not be a tag opts out by name with a reason. The model layer cannot import `general.tools`, which is why `set` lists its tags by hand today (`set/models/v1/body.py`); a vocabulary in `models/md/` removes that cause.

**Path-like tokens.** The scanner is case-insensitive and accepts a dash between tag and id, so `tsk-<uuid>` and `sop-<uuid>` in file names and paths become references (about 17 in `docs/` and `.specmgr/`, some pointing at deleted documents, which show as UNRESOLVED nodes). `dec-<uuid>` already behaves this way; accepted and documented (owner decision 2026-12-23).

**Schema version.** An optional section is backward compatible (every existing document still fits the new schema), so it is a minor bump in semver. feat-307 (not released) checks the version exactly, which would make every existing document fail on a bump (75 in this repo alone), so the read rule becomes semver: same major, minor up to the current one. There is no patch level (owner decision): a change that does not change what parses needs no version. The major stays tied to the `models/vN` folder, so a major bump is still a new model package. The version does not gate content (owner decision): it states the schema a document was last written with, and the schema history says which version introduced each section. Every write already goes through `model_dump() | {"version": SCHEMA_VERSION}` and read validation sits in one `MarkdownFrontmatter._validate_version`, so the rule changes in one place.

**Two version messages and their signatures.** An older document read by a newer SpecMgr: an older minor is accepted (no message); another major means "convert the document", with the schema history as the guide. A newer document read by an older SpecMgr: the install is too old, so the message is "upgrade SpecMgr" and the document must not be touched; only a hand-typed version (no newer SpecMgr wrote it) is set back. Both are errors of `field 'version'`, so every repair route must branch on the frozen signature (REQ-013), or it would downgrade a newer document. SpecMgr 0.40.0 and older accept any `1.x.y` version, so they do not reject `1.1.0`; they fail a document that uses a new section with a body-structure error, and their repair flow might delete the section: the upgrade notes warn against repairing with an old release.

**Schema history.** The data stays domain-first (`<domain>/data/`); one generic resource template in `general/resources/` serves it, so an error message can name one URI for every type (the `specmgr://i18n/headings/{language}` precedent). The schema `enum` of accepted versions is derived from the history entries, so the schema, the read rule and the history cannot drift apart. The completeness test makes it impossible to bump a version without its history entry.

**Tests and goldens that change.** The exact-rule pins (`tests/models/md/test_schema_version.py`, `tests/general/tools/test_schema_version_read_check.py`, and about 33 other test files that use `SCHEMA_VERSION`), the parse-performance goldens (`tests/test_parse_perf_golden.py`: the new optional fields change the model dumps of the rsk/prb/uc/vcr goldens and of the req/gol/dec/sop goldens with `## Related Artifacts`; re-recorded by the decision of 2026-12-23T11:54:39.229Z below), the resource total pin (`tests/test_schema_surface_registration.py`, 47 -> 48), the `rsk/tools/_sentinel.py` sentinel test, and the eval plans that expect `version equals '1.0.0'`/`'2.0.0'` (`evals/agent-test/plans/`).

### Related Decisions

- DEC 36905d5b-8057-4294-8665-c7eed5534db0 (dispatch-only domains; no new per-domain tools here)
- DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 (frontmatter `version` is the schema version of the type; amended by the new DEC of Phase 100)
- FEAT feat-173-req-iso29148-level-set (its REQ-007 "`SET` is not a reference tag" is reversed by REQ-002 and the new DEC)
- FEAT feat-275-svg (its `SVG`-era tag count and palette pins change)

### Task List

#### Phase 100: Schema version rule and DEC

- [ ] Task 100.100: Write the DEC that amends DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 with the REQ-012/REQ-013 rule and records the reference-tag rule of REQ-002/REQ-003 (every type is a tag unless it opts out; reverses feat-173 REQ-007).
- [ ] Task 100.110: Explicit per-type version constant checked against `SCHEMA_COMMENT_VERSION`, the semver read check in `MarkdownFrontmatter._validate_version`, the REQ-013 error signatures; replace `schema_version_from_token`; update the docstrings that state the exact rule (`models/md/frontmatter.py`, the 15 `<Type>Frontmatter` `version` docstrings, the 15 `create_<d>` docstrings, `qa/models/v2/parser.py` and `qa/models/v2/__init__.py`).
- [ ] Task 100.120: Amend the exact-rule tests (`tests/models/md/test_schema_version.py`, `tests/general/tools/test_schema_version_read_check.py`, every other test that pins the exact rule) and add the tests for ACC-010 (without the `enum` part) and ACC-011 (the schema-history URI is asserted as text; the resource follows in Phase 110).

#### Phase 110: Schema history resource

- [ ] Task 110.100: The 15 packaged `<d>_schema_history.md` files with the entries for the current versions (`uc`/`qa` with the v1 -> v2 conversion), each conversion starting with the set-version-and-validate step.
- [ ] Task 110.110: The resource template `specmgr://schema-history/{type}`; the schema `enum` derived from the history; `server.py` docstring; the resource total pin (47 -> 48).
- [ ] Task 110.120: The completeness test and the tests for ACC-013 and the `enum` part of ACC-010.

#### Phase 120: Version advice in every route

- [ ] Task 120.100: Branch on the REQ-013 signatures in the `repair` prompt, the `update_req`/`update_prb` recovery flows, `svg_update_instructions.md`, `svg_rules.md`, `doc-repairer`, `/repair`, the `repair` skill and the `specmgr-svg` skill; regenerate the harness bundle.
- [ ] Task 120.110: `specmgr lint` prints `upgrade SpecMgr` for a newer-minor document; `adopt_svg` refuses a stored file with a newer-minor error.
- [ ] Task 120.120: `AGENTS.md` feat-307 paragraph, `.specmgr/conventions.md`; tests for ACC-012.

#### Phase 130: Shared tag vocabulary, SOP/TSK/SET tags

- [ ] Task 130.100: Move the reference-tag vocabulary (tag, domain, id shape) into `models/md/` and derive the scanner's `_UUID_REFERENCE_TYPES`/`REFERENCE_TYPES`, its patterns, `set`'s `## Items` patterns and the `list_references` tool description from it; update `tests/set/models/v1/test_items_tag_vocabulary.py`.
- [ ] Task 130.110: Add `SOP`, `TSK` and `SET`: vocabulary entries, target resolvers in `_references.py` (from the existing `load_by_id`/`<d>_base_dir` of each domain), the dated amendment note in `general_reference_graph.md`.
- [ ] Task 130.120: Update every text of REQ-004 (`server.py`, the `set` model/tool/data texts, `_reference_graph.py`, the `specmgr-refs`/`specmgr-set` skills, `ref-finder`, `README.md`, `AGENTS.md` incl. feat-173's "`SET` is not a tag"); widen `tests/test_domain_count_wording.py` (anchor 15, `N-tag`/`N UUID tags`, markdown files); pin the prose lists; regenerate the harness bundle.
- [ ] Task 130.130: The opt-out list and the registry completeness test (REQ-003).
- [ ] Task 130.140: Tests for ACC-001 to ACC-004.

#### Phase 140: Shared base class and the four existing holders

- [ ] Task 140.100: Add `OtherArtifactsBase` (with the combined UUID-or-FEAT item pattern, the duplicate check and the short error text) and `RelatedArtifactsBase` to `models/md/common_sections.py`.
- [ ] Task 140.110: Add the concrete `OtherArtifacts` and the re-declared `RelatedArtifacts` to `req`, `gol`, `dec` and `sop` (`sop` keeps `### Sops` last).
- [ ] Task 140.120: Tests for ACC-005.

#### Phase 150: New Related Artifacts sections

- [ ] Task 150.100: Add the optional `## Related Artifacts` to `rsk`, `prb`, `uc` v2 and `vcr` at the REQ-008 positions.
- [ ] Task 150.110: Re-record the parse-performance goldens whose model dumps change (decision 2026-12-23T11:54:39.229Z); tests for ACC-006.

#### Phase 160: Templates, examples, prompts and i18n

- [ ] Task 160.100: Update the templates and examples of the eight section types and of `set`.
- [ ] Task 160.110: Update the `create_<d>`/`update_<d>` prompt texts of the eight section types and of `set`.
- [ ] Task 160.120: Add `Other Artifacts` to `de.json` and `fr.json`; the never-translate entries in `specmgr://i18n` and the closed-vocabulary tokens; tests for ACC-008 and ACC-009.

#### Phase 170: Schema version bumps

- [ ] Task 170.100: Bump `req`, `gol`, `dec`, `sop`, `rsk`, `prb`, `vcr`, `set` to `1.1.0` and `uc` to `2.1.0`, each with its schema history entry; move the frontmatter of their packaged templates and examples to the new version; update the `rsk` sentinel test.
- [ ] Task 170.110: Update the eval plans under `evals/agent-test/plans/` that expect the old versions; tests for ACC-007 and ACC-014.

#### Phase 180: Documentation and quality gate

- [ ] Task 180.100: `CHANGELOG.md`: amend the feat-307 entry in place, add the feature entry and the "Upgrade notes" block (REQ-017); check at the release that the release notes carry it (ACC-015).
- [ ] Task 180.110: `AGENTS.md`, `whitelist.py`; regenerate `docs/api/`, `docs/GENERATED.md`, `docs/MCP.md`, the schemas and the harness bundle.
- [ ] Task 180.120: Run the full quality gate (ACC-016).

## Progress

### Current Status

**As of 2026-12-23**: Planned and refined (one `feat-refiner` review, every finding applied). Issue #326 created, worktree `feat-326-related-artifacts` created from `origin/dev` (`da6fe96a`). No implementation yet.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-23T11:54:39.229Z - Refined

Applied the `feat-refiner` review: feat-307 is not released (latest tag v0.40.0 accepts any `1.x.y`), so the upgrade notes warn about body-structure errors in old releases instead of version advice; frozen error signatures so the repair routes do not downgrade a newer document; every route, text, test, golden and eval plan that the change touches is now named; the shared base class re-declares fields per domain; the `### Other Artifacts` item rules are fixed; feat-307 is a dependency. REQ and ACC ids were put in order and the phases renumbered from 100 (nothing was implemented or committed).

#### 2026-12-23T11:12:37.406Z - Schema versions added to the scope

Added the semver read rule, the schema history resource and the minor bumps; one feature with separate phases (owner decision). Issue title and body updated.

#### 2026-12-23T10:04:10.738Z - Created

Plan created from the analysis of the existing cross-reference sections in every type. Owner decisions: the catch-all name is `Related Artifacts` (the existing H2, with a new `### Other Artifacts` sub-section); add only, replace nothing; skip `sysrs`; add `SOP` as a reference tag.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-23T11:54:39.229Z - Refinement decisions

Owner decisions on the review: path-like tokens (`tsk-<uuid>`, `sop-<uuid>`) that the new tags match are accepted and documented; the version does not gate content; the SET reversal and the every-type-is-a-tag rule go into the same new DEC as the version rule; `### Other Artifacts` follows `set`'s item rules (full and bare `FEAT` ids, uppercase tags, duplicate `(tag, id)` within the list rejected, overlap with typed sub-sections allowed). The parse-performance goldens whose model dumps change only by the new optional fields are re-recorded in Phase 150 (this entry is the recorded decision AGENTS.md requires).

#### 2026-12-23T11:31:05.512Z - Self-referencing set, upgrade notes

Owner decisions: a set that lists itself is accepted, no check (risk accepted). The upgrade warnings go into an "Upgrade notes" block of the CHANGELOG, which the release script carries into the release notes.

#### 2026-12-23T11:12:37.406Z - Minor schema versions, no patch level, schema history

Owner decisions: the changed types get a minor bump (`set` included, since its `## Items` changes); the read rule becomes semver (same major, minor up to the current one); there is no patch level; existing documents convert on their next write; every type gets a schema history resource with the conversion steps per version; everything stays in this one feature, in separate phases.

#### 2026-12-23T10:41:02.115Z - TSK and SET as reference tags, completeness test

Owner decision: `TSK` and `SET` become reference tags too (reversing feat-173 REQ-007 for `SET`), and a test makes every registry domain a tag unless it opts out explicitly with a reason. Supersedes the "`TSK` and `SET` stay out" part of the entry below.

#### 2026-12-23T10:04:10.738Z - Scope of types and SOP tag

Add `### Other Artifacts` to `req`/`gol`/`dec`/`sop` and a new `## Related Artifacts` to `rsk`/`prb`/`uc`/`vcr`; no section in `sysrs` (owner decision), `qa`, `tsk`, `txt`, `set`, `svg`, `feat`. Add `SOP` to the reference-tag vocabulary in this feature; `TSK` and `SET` stay out.
