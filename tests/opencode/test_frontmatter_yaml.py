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

"""Every `.opencode/{agent,command,skill}` markdown file has frontmatter that is valid YAML.

The per-file skill tests read their frontmatter with a simple line split, so
they accept frontmatter that a real YAML parser rejects. OpenCode 2.2.5 then
silently skips such a file: the agent acceptance test (feat-277-agent-test,
GitHub issue #277) found the `doc-repairer` agent missing from an OpenCode
instance because its folded `description` mixed three- and two-space
indentation. This test parses every such frontmatter with `yaml.safe_load`.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
OPENCODE_DIRS = ("agent", "command", "skill")
FRONTMATTER_DELIMITER = "---\n"


def _harness_files() -> list[Path]:
    """Return every markdown file under the scoped `.opencode/` directories."""
    result = sorted(path for name in OPENCODE_DIRS for path in (REPO_ROOT / ".opencode" / name).rglob("*.md"))
    return result


class TestFrontmatterYaml(unittest.TestCase):
    """The frontmatter of every harness file parses as a YAML mapping."""

    def test_harness_files_exist(self) -> None:
        self.assertTrue(_harness_files(), "no .opencode/{agent,command,skill} markdown file found")

    def test_every_frontmatter_is_a_valid_yaml_mapping(self) -> None:
        for path in _harness_files():
            with self.subTest(path=str(path.relative_to(REPO_ROOT))):
                text = path.read_text(encoding="utf-8")
                if not text.startswith(FRONTMATTER_DELIMITER):
                    continue
                parts = text.split(FRONTMATTER_DELIMITER, 2)
                self.assertEqual(len(parts), 3, "the frontmatter has no closing ---")
                data = yaml.safe_load(parts[1])
                self.assertIsInstance(data, dict)
                self.assertTrue(data.get("description"), "the frontmatter has no description")


if __name__ == "__main__":
    unittest.main()
