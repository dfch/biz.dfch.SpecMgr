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

"""feat-286 Task 100.100 -- initial parse-time probe (not the frozen baseline).

Times the generic ``validate(type, content, full=True)`` tool over a few
documents of different sizes and, optionally, prints a cProfile summary of the
largest one. This is the probe that produced the numbers in the plan's
"Initial Probe" design note; it reads LIVE documents, so its results drift as
those documents change. The reproducible baseline is the frozen corpus built
in Phase 100 (Task 100.110 ff.).

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/100-10-01-probe-parse-time.py
    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/100-10-01-probe-parse-time.py \
        --type dec --profile docs/dec/en/ab/<file>.md

Without explicit paths, it picks the smallest, median, p90 and largest feature
README under ``.specmgr/feat/``.
"""

from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import time
from pathlib import Path

from biz.dfch.specmgr.general.tools.validate import validate


def _default_paths() -> list[Path]:
    """Return the smallest/median/p90/largest feature READMEs, by byte size."""
    files = sorted(Path(".specmgr/feat").glob("*/README.md"), key=lambda p: p.stat().st_size)
    assert files, "no feature READMEs found -- run from the repository root"
    result = [files[0], files[len(files) // 2], files[int(len(files) * 0.9)], files[-1]]
    return result


def _time_one(doc_type: str, path: Path) -> float:
    """Validate one document once and return the elapsed wall time in seconds."""
    content = path.read_text(encoding="utf-8")
    start = time.perf_counter()
    outcome = validate(type=doc_type, content=content, full=True)
    result = time.perf_counter() - start
    valid = getattr(outcome, "valid", None)
    lines = content.count("\n")
    print(f"{path.stat().st_size:>8} B {lines:>6} lines {result * 1000:>10.0f} ms valid={valid} {path}")
    return result


def _profile_one(doc_type: str, path: Path, top: int) -> None:
    """Print the ``top`` cumulative-time entries of one validate call."""
    content = path.read_text(encoding="utf-8")
    profiler = cProfile.Profile()
    profiler.enable()
    validate(type=doc_type, content=content, full=True)
    profiler.disable()
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).sort_stats("cumulative").print_stats(top)
    print(stream.getvalue())


def main() -> None:
    """Parse the command line, time each document, optionally profile the largest."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", type=Path, help="documents to time (default: feat size samples)")
    parser.add_argument("--type", default="feat", help="specmgr document type passed to validate (default: feat)")
    parser.add_argument("--profile", action="store_true", help="also cProfile the largest document")
    parser.add_argument("--top", type=int, default=25, help="number of profile entries to print")
    args = parser.parse_args()

    paths = args.paths or _default_paths()
    for path in paths:
        _time_one(args.type, path)
    if args.profile:
        _profile_one(args.type, max(paths, key=lambda p: p.stat().st_size), args.top)


if __name__ == "__main__":
    main()
