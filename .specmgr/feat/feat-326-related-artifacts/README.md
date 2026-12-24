---
created: '2026-12-23T10:04:10.738Z'
id: feat-326-related-artifacts
status: planning
type: feat
updated: '2026-12-24T20:02:20.393Z'
version: 1.0.0
---

# Feature: Related Artifacts for more types, every type a reference tag, minor schema versions with a schema history

## Plan

### Overview

Today a cross-reference between SpecMgr artifacts is validated only under a heading for its target type: `## Related Artifacts` holds `### Requirements`, `### Decisions`, `### Goals` and `### Risks` in `req`, `gol`, `dec` and `sop` (plus `### Sops` in `sop`). A reference to any other type (UC, PRB, QA, VCR, SYSRS, TXT, SVG, FEAT) has no structured place, and `rsk`, `prb`, `uc` and `vcr` have no structured reference section at all. Every new artifact type raises the question whether each holder needs one more sub-section.

This feature adds one shared, optional catch-all sub-section `### Other Artifacts` that accepts every reference tag, and an optional `## Related Artifacts` to four more types. The change is additive only: no section is replaced and every existing document still parses. The reference-tag vocabulary gets a single source and gains `SOP`, `TSK` and `SET`, so every artifact type can be referenced; a test keeps it complete for every future type. Because the schemas change, the changed types get a minor schema version (`1.0.0` -> `1.1.0`); for that, the exact version check of feat-307 becomes a rule over the versions of the current major that the type's schema history lists, and every type gets a schema history resource that tells an agent what changed per version and how to convert a document. GitHub issue #326.

### Requirements

- REQ-001: One shared reference-tag vocabulary (the tag, the target domain and the id shape: UUID for every tag except `FEAT`) lives in `models/md/` and is the single source for the reference scanner (`general/tools/_references.py`), `set`'s `## Items` pattern, the new `### Other Artifacts` pattern and the `list_references` tool description. Forbidden in `src/`: an alternation (in a regex string) or a tuple/list of three or more uppercase tag strings of the vocabulary that is not derived from, or asserted against, the vocabulary. The check looks at uppercase tag tokens only, so lists of lowercase domain names (`WHOLE_BODY_DOMAINS`, `LANGUAGE_AWARE_DOMAINS`, the `type` `Literal` of the tools) are out of its reach; the scanner's lowercase list is covered by being derived from the vocabulary (ACC-001). Allowed: patterns for one or two tags with a domain meaning (`vcr`'s `(REQ|UC)`, the single-tag patterns of `sysrs` and `models/md/common_sections.py`); `_TARGET_RESOLVERS` (checked by its import-time assert); and the tables of the import-free `general/models/reference_graph.py` (`_PALETTE` without `UNRESOLVED`, `_DOMAIN_ORDER`), which a test keeps equal to the vocabulary, since that module must not import it.
- REQ-002: `SOP`, `TSK` and `SET` are reference tags: the scanner extracts `SOP <uuid>`, `TSK <uuid>` and `SET <uuid>`, `list_references` resolves each to the target document's title and path (or a not-found row), the reference graph draws the edge to the target node with the palette entry the type already has as a source (`SOP` PowderBlue, `TSK` Honeydew, `SET` Wheat; the `specmgr://reference-graph` rulebook amended with a dated note), and `set`'s `## Items` accepts all three. This reverses feat-173 REQ-007 ("`SET` is not added to the shared reference-tag vocabulary"); a set item still never needs to point back to its set, and a set may list itself (no check).
- REQ-003: A test fails when a domain of the shared domain registry (`general/tools/_domains.py`) is neither in the reference-tag vocabulary nor in an explicit opt-out list in `models/md/` that names a reason per entry. After this feature the opt-out list is empty: all 15 types are reference tags.
- REQ-004: Every text that names the tags or their count follows the vocabulary. Known places: `server.py`'s docstring; the `set` texts (`set/__init__.py`, `set/models/v1/body.py`, `set/resources/set_example.py`, `set/tools/get_set_example.py`, `set/prompts/create_set.py`, `set_template.md`, `set_create_instructions.md` "a reference target for no one", `set_update_instructions.md`); `general/models/reference.py` (`ReferenceRow.type`, which also lacks `svg` today); `_reference_graph.py`; `general_reference_graph.md`; `general_i18n.md` (the `set` row, "the 12 reference tags"); `general_translate_artifact_instructions.md`; `svg/data/svg_rules.md` ("one of the 12 reference tags"); the `specmgr-refs` and `specmgr-set` skills and the `ref-finder` agent (and so the harness bundle); `README.md`; `AGENTS.md`. `tests/test_domain_count_wording.py` anchors the count at 15, also matches the `N-tag` and `N UUID tags` forms, and scans every packaged `data/*.md`, every `.opencode/**/*.md`, `README.md` and `AGENTS.md` in addition to `src/**/*.py`; every prose list of the tags is pinned to the vocabulary by a test.
- REQ-005: A shared `OtherArtifactsBase` and `RelatedArtifactsBase` live in `models/md/common_sections.py`. `RelatedArtifactsBase` holds the optional sub-sections `### Requirements`, `### Decisions`, `### Goals`, `### Risks` and `### Other Artifacts`, in this order. Each domain declares its own concrete `OtherArtifacts` and `RelatedArtifacts` and re-declares every field with its own concrete sub-section classes (the RASCI precedent: headings derive from the runtime class name, so a field typed with a `...Base` class would look for "Requirements Base"); pydantic keeps the parent field order, which puts `sop`'s `### Sops` after `### Other Artifacts`.
- REQ-006: `### Other Artifacts` is a bullet list of `<TAG> <id>: <title>` items with optional notes and at least one item; the tag is uppercase and any tag of the REQ-001 vocabulary (including the tags that have their own sub-section); `FEAT` takes the full `feat-NNN-slug` or the bare `feat-NNN` (as `set`'s `## Items`); a duplicate `(tag, id)` within the list is rejected; the same reference in a typed sub-section is allowed. The error names the item by its 1-based position and its first 40 characters (owner decision 2026-12-23), then the accepted tags (not the regex), and fits the 300-character `ValidateResult` cap on the capped channels in the worst case (the longest domain name and wrapping, the full tag list, a 200-character title).
- REQ-007: `req`, `gol`, `dec` and `sop` gain the optional `### Other Artifacts` in their existing `## Related Artifacts`. Every existing document of these types parses unchanged.
- REQ-008: `rsk`, `prb`, `uc` (v2 only) and `vcr` gain an optional `## Related Artifacts` built on the same base, at a fixed position: `rsk` after `## Source`, before `## More Information`; `prb` after `## References`, before `## More Information`; `uc` after `## Open Issues`, before `## Related Information`; `vcr` after `## Acceptance Criteria`, before `## More Information`. `prb`'s free-form `## References` and `uc`'s `### Related Use Cases` stay unchanged. The UC rulebook `uc/data/uc_plantuml.md` §2.12 ("Ignored content (closed list)") gains `## Related Artifacts` with a dated amendment note; the UC diagram goldens (`tests/fixtures/uc-diagrams/`) stay byte-identical.
- REQ-009: No other type gets a section: `sysrs`, `qa`, `tsk`, `txt`, `set` (apart from REQ-002), `svg` and `feat`.
- REQ-010: The heading tables `de.json` and `fr.json` translate `Other Artifacts` (`Weitere Artefakte`, `Autres artefacts`); the heading-table drift test and the closed-vocabulary tests stay green. The `specmgr://i18n` per-domain never-translate list names the reference-tag lines of `## Related Artifacts` for `rsk`, `prb`, `uc` and `vcr` and of `### Other Artifacts` for all eight types, with the closed-vocabulary test tokens.
- REQ-011: The templates, examples and `create_<d>`/`update_<d>` prompts of the eight section types show and explain the section (prefer a typed sub-section when one exists; use `### Other Artifacts` for every other type); the `set` prompts, template and example say that `SOP`, `TSK` and `SET` are accepted.
- REQ-012: Schema version rule (a new DEC amending DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919). A schema version has the grammar `^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.0$` (no patch level: the patch is always `0`). Each `<Type>Frontmatter` declares its current version explicitly; its major is checked at import against the type's `SCHEMA_COMMENT_VERSION` (`vN`), which stays `vN` across a minor bump (the schema `$comment` does not change). The accepted versions of a type are exactly the versions its schema history (REQ-015) lists for the current major (owner decision 2026-12-23), so the read rule, the JSON schema and the history are one set from one source; the explicit constant must equal the newest history entry of the current major (checked when the history is loaded and by the format test), so it cannot drift from the history: the JSON schema of each type carries them as the `enum` of `version` (in place of `const`), from the same phase on as the read rule. Every SpecMgr write writes the current version (unchanged: each domain's `_write.py` already overrides `version`); a `set_status` with an unchanged status writes nothing, so an older version stays. Each `<Type>Frontmatter` names its history file in a class variable (package and file name); the shared validator loads it lazily on the first validation, never at class definition (the domain package is only partly initialized then), and caches the parsed history per type under a lock (the `heading_table.py` precedent); a test-only class can inject a history. `schema_version_from_token` is replaced; the decision on its name is recorded in the DEC.
- REQ-013: Version errors are checked in this order and carry frozen signatures, which a route finds by substring (every one is still an error of `field 'version'`). (1) Missing, blank, not a string, or not matching the REQ-012 grammar (e.g. `1.1`, `1.01.0`, `v1.1.0`, `1.2.1`, a YAML float): the history signature. (2) A major or minor higher than any accepted version (a newer major, or a newer minor of the current major): the newer signature. (3) An older major, or a version of the current major that the history does not list: the history signature. The newer signature is the fixed text `written with a newer schema version`, then the fix (upgrade SpecMgr and do not edit the document; if no newer SpecMgr wrote it, a hand edit, ask the user, and on confirmation set the line to the current version), the found value last. The history signature is the fixed text `not a version in the schema history`, then the expected version, the URI `specmgr://schema-history/<type>` and the fix, the found value last; routes may also match the fixed URI prefix `specmgr://schema-history/`. The exact texts are frozen in the new DEC, with a budget of 150 characters for signature, fix and found value of a short value (the `sysrs` wrapping in front of the validator text takes about 142 characters with a three-digit line number). In each the validator's own text (after pydantic's `Value error, `) starts with the signature. The signature and the fix appear verbatim on `get_<d>`/`list_<d>` (uncapped `ParseFailureResult.error`) and within 300 characters on `validate`/`parse_<d>`/`create_<d>` and the error channels of `update`/`edit`, in the worst case (`sysrs`, a three-digit line number).
- REQ-014: Every place that gives version or repair advice branches on the REQ-013 signatures, not on `field 'version'` alone. For the newer signature it stops: it asks the user (the `question` tool) whether a newer SpecMgr wrote the document; newer SpecMgr: upgrade, touch nothing; hand edit: set only the `version` line to the current version; unsure: change nothing. For the history signature it follows the schema history. For a body error about an unknown section it says the section may come from a newer SpecMgr, asks before removing a section, and never deletes a reference section just to make `validate` pass. The places: the `repair` prompt (`general_repair_instructions.md`, `general_repair_svg_instructions.md`, and the prompt description and module comment in `general/prompts/repair.py`); the `update_req`/`update_prb` recovery flows (data files and the module docstrings and descriptions of `req/prompts/update_req.py` and `prb/prompts/update_prb.py`; a newer-signature error stops the loop at once and does not count as a repair attempt of the feat-306 exit rule); the `<d>_update_instructions.md` of `dec`, `feat`, `gol`, `qa`, `rsk`, `set`, `sop`, `sysrs`, `tsk`, `txt`, `uc` and `vcr`; `svg_update_instructions.md` and `svg_rules.md`; the OpenCode `doc-repairer` agent, `/repair` command, `repair` skill and `specmgr-svg` skill; `specmgr lint` (a newer-signature document stays a `failed` document, exit 1, with an `upgrade SpecMgr` line in place of the `/repair` pointer, detected structurally like `adopt_svg`); and `adopt_svg`, which on a stored file whose block fails with the newer signature writes nothing and returns a non-raising `ValidateResult` (`valid=False`, the signature message), detected structurally (a dedicated error type or the pydantic error context of the version validator), not by text matching; its tool description and docstring (`svg/tools/adopt_svg.py`) describe it. `AGENTS.md` (the feat-307 paragraph, the `prb` and `svg` bullets, the `general/` repair text, the `.specmgr/` frontmatter bullet) and `.specmgr/conventions.md` describe the new rule.
- REQ-015: Every type has a packaged schema history (`<domain>/data/<d>_schema_history.md`), served by the resource template `specmgr://schema-history/{type}` (`text/markdown`) for all 15 types; no tool (owner decision 2026-12-23; the new DEC records why the resource is enough although DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3 moved the schemas to tools: every version error names the URI, so an agent reaches it from the error). File format: an H1, then one `## <version>` entry per schema version, newest first, each with the fixed sub-headings `### What Changed`, `### Sections Introduced`, `### Existing Documents` (must they change) and `### Conversion`. Every conversion starts with: set only `version` to the current value and run `validate(full=True)`; convert the body only if that fails (pre-feat-307 documents carry revision-style versions such as `1.0.1`, and `uc`/`qa` documents may carry `1.0.0` with a body that already parses as v2). One standard-library loader in the models layer (`models/md/`, reading the packaged file through `importlib.resources`, the `heading_table.py` precedent) parses it for the accepted versions; the history starts with the current versions (`1.0.0`; `uc` and `qa` `2.0.0` with their v1 -> v2 conversion). A test parses every history file and fails when the format is broken, the entries are not newest first, or a type's current version has no entry.
- REQ-016: The schema version of `req`, `gol`, `dec`, `sop`, `rsk`, `prb`, `vcr` and `set` becomes `1.1.0`, and of `uc` `2.1.0`, each with a schema history entry ("no change needed; the version is updated on the next write"), and the frontmatter of their packaged templates and examples moves to the new version. `sysrs`, `qa`, `tsk`, `txt`, `svg` and `feat` keep their version. Existing documents are not converted: a `1.0.0` document stays valid and moves to the new version on its next SpecMgr write. The version does not gate content: a `1.0.0` document that already uses a new section is accepted.
- REQ-017: `CHANGELOG.md`: the `[Unreleased]` feat-307 entry is amended in place (exact check -> history-based read rule, `const` -> `enum`, the replaced `schema_version_from_token`), and an explicit "Upgrade notes" block (which `scripts/release.sh release-notes` carries into the GitHub release notes) says: upgrade every SpecMgr install (MCP servers included) together; a document that uses the new sections, or a `set` whose `## Items` uses `SOP`/`TSK`/`SET`, fails in SpecMgr 0.40.0 and older with a body-structure error (and a `uc` document at `2.1.0` with a version error, as `2.0.0` already does) and must not be repaired with such a release; documents whose version was raised by hand under 0.40.0 or older (e.g. `1.4.0`) are reported as written with a newer schema version, and their `version` line is set to the current version by hand once the user confirms; the new `SOP`/`TSK`/`SET` tags also match path-like tokens such as `tsk-<uuid>`, as `dec-<uuid>` already does.

### Acceptance Criteria

- [ ] ACC-001: (REQ-001) A test proves that the scanner's tag group, `set`'s `## Items` patterns, the `### Other Artifacts` pattern and the `list_references` tool description are derived from the one vocabulary; an AST check finds no forbidden tag list (REQ-001) in `src/`, fails on a planted forbidden list, and passes each listed exception; a test keeps `_PALETTE` (without `UNRESOLVED`) and `_DOMAIN_ORDER` equal to the vocabulary.
- [ ] ACC-002: (REQ-002) For each of `SOP`, `TSK`, `SET`: `list_references` on a document holding `<TAG> <uuid>` returns a resolved row for an existing target and a not-found row for a missing one; `get_reference_diagram` draws the edge to the target node in the type's palette colour; `parse_set` accepts an item with the tag; a test pins the dated amendment note in `general_reference_graph.md`.
- [ ] ACC-003: (REQ-003) The completeness test passes on the branch and fails when a domain is added to the registry without a vocabulary entry or an opt-out entry (checked with a monkeypatched registry); an opt-out entry without a reason fails it too.
- [ ] ACC-004: (REQ-004) `tests/test_domain_count_wording.py` anchors 15 and fails on a planted "12-tag" / "eleven UUID tags" text in a scanned `.py` and `.md` file; the prose-list pins pass; `tests/opencode/test_skill_set.py`, `test_skill_specmgr_refs.py` and `tests/general/resources/test_i18n.py` pin the new wording.
- [ ] ACC-005: (REQ-005, REQ-006, REQ-007) For each of `req`, `gol`, `dec`, `sop`: a document with `### Other Artifacts` holding mixed tags (UUID tags, full and bare `FEAT` ids) parses; a malformed item, an unknown tag, a lowercase tag, a duplicate `(tag, id)` and an empty list are rejected with an error that names the item's position and first 40 characters; the worst-case error of REQ-006 fits the cap; every document of the type in `docs/` and every packaged example parses unchanged.
- [ ] ACC-006: (REQ-008) For each of `rsk`, `prb`, `uc`, `vcr`: a document with `## Related Artifacts` at the defined position parses, the section at another position is rejected, and a document without it parses as before; the UC rulebook carries the amendment and the UC diagram goldens are unchanged.
- [ ] ACC-007: (REQ-009, REQ-016) The JSON schemas of `sysrs`, `qa`, `tsk`, `txt`, `svg` and `feat` differ from the branch base only in the `version` property (`enum` in place of `const`) and the frontmatter description; their `SCHEMA_VERSION` is unchanged.
- [ ] ACC-008: (REQ-010) A `de` and an `fr` variant using `### Weitere Artefakte` / `### Autres artefacts` parse to the canonical model; the heading-table drift test and the closed-vocabulary tests pass with the new never-translate entries.
- [ ] ACC-009: (REQ-011) The packaged templates and examples of the eight section types contain the section and parse; the prompt texts name `### Other Artifacts`; the `set` texts name the three new tags.
- [ ] ACC-010: (REQ-012) With a test-only frontmatter class whose history lists two minors of one major: both versions parse; every write tool writes the current version to a document at the older version (`update`, `edit`, `set_status` with a status change, `set_classification`, each also for a language variant), and `set_status` with an unchanged status leaves it; a major/token mismatch fails at import; the schema `enum` equals the history versions of the current major (for `uc`/`qa` without `1.0.0`). In Phase 170 the same write checks pass on real documents (`req` `1.0.0` -> `1.1.0`, `uc` `2.0.0` -> `2.1.0`).
- [ ] ACC-011: (REQ-013) A newer minor and a newer major fail with the newer signature; an older major, an unlisted version, `1.1.1`, `1.2.1`, `1.1`, `1.01.0`, `v1.1.0`, a YAML float, a blank and a missing version fail with the history signature (the order of REQ-013 decides each compound case); signature and fix appear verbatim on `get_<d>`/`list_<d>` and within 300 characters on `validate`/`parse_<d>`/`create_<d>` in the worst case of REQ-013.
- [ ] ACC-012: (REQ-014) The text pins of every place named in REQ-014 carry the signature branches, the ask-the-user step and the unknown-section rule (`tests/general/test_schema_version_workflow_texts.py`, `test_update_recovery_stop_rule.py`, `tests/req/prompts/test_update_req.py`, `tests/prb/prompts/test_update_prb.py`, the opencode skill tests); no text tells an agent to set a `version` on any `field 'version'` error without the branch; `specmgr lint` reports a newer-signature document as failed with exit 1 and `upgrade SpecMgr` (`tests/commands/test_lint.py`); `adopt_svg` returns the `ValidateResult` for a stored file with a newer-signature block and leaves it unchanged.
- [ ] ACC-013: (REQ-015) `specmgr://schema-history/{type}` returns the history for each of the 15 types and is an error for an unknown type; the format test parses every history file; the completeness test fails for a type whose current version has no entry, and for a type whose explicit constant is not the newest entry of its major (both checked with a monkeypatched version or history); each conversion starts with the set-version-and-validate step.
- [ ] ACC-014: (REQ-016) The nine bumped types report the new version in their schema, templates and examples and write it; every document in `docs/` and `.specmgr/feat/` parses unchanged (`specmgr lint --all`); the archived ADRs at `1.4.0`/`1.6.0` in `docs/archive/` are not linted and their versions are not touched.
- [ ] ACC-015: (REQ-017) The `[Unreleased]` section holds the amended feat-307 entry and the "Upgrade notes" block; at the release, the GitHub release notes carry the block.
- [ ] ACC-016: Quality gate: ruff, vulture (`whitelist.py` updated where needed), `reuse lint`, `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` (no drift after regeneration), `specmgr lint --all` and the full test suite pass; the eval plans under `evals/agent-test/plans/` expect the new versions.
- [ ] ACC-017: (REQ-012) A non-raw `get_<d>` and a `parse_<d>` of a document at an older accepted version pass the MCP SDK output-schema validation (`tests/test_mcp_output_schema_satisfiability.py` extended), from Phase 100 on.

### Scope

#### Included

- The shared tag vocabulary and its completeness test, `SOP`/`TSK`/`SET` as reference tags, every text that names the tags.
- The shared `RelatedArtifactsBase` and `### Other Artifacts`; `req`, `gol`, `dec`, `sop` (new sub-section); `rsk`, `prb`, `uc` v2, `vcr` (new section); the UC rulebook amendment.
- The history-based read rule for schema versions and its error signatures (new DEC), the adjusted version and repair advice in every place, the schema history resource for all 15 types, the minor bumps of nine types.
- Templates, examples, prompts, de/fr heading tables, `specmgr://i18n`, the reference-graph rulebook, generated docs, the affected tests, goldens and eval plans.

#### Explicitly Out Of Scope

- `sysrs` (owner decision 2026-12-23), `qa`, `tsk`, `txt`, `svg` and `feat` get no section; `set` gets none either (it only accepts `SOP`/`TSK`/`SET` items).
- Replacing or removing any existing reference section.
- Converting the existing documents to the new versions (they convert on their next write).
- A conversion tool, a schema-history tool, and converting a document down to an older version.
- Gating content by version (a `1.0.0` document may use a new section).
- A check against a set that lists itself (risk accepted).
- Rewriting the existing path-like tokens (`tsk-<uuid>`, `sop-<uuid>`) that the new tags match.
- `uc` v1 (legacy schema).
- Fixing the `feat` example's `<uuid> (DEC)` format that the scanner cannot read (a separate issue).

### Dependencies

#### Depends On

- FEAT feat-307-per-type-schema-version (in review, merged to `dev`, not released): the per-type schema version that this feature turns into a history-based rule. feat-307 and this feature must ship in the same release, so the exact check never reaches users; this feature must merge before the next release.
- FEAT feat-306-update-recovery-exit (done): the exit rule of the `update_req`/`update_prb` recovery loops that REQ-014 extends.
- FEAT feat-135-related-artifacts-risks (done): the shared cross-reference base classes and `validate_cross_reference_items`.
- FEAT feat-144-ref-artifact and FEAT feat-177-list-ref-feat (done): the reference scanner and the tag vocabulary.
- FEAT feat-197-i18n (done): the heading tables.

#### Blocks

- The next release (see feat-307 above).

### Design Notes

**Why the catch-all is a sub-section, not a second H2.** `req`, `gol`, `dec` and `sop` already have `## Related Artifacts`; a second H2 of the same name cannot exist. A new H3 inside it is the same additive step feat-135 took for `### Risks`. The four new holders get the same section shape, so one base class, one template snippet and one prompt instruction serve all eight types.

**Why `### Other Artifacts` accepts every tag.** Rejecting `REQ`/`DEC`/`GOL`/`RSK` in the catch-all would only make authors move lines. The prompts recommend the typed sub-section where one exists. A future tag is accepted without a schema change in any holder. The item rules (FEAT id shapes, duplicate check within the list) follow `set`'s `## Items`. The combined UUID-or-FEAT pattern needs a new builder next to `build_cross_reference_pattern`, which builds UUID tags only. The error cannot quote the whole item within the 300-character cap (the wrapping in front of a body cross-reference error takes about 70 characters, the tag list about 80), so it names the position and the first 40 characters.

**Why the tag vocabulary lacks `SOP`, `TSK` and `SET` today.** feat-144 built the vocabulary from the tags the `sysrs`/`vcr` structured patterns validate as targets, plus `SYSRS`; it named `SOP`/`TSK` as "plausible future tag additions" that were never made. `TXT`, `SVG` and `FEAT` were added later by their own features. `SET` was left out on purpose by feat-173 (REQ-007): a set bundles items by forward references only, and nothing points back to a set. This feature adds all three: `sop` documents already write `SOP <uuid>` links (`### Sops`) that the graph cannot see, and a type that cannot be referenced at all is a gap, not a design. For `SET` the forward-only design stays: items still do not point back to a set, but any document may now name a set, and a set may list another set or itself (a self-loop is drawn as a cycle). The palette already has entries for all three (as source nodes), so no colour is added. The completeness test makes "every type is a tag" the default for every future type; a type that must not be a tag opts out by name with a reason. The model layer cannot import `general.tools`, which is why `set` lists its tags by hand today (`set/models/v1/body.py`); a vocabulary in `models/md/` removes that cause.

**Path-like tokens.** The scanner is case-insensitive and accepts a dash between tag and id, so `tsk-<uuid>` and `sop-<uuid>` in file names and paths become references, some pointing at deleted documents, which show as UNRESOLVED nodes. `dec-<uuid>` already behaves this way; accepted and documented (owner decision 2026-12-23).

**Schema version.** An optional section is backward compatible (every existing document still fits the new schema), so it is a minor bump in semver. feat-307 (not released) checks the version exactly, which would make every existing document fail on a bump (75 in this repo alone). The accepted versions are the history entries of the current major (owner decision 2026-12-23): one source for the read rule, the JSON-schema `enum` and the documentation, so they cannot drift apart, and the `enum` must change in the same phase as the rule, because the `version` schema is part of every `get_<d>` tool's MCP output schema, which the client validates (the feat-189 incident). There is no patch level (owner decision): a change that does not change what parses needs no version. The major stays tied to the `models/vN` folder, so a major bump is still a new model package. The version does not gate content (owner decision): it states the schema a document was last written with, and the schema history says which version introduced each section. Every write already goes through `model_dump() | {"version": SCHEMA_VERSION}` and read validation sits in one `MarkdownFrontmatter._validate_version`, so the rule changes in one place.

**Version messages and their signatures.** A document read by a SpecMgr that knows a newer schema: an older accepted version needs no message; an older major or an unlisted version means "convert", with the schema history as the guide. A document whose version is newer than the running SpecMgr knows (a newer minor or a newer major): either a newer SpecMgr wrote it, and the install must be upgraded without touching the document, or the version was raised by hand (agents did that under 0.40.0, which accepted any `1.x.y`; this repo holds `1.4.0` and `1.6.0` in `docs/archive/adr/`). Nothing in the document tells the two apart, so the routes ask the user (owner decision 2026-12-23). Both are errors of `field 'version'`, so every route must branch on the frozen signature (REQ-013), or it would downgrade a newer document. The validator text starts with the signature, but the message the agent sees starts with the pydantic and tool wrapping (about 142 characters for a `sysrs` frontmatter error with a three-digit line number, twice the wrapping of a body error), so routes match by substring and the worst case is pinned by a test. Content from a newer schema without a newer version (hand-written from a newer template, a merge, a repair that kept `version`) fails with a plain body error and carries no version signal; the routes therefore never delete an unknown or reference section only to make `validate` pass. SpecMgr 0.40.0 and older accept any `1.x.y` version, so they do not reject `1.1.0`; they fail a document that uses a new section with a body-structure error, and their repair flow might delete the section: the upgrade notes warn against repairing with an old release.

**Schema history.** The data stays domain-first (`<domain>/data/`); one generic resource template in `general/resources/` serves it, so an error message can name one URI for every type (the `specmgr://i18n/headings/{language}` precedent). No tool (owner decision): DEC 112b6498 found that agents rarely read resources on their own, but here every version error names the URI, so the agent reaches the resource from the error; the new DEC records this. The loader lives in the models layer, because the frontmatter validator needs the accepted versions and the models layer cannot import `general`.

**Tests and goldens that change.** The exact-rule pins (`tests/models/md/test_schema_version.py`, `tests/general/tools/test_schema_version_read_check.py`, and the other test files that use `SCHEMA_VERSION`), the parse-performance goldens (`tests/test_parse_perf_golden.py`: the new optional fields change the model dumps of the rsk/prb/uc/vcr goldens and of the req/gol/dec/sop goldens with `## Related Artifacts`; re-recorded by the decision of 2026-12-23T11:54:39.229Z below), the resource total pin (`tests/test_schema_surface_registration.py`, 47 -> 48), the output-schema satisfiability test, the `rsk/tools/_sentinel.py` sentinel test, and the eval plans that expect `version equals '1.0.0'`/`'2.0.0'` (`evals/agent-test/plans/`).

### Related Decisions

- DEC 36905d5b-8057-4294-8665-c7eed5534db0 (dispatch-only domains; no new per-domain tools here)
- DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 (frontmatter `version` is the schema version of the type; amended by the new DEC of Phase 100)
- DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3 (schema resources became tools; the new DEC records why the schema history stays a resource)
- FEAT feat-173-req-iso29148-level-set (its REQ-007 "`SET` is not a reference tag" is reversed by REQ-002 and the new DEC)
- FEAT feat-275-svg (its `SVG`-era tag count and palette pins change)

### Task List

#### Phase 100: Schema version rule, schema history data and DEC

- [ ] Task 100.100: Write the DEC that amends DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 with the REQ-012/REQ-013 rule, records the reference-tag rule of REQ-002/REQ-003 (every type is a tag unless it opts out; reverses feat-173 REQ-007) and why the schema history is a resource only, and freezes the exact texts of both signatures within the REQ-013 budget; add an Updates pointer entry to DEC c9bd618f and a note to feat-173's plan.
- [ ] Task 100.105: The schema-history format, the 15 packaged `<d>_schema_history.md` files with the entries for the current versions (`uc`/`qa` with the v1 -> v2 conversion, each conversion starting with the set-version-and-validate step), the models-layer loader and the format test.
- [ ] Task 100.110: Explicit per-type version constant checked against `SCHEMA_COMMENT_VERSION`; the history-based read check with the REQ-012 grammar and the REQ-013 order and signatures in `MarkdownFrontmatter._validate_version`; the JSON-schema `enum` from the history in place of `const`; replace `schema_version_from_token`; update the docstrings that state the exact rule (`models/md/frontmatter.py`, the 15 `<Type>Frontmatter` `version` docstrings, the 15 `create_<d>` docstrings, `qa/models/v2/parser.py` and `qa/models/v2/__init__.py`); the history class variable, lazy loading and cache, and the constant-equals-newest-entry check; add the history file pattern (`^src/biz/dfch/specmgr/[a-z]+/data/[a-z]+_schema_history\.md$`) to the `specmgr-schema` hook and its 15 package-copy hooks; extend `tests/test_schema_metadata_content.py` with the `version` `enum`; regenerate both JSON-schema copies of every type, `docs/api/`, `docs/GENERATED.md` and `docs/MCP.md`.
- [ ] Task 100.120: Amend the exact-rule tests (`tests/models/md/test_schema_version.py`, `tests/general/tools/test_schema_version_read_check.py`, every other test that pins the exact rule) and add the tests for ACC-010 (with a test-only frontmatter class), ACC-011 and ACC-017.

#### Phase 110: Schema history resource

- [ ] Task 110.110: The resource template `specmgr://schema-history/{type}`; `server.py` docstring; the resource total pin (47 -> 48); a `resources.toml` step in `evals/agent-test/plans/` for the template, the recorded surface fixture and the surface pin of `tests/evals/agent_test/test_shipped_plans.py` (229 -> 230); regenerate `docs/MCP.md`, `docs/api/` and `docs/GENERATED.md`.
- [ ] Task 110.120: The completeness test and the tests for ACC-013.

#### Phase 120: Version and repair advice in every place

- [ ] Task 120.100: Branch on the REQ-013 signatures, with the ask-the-user step and the unknown-section rule, in every text of REQ-014: the `repair` prompt data and `general/prompts/repair.py`, the `update_req`/`update_prb` flows and modules (with the feat-306 exit rule), the twelve `<d>_update_instructions.md`, `svg_update_instructions.md`, `svg_rules.md`, `doc-repairer`, `/repair`, the `repair` skill and the `specmgr-svg` skill; regenerate the harness bundle.
- [ ] Task 120.110: `specmgr lint` reports a newer-signature document with `upgrade SpecMgr`, detected structurally by the same mechanism as `adopt_svg` (no text matching); `adopt_svg` returns the non-raising `ValidateResult` for a stored file with a newer-signature block, with its description and docstring.
- [ ] Task 120.120: `AGENTS.md` (feat-307 paragraph, `prb` and `svg` bullets, `general/` repair text, `.specmgr/` frontmatter bullet), `.specmgr/conventions.md`; tests for ACC-012.

#### Phase 130: Shared tag vocabulary, SOP/TSK/SET tags

- [ ] Task 130.100: Move the reference-tag vocabulary (tag, domain, id shape) into `models/md/` and derive the scanner's `_UUID_REFERENCE_TYPES`/`REFERENCE_TYPES`, its patterns, `set`'s `## Items` patterns and the `list_references` tool description from it; update `tests/set/models/v1/test_items_tag_vocabulary.py`.
- [ ] Task 130.110: Add `SOP`, `TSK` and `SET`: vocabulary entries, target resolvers in `_references.py` (from the existing `load_by_id`/`<d>_base_dir` of each domain), the dated amendment note in `general_reference_graph.md`.
- [ ] Task 130.120: Update every text of REQ-004; widen `tests/test_domain_count_wording.py` (anchor 15, `N-tag`/`N UUID tags`, the markdown files); pin the prose lists; regenerate the harness bundle.
- [ ] Task 130.130: The opt-out list and the registry completeness test (REQ-003).
- [ ] Task 130.140: Tests for ACC-001 to ACC-004.

#### Phase 140: Shared base class and the four existing holders

- [ ] Task 140.100: Add `OtherArtifactsBase` (with the combined UUID-or-FEAT item pattern, the duplicate check and the REQ-006 error text) and `RelatedArtifactsBase` to `models/md/common_sections.py`.
- [ ] Task 140.110: Add the concrete `OtherArtifacts` and the re-declared `RelatedArtifacts` to `req`, `gol`, `dec` and `sop` (`sop` keeps `### Sops` last); regenerate both JSON-schema copies of the four types and the generated docs.
- [ ] Task 140.120: Tests for ACC-005.

#### Phase 150: New Related Artifacts sections

- [ ] Task 150.100: Add the optional `## Related Artifacts` to `rsk`, `prb`, `uc` v2 and `vcr` at the REQ-008 positions; the UC rulebook amendment; regenerate both JSON-schema copies of the four types and the generated docs.
- [ ] Task 150.110: Re-record the parse-performance goldens whose model dumps change (decision 2026-12-23T11:54:39.229Z); tests for ACC-006.

#### Phase 160: Templates, examples, prompts and i18n

- [ ] Task 160.100: Update the templates and examples of the eight section types and of `set`; check that the UC diagram goldens are unchanged.
- [ ] Task 160.110: Update the `create_<d>`/`update_<d>` prompt texts of the eight section types and of `set`.
- [ ] Task 160.120: Add `Other Artifacts` to `de.json` and `fr.json`; the never-translate entries in `specmgr://i18n` and the closed-vocabulary tokens; tests for ACC-008 and ACC-009.

#### Phase 170: Schema version bumps

- [ ] Task 170.100: Bump `req`, `gol`, `dec`, `sop`, `rsk`, `prb`, `vcr`, `set` to `1.1.0` and `uc` to `2.1.0`, each with its schema history entry; move the frontmatter of their packaged templates and examples to the new version; update the `rsk` sentinel test; regenerate both JSON-schema copies of the nine types and the generated docs.
- [ ] Task 170.110: Update the eval plans under `evals/agent-test/plans/` that expect the old versions; the real-document write checks of ACC-010; tests for ACC-007 and ACC-014.

#### Phase 180: Documentation and quality gate

- [ ] Task 180.100: `CHANGELOG.md`: amend the feat-307 entry in place, add the feature entry and the "Upgrade notes" block (REQ-017); check at the release that the release notes carry it (ACC-015).
- [ ] Task 180.110: `AGENTS.md` (the `rsk`, `prb`, `uc` and `vcr` bullets gain `## Related Artifacts` in their section lists, the `set` and `txt` bullets' tag vocabulary text, the `general/` bullet's `list_references` tag list), `whitelist.py`; regenerate `docs/api/`, `docs/GENERATED.md`, `docs/MCP.md`, the schemas and the harness bundle.
- [ ] Task 180.120: Run the full quality gate (ACC-016).

## Progress

### Current Status

**As of 2026-12-24**: Planned and refined three times (three `feat-refiner` reviews, every finding applied). Issue #326 created, worktree `feat-326-related-artifacts` created from `origin/dev` (`da6fe96a`), plan committed. No implementation yet.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-24T20:02:20.393Z - Refined (third pass)

Applied the third `feat-refiner` review: the forbidden-tag-list rule looks at uppercase tag strings only and exempts the import-free reference-graph tables (test-pinned); the history signature is a fixed text too, and the exact texts are frozen in the DEC within a 150-character budget; every phase that changes a schema or a registration regenerates the generated files (the pre-commit hooks reject drift); the schema hooks also watch the history files; the explicit version constant must equal the newest history entry; the validator loads the history lazily and caches it; the new resource gets an eval step (229 -> 230); ACC-017 covers `parse_<d>`; the AGENTS.md bullets that change are named.

#### 2026-12-23T19:32:58.540Z - Refined (second pass)

Applied the second `feat-refiner` review: a newer major gets the upgrade advice, not a conversion; the accepted versions are the history versions of the current major, and the schema `enum` changes in the same phase as the read rule (the `get_<d>` output schema is validated by the client), so the history files move to Phase 100 (Task 110.100 became Task 100.105); a version grammar and check order; the routes ask the user when a version is newer than known; an unknown section is never deleted only to pass `validate`; every remaining text with version advice or the tag count is named; the item error names a position and a 40-character prefix; `adopt_svg` returns a non-raising result; FEAT dependencies are written as references.

#### 2026-12-23T11:54:39.229Z - Refined

Applied the `feat-refiner` review: feat-307 is not released (latest tag v0.40.0 accepts any `1.x.y`), so the upgrade notes warn about body-structure errors in old releases instead of version advice; frozen error signatures so the repair routes do not downgrade a newer document; every route, text, test, golden and eval plan that the change touches is now named; the shared base class re-declares fields per domain; the `### Other Artifacts` item rules are fixed; feat-307 is a dependency. REQ and ACC ids were put in order and the phases renumbered from 100 (nothing was implemented or committed).

#### 2026-12-23T11:12:37.406Z - Schema versions added to the scope

Added the semver read rule, the schema history resource and the minor bumps; one feature with separate phases (owner decision). Issue title and body updated.

#### 2026-12-23T10:04:10.738Z - Created

Plan created from the analysis of the existing cross-reference sections in every type. Owner decisions: the catch-all name is `Related Artifacts` (the existing H2, with a new `### Other Artifacts` sub-section); add only, replace nothing; skip `sysrs`; add `SOP` as a reference tag.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-23T19:32:58.540Z - Second refinement decisions

Owner decisions on the second review: the accepted versions of a type are exactly the versions its schema history lists for the current major (one source for read rule, schema `enum` and documentation); when a version is newer than the running SpecMgr knows, every route asks the user whether a newer SpecMgr wrote it (upgrade, touch nothing) or it was raised by hand (set it to the current version), and changes nothing when unsure; the schema history is a resource only, no tool, and the new DEC records why; an `### Other Artifacts` error names the item by its position and first 40 characters. Supersedes "minor up to the current one" of the 11:12:37 entry below.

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
