---
name: specmgr-svg
description: Use when storing, importing, adopting or maintaining an SVG image as a specmgr document -- "adopt this svg", "import this diagram", "store this image in specmgr", "add the exported C4/PlantUML diagram", "re-import the regenerated svg", "the svg lost its metadata", "change the status of this svg" -- the specmgr `svg` domain (`create_svg`, `adopt_svg`, the generic update/edit/set_status/set_classification/delete/validate tools with type="svg", and the specmgr://svg/rules resource), including the adopt flow for a new file, a damaged stored file, a regenerated image and a language variant.
---

# SpecMgr SVG Images

An `svg` document is an SVG image that carries the specmgr frontmatter in
one `<metadata id="specmgr">` element (the specmgr block) inside the file
itself; the body is the file without that block (feat-275-svg). specmgr
never draws, converts or sanitizes images: it stores, validates and
maintains SVG files that other tools produce (Structurizr, PlantUML, ...).
Documents live at `docs/svg/<language>/<id[:2]>/<uuid>-<slug>.svg`.

Read the `specmgr://svg/rules` resource before you work on an `svg`
document: it holds the accepted input form, the security allowlist (specmgr
rejects, it never strips content) and the text set (root `title` and root
`desc`) that references and the similarity search read.

## Ground rules

- **Never change a file without the user's consent.** specmgr rejects a
  file that breaks the rules; it never fixes one. If a tool reports a
  defect in the image itself, tell the user and ask before you edit
  anything.
- **Relay a `ValidateResult` verbatim.** Every write tool returns a
  non-raising `ValidateResult` (`valid=false`, one message) when the
  content is rejected, and nothing is written. Show the user the message
  exactly as returned, including the fix it names; do not paraphrase it
  and do not retry with a changed file unless the user agrees.
- **Never write or edit the specmgr block by hand.** The tools own it: a
  block inside submitted content is removed unread, and a fresh one is
  written. The one exception is a `version`-only defect: when a
  `ParseFailureResult`'s `error` names the field `version`
  (`field 'version'`; a `'version'` only in the `input_value` echo of the
  whole frontmatter, after an error of another field, does not count),
  branch on its signature. `written with a newer schema version`: stop
  and ask the user with the `question` tool whether a newer SpecMgr wrote
  the file; a newer SpecMgr -- tell the user to upgrade SpecMgr and
  touch nothing; a hand edit of the version -- set only the `version:` line to
  the value the error names; unsure -- change nothing (`adopt_svg` refuses
  such a block). `not a version in the schema history` (a wrong, blank or
  non-string value, or `Found no version key` for a missing key): follow
  `specmgr://schema-history/svg` and set or add only the `version:` line
  in the block of the stored file to the expected value the error names
  (the schema version of the document type, not a revision). In both
  cases check it with `validate(type="svg", full=True)`, and do not call
  `adopt_svg` -- this keeps `status` and `classification`. The capped
  `validate` message can cut off later frontmatter errors (the `version`
  error comes first and can hide them): fix the first reported error, call
  `validate` again, and repeat until it passes; never guess an expected
  value from a cut-off message.
- **You never commit.**

## The adopt flow (a file on disk)

`adopt_svg` exists because an image is usually too large to pass as text.
Use it for every SVG file the user points at.

1. **Use an absolute path.** The server process's working directory may
   differ from yours, so resolve the user's path to an absolute one before
   you call the tool. The path must end with `.svg`.
2. **A new file** (not yet a specmgr document): call
   `adopt_svg(path, title)`. Pass `title` only when the file has no root
   `title` element (most diagram exports have none). When you do not know
   the title, ask the user with the `question` tool -- never invent one. If
   the file already has a root `title`, call `adopt_svg(path)` without it
   (a `title` for a file with a root `title` is rejected).
3. **Import again for an existing document**: call
   `adopt_svg(path, id=<the document's id>)` when
   - a stored file is reported as not adopted at its shard position (no
     specmgr block, for example after an optimizer or editor removed it;
     the id is the UUID at the start of the file name `<uuid>-<slug>.svg`,
     and `path` may be the stored file itself),
   - another tool damaged the stored file's block (not for an error that
     names the field `version`, `field 'version'`: that one is the hand fix
     above), or
   - the user regenerated the image of an existing document.

   Not for a stored file with more than one specmgr block, or with
   `id="specmgr"` on another element: `adopt_svg` rejects both. Repair that
   file in the raw text instead (the `repair` prompt's route: remove the
   extra block, keeping the one with this document's frontmatter, or give
   the other element another `id`, then loop
   `validate(type="svg", full=True)` until it passes).

   The document keeps its id, its path and its file name. When the stored
   document still parses, its frontmatter is kept and only `updated` is
   bumped. When the stored file does not parse -- for ANY reason, a
   missing or unreadable block or a defect in the body alike -- a fresh
   block is written with the same id: this resets `status` to `draft`,
   `version` to the type's schema version, `created` and `updated` to
   now, and drops the `classification`. Before the call, note the
   `status` and the
   `classification` the stored block still shows in the raw file; tell the
   user plainly which values are reset, and restore the status with `set_status` and the
   classification with `set_classification` (both `type="svg"`) when they
   want them back (there is no `draft -> final`: restore `final` in two
   steps, `review` first, then `final`). When the new file has no root `title` and you pass no
   `title`, the stored document's title is carried over; if the stored file
   gives no title either, the `ValidateResult` names the `title` parameter:
   ask the user with the `question` tool and call again with it.
4. **A language variant** (a translated image): pass `language` (for
   example `"de"`) and `id=<the EN source's id>`; the variant is created
   when it does not exist and imported again when it does. A NEW variant
   does not carry the EN title over: when the translated file has no root
   `title`, pass the translated `title` (ask the user with the `question`
   tool when you do not know it).
5. **Report**: the returned `AdoptSvgResult` (the frontmatter and the
   absolute path of the stored document), and tell the user that the
   source file was left in place, unchanged -- `adopt_svg` copies, it never
   moves or deletes the file they gave you (unless that file was the stored
   document itself).

A `ValueError` (a path without `.svg`, a malformed id or language, a
`title` that cannot be written as XML), a `FileNotFoundError`, an
`SvgNotFoundError` (an `id` that names no document; for a variant, an EN
source that does not exist) or, from `create_svg`, a `FileExistsError` (the
variant exists already: use `adopt_svg` with the id to import it again) is
raised before anything is written: report it and ask the user for a
corrected input.

## Other `svg` tasks

- **Store SVG text you already have**: `create_svg(content, title=None)`,
  with the same title rules as `adopt_svg`; `language` plus the EN `id`
  creates a variant. It returns the new frontmatter only.
- **Read**: `get_svg(id)` (frontmatter, title, `desc`), `get_svg(id,
  raw=True)` for the body (the file without the block; `numbered=True`
  gives the line numbers `update` takes), `list_svg()`, `parse_svg(path)`.
  A document that fails to parse is a `ParseFailureResult` /
  failed row; a missing or invalid block is repaired with the import-again
  case above (the `repair` prompt routes there too), except a
  `version`-only defect, which is the hand fix of the `version:` line.
- **Change the image text**: the generic `edit(type="svg", id, old_str,
  new_str)` (an exact match in the body) or `update(type="svg", id,
  content, offset, limit)`; the body must keep a non-empty root `title`.
- **Status and classification**: `set_status(type="svg", id, status)` --
  `draft -> review`, `review -> draft`, `review -> final`, `final -> draft`
  -- and `set_classification(type="svg", id, classification)`; both rewrite
  the block only, the body stays byte-identical.
- **Check before writing**: `validate(type="svg", content, full=False)`
  for a body, `full=True` for a complete stored file.
- **Delete**: `delete(type="svg", id)` removes the file (with `language`,
  only that variant). Ask the user first.

Ask the user with the `question` tool whenever the path, the id, the title
or the language is missing or ambiguous -- do not guess.
