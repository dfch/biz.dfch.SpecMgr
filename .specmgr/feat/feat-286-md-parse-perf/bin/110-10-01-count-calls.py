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

"""feat-286 Task 110.100 -- count the hot calls of one parse, per corpus fixture.

For every fixture of ``tests/fixtures/parse-perf/`` (``MANIFEST.json``), runs ONE
``validate(type, content, full=True)`` under cProfile and records, per parse:

- ``mdformat_calls`` / ``mdformat_chars``: calls to ``mdformat.text`` (the only
  call site is ``models/md/_markdown.format_text``) and the total number of
  characters handed to it. ``mdformat_chars / bytes`` is the "how many times is
  the document re-normalized" factor the working hypothesis predicts to grow
  with the number of modelled items;
- ``format_text``, ``consume_leading_lines``, ``get_extent`` and ``from_text``
  call counts (``get_extent``/``from_text`` summed over every ``models/md``
  class), and ``markdown_it_parse`` (every ``MarkdownIt.parse``, including
  mdformat's own);
- ``mdformat_share``: the cumulative time inside ``mdformat.text`` as a share of
  the whole parse (cProfile time, so slower than the benchmark: only the share
  is meaningful).

The counts are deterministic for a given commit; they do not need an idle
machine. Output: ``<label>.json`` and ``<label>.md`` in ``--out-dir`` (default
this feature folder's ``results/``).

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/110-10-01-count-calls.py \\
        --label calls-baseline [--only 'rsk-*']
"""

from __future__ import annotations

import argparse
import cProfile
import fnmatch
import hashlib
import json
import pstats
import subprocess
from pathlib import Path

import mdformat

CORPUS_DIR = Path("tests/fixtures/parse-perf")
MANIFEST = CORPUS_DIR / "MANIFEST.json"
DEFAULT_OUT_DIR = Path(".specmgr/feat/feat-286-md-parse-perf/results")

#: Accumulates the characters handed to ``mdformat.text`` during one parse.
_CHARS = {"total": 0}


def _counting_mdformat_text(original):
    """Wrap ``mdformat.text`` to add every input's length to ``_CHARS``."""

    def wrapper(md: str, *args, **kwargs):
        _CHARS["total"] += len(md)
        return original(md, *args, **kwargs)

    return wrapper


def _calls(stats: pstats.Stats, predicate) -> tuple[int, float]:
    """Sum primitive+recursive call counts and cumulative time of functions matching ``predicate``."""
    calls, cumulative = 0, 0.0
    for (filename, _line, name), (_cc, nc, _tt, ct, _callers) in stats.stats.items():  # type: ignore[attr-defined]
        if predicate(filename, name):
            calls += nc
            cumulative += ct
    return calls, cumulative


def main() -> None:
    """Profile one parse per fixture and write the call-count table."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", required=True, help="result file stem, e.g. calls-baseline")
    parser.add_argument("--only", action="append", default=[], help="fnmatch pattern on fixture names (repeatable)")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="result directory")
    args = parser.parse_args()
    json_path = args.out_dir / f"{args.label}.json"
    md_path = args.out_dir / f"{args.label}.md"
    assert not json_path.exists() and not md_path.exists(), f"results for label {args.label!r} exist already"

    mdformat.text = _counting_mdformat_text(mdformat.text)
    from biz.dfch.specmgr.general.tools.validate import validate  # imported late: heavy, registers MCP surface

    entries = sorted(json.loads(MANIFEST.read_text(encoding="utf-8")), key=lambda e: (e["bytes"], e["name"]))
    rows = []
    for entry in entries:
        if args.only and not any(fnmatch.fnmatch(entry["name"], pattern) for pattern in args.only):
            continue
        data = (CORPUS_DIR / entry["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"], f"{entry['name']}: corpus changed"
        text = data.decode("utf-8")
        validate(type=entry["type"], content=text, full=True)  # warm (lazy tables, first-call costs)

        _CHARS["total"] = 0
        profiler = cProfile.Profile()
        profiler.enable()
        outcome = validate(type=entry["type"], content=text, full=True)
        profiler.disable()
        assert outcome.valid, f"{entry['name']}: not valid"
        stats = pstats.Stats(profiler)
        total_time = max(ct for (_cc, _nc, _tt, ct, _c) in stats.stats.values())  # type: ignore[attr-defined]

        def in_md(filename: str) -> bool:
            return "/specmgr/models/md/" in filename

        mdformat_calls, mdformat_time = _calls(stats, lambda f, n: f.endswith("mdformat/_api.py") and n == "text")
        row = {
            "name": entry["name"],
            "type": entry["type"],
            "bytes": entry["bytes"],
            "md_block_tokens": entry["md_block_tokens"],
            "model_nodes": entry["model_nodes"],
            "mdformat_calls": mdformat_calls,
            "mdformat_chars": _CHARS["total"],
            "renormalization_factor": _CHARS["total"] / max(1, len(text)),
            "format_text_calls": _calls(stats, lambda f, n: in_md(f) and n == "format_text")[0],
            "consume_leading_lines_calls": _calls(stats, lambda f, n: in_md(f) and n == "consume_leading_lines")[0],
            "get_extent_calls": _calls(stats, lambda f, n: in_md(f) and n == "get_extent")[0],
            "from_text_calls": _calls(stats, lambda f, n: in_md(f) and n == "from_text")[0],
            "markdown_it_parse_calls": _calls(stats, lambda f, n: f.endswith("markdown_it/main.py") and n == "parse")[
                0
            ],
            "mdformat_share": mdformat_time / total_time if total_time else 0.0,
        }
        rows.append(row)
        print(
            f"{entry['name']:<16} {entry['bytes']:>8} B  mdformat {row['mdformat_calls']:>6} calls "
            f"{row['renormalization_factor']:8.1f}x  share {row['mdformat_share']:5.1%}",
            flush=True,
        )

    commit = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    report = {"label": args.label, "commit": commit, "fixtures": rows}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"# Call counts per parse: {args.label}",
        "",
        f"- Commit: `{commit}`",
        "- One profiled `validate(full=True)` per fixture, after one warm-up call.",
        "- Re-normalization factor = characters handed to `mdformat.text` / document characters.",
        "",
        "| Fixture | Bytes | Model nodes | mdformat calls | Re-norm. factor | format_text | consume_leading_lines "
        "| get_extent | from_text | MarkdownIt.parse | mdformat share |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| `{row['name']}` | {row['bytes']:,} | {row['model_nodes']} | {row['mdformat_calls']} | "
            f"{row['renormalization_factor']:.1f} | {row['format_text_calls']} | "
            f"{row['consume_leading_lines_calls']} | "
            f"{row['get_extent_calls']} | {row['from_text_calls']} | {row['markdown_it_parse_calls']} | "
            f"{row['mdformat_share']:.0%} |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {json_path} and {md_path}", flush=True)


if __name__ == "__main__":
    main()
