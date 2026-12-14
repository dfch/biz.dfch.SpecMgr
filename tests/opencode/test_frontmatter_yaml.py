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

Every agent file and every skill's `SKILL.md` must have a frontmatter block
(OpenCode needs one to list it); a command file and a skill's other markdown
files (references, notices) may have none. LF and CRLF line endings are both
read (feat-277 Task 300.130).
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
OPENCODE_DIRS = ("agent", "command", "skill")
#: The directories whose files need a frontmatter block (a skill: only its `SKILL.md`).
REQUIRED_DIRS = ("agent", "skill")
SKILL_FILE_NAME = "SKILL.md"
#: An opening `---` line at the very start of the file (LF or CRLF).
_OPENING = re.compile(r"\A---\r?\n")
#: The block between the opening and the closing `---` line (LF or CRLF).
_FRONTMATTER = re.compile(r"\A---\r?\n(.*?)^---\r?$", re.DOTALL | re.MULTILINE)


def _harness_files() -> list[Path]:
    """Return every markdown file under the scoped `.opencode/` directories."""
    result = sorted(path for name in OPENCODE_DIRS for path in (REPO_ROOT / ".opencode" / name).rglob("*.md"))
    return result


def _needs_frontmatter(path: Path) -> bool:
    """Return True for an agent file or a skill's `SKILL.md`."""
    kind = path.relative_to(REPO_ROOT / ".opencode").parts[0]
    result = kind in REQUIRED_DIRS and (kind != "skill" or path.name == SKILL_FILE_NAME)
    return result


def _frontmatter(text: str) -> str | None:
    """Return the frontmatter block of a text, "" when it has no closing `---`, None when it has none."""
    if not _OPENING.match(text):
        return None
    found = _FRONTMATTER.match(text)
    result = found.group(1) if found else ""
    return result


class TestFrontmatterHelper(unittest.TestCase):
    """The block is read with LF and with CRLF line endings."""

    def test_lf_and_crlf_blocks_are_read(self) -> None:
        self.assertEqual(_frontmatter("---\ndescription: x\n---\nbody\n"), "description: x\n")
        self.assertEqual(_frontmatter("---\r\ndescription: x\r\n---\r\nbody\r\n"), "description: x\r\n")

    def test_missing_and_unclosed_blocks(self) -> None:
        self.assertIsNone(_frontmatter("# no frontmatter\n"))
        self.assertEqual(_frontmatter("---\ndescription: x\n"), "")


class TestFrontmatterYaml(unittest.TestCase):
    """The frontmatter of every harness file parses as a YAML mapping."""

    def test_harness_files_exist(self) -> None:
        self.assertTrue(_harness_files(), "no .opencode/{agent,command,skill} markdown file found")

    def test_every_frontmatter_is_a_valid_yaml_mapping(self) -> None:
        for path in _harness_files():
            with self.subTest(path=str(path.relative_to(REPO_ROOT))):
                block = _frontmatter(path.read_text(encoding="utf-8"))
                if block is None:
                    self.assertFalse(_needs_frontmatter(path), "the file has no frontmatter block")
                    continue
                self.assertTrue(block, "the frontmatter has no closing ---")
                data = yaml.safe_load(block)
                self.assertIsInstance(data, dict)
                self.assertTrue(data.get("description"), "the frontmatter has no description")


if __name__ == "__main__":
    unittest.main()
