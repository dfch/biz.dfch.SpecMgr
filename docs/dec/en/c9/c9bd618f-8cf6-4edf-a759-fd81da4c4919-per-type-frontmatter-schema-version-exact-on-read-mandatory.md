---
classification: null
created: '2026-12-13T23:25:11.965+01:00'
id: c9bd618f-8cf6-4edf-a759-fd81da4c4919
status: accepted
type: dec
updated: '2026-12-24T21:46:47.636+01:00'
version: 1.0.0
---

# Per-type frontmatter schema version, exact on read, mandatory, written by SpecMgr

## Context and Problem Statement

DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29 gave `MarkdownFrontmatter` a `version` field holding the schema version as one constant local to `models/md/` (`CURRENT_SCHEMA_VERSION = "1.0.0"`), and its validator checks only the semver format and the major component `1`. So every doc type carries the same value, although `uc` and `qa` use their v2 models (`SCHEMA_COMMENT_VERSION = "v2"`), and a value changed by hand (for example `1.0.0` to `1.0.1`, as agents often do when they read `version` as a doc revision) is accepted. A doc without a `version` key is accepted too and gets the key only on its next write. GitHub issue #307, tracked as FEAT feat-307-per-type-schema-version.

## Decision Drivers

- The frontmatter `version` must tell a reader and a consumer project (for example SpecVwr) which schema a doc follows, per doc type.
- A hand-changed or missing value must be found on read, with a message that tells the reader how to fix it, not silently accepted.
- The write tools must not depend on callers to pass the correct value.
- No migration tool is in scope; a consumer project repairs its docs by hand with the help of the error message.

## Considered Options

- Keep the single global constant and the major-only check (status quo; `uc`/`qa` docs say `1.0.0` for a v2 schema, hand-changed values pass).
- Keep one global constant but check it exactly (fixes hand changes, but `uc`/`qa` still carry the wrong value).
- Derive a schema version per doc type from its `SCHEMA_COMMENT_VERSION`, check it exactly and require it on read, always write it, and publish it in the JSON schemas (chosen).

## Decision Outcome

We amend DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29 as follows; everything else in it stands. The frontmatter `version` is the schema version of the doc type, not a revision of the doc. (1) Each of the 15 doc types derives it from its `SCHEMA_COMMENT_VERSION` (`"vN"` gives `N.0.0`) and exposes it as `SCHEMA_VERSION` on its `<Type>Frontmatter`; the plain `MarkdownFrontmatter` base keeps `1.0.0`. The global `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` and `validate_schema_version()` are removed. (2) On read, a `version` that is not exactly the `SCHEMA_VERSION` of the doc type (a different value, a blank value or a value that is not a string) and a missing `version` key are validation errors. (3) SpecMgr always writes the correct value: the write path takes `SCHEMA_VERSION` as the default, and the write functions override the value in the frontmatter object. (4) The generated JSON schemas publish the value as `default` and `const` and list `version` in `required`. (5) Docs are not migrated automatically: there is no migration tool, and a doc with an incorrect or missing `version` is repaired by hand (only the `version:` line is set or added). This DEC is also the recorded decision for re-pinning the parse-perf corpus and its goldens (DEC 3c744957-494c-4afe-8490-f28c867357d7), whose `uc`/`qa` documents change from `1.0.0` to `2.0.0`. Implementation details (error message wording, the repair-workflow exception, the svg hand fix) are recorded in FEAT feat-307-per-type-schema-version.

### Consequences

- Bad (BREAKING): in consumer projects, `uc` and `qa` docs with `1.0.0`, docs of a v1 type with a hand-changed `1.x.y` other than `1.0.0`, and docs without a `version` key fail to parse until they are repaired by hand.
- Bad (churn): this repository's `uc`/`qa` docs, packaged templates/examples, test fixtures and the parse-perf corpus and goldens change in the same change.
- Good: `version` states the schema of each doc type exactly, and a consumer project can check presence and value from the JSON schema alone.
- Good: a hand-changed or missing `version` is found on read, with an actionable error message.
- Good: DEC bbf412a7-965e-4435-8669-c338407d73b7's point that each doc carries the schema version it was written with still holds; an exact per-type value serves a future migration tool better.

### Confirmation

Confirmed by the acceptance criteria and tests of FEAT feat-307-per-type-schema-version (per-type `SCHEMA_VERSION`, the read check on every channel and on language variants, the error messages, the schema `const`/`required`), and by `specmgr lint --all` over this repository.

## Roles and Responsibilities

### Accountable

Ronald Rink (d-fens GmbH) -- owner of the specmgr codebase and of this decision.

### Responsible

- The feat-307-per-type-schema-version implementation phases.

## Tags

- schema
- frontmatter
- breaking

## Source

GitHub issue #307 (https://github.com/dfch/biz.dfch.SpecMgr/issues/307), tracked as FEAT feat-307-per-type-schema-version (`.specmgr/feat/feat-307-per-type-schema-version/README.md`).

## Related Artifacts

### Decisions

- DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29: Generic base frontmatter model for markdown document types (amended by this DEC)
- DEC 3c744957-494c-4afe-8490-f28c867357d7: Memoize mdformat renders in the models/md parser: a bounded cache of real renders, byte-identical by construction (its parse-perf corpus and goldens are re-pinned under this DEC)
- DEC e369ee2e-3353-4f92-991c-6367d76d832e: Organize development artifacts in `.specmgr` with feature-driven work units (its feature frontmatter `version` wording is clarified by this DEC)
- DEC bbf412a7-965e-4435-8669-c338407d73b7: Frontmatter extension fields (id, version) with whole-object full-replace update contract (background only, not changed)

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-24T21:46:44.022+01:00 - Amended by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2

Point (1) is replaced and points (2) to (4) are changed by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 (FEAT feat-326-related-artifacts): the accepted versions are the versions the type's schema history lists for the current major (no patch level), the JSON schema lists them as `enum` in place of `const`, and the version errors carry two frozen signatures. The decision text above is not changed.

### 2026-12-13T23:25:11.965+01:00 - Created and accepted

Created and accepted for FEAT feat-307-per-type-schema-version (GitHub issue #307), Task 100.100.
