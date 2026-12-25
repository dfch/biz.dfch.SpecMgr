## 1a. `svg` only: a block defect is repaired with `adopt_svg`

An `svg` document is an SVG file whose frontmatter lives in one specmgr
block, the `<metadata id="specmgr">` element (see the `specmgr://svg/rules`
resource). Decide from the `error` of step 1 which part is broken:

- **More than one block, or `id="specmgr"` on another element** -- the
  `error` says the file has more than one specmgr block, or that an element
  other than the block carries `id="specmgr"`. `adopt_svg` rejects exactly
  these two cases (like `create_svg`), so do NOT call it: repair the raw
  file with steps 2 to 6. In step 3 remove the extra block (keep the one
  block that holds this document's frontmatter, byte-for-byte; the `error`
  names the lines of every block), or give the other element another `id`;
  change nothing else. In step 4 `content` is the complete raw text of the
  file, with `type="svg"` and `full=True`.
- **Only `version` is wrong, missing or newer** -- check this case before
  the next one: the `error` names the field `version` (`field 'version'`; a
  `'version'` only in pydantic's `input_value` echo of the whole
  frontmatter, after an error of another field, does not count). Branch on
  its signature (step 3): `written with a newer schema version` -- stop and
  ask the user with the `question` tool whether a newer SpecMgr wrote the
  document (a newer SpecMgr: upgrade SpecMgr, touch nothing; a hand edit of
  the version: set only the `version:` line to the value the error names;
  unsure: change nothing); `not a version in the schema history` (a wrong,
  blank or non-string value, or `Found no version key` for a missing key)
  -- follow `specmgr://schema-history/svg`, whose first step sets only the
  `version:` line. This is the one case where the block is
  edited by hand: do NOT call `adopt_svg` (its fresh block would reset
  `status` and `classification`, and it refuses a block written with a
  newer schema version). Unless the branch says to touch nothing, repair
  the raw file with steps 2 to 6: in step 3 set only the `version:` line in
  the block's frontmatter to the expected value the error names, or add
  `version: '<expected>'` when the key is missing, and change nothing else
  in the block or the body. In step 4 `content` is the complete raw text of
  the file, with `type="svg"` and `full=True`; if `validate` then names
  another block defect, follow the next case. The capped `validate` message
  can cut off a later error (the `version` error comes first and can hide
  it): fix the first reported error, call `validate` again, and repeat
  until it passes; never guess an
  expected value from a cut-off message.
- **A missing or invalid block** -- every other `error` that says the file
  has no specmgr block, or names the specmgr block, its frontmatter or a
  frontmatter field (a block that holds a child element, a comment or a
  processing instruction, a block larger than its 64 KiB limit, a block
  without a `---` delimited YAML frontmatter, a YAML error, or a wrong
  `type`/`id`/`status`/`created`/`updated` value):
  NEVER write or edit the block by hand (the `version` case above is the
  one exception). Import the stored file again with
  the `adopt_svg` tool instead:
  `adopt_svg(path=<the document's absolute path>, id=<the document's id>)`,
  plus `language=<the variant's language>` when the path lies in a language
  directory other than `en` (the id is the same for every language). The
  id is the given id, or, without one, the UUID at the start of the file
  name (`<uuid>-<slug>.svg`). The call keeps the document's id, path and
  file name and the root `title`, and leaves the body unchanged. Because
  the stored file does not parse (whatever the defect), it always writes a
  fresh block (status `draft`, the type's schema version, new
  `created`/`updated`, no `classification`): BEFORE the call, note the
  `status` and the
  `classification` the broken block still shows in the raw file (read it
  with the host's file-read tool), tell the user which values will be
  reset, and, when they want them back,
  restore the status with `set_status` and the classification with
  `set_classification` (both with `type="svg"`). The `svg` status machine
  has no `draft -> final`: to restore `final`, call `set_status` twice,
  first with `review`, then with `final`. If `adopt_svg` returns a
  `ValidateResult`, the body is broken as well: relay its message
  verbatim and, if it names the `title` parameter, ask the user for the
  title with the `question` tool and call `adopt_svg` again with it.
  Then skip steps 2 to 5 and go to step 6.
- **A defect in the body** -- every other `error` (a DOCTYPE or entity
  declaration, the body size limit of 4 MiB or the raw-text limit of both
  limits together, a non-UTF-8 encoding declaration, XML that is
  not well-formed, the root element, the security allowlist, a missing or
  empty root `title`): continue with steps 2 to 6. In step 3 change only the
  body: leave the specmgr block byte-for-byte as it is (it carries the
  frontmatter, so the frontmatter rules of step 3 apply to it unchanged).
  In step 4 `content` is the complete raw text of the file, the block
  included, with `type="svg"` and `full=True`.

