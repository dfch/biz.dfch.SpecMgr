# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""feat-286 Task 127.140 -- measure speed and memory of the normalization caches per bound.

Superseded by ``131-12-01-cache-bound-study.py`` (Task 131.120): this script measures the two
structures of the withdrawn render-free design (``_normalization_cache`` and ``_known_normalized``,
removed in feat-286 Phase 131) and does not run on the Phase 131 engine; it is kept as the
record behind ``results/cache-bound-study.{json,md}``.

Variants: both caches of ``models/md/_markdown.py`` (the render cache and the known-normalized set)
bounded to 1, 2, 4, 8, 16 or 32 million characters each, plus ``clear-per-parse``: the default
bound, with both caches cleared at the end of every document parse (prototyped here by wrapping
the model-level ``parse_<d>`` functions; one ``parse_<d>`` call runs exactly one root
``from_text``). The variants are applied at runtime; ``src/`` is not changed.

Every variant is measured in fresh processes, so no variant inherits another one's memory:

- ``time`` workers (two per variant, run 1 in variant order, run 2 in reverse order):
  - the **server pass**: one process parses the whole corpus once, smallest fixture first,
    without clearing between documents (as a long-running server would); total process CPU time;
  - then the process RSS (``VmRSS``) and the characters and bytes the caches retain;
  - the **cold pass**: every fixture parsed once more from empty caches (as the benchmark
    measures); total CPU time, and ``feat-l-1`` on its own;
  - run 1 also checks every model golden (``tests/test_parse_perf_golden.py``) under the variant.
- one ``memory`` worker per variant: the server pass under ``tracemalloc``: peak, the memory
  still allocated after the pass (retained), and the part of it the caches account for (freed
  when they are cleared).

Results: ``results/cache-bound-study.{json,md}`` (refuses to overwrite).

Usage (from the repository root, on a quiet machine)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/127-14-01-cache-bound-study.py
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

FEATURE_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = FEATURE_DIR / "results"
LABEL = "cache-bound-study"
MILLION = 1_000_000
BOUNDS = (1, 2, 4, 8, 16, 32)
VARIANTS = tuple(f"bound-{bound}m" for bound in BOUNDS) + ("clear-per-parse",)
LARGEST = "feat-l-1"


# --- worker side ---------------------------------------------------------------------------------


def _rss_bytes() -> int:
    """The current resident set size of this process (``VmRSS``), in bytes."""
    for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) * 1024
    raise AssertionError("no VmRSS")


def _setup(variant: str):
    """Import the parser, apply the variant, and return ``(parse(entry) -> model, entries, golden_module)``."""
    sys.path.insert(0, str(Path.cwd()))
    from biz.dfch.specmgr.models.md import _markdown
    from tests import test_parse_perf_golden as golden

    bound = 32 * MILLION if variant == "clear-per-parse" else int(variant.split("-")[1][:-1]) * MILLION
    _markdown._normalization_cache.max_chars = bound
    _markdown._known_normalized.max_chars = bound

    def parse(entry: dict):
        text = golden._fixture_text(entry)
        result = golden._parse_fn(entry["type"])(text)
        if variant == "clear-per-parse":
            _markdown.clear_normalization_cache()
        return result

    entries = sorted(golden._manifest(), key=lambda e: (e["bytes"], e["name"]))
    # warm-up: imports and lazy tables, then start from empty caches
    parse(entries[0])
    _markdown.clear_normalization_cache()
    return parse, entries, golden, _markdown


def _retained(markdown) -> dict:
    """Characters and ``sys.getsizeof`` bytes held by both caches."""
    total_chars = 0
    total_bytes = 0
    entries = 0
    for lru in (markdown._normalization_cache, markdown._known_normalized):
        assert lru.chars == sum(lru.size(k, v) for k, v in lru.entries.items())
        total_chars += lru.chars
        total_bytes += sys.getsizeof(lru.entries)
        for key, value in lru.entries.items():
            total_bytes += sys.getsizeof(key) + (0 if value is key else sys.getsizeof(value))
        entries += len(lru.entries)
    result = {
        "chars": total_chars,
        "bytes": total_bytes,
        "entries": entries,
        "render_cache_chars": markdown._normalization_cache.chars,
        "known_set_chars": markdown._known_normalized.chars,
    }
    return result


def worker_time(variant: str, check_goldens: bool) -> dict:
    """Server pass, retained memory, cold pass, optional golden check."""
    parse, entries, golden, markdown = _setup(variant)
    rss_before = _rss_bytes()

    start = time.process_time()
    for entry in entries:
        parse(entry)
    server_cpu = time.process_time() - start
    rss_after = _rss_bytes()
    retained = _retained(markdown)

    cold = {}
    for entry in entries:
        markdown.clear_normalization_cache()
        start = time.process_time()
        parse(entry)
        cold[entry["name"]] = time.process_time() - start

    goldens_ok = None
    if check_goldens:
        markdown.clear_normalization_cache()
        mismatches = []
        for entry in entries:
            expected = json.loads((golden._MODELS_DIR / f"{entry['name']}.json").read_text(encoding="utf-8"))
            actual = golden.model_golden(entry)  # parse plus str(body)
            if variant == "clear-per-parse":
                markdown.clear_normalization_cache()
            same = (
                expected["nodes"] == actual["nodes"]
                and expected["model_dump_sha256"] == actual["model_dump_sha256"]
                and expected["render_sha256"] == actual["render_sha256"]
            )
            if not same:
                mismatches.append(entry["name"])
        goldens_ok = {"checked": len(entries), "mismatches": mismatches}

    result = {
        "server_cpu": server_cpu,
        "rss_before": rss_before,
        "rss_after_server_pass": rss_after,
        "retained": retained,
        "cold_cpu_total": sum(cold.values()),
        "cold_cpu_largest": cold[LARGEST],
        "cold_cpu": cold,
        "goldens": goldens_ok,
    }
    return result


def worker_memory(variant: str) -> dict:
    """Server pass under ``tracemalloc``: peak, retained, and the part held by the caches."""
    import tracemalloc

    parse, entries, _golden, markdown = _setup(variant)
    tracemalloc.start()
    base, _ = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    for entry in entries:
        parse(entry)
    current, peak = tracemalloc.get_traced_memory()
    retained = _retained(markdown)
    markdown.clear_normalization_cache()
    after_clear, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    result = {
        "tracemalloc_peak": peak - base,
        "tracemalloc_retained": current - base,
        "tracemalloc_retained_by_caches": current - after_clear,
        "retained": retained,
    }
    return result


# --- parent side ---------------------------------------------------------------------------------


def _run_worker(args: list[str]) -> dict:
    """Run one worker in a fresh process and return its JSON result."""
    completed = subprocess.run(
        [sys.executable, __file__, "--worker", *args], check=True, capture_output=True, text=True
    )
    result = json.loads(completed.stdout.strip().splitlines()[-1])
    return result


def _load() -> float:
    """The 1-minute load average."""
    result = os.getloadavg()[0]
    return result


def _mb(value: float) -> str:
    """Format a byte count in MB."""
    return f"{value / MILLION:.1f}"


def _table(results: dict) -> str:
    """The Markdown table of all variants."""
    lines = [
        "| Variant | Server pass CPU s (run 1 / 2) | Cold pass CPU s (run 1 / 2) | `feat-l-1` cold s | "
        "Retained chars (M) | Retained bytes (MB) | RSS after pass (MB) | tracemalloc peak (MB) | "
        "tracemalloc retained (MB) | of which caches (MB) | Goldens |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for variant in VARIANTS:
        runs = results[variant]["time"]
        memory = results[variant]["memory"]
        goldens = runs[0]["goldens"]
        lines.append(
            f"| {variant} | {runs[0]['server_cpu']:.2f} / {runs[1]['server_cpu']:.2f} | "
            f"{runs[0]['cold_cpu_total']:.2f} / {runs[1]['cold_cpu_total']:.2f} | "
            f"{runs[0]['cold_cpu_largest']:.2f} / {runs[1]['cold_cpu_largest']:.2f} | "
            f"{runs[0]['retained']['chars'] / MILLION:.2f} | {_mb(runs[0]['retained']['bytes'])} | "
            f"{_mb(runs[0]['rss_after_server_pass'])} | {_mb(memory['tracemalloc_peak'])} | "
            f"{_mb(memory['tracemalloc_retained'])} | {_mb(memory['tracemalloc_retained_by_caches'])} | "
            f"{'identical' if not goldens['mismatches'] else 'DIFF ' + ','.join(goldens['mismatches'])} "
            f"({goldens['checked']}) |"
        )
    result = "\n".join(lines) + "\n"
    return result


def main() -> None:
    """Parent: run every worker, write the results; worker: measure one variant."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--worker", nargs="+", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.worker:
        mode, variant = args.worker[0], args.worker[1]
        if mode == "time":
            outcome = worker_time(variant, check_goldens=args.worker[2] == "goldens")
        else:
            outcome = worker_memory(variant)
        print(json.dumps(outcome))
        return

    json_path, md_path = RESULTS_DIR / f"{LABEL}.json", RESULTS_DIR / f"{LABEL}.md"
    assert not json_path.exists() and not md_path.exists(), f"{LABEL}: results exist -- refusing to overwrite"
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], check=True, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src"], check=True, capture_output=True, text=True)
    meta = {
        "commit": commit.stdout.strip(),
        "src_dirty": bool(dirty.stdout.strip()),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "load_start": _load(),
    }
    results: dict = {variant: {"time": [], "memory": None} for variant in VARIANTS}
    started = time.perf_counter()
    for run, order in ((1, VARIANTS), (2, tuple(reversed(VARIANTS)))):
        for variant in order:
            load = _load()
            outcome = _run_worker(["time", variant, "goldens" if run == 1 else "-"])
            outcome["load_at_start"] = load
            results[variant]["time"].append(outcome)
            print(
                f"run {run} {variant}: server {outcome['server_cpu']:.2f} s, cold {outcome['cold_cpu_total']:.2f} s, "
                f"retained {outcome['retained']['chars'] / MILLION:.2f} M chars, load {load:.1f}",
                flush=True,
            )
    for variant in VARIANTS:
        results[variant]["memory"] = _run_worker(["memory", variant])
        print(f"memory {variant}: peak {_mb(results[variant]['memory']['tracemalloc_peak'])} MB", flush=True)
    meta["load_end"] = _load()
    meta["elapsed_s"] = time.perf_counter() - started
    json_path.write_text(json.dumps({"meta": meta, "results": results}, indent=1) + "\n", encoding="utf-8")
    md_path.write_text(
        f"# Cache bound study ({meta['commit']}, Python {meta['python']}, load {meta['load_start']:.1f} -> "
        f"{meta['load_end']:.1f})\n\n" + _table(results),
        encoding="utf-8",
    )
    print(_table(results))


if __name__ == "__main__":
    main()
