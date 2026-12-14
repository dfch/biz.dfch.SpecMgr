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

"""`agent_test.checks` and `agent_test.checkbase` tests (Task 240.100).

Every check's pass path and fail path, the disagreement rule of REQ-007
(the agent's false pass, the unconfirmed agent failure), the prompt steps,
the not-run steps, the ACC-014 proofs and their `--area` scope. No Docker,
no Claude: the context is built by hand on a `FakeHost`.
"""

from __future__ import annotations

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

from agent_test import checkbase, checks, expressions, plans, transcript
from agent_test.config import RunConfig
from agent_test.coverage import CallEvidence
from agent_test.driver import AgentResult
from agent_test.host import CommandResult
from agent_test.transcript import STATUS_MATCHED, STATUS_MISSING, StepResult, ToolCall

from .conftest import FAKE_SHA, FakeHost, write_plans, write_token_file

_RUN_ID = "20260101T000000Z"


def _expression(table: dict[str, object]) -> expressions.Expression:
    return expressions.parse_expression(table, "test")


def _step(step_id: str, kind: str = plans.STEP_TOOL, item: str | None = "get_dec") -> plans.Step:
    return plans.Step(step_id, kind, item, "do it", "it works", (_expression({"is_error": False}),))


def _result(
    step_id: str,
    *,
    check_ok: bool = True,
    agent: str | None = "PASS",
    status: str = STATUS_MATCHED,
    kind: str = plans.STEP_TOOL,
    server: str = "specmgr",
    is_error: bool = False,
    text: str = '{"ok": true}',
) -> StepResult:
    check = expressions.CheckResult("is_error false", check_ok, "" if check_ok else "is_error was true")
    return StepResult(
        call="dec",
        step_id=step_id,
        kind=kind,
        item="get_dec",
        status=status,
        check_ok=check_ok and status == STATUS_MATCHED,
        checks=(check,) if status == STATUS_MATCHED else (),
        actual=expressions.Actual(is_error=is_error, text=text) if status == STATUS_MATCHED else None,
        server=server,
        agent_result=agent,
        agent_actual="as expected" if agent else None,
        note="" if status == STATUS_MATCHED else "no call of get_dec after the previous step's call",
    )


class TestJudgeStep(unittest.TestCase):
    """The disagreement rule of REQ-007, one case per row of the rule."""

    def test_check_ok_and_agent_pass_passes(self) -> None:
        result = checks.judge_step(_result("dec.a"), "dec")

        self.assertEqual((result.verdict, result.reason, result.disagreement), ("pass", "ok", None))

    def test_agent_false_pass_fails_the_step_with_a_disagreement(self) -> None:
        result = checks.judge_step(_result("dec.a", check_ok=False, agent="PASS"), "dec")

        self.assertEqual(result.verdict, "fail")
        self.assertEqual(result.reason, checks.REASON_AGENT_FALSE_PASS)
        self.assertEqual(result.disagreement, checks.REASON_AGENT_FALSE_PASS)
        self.assertEqual(result.failed_checks, ("is_error false: is_error was true",))

    def test_unconfirmed_agent_failure_is_a_step_to_review_not_a_failure(self) -> None:
        """Owner decision 2026-11-30, "relaxed but visible": the check held, the agent said FAIL."""
        result = checks.judge_step(_result("dec.a", check_ok=True, agent="FAIL"), "dec")

        self.assertEqual(result.verdict, checks.STEP_REVIEW)
        self.assertNotEqual(result.verdict, checks.STEP_FAIL)
        self.assertEqual(result.reason, checks.REASON_UNCONFIRMED_AGENT_FAILURE)
        self.assertEqual(result.disagreement, checks.REASON_UNCONFIRMED_AGENT_FAILURE)
        self.assertEqual((result.agent_result, result.agent_actual), ("FAIL", "as expected"))
        self.assertTrue(result.check_ok)

    def test_every_row_but_the_unconfirmed_agent_failure_stays_strict(self) -> None:
        """A failed check, a false pass, no report, a missing step: each still fails the step."""
        cases = {
            "check failed, agent PASS": (_result("dec.a", check_ok=False, agent="PASS"), "agent_false_pass"),
            "check failed, agent FAIL": (_result("dec.a", check_ok=False, agent="FAIL"), "check_failed"),
            "check failed, no report": (_result("dec.a", check_ok=False, agent=None), "check_failed"),
            "check held, no report": (_result("dec.a", agent=None), "no_agent_report"),
            "check held, other value": (_result("dec.a", agent="SKIPPED"), "no_agent_report"),
            "missing, agent PASS": (_result("dec.a", status=STATUS_MISSING, agent="PASS"), "agent_false_pass"),
            "missing, agent FAIL": (_result("dec.a", status=STATUS_MISSING, agent="FAIL"), "missing"),
            "missing, no report": (_result("dec.a", status=STATUS_MISSING, agent=None), "missing"),
        }
        for name, (step, reason) in cases.items():
            with self.subTest(name):
                result = checks.judge_step(step, "dec")

                self.assertEqual((result.verdict, result.reason), (checks.STEP_FAIL, reason))

    def test_a_check_failure_the_agent_also_reports_is_no_disagreement(self) -> None:
        result = checks.judge_step(_result("dec.a", check_ok=False, agent="FAIL"), "dec")

        self.assertEqual((result.verdict, result.reason, result.disagreement), ("fail", "check_failed", None))

    def test_a_step_without_an_agent_report_fails(self) -> None:
        result = checks.judge_step(_result("dec.a", agent=None), "dec")

        self.assertEqual((result.verdict, result.reason, result.disagreement), ("fail", "no_agent_report", None))

    def test_an_agent_value_other_than_pass_or_fail_is_no_report(self) -> None:
        result = checks.judge_step(_result("dec.a", agent="SKIPPED"), "dec")

        self.assertEqual(result.reason, checks.REASON_NO_AGENT_REPORT)

    def test_a_missing_step_the_agent_reports_as_pass_is_a_false_pass(self) -> None:
        result = checks.judge_step(_result("dec.a", status=STATUS_MISSING, agent="PASS"), "dec")

        self.assertEqual((result.verdict, result.disagreement), ("fail", checks.REASON_AGENT_FALSE_PASS))

    def test_a_missing_step_without_a_report_is_missing(self) -> None:
        result = checks.judge_step(_result("dec.a", status=STATUS_MISSING, agent=None), "dec")

        self.assertEqual((result.verdict, result.reason), ("fail", "missing"))
        self.assertIsNone(result.actual_text)

    def test_a_prompt_step_is_judged_by_its_check_alone(self) -> None:
        text = "The decision was created.\n" + "x" * 500 + "\nRESULT: 123 created"
        passed = checks.judge_step(_result("prompts.a", kind=plans.STEP_PROMPT, agent=None, text=text), "prompts")
        failed = checks.judge_step(_result("prompts.a", kind=plans.STEP_PROMPT, agent=None, check_ok=False), "prompts")

        self.assertEqual((passed.verdict, passed.reason, passed.agent_result), ("pass", "ok", None))
        self.assertTrue(passed.actual_text.endswith("RESULT: 123 created"))
        self.assertEqual((failed.verdict, failed.reason, failed.disagreement), ("fail", "check_failed", None))


class _ContextCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-checks-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.host = FakeHost()
        self.run_dir = self.tmp / "work" / _RUN_ID
        self.results_dir = self.tmp / "work" / f"{_RUN_ID}.results"
        for parts in (("data", "docs"), ("data", "feat"), ("harness-setup",)):
            self.run_dir.joinpath(*parts).mkdir(parents=True)
        self.results_dir.mkdir(parents=True)
        self.plan_set = plans.load_plan_set(write_plans(self.tmp / "plans"))

    def _context(self, **changes: object) -> checkbase.CheckContext:
        config = RunConfig(
            ref="dev",
            token_file=write_token_file(self.tmp),
            work_root=self.tmp / "work",
            repo_root=self.tmp,
            fixtures_dir=self.tmp / "fixtures",
            out_dir=self.tmp / "records",
        )
        values: dict[str, object] = {
            "host": self.host,
            "config": config,
            "run_id": _RUN_ID,
            "run_dir": self.run_dir,
            "results_dir": self.results_dir,
            "container": "specmgr-agent-test-x-claude",
            "environment_ready": True,
            "commit_sha": FAKE_SHA,
            "plan_set": self.plan_set,
        }
        values.update(changes)
        return checkbase.CheckContext(**values)  # type: ignore[arg-type]

    def _spec(self, name: str, area: str, steps: tuple[plans.Step, ...], server: str = "specmgr") -> plans.CallSpec:
        return plans.CallSpec(name=name, area=area, server=server, prompt="plan text", steps=steps)

    def _evidence(
        self, spec: plans.CallSpec, steps: list[StepResult], calls: list[ToolCall] | None = None
    ) -> CallEvidence:
        return CallEvidence(spec, tuple(calls or ()), tuple(steps), AgentResult(is_error=False))

    def _write(self, relative: str, text: str = "x\n") -> Path:
        path = self.run_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class TestStepsCheck(_ContextCase):
    def test_judge_steps_marks_the_steps_of_a_call_that_did_not_run_and_of_an_unplanned_area(self) -> None:
        seed = self.plan_set.plan("seed")
        dec = self.plan_set.plan("dec")
        seed_spec = self._spec("seed", "seed", seed.steps)
        dec_spec = self._spec("dec", "dec", dec.steps)
        sut = self._context(
            specs={"seed": seed_spec, "dec": dec_spec},
            evidence=[self._evidence(seed_spec, [_result("seed.dec_main")])],
        )

        result = checks.judge_steps(sut)

        by_reason = {item.step_id: item.reason for item in result}
        self.assertEqual(by_reason["seed.dec_main"], "ok")
        self.assertEqual(by_reason["dec.get"], "not_run")
        self.assertEqual(by_reason["prompts.create_dec"], "not_run")
        self.assertEqual(len(result), 1 + len(dec.steps) + 1)

    def test_the_check_passes_when_every_step_passes_and_writes_every_verdict(self) -> None:
        spec = self._spec("seed", "seed", self.plan_set.seed.steps)
        sut = self._context(
            plan_set=plans.PlanSet((self.plan_set.seed,)),
            specs={"seed": spec},
            evidence=[self._evidence(spec, [_result("seed.dec_main")])],
        )

        result = checks.check_steps(sut)

        self.assertEqual(result.status, checkbase.CHECK_OK)
        self.assertEqual(result.detail, "1 of 1 steps passed, 0 to review, 0 failed, 0 disagreements")
        written = json.loads((self.results_dir / checks.STEP_VERDICTS_FILE_NAME).read_text(encoding="utf-8"))
        self.assertEqual([item["verdict"] for item in written], ["pass"])
        self.assertEqual(len(sut.cache[checks.CACHE_STEP_VERDICTS]), 1)

    def test_the_check_fails_and_lists_the_disagreement(self) -> None:
        spec = self._spec("seed", "seed", self.plan_set.seed.steps)
        sut = self._context(
            plan_set=plans.PlanSet((self.plan_set.seed,)),
            specs={"seed": spec},
            evidence=[self._evidence(spec, [_result("seed.dec_main", check_ok=False, agent="PASS")])],
        )

        result = checks.check_steps(sut)

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("1 disagreements", result.detail)
        self.assertIn("seed.dec_main (agent_false_pass)", result.detail)
        self.assertEqual(result.data["disagreements"][0]["disagreement"], "agent_false_pass")

    def test_a_step_to_review_does_not_fail_the_check_and_is_named(self) -> None:
        spec = self._spec("seed", "seed", self.plan_set.seed.steps)
        sut = self._context(
            plan_set=plans.PlanSet((self.plan_set.seed,)),
            specs={"seed": spec},
            evidence=[self._evidence(spec, [_result("seed.dec_main", agent="FAIL")])],
        )

        result = checks.check_steps(sut)

        self.assertEqual(result.status, checkbase.CHECK_OK)
        self.assertEqual(
            result.detail,
            "0 of 1 steps passed, 1 to review, 0 failed, 1 disagreements; "
            "to review: seed.dec_main (unconfirmed_agent_failure)",
        )
        self.assertEqual((result.data["review"], result.data["failed"]), (1, 0))
        self.assertEqual(
            result.data["review_steps"],
            [{"step": "seed.dec_main", "call": "dec", "reason": "unconfirmed_agent_failure"}],
        )
        written = json.loads((self.results_dir / checks.STEP_VERDICTS_FILE_NAME).read_text(encoding="utf-8"))
        self.assertEqual([item["verdict"] for item in written], ["review"])

    def test_a_step_to_review_next_to_a_failed_step_still_fails_the_check(self) -> None:
        spec = self._spec("dec", "dec", self.plan_set.plan("dec").steps[:2])
        steps = self.plan_set.plan("dec").steps[:2]
        sut = self._context(
            plan_set=plans.PlanSet((self.plan_set.plan("dec"),)),
            specs={"dec": spec},
            evidence=[
                self._evidence(
                    spec, [_result(steps[0].id, agent="FAIL"), _result(steps[1].id, check_ok=False, agent="FAIL")]
                )
            ],
        )

        result = checks.check_steps(sut)

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertEqual((result.data["review"], result.data["failed"]), (1, 1))

    def test_without_plans_the_check_is_skipped(self) -> None:
        result = checks.check_steps(self._context(plan_set=None))

        self.assertEqual(result.status, checkbase.CHECK_SKIPPED)


class TestMcpConnected(_ContextCase):
    def test_every_call_with_its_entry_connected_passes_and_a_failed_entry_fails(self) -> None:
        spec = self._spec("transports.specmgr-sse", "transports", (), server="specmgr-sse")
        good = self._context(
            specs={spec.name: spec},
            agent_results={spec.name: AgentResult(False, mcp_servers={"specmgr-sse": "connected"})},
        )
        bad = self._context(
            specs={spec.name: spec},
            agent_results={spec.name: AgentResult(False, mcp_servers={"specmgr-sse": "failed"})},
        )

        self.assertEqual(checks.check_mcp_connected(good).status, checkbase.CHECK_OK)
        result = checks.check_mcp_connected(bad)
        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("transports.specmgr-sse: specmgr-sse was failed", result.detail)


#: A seed document in the sharded layout of feat-245 (`docs/<type>/<language>/<id[:2]>/<id>-<slug>.md`).
_DEC_ID = "a1b2c3d4-0000-4000-8000-000000000001"
_DEC_FILE = f"data/docs/dec/en/a1/{_DEC_ID}-a.md"
_DEC_VARIANT = f"data/docs/dec/de/a1/{_DEC_ID}-a.md"


class TestDataFiles(_ContextCase):
    def test_en_is_english_another_language_is_a_variant_and_feat_is_english(self) -> None:
        self._write(_DEC_FILE)
        self._write(_DEC_VARIANT)
        self._write("data/feat/feat-0-a/README.md")
        (self.run_dir / "data/docs/req/zz").mkdir(parents=True)

        result = checks.data_files(self.run_dir)

        self.assertEqual(result.english, (f"/run-dir/{_DEC_FILE}", "/run-dir/data/feat/feat-0-a/README.md"))
        self.assertEqual(result.variants, {("dec", "de"): (f"/run-dir/{_DEC_VARIANT}",), ("req", "zz"): ()})
        self.assertEqual(result.misplaced, ())
        self.assertEqual(result.documents, 3)

    def test_every_file_outside_the_sharded_layout_is_counted_as_misplaced(self) -> None:
        cases = (
            "data/docs/dec/dec-flat.md",  # the flat layout before feat-245
            f"data/docs/dec/en/{_DEC_ID}-a.md",  # no shard directory
            f"data/docs/dec/en/ff/{_DEC_ID}-a.md",  # a shard that is not the id's
            f"data/docs/dec/en/a1/x/{_DEC_ID}-a.md",  # deeper than one shard level
            "data/docs/dec/en/a1/a1-notes.txt",  # not a document
            "data/docs/dec/eng/a1/a1-x.md",  # not a language directory
            "data/docs/stray.md",  # outside every type directory
            f"data/docs/svg/en/a1/{_DEC_ID}-a.md",  # a markdown file in the svg domain
            f"data/docs/dec/en/a1/{_DEC_ID}-a.svg",  # an svg file in a markdown domain
            f"data/docs/feat/en/a1/{_DEC_ID}-a.md",  # feat lives under data/feat/, never under data/docs/
            f"data/docs/Dec/en/a1/{_DEC_ID}-a.md",  # not a type name
        )
        for relative in cases:
            with self.subTest(relative):
                self._write(relative)

                result = checks.data_files(self.run_dir)

                self.assertEqual(result.misplaced, (f"/run-dir/{relative}",))
                self.assertEqual(result.english, ())
                (self.run_dir / relative).unlink()

    def test_an_svg_document_is_sharded_with_its_own_suffix(self) -> None:
        self._write(f"data/docs/svg/en/a1/{_DEC_ID}-a.svg")
        self._write(f"data/docs/svg/de/a1/{_DEC_ID}-a.svg")

        result = checks.data_files(self.run_dir)

        self.assertEqual(result.english, (f"/run-dir/data/docs/svg/en/a1/{_DEC_ID}-a.svg",))
        self.assertEqual(result.variants, {("svg", "de"): (f"/run-dir/data/docs/svg/de/a1/{_DEC_ID}-a.svg",)})
        self.assertEqual(result.misplaced, ())

    def test_an_empty_language_directory_counts_only_under_a_type_directory(self) -> None:
        # the empty language directories come from the same classification as the files (review finding S3)
        for relative in ("data/docs/feat/de", "data/docs/Dec/de", "data/docs/x1/de", "data/docs/req/deu"):
            (self.run_dir / relative).mkdir(parents=True)
        (self.run_dir / "data/docs/req/de").mkdir(parents=True)

        result = checks.data_files(self.run_dir)

        self.assertEqual(result.variants, {("req", "de"): ()})

    def test_the_placement_rule_checks_the_type_the_language_and_the_suffix(self) -> None:
        cases = {
            ("dec", "en", "a1", f"{_DEC_ID}-a.md"): True,
            ("svg", "en", "a1", f"{_DEC_ID}-a.svg"): True,
            ("svg", "en", "a1", f"{_DEC_ID}-a.md"): False,
            ("dec", "en", "a1", f"{_DEC_ID}-a.svg"): False,
            ("feat", "en", "a1", f"{_DEC_ID}-a.md"): False,
            ("dec-x", "en", "a1", f"{_DEC_ID}-a.md"): False,
        }
        for relative, expected in cases.items():
            with self.subTest(relative):
                self.assertIs(checks.is_sharded_placement(relative), expected)


class TestSeedSet(_ContextCase):
    _PATH = f"/run-dir/{_DEC_FILE}"

    def setUp(self) -> None:
        super().setUp()
        listing = {"total": 1, "results": [{"id": "id-1", "title": "Use PostgreSQL as the agent-test database"}]}
        self.host.tool_answers["list_dec"] = {"is_error": False, "text": json.dumps(listing)}
        self.host.tool_answers["get_dec"] = {"is_error": False, "text": json.dumps({"frontmatter": {"id": "id-1"}})}
        self.values = {"seed.dec_main": "id-1", "seed.dec_main.path": self._PATH}
        self._write(_DEC_FILE)

    def test_the_seed_set_exists_parses_and_is_alone(self) -> None:
        result = checks.check_seed_set(self._context(seed_values=self.values))

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)

    def test_a_document_left_behind_fails_and_is_named(self) -> None:
        self._write("data/docs/req/en/b2/b2000000-0000-4000-8000-000000000001-left.md")

        result = checks.check_seed_set(self._context(seed_values=self.values))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("/run-dir/data/docs/req/en/b2/b2000000-0000-4000-8000-000000000001-left.md", result.detail)

    def test_a_misplaced_file_the_server_does_not_see_fails_and_is_named(self) -> None:
        self._write("data/docs/req/req-left.md")

        result = checks.check_seed_set(self._context(seed_values=self.values))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("/run-dir/data/docs/req/req-left.md", result.detail)

    def test_a_seed_document_that_does_not_parse_fails(self) -> None:
        failure = {"error": "dec parse: ...", "path": self._PATH, "id": "id-1"}
        self.host.tool_answers["get_dec"] = {"is_error": False, "text": json.dumps(failure)}

        result = checks.check_seed_set(self._context(seed_values=self.values))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("dec_main: get_dec did not parse it", result.detail)

    def test_a_seed_document_that_is_gone_fails(self) -> None:
        self.host.tool_answers["list_dec"] = {"is_error": False, "text": json.dumps({"total": 0, "results": []})}
        (self.run_dir / _DEC_FILE).unlink()

        result = checks.check_seed_set(self._context(seed_values=self.values))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("dec_main: 0 dec rows", result.detail)
        self.assertIn("seed documents missing in the data directory", result.detail)

    def test_without_seed_ids_the_check_fails(self) -> None:
        self.assertEqual(checks.check_seed_set(self._context()).status, checkbase.CHECK_FAILED)


class TestLeftoverFixtures(_ContextCase):
    _ID = "baddc0de-0277-4000-8000-000000000001"

    def setUp(self) -> None:
        super().setUp()
        fixture = self.tmp / "fixtures" / "parse-failure" / "req" / f"{self._ID}-broken.md"
        fixture.parent.mkdir(parents=True)
        fixture.write_text(f"---\nid: {self._ID}\ntype: req\n---\n\n# Broken\n", encoding="utf-8")

    def test_no_fixture_left_passes(self) -> None:
        self._write(_DEC_FILE)

        result = checks.check_leftover_fixtures(self._context())

        self.assertEqual(result.status, checkbase.CHECK_OK)
        self.assertEqual(result.data["fixture_ids"], [self._ID])

    def test_a_fixture_left_by_name_or_by_id_fails_and_is_named_in_any_layout(self) -> None:
        # The check reads the whole data directory, so it does not depend on the layout (Phase 270).
        self._write(f"data/docs/req/en/ba/{self._ID}-broken.md")
        self._write("data/docs/req/en/ab/renamed.md", f"---\nid: {self._ID}\n---\n")
        self._write(f"data/docs/req/req-{self._ID}-broken.md")

        result = checks.check_leftover_fixtures(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertEqual(
            result.data["left"],
            [
                "/run-dir/data/docs/req/en/ab/renamed.md",
                f"/run-dir/data/docs/req/en/ba/{self._ID}-broken.md",
                f"/run-dir/data/docs/req/req-{self._ID}-broken.md",
            ],
        )

    def test_the_repair_fixture_left_is_named_too(self) -> None:
        repair_id = "baddc0de-0277-4000-8000-0000000000f1"
        (self.tmp / "fixtures" / checks.REPAIR_FIXTURE_NAME).write_text(
            f"---\nid: {repair_id}\ntype: req\n---\n\n# Broken\n", encoding="utf-8"
        )
        self._write(f"data/docs/req/en/ba/{repair_id}-repaired.md")

        result = checks.check_leftover_fixtures(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertEqual(result.data["fixture_ids"], sorted([self._ID, repair_id]))
        self.assertEqual(result.data["left"], [f"/run-dir/data/docs/req/en/ba/{repair_id}-repaired.md"])

    def test_no_fixture_with_a_fixed_id_fails(self) -> None:
        result = checks.check_leftover_fixtures(
            self._context(config=RunConfig(ref="dev", token_file=self.tmp / "t", fixtures_dir=self.tmp / "empty"))
        )

        self.assertEqual(result.status, checkbase.CHECK_FAILED)


class TestLint(_ContextCase):
    def _answer(self, stdout: str, code: int = 0) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "exec"] and "lint" in argv:
                return CommandResult(code, stdout)
            return None

        self.host.override = override

    def test_a_clean_lint_over_every_english_document_passes(self) -> None:
        self._write(_DEC_FILE)
        self._write("data/feat/feat-0-a/README.md")
        self._answer("summary: linted=2 failed=0 skipped=0 layout=0\n")

        result = checks.check_lint(self._context())

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)
        self.assertEqual((result.data["english_files"], result.data["variant_files"]), (2, 0))

    def test_a_variant_counts_in_the_linted_total(self) -> None:
        self._write(_DEC_FILE)
        self._write(_DEC_VARIANT)
        self._answer("summary: linted=2 failed=0 skipped=0 layout=0\n")

        result = checks.check_lint(self._context())

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)
        self.assertEqual((result.data["english_files"], result.data["variant_files"]), (1, 1))
        self.assertIn("over 1 English and 1 variant documents", result.detail)

    def test_a_failed_document_fails_and_is_named(self) -> None:
        self._write(_DEC_FILE)
        self._answer(
            f"✗ /run-dir/{_DEC_FILE} (dec): bad\nrepair via: /repair dec {_DEC_ID}\n"
            "summary: linted=1 failed=1 skipped=0 layout=0\n",
            1,
        )

        result = checks.check_lint(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("1 documents failed to lint", result.detail)

    def test_a_layout_violation_fails(self) -> None:
        self._write(_DEC_FILE)
        self._answer(
            f"✗ /run-dir/data/docs/dec/en/{_DEC_ID}-a.md (dec): layout violation: missing shard dir\n"
            "summary: linted=1 failed=0 skipped=0 layout=1\n",
            2,
        )

        result = checks.check_lint(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("1 layout violations", result.detail)

    def test_each_message_names_only_its_own_lines(self) -> None:
        # review finding I2: the layout message names the layout violations, the failure message the failures
        self._write(_DEC_FILE)
        violation = f"✗ /run-dir/data/docs/dec/en/{_DEC_ID}-b.md (dec): layout violation: missing shard dir"
        failure = f"✗ /run-dir/{_DEC_FILE} (dec): bad"
        self._answer(f"{violation}\n{failure}\nsummary: linted=1 failed=1 skipped=0 layout=1\n", 2)

        result = checks.check_lint(self._context())

        layout = next(line for line in result.detail.split("; ") if "layout violations" in line)
        failed = next(line for line in result.detail.split("; ") if "failed to lint" in line)
        self.assertIn("missing shard dir", layout)
        self.assertNotIn(": bad", layout)
        self.assertIn(": bad", failed)
        self.assertNotIn("missing shard dir", failed)

    def test_a_summary_without_the_layout_counter_fails(self) -> None:
        self._write(_DEC_FILE)
        self._answer("summary: linted=1 failed=0 skipped=0\n")

        result = checks.check_lint(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("the lint summary has no layout counter", result.detail)

    def test_a_misplaced_file_is_counted_and_fails_by_name(self) -> None:
        self._write(_DEC_FILE)
        self._write("data/docs/dec/dec-flat.md")
        self._answer("summary: linted=1 failed=0 skipped=0 layout=0\n")

        result = checks.check_lint(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn(
            "files outside the sharded layout in the data directory: /run-dir/data/docs/dec/dec-flat.md", result.detail
        )
        self.assertEqual(result.data["misplaced"], ["/run-dir/data/docs/dec/dec-flat.md"])

    def test_a_count_that_differs_from_the_data_directory_fails(self) -> None:
        self._write(_DEC_FILE)
        self._answer("summary: linted=0 failed=0 skipped=0 layout=0\n")

        result = checks.check_lint(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn(
            "lint took 0 documents, the data directory has 1 (1 English files, 0 variant files)", result.detail
        )


class TestLanguageVariants(_ContextCase):
    def test_no_variant_left_passes_and_en_is_no_variant(self) -> None:
        self._write(_DEC_FILE)

        result = checks.check_language_variants(self._context())

        self.assertEqual(result.status, checkbase.CHECK_OK)
        self.assertEqual(result.data, {"variants": {}, "empty_language_dirs": []})

    def test_empty_language_directories_are_no_variants(self) -> None:
        (self.run_dir / "data/docs/dec/de/a1").mkdir(parents=True)

        result = checks.check_language_variants(self._context(environment_ready=False))

        self.assertEqual(result.status, checkbase.CHECK_OK)
        self.assertEqual(result.data["empty_language_dirs"], ["dec/de"])
        self.assertIn("1 empty language directories", result.detail)
        self.assertEqual(self.host.client_requests, [])

    def test_a_variant_left_is_read_through_the_server(self) -> None:
        self._write(_DEC_FILE)
        self._write(_DEC_VARIANT)
        self.host.tool_answers["list_dec"] = {"is_error": False, "text": json.dumps({"total": 1, "error_count": 0})}

        result = checks.check_language_variants(self._context())

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)
        self.assertEqual([request["arguments"]["language"] for request in self.host.client_requests[-1]], ["de"])

    def test_a_broken_variant_fails(self) -> None:
        self._write(_DEC_VARIANT)
        self.host.tool_answers["list_dec"] = {"is_error": False, "text": json.dumps({"total": 1, "error_count": 1})}

        result = checks.check_language_variants(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("list_dec(language=de): error_count 1", result.detail)


class TestCheckoutsAndRepositories(_ContextCase):
    def setUp(self) -> None:
        super().setUp()
        for name in ("checkout", "cli-checkout", "agent-cwd"):
            (self.run_dir / name / ".git").mkdir(parents=True)
        refs = dict(self.host.git_refs)
        self.baseline = {"checkout": refs, "cli-checkout": dict(refs)}

    def test_clean_checkouts_at_the_commit_pass(self) -> None:
        result = checks.check_checkouts(self._context(checkout_baseline=self.baseline))

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)

    def test_a_changed_file_fails(self) -> None:
        self.host.git_status["cli-checkout"] = " M docs/GENERATED.md\n"

        result = checks.check_checkouts(self._context(checkout_baseline=self.baseline))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("cli-checkout: changed:  M docs/GENERATED.md", result.detail)

    def test_another_head_and_new_refs_fail(self) -> None:
        self.host.head = "f" * 40
        self.host.git_refs["refs/heads/agent"] = "e" * 40

        result = checks.check_checkouts(self._context(checkout_baseline=self.baseline))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("checkout: HEAD is ffff", result.detail)
        self.assertIn("the refs changed: refs/heads/agent", result.detail)

    def test_the_three_repositories_pass_and_a_fourth_fails(self) -> None:
        self.assertEqual(checks.check_repositories(self._context()).status, checkbase.CHECK_OK)
        (self.run_dir / "harness-setup" / ".git").mkdir()

        result = checks.check_repositories(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("an unexpected repository: harness-setup", result.detail)


def _config_document(base: str = "/run-dir/data/docs/dec/en", selected: str = "url") -> str:
    return json.dumps({"domains": {"dec": {"base_dir": base}}, "plantuml": {"selected": selected}})


def _mcp(index: int, tool: str, text: str, *, server: str = "specmgr", is_error: bool = False) -> ToolCall:
    return ToolCall(
        index=index,
        tool_use_id=f"t{index}",
        name=f"mcp__{server}__{tool}",
        kind=transcript.CALL_MCP,
        server=server,
        tool=tool,
        has_result=True,
        is_error=is_error,
        text=text,
    )


class TestServerView(_ContextCase):
    def test_config_inside_the_data_directory_passes_and_outside_fails(self) -> None:
        self.host.resource_answers["specmgr://config"] = _config_document()
        self.assertEqual(checks.check_config(self._context()).status, checkbase.CHECK_OK)

        self.host.resource_answers["specmgr://config"] = _config_document("/root/docs/dec")
        result = checks.check_config(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("dec: /root/docs/dec", result.detail)

    def test_data_location_fails_for_a_reported_path_outside_the_data_directory(self) -> None:
        self.host.resource_answers["specmgr://config"] = _config_document()
        self.host.tool_answers["list_dec"] = {
            "is_error": False,
            "text": json.dumps({"total": 1, "results": [{"path": f"/run-dir/{_DEC_FILE}"}]}),
        }
        spec = self._spec("dec", "dec", ())
        inside = _mcp(0, "get_dec", json.dumps({"error": "x", "path": f"/run-dir/{_DEC_FILE}"}))
        outside = _mcp(1, "find_related", json.dumps({"result": [{"path": "/root/docs/dec/dec-b.md"}]}))

        good = checks.check_data_location(self._context(evidence=[self._evidence(spec, [], [inside])]))
        bad = checks.check_data_location(self._context(evidence=[self._evidence(spec, [], [inside, outside])]))

        self.assertEqual(good.status, checkbase.CHECK_OK, good.detail)
        self.assertEqual(bad.status, checkbase.CHECK_FAILED)
        self.assertIn("dec: find_related reported /root/docs/dec/dec-b.md", bad.detail)

    def test_versions_need_python_3_13(self) -> None:
        self.host.resource_answers["specmgr://version"] = json.dumps({"specmgr": "0.38.0", "fastembed": "0.9.1"})

        def python(version: str) -> None:
            def override(argv: list[str]) -> CommandResult | None:
                return CommandResult(0, f"{version}\n") if "import sys; print(sys.version.split()[0])" in argv else None

            self.host.override = override

        python("3.13.13")
        good = checks.check_versions(self._context(agent_results={"a": AgentResult(False, agent_version="2.1.326")}))
        python("3.12.9")
        bad = checks.check_versions(self._context())

        self.assertEqual(good.status, checkbase.CHECK_OK, good.detail)
        self.assertEqual(good.data["claude_code"], ["2.1.326"])
        self.assertEqual(bad.status, checkbase.CHECK_FAILED)
        self.assertIn("the Python of the container is 3.12.9, not 3.13", bad.detail)


class TestServerLogs(_ContextCase):
    def test_the_logs_are_kept_and_their_error_lines_counted(self) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[-1].endswith("mcp-sse.log"):
                return CommandResult(0, "INFO started\nERROR connection reset\n")
            if argv[-1].endswith("mcp-streamable-http.log"):
                return CommandResult(0, "INFO started\n")
            return None

        self.host.override = override

        result = checks.check_server_logs(self._context())

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)
        self.assertEqual(result.data["mcp-sse.log"], {"lines": 2, "error_lines": 1})
        kept = self.results_dir / "server-logs" / "mcp-sse.log"
        self.assertEqual(kept.read_text(encoding="utf-8"), "INFO started\nERROR connection reset\n")

    def test_a_log_that_cannot_be_read_fails(self) -> None:
        self.host.override = lambda argv: CommandResult(1, "", "No such file") if argv[-2] == "cat" else None

        result = checks.check_server_logs(self._context())

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("mcp-sse.log could not be read", result.detail)


class TestOptionalFeatureProofs(_ContextCase):
    """ACC-014: each proof fails the run when it does not hold."""

    def setUp(self) -> None:
        super().setUp()
        self.spec = self._spec("plantuml", "plantuml", ())

    def _with(self, calls: list[ToolCall], **changes: object) -> checkbase.CheckContext:
        return self._context(evidence=[self._evidence(self.spec, [], calls)], **changes)

    def test_plantuml_with_a_real_backend_passes(self) -> None:
        self.host.resource_answers["specmgr://config"] = _config_document()
        real = _mcp(0, "validate_plantuml", json.dumps({"checked_by": "url", "source_state": "ok", "valid": True}))

        result = checks.check_proof_plantuml(self._with([real]))

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)

    def test_plantuml_checked_by_the_structure_floor_fails(self) -> None:
        self.host.resource_answers["specmgr://config"] = _config_document(selected="none")
        floor = _mcp(0, "validate_plantuml", json.dumps({"checked_by": "structure", "source_state": "none"}))

        result = checks.check_proof_plantuml(self._with([floor]))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("plantuml.selected 'none'", result.detail)
        self.assertIn("no validate_plantuml result has a real backend", result.detail)

    def test_similarity_with_seed_hits_passes(self) -> None:
        hits = json.dumps({"result": [{"id": "seed-1", "score": 0.9}]})
        calls = [_mcp(0, "find_related", hits), _mcp(1, "find_similar_text", hits)]

        result = checks.check_proof_similarity(self._with(calls, seed_values={"seed.req_main": "seed-1"}))

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)

    def test_similarity_unavailable_fails(self) -> None:
        unavailable = json.dumps({"available": False, "reason": "disabled", "message": "off"})
        calls = [_mcp(0, "find_related", unavailable), _mcp(1, "find_similar_text", json.dumps({"result": []}))]

        result = checks.check_proof_similarity(self._with(calls, seed_values={"seed.req_main": "seed-1"}))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("find_related returned no hit over the seed documents", result.detail)
        self.assertIn("find_related returned the {available: false} result", result.detail)
        self.assertIn("find_similar_text returned no hit", result.detail)

    def test_a_transport_proof_needs_a_successful_step_through_its_entry(self) -> None:
        spec = self._spec("transports.specmgr-sse", "transports", (), server="specmgr-sse")
        passed = _result("transports.version", server="specmgr-sse")
        expected_error = _result("transports.get-wrong-format-id", server="specmgr-http", is_error=True)
        sut = self._context(evidence=[self._evidence(spec, [passed, expected_error])])

        sse = checks.check_proof_sse(sut)
        http = checks.check_proof_http(sut)

        self.assertEqual(sse.status, checkbase.CHECK_OK)
        self.assertEqual(sse.data["steps"], ["transports.version"])
        self.assertEqual(http.status, checkbase.CHECK_FAILED)
        self.assertEqual(http.detail, "no scripted step succeeded through the specmgr-http entry")


class TestHarnessInstall(_ContextCase):
    def _bundle(self) -> dict[str, object]:
        import hashlib

        files = []
        for path, content in (("agent/a.md", "agent a\n"), ("skill/b/SKILL.md", "skill b\n")):
            files.append({"path": path, "sha256": hashlib.sha256(content.encode()).hexdigest(), "content": content})
        return {"instructions": "install", "files": files}

    def _install(self) -> Path:
        setup = self.run_dir / "harness-setup"
        for entry in self._bundle()["files"]:  # type: ignore[union-attr]
            target = setup / entry["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(entry["content"], encoding="utf-8")
        return setup

    def test_every_file_installed_with_its_sha256_passes(self) -> None:
        setup = self._install()

        problems, data = checks.compare_harness_install(self._bundle(), setup)

        self.assertEqual(problems, [])
        self.assertEqual(data, {"files": 2, "installed": 2})

    def test_a_missing_a_changed_and_an_extra_file_fail_and_are_named(self) -> None:
        setup = self._install()
        (setup / "agent" / "a.md").unlink()
        (setup / "skill" / "b" / "SKILL.md").write_text("changed\n", encoding="utf-8")
        (setup / "command").mkdir()
        (setup / "command" / "x.md").write_text("x\n", encoding="utf-8")

        problems, _data = checks.compare_harness_install(self._bundle(), setup)

        self.assertEqual(
            problems,
            [
                "agent/a.md: not installed",
                "skill/b/SKILL.md: the installed file has another sha256",
                "command/x.md: installed but not in the bundle",
            ],
        )

    def test_the_check_reads_the_bundle_through_the_runners_client(self) -> None:
        self._install()
        self.host.resource_answers["specmgr://harness-bundle"] = json.dumps(self._bundle())

        result = checks.check_harness_install(self._context())

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)
        self.assertEqual(self.host.client_requests[-1], [{"op": "read_resource", "uri": "specmgr://harness-bundle"}])

    def test_the_check_snapshots_the_setup_for_the_opencode_part_and_compares_the_snapshot(self) -> None:
        setup = self._install()
        self.host.resource_answers["specmgr://harness-bundle"] = json.dumps(self._bundle())
        sut = self._context()
        input_dir = sut.results_dir / checks.OPENCODE_INPUT_DIR_NAME

        result = checks.check_harness_install(sut)

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)
        snapshot = input_dir / checks.OPENCODE_SETUP_SNAPSHOT_NAME
        self.assertEqual((snapshot / "skill" / "b" / "SKILL.md").read_text(), "skill b\n")
        manifest = json.loads((input_dir / checks.OPENCODE_BUNDLE_MANIFEST_NAME).read_text())
        self.assertEqual([item["path"] for item in manifest["files"]], ["agent/a.md", "skill/b/SKILL.md"])
        self.assertNotIn("content", manifest["files"][0])
        (setup / "agent" / "a.md").unlink()
        (setup / "agent" / "a.md").symlink_to(setup / "skill" / "b" / "SKILL.md")

        again = checks.check_harness_install(sut)

        self.assertEqual(again.status, checkbase.CHECK_FAILED)
        self.assertIn("agent/a.md: installed as a symbolic link (not copied)", again.detail)
        self.assertIn("agent/a.md: not installed", again.detail)
        self.assertFalse((snapshot / "agent" / "a.md").exists())


class TestRunChecks(_ContextCase):
    def test_an_area_check_is_skipped_outside_its_area_and_runs_in_it_and_in_a_full_run(self) -> None:
        check = checkbase.Check(
            "proof_x", lambda context: checkbase.outcome(checkbase.CHECK_OK, "held"), area="similarity"
        )
        partial = self._context()
        partial.config = dataclasses.replace(partial.config, area="dec")
        own = self._context()
        own.config = dataclasses.replace(own.config, area="similarity")

        skipped = checkbase.run_check(check, partial)
        ran = checkbase.run_check(check, own)
        full = checkbase.run_check(check, self._context())

        self.assertEqual(skipped.status, checkbase.CHECK_SKIPPED)
        self.assertIn("--area dec", skipped.detail)
        self.assertEqual((ran.status, full.status), (checkbase.CHECK_OK, checkbase.CHECK_OK))

    def test_a_check_that_needs_the_environment_is_skipped_without_it(self) -> None:
        check = checkbase.Check("lint", checks.check_lint, needs_environment=True)

        result = checkbase.run_check(check, self._context(environment_ready=False))

        self.assertEqual(result.status, checkbase.CHECK_SKIPPED)
        self.assertEqual(self.host.calls, [])

    def test_a_raising_check_fails_the_check_only_and_every_outcome_is_written_when_known(self) -> None:
        def boom(context: checkbase.CheckContext) -> checkbase.CheckOutcome:
            raise RuntimeError("the MCP client in the container failed")

        lines: list[str] = []
        checks_run = [
            checkbase.Check("boom", boom),
            checkbase.Check("fine", lambda context: checkbase.outcome(checkbase.CHECK_OK, "ok")),
        ]

        result = checkbase.run_checks(checks_run, self._context(), lines.append)

        self.assertEqual([item.status for item in result], [checkbase.CHECK_FAILED, checkbase.CHECK_OK])
        self.assertEqual(result[0].detail, "RuntimeError: the MCP client in the container failed")
        self.assertTrue((self.results_dir / "checks" / "boom.json").is_file())
        self.assertTrue((self.results_dir / "checks" / "fine.json").is_file())
        self.assertEqual(lines[0], "[check boom] failed: RuntimeError: the MCP client in the container failed")

    def test_the_default_checks_have_unique_names_and_the_proofs_belong_to_their_areas(self) -> None:
        result = {check.name: check.area for check in checks.default_checks()}

        self.assertEqual(len(result), len(checks.default_checks()))
        self.assertEqual(
            {name: area for name, area in result.items() if area is not None},
            {
                "proof_plantuml": "plantuml",
                "proof_similarity": "similarity",
                "proof_sse": "transports",
                "proof_http": "transports",
                "harness_install": "harness",
            },
        )
        self.assertEqual(list(result)[:2], ["steps", "mcp_connected"])
        self.assertEqual(list(result)[-2:], ["container_inspect", "egress"])


if __name__ == "__main__":
    unittest.main()
