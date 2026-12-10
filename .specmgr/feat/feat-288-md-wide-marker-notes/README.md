---
classification: null
created: '2026-12-04T08:08:57.965+01:00'
id: feat-288-md-wide-marker-notes
status: done
type: feat
updated: '2026-12-04T15:25:31.300+01:00'
version: 1.0.0
---

# Feature: md parser: correct notes hand-off for ordered list items numbered 10 or higher

## Plan

### Overview

In the `models/md` parser, a valid document is rejected when an ordered list item numbered 10 or higher has notes (continuation blocks), and the error message names the wrong line (GitHub issue #288).

The cause: the content of an item with a marker of three or more characters (`10.`, `100.`) is indented by four or more spaces. When `MarkdownListItem.from_text` hands the item's notes on through `consume_leading_lines`, the rest is rendered again with `mdformat` at margin 0. Four spaces of indentation make the notes an indented code block, which `mdformat` renders as a fenced code block. The fence adds two lines, so `consumed` is 2 short: 0 instead of 2 for loose notes, and -1 instead of 1 for a tight continuation (`consume_leading_lines("10. a\n    - sub\n", 1)` returns `('```\n- sub\n```\n', -1)`).

The effect at model level: `MarkdownListItemWithNotes` accepts only paragraphs as notes, so the parse fails with "text left over after processing all fields", and the error names a line 2 too low (line 1 instead of 3 for `10. a\n\n    notes\n`; line 19 instead of 21 for item 10 of a ten-item list). A model that accepts the fenced block parses, but every later child `_line` is off by 2 (feat-253 line-offset invariant). A composite item with a `MarkdownCodeBlock` field is not rejected when its notes hold a fenced block: it parses silently wrong, with the child at line 1 instead of 3 and a round trip that wraps the block in a second fence (Design Notes, test matrix).

Only items whose marker keeps a width of three or more when the item is rendered alone are affected. `MarkdownStr.process_list_field` renders each item on its own before `from_text` (`markdown_str.py:470-471`), so a zero-padded `01.` becomes `1.` with notes indented by 3, and `10)` becomes `10.`: neither reaches the hand-off in its source form. The `01.` row in More Information reproduces only on a direct `consume_leading_lines` call.

This feature fixes the hand-off: the item removes its own content offset from its continuation before it is handed on, so an item numbered 10 or higher parses exactly like an item numbered 1 to 9.

### Requirements

- REQ-001: `MarkdownListItem.from_text` removes the item's own content offset (the marker width plus the one following space of normalized text) from its continuation before the hand-off, so the notes of an item numbered 10 or higher (`10.`, `99.`, `100.`) parse as the same block kinds as under a `1.` marker, and a valid document with such an item is no longer rejected.
- REQ-002: The line offset handed on is exact for every marker width (feat-253 invariant): every child `_line` and every line reference in an error message matches the document line.
- REQ-003: A fenced code block in an item's notes stays a fenced code block after the dedent, with its info string and its content lines byte-unchanged, whitespace-only lines inside the fence included. (Normalized text never holds an indented code block inside an item: `mdformat` renders it as a fenced block, and `from_text` requires `text == format_text(text)`.)
- REQ-004: Round trip: `str()` of a parsed model gives the same text under a wide marker as under a `1.` marker. A loose input round-trips byte-identically. A tight nested list round-trips to its loose form (`10. a\n    - sub\n` gives `10. a\n\n    - sub\n`), which is the accepted, documented exception of the `MarkdownListItem` class docstring that applies today under `-`, `1.` and `9.` (measured 2026-12-04); this feature does not change `__str__`'s join. The dedent in `from_text` and the re-indent in `MarkdownListItem.__str__` compute the content offset with one shared helper.
- REQ-005: No other parse result changes, except the one recorded in decision D3 (REQ-007): the feat-286 correctness goldens (`tests/fixtures/parse-perf-golden/`) stay byte-identical, or a changed golden is re-recorded only by a decision recorded in this plan.
- REQ-006: Regression tests cover the matrix of Design Notes "Test matrix": the markers `1.`, `9.`, `10.`, `99.` and `100.`; the controls zero-padded `01.`, bullet and checkbox items; the `)` delimiter (normalized to `.` before any parse, so `10)` is checked to behave like the fixed `10.`); and the child kinds paragraph, multi-paragraph notes, nested list (loose and tight), fenced block, and single- and multi-line HTML comment; plus the two regression documents of Task 100.130.
- REQ-007: A multi-line HTML comment in the continuation of a composite list item keeps only its own relative indentation, not the item's, and round-trips byte-identically at every marker width (decision D3). Today its continuation lines keep the item's indentation, and every `str()` adds it again. A multi-line HTML block that is not a comment (`<div>`) is out of this requirement: `_markdown.parse` rejects it on the item's own text before any hand-off, with the same error under every marker (measured 2026-12-04, Design Notes "HTML blocks that are not comments"), so the dedent changes it only in a direct `consume_leading_lines(..., dedent=n)` call.

### Acceptance Criteria

- [x] ACC-001: Parsing `10. a\n\n    notes\n` into a `MarkdownListItemWithNotes` succeeds and yields one notes paragraph `notes` at line 3 (REQ-001).
- [x] ACC-002: For every marker and every child kind of the test matrix (Design Notes), each child `_line` equals the line of the input text on which that child's first line stands (the oracle of the matrix), both for a lone item and for the same item inside the longer list the matrix names for its marker. Anchors: in the lone item `10. a\n\n    notes\n` the note is at line 3; in a ten-item list normalized as `01. i1\n\n` … `10. i10\n\n    note\n`, item 10 is at line 19 and its note at line 21 (today the parse is rejected with line 19) (REQ-002, REQ-006).
- [x] ACC-003: For every marker of the test matrix, the error message of a deliberately invalid child names the expected document line. Anchor: `10. a\n\n    note\n\n    - x\n` parsed as a `MarkdownListItemWithNotes` (whose notes accept paragraphs only) is rejected with "text left over after processing all fields" at line 5, the line of `- x`, exactly as `1. a\n\n   note\n\n   - x\n` is today (today the `10.` variant names line 1) (REQ-002, REQ-006).
- [x] ACC-004: A nested list under a wide marker parses into the declared nested field of a test-local composite item: the loose `10. a\n\n    - nested\n` with `- nested` at line 3, and the tight `10. a\n    - sub\n` with `- sub` at line 2. The tight case is the one whose hand-off today is negative (-1), so its `_line` is asserted exactly (REQ-001, REQ-002, REQ-006).
- [x] ACC-005: A fenced block in the notes of a `10.` and a `100.` item, parsed into a test-local composite item that declares a `MarkdownCodeBlock` field, is a fenced block with its info string and content lines byte-unchanged, including a whitespace-only line inside the fence. Anchor: in `100. a\n\n     ```\n     x\n       \n     y\n     ```\n` (normalized as is) the whitespace-only fence line holds 7 spaces; after the dedent by 5 it holds 2, and the round trip restores the 7 (REQ-003, REQ-006).
- [x] ACC-006: The controls `01.` (in a list of ten or more items), `-` and `- [ ]` parse exactly as before the fix (same model, same `_line` values), and a `10)` item, which normalization turns into `10.`, parses like the fixed `10.` (REQ-005, REQ-006).
- [x] ACC-007: The round trip of every new test input equals the input byte for byte, except the tight nested-list rows, whose round trip equals the input's loose form (a blank line inserted after the item's own line), the same result as under `-`, `1.` and `9.` today (REQ-004).
- [x] ACC-008: The feat-286 correctness goldens are byte-identical, or every changed golden is re-recorded by a decision recorded in this plan (REQ-005).
- [x] ACC-009: The full quality gate is green (all requirements).
- [x] ACC-010: A multi-line HTML comment in a test-local composite item that declares a `MarkdownComment` field has the value `<!-- c\n  more -->` (its own 2-space indentation only) and round-trips byte-identically under the markers `-`, `1.`, `10.` and `100.` (REQ-007).
- [x] ACC-011: The test document REQ 93ec3501-192d-4bf4-b884-741e4e2da510 with the note `    Tag 10 note: a note under an item numbered 10 or higher.` (and a blank line before it) under `10. wide-marker` parses, with the note at line 48 of the normalized body (today it is rejected at line 46). The test document REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 with the three lines `""`, `"  <!-- reviewer note"` and `"    keep this tag -->"` inserted directly after the note of its `test-document` tag (the line ending in `before you change it.`) is still rejected at line 30, and its error message quotes the second comment line with its own indentation only (`  keep this tag -->`; today `    keep this tag -->`). After Task 110.130, REQ 93ec3501-192d-4bf4-b884-741e4e2da510 as stored parses with notes under tags 1 and 10 (REQ-001, REQ-002, REQ-007).
- [x] ACC-012: Every test of this feature that fails before the fix carries `@unittest.expectedFailure` from the commit that adds it until the commit of the fix, and no test of this feature carries the marker after Phase 110. pytest reports an unexpected success of such a test as a failure (verified 2026-12-04), so a fixed row whose marker is left in place fails the quality gate (REQ-006).

### Scope

#### Included

- The hand-off in `MarkdownListItem.from_text`, and the shared content-offset helper used by `from_text` and `MarkdownListItem.__str__`.
- A keyword-only `dedent` parameter on `consume_leading_lines` (Design Notes, decision D1). The helper is private (`models/md/_markdown.py`, not exported by `models/md/__init__.py`, called only inside `models/md`): this is not a public API change.
- Docstrings that describe the hand-off, the dedent and the `consume_leading_lines` line-count assumption, including the false claim in the `MarkdownListItem` docstrings (`markdown_list_item.py:56` and `162-163`) that `mdformat` dedents an indented sub-block automatically.
- Regression tests per REQ-006.
- The generated files that embed the changed docstrings, regenerated in the commit that changes the docstrings (Task 110.120), since the pre-commit hooks and the CI drift checks fail otherwise: the 14 JSON Schema files that hold the `MarkdownListItem` class docstring (`docs/{dec,req,rsk,sop,sysrs,uc,vcr}_schema.json` via `specmgr schema`, and the packaged copies `src/biz/dfch/specmgr/{dec,req,rsk,sop,sysrs,uc,vcr}/data/*_schema.json` via `specmgr schema --type <t> --output-dir src/biz/dfch/specmgr/<t>/data`), and `docs/api/` (at least `biz.dfch.specmgr.models.md.markdown_list_item.md` and the `_markdown` page) via `specmgr docs`.
- The documents this fix makes stale: DEC 3c744957 (its "Known limitation, kept unchanged" paragraph), the feat-286 plan's known-limitation note, a `### Fixed` entry in CHANGELOG.md `[Unreleased]`, and the test count in `docs/GENERATED.md` if a test file is added. In AGENTS.md the feat-253 hand-off rule stays true as written (decision D1); only the feat-286 paragraph's sentence that `test_render_cache.py` checks `consume_leading_lines` against its pre-fix definition needs "with `dedent=0`", and its "up to 60,000 bytes" is corrected to the test's `_MAX_CHECKED_BYTES = 10_000` (existing drift, also in the DEC).

#### Explicitly Out Of Scope

- Parse performance (GitHub issue #289).
- `mdformat` non-idempotency (feat-286 third review, E1).
- A change of the `mdformat` `number=True` configuration.
- The other hand-off sites (`MarkdownSection`, `MarkdownParagraph`, the `MarkdownStr` scalar and list branches, all four through `consume_leading_lines`; and `MarkdownBlockQuote`, which hands its dedented content on through its own `_dedent_quote_lines`, not through `consume_leading_lines`), unless the survey in Task 100.110 shows them affected; Task 100.100 starts only after that survey.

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

**HTML blocks that are not comments (2026-12-04).** `_markdown.parse` rejects every `html_block` whose content does not start with `<!--`, on the item's own text, before any hand-off. `- a\n\n  <div>\n    x\n  </div>\n`, its `1.` form and its `10.` form (all three normalized) are each rejected at line 3 with the same message, which quotes markdown-it's token content `'<div>\n  x\n</div>'`, for `MarkdownListItemWithNotes` and for a composite with a `MarkdownComment` field alike. The dedent therefore changes no model-level result for them; only a direct `consume_leading_lines` call shows the change (today `('<div>\n    x\n  </div>\n', 2)` under `-`; with `dedent=2` the item's two spaces go). Task 110.100 pins this with one `<div>` case among the `dedent` cases.

**Test matrix (REQ-006; measured on this branch, 2026-12-04).** Every input below is normalized (`format_text(t) == t`) as written. `M` is the marker and `I` is the item's content offset in spaces: the marker width plus one (`1.`, `9.` give 3; `10.`, `99.` give 4; `100.` gives 5), but 2 for `-`, `- [ ]` and `- [x]` (`_MARKER_RE` ends at the bullet's space; the checkbox belongs to the item's text, and `mdformat` indents its continuation by 2). `{I}` stands for `I` spaces. The oracle for `_line`: the 1-based line of the input text on which the child's first line stands. The oracle for the round trip: ACC-007.

| Kind | Input | Parsed as | Child `_line` |
| --- | --- | --- | --- |
| one paragraph | `M a\n\n{I}notes\n` | `MarkdownListItemWithNotes` | 3 |
| two paragraphs | `M a\n\n{I}notes\n\n{I}more\n` | `MarkdownListItemWithNotes` | 3, 5 |
| loose nested list | `M a\n\n{I}- nested\n` | composite, `nested: list[MarkdownListItemWithNotes]` | 3 |
| tight nested list | `M a\n{I}- sub\n` | the same composite | 2 |
| fenced block | `` M a\n\n{I}```\n{I}x\n{I}```\n `` | composite, `code: MarkdownCodeBlock` | 3 |
| fenced block, whitespace-only line | ACC-005's shape (`x`, a line of `I + 2` spaces, `y`) | the same composite | 3 |
| one-line comment | `M a\n\n{I}<!-- c -->\n` | composite, `comment: MarkdownComment` | 3 |
| multi-line comment | `M a\n\n{I}<!-- c\n{I}  more -->\n` | the same composite | 3; value `<!-- c\n  more -->` |

Result today, per marker (the `expectedFailure` column of ACC-012):

- `-`, `- [ ]`, `- [x]`, `1.`, `9.`: every kind passes today (tight nested list: loose round trip, as ACC-007 allows), except the multi-line comment: the value keeps the item's indentation (`<!-- c\n    more -->` under `-` and the checkboxes, `<!-- c\n     more -->` under `1.` and `9.`) and the round trip widens it. That row is `expectedFailure` under these five markers (REQ-007); every other row has no marker.
- `10.`, `99.`, `100.`: every kind is `expectedFailure`. Paragraphs, nested lists and comments are rejected (paragraphs: "text left over after processing all fields" at line 1; nested lists and comments: "found no match" at line 1). The fenced-block rows are not rejected but parsed silently wrong: the child is at line 1 instead of 3, and the round trip wraps the block in a second fence (`10. a\n\n    ````\n    ```\n    x\n    ```\n    ````\n`). The Overview's "is rejected" therefore covers paragraphs, nested lists and comments; for a composite with a `MarkdownCodeBlock` field the defect is a wrong result.

The longer-list rows put the same item in a three-item list whose markers keep the item's width, since `mdformat` zero-pads every marker of a list that reaches the next width (`9. a\n\n10. b\n` gives `09.`/`10.`, `99.`/`100.` gives `099.`/`100.`): `1.` first of `1./2./3.`, `9.` last of `7./8./9.`, `10.` first of `10./11./12.`, `99.` last of `97./98./99.`, `100.` first of `100./101./102.`; the expected `_line` is the oracle's line in that list. Further rows: the ten-item list of ACC-002 (`01.` … `10.`, item 10 with a note; today rejected, so `expectedFailure`); the control `01.` with a note in that list (passes today: rendered alone it is `1.`, ACC-006); `10)` (normalized to `10.` before any parse, so it behaves like `10.`, `expectedFailure`); and ACC-001, ACC-003, ACC-004, ACC-005, ACC-010 and ACC-011 as written. All of these are `expectedFailure` today except ACC-003's `1.` reference row, which is rejected at the correct line 5 today. ACC-010 fails today under every marker, `-` and `1.` included (the multi-line comment row above).

Rejected: a generic fix in `consume_leading_lines` for every caller without a parameter (wider change, higher golden risk), and rejecting such documents with an error (valid documents would fail).

**Matrix as implemented (Task 100.100, 2026-12-04).** The tests are in `tests/models/md/test_markdown_list_item_wide_marker.py`: 162 matrix rows (9 markers × 9 kinds × 2 shapes), 9 ACC-003 rows, the ACC-001, ACC-002, ACC-005 and ACC-006 anchors, 4 ACC-011 tests and 3 input checks (182 tests); 90 carry `expectedFailure`, 92 pass today. The run agrees with "Result today": every row under `10.`, `99.`, `100.` and `10)` fails, and under `-`, `- [ ]`, `- [x]`, `1.` and `9.` only the multi-line comment row fails. Additions to the matrix above: a ninth kind, a fenced block with the info string `text` (ACC-005); the three-item list shape also for `-`, `- [ ]`, `- [x]` (first of three) and `10)` (`10)`/`11)`/`12)`, normalized to `10.`/`11.`/`12.`). One difference in wording, not in result: the test-local composites declare their field optional (`| None = None`), so that one class also parses the other two items of the three-item list; today's rejection of nested lists and comments under a wide marker is therefore "text left over after processing all fields" at line 1, not "found no match" at line 1. Verified with the D3 patch (`consume_leading_lines` of the list item replaced by the D2 dedent, the repository unchanged): all 90 `expectedFailure` tests pass (unexpected successes) and the other 92 still pass. ACC-011 is split: REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 "still rejected at line 30" passes today and stays without the marker; only "the quote keeps its own indentation" is `expectedFailure`. A third test pins that REQ 93ec3501-192d-4bf4-b884-741e4e2da510 as stored parses with one note under tag 1 (line 28); Task 110.130 changes it.

**Survey (Task 100.110, 2026-12-04).** Measured, not reasoned: every `consume_leading_lines` call in the four hand-off modules and every `_dedent_quote_lines` result of `MarkdownBlockQuote` was instrumented and flagged when the re-normalized rest gains a fence line or the consumed count differs from `count` plus the rest's leading blank lines. Inputs: the 50 corpus fixtures, every EN document under `docs/`, every feature README, the 14 packaged examples, the matrix items, an 11-item list in an H3 section, a wide-marker item in a block quote, block quotes with paragraphs and with a narrow item, and `req` and `uc` documents with a note under a tag or extension item numbered 10. Today: 27,475 hand-offs (`markdown_str` 17,262, `markdown_section` 4,937, `markdown_list_item` 5,048, block quote 228); all 29 flagged ones are list-item hand-offs under a wide marker. With the D3 patch: no flag at any site and no parse error. No `markdown_paragraph` hand-off occurs: no domain declares a composite `MarkdownParagraph` (or `MarkdownBlockQuote`) subclass. The other sites cut at a top-level block boundary of normalized text, which never starts at an indentation of four or more; a block quote's dedented content is normalized at margin 0 (228 of 228 unchanged), and a wide-marker item inside a quote is the list-item defect, which the fix covers. The composite domain items are `MarkdownListItemWithNotes` (ordered lists in `req`, `rsk`, `sysrs`), `uc`'s `ExtensionItem` (ordered, reaches 10 in a long extension), and `tsk`'s `TaskItem` with `feat`'s `AcceptanceCriterionItem` and `FeatTaskItem` (`content` field; checkbox bullets, offset 2); all other domain item subclasses (`rsk`, `general`) are leaves. All inherit `MarkdownListItem.from_text`, so the one fix covers them. Result: no other hand-off site is affected; the scope exclusion stands.

**Corpus check (Task 100.120, 2026-12-04).** A scan of the 50 corpus fixtures, the packaged examples, every document under `docs/` and every feature README finds 25 items numbered 10 or higher, none with a continuation: the `uc` steps `10.`/`11.` of five corpus fixtures and of `uc_example.md`, `uc_plantuml.md` (a rulebook resource, not parsed as a document), three in DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772, six in feature READMEs, and tag `10.` of REQ 93ec3501-192d-4bf4-b884-741e4e2da510. The goldens derive from the corpus and none of the 9 `errors.json` goldens involves a wide marker. The survey's patched run parses every repository document and corpus fixture with no flagged hand-off, and the D3 experiment found no changed hand-off in them: the fix is not expected to change a golden (Task 120.100 confirms).

### Related Decisions

- DEC 3c744957-494c-4afe-8490-f28c867357d7: Memoize mdformat renders in the models/md parser, byte-identical by construction. The DEC records issue #288 as "Known limitation, kept unchanged" and byte-identical results as a consequence. This fix changes the results of exactly that limitation, plus the multi-line comment value of decision D3, so Task 120.120 adds an `## Updates` entry to the DEC that records the change and keeps every other result byte-identical, and qualifies its Confirmation paragraph (the pre-fix comparison of every corpus hand-off now holds for `dedent=0`; "up to 60,000 bytes" becomes 10,000, as the test has it).

### Task List

#### Phase 100: Analysis

- [x] Task 100.100: After Task 100.110 (whose survey can add rows), write the tests of the test matrix of Design Notes (REQ-006), including the nested-list cases of ACC-004 and the fenced-block cases of ACC-005: one test method per row, so a marker applies to one row only. Every row that fails today carries `@unittest.expectedFailure` (ACC-012); every row that passes today carries none. The matrix's "Result today" list says which rows those are; if a run disagrees, record the measured result in Design Notes and follow the run. The suite stays green, so the phase commit passes the pre-commit `pytest` hook.
- [x] Task 100.110: Survey every caller of `consume_leading_lines` (`MarkdownSection`, `MarkdownParagraph`, the `MarkdownStr` scalar and list branches), the hand-off of `MarkdownBlockQuote` (which does not use `consume_leading_lines`: it dedents its content with `_dedent_quote_lines`) and every composite `MarkdownListItem` subclass in the domains (e.g. the `uc` step and extension items, the `rsk` and `feat` item subclasses) for the same defect class, and record the result in Design Notes. The scope exclusion of the other hand-off sites depends on this result.
- [x] Task 100.120: Check the frozen corpus, the goldens and the packaged examples for affected inputs, and record the result in Design Notes. Known so far: the corpus already holds wide-marker items without notes (the `uc` main-scenario steps `10.` and `11.` in `tests/fixtures/parse-perf/uc-n0025-1.mdtxt`, and in `uc-example-1`, `uc-n0050-1`, `uc-n0100-1` and `uc-n0200-1`); they have no continuation, so the dedent never runs for them (the rest is empty and `consume_leading_lines` returns early); they guard the leaf path and the `__str__` helper move of Task 110.110, not the dedent. None of the 9 error goldens in `errors.json` involves a wide marker. The D3 experiment found no affected input in the repository documents or the goldens.
- [x] Task 100.130: Add two test documents to the corpus (2026-12-04, both `draft`, the `## Tags` items `test-document` (with a note pointing to More Information) and `do-not-edit` mark them as md parser test input (`classification` stays `null`: it holds only the confidentiality levels `INTERN`, `VERTRAULICH`, `GEHEIM`), their More Information says what an agent must not change): REQ 93ec3501-192d-4bf4-b884-741e4e2da510 "Notes under ordered list items numbered 10 or higher" (eleven ordered `## Tags` items, a note under tag 1; the tests add the note under tag 10 in memory until Task 110.130) and REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 "Multi-line HTML comments in list items keep their own indentation" (the tests insert a two-line comment after the `test-document` tag note in memory; such a comment is never valid in a requirement, so the corpus copy holds none). Each document states the requirement it tests. Both are valid today, so lint and CI stay green.
- [x] Task 100.140: After Task 100.110, write the tests of ACC-011 over the two test documents. The tests read each file from the repository root by id, at `docs/req/en/<id[:2]>/<id>-*.md` (the `tests/test_repo_doc_layout.py` precedent), not through `get_req`, because tests isolate `SPECMGR_DOCS_DIR`; they build the variants in memory and never write. Both ACC-011 checks fail today and carry `@unittest.expectedFailure` (ACC-012).

#### Phase 110: Fix

- [x] Task 110.100: Add the keyword-only `dedent` parameter to `consume_leading_lines` (decisions D1 and D2) with its own test cases, and pass the item's content offset from `MarkdownListItem.from_text` for every marker width (REQ-001 to REQ-003, REQ-007). In the same step, make `checking_hand_off` in `TestHandOffsOnTheCorpus._check` accept and forward `dedent` and compare against the pre-fix render of the D2-dedented rest (decision D1), add the `<div>` case of Design Notes "HTML blocks that are not comments" to the `dedent` cases, and remove `@unittest.expectedFailure` from every row the fix corrects, in the same commit (ACC-012; a marker left in place fails the suite as an unexpected success).
- [x] Task 110.110: Move the content-offset computation into one helper used by `from_text` and `__str__` (decision D3, REQ-004); verify the round trip.
- [x] Task 110.120: Update the docstrings: the `consume_leading_lines` parameter and line-count assumption, and the `MarkdownListItem` class and `from_text` docstrings (replace the claim that `mdformat` dedents an indented sub-block automatically). In the same commit, regenerate the files that embed these docstrings (Scope Included): `specmgr schema` for `docs/`, `specmgr schema --type <t> --output-dir src/biz/dfch/specmgr/<t>/data` for each of `dec`, `req`, `rsk`, `sop`, `sysrs`, `uc` and `vcr`, and `specmgr docs` for `docs/api/`; otherwise the `specmgr-schema*` and `specmgr-docs` pre-commit hooks reject the commit.
- [x] Task 110.130: After the fix, add the note under tag 10 to REQ 93ec3501-192d-4bf4-b884-741e4e2da510 itself ("Tag 10 note: a note under an item numbered 10 or higher.", indented by four), so the corpus copy carries the wide-marker case and the full lint sweep covers it. In the same commit (as REQ 93ec3501-192d-4bf4-b884-741e4e2da510 requires), change the ACC-011 test: it checks that the stored copy parses with notes under tags 1 and 10, and builds its variant without the tag 10 note by removing that note in memory, instead of adding it.

#### Phase 120: Verification and Documentation

- [x] Task 120.100: Run the feat-286 goldens (REQ-005), and add a new model-level property test class next to `TestHandOffProperty` in `tests/models/md/test_render_cache.py` that reuses the fixed-seed `_DocumentGenerator` (which already emits one- to three-digit and zero-padded markers), adds notes under wide markers, and checks `_line` and the round trip; record seed and size here. Oracles: each child `_line` equals the line of the generated document on which the child's first line stands (the generator knows where it wrote it), and the round trip follows ACC-007 (the generator's tight items round-trip to their loose form). `TestHandOffProperty` stays unchanged: it compares calls without `dedent` against the pre-fix definition.
- [x] Task 120.110: Run the full quality gate (ACC-009).
- [x] Task 120.120: Update the documents made stale: an `## Updates` entry in DEC 3c744957 (both corrected cases: notes under items numbered 10 or higher, and multi-line comments in list items) and its Confirmation paragraph (`dedent=0` qualifier, 60,000 → 10,000 bytes); the feat-286 plan's known-limitation paragraph (the Design Notes paragraph under the bold heading "Known limitation, kept unchanged (Task 129.150, GitHub issue #288)", plus its other #288 mentions), corrected (`01.` is not affected at model level) and pointed at this feature; the feat-286 paragraph of AGENTS.md (`dedent=0` qualifier, 60,000 → 10,000 bytes); a `### Fixed` entry in CHANGELOG.md `[Unreleased]` for both; and `docs/GENERATED.md` via `specmgr docs` if a test file was added.

#### Phase 125: Property-test generator

- [x] Task 125.100: Review finding I2: in `TestWideMarkerNotesProperty`'s generator, start a nested ordered list directly after its parent item's line at 1, because only such a list can interrupt its parent item's paragraph (CommonMark; wording corrected by Task 127.100); any other start is paragraph text that `mdformat` escapes, and the document was skipped. Discarded tries per seed: 15 of 55 and 23 of 63 before, 5 of 45 for both seeds after (the rest is escaping of generated paragraph text). With `dedent=0` both seeds still fail.

#### Phase 127: Delta-review fixes

- [x] Task 127.100: Delta-review finding G1 (corrects Phase 125): in `_WideMarkerListGenerator`, whether a nested ordered list interrupts a paragraph depends on its parent, not on its own tightness. `nested_items` takes a separate `interrupts_paragraph` argument (True from the tight top-level branch, False from the loose branch, where `emit` writes a blank line before every child), passes it to `markers`, and keeps `tight` for the notes decision; the `markers` docstring says "a list that directly follows its parent item's line". Phase 125 had started every tight nested ordered list at 1, so tight nested ordered lists after a blank line with another start were no longer generated (9 and 12 such lists for seeds 1 and 2 before Phase 125, 0 after it). Verify by measurement: tries and skips per seed, the number of checked documents with a tight nested ordered list after a blank line that does not start at 1 (with wide markers among them), no generated document with a paragraph-interrupting nested ordered list starting above 1, both seeds fail with the dedent switched off, and the runtime.
- [x] Task 127.110: Delta-review finding I1: the comment above the `_pre_fix_consume` assertion in `TestHandOffsOnTheCorpus._check` says that it pins today's corpus (no wide-marker continuation, no multi-line comment in a list item), and that the assertion is to be dropped, not treated as a regression, if such a fixture is ever added (a recorded decision, since the corpus bytes are pinned).
- [x] Task 127.120: Delta-review finding S1: re-wrap the 117-character docstring line of `MarkdownListItem.__str__` and the 101-character line of the AGENTS.md feat-286 guard bullet to the wrap of their blocks, text unchanged; regenerate the files that could embed the docstring (`specmgr docs`, `specmgr schema`, `specmgr schema --type <t>` for `dec`, `req`, `rsk`, `sop`, `sysrs`, `uc`, `vcr`).
- [x] Task 127.130: Delta-review finding G2: record in a dated Updates entry that the review's D1 is no longer left (commit d7e0a512 changed REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 at dfch's request, follow-up issue #291 holds I3), and correct the Phase 125 wording ("a nested ordered list directly after its parent item's line starts at 1").

#### Phase 130: Review and Close

- [x] Task 130.100: Run a `feat-reviewer` review and fix its findings.
- [x] Task 130.110: Open the PR and close issue #288. (Done: PR #292 squash-merged to `dev` as `6bbdd18d`, 2026-12-04; issue #288 closed by the merge.)

## Progress

### Current Status

**As of 2026-12-04**: Closed out, status `done`. PR #292 was squash-merged to `dev` by dfch at 2026-12-04T14:03:38Z as `6bbdd18d` (tree byte-identical to the branch head `d195d6d0`; CI green, all 8 checks), and GitHub issue #288 was closed by the merge. What shipped: list items numbered 10 or higher hand their notes on dedented by their content offset (`consume_leading_lines(..., dedent=...)`), so such notes parse like under `1.` with exact lines, and multi-line HTML comments in list items keep only their own indentation; every other parse result is unchanged (feat-286 goldens byte-identical). Follow-up: issue #291 (foreign line separators in list-item notes, pre-existing). The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the coming v0.39.0 release window (the branch name equals the folder id, so the gate attributes PR #292 to this feature). The historical record lives in the dated Updates entries below.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-04 14:25:31.300Z - Closeout: PR #292 merged to dev, status progress -> done, issue #288 closed

Verified per SOP 1e6d965c: PR #292 state `MERGED` at 2026-12-04T14:03:38Z, squash `6bbdd18d` at the tip of `origin/dev`, and `git diff d195d6d0 6bbdd18d` is empty. Every task is ticked (Task 130.110 now), no phase is deferred, so this is a closeout. CI was green on `d195d6d0` (all 8 checks). Two `feat-reviewer` reviews recommended the merge (the second after Phase 127). Remaining outside this feature: issue #291.

#### 2026-12-04 12:59:14.445Z - Phase 127: delta-review fixes

A delta `feat-reviewer` review of ede61afd..HEAD (PR #292) found G1, G2, I1 and S1; all are fixed. Task 127.100 (G1, corrects Phase 125): the generator's `nested_items` takes `interrupts_paragraph` (True only in a tight top-level item) and passes it to `markers`, so only a nested ordered list directly after its parent item's line starts at 1. Measured with a throwaway script (before Phase 125 / after Phase 125 / after Phase 127): tries 55/45/48 (seed 1) and 63/45/46 (seed 2); skipped 15/5/8 and 23/5/6; checked documents with a tight nested ordered list after a blank line that does not start at 1: 9/0/6 (seed 1, 9/0/6 lists) and 9/0/7 (seed 2, 12/0/7 lists), of which with two- or three-digit markers 8/0/4 and 8/0/4; generated documents with a paragraph-interrupting nested ordered list starting above 1: 7/0/0 and 14/0/0 (none ever checked). The skips after Phase 127 are the pre-existing kinds only (context-dependent escaping of a trailing `*` or a backslash in generated text, and a generated note or lead whose first line is empty, which `mdformat` joins or collapses); none involves a nested list start; the change in count comes from the shifted random sequence. Both seeds pass (about 2 s each) and both fail with the dedent switched off (`consume_leading_lines` in `markdown_list_item` patched to ignore `dedent`). Task 127.110 (I1): the comment above the `_pre_fix_consume` corpus assertion says that it pins today's corpus and is to be dropped if a wide-marker continuation or multi-line comment fixture is ever added. Task 127.120 (S1): two long lines re-wrapped, text unchanged; `specmgr docs` and `specmgr schema` (all and per type) leave no diff, the docstring is not embedded. Task 127.130 (G2): the Phase 130 entry below lists the review's D1 as left for the owner; it is no longer: commit d7e0a512 changed REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 at dfch's request (its Description is in the past tense and cites Task 100.140, its `## Tags` are unchanged), and follow-up issue #291 holds the review's I3. The Phase 125 task and entry now say "a nested ordered list directly after its parent item's line starts at 1".

#### 2026-12-04 12:30:00.000Z - Phase 125: property-test generator

At dfch's request, the review's I2 became Phase 125: a nested ordered list directly after its parent item's line starts at 1 in the property-test generator (wording corrected by Phase 127), so each seed discards 5 of 45 tries instead of 15 of 55 and 23 of 63. The test still fails both seeds with `dedent=0`. PR #292 is open against `dev`; follow-up issue #291 holds the review's I3.

#### 2026-12-04 12:00:00.000Z - Phase 130: review done, findings fixed

A `feat-reviewer` review of `dev...HEAD` found no errors: the fix and the tests are correct, and a narrowed fix (dedent only at offsets of four or more) fails 13 tests. Fixed: D2 (the AGENTS.md feat-286 guard bullet now says that a corpus list-item hand-off is compared with the dedented pre-fix render, and names the `dedent` case table and the model-level property test), D3 (dated note on feat-286 Task 129.150), D4 (`MarkdownListItem.__str__` docstring says content offset, not marker width; no generated file embeds it), and I1 (`TestHandOffsOnTheCorpus` also asserts that the dedent changes no corpus hand-off, which pins the Task 100.120 result). Left: the review's D1, REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 still says "Today" about the fixed comment defect (owner decision, `do-not-edit`, together with the Task 100.130 citation); I2 (the property test discards about a third of its tries on tight nested ordered lists that do not start at 1; harmless, the checked count is asserted); I3 (a pre-existing `splitlines()` issue with U+2028, `\x0c` and `\x85` in list-item notes, same on `dev`; follow-up issue candidate).

#### 2026-12-04 11:30:00.000Z - Phase 120 done: verification and documentation

Task 120.100: the feat-286 goldens (`tests/test_parse_perf_golden.py`, 50 model goldens and 9 error goldens) and `tests/test_parse_perf_corpus.py` pass unchanged; no golden or fixture file changed (REQ-005, ACC-008). New class `TestWideMarkerNotesProperty` in `tests/models/md/test_render_cache.py`, next to the unchanged `TestHandOffProperty`: `_WideMarkerListGenerator` subclasses `_DocumentGenerator` (its fixed-seed random source and paragraphs) and writes normalized lists of a test-local composite item (`notes` paragraphs, a `nested` list of `MarkdownListItemWithNotes`, a `MarkdownCodeBlock`, a `MarkdownComment`) under ordered markers from `0.` to `110.`, zero-padded as `mdformat` writes them, with nested bullet or ordered lists that carry notes of their own, tight or loose, after an optional lead paragraph. Seeds 1 and 2, `DOCUMENTS = 40` normalized documents per seed (a generated document that `mdformat` would change, e.g. by escaping a trailing `*` in context, is skipped and the next one is generated; at most 80 tries; seed 1 needs 55, seed 2 needs 63). Per seed about 120 items numbered 10 or higher with over 200 children. Oracles: every item's and every child's `_line` equals the line `emit` recorded while writing it (REQ-002), the fenced block's and the comment's values are the written ones (REQ-003, REQ-007), and `str()` equals the input for a loose list and the input's loose form for a tight one (ACC-007). Runtime: 2.3 s (seed 1) and 2.2 s (seed 2), serial. With the dedent reverted to `dedent=0` in `from_text`, both seeds fail on the first document (child lines off), so the test detects the defect. Task 120.110: ruff format and check, vulture, the full suite (`SPECMGR_TESTS_NO_DOTENV=1 uv run --frozen pytest -n auto -q`: 7195 passed, 18 skipped, 0 xfailed, 52 s), `specmgr docs` and `specmgr schema` with no diff, `check_generated_test_count.py` (no new test file, count unchanged), and `specmgr lint` on every edited spec artifact (this plan, the feat-286 plan, DEC 3c744957): all green (ACC-009). Task 120.120: DEC 3c744957 has an Updates entry for both corrections, naming them the deliberate exception to "byte-identical by construction" (G3), its Confirmation says `dedent=0` and 10,000 bytes, and its known limitation points at this fix; the feat-286 plan's known-limitation paragraph is corrected (`01.` is not affected at model level) and points at this feature, its other #288 mentions carry a dated note, and a dated Updates entry says so (status stays `done`); AGENTS.md: the feat-286 paragraph names the feat-288 corrections as the exception (G3), says `dedent=0` and 10,000 bytes, and one sentence after the feat-253 hand-off rule says a list item passes its content offset as `dedent`; CHANGELOG.md `[Unreleased]` has a `### Fixed` entry; `docs/GENERATED.md` is unchanged (no test file added). Clean-up of the third refinement: D2 (Out Of Scope and Task 100.110 now say that `MarkdownBlockQuote` hands on through `_dedent_quote_lines`, not `consume_leading_lines`), D4 (Task 120.120 cites the feat-286 paragraph by its heading) and G3 are done; D1 (REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 cites Task 100.130 instead of 100.140) is left for the owner, since the document is a do-not-edit test document; I1 to I5 stay open. Acceptance criteria ticked, each verified on this branch: ACC-001 (`test_acc_001_note_under_item_10`), ACC-002 (the matrix rows of `TestWideMarkerMatrix` and `test_acc_002_ten_item_list_note_under_item_10`), ACC-003 (the nine generated ACC-003 tests), ACC-004 and ACC-005 (the nested-list and fenced-block rows, `test_acc_005_whitespace_line_holds_seven_spaces`), ACC-006 (the `-`, checkbox and `10)` rows, `test_acc_006_ten_item_list_note_under_item_01`, `test_paren_delimiter_is_normalized_to_period`), ACC-007 (every matrix row's round trip and the property test), ACC-008 (the goldens), ACC-009 (the gate), ACC-010 (the multi-line comment rows under `-`, `1.`, `10.`, `100.`), ACC-011 (`TestWideMarkerRegressionDocuments`), ACC-012 (commit 39b2a861 carries the markers; no `expectedFailure` decorator is left in the feature's tests).

#### 2026-12-04 11:00:00.000Z - Phase 110 done: the fix

Task 110.100: `consume_leading_lines(text, count, *, dedent=0)` removes `min(dedent, leading spaces)` spaces from each line of the sliced-off rest before `format_text` (D2); `consumed` stays the measured delta, and `dedent=0` is the pre-fix definition (`TestConsumeLeadingLinesIsThePreFixDefinition` and `TestHandOffProperty` unchanged and green). `MarkdownListItem.from_text` passes the item's content offset. New class `TestConsumeLeadingLinesDedent` in `tests/models/md/test_render_cache.py` with 16 `_DEDENT_CASES` (explicit expected values, among them the `<div>` case `('<div>\n  x\n</div>\n', 2)` under `-` with `dedent=2`), checked cold, warm, after their outputs are cached and on eight threads with a 200-character bound, plus `dedent=0` equals the pre-fix definition on every `_HAND_OFF_CASES` row, keyword-only and non-negative checks, and the render through `format_text`. `checking_hand_off` in `TestHandOffsOnTheCorpus._check` accepts and forwards `dedent` and compares with `_pre_fix_consume_dedented` (the uncached render of the D2-dedented rest). The `fails_before_fix` flag, `_fails_before_fix` and the four direct decorators are removed from `tests/models/md/test_markdown_list_item_wide_marker.py`; before the removal, all 90 marked tests were reported as unexpected successes. Task 110.110: the shared helper `_content_offset` (`markdown_list_item.py`); the matrix round trips pass. Task 110.120: docstrings of `consume_leading_lines`, the `MarkdownListItem` class and `from_text` (the false "`mdformat` dedents automatically" claim replaced) and `__str__`; regenerated `docs/{dec,req,rsk,sop,sysrs,uc,vcr}_schema.json`, the seven packaged `*_schema.json` copies and `docs/api/` (11 pages, the inherited docstring embedded in 9 of them); a re-run of every generator leaves no diff. Task 110.130: REQ 93ec3501-192d-4bf4-b884-741e4e2da510 carries the tag 10 note; the ACC-011 tests check the stored copy (notes at lines 28 and 48, tag 10 at line 46) and build the variant without the tag 10 note in memory. Gate: ruff, vulture, full suite (7193 passed, 18 skipped, 0 xfailed), `check_generated_test_count.py`, `specmgr lint` on this plan and the REQ: all green. No golden changed (REQ-005).

#### 2026-12-04 10:30:00.000Z - Phase 100 done: survey, corpus check and failing tests

Task 100.110: the instrumented survey of every hand-off site (27,475 hand-offs today) flags only list-item hand-offs under a wide marker; with the D3 patch nothing is flagged and nothing fails (Design Notes "Survey"). Task 100.120: no corpus fixture, golden, packaged example or repository document holds a wide-marker item with a continuation (Design Notes "Corpus check"). Task 100.100 and Task 100.140: 182 tests in the new file `tests/models/md/test_markdown_list_item_wide_marker.py`, 90 of them `expectedFailure`; the run agrees with "Result today", and the D3 patch turns exactly the 90 into passes (Design Notes "Matrix as implemented"). `docs/GENERATED.md` records the new test file. The full suite is green (90 xfailed).

#### 2026-12-04 09:15:00.000Z - Third refinement: blocking findings

A third `feat-refiner` pass found 2 errors, 4 gaps, 4 discrepancies and 5 improvements. Two of its findings came from the first revision (ACC-007, REQ-007's HTML scope), and two were in the plan from the start (Phase 100's failing tests, the generated schema files). This update addresses the blocking ones and measures every claim it adds on this branch:

- E1: ACC-007 and REQ-004 now allow the documented tight-to-loose round trip, measured under `-`, `1.` and `9.` today.
- E2: Phase 100's tests carry `@unittest.expectedFailure` where they fail today, and the fix commit removes the markers (new ACC-012). pytest fails an unexpected success, so a forgotten marker cannot pass the gate.
- G1: measured, and narrower than reported. `_markdown.parse` rejects a `<div>` block before any hand-off, the same way under every marker, so no model-level result changes; only a direct `consume_leading_lines` call does, pinned by one `dedent` case. REQ-007 stays limited to comments.
- G2: the 14 JSON Schema files and `docs/api/` are regenerated in the docstring commit (Scope, Task 110.120).
- G4 and D3, needed for the matrix: the matrix now has a `_line` oracle, row-by-row results for today, and list shapes that avoid `mdformat`'s zero-padding.

Two new facts from the measurement: under a wide marker, a fenced block in a composite with a `MarkdownCodeBlock` field is parsed silently wrong (line 1, doubled fence), not rejected (Overview); and a checkbox item's content offset is 2, not 6.

Left open as clean-up (not blocking): G3 (the AGENTS.md "byte-identical by construction" sentence, for Task 120.120), D1 (REQ e453d32c cites Task 100.130 instead of 100.140), D2 (`MarkdownBlockQuote` hands on without `consume_leading_lines`), D4 (cite the feat-286 known-limitation paragraph by its heading, plus its other #288 mentions), and I1 to I5.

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

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-04 11:30:00.000Z - Phase 120 property test design

- The property test builds its documents in normalized form instead of rendering `_DocumentGenerator.document()` output: only then does the generator know the line of every child (the oracle of Task 120.100). It reuses the generator's random source and `paragraph()`; a paragraph is used only if it renders alone as one paragraph with no line separator but `\n` (the generator's foreign separators and `&#13;` would make `str.splitlines` count differently).
- One test-local composite item declares all four child kinds in a fixed field order, and the generator writes the children in that order, so one parse checks every kind together, nested wide-marker lists included.
- Two seeds with 40 documents each, the `TestHandOffProperty` shape, so `pytest -n auto` spreads them and the test stays in seconds.

#### 2026-12-04 11:00:00.000Z - Phase 110 implementation details

- The content offset is the module-level function `_content_offset(first_line, owner)` in `markdown_list_item.py` (next to `_MARKER_RE`), used by `from_text` and `__str__`; it keeps `__str__`'s assertion message.
- The test reference for a dedented hand-off, `_pre_fix_consume_dedented`, states the D2 rule independently of the implementation (a `^ {0,n}` regular expression per line, then the uncached render); with `dedent=0` it equals `_pre_fix_consume` on every `_HAND_OFF_CASES` row (tested).
- The `fails_before_fix` flag of `_Marker` and `_fails_before_fix` are removed, not set to `False`: after the fix they have no meaning.
- REQ 93ec3501-192d-4bf4-b884-741e4e2da510: its More Information says nothing about `updated`, so the repository convention applies and `updated` is bumped. Two sentences of its Description that the fix made stale are reworded ("Tags 1 and 10 carry a note"; "Before the fix, such a document was rejected"); the requirement statement, the `## Tags` structure and More Information are unchanged.

#### 2026-12-04 10:30:00.000Z - Test file and generated rows

The tests of Tasks 100.100 and 100.140 are in one new file, `tests/models/md/test_markdown_list_item_wide_marker.py`, next to `test_markdown_list_item.py` and `test_markdown_list_item_with_notes.py`: they test `MarkdownListItem.from_text`, and the ACC-011 tests parse `req` documents only as md parser input. The matrix rows are generated (one method per marker, kind and shape, the `test_render_cache.py` `setattr` precedent), and `unittest.expectedFailure` is applied per row by `_fails_before_fix` (every row under a marker of three or more characters, and the multi-line comment row) and the `fails_before_fix` flag of `_Marker`; the hand-written anchors carry the decorator directly. Phase 110 removes the markers by setting every `fails_before_fix` to `False` (or removing the flag and `_fails_before_fix`) and deleting the decorators. ACC-011's REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 check is split into a passing "rejected at line 30" test and an `expectedFailure` quote test, so the marker applies only to the part that fails today.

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
