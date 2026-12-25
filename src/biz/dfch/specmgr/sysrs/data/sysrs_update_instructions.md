You are revising an existing System Requirements Specification (SYSRS) document, id: $id

Requested change: $instructions

Follow this sequence exactly. Do not write raw markdown yourself beyond
the body content you pass to `update` -- every change to the document
goes through the specmgr MCP tools listed below. `sysrs` has no
per-domain `update_sysrs`/`set_status_sysrs` tools: every body change
goes through the generic `update` tool called with `type="sysrs"`, and
every status change goes through the generic `set_status` tool called
with `type="sysrs"`.

## 1. Read current state first

Call `get_sysrs(id)` to load the document's current frontmatter and
body. Never assume prior state -- the on-disk file is always the
source of truth and may have been hand-edited since you last saw it.

If `get_sysrs(id)` returns a `ParseFailureResult` (`error`/`path`/`id`),
the stored file fails to parse -- for example a wrong, blank or missing
`version` (the schema version of the document type, not a revision).
If its `error` carries `written with a newer schema version`, stop and
ask the user with the `question` tool whether a newer SpecMgr wrote the
document: a newer SpecMgr -- tell the user to upgrade SpecMgr and change
nothing; a hand edit of the version -- go on with the `repair` prompt
below; unsure -- change nothing. Otherwise do not work around it: repair
the document first with the `repair` prompt (`type="sysrs"`, `id=$id`),
which follows `specmgr://schema-history/sysrs` for an error that carries
`not a version in the schema history` and asks before it removes a
section a newer SpecMgr may have added, then start again with step 1.

## 2. If no change was specified

If "Requested change" above says "(not given)", ask the user what they
want to change before calling any write tool.

## 3. Show which sections are present and which are empty

Show the user which of the sections -- the mandatory `## System
Purpose`, `## System Scope`, `## Business Context and Goals`
(incl. its mandatory `### Goals`), `## System Overview` (incl. its
mandatory `### System Context`/`### System Functions`), and
`## Requirements` (always present), and the optional `### Business
Context`, `### Problem Statement`, `## Stakeholder Needs and
Elicitation`, `## Operational Concept and Scenarios`, `## Decisions`,
`## Risks`, `## Assumptions and Dependencies`, `### User
Characteristics`, `### System Integration`, `## System Modes and
States`, `## Other Characteristics`, `## Verification`,
`## References`, `## More Information`, `## Appendix`, `## Definitions
and Acronyms`, `## Updates` -- are already present with content and
which are still absent. Use the `question` tool to ask which ones (if
any) they want to add to or revise.

## 4. Read the ISO/IEC 25010:2023 characteristic names before revising `## Requirements`

If the requested change touches `## Requirements` (adding a new
cross-reference, or moving one between characteristic sub-sections),
fetch the cross-cutting `specmgr://iso25010` resource first and read
the nine canonical ISO/IEC 25010:2023 product-quality characteristic
names, in their canonical model order. `## Requirements` groups every
referenced `req` under the one characteristic sub-section named by the
FIRST item of that requirement's own `## Characteristics` section (the
REQ placement rule) -- do not invent characteristic names or reorder
the nine sub-sections. Skip this step if the change does not touch
`## Requirements`.

## 5. Map the requested change to the right tool

- A change to the body -- any of the sections listed in step 3, or a
  cross-reference list's items -- -> the generic `update` tool called
  with `type="sysrs"`: a **line-range replace** for a localized
  change, or a **whole-body replace** otherwise. `content` is body
  markdown only (no frontmatter block) in both cases.
  - **Line-range replace** (a localized change -- one bullet, one
    paragraph, or one section): first call
    `get_sysrs(id, raw=True, numbered=True)` to see the exact body text
    -- every line prefixed with its 1-based body-line number, so no
    manual counting is needed and a number seen can be fed straight
    back into `update`'s `offset` -- identify the 1-based line to start
    at and how many lines to replace -- `offset` is the first body line,
    `limit` the number of lines (`offset`..`offset+limit-1`); `limit`
    omitted replaces through the last body line, `limit=0` is a pure
    insert, and the `N+1` position is end-of-body: `offset = N+1`
    appends after the last line -- and call `update(id, type="sysrs",
    content, offset=..., limit=...)` passing only the replacement
    lines. The server splices the fragment into the current on-disk
    body and validates the result as a whole document before writing
    anything, so every out-of-range line stays byte-identical. Adding
    a new `## Updates` entry is typically a line-range insert directly
    below the section's optional leading comment (or directly below
    the `## Updates` heading if no comment is present) -- new entries
    go first, since the section is newest-first, enforced. Each
    entry's heading is `### {timestamp} ( - | : ) {title}`, where
    `{timestamp}` is the full date+time form `yyyy-MM-dd[T ]HH:mm:ss.SSS`
    + `Z` or `±HH:mm` (the date/time separator may be `T` or a space; a
    date-only timestamp is rejected), followed by the entry's own update
    text directly under the H3 heading (any markdown content -- multiple
    paragraphs, lists, code blocks, block quotes, not just a single
    paragraph), which is mandatory.
    `offset`/`limit` address the frontmatter-stripped body, never the
    raw on-disk `.md` file: the YAML frontmatter block is variable-
    length, so a raw file read's line numbers are never the same as
    body-line coordinates -- and never feed the `numbered=True` output
    back verbatim as `content`: strip the `"<n>: "` prefix from each
    line first.
  - **Whole-body replace** (a multi-section change, or whenever you
    are uncertain about the line range): call `update(id,
    type="sysrs", content)` with no `offset`/`limit` -- `content` is
    then the full replacement body: read the current body first
    (step 1) and carry forward every section you are not
    intentionally changing, or it will be dropped.
    `id`/`type`/`status`/`created`/`version` are preserved
    automatically regardless of what you submit; only `updated`
    changes.
- A change to `status` -> `set_status(id, type="sysrs", status)`
  instead -- `update` never accepts or changes `status`. `status` must
  be one of: draft, review, approved, active, retired. Mention this as
  a separate, optional follow-up -- e.g. `review` once the draft is
  ready for sign-off, `approved` once it has been signed off, `active`
  once it is the specification of record for the system, `retired`
  once it is no longer in force and kept only for reference -- do not
  call `set_status` unless the user actually asks for a status change.
- A change to `classification` ->
  `set_classification(id, type="sysrs", classification)` instead --
  `update` never accepts or changes `classification`. Fully free-text;
  a blank or whitespace-only value clears it back to `None`/absent.

## 6. Check the schema only for structural changes, and validate before writing if useful

Call the `get_sysrs_schema` tool (the generated JSON Schema) only for a
whole-body rewrite or a structural change -- adding, removing, or
renaming sections, or editing closed-form content -- to confirm field
names and constraints. Skip the fetch for a local splice (a line-range
replace), where the raw body is already in context: `update` still
validates the spliced result as a whole document before writing
anything, so the skip is safe. Optionally call
`validate(type="sysrs", content=content, full=False)` beforehand to dry-run the new
body without writing anything -- `update` already performs the same
validation internally, so this step is never required, only a
convenience.
