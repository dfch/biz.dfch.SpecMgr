---
classification: null
created: '2026-12-02T11:35:57.000+01:00'
id: feat-286-md-parse-perf
status: done
type: feat
updated: '2026-12-04T12:30:00.000+01:00'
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
- REQ-007: (Revised 2026-12-03 with ACC-006: the Phase 110 target ≤ 16 s / `feat-l-1` ≤ 4 s is withdrawn together with the render-free hand-off; the 5× goal is issue #289.) After the fix, the benchmark over the same frozen corpus meets the revised ACC-006 (no fixture slower than its baseline beyond ±2%, a lower total, the measured speedup recorded), and the full quality gate passes (`ruff format --check`, `ruff check`, `vulture`, the full `pytest` suite, the docs drift checks).

### Acceptance Criteria

- [x] ACC-001: `tests/fixtures/parse-perf/` covers every markdown whole-body type. No fixture has a `.md` extension, no fixture carries a real document id, and the `specmgr lint` hook pattern, `list_<d>` and `find_related` select none of them.
- [x] ACC-002: The manifest hash test passes, and it fails when any fixture byte is changed (verified once by hand).
- [x] ACC-003: The baseline JSON + Markdown table are in this plan (Design Notes "Baseline") and are reproducible: two runs on the same machine differ by less than the noise band recorded with them.
- [x] ACC-004: The root-cause note names the hot call path and its call count per parse, and the complexity curve shows the growth order.
- [x] ACC-005: The correctness goldens (models + error messages) are byte-identical before and after the fix.
- [x] ACC-006: (Revised 2026-12-03 by dfch, Design Notes "Third review findings and decision": the earlier target ≤ 16 s / `feat-l-1` ≤ 4 s was met only by the render-free hand-off, which is withdrawn; the 5× goal moves to issue #289.) The post-fix benchmark shows every fixture's CPU median no slower than its baseline beyond the ±2% noise band and a lower corpus total than the baseline, the measured speedup is recorded, parse results are byte-identical by construction (no assumption about `mdformat` output), and the full quality gate is green.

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

`bin/100-11-01-build-corpus.py` wrote 50 fixtures covering every markdown whole-body type: 25 repository documents, 5 packaged examples and 20 synthetic variants. The times below come from the builder's one `parse_<d>` call per fixture. The first call (`req-s-1`, 4.7 s) also pays for the imports.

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

There were two full runs, `results/baseline-1.{json,md}` and `results/baseline-2.{json,md}`: 50 fixtures, 3 repeats each, none capped. The machine was quiet (1-minute load 3.0 → 1.6, CPU time equal to wall time) on an Intel Core Ultra 9 285HX with 24 logical CPUs, Python 3.13.13. The sum of the CPU medians is **79.75 s and 79.62 s** (the wall-time sums are 79.81 s and 79.90 s).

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

#### Fix options (Task 110.110, measured; decided, see "Decision and implementation" and, finally, "Third review findings and decision")

**What the internal renders change** (`bin/110-11-01-noop-renders.py`). Of 23,364 non-root `mdformat` renders over the whole corpus:

| What the render does | Calls | Share |
| --- | ---: | ---: |
| Nothing: output equals input (mostly the `text == format_text(text)` preconditions) | 16,095 | 68.9% |
| Removes leading blank lines (the `consume_leading_lines` hand-off) | 6,814 | 29.2% |
| Dedents a list item's indented continuation, then strips | 410 | 1.8% |
| Renumbers a single ordered-list item cut out of a list of 10 or more (`01.` → `1.`; only `uc` main scenarios) | 45 | 0.2% |

The one root render per parse, which normalizes the user's input, is not counted.

**Option A: memoize `mdformat`** (`bin/110-11-02-memo-experiment.py`, runtime patch, no `src/` change). Note (2026-12-03): this experiment is *not* the option A that ships since Phase 131. It assumed that `mdformat` output is idempotent and returned an earlier output unchanged; Phase 131 drops that assumption (it is false, see "Third review findings and decision"), so the shipped memoization caches only an input's own render and measures 1.14×, not about 2×. A string that `mdformat` produced earlier in the same parse is returned unchanged, so every precondition check becomes a lookup. Idempotence was verified on every hit. Repeated inputs are cached.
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

**Withdrawn by Phase 131 (2026-12-03):** the option B design described here (render-free hand-off, known-normalized set, outputs recorded as normalized) is no longer in the code; see Design Notes "Sound memoization (Phase 131, 2026-12-03)". Kept as the record of what was decided and measured.

**Decision (2026-12-02, dfch):** option B now, option C to be decided later (Phase 125); target corpus ≤ 16 s and `feat-l-1` ≤ 4 s; recorded in DEC 3c744957-494c-4afe-8490-f28c867357d7.

**Implementation** (only `src/biz/dfch/specmgr/models/md/_markdown.py`; as first implemented at 186adffc, superseded by Phase 127 and Phase 129: Design Notes "Review corrections", "Cache bound study" and "Second review corrections (Phase 129, 2026-12-03)"):

- **Cache (superseded).** `format_text` answers from a process-wide normalization cache, bounded by total characters (`_NORMALIZATION_CACHE_MAX_CHARS` = 32 million, least recently used evicted, lock-guarded). Every normalized output is also stored as its own normalization. *Since Phase 127: `format_text` returns computed renders only, engine-asserted facts live in a separate known-normalized set read only by `is_normalized`, and both bounds are 1 million characters.*
- **Why no per-parse scope.** The experiment's design point was a per-parse registry. It was replaced because there are about 13 `from_text`/`get_extent` entry points, so opening a scope in each would be fragile. "String s is normalized" is a fact about the string alone, so a cache of it can never go stale. A size bound gives the same benefit for every entry path, with bounded memory.
- **Hand-off (superseded).** `consume_leading_lines` normalizes the rest by dedent, removing leading blank lines and adding one final newline, with no render. It records that rest as normalized. *Since Phase 127 the margin is removed only when there is one, at most that many spaces per line; since Phase 129 every rest that line operations cannot reproduce is rendered.*

**Verification:**

- `tests/models/md/test_normalization_fast_path.py` covers the cache (bound, eviction, a non-normalized text still fails the precondition), the hand-off (dedent, no render, rest recorded), and, for the 48 corpus fixtures up to 60,000 bytes, every hand-off equal to an uncached render and every render idempotent.
- All 50 model goldens and 8 error goldens are byte-identical.
- The full suite passes: 6,369 passed, 18 skipped, in 97 s. It took about 10 minutes before the fix.
- `AGENTS.md` has a feat-286 paragraph after the feat-253 one.

#### Post-fix measurement (Task 120.110, commit 186adffc)

**Withdrawn design (Phase 131):** these are the measurements of option B, which Phase 131 withdrew; the final figures are in Design Notes "Sound memoization (Phase 131, 2026-12-03)" (total 70.2 s / 69.6 s, `feat-l-1` 16.3 s).

There were two runs, `results/fix-b-1.{json,md}` and `results/fix-b-2.{json,md}`: the same 50 fixtures, 3 repeats each, on a quiet machine (load 5.2 → 2.7). Each timed run starts from an empty normalization cache, so it measures a cold parse comparable with the baseline. The benchmark script clears the cache when the parser has one.

**ACC-006 met:**

| | Baseline | After fix | Speedup | Target |
| --- | ---: | ---: | ---: | ---: |
| Total of CPU medians | 79.68 s | **14.04 s** (14.04 and 14.03) | **5.7×** | ≤ 16 s |
| `feat-l-1` (279 KB) | 20.46 s | **3.52 s** (3.52 and 3.51) | 5.8× | ≤ 4 s |

- **Every fixture is faster:** at least 2.5× (`txt-l-1`, whose body is mostly opaque text), at most 7.5× (`uc-n0200-1`), 4.4× at the median.
- **Largest documents per type:** `feat-p90-1` 4.32 → 0.93 s, `qa-l-1` 3.32 → 0.76 s, `sop-l-1` 2.41 → 0.43 s, `feat-m-1` 1.69 → 0.38 s, `sysrs-l-1` 0.87 → 0.17 s, `dec-l-1` 0.63 → 0.15 s.
- **The two fix-b runs differ by at most 1.4%** (median 0.5%), within the ±2% noise band (fix-b2: 2.0%, median 0.3%).
- **Growth:** the synthetic series, before → after in seconds:

| Units | `uc` | `prb` | `rsk` | `vcr` | `set` |
| ---: | ---: | ---: | ---: | ---: | ---: |
| example | 0.46 → 0.124 | 0.10 → 0.024 | 0.06 → 0.014 | 0.13 → 0.037 | 0.03 → 0.012 |
| 25 | 0.62 → 0.154 | 0.15 → 0.035 | 0.20 → 0.038 | 0.40 → 0.091 | 0.29 → 0.066 |
| 50 | 0.92 → 0.203 | 0.21 → 0.047 | 0.44 → 0.072 | 0.86 → 0.172 | 0.75 → 0.149 |
| 100 | 2.08 → 0.349 | 0.34 → 0.073 | 1.20 → 0.174 | 2.47 → 0.419 | 2.41 → 0.402 |
| 200 | 6.85 → 0.917 | 0.74 → 0.132 | 4.15 → 0.574 | 8.25 → 1.323 | 8.59 → 1.322 |

  Per doubling, the modelled series now grow by about 1.9 to 3.3 times (`rsk`) and 2.3 to 3.3 times (`vcr`, `set`). Growth is still slightly faster than linear, as the option B experiment predicted. This remainder is the per-node tokenizing in `get_extent` that option C would remove (Task 125.100).
- **After the review corrections (Task 127.170, commit 94d5f137, src as of 862b4cca):** two runs, `results/fix-b2-1.{json,md}` and `results/fix-b2-2.{json,md}`, 50 fixtures, 3 repeats, quiet machine (load 2.6 → 2.5). **ACC-006 still met:** total of CPU medians **14.20 s and 14.21 s** (fix-b: 14.04/14.03 s, +1.2%), `feat-l-1` **3.75 s and 3.74 s** (fix-b: 3.52/3.51 s, +6.5%). The two runs agree within 2.0% (median 0.3%). Per fixture against fix-b: median ratio 1.00, range 0.90 to 1.09. The `feat-l-1` increase comes from G2, not from the 1 M bound (the bound study found every bound equally fast): `format_text` no longer answers a call on an earlier render's output from an asserted idempotence entry, so the 54 such calls of one `feat-l-1` parse (50 of them from `__str__` via computed fields such as `text`) are rendered again: 301 instead of 247 renders, 1.53 M instead of 1.35 M characters, about +0.15 s. That is the price of `format_text` returning computed renders only.
- **After the second review corrections (Task 129.160, commit 228d4fb1):** two runs, `results/fix-b3-1.{json,md}` and `results/fix-b3-2.{json,md}`, 50 fixtures, 3 repeats, quiet machine (load 3.8 → 4.6 and 4.6 → 3.9). **ACC-006 still met:** total of CPU medians **14.45 s and 14.51 s** (fix-b2: 14.20/14.21 s, +1.9%), `feat-l-1` **3.83 s and 3.83 s** (fix-b2: 3.75/3.74 s, +2.2%). Against the baseline: 5.5× in total, 5.3× for `feat-l-1`. The two runs agree within 2.4% (median 0.5%). Per fixture against fix-b2: median ratio 1.014, range 0.99 to 1.04. The cost comes from the checks every hand-off now makes (three regular-expression scans and an always-built joined rest) and from the rests rendered instead of handed on. These are the final figures; the 14.0 s / 3.5 s of fix-b and the 14.20 s / 3.75 s of fix-b2 are pre-correction.
- **Slowest fixtures after the fix:** `feat-l-1` 3.52 s, `vcr-n0200-1` 1.32 s, `set-n0200-1` 1.32 s, `feat-p90-1` 0.93 s, `uc-n0200-1` 0.92 s.

#### Review corrections (Tasks 127.100 to 127.130, 127.150; commits 2c3df8c8, 018e2d29)

**Withdrawn by Phase 131:** these corrections refined the render-free hand-off, which Phase 131 removed. The error golden `set-code-block-in-item-notes` (I3) stays.

- **E1 and what verification against real renders found.** The margin-based dedent the review proposed fixes the whitespace-only lines, but comparing it with uncached `mdformat` renders at every realistic cut found two more indented rests that line operations cannot reproduce: a list item continuation indented by four or more (the notes of an item numbered `10.`, `01.` or `100.`: the render reads it as an indented code block and fences it) and an HTML block in a continuation (the render keeps its inner lines verbatim, with their indentation; `186adffc` dedented them). `consume_leading_lines` now: no common margin → no dedent; a margin of 1 to 3 spaces with no line starting with `<` → that margin removed per line, at most that many spaces; anything else → a real `format_text` render, which is exactly what the pre-fix engine did. Over the corpus, 6,256 hand-offs have margin 0 and 410 margin 2 (about 21,000 characters in total), none needs a render. End to end, the packaged `txt` example with such a fence and a list continuation with a fence and a comment parses byte-identically to the pre-fix engine 491b051d and differs under 186adffc.
- **G2.** `format_text` returns computed renders only. Render outputs and render-free rests go to a separate, bounded known-normalized set, consulted only by the new `is_normalized(text)`, which every precondition site uses (all `models/md` sites, `dec` body, `qa` question/answer; messages unchanged).
- **G1, G3, S1 to S3, I2.** Table-driven hand-off tests against uncached renders (25 block-boundary cases, plus three non-boundary cuts documented as not matching: a cut inside a fence or a comment, which no caller makes), oversize-entry and 8-thread accounting tests for both structures, an already-normalized input stored once, `clear_normalization_cache()` (tests and benchmark), the corpus check through `parse_<d>` with `VERIFY_HAND_OFFS` on. `VERIFY_HAND_OFFS` is a module switch, off by default.
- **I3.** Error golden `set-code-block-in-item-notes`: a fence after a `set` item's dedented notes paragraph, message with line 33, recorded alone (`bin/127-11-01-record-error-entry.py`) at 2c3df8c8; the other 8 entries are byte-identical, and the pre-fix engine produces the same message.

#### Cache bound study (Task 127.140, commit 018e2d29, results/cache-bound-study.{json,md})

**Superseded by Phase 131:** this study measured the withdrawn two-structure design; the bound of the final design was chosen by the Task 131.120 study (Design Notes "Sound memoization (Phase 131, 2026-12-03)").

Script `bin/127-14-01-cache-bound-study.py`. Each variant runs in fresh processes, applied at runtime: both structures bounded to 1, 2, 4, 8, 16 or 32 million characters, or the 32 M bound with both cleared after every document parse (one `parse_<d>` = one root `from_text`). **Server pass:** one process parses the whole corpus once, as a server would. **Cold pass:** every fixture parsed again from empty caches, as the benchmark measures. Two runs each (run 2 in reverse order), process CPU time, quiet machine (load 2.3 to 3.2 at each worker start), Python 3.13.13. Memory: retained characters and `sys.getsizeof` bytes of both structures and RSS after the server pass; a separate `tracemalloc` server pass for peak and retained memory. All 50 model goldens are identical in every variant.

| Variant | Server pass CPU s | Cold pass CPU s | `feat-l-1` cold s | Retained chars | Retained bytes | RSS after pass | tracemalloc peak | tracemalloc retained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bound 1 M | 13.49 / 13.49 | 14.18 / 14.18 | 3.65 / 3.64 | 1.90 M | 3.9 MB | 129.8 MB | 24.8 MB | 4.2 MB |
| bound 2 M | 13.37 / 13.37 | 14.19 / 14.24 | 3.62 / 3.64 | 3.79 M | 7.8 MB | 138.9 MB | 27.2 MB | 8.4 MB |
| bound 4 M | 13.61 / 13.61 | 14.20 / 14.17 | 3.73 / 3.72 | 7.80 M | 15.2 MB | 141.4 MB | 33.2 MB | 15.2 MB |
| bound 8 M | 13.57 / 13.62 | 14.16 / 14.22 | 3.70 / 3.75 | 13.57 M | 24.9 MB | 147.2 MB | 39.2 MB | 23.9 MB |
| bound 16 M | 13.55 / 13.55 | 14.20 / 14.09 | 3.72 / 3.70 | 21.60 M | 33.7 MB | 154.6 MB | 47.1 MB | 32.2 MB |
| bound 32 M (before) | 13.56 / 13.61 | 14.18 / 14.22 | 3.71 / 3.72 | 27.18 M | 39.7 MB | 159.6 MB | 50.6 MB | 37.8 MB |
| clear per parse | 14.17 / 14.18 | 14.08 / 14.09 | 3.62 / 3.62 | 0 | 0 | 130.7 MB | 29.4 MB | 0.4 MB |

**Choice: 1 million characters per structure, no clearing** (commit 862b4cca).
- Speed: on the server pass every bound lies within ±2% of the best (13.37 s; band up to 13.64 s), and clearing per parse is 6% slower (14.17 s): documents of a synthetic series share sections, which a cleared cache renders again. On the cold pass all variants lie within ±2% of the best (14.08 s), `feat-l-1` included: the engine only re-reads texts it produced moments before, so a small LRU loses nothing.
- Memory: 1 M has the smallest footprint among the variants within the band on both passes: 3.9 MB retained against 39.7 MB, RSS 30 MB lower, `tracemalloc` peak halved (24.8 vs 50.6 MB). Clearing per parse retains nothing but has a higher peak (29.4 MB) and is slower.
- Real sizes (D4): unbounded, one parse of `feat-l-1` leaves 8.6 M characters, 17.2 MB by `sys.getsizeof` (553 of its 647 entries contain non-ASCII text, which CPython stores at 2 bytes per character), and the whole corpus 27.2 M characters, 39.7 MB. With the chosen bound, both structures together hold at most 2 M characters.

#### Traceability (Task 130.100)

- **ACC-001**: `tests/test_parse_perf_corpus.py` covers it: every markdown whole-body type present, every file `.mdtxt`, every frontmatter `id` a sentinel, and the `specmgr-lint` hook pattern matches no corpus path. The listing and similarity tools scan only `docs/<type>/<lang>/` and `.specmgr/feat/*/README.md`, so the corpus is out of their reach by directory layout.
- **ACC-002**: the same test pins every fixture's sha256, byte count and line count. The manual check is in the Task 100.120 update: one changed byte failed the test.
- **ACC-003**: Design Notes "Baseline". Two runs, CPU totals 79.75 s and 79.62 s, noise band ±2%. The post-fix runs agree within 1.4% (fix-b), 2.0% (fix-b2) and 2.4% (fix-b3); the final fix-a runs agree within 2% on 45 of 50 fixtures (median 0.8%; the two outliers are explained in Design Notes "Sound memoization").
- **ACC-004**: Design Notes "Analysis: root cause". The hot path is `format_text` re-rendering the remainder, about 4.5 renders per model node, 1,554 per parse for `feat-l-1`. The growth order is O(nodes × length); characters rendered explain 96% of the CPU time.
- **ACC-005**: `tests/test_parse_perf_golden.py`. All 50 model goldens and 8 error goldens were recorded at 7be1d54f, before the fix (the ninth error golden at 2c3df8c8), and are byte-identical after it, also after Phase 131 (7a3ca385, e390f3ea, every variant of the Task 131.120 study, every pre-commit run). Since Phase 131 they hold by construction: `src/` is the pre-fix engine plus a cache of real renders. The verifications against 491b051d are clean: 587 mutated, third-review and corpus documents on four cache states, and all 189 repository documents (Design Notes "Sound memoization").
- **ACC-006** (revised 2026-12-03): Design Notes "Sound memoization (Phase 131, 2026-12-03)". `fix-a-1`/`fix-a-2` at e390f3ea: total **70.22 s and 69.60 s** against the baseline's 79.75 s and 79.62 s (1.14×), `feat-l-1` 16.3 s against 20.5 s (1.26×), no fixture slower than its baseline beyond ±2% (every fixture faster, 1.02× to 1.51×); byte-identical by construction; quality gate green (Task 131.160). The withdrawn option B's figures (fix-b 14.04 s, fix-b2 14.20 s, fix-b3 14.45 s; `feat-l-1` 3.5 to 3.8 s) met the original target, which no longer applies.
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

#### Sound memoization (Phase 131, 2026-12-03)

**Implementation (Task 131.100, commits 7a3ca385 and e390f3ea).** `src/` equals the pre-fix engine 491b051d except `models/md/_markdown.py`, which adds:
- `_render_cache`: a process-wide, lock-guarded LRU that maps an input to the `mdformat` render computed from that exact input, bounded by total characters (`_RENDER_CACHE_MAX_CHARS` = 4 million); when the render equals the input, the input object itself is the value (no duplicate copy); an entry larger than the bound is not stored;
- `_render`, the only call of `mdformat.text` in `src/`, and `format_text` answering from the cache, else rendering and storing;
- `clear_normalization_cache()` for tests and the benchmark.

Nothing else is stored: no render output is recorded as normalized, there is no known-normalized set, no line-operation hand-off and no verify mode. Every precondition is `text == format_text(text)` again, and `consume_leading_lines` is the pre-fix body. Every call that rendered before still returns exactly the same string, so every result and every error text is the pre-fix engine's by construction; the cache only skips re-rendering an input it rendered before. All other `src/` files, their docstrings included, are byte-identical to 491b051d.

**Tests (Task 131.110).** `tests/models/md/test_render_cache.py` (renamed from `test_normalization_fast_path.py`): the cache mechanics (bound, eviction, a hit keeps an entry, oversized entries, eight-thread accounting with every value equal to an uncached render, no duplicate copy, an output never cached as its own render, the non-idempotent chains `- ***` → `- ---` → `---` and the entity cases, a non-normalized text never passing the precondition); an AST scan of `src/` (only `_markdown._render` references `mdformat.text`, no other module imports `mdformat`); `consume_leading_lines` equal to its pre-fix definition on 41 cases (every earlier hand-off case, the second and third reviews' cuts, all foreign line separators), cold, warm and with outputs cached; a fixed-seed property test (generator extended with the third review's block kinds: tight multi-block and paragraph-less items, `- ***`, entities, NBSP); every hand-off of the corpus fixtures up to 60,000 bytes against the pre-fix definition; and 19 whole documents (the second review's, the third review's E1–E3, plain examples) parsed with a cold cache, a warm cache in two orders, a one-character bound (the pre-fix engine exactly) and by eight threads sharing a cache bounded to 20,000 characters, all with identical outcomes; the `req` example with `- ***` fails with one error text cold, warm and after clearing. The hand-off-only tests are removed; their inputs remain as regression cases.

**Cache bound study (Task 131.120, `bin/131-12-01-cache-bound-study.py`, `results/cache-bound-study-2.{json,md}`).** Same method as Task 127.140, adapted to the one structure: bounds of 0 (no cache, nothing stored), 1, 2, 4, 8, 16 and 32 million characters, applied at runtime on 7a3ca385; server pass and cold pass, two runs each (run 2 in reverse order), process CPU time, load 1.2 to 2.6 at each worker start, Python 3.13.13; all 50 model goldens identical in every variant.

| Bound | Server pass CPU s | Cold pass CPU s | `feat-l-1` cold s | Retained chars | Retained bytes | RSS after pass | tracemalloc peak | tracemalloc retained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 (no cache) | 79.26 / 79.67 | 79.35 / 79.37 | 20.04 / 20.10 | 0 | 0 | 137.1 MB | 33.6 MB | 3.5 MB |
| 1 M | 69.84 / 69.72 | 69.71 / 70.38 | 16.28 / 16.74 | 0.99 M | 2.0 MB | 140.8 MB | 36.9 MB | 4.5 MB |
| 2 M | 68.83 / 69.12 | 69.20 / 69.57 | 15.91 / 15.98 | 1.98 M | 4.0 MB | 139.3 MB | 34.4 MB | 5.5 MB |
| **4 M (chosen)** | **67.93 / 68.03** | **68.83 / 69.07** | **15.79 / 15.88** | **3.94 M** | **7.9 MB** | **145.6 MB** | **36.8 MB** | **8.3 MB** |
| 8 M | 67.28 / 67.69 | 68.67 / 69.08 | 15.58 / 15.74 | 7.83 M | 15.7 MB | 149.4 MB | 44.3 MB | 13.3 MB |
| 16 M | 67.05 / 67.35 | 68.85 / 68.93 | 15.72 / 15.76 | 15.93 M | 32.2 MB | 159.1 MB | 53.7 MB | 25.2 MB |
| 32 M | 67.26 / 67.41 | 69.12 / 69.07 | 15.81 / 15.70 | 31.98 M | 57.6 MB | 171.9 MB | 68.8 MB | 43.4 MB |

**Choice: 4 million characters** (commit e390f3ea), by the Task 127.140 rule (smallest footprint within ±2% of the best speed, on both passes):
- Server pass: best 67.05 s (16 M), band up to 68.39 s; 4 M (67.93/68.03 s) and larger lie in it, 2 M (68.83/69.12 s) and 1 M do not.
- Cold pass: best 68.67 s (8 M), band up to 70.04 s; 2 M and larger lie in it, 1 M does not (70.38 s in run 2).
- Smaller bounds are slower because the rest of a large document plus its render no longer fit: the 279 KB `feat-l-1` hands on rests of up to about 280,000 characters, so key and value of one entry are up to about 560,000.
- Memory: at most 4 million characters (the bound counts characters, not bytes: up to 4 bytes per character for astral text, per-entry overhead not counted; the fourth review measured about 48 to 57 MB for a full cache of very many tiny or astral entries), 7.9 MB retained after the whole corpus; the memory passes of the 8 M to 32 M variants ran while other work used the machine, which does not affect `tracemalloc` or RSS.
- Bound 0 reproduces the baseline (79.3 s against 79.7 s), which checks the method.

**Verification (Task 131.130, at e390f3ea).**
- `bin/131-13-01-verify-sound-memoization.py`, `results/mutation-verify-3.{json,md}`: the Phase 129 mutation set (57), the third review's documents (480: 32 non-idempotent E1 insertions into the `txt`, `set`, `req` and `feat` examples, 24 tight multi-block E2 items, 4 paragraph-less E3 lists, and its 420 random mutations of all 14 packaged examples, seed 7, 30 per type) and the 50 corpus fixtures, each parsed by the pre-fix engine 491b051d and by the new engine on four sides: cold (cleared per document), warm (never cleared, every document parsed twice, both required equal), tiny (one-character bound, nothing stored) and threads (8 threads in shuffled orders sharing a cache bounded to 200,000 characters, all eight required equal). **Result: 587 of 587 identical on all four sides, 0 differences.** 255 documents fail to parse, each with the pre-fix error text, byte for byte.
- `bin/128-10-01-verify-all-docs.py --label full-repo-verify-3` (its second side is now the warm side, since the verify mode is gone), `results/full-repo-verify-3.{json,md}`: **189 of 189 repository documents identical, cold and warm, 0 differences** (51 `dec`, 109 `feat`, 2 `gol`, 4 `qa`, 14 `req`, 3 `sop`, 1 `sysrs`, 4 `tsk`, 1 `txt`). Whole-repository parse CPU time 310.8 s old, 235.6 s new (1.32×).

**Post-fix measurement (Task 131.140, commit e390f3ea, `results/fix-a-1.{json,md}`, `results/fix-a-2.{json,md}`).** Same benchmark as the baseline: 50 fixtures, 3 repeats, cache cleared before every timed run (a cold parse), quiet machine (1-minute load 1.6 → 1.9 and 1.9 → 2.2; `uptime` 1.62 before run 1, 2.22 after run 2). **The revised ACC-006 is met:**

| | Baseline | After Phase 131 | Speedup |
| --- | ---: | ---: | ---: |
| Total of CPU medians | 79.75 s / 79.62 s | **70.22 s / 69.60 s** | **1.14×** |
| `feat-l-1` (279 KB) | 20.43 s / 20.50 s | **16.32 s / 16.28 s** | 1.26× |

- **No fixture is slower** than its baseline beyond the ±2% band: even the slower fix-a run against the faster baseline run is at least 1.3% faster for every fixture. Per fixture (mean of both runs against the mean baseline): at least 1.02× (`uc-n0200-1`), at most 1.51× (`sysrs-l-1`), 1.21× at the median; taking the slower fix-a run, 1.01×, 1.19× and 1.43×.
- **Per class:** the small real documents gain the most (`req`, `gol`, `dec-s-1`, `feat-s-1`, the examples: 1.3× to 1.45×); the large real documents 1.15× to 1.32× (`feat-p90-1` 4.32 → 3.27 s, `qa-l-1` 3.32 → 2.89 s, `sop-l-1` 2.41 → 1.88 s, `feat-m-1` 1.70 → 1.40 s, `dec-l-1` 0.63 → 0.52 s); the 200-unit synthetic series the least (`uc` 6.85 → 6.73 s, `rsk` 4.15 → 4.06 s, `set` 8.59 → 8.38 s, `vcr` 8.25 → 7.87 s, `prb` 0.74 → 0.68 s; 1.02× to 1.09×). Per type (sum of fixtures): `sysrs` 1.51×, `gol` 1.36×, `req` 1.34×, `sop` 1.28×, `feat` 1.26×, `dec` 1.24×, `tsk` 1.22×, `txt` 1.19×, `qa` 1.17×, `prb` 1.11×, `vcr` 1.08×, `uc` 1.05×, `rsk` 1.04×, `set` 1.04×.
- **Why so much less than option B.** The cache removes only the second and later renders of the same input: mainly the precondition checks on a text that was itself rendered as an input before (a node's own slice, re-checked by `from_text`), and repeated renders of the same small texts. Every hand-off still renders the whole rest once, and the precondition on that rest renders it again, because the rest is a render's output and is never assumed to be normalized. The parse therefore stays O(nodes × length); for the synthetic series, where hand-offs dominate, the gain is small. Issue #289 (normalize and tokenize once) is the structural fix.
- **Run agreement.** 45 of 50 fixtures agree within 2% between the two runs (median 0.8%). `sysrs-l-1` (0.648 vs 0.502 s) and `tsk-l-1` (0.304 vs 0.264 s) differ more, each run internally stable; four further isolated processes on just these two fixtures gave 0.648 to 0.654 s and 0.298 to 0.299 s, so the fix-a-2 values are a fast outlier of that process, not a slowdown; the figures above that use the slower run cover it.
- **Whole repository** (Task 131.130): 310.8 s → 235.6 s CPU (1.32×); the feature READMEs dominate (287.5 → 217.1 s).
- The test suite gains accordingly little: the golden test is again bounded by `feat-l-1` (about 24 s wall under `pytest -n auto`, about 19 s of it for `feat-l-1`'s parse plus the render of the parsed body; see "Correctness goldens").

#### Third review findings and decision (2026-12-03)

The third `feat-reviewer` review covered `5dd257db..026244a5` and the whole feature `491b051d..026244a5`. The full report was relayed in the session. The second review's cases are fixed, but the core guarantee still does not hold:

- **E1:** `format_text` records render outputs as normalized although `mdformat` is not idempotent on many inputs: `- ***` renders as `- ---`, which renders as `---`; also entities such as `&#13;` and `&#x2028;`, and trailing NBSP or BOM. The pre-fix engine rejects such documents. The new engine accepted them when its caches were warm, and rejected them again after eviction (`flap.py`). So a document flips between valid and invalid in a long-running server.
- **E2:** a tight list item whose continuation holds two or more blocks: the render separates the blocks with `\n\n`, the line operations keep `\n`.
- **E3:** list looseness decided by the cut-off items: paragraph-less items stay loose.
- **Also:** G1–G3, D1–D6, S1, S2, I1, I2.
- **Evidence:** 102,489 cuts of the second review's fuzz were clean. A new generator found the E2 and E3 classes (49 mismatches in 13,473 cuts). Of 434 random mutations of all packaged examples, 20 differed.

**Resolved by withdrawal (Phase 131):** E1–E3 cannot occur any more: no text is trusted as normalized without being rendered, and `consume_leading_lines` renders every rest. The third review's documents are regression inputs of `tests/models/md/test_render_cache.py` and of the Task 131.130 verification (Design Notes "Sound memoization (Phase 131, 2026-12-03)"). G1–G3, D1–D6, S1, S2, I1 and I2 of that review concerned the withdrawn code or its documentation, which Phase 131 removed or rewrote.

**Decision (dfch, 2026-12-03):** take option 2. That means withdrawing the render-free hand-off and every assumption about `mdformat` output, and shipping sound memoization: a bounded cache of real renders, byte-identical by construction (Phase 131).
- **Why:** three reviews in a row each found new input classes the hand-written fallback list missed. Its completeness cannot be shown by testing, and E1 made validity depend on cache state.
- **ACC-006 is revised:** no fixture slower than the baseline beyond the ±2% band, a lower total, and the speedup measured and recorded.
- **The structural fix (option C)** that brings back 5× or more without assumptions is follow-up issue #289.

#### Second review findings (2026-12-03)

`feat-reviewer` review of `1723e7b6..2987687d`, with a consistency pass over `491b051d..2987687d`. The full report was relayed in the session.

- **E1:** For adjacent lists, the render-free rest is not normalized. `mdformat` alternates the marker of a second adjacent list (`-`/`*`, `.`/`)`), and the line operations keep the alternated marker. The precondition only passes because the rest is in the known-normalized set. If that entry is evicted, a valid document fails to parse. The same applies to a trailing space before a Unicode line separator. Verify mode gives false alarms on such documents.
- **E2:** `MarkdownSection.get_extent` stops at a nested heading, so callers do cut inside a container. A margin-0 rest that starts with an indented line keeps its indentation, which changes error text compared with the pre-fix engine.
- **G1:** missing tests for those cases and for an evicted known-normalized entry.
- **G2:** the full-repository verification is only as wide as its inputs.
- **D1:** final figures are 3.75 s and 14.20 s, not 3.5 s.
- **D2:** the `consumed` claim is false on the render path.
- **D3:** DEC item 5 conflicts with Task 125.100.
- **D4:** stale Current Status opener.
- **D5:** superseded design text not marked; fix-b-only agreement figure.
- **D6:** stale precondition wording.
- **S1:** non-`result` returns.
- **S2:** the `<` check is an over-approximation.
- **I1:** one condition set fixes E1 and E2.
- **I2:** the pre-existing defect for notes under items numbered 10 or higher.
- **I3:** an oversized cache entry.
- **P1 to P6:** positives.
- **Status of the first review's findings:** E1, G2, G3, D2, D3, D4, S1–S3 and I1–I3 resolved; G1, D1, D5 and D6 partially, continued above.

dfch chose option 1: close the cases, make a randomized check permanent, then a third review. Phase 129 handles every finding.

#### Full-repository verification (Phase 128, 2026-12-03)

Script: `bin/128-10-01-verify-all-docs.py`. Results: `results/full-repo-verify.{json,md}`.

**Method.** Every specmgr document of the repository is parsed by both engines, each in its own process and through the same entry point, the domain registry's `parse_text` (identical at both commits). The documents are every `.specmgr/feat/*/README.md` and every sharded `docs/<type>/<lang>/<2-hex>/` document, in every language.
- **Old engine:** an extract of `src/` at `491b051d`, put first on `PYTHONPATH`.
- **New engine:** `bba4ddc0`, run twice. Once with the normalization cache cleared before each document, for timing. Once with `VERIFY_HAND_OFFS` on, so every render-free hand-off is checked against a real `mdformat` render.

For each document the script compares the per-node record (`[cls, _path, _line, len(_value), sha256(_value)]`, the golden format), the node count, the sha256 of the public `model_dump` and of the rendered body, or, for a broken document, the exception type and full message.

**Result: 189 of 189 documents identical, 0 differences, 0 verify failures.**

| Type | Documents | Identical | Verify OK | CPU old (s) | CPU new (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `dec` | 51 | 51 | 51 | 13.10 | 3.12 |
| `feat` | 109 | 109 | 109 | 287.23 | 60.55 |
| `gol` | 2 | 2 | 2 | 0.03 | 0.01 |
| `qa` | 4 | 4 | 4 | 5.04 | 1.16 |
| `req` | 14 | 14 | 14 | 0.47 | 0.13 |
| `sop` | 3 | 3 | 3 | 2.90 | 0.55 |
| `sysrs` | 1 | 1 | 1 | 0.67 | 0.15 |
| `tsk` | 4 | 4 | 4 | 0.55 | 0.13 |
| `txt` | 1 | 1 | 1 | 0.08 | 0.03 |
| **all** | **189** | **189** | **189** | **310.07** | **65.83** (4.7×) |

**Limits of this run, stated plainly:**
- Every repository document parses today, so equal error messages on real broken documents were not exercised here. The 9 mutation error goldens (Task 110.120/127.110) cover that path.
- The repository has no `uc`, `prb`, `rsk`, `vcr`, `set` or `svg` documents and no language variants. The corpus's examples and synthetic series cover those five markdown types, and `svg` is not parsed by `models/md`.

#### Second review corrections (Phase 129, 2026-12-03)

**Withdrawn by Phase 131:** the fallback conditions and the known-normalized handling described here were removed with the render-free hand-off. The mutation set, the property-test inputs and the known limitation (issue #288) stay as regression inputs and facts about the engine. (2026-12-04: the known limitation is fixed by feat-288-md-wide-marker-notes; its two issue #288 cases stay regression inputs of the `dedent=0` path.)

**What was reproduced first (on 5dd257db, before any change).** The reviewer's scripts confirmed both errors. E1: an adjacent second list handed on as `* b`/`1) c` where a render gives `- b`/`1. c`; with `_known_normalized.get` patched to miss, the `req`, `uc`, `set` and `feat` examples with an adjacent list fail with `text is not in 'mdformat' -- ... got '* Adjacent tag', mdformat produces '- Adjacent tag'`; a trailing space before U+2028, `\x0c` or `\x85` handed on as `'line \nmore\n'` against the render `'line\nmore\n'`; 738 of 24,849 fuzzed cuts differ, all of the adjacent-list class. E2: the `set` example with `  ## Nested heading` in an item's notes fails with `...line 33 ...:\n  ## Nested heading...` instead of the pre-fix `...line 33 ...:\n## Nested heading...`, and verify mode raises a false alarm on it.

**Fixes** (`consume_leading_lines` renders, as before feat-286, whenever line operations cannot reproduce the render; every condition over-approximates):
- E1 (Task 129.100): a first line starting the second of two adjacent lists (`*`/`+` bullet, `)` delimiter); a line separator other than `\n` that `str.splitlines` honours; and, found while writing the tests, a possible link reference definition: `mdformat` moves definitions to the end of the document and drops unused ones, so a rest whose definition is used only by the cut-off part renders without it. The second review's fuzz generated no reference links.
- E2 (Task 129.110): a first non-blank line indented beyond the margin. This covers the margin-0 case and a cut at a heading nested two containers deep. `MarkdownSection.get_extent` keeps its behaviour; the docstring and AGENTS.md name it as the one exception to the block-boundary rule.
- Found by the property test (Task 129.120): `mdformat` is not idempotent on a block quote that holds a foreign line separator (its block-quote renderer splits the line there; the next render strips the space left). Every non-idempotent document the generator produced was of this kind. `format_text` therefore does not record the render of such an input as known to be normalized; the precondition renders it and fails, as before feat-286.
- I3 (Task 129.140): an entry larger than the bound is not stored at all, so both structures together never hold more than 2 million characters.

After these fixes a render-free rest equals the render of the same lines, so it is normalized on its own and no parse result depends on the cache contents. `TestResultsDoNotDependOnTheCaches` checks that on 12 whole documents of 8 types with every known-normalized lookup missing; all four property-test seeds and that test fail on 5dd257db.

**Property test (Task 129.120).** `TestHandOffProperty`: 4 fixed seeds × 80 generated documents, built from the second review's block kinds plus reference definitions and nested headings. Each document is normalized, cut where the callers cut (after every top-level block and heading, before every heading at any depth, after each list item's own paragraph, recursively), and every hand-off is compared with an uncached render: 4,278 hand-offs, 2,923 of them render-free, 7 non-normalized documents skipped (as the precondition rejects them). About 10 s serial, 2.5 s per test method under `pytest -n auto`.

**Mutation verification (Task 129.130, `bin/129-13-01-verify-mutations.py`, results `results/mutation-verify.{json,md}`).** 57 mutated or plain packaged examples (adjacent bullet and ordered lists, ATX and setext headings nested in notes, foreign line separators incl. one in a block quote, ordered items numbered 10 or higher with notes, reference definitions, fences, comments, CRLF, trailing spaces; `req`, `tsk`, `set`, `txt`, `feat`, `uc`, `gol` and the plain example of every markdown type) plus all 50 corpus fixtures, each parsed by the pre-fix engine `491b051d`, the new engine (228d4fb1) and the new engine with `VERIFY_HAND_OFFS` on, caches cleared before each document. **Result: 107 of 107 identical on all three sides, 0 differences.** 17 mutations fail to parse, each with a byte-identical error on all three sides.

**Second full-repository verification (Task 129.130, `results/full-repo-verify-2.{json,md}`).** `bin/128-10-01-verify-all-docs.py` again, at the final engine commit 228d4fb1, same method as Phase 128. **Result: 189 of 189 documents identical, 0 differences, 0 verify failures** (51 `dec`, 109 `feat`, 2 `gol`, 4 `qa`, 14 `req`, 3 `sop`, 1 `sysrs`, 4 `tsk`, 1 `txt`). Whole-repository parse CPU time 313.4 s old, 67.2 s new (4.7×). A first attempt was discarded unrecorded: its one "difference" was this plan README, edited while the run was in progress, so the sides parsed different input.

**A verification is only as wide as its inputs.** Phase 128 found no difference on 189 repository documents, yet E1 and E2 existed: the repository holds no adjacent lists, no headings nested in list items and no foreign line separators. The mutation set and the property test add exactly those inputs; anything they do not generate stays unverified.

**Known limitation, kept unchanged (Task 129.150, GitHub issue #288).** The notes of an ordered list item numbered 10 or higher are indented by four (five under `100.`), so the hand-off renders them as an indented code block and fences them: `consume_leading_lines("10. a\n\n    notes\n", 1)` returns `('```\nnotes\n```\n', 0)`, and `consumed` is 2 short, so every later child `_line` is off by 2. The pre-fix engine behaves the same; feat-286 keeps it for byte-identical results. (2026-12-04, correction: this paragraph first also named `01.` in a list of ten or more; that holds only for a direct `consume_leading_lines` call. At model level `01.` is not affected: `MarkdownStr.process_list_field` renders each item alone, and rendered alone it is `1.` with its notes indented by 3. Fixed by feat-288-md-wide-marker-notes: `MarkdownListItem.from_text` passes its content offset as `dedent` to `consume_leading_lines`, so these notes parse exactly like notes under `1.`; see DEC 3c744957-494c-4afe-8490-f28c867357d7, Updates 2026-12-04.)

#### Correctness goldens (Task 110.120)

`tests/test_parse_perf_golden.py` plus `tests/fixtures/parse-perf-golden/`, about 0.9 MB, recorded with `bin/110-12-01-record-goldens.py` at 7be1d54f with a clean `src/`.

- **Model goldens**, one file per fixture. Each node of the parsed tree, in depth-first field order, is one compact line `[cls, path, line, value_len, value_sha256]`, which covers every `models/md` node's private `_path`/`_line`/`_value`. The file also holds the sha256 of the public `model_dump` and of the rendered body.
- **Error golden** (`errors.json`): the full parse-error message of 9 deterministic mutations of frozen fixtures (8 recorded at 7be1d54f, the ninth added in Task 127.110):
  - a renamed late `## Progress` in `feat`
  - a soft-wrapped `REQ-` item
  - raw HTML before `## Source` in `rsk`
  - `## Tags` demoted to H3
  - a duplicate `set` item
  - a `vcr` update entry out of newest-first order
  - a broken `qa` question number
  - a renamed `## Extensions` in `uc`
  - a fenced code block after a `set` item's dedented notes paragraph (Task 127.110; recorded alone at 2c3df8c8 with `bin/127-11-01-record-error-entry.py`, which never rewrites an existing entry, and byte-identical under the pre-fix engine 491b051d)

  Six of the nine messages carry line numbers (lines 22, 33, 46, 48, 110, 152; all document-relative except the raw-HTML message's, which is relative to the text it was found in), and every message names the failing field path or model. The messages come from the model-level `parse_<d>`, not from `validate`, whose 300-character cap could cut them off.
- **Runtime.** One generated test method per fixture, so `pytest -n auto` spreads them. With the withdrawn option B the test took about 16 s wall (2026-12-03, `pytest -n auto`); since Phase 131 it takes about 24 s wall, bounded by `feat-l-1` (about 19 s: the parse plus the render of the parsed body); before the fix it took 52 to 58 s.
- **Re-recording rules.** The goldens describe the committed parser at 7be1d54f. They are re-recorded only by a deliberate, recorded decision, never to make a failing test pass. The recorder refuses to run when `src/` is dirty.

### Related Decisions

- DEC 3c744957-494c-4afe-8490-f28c867357d7: Memoize mdformat renders in the models/md parser: a bounded cache of real renders, byte-identical by construction (accepted 2026-12-02 as option B; revised 2026-12-03 to option A, sound memoization, option B withdrawn; option C is GitHub issue #289).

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

- [x] Task 125.100: (Decided 2026-12-02 by dfch: leave it. Option C is not pursued and no follow-up issue is opened; option B meets the target, and the slowest document now parses in 3.5 s (the fix-b figure of the time; 3.83 s after the review corrections).) Using the post-B measurements of Task 120.110, decide whether option C (normalize and tokenize once, linear parse time) is worth a follow-up. (Superseded 2026-12-03 by the Phase 131 decision: option B is withdrawn, and option C is follow-up issue #289.) If it is, plan it as its own phases or as a follow-up issue; if not, record why it is not needed.

#### Phase 127: Review Corrections

- [x] Task 127.100: E1 + D3 (review findings, Design Notes "Review findings (2026-12-03)"). Replace `textwrap.dedent` in `consume_leading_lines` with a dedent that computes the common margin over the non-blank lines and removes at most that many leading characters from every line, so whitespace-only lines in fenced code blocks and HTML comments stay as `mdformat` keeps them; skip the dedent when the margin is 0; correct the "what the render changes" wording in `_markdown.py`, the DEC and AGENTS.md.
- [x] Task 127.110: G1 + I3. Add a table-driven test comparing the render-free hand-off with an uncached `mdformat` render for every edge case (whitespace-only lines in a fence and in an HTML comment, at top level and in a list continuation; fenced code in a list continuation; a nested list in a continuation; an ordered list cut mid-list, including zero-padded lists of 10 or more items; list items with marker width 3 and 4; a block quote; an empty or whitespace-only rest; `count` at and past the end); add one error-golden mutation inside a dedented list-item notes paragraph as a new, deliberately recorded `errors.json` entry, with every existing entry byte-identical.
- [x] Task 127.120: G2. Keep engine-asserted facts out of `format_text`'s public result: the render-free rest goes into a separate, bounded "known normalized" set that only the precondition checks consult (a helper such as `is_normalized(text)`), and `format_text` returns only computed renders, so the `mdformat` MCP tool and CLI, `check_translation_drift` and the other `format_text` users never get an unverified text back.
- [x] Task 127.130: G3, S1, S2, S3. Add tests for the oversize-entry guard and a multi-threaded format/evict stress test checking the character accounting (G3); store the input itself as its value when the render equals it, so no duplicate copy is kept (S1); add a `clear_normalization_cache()` helper and use it in the tests and the benchmark instead of their private resets (S2); drop the no-op `_markdown` patch and check the corpus through the model-level `parse_<d>`, so failure messages are complete (S3).
- [x] Task 127.140: I1, measured rather than assumed. Benchmark the corpus (benchmark script, two runs each, CPU time, quiet machine) and measure memory (retained cache characters and bytes, peak and retained `tracemalloc`, process RSS after a full-corpus parse) for cache bounds of 1, 2, 4, 8, 16 and 32 million characters and for clearing at the end of every root `from_text` call; every variant must keep all goldens byte-identical; choose the smallest memory footprint whose speed is within the ±2% noise band of the best variant; record the table and the choice.
- [x] Task 127.150: I2. Add an opt-in verify mode (a module-level switch, no environment variable): when it is on, every render-free rest is also rendered and must equal it, else an `AssertionError`; the tests switch it on, and Phase 128 uses it.
- [x] Task 127.160: D1, D2, D4, D5, D6. Correct the numbers and wording in the plan, the DEC, AGENTS.md, CHANGELOG.md and the docstrings: `feat-l-1` 3.5 s; the baseline CPU totals 79.75 s and 79.62 s; the real memory figures (2 bytes per character for non-ASCII text, the per-parse fill after the fix); the sibling docstrings that still describe a re-render; Current Status, the ACC-001 type wording ("every markdown whole-body type", no cardinal count), the golden test's runtime, and the number of error messages with line numbers.
- [x] Task 127.170: Phase-end gate. All model and error goldens byte-identical, except the one deliberately added error entry; `ruff format --check`, `ruff check`, `vulture` and the full test suite green; pylint 10/10 on the changed modules; `specmgr docs` drift clean; two benchmark runs at the final commit, recorded as `results/fix-b2-*`, still meeting ACC-006; the plan updated.

#### Phase 128: Full-Repository Verification

- [x] Task 128.100: Write `bin/128-10-01-verify-all-docs.py`. It parses every specmgr document of this repository (every feature README and every document under `docs/<type>/<lang>/`, all languages) twice, in separate processes: with the pre-fix engine from a temporary checkout of `491b051d`, and with the new engine with the Task 127.150 verify mode on. For each document it records the per-node record (`_path`, `_line`, `_value` sha256, plus the `model_dump` and rendered-body sha256), or the full parse error message for a broken document, and the parse CPU time; then it compares both sides byte for byte.
- [x] Task 128.110: Run it and record the results per type: the number of documents, identical parses, identical errors, differences (each investigated and fixed, with a regression test), verify-mode failures, and the old vs. new total CPU time for the whole repository.

#### Phase 129: Second Review Corrections

- [x] Task 129.100: (Done: three render fallbacks in `consume_leading_lines`, `_SECOND_LIST_MARKER`, `_FOREIGN_LINE_SEPARATOR` and `_REFERENCE_DEFINITION`; the third closes a case of the same class that the second review's fuzz did not generate: `mdformat` moves link reference definitions to the end of the document and drops unused ones, so a rest whose definition is used only by the cut-off part renders without it. Tests `TestContextDependentRestsAreRendered`, failing before the fix.) E1 (second review, Design Notes "Second review findings (2026-12-03)"). In `consume_leading_lines`, fall back to `format_text` whenever the render-free rest cannot be the render: the rest's first block is a list with a marker `mdformat` never gives a first list (`*` or `+` bullet, `)` delimiter); or the rest contains a line separator other than `\n` that `str.splitlines` honours (U+2028, U+2029, `\x0b`, `\x0c`, `\x1c`–`\x1e`, `\x85`). After this, a render-free rest is only ever recorded as normalized when it equals the render, so no parse result depends on the cache contents.
- [x] Task 129.110: (Done: the fallback is general, a first non-blank line indented beyond the margin, which covers the margin-0 case and a cut inside a nested container with a margin; docstring and AGENTS.md name the `MarkdownSection.get_extent` exception; tests `TestMidContainerCutsAreRendered`, including the pre-fix error text of the `set` nested-heading mutation, failing before the fix.) E2. In the margin-0 branch of `consume_leading_lines`, render when the first non-blank line of the rest is indented (a cut inside a container: `MarkdownSection.get_extent` stops at a nested heading); correct the "every caller cuts at a block boundary" premise in the `_markdown.py` docstrings and the AGENTS.md rule to name this exception.
- [x] Task 129.120: (Done: `TestContextDependentRestsAreRendered`, `TestMidContainerCutsAreRendered`, `TestResultsDoNotDependOnTheCaches` (12 whole documents of 8 types, `_known_normalized.get` patched to miss: identical model, nodes and error text), and the property test `TestHandOffProperty`: 4 fixed seeds × 80 generated documents, 4,278 hand-offs checked, 2,923 of them render-free, about 10 s serial and 2.5 s per method under `pytest -n auto`; every seed fails on 5dd257db. The property test found one more cache dependence: `mdformat` is not idempotent on a block quote holding a line separator other than `\n`, so `format_text` no longer records the render of such an input as known to be normalized (`TestRenderOutputWithForeignSeparators`, failing before the fix).) G1. Add the adjacent-list cases (`-`/`*`, `.`/`)`), mid-container cuts at a nested ATX and setext heading, the Unicode line separators, and a "known-normalized entry evicted" test (the precondition must hold with `_known_normalized` missing every lookup, so results never depend on the caches) to `tests/models/md/test_normalization_fast_path.py`; and add a permanent, deterministic (fixed-seed) randomized property test that builds documents from the block kinds of the second review's fuzz, normalizes them, cuts them where the callers cut (after every top-level block, and after a list item's own paragraph, recursively), and asserts every render-free rest equals an uncached render; size it to run in a few seconds.
- [x] Task 129.130: (Done: `bin/129-13-01-verify-mutations.py`, 57 mutations + 50 corpus fixtures, 0 differences across the pre-fix engine, the new engine and verify mode, 17 identical errors; second full-repository run `results/full-repo-verify-2`; Design Notes "Second review corrections (Phase 129, 2026-12-03)".) G2. Extend the full-repository verification with a mutation set: the second review's mutated packaged examples (adjacent lists, nested headings in notes, Unicode separators, a list item numbered 10 or higher with notes) and the corpus fixtures, each parsed by the pre-fix engine `491b051d`, the new engine, and the new engine with `VERIFY_HAND_OFFS` on, with byte-identical results and errors required; re-run the full-repository verification at the final commit and record both; state in the plan that a verification is only as wide as its inputs.
- [x] Task 129.140: (Done: final figures quoted or labelled pre-correction in AGENTS.md, CHANGELOG, DEC and plan; `consumed` docstring names the render-path exception; DEC item 5 and a new DEC Updates entry; Current Status; "Decision and implementation" marked superseded; precondition wording; `result` returns; the `<` over-approximation; an entry larger than the bound is not stored, with tests.) D1–D6, S1, S2, I3. Quote the final measured figures everywhere (AGENTS.md, CHANGELOG, DEC, plan) or label older ones as pre-correction (D1); correct the `consumed` claim in the `consume_leading_lines` docstring (D2); align DEC item 5 with Task 125.100 (option C left, no follow-up) (D3); fix the stale Current Status opener (D4); mark the superseded design in "Decision and implementation" and the fix-b-only agreement figure (D5); update the stale precondition wording in `dec/models/v1/body.py` and `_markdown.py` (D6); use `result` for every return value (S1); call the `<` fallback a deliberate over-approximation (S2); do not store cache entries larger than the bound, or document the bound for one oversized entry (I3).
- [x] Task 129.150: (Done: known limitation recorded in Design Notes "Second review corrections" and the DEC consequences; follow-up GitHub issue #288.) I2. Record the pre-existing engine defect (the notes of an ordered item numbered 10 or higher are parsed as an indented code block and fenced, and `consumed` is off by 2) as a known limitation in the plan, kept unchanged by this feature, and open a follow-up GitHub issue for it. (2026-12-04: the known limitation is fixed by feat-288-md-wide-marker-notes.)
- [x] Task 129.160: (Done: gate green; full suite 7,034 passed, 18 skipped; goldens byte-identical; pylint 10.00/10 on `_markdown.py` and the test module; `fix-b3` total 14.45/14.51 s, `feat-l-1` 3.83 s.) Phase-end gate. All model and error goldens byte-identical; `ruff format --check`, `ruff check`, `vulture` and the full test suite green; pylint 10/10 on the changed test and `_markdown.py` modules; `specmgr docs`/`mcp-docs` drift clean; two benchmark runs at the final commit (`results/fix-b3-*`) still meeting ACC-006; the plan, DEC, AGENTS.md and CHANGELOG updated.

#### Phase 131: Rework to Sound Memoization

- [x] Task 131.100: (Done: `src/` equals 491b051d except `_markdown.py`, which adds the bounded render cache `_render_cache` (input -> render of that exact input, the input object itself as value when the render equals it), `_render` (the only `mdformat.text` call) and `clear_normalization_cache`; every precondition is `text == format_text(text)` again; `consume_leading_lines` is the pre-fix body.) Replace the render-free hand-off and the known-normalized assumptions with sound memoization in `src/biz/dfch/specmgr/models/md/_markdown.py`: `format_text` answers only from a bounded cache that maps an input to its own computed `mdformat` render (no output-as-own-normalization entry, no idempotence assumption); `consume_leading_lines` renders the rest with `format_text` exactly as the pre-fix engine did; every precondition checks `text == format_text(text)` again (or an `is_normalized` that is literally that); remove `_known_normalized`, `_needs_render`, `VERIFY_HAND_OFFS` and everything only they need; keep the bounded, lock-guarded, oversize-skipping LRU, `clear_normalization_cache`, and the pre-fix docstring premises restored where they described the render.
- [x] Task 131.110: (Done: `tests/models/md/test_normalization_fast_path.py` renamed to `test_render_cache.py`; cache mechanics, an AST scan that only `_markdown._render` calls `mdformat.text` in `src/`, `consume_leading_lines` equal to its pre-fix definition on 41 cases, warm and with outputs cached, a fixed-seed property test and every corpus hand-off up to 60,000 bytes against that definition, and 19 whole documents (incl. the third review's E1–E3) parsed identically cold, warm, at a one-character bound and by 8 threads with eviction; the hand-off-only tests are removed, their inputs kept as regression cases.) Tests. Keep the cache tests (bound, eviction, oversize, thread accounting, result equals an uncached render, a non-normalized text never passes the precondition); remove or convert the hand-off-only tests; add a test that every engine module calls `format_text` and never `mdformat.text` directly; keep the corpus, golden and property harnesses as regression nets and assert `consume_leading_lines` equals the pre-fix definition; add the third review's documents (`- ***`, entities, tight multi-block items, paragraph-less loose items) to the cache-independence set, parsed with the cache cleared, at tiny bounds and concurrently.
- [x] Task 131.120: (Done: `bin/131-12-01-cache-bound-study.py`, `results/cache-bound-study-2`; bounds 0 to 32 M, 4 M chosen: the smallest within ±2% of the best on both passes, 7.9 MB retained; goldens identical in every variant; Design Notes "Sound memoization".) Re-run the cache-bound study for the sound design and choose the bound by the same rule (smallest footprint within ±2% of the best speed); measure memory as before.
- [x] Task 131.130: (Done at e390f3ea: `bin/131-13-01-verify-sound-memoization.py` → `results/mutation-verify-3`, 587 of 587 documents identical to 491b051d on the cold, warm, one-character and eight-thread sides, 255 of them failing with identical error texts; `results/full-repo-verify-3`, 189 of 189 identical, cold and warm.) Verification. Re-run the mutation verification (plus the third review's E1–E3 documents and its random mutations of all packaged examples) and the full-repository verification at the final commit with new labels: every document byte-identical to the pre-fix engine `491b051d`, including every error text.
- [x] Task 131.140: (Done: `results/fix-a-1`, `fix-a-2` at e390f3ea, load 1.6 to 2.2; total 70.22/69.60 s against 79.75/79.62 s (1.14×), `feat-l-1` 16.3 s (1.26×), every fixture faster (1.02× to 1.51×); revised ACC-006 met.) Benchmark two runs at the final commit (`results/fix-a-1`, `fix-a-2`) on a quiet machine; check the revised ACC-006; record the measured speedup honestly in the plan, the DEC, AGENTS.md and CHANGELOG.
- [x] Task 131.150: (Done: DEC renamed to `3c744957-…-memoize-mdformat-renders-in-the-models-md-parser-a-bounded-c.md` and revised; AGENTS.md feat-286 paragraph and CHANGELOG rewritten; superseded Design Notes marked; third review resolved by withdrawal.) Documentation. Revise DEC 3c744957 to the sound-memoization outcome (title, decision outcome, consequences, considered options with the three reviews' evidence for withdrawing the render-free hand-off, a new Updates entry; rename the file to the slug of the new title); rewrite the AGENTS.md feat-286 paragraph and the CHANGELOG entry; mark the superseded designs in the plan's Design Notes; record the third review's findings as resolved by withdrawal.
- [x] Task 131.160: (Done: goldens and corpus unchanged since 7a2b30b3 and green; `ruff format --check`, `ruff check`, `vulture` clean; full suite 7,023 passed, 18 skipped; pylint 10.00/10 on `_markdown.py`, `test_render_cache.py` and `test_parse_perf_corpus.py`; `specmgr docs`/`mcp-docs` drift clean; `src/` differs from 491b051d only in `_markdown.py`.) Phase-end gate. All 50 model goldens and 9 error goldens byte-identical; `ruff format --check`, `ruff check`, `vulture` and the full test suite green; pylint 10/10 on `_markdown.py` and the changed test modules; `specmgr docs`/`mcp-docs` drift clean; the plan updated.

#### Phase 132: Fourth Review Corrections

- [x] Task 132.100: D1–D6 of the fourth review (documentation only). Current Status says "In review" (D1); Task 125.100 is marked superseded by the Phase 131 decision and issue #289 (D2); REQ-007 is revised together with ACC-006 (D3); the Phase 110 option A experiment is marked as not the shipped option A, and its heading no longer says "decision pending" (D4); one golden-test runtime figure (D5); the plan, DEC and CHANGELOG say that the cache bound counts characters, not bytes, with the measured worst cases (D6).
- [x] Task 132.110: S1. `_MDFORMAT_OPTIONS` (`types.MappingProxyType`) and `_MDFORMAT_EXTENSIONS` (`frozenset`) are read-only, and the `_render_cache` comment states that the cache relies on them and on the installed `mdformat` plugins staying fixed for the life of the process; renders are byte-identical (all goldens green).
- [x] Task 132.120: I2. `TestHandOffsOnTheCorpus` in `tests/models/md/test_render_cache.py` is limited to the fixtures up to 10,000 bytes (from 60,000): since Phase 131 it is a regression net, not the primary proof; the file's serial runtime fell from about 101 s to about 43 s.

#### Phase 130: Verify and Close

- [x] Task 130.100: Sync the docs (`specmgr docs`, `AGENTS.md` if the engine contract changed) and run the full quality gate.
- [x] Task 130.110: (Done 2026-12-03: PR #287 squash-merged to `dev` as `c93ac0ce`, issue #286 closed, status `review` -> `done` in the closeout commit.) (2026-12-02: traceability recorded, status moved to `review`, PR opened. Moving to `done` happens after the merge, per the post-merge bookkeeping SOP 1e6d965c.) Record the traceability list for ACC-001 to ACC-006, refresh Current Status, and move the status through the FSM to done.

## Progress

### Current Status

**As of 2026-12-03**: Closed out, status `done`. PR #287 was squash-merged to `dev` by dfch at 2026-12-03T17:39:07Z as `c93ac0ce` (tree byte-identical to the branch head `53f780e9`; CI green, all 8 checks), and GitHub issue #286 was auto-closed by the merge (2026-12-03T17:39:09Z). What shipped is sound memoization of the `models/md` engine's `mdformat` renders (DEC 3c744957): byte-identical to the pre-fix engine by construction, 1.14× on the frozen corpus (79.7 s -> 70.2 s; `feat-l-1` 20.5 s -> 16.3 s). The squash commit's title on `dev` still says "5.7x faster" (the PR's original title, written for the later withdrawn render-free hand-off); `dev` was deliberately not rewritten, and the PR title and description were corrected after the merge. Follow-ups: issue #289 (tokenize once, linear parse time, the 5× goal) and issue #288 (pre-existing defect; fixed by feat-288-md-wide-marker-notes, 2026-12-04). The closeout satisfies the feat-233-update-release precheck feat-closeout gate for the coming v0.39.0 release window (a non-`done` feat with a merged PR in the window would fail `stage_precheck`). The historical record lives in the dated Updates entries below.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-04 12:30:00.000+01:00 - Note: issue #288 fixed by feat-288

Not a reopening: the status stays `done`. feat-288-md-wide-marker-notes fixes the known limitation of Design Notes (Task 129.150, issue #288), and also corrects the multi-line HTML comment value in list items. The known-limitation paragraph is corrected (`01.` is not affected at model level) and points at the fix; the other #288 mentions carry a short dated note. The historical entries are unchanged.

#### 2026-12-03 18:45:10.000+01:00 - Closeout: PR #287 merged to dev, status review -> done, issue #286 closed

Verified per SOP 1e6d965c:
- `gh pr view 287`: state `MERGED` at 2026-12-03T17:39:07Z, squash `c93ac0ce`, which is the tip of `origin/dev`.
- `git diff 53f780e9 c93ac0ce --stat` is empty, so the squash tree is byte-identical to the branch head.
- Issue #286 was auto-closed by the merge.
- The branch name `feat-286-md-parse-perf` equals the folder id, so the release precheck attributes the delivery to this feature.

Before the merge, a targeted check confirmed the fourth review's corrections (D1–D6, S1, I2), and all 8 CI checks were green.

Known record defect: the squash commit's title on `dev` reads "… (5.7x faster, issue #286)". That is the PR's original title, which was never updated after the render-free hand-off was withdrawn. The shipped speedup is 1.14×. `dev` was deliberately not rewritten (dfch). The PR's title and description were corrected after the merge, and its description now opens with a note on the squash title.

All tasks are ticked, and no phase is deferred. Option C is the separate follow-up issue #289; #288 tracks the pre-existing defect (fixed by feat-288-md-wide-marker-notes, 2026-12-04).

#### 2026-12-03 17:52:13.000+01:00 - Fourth review: no errors; Phase 132 corrections

The fourth `feat-reviewer` review found no errors and no gaps. It compared 1,120 documents with the pre-fix engine under cold, warm, tiny-bound and concurrent cache states, with 0 differences, and re-checked 281,066 cache hits against fresh renders, with 0 bad hits. It considers the PR ready to merge once D1–D6 are corrected.

dfch agreed to correct D1–D6, S1 (read-only `mdformat` options) and I2 (a cheaper corpus hand-off test) in Phase 132, and to leave S2, I1, I3, I4 and I5. Done by the orchestrator: all goldens green, `test_render_cache.py` 101 s → 43 s serial.

#### 2026-12-03 15:35:29.000+01:00 - Phase 131 verified; status → review; pushed for CI and a fourth review

The orchestrator checked Phase 131 independently:
- `git diff 491b051d -- src/` touches only `models/md/_markdown.py` (+156/−2: the render cache and its helpers).
- No frozen fixture or golden file changed since 7a2b30b3.
- The working tree is clean, and no background process is left running.
- The golden, `models/md` and corpus tests pass (515 tests plus 456 subtests).

The status went back to `review`, the branch is pushed to PR #287, and a fourth `feat-reviewer` review follows once CI is green.

#### 2026-12-03 15:27:48.000+01:00 - Phase 131 done: sound memoization; byte-identical by construction; revised ACC-006 met (1.14×)

- **Code (Task 131.100):** the render-free hand-off, the known-normalized set, `is_normalized`, `VERIFY_HAND_OFFS` and every fallback condition are gone. `src/` equals 491b051d except `models/md/_markdown.py`, which adds a bounded, lock-guarded cache of real renders (input → render of that exact input) and `_render`, the only `mdformat.text` call.
- **Tests (Task 131.110):** `tests/models/md/test_render_cache.py` (renamed). The hand-off-only tests are removed; their inputs and the third review's documents are regression cases, parsed identically cold, warm, at a one-character bound and by eight threads.
- **Bound (Task 131.120):** 4 million characters, the smallest within ±2% of the best on both passes (7.9 MB retained).
- **Verification (Task 131.130):** 587 of 587 mutated, third-review and corpus documents and 189 of 189 repository documents identical to 491b051d, 0 differences.
- **Benchmark (Task 131.140):** total 79.75/79.62 s → 70.22/69.60 s (1.14×), `feat-l-1` 20.5 → 16.3 s (1.26×), every fixture faster (1.02× to 1.51×). The revised ACC-006 is met. The 5× of the withdrawn design is issue #289.
- **Documentation (Task 131.150):** DEC 3c744957 revised and renamed, AGENTS.md and CHANGELOG rewritten, superseded Design Notes marked. **Gate (Task 131.160)** green.

#### 2026-12-03 12:21:39.000+01:00 - Third review: shortcut still unsound; decision: sound memoization (Phase 131); issue #289

The third `feat-reviewer` review found three more classes where the new engine differs from the pre-fix engine and depends on cache contents:
- **E1:** `format_text` trusted render outputs that `mdformat` itself does not reproduce (`- ***`, entities), so documents flip between valid and invalid as cache entries are evicted.
- **E2:** tight multi-block list items.
- **E3:** list looseness decided by the cut-off items.

dfch decided on option 2: withdraw the render-free hand-off and all assumptions, and ship a bounded cache of real renders, byte-identical by construction (Phase 131, delegated). ACC-006 is revised accordingly. Follow-up issue #289 tracks the structural fix (tokenize once, linear) for the 5× goal. The status went back to `progress`.

#### 2026-12-03 11:22:09.000+01:00 - Phase 129 verified; status → review; pushed for CI and the third review

The orchestrator checked Phase 129 independently. The working tree is clean. No frozen fixture or golden file changed between 5dd257db and 9d7cfc18. Follow-up issue #288 is open. No background process of the implementer is left running. The golden, `models/md` and corpus tests pass (526 tests plus 392 subtests). The status went back to `review`, the branch is pushed to PR #287, and a third `feat-reviewer` review follows once CI is green.

#### 2026-12-03 11:21:00.000+01:00 - Phase 129 done: second review corrected; phase-end gate green

- **Reproduced first** on 5dd257db with the reviewer's scripts: E1 (adjacent-list markers, foreign line separators; with every known-normalized lookup missing, the adjacent-list examples of `req`, `uc`, `set` and `feat` fail to parse) and E2 (the `set` nested-heading error quotes `  ## Nested heading` instead of the pre-fix `## Nested heading`).
- **129.100 (01757d62):** render fallbacks for the second of two adjacent lists, foreign line separators, and possible link reference definitions (a case of the same class the reviewer's fuzz did not generate).
- **129.110 (392af00c):** render fallback for a first line indented beyond the margin; docstring and AGENTS.md name the `MarkdownSection.get_extent` exception.
- **129.120 (9af9cec4):** cache-independence test (12 whole documents, every known-normalized lookup missing), the randomized property test (4 seeds × 80 documents, 4,278 hand-offs, 2,923 render-free, about 10 s serial), both failing on 5dd257db. The property test found that `mdformat` is not idempotent on a block quote holding a foreign line separator; such renders are no longer recorded as normalized.
- **129.130:** mutation verification, 107 of 107 documents identical across the pre-fix engine, the new engine and verify mode (17 with identical errors); second full-repository verification 189 of 189 repository documents identical, 0 verify failures.
- **129.140 (228d4fb1 and this commit):** no cache entry larger than the bound is stored; `result` returns; the `<` over-approximation; the `consumed` and precondition wording; final figures everywhere; DEC item 5 and a DEC Updates entry; Current Status; superseded design marked.
- **129.150:** known limitation recorded; follow-up issue #288.
- **129.160:** ruff format and check, vulture, the `specmgr docs`/`mcp-docs` drift check clean; pylint 10.00/10 on `_markdown.py` and the test module; full suite 7,034 passed, 18 skipped; all 50 model goldens and 9 error goldens byte-identical. Benchmark `fix-b3-1`/`fix-b3-2` at 228d4fb1: total 14.45/14.51 s, `feat-l-1` 3.83/3.83 s, ACC-006 still met (5.5×).

Status stays `progress`; a third review follows.

#### 2026-12-03 10:02:34.000+01:00 - Second review: E1 (adjacent lists, cache-dependent parse) and E2; Phase 129 added; status → progress

The second `feat-reviewer` review fuzzed 26,594 caller-style cuts against real `mdformat` and compared about 40 mutated examples across both engines.

- **E1:** for adjacent lists (and Unicode line separators), the render-free rest is not normalized. Parse success then depends on whether the known-normalized entry is still cached.
- **E2:** a cut inside a container changes error text compared with the pre-fix engine.
- Also G1, G2, D1–D6, S1, S2 and I1–I3.

Neither bug occurs in the repository or the corpus, so Phase 128 could not see them. dfch chose option 1:
- close the cases with render fallbacks
- add a permanent randomized property test
- extend the verification with mutations
- fix the rest

Phase 129 is delegated, and a third review follows. The status went back to `progress`.

#### 2026-12-03 08:41:19.000+01:00 - Phase 128 done: all 189 repository documents identical; status → review

`bin/128-10-01-verify-all-docs.py` parsed every repository document with the pre-fix engine (`491b051d`) and the new engine (`bba4ddc0`), plus a third run with `VERIFY_HAND_OFFS` on.
- All 189 of 189 documents are identical: 51 `dec`, 109 `feat`, 2 `gol`, 4 `qa`, 14 `req`, 3 `sop`, 1 `sysrs`, 4 `tsk`, 1 `txt`.
- There were 0 verify failures.
- Whole-repository parse CPU time fell from 310.1 s to 65.8 s (4.7×).

Limits: no repository document is broken, so the error path is covered by the mutation goldens only. Types without repository documents are covered by the corpus. The status went back to `review`, and the Phase 127 and 128 commits are pushed to PR #287.

#### 2026-12-03 08:40:00.000+01:00 - Task 127.170 done: phase-end gate green; Phase 127 complete

- ruff format and check, vulture, and the `specmgr docs`/`mcp-docs` drift check are clean. pylint rates `_markdown.py` and the changed tests 10.00/10. The sibling `models/md` modules whose docstrings or precondition lines changed keep their earlier, unrelated pylint messages.
- The full suite passes: 7,023 passed, 18 skipped, in 74 s.
- All 50 model goldens and the 8 original error goldens are byte-identical, and the ninth (Task 127.110) is the only addition.
- Benchmark `fix-b2-1`/`fix-b2-2` at 94d5f137: total 14.20/14.21 s, `feat-l-1` 3.75/3.74 s, so ACC-006 is still met. `feat-l-1` is 6.5% slower than fix-b because of G2 (Design Notes "Post-fix measurement").

#### 2026-12-03 08:20:00.000+01:00 - Tasks 127.100 to 127.160 done: review corrections

- **E1, D3 (127.100):** the hand-off dedents only when there is a margin, at most that margin per line, so whitespace-only lines inside fences and comments stay. Comparing with real renders found two more cases the line operations cannot reproduce: a continuation indented by four or more (notes of `10.`/`01.` items) and an HTML block in a continuation. These two are now rendered, exactly as before the fix. Design Notes "Review corrections".
- **G1, I3 (127.110):** 25 table-driven hand-off cases against uncached renders, all equal; 3 non-boundary cuts documented as differing (no caller makes them). New error golden `set-code-block-in-item-notes` (line 33), recorded alone; the 8 existing entries are byte-identical.
- **G2 (127.120):** `format_text` returns computed renders only. Engine-asserted facts are in a separate bounded set read only by `is_normalized`, which all precondition sites use.
- **G3, S1, S2, S3 (127.130):** oversize and multi-thread accounting tests; an already-normalized input is stored once; `clear_normalization_cache()`; the corpus check runs through `parse_<d>`.
- **I1 (127.140):** cache bound study. Every bound from 1 to 32 M is equally fast within ±2%, and clearing per parse is 6% slower. 1 M per structure chosen: 3.9 MB retained instead of 39.7 MB, RSS 30 MB lower.
- **I2 (127.150):** `VERIFY_HAND_OFFS`, on in the tests.
- **D1 to D6 (127.160):** `feat-l-1` 3.5 s, baseline CPU totals 79.75/79.62 s, real memory figures, sibling docstrings, Current Status, relational type wording, golden runtime (about 16 s), six line-numbered error messages, all in the plan, the DEC (new Updates entry), AGENTS.md and CHANGELOG.md.

All 50 model goldens and the 8 original error goldens are byte-identical after every change.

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

Two full benchmark runs at 88e338c5 on a quiet machine: sums of CPU medians 79.75 s and 79.62 s (corrected 2026-12-03; 79.81 s and 79.90 s are the wall-time sums), noise band ±2%. The largest feature README takes 20.5 s and the 200-unit synthetic documents 4 to 9 s. Per doubling of modelled items, time grows by 2.2 to 3.6 times, heading towards quadratic. The earlier probe and build timings were measured under load from other sessions and are 5 to 10 times too high in absolute terms. Design Notes "Baseline" corrects them, and only their growth shape stands. While reading the hot path for Phase 110, it turned out that `model_dump_json()` leaves out the private `_line`/`_path`/`_value` attributes, so Task 110.120's golden walks the model tree instead (REQ-006 updated).

#### 2026-12-02 15:07:07.000+01:00 - Task 100.130 done: benchmark script

The benchmark script `bin/100-13-01-bench-parse.py` is in place; Design Notes "Measurement method" describes it. Its primary metric is process CPU time rather than wall time, because the machine is shared (load average 13 to 25 on 24 logical CPUs while this phase was worked on). A smoke run on the `req` fixtures already showed the difference: `req-m-1` took 0.175 s CPU against 0.315 s wall.

#### 2026-12-02 14:25:21.000+01:00 - Task 100.120 done: corpus hash guard

`tests/test_parse_perf_corpus.py` checks the manifest against the fixtures and never parses one, so it takes about 1.5 s:
- every entry has all keys, and names, files, counters and sentinels are unique
- every fixture's sha256, byte count and line count match the manifest
- the directory holds exactly the manifest's files
- every markdown whole-body type is covered
- every file follows the naming rule
- every frontmatter `id` equals its recorded sentinel
- no corpus file has a `.md` extension
- the `specmgr-lint` hook's `files:` pattern, read from `.pre-commit-config.yaml`, matches no corpus path

ACC-002 manual check: one changed byte in `req-s-1.mdtxt` made the hash subtest fail. The file was restored with `git checkout`.

The first commit attempt failed one existing test, `tests/commands/test_lint.py::TestLintNoSweepOnCommitPath::test_no_sweep_invocation_in_hook_ci_or_tests`. That test scans every file under `tests/` for a lint-sweep command line. `feat-l-1.mdtxt` is a verbatim copy of the feat-245 README, which quotes such commands in prose. The test now excludes `tests/fixtures/parse-perf/`, with a comment explaining why: the corpus is never-executed document data and is immutable by design. Editing the fixture instead would break the corpus rules.

#### 2026-12-02 12:02:00.000+01:00 - Task 100.110 done: frozen corpus built

`bin/100-11-01-build-corpus.py` wrote 50 fixtures to `tests/fixtures/parse-perf/` (`<type>-<size-class>-1.mdtxt`, about 1.1 MB) and `MANIFEST.json` (source path and commit, sentinel id, sha256, bytes, lines, `md_block_tokens`, `model_nodes`). Every markdown whole-body type is covered. Every fixture parses, every frontmatter id is a sentinel, and every hash matches. The synthetic variants changed from one byte-sized variant (about 40 KB) to a series of unit counts (25/50/100/200), because a 40 KB list would take tens of minutes to parse (Design Notes "Synthetic series"). First observations are in Design Notes "Corpus build observations": cost follows modelled items × remaining text length, roughly quadratic.

#### 2026-12-02 11:35:57.000+01:00 - Created

Feature folder created for GitHub issue #286. The initial probe shows super-linear parse time (0.7 s at 2.9 KB, 126 s at 279 KB for `feat` READMEs). In a profile of the largest document, `format_text` is called 1,554 times in one parse and accounts for about 87% of the runtime. The plan runs Exploration (frozen, renamed corpus with sentinel ids, a hash-guarded manifest, node counts, a baseline through `validate`), then Analysis, then a fix that leaves parse results byte-identical.
