You are revising an existing Feature (FEAT) document, id: $id

Requested change: $instructions

Follow this sequence exactly. Do not write raw markdown yourself beyond
the body content you pass to `update` -- every change to the document
goes through the specmgr MCP tools listed below. There is no
`update_feat`/`set_status_feat` tool of its own -- `feat` uses the
generic `update`/`set_status` tools with `type="feat"` from day one.

## 1. Read current state first

Call `get_feat(id)` to load the document's current frontmatter and
body. Never assume prior state -- the on-disk `README.md` file is
always the source of truth and may have been hand-edited since you last
saw it -- direct hand/agent editing of `.specmgr/feat/<id>/README.md` is
the normal, sanctioned workflow for this domain, not just an MCP-tool
convenience.

If `get_feat(id)` returns a `ParseFailureResult` (`error`/`path`/`id`),
the stored file fails to parse -- for example a wrong, blank or missing
`version` (the schema version of the document type, not a revision).
If its `error` carries `written with a newer schema version`, stop and
ask the user with the `question` tool whether a newer SpecMgr wrote the
document: a newer SpecMgr -- tell the user to upgrade SpecMgr and change
nothing; a hand edit of the version -- go on with the `repair` prompt
below; unsure -- change nothing. Otherwise do not work around it: repair
the document first with the `repair` prompt (`type="feat"`, `id=$id`),
which follows `specmgr://schema-history/feat` for an error that carries
`not a version in the schema history` and asks before it removes a
section a newer SpecMgr may have added, then start again with step 1.

## 2. If no change was specified

If "Requested change" above says "(not given)", ask the user what they
want to change before calling any write tool.

## 3. Show which sections are present and which are empty

Show the user which of the sections -- the mandatory `Overview`,
`Requirements`, `Acceptance Criteria`, `Scope` (`Included` and
`Explicitly Out Of Scope`), `Task List`, `Current Status`, and `Updates`
(always present), and the optional `Dependencies` (`Depends On`/
`Blocks`), `Design Notes`, `Related Decisions`, `Blockers`,
`Decisions Made`, `Related PRs / Commits`, and `More Information` --
are already present with content and which are still absent. Use the
`question` tool to ask which ones (if any) they want to add to or
revise.

## 4. Map the requested change to the right tool

- A change to the body -- any of the sections listed in step 3 -- ->
  the generic `update` tool called with `type="feat"`: a
  **line-range replace** for a localized change, or a **whole-body replace**
  otherwise. `content` is body markdown only (no frontmatter block) in
  both cases.
  - **Line-range replace** (a localized change -- one paragraph, list
    item, or section): first call `get_feat(id, raw=True, numbered=True)`
    to see the exact body text -- every line prefixed with its 1-based
    body-line number, so no manual counting is needed and a number seen
    can be fed straight back into `update`'s `offset` -- identify the
    1-based line to start at and how many lines to replace -- `offset`
    is the first body line, `limit` the number of lines
    (`offset`..`offset+limit-1`); `limit` omitted replaces through the
    last body line, `limit=0` is a pure insert, and the `N+1` position
    is end-of-body: `offset = N+1` appends after the last line -- and
    call `update(id, type="feat", content, offset=..., limit=...)`
    passing only the replacement lines. The server splices the fragment
    into the current on-disk body and validates the result as a whole
    document before writing anything, so every out-of-range line stays
    byte-identical. Adding a new `### Updates`/`### Decisions Made` entry
    is typically a line-range insert directly below the section's
    optional leading comment (or directly below the `### Updates`/
    `### Decisions Made` heading if no comment is present) -- new entries
    go first, since both sections are newest-first, enforced. Each entry's heading is
    `#### {timestamp} ( - | : ) {title}`, where `{timestamp}` is the full
    date+time form `yyyy-MM-dd[T ]HH:mm:ss.SSS` + `Z` or `±HH:mm` (the
    date/time separator may be `T` or a space; a date-only timestamp is
    rejected), followed by the entry's own update/decision text directly
    under the H4 heading (any markdown content -- multiple paragraphs,
    lists, code blocks, block quotes, not just a single paragraph), which
    is mandatory. Adding a new phase or task
    to the `### Task List` section is the same kind of line-range insert
    of one new, numbered line -- never a renumber of the existing lines.
    Task List numbering scheme: phases carry 3-digit zero-padded numbers
    starting at 100, step 10 (`Phase 100`, `Phase 110`, `Phase 120`,
    ...); each task line is `- [ ] Task NNN.MMM: {text}` (or `- [x] ...`
    once done), where `NNN` is the enclosing phase's number and `MMM` is
    a 3-digit zero-padded task number starting at 100, step 10, within
    its phase (`Task 100.100`, `Task 100.110`, ...). The schema enforces
    only the number SHAPES -- `#### Phase NNN: {title}` and the
    `Task NNN.MMM: ` prefix -- not the step-10 increments, not
    uniqueness, and not the match between a task's `NNN` and its
    enclosing phase's number: those are authoring conventions. Gaps are
    deliberate: to insert a new phase or task, pick the number between
    its neighbours (e.g. `Phase 105`, `Task 100.105`) so existing numbers
    never renumber; once assigned, a number is permanent, and removals
    leave gaps.
    `offset`/`limit` address the frontmatter-stripped body, never the
    raw on-disk `.md` file: the YAML frontmatter block is variable-
    length, so a raw file read's line numbers are never the same as
    body-line coordinates -- and never feed the `numbered=True` output
    back verbatim as `content`: strip the `"<n>: "` prefix from each
    line first.
  - **Whole-body replace** (a multi-section change, or whenever you are
    uncertain about the line range): call `update(id, type="feat", content)`
    with no `offset`/`limit` -- `content` is then the full replacement body:
    read the current body first (step 1) and carry forward every section
    you are not intentionally changing, or it will be dropped.
    `id`/`type`/`created`/`version` are preserved automatically
    regardless of what you submit; only `updated` changes (the current
    date+time timestamp, same as every other domain).
- A change to `status` -> `set_status(id, type="feat", status)` instead
  -- `update` never accepts or changes `status`. `status` must be one
  of: planning, progress, review, done (no hyphens -- `progress`, not
  `in-progress`). Mention this as a separate, optional follow-up -- e.g.
  `progress` once implementation starts, `review` once implementation is
  done and pending verification, `done` once shipped -- do not call
  `set_status` unless the user actually asks for a status change.
- A change to `classification` ->
  `set_classification(id, type="feat", classification)` instead --
  `update` never accepts or changes `classification`. Fully free-text;
  a blank or whitespace-only value clears it back to `None`/absent.
- A change to the feature's own `id` (e.g. renumbering `feat-0-...` to
  `feat-NNN-...` once the GitHub issue number is known) ->
  `set_feat_id(id, new_id)` instead -- `update` never accepts or changes
  `id`; `set_feat_id` renames the containing folder and rewrites the
  frontmatter `id` in one atomic operation, refusing if `new_id` already
  exists. `new_id` must be a well-formed `feat-NNN-slug`; the body is
  preserved byte-for-byte. `set_feat_id` is a bespoke `feat`-only tool,
  distinct from the generic `update`/`set_status(type="feat")` pattern
  used for the body/status changes above -- it is not itself a generic
  dispatch tool.

## 5. Check the schema only for structural changes, and validate before writing if useful

Call the `get_feat_schema` tool (the generated JSON Schema) only for a
whole-body rewrite or a structural change -- adding, removing, or
renaming sections, or editing closed-form content -- to confirm field
names and constraints. Skip the fetch for a local splice (a line-range
replace), where the raw body is already in context: `update` still
validates the spliced result as a whole document before writing
anything, so the skip is safe. Optionally call
`validate(type="feat", content=content, full=False)` beforehand to dry-run the new body
without writing anything -- `update` already performs the same
validation internally, so this step is never required, only a
convenience.
