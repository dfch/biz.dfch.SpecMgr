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

"""Tests for the pure comparisons of the OpenCode part (feat-277, Task 250.110)."""

from __future__ import annotations

import unittest

from agent_test import opencode_facts


class TestHarnessNames(unittest.TestCase):
    def test_the_names_come_from_the_bundle_paths(self) -> None:
        paths = [
            "agent/doc-repairer.md",
            "command/repair.md",
            "skill/repair/SKILL.md",
            "skill/structurizr-validate-loop/references/dsl-gotchas.md",
            "skill/structurizr-validate-loop/NOTICE.md",
            "skill/structurizr-validate-loop/SKILL.md",
        ]

        result = opencode_facts.harness_names(paths)

        self.assertEqual(
            result,
            {"command": ["repair"], "agent": ["doc-repairer"], "skill": ["repair", "structurizr-validate-loop"]},
        )


class TestInspect(unittest.TestCase):
    def _inspected(self, env: list[str]) -> dict[str, object]:
        return {
            "Image": "sha256:077661ad",
            "Config": {"Image": "oc-farm:0.2.0", "Env": env},
            "HostConfig": {
                "CapDrop": ["ALL"],
                "SecurityOpt": ["no-new-privileges"],
                "ReadonlyRootfs": True,
                "Memory": 17179869184,
                "NanoCpus": 8000000000,
                "PidsLimit": 4096,
                "Privileged": False,
            },
            "NetworkSettings": {"Ports": {"4096/tcp": None}},
        }

    def test_the_facts_are_recorded_with_names_only(self) -> None:
        result = opencode_facts.compare_inspect(self._inspected(["GIT_TOKEN=secret-value", "PATH=/usr/bin"]))

        self.assertEqual(result.problems, [])
        self.assertEqual(result.data["env_names"], ["GIT_TOKEN", "PATH"])
        self.assertEqual(result.data["cap_drop"], ["ALL"])
        self.assertTrue(result.data["no_new_privileges"])
        self.assertEqual(result.data["cpus"], 8.0)
        self.assertEqual(result.data["published_ports"], [])
        self.assertNotIn("secret-value", repr(result.data))

    def test_a_pypi_publishing_variable_fails_and_is_named(self) -> None:
        for name in ("PYPI_API_TOKEN", "TWINE_PASSWORD", "UV_PUBLISH_TOKEN"):
            with self.subTest(name=name):
                result = opencode_facts.compare_inspect(self._inspected([f"{name}=x", "HOME=/home/oc"]))

                self.assertEqual(result.problems, [f"the instance has the PyPI publishing variable {name}"])
                self.assertNotIn("=x", repr(result.data))

    def test_a_similar_name_is_not_a_publishing_variable(self) -> None:
        result = opencode_facts.pypi_publishing_variables(["MY_PYPI_TOKEN", "UV_PUBLISH_URL", "GPG_KEY"])

        self.assertEqual(result, [])


class TestSurfaceComparisons(unittest.TestCase):
    def test_differing_sets_name_each_item(self) -> None:
        result = opencode_facts.compare_set("resource", ["specmgr://a", "specmgr://b"], ["specmgr://a", "specmgr://c"])

        self.assertEqual(
            result, ["resource specmgr://b: not served", "resource specmgr://c: served but not discovered"]
        )

    def test_a_missing_prompt_command_and_a_foreign_one_fail(self) -> None:
        commands = ["specmgr-test:create_dec", "specmgr-test:extra", "specmgr:create_dec", "repair"]

        result = opencode_facts.compare_prompts("specmgr-test", ["create_dec", "update_dec"], commands)

        self.assertEqual(result.problems, ["prompt update_dec: not served", "prompt extra: served but not discovered"])
        self.assertEqual(result.data, {"prompts_expected": 2, "prompts_served": 2})

    def test_a_missing_installed_command_agent_and_skill_are_named(self) -> None:
        expected = {"command": ["repair"], "agent": ["doc-repairer"], "skill": ["repair"]}
        listed = {"command": ["init"], "agent": ["build", "doc-repairer"], "skill": []}

        result = opencode_facts.compare_harness(expected, listed)

        self.assertEqual(
            result.problems,
            ["installed command repair: not listed by OpenCode", "installed skill repair: not listed by OpenCode"],
        )
        self.assertEqual(result.data["agents_listed"], 1)
