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

"""`agent_test.pipeline` tests: the stub driver runs the skeleton end to end (ACC-012).

No Claude, no Docker, no ssh: the driver is the `StubDriver`, the host is
the `FakeHost`, and the run lives in a temporary directory.
"""

from __future__ import annotations

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

from agent_test import checks, pipeline
from agent_test.config import DEFAULT_CLAUDE_IMAGE, DEFAULT_PLANTUML_IMAGE, RunConfig
from agent_test.driver import StubDriver
from agent_test.host import CommandResult

from .conftest import FAKE_SHA, FIXTURES_DIR, FakeHost, stub_stages, stub_transcripts, write_plans, write_token_file

_PASS = FIXTURES_DIR / "stub-pass.ndjson"
_ERROR = FIXTURES_DIR / "stub-error.ndjson"
_NO_RESULT = FIXTURES_DIR / "stub-no-result.ndjson"
_RUN_ID = "20260101T000000Z"

_EXPECTED_STAGE_ORDER = [
    "preflight",
    "prepare_run",
    "build_image",
    "start_environment",
    "discover_surface",
    "load_plans",
    "seed_call",
    "resolve_seed_ids",
    "area_calls",
    "coverage",
    "checks",
    "teardown",
    "opencode_check",
    "final_checks",
    "report",
    "cleanup",
]


def _stub() -> StubDriver:
    """Return a stub driver whose transcripts make every step of the test plans pass."""
    return StubDriver(_PASS, stub_transcripts())


def _ok(context: pipeline.RunContext) -> pipeline.StageOutcome:
    return pipeline.StageOutcome(pipeline.STATUS_OK, "test")


class _PipelineCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-pipeline-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.lines: list[str] = []

    def _context(self, driver: object, **host_overrides: object) -> pipeline.RunContext:
        config = RunConfig(
            ref="dev",
            token_file=write_token_file(self.tmp),
            skip_opencode=True,
            repo_root=self.tmp,
            work_root=self.tmp / "work",
            fixtures_dir=self.tmp / "no-fixtures",
            plans_dir=write_plans(self.tmp / "plans"),
            secret_dir=self.tmp,
            out_dir=self.tmp / "records",
            keep_run_dir=True,
        )
        host_values: dict[str, object] = {
            "images": {DEFAULT_CLAUDE_IMAGE: "sha256:aaa", DEFAULT_PLANTUML_IMAGE: "sha256:bbb"},
            "refs": {"dev": FAKE_SHA},
        }
        host_values.update(host_overrides)
        return pipeline.RunContext(
            config=config, host=FakeHost(**host_values), driver=driver, run_id=_RUN_ID, progress=self.lines.append
        )

    def _statuses(self, result: pipeline.PipelineResult) -> dict[str, str]:
        return {entry.name: entry.outcome.status for entry in result.stages}


class TestDefaultStages(unittest.TestCase):
    def test_stages_are_in_run_order_with_unique_names(self) -> None:
        result = [stage.name for stage in pipeline.default_stages()]

        self.assertEqual(result, _EXPECTED_STAGE_ORDER)

    def test_teardown_and_report_also_run_after_a_failure(self) -> None:
        result = [stage.name for stage in pipeline.default_stages() if stage.always]

        self.assertEqual(
            result, ["coverage", "checks", "teardown", "opencode_check", "final_checks", "report", "cleanup"]
        )

    def test_replace_stage_keeps_order_and_flags(self) -> None:
        stages = pipeline.default_stages()

        result = pipeline.replace_stage(stages, pipeline.STAGE_TEARDOWN, _ok)

        self.assertEqual([stage.name for stage in result], _EXPECTED_STAGE_ORDER)
        self.assertIs(result[11].run, _ok)
        self.assertTrue(result[11].always)
        self.assertIsNot(stages[11].run, _ok)

    def test_replace_stage_rejects_an_unknown_name(self) -> None:
        with self.assertRaises(KeyError):
            pipeline.replace_stage(pipeline.default_stages(), "no-such-stage", _ok)


class TestRunPipelineWithStub(_PipelineCase):
    def test_stub_runs_the_default_stages_end_to_end(self) -> None:
        driver = _stub()
        sut = self._context(driver)

        result = pipeline.run_pipeline(sut, stub_stages())

        statuses = self._statuses(result)
        self.assertEqual(list(statuses), _EXPECTED_STAGE_ORDER)
        self.assertEqual(statuses["preflight"], pipeline.STATUS_OK)
        self.assertEqual(statuses["prepare_run"], pipeline.STATUS_OK)
        self.assertEqual(statuses["seed_call"], pipeline.STATUS_OK)
        self.assertEqual(statuses["discover_surface"], pipeline.STATUS_OK)
        self.assertEqual(statuses["load_plans"], pipeline.STATUS_OK)
        self.assertEqual(statuses["resolve_seed_ids"], pipeline.STATUS_OK)
        self.assertEqual(statuses["area_calls"], pipeline.STATUS_OK)
        self.assertEqual(statuses["coverage"], pipeline.STATUS_OK)
        self.assertEqual(statuses["checks"], pipeline.STATUS_OK)
        self.assertEqual(statuses["final_checks"], pipeline.STATUS_OK)
        self.assertEqual(statuses["report"], pipeline.STATUS_OK)
        self.assertEqual(statuses["cleanup"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["build_image"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["start_environment"], pipeline.STATUS_OK)
        self.assertEqual(statuses["teardown"], pipeline.STATUS_OK)
        self.assertEqual(statuses["opencode_check"], pipeline.STATUS_SKIPPED)
        self.assertNotIn(pipeline.STATUS_FAILED, statuses.values())
        self.assertEqual(sut.state[pipeline.STATE_COMMIT_SHA], FAKE_SHA)

    def test_a_stub_run_whose_checks_hold_passes(self) -> None:
        sut = self._context(_stub())

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(result.verdict, pipeline.VERDICT_PASS)

    def test_a_placeholder_stage_makes_the_verdict_incomplete_not_pass(self) -> None:
        sut = self._context(_stub())

        def placeholder(context: pipeline.RunContext) -> pipeline.StageOutcome:
            return pipeline.StageOutcome(pipeline.STATUS_PLACEHOLDER, "not implemented yet")

        stages = pipeline.replace_stage(stub_stages(), pipeline.STAGE_OPENCODE_CHECK, placeholder)

        result = pipeline.run_pipeline(sut, stages)

        self.assertEqual(result.verdict, pipeline.VERDICT_INCOMPLETE)

    def test_a_step_to_review_gives_pass_with_review_and_never_hides_a_failure_or_a_placeholder(self) -> None:
        """Owner decision 2026-11-30: fail beats incomplete beats pass-with-review beats pass."""

        def stage(status: str) -> pipeline.StageResult:
            return pipeline.StageResult("x", pipeline.StageOutcome(status), 0.0)

        def step(verdict: str) -> checks.StepVerdict:
            return checks.StepVerdict("dec", "dec", "dec.get", "tool", "get_dec", "specmgr", verdict, "r", True)

        review, passed, failed = step(checks.STEP_REVIEW), step(checks.STEP_PASS), step(checks.STEP_FAIL)
        cases = [
            ([pipeline.STATUS_OK], [passed], pipeline.VERDICT_PASS),
            ([pipeline.STATUS_OK], [passed, failed], pipeline.VERDICT_PASS),  # the steps check fails the stage
            ([pipeline.STATUS_OK, pipeline.STATUS_WARNING], [passed, review], pipeline.VERDICT_PASS_WITH_REVIEW),
            ([pipeline.STATUS_OK, pipeline.STATUS_FAILED], [review], pipeline.VERDICT_FAIL),
            ([pipeline.STATUS_OK, pipeline.STATUS_PLACEHOLDER], [review], pipeline.VERDICT_INCOMPLETE),
            ([pipeline.STATUS_OK], None, pipeline.VERDICT_PASS),
        ]
        for statuses, verdicts, expected in cases:
            with self.subTest(statuses=statuses, verdicts=verdicts and [item.verdict for item in verdicts]):
                result = pipeline._verdict([stage(status) for status in statuses], verdicts)

                self.assertEqual(result, expected)

    def test_a_warning_does_not_change_the_verdict(self) -> None:
        sut = self._context(_stub())

        def warning(context: pipeline.RunContext) -> pipeline.StageOutcome:
            return pipeline.StageOutcome(pipeline.STATUS_WARNING, "could not remove")

        result = pipeline.run_pipeline(sut, pipeline.replace_stage(stub_stages(), pipeline.STAGE_CLEANUP, warning))

        self.assertEqual(result.verdict, pipeline.VERDICT_PASS)

    def test_all_placeholders_replaced_gives_pass(self) -> None:
        sut = self._context(StubDriver(_PASS))
        stages = stub_stages()
        for name in ("discover_surface", "resolve_seed_ids", "checks", "report"):
            stages = pipeline.replace_stage(stages, name, _ok)

        def load_plans(context: pipeline.RunContext) -> pipeline.StageOutcome:
            context.state[pipeline.STATE_SEED_CALL] = pipeline.PlannedCall("seed", "seed plan")
            context.state[pipeline.STATE_AREA_CALLS] = [
                pipeline.PlannedCall("dec", "dec plan"),
                pipeline.PlannedCall("prompts.create_dec", "/mcp__specmgr__create_dec title", self.tmp / "mcp-x.json"),
            ]
            return pipeline.StageOutcome(pipeline.STATUS_OK)

        stages = pipeline.replace_stage(stages, pipeline.STAGE_LOAD_PLANS, load_plans)

        result = pipeline.run_pipeline(sut, stages)

        self.assertEqual(result.verdict, pipeline.VERDICT_PASS)
        self.assertEqual(sorted(sut.state[pipeline.STATE_AGENT_RESULTS]), ["dec", "prompts.create_dec", "seed"])

    def test_seed_call_passes_the_four_call_values_to_the_driver(self) -> None:
        driver = _stub()
        sut = self._context(driver)

        pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(len(driver.calls), 3)
        call = driver.calls[0]
        self.assertTrue(call.prompt.startswith('You are executing a scripted acceptance test of specmgr, area "seed"'))
        self.assertEqual(call.cwd, sut.run_dir / "agent-cwd")
        self.assertTrue(call.cwd.is_dir())
        self.assertEqual(call.mcp_config, sut.run_dir / "mcp-specmgr.json")
        self.assertEqual(call.transcript_path, sut.results_dir / "transcripts" / "seed.ndjson")
        self.assertTrue(call.transcript_path.is_file())

    def test_transcripts_are_outside_the_run_directory(self) -> None:
        driver = StubDriver(_PASS)
        sut = self._context(driver)

        pipeline.run_pipeline(sut, stub_stages())

        self.assertNotIn(sut.run_dir, driver.calls[0].transcript_path.parents)
        self.assertEqual(sut.results_dir.parent, sut.run_dir.parent)

    def test_progress_has_one_line_per_stage(self) -> None:
        sut = self._context(_stub())

        pipeline.run_pipeline(sut, stub_stages())

        stage_lines = [
            line
            for line in self.lines
            if not line.startswith("[check ") and ("] ok" in line or "] skipped" in line or "] placeholder" in line)
        ]
        self.assertEqual(len(stage_lines), len(_EXPECTED_STAGE_ORDER))
        self.assertTrue(self.lines[0].startswith("[preflight] ok"))


class TestRunPipelineFailures(_PipelineCase):
    def test_failed_preflight_skips_the_rest_but_runs_teardown_and_report(self) -> None:
        driver = StubDriver(_PASS)
        sut = self._context(driver, rootless=False)

        result = pipeline.run_pipeline(sut, stub_stages())

        statuses = self._statuses(result)
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(statuses["preflight"], pipeline.STATUS_FAILED)
        self.assertEqual(statuses["prepare_run"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["seed_call"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["teardown"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["checks"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["final_checks"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["report"], pipeline.STATUS_OK)
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["verdict"], "fail")
        self.assertEqual(document["failed_stages"], ["preflight"])
        self.assertIn({"part": "stage seed_call", "reason": "not run: stage preflight failed"}, document["skipped"])
        self.assertEqual(driver.calls, [])
        self.assertFalse(sut.run_dir.exists())
        self.assertEqual(sut.host.docker_calls("rm"), [])

    def test_agent_error_fails_the_seed_call(self) -> None:
        sut = self._context(StubDriver(_ERROR))

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(self._statuses(result)["seed_call"], pipeline.STATUS_FAILED)
        self.assertEqual(self._statuses(result)["area_calls"], pipeline.STATUS_SKIPPED)

    def test_transcript_without_result_event_fails_the_seed_call(self) -> None:
        sut = self._context(StubDriver(_NO_RESULT))

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(self._statuses(result)["seed_call"], pipeline.STATUS_FAILED)

    def test_every_area_call_runs_and_the_failed_ones_are_named(self) -> None:
        driver = StubDriver(_PASS, {"dec.ndjson": _ERROR})
        sut = self._context(driver)

        def load_plans(context: pipeline.RunContext) -> pipeline.StageOutcome:
            context.state[pipeline.STATE_SEED_CALL] = pipeline.PlannedCall("seed", "seed plan")
            context.state[pipeline.STATE_AREA_CALLS] = [
                pipeline.PlannedCall("dec", "dec plan"),
                pipeline.PlannedCall("req", "req plan"),
            ]
            return pipeline.StageOutcome(pipeline.STATUS_OK)

        stages = pipeline.replace_stage(stub_stages(), pipeline.STAGE_LOAD_PLANS, load_plans)
        for name in ("discover_surface", "resolve_seed_ids"):
            stages = pipeline.replace_stage(stages, name, _ok)

        result = pipeline.run_pipeline(sut, stages)

        outcome = result.stages[8].outcome
        self.assertEqual(outcome.status, pipeline.STATUS_FAILED)
        self.assertEqual(outcome.detail, "calls ended with an error: dec")
        self.assertEqual(len(driver.calls), 3)

    def test_area_call_without_result_event_does_not_stop_the_later_calls(self) -> None:
        driver = StubDriver(_PASS, {"dec.ndjson": _NO_RESULT})
        sut = self._context(driver)

        def load_plans(context: pipeline.RunContext) -> pipeline.StageOutcome:
            context.state[pipeline.STATE_SEED_CALL] = pipeline.PlannedCall("seed", "seed plan")
            context.state[pipeline.STATE_AREA_CALLS] = [
                pipeline.PlannedCall("dec", "dec plan"),
                pipeline.PlannedCall("req", "req plan"),
            ]
            return pipeline.StageOutcome(pipeline.STATUS_OK)

        stages = pipeline.replace_stage(stub_stages(), pipeline.STAGE_LOAD_PLANS, load_plans)
        for name in ("discover_surface", "resolve_seed_ids"):
            stages = pipeline.replace_stage(stages, name, _ok)

        result = pipeline.run_pipeline(sut, stages)

        outcome = result.stages[8].outcome
        self.assertEqual(outcome.status, pipeline.STATUS_FAILED)
        self.assertTrue(outcome.detail.startswith("calls ended with an error: dec (no result: "), outcome.detail)
        self.assertNotIn("req", outcome.detail)
        self.assertEqual(len(driver.calls), 3)

    def test_existing_run_directory_fails_prepare_run(self) -> None:
        sut = self._context(StubDriver(_PASS))
        sut.run_dir.mkdir(parents=True)

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(self._statuses(result)["prepare_run"], pipeline.STATUS_FAILED)

    def test_harness_bug_runs_the_always_stages_then_propagates(self) -> None:
        sut = self._context(_stub())
        ran: list[str] = []

        def bug(context: pipeline.RunContext) -> pipeline.StageOutcome:
            raise TypeError("bug")

        def teardown(context: pipeline.RunContext) -> pipeline.StageOutcome:
            ran.append("teardown")
            return pipeline.StageOutcome(pipeline.STATUS_OK)

        stages = pipeline.replace_stage(stub_stages(), pipeline.STAGE_CHECKS, bug)
        stages = pipeline.replace_stage(stages, pipeline.STAGE_TEARDOWN, teardown)

        with self.assertRaises(TypeError):
            pipeline.run_pipeline(sut, stages)

        self.assertEqual(ran, ["teardown"])


class TestEnvironmentStages(_PipelineCase):
    """The Phase 210 stages against the `FakeHost` (no Docker)."""

    _PREFIX = f"specmgr-agent-test-{_RUN_ID}"

    def _secret_files(self) -> list[Path]:
        return sorted(self.tmp.glob("specmgr-agent-test-*.env"))

    def test_prepare_run_clones_the_resolved_commit(self) -> None:
        sut = self._context(StubDriver(_PASS))

        pipeline.run_pipeline(sut, stub_stages())

        checkouts = [call for call in sut.host.commands("git") if call[1] == "checkout"]
        self.assertEqual([call[-1] for call in checkouts], [FAKE_SHA, FAKE_SHA])
        self.assertEqual(sut.state[pipeline.STATE_WORKSPACE]["commit_sha"], FAKE_SHA)
        self.assertTrue((sut.run_dir / "data" / "docs").is_dir())

    def test_prepare_run_without_a_resolved_commit_fails(self) -> None:
        sut = self._context(StubDriver(_PASS))

        result = pipeline.run_pipeline(sut, [pipeline.Stage("prepare_run", pipeline.stage_prepare_run)])

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertIn("no commit to clone", result.stages[0].outcome.detail)

    def test_build_image_is_skipped_without_the_option_and_records_the_ids(self) -> None:
        sut = self._context(StubDriver(_PASS))

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(self._statuses(result)["build_image"], pipeline.STATUS_SKIPPED)
        self.assertEqual(sut.host.docker_calls("build"), [])
        self.assertEqual(
            sut.state[pipeline.STATE_IMAGE_IDS],
            {DEFAULT_CLAUDE_IMAGE: "sha256:aaa", DEFAULT_PLANTUML_IMAGE: "sha256:bbb"},
        )

    def test_build_image_builds_with_the_option_and_records_the_new_id(self) -> None:
        sut = self._context(StubDriver(_PASS), images={DEFAULT_PLANTUML_IMAGE: "sha256:bbb"})
        sut.config = dataclasses.replace(sut.config, build_image=True)

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(self._statuses(result)["build_image"], pipeline.STATUS_OK)
        self.assertEqual(len(sut.host.docker_calls("build")), 1)
        self.assertEqual(sut.state[pipeline.STATE_IMAGE_IDS][DEFAULT_CLAUDE_IMAGE], "sha256:built")
        self.assertEqual(sut.state[pipeline.STATE_ENVIRONMENT].image_ids[DEFAULT_CLAUDE_IMAGE], "sha256:built")

    def test_start_environment_writes_the_config_the_seed_call_uses(self) -> None:
        driver = StubDriver(_PASS)
        sut = self._context(driver)

        pipeline.run_pipeline(sut, stub_stages())

        self.assertTrue(driver.calls[0].mcp_config.is_file())
        self.assertEqual(len(sut.state[pipeline.STATE_ENVIRONMENT].variables), len(sut.host.registry))

    def test_teardown_runs_after_the_agent_calls_and_removes_the_run_objects(self) -> None:
        sut = self._context(StubDriver(_PASS))

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(self._statuses(result)["teardown"], pipeline.STATUS_OK)
        self.assertEqual(
            [call[-1] for call in sut.host.docker_calls("rm")],
            [f"{self._PREFIX}-claude", f"{self._PREFIX}-plantuml", f"{self._PREFIX}-proxy"],
        )
        self.assertEqual(sut.host.docker_calls("network", "rm"), [["network", "rm", f"{self._PREFIX}-net"]])
        self.assertEqual(self._secret_files(), [])

    def test_unknown_registry_variable_fails_the_run_before_any_agent_call_and_tears_down(self) -> None:
        driver = StubDriver(_PASS)
        sut = self._context(driver)
        sut.host.registry.append({"name": "SPECMGR_BRAND_NEW", "default": None, "is_set": False, "value": None})

        result = pipeline.run_pipeline(sut, stub_stages())

        statuses = self._statuses(result)
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(statuses["start_environment"], pipeline.STATUS_FAILED)
        self.assertIn("SPECMGR_BRAND_NEW", result.stages[3].outcome.detail)
        self.assertEqual(statuses["seed_call"], pipeline.STATUS_SKIPPED)
        self.assertEqual(driver.calls, [])
        self.assertEqual(statuses["teardown"], pipeline.STATUS_OK)
        self.assertEqual(len(sut.host.docker_calls("rm")), 3)

    def test_failed_container_start_tears_down_and_leaves_no_env_file_and_no_token_in_the_output(self) -> None:
        sut = self._context(StubDriver(_PASS))
        token = sut.config.token_file.read_text(encoding="utf-8").strip()

        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "run"] and "--env-file" in argv:
                return CommandResult(125, stderr=f"docker: bad env line {token}")
            return None

        sut.host.override = override

        result = pipeline.run_pipeline(sut, stub_stages())

        statuses = self._statuses(result)
        self.assertEqual(statuses["start_environment"], pipeline.STATUS_FAILED)
        self.assertEqual(statuses["teardown"], pipeline.STATUS_OK)
        self.assertEqual(len(sut.host.docker_calls("rm")), 3)
        self.assertEqual(self._secret_files(), [])
        self.assertNotIn(token, "\n".join(self.lines))
        self.assertNotIn(token, "\n".join(entry.outcome.detail for entry in result.stages))

    def test_failed_agent_call_still_tears_down(self) -> None:
        sut = self._context(StubDriver(_NO_RESULT))

        result = pipeline.run_pipeline(sut, stub_stages())

        statuses = self._statuses(result)
        self.assertEqual(statuses["seed_call"], pipeline.STATUS_FAILED)
        self.assertEqual(statuses["teardown"], pipeline.STATUS_OK)
        self.assertEqual(len(sut.host.docker_calls("rm")), 3)

    def test_teardown_that_leaves_an_object_fails_the_run(self) -> None:
        sut = self._context(StubDriver(_PASS))
        sut.host.present = [f"{self._PREFIX}-net"]

        result = pipeline.run_pipeline(sut, stub_stages())

        self.assertEqual(self._statuses(result)["teardown"], pipeline.STATUS_FAILED)
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)

    def test_teardown_is_skipped_when_nothing_was_started(self) -> None:
        sut = self._context(StubDriver(_PASS))

        result = pipeline.run_pipeline(sut, [pipeline.Stage("teardown", pipeline.stage_teardown, always=True)])

        self.assertEqual(result.stages[0].outcome.status, pipeline.STATUS_SKIPPED)
        self.assertEqual(sut.host.calls, [])

    def test_interrupt_runs_the_teardown_then_propagates(self) -> None:
        sut = self._context(StubDriver(_PASS))

        def interrupted(context: pipeline.RunContext) -> pipeline.StageOutcome:
            raise KeyboardInterrupt

        stages = pipeline.replace_stage(stub_stages(), pipeline.STAGE_SEED_CALL, interrupted)

        with self.assertRaises(KeyboardInterrupt):
            pipeline.run_pipeline(sut, stages)

        self.assertEqual(len(sut.host.docker_calls("rm")), 3)
        self.assertIn("[seed_call] failed: interrupted", self.lines)
        self.assertEqual(self._secret_files(), [])


if __name__ == "__main__":
    unittest.main()
