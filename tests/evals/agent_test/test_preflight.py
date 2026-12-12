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

"""`agent_test.preflight` tests (run-order step 1, Task 200.110).

Docker, git and ssh are the `FakeHost`; the token file is a fake file in a
temporary directory.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent_test import preflight
from agent_test.config import DEFAULT_CLAUDE_IMAGE, DEFAULT_PLANTUML_IMAGE, RunConfig
from agent_test.host import CommandResult

from .conftest import FAKE_SHA, FakeHost, write_token_file

_IMAGES = {DEFAULT_CLAUDE_IMAGE: "sha256:aaa", DEFAULT_PLANTUML_IMAGE: "sha256:bbb"}
_FAKE_TOKEN = "fake-token-value-0000"


class _PreflightCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-preflight-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.token_file = write_token_file(self.tmp, content=_FAKE_TOKEN)

    def _config(self, **overrides: object) -> RunConfig:
        values: dict[str, object] = {
            "ref": "dev",
            "token_file": self.token_file,
            "skip_opencode": True,
            "repo_root": self.tmp,
            "work_root": self.tmp / "work",
        }
        values.update(overrides)
        return RunConfig(**values)

    def _host(self, **overrides: object) -> FakeHost:
        values: dict[str, object] = {"images": _IMAGES, "refs": {"dev": FAKE_SHA}, "ssh_hosts": {"farm"}}
        values.update(overrides)
        return FakeHost(**values)


class TestRunPreflight(_PreflightCase):
    def test_all_checks_hold_is_ok_and_records_the_facts(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(), host)

        self.assertEqual(result.problems, [])
        self.assertTrue(result.ok)
        self.assertEqual(result.data["commit_sha"], FAKE_SHA)
        self.assertEqual(result.data["docker_rootless"], True)
        self.assertEqual(result.data["images"], _IMAGES)
        self.assertEqual(result.data["token_file_mode"], "600")
        self.assertTrue(result.to_json()["ok"])

    def test_rootful_docker_is_a_problem(self) -> None:
        result = preflight.run_preflight(self._config(), self._host(rootless=False))

        self.assertFalse(result.ok)
        self.assertIn("not rootless", result.problems[0])

    def test_missing_docker_is_a_problem_and_images_are_not_probed(self) -> None:
        host = self._host(docker_available=False)

        result = preflight.run_preflight(self._config(), host)

        self.assertEqual(len(result.problems), 1)
        self.assertIn("docker is not available", result.problems[0])
        self.assertEqual(len(host.commands("docker")), 1)

    def test_missing_images_are_named(self) -> None:
        result = preflight.run_preflight(self._config(), self._host(images={}))

        self.assertEqual(len(result.problems), 2)
        self.assertTrue(any(DEFAULT_PLANTUML_IMAGE in problem for problem in result.problems))
        self.assertTrue(any(DEFAULT_CLAUDE_IMAGE in problem for problem in result.problems))

    def test_build_image_does_not_require_the_claude_image(self) -> None:
        host = self._host(images={DEFAULT_PLANTUML_IMAGE: "sha256:bbb"})

        result = preflight.run_preflight(self._config(build_image=True), host)

        self.assertEqual(result.problems, [])

    def test_unresolvable_ref_is_a_problem(self) -> None:
        result = preflight.run_preflight(self._config(ref="no-such-ref"), self._host())

        self.assertEqual(len(result.problems), 1)
        self.assertIn("'no-such-ref'", result.problems[0])
        self.assertIsNone(result.data["commit_sha"])

    def test_ref_that_looks_like_an_option_never_reaches_git(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(ref="--upload-pack=x"), host)

        self.assertFalse(result.ok)
        # only the harness-tree probe (Task 400.160) reaches git, never the ref
        self.assertFalse(any("--upload-pack=x" in " ".join(call) for call in host.commands("git")))

    def test_ref_is_resolved_to_a_commit_in_the_configured_repository(self) -> None:
        host = self._host()

        preflight.run_preflight(self._config(), host)

        self.assertIn(["git", "rev-parse", "--verify", "--quiet", "dev^{commit}"], host.commands("git"))


class TestHarnessTree(_PreflightCase):
    """Task 400.160: the run records the harness tree's commit and whether it has uncommitted changes."""

    def test_a_clean_harness_tree_is_recorded_with_its_commit(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(plans_dir=self.tmp / "harness" / "plans"), host)

        self.assertTrue(result.ok)
        self.assertEqual(result.data["harness_tree"], {"commit": FAKE_SHA, "uncommitted_changes": False})
        self.assertIn(["git", "rev-parse", "HEAD"], host.commands("git"))
        self.assertIn(["git", "status", "--porcelain", "--", "."], host.commands("git"))

    def test_an_uncommitted_change_below_the_harness_is_recorded(self) -> None:
        host = self._host()
        host.git_status["harness"] = " M plans/dec.toml\n"

        result = preflight.run_preflight(self._config(plans_dir=self.tmp / "harness" / "plans"), host)

        self.assertEqual(result.data["harness_tree"], {"commit": FAKE_SHA, "uncommitted_changes": True})

    def test_a_failing_git_is_recorded_as_unknown_and_is_no_problem(self) -> None:
        host = self._host()
        host.override = lambda argv: (
            CommandResult(128, stderr="not a git repository")
            if argv[:2] in (["git", "status"], ["git", "rev-parse"]) and argv[-1] in ("HEAD", ".")
            else None
        )

        result = preflight.run_preflight(self._config(), host)

        self.assertTrue(result.ok)
        self.assertEqual(result.data["harness_tree"], {"commit": None, "uncommitted_changes": None})

    def test_every_problem_is_reported_in_one_run(self) -> None:
        self.token_file.chmod(0o644)
        host = self._host(rootless=False, refs={})

        result = preflight.run_preflight(self._config(), host)

        self.assertEqual(len(result.problems), 3)


class TestTokenFile(_PreflightCase):
    def test_missing_token_file_is_a_problem(self) -> None:
        result = preflight.run_preflight(self._config(token_file=self.tmp / "absent"), self._host())

        self.assertEqual(len(result.problems), 1)
        self.assertIn("token file not found", result.problems[0])

    def test_wrong_mode_is_a_problem(self) -> None:
        for mode in (0o644, 0o640, 0o400, 0o700):
            with self.subTest(mode=oct(mode)):
                self.token_file.chmod(mode)

                result = preflight.run_preflight(self._config(), self._host())

                self.assertEqual(len(result.problems), 1)
                self.assertIn("expected 600", result.problems[0])

    def test_empty_token_file_is_a_problem(self) -> None:
        self.token_file.write_text("", encoding="utf-8")

        result = preflight.run_preflight(self._config(), self._host())

        self.assertEqual(len(result.problems), 1)
        self.assertIn("empty", result.problems[0])

    def test_directory_is_not_a_token_file(self) -> None:
        result = preflight.run_preflight(self._config(token_file=self.tmp), self._host())

        self.assertEqual(len(result.problems), 1)
        self.assertIn("not a regular file", result.problems[0])

    def test_token_content_is_never_read(self) -> None:
        self.token_file.chmod(0o644)

        with (
            mock.patch.object(Path, "read_text", side_effect=AssertionError("read")),
            mock.patch.object(Path, "read_bytes", side_effect=AssertionError("read")),
            mock.patch.object(Path, "open", side_effect=AssertionError("read")),
            mock.patch("builtins.open", side_effect=AssertionError("read")),
        ):
            result = preflight.run_preflight(self._config(), self._host())

        self.assertNotIn(_FAKE_TOKEN, json.dumps(result.to_json()))


class TestOcHost(_PreflightCase):
    def test_skip_opencode_makes_no_ssh_call(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(skip_opencode=True, oc_host="unreachable"), host)

        self.assertTrue(result.ok)
        self.assertEqual(host.commands("ssh"), [])
        self.assertIsNone(result.data["oc_host"])

    def test_reachable_host_is_ok(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(skip_opencode=False, oc_host="farm"), host)

        self.assertTrue(result.ok)
        self.assertEqual(len(host.commands("ssh")), 2)
        self.assertEqual(host.commands("ssh")[1][-1], preflight.OC_FARM_PROBE)
        self.assertEqual(result.data["oc_host"], "farm")

    def test_broken_oc_farm_is_a_problem(self) -> None:
        host = self._host()
        host.override = lambda argv: (
            CommandResult(127, stderr="oc-farm: command not found")
            if argv[0] == "ssh" and argv[-1] == preflight.OC_FARM_PROBE
            else None
        )

        result = preflight.run_preflight(self._config(skip_opencode=False, oc_host="farm"), host)

        self.assertFalse(result.ok)
        self.assertEqual(len(result.problems), 1)
        self.assertIn("oc-farm list", result.problems[0])
        self.assertIn("exit 127", result.problems[0])

    def test_unreachable_host_skips_the_oc_farm_probe(self) -> None:
        host = self._host()

        preflight.run_preflight(self._config(skip_opencode=False, oc_host="elsewhere"), host)

        self.assertEqual(len(host.commands("ssh")), 1)

    def test_unreachable_host_is_a_problem(self) -> None:
        result = preflight.run_preflight(self._config(skip_opencode=False, oc_host="elsewhere"), self._host())

        self.assertEqual(len(result.problems), 1)
        self.assertIn("not reachable", result.problems[0])

    def test_missing_host_is_a_problem_without_an_ssh_call(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(skip_opencode=False, oc_host=None), host)

        self.assertEqual(len(result.problems), 1)
        self.assertEqual(host.commands("ssh"), [])

    def test_area_without_the_opencode_part_makes_no_ssh_call(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(skip_opencode=False, oc_host=None, area="dec"), host)

        self.assertTrue(result.ok, result.problems)
        self.assertEqual(host.commands("ssh"), [])
        self.assertIsNone(result.data["oc_host"])

    def test_area_harness_still_probes_the_host(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(skip_opencode=False, oc_host="farm", area="harness"), host)

        self.assertTrue(result.ok, result.problems)
        self.assertEqual(len(host.commands("ssh")), 2)
        self.assertEqual(host.commands("ssh")[1][-1], preflight.OC_FARM_PROBE)

    def test_host_that_looks_like_an_option_never_reaches_ssh(self) -> None:
        host = self._host()

        result = preflight.run_preflight(self._config(skip_opencode=False, oc_host="-oProxyCommand=x"), host)

        self.assertFalse(result.ok)
        self.assertEqual(host.commands("ssh"), [])


class TestArea(_PreflightCase):
    def test_known_area_is_ok(self) -> None:
        result = preflight.run_preflight(self._config(area="dec"), self._host())

        self.assertTrue(result.ok, result.problems)

    def test_unknown_area_is_a_problem_that_names_the_areas(self) -> None:
        result = preflight.run_preflight(self._config(area="dex"), self._host())

        self.assertEqual(len(result.problems), 1)
        self.assertIn("--area 'dex' is not an area of the plans", result.problems[0])
        self.assertIn("dec", result.problems[0])

    def test_an_index_with_a_problem_is_a_problem(self) -> None:
        # Task 300.140 (I6): an index with a problem lists no areas, so any --area passed unchecked
        plans_dir = self.tmp / "plans"
        plans_dir.mkdir()
        (plans_dir / "index.toml").write_text('areas = ["dec"]\n', encoding="utf-8")
        (plans_dir / "dec.toml").write_text("", encoding="utf-8")

        result = preflight.run_preflight(self._config(area="dec", plans_dir=plans_dir), self._host())

        self.assertFalse(result.ok)
        self.assertEqual(len(result.problems), 1)
        self.assertIn("--area 'dec' cannot be checked: index.toml: the first area must be seed", result.problems[0])

    def test_a_missing_index_is_a_problem(self) -> None:
        result = preflight.run_preflight(self._config(area="dec", plans_dir=self.tmp / "no-plans"), self._host())

        self.assertFalse(result.ok)
        self.assertIn("--area 'dec' cannot be checked", result.problems[0])


if __name__ == "__main__":
    unittest.main()
