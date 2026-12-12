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

"""`agent_test.cli` tests: the options, the defaults and the exit codes (Task 200.110)."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent_test import cli, config, environment, pipeline
from agent_test.driver import StubDriver

from .conftest import (
    FAKE_SHA,
    FIXTURES_DIR,
    HARNESS_ROOT,
    FakeHost,
    stub_stages,
    stub_transcripts,
    write_plans,
    write_token_file,
)


def _usage_exit_code(argv: list[str]) -> int:
    result = 0
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            cli.build_config(argv)
        except SystemExit as exc:
            result = int(exc.code)
    return result


class TestBuildConfig(unittest.TestCase):
    def test_defaults(self) -> None:
        result = cli.build_config(["--ref", "dev", "--skip-opencode"])

        self.assertEqual(result.ref, "dev")
        self.assertIsNone(result.area)
        self.assertIsNone(result.oc_host)
        self.assertTrue(result.skip_opencode)
        self.assertFalse(result.build_image)
        self.assertEqual(result.out_dir, HARNESS_ROOT / "results")
        self.assertEqual(result.token_file, Path.home() / ".config" / "specmgr-agent-test" / "claude-token")
        self.assertEqual(result.work_root, HARNESS_ROOT / "work")
        self.assertEqual(result.repo_root, HARNESS_ROOT.parents[1])
        self.assertEqual(result.egress_allowlist, ("api.anthropic.com", "pypi.org", "files.pythonhosted.org"))
        self.assertEqual(result.egress_port, 443)
        self.assertEqual(result.plans_dir, HARNESS_ROOT / "plans")
        self.assertTrue(result.enforce_ownership)
        self.assertEqual(result.claude_image, config.DEFAULT_CLAUDE_IMAGE)
        self.assertEqual(result.plantuml_image, config.DEFAULT_PLANTUML_IMAGE)
        self.assertEqual(
            (result.memory_limit, result.cpu_limit, result.pids_limit),
            (config.DEFAULT_MEMORY_LIMIT, config.DEFAULT_CPU_LIMIT, config.DEFAULT_PIDS_LIMIT),
        )

    def test_no_enforce_ownership_switches_the_setting_off(self) -> None:
        result = cli.build_config(["--ref", "dev", "--skip-opencode", "--no-enforce-ownership"])

        self.assertFalse(result.enforce_ownership)

    def test_every_option(self) -> None:
        result = cli.build_config(
            [
                "--ref",
                "abc123",
                "--area",
                "dec",
                "--out",
                "/tmp/out",
                "--token-file",
                "/tmp/token",
                "--oc-host",
                "farm",
                "--build-image",
            ]
        )

        self.assertEqual(result.ref, "abc123")
        self.assertEqual(result.area, "dec")
        self.assertEqual(result.out_dir, Path("/tmp/out"))
        self.assertEqual(result.token_file, Path("/tmp/token"))
        self.assertEqual(result.oc_host, "farm")
        self.assertFalse(result.skip_opencode)
        self.assertTrue(result.build_image)

    def test_skip_opencode_drops_the_oc_host(self) -> None:
        result = cli.build_config(["--ref", "dev", "--oc-host", "farm", "--skip-opencode"])

        self.assertIsNone(result.oc_host)

    def test_the_golden_dir_option_is_kept_and_defaults_to_none(self) -> None:
        given = cli.build_config(["--ref", "dev", "--oc-host", "farm", "--oc-golden-dir", "/opt/golden"])
        default = cli.build_config(["--ref", "dev", "--oc-host", "farm"])

        self.assertEqual(given.oc_golden_dir, "/opt/golden")
        self.assertIsNone(default.oc_golden_dir)

    def test_run_and_results_directories_are_siblings(self) -> None:
        sut = cli.build_config(["--ref", "dev", "--skip-opencode"])

        self.assertEqual(sut.run_dir("r1"), HARNESS_ROOT / "work" / "r1")
        self.assertEqual(sut.results_dir("r1"), HARNESS_ROOT / "work" / "r1.results")

    def test_missing_ref_is_a_usage_error(self) -> None:
        self.assertEqual(_usage_exit_code(["--skip-opencode"]), 2)

    def test_missing_oc_host_without_skip_is_a_usage_error(self) -> None:
        self.assertEqual(_usage_exit_code(["--ref", "dev"]), 2)

    def test_missing_oc_host_under_area_harness_is_a_usage_error(self) -> None:
        self.assertEqual(_usage_exit_code(["--ref", "dev", "--area", "harness"]), 2)

    def test_oc_host_is_not_needed_for_an_area_without_the_opencode_part(self) -> None:
        result = cli.build_config(["--ref", "dev", "--area", "dec"])

        self.assertIsNone(result.oc_host)
        self.assertFalse(result.skip_opencode)

    def test_empty_area_is_a_usage_error(self) -> None:
        self.assertEqual(_usage_exit_code(["--ref", "dev", "--skip-opencode", "--area", " "]), 2)

    def test_unknown_option_is_a_usage_error(self) -> None:
        self.assertEqual(_usage_exit_code(["--ref", "dev", "--skip-opencode", "--no-such-option"]), 2)


class TestMain(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-cli-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.token_file = write_token_file(self.tmp)
        self.host = FakeHost(
            images={config.DEFAULT_CLAUDE_IMAGE: "sha256:aaa", config.DEFAULT_PLANTUML_IMAGE: "sha256:bbb"},
            refs={"dev": FAKE_SHA},
        )
        self.argv = [
            "--ref",
            "dev",
            "--skip-opencode",
            "--token-file",
            str(self.token_file),
            "--out",
            str(self.tmp / "records"),
            "--keep-run-dir",
        ]
        # the temporary token env file of a run must stay inside this test's directory
        patcher = mock.patch.object(environment, "default_secret_dir", return_value=self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _main(self, **kwargs: object) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            kwargs.setdefault("stages", stub_stages())
            result = cli.main(
                self.argv,
                host=self.host,
                work_root=self.tmp / "work",
                plans_dir=write_plans(self.tmp / "plans"),
                **kwargs,
            )
        return result, out.getvalue()

    def test_a_passing_stub_run_prints_the_summary_and_exits_0(self) -> None:
        result, output = self._main(driver=StubDriver(FIXTURES_DIR / "stub-pass.ndjson", stub_transcripts()))

        self.assertEqual(result, 0)
        self.assertIn("verdict: pass", output)
        self.assertIn("full run)", output)
        self.assertIn("[seed_call] ok", output)
        self.assertIn("[coverage] ok: 8 of 8 items covered (scope: all)", output)
        self.assertIn("=== PASS === full run: all 3 areas", output)
        self.assertIn("steps: 10 of 10 passed, 0 to review, 0 failed, 0 disagreements", output)
        self.assertEqual(len(list((self.tmp / "records").glob("*.json"))), 1)

    def test_a_run_with_a_step_to_review_prints_it_and_exits_3(self) -> None:
        old = '\\"step\\": \\"dec.get\\", \\"result\\": \\"PASS\\"'
        new = '\\"step\\": \\"dec.get\\", \\"result\\": \\"FAIL\\"'
        text = (FIXTURES_DIR / "plan-dec.ndjson").read_text(encoding="utf-8")
        assert old in text
        changed = self.tmp / "review-dec.ndjson"
        changed.write_text(text.replace(old, new), encoding="utf-8")
        transcripts = {**stub_transcripts(), "dec.ndjson": changed}

        result, output = self._main(driver=StubDriver(FIXTURES_DIR / "stub-pass.ndjson", transcripts))

        self.assertEqual(result, cli.EXIT_PASS_WITH_REVIEW)
        self.assertEqual(result, 3)
        self.assertIn("=== PASS-WITH-REVIEW === full run: all 3 areas", output)
        self.assertIn("TO REVIEW: 1 step(s) where every check held but the agent reported FAIL: dec.get", output)
        self.assertIn("steps: 9 of 10 passed, 1 to review, 0 failed, 1 disagreements", output)
        self.assertIn("verdict: pass-with-review (run ", output)
        self.assertIn("review them (see 'Disagreements to review' in report.md); exit code 3", output)

    def test_without_skip_opencode_the_opencode_part_runs_and_its_failure_fails_the_run(self) -> None:
        self.argv = [arg for arg in self.argv if arg != "--skip-opencode"] + ["--oc-host", "oc-test"]
        self.host.ssh_hosts.add("oc-test")

        result, output = self._main(driver=StubDriver(FIXTURES_DIR / "stub-pass.ndjson", stub_transcripts()))

        # the stub run has no harness_install check, so no verified setup snapshot exists
        self.assertEqual(result, 1)
        self.assertIn("verdict: fail", output)
        self.assertIn("[opencode_check] failed: no setup snapshot verified by the harness_install check", output)
        self.assertNotIn("incomplete", output)

    def test_under_another_area_the_opencode_part_is_skipped_with_its_reason(self) -> None:
        self.argv = [arg for arg in self.argv if arg != "--skip-opencode"] + ["--oc-host", "oc-test", "--area", "dec"]
        self.host.ssh_hosts.add("oc-test")

        result, output = self._main(driver=StubDriver(FIXTURES_DIR / "stub-pass.ndjson", stub_transcripts()))

        self.assertEqual(result, 0, output)
        self.assertIn("[opencode_check] skipped: not a full run (--area dec)", output)
        self.assertIn("opencode: skipped (not a full run (--area dec)", output)

    def test_unowned_items_fail_the_run_by_default_before_any_agent_call(self) -> None:
        self.host.surface_answer["tools"] = ["create_dec", "get_dec", "list_dec", "delete"]
        driver = StubDriver(FIXTURES_DIR / "stub-pass.ndjson", stub_transcripts())

        result, output = self._main(driver=driver)

        self.assertEqual(result, 1)
        self.assertIn("[load_plans] failed: no plan owns the tool(s): delete", output)
        self.assertEqual(driver.calls, [])

    def test_no_enforce_ownership_lists_the_unowned_items_and_runs(self) -> None:
        self.host.surface_answer["tools"] = ["create_dec", "get_dec", "list_dec", "delete"]
        self.argv.append("--no-enforce-ownership")
        driver = StubDriver(FIXTURES_DIR / "stub-pass.ndjson", stub_transcripts())

        result, output = self._main(driver=driver)

        self.assertEqual(result, 0)
        self.assertIn("ownership NOT enforced", output)
        self.assertIn("1 registered items have no owner (ownership not enforced)", output)
        self.assertIn("[coverage] ok: 8 of 9 items covered (scope: all); 1 missing items have no owner", output)
        self.assertEqual(len(driver.calls), 3)

    def test_area_runs_the_seed_area_and_that_area_only(self) -> None:
        self.argv += ["--area", "dec"]
        driver = StubDriver(FIXTURES_DIR / "stub-pass.ndjson", stub_transcripts())

        result, output = self._main(driver=driver)

        self.assertEqual(result, 0)
        self.assertEqual([call.transcript_path.name for call in driver.calls], ["seed.ndjson", "dec.ndjson"])
        self.assertIn("[coverage] ok: 6 of 6 items covered (scope: dec)", output)
        self.assertIn("verdict: pass (run ", output)
        self.assertIn("--area dec, NOT a full run)", output)
        self.assertIn("=== PASS === PARTIAL run (--area dec)", output)
        self.assertEqual([path.name.split("-area-")[1] for path in (self.tmp / "records").glob("*.json")], ["dec.json"])
        (record,) = (self.tmp / "records").glob("*.json")
        scope = json.loads(record.read_text(encoding="utf-8"))["scope"]
        self.assertEqual((scope["full_run"], scope["area"], scope["areas_run"]), (False, "dec", ["seed", "dec"]))
        self.assertIn("NOT a full run", scope["statement"])

    def test_an_unknown_area_fails_before_any_agent_call(self) -> None:
        self.argv += ["--area", "nope"]
        driver = StubDriver(FIXTURES_DIR / "stub-pass.ndjson", stub_transcripts())

        result, output = self._main(driver=driver)

        self.assertEqual(result, 1)
        self.assertIn("[preflight] failed: --area 'nope' is not an area of the plans", output)
        self.assertIn("[start_environment] skipped: not run: stage preflight failed", output)
        self.assertEqual(driver.calls, [])

    def test_default_driver_is_claude_code_in_the_run_container(self) -> None:
        result, output = self._main()

        self.assertEqual(result, 1)
        self.assertIn("verdict: fail", output)
        self.assertIn("[seed_call] failed: RuntimeError: no result event", output)
        exec_calls = [call for call in self.host.docker_calls("exec") if "claude" in call]
        self.assertEqual(len(exec_calls), 1)
        self.assertRegex(exec_calls[0][exec_calls[0].index("claude") - 1], r"^specmgr-agent-test-\d{8}T\d{6}Z-claude$")
        self.assertEqual(self.host.docker_calls("rm")[0][-1], exec_calls[0][exec_calls[0].index("claude") - 1])

    def test_failed_preflight_exits_1_and_names_the_problem(self) -> None:
        self.token_file.chmod(0o644)

        result, output = self._main(driver=StubDriver(FIXTURES_DIR / "stub-pass.ndjson"))

        self.assertEqual(result, 1)
        self.assertIn("[preflight] failed", output)
        self.assertIn("expected 600", output)

    def test_passing_stages_exit_0(self) -> None:
        def ok(context: pipeline.RunContext) -> pipeline.StageOutcome:
            return pipeline.StageOutcome(pipeline.STATUS_OK)

        result, output = self._main(stages=[pipeline.Stage("only", ok)])

        self.assertEqual(result, 0)
        self.assertIn("verdict: pass", output)

    def test_run_directories_are_created_under_the_given_work_root(self) -> None:
        self._main(driver=StubDriver(FIXTURES_DIR / "stub-pass.ndjson"))

        result = sorted(path.name.split(".", 1)[1:] for path in (self.tmp / "work").iterdir())

        self.assertEqual(result, [[], ["results"]])


if __name__ == "__main__":
    unittest.main()
