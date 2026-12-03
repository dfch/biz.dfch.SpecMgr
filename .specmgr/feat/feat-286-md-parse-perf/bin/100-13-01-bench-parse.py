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

"""feat-286 Task 100.130 -- benchmark the md parser over the frozen corpus.

Measures every fixture of ``tests/fixtures/parse-perf/`` (``MANIFEST.json``)
through the generic ``validate(type, content, full=True)`` tool -- disk-free and
id-free, input is text (REQ-003). Before measuring, it checks every fixture's
sha256 against the manifest and refuses to run on a changed corpus.

Per fixture: ``--repeats`` timed runs, each measured as process CPU time
(``time.process_time``, the primary metric: barely affected by other processes)
and wall time (``time.perf_counter``); the medians and minima, and the CPU
median per model node. A fixture whose first run
takes longer than ``--repeat-cap`` seconds is not repeated (its single run is
recorded and marked), so one run over the corpus stays within reach.

Output (``--out-dir``, default this feature folder's ``results/``):
``<label>.json`` (environment + every run) and ``<label>.md`` (a table). The
environment records the commit, a dirty-tree flag, Python, platform, CPU model,
CPU count and the 1-minute load average at start and end, because single runs
swing a lot under CPU contention: run on an otherwise idle machine. Every timed run starts
from an empty ``models/md`` normalization cache (feat-286 Phase 120), so it measures a cold
parse that is comparable with the pre-cache baseline.

``--profile NAME`` (repeatable) prints a cProfile summary for those fixtures
after the timed runs (profiled runs are never part of the timings).

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/100-13-01-bench-parse.py \\
        --label baseline-1 [--repeats 3] [--repeat-cap 30] [--only 'rsk-*'] [--profile feat-l-1]
"""

from __future__ import annotations

import argparse
import cProfile
import fnmatch
import hashlib
import io
import json
import os
import platform
import pstats
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

CORPUS_DIR = Path("tests/fixtures/parse-perf")
MANIFEST = CORPUS_DIR / "MANIFEST.json"
DEFAULT_OUT_DIR = Path(".specmgr/feat/feat-286-md-parse-perf/results")


def _git(*args: str) -> str:
    """Run a git command and return its stripped stdout."""
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def _cpu_model() -> str:
    """Return the CPU model name (Linux ``/proc/cpuinfo``), else ``platform.processor()``."""
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def _load_average() -> float | None:
    """Return the 1-minute load average, or ``None`` where unavailable."""
    try:
        result = os.getloadavg()[0]
    except (AttributeError, OSError):
        result = None
    return result


def _environment() -> dict:
    """Describe the machine and the code under test."""
    result = {
        "commit": _git("rev-parse", "HEAD"),
        "dirty_src": bool(_git("status", "--porcelain", "--", "src")),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_model": _cpu_model(),
        "cpu_count": os.cpu_count(),
        "loadavg_1m_start": _load_average(),
        "started": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    return result


def _load_corpus(only: list[str]) -> list[tuple[dict, str]]:
    """Return ``(entry, text)`` for every selected fixture, smallest first, after the hash check."""
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    result = []
    for entry in sorted(entries, key=lambda e: (e["bytes"], e["name"])):
        if only and not any(fnmatch.fnmatch(entry["name"], pattern) for pattern in only):
            continue
        data = (CORPUS_DIR / entry["file"]).read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        assert actual == entry["sha256"], f"{entry['name']}: corpus changed (sha256 {actual}) -- refusing to measure"
        result.append((entry, data.decode("utf-8")))
    assert result, "no fixture selected"
    return result


def _clear_normalization_cache() -> None:
    """Empty the ``models/md`` normalization caches (feat-286), if this parser has them.

    Every timed run measures a cold parse: without this, runs 2..n of a fixture would be
    answered from what run 1 cached, which is not comparable with the pre-cache baseline. Uses
    the parser's own ``clear_normalization_cache()`` (feat-286 Task 127.130); a parser without
    it (the baseline commits, which have no cache) is left untouched. Commit 186adffc had the
    cache but not the helper: re-measuring it needs this script from that commit.
    """
    from biz.dfch.specmgr.models.md import _markdown

    clear = getattr(_markdown, "clear_normalization_cache", None)
    if clear is not None:
        clear()


def _validate_once(validate, entry: dict, text: str) -> tuple[float, float]:
    """Validate one fixture once, from a cold normalization cache; return ``(wall, cpu)`` seconds.

    ``cpu`` is the process CPU time (``time.process_time``): far less sensitive to other
    processes competing for cores than wall time, so it is the primary comparison metric.
    Asserts that the fixture is valid.
    """
    _clear_normalization_cache()
    wall_start, cpu_start = time.perf_counter(), time.process_time()
    outcome = validate(type=entry["type"], content=text, full=True)
    result = (time.perf_counter() - wall_start, time.process_time() - cpu_start)
    assert outcome.valid, f"{entry['name']}: not valid: {outcome.errors}"
    return result


def _profile(validate, entry: dict, text: str, top: int) -> str:
    """Return the cumulative-time cProfile summary of one validate call."""
    profiler = cProfile.Profile()
    profiler.enable()
    validate(type=entry["type"], content=text, full=True)
    profiler.disable()
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).sort_stats("cumulative").print_stats(top)
    result = stream.getvalue()
    return result


def _markdown(report: dict) -> str:
    """Render the report as a Markdown table plus an environment header."""
    env = report["environment"]
    lines = [
        f"# Parse benchmark: {report['label']}",
        "",
        f"- Commit: `{env['commit']}` (src dirty: {env['dirty_src']})",
        f"- Python {env['python']} on {env['platform']}",
        f"- CPU: {env['cpu_model']} ({env['cpu_count']} logical)",
        f"- Load average (1 min): start {env['loadavg_1m_start']}, end {env['loadavg_1m_end']}",
        f"- Started {env['started']}; repeats {report['repeats']}, repeat cap {report['repeat_cap']} s",
        f"- Total of medians over {len(report['fixtures'])} fixtures: CPU {report['total_cpu_median_s']:.2f} s, "
        f"wall {report['total_median_s']:.2f} s",
        "",
        "| Fixture | Bytes | Block tokens | Model nodes | Runs | CPU median (s) | CPU min (s) | Wall median (s) "
        "| CPU per node (ms) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["fixtures"]:
        lines.append(
            f"| `{row['name']}` | {row['bytes']:,} | {row['md_block_tokens']} | {row['model_nodes']} | "
            f"{len(row['runs_s'])}{'*' if row['capped'] else ''} | {row['cpu_median_s']:.3f} | "
            f"{row['cpu_min_s']:.3f} | {row['median_s']:.3f} | {row['cpu_median_per_node_ms']:.2f} |"
        )
    lines += ["", "`*`: first run exceeded the repeat cap, so the fixture ran once.", ""]
    result = "\n".join(lines)
    return result


def main() -> None:
    """Parse the command line, measure the corpus, write the JSON and Markdown results."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", required=True, help="result file stem, e.g. baseline-1")
    parser.add_argument("--repeats", type=int, default=3, help="timed runs per fixture (default: 3)")
    parser.add_argument("--repeat-cap", type=float, default=30.0, help="no repeats when the first run exceeds this")
    parser.add_argument("--only", action="append", default=[], help="fnmatch pattern on fixture names (repeatable)")
    parser.add_argument("--profile", action="append", default=[], help="fixture name to cProfile (repeatable)")
    parser.add_argument("--top", type=int, default=30, help="profile entries to print")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="result directory")
    args = parser.parse_args()
    assert args.repeats >= 1, "--repeats must be at least 1"
    json_path = args.out_dir / f"{args.label}.json"
    md_path = args.out_dir / f"{args.label}.md"
    assert not json_path.exists() and not md_path.exists(), f"results for label {args.label!r} exist already"

    corpus = _load_corpus(args.only)
    environment = _environment()

    from biz.dfch.specmgr.general.tools.validate import validate  # imported late: heavy, registers MCP surface

    # Warm-up: imports, lazy tables and first-call costs must not land on the first fixture.
    warm_entry, warm_text = corpus[0]
    _validate_once(validate, warm_entry, warm_text)

    rows = []
    for entry, text in corpus:
        runs = [_validate_once(validate, entry, text)]
        capped = runs[0][0] > args.repeat_cap
        if not capped:
            runs += [_validate_once(validate, entry, text) for _ in range(args.repeats - 1)]
        walls = [wall for wall, _ in runs]
        cpus = [cpu for _, cpu in runs]
        median = statistics.median(walls)
        cpu_median = statistics.median(cpus)
        row = {
            "name": entry["name"],
            "type": entry["type"],
            "size_class": entry["size_class"],
            "bytes": entry["bytes"],
            "md_block_tokens": entry["md_block_tokens"],
            "model_nodes": entry["model_nodes"],
            "runs_s": walls,
            "cpu_runs_s": cpus,
            "capped": capped,
            "median_s": median,
            "min_s": min(walls),
            "cpu_median_s": cpu_median,
            "cpu_min_s": min(cpus),
            "cpu_median_per_node_ms": 1000.0 * cpu_median / entry["model_nodes"],
        }
        rows.append(row)
        print(
            f"{entry['name']:<16} {entry['bytes']:>8} B  cpu {cpu_median:9.3f} s  wall {median:9.3f} s  "
            f"runs {len(runs)}",
            flush=True,
        )

    environment["loadavg_1m_end"] = _load_average()
    report = {
        "label": args.label,
        "repeats": args.repeats,
        "repeat_cap": args.repeat_cap,
        "environment": environment,
        "total_median_s": sum(row["median_s"] for row in rows),
        "total_cpu_median_s": sum(row["cpu_median_s"] for row in rows),
        "fixtures": rows,
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_markdown(report), encoding="utf-8")
    print(f"wrote {json_path} and {md_path}; total of medians {report['total_median_s']:.2f} s", flush=True)

    by_name = {entry["name"]: (entry, text) for entry, text in corpus}
    for name in args.profile:
        assert name in by_name, f"--profile {name}: not a selected fixture"
        print(f"\n=== cProfile {name}\n{_profile(validate, *by_name[name], args.top)}", flush=True)


if __name__ == "__main__":
    main()
