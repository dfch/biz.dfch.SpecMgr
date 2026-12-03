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

"""feat-286 Task 127.110 -- add ONE new mutation's message to the error golden.

Unlike ``110-12-01-record-goldens.py``, which rewrites every error message, this
script adds only the named mutations of ``tests.test_parse_perf_golden.MUTATIONS``
that are not yet in ``tests/fixtures/parse-perf-golden/errors.json``. An existing
entry is never rewritten (the script refuses), so every recorded message stays
byte-identical. Like the full recorder, it refuses to run when ``src/`` has
uncommitted changes.

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/127-11-01-record-error-entry.py NAME [NAME ...]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def main() -> None:
    """Check the tree is clean, then add the named, not yet recorded entries."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("names", nargs="+", help="mutation names to add")
    args = parser.parse_args()

    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--", "src"], check=True, capture_output=True, text=True
    ).stdout.strip()
    assert not dirty, f"src/ has uncommitted changes -- goldens must describe a committed parser:\n{dirty}"

    sys.path.insert(0, str(Path.cwd()))
    from tests.test_parse_perf_golden import _ERRORS_FILE, MUTATIONS, error_message

    messages = json.loads(_ERRORS_FILE.read_text(encoding="utf-8"))
    for name in args.names:
        assert name in MUTATIONS, f"{name}: not a mutation"
        assert name not in messages, f"{name}: already recorded -- refusing to rewrite an existing entry"
        messages[name] = error_message(name)
        print(f"{name}: {messages[name]}", flush=True)
    ordered = {name: messages[name] for name in sorted(messages)}
    _ERRORS_FILE.write_text(json.dumps(ordered, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
