---
created: '2026-12-02T16:24:45.000+01:00'
id: 3c744957-494c-4afe-8490-f28c867357d7
status: accepted
type: dec
updated: '2026-12-03T11:21:00.000+01:00'
version: 1.0.0
---

# Skip redundant mdformat renders in the models/md parser: cache normalizations, hand on rests without re-rendering

## Context and Problem Statement

Every markdown whole-body document type (all except `svg`, which feat-275 reads as XML) is parsed by the shared `models/md` engine, and every tool that reads a whole document runs that parse: `get_<d>`, a cold `list_<d>`, `validate`, `update`/`edit`, `create_<d>` and `specmgr lint`. Parse time grew faster than document size. On a quiet machine the largest feature README (279 KB) took 20.5 s CPU, and the frozen benchmark corpus of feat-286 (50 documents of every markdown whole-body type) took 79.7 s.

The cause was measured (feat-286, Task 110.100). The engine keeps every text it works on in `mdformat`-normalized form and re-renders the whole not-yet-consumed rest of a text with `mdformat` at every step. There are about 4.5 `mdformat` renders per model node, each receiving the whole remainder, so the characters rendered per parse were 6 to 213 times the document size. Those characters explain 96% of the variance of the parse time (R² 0.962). `mdformat` accounted for 77–91% of every parse. The engine depends on that normalization: every `get_extent`/`from_text` asserts `text == format_text(text)`, and the feat-253 line references are derived from line counts of normalized text.

## Decision Drivers

Parse results must stay byte-identical: the parsed model, every node's private `_path`/`_line`/`_value`, the rendered body, and every error message with its line references (feat-253). The fix must apply to every markdown document type at once, because the cost is in the shared engine. Memory must stay bounded in a long-running MCP server. The change should be small, local and reviewable. It must reach the accepted target: total of CPU medians over the frozen corpus ≤ 16 s, and the largest feature README ≤ 4 s.

## Considered Options

Option A: cache `mdformat` normalizations so that repeated precondition checks become lookups. Option B: option A plus handing the rest of a text on by line operations instead of a render. Option C: normalize and tokenize the body once and let the engine work on token and line ranges.

## Decision Outcome

Chosen: option B, implemented in `models/md/_markdown.py` only.

1. `format_text` answers from a **process-wide cache of computed renders, bounded by total characters** (one million, least recently used evicted). An entry maps an input to its render (an input that is already normalized is its own value). An entry states a fact about its key string alone, so it can never become stale, and no per-parse scope is needed. This holds for every entry path, including direct `get_extent` calls. An entry larger than the bound is not stored, so the bound holds without exception. Access is guarded by a lock, since tool calls run in worker threads.
2. The precondition checks use `is_normalized(text)`. It answers from a second bounded set of texts the engine knows to be normalized without rendering them (every render's output, because `mdformat` output is idempotent, except for an input holding a line separator other than `\n`, on which it is not; and every rest handed on by `consume_leading_lines`), and renders otherwise. That set is consulted only by the precondition checks, never by `format_text`, so no caller of `format_text` (the `mdformat` tool and CLI, `check_translation_drift`, ...) ever gets an unrendered text back.
3. `consume_leading_lines`, the single hand-off step of the engine (feat-253), **no longer renders the rest** in the common case. The callers cut a normalized text at a block boundary, with one exception: `MarkdownSection.get_extent` ends a section at any heading of its level or higher, also one nested in a list item's continuation. For a block-boundary cut the render only removes the leading blank lines, removes the common indentation of a list item's continuation, and ends the text with one newline. The rest is normalized by exactly these line operations: a rest without a common margin is not dedented at all (whitespace-only lines inside fences and comments stay), and a margin of one to three spaces is removed per line, at most that many spaces. Where line operations cannot reproduce the render, the rest is rendered as before:
   - a margin of four or more (an indented code block to `mdformat`, e.g. the notes of an item numbered `10.`);
   - a margin with a line starting with `<` (a possible HTML block, whose inner lines a render keeps verbatim);
   - a first line indented beyond the margin (the cut inside a list item named above);
   - a first line starting the second of two adjacent lists (`*` or `+` bullet, `)` delimiter): `mdformat` alternates the markers of adjacent lists, so a render of the cut-off list gives it the first list's marker;
   - a possible link reference definition: `mdformat` moves definitions to the end and drops unused ones;
   - a line separator other than `\n` that `str.splitlines` honours.

   Every condition over-approximates, so a rest handed on without a render equals its render. For a render-free rest, the line-count delta it reports is unchanged by construction: the operations never add, join or split a content line.
4. The precondition checks keep their meaning: a text that is not normalized still fails them, whatever the caches hold. No parse result depends on the cache contents.
5. Option C is not taken. dfch decided on 2026-12-02, on the post-B measurements (feat-286 Task 125.100), to leave it: no later phase and no follow-up issue.

### Consequences

Measured on the frozen corpus with the feat-286 benchmark (CPU time, quiet machine), at the final state after both reviews' corrections (feat-286 Task 129.160): the total of medians fell from 79.7 s to 14.5 s (5.5×), and the largest feature README from 20.5 s to 3.8 s (5.3×). Before the review corrections the figures were 14.0 s and 3.5 s; the corrections cost about 3% and 9% of that, by rendering every rest that line operations cannot reproduce and by checking for those rests at every hand-off. The full test suite fell from about 10 minutes to about 1.5 minutes.

All 50 model goldens (per-node `_path`/`_line`/`_value`, `model_dump`, rendered body) and all 8 original error-message goldens are byte-identical (a ninth was added by the 2026-12-03 corrections). Every hand-off in the corpus equals the render it replaces.

Parse time still grows slightly faster than linearly (2 to 3.3 times per doubling of modelled items), because `get_extent` tokenizes the whole remainder for every node. This is what option C would remove.

Both bounds were chosen by measurement (feat-286 Task 127.140): bounds of 1 to 32 million characters parse at the same speed within the noise band, so the smallest was taken. Together the two structures hold at most 2 million characters; after the whole corpus they held 1.9 million, 3.9 MB. CPython stores a text with a non-ASCII character (such as `—`) at 2 bytes per character, so characters understate bytes: unbounded, one parse of the largest feature README leaves 8.6 million characters (17 MB) and the whole corpus 27 million (40 MB).

The engine now relies on two properties of `mdformat` output: it is idempotent, and a block-boundary suffix of a normalized text is normalized after the line operations of item 3. If an `mdformat` upgrade broke either property, the fast path would hand on a text a render would have changed. The goldens, the fast-path tests, the randomized property test and the opt-in verify mode (`VERIFY_HAND_OFFS`, which renders every render-free rest too) would then fail.

Known limitation, kept unchanged: the notes of an ordered list item numbered 10 or higher are indented by four, so the hand-off renders them as an indented code block and fences it, and the reported line delta is 2 short. The engine behaved the same before this decision; GitHub issue #288 tracks it.

### Confirmation

`tests/test_parse_perf_golden.py` confirms the parse results stay byte-identical: model and error goldens recorded before the change. `tests/models/md/test_normalization_fast_path.py` compares the hand-off with uncached renders for every edge case, checks the two properties on every hand-off and every render of each corpus document up to 60,000 bytes (verify mode on), runs a fixed-seed randomized property test over generated documents (every hand-off at a caller's cut equals an uncached render), parses whole documents with the known-normalized set missing every lookup (identical results), and checks the bounds, eviction and thread safety. The feat-286 verification scripts compare the parse of every repository document and of a mutation set with the pre-fix engine. The feat-286 benchmark confirms the target: total ≤ 16 s, largest feature README ≤ 4 s.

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

GitHub issue #286 (feat-286-md-parse-perf), decided by dfch on 2026-12-02 from the measured options of feat-286 Task 110.110.

## Pros and Cons

### Option 1: Cache normalizations only (A)

#### Pros

- Smallest possible change; every parse result is unchanged and no assumption about slices is needed beyond idempotence.

#### Cons

- Only about 2× faster (feat-286 measurement: 59.1 s to 29.9 s on the ten heaviest documents); the parse stays O(nodes × length), because each hand-off still renders the whole rest.

### Option 2: Cache normalizations and hand rests on without a render (B, chosen)

#### Pros

- 5.5× faster on the corpus with byte-identical results, from a change local to `models/md/_markdown.py`.
- Benefits every document type and every tool at once; also cuts the test suite's run time.

#### Cons

- Relies on two `mdformat` output properties, guarded by tests, not by construction.
- Still slightly super-linear because of the per-node tokenizing in `get_extent`.

### Option 3: Normalize and tokenize once (C)

#### Pros

- Linear parse time; removes the remaining per-node tokenizing.

#### Cons

- A rewrite of the engine core (`MarkdownStr`, `MarkdownSection`, list item, paragraph, block quote) with the highest risk to the feat-253 line references; it cannot be prototyped as a runtime patch to measure it first.

## More Information

The measurements, scripts and goldens are in feat-286-md-parse-perf: the frozen corpus `tests/fixtures/parse-perf/`, the baseline (two runs, noise band ±2%), the root-cause analysis, the option experiments, and the post-fix measurement. The cache bounds are sized by the feat-286 cache bound study (Task 127.140). Related: feat-253-md-line-offset (`consume_leading_lines` and the line-offset invariants this decision keeps).

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-03 11:21:00.000+01:00 - Second review corrections (feat-286 Phase 129)

A second review found render-free rests that a render would change because of the part cut off: the second of two adjacent lists (`mdformat` alternates their markers), a cut inside a list item at a nested heading (`MarkdownSection.get_extent`), and a line separator other than `\n`. The precondition then passed only because the rest was in the known-normalized set, so a parse result could depend on the cache contents. Phase 129 renders all of these rests as before, plus two further cases found while testing: a possible link reference definition (`mdformat` drops unused definitions) and the render of an input holding a foreign line separator, on which `mdformat` is not idempotent and which is therefore no longer recorded as normalized. Decision Outcome items 2 to 4 now list the conditions, and a text that is not normalized fails the precondition whatever the caches hold. An entry larger than the bound is no longer stored (item 1). Item 5 now records dfch's decision of 2026-12-02 (feat-286 Task 125.100) to leave option C, with no later phase and no follow-up issue, instead of a decision still to come. The consequences give the final measurements (14.5 s, 3.8 s) and name the pre-existing limitation for ordered items numbered 10 or higher (GitHub issue #288); the confirmation names the new randomized property test, the cache-independence test and the mutation verification.

### 2026-12-03 09:00:00.000+01:00 - Review corrections (feat-286 Phase 127)

A review found that the hand-off emptied whitespace-only lines inside fenced code blocks and HTML comments, which `mdformat` keeps. Verifying the corrected dedent against real renders found two more indented rests that line operations cannot reproduce: a margin of four or more, and an HTML block in a list item's continuation. Decision Outcome items 2 and 3 now describe the corrected design: a margin is removed only when there is one, those two rests are rendered as before, engine-asserted facts live in a separate set that only `is_normalized` consults, so `format_text` returns computed renders only, and an opt-in verify mode checks every render-free rest. The bounds went from 32 million to 1 million characters per structure, by measurement. The consequences now give the measured memory figures and the 3.5 s measured for the largest feature README.

### 2026-12-02 16:24:45.000+01:00 - Created and accepted

Created from feat-286 Task 110.110. dfch chose option B (option C to be decided later), the target (corpus ≤ 16 s, largest feature README ≤ 4 s) and a DEC.
