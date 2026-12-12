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

"""`agent_test.coverage` and the Phase 220 pipeline stages: the coverage
check (full and `--area`-limited), the prompt coverage by invocation, the
ownership setting, and the result files (Tasks 220.100 to 220.120)."""

from __future__ import annotations

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

from agent_test import coverage, pipeline, plans, surface, transcript
from agent_test.config import DEFAULT_CLAUDE_IMAGE, DEFAULT_PLANTUML_IMAGE, RunConfig
from agent_test.driver import StubDriver, parse_result_event, read_events

from .conftest import (
    stub_stages,
    FAKE_SHA,
    FIXTURES_DIR,
    PLAN_FILES,
    SEED_ID,
    SEED_VALUES,
    FakeHost,
    stub_transcripts,
    write_plans,
    write_token_file,
)

_PASS = FIXTURES_DIR / "stub-pass.ndjson"
_PROMPT_ERROR = FIXTURES_DIR / "plan-prompt-error.ndjson"
_RUN_ID = "20260101T000000Z"

_SURFACE = surface.Surface(
    tools=("create_dec", "get_dec", "list_dec"),
    resources=("specmgr://version",),
    resource_templates=("specmgr://i18n/headings/{language}",),
    prompts=(surface.PromptInfo("create_dec", ("topic",), ("topic",)),),
    cli_commands=("version", "diagram uc"),
)


def _without_call(tmp: Path, source: Path, needle: str) -> Path:
    """Write a copy of a transcript without the call (and result) that contains a text."""
    events = read_events(source)
    ids = {
        block["id"]
        for event in events
        if event.get("type") == "assistant"
        for block in event["message"]["content"]  # type: ignore[index]
        if block.get("type") == "tool_use" and needle in json.dumps(block)
    }
    assert ids, needle
    kept = [event for event in events if not any(tool_use_id in json.dumps(event) for tool_use_id in ids)]
    result = tmp / f"without-{len(list(tmp.iterdir()))}.ndjson"
    result.write_text("".join(json.dumps(event) + "\n" for event in kept), encoding="utf-8")
    return result


class _CoverageCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-coverage-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.plan_set = plans.load_plan_set(write_plans(self.tmp / "plans"))

    def _evidence(
        self, areas: tuple[str, ...] = ("seed", "dec", "prompts"), transcripts: dict[str, Path] | None = None
    ) -> list[coverage.CallEvidence]:
        """Read the canned transcripts of the given areas the way the coverage stage does."""
        paths = {**stub_transcripts(), **(transcripts or {})}
        result: list[coverage.CallEvidence] = []
        for area in areas:
            for spec in plans.build_calls(self.plan_set.plan(area), None if area == "seed" else SEED_VALUES):
                path = paths[f"{spec.name}.ndjson"]
                agent_result = parse_result_event(path)
                calls = transcript.read_calls(path)
                if spec.prompt_item is not None:
                    steps = [transcript.check_prompt_step(spec.name, spec.steps[0], spec.server, agent_result)]
                else:
                    steps = transcript.match_steps(spec.name, spec.steps, calls, spec.server)
                result.append(coverage.CallEvidence(spec, tuple(calls), tuple(steps), agent_result))
        return result

    def _without_call(self, source: Path, needle: str) -> Path:
        """Write a copy of a transcript without the call (and result) that contains a text."""
        result = _without_call(self.tmp, source, needle)
        return result


class TestComputeCoverage(_CoverageCase):
    def test_a_full_run_covers_every_registered_item(self) -> None:
        result = coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence())

        self.assertTrue(result.ok)
        self.assertEqual(result.scope, "all")
        self.assertEqual(len(result.items), 8)
        self.assertEqual(result.missing(), [])
        self.assertEqual(result.areas_run, ("seed", "dec", "prompts"))
        self.assertEqual([len(result.covered(kind)) for kind in surface.ITEM_KINDS], [3, 1, 1, 1, 2])

    def test_each_item_says_who_owns_it_and_where_it_was_exercised(self) -> None:
        result = {
            (item.kind, item.item): item
            for item in coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence()).items
        }

        get_dec = result[("tool", "get_dec")]
        self.assertEqual(get_dec.owner, "dec")
        self.assertEqual(
            [(entry.call, entry.server, entry.step) for entry in get_dec.exercised],
            [("dec", "specmgr", "dec.get"), ("dec", "specmgr", "dec.get-invalid")],
        )
        create = result[("tool", "create_dec")]
        self.assertEqual(create.owner, "seed")
        self.assertEqual(
            [(entry.call, entry.step) for entry in create.exercised],
            [("seed", "seed.dec_main"), ("prompts.create_dec", None)],
        )
        self.assertEqual(
            result[("resource_template", "specmgr://i18n/headings/{language}")].exercised[0].step, "dec.headings"
        )
        self.assertEqual(
            result[("cli", "diagram uc")].exercised[0], coverage.Exercise("dec", "dec", None, "dec.cli-diagram")
        )
        self.assertEqual(
            result[("prompt", "create_dec")].exercised,
            (coverage.Exercise("prompts.create_dec", "prompts", "specmgr", "prompts.create_dec"),),
        )

    def test_a_tool_that_was_never_called_is_missing_and_fails_the_check(self) -> None:
        evidence = self._evidence(
            transcripts={"dec.ndjson": self._without_call(stub_transcripts()["dec.ndjson"], "mcp__specmgr__list_dec")}
        )

        result = coverage.compute_coverage(_SURFACE, self.plan_set, evidence)

        self.assertFalse(result.ok)
        self.assertEqual(
            [(item.kind, item.item, item.owner) for item in result.failing()], [("tool", "list_dec", "dec")]
        )

    def test_a_resource_and_a_template_count_by_the_uri_of_the_read(self) -> None:
        source = stub_transcripts()["dec.ndjson"]
        no_version = self._evidence(transcripts={"dec.ndjson": self._without_call(source, "specmgr://version")})
        no_headings = self._evidence(
            transcripts={"dec.ndjson": self._without_call(source, "specmgr://i18n/headings/de")}
        )

        self.assertEqual(
            [item.item for item in coverage.compute_coverage(_SURFACE, self.plan_set, no_version).missing()],
            ["specmgr://version"],
        )
        self.assertEqual(
            [item.item for item in coverage.compute_coverage(_SURFACE, self.plan_set, no_headings).missing()],
            ["specmgr://i18n/headings/{language}"],
        )

    def test_a_cli_command_counts_by_its_matched_step(self) -> None:
        evidence = self._evidence(
            transcripts={"dec.ndjson": self._without_call(stub_transcripts()["dec.ndjson"], "specmgr diagram uc")}
        )

        result = coverage.compute_coverage(_SURFACE, self.plan_set, evidence)

        self.assertEqual([(item.kind, item.item) for item in result.missing()], [("cli", "diagram uc")])
        self.assertTrue(result.covered("cli"))

    def test_a_prompt_counts_by_the_invocation_when_the_call_ended_without_an_error(self) -> None:
        passed = coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence())
        failed = coverage.compute_coverage(
            _SURFACE, self.plan_set, self._evidence(transcripts={"prompts.create_dec.ndjson": _PROMPT_ERROR})
        )

        self.assertEqual([item.item for item in passed.covered("prompt")], ["create_dec"])
        self.assertEqual([(item.kind, item.item) for item in failed.missing()], [("prompt", "create_dec")])
        self.assertFalse(failed.ok)

    def test_a_prompt_whose_call_did_not_run_is_missing(self) -> None:
        result = coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence(areas=("seed", "dec")))

        self.assertEqual([(item.kind, item.item) for item in result.missing()], [("prompt", "create_dec")])

    def test_a_tool_call_inside_a_prompt_call_is_recorded_for_the_tool_not_for_another_prompt(self) -> None:
        result = coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence(areas=("prompts",)))

        # the tool call is recorded for `create_dec`, but it counts only for its owner `seed` (Task 400.150)
        self.assertEqual([(item.kind, item.item) for item in result.covered()], [("prompt", "create_dec")])
        tool = next(item for item in result.items if (item.kind, item.item) == ("tool", "create_dec"))
        self.assertEqual([entry.call for entry in tool.exercised], ["prompts.create_dec"])
        self.assertEqual(tool.other_areas, ("prompts",))

    def test_built_in_tools_never_count(self) -> None:
        wider = dataclasses.replace(_SURFACE, tools=(*_SURFACE.tools, "ToolSearch", "Bash", "ReadMcpResourceTool"))

        result = coverage.compute_coverage(wider, self.plan_set, self._evidence(), enforce_ownership=False)

        self.assertEqual([item.item for item in result.missing()], ["ToolSearch", "Bash", "ReadMcpResourceTool"])

    def test_the_area_scope_is_limited_to_the_items_that_area_owns(self) -> None:
        result = coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence(areas=("seed", "dec")), area="dec")

        self.assertTrue(result.ok)
        self.assertEqual(result.scope, "dec")
        self.assertEqual({item.owner for item in result.items}, {"dec"})
        self.assertEqual(len(result.items), 6)
        self.assertEqual(result.registered["tool"], 3)

    def test_the_area_scope_still_fails_for_a_missing_item_of_that_area(self) -> None:
        evidence = self._evidence(
            areas=("seed", "dec"),
            transcripts={"dec.ndjson": self._without_call(stub_transcripts()["dec.ndjson"], "mcp__specmgr__list_dec")},
        )

        result = coverage.compute_coverage(_SURFACE, self.plan_set, evidence, area="dec")

        self.assertEqual([item.item for item in result.failing()], ["list_dec"])

    def test_an_item_owned_by_the_area_counts_when_the_seed_call_exercised_it(self) -> None:
        result = coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence(areas=("seed",)), area="seed")

        self.assertEqual([(item.item, item.covered) for item in result.items], [("create_dec", True)])

    def test_an_item_exercised_only_by_another_area_is_missing_and_names_that_area(self) -> None:
        # Task 400.150: `create_dec` is owned by `seed`; without the seed call only the
        # `prompts` call exercised it, which does not count.
        result = coverage.compute_coverage(_SURFACE, self.plan_set, self._evidence(areas=("dec", "prompts")))

        create = next(item for item in result.items if item.item == "create_dec" and item.kind == "tool")
        self.assertFalse(create.covered)
        self.assertEqual(create.other_areas, ("prompts",))
        self.assertFalse(result.ok)
        self.assertEqual([(item.kind, item.item) for item in result.failing()], [("tool", "create_dec")])
        self.assertEqual(
            result.to_json()["failing"],
            [{"kind": "tool", "item": "create_dec", "owner": "seed", "exercised_only_by": ["prompts"]}],
        )

    def test_an_item_without_an_owner_counts_for_any_area(self) -> None:
        unowned = coverage.ItemCoverage("tool", "delete", None, (coverage.Exercise("dec", "dec", "specmgr", None),))

        self.assertTrue(unowned.covered)
        self.assertEqual(unowned.other_areas, ())

    def test_a_missing_item_without_an_owner_fails_only_while_the_ownership_is_enforced(self) -> None:
        wider = dataclasses.replace(_SURFACE, tools=(*_SURFACE.tools, "delete"))

        enforced = coverage.compute_coverage(wider, self.plan_set, self._evidence())
        tolerated = coverage.compute_coverage(wider, self.plan_set, self._evidence(), enforce_ownership=False)

        self.assertEqual([(item.item, item.owner) for item in enforced.failing()], [("delete", None)])
        self.assertFalse(enforced.ok)
        self.assertEqual([item.item for item in tolerated.missing()], ["delete"])
        self.assertTrue(tolerated.ok)

    def test_to_json_lists_covered_and_missing_items_per_kind(self) -> None:
        evidence = self._evidence(areas=("seed", "dec"))

        result = coverage.compute_coverage(_SURFACE, self.plan_set, evidence).to_json()

        self.assertFalse(result["ok"])
        self.assertEqual(result["counts"], {"in_scope": 8, "covered": 7, "missing": 1, "failing": 1})
        self.assertEqual(
            result["failing"],
            [{"kind": "prompt", "item": "create_dec", "owner": "prompts", "exercised_only_by": []}],
        )
        self.assertEqual(
            result["kinds"]["prompt"],
            {
                "registered": 1,
                "in_scope": 1,
                "covered": [],
                "missing": [{"item": "create_dec", "owner": "prompts", "exercised_only_by": []}],
            },
        )
        self.assertEqual(
            result["kinds"]["cli"]["covered"][0],
            {
                "item": "version",
                "owner": "dec",
                "by": [{"call": "dec", "area": "dec", "server": None, "step": "dec.cli-version"}],
            },
        )
        json.dumps(result)


class _StageCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-stages-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.lines: list[str] = []
        self.driver = StubDriver(_PASS, stub_transcripts())

    def _context(self, changes: dict[str, str | None] | None = None, **config_changes: object) -> pipeline.RunContext:
        config = RunConfig(
            ref="dev",
            token_file=write_token_file(self.tmp),
            skip_opencode=True,
            repo_root=self.tmp,
            work_root=self.tmp / "work",
            fixtures_dir=self.tmp / "no-fixtures",
            plans_dir=write_plans(self.tmp / "plans", changes),
            secret_dir=self.tmp,
            out_dir=self.tmp / "records",
            keep_run_dir=True,
        )
        config = dataclasses.replace(config, **config_changes)
        host = FakeHost(
            images={DEFAULT_CLAUDE_IMAGE: "sha256:aaa", DEFAULT_PLANTUML_IMAGE: "sha256:bbb"}, refs={"dev": FAKE_SHA}
        )
        return pipeline.RunContext(
            config=config, host=host, driver=self.driver, run_id=_RUN_ID, progress=self.lines.append
        )

    def _run(self, context: pipeline.RunContext) -> dict[str, pipeline.StageOutcome]:
        result = pipeline.run_pipeline(context, stub_stages())
        return {entry.name: entry.outcome for entry in result.stages}

    def _json(self, context: pipeline.RunContext, name: str) -> object:
        return json.loads((context.results_dir / name).read_text(encoding="utf-8"))


class TestScriptedStages(_StageCase):
    def test_a_full_stub_run_discovers_plans_resolves_calls_and_covers_everything(self) -> None:
        sut = self._context()

        result = self._run(sut)

        self.assertEqual(
            result["discover_surface"].detail, "3 tools, 1 resources, 1 resource templates, 1 prompts, 2 CLI commands"
        )
        self.assertEqual(result["load_plans"].detail, "3 plans, 10 steps")
        self.assertEqual(result["resolve_seed_ids"].detail, "1 seed documents resolved, 2 area calls planned")
        self.assertEqual(result["area_calls"].detail, "2 calls")
        self.assertEqual(result["coverage"].status, pipeline.STATUS_OK)
        self.assertEqual(result["coverage"].detail, "8 of 8 items covered (scope: all)")
        self.assertIn("[coverage] dec: 8 of 8 steps matched, 8 checks ok", self.lines)
        self.assertIn("[coverage] prompts.create_dec: 1 of 1 steps matched, 1 checks ok", self.lines)

    def test_the_seed_id_is_substituted_into_the_area_calls(self) -> None:
        sut = self._context()

        self._run(sut)

        prompts = {call.transcript_path.name: call.prompt for call in self.driver.calls}
        self.assertNotIn(SEED_ID, prompts["seed.ndjson"])
        self.assertIn(f'Call get_dec with id "{SEED_ID}".', prompts["dec.ndjson"])
        self.assertEqual(prompts["prompts.create_dec.ndjson"], f"/mcp__specmgr__create_dec a decision about {SEED_ID}")
        self.assertEqual(sut.state[pipeline.STATE_SEED_VALUES]["seed.dec_main"], SEED_ID)

    def test_every_result_is_written_into_the_results_directory_not_the_run_directory(self) -> None:
        sut = self._context()

        self._run(sut)

        names = sorted(str(path.relative_to(sut.results_dir)) for path in sut.results_dir.rglob("*") if path.is_file())
        self.assertEqual(
            names,
            [
                "checks.json",
                "checks/checkouts.json",
                "checks/host_repository.json",
                "checks/mcp_connected.json",
                "checks/repositories.json",
                "checks/steps.json",
                "checks/token_scan.json",
                "coverage.json",
                "plans.json",
                "prompts/dec.txt",
                "prompts/prompts.create_dec.txt",
                "prompts/seed.txt",
                "report.json",
                "report.md",
                "seed-ids.json",
                "step-verdicts.json",
                "steps.json",
                "surface.json",
                "transcripts/dec.ndjson",
                "transcripts/prompts.create_dec.ndjson",
                "transcripts/seed.ndjson",
            ],
        )
        self.assertFalse(sut.results_dir.is_relative_to(sut.run_dir))
        for name in ("surface.json", "coverage.json", "steps.json", "seed-ids.json", "plans.json"):
            self.assertEqual(list(sut.run_dir.rglob(name)), [])
        self.assertEqual(self._json(sut, "surface.json")["counts"]["tool"], 3)
        self.assertEqual(self._json(sut, "seed-ids.json")["seed.dec_main"], SEED_ID)
        self.assertEqual(self._json(sut, "coverage.json")["counts"]["missing"], 0)
        self.assertEqual(
            (sut.results_dir / "prompts" / "dec.txt").read_text(encoding="utf-8"), self.driver.calls[1].prompt
        )

    def test_steps_json_has_expected_and_actual_per_step(self) -> None:
        sut = self._context()

        self._run(sut)

        result = {entry["step"]: entry for entry in self._json(sut, "steps.json")}
        self.assertEqual(len(result), 10)
        self.assertEqual(result["dec.get-invalid"]["expected"], ["is_error true", 'regex "not a canonical"'])
        self.assertTrue(result["dec.get-invalid"]["actual"]["is_error"])
        self.assertEqual(result["dec.get"]["expected"][1], f'frontmatter.id: equals "{SEED_ID}"')
        self.assertEqual(result["seed.dec_main"]["agent_result"], "PASS")
        self.assertEqual(result["prompts.create_dec"]["call"], "prompts.create_dec")
        self.assertTrue(all(entry["check_ok"] for entry in result.values()))

    def test_the_network_entries_get_their_own_config_and_call(self) -> None:
        dec = PLAN_FILES["dec.toml"].replace('area = "dec"', 'area = "dec"\nservers = ["specmgr-sse", "specmgr-http"]')
        self.driver = StubDriver(_PASS, {"seed.ndjson": stub_transcripts()["seed.ndjson"]})
        sut = self._context({"dec.toml": dec})

        self._run(sut)

        calls = {call.transcript_path.name: call for call in self.driver.calls}
        self.assertEqual(
            list(calls),
            ["seed.ndjson", "dec.specmgr-sse.ndjson", "dec.specmgr-http.ndjson", "prompts.create_dec.ndjson"],
        )
        self.assertEqual(calls["dec.specmgr-sse.ndjson"].mcp_config, sut.run_dir / "mcp-specmgr-sse.json")
        self.assertEqual(calls["dec.specmgr-http.ndjson"].mcp_config, sut.run_dir / "mcp-specmgr-http.json")
        self.assertIn("mcp__specmgr-http__<tool>", calls["dec.specmgr-http.ndjson"].prompt)

    def test_an_unowned_item_fails_load_plans_before_any_agent_call_and_is_named(self) -> None:
        sut = self._context()
        sut.host.surface_answer["tools"] = ["create_dec", "get_dec", "list_dec", "delete"]

        result = self._run(sut)

        self.assertEqual(result["load_plans"].status, pipeline.STATUS_FAILED)
        self.assertEqual(result["load_plans"].detail, "no plan owns the tool(s): delete")
        self.assertEqual(result["seed_call"].status, pipeline.STATUS_SKIPPED)
        self.assertEqual(result["coverage"].status, pipeline.STATUS_SKIPPED)
        self.assertEqual(self.driver.calls, [])
        self.assertEqual(
            self._json(sut, "plans.json")["ownership"],
            {"enforced": True, "problems": ["no plan owns the tool(s): delete"], "unowned": {"tool": ["delete"]}},
        )

    def test_with_the_ownership_not_enforced_the_unowned_item_is_listed_and_the_run_goes_on(self) -> None:
        sut = self._context(enforce_ownership=False)
        sut.host.surface_answer["tools"] = ["create_dec", "get_dec", "list_dec", "delete"]

        result = self._run(sut)

        self.assertEqual(
            result["load_plans"].detail, "3 plans, 10 steps; 1 registered items have no owner (ownership not enforced)"
        )
        self.assertEqual(result["coverage"].status, pipeline.STATUS_OK)
        self.assertEqual(
            result["coverage"].detail,
            "8 of 9 items covered (scope: all); 1 missing items have no owner (ownership not enforced)",
        )
        document = self._json(sut, "coverage.json")
        self.assertEqual(
            document["kinds"]["tool"]["missing"], [{"item": "delete", "owner": None, "exercised_only_by": []}]
        )
        self.assertFalse(document["enforce_ownership"])

    def test_a_long_ownership_failure_is_shortened_in_the_detail_but_whole_in_the_file(self) -> None:
        sut = self._context()
        sut.host.surface_answer["tools"] = [
            "create_dec",
            "get_dec",
            "list_dec",
            *[f"tool_number_{index}" for index in range(100)],
        ]

        result = self._run(sut)

        self.assertLess(len(result["load_plans"].detail), 700)
        self.assertTrue(result["load_plans"].detail.endswith("(plans.json has the whole list)"))
        self.assertEqual(len(self._json(sut, "plans.json")["ownership"]["unowned"]["tool"]), 100)

    def test_an_item_that_was_never_exercised_fails_the_coverage_stage_and_is_named(self) -> None:
        self.driver = StubDriver(_PASS, {**stub_transcripts(), "prompts.create_dec.ndjson": _PROMPT_ERROR})
        sut = self._context()

        result = self._run(sut)

        self.assertEqual(result["area_calls"].status, pipeline.STATUS_FAILED)
        self.assertEqual(result["coverage"].status, pipeline.STATUS_FAILED)
        self.assertEqual(
            result["coverage"].detail, "7 of 8 items covered (scope: all); never exercised: prompt create_dec"
        )
        # the checks still run after the failed call and judge its step
        self.assertEqual(result["checks"].status, pipeline.STATUS_FAILED)
        self.assertIn("(steps)", result["checks"].detail)
        verdicts = {item.step_id: item for item in sut.state[pipeline.STATE_STEP_VERDICTS]}
        self.assertEqual(verdicts["prompts.create_dec"].verdict, "fail")
        self.assertEqual(verdicts["dec.get"].verdict, "pass")

    def test_an_item_exercised_only_outside_its_owning_area_fails_the_coverage_stage_and_is_named(self) -> None:
        seed = stub_transcripts()["seed.ndjson"]
        without = _without_call(self.tmp, seed, "mcp__specmgr__create_dec")
        self.driver = StubDriver(_PASS, {**stub_transcripts(), "seed.ndjson": without})
        sut = self._context()

        result = self._run(sut)

        self.assertEqual(result["coverage"].status, pipeline.STATUS_FAILED)
        self.assertEqual(
            result["coverage"].detail,
            "7 of 8 items covered (scope: all); exercised only outside the owning area: "
            "tool create_dec (by prompts, owner seed)",
        )

    def test_an_owned_item_whose_step_is_removed_from_the_plan_fails_the_run_and_is_named(self) -> None:
        # ACC-003: the `dec` plan still owns `diagram uc`, but its only step is gone; the
        # transcript still has the Bash call, which counts for no step and so for no item.
        step = PLAN_FILES["dec.toml"].index('[[step]]\nid = "dec.cli-diagram"')
        sut = self._context({"dec.toml": PLAN_FILES["dec.toml"][:step]})

        result = pipeline.run_pipeline(sut, stub_stages())

        outcomes = {entry.name: entry.outcome for entry in result.stages}
        self.assertEqual(outcomes["load_plans"].detail, "3 plans, 9 steps")
        self.assertEqual(outcomes["coverage"].status, pipeline.STATUS_FAILED)
        self.assertEqual(
            outcomes["coverage"].detail, "7 of 8 items covered (scope: all); never exercised: cli diagram uc"
        )
        self.assertEqual(result.verdict, pipeline.VERDICT_FAIL)
        missing = self._json(sut, "coverage.json")["kinds"]["cli"]["missing"]
        self.assertEqual(missing, [{"item": "diagram uc", "owner": "dec", "exercised_only_by": []}])

    def test_area_runs_the_seed_and_that_area_with_the_coverage_limited_to_its_items(self) -> None:
        sut = self._context(area="dec")

        result = self._run(sut)

        self.assertEqual([call.transcript_path.name for call in self.driver.calls], ["seed.ndjson", "dec.ndjson"])
        self.assertEqual(result["load_plans"].detail, "3 plans, 10 steps; --area dec")
        self.assertEqual(result["coverage"].detail, "6 of 6 items covered (scope: dec)")
        document = self._json(sut, "coverage.json")
        self.assertEqual((document["scope"], document["areas_run"]), ("dec", ["seed", "dec"]))
        self.assertEqual(document["kinds"]["prompt"], {"registered": 1, "in_scope": 0, "covered": [], "missing": []})

    def test_area_seed_plans_no_area_call(self) -> None:
        sut = self._context(area="seed")

        result = self._run(sut)

        self.assertEqual(result["area_calls"].status, pipeline.STATUS_SKIPPED)
        self.assertEqual(result["coverage"].detail, "1 of 1 items covered (scope: seed)")
        self.assertEqual(len(self.driver.calls), 1)

    def test_a_seed_document_that_was_not_created_fails_resolve_seed_ids(self) -> None:
        sut = self._context()
        sut.host.tool_answers["list_dec"] = {"is_error": False, "text": json.dumps({"total": 0, "results": []})}

        result = self._run(sut)

        self.assertEqual(result["resolve_seed_ids"].status, pipeline.STATUS_FAILED)
        self.assertIn("dec_main: 0 dec document(s) with the title", result["resolve_seed_ids"].detail)
        self.assertEqual(result["area_calls"].status, pipeline.STATUS_SKIPPED)
        self.assertEqual(len(self.driver.calls), 1)
        self.assertEqual(result["coverage"].status, pipeline.STATUS_FAILED)

    def test_invalid_plan_files_fail_load_plans_and_name_the_problem(self) -> None:
        sut = self._context({"dec.toml": PLAN_FILES["dec.toml"].replace('kind = "shell"', 'kind = "script"')})

        result = self._run(sut)

        self.assertEqual(result["load_plans"].status, pipeline.STATUS_FAILED)
        self.assertIn("PlanError: 1 problem(s) in the plan files", result["load_plans"].detail)
        self.assertIn("kind must be one of", result["load_plans"].detail)
        self.assertEqual(self.driver.calls, [])

    def test_a_failed_discovery_fails_the_run_before_any_agent_call(self) -> None:
        sut = self._context()
        sut.host.surface_answer["tools"] = []

        result = self._run(sut)

        self.assertEqual(result["discover_surface"].status, pipeline.STATUS_FAILED)
        self.assertEqual(result["load_plans"].status, pipeline.STATUS_SKIPPED)
        self.assertEqual(result["teardown"].status, pipeline.STATUS_OK)
        self.assertEqual(self.driver.calls, [])

    def test_the_stages_need_their_predecessors(self) -> None:
        sut = self._context()

        for stage in (pipeline.stage_load_plans, pipeline.stage_resolve_seed_ids, pipeline.stage_area_calls):
            with self.subTest(stage=stage.__name__), self.assertRaises(RuntimeError):
                stage(sut)
        self.assertEqual(pipeline.stage_coverage(sut).status, pipeline.STATUS_SKIPPED)


if __name__ == "__main__":
    unittest.main()
