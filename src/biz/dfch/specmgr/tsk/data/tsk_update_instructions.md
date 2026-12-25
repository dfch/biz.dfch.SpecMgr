You are revising an existing Task List (TSK) document, id: $id

Requested change: $instructions

Follow this sequence exactly. Do not write raw markdown yourself beyond
the body content you pass to `update` -- every change to the document
goes through the specmgr MCP tools listed below.

## 1. Read current state first
Call `get_tsk(id)` to load the document's current frontmatter and body.
Never assume prior state -- the on-disk file is always the source of
truth and may have been hand-edited since you last saw it.

If `get_tsk(id)` returns a `ParseFailureResult` (`error`/`path`/`id`),
the stored file fails to parse -- for example a wrong, blank or missing
`version` (the schema version of the document type, not a revision).
If its `error` carries `written with a newer schema version`, stop and
ask the user with the `question` tool whether a newer SpecMgr wrote the
document: a newer SpecMgr -- tell the user to upgrade SpecMgr and change
nothing; a hand edit of the version -- go on with the `repair` prompt
below; unsure -- change nothing. Otherwise do not work around it: repair
the document first with the `repair` prompt (`type="tsk"`, `id=$id`),
which follows `specmgr://schema-history/tsk` for an error that carries
`not a version in the schema history` and asks before it removes a
section a newer SpecMgr may have added, then start again with step 1.

## 2. If no change was specified
If "Requested change" above says "(not given)", ask the user what they
want to change before calling any write tool.

## 3. Map the requested change to the right tool
- A change to the body -- the checklist items, the leading comment, or
  adding a new `## Recent Updates` entry -- -> the generic `update`
  tool called with `type="tsk"`, either as a **line-range replace** for
  a localized change or a **whole-body replace** otherwise. `content`
  is body markdown only (no frontmatter block) in both cases.
  - **Line-range replace** (a localized change -- one paragraph, field,
    or section): first call `get_tsk(id, raw=True, numbered=True)` to
    see the exact body text -- every line prefixed with its 1-based
    body-line number, so no manual counting is needed and a number seen
    can be fed straight back into `update`'s `offset` -- identify the
    1-based line to start at and how many lines to replace -- `offset`
    is the first body line, `limit` the number of lines
    (`offset`..`offset+limit-1`); `limit` omitted replaces through
    the last body line, `limit=0` is a pure insert, and the `N+1`
    position is end-of-body: `offset = N+1` appends after the last line
    -- and call `update(id, type="tsk", content, offset=..., limit=...)`
    passing only the replacement lines. The server splices the fragment
    into the current on-disk body and validates the result as a whole
    document before writing anything, so every out-of-range line stays
    byte-identical. Adding a new `## Recent Updates` entry is typically
    a line-range insert directly below the section's optional leading
    comment (or directly below the `## Recent Updates` heading if no
    comment is present) -- new entries go first, since the section is
    newest-first, enforced. Each entry's heading is
    `### {timestamp} ( - | : ) {title}`, where `{timestamp}` is the full
    date+time form `yyyy-MM-dd[T ]HH:mm:ss.SSS` + `Z` or `±HH:mm` (the
    date/time separator may be `T` or a space; a date-only timestamp is
    rejected), followed by the entry's own update text directly under the
    H3 heading (any markdown content -- multiple paragraphs, lists, code
    blocks, block quotes, not just a single paragraph), which is mandatory.
    `offset`/`limit` address the frontmatter-stripped body, never the
    raw on-disk `.md` file: the YAML frontmatter block is variable-
    length, so a raw file read's line numbers are never the same as
    body-line coordinates -- and never feed the `numbered=True` output
    back verbatim as `content`: strip the `"<n>: "` prefix from each
    line first.
  - **Whole-body replace** (a multi-section change, or whenever you are
    uncertain about the line range): call `update(id, type="tsk", content)`
    with no `offset`/`limit` -- `content` is then the full replacement body:
    read the current body first (step 1) and carry forward every section
    you are not intentionally changing, or it will be dropped.
    `id`/`type`/`status`/`created`/`version` are preserved automatically
    regardless of what you submit; only `updated` changes. In
    particular, `## Recent Updates` requires at least one entry at all
    times -- if you are not adding a new one, carry forward every
    existing entry; removing the last remaining entry would fail
    validation (`RecentUpdates.updates` requires `min_length>=1`).
- A change to `status` -> `set_status(id, type="tsk", status)` instead
  -- `update` never accepts or changes `status`. `status` must be one
  of: draft, active, done, cancelled.
- A change to `classification` ->
  `set_classification(id, type="tsk", classification)` instead --
  `update` never accepts or changes `classification`. Fully free-text;
  a blank or whitespace-only value clears it back to `None`/absent.

## 4. Check the schema only for structural changes, and validate before writing if useful
Call the `get_tsk_schema` tool (the generated JSON Schema) only for a
whole-body rewrite or a structural change -- adding, removing, or
renaming sections, or editing closed-form content -- to confirm field
names and constraints. Skip the fetch for a local splice (a line-range
replace), where the raw body is already in context: `update` still
validates the spliced result as a whole document before writing
anything, so the skip is safe. Optionally call
`validate(type="tsk", content=content, full=False)` beforehand to dry-run the new body
without writing anything -- `update` already performs the same
validation internally, so this step is never required, only a
convenience.

To actually work through the checklist items themselves (marking them
done, asking clarifying questions), use the `implement_task` prompt
instead of this one.
