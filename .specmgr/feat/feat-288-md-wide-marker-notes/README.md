---
classification: null
created: '2026-12-04T08:08:57.965+01:00'
id: feat-288-md-wide-marker-notes
status: planning
type: feat
updated: '2026-12-04T08:08:57.965+01:00'
version: 1.0.0
---

# Feature: md parser: correct notes hand-off for ordered list items numbered 10 or higher

## Plan

### Overview

In the `models/md` parser, the notes (continuation) of an ordered list item with a marker of three or more characters (`10.`, `01.` in a list of ten or more items, `100.`) are parsed as a fenced code block, and the line offset handed on is off by 2 (GitHub issue #288).

The cause: `mdformat` (with `number=True`) pads ordered-list markers to an equal width, so the content of such an item is indented by four or more spaces. When `MarkdownListItem.from_text` hands the item's notes on through `consume_leading_lines`, the rest is re-rendered with `mdformat` at margin 0. Four spaces of indentation make the notes an indented code block, which `mdformat` renders as a fenced code block. The fence adds two lines, so `consumed` is 0 instead of 2, and every child `_line` and every error-message line reference after the hand-off is off by 2 (feat-253 line-offset invariant).

This feature fixes the hand-off: the item dedents its continuation by its own content offset before it is handed on, so a wide marker parses exactly like a one-digit marker.

### Requirements

- REQ-001: `MarkdownListItem.from_text` dedents an item's continuation (notes) by the item's own content offset (CommonMark: the marker width plus its following spaces) before the hand-off, so the notes of an item with a `10.`, `01.` or `100.` marker parse as the same block kinds as with a `1.` marker.
- REQ-002: The line offset handed on is exact for every marker width (feat-253 invariant): every child `_line` and every line reference in an error message matches the document line.
- REQ-003: A real indented code block inside an item's notes (indented four or more spaces beyond the item's content offset) stays a code block.
- REQ-004: Round trip: `str()` of a parsed model reproduces the input text byte-identically for items with wide markers and notes; `MarkdownListItem.__str__` re-indents by the same content offset.
- REQ-005: No other parse result changes: the feat-286 correctness goldens (`tests/fixtures/parse-perf-golden/`) stay byte-identical, or a changed golden is re-recorded only by a recorded decision in this plan.
- REQ-006: Regression tests cover markers `1.` to `100.`, zero-padded `01.`, the `)` delimiter, bullet and checkbox items, nested lists, and multi-paragraph notes.

### Acceptance Criteria

- [ ] ACC-001: Parsing `10. a\n\n    notes\n` into a `MarkdownListItemWithNotes` yields one notes paragraph `notes` at line 3, not a code block.
- [ ] ACC-002: Tests show that `_line` of every child and every line reference in an error message are correct for one-, two- and three-digit markers.
- [ ] ACC-003: The round trip is byte-identical for every new test input.
- [ ] ACC-004: The feat-286 correctness goldens are byte-identical, or every changed golden is re-recorded by a decision recorded in this plan.
- [ ] ACC-005: The full quality gate is green.

### Scope

#### Included

- The hand-off in `MarkdownListItem.from_text` and, where needed, `MarkdownListItem.__str__`.
- An optional dedent parameter on `consume_leading_lines`, if the fix needs it.
- Docstrings that describe the hand-off and the `consume_leading_lines` line-count assumption.
- Regression tests per REQ-006.

#### Explicitly Out Of Scope

- Parse performance (GitHub issue #289).
- `mdformat` non-idempotency (feat-286 third review, E1).
- A change of the `mdformat` `number=True` configuration.
- The other hand-off sites (`MarkdownSection`, `MarkdownParagraph`, `MarkdownStr`), unless the survey in Task 100.110 shows them affected.

### Dependencies

#### Depends On

- feat-253-md-line-offset: the line-offset invariant this fix restores.
- feat-286-md-parse-perf: the correctness goldens and the sound memoization of `mdformat` renders.

### Design Notes

**Chosen approach (2026-12-04):** dedent in the list item. `MarkdownListItem.from_text` computes its own content offset from its marker line and removes that many leading spaces from each continuation line before the rest is re-normalized and handed on. A line indented four or more spaces beyond the content offset keeps its extra indentation and stays a code block (REQ-003).

```text
10. a

    notes      -> dedent 4 -> 'notes' (paragraph)

100. a

         code   -> dedent 5 -> '    code' (code block)
```

`consume_leading_lines` on its own keeps its present behaviour: out of context, `    notes` at margin 0 is a code block. The issue's direct reproduction on `consume_leading_lines("10. a\n\n    notes\n", 1)` therefore stays as it is; the fix is verified at model level (ACC-001).

Rejected: a generic fix in `consume_leading_lines` for every caller (wider change, higher golden risk), and rejecting such documents with an error (valid documents would fail).

### Related Decisions

- DEC 3c744957-494c-4afe-8490-f28c867357d7: Memoize mdformat renders in the models/md parser, byte-identical by construction. The fix must keep every parse result byte-identical apart from the corrected cases.

### Task List

#### Phase 100: Analysis

- [ ] Task 100.100: Write failing tests that reproduce issue #288 at model level (REQ-006).
- [ ] Task 100.110: Survey every caller of `consume_leading_lines` and every composite `MarkdownListItem` subclass for the same defect class, and record the result in Design Notes.
- [ ] Task 100.120: Check the frozen corpus, the goldens and the packaged examples for affected inputs, and record the result in Design Notes.

#### Phase 110: Fix

- [ ] Task 110.100: Dedent the continuation by the item's content offset in the hand-off (REQ-001 to REQ-003).
- [ ] Task 110.110: Align `MarkdownListItem.__str__` if needed (REQ-004).
- [ ] Task 110.120: Update the docstrings, including the `consume_leading_lines` line-count assumption.

#### Phase 120: Verification

- [ ] Task 120.100: Run the feat-286 goldens (REQ-005) and a randomized marker-width check.
- [ ] Task 120.110: Run the full quality gate (ACC-005).

#### Phase 130: Review and Close

- [ ] Task 130.100: Run a `feat-reviewer` review and fix its findings.
- [ ] Task 130.110: Open the PR and close issue #288.

## Progress

### Current Status

**As of 2026-12-04**: Planned. The defect is reproduced on `dev`; no implementation has started.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-04 07:00:19.312Z - Created

Plan created from GitHub issue #288. The fix approach (dedent in the list item by its content offset) was chosen by dfch.

### Related PRs / Commits

- [Issue #288](https://github.com/dfch/biz.dfch.SpecMgr/issues/288): tracking issue for this feature.
- [Issue #286](https://github.com/dfch/biz.dfch.SpecMgr/issues/286) / [PR #287](https://github.com/dfch/biz.dfch.SpecMgr/pull/287): the defect was found in the second review of feat-286 (finding I2).
- `491b051d`: the pre-fix engine of feat-286 shows the same behaviour.

### More Information

Reproduction on `dev` (2026-12-04), `consume_leading_lines(text, 1)`:

```text
'10. a\n\n    notes\n'           -> ('```\nnotes\n```\n', 0)
'01. a\n\n    notes\n'           -> ('```\nnotes\n```\n', 0)
'100. a\n\n     notes\n'         -> ('```\n notes\n```\n', 0)
'10. a\n\n    notes\n\n    more\n' -> ('```\nnotes\n\nmore\n```\n', 0)
'1. a\n\n   notes\n'             -> ('notes\n', 2)
'- a\n\n  notes\n'               -> ('notes\n', 2)
```
