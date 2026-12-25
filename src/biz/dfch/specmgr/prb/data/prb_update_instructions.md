You are revising an existing Problem Statement (PRB) document, id: $id

Requested change: $instructions

Follow this sequence exactly. Do not write raw markdown yourself beyond
the body content you pass to `update`, and every change to the document
goes through the specmgr MCP tools listed below -- with one exception:
the "Old-shape recovery" block in step 1 repairs a document that fails
to parse with the host's own file-read/file-write tools and leaves its
frontmatter block byte-for-byte unchanged,
except its `version:` line (see step 1).

## 1. Read current state first

Call `get_prb(id)` to load the document's current frontmatter and body.
Never assume prior state -- the on-disk file is always the source of
truth and may have been hand-edited since you last saw it.

**Old-shape recovery.** If `get_prb(id)` returns a parse failure
whose error names the `problem_statement` field (the body is
missing the mandatory lead sentence directly under the H1, or the first
paragraph does not match the template) or names the field `version`
(`field 'version'`), do not treat this as a fatal error. The frontmatter
is parsed before the body, so a document with both a wrong or missing
`version` and an old-shape body reports only the `version` error first;
the `problem_statement` error follows once the `version:` line is fixed.
If the `get_prb(id)` error that enters this block also names a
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
For a `version` error, skip the lead-sentence work of sub-steps 2 and 3
and set or add only the `version:` line (the frontmatter rule at the end
of sub-step 3):

1. No specmgr read returns the body of a document that fails to parse
   (a `raw=True` read of one returns the parse-failure result, never the
   body text) -- read the raw file with the host's own file-read tool at
   the `path` the parse-failure result carries. The raw file text starts
   with the YAML frontmatter block, followed by the body.
2. Look at the document's own `### What Is the Problem?`,
   `### Who Is Impacted?`, and `### Why Is It a Problem?` answers (if
   present) under `## Current State`. If the first paragraph under the H1
   does not match the template, read that existing paragraph as well: it
   is derive input for the same 4 blanks. Derive a first draft of the lead
   sentence's 4 blanks from those answers (and, in the mismatch case, that
   paragraph) the same way `create_prb`'s own derive-then-confirm flow does:
   `What` -> both `[Current state]` and `[specific issue]` (a single `What` answer must populate two distinct blanks, so draft your best split of it across the two -- e.g. the underlying condition into `[Current state]`, the concrete symptom into `[specific issue]`); `Who` -> `[stakeholder]`; `Why` -> `[underlying cause]`.
   For any blank with no answer to derive from, use the `question` tool
   to ask for it directly. Then show the fully composed sentence --
   `[Current state] is causing [specific issue], for [stakeholder] because [underlying cause].`
   -- to the user and use the `question` tool to confirm or refine it.
3. Put the confirmed sentence into the raw file text from sub-step 1 above:
   - If the lead paragraph is missing:
     Insert the confirmed sentence as its own paragraph directly under the
     H1 title (after any existing leading comment, before
     `## Current State`).
   - If the first paragraph under the H1 does not match the template:
     First use the `question` tool to ask whether content of
     the existing paragraph that the confirmed sentence does not capture
     moves to the PRB's `## More Information` section (confirm
     the exact heading with `get_prb_schema` or `get_prb_template` first).
     Then replace that paragraph with the confirmed sentence. Do not add the
     sentence as a second paragraph above it. On a yes to that question,
     append that content under `## More Information`, adding the heading as
     the last section of the body (after `## References`) if the PRB has none,
     in the same raw-file edit and before the sub-step 4 `validate` dry-run.

   For either case above and for a `version` error, leave the frontmatter
   block byte-for-byte unchanged -- `id`, `created`, `status`, `version`,
   and `updated` included: a repair is not an edit. The one exception is
   `version`, the schema version of the document type (not a revision):
   when an error carries `not a version in the schema history` (a wrong,
   blank or non-string value, or `Found no version key` for a missing
   key), set the `version:` line to the expected value the error names, or
   add `version: '<expected>'` when the key is missing;
   `specmgr://schema-history/prb` holds the conversion steps. An error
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
   `validate(type="prb", content=<the full raw file text>, full=True)`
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
   `problem_statement` field (the body defect the `version` error hid), do
   sub-steps 2 and 3 for it in the same raw text before you call `validate`
   again.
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
   repair the document first with the `repair` prompt (`type="prb"`,
   `id=$id`), then start again with step 1.
5. Write the `validate`-green text back to the same `path` with the host's own
   file-write tool -- the generic `update`/`edit` tools re-parse the
   existing document before writing and cannot repair one.
6. Confirm the repair with a real `get_prb(id)` call -- it must parse
   successfully -- before proceeding to `## 2. If no change was specified`
   below with the originally requested change. That change goes through
   `update` as usual, which bumps `updated` itself.

If `get_prb(id)` returns any other `ParseFailureResult` (`error`/`path`/`id`)
-- an error that names neither the `problem_statement` field nor the field
`version` -- the stored file fails to parse for another reason. Do not
work around it: repair the document first with the `repair` prompt
(`type="prb"`, `id=$id`), then start again with step 1.

## 2. If no change was specified

If "Requested change" above says "(not given)", ask the user what they
want to change before calling any write tool.

## 3. Show which of the 7 questions are already answered

Show the user which of the 7 5W2H questions under `## Current State`
already have answers (`### What Is the Problem?`,
`### Why Is It a Problem?`, `### Where Is the Problem Observed?`,
`### Who Is Impacted?`, `### When Was the Problem First Observed?`,
`### How Is the Problem Observed?`,
`### How Often Is the Problem Observed?`) and which are still
empty/absent. Use the `question` tool to ask which ones (if any) they
want to add to or revise.

## 4. Elicit the new/revised answers

For each question selected in step 3, use the `question` tool to elicit
the new or revised text.

## 5. Regenerate the Summary from the complete, current set of answers

Regenerate `### Summary` from the *complete* current set of 5W2H answers
(the ones carried forward unchanged plus whatever was just revised) --
this is a full re-synthesis, not an append of the new text onto the old
`Summary`.

## 6. Re-draft and confirm the Gap

Re-draft `## Gap` the same way as the `create_prb` prompt's own step 4
(an expected-vs-actual/measurable-difference formula), based on the
now-current-state answers. Show this draft to the user and use the
`question` tool to confirm or refine it before finalizing.

## 7. Optionally revise Impact/Future State/References/More Information

Use the `question` tool to ask whether the user wants to revise
`## Impact`, `## Future State`, `## References`, `## Related Artifacts`,
or `## More Information`.
Leave any section the user does not want to change exactly as read in
step 1.

## 8. Map the requested change to the right tool

- A change to the body -- any of the above -- -> the generic `update`
  tool called with `type="prb"`, either as a **line-range replace** for
  a localized change or a **whole-body replace** otherwise. `content`
  is body markdown only (no frontmatter block) in both cases.
  - **Line-range replace** (a localized change -- one paragraph, field,
    or section): first call `get_prb(id, raw=True, numbered=True)` to
    see the exact body text -- every line prefixed with its 1-based
    body-line number, so no manual counting is needed and a number seen
    can be fed straight back into `update`'s `offset` -- identify the
    1-based line to start at and how many lines to replace -- `offset`
    is the first body line, `limit` the number of lines
    (`offset`..`offset+limit-1`); `limit` omitted replaces through
    the last body line, `limit=0` is a pure insert, and the `N+1`
    position is end-of-body: `offset = N+1` appends after the last line
    -- and call `update(id, type="prb", content, offset=..., limit=...)`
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
    uncertain about the line range): call `update(id, type="prb", content)`
    with no `offset`/`limit` -- `content` is then the full replacement body:
    read the current body first (step 1) and carry forward every section
    you are not intentionally changing, or it will be dropped.
    `id`/`type`/`status`/`created`/`version` are preserved automatically
    regardless of what you submit; only `updated` changes.
- A reference to another specmgr artifact -> the optional
  `## Related Artifacts` (after `## References`, before
  `## More Information`; `## References` stays free-form), changed with `update` or `edit`
  (`type="prb"`) as above. Prefer the typed sub-section where one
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
- A change to `status` -> `set_status(id, type="prb", status)` instead
  -- `update` never accepts or changes `status`. `status` must be one
  of: draft, active, resolved, cancelled. Mention this as a
  separate, optional follow-up once `Future State` has genuinely been
  reached
  (`resolved`) or the problem statement is abandoned (`cancelled`) -- do
  not call `set_status` unless the user actually asks for a status
  change.
- A change to `classification` ->
  `set_classification(id, type="prb", classification)` instead --
  `update` never accepts or changes `classification`. Fully free-text;
  a blank or whitespace-only value clears it back to `None`/absent.

## 9. Check the schema only for structural changes, and validate before writing if useful

Call the `get_prb_schema` tool (the generated JSON Schema) only for a
whole-body rewrite or a structural change -- adding, removing, or
renaming sections, or editing closed-form content -- to confirm field
names and constraints. Skip the fetch for a local splice (a line-range
replace), where the raw body is already in context: `update` still
validates the spliced result as a whole document before writing
anything, so the skip is safe. Optionally call
`validate(type="prb", content=content, full=False)` beforehand to dry-run the new body
without writing anything -- `update` already performs the same
validation internally, so this step is never required, only a
convenience.
