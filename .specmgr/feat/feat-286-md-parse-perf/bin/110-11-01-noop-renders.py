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

"""feat-286 Task 110.110 -- how many internal ``format_text`` renders change anything?

Wraps ``mdformat.text`` (its only caller is ``models/md/_markdown.format_text``)
and classifies every call made while parsing the frozen corpus by comparing the
input with the output:

- ``identical``: output == input (a pure check, e.g. the ``text == format_text(text)``
  preconditions, or a slice that was already normalized);
- ``strip-only``: output == the input with leading blank lines removed and the
  trailing newline normalized (exactly what ``consume_leading_lines`` relies on);
- ``dedent+strip``: output == the dedented input, edges normalized (the continuation
  paragraphs of a list item, handed on without their list indentation);
- ``other``: any other change -- these are the calls a cheap line operation could
  NOT replace. Each ``other`` case (first 20) is printed with a short diff hint.

The root normalization of a document body (the first call of each parse, the
domain parser's own ``format_text(content)``) is counted separately: it is the
one call that legitimately normalizes user input.

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/110-11-01-noop-renders.py [--only PATTERN]
"""

from __future__ import annotations

import argparse
import collections
import fnmatch
import json
from pathlib import Path

import mdformat
import textwrap

CORPUS_DIR = Path("tests/fixtures/parse-perf")

_STATE: dict = {"first": True, "counts": collections.Counter(), "others": []}


def _strip_form(text: str) -> str:
    """The input with only its edges normalized: no leading blank lines, exactly one final newline."""
    lines = text.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    body = "\n".join(lines).rstrip("\n")
    result = body + "\n" if body else ""
    return result


def _classifying(original):
    """Wrap ``mdformat.text`` to classify each call."""

    def wrapper(md: str, *args, **kwargs):
        output = original(md, *args, **kwargs)
        if _STATE["first"]:
            kind = "root"
            _STATE["first"] = False
        elif output == md:
            kind = "identical"
        elif output == _strip_form(md):
            kind = "strip-only"
        elif output == _strip_form(textwrap.dedent(md)):
            kind = "dedent+strip"
        else:
            kind = "other"
            if len(_STATE["others"]) < 20:
                diff = next(
                    (i for i, (a, b) in enumerate(zip(md.splitlines(), output.splitlines())) if a != b),
                    min(len(md.splitlines()), len(output.splitlines())),
                )
                _STATE["others"].append(
                    {
                        "fixture": _STATE["fixture"],
                        "line": diff + 1,
                        "in": md.splitlines()[diff : diff + 2],
                        "out": output.splitlines()[diff : diff + 2],
                    }
                )
        _STATE["counts"][kind] += 1
        _STATE["per_fixture"][kind] += 1
        return output

    return wrapper


def main() -> None:
    """Parse every selected fixture once and print the classification."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", action="append", default=[], help="fnmatch pattern on fixture names")
    args = parser.parse_args()

    from biz.dfch.specmgr.general.tools.validate import validate  # imported late: registers MCP surface

    # Installed after the import: domain packages parse sentinel documents at import time, and
    # ``format_text`` looks ``mdformat.text`` up at call time, so later calls see the wrapper.
    mdformat.text = _classifying(mdformat.text)

    entries = sorted(json.loads((CORPUS_DIR / "MANIFEST.json").read_text(encoding="utf-8")), key=lambda e: e["bytes"])
    for entry in entries:
        if args.only and not any(fnmatch.fnmatch(entry["name"], p) for p in args.only):
            continue
        text = (CORPUS_DIR / entry["file"]).read_text(encoding="utf-8")
        _STATE.update(first=True, fixture=entry["name"], per_fixture=collections.Counter())
        outcome = validate(type=entry["type"], content=text, full=True)
        assert outcome.valid, entry["name"]
        print(f"{entry['name']:<16} {dict(_STATE['per_fixture'])}", flush=True)

    print("\nTOTAL", dict(_STATE["counts"]))
    for case in _STATE["others"]:
        print("OTHER", json.dumps(case, ensure_ascii=False))


if __name__ == "__main__":
    main()
