You are revising an existing svg document, id: $id

Requested change: $instructions

An svg document is one SVG file with two parts: the specmgr block (the
`<metadata id="specmgr">` element that holds the YAML frontmatter) and the
body (the file without that block). Follow this sequence exactly. Every
change to the document goes through the specmgr MCP tools listed below;
never write the specmgr block yourself (the one exception is the
`version:` line of a block whose `version` is wrong, missing or, after
the user's answer, raised by hand, step 1).

## 1. Read current state first

Call `get_svg(id)` to load the document's frontmatter, title and `desc`.
Never assume prior state -- the on-disk file is always the source of truth
and may have been changed by another tool since you last saw it. If it
returns a `ParseFailureResult`, the stored file fails to parse. Check the
`version` case first: when its `error` names the field `version`
(`field 'version'`; a `'version'` only in pydantic's `input_value` echo of
the whole frontmatter, after an error of another field, does not count), do
not call `adopt_svg` -- this is the one case where the block is edited by
hand, and `adopt_svg` refuses a block written with a newer schema version.
Branch on the signature. `written with a newer schema version`: stop and
ask the user with the `question` tool whether a newer SpecMgr wrote the
document; a newer SpecMgr -- tell the user to upgrade SpecMgr and change
nothing; a hand edit of the version -- set only the `version:` line to the
value the error names; unsure -- change nothing.
`not a version in the schema history` (a wrong, blank or non-string value,
or `Found no version key` for a missing key): follow
`specmgr://schema-history/svg` and the `repair` prompt's raw-file route,
and set or add only the `version:` line in the block to the expected value
the error names (`version` is the schema version of the document type, not
a revision); `status` and `classification` are kept. If `validate` then
names another block defect, the `adopt_svg` recovery below applies to it.
Otherwise, when its `error` says the file has no specmgr block (another
tool removed it), or names the specmgr block, its frontmatter or a
frontmatter field (an invalid block), the recovery is
`adopt_svg(<the result's path>, id=$id)` on the stored file itself. Because
the stored file does not parse, that call writes a fresh block (status
`draft`, the type's schema version, new `created`/`updated`, no
`classification`): before it, note the `status` and the `classification`
the broken block still shows in the raw file and tell the user; restore
them afterwards with `set_status` and `set_classification` if the user
wants them back. For any other `error` (more than one block, `id="specmgr"`
on another element, a defect in the body) follow the `repair` prompt's
raw-file route (`adopt_svg` rejects the first two); relay the error
verbatim and ask the user how to proceed.

## 2. If no change was specified

If "Requested change" above says "(not given)", ask the user what they
want to change before calling any write tool.

## 3. Map the requested change to the right tool

- A regenerated image (a new export of the same diagram) -> import it again
  with `adopt_svg(path, id=$id)` (an absolute path): the frontmatter is
  kept (`updated` bumped), the body is replaced, and the id, the path and
  the file name stay. When the new file has no root `title`, the stored
  title is carried over; pass `title` to set a new one.
- A change to the body text -- the root `title`, the root `desc`, a label
  -- -> the generic `edit` tool called with `type="svg"`:
  `edit(id, type="svg", old_str, new_str)`; `old_str` must match the body
  byte-exactly and be unique (unless `replace_all=True`). Read the current
  body via `get_svg(id, raw=True)` first to copy the exact text (the body
  never contains the specmgr block).
- A line-range or whole-body change -> the generic `update` tool called
  with `type="svg"`. For a **line-range replace**, first call
  `get_svg(id, raw=True, numbered=True)` to see every body line prefixed
  with its 1-based body-line number, then call
  `update(id, type="svg", content, offset=..., limit=...)` with only the
  replacement lines (strip the `"<n>: "` prefixes). For a **whole-body
  replace**, `content` is the complete new SVG text. The frontmatter is
  preserved automatically; only `updated` changes. A specmgr block inside
  `content` is removed unread; the result must keep a root `title`. A
  line-range replace leaves every line outside the range unchanged.
- A change to `status` -> `set_status(id, type="svg", status)`; `status`
  is one of: draft, review, final (draft -> review, review -> draft,
  review -> final, final -> draft). Do not call it unless the user asks.
- A change to `classification` ->
  `set_classification(id, type="svg", classification)`; the value must not
  contain `]]>` or a character XML 1.0 does not allow (a blank value clears
  it).

`set_status` and `set_classification` rewrite the specmgr block only; the
body stays byte-identical. `update` and `edit` change only the addressed
part of the body and write the block in its canonical form.

## 4. Check the schema only for structural changes, and validate before writing if useful

Call the `get_svg_schema` tool (the generated JSON Schema) only for a
whole-body rewrite or a structural change -- to confirm field names and
constraints. Skip the fetch for a local splice (a line-range replace or an
`edit`), where the raw body is already in context: `update`, `edit` and
`adopt_svg` all validate the result as a whole document before writing
anything, so the skip is safe. The accepted input form and the security
allowlist are in the `specmgr://svg/rules` resource; a content failure
returns a non-raising `ValidateResult` whose message names the fix --
relay it verbatim.
