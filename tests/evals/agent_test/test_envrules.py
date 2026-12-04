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
"""`agent_test.envrules` tests: one explicit rule per `_envregistry` variable (REQ-008)."""

from __future__ import annotations

import json
import unittest

from agent_test import envrules

from biz.dfch.specmgr import _envregistry

from .conftest import default_registry


class TestRules(unittest.TestCase):
    def test_every_rule_is_set_with_a_value_or_unset_without_one(self) -> None:
        for rule in envrules.VARIABLE_RULES:
            with self.subTest(rule.name):
                self.assertIn(rule.kind, (envrules.RULE_SET, envrules.RULE_UNSET))
                self.assertEqual(rule.value is not None, rule.kind == envrules.RULE_SET)
                self.assertTrue(rule.reason.strip())

    def test_rule_names_are_unique(self) -> None:
        names = [rule.name for rule in envrules.VARIABLE_RULES]

        self.assertEqual(len(names), len(set(names)))

    def test_base_directories_are_absolute_paths_in_the_run_directory(self) -> None:
        result = envrules.set_variables()

        self.assertEqual(result["SPECMGR_DOCS_DIR"], "/run-dir/data/docs")
        self.assertEqual(result["SPECMGR_FEAT_DIR"], "/run-dir/data/feat")
        self.assertEqual(result["SPECMGR_PLANTUML_URL"], "http://plantuml:8080")
        self.assertEqual(result["FASTEMBED_CACHE_PATH"], "/opt/fastembed-cache")
        self.assertEqual(len(result), 5)

    def test_the_server_under_test_never_loads_a_dotenv_file(self) -> None:
        result = envrules.set_variables()

        self.assertEqual(result["SPECMGR_TESTS_NO_DOTENV"], "1")

    def test_the_rules_cover_the_registry_of_this_repository(self) -> None:
        # the same imports the container-side read does, so every owning module has registered
        import biz.dfch.specmgr.cli
        import biz.dfch.specmgr.server  # noqa: F401

        registered = {variable.name for variable in _envregistry.all_vars()}
        ruled = {rule.name for rule in envrules.VARIABLE_RULES}

        self.assertEqual(registered - ruled, set())
        self.assertEqual(ruled - registered, set())

    def test_registry_dump_script_is_valid_python_and_imports_server_and_cli(self) -> None:
        compile(envrules.REGISTRY_DUMP_SCRIPT, "<registry-dump>", "exec")

        self.assertIn("import biz.dfch.specmgr.server", envrules.REGISTRY_DUMP_SCRIPT)
        self.assertIn("import biz.dfch.specmgr.cli", envrules.REGISTRY_DUMP_SCRIPT)


class TestParseRegistryDump(unittest.TestCase):
    def test_last_line_is_the_document(self) -> None:
        text = "some import noise\n" + json.dumps(default_registry()) + "\n"

        result = envrules.parse_registry_dump(text)

        self.assertEqual(len(result), len(envrules.VARIABLE_RULES))

    def test_bad_output_raises(self) -> None:
        for text in ("", "not json\n", '{"name": "X"}\n', '[{"no-name": 1}]\n'):
            with self.subTest(text), self.assertRaises(RuntimeError):
                envrules.parse_registry_dump(text)


class TestEvaluate(unittest.TestCase):
    def test_registry_that_follows_the_rules_has_no_problem(self) -> None:
        states = envrules.evaluate(default_registry())

        self.assertEqual(envrules.problems(states), [])
        self.assertEqual([state.name for state in states], [rule.name for rule in envrules.VARIABLE_RULES])
        by_name = {state.name: state for state in states}
        self.assertEqual(by_name["SPECMGR_DOCS_DIR"].state, envrules.STATE_SET)
        self.assertEqual(by_name["SPECMGR_MCP_PORT"].state, envrules.STATE_UNSET)

    def test_unknown_variable_is_a_problem_that_names_it(self) -> None:
        registry = default_registry()
        registry.append({"name": "SPECMGR_BRAND_NEW", "default": None, "owner": "x", "is_set": False, "value": None})

        result = envrules.problems(envrules.evaluate(registry))

        self.assertEqual(len(result), 1)
        self.assertIn("SPECMGR_BRAND_NEW", result[0])
        self.assertIn("no rule", result[0])

    def test_unset_rule_with_a_set_variable_is_a_problem(self) -> None:
        registry = default_registry()
        for entry in registry:
            if entry["name"] == "SPECMGR_SIMILARITY_DISABLED":
                entry["is_set"], entry["value"] = True, "1"

        result = envrules.problems(envrules.evaluate(registry))

        self.assertEqual(result, ["SPECMGR_SIMILARITY_DISABLED must be unset but is set"])

    def test_set_rule_with_a_missing_or_other_value_is_a_problem(self) -> None:
        registry = default_registry()
        for entry in registry:
            if entry["name"] == "SPECMGR_DOCS_DIR":
                entry["is_set"], entry["value"] = False, None
            if entry["name"] == "SPECMGR_FEAT_DIR":
                entry["value"] = "/elsewhere"

        result = envrules.problems(envrules.evaluate(registry))

        self.assertEqual(len(result), 2)
        self.assertIn("SPECMGR_DOCS_DIR must be set to '/run-dir/data/docs' but is unset", result[0])
        self.assertIn("SPECMGR_FEAT_DIR must be set to '/run-dir/data/feat' but is set to '/elsewhere'", result[1])

    def test_rule_of_a_variable_the_checkout_does_not_register_is_reported_not_failed(self) -> None:
        registry = [entry for entry in default_registry() if entry["name"] != "SPECMGR_DIAGRAM_MAX_TITLE"]

        states = envrules.evaluate(registry)

        self.assertEqual(envrules.problems(states), [])
        self.assertEqual(states[-1].name, "SPECMGR_DIAGRAM_MAX_TITLE")
        self.assertEqual(states[-1].state, envrules.STATE_NOT_REGISTERED)

    def test_state_json_has_the_run_record_fields(self) -> None:
        result = envrules.evaluate(default_registry())[0].to_json()

        self.assertEqual(sorted(result), ["expected", "name", "problem", "rule", "state", "value"])


if __name__ == "__main__":
    unittest.main()
