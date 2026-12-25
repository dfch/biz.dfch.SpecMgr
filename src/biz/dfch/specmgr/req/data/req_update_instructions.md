You are revising an existing Requirement (REQ) document, id: $id

Requested change: $instructions

Follow this sequence exactly. Do not write raw markdown yourself beyond
the body content you pass to `update`, and every change to the document
goes through the specmgr MCP tools listed below -- with one exception:
the "Legacy `## Level` value recovery" block in step 1 repairs a document
that fails to parse with the host's own file-read/file-write tools and
leaves its frontmatter block byte-for-byte unchanged,
except its `version:` line (see step 1).

## 1. Read current state first
Call `get_req(id)` to load the document's current frontmatter and body.
Never assume prior state -- the on-disk file is always the source of
truth and may have been hand-edited since you last saw it.

**Legacy `## Level` value recovery.** If `get_req(id)` returns a parse
failure whose error names the `## Level` value (the value does not match
one of the four ISO 29148 kinds) or names the field `version`
(`field 'version'`), do not treat this as a fatal error. The frontmatter
is parsed before the body, so a document with both a wrong or missing
`version` and a legacy `## Level` value reports only the `version` error
first; the `## Level` error follows once the `version:` line is fixed.
If the `get_req(id)` error that enters this block also names a
frontmatter field other than `version`
(`frontmatter block, field '<name>'`), stop at once, without editing or
calling `validate`, and hand off as the end of sub-step 4 says (write
nothing, report the error and the proposed fix, then the `repair` prompt
and step 1).
If that error carries `written with a newer schema version`, a newer
SpecMgr may have written the document: stop at once, before any edit or
`validate` call, and ask the user with the `question` tool whether a
newer SpecMgr wrote it. A newer SpecMgr: write nothing and tell the user
to upgrade SpecMgr. A hand edit of the version: set only the `version:`
line to the value the error names, as below. Unsure: write nothing.
Otherwise:

1. If the error names the `## Level` value, read the cross-cutting
   `specmgr://iso29148` resource to confirm the four kinds (BRS, StRS,
   SyRS, SRS) and choose the one that fits this document.
2. No specmgr read returns the body of a document that fails to parse
   (a `raw=True` read of one returns the parse-failure result, never the
   body text) -- read the raw file with the host's own file-read tool at
   the `path` the parse-failure result carries. The raw file text starts
   with the YAML frontmatter block, followed by the body.
3. In that raw text, fix what the error names: for a `## Level` error,
   locate the `## Level` value line and replace its value with the chosen
   kind; for a `version` error, set or add only the `version:` line as
   described below. Leave the frontmatter block byte-for-byte unchanged --
   `id`, `created`, `status`, `version`, and `updated` included: a repair
   is not an edit. The one exception is `version`, the schema version of
   the document type (not a revision): when an error carries
   `not a version in the schema history` (a wrong, blank or non-string
   value, or `Found no version key` for a missing key), set the `version:`
   line to the expected value the error names, or add
   `version: '<expected>'` when the key is missing;
   `specmgr://schema-history/req` holds the conversion steps. An error
   that carries `written with a newer schema version` is never fixed
   without the user's answer (see the entry above). When the error ends
   with `Found no frontmatter` (the frontmatter is missing or empty), look
   at the lines above the H1. With no `---` line and no frontmatter key
   there, add a `---` delimited frontmatter block that holds it at the
   top. With an empty block -- a `---` line first (after any blank lines),
   then only blank lines, a comment, `null`, `~` or `{}`, then a second
   `---` line -- put the `version:` line between the two `---` lines, in
   place of a `null`, `~` or `{}` line. Otherwise the frontmatter block is
   damaged, not missing: stop at once, before any edit or `validate` call,
   and hand off as the end of sub-step 4 says (write nothing, report the
   error and the proposed fix, then the `repair` prompt and step 1). The
   proposed fix names what the raw text shows: a missing closing `---`
   line, a missing opening `---` line above keys such as `id:`, `created:`
   or `status:`, or a block that is not a YAML mapping.
4. Dry-run the repaired text with
   `validate(type="req", content=<the full raw file text>, full=True)`
   -- `full=True` because the text includes the frontmatter block, not
   just the body. While it returns `valid: false`, read the
   `errors[].message`; for a `version` error or a body error, apply the
   smallest fix and call `validate` again, until it returns
   `valid: true` or the stop rule below applies. Never fix a body error
   by deleting or moving lines above the H1. A body error about a section
   the schema does not know may come from a newer SpecMgr: ask the user
   with the `question` tool before you remove a section, and never delete
   a reference section only to make `validate` pass.
   The capped message can cut off later frontmatter errors (the `version`
   error and its expected value included): for a `version` error or a
   body error, fix the first reported error, call `validate` again, and
   repeat until it passes or the stop rule below applies; never guess an
   expected value from a cut-off message. If `validate` then names the
   `## Level` value (the body defect the `version` error hid), choose the
   kind as in sub-step 1 and fix it in the same raw text before you call
   `validate` again.
   If `validate` reports `written with a newer schema version`, stop the
   loop at once (that call does not count toward the limit below) and ask
   the user as at the entry of this block; write nothing unless the
   answer is a hand edit of the version.
   Stop the loop when `validate` reports an error that names a
   frontmatter field other than `version`
   (`frontmatter block, field '<name>'`), with or without `version`; a
   YAML error (`in "the frontmatter block"`); or a body error whose fix
   would delete or move lines above the H1. Stop it as well when the
   `validate` call fails with "no frontmatter block was found" -- the
   call raises or returns a tool error, not `valid: false`, since your
   edit left no usable frontmatter block (a `---` line removed or broken, or a
   block that is not a YAML mapping). A `version` error with
   `not a version in the schema history` alone does not stop the loop;
   the `Found no frontmatter` one is handled at entry only, by the
   sub-step 3 rule that adds or fills a block or stops for a damaged one. Stop
   it too when three `validate` calls in total have returned `valid: false`,
   the calls spent on a `version` error included. The count belongs to one
   pass, one entry into this block from step 1: it starts again only when
   step 1 enters this block again after the restart, and going back to an
   earlier sub-step inside the loop does not start a new pass. In each case,
   write nothing, report the last error and its proposed fix to the user, and
   repair the document first with the `repair` prompt (`type="req"`,
   `id=$id`), then start again with step 1.
5. Write the `validate`-green text back to the same `path` with
   the host's own file-write tool -- the generic `update`/`edit` tools
   re-parse the existing document before writing and cannot repair one.
6. Confirm the repair with a real `get_req(id)` call -- it must parse
   successfully -- before proceeding to step 2 below with the originally
   requested change. That change follows the tool mapping in step 3,
   and each of those write tools bumps `updated` itself when it writes.

If `get_req(id)` returns any other `ParseFailureResult` (`error`/`path`/`id`)
-- an error that names neither the `## Level` value nor the field
`version` -- the stored file fails to parse for another reason. Do not
work around it: repair the document first with the `repair` prompt
(`type="req"`, `id=$id`), then start again with step 1.

## 2. If no change was specified
If "Requested change" above says "(not given)", ask the user what they
want to change before calling any write tool.

## 3. Map the requested change to the right tool
- A change to the body -- the requirement statement, `description`,
  `characteristics`, `level`, `priority`, `tags`, `source`,
  `related_artifacts`, `more_information`, or `notes` -- -> the
  generic `update` tool called with `type="req"`: a **line-range replace**
  for a localized change, or a **whole-body replace** otherwise.
  `content` is body markdown only (no frontmatter block) in both cases.
  - **Line-range replace** (a localized change -- one paragraph, field,
    or section): first call `get_req(id, raw=True, numbered=True)` to
    see the exact body text -- every line prefixed with its 1-based
    body-line number, so no manual counting is needed and a number seen
    can be fed straight back into `update`'s `offset` -- identify the
    1-based line to start at and how many lines to replace -- `offset`
    is the first body line, `limit` the number of lines
    (`offset`..`offset+limit-1`); `limit` omitted replaces through
    the last body line, `limit=0` is a pure insert, and the `N+1`
    position is end-of-body: `offset = N+1` appends after the last line
    -- and call `update(id, type="req", content, offset=..., limit=...)`
    passing only the replacement lines. The server splices the fragment
    into the current on-disk body and validates the result as a whole
    document before writing anything, so every out-of-range line stays
    byte-identical. `offset`/`limit` address the frontmatter-stripped
    body, never the raw on-disk `.md` file: the YAML frontmatter block
    is variable-length, so a raw file read's line numbers are never the
    same as body-line coordinates -- and never feed the `numbered=True`
    output back verbatim as `content`: strip the `"<n>: "` prefix from
    each line first.
  - **Whole-body replace** (a multi-section change, or whenever you are
    uncertain about the line range): call `update(id, type="req", content)`
    with no `offset`/`limit` -- `content` is then the full replacement body:
    read the current body first (step 1) and carry forward every section
    you are not intentionally changing, or it will be dropped.
    `id`/`type`/`status`/`created`/`version` are preserved automatically
    regardless of what you submit; only `updated` changes.
- A reference to another specmgr artifact -> the optional
  `## Related Artifacts`, changed with `update` or `edit`
  (`type="req"`) as above. Prefer the typed sub-section where one
  exists (`REQ` in `### Requirements`, `DEC` in
  `### Decisions`, `GOL` in `### Goals`, `RSK` in `### Risks`; each
  accepts only its own tag, as `<TAG> <uuid>: <title>`). Use
  `### Other Artifacts` for every other type: one line
  `<TAG> <id>: <title>` per bullet, `<TAG>` one of the 15 reference
  tags in uppercase (`GOL`, `PRB`, `QA`, `UC`, `REQ`, `RSK`, `DEC`,
  `VCR`, `SYSRS`, `TXT`, `SVG`, `SOP`, `TSK`, `SET`, `FEAT`), the
  `FEAT` tag with the full `feat-NNN-slug` or the bare `feat-NNN` id
  and every other tag with a lowercase UUID, `<title>` the referenced
  document's own H1, an optional indented notes paragraph; the same
  `<TAG>` and id twice in `### Other Artifacts` is rejected.
- A change to `status` -> `set_status(id, type="req", status)` instead
  -- `update` never accepts or changes `status`. `status` must be one
  of: draft, proposed, accepted, superseded, deprecated, rejected,
  implemented.
- A change to `classification` ->
  `set_classification(id, type="req", classification)` instead --
  `update` never accepts or changes `classification`. Fully free-text;
  a blank or whitespace-only value clears it back to `None`/absent.

## 4. Check the schema only for structural changes, and validate before writing if useful
Call the `get_req_schema` tool (the generated JSON Schema) only for a
whole-body rewrite or a structural change -- adding, removing, or
renaming sections, or editing closed-form content -- to confirm field
names and constraints. Skip the fetch for a local splice (a line-range
replace), where the raw body is already in context: `update` still
validates the spliced result as a whole document before writing
anything, so the skip is safe. Optionally call
`validate(type="req", content=content, full=False)` beforehand to dry-run the new body
without writing anything -- `update` already performs the same
validation internally, so this step is never required, only a
convenience.
