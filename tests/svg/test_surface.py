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

"""The registered ``svg`` surface, the rulebook pin and the packaging (feat-275-svg Phase 120).

- ACC-018 (the registered-surface part): the server registers exactly the tools, resources and
  prompts of REQ-014 from the ``svg`` package.
- ACC-006 (the rulebook part): the lists in ``specmgr://svg/rules`` equal the packaged
  ``svg/data/svg_allowlist.json`` the parser reads.
- The agent-facing wording clauses ``tests/test_agent_facing_wording.py`` pins for every registry
  domain, pinned here for ``svg`` until Phase 130 adds it to the registry.
- The wheel content: every file of ``svg/data/`` is matched by the package's
  ``[tool.setuptools.package-data]`` globs in ``pyproject.toml``.
"""

from __future__ import annotations

import asyncio
import fnmatch
import json
import re
import tomllib
import unittest
from pathlib import Path

from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.server import mcp
from biz.dfch.specmgr.svg.models.v1._security import load_allowlist

_SVG_PACKAGE = "biz.dfch.specmgr.svg"
_REPO_ROOT = Path(__file__).resolve().parents[2]
_DATA_DIR = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr" / "svg" / "data"

_TOOLS = frozenset(
    {
        "create_svg",
        "adopt_svg",
        "parse_svg",
        "list_svg",
        "get_svg",
        "get_svg_example",
        "get_svg_template",
        "get_svg_schema",
    }
)
_RESOURCES = frozenset({"specmgr://svg/example", "specmgr://svg/template", "specmgr://svg/rules"})
_PROMPTS = frozenset({"create_svg", "update_svg"})

#: The rulebook sections that hold the six allowlist lists, keyed by the allowlist file's keys.
_RULES_SECTIONS = {
    "svg_elements": "### Accepted SVG elements",
    "forbidden_attributes": "### Rejected attributes",
    "link_schemes": "### Link schemes on `a`",
    "image_data_types": "### Raster types on `image`",
    "processing_instruction_targets": "### Processing instruction targets",
    "css_functions_in_url_functions": "### CSS functions inside a URL function",
}

_BULLET = re.compile(r"^- `([^`]+)`$")

_CREATE_STRUCTURE_REFERENCE = (
    "The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the "
    "`get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample."
)


def _rules_list(rules: str, heading: str) -> list[str]:
    """Return the backticked bullet items of the section under ``heading``, in order."""
    lines = rules.splitlines()
    start = lines.index(heading) + 1
    result: list[str] = []
    for line in lines[start:]:
        if line.startswith("#"):
            break
        match = _BULLET.match(line)
        if match is not None:
            result.append(match.group(1))
    return result


class TestRegisteredSurface(unittest.TestCase):
    """ACC-018: exactly the tools, resources and prompts of REQ-014."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tools = {tool.name for tool in asyncio.run(mcp.list_tools())}
        cls.prompts = {prompt.name: prompt for prompt in asyncio.run(mcp.list_prompts())}
        cls.resources = {str(resource.uri): resource for resource in mcp._resource_manager.list_resources()}
        cls.templates = {str(template.uri_template) for template in mcp._resource_manager.list_templates()}

    def test_the_svg_tools(self) -> None:
        owned = {name for name in self.tools if mcp._tool_manager.get_tool(name).fn.__module__.startswith(_SVG_PACKAGE)}

        self.assertEqual(owned, _TOOLS)

    def test_the_svg_resources(self) -> None:
        owned = {uri for uri in self.resources if uri.startswith("specmgr://svg/")}

        self.assertEqual(owned, _RESOURCES)
        self.assertFalse({uri for uri in self.templates if uri.startswith("specmgr://svg/")})
        self.assertEqual(self.resources["specmgr://svg/rules"].mime_type, "text/markdown")
        self.assertEqual(self.resources["specmgr://svg/example"].mime_type, "image/svg+xml")

    def test_the_svg_prompts(self) -> None:
        owned = {
            name for name in self.prompts if mcp._prompt_manager.get_prompt(name).fn.__module__.startswith(_SVG_PACKAGE)
        }

        self.assertEqual(owned, _PROMPTS)

    def test_the_create_tool_and_both_prompts_carry_the_structure_reference_clause(self) -> None:
        tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}

        self.assertIn(_CREATE_STRUCTURE_REFERENCE, tools["create_svg"].description)
        for name in _PROMPTS:
            with self.subTest(prompt=name):
                self.assertIn(_CREATE_STRUCTURE_REFERENCE, self.prompts[name].description)

    def test_the_update_instructions_carry_the_schema_step_clauses(self) -> None:
        text = re.sub(r"\s+", " ", read_packaged_text("svg", "update_instructions"))

        for clause in (
            "Check the schema only for structural changes, and validate before writing if useful",
            "Call the `get_svg_schema` tool (the generated JSON Schema) only for a whole-body rewrite or a "
            "structural change",
            "local splice (a line-range replace",
            "where the raw body is already in context",
            "whole document before writing anything, so the skip is safe",
        ):
            with self.subTest(clause=clause):
                self.assertIn(clause, text)


class TestRulesResource(unittest.TestCase):
    """ACC-006: the lists in ``specmgr://svg/rules`` equal ``svg/data/svg_allowlist.json``."""

    def test_every_list_equals_the_allowlist_file(self) -> None:
        rules = read_packaged_text("svg", "rules")
        allowlist = json.loads(read_packaged_text("svg", "allowlist", "json"))

        self.assertEqual(set(allowlist), set(_RULES_SECTIONS))
        for key, heading in _RULES_SECTIONS.items():
            with self.subTest(list=key):
                self.assertEqual(_rules_list(rules, heading), allowlist[key])

    def test_the_allowlist_file_is_the_one_the_parser_reads(self) -> None:
        allowlist = json.loads(read_packaged_text("svg", "allowlist", "json"))

        self.assertEqual(sorted(load_allowlist().svg_elements), sorted(allowlist["svg_elements"]))

    def test_the_rulebook_states_the_limit_the_recovery_and_the_text_set(self) -> None:
        rules = read_packaged_text("svg", "rules")

        self.assertIn("not a sanitizer", rules)
        self.assertIn("rule `style-child`", rules)  # feat-275-svg Task 200.110
        self.assertIn("tokenizer of CSS Syntax Module Level 3", rules)  # feat-275-svg Task 200.100
        self.assertIn("adopt_svg", rules)
        self.assertIn("root `desc`", rules)
        self.assertIn("structure of two", rules)
        self.assertNotIn("script", _rules_list(rules, _RULES_SECTIONS["svg_elements"]))

    def test_the_resources_return_the_packaged_files(self) -> None:
        for uri, kind, ext in (
            ("specmgr://svg/rules", "rules", "md"),
            ("specmgr://svg/example", "example", "svg"),
            ("specmgr://svg/template", "template", "svg"),
        ):
            with self.subTest(uri=uri):
                resource = mcp._resource_manager.list_resources()
                [match] = [item for item in resource if str(item.uri) == uri]
                self.assertEqual(match.fn(), read_packaged_text("svg", kind, ext))


class TestPrompts(unittest.TestCase):
    """The two prompts substitute their arguments and name the tools of the flow."""

    def test_create_svg(self) -> None:
        text = mcp._prompt_manager.get_prompt("create_svg").fn("the order flow")

        self.assertIn("the order flow", text)
        for name in ("list_svg", "adopt_svg", "create_svg", "specmgr://svg/rules"):
            self.assertIn(name, text)
        self.assertNotIn("$", text)

    def test_update_svg(self) -> None:
        function = mcp._prompt_manager.get_prompt("update_svg").fn
        text = function("0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c")

        self.assertIn("0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c", text)
        self.assertIn("ask the user before making any change", text)
        self.assertIn("make the title shorter", function("x", "make the title shorter"))
        for name in ("get_svg", "adopt_svg", 'type="svg"', "set_status"):
            self.assertIn(name, text)
        self.assertNotIn("$", text)


class TestPackaging(unittest.TestCase):
    """The wheel content: ``pyproject.toml`` packages every file of ``svg/data/``."""

    def test_every_data_file_is_matched_by_the_package_data_globs(self) -> None:
        pyproject = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        globs = pyproject["tool"]["setuptools"]["package-data"][_SVG_PACKAGE]
        files = sorted(f"data/{path.name}" for path in _DATA_DIR.iterdir() if path.is_file())

        self.assertGreaterEqual(
            set(files),
            {
                "data/svg_allowlist.json",
                "data/svg_example.svg",
                "data/svg_template.svg",
                "data/svg_rules.md",
                "data/svg_schema.json",
                "data/svg_create_instructions.md",
                "data/svg_update_instructions.md",
            },
        )
        unmatched = [name for name in files if not any(fnmatch.fnmatch(name, pattern) for pattern in globs)]
        self.assertEqual(unmatched, [])


class TestRulesResourceReviewFixes(unittest.TestCase):
    """feat-275-svg Phase 190: the rulebook states the new rules and the raw-file repair of two cases."""

    def setUp(self) -> None:
        self.rules = " ".join(read_packaged_text("svg", "rules").split())

    def test_the_rulebook_states_the_processing_instruction_rule_and_the_css_rules(self) -> None:
        self.assertIn(
            "(e) Processing instructions: a processing instruction (`<?target ...?>`) outside the specmgr", self.rules
        )
        self.assertIn(
            "an `xml-stylesheet` instruction that loads a CSS style sheet or an XSL transformation", self.rules
        )
        # feat-275-svg Tasks 200.100 and 200.110: rule (d) over CSS tokens, and the `style` element rule
        self.assertIn("a backslash escape is decoded inside its own token", self.rules)
        self.assertIn("(d') An SVG `style` element holds text only", self.rules)
        self.assertIn("`//`, `\\\\`, `/\\` and `\\/`", self.rules)
        self.assertIn("The line is the line of the text you submitted", self.rules)
        # feat-275-svg Tasks 210.100 and 210.110: functions inside a URL function, and the inline reading
        self.assertIn("every string whose nearest enclosing function is a `url()`, `image-set()`", self.rules)
        self.assertIn(
            "such as `var()`, `env()`, `if()`, `attr()` or a custom `--name()` function, is rejected", self.rules
        )
        self.assertIn("The profile is meant to hold under both readings of a file", self.rules)
        for rule in ("(f) Comments:", "(g) HTML integration points:", "rule `foreign-element`", "The remaining risk"):
            self.assertIn(rule, self.rules)

    def test_the_recovery_section_sends_two_blocks_and_a_foreign_id_to_the_raw_file(self) -> None:
        self.assertIn(
            "Two cases are not imported again, because `adopt_svg` rejects them like `create_svg`", self.rules
        )
        self.assertIn("`final` is restored in two steps, `draft -> review` and then `review -> final`", self.rules)


class TestSourcesAreAscii(unittest.TestCase):
    """feat-275-svg Task 190.170 (review S1): no invisible literal character in the ``svg`` sources."""

    def test_every_svg_source_file_is_ascii(self) -> None:
        sources = sorted((_REPO_ROOT / "src" / "biz" / "dfch" / "specmgr" / "svg").rglob("*.py"))
        self.assertGreater(len(sources), 20)
        for path in sources:
            with self.subTest(path=path.name):
                self.assertTrue(path.read_text(encoding="utf-8").isascii())


if __name__ == "__main__":
    unittest.main()
