You are repairing a `$type` document that currently fails to parse.

Target:
- type: `$type`
- id: $id

Follow this sequence exactly. The raw read in step 2 and the write-back in
step 5 use YOUR OWN host file read/write tools (e.g. `read`/`write`), not
any specmgr MCP tool: no specmgr MCP tool can return the raw content of a
document that fails to parse -- `get_$type` with `raw=True` returns the
non-raising parse-failure result for such a document instead of its raw
text, and the generic `update` (or `edit`) tool re-parses the existing
document before it can write anything, returning the non-raising
`ParseFailureResult` for a broken one instead of writing or raising (a
truly-absent id still raises the domain's not-found error) and never
writing anything -- so a document that fails to parse is structurally
unreachable through the MCP server for both reading and writing. If your
host has no file read/write tools, skip straight to "Diagnose-only
degradation" below and do not attempt any step that needs them.

Make a todo list and use the `question` tool whenever something is
ambiguous -- do not guess.

## 1. Discover the failing document and its error

- **With an id** (the `id:` line above is a real id, not the literal
  `(not given --` placeholder text): call `get_$type` with that id. A
  document that exists but fails to parse is returned, NOT raised: the
  result carries `error` (the parse-failure message -- field path and
  cause, plus a 1-based line reference and fix hint for structural
  failures -- byte-identical to `list_$type()`'s failed row `error`
  for the same file, including the trailing pydantic documentation line --
  **except for `feat`**, where this byte-identity is time-qualified: a
  cold/not-yet-converged `list_feat` row may carry a transiently-healthy or
  dirty-stage-specific `error` instead until its background warmup (or
  this very `get_feat` call) has fully parsed the file; `get_feat` itself
  always fully parses and is the one unconditional, full-fidelity
  authority regardless)
  and
  `path` (the absolute on-disk file you will read in step 2 and write
  back in step 5). That `error` is the defect you will fix. If the id is
  truly absent, `get_$type` raises the domain's not-found error -- in
  that case there is nothing to repair under that id: use the `question`
  tool to ask for the right id (or scan `list_$type()`'s failed rows)
  rather than guessing. If the call instead returns the parsed document
  (it parses cleanly), there is nothing to repair -- report that and
  stop.
- **Without an id**: call `list_$type()` and scan its rows for the failed
  one: its `title` and `status` carry the fixed `<failed to parse>`
  marker, its `id` is `null`, and its `ref`/`path`/`error` are populated.
  Its `error` holds the parse failure (field path and cause -- a 1-based
  line reference and fix hint for structural failures, the violated
  pattern and offending value for closed-vocabulary failures) -- read
  it. Remember the row's `path` (the on-disk file you will read and later
  write). If no row carries the `<failed to parse>` marker, nothing is
  failing -- report that and stop (**except for `feat`**: a body-level
  defect may still be present but not yet visible in `list_feat`'s row
  until its background warmup converges -- if you suspect this, confirm
  with `get_$type(id)` directly instead of trusting an apparently-healthy
  `list_feat` row). If more than one row does, use the
  `question` tool to ask which document to repair -- do not guess.

${type_route}## 2. Read the raw file with your own file-read tool

Read the file at the document's on-disk `path` with your host's own
file-read tool, not any specmgr MCP tool (see the note above -- none can
return it). You need the complete raw text -- YAML frontmatter and body
together -- because that is the text `validate` will check with `full=True`
in step 4 and the text you will write back in step 5.

## 3. Fix only what the error addresses

Apply the smallest fix the enriched error names: the field at the given
field path, on the given 1-based line, per the given cause/fix hint. Do
not reformat, rewrap, reorder, or "improve" anything else in the document.
While doing so:
- Preserve the YAML frontmatter's `id`, `created`, `status`, and `version`
  fields byte-for-byte -- do not change their values or their order.
- The one exception is `version`, the schema version of the document type
  (not a revision of the document). An error that names the field
  `version` (`field 'version'`) carries one of two signatures; branch on
  the signature, never on `field 'version'` alone:
  - `written with a newer schema version`: a newer SpecMgr may have
    written the document, and setting `version` would downgrade it. Stop
    and ask the user with the `question` tool whether a newer SpecMgr
    wrote it. A newer SpecMgr: tell the user to upgrade SpecMgr and touch
    nothing. A hand edit of the version: set only the `version:` line to
    the value the error names. Unsure: change nothing.
  - `not a version in the schema history`: read the
    `specmgr://schema-history/$type` resource the error names and follow
    its conversion. Its first step: set the `version:` line to the
    expected value the error names, or add `version: '<expected>'` when
    the key is missing (`Found no version key`), then run `validate` with
    `full=True` (step 4), and convert the body only if that fails. When
    the error ends with `Found no frontmatter`, the file has no
    frontmatter block to add the line to: add a `---` delimited
    frontmatter block at the top of the file that holds
    `version: '<expected>'`.
  Change nothing else in the frontmatter, and never bump `version`
  yourself. A `'version'` that appears only in pydantic's `input_value`
  echo of the whole frontmatter (after an error of another field) is not
  a `version` error.
- A body error about a section the schema does not know may come from a
  newer SpecMgr (such content carries no version signal). Ask the user
  with the `question` tool before you remove a section, and never delete
  a reference section only to make `validate` pass (for example
  `## Related Artifacts` or one of its sub-sections).
- Leave the frontmatter's `updated` field exactly as it is -- a repair is
  not an edit, and `updated` must not move.
- Change nothing outside the defect the error addresses.
If the error's cause/fix hint does not pin down a unique fix, use the
`question` tool to ask -- do not guess.

## 4. Loop the generic `validate` tool until green

Call the generic `validate` MCP tool with `type="$type"`, `content` set to
the full raw text you are about to write, and `full=True` (i.e.
`validate(type="$type", content=<full raw text>, full=True)`) --
`full=True` because that text includes the frontmatter, not just the body.
While it returns `valid: false`, read the enriched `errors[].message`
(field path, 1-based line, cause/fix hint), apply the smallest fix under
step 3's rules, and call `validate` again. Repeat until it returns
`valid: true`. The `validate` message is capped: when it reports several
frontmatter errors, it can cut off the later ones (the `version` error and
its expected value included), so fix the first reported error, call
`validate` again, and repeat until it passes; never guess an expected
value from a cut-off message.

## 5. Write the repaired text back with your own file-write tool

Write the final, `validate`-green text -- the complete raw text,
frontmatter and body -- back to the SAME on-disk `path` with your host's
own file-write tool, preserving the file's existing encoding and line
endings. NEVER write it back via the generic `update` (or `edit`) MCP tool:
`update` (or `edit`) re-parses the existing document before it can write
anything, and for a document that fails to parse it returns the non-raising
`ParseFailureResult` (`error`/`path`/`id`) instead of writing or raising
(a truly-absent id still raises the domain's not-found error) -- nothing
is ever written, so `update` (or `edit`) is structurally unable to repair
this document.

## 6. Confirm the repair against the file as it now exists on disk

A green `validate` result only proves the in-memory text was well-formed;
it does not prove the bytes your host's file-write tool actually put on
disk (encoding, line-ending, or partial-write differences are all outside
the MCP server's control, since the write itself was host-native, not a
specmgr tool call). So the loop does not end at step 5:
- **With an id**: call `get_$type` with the same id again. The repair
  succeeded only if this call now returns the parsed document (a real
  parse of the real file on disk) rather than a result carrying
  `error`; if it still returns the `error`/`path` result, the on-disk
  file is still broken -- re-read, compare against the validated text,
  fix the difference, and repeat from step 4.
- **Without an id**: call `list_$type()` again. The repair succeeded only
  if the row at the same `path`/`ref` no longer carries the
  `<failed to parse>` marker in its `title`/`status` and its `error` is
  absent (its `id` is populated only if the document actually carries an
  id in its frontmatter).
Only a real parse of the real file counts as success. If the confirmation
fails, re-read the file with your own file-read tool, compare it against
the text that was validated, fix whatever the host's write put on disk
differently, and repeat from step 4.

## Diagnose-only degradation

If your host has no file read/write tools, you cannot apply the repair at
all: do not touch the file. Report (1) the parse failure you found
in step 1, (2) the exact fix you would apply per step 3, and (3) the file
`path` the human must edit -- then stop.

## Scope

- `type` is one of the whole-body specmgr domains:
  req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg.
