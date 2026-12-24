---
name: repair
description: >-
  Use when you encounter a specmgr document that fails to parse -- a
  `list_<d>` row whose `title`/`status` carry the `<failed to parse>`
  marker (null `id`, populated `ref`/`path`/`error`), or a `get_<d>` call
  that returns the non-raising parse-failure result (a document that
  exists but fails to parse: `error`/`path`/`id` fields, the `error` text
  carrying the same parse defect as `list_<d>`'s failed row, unconditional
  for every domain except `feat`, where that identity is time-qualified by
  the background warmup's convergence (DEC
  3982712a-a46b-4b2b-809f-9c6925a49b44)) -- whether
  surfaced by
  an explicit `/repair` request or organically while you are working with
   specmgr documents mid-task. Whole-body domains only
   (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg).
---

# Repair

A specmgr whole-body document currently fails to parse, and you have
stumbled onto it -- explicitly (via `/repair`) or organically (a
`<failed to parse>` row in a `list_<d>` result, or a `get_<d>` call that
returned the non-raising parse-failure result). Do not let the failure
propagate: repair it, or report it clearly.

## How

- **Prefer delegation.** If your host can launch subagents (a `task` tool
  is available) and the `doc-repairer` agent is among them, delegate to
  `doc-repairer` with the `<type> [id]` pair. It runs the full loop with
  real file access and reports the post-write confirmation outcome.
- **Otherwise, run the condensed loop yourself** (the same workflow the
  specmgr `repair` MCP prompt narrates):
  1. **Discover**: with an id, `get_<type>(id)` -- a broken document is
      returned, not raised: read the result's `error` (the parse failure,
      the same defect `list_<type>()`'s failed row carries -- unconditional
      for every domain except `feat`, whose row is time-qualified by the
      background warmup's convergence (DEC
      3982712a-a46b-4b2b-809f-9c6925a49b44); `get_feat`'s own `error` stays
      the full-fidelity authority in every case) and its `path`;
      without,
     `list_<type>()` -- find the failed row (`<failed to parse>` marker
     in `title`/`status`, null `id`, populated `path`/`error`).
     **For `svg`**: when the `error` says the file has more than one
     specmgr block, or that another element carries `id="specmgr"`, repair
     the raw file (steps 2 to 6: remove the extra block, keeping the one
     with this document's frontmatter, or rename the other element's `id`)
     -- `adopt_svg` rejects both. When the `error` names the field
     `version` (`field 'version'`; a `'version'` only in the
     `input_value` echo of the whole frontmatter, after an error of
     another field, does not count), do not call `adopt_svg` (it refuses
     a block written with a newer schema version): this is the one case
     where the block is edited by hand -- branch on the signature as in
     step 3, continue with step 2 and, in step 3, set or add only the
     `version:` line in the block (this keeps `status` and
     `classification`).
     Otherwise, when the `error` says the file
     has no specmgr block, or names the specmgr block
     (`<metadata id="specmgr">`), its frontmatter or a frontmatter field,
     do not write or edit the block by hand: call
     `adopt_svg(path=<the absolute path>, id=<the id, or the UUID at the
     start of the file name>)` (plus `language` for a variant outside
     `en/`), relay a `ValidateResult` verbatim, tell the user when a fresh
     block replaced an unreadable one (status `draft`; restore it with
     `set_status`/`set_classification` if they want -- `final` takes two
     steps, `review` then `final`), and go to step 6.
     Every other `svg` error is a body defect: continue with step 2 and
     leave the block byte-for-byte unchanged.
  2. **Raw read**: read the complete file at the row's `path` with your
     own host file-read tool. No specmgr MCP tool can return the raw
     content of a document that fails to parse, and the generic `update`
     (or `edit`) tool cannot repair it (it re-parses the existing document
     before it can write anything and, for a broken one, returns the
     non-raising `ParseFailureResult` instead of writing or raising -- a
     truly-absent id still raises the domain's not-found error).
  3. **Fix minimally**: only what the enriched error names (field path,
     1-based line, cause/fix hint). Preserve the frontmatter
     `id`/`created`/`status`/`version` byte-for-byte; leave `updated`
     untouched -- a repair is not an edit. The one exception is
     `version`, the schema version of the document type (not a revision).
     An error that names the field `version` (`field 'version'`) carries
     one of two signatures; branch on it, never on `field 'version'`
     alone. `written with a newer schema version`: a newer SpecMgr may
     have written the document -- stop and ask the user with the
     `question` tool whether a newer SpecMgr wrote it; a newer SpecMgr:
     tell the user to upgrade SpecMgr and touch nothing; a hand edit of
     the version: set only the `version:` line to the value the error
     names; unsure: change nothing.
     `not a version in the schema history`: follow the
     `specmgr://schema-history/<type>` resource the error names -- set the
     `version:` line to the expected value the error names, or add
     `version: '<expected>'` when it is missing (`Found no version key`;
     for `Found no frontmatter`, add a `---` delimited frontmatter block
     that holds it), validate, and convert the body only if that fails.
     A `'version'` only in the `input_value` echo of the whole frontmatter
     is not a `version` error. A body error about a section the schema
     does not know may come from a newer SpecMgr: ask the user with the
     `question` tool before you remove a section, and never delete a
     reference section only to make `validate` pass.
  4. **Validate loop**: `validate(type="<type>", content=<full raw text>, full=True)` until `valid: true`.
     The capped message can cut off later frontmatter errors (the `version`
     error and its expected value included): fix the first reported error,
     call `validate` again, and repeat until it passes; never guess an
     expected value from a cut-off message.
  5. **Write back**: the green text to the same `path` via your own host
     file-write tool -- never via `update` (or `edit`).
  6. **Confirm on disk**: `get_<type>(id)` again (success is the parsed
     document, not an `error`-carrying result) or `list_<type>()` again
     -- the row's marker and `error` must be gone. Only a real parse of
     the real file counts as success.
  7. **Diagnose-only**: if your host has no file read/write tools, do not
     touch the file -- report the error, the fix you would apply, and the
     `path`, then stop.

Ask the user (via your host's question mechanism) rather than guessing
whenever the error does not pin down a unique fix, or when more than one
row is failing and no id was given. Never commit as part of a repair.
