---
description: Repair a specmgr document that fails to parse -- $1 is the domain (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg), optional $2 is the document id.
agent: doc-repairer
---

Repair a failing specmgr document. My input:

- `$1` (required): the document's domain -- one of the whole-body domains
  `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`sop`/`feat`/`vcr`/`sysrs`/
  `txt`/`set`/`svg`.
- `$2` (optional): the failing document's id (a lowercase-hex uuid, or a
  `feat-NNN-slug` for `feat`). When absent, discover the failing document
  via `list_<type>()`'s `<failed to parse>` row instead.

1. Parse the pair from my input. If `$1` is missing or is not one of the
   whole-body domains above, or if `$2` is present but malformed for its
   domain, ask me for a clean pair with the `question` tool rather than
   guessing.
2. Apply your own workflow (discover, raw read, fix only what the error
   addresses, loop `validate` with `full=True`, raw write-back, post-write
   confirmation) to this `<type> [id]` pair. Keep the frontmatter
   byte-for-byte, except the `version:` line: when the error names the
   field `version` (`field 'version'`), set it to the expected value the
   error names, or add it when it is missing (when the error says the
   frontmatter is missing or empty, add a `---` delimited frontmatter
   block that holds `version: '<expected>'`). A `'version'` only in
   pydantic's `input_value` echo of the whole frontmatter does not count.
   For `svg`, a missing or
   invalid specmgr block is repaired with `adopt_svg(path, id=...)` on the
   stored file, never by writing a block by hand -- except a `version`-only
   defect (an error that names the field `version`, `field 'version'`, a
   missing key included), whose
   `version:` line is set or added by hand, keeping `status` and
   `classification`; a defect in the body, more
   than one block and `id="specmgr"` on another element (which `adopt_svg`
   rejects) go through the raw-file loop. The capped `validate` message
   can cut off later frontmatter errors (the `version` error and its
   expected value included): fix the first reported error, call
   `validate` again, and repeat until it passes; never guess an expected
   value from a cut-off message.
3. Report the document's `path`, the original error, the fix you applied,
   and the post-write confirmation outcome -- the repair counts as done
   only once `get_<type>(id)` (or `list_<type>()` again) parses the file
   as it now exists on disk. Do not commit, and do not touch any other
   file.
