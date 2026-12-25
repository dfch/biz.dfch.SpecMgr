---
classification: null
created: '2026-12-24T21:46:33.998+01:00'
id: e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2
status: accepted
type: dec
updated: '2026-12-25T07:59:59.598+01:00'
version: 1.1.0
---

# Schema versions accepted from the schema history, frozen version error signatures, and every doc type a reference tag

## Context and Problem Statement

DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 (feat-307, merged to `dev`, not released) made the frontmatter `version` the schema version of the doc type and checks it exactly on read: every doc of a type must carry exactly its `SCHEMA_VERSION` (`N.0.0`, derived from `SCHEMA_COMMENT_VERSION = "vN"`). FEAT feat-326-related-artifacts (GitHub issue #326) adds optional sections to nine doc types. An optional section is backward compatible, so it is a minor schema change; but with the exact check, every existing doc of a changed type (75 in this repository alone) would fail to parse after the bump. The same feature makes `SOP`, `TSK` and `SET` reference tags, which reverses REQ-007 of FEAT feat-173-req-iso29148-level-set ("`SET` is not added to the shared reference-tag vocabulary"), and needs a rule for future doc types. Agents also need to know, from an error alone, whether a doc must be converted or was written by a newer SpecMgr, because a repair that sets `version` on a doc written by a newer SpecMgr downgrades it.

## Decision Drivers

- An older accepted minor of the current major must keep parsing, without a migration step and without touching any doc.
- The read rule, the JSON schema (part of every `get_<d>` tool's MCP output schema, which the client validates) and the documentation of the versions must be one set from one source, so they cannot drift apart.
- A version error must tell a reader which of two opposite fixes applies (convert the doc, or upgrade SpecMgr and touch nothing), and repair routes must find that by substring, within the 300-character cap of `ValidateResult`.
- Every doc type should be a reference target by default, so the reference graph has no blind spots.
- No migration tool and no new MCP tool.

## Considered Options

- Keep the exact check and convert every doc on each minor bump (rejected: every bump breaks every existing doc of the type, in every consumer project).
- Accept every minor up to the current one of the current major (`1.0.0` to `1.N.0`) (rejected by the owner on 2026-12-23: an unlisted minor would be accepted, and the accepted set would be a rule, not a list the schema history documents).
- Accept exactly the versions the type's schema history lists for the current major, publish them as the JSON-schema `enum`, and give the version errors two frozen signatures (chosen).

## Decision Outcome

We amend DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 as follows; its points (2) to (5) stand except where they are changed here, and its point (1) is replaced. (1) A schema version has the grammar `^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.0$`: there is no patch level, because a change that does not change what parses needs no version. (2) Each `<Type>Frontmatter` declares its current version explicitly as `SCHEMA_VERSION`, through `models.md.checked_schema_version(version, token)`, which checks at import that the version has the grammar and the major of the type's `SCHEMA_COMMENT_VERSION` (`vN`, unchanged across a minor bump: the major stays tied to the `models/vN` package, so a major bump is still a new model package). `checked_schema_version` replaces feat-307's `schema_version_from_token`, which derived `N.0.0` and cannot express a minor. (3) Each type has a packaged schema history, `<domain>/data/<d>_schema_history.md`, named by the `SCHEMA_HISTORY_FILE` class variable (package and file name) of its `<Type>Frontmatter`. The versions accepted on read are exactly the entries of the history for the major of `SCHEMA_VERSION` (owner decision 2026-12-23), and `SCHEMA_VERSION` must be the newest of them: the shared validator loads the history lazily on the first validation (never at class definition, when the domain package is only partly initialized), caches it per file under a lock, and raises a `RuntimeError` (a programming error, not a doc error) when the constant is not the newest entry of its major; the format test checks the same. (4) The JSON schema of each type lists the accepted versions as the `enum` of `version`, in place of feat-307's `const`, from the same source and in the same change as the read rule, so a doc at an older accepted version passes the MCP output-schema validation of `get_<d>`. `default` and `required` are unchanged. (5) The read check runs in this order, and every error stays an error of the field `version` (`field 'version'`): first, a missing key, a blank or non-string value, or a value that breaks the grammar (for example `1.1`, `1.01.0`, `v1.1.0`, `1.2.1`, a YAML float) gets the history signature; then, a major or minor higher than any accepted version (a newer major, or a newer minor of the current major) gets the newer signature; last, an older major or a version of the current major that the history does not list gets the history signature. (6) Writes are unchanged: every SpecMgr write writes `SCHEMA_VERSION`, so a doc at an older accepted version moves to the current version on its next write, and a `set_status` with an unchanged status writes nothing and keeps the older version. The version does not gate content: it states the schema a doc was last written with. (7) The schema history is served by one resource template, `specmgr://schema-history/{type}` (`text/markdown`), for all 15 types, and by no tool. DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3 moved the schemas from resources to tools because agents rarely read resources on their own; here every history-signature error names the URI, so an agent reaches the resource from the error, and a tool would add 15 tools or a dispatch tool for a text that is read only from an error. (8) Every doc type of the shared domain registry is a reference tag unless it is in an explicit opt-out list in `models/md/` that names a reason per entry; a test fails for a registry domain that is in neither. `SOP`, `TSK` and `SET` become reference tags, and the opt-out list is empty. This reverses REQ-007 of FEAT feat-173-req-iso29148-level-set for `SET`: a set still bundles its items by forward references only and no item needs to point back to its set, but any doc may now name a set, and a set may list another set or itself (no check, risk accepted). Implementation details (the vocabulary module, the history file format, the routes that branch on the signatures) are recorded in FEAT feat-326-related-artifacts.

The exact validator texts are frozen here. Routes match the signatures by substring (the message an agent sees starts with the pydantic and tool wrapping), and may also match the fixed URI prefix `specmgr://schema-history/`. In the templates, `<expected>` is the current version (`SCHEMA_VERSION`), `<type>` the doc type, and `<found>` the found value as Python `repr`, so a value with line breaks stays on one line:

- Newer signature `written with a newer schema version`, full text: `written with a newer schema version: upgrade SpecMgr, edit nothing; if raised by hand, ask the user, then set this line to '<expected>'. Found <found>`
- History signature `not a version in the schema history`, for a value: `not a version in the schema history: expected '<expected>', specmgr://schema-history/<type>; set only this line, validate, convert if invalid. Found <found>`
- History signature, for a missing key: `not a version in the schema history: expected '<expected>', specmgr://schema-history/<type>; add only this line, validate, convert if invalid. Found no version key`
- History signature, for a missing or empty frontmatter: `not a version in the schema history: expected '<expected>', specmgr://schema-history/<type>; add a top '---' block with version, validate, convert if invalid. Found no frontmatter`

For a short found value (`'1.1.0'`, `'1.0.1'`) and the longest type name (`sysrs`) the newer text is 145 characters and the history text for a value 150, within the budget of 150. The wrapping in front of the validator text is at most 144 characters (`parse_sysrs`, three-digit line number), so signature, fix and a short found value end at character 294 at the latest and survive the 300-character cap of `validate`/`parse_<d>`/`create_<d>` and the capped channels of `update`/`edit`; the missing-frontmatter text has no line number in its wrapping and ends at character 297 (amended by the review fix of FEAT feat-326-related-artifacts Phase 190, see Updates). `get_<d>`/`list_<d>` carry the uncapped text.

### Consequences

- Good: a minor schema change no longer breaks existing docs; they move to the new version on their next write.
- Good: read rule, JSON-schema `enum` and documentation are one set from one source (the schema history), and the constant cannot drift from it.
- Good: an agent can tell "convert" from "upgrade SpecMgr" by a fixed signature, and reaches the conversion steps from the error alone.
- Good: every doc type can be referenced; a future type is a tag by default.
- Bad: a doc whose version was raised by hand under SpecMgr 0.40.0 or older (which accepted any `1.x.y`, e.g. `1.4.0`) is reported as written with a newer schema version, and the user must confirm before its `version` line is set back.
- Bad: the new tags `SOP`, `TSK` and `SET` also match path-like tokens such as `tsk-<uuid>`, as `dec-<uuid>` already does; accepted and documented (owner decision 2026-12-23).
- Neutral: the validator texts and the repair routes change in the same release as feat-307, which is not released, so no backward-compatible text is kept.

### Confirmation

Confirmed by the acceptance criteria and tests of FEAT feat-326-related-artifacts (ACC-010, ACC-011, ACC-013 and ACC-017 for the version rule, the signatures, the schema history and the output schema; ACC-001 to ACC-003 for the tag rule), and by `specmgr lint --all` over this repository.

## Roles and Responsibilities

### Accountable

Ronald Rink (d-fens GmbH) -- owner of the specmgr codebase and of this decision.

### Responsible

- The feat-326-related-artifacts implementation phases.

## Tags

- schema
- frontmatter
- references

## Source

GitHub issue #326 (https://github.com/dfch/biz.dfch.SpecMgr/issues/326), tracked as FEAT feat-326-related-artifacts (`.specmgr/feat/feat-326-related-artifacts/README.md`); owner decisions of 2026-12-23 recorded there.

## Related Artifacts

### Decisions

- DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919: Per-type frontmatter schema version, exact on read, mandatory, written by SpecMgr (amended by this DEC)
- DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3: Convert the 12 per-domain schema resources to `get_<d>_schema` tools (background: why the schema history stays a resource)
- DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29: Generic base frontmatter model for markdown document types (background, amended by DEC c9bd618f)

### Other Artifacts

- FEAT feat-326-related-artifacts: Related Artifacts for more types, every type a reference tag, minor schema versions with a schema history

## More Information

FEAT feat-173-req-iso29148-level-set carries a note that its REQ-007 is reversed by this DEC. The schema history format (an H1, then one `## <version>` entry per version, newest first, each with `### What Changed`, `### Sections Introduced`, `### Existing Documents` and `### Conversion`, every conversion starting with the step that sets only `version` to the current value and runs `validate(full=True)`) is defined in `models/md/schema_history.py` and FEAT feat-326-related-artifacts REQ-015.

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-25T06:59:18.227Z - Accepted by the owner; missing-frontmatter text shortened

The owner accepted this DEC after the post-implementation review of FEAT feat-326-related-artifacts (2026-12-25), and the status is now `accepted`. The review fix of Phase 190 (I1) amended the owner-accepted frozen text for a missing or empty frontmatter: `add a '---' block with version on top` became `add a top '---' block with version`, three characters shorter, so the text ends at character 297 on the capped channels instead of exactly at the 300-character cap. The signature `not a version in the schema history` and the found value `Found no frontmatter` are unchanged. `### Other Artifacts` now names the implementing FEAT.

### 2026-12-24T21:46:33.998+01:00 - Created

Created for FEAT feat-326-related-artifacts (GitHub issue #326), Task 100.100, from the owner decisions of 2026-12-23.
