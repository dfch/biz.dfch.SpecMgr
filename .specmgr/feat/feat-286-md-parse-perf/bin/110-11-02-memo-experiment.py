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

"""feat-286 Task 110.110 -- experiment: fix option A, memoized ``mdformat`` (no ``src/`` change).

Option A keeps the engine exactly as it is and only makes repeated renders
cheap: a wrapper on ``mdformat.text`` (the only call site is
``models/md/_markdown.format_text``)

- returns its input unchanged when the input is a string ``mdformat`` itself
  produced earlier in this parse (``mdformat`` output is idempotent -- checked
  for every such hit with ``--verify``), which makes every
  ``text == format_text(text)`` precondition check a hash lookup, and
- caches input -> output for repeated identical inputs.

A fresh slice handed on by ``consume_leading_lines`` is a new string, so it is
still rendered: option A removes the checks, not the hand-off renders, and the
total stays O(nodes x length) with a smaller constant.

For every selected fixture: CPU-time median of ``--repeats`` parses with the
wrapper, the baseline median (``results/baseline-{1,2}.json``), the speedup, and
whether the parse still matches its model golden (``tests/test_parse_perf_golden.py``).

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/110-11-02-memo-experiment.py \\
        [--only PATTERN ...] [--repeats 3] [--verify]
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import statistics
import sys
import time
from pathlib import Path

import mdformat

RESULTS = Path(".specmgr/feat/feat-286-md-parse-perf/results")
DEFAULT_ONLY = ["feat-l-1", "feat-p90-1", "qa-l-1", "sop-l-1", "*-n0200-1", "req-s-1"]

_MEMO: dict = {"known": set(), "cache": {}, "verify": False, "hits": 0, "renders": 0}


def _memoizing(original):
    """Wrap ``mdformat.text``: known-normalized inputs and repeated inputs skip the render."""

    def wrapper(md: str, *args, **kwargs):
        if md in _MEMO["known"]:
            _MEMO["hits"] += 1
            if _MEMO["verify"]:
                assert original(md, *args, **kwargs) == md, "mdformat output is not idempotent here"
            return md
        cached = _MEMO["cache"].get(md)
        if cached is not None:
            _MEMO["hits"] += 1
            return cached
        _MEMO["renders"] += 1
        output = original(md, *args, **kwargs)
        _MEMO["cache"][md] = output
        _MEMO["known"].add(output)
        return output

    return wrapper


def _reset() -> None:
    """Start every parse with an empty memo (no cross-parse benefit is measured)."""
    _MEMO["known"].clear()
    _MEMO["cache"].clear()
    _MEMO["hits"] = 0
    _MEMO["renders"] = 0


def main() -> None:
    """Measure option A on the selected fixtures and check them against their goldens."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", action="append", default=[], help="fnmatch pattern on fixture names")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--verify", action="store_true", help="re-render every memo hit and assert idempotence")
    args = parser.parse_args()
    _MEMO["verify"] = args.verify

    sys.path.insert(0, str(Path.cwd()))
    from tests.test_parse_perf_golden import _MODELS_DIR, _manifest, model_golden

    from biz.dfch.specmgr.general.tools.validate import validate

    mdformat.text = _memoizing(mdformat.text)

    # Baseline per fixture: the mean of the two baseline runs' CPU medians.
    runs_by_name: dict[str, list[float]] = {}
    for i in (1, 2):
        for row in json.loads((RESULTS / f"baseline-{i}.json").read_text(encoding="utf-8"))["fixtures"]:
            runs_by_name.setdefault(row["name"], []).append(row["cpu_median_s"])
    base = {name: statistics.mean(values) for name, values in runs_by_name.items()}

    patterns = args.only or DEFAULT_ONLY
    entries = [e for e in _manifest() if any(fnmatch.fnmatch(e["name"], p) for p in patterns)]
    total_base = total_new = 0.0
    for entry in sorted(entries, key=lambda e: e["bytes"]):
        text = (Path("tests/fixtures/parse-perf") / entry["file"]).read_text(encoding="utf-8")
        _reset()
        validate(type=entry["type"], content=text, full=True)  # warm-up
        runs = []
        for _ in range(args.repeats):
            _reset()
            start = time.process_time()
            outcome = validate(type=entry["type"], content=text, full=True)
            runs.append(time.process_time() - start)
            assert outcome.valid
        renders, hits = _MEMO["renders"], _MEMO["hits"]
        _reset()
        expected = json.loads((_MODELS_DIR / f"{entry['name']}.json").read_text(encoding="utf-8"))
        actual = model_golden(entry)
        same = all(
            expected[key] == actual[key] for key in ("nodes", "model_dump_sha256", "render_sha256", "fixture_sha256")
        )
        median = statistics.median(runs)
        total_base += base[entry["name"]]
        total_new += median
        print(
            f"{entry['name']:<14} base {base[entry['name']]:7.3f} s  memo {median:7.3f} s  "
            f"x{base[entry['name']] / median:5.2f}  renders {renders:>5} hits {hits:>5}  "
            f"golden {'OK' if same else 'DIFF'}",
            flush=True,
        )
    print(f"TOTAL          base {total_base:7.3f} s  memo {total_new:7.3f} s  x{total_base / total_new:5.2f}")


if __name__ == "__main__":
    main()
