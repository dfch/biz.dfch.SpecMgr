# Problem Statement Schema History

The schema versions of the `prb` document type, newest first. The frontmatter `version` is the schema version of the type, not a revision of the document: SpecMgr writes it on every write, and a document must never get a higher `version` by hand. On read, SpecMgr accepts exactly the versions listed here for the major of the newest entry. Each entry says what changed, which sections it introduced, whether existing documents must change, and how to convert a document to it. A version higher than the newest entry here (a newer minor or a newer major) is not converted: either a newer SpecMgr wrote the document (upgrade SpecMgr and change nothing), or the version was raised by hand (ask the user; only after the user confirms, set the `version` line to the newest entry here).

## 1.1.0

### What Changed

The optional `## Related Artifacts` section is added (feat-326), after `## References` and before `## More Information`: the sub-sections `### Requirements`, `### Decisions`, `### Goals`, `### Risks` and `### Other Artifacts`, in this order, each optional. `### Requirements`, `### Decisions`, `### Goals` and `### Risks` hold only `REQ`, `DEC`, `GOL` and `RSK` references, respectively; `### Other Artifacts` is a bullet list of `<TAG> <id>: <title>` items, each with an optional notes paragraph, that accepts any of the reference tags `GOL`, `PRB`, `QA`, `UC`, `REQ`, `RSK`, `DEC`, `VCR`, `SYSRS`, `TXT`, `SVG`, `SOP`, `TSK`, `SET` or `FEAT` (`FEAT` with the full `feat-NNN-slug` or the bare `feat-NNN` id, every other tag with a UUID); the same `<TAG>` and id twice in the list is rejected. `## References` stays free-form and unchanged. A minor version: every document valid at `1.0.0` is valid at `1.1.0`.

### Sections Introduced

`## Related Artifacts` (optional), after `## References` and before `## More Information`, with its sub-sections.

### Existing Documents

No change needed; the version is updated on the next write. A document at `1.0.0` stays valid and moves to `1.1.0` the next time SpecMgr writes it (`update`, `edit`, `set_status` with a new status, `set_classification`); a `set_status` with an unchanged status writes nothing and keeps `1.0.0`. The version does not gate content: a document at `1.0.0` that already uses `## Related Artifacts` is accepted. SpecMgr 0.40.0 and older reject a document that uses `## Related Artifacts` with a body-structure error; do not repair such a document with an older SpecMgr, upgrade SpecMgr instead.

### Conversion

1. Set only the `version` line to the current version of this type (the newest entry of this history) and run `validate(full=True)` on the whole document. If it is valid, the conversion is done; convert the body only if it is not.
2. From `1.0.0`, setting the version is the whole conversion: the value to set is the version of the newest entry of this history; the line to change is the frontmatter `version:` line. Change no other line of the frontmatter.
3. Adding `## Related Artifacts` is optional and not part of the conversion; add it only when the document has references to record, at the position above, as `get_prb_template`/`get_prb_example` show.

## 1.0.0

### What Changed

The first schema version of the type that SpecMgr checks on read (feat-307): the frontmatter `version` became the schema version of the `prb` type, mandatory on read and written by SpecMgr on every write. SpecMgr 0.40.0 and older accepted any `1.x.y` value and a missing key.

### Sections Introduced

None. The body structure is the one the `get_prb_schema` tool describes and the `get_prb_template`/`get_prb_example` tools show.

### Existing Documents

A document written by SpecMgr 0.40.0 or older may have no `version` key, or a revision-style value such as `1.0.1`; it fails with the error signature `not a version in the schema history` and is converted as below. Its body does not change. A value such as `1.4.0` (a minor higher than any entry here) fails with the signature `written with a newer schema version` instead: follow the advice of that error, not this conversion.

### Conversion

1. Set only the `version` line to the current version of this type (the newest entry of this history) and run `validate(full=True)` on the whole document. If it is valid, the conversion is done; convert the body only if it is not.
2. The value to set is the version of the newest entry of this history; the line to change is the frontmatter `version:` line. Change no other line of the frontmatter.
3. If `validate` still reports an error, it is a body error that has nothing to do with the version: fix it as the error says, compare with `get_prb_template`/`get_prb_example`, and validate again until the document is valid.
