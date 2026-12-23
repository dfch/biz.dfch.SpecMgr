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

"""Pin the uv rule of `.pre-commit-config.yaml`: every local hook whose
entry runs a tool through `uv run` uses `uv run --frozen --all-extras`.

The hook tools come from the extras (reuse, vulture, pytest from `test`;
specmgr needs `cli`/`mcp`), and `uv run` without `--all-extras` does not
install extras: a checkout synced before an extra gained a tool failed with
"Failed to spawn: <tool>" (seen with `reuse` after feat-318). With the flag,
uv installs the missing tool by itself.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import Any

import yaml

_REPO_ROOT: Path = Path(__file__).resolve().parents[1]

#: Every `uv run` call in an entry, with the options up to the command.
_UV_RUN: re.Pattern[str] = re.compile(r"\buv run((?: --?[a-z][a-z-]*)*) ")


class TestPreCommitAllExtras(unittest.TestCase):
    """Every local hook's `uv run` call carries `--frozen --all-extras`."""

    def _local_hooks(self) -> list[dict[str, Any]]:
        config = yaml.safe_load((_REPO_ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
        result = [hook for repo in config["repos"] if repo["repo"] == "local" for hook in repo["hooks"]]
        return result

    def test_every_uv_run_call_uses_all_extras(self) -> None:
        checked = 0
        for hook in self._local_hooks():
            entry = str(hook.get("entry", ""))
            for match in _UV_RUN.finditer(entry):
                checked += 1
                with self.subTest(hook=hook["id"], call=match.group(0)):
                    options = match.group(1).split()
                    self.assertIn("--frozen", options)
                    self.assertIn("--all-extras", options)
        # The rule must have something to check (guards a broken pattern).
        self.assertGreater(checked, 20)


if __name__ == "__main__":
    unittest.main()
