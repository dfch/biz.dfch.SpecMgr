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

"""`agent_test.report` and the report, final-check and cleanup stages (Task 240.120).

The report with a failed and a skipped stage, the run record's content,
naming and scope, the token scan after the report, the removal of the run
directory, and the stub runs of ACC-005 (the agent's false pass and the
unconfirmed agent failure) through the whole pipeline. No Docker, no
Claude.
"""

from __future__ import annotations

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent_test import checkbase, checks, pipeline, plans, report
from agent_test.config import DEFAULT_CLAUDE_IMAGE, DEFAULT_PLANTUML_IMAGE, RunConfig
from agent_test.driver import AgentResult, StubDriver

from .conftest import (
    FAKE_SHA,
    FIXTURES_DIR,
    FakeHost,
    stub_stages,
    stub_transcripts,
    write_plans,
    write_token_file,
)

_RUN_ID = "20260101T000000Z"
_PASS = FIXTURES_DIR / "stub-pass.ndjson"


def _verdict(
    step_id: str, area: str, *, verdict: str = "pass", reason: str = "ok", **changes: object
) -> checks.StepVerdict:
    values: dict[str, object] = {
        "call": area,
        "area": area,
        "step_id": step_id,
        "kind": plans.STEP_TOOL,
        "item": "get_dec",
        "server": "specmgr",
        "verdict": verdict,
        "reason": reason,
        "check_ok": verdict == "pass",
        "agent_result": "PASS",
        "agent_actual": "the agent's own words",
        "expected": ("is_error false",),
        "actual_text": '{"frontmatter": {}}',
        "actual_is_error": False,
    }
    values.update(changes)
    return checks.StepVerdict(**values)  # type: ignore[arg-type]


class _ReportCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-report-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.plan_set = plans.load_plan_set(write_plans(self.tmp / "plans"))
        self.config = RunConfig(
            ref="dev",
            token_file=write_token_file(self.tmp),
            work_root=self.tmp / "work",
            repo_root=self.tmp / "repo",
            out_dir=self.tmp / "records",
        )

    def _input(self, **changes: object) -> report.ReportInput:
        values: dict[str, object] = {
            "run_id": _RUN_ID,
            "config": self.config,
            "verdict": "fail",
            "commit_sha": FAKE_SHA,
            "started_utc": "2026-01-01T00:00:00Z",
            "ended_utc": "2026-01-01T00:30:00Z",
            "wall_time_s": 1800.0,
            "stages": [
                report.StageRecord("preflight", "ok", "commit x", 0.1),
                report.StageRecord("area_calls", "failed", "calls ended with an error: dec", 100.0),
                report.StageRecord("opencode_check", "skipped", "--skip-opencode given", 0.0),
                report.StageRecord("prepare_run", "ok", f"{self.config.run_dir(_RUN_ID)} at {FAKE_SHA}", 1.0),
            ],
            "plan_set": self.plan_set,
            "specs": {
                "dec": plans.CallSpec("dec", "dec", "specmgr", "plan", ()),
                "prompts.create_dec": plans.CallSpec("prompts.create_dec", "prompts", "specmgr", "/x", ()),
            },
            "agent_results": {
                "dec": AgentResult(True, num_turns=3, usage={"input_tokens": 10, "output_tokens": 5}, wall_time_s=12.5),
                "prompts.create_dec": AgentResult(False, num_turns=2, usage={"input_tokens": 1}, wall_time_s=2.0),
            },
            "step_verdicts": [
                _verdict("dec.get", "dec"),
                _verdict(
                    "dec.list",
                    "dec",
                    verdict="fail",
                    reason="agent_false_pass",
                    disagreement="agent_false_pass",
                    failed_checks=("results: length 1: found 2",),
                ),
                _verdict(
                    "prompts.create_dec",
                    "prompts",
                    kind=plans.STEP_PROMPT,
                    item="create_dec",
                    call="prompts.create_dec",
                    agent_result=None,
                    actual_text="done\nRESULT: 123 created",
                ),
            ],
            "checks": [
                checkbase.CheckOutcome("steps", "failed", "2 of 3 steps passed", area=None, where="transcripts"),
                checkbase.CheckOutcome("proof_sse", "skipped", "not in the scope", area="transports"),
            ],
            "image_ids": {DEFAULT_CLAUDE_IMAGE: "sha256:aaa", DEFAULT_PLANTUML_IMAGE: "sha256:bbb"},
            "versions": {"python": "3.13.13", "specmgr": "0.38.0", "claude_code": ["2.1.326"]},
            "run_dir_policy": "removed after the report",
        }
        values.update(changes)
        return report.ReportInput(**values)  # type: ignore[arg-type]


class TestBuildReport(_ReportCase):
    def test_the_report_names_the_failed_and_the_skipped_stages_and_checks(self) -> None:
        result = report.build_report(self._input())

        self.assertEqual(result["verdict"], "fail")
        self.assertEqual(result["failed_stages"], ["area_calls"])
        self.assertEqual(result["failed_checks"], ["steps"])
        self.assertIn({"part": "stage opencode_check", "reason": "--skip-opencode given"}, result["skipped"])
        self.assertIn({"part": "check proof_sse", "reason": "not in the scope"}, result["skipped"])
        self.assertEqual(
            result["step_counts"],
            {"judged": True, "total": 3, "passed": 2, "review": 0, "failed": 1, "disagreements": 1},
        )
        self.assertEqual(result["review_steps"], [])
        self.assertEqual([item["step"] for item in result["disagreements"]], ["dec.list"])
        self.assertEqual(result["prompts"][0]["result_line"], "RESULT: 123 created")
        self.assertTrue(result["prompts"][0]["invoked"])
        self.assertEqual(result["tokens"], {"input_tokens": 11, "output_tokens": 5, "total": 16})

    def test_the_areas_have_their_result_and_the_unrun_ones_are_marked(self) -> None:
        result = {row["area"]: row for row in report.build_report(self._input())["areas"]}

        self.assertEqual(result["dec"]["status"], "fail")
        self.assertEqual((result["dec"]["passed"], result["dec"]["failed"], result["dec"]["disagreements"]), (1, 1, 1))
        self.assertEqual(result["prompts"]["status"], "pass")
        self.assertEqual(result["dec"]["tokens"], 15)

    def test_under_area_the_other_areas_are_skipped_and_the_scope_says_partial(self) -> None:
        data = self._input(config=dataclasses.replace(self.config, area="dec"), verdict="pass")

        result = report.build_report(data)

        self.assertFalse(result["scope"]["full_run"])
        self.assertIn("this is NOT a full run", result["scope"]["statement"])
        self.assertEqual(result["scope"]["areas_run"], ["seed", "dec"])
        self.assertEqual({row["area"]: row["status"] for row in result["areas"]}["prompts"], "skipped")
        self.assertIn({"part": "area prompts", "reason": "--area dec"}, result["skipped"])

    def test_without_step_verdicts_the_areas_are_not_judged(self) -> None:
        result = report.build_report(self._input(step_verdicts=None))

        self.assertEqual({row["status"] for row in result["areas"]}, {"not judged"})
        self.assertFalse(result["step_counts"]["judged"])

    def test_the_markdown_says_what_failed_and_lists_every_part(self) -> None:
        result = report.render_markdown(report.build_report(self._input()))

        self.assertTrue(result.startswith("# Agent acceptance test of specmgr: FAIL\n"))
        self.assertIn("## What failed\n\n- Failed stages: area_calls\n- Failed checks: steps", result)
        self.assertIn("- stage opencode_check: --skip-opencode given", result)
        self.assertIn("| dec.list | dec | agent_false_pass | PASS | the agent's own words |", result)
        self.assertIn("### dec.list (agent_false_pass)", result)
        self.assertIn("- Failed: results: length 1: found 2", result)
        self.assertIn("| create_dec | prompts.create_dec | true | pass | RESULT: 123 created |", result)
        self.assertIn("### dec\n", result)
        self.assertIn("| dec.get | get_dec | pass | is_error false |", result)

    def test_the_summary_names_the_verdict_the_scope_and_the_failures(self) -> None:
        result = report.summary_lines(report.build_report(self._input()), Path("r.md"), None)

        self.assertEqual(result[0], "=== FAIL === full run: all 3 areas")
        self.assertIn("stages failed: area_calls", result)
        self.assertIn("checks: 1 failed, 1 skipped (failed: steps)", result)
        self.assertIn("run record: not written", result)


class TestStepsToReview(_ReportCase):
    """Owner decision 2026-11-30: an unconfirmed agent failure is visible but does not fail the run."""

    def _review_input(self) -> report.ReportInput:
        return self._input(
            verdict="pass-with-review",
            stages=[report.StageRecord("preflight", "ok", "commit x", 0.1)],
            step_verdicts=[
                _verdict("dec.get", "dec"),
                _verdict(
                    "dec.list",
                    "dec",
                    verdict="review",
                    reason="unconfirmed_agent_failure",
                    disagreement="unconfirmed_agent_failure",
                    check_ok=True,
                    agent_result="FAIL",
                    agent_actual="ran in parallel with dec.get, which the rules forbid",
                    actual_text='{"total": 2}',
                ),
            ],
            checks=[checkbase.CheckOutcome("steps", "ok", "1 of 2 steps passed, 1 to review", where="transcripts")],
        )

    def test_the_report_counts_and_lists_the_step_to_review(self) -> None:
        result = report.build_report(self._review_input())

        self.assertEqual(result["verdict"], "pass-with-review")
        self.assertEqual(
            result["step_counts"],
            {"judged": True, "total": 2, "passed": 1, "review": 1, "failed": 0, "disagreements": 1},
        )
        self.assertEqual([item["step"] for item in result["review_steps"]], ["dec.list"])
        self.assertEqual(result["failed_steps"], [])
        areas = {row["area"]: row for row in result["areas"]}
        self.assertEqual(
            (areas["dec"]["status"], areas["dec"]["review"], areas["dec"]["failed"]), ("pass-with-review", 1, 0)
        )

    def test_the_markdown_shows_the_review_at_the_top_and_in_its_own_section(self) -> None:
        result = report.render_markdown(report.build_report(self._review_input()))

        self.assertTrue(
            result.startswith(
                "# Agent acceptance test of specmgr: PASS-WITH-REVIEW\n\n> **1 disagreement(s) to review.**"
            )
        )
        self.assertIn("`dec.list` the agent reported FAIL while the check held", result)
        self.assertIn("- Steps: 1 of 2 passed, 1 to review, 0 failed, 1 disagreements", result)
        section = result.split("## Disagreements to review\n", 1)[1].split("## Stages", 1)[0]
        self.assertIn(
            "| dec.list | dec | get_dec | ran in parallel with dec.get, which the rules forbid | "
            'is_error false; {"total": 2} | is_error false |',
            section,
        )
        self.assertLess(result.index("## Disagreements to review"), result.index("## Stages"))
        self.assertIn("| dec.list | get_dec | review (unconfirmed_agent_failure) |", result)

    def test_without_a_step_to_review_the_section_says_none(self) -> None:
        result = report.render_markdown(report.build_report(self._input()))

        self.assertIn("## Disagreements to review\n\nNone.\n", result)
        self.assertNotIn("to review.**", result)

    def test_the_summary_names_the_verdict_and_every_step_to_review(self) -> None:
        result = report.summary_lines(report.build_report(self._review_input()), Path("r.md"), None)

        self.assertEqual(result[0], "=== PASS-WITH-REVIEW === full run: all 3 areas")
        self.assertEqual(
            result[1],
            "TO REVIEW: 1 step(s) where every check held but the agent reported FAIL: dec.list "
            "(see 'Disagreements to review' in report.md)",
        )
        self.assertIn("steps: 1 of 2 passed, 1 to review, 0 failed, 1 disagreements", result)

    def test_the_record_keeps_the_ids_of_the_steps_to_review_and_no_agent_text(self) -> None:
        result = report.build_run_record(report.build_report(self._review_input()))

        self.assertEqual(result["verdict"], "pass-with-review")
        self.assertEqual(
            result["steps"]["review_steps"], [{"step": "dec.list", "call": "dec", "kind": "unconfirmed_agent_failure"}]
        )
        self.assertEqual(
            result["steps"]["disagreement_steps"], [{"step": "dec.list", "kind": "unconfirmed_agent_failure"}]
        )
        self.assertEqual((result["steps"]["review"], result["steps"]["failed"]), (1, 0))
        self.assertNotIn("which the rules forbid", json.dumps(result))


class TestRunRecord(_ReportCase):
    def test_the_record_has_the_numbers_and_no_text_of_a_step_or_the_agent(self) -> None:
        document = report.build_report(self._input())

        result = report.build_run_record(document)

        for key in ("verdict", "scope", "commit_sha", "versions", "images", "limits", "variables", "areas", "calls"):
            self.assertIn(key, result)
        self.assertEqual(result["images"]["claude_code"], {"ref": DEFAULT_CLAUDE_IMAGE, "id": "sha256:aaa"})
        self.assertEqual(result["steps"]["failed_steps"], [{"step": "dec.list", "reason": "agent_false_pass"}])
        self.assertEqual(result["steps"]["disagreement_steps"], [{"step": "dec.list", "kind": "agent_false_pass"}])
        text = json.dumps(result)
        self.assertNotIn("the agent's own words", text)
        self.assertNotIn("RESULT: 123", text)
        self.assertNotIn("frontmatter", text)

    def test_scrub_replaces_every_host_directory(self) -> None:
        document = report.build_run_record(report.build_report(self._input()))

        result = json.dumps(report.scrub(document, report.host_replacements(self.config, _RUN_ID)))

        self.assertNotIn(str(self.tmp), result)
        self.assertIn(f"<run> at {FAKE_SHA}", result)

    def test_scrub_replaces_the_oc_farm_host_and_every_path_on_it(self) -> None:
        # owner decision I1 (2026-12-04): no ssh alias or host name, no path on the oc-farm host
        golden = str(Path.home() / "src/llmops/config/golden")
        clone = "~/src/oc-farm/runs/314cdc65-627e-4d3f-b636-43fb1fb68f63/src/biz.dfch.SpecMgr"
        config = dataclasses.replace(self.config, oc_host="ochost7", skip_opencode=False)
        golden_check = {
            "name": "opencode_golden_dir",
            "status": "ok",
            "detail": f"{golden} (from the remote ~/.bashrc)",
            "area": None,
            "where": "oc-farm",
            "data": {"value": golden, "source": "the remote ~/.bashrc"},
        }
        opencode = {
            "status": "ok",
            "reason": "",
            "oc_host": "ochost7",
            "instance": {"id": "314cdc65-627e-4d3f-b636-43fb1fb68f63", "clone": clone},
            "cleanup": {"status": "ok", "detail": "removed on ochost7: not in oc-farm list"},
            "checks": [golden_check],
            "commands": [],
        }
        document = report.build_report(self._input(config=config, opencode=opencode))
        document["checks"] = [*document["checks"], golden_check]
        replacements, patterns = report.record_replacements(config, _RUN_ID, document)

        result = report.scrub(report.build_run_record(document), replacements, patterns)

        text = json.dumps(result)
        self.assertNotIn("ochost7", text)
        self.assertNotIn("~/src/oc-farm", text)
        self.assertNotIn("src/llmops", text)
        self.assertEqual(result["opencode"]["oc_host"], "<oc-host>")
        self.assertEqual(result["opencode"]["instance"]["clone"], clone.replace("~/src/oc-farm", "<oc-farm>"))
        self.assertIn("<oc-golden-dir> (from the remote ~/.bashrc)", text)
        self.assertIn("oc-farm list", text)  # the program name stays; only the host and its paths go

    def test_the_host_name_is_replaced_as_a_whole_word_only(self) -> None:
        config = dataclasses.replace(self.config, oc_host="oc")

        result = report.scrub(
            {"a": "oc", "b": "oc-farm on oc.", "c": "doc oc_x"}, [], [(report.host_pattern(config), "<oc-host>")]
        )

        self.assertEqual(result, {"a": "<oc-host>", "b": "oc-farm on <oc-host>.", "c": "doc oc_x"})

    def test_the_record_name_carries_the_scope_and_a_run_id_against_a_collision(self) -> None:
        out = self.tmp / "records"
        out.mkdir()

        first = report.record_path(out, "2026-01-01", FAKE_SHA, None, _RUN_ID)
        first.write_text("{}", encoding="utf-8")
        second = report.record_path(out, "2026-01-01", FAKE_SHA, None, "20260101T120000Z")
        partial = report.record_path(out, "2026-01-01", FAKE_SHA, "transports", _RUN_ID)

        self.assertEqual(first.name, "2026-01-01-01234567.json")
        self.assertEqual(second.name, "2026-01-01-01234567-20260101T120000Z.json")
        self.assertEqual(partial.name, "2026-01-01-01234567-area-transports.json")


class _PipelineCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-report-stage-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.lines: list[str] = []

    def _context(self, driver: StubDriver, **changes: object) -> pipeline.RunContext:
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
        )
        config = dataclasses.replace(config, **changes)
        host = FakeHost(
            images={DEFAULT_CLAUDE_IMAGE: "sha256:aaa", DEFAULT_PLANTUML_IMAGE: "sha256:bbb"}, refs={"dev": FAKE_SHA}
        )
        return pipeline.RunContext(config=config, host=host, driver=driver, run_id=_RUN_ID, progress=self.lines.append)

    def _run(self, context: pipeline.RunContext, stages: list[pipeline.Stage] | None = None) -> pipeline.PipelineResult:
        return pipeline.run_pipeline(context, stages if stages is not None else stub_stages())

    def _statuses(self, result: pipeline.PipelineResult) -> dict[str, pipeline.StageOutcome]:
        return {entry.name: entry.outcome for entry in result.stages}

    def _record(self) -> dict[str, object]:
        (path,) = (self.tmp / "records").glob("*.json")
        return json.loads(path.read_text(encoding="utf-8"))

    def _transcript(self, name: str, old: str, new: str) -> Path:
        text = (FIXTURES_DIR / name).read_text(encoding="utf-8")
        assert old in text, old
        result = self.tmp / f"changed-{name}"
        result.write_text(text.replace(old, new), encoding="utf-8")
        return result


class TestReportStage(_PipelineCase):
    def test_a_passing_stub_run_writes_the_report_the_record_and_removes_the_run_directory(self) -> None:
        sut = self._context(StubDriver(_PASS, stub_transcripts()))

        result = self._run(sut)

        statuses = self._statuses(result)
        self.assertEqual(result.verdict, pipeline.VERDICT_PASS)
        self.assertEqual(statuses["report"].status, pipeline.STATUS_OK)
        self.assertEqual(statuses["cleanup"].status, pipeline.STATUS_OK)
        self.assertFalse(sut.run_dir.exists())
        self.assertTrue((sut.results_dir / "transcripts" / "dec.ndjson").is_file())
        self.assertTrue((sut.results_dir / "report.md").is_file())
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["verdict"], "pass")
        self.assertEqual(document["token_scan"]["status"], "ok")
        self.assertEqual(document["run_record"], "2026-" + document["started_utc"][5:10] + "-01234567.json")
        record = self._record()
        self.assertEqual(record["verdict"], "pass")
        self.assertTrue(record["scope"]["full_run"])
        self.assertEqual(len(record["calls"]), 3)
        self.assertNotIn(str(self.tmp), json.dumps(record))
        self.assertEqual(sut.state[pipeline.STATE_SUMMARY][0], "=== PASS === full run: all 3 areas")
        self.assertEqual(document["run_dir"], "removed after the report (the results directory stays)")
        self.assertEqual(record["run_dir"], "removed after the report (the results directory stays)")
        self.assertIn(
            "run directory: removed after the report (the results directory stays)", sut.state[pipeline.STATE_SUMMARY]
        )
        markdown = (sut.results_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("- Run directory: removed after the report (the results directory stays)", markdown)

    def test_a_failed_removal_is_stated_in_the_report_the_record_and_the_summary(self) -> None:
        # Task 300.140 (I5): the outcome of the removal, not only the intent
        sut = self._context(StubDriver(_PASS, stub_transcripts()))

        with mock.patch.object(pipeline.shutil, "rmtree", side_effect=PermissionError("denied")):
            result = self._run(sut)

        self.assertEqual(result.verdict, pipeline.VERDICT_PASS)
        cleanup = self._statuses(result)["cleanup"]
        self.assertEqual(cleanup.status, pipeline.STATUS_WARNING)
        self.assertTrue(sut.run_dir.is_dir())
        expected = "kept: the removal after the report failed (PermissionError: denied)"
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["run_dir"], expected)
        self.assertEqual(document["verdict"], "pass")
        self.assertEqual(self._record()["run_dir"], expected)
        self.assertIn(f"run directory: {expected}", sut.state[pipeline.STATE_SUMMARY])
        markdown = (sut.results_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn(f"- Run directory: {expected}", markdown)

    def test_the_report_and_the_record_state_the_harness_tree(self) -> None:
        # Task 400.160: the plans directory of the stub run is `<tmp>/plans`, so the harness tree is `<tmp>`
        sut = self._context(StubDriver(_PASS, stub_transcripts()))
        sut.host.git_status[self.tmp.name] = "?? plans/new.toml\n"  # type: ignore[attr-defined]

        self._run(sut)

        expected = {"commit": FAKE_SHA, "uncommitted_changes": True}
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["harness_tree"], expected)
        self.assertEqual(self._record()["harness_tree"], expected)
        markdown = (sut.results_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn(f"- Harness tree (the plans): commit `{FAKE_SHA}`, with uncommitted changes", markdown)

    def test_a_run_that_does_not_pass_keeps_the_run_directory(self) -> None:
        # Task 400.180: `fail` (here), `incomplete` and `pass-with-review` keep the raw evidence
        def broken(context: pipeline.RunContext) -> pipeline.StageOutcome:
            return pipeline.StageOutcome(pipeline.STATUS_FAILED, "broken")

        sut = self._context(StubDriver(_PASS, stub_transcripts()))
        stages = pipeline.replace_stage(stub_stages(), pipeline.STAGE_CHECKS, broken)

        result = self._run(sut, stages)

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        cleanup = self._statuses(result)["cleanup"]
        self.assertEqual(cleanup.status, pipeline.STATUS_SKIPPED)
        self.assertIn("the run did not pass (fail)", cleanup.detail)
        self.assertTrue(sut.run_dir.is_dir())
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["run_dir"], "kept (the run did not pass: fail)")

    def test_the_run_directory_policy_per_verdict(self) -> None:
        cases = {
            (False, pipeline.VERDICT_PASS): "to be removed after the report (the results directory stays)",
            (False, pipeline.VERDICT_FAIL): "kept (the run did not pass: fail)",
            (False, pipeline.VERDICT_INCOMPLETE): "kept (the run did not pass: incomplete)",
            (False, pipeline.VERDICT_PASS_WITH_REVIEW): "kept (the run did not pass: pass-with-review)",
            (True, pipeline.VERDICT_PASS): "kept (--keep-run-dir)",
            (True, pipeline.VERDICT_FAIL): "kept (--keep-run-dir)",
        }
        for (keep, verdict), expected in cases.items():
            with self.subTest(keep=keep, verdict=verdict):
                self.assertEqual(pipeline.run_dir_policy(keep, verdict), expected)

    def test_keep_run_dir_keeps_the_run_directory(self) -> None:
        sut = self._context(StubDriver(_PASS, stub_transcripts()), keep_run_dir=True)

        result = self._run(sut)

        self.assertEqual(self._statuses(result)["cleanup"].status, pipeline.STATUS_SKIPPED)
        self.assertTrue(sut.run_dir.is_dir())

    def test_a_token_in_a_results_file_fails_the_run_and_the_report_names_the_file(self) -> None:
        token = "fake-token-not-a-secret"
        leak = self._transcript("plan-dec.ndjson", '"rate_limit_event"}', f'"rate_limit_event", "x": "{token}"}}')
        sut = self._context(StubDriver(_PASS, {**stub_transcripts(), "dec.ndjson": leak}))

        result = self._run(sut)

        statuses = self._statuses(result)
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(statuses["report"].status, pipeline.STATUS_FAILED)
        self.assertIn("results/transcripts/dec.ndjson", statuses["report"].detail)
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["verdict"], "fail")
        self.assertEqual(document["token_scan"]["status"], "failed")
        self.assertIn("results/transcripts/dec.ndjson", document["token_scan"]["data"]["files_with_the_token"])
        self.assertEqual(self._record()["verdict"], "fail")
        self.assertIn("checks: ", "\n".join(sut.state[pipeline.STATE_SUMMARY]))

    def test_a_record_that_holds_the_token_is_deleted(self) -> None:
        sut = self._context(StubDriver(_PASS, stub_transcripts()))
        original = report.build_run_record

        def leaking(document: dict[str, object]) -> dict[str, object]:
            result = original(document)
            result["leak"] = "fake-token-not-a-secret"
            return result

        with mock.patch.object(report, "build_run_record", leaking):
            result = self._run(sut)

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(list((self.tmp / "records").glob("*.json")), [])
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["run_record"], "deleted: it held the token")

    def test_the_report_runs_after_a_failed_stage_and_says_what_was_skipped(self) -> None:
        def broken(context: pipeline.RunContext) -> pipeline.StageOutcome:
            return pipeline.StageOutcome(pipeline.STATUS_FAILED, "no surface")

        sut = self._context(StubDriver(_PASS, stub_transcripts()))
        stages = pipeline.replace_stage(stub_stages(), pipeline.STAGE_DISCOVER_SURFACE, broken)

        result = self._run(sut, stages)

        statuses = self._statuses(result)
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(statuses["report"].status, pipeline.STATUS_OK)
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["failed_stages"], ["discover_surface"])
        skipped = {item["part"]: item["reason"] for item in document["skipped"]}
        self.assertEqual(skipped["stage seed_call"], "not run: stage discover_surface failed")
        markdown = (sut.results_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("- Failed stages: discover_surface", markdown)
        self.assertIn("- stage area_calls: not run: stage discover_surface failed", markdown)
        self.assertEqual(self._record()["verdict"], "fail")

    def test_the_host_repository_check_runs_after_the_teardown_and_fails_for_a_change(self) -> None:
        sut = self._context(StubDriver(_PASS, stub_transcripts()))
        (self.tmp / "docs").mkdir()
        (self.tmp / "docs" / "a.md").write_text("v1\n", encoding="utf-8")
        order: list[str] = []

        def teardown(context: pipeline.RunContext) -> pipeline.StageOutcome:
            order.append("teardown")
            (self.tmp / "docs" / "a.md").write_text("v2\n", encoding="utf-8")
            return pipeline.StageOutcome(pipeline.STATUS_OK)

        result = self._run(sut, pipeline.replace_stage(stub_stages(), pipeline.STAGE_TEARDOWN, teardown))

        outcome = self._statuses(result)["final_checks"]
        self.assertEqual(order, ["teardown"])
        self.assertEqual(outcome.status, pipeline.STATUS_FAILED)
        self.assertIn("changed: docs/a.md", outcome.detail)
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)


class TestDisagreementsThroughThePipeline(_PipelineCase):
    """ACC-005 with the stub driver: the agent's verdict never overrides the check."""

    def test_an_agent_pass_for_a_step_whose_transcript_value_does_not_match_fails_the_step(self) -> None:
        # the CLI step expects exit code 0; the transcript says 3, the agent still says PASS
        wrong = self._transcript("plan-dec.ndjson", "0.38.0\\nEXIT=0", "0.38.0\\nEXIT=3")
        sut = self._context(StubDriver(_PASS, {**stub_transcripts(), "dec.ndjson": wrong}))

        result = self._run(sut)

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        verdicts = {item.step_id: item for item in sut.state[pipeline.STATE_STEP_VERDICTS]}
        step = verdicts["dec.cli-version"]
        self.assertEqual((step.verdict, step.disagreement, step.agent_result), ("fail", "agent_false_pass", "PASS"))
        self.assertEqual(step.actual_exit_code, 3)
        markdown = (sut.results_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("### dec.cli-version (agent_false_pass)", markdown)
        self.assertIn("exit 3", markdown)
        self.assertEqual(
            self._record()["steps"]["disagreement_steps"], [{"step": "dec.cli-version", "kind": "agent_false_pass"}]
        )

    def test_an_agent_failure_the_check_does_not_confirm_is_a_review_and_the_run_passes_with_review(self) -> None:
        old = '\\"step\\": \\"dec.get\\", \\"result\\": \\"PASS\\"'
        new = '\\"step\\": \\"dec.get\\", \\"result\\": \\"FAIL\\"'
        unconfirmed = self._transcript("plan-dec.ndjson", old, new)
        sut = self._context(StubDriver(_PASS, {**stub_transcripts(), "dec.ndjson": unconfirmed}))

        result = self._run(sut)

        statuses = self._statuses(result)
        self.assertEqual(result.verdict, pipeline.VERDICT_PASS_WITH_REVIEW)
        self.assertEqual(statuses["checks"].status, pipeline.STATUS_OK)
        self.assertNotIn(pipeline.STATUS_FAILED, {outcome.status for outcome in statuses.values()})
        verdicts = {item.step_id: item for item in sut.state[pipeline.STATE_STEP_VERDICTS]}
        step = verdicts["dec.get"]
        self.assertEqual(step.check_ok, True)
        self.assertEqual(
            (step.verdict, step.disagreement, step.agent_result), ("review", "unconfirmed_agent_failure", "FAIL")
        )
        document = json.loads((sut.results_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(document["verdict"], "pass-with-review")
        self.assertEqual([item["step"] for item in document["disagreements"]], ["dec.get"])
        self.assertEqual([item["step"] for item in document["review_steps"]], ["dec.get"])
        self.assertEqual({row["item"]: row["result"] for row in document["items"]}["get_dec"], "review")
        self.assertEqual({row["area"]: row["status"] for row in document["areas"]}["dec"], "pass-with-review")
        markdown = (sut.results_dir / "report.md").read_text(encoding="utf-8")
        self.assertTrue(markdown.startswith("# Agent acceptance test of specmgr: PASS-WITH-REVIEW\n"))
        record = self._record()
        self.assertEqual(record["verdict"], "pass-with-review")
        self.assertEqual([item["step"] for item in record["steps"]["review_steps"]], ["dec.get"])
        summary = sut.state[pipeline.STATE_SUMMARY]
        self.assertEqual(summary[0], "=== PASS-WITH-REVIEW === full run: all 3 areas")
        self.assertTrue(summary[1].startswith("TO REVIEW: 1 step(s)"))
        # Task 400.180: a run to review keeps its run directory
        self.assertEqual(statuses["cleanup"].status, pipeline.STATUS_SKIPPED)
        self.assertTrue(sut.run_dir.is_dir())

    def test_a_step_to_review_never_hides_a_false_pass_in_the_same_run(self) -> None:
        old = '\\"step\\": \\"dec.get\\", \\"result\\": \\"PASS\\"'
        new = '\\"step\\": \\"dec.get\\", \\"result\\": \\"FAIL\\"'
        both = self.tmp / "both.ndjson"
        text = self._transcript("plan-dec.ndjson", old, new).read_text(encoding="utf-8")
        assert "0.38.0\\nEXIT=0" in text
        both.write_text(text.replace("0.38.0\\nEXIT=0", "0.38.0\\nEXIT=3"), encoding="utf-8")
        sut = self._context(StubDriver(_PASS, {**stub_transcripts(), "dec.ndjson": both}))

        result = self._run(sut)

        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        self.assertEqual(self._statuses(result)["checks"].status, pipeline.STATUS_FAILED)
        verdicts = {item.step_id: item.verdict for item in sut.state[pipeline.STATE_STEP_VERDICTS]}
        self.assertEqual((verdicts["dec.get"], verdicts["dec.cli-version"]), ("review", "fail"))
        self.assertEqual(self._record()["verdict"], "fail")

    def test_the_steps_of_a_call_after_a_failed_call_are_still_judged(self) -> None:
        error = self._transcript("plan-prompt.ndjson", '"is_error": false', '"is_error": true')
        sut = self._context(StubDriver(_PASS, {**stub_transcripts(), "prompts.create_dec.ndjson": error}))

        result = self._run(sut)

        statuses = self._statuses(result)
        self.assertEqual(statuses["area_calls"].status, pipeline.STATUS_FAILED)
        self.assertEqual(statuses["checks"].status, pipeline.STATUS_FAILED)
        verdicts = {item.step_id: item.verdict for item in sut.state[pipeline.STATE_STEP_VERDICTS]}
        self.assertEqual(verdicts["dec.get"], "pass")
        self.assertEqual(verdicts["prompts.create_dec"], "fail")


if __name__ == "__main__":
    unittest.main()
