# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""feat-286 Task 110.120 -- record the parse-result goldens of the frozen corpus.

Writes ``tests/fixtures/parse-perf-golden/models/<name>.json`` (one per fixture)
and ``tests/fixtures/parse-perf-golden/errors.json`` via
``tests.test_parse_perf_golden.record_goldens`` -- the golden format and the
error mutations are defined there, next to the test that checks them.

Record the goldens ONCE, on the unchanged parser, before any fix (REQ-006).
Never re-record to make a failing golden test pass; an intended output change
needs its own recorded decision. The script refuses to run when ``src/`` has
uncommitted changes, so the goldens always describe a committed parser.

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/110-12-01-record-goldens.py [--only NAME ...]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path


def main() -> None:
    """Check the tree is clean, then record the goldens."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="*", help="fixture names to (re-)record; default: all, plus the error golden")
    args = parser.parse_args()

    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--", "src"], check=True, capture_output=True, text=True
    ).stdout.strip()
    assert not dirty, f"src/ has uncommitted changes -- goldens must describe a committed parser:\n{dirty}"

    sys.path.insert(0, str(Path.cwd()))
    from tests.test_parse_perf_golden import record_goldens

    start = time.perf_counter()
    record_goldens(args.only, errors=not args.only)
    print(f"recorded in {time.perf_counter() - start:.1f} s", flush=True)


if __name__ == "__main__":
    main()
