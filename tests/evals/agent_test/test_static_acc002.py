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

"""The static ACC-002 tests (feat-277, Task 200.100).

The harness is repository-only: `pyproject.toml` has no entry that names
it, nothing under `src/` imports it, and `specmgr --help` shows no command
for it. (The wheel/sdist content is checked once by hand in Task 260.120.)
"""

from __future__ import annotations

import ast
import unittest

from typer.main import get_command
from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app

from .conftest import HARNESS_ROOT, REPO_ROOT

_HARNESS_NAMES = ("agent-test", "agent_test")


def _imported_modules(tree: ast.AST) -> list[str]:
    """Return every module name an AST imports (absolute imports only)."""
    result: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            result.append(node.module)
    return result


class TestHarnessIsRepositoryOnly(unittest.TestCase):
    def test_harness_layout_exists(self) -> None:
        expected = ["run.py", "README.md", "agent_test/__init__.py", "agent_test/cli.py", "plans/fixtures", "results"]

        result = [name for name in expected if not (HARNESS_ROOT / name).exists()]

        self.assertEqual(result, [])

    def test_pyproject_has_no_entry_that_names_the_harness(self) -> None:
        text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")

        result = [name for name in _HARNESS_NAMES if name in text]

        self.assertEqual(result, [])

    def test_gitignore_has_the_work_directory_entry(self) -> None:
        lines = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()

        self.assertIn("evals/agent-test/work/", lines)

    def test_nothing_under_src_imports_the_harness(self) -> None:
        sources = sorted((REPO_ROOT / "src").rglob("*.py"))
        self.assertGreater(len(sources), 0)

        result: list[str] = []
        for source in sources:
            text = source.read_text(encoding="utf-8")
            modules = _imported_modules(ast.parse(text, filename=str(source)))
            if any(module.split(".")[0] == "agent_test" for module in modules):
                result.append(str(source.relative_to(REPO_ROOT)))
            elif "evals/agent-test" in text:
                result.append(str(source.relative_to(REPO_ROOT)))

        self.assertEqual(result, [])

    def test_specmgr_cli_registers_no_harness_command(self) -> None:
        names = sorted(get_command(app).commands)
        self.assertIn("version", names)

        result = [name for name in names if "agent" in name]

        self.assertEqual(result, [])

    def test_specmgr_help_does_not_name_the_harness(self) -> None:
        sut = CliRunner()

        result = sut.invoke(app, ["--help"])

        self.assertEqual(result.exit_code, 0)
        for name in _HARNESS_NAMES:
            self.assertNotIn(name, result.stdout)


if __name__ == "__main__":
    unittest.main()
