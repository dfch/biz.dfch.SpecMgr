# SVG Image Schema History

The schema versions of the `svg` document type, newest first. The frontmatter `version` is the schema version of the type, not a revision of the document: SpecMgr writes it on every write, and a document must never get a higher `version` by hand. On read, SpecMgr accepts exactly the versions listed here for the major of the newest entry. Each entry says what changed, which sections it introduced, whether existing documents must change, and how to convert a document to it. A version higher than the newest entry here (a newer minor or a newer major) is not converted: either a newer SpecMgr wrote the document (upgrade SpecMgr and change nothing), or the version was raised by hand (ask the user; only after the user confirms, set the `version` line to the newest entry here).

## 1.0.0

### What Changed

The first schema version of the type that SpecMgr checks on read (feat-307): the frontmatter `version` became the schema version of the `svg` type, mandatory on read and written by SpecMgr on every write. SpecMgr 0.40.0 and older accepted any `1.x.y` value and a missing key.

### Sections Introduced

None. The body structure is the one the `get_svg_schema` tool describes and the `get_svg_template`/`get_svg_example` tools show.

### Existing Documents

A document written by SpecMgr 0.40.0 or older may have no `version` key, or a revision-style value such as `1.0.1`; it fails with the error signature `not a version in the schema history` and is converted as below. Its body does not change. A value such as `1.4.0` (a minor higher than any entry here) fails with the signature `written with a newer schema version` instead: follow the advice of that error, not this conversion.

### Conversion

1. Set only the `version` line to the current version of this type (the newest entry of this history) and run `validate(full=True)` on the whole document. If it is valid, the conversion is done; convert the body only if it is not.
2. The value to set is the version of the newest entry of this history; the line to change is the `version:` line in the specmgr block (`<metadata id="specmgr">`) of the file. Change no other line of the frontmatter.
3. If `validate` still reports an error, it is a body error that has nothing to do with the version: fix it as the error says, compare with `get_svg_template`/`get_svg_example`, and validate again until the document is valid.
