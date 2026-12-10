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

"""feat-286 Task 110.110 -- experiment: fix option B, memo + cheap rest hand-off (no ``src/`` change).

Option B = option A (memoized ``mdformat``, see ``110-11-02``) plus one change at
the single quadratic site: ``consume_leading_lines`` hands on the rest of an
already-normalized text WITHOUT re-rendering it. The rest is the remaining
lines, dedented (a list item hands on its indented continuation), with leading
blank lines removed and exactly one final newline -- the only changes the real
render made at this site over the whole corpus (``110-11-01``). The cheap
rest is registered as known-normalized, so the next precondition check on it is
a lookup. Each node's own slice is still rendered (that cost is linear in the
document), so the dedent and ordered-list renumbering cases stay exact.

Every selected fixture is checked against its model golden; with ``--verify``
each cheap rest is also compared with a real render and every mismatch is
printed. Runs the error-golden mutations too (``--errors``), since line
references are computed from the hand-off.

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/110-11-03-strip-rest-experiment.py \\
        [--only PATTERN ...] [--repeats 3] [--verify] [--errors]
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import statistics
import sys
import time
from pathlib import Path

import textwrap

import mdformat

RESULTS = Path(".specmgr/feat/feat-286-md-parse-perf/results")
MD_MODULES = ("markdown_str", "markdown_section", "markdown_paragraph", "markdown_list_item", "markdown_block_quote")

_MEMO: dict = {"known": set(), "cache": {}}
_VERIFY: dict = {"on": False, "checked": 0, "mismatch_count": 0, "mismatches": []}


def _memoizing(original):
    """Option A: known-normalized inputs and repeated inputs skip the render."""

    def wrapper(md: str, *args, **kwargs):
        if md in _MEMO["known"]:
            return md
        cached = _MEMO["cache"].get(md)
        if cached is not None:
            return cached
        output = original(md, *args, **kwargs)
        _MEMO["cache"][md] = output
        _MEMO["known"].add(output)
        return output

    return wrapper


def _cheap_consume_leading_lines(format_text):
    """Option B's ``consume_leading_lines``: same contract, no render of the rest."""

    def consume_leading_lines(text: str, count: int) -> tuple[str, int]:
        lines = text.splitlines()
        # A list item hands on its indented continuation (e.g. a notes paragraph): the real render
        # dedents it. A top-level rest of a normalized document is never indented (mdformat fences
        # code blocks), so the dedent is a no-op there.
        rest_lines = textwrap.dedent("\n".join(lines[count:])).split("\n") if lines[count:] else []
        while rest_lines and not rest_lines[0].strip():
            rest_lines.pop(0)
        rest = "\n".join(rest_lines).rstrip("\n")
        rest = rest + "\n" if rest else ""
        if _VERIFY["on"]:
            real = format_text("\n".join(lines[count:])) if lines[count:] else ""
            _VERIFY["checked"] += 1
            _VERIFY["mismatch_count"] += real != rest
            if real != rest and len(_VERIFY["mismatches"]) < 20:
                _VERIFY["mismatches"].append({"rest_head": rest.splitlines()[:3], "real_head": real.splitlines()[:3]})
            rest = real
        _MEMO["known"].add(rest)
        consumed = len(lines) - len(rest.splitlines())
        return rest, consumed

    return consume_leading_lines


def main() -> None:
    """Patch, measure, and check against the goldens."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", action="append", default=[], help="fnmatch pattern on fixture names")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--verify", action="store_true", help="compare every cheap rest with a real render")
    parser.add_argument("--errors", action="store_true", help="also check the error-golden mutations")
    args = parser.parse_args()
    _VERIFY["on"] = args.verify

    sys.path.insert(0, str(Path.cwd()))
    from tests.test_parse_perf_golden import (
        _ERRORS_FILE,
        _MODELS_DIR,
        MUTATIONS,
        _manifest,
        error_message,
        model_golden,
    )

    import importlib

    from biz.dfch.specmgr.general.tools.validate import validate
    from biz.dfch.specmgr.models.md import _markdown

    mdformat.text = _memoizing(mdformat.text)
    cheap = _cheap_consume_leading_lines(_markdown.format_text)
    _markdown.consume_leading_lines = cheap
    for name in MD_MODULES:
        module = importlib.import_module(f"biz.dfch.specmgr.models.md.{name}")
        if hasattr(module, "consume_leading_lines"):
            module.consume_leading_lines = cheap

    runs_by_name: dict[str, list[float]] = {}
    for i in (1, 2):
        for row in json.loads((RESULTS / f"baseline-{i}.json").read_text(encoding="utf-8"))["fixtures"]:
            runs_by_name.setdefault(row["name"], []).append(row["cpu_median_s"])
    base = {name: statistics.mean(values) for name, values in runs_by_name.items()}

    entries = [e for e in _manifest() if not args.only or any(fnmatch.fnmatch(e["name"], p) for p in args.only)]
    total_base = total_new = 0.0
    diffs = 0
    for entry in sorted(entries, key=lambda e: e["bytes"]):
        text = (Path("tests/fixtures/parse-perf") / entry["file"]).read_text(encoding="utf-8")
        _MEMO["known"].clear()
        _MEMO["cache"].clear()
        validate(type=entry["type"], content=text, full=True)
        runs = []
        for _ in range(args.repeats):
            _MEMO["known"].clear()
            _MEMO["cache"].clear()
            start = time.process_time()
            assert validate(type=entry["type"], content=text, full=True).valid
            runs.append(time.process_time() - start)
        expected = json.loads((_MODELS_DIR / f"{entry['name']}.json").read_text(encoding="utf-8"))
        actual = model_golden(entry)
        same = all(expected[k] == actual[k] for k in ("nodes", "model_dump_sha256", "render_sha256"))
        diffs += not same
        median = statistics.median(runs)
        total_base += base[entry["name"]]
        total_new += median
        print(
            f"{entry['name']:<14} base {base[entry['name']]:7.3f} s  B {median:7.3f} s  "
            f"x{base[entry['name']] / median:6.2f}  golden {'OK' if same else 'DIFF'}",
            flush=True,
        )
    print(f"TOTAL          base {total_base:7.3f} s  B {total_new:7.3f} s  x{total_base / total_new:6.2f}")
    print(f"model goldens differing: {diffs} of {len(entries)}")
    if args.verify:
        print(f"verify: {_VERIFY['checked']} hand-offs checked, {_VERIFY['mismatch_count']} mismatches")
        for case in _VERIFY["mismatches"]:
            print("MISMATCH", json.dumps(case, ensure_ascii=False))
    if args.errors:
        golden = json.loads(_ERRORS_FILE.read_text(encoding="utf-8"))
        for mutation in sorted(MUTATIONS):
            print(f"error golden {mutation:<32} {'OK' if golden[mutation] == error_message(mutation) else 'DIFF'}")


if __name__ == "__main__":
    main()
