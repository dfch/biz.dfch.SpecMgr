# Question and Answer Schema History

The schema versions of the `qa` document type, newest first. The frontmatter `version` is the schema version of the type, not a revision of the document: SpecMgr writes it on every write, and a document must never get a higher `version` by hand. On read, SpecMgr accepts exactly the versions listed here for the major of the newest entry. Each entry says what changed, which sections it introduced, whether existing documents must change, and how to convert a document to it. A version higher than the newest entry here (a newer minor or a newer major) is not converted: either a newer SpecMgr wrote the document (upgrade SpecMgr and change nothing), or the version was raised by hand (ask the user; only after the user confirms, set the `version` line to the newest entry here).

## 2.0.0

### What Changed

The v2 schema (`qa/models/v2`): a category section holds zero or more adjacent, un-headed question and answer pairs in place of one `### <heading>` sub-section per pair (v1). A pair is an optional comment, the question as a block quote that starts with its bold question number (`> **<d>.<NNNN>**: <question>`, one category digit and a four-digit sequence per category), then the free-form answer. A `## Elicitation Context` section sits between `## General` and `## Functional Suitability`. With feat-307 the frontmatter `version` became the schema version of the type: `2.0.0` for v2. SpecMgr 0.40.0 and older wrote `1.0.0` for every QA document.

### Sections Introduced

`## Elicitation Context`, between `## General` and `## Functional Suitability`, with the same shape as the nine ISO/IEC 25010:2023 characteristic sections.

### Existing Documents

Every QA document at `1.0.0` must change its `version` to `2.0.0`. A document written by SpecMgr since the v2 schema already has a v2 body and needs nothing else. A document hand-written for the v1 schema must also convert its question and answer pairs.

### Conversion

1. Set only the `version` line to the current version of this type (the newest entry of this history) and run `validate(full=True)` on the whole document. If it is valid, the conversion is done; convert the body only if it is not.
2. The value to set is the version of the newest entry of this history; the line to change is the frontmatter `version:` line. Change no other line of the frontmatter.
3. If `validate` reports a body error, convert the v1 body: replace each `### <heading>` pair by a block-quoted question with its number (`> **<d>.<NNNN>**: <question>`, numbered in order within its category) followed by the answer text; add `## Elicitation Context` after `## General` if it is missing. An unanswered question gets an answer that starts with `TODO: `.
4. Compare with `get_qa_template`/`get_qa_example`, fix the remaining errors as `validate` reports them, and validate again until the document is valid.
