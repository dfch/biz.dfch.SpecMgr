---
classification: null
created: '2026-12-02T16:24:45.000+01:00'
id: 3c744957-494c-4afe-8490-f28c867357d7
status: accepted
type: dec
updated: '2026-12-13T23:25:35.579+01:00'
version: 1.0.0
---

# Memoize mdformat renders in the models/md parser: a bounded cache of real renders, byte-identical by construction

## Context and Problem Statement

Every markdown whole-body document type (all except `svg`, which feat-275 reads as XML) is parsed by the shared `models/md` engine, and every tool that reads a whole document runs that parse: `get_<d>`, a cold `list_<d>`, `validate`, `update`/`edit`, `create_<d>` and `specmgr lint`. Parse time grew faster than document size. On a quiet machine the largest feature README (279 KB) took 20.5 s CPU, and the frozen benchmark corpus of feat-286 (50 documents of every markdown whole-body type) took 79.7 s.

The cause was measured (feat-286, Task 110.100). The engine keeps every text it works on in `mdformat`-normalized form and re-renders the whole not-yet-consumed rest of a text with `mdformat` at every step. There are about 4.5 `mdformat` renders per model node, each receiving the whole remainder, so the characters rendered per parse were 6 to 213 times the document size. Those characters explain 96% of the variance of the parse time (R² 0.962). `mdformat` accounted for 77–91% of every parse. The engine depends on that normalization: every `get_extent`/`from_text` asserts `text == format_text(text)`, and the feat-253 line references are derived from line counts of normalized text. About 69% of the renders return their input unchanged (mostly the precondition checks), and many inputs are rendered more than once.

## Decision Drivers

Parse results must stay byte-identical to the engine before this decision (491b051d): the parsed model, every node's private `_path`/`_line`/`_value`, the rendered body, and every error message with its line references (feat-253), for every input, also inputs no test generates. Results must never depend on what a cache holds, so a document cannot flip between valid and invalid in a long-running MCP server. Nothing about `mdformat` output may be assumed: three reviews showed that it is not idempotent on some inputs and that a suffix of normalized text is not always normalized. The fix must apply to every markdown document type at once, memory must stay bounded, and the change should be small, local and reviewable.

## Considered Options

Option A: memoize `mdformat` renders: a bounded cache that maps an input to the render computed from that exact input, nothing else. Option B: option A plus treating render outputs as normalized and handing the rest of a text on by line operations instead of a render. Option C: normalize and tokenize the body once and let the engine work on token and line ranges.

## Decision Outcome

Chosen: option A, implemented in `models/md/_markdown.py` only. Option B was implemented first (2026-12-02) and withdrawn on 2026-12-03 (dfch) after three reviews; option C is GitHub issue #289.

1. `format_text` answers from a **process-wide cache of renders, bounded by total characters** (four million characters, least recently used evicted, lock-guarded, since tool calls run in worker threads). An entry maps an input to the `mdformat` render computed from that exact input; when the render equals the input, the input object itself is stored as its value, so no duplicate copy is kept. Nothing else is ever stored: no render output is recorded as normalized, and no text is recorded as normalized without being rendered. A render is a pure function of its input, so an entry can never become stale, and no per-parse scope is needed. An entry larger than the bound is not stored, so the bound holds without exception. `clear_normalization_cache()` empties it, for benchmarks and tests.
2. `mdformat.text` is called in one place, `_markdown._render`, which only `format_text` calls. Every other module renders through `format_text`, so every render goes through the cache.
3. Everything else is the engine of 491b051d unchanged: every precondition is `text == format_text(text)`, and `consume_leading_lines` renders the rest with `format_text`. Every call that rendered before still produces exactly the same string, so every result and every error message is identical **by construction**; the cache only skips re-rendering an input it has rendered before.
4. Option C is follow-up issue #289: the structural fix that can bring the 5× goal back without any assumption about `mdformat` output.

### Consequences

Measured on the frozen corpus with the feat-286 benchmark (CPU time, quiet machine, cache cleared before each fixture), at the final state (feat-286 Task 131.140, `fix-a-1`/`fix-a-2`): the total of medians fell from 79.7 s to 70.2 s (1.14×), and the largest feature README from 20.5 s to 16.3 s (1.26×). No fixture is slower: every one is faster, by 1.02× (the 200-unit synthetic `uc` document) to 1.51× (`sysrs-l-1`), 1.21× at the median; small real documents gain the most, the large synthetic series the least. Every repository document together: 310.8 s → 235.6 s (1.32×). The withdrawn option B reached 14.5 s and 3.8 s; that difference is what issue #289 is meant to recover.

All 50 model goldens (per-node `_path`/`_line`/`_value`, `model_dump`, rendered body) and all 9 error-message goldens are byte-identical, and every repository document, the Phase 129 mutation set and the third review's documents parse byte-identically to 491b051d, with a cold cache, a warm cache, a cache that stores nothing and eight threads sharing one cache.

The parse stays O(nodes × length): every hand-off still renders the whole rest once, and `get_extent` still tokenizes the whole remainder for every node. The cache removes the repeated renders of the same input (mainly the precondition checks on a text that was itself an input before), not the first render of each rest.

The bound was chosen by measurement (feat-286 Task 131.120): bounds of 0 to 32 million characters, a whole-corpus pass without clearing and a cold pass per document; four million is the smallest bound within the ±2% noise band of the best bound on both passes (1 and 2 million are slower, because the rest of a large document plus its render no longer fit). After the whole corpus the cache holds 3.9 million characters, 7.9 MB (CPython stores a text with a non-ASCII character such as `—` at 2 bytes per character). The bound counts characters, not bytes: memory depends on the character width (up to 4 bytes per character for text with astral characters) and on the per-entry overhead, which the bound does not count; the fourth review measured worst cases of about 48 to 57 MB for a full cache of very many tiny or astral entries. The cache keys on the input alone, so `_MDFORMAT_OPTIONS` and `_MDFORMAT_EXTENSIONS` are read-only and the installed `mdformat` plugins must stay fixed for the life of the process. A cache that stores nothing reproduces the baseline (79.3 s).

Known limitation, kept unchanged: the notes of an ordered list item numbered 10 or higher are indented by four, so the hand-off renders them as an indented code block and fences it, and the reported line delta is 2 short. The engine behaved the same before this decision; GitHub issue #288 tracks it. Fixed since by feat-288-md-wide-marker-notes: the list item passes its content offset as `dedent` to `consume_leading_lines` (see Updates, 2026-12-04).

### Confirmation

`tests/test_parse_perf_golden.py` confirms the parse results stay byte-identical: model and error goldens recorded before any change. `tests/models/md/test_render_cache.py` checks the cache (bound, least-recently-used eviction, oversized entries, eight-thread accounting, a result always equal to an uncached render, a non-normalized text never passing the precondition, no duplicate copy), that only `_markdown._render` calls `mdformat.text` anywhere in `src/` (an AST scan), that `consume_leading_lines` with `dedent=0` equals its pre-fix definition on a table of cases, a fixed-seed property test and every hand-off of the corpus up to 10,000 bytes (since feat-288, a list-item hand-off of the corpus is compared with the pre-fix render of its dedented rest), and that whole documents, among them the three reviews' inputs, parse identically with a cold cache, a warm cache, a one-character bound and concurrently. The feat-286 verification scripts compare every repository document and the mutation sets with the pre-fix engine.

## Roles and Responsibilities

### Accountable

dfch

### Responsible

- dfch

## Tags

- performance
- parser
- models-md

## Source

GitHub issue #286 (feat-286-md-parse-perf), decided by dfch on 2026-12-02 from the measured options of feat-286 Task 110.110 (option B), and revised by dfch on 2026-12-03 after the third review (option A, feat-286 Phase 131).

## Pros and Cons

### Option 1: Memoize renders only (A, chosen)

#### Pros

- Byte-identical results by construction, for every input: every call returns the string an uncached render returns, whatever the cache holds. No property of `mdformat` output is assumed.
- Local to `models/md/_markdown.py`; benefits every document type and every tool at once; bounded memory.

#### Cons

- A smaller speedup (1.14× on the corpus) than option B; the parse stays O(nodes × length), because each hand-off still renders the whole rest.

### Option 2: Memoize renders and hand rests on without a render (B, withdrawn)

#### Pros

- 5.5× faster on the corpus (14.5 s, largest feature README 3.8 s), with byte-identical goldens.

#### Cons

- Relies on properties of `mdformat` output that do not hold in general, so its correctness depends on a hand-written list of fallback conditions whose completeness testing cannot show. Three reviews in a row each found new input classes where it differs from the pre-fix engine:
  - first review: whitespace-only lines in fences and comments emptied by the dedent;
  - second review: the second of two adjacent lists (`mdformat` alternates their markers), a cut inside a list item at a nested heading, line separators other than `\n`, and link reference definitions;
  - third review: `mdformat` is not idempotent (`- ***` renders as `- ---`, which renders as `---`; entities such as `&#13;` and `&#x2028;`; a trailing no-break space or BOM), so recording render outputs as normalized let documents the pre-fix engine rejects pass while the cache was warm and fail again after eviction; a tight list item whose continuation holds two or more blocks; and list looseness decided by the cut-off items. Of 434 random mutations of the packaged examples, 20 differed.
- Made validity depend on the cache contents in a long-running server.

### Option 3: Normalize and tokenize once (C, GitHub issue #289)

#### Pros

- Linear parse time without any assumption about `mdformat` output; removes the remaining per-node rendering and tokenizing.

#### Cons

- A rewrite of the engine core (`MarkdownStr`, `MarkdownSection`, list item, paragraph, block quote) with the highest risk to the feat-253 line references; it cannot be prototyped as a runtime patch to measure it first.

## More Information

The measurements, scripts and goldens are in feat-286-md-parse-perf: the frozen corpus `tests/fixtures/parse-perf/`, the baseline (two runs, noise band ±2%), the root-cause analysis, the option experiments, the three reviews, the cache bound study of the final design (Task 131.120) and the post-fix measurement (Task 131.140). Related: feat-253-md-line-offset (`consume_leading_lines` and the line-offset invariants this decision keeps).

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-13T23:25:20.000+01:00 - Corpus and goldens re-pinned under DEC c9bd618f (feat-307)

The parse-perf corpus and its goldens are re-pinned under DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919 (feat-307-per-type-schema-version, GitHub issue #307).

### 2026-12-04 12:30:00.000+01:00 - Two parse results corrected by feat-288 (GitHub issue #288)

feat-288-md-wide-marker-notes fixes the known limitation of the Consequences and changes two parse results on purpose. These two corrections are the deliberate exception to the byte-identity "by construction" that the title and the Decision Outcome claim; the decision itself is unchanged. (1) Notes under an ordered list item numbered 10 or higher (`10.`, `100.`): `consume_leading_lines` has a keyword-only `dedent` parameter, and `MarkdownListItem.from_text` passes the item's content offset (the marker plus one space), so the notes are no longer rendered as a fenced code block; a valid document with such notes, which was rejected, now parses, and every child line and error line is exact. (2) A multi-line HTML comment in a list item keeps only its own relative indentation, not the item's, and round-trips byte-identically (it widened by the item's indentation on every round trip). Every other result stays byte-identical: the feat-286 goldens (`tests/test_parse_perf_golden.py`) are unchanged, and with `dedent=0` (every other caller) `consume_leading_lines` is its pre-fix definition. The Confirmation now says `dedent=0` and corrects the checked corpus size to 10,000 bytes (`_MAX_CHECKED_BYTES`; 60,000 was a drift).

### 2026-12-03 17:51:52.000+01:00 - Fourth review: memory wording, read-only mdformat options

The fourth `feat-reviewer` review found no errors. Recorded here: the cache bound counts characters, not bytes, so the memory figure (about 8 MB on the corpus) is a measurement, not a bound. `_MDFORMAT_OPTIONS` and `_MDFORMAT_EXTENSIONS` are now read-only, because the cache keys on the input alone (feat-286 Phase 132).

### 2026-12-03 15:24:26.000+01:00 - Option B withdrawn; sound memoization (feat-286 Phase 131)

A third review found more inputs where option B differs from the engine before this decision and depends on the cache contents. The most serious: `mdformat` is not idempotent (`- ***` → `- ---` → `---`, entities such as `&#13;` and `&#x2028;`), so a document the pre-fix engine rejects passed while its outputs were cached and failed after eviction. dfch decided to withdraw the render-free hand-off and every assumption about `mdformat` output, and to ship option A: a bounded cache of real renders, byte-identical by construction. The title, the drivers, the decision outcome, the consequences (70.2 s instead of 14.5 s for the corpus), the confirmation and the pros and cons are rewritten accordingly; option B is listed as withdrawn with the three reviews' evidence, and option C is follow-up issue #289. The file is renamed to the slug of the new title.

### 2026-12-03 11:21:00.000+01:00 - Second review corrections (feat-286 Phase 129)

A second review found render-free rests that a render would change because of the part cut off: the second of two adjacent lists (`mdformat` alternates their markers), a cut inside a list item at a nested heading (`MarkdownSection.get_extent`), and a line separator other than `\n`. The precondition then passed only because the rest was in the known-normalized set, so a parse result could depend on the cache contents. Phase 129 renders all of these rests as before, plus two further cases found while testing: a possible link reference definition (`mdformat` drops unused definitions) and the render of an input holding a foreign line separator, on which `mdformat` is not idempotent and which is therefore no longer recorded as normalized. Decision Outcome items 2 to 4 now list the conditions, and a text that is not normalized fails the precondition whatever the caches hold. An entry larger than the bound is no longer stored (item 1). Item 5 now records dfch's decision of 2026-12-02 (feat-286 Task 125.100) to leave option C, with no later phase and no follow-up issue, instead of a decision still to come. The consequences give the final measurements (14.5 s, 3.8 s) and name the pre-existing limitation for ordered items numbered 10 or higher (GitHub issue #288); the confirmation names the new randomized property test, the cache-independence test and the mutation verification.

### 2026-12-03 09:00:00.000+01:00 - Review corrections (feat-286 Phase 127)

A review found that the hand-off emptied whitespace-only lines inside fenced code blocks and HTML comments, which `mdformat` keeps. Verifying the corrected dedent against real renders found two more indented rests that line operations cannot reproduce: a margin of four or more, and an HTML block in a list item's continuation. Decision Outcome items 2 and 3 now describe the corrected design: a margin is removed only when there is one, those two rests are rendered as before, engine-asserted facts live in a separate set that only `is_normalized` consults, so `format_text` returns computed renders only, and an opt-in verify mode checks every render-free rest. The bounds went from 32 million to 1 million characters per structure, by measurement. The consequences now give the measured memory figures and the 3.5 s measured for the largest feature README.

### 2026-12-02 16:24:45.000+01:00 - Created and accepted

Created from feat-286 Task 110.110. dfch chose option B (option C to be decided later), the target (corpus ≤ 16 s, largest feature README ≤ 4 s) and a DEC.
