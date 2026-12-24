# Use Case Schema History

The schema versions of the `uc` document type, newest first. The frontmatter `version` is the schema version of the type, not a revision of the document: SpecMgr writes it on every write, and a document must never get a higher `version` by hand. On read, SpecMgr accepts exactly the versions listed here for the major of the newest entry. Each entry says what changed, which sections it introduced, whether existing documents must change, and how to convert a document to it. A version higher than the newest entry here (a newer minor or a newer major) is not converted: either a newer SpecMgr wrote the document (upgrade SpecMgr and change nothing), or the version was raised by hand (ask the user; only after the user confirms, set the `version` line to the newest entry here).

## 2.0.0

### What Changed

The v2 schema (`uc/models/v2`): the use case is parsed by the generic markdown engine. An extension is an `### Extension <step reference>. <title>` heading (for example `### Extension 3a. Payment declined`) with a plain ordered list (`1.`, `2.`, ...) of its actions, in place of the compound action numbers of v1 (`3a1.`, `3a2.`, ...); a sub-variation is a `### Step <N>: <title>` heading. With feat-307 the frontmatter `version` became the schema version of the type: `2.0.0` for v2. SpecMgr 0.40.0 and older wrote `1.0.0` for every use case.

### Sections Introduced

None compared with v1; the section names and their order are those the `get_uc_schema` tool describes and the `get_uc_template`/`get_uc_example` tools show.

### Existing Documents

Every use case at `1.0.0` must change its `version` to `2.0.0`. A document written by SpecMgr since the v2 rebuild already has a v2 body and needs nothing else. A document hand-written for the v1 schema must also convert its extensions and sub-variations.

### Conversion

1. Set only the `version` line to the current version of this type (the newest entry of this history) and run `validate(full=True)` on the whole document. If it is valid, the conversion is done; convert the body only if it is not.
2. The value to set is `2.0.0`; the line to change is the frontmatter `version:` line. Change no other line of the frontmatter.
3. If `validate` reports a body error, convert the v1 body: rewrite each extension as an `### Extension <step reference>. <title>` heading followed by a plain ordered list of its actions (`3a1.`, `3a2.` become `1.`, `2.`), and each sub-variation as a `### Step <N>: <title>` heading. Every step reference must name an existing step of the main success scenario.
4. Compare with `get_uc_template`/`get_uc_example`, fix the remaining errors as `validate` reports them, and validate again until the document is valid.
