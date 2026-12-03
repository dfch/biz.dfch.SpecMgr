---
classification: null
created: '2026-12-02T11:35:57.000+01:00'
id: feat-286-md-parse-perf
status: progress
type: feat
updated: '2026-12-03T07:16:53.000+01:00'
version: 1.0.0
---

# Feature: Markdown Parser Performance — Measure, Analyze, Fix

## Plan

### Overview

The generic `models/md` parser behind every whole-body specmgr document type (GitHub issue #286) is slow, and parse time grows faster than document size. On `dev` @ 29f731a7, `validate(type="feat", content=..., full=True)` takes 0.7 s for a 2.9 KB / 82-line feature README, 10 s for 38 KB / 303 lines, 27 s for 107 KB / 521 lines, and 126 s for the 279 KB / 837-line `feat-245-shard-docs` README. Every tool that runs a full parse is affected: `get_<d>`, cold `list_<d>`, `validate`, `update`/`edit`, `create_<d>`, and `specmgr lint`. This feature first builds a frozen, reproducible benchmark corpus and baseline (Exploration). It then finds the root cause and compares fix options (Analysis), and finally applies a fix that leaves parse results byte-identical (Fix).

### Requirements

- REQ-001: A frozen benchmark corpus exists under `tests/fixtures/parse-perf/`. It contains real documents from this repository for every whole-body type that has documents (smallest, median, p90 and largest per type, as far as the type has that many), plus, for types without repository documents (`uc`, `prb`, `rsk`, `vcr`, `set`), the packaged example and a synthetic series grown from it by 25, 50, 100 and 200 units (sized by unit count, not bytes; see Design Notes "Synthetic series"). The rules in Design Notes "Corpus rules" apply, so the fixtures never collide with real documents.
- REQ-002: A `MANIFEST.json` next to the fixtures records, per fixture: `type`, source path, source commit, `sha256`, bytes, lines, and both node counts (Design Notes "Node counts"). A pytest checks that every fixture still matches its recorded `sha256`, so the baseline cannot change silently.
- REQ-003: A benchmark script in this feature's `bin/` folder measures every fixture through the generic `validate(type, content, full=True)` tool (disk-free and id-free, input is text). It runs N times per fixture and reports median and minimum wall time, time per node, and the total. It writes a JSON result and a Markdown table that record the commit, Python version and CPU, and it can print a cProfile summary for selected fixtures.
- REQ-004: The baseline result (JSON + table) for the frozen corpus is recorded in this plan before any parser code changes.
- REQ-005: The root cause is documented with evidence (call counts, the complexity curve of time against nodes), and the fix options are compared against the feat-253 line-offset invariants (`consume_leading_lines`, correct error line numbers and child `_line` values). An architecture-level choice is recorded as a DEC.
- REQ-006: Before the fix, a correctness golden is recorded for every fixture: the public `model_dump` of the parsed model plus every node's private `_path`/`_line`/`_value`, plus the enriched error messages for a set of deliberately broken variants. After the fix, all of them are byte-identical.
- REQ-007: After the fix, the benchmark over the same frozen corpus shows the target speedup (set in Phase 110 from the measured data), and the full quality gate passes (`ruff format --check`, `ruff check`, `vulture`, the full `pytest` suite, the docs drift checks).

### Acceptance Criteria

- [x] ACC-001: `tests/fixtures/parse-perf/` covers every one of the 14 whole-body types. No fixture has a `.md` extension, no fixture carries a real document id, and the `specmgr lint` hook pattern, `list_<d>` and `find_related` select none of them.
- [x] ACC-002: The manifest hash test passes, and it fails when any fixture byte is changed (verified once by hand).
- [x] ACC-003: The baseline JSON + Markdown table are in this plan (Design Notes "Baseline") and are reproducible: two runs on the same machine differ by less than the noise band recorded with them.
- [x] ACC-004: The root-cause note names the hot call path and its call count per parse, and the complexity curve shows the growth order.
- [x] ACC-005: The correctness goldens (models + error messages) are byte-identical before and after the fix.
- [x] ACC-006: The post-fix benchmark meets the target recorded in Phase 110: total of CPU medians ≤ 16 s and `feat-l-1` ≤ 4 s (baseline 79.8 s and 20.5 s), and the full quality gate is green.

### Scope

#### Included

- The frozen corpus, its manifest, and the hash-guard test.
- The benchmark and probe scripts in `bin/`.
- The baseline, the root-cause analysis, the fix-option comparison (and a DEC if needed).
- The parser fix in `src/biz/dfch/specmgr/models/md/` (and any domain parser it touches), the correctness goldens, and the post-fix measurement.

#### Explicitly Out Of Scope

- Caching changes (`DocCache`, feat-107/feat-187): they hide parse cost and do not remove it. This feature makes a single parse fast.
- Startup warmup orchestration (issue #284).
- Running the benchmark in the pre-commit hook or the default CI test run: it is too slow and too noisy. Only the hash-guard and golden tests run there.

### Dependencies

#### Depends On

- GitHub issue #286 (this feature's issue).
- feat-253-md-line-offset: the line-offset invariants that any fix must keep.

#### Blocks

- None. Expected beneficiaries: `list_feat` cold scans (feat-187), `specmgr lint` sweeps, and the planned nightly full-corpus lint.

### Design Notes

#### Initial Probe (2026-12-02, dev @ 29f731a7, live documents — not the baseline)

Script: `bin/100-10-01-probe-parse-time.py`. Timings of `validate(type="feat", full=True)`:

| Bytes | Lines | Time |
| ---: | ---: | ---: |
| 2,965 | 82 | 0.7 s |
| 38,124 | 303 | 10.0 s |
| 106,797 | 521 | 27.3 s |
| 279,061 | 837 | 125.8 s |

A cProfile of the 279 KB document (205 s under the profiler) shows `models/md/_markdown.py::format_text`, which is a full mdformat parse plus render, called 1,554 times in one parse. That accounts for about 178 s, or 87%. The hot callers are `MarkdownStr.process_field`/`process_list_field` (via `MarkdownSection3WithComment.from_text`) and `MarkdownSection.get_extent`. `format_text`'s docstring names a `text == format_text(text)` precondition in `get_extent`/`from_text`. The working hypothesis: every nested `from_text`/`get_extent` call re-normalizes (or re-checks) the remaining text, so the total work is about O(blocks × text length), which is quadratic.

#### Synthetic series (2026-12-02)

The first plan sized the synthetic variants to about 40 KB. A scaling check showed that this is not practical. Adding N bullets to a list section of the packaged example gives these parse times:

| Added list items | `rsk` `## Tags` | `uc` `## Open Issues` |
| ---: | ---: | ---: |
| 25 | 0.9 s | 1.9 s |
| 50 | 2.0 s | 3.0 s |
| 100 | 7.4 s | 10.4 s |

Each doubling of the item count multiplies the time by about 2 to 4, which is roughly quadratic. At that rate a 40 KB list (about 1,400 items) would take around half an hour per parse. The synthetic variants are therefore a series of unit counts (25/50/100/200). The series also gives Phase 110 its growth curve directly. The generators (one per type, deterministic, and the results always parse) are:

- `uc`: tight bullets in `## Open Issues`
- `prb`: tight bullets in `## References`
- `rsk`: loose bullets in `## Tags`
- `vcr`: older `### <timestamp> - ...` entries at the end of `## Updates`, which tests sections instead of list items
- `set`: loose `REQ` items with a notes paragraph in `## Items`, using unique fake UUIDs

#### Corpus build observations (2026-12-02, single run at build time — not the baseline)

`bin/100-11-01-build-corpus.py` wrote 50 fixtures for all 14 types: 25 repository documents, 5 packaged examples and 20 synthetic variants. The times below come from the builder's one `parse_<d>` call per fixture. The first call (`req-s-1`, 4.7 s) also pays for the imports.

Synthetic series, parse time in seconds:

| Added units | `uc` (bullets) | `prb` (bullets in a free-text field) | `rsk` (loose bullets) | `vcr` (`###` sections) | `set` (bullets + notes) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 (example) | 1.6 | 0.2 | 0.1 | 1.5 | 0.8 |
| 25 | 2.2 | 0.4 | 0.3 | 2.3 | 3.6 |
| 50 | 2.6 | 0.3 | 0.7 | 9.6 | 4.5 |
| 100 | 4.7 | 0.6 | 2.1 | 19.0 | 23.8 |
| 200 | 15.5 | 1.3 | 7.0 | 82.5 | 71.7 |

Largest repository document per type, for comparison: `feat-l-1` 279 KB / 249 nodes 152.9 s, `feat-p90-1` 107 KB / 103 nodes 32.8 s, `feat-m-1` 38 KB / 115 nodes 9.5 s, `sysrs-l-1` 21 KB / 81 nodes 7.1 s, `qa-l-1` 54 KB / 225 nodes 5.6 s, `sop-l-1` 41 KB / 53 nodes 4.1 s, `dec-l-1` 34 KB / 31 nodes 1.0 s.

What this suggests (Phase 110 has to confirm it):

- Cost follows the number of **modelled** items, not the number of markdown blocks. `prb`'s `## References` is one free-text field: its `model_nodes` stays at 19 while 200 bullets are added, and its time grows about linearly (0.3 → 1.3 s). The `rsk`, `vcr` and `set` series add one model node per unit and grow by about 3 to 4 times per doubling, which is roughly quadratic.
- Text length also counts. `feat-p90-1` and `feat-m-1` have about the same number of blocks and nodes (411/103 vs. 419/115), but the first is 2.8 times larger and took 3.4 times as long. Cost therefore looks like modelled items × length of the remaining text. That fits the `format_text` re-normalization of the remaining text on every hand-off, seen in the initial probe.
- Bytes alone do not predict cost. `dec-l-1` (34 KB, 31 nodes) parses in 1.0 s, `vcr-n0200-1` (31 KB, 430 nodes) in 82.5 s.
- Single runs are noisy. `uc-n0100` took 10.4 s during the earlier scaling check, which ran in parallel with another parse process, and 4.7 s here. The baseline (Task 100.140) needs repeated runs on an otherwise idle machine.

#### Corpus rules

- Fixtures live in `tests/fixtures/parse-perf/` and are named `<type>-<size-class>-<n>.mdtxt`. The size class is `s`/`m`/`p90`/`l` for repository documents (a document picked twice keeps the larger label), `example` for a packaged example, and `nNNNN` for a synthetic variant with NNNN added units. The `.mdtxt` extension keeps them out of every `*.md` glob, the lint hook pattern, and the document scans.
- The frontmatter `id` is replaced with a sentinel. Whole-body types get a fixed fake UUID of the form `00000000-0000-4000-8286-<12-hex counter>`. Feature fixtures get `feat-0-perf-<size-class>-<n>`. Searching for a real id therefore never finds a fixture. The rest of the content stays verbatim so the parsing cost stays realistic. Cross-references in the body stay unchanged; they are text to the parser.
- Fixtures are immutable once recorded. A new measurement point is a new fixture with a new manifest entry, never an edit to an existing one. The manifest's `source path` + `source commit` give provenance.
- The fixtures are referenced only from `tests/` and from this feature's `bin/` scripts. No file under `src/`, `tests/` or `AGENTS.md` cites anything in this feature folder.

#### Node counts

Two counts per fixture, because cost could follow either one:

- `md_tokens`: the number of markdown-it block tokens in the frontmatter-stripped body (`MarkdownIt().parse(body)`, using the same options as `format_text`).
- `model_nodes`: the number of `models/md` instances in the parsed model tree (sections, list items, paragraphs, code blocks, comments, block quotes), counted by walking the pydantic model.

#### Script naming (`bin/`)

Scripts in this feature's `bin/` folder are named `PPP-TT-NN-slug.ext`: `PPP` is the phase number, `TT` is the task's `MMM` divided by 10 (Task 100.100 → `10`, Task 100.110 → `11`), and `NN` is a two-digit sequence within that task. Example: `100-10-01-probe-parse-time.py` belongs to Task 100.100. Scripts run from the repository root with `uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/<script>`.

#### Measurement method (`bin/100-13-01-bench-parse.py`)

- Every selected fixture is validated with `validate(type, content, full=True)`, smallest first. The corpus is checked against the manifest's sha256 values first, and the script refuses to run on a changed corpus.
- One warm-up call (imports, lazy tables) runs before any timed call.
- Each fixture runs `--repeats` times (default 3). If its first run takes longer than `--repeat-cap` seconds (default 30), it is not repeated, so one run over the whole corpus stays at roughly 15 to 20 minutes.
- **Primary metric: process CPU time** (`time.process_time`), median and minimum per fixture. Wall time (`time.perf_counter`) is recorded too. Reason: single wall-time runs varied by a factor of two under CPU contention (Design Notes "Corpus build observations"), and the development machine is often shared, with load averages of 13 to 25 on 24 logical CPUs during this phase. CPU time hardly depends on other processes competing for cores. It still depends on CPU frequency and cache effects, which the two baseline runs measure as the noise band.
- Each result records the commit, whether `src/` was dirty, the Python version, platform, CPU model and count, and the 1-minute load average at start and end. It is written as `results/<label>.json` plus `results/<label>.md`, and an existing label is never overwritten.
- `--only` selects fixtures by name pattern. `--profile` prints a cProfile summary of the named fixtures after the timed runs; profiled runs are never part of the timings.

#### Baseline (Task 100.140, 2026-12-02, commit 88e338c5)

There were two full runs, `results/baseline-1.{json,md}` and `results/baseline-2.{json,md}`: 50 fixtures, 3 repeats each, none capped. The machine was quiet (1-minute load 3.0 → 1.6, CPU time equal to wall time) on an Intel Core Ultra 9 285HX with 24 logical CPUs, Python 3.13.13. The sum of the CPU medians is **79.81 s and 79.90 s**.

**Noise band: ±2%.** Per-fixture CPU medians differ between the two runs by 0.4% at the median and 1.7% at most. Within one run, a single repeat can be off by up to 51%, which is why comparisons use the median.

Synthetic series, CPU median in seconds (mean of the two runs):

| Added units | `uc` | `prb` (free-text field) | `rsk` | `vcr` (sections) | `set` |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 (example) | 0.46 | 0.10 | 0.06 | 0.13 | 0.03 |
| 25 | 0.62 | 0.15 | 0.20 | 0.40 | 0.29 |
| 50 | 0.92 | 0.21 | 0.44 | 0.86 | 0.75 |
| 100 | 2.08 | 0.34 | 1.20 | 2.47 | 2.41 |
| 200 | 6.85 | 0.74 | 4.15 | 8.25 | 8.59 |

Each doubling of the modelled items multiplies the time by more and more: `rsk` by 2.2, then 2.7, then 3.5; `set` by 2.6, 3.2, 3.6. The growth is heading towards quadratic. `prb`, whose bullets are one free-text field, grows by only about 1.4 to 2.2 times per doubling.

Largest repository document per type: `feat-l-1` 279 KB / 249 nodes **20.46 s**; `feat-p90-1` 107 KB / 103 nodes 4.32 s; `qa-l-1` 54 KB / 225 nodes 3.32 s; `sop-l-1` 41 KB / 53 nodes 2.41 s; `feat-m-1` 38 KB / 115 nodes 1.69 s; `sysrs-l-1` 21 KB / 81 nodes 0.87 s; `dec-l-1` 34 KB / 31 nodes 0.63 s; `tsk-l-1` 13 KB / 36 nodes 0.35 s; `txt-l-1` 13 KB / 8 nodes 0.09 s.

**Correction to the earlier numbers.** The initial probe (126 s for the 279 KB README) and the corpus-build timings (152.9 s for the same document, 82.5 s for `vcr-n0200-1`) were measured as wall time on a heavily loaded machine. Other sessions pushed the load average to 13 to 25 on 24 CPUs. Those numbers are 5 to 10 times too high in absolute terms. On a quiet machine the same parses take 20.5 s and 8.3 s. Only their ratios (the growth shape) still hold, and every later comparison uses this baseline.

#### Analysis: root cause (Task 110.100, commit 7be1d54f)

Script: `bin/110-10-01-count-calls.py`, result `results/calls-baseline.{json,md}`. It runs one profiled `validate(full=True)` per fixture after a warm-up call. A wrapper on `mdformat.text`, which is called only from `models/md/_markdown.format_text`, sums the characters it is handed. The **re-normalization factor** is that sum divided by the document size.

**The working hypothesis is confirmed.**

- **`mdformat` dominates.** Time inside `mdformat.text` is 77–91% of every parse, for every type and size.
- **Every node re-formats the remaining text.** There are about 4.5 `mdformat.text` calls per model node (`rsk-n0200-1`: 1,104 calls for 226 nodes; `feat-l-1`: 1,554 for 249). Each call receives the whole not-yet-consumed remainder, so the re-normalization factor grows linearly with the node count: `rsk` 30, 49, 93, 188 for 51, 76, 126, 226 nodes; `set` 36, 61, 111, 211; `vcr` 42, 65, 114, 213. Even the smallest documents are re-formatted 6 to 20 times (`req` about 10, `txt-l-1` 6). Total work is therefore O(nodes × document length), which is quadratic in practice.
- **The characters re-formatted are what predicts cost.** CPU time correlates with them at R² 0.962 (0.951 log-log), much better than with bytes (0.731), block tokens (0.790), model nodes (0.478) or call count (0.517). A fit through the origin gives about 1.27 µs per character handed to `mdformat`. It predicts 22.0 s for `feat-l-1` (actual 20.5 s; 17.3 million characters, 62 times the document) and 8.32 s for `vcr-n0200-1` (actual 8.25 s). Documents with many tiny units add per-call overhead on top (`rsk-n0200-1`: 1.33 s predicted, 4.15 s actual).
- **The call sites, per node,** from reading `models/md/markdown_str.py`, `markdown_section.py` and `_markdown.py`:
  1. `get_extent(remaining)` asserts the precondition `text == format_text(text)` (a full render of the remainder) and then tokenizes the whole remainder again (`parse(text)`) just to find where this one node ends.
  2. `process_field`/`process_list_field` format the node's own slice (`format_text("\n".join(lines[:extent]))`).
  3. `from_text(slice)` repeats the precondition check on that slice.
  4. `consume_leading_lines(remaining, extent)` re-formats the whole rest to hand it on.

  Items 1 and 4 cost O(remaining length) per node, which makes the total quadratic. `MarkdownIt.parse` is called about 1.5 times per `mdformat` call (mdformat's own parse plus `get_extent`'s), so a fix that removes only the `mdformat` renders would still leave an O(nodes × length) tokenizing cost.
- **Upper bound.** If the body were normalized and tokenized once, `mdformat` time would fall from about 84% of the parse to roughly one document's worth. For `feat-l-1` that is about 20 s → about 3 s or less; for the 200-unit synthetic documents, well over 10 times faster.

#### Fix options (Task 110.110, measured; decision pending)

**What the internal renders change** (`bin/110-11-01-noop-renders.py`). Of 23,364 non-root `mdformat` renders over the whole corpus:

| What the render does | Calls | Share |
| --- | ---: | ---: |
| Nothing: output equals input (mostly the `text == format_text(text)` preconditions) | 16,095 | 68.9% |
| Removes leading blank lines (the `consume_leading_lines` hand-off) | 6,814 | 29.2% |
| Dedents a list item's indented continuation, then strips | 410 | 1.8% |
| Renumbers a single ordered-list item cut out of a list of 10 or more (`01.` → `1.`; only `uc` main scenarios) | 45 | 0.2% |

The one root render per parse, which normalizes the user's input, is not counted.

**Option A: memoize `mdformat`** (`bin/110-11-02-memo-experiment.py`, runtime patch, no `src/` change). A string that `mdformat` produced earlier in the same parse is returned unchanged, so every precondition check becomes a lookup. Idempotence was verified on every hit. Repeated inputs are cached.
- Result: **~2.0×** (10 heaviest fixtures: 59.1 s → 29.9 s; `feat-l-1` 20.5 s → 9.3 s). All model goldens unchanged.
- Still O(nodes × length), because the rest of the text is re-rendered at every hand-off.

**Option B: A plus a cheap hand-off** (`bin/110-11-03-strip-rest-experiment.py`, runtime patch). `consume_leading_lines` hands on the rest without rendering it: the remaining lines, dedented, with leading blank lines removed and one final newline. The rest is registered as normalized, and each node's own slice is still rendered, so the dedent and renumbering cases stay exact.
- Verification: all **19,998** hand-offs over the corpus equal a real render (0 mismatches).
- Result: **5.7×** for the whole corpus (79.7 s → 13.9 s; `feat-l-1` 20.5 s → 3.4 s; the 200-unit synthetic documents 6 to 7 times faster). **All 50 model goldens and all 8 error goldens are byte-identical.**
- Still slightly quadratic. Per doubling, `rsk` grows by 1.9, 2.4, 3.3 (0.038 → 0.072 → 0.172 → 0.566 s), because `get_extent` still tokenizes the whole remainder (`parse(text)`) for every node.
- Open design points for a real implementation:
  - The memo must be scoped to one parse (for example a `contextvars` scope opened by the root `from_text`), never process-global: a long-running MCP server would otherwise keep every rendered text alive.
  - The precondition checks stay as they are, but are answered from that per-parse registry.
  - The cheap hand-off relies on one property of mdformat output: a line suffix of a normalized text that starts at a block boundary is itself normalized after dedent and strip. A top-level rest is never indented, because mdformat fences code blocks. The corpus confirms this, and a verify mode in the tests would keep checking it.

**Option C: tokenize once (structural).** Normalize the body once, tokenize it once, and let `get_extent` and `from_text` work on token and line ranges of that one stream instead of on re-sliced text. This removes the remaining quadratic tokenizing, so parsing becomes linear. A cheaper intermediate step would limit `get_extent`'s tokenizing to a candidate prefix: a section ends at the next column-0 heading of the same or a higher level outside a code fence.
- Expected: linear growth, roughly another 2 to 3 times on the largest documents beyond B. Not measured: it cannot be patched in at runtime.
- Cost: a rewrite of the `models/md` engine core (`MarkdownStr`, `MarkdownSection`, list item, paragraph, block quote). Highest risk to the feat-253 line-offset invariants. The goldens are the safety net.

**Recommendation (for the decision):**
1. **Implement B in Phase 120.** It removes about 83% of the parse time, keeps every result byte-identical on the corpus, and stays local to `_markdown.py`/`consume_leading_lines` plus a per-parse normalized-text registry.
2. **Treat C as an optional later phase,** decided on the post-B measurements. It is only needed if documents grow far beyond today's largest (279 KB).
3. **Proposed target for ACC-006:** total of CPU medians ≤ 16 s (at least 5 times faster than the 79.8 s baseline), and `feat-l-1` ≤ 4 s, measured with the same benchmark on a quiet machine.
4. A DEC is needed if the precondition checks change meaning, for example by checking only at the root. B as measured keeps them.

#### Decision and implementation (Tasks 110.110, 120.100)

**Decision (2026-12-02, dfch):** option B now, option C to be decided later (Phase 125); target corpus ≤ 16 s and `feat-l-1` ≤ 4 s; recorded in DEC 3c744957-494c-4afe-8490-f28c867357d7.

**Implementation** (only `src/biz/dfch/specmgr/models/md/_markdown.py`):

- **Cache.** `format_text` answers from a process-wide normalization cache, bounded by total characters (`_NORMALIZATION_CACHE_MAX_CHARS` = 32 million, least recently used evicted, lock-guarded). Every normalized output is also stored as its own normalization.
- **Why no per-parse scope.** The experiment's design point was a per-parse registry. It was replaced because there are about 13 `from_text`/`get_extent` entry points, so opening a scope in each would be fragile. "String s is normalized" is a fact about the string alone, so a cache of it can never go stale. A size bound gives the same benefit for every entry path, with bounded memory.
- **Hand-off.** `consume_leading_lines` normalizes the rest by dedent, removing leading blank lines and adding one final newline, with no render. It records that rest as normalized.

**Verification:**

- `tests/models/md/test_normalization_fast_path.py` covers the cache (bound, eviction, a non-normalized text still fails the precondition), the hand-off (dedent, no render, rest recorded), and, for the 48 corpus fixtures up to 60,000 bytes, every hand-off equal to an uncached render and every render idempotent.
- All 50 model goldens and 8 error goldens are byte-identical.
- The full suite passes: 6,369 passed, 18 skipped, in 97 s. It took about 10 minutes before the fix.
- `AGENTS.md` has a feat-286 paragraph after the feat-253 one.

#### Post-fix measurement (Task 120.110, commit 186adffc)

There were two runs, `results/fix-b-1.{json,md}` and `results/fix-b-2.{json,md}`: the same 50 fixtures, 3 repeats each, on a quiet machine (load 5.2 → 2.7). Each timed run starts from an empty normalization cache, so it measures a cold parse comparable with the baseline. The benchmark script clears the cache when the parser has one.

**ACC-006 met:**

| | Baseline | After fix | Speedup | Target |
| --- | ---: | ---: | ---: | ---: |
| Total of CPU medians | 79.68 s | **14.04 s** (14.04 and 14.03) | **5.7×** | ≤ 16 s |
| `feat-l-1` (279 KB) | 20.46 s | **3.52 s** (3.52 and 3.51) | 5.8× | ≤ 4 s |

- **Every fixture is faster:** at least 2.5× (`txt-l-1`, whose body is mostly opaque text), at most 7.5× (`uc-n0200-1`), 4.4× at the median.
- **Largest documents per type:** `feat-p90-1` 4.32 → 0.93 s, `qa-l-1` 3.32 → 0.76 s, `sop-l-1` 2.41 → 0.43 s, `feat-m-1` 1.69 → 0.38 s, `sysrs-l-1` 0.87 → 0.17 s, `dec-l-1` 0.63 → 0.15 s.
- **The two post-fix runs differ by at most 1.4%** (median 0.5%), within the ±2% noise band.
- **Growth:** the synthetic series, before → after in seconds:

| Units | `uc` | `prb` | `rsk` | `vcr` | `set` |
| ---: | ---: | ---: | ---: | ---: | ---: |
| example | 0.46 → 0.124 | 0.10 → 0.024 | 0.06 → 0.014 | 0.13 → 0.037 | 0.03 → 0.012 |
| 25 | 0.62 → 0.154 | 0.15 → 0.035 | 0.20 → 0.038 | 0.40 → 0.091 | 0.29 → 0.066 |
| 50 | 0.92 → 0.203 | 0.21 → 0.047 | 0.44 → 0.072 | 0.86 → 0.172 | 0.75 → 0.149 |
| 100 | 2.08 → 0.349 | 0.34 → 0.073 | 1.20 → 0.174 | 2.47 → 0.419 | 2.41 → 0.402 |
| 200 | 6.85 → 0.917 | 0.74 → 0.132 | 4.15 → 0.574 | 8.25 → 1.323 | 8.59 → 1.322 |

  Per doubling, the modelled series now grow by about 1.9 to 3.3 times (`rsk`) and 2.3 to 3.3 times (`vcr`, `set`). Growth is still slightly faster than linear, as the option B experiment predicted. This remainder is the per-node tokenizing in `get_extent` that option C would remove (Task 125.100).
- **Slowest fixtures after the fix:** `feat-l-1` 3.52 s, `vcr-n0200-1` 1.32 s, `set-n0200-1` 1.32 s, `feat-p90-1` 0.93 s, `uc-n0200-1` 0.92 s.

#### Traceability (Task 130.100)

- **ACC-001**: `tests/test_parse_perf_corpus.py` covers it: all 14 types present, every file `.mdtxt`, every frontmatter `id` a sentinel, and the `specmgr-lint` hook pattern matches no corpus path. The listing and similarity tools scan only `docs/<type>/<lang>/` and `.specmgr/feat/*/README.md`, so the corpus is out of their reach by directory layout.
- **ACC-002**: the same test pins every fixture's sha256, byte count and line count. The manual check is in the Task 100.120 update: one changed byte failed the test.
- **ACC-003**: Design Notes "Baseline". Two runs, 79.81 s and 79.90 s, noise band ±2%. The post-fix runs agree within 1.4%.
- **ACC-004**: Design Notes "Analysis: root cause". The hot path is `format_text` re-rendering the remainder, about 4.5 renders per model node, 1,554 per parse for `feat-l-1`. The growth order is O(nodes × length); characters rendered explain 96% of the CPU time.
- **ACC-005**: `tests/test_parse_perf_golden.py`. All 50 model goldens and 8 error goldens were recorded at 7be1d54f, before the fix, and are byte-identical after it (186adffc and later, also in every pre-commit run).
- **ACC-006**: Design Notes "Post-fix measurement". Total 14.04 s (target ≤ 16 s), `feat-l-1` 3.52 s (target ≤ 4 s).
- **Quality gate (Task 130.100, at 5642072b):**
  - `ruff format --check`, `ruff check` and `vulture` are clean.
  - The `specmgr docs`/`mcp-docs` drift check is clean.
  - pylint (advisory) rates the changed modules 10.00/10.
  - The full suite passes in every pre-commit run (6,369 passed, 18 skipped at 186adffc).

#### Review findings (2026-12-03)

`feat-reviewer` review of `491b051d..df7f01f4`. The full report was relayed in the session; summary:

- **E1:** `textwrap.dedent` empties whitespace-only lines, which `mdformat` keeps inside fenced code blocks and HTML comments, so results are not byte-identical for such input. The corpus has no such line.
- **G1:** too few edge-case tests for the hand-off.
- **G2:** the unverified render-free rest is served by the public `format_text`.
- **G3:** no thread-safety or oversize-entry tests.
- **D1:** `feat-l-1` was measured at 3.52 s, not 3.4 s.
- **D2:** the baseline totals quoted are wall time; the CPU totals are 79.75 s and 79.62 s.
- **D3:** "exactly two/three things" wording.
- **D4:** the memory understated (2 bytes per character for non-ASCII text).
- **D5:** stale sibling docstrings.
- **D6:** stale Current Status, "14 types", the golden runtime, the number of line-numbered error messages.
- **S1:** duplicate cache copies.
- **S2:** private resets duplicated.
- **S3:** a no-op patch, and failure messages cut short by `validate`.
- **I1:** the cache size is unmeasured.
- **I2:** an opt-in verify mode.
- **I3:** an error mutation in a list continuation.
- **P1 to P7:** positives.

Every finding is handled in Phase 127. Quality comes before speed: a correction may cost time, but never byte-identical results.

#### Correctness goldens (Task 110.120)

`tests/test_parse_perf_golden.py` plus `tests/fixtures/parse-perf-golden/`, about 0.9 MB, recorded with `bin/110-12-01-record-goldens.py` at 7be1d54f with a clean `src/`.

- **Model goldens**, one file per fixture. Each node of the parsed tree, in depth-first field order, is one compact line `[cls, path, line, value_len, value_sha256]`, which covers every `models/md` node's private `_path`/`_line`/`_value`. The file also holds the sha256 of the public `model_dump` and of the rendered body.
- **Error golden** (`errors.json`): the full parse-error message of 8 deterministic mutations of frozen fixtures:
  - a renamed late `## Progress` in `feat`
  - a soft-wrapped `REQ-` item
  - raw HTML before `## Source` in `rsk`
  - `## Tags` demoted to H3
  - a duplicate `set` item
  - a `vcr` update entry out of newest-first order
  - a broken `qa` question number
  - a renamed `## Extensions` in `uc`

  Six of the messages carry document-relative line numbers (lines 22, 46, 48, 110, 152) or field paths. The messages come from the model-level `parse_<d>`, not from `validate`, whose 300-character cap could cut them off.
- **Runtime.** One generated test method per fixture, so `pytest -n auto` spreads them. The test takes about 52 to 58 s wall today, bounded by `feat-l-1`, and gets faster with the fix.
- **Re-recording rules.** The goldens describe the committed parser at 7be1d54f. They are re-recorded only by a deliberate, recorded decision, never to make a failing test pass. The recorder refuses to run when `src/` is dirty.

### Related Decisions

- DEC 3c744957-494c-4afe-8490-f28c867357d7: Skip redundant mdformat renders in the models/md parser: cache normalizations, hand on rests without re-rendering (accepted 2026-12-02; option B, option C deferred).

### Task List

#### Phase 100: Exploration — Frozen Corpus and Baseline

- [x] Task 100.100: Run the initial probe (`bin/100-10-01-probe-parse-time.py`) on live feature READMEs of four sizes, plus a cProfile of the largest, and record the result in Design Notes "Initial Probe".
- [x] Task 100.110: Write the corpus builder (`bin/100-11-01-build-corpus.py`). It selects fixtures per the corpus rules (REQ-001), rewrites ids to sentinels, writes the `.mdtxt` files, computes both node counts, and writes `MANIFEST.json` (REQ-002). Build the corpus once and commit it.
- [x] Task 100.120: Add the manifest hash-guard test under `tests/` (REQ-002, ACC-002), and confirm that no lint, list or similarity scan selects a fixture (ACC-001).
- [x] Task 100.130: Write the benchmark script (`bin/100-13-01-bench-parse.py`) per REQ-003: repeats, median and minimum, time per node, JSON + Markdown output, environment metadata, optional cProfile.
- [x] Task 100.140: Run the benchmark twice on the frozen corpus, record the baseline and the noise band in Design Notes "Baseline" (REQ-004, ACC-003), and keep the JSON in this feature folder.

#### Phase 110: Analysis

- [x] Task 110.100: Confirm or reject the working hypothesis: count `format_text` and `get_extent` calls per parse for every fixture, plot time against `md_tokens`/`model_nodes`, and record the growth order and the hot path (ACC-004).
- [x] Task 110.110: (Decided 2026-12-02: option B now, option C later; target corpus ≤ 16 s and `feat-l-1` ≤ 4 s; recorded in DEC 3c744957.) Compare fix options (for example: normalize once and pass line offsets down; make the precondition checks cheap or debug-only; memoize `format_text` by content; tokenize once and slice the token stream) against the feat-253 invariants, and set the target speedup. Record the choice in Decisions Made, or in a DEC if it changes the engine contract (REQ-005).
- [x] Task 110.120: Record the correctness goldens for every fixture, plus the error messages for a set of broken variants, as a test under `tests/` (REQ-006). `model_dump_json()` alone is not enough: it leaves out the private attributes `_value`, `_path` and `_line`, and `_line` and `_path` are exactly the feat-253 line references a fix could break. The golden therefore walks the model tree and records each `models/md` node's class, `_path`, `_line` and `_value` next to the public `model_dump`.

#### Phase 120: Fix

- [x] Task 120.100: Implement the chosen fix in `models/md` (and in any affected domain parser), keeping the goldens byte-identical (ACC-005).
- [x] Task 120.110: Rerun the benchmark on the frozen corpus, record before and after in Design Notes, and check the target speedup (ACC-006).

#### Phase 125: Option C Decision (optional)

- [x] Task 125.100: (Decided 2026-12-02 by dfch: leave it. Option C is not pursued and no follow-up issue is opened; option B meets the target, and the slowest document now parses in 3.5 s.) Using the post-B measurements of Task 120.110, decide whether option C (normalize and tokenize once, linear parse time) is worth a follow-up. If it is, plan it as its own phases or as a follow-up issue; if not, record why it is not needed.

#### Phase 127: Review Corrections

- [ ] Task 127.100: E1 + D3 (review findings, Design Notes "Review findings (2026-12-03)"). Replace `textwrap.dedent` in `consume_leading_lines` with a dedent that computes the common margin over the non-blank lines and removes at most that many leading characters from every line, so whitespace-only lines in fenced code blocks and HTML comments stay as `mdformat` keeps them; skip the dedent when the margin is 0; correct the "what the render changes" wording in `_markdown.py`, the DEC and AGENTS.md.
- [ ] Task 127.110: G1 + I3. Add a table-driven test comparing the render-free hand-off with an uncached `mdformat` render for every edge case (whitespace-only lines in a fence and in an HTML comment, at top level and in a list continuation; fenced code in a list continuation; a nested list in a continuation; an ordered list cut mid-list, including zero-padded lists of 10 or more items; list items with marker width 3 and 4; a block quote; an empty or whitespace-only rest; `count` at and past the end); add one error-golden mutation inside a dedented list-item notes paragraph as a new, deliberately recorded `errors.json` entry, with every existing entry byte-identical.
- [ ] Task 127.120: G2. Keep engine-asserted facts out of `format_text`'s public result: the render-free rest goes into a separate, bounded "known normalized" set that only the precondition checks consult (a helper such as `is_normalized(text)`), and `format_text` returns only computed renders, so the `mdformat` MCP tool and CLI, `check_translation_drift` and the other `format_text` users never get an unverified text back.
- [ ] Task 127.130: G3, S1, S2, S3. Add tests for the oversize-entry guard and a multi-threaded format/evict stress test checking the character accounting (G3); store the input itself as its value when the render equals it, so no duplicate copy is kept (S1); add a `clear_normalization_cache()` helper and use it in the tests and the benchmark instead of their private resets (S2); drop the no-op `_markdown` patch and check the corpus through the model-level `parse_<d>`, so failure messages are complete (S3).
- [ ] Task 127.140: I1, measured rather than assumed. Benchmark the corpus (benchmark script, two runs each, CPU time, quiet machine) and measure memory (retained cache characters and bytes, peak and retained `tracemalloc`, process RSS after a full-corpus parse) for cache bounds of 1, 2, 4, 8, 16 and 32 million characters and for clearing at the end of every root `from_text` call; every variant must keep all goldens byte-identical; choose the smallest memory footprint whose speed is within the ±2% noise band of the best variant; record the table and the choice.
- [ ] Task 127.150: I2. Add an opt-in verify mode (a module-level switch, no environment variable): when it is on, every render-free rest is also rendered and must equal it, else an `AssertionError`; the tests switch it on, and Phase 128 uses it.
- [ ] Task 127.160: D1, D2, D4, D5, D6. Correct the numbers and wording in the plan, the DEC, AGENTS.md, CHANGELOG.md and the docstrings: `feat-l-1` 3.5 s; the baseline CPU totals 79.75 s and 79.62 s; the real memory figures (2 bytes per character for non-ASCII text, the per-parse fill after the fix); the sibling docstrings that still describe a re-render; Current Status, the ACC-001 type wording ("every markdown whole-body type", no cardinal count), the golden test's runtime, and the number of error messages with line numbers.
- [ ] Task 127.170: Phase-end gate. All model and error goldens byte-identical, except the one deliberately added error entry; `ruff format --check`, `ruff check`, `vulture` and the full test suite green; pylint 10/10 on the changed modules; `specmgr docs` drift clean; two benchmark runs at the final commit, recorded as `results/fix-b2-*`, still meeting ACC-006; the plan updated.

#### Phase 128: Full-Repository Verification

- [ ] Task 128.100: Write `bin/128-10-01-verify-all-docs.py`. It parses every specmgr document of this repository (every feature README and every document under `docs/<type>/<lang>/`, all languages) twice, in separate processes: with the pre-fix engine from a temporary checkout of `491b051d`, and with the new engine with the Task 127.150 verify mode on. For each document it records the per-node record (`_path`, `_line`, `_value` sha256, plus the `model_dump` and rendered-body sha256), or the full parse error message for a broken document, and the parse CPU time; then it compares both sides byte for byte.
- [ ] Task 128.110: Run it and record the results per type: the number of documents, identical parses, identical errors, differences (each investigated and fixed, with a regression test), verify-mode failures, and the old vs. new total CPU time for the whole repository.

#### Phase 130: Verify and Close

- [x] Task 130.100: Sync the docs (`specmgr docs`, `AGENTS.md` if the engine contract changed) and run the full quality gate.
- [ ] Task 130.110: (2026-12-02: traceability recorded, status moved to `review`, PR opened. Moving to `done` happens after the merge, per the post-merge bookkeeping SOP 1e6d965c.) Record the traceability list for ACC-001 to ACC-006, refresh Current Status, and move the status through the FSM to done.

## Progress

### Current Status

**As of 2026-12-02**: Planning. Issue #286 opened, worktree `feat-286-md-parse-perf` created from `dev` @ 29f731a7. Tasks 100.100 (initial probe), 100.110 (frozen corpus: 50 fixtures, all 14 types, `MANIFEST.json`) and 100.120 (hash-guard test `tests/test_parse_perf_corpus.py`) are done. Task 100.130 (benchmark script, CPU time as the primary metric) and Task 100.140 (two baseline runs: 79.8 s total, noise band ±2%) are done, so **Phase 100 is complete**. Phase 110: Task 110.100 (root cause confirmed: repeated `mdformat` re-normalization of the remaining text, O(nodes × length), 77–91% of every parse) and Task 110.120 (correctness goldens) are done. Task 110.110 is decided: option B now, option C later (Phase 125), target corpus ≤ 16 s and `feat-l-1` ≤ 4 s, DEC 3c744957. Task 120.100 (implementation in `models/md/_markdown.py`) is done: goldens byte-identical, full suite green in 97 s. Task 120.110 is done: **ACC-006 met**, total 79.7 s → 14.0 s (5.7×) and `feat-l-1` 20.5 s → 3.5 s, every fixture faster. Task 130.100 (quality gate and traceability) is done, and ACC-001 to ACC-006 are all met. Task 125.100 is decided: option C is left (dfch). PR #287 is open. The `feat-reviewer` review of 2026-12-03 found one error (E1: whitespace-only lines in fences and comments are emptied by the render-free hand-off) plus gaps, discrepancies, smells and improvements, so the status went back to `progress`. Phase 127 corrects every finding, and Phase 128 verifies the new engine against the pre-fix engine on every specmgr document in the repository.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-03 07:16:53.000+01:00 - Review findings; Phases 127 and 128 added; status → progress

The `feat-reviewer` review found E1: the render-free hand-off empties whitespace-only lines inside fenced code blocks and HTML comments, which `mdformat` keeps. That breaks the byte-identical claim for such input, which the corpus does not contain. It also found G1–G3, D1–D6, S1–S3 and I1–I3. dfch decided to fix every finding (Phase 127, delegated). I1 is measured, not assumed: quality before time, real numbers. Afterwards, the new engine is verified against the pre-fix engine on every specmgr document in the repository (Phase 128). The status went back from `review` to `progress`.

#### 2026-12-02 17:06:48.000+01:00 - Task 125.100 decided; status → review; PR

dfch decided to leave option C: it is not pursued and no follow-up issue is opened. The status moved from `progress` to `review`. The branch is merged with the latest `dev`, pushed, and opened as a PR against `dev`. The merge brought in feat-275's `svg` type as the 15th whole-body domain. `svg` is read as XML, not by the `models/md` engine, so it is outside this feature's scope: `tests/test_parse_perf_corpus.py` now requires every whole-body type except `svg`, and the DEC and CHANGELOG say "every markdown type". The only merge conflict was the generated `docs/GENERATED.md`, which was regenerated. Moving to `done` follows the merge, per SOP 1e6d965c.

#### 2026-12-02 16:47:21.000+01:00 - Task 130.100 done: quality gate green; ACC-001 to ACC-006 met

ruff, vulture and the docs drift check are clean, pylint rates the changed modules 10.00/10, and the full suite is green in every pre-commit run. The traceability list is in Design Notes "Traceability". Waiting for dfch on Task 125.100 (option C) and on closing and shipping (Task 130.110).

#### 2026-12-02 16:37:22.000+01:00 - Task 120.110 done: ACC-006 met (5.7×); status → progress

Two post-fix benchmark runs at 186adffc, each timed run starting from an empty normalization cache. The total of CPU medians fell from 79.68 s to 14.04 s (5.7×, target ≤ 16 s), and `feat-l-1` from 20.46 s to 3.52 s (target ≤ 4 s). Every fixture is faster (2.5× to 7.5×, median 4.4×), and the run-to-run difference is at most 1.4%. Growth is still slightly faster than linear (about 2 to 3.3 times per doubling), which is the input for the option C decision (Task 125.100). The feature status moved from `planning` to `progress`.

#### 2026-12-02 16:25:55.000+01:00 - Decision taken; Task 120.100 done: option B implemented

dfch decided: option B now, option C to be decided later (new Phase 125); target corpus ≤ 16 s and `feat-l-1` ≤ 4 s; a DEC. DEC 3c744957-494c-4afe-8490-f28c867357d7 is written and accepted.

Option B is implemented in `models/md/_markdown.py`:
- a process-wide normalization cache bounded by total characters, chosen instead of a per-parse scope (Design Notes "Decision and implementation")
- a render-free `consume_leading_lines`

All 50 model goldens and 8 error goldens are byte-identical. The new `tests/models/md/test_normalization_fast_path.py` checks the fast path's two `mdformat` properties on 48 corpus fixtures. The full suite passes in 97 s instead of about 10 minutes. `AGENTS.md` has a feat-286 paragraph.

#### 2026-12-02 16:04:30.000+01:00 - Task 110.110: fix options measured; decision pending

The three fix options were tried as runtime patches against the frozen corpus and the goldens, with no `src/` change.
- 99.8% of the internal `mdformat` renders change nothing, or only strip or dedent their input.
- Option A (memoize `mdformat`): 2.0×.
- Option B (A plus a hand-off without re-rendering): 5.7× for the corpus (79.7 s → 13.9 s; `feat-l-1` 20.5 s → 3.4 s). All 19,998 hand-offs equal a real render, and all 50 model goldens and 8 error goldens are byte-identical. B still grows slightly quadratically, because `get_extent` tokenizes the remainder for every node.
- Option C (tokenize once): linear, but a rewrite of the engine core.

Recommendation: B in Phase 120, C optional later. Proposed target: corpus ≤ 16 s, `feat-l-1` ≤ 4 s. **Stopped here for the decision** (option, target, and whether a DEC is needed).

#### 2026-12-02 15:24:32.000+01:00 - Tasks 110.100 and 110.120 done: root cause confirmed; goldens recorded

The call counts confirm the hypothesis. Each model node triggers about 4.5 `mdformat` renders of the not-yet-consumed remainder, so the characters re-formatted per parse grow with nodes × length. They are 6 to 213 times the document size, and they explain 96% of the CPU-time variance at about 1.27 µs per character. `mdformat` is 77–91% of every parse. The four call sites are listed in Design Notes "Analysis: root cause". The correctness goldens are recorded before any fix: per-node `_path`/`_line`/`_value` for all 50 fixtures, plus 8 error-message mutations. Task 110.120 was done before 110.110, so the comparison of fix options can already be checked against the goldens.

#### 2026-12-02 15:16:01.000+01:00 - Task 100.140 done: baseline recorded; Phase 100 complete

Two full benchmark runs at 88e338c5 on a quiet machine: sums of CPU medians 79.81 s and 79.90 s, noise band ±2%. The largest feature README takes 20.5 s and the 200-unit synthetic documents 4 to 9 s. Per doubling of modelled items, time grows by 2.2 to 3.6 times, heading towards quadratic. The earlier probe and build timings were measured under load from other sessions and are 5 to 10 times too high in absolute terms. Design Notes "Baseline" corrects them, and only their growth shape stands. While reading the hot path for Phase 110, it turned out that `model_dump_json()` leaves out the private `_line`/`_path`/`_value` attributes, so Task 110.120's golden walks the model tree instead (REQ-006 updated).

#### 2026-12-02 15:07:07.000+01:00 - Task 100.130 done: benchmark script

The benchmark script `bin/100-13-01-bench-parse.py` is in place; Design Notes "Measurement method" describes it. Its primary metric is process CPU time rather than wall time, because the machine is shared (load average 13 to 25 on 24 logical CPUs while this phase was worked on). A smoke run on the `req` fixtures already showed the difference: `req-m-1` took 0.175 s CPU against 0.315 s wall.

#### 2026-12-02 14:25:21.000+01:00 - Task 100.120 done: corpus hash guard

`tests/test_parse_perf_corpus.py` checks the manifest against the fixtures and never parses one, so it takes about 1.5 s:
- every entry has all keys, and names, files, counters and sentinels are unique
- every fixture's sha256, byte count and line count match the manifest
- the directory holds exactly the manifest's files
- all 14 types are covered
- every file follows the naming rule
- every frontmatter `id` equals its recorded sentinel
- no corpus file has a `.md` extension
- the `specmgr-lint` hook's `files:` pattern, read from `.pre-commit-config.yaml`, matches no corpus path

ACC-002 manual check: one changed byte in `req-s-1.mdtxt` made the hash subtest fail. The file was restored with `git checkout`.

The first commit attempt failed one existing test, `tests/commands/test_lint.py::TestLintNoSweepOnCommitPath::test_no_sweep_invocation_in_hook_ci_or_tests`. That test scans every file under `tests/` for a lint-sweep command line. `feat-l-1.mdtxt` is a verbatim copy of the feat-245 README, which quotes such commands in prose. The test now excludes `tests/fixtures/parse-perf/`, with a comment explaining why: the corpus is never-executed document data and is immutable by design. Editing the fixture instead would break the corpus rules.

#### 2026-12-02 12:02:00.000+01:00 - Task 100.110 done: frozen corpus built

`bin/100-11-01-build-corpus.py` wrote 50 fixtures to `tests/fixtures/parse-perf/` (`<type>-<size-class>-1.mdtxt`, about 1.1 MB) and `MANIFEST.json` (source path and commit, sentinel id, sha256, bytes, lines, `md_block_tokens`, `model_nodes`). All 14 types are covered. Every fixture parses, every frontmatter id is a sentinel, and every hash matches. The synthetic variants changed from one byte-sized variant (about 40 KB) to a series of unit counts (25/50/100/200), because a 40 KB list would take tens of minutes to parse (Design Notes "Synthetic series"). First observations are in Design Notes "Corpus build observations": cost follows modelled items × remaining text length, roughly quadratic.

#### 2026-12-02 11:35:57.000+01:00 - Created

Feature folder created for GitHub issue #286. The initial probe shows super-linear parse time (0.7 s at 2.9 KB, 126 s at 279 KB for `feat` READMEs). In a profile of the largest document, `format_text` is called 1,554 times in one parse and accounts for about 87% of the runtime. The plan runs Exploration (frozen, renamed corpus with sentinel ids, a hash-guarded manifest, node counts, a baseline through `validate`), then Analysis, then a fix that leaves parse results byte-identical.
