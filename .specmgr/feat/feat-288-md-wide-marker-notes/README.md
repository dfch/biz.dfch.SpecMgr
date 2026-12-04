---
classification: null
created: '2026-12-04T08:08:57.965+01:00'
id: feat-288-md-wide-marker-notes
status: planning
type: feat
updated: '2026-12-04T10:10:00.000+01:00'
version: 1.0.0
---

# Feature: md parser: correct notes hand-off for ordered list items numbered 10 or higher

## Plan

### Overview

In the `models/md` parser, a valid document is rejected when an ordered list item numbered 10 or higher has notes (continuation blocks), and the error message names the wrong line (GitHub issue #288).

The cause: the content of an item with a marker of three or more characters (`10.`, `100.`) is indented by four or more spaces. When `MarkdownListItem.from_text` hands the item's notes on through `consume_leading_lines`, the rest is rendered again with `mdformat` at margin 0. Four spaces of indentation make the notes an indented code block, which `mdformat` renders as a fenced code block. The fence adds two lines, so `consumed` is 2 short: 0 instead of 2 for loose notes, and -1 instead of 1 for a tight continuation (`consume_leading_lines("10. a\n    - sub\n", 1)` returns `('```\n- sub\n```\n', -1)`).

The effect at model level: `MarkdownListItemWithNotes` accepts only paragraphs as notes, so the parse fails with "text left over after processing all fields", and the error names a line 2 too low (line 1 instead of 3 for `10. a\n\n    notes\n`; line 19 instead of 21 for item 10 of a ten-item list). A model that accepts the fenced block parses, but every later child `_line` is off by 2 (feat-253 line-offset invariant).

Only items whose marker keeps a width of three or more when the item is rendered alone are affected. `MarkdownStr.process_list_field` renders each item on its own before `from_text` (`markdown_str.py:470-471`), so a zero-padded `01.` becomes `1.` with notes indented by 3, and `10)` becomes `10.`: neither reaches the hand-off in its source form. The `01.` row in More Information reproduces only on a direct `consume_leading_lines` call.

This feature fixes the hand-off: the item removes its own content offset from its continuation before it is handed on, so an item numbered 10 or higher parses exactly like an item numbered 1 to 9.

### Requirements

- REQ-001: `MarkdownListItem.from_text` removes the item's own content offset (the marker width plus the one following space of normalized text) from its continuation before the hand-off, so the notes of an item numbered 10 or higher (`10.`, `99.`, `100.`) parse as the same block kinds as under a `1.` marker, and a valid document with such an item is no longer rejected.
- REQ-002: The line offset handed on is exact for every marker width (feat-253 invariant): every child `_line` and every line reference in an error message matches the document line.
- REQ-003: A fenced code block in an item's notes stays a fenced code block after the dedent, with its info string and its content lines byte-unchanged, whitespace-only lines inside the fence included. (Normalized text never holds an indented code block inside an item: `mdformat` renders it as a fenced block, and `from_text` requires `text == format_text(text)`.)
- REQ-004: Round trip: `str()` of a parsed model reproduces the input text byte-identically for items with wide markers and notes. The dedent in `from_text` and the re-indent in `MarkdownListItem.__str__` compute the content offset with one shared helper.
- REQ-005: No other parse result changes, except the one recorded in decision D3 (REQ-007): the feat-286 correctness goldens (`tests/fixtures/parse-perf-golden/`) stay byte-identical, or a changed golden is re-recorded only by a decision recorded in this plan.
- REQ-006: Regression tests cover the matrix of Design Notes "Test matrix": the markers `1.`, `9.`, `10.`, `99.` and `100.`; the controls zero-padded `01.`, bullet and checkbox items; the `)` delimiter (normalized to `.` before any parse, so `10)` is checked to behave like the fixed `10.`); and the child kinds paragraph, multi-paragraph notes, nested list (loose and tight), fenced block, and single- and multi-line HTML comment; plus the two regression documents of Task 100.130.
- REQ-007: A multi-line HTML comment in the continuation of a composite list item keeps only its own relative indentation, not the item's, and round-trips byte-identically at every marker width (decision D3). Today its continuation lines keep the item's indentation, and every `str()` adds it again.

### Acceptance Criteria

- [ ] ACC-001: Parsing `10. a\n\n    notes\n` into a `MarkdownListItemWithNotes` succeeds and yields one notes paragraph `notes` at line 3 (REQ-001).
- [ ] ACC-002: For every marker of the test matrix (`1.`, `9.`, `10.`, `99.`, `100.`) and every child kind (paragraph, second paragraph, nested list, fenced block, HTML comment), each child `_line` equals the expected document line recorded in the test table, both for a lone item and for the same item inside a longer list. Anchors: in the lone item `10. a\n\n    notes\n` the note is at line 3; in a ten-item list normalized as `01. i1\n\n` … `10. i10\n\n    note\n`, item 10 is at line 19 and its note at line 21 (today the parse is rejected with line 19) (REQ-002, REQ-006).
- [ ] ACC-003: For every marker of the test matrix, the error message of a deliberately invalid child names the expected document line. Anchor: `10. a\n\n    note\n\n    - x\n` parsed as a `MarkdownListItemWithNotes` (whose notes accept paragraphs only) is rejected with "text left over after processing all fields" at line 5, the line of `- x`, exactly as `1. a\n\n   note\n\n   - x\n` is today (today the `10.` variant names line 1) (REQ-002, REQ-006).
- [ ] ACC-004: A nested list under a wide marker parses into the declared nested field of a test-local composite item: the loose `10. a\n\n    - nested\n` with `- nested` at line 3, and the tight `10. a\n    - sub\n` with `- sub` at line 2. The tight case is the one whose hand-off today is negative (-1), so its `_line` is asserted exactly (REQ-001, REQ-002, REQ-006).
- [ ] ACC-005: A fenced block in the notes of a `10.` and a `100.` item, parsed into a test-local composite item that declares a `MarkdownCodeBlock` field, is a fenced block with its info string and content lines byte-unchanged, including a whitespace-only line inside the fence. Anchor: in `100. a\n\n     ```\n     x\n       \n     y\n     ```\n` (normalized as is) the whitespace-only fence line holds 7 spaces; after the dedent by 5 it holds 2, and the round trip restores the 7 (REQ-003, REQ-006).
- [ ] ACC-006: The controls `01.` (in a list of ten or more items), `-` and `- [ ]` parse exactly as before the fix (same model, same `_line` values), and a `10)` item, which normalization turns into `10.`, parses like the fixed `10.` (REQ-005, REQ-006).
- [ ] ACC-007: The round trip is byte-identical for every new test input (REQ-004).
- [ ] ACC-008: The feat-286 correctness goldens are byte-identical, or every changed golden is re-recorded by a decision recorded in this plan (REQ-005).
- [ ] ACC-009: The full quality gate is green (all requirements).
- [ ] ACC-010: A multi-line HTML comment in a test-local composite item that declares a `MarkdownComment` field has the value `<!-- c\n  more -->` (its own 2-space indentation only) and round-trips byte-identically under the markers `-`, `1.`, `10.` and `100.` (REQ-007).
- [ ] ACC-011: The test document REQ 93ec3501-192d-4bf4-b884-741e4e2da510 with the note `    Tag 10 note: a note under an item numbered 10 or higher.` (and a blank line before it) under `10. wide-marker` parses, with the note at line 48 of the normalized body (today it is rejected at line 46). The test document REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 with the three lines `""`, `"  <!-- reviewer note"` and `"    keep this tag -->"` inserted directly after the note of its `test-document` tag (the line ending in `before you change it.`) is still rejected at line 30, and its error message quotes the second comment line with its own indentation only (`  keep this tag -->`; today `    keep this tag -->`). After Task 110.130, REQ 93ec3501-192d-4bf4-b884-741e4e2da510 as stored parses with notes under tags 1 and 10 (REQ-001, REQ-002, REQ-007).

### Scope

#### Included

- The hand-off in `MarkdownListItem.from_text`, and the shared content-offset helper used by `from_text` and `MarkdownListItem.__str__`.
- A keyword-only `dedent` parameter on `consume_leading_lines` (Design Notes, decision D1). The helper is private (`models/md/_markdown.py`, not exported by `models/md/__init__.py`, called only inside `models/md`): this is not a public API change.
- Docstrings that describe the hand-off, the dedent and the `consume_leading_lines` line-count assumption, including the false claim in the `MarkdownListItem` docstrings (`markdown_list_item.py:56` and `162-163`) that `mdformat` dedents an indented sub-block automatically.
- Regression tests per REQ-006.
- The documents this fix makes stale: DEC 3c744957 (its "Known limitation, kept unchanged" paragraph), the feat-286 plan's known-limitation note, a `### Fixed` entry in CHANGELOG.md `[Unreleased]`, and the test count in `docs/GENERATED.md` if a test file is added. In AGENTS.md the feat-253 hand-off rule stays true as written (decision D1); only the feat-286 paragraph's sentence that `test_render_cache.py` checks `consume_leading_lines` against its pre-fix definition needs "with `dedent=0`", and its "up to 60,000 bytes" is corrected to the test's `_MAX_CHECKED_BYTES = 10_000` (existing drift, also in the DEC).

#### Explicitly Out Of Scope

- Parse performance (GitHub issue #289).
- `mdformat` non-idempotency (feat-286 third review, E1).
- A change of the `mdformat` `number=True` configuration.
- The other hand-off sites (`MarkdownSection`, `MarkdownParagraph`, the `MarkdownStr` scalar and list branches, `MarkdownBlockQuote`), unless the survey in Task 100.110 shows them affected; Task 100.100 starts only after that survey.

### Dependencies

#### Depends On

- FEAT feat-253-md-line-offset: the line-offset invariant this fix restores, and the hand-off rule that every site uses `consume_leading_lines`.
- FEAT feat-286-md-parse-perf: the correctness goldens, the `consume_leading_lines` pins in `tests/models/md/test_render_cache.py`, and the sound memoization of `mdformat` renders.

### Design Notes

**Chosen approach (2026-12-04):** dedent in the list item. `MarkdownListItem.from_text` computes its own content offset from its marker line and removes it from each continuation line before the rest is normalized again and handed on.

```text
10. a

    notes        -> dedent 4 -> 'notes' (paragraph)

100. a

     - nested    -> dedent 5 -> '- nested' (list)

100. a

     ```
     code
     ```         -> dedent 5 -> fenced block, 'code' unchanged
```

**D1: where the dedent runs (2026-12-04).** `consume_leading_lines` gains a keyword-only parameter `dedent: int = 0`; `MarkdownListItem.from_text` passes its content offset. The hand-off rule of feat-253 (AGENTS.md: every site that slices off consumed lines uses `consume_leading_lines`) therefore holds unchanged, and `consumed` stays the measured before/after line-count delta: the dedent removes characters, never lines. With `dedent=0` the function is its pre-fix definition: `TestConsumeLeadingLinesIsThePreFixDefinition` (`tests/models/md/test_render_cache.py`) keeps pinning the default path, including its two issue #288 cases, which still expect the fence (out of context, `    notes` at margin 0 is a code block). The new parameter gets its own cases next to `_HAND_OFF_CASES`, plus the cold-cache, warm-cache and eight-thread checks of that file. `TestHandOffsOnTheCorpus._check` (same file, around line 704) breaks with the parameter: it replaces `consume_leading_lines` in the four hand-off modules with `checking_hand_off(source, count)`, which takes no `dedent` and compares every call against `_pre_fix_consume`, so every list-item hand-off would fail with a `TypeError`. The wrapper therefore accepts and forwards `dedent` and compares against a reference that applies the D2 rule to the sliced-off lines before the pre-fix render (Task 110.100); `TestHandOffProperty` calls without `dedent` and stays unchanged. (The D3 experiment patched the list item, not the parameter, so its "7005 passed" does not cover this test.) The helper is private, so the new parameter is no public API change; the feat-253 rule in AGENTS.md holds verbatim, and only the feat-286 paragraph's test description changes (Task 120.120). Rejected: dedenting inside `from_text` before calling `consume_leading_lines` (the slice would no longer be the helper's, against the feat-253 rule, and AGENTS.md would need an exception). Confirmed by dfch (2026-12-04).

**D2: the dedent rule (2026-12-04).** For each line of the sliced-off rest, before it is normalized again: remove `min(dedent, leading spaces)` spaces. The rule never fails: a line indented by fewer than `dedent` spaces loses only what it has, and a line at margin 0 stays as it is (today's behaviour). Fenced and comment content gets no special treatment: its lines are indented by the content offset like every other continuation line. The rest is then normalized with `format_text` exactly as before. No assertion: an earlier draft rejected a content line indented by less than `dedent`; with it, 6 existing tests in `tests/models/md/test_markdown_list_item_with_notes.py` failed (they call `from_text` on an item followed by a paragraph at margin 0), and it would have added a new way to reject input. In a real document the case cannot occur: `mdformat` either indents a continuation by the full content offset (also a lazy continuation, `10. a\nlazy` becomes `10. a\n    lazy`) or ends the list (`10. a\n\n   three` becomes `10. a\n\nthree`). Confirmed by dfch (2026-12-04).

**D3: content offset (2026-12-04).** The content offset is `_MARKER_RE.match(first_line).end()` of the item's marker line: the marker plus the one space that `mdformat` always writes after it (`10. ` gives 4, `100. ` gives 5, `1. ` gives 3, `- ` gives 2). `MarkdownListItem.__str__` already re-indents by this value (`markdown_list_item.py:259-264`), so Task 110.110 moves it into one helper used by both methods and is otherwise verification only. The dedent applies to every marker width (confirmed by dfch, 2026-12-04, after the experiment below); there is no fallback to offsets of four or more.

**D3 experiment (2026-12-04).** A throwaway patch of the list-item hand-off, the repository unchanged, run in two variants (every width; offsets of four or more only):

- Full suite including the 50 feat-286 goldens: 7005 passed in both variants. The suite reaches no hand-off with an offset of four or more (every such input fails today); of about 28,600 hand-offs with offset 2 or 3, none changed.
- All 190 repository documents parse, and the dedent changes none of their hand-offs.
- Matrix of 9 markers × 11 child kinds: under `10.`, `99.` and `100.`, 39 of 39 hand-offs equal the result under `1.`, with `consumed` 2 instead of 0. Under `-`, `*`, `- [ ]`, `- [x]`, `1.` and `9.`, 72 hand-offs are unchanged and 6 change: all six are a multi-line HTML comment.
- The comment case is a second defect: today the comment's continuation lines keep the item's indentation (`- a\n\n  <!-- c\n    more -->` gives `<!-- c\n    more -->`), and `str()` adds it again, so each round trip widens it (2 more spaces under `-`, 3 under `1.`). With the dedent the value is `<!-- c\n  more -->` and the round trip is byte-identical (REQ-007). Restricting the dedent to offsets of four or more would make the value depend on the item's number.
- No domain list item declares a comment field (composite items hold paragraph notes only), so in a domain document the comment case shows only in an error message: a `req` tag with a multi-line comment in its notes is rejected before and after the fix at the same line, but the quoted comment loses the item's indentation. Library users who declare their own composite item with a `MarkdownComment` field get the corrected value.

**Test matrix (REQ-006).** Markers `1.`, `9.`, `10.`, `99.`, `100.`, each as a lone item and inside a longer list; controls `01.` in a list of ten or more items, `-`, `- [ ]` (unchanged results), and `10)` (normalized to `10.`, so fixed like it); child kinds: one paragraph, two paragraphs, loose nested list, tight nested list, fenced block (with and without a whitespace-only line inside the fence), single-line HTML comment, multi-line HTML comment (REQ-007). Each case records its expected `_line` values. Paragraph notes use `MarkdownListItemWithNotes`; nested lists, fenced blocks and comments use test-local composite subclasses with the matching field types (`MarkdownCodeBlock`, `MarkdownComment`, `list[...]`).

Rejected: a generic fix in `consume_leading_lines` for every caller without a parameter (wider change, higher golden risk), and rejecting such documents with an error (valid documents would fail).

### Related Decisions

- DEC 3c744957-494c-4afe-8490-f28c867357d7: Memoize mdformat renders in the models/md parser, byte-identical by construction. The DEC records issue #288 as "Known limitation, kept unchanged" and byte-identical results as a consequence. This fix changes the results of exactly that limitation, plus the multi-line comment value of decision D3, so Task 120.120 adds an `## Updates` entry to the DEC that records the change and keeps every other result byte-identical, and qualifies its Confirmation paragraph (the pre-fix comparison of every corpus hand-off now holds for `dedent=0`; "up to 60,000 bytes" becomes 10,000, as the test has it).

### Task List

#### Phase 100: Analysis

- [ ] Task 100.100: After Task 100.110, write failing tests for the test matrix of Design Notes (REQ-006), including the nested-list cases of ACC-004 and the fenced-block cases of ACC-005.
- [ ] Task 100.110: Survey every caller of `consume_leading_lines` (`MarkdownSection`, `MarkdownParagraph`, the `MarkdownStr` scalar and list branches, `MarkdownBlockQuote`) and every composite `MarkdownListItem` subclass in the domains (e.g. the `uc` step and extension items, the `rsk` and `feat` item subclasses) for the same defect class, and record the result in Design Notes. The scope exclusion of the other hand-off sites depends on this result.
- [ ] Task 100.120: Check the frozen corpus, the goldens and the packaged examples for affected inputs, and record the result in Design Notes. Known so far: the corpus already holds wide-marker items without notes (the `uc` main-scenario steps `10.` and `11.` in `tests/fixtures/parse-perf/uc-n0025-1.mdtxt`, and in `uc-example-1`, `uc-n0050-1`, `uc-n0100-1` and `uc-n0200-1`); they have no continuation, so the dedent never runs for them (the rest is empty and `consume_leading_lines` returns early); they guard the leaf path and the `__str__` helper move of Task 110.110, not the dedent. None of the 9 error goldens in `errors.json` involves a wide marker. The D3 experiment found no affected input in the repository documents or the goldens.
- [x] Task 100.130: Add two test documents to the corpus (2026-12-04, both `draft`, the `## Tags` items `test-document` (with a note pointing to More Information) and `do-not-edit` mark them as md parser test input (`classification` stays `null`: it holds only the confidentiality levels `INTERN`, `VERTRAULICH`, `GEHEIM`), their More Information says what an agent must not change): REQ 93ec3501-192d-4bf4-b884-741e4e2da510 "Notes under ordered list items numbered 10 or higher" (eleven ordered `## Tags` items, a note under tag 1; the tests add the note under tag 10 in memory until Task 110.130) and REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 "Multi-line HTML comments in list items keep their own indentation" (the tests insert a two-line comment after the `test-document` tag note in memory; such a comment is never valid in a requirement, so the corpus copy holds none). Each document states the requirement it tests. Both are valid today, so lint and CI stay green.
- [ ] Task 100.140: After Task 100.110, write the tests of ACC-011 over the two test documents. The tests read each file from the repository root by id, at `docs/req/en/<id[:2]>/<id>-*.md` (the `tests/test_repo_doc_layout.py` precedent), not through `get_req`, because tests isolate `SPECMGR_DOCS_DIR`; they build the variants in memory and never write.

#### Phase 110: Fix

- [ ] Task 110.100: Add the keyword-only `dedent` parameter to `consume_leading_lines` (decisions D1 and D2) with its own test cases, and pass the item's content offset from `MarkdownListItem.from_text` for every marker width (REQ-001 to REQ-003, REQ-007). In the same step, make `checking_hand_off` in `TestHandOffsOnTheCorpus._check` accept and forward `dedent` and compare against the pre-fix render of the D2-dedented rest (decision D1).
- [ ] Task 110.110: Move the content-offset computation into one helper used by `from_text` and `__str__` (decision D3, REQ-004); verify the round trip.
- [ ] Task 110.120: Update the docstrings: the `consume_leading_lines` parameter and line-count assumption, and the `MarkdownListItem` class and `from_text` docstrings (replace the claim that `mdformat` dedents an indented sub-block automatically).
- [ ] Task 110.130: After the fix, add the note under tag 10 to REQ 93ec3501-192d-4bf4-b884-741e4e2da510 itself ("Tag 10 note: a note under an item numbered 10 or higher.", indented by four), so the corpus copy carries the wide-marker case and the full lint sweep covers it. In the same commit (as REQ 93ec3501-192d-4bf4-b884-741e4e2da510 requires), change the ACC-011 test: it checks that the stored copy parses with notes under tags 1 and 10, and builds its variant without the tag 10 note by removing that note in memory, instead of adding it.

#### Phase 120: Verification and Documentation

- [ ] Task 120.100: Run the feat-286 goldens (REQ-005), and add a new model-level property test class next to `TestHandOffProperty` in `tests/models/md/test_render_cache.py` that reuses the fixed-seed `_DocumentGenerator` (which already emits one- to three-digit and zero-padded markers), adds notes under wide markers, and checks `_line` and the round trip; record seed and size here. `TestHandOffProperty` stays unchanged: it compares calls without `dedent` against the pre-fix definition.
- [ ] Task 120.110: Run the full quality gate (ACC-009).
- [ ] Task 120.120: Update the documents made stale: an `## Updates` entry in DEC 3c744957 (both corrected cases: notes under items numbered 10 or higher, and multi-line comments in list items) and its Confirmation paragraph (`dedent=0` qualifier, 60,000 → 10,000 bytes); the feat-286 plan's known-limitation paragraph (README.md:481), corrected (`01.` is not affected at model level) and pointed at this feature; the feat-286 paragraph of AGENTS.md (`dedent=0` qualifier, 60,000 → 10,000 bytes); a `### Fixed` entry in CHANGELOG.md `[Unreleased]` for both; and `docs/GENERATED.md` via `specmgr docs` if a test file was added.

#### Phase 130: Review and Close

- [ ] Task 130.100: Run a `feat-reviewer` review and fix its findings.
- [ ] Task 130.110: Open the PR and close issue #288.

## Progress

### Current Status

**As of 2026-12-04**: Planned and refined twice; decisions D1 to D3 confirmed by dfch. Task 100.130 is done (two test documents in the corpus); no code has changed yet. The defect is reproduced on `dev`, also in a `req` document.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-04 09:10:00.000Z - Second refinement

A second `feat-refiner` pass found 2 errors, 7 gaps, 4 discrepancies and 4 improvements; all are addressed. The main one: `TestHandOffsOnTheCorpus` breaks once `dedent` is added, so D1 and Task 110.100 now update its checking wrapper. Also: concrete expected values and requirement tags on the acceptance criteria, the exact comment ACC-011 inserts, how the tests read the test documents, how the ACC-011 test changes at Task 110.130, the AGENTS.md and DEC test-description drift (60,000 vs. 10,000 bytes), the feat-286 `01.` correction, and the run order of Phase 100 (Tasks 100.100 and 100.140 after the survey in Task 100.110). The More Information of REQ 93ec3501-192d-4bf4-b884-741e4e2da510 no longer claims a tag 10 note before Task 110.130.

#### 2026-12-04 08:15:00.000Z - Test documents added to the corpus

At dfch's request, the two regression documents became real requirements in the corpus, each stating the requirement it tests: REQ 93ec3501-192d-4bf4-b884-741e4e2da510 and REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 (Task 100.130). Both are `draft` and marked as md parser test documents by their tags (`test-document`, `do-not-edit`) and the instructions in More Information; `classification` is `null` (dfch: it holds only the confidentiality levels). Verified with the D3 patch: REQ 93ec3501-192d-4bf4-b884-741e4e2da510 with a note under tag 10 is rejected today at line 46 and parses with the dedent (note at line 48); REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 with an inserted comment is rejected at line 30 both times, and only the quoted comment changes (4 spaces today, 2 with the dedent).

#### 2026-12-04 08:05:00.000Z - Decisions D1 to D3 confirmed

dfch confirmed D1 (`dedent` parameter on the private `consume_leading_lines`; no public API change, AGENTS.md unchanged), D2 (dedent rule without an assertion) and D3 (dedent at every marker width). The D3 experiment (Design Notes) found a second defect, multi-line HTML comments in list items (REQ-007, ACC-010), and no affected repository document; two regression documents were built instead (Task 100.130, ACC-011).

#### 2026-12-04 07:25:13.586Z - Plan refined

A `feat-refiner` review found 2 errors, 5 gaps, 4 discrepancies and 5 improvements; all are addressed:

- The symptom is a rejected document with a wrong error line, not only a wrong offset (Overview).
- Only items numbered 10 or higher are affected: `01.` and `)` are normalized away before the hand-off and are now controls.
- REQ-003 now covers fenced blocks, since normalized text holds no indented code block.
- New decisions D1 (the `dedent` parameter on `consume_leading_lines`), D2 (the dedent rule) and D3 (one content-offset helper), and a test matrix.
- New acceptance criteria for error lines, nested lists, fenced blocks and the controls.
- New Task 120.120 for the documents the fix makes stale; FEAT tags on the dependencies.

#### 2026-12-04 07:00:19.312Z - Created

Plan created from GitHub issue #288. The fix approach (dedent in the list item by its content offset) was chosen by dfch.

### Related PRs / Commits

- [Issue #288](https://github.com/dfch/biz.dfch.SpecMgr/issues/288): tracking issue for this feature.
- [Issue #286](https://github.com/dfch/biz.dfch.SpecMgr/issues/286) / [PR #287](https://github.com/dfch/biz.dfch.SpecMgr/pull/287): the defect was found in the second review of feat-286 (finding I2).
- `491b051d`: the pre-fix engine of feat-286 shows the same behaviour.

### More Information

Reproduction on `dev` (2026-12-04), `consume_leading_lines(text, 1)` called directly. The `01.` row does not reproduce at model level: rendered alone, the item becomes `1.` with notes indented by 3.

```text
'10. a\n\n    notes\n'           -> ('```\nnotes\n```\n', 0)
'01. a\n\n    notes\n'           -> ('```\nnotes\n```\n', 0)
'100. a\n\n     notes\n'         -> ('```\n notes\n```\n', 0)
'10. a\n\n    notes\n\n    more\n' -> ('```\nnotes\n\nmore\n```\n', 0)
'1. a\n\n   notes\n'             -> ('notes\n', 2)
'- a\n\n  notes\n'               -> ('notes\n', 2)
```

At model level (2026-12-04): `10. a\n\n    notes\n` as `MarkdownListItemWithNotes` fails with "text left over after processing all fields" at line 1 (the notes are at line 3); `10. a\n\n    - nested\n` as `list[MarkdownListItemWithNotes]` fails the same way with the fenced `- nested`. An eleven-item list with notes under item `01.` parses correctly and round-trips byte-identically.
