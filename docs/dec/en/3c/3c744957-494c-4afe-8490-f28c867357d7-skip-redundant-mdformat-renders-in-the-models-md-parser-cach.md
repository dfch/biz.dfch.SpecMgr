---
created: '2026-12-02T16:24:45.000+01:00'
id: 3c744957-494c-4afe-8490-f28c867357d7
status: accepted
type: dec
updated: '2026-12-02T16:24:45.000+01:00'
version: 1.0.0
---

# Skip redundant mdformat renders in the models/md parser: cache normalizations, hand on rests without re-rendering

## Context and Problem Statement

Every markdown whole-body document type (all except `svg`, which feat-275 reads as XML) is parsed by the shared `models/md` engine, and every tool that reads a whole document runs that parse: `get_<d>`, a cold `list_<d>`, `validate`, `update`/`edit`, `create_<d>` and `specmgr lint`. Parse time grew faster than document size. On a quiet machine the largest feature README (279 KB) took 20.5 s CPU, and the frozen benchmark corpus of feat-286 (50 documents, all 14 types) took 79.8 s.

The cause was measured (feat-286, Task 110.100). The engine keeps every text it works on in `mdformat`-normalized form and re-renders the whole not-yet-consumed rest of a text with `mdformat` at every step. There are about 4.5 `mdformat` renders per model node, each receiving the whole remainder, so the characters rendered per parse were 6 to 213 times the document size. Those characters explain 96% of the variance of the parse time (R² 0.962). `mdformat` accounted for 77–91% of every parse. The engine depends on that normalization: every `get_extent`/`from_text` asserts `text == format_text(text)`, and the feat-253 line references are derived from line counts of normalized text.

## Decision Drivers

Parse results must stay byte-identical: the parsed model, every node's private `_path`/`_line`/`_value`, the rendered body, and every error message with its line references (feat-253). The fix must apply to every markdown document type at once, because the cost is in the shared engine. Memory must stay bounded in a long-running MCP server. The change should be small, local and reviewable. It must reach the accepted target: total of CPU medians over the frozen corpus ≤ 16 s, and the largest feature README ≤ 4 s.

## Considered Options

Option A: cache `mdformat` normalizations so that repeated precondition checks become lookups. Option B: option A plus handing the rest of a text on by line operations instead of a render. Option C: normalize and tokenize the body once and let the engine work on token and line ranges.

## Decision Outcome

Chosen: option B, implemented in `models/md/_markdown.py` only.

1. `format_text` answers from a **process-wide normalization cache, bounded by total characters** (32 million, least recently used evicted). An entry maps an input to its normalized form, and every normalized output is also stored as its own normalization, because `mdformat` output is idempotent. An entry states a fact about its key string alone, so it can never become stale, and no per-parse scope is needed. This holds for every entry path, including direct `get_extent` calls. Access is guarded by a lock, since tool calls run in worker threads.
2. `consume_leading_lines`, the single hand-off step of the engine (feat-253), **no longer renders the rest**. Every caller cuts at a block boundary of a normalized text, and for such a cut the render changes exactly three things: it removes the common indentation (a list item's continuation), removes the leading blank lines, and ends the text with one newline. The rest is normalized by exactly these line operations and recorded in the cache as normalized. The line-count delta it reports is unchanged by construction: the operations never add, join or split a content line.
3. The precondition checks keep their meaning. A text that is not normalized still fails them, because its cache entry maps it to a different, normalized text.
4. Option C is not taken now. It will be decided on the post-B measurements, as an optional later phase of feat-286.

### Consequences

Measured on the frozen corpus with the feat-286 benchmark (CPU time, quiet machine): the total of medians fell from 79.8 s to about 14 s (5.7×), and the largest feature README from 20.5 s to 3.4 s. The full test suite fell from about 10 minutes to about 1.5 minutes.

All 50 model goldens (per-node `_path`/`_line`/`_value`, `model_dump`, rendered body) and all 8 error-message goldens are byte-identical. Every one of the 19,998 hand-offs in the corpus equals the render it replaces.

Parse time still grows slightly faster than linearly (2 to 3.3 times per doubling of modelled items), because `get_extent` tokenizes the whole remainder for every node. This is what option C would remove.

The cache holds at most 32 million characters of text, which is a few tens of MB.

The engine now relies on two properties of `mdformat` output: it is idempotent, and a block-boundary suffix of a normalized text is normalized after dedent and blank-line stripping. If an `mdformat` upgrade broke either property, the fast path would hand on a text a render would have changed. The goldens and the fast-path corpus test would then fail.

### Confirmation

`tests/test_parse_perf_golden.py` confirms the parse results stay byte-identical: model and error goldens recorded before the change. `tests/models/md/test_normalization_fast_path.py` checks the two properties on every hand-off and every render of each corpus document up to 60,000 bytes, plus the cache bound and eviction. The feat-286 benchmark confirms the target: total ≤ 16 s, largest feature README ≤ 4 s.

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

- 5.7× faster on the corpus with byte-identical results, from a change local to `models/md/_markdown.py`.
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

The measurements, scripts and goldens are in feat-286-md-parse-perf: the frozen corpus `tests/fixtures/parse-perf/`, the baseline (two runs, noise band ±2%), the root-cause analysis, the option experiments, and the post-fix measurement. The 32-million-character bound is sized for the largest document of this repository, which handed about 17 million characters through `format_text` in one uncached parse. Related: feat-253-md-line-offset (`consume_leading_lines` and the line-offset invariants this decision keeps).

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-02 16:24:45.000+01:00 - Created and accepted

Created from feat-286 Task 110.110. dfch chose option B (option C to be decided later), the target (corpus ≤ 16 s, largest feature README ≤ 4 s) and a DEC.
