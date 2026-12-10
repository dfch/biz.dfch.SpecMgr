---
classification: null
created: '2026-12-04T09:07:12.912+01:00'
id: e453d32c-70ba-4f11-a877-49ffb3adaf62
status: draft
type: req
updated: '2026-12-04T13:00:00.000+01:00'
version: 1.0.0
---

# Multi-line HTML comments in list items keep their own indentation

WHEN a list item with nested fields holds a multi-line HTML comment in its continuation, THE md parser shall store the comment with its own relative indentation only, so that writing the item back reproduces the input byte for byte.

## Description

Before the fix, the continuation lines of a multi-line HTML comment inside a list item kept the item's indentation (2 spaces under `-`, 3 under `1.`, 4 under `10.`), and writing the item back added that indentation again, so the comment widened on every round trip. In a domain document, where a list item's notes accept paragraphs only, the defect showed in the error message: the quoted comment carried the item's indentation.

This requirement is also a test document. A multi-line comment in a tag's notes is never valid in a requirement, so the corpus copy holds no such comment: the tests insert one under a tag in memory and check the error message (FEAT feat-288-md-wide-marker-notes, Task 100.140).

## Characteristics

1. Functional Suitability
2. Maintainability

## Level

SRS

## Priority

50

## Tags

- test-document

  This requirement is a test document for the md parser. Its structure is test input: see More Information before you change it.

- feat-288

- md-parser

- html-comment

- round-trip

- do-not-edit

## Source

FEAT feat-288-md-wide-marker-notes, found by the D3 experiment of its plan.

## Related Artifacts

### Requirements

- REQ 93ec3501-192d-4bf4-b884-741e4e2da510: Notes under ordered list items numbered 10 or higher

## More Information

Instructions for agents and maintainers:

- Keep the status `draft`. This requirement is test input, not a product requirement to approve or implement.
- Do not change the `## Tags` section: the tests insert a two-line HTML comment after the note of the `test-document` tag and expect the rest of the section as it is.
- Do not delete this document. To change it, change the tests of FEAT feat-288-md-wide-marker-notes in the same commit.
