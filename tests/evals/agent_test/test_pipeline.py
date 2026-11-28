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

import tempfile
import unittest
from pathlib import Path

from agent_test import pipeline
from agent_test.config import DEFAULT_CLAUDE_IMAGE, DEFAULT_PLANTUML_IMAGE, RunConfig
from agent_test.driver import StubDriver, UnavailableDriver

from .conftest import FAKE_SHA, FIXTURES_DIR, FakeHost, write_token_file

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
    "checks",
    "teardown",
    "opencode_check",
    "report",
]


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

        self.assertEqual(result, ["teardown", "report"])

    def test_replace_stage_keeps_order_and_flags(self) -> None:
        stages = pipeline.default_stages()

        result = pipeline.replace_stage(stages, pipeline.STAGE_TEARDOWN, _ok)

        self.assertEqual([stage.name for stage in result], _EXPECTED_STAGE_ORDER)
        self.assertIs(result[10].run, _ok)
        self.assertTrue(result[10].always)
        self.assertIsNot(stages[10].run, _ok)

    def test_replace_stage_rejects_an_unknown_name(self) -> None:
        with self.assertRaises(KeyError):
            pipeline.replace_stage(pipeline.default_stages(), "no-such-stage", _ok)


class TestRunPipelineWithStub(_PipelineCase):
    def test_stub_runs_the_default_stages_end_to_end(self) -> None:
        driver = StubDriver(_PASS)
        sut = self._context(driver)

        result = pipeline.run_pipeline(sut, pipeline.default_stages())

        statuses = self._statuses(result)
        self.assertEqual(list(statuses), _EXPECTED_STAGE_ORDER)
        self.assertEqual(statuses["preflight"], pipeline.STATUS_OK)
        self.assertEqual(statuses["prepare_run"], pipeline.STATUS_OK)
        self.assertEqual(statuses["seed_call"], pipeline.STATUS_OK)
        self.assertEqual(statuses["build_image"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["opencode_check"], pipeline.STATUS_SKIPPED)
        self.assertNotIn(pipeline.STATUS_FAILED, statuses.values())
        self.assertEqual(sut.state[pipeline.STATE_COMMIT_SHA], FAKE_SHA)

    def test_placeholder_stages_make_the_verdict_incomplete_not_pass(self) -> None:
        sut = self._context(StubDriver(_PASS))

        result = pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertEqual(result.verdict, pipeline.VERDICT_INCOMPLETE)

    def test_all_placeholders_replaced_gives_pass(self) -> None:
        sut = self._context(StubDriver(_PASS))
        stages = pipeline.default_stages()
        for name in ("start_environment", "discover_surface", "resolve_seed_ids", "checks", "teardown", "report"):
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
        driver = StubDriver(_PASS)
        sut = self._context(driver)

        pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertEqual(len(driver.calls), 1)
        call = driver.calls[0]
        self.assertEqual(call.prompt, pipeline.PLACEHOLDER_SEED_PROMPT)
        self.assertEqual(call.cwd, sut.run_dir / "agent-cwd")
        self.assertTrue(call.cwd.is_dir())
        self.assertEqual(call.mcp_config, sut.run_dir / "mcp-specmgr.json")
        self.assertEqual(call.transcript_path, sut.results_dir / "transcripts" / "seed.ndjson")
        self.assertTrue(call.transcript_path.is_file())

    def test_transcripts_are_outside_the_run_directory(self) -> None:
        driver = StubDriver(_PASS)
        sut = self._context(driver)

        pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertNotIn(sut.run_dir, driver.calls[0].transcript_path.parents)
        self.assertEqual(sut.results_dir.parent, sut.run_dir.parent)

    def test_progress_has_one_line_per_stage(self) -> None:
        sut = self._context(StubDriver(_PASS))

        pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertEqual(len(self.lines), len(_EXPECTED_STAGE_ORDER))
        self.assertTrue(self.lines[0].startswith("[preflight] ok"))


class TestRunPipelineFailures(_PipelineCase):
    def test_failed_preflight_skips_the_rest_but_runs_teardown_and_report(self) -> None:
        driver = StubDriver(_PASS)
        sut = self._context(driver, rootless=False)

        result = pipeline.run_pipeline(sut, pipeline.default_stages())

        statuses = self._statuses(result)
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(statuses["preflight"], pipeline.STATUS_FAILED)
        self.assertEqual(statuses["prepare_run"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["seed_call"], pipeline.STATUS_SKIPPED)
        self.assertEqual(statuses["teardown"], pipeline.STATUS_PLACEHOLDER)
        self.assertEqual(statuses["report"], pipeline.STATUS_PLACEHOLDER)
        self.assertEqual(driver.calls, [])
        self.assertFalse(sut.run_dir.exists())

    def test_agent_error_fails_the_seed_call(self) -> None:
        sut = self._context(StubDriver(_ERROR))

        result = pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(self._statuses(result)["seed_call"], pipeline.STATUS_FAILED)
        self.assertEqual(self._statuses(result)["area_calls"], pipeline.STATUS_SKIPPED)

    def test_transcript_without_result_event_fails_the_seed_call(self) -> None:
        sut = self._context(StubDriver(_NO_RESULT))

        result = pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertEqual(self._statuses(result)["seed_call"], pipeline.STATUS_FAILED)

    def test_unavailable_driver_fails_the_run(self) -> None:
        sut = self._context(UnavailableDriver())

        result = pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertIn("Task 210.130", result.stages[6].outcome.detail)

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

        stages = pipeline.replace_stage(pipeline.default_stages(), pipeline.STAGE_LOAD_PLANS, load_plans)

        result = pipeline.run_pipeline(sut, stages)

        outcome = result.stages[8].outcome
        self.assertEqual(outcome.status, pipeline.STATUS_FAILED)
        self.assertEqual(outcome.detail, "calls ended with an error: dec")
        self.assertEqual(len(driver.calls), 3)

    def test_existing_run_directory_fails_prepare_run(self) -> None:
        sut = self._context(StubDriver(_PASS))
        sut.run_dir.mkdir(parents=True)

        result = pipeline.run_pipeline(sut, pipeline.default_stages())

        self.assertEqual(self._statuses(result)["prepare_run"], pipeline.STATUS_FAILED)

    def test_harness_bug_runs_the_always_stages_then_propagates(self) -> None:
        sut = self._context(StubDriver(_PASS))
        ran: list[str] = []

        def bug(context: pipeline.RunContext) -> pipeline.StageOutcome:
            raise TypeError("bug")

        def teardown(context: pipeline.RunContext) -> pipeline.StageOutcome:
            ran.append("teardown")
            return pipeline.StageOutcome(pipeline.STATUS_OK)

        stages = pipeline.replace_stage(pipeline.default_stages(), pipeline.STAGE_CHECKS, bug)
        stages = pipeline.replace_stage(stages, pipeline.STAGE_TEARDOWN, teardown)

        with self.assertRaises(TypeError):
            pipeline.run_pipeline(sut, stages)

        self.assertEqual(ran, ["teardown"])


if __name__ == "__main__":
    unittest.main()
