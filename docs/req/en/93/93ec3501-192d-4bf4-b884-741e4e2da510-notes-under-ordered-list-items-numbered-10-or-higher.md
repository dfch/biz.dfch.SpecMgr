---
classification: null
created: '2026-12-04T09:07:06.635+01:00'
id: 93ec3501-192d-4bf4-b884-741e4e2da510
status: draft
type: req
updated: '2026-12-04T12:00:00.000+01:00'
version: 1.0.0
---

# Notes under ordered list items numbered 10 or higher

WHEN a document holds an ordered list item numbered 10 or higher that has continuation paragraphs, THE md parser shall parse those paragraphs as the notes of that item and report each note at its document line.

## Description

The `models/md` parser must accept the notes (continuation paragraphs) of an ordered list item with a marker of three or more characters (`10.`, `100.`) exactly like the notes of an item numbered 1 to 9, and every line it reports, in a parsed node and in an error message, must be the document line. Before the fix, such a document was rejected with "text left over after processing all fields", and the error named a line 2 too low (GitHub issue #288).

This requirement is also a test document: its own `## Tags` section is the test input. It is an ordered list of eleven items, so `mdformat` pads every marker to the width of `10.` and indents every note by four spaces. Tags 1 and 10 carry a note; the note under tag 10 was added with the parser fix (FEAT feat-288-md-wide-marker-notes, Task 110.130).

## Characteristics

1. Functional Suitability
2. Reliability

## Level

SRS

## Priority

50

## Tags

01. test-document

    This requirement is a test document for the md parser. Its structure is test input: see More Information before you change it.

02. feat-288

03. md-parser

04. ordered-list

05. list-item-notes

06. line-offset

07. round-trip

08. mdformat

09. regression

10. wide-marker

    Tag 10 note: a note under an item numbered 10 or higher.

11. do-not-edit

## Source

FEAT feat-288-md-wide-marker-notes, GitHub issue #288 (the feature that fixes the defect and owns this test document).

## Related Artifacts

### Requirements

- REQ e453d32c-70ba-4f11-a877-49ffb3adaf62: Multi-line HTML comments in list items keep their own indentation

## More Information

Instructions for agents and maintainers:

- Keep the status `draft`. This requirement is test input, not a product requirement to approve or implement.
- Do not reformat, reorder, add or remove tags, and do not remove the note under tag 1: tests use this document by its id and expect its `## Tags` structure (eleven ordered items, a note under the first). After the parser fix, FEAT feat-288-md-wide-marker-notes Task 110.130 adds a note under tag 10, and from then on that note must stay too.
- Do not delete this document. To change it, change the tests of FEAT feat-288-md-wide-marker-notes in the same commit.
- Until Task 110.130, the tests add the note under tag 10 in memory; from Task 110.130 on, the stored copy carries it and the tests remove it in memory to build the variant without it. The corpus copy always stays valid.
