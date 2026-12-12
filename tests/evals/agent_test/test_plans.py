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

"""`agent_test.plans` tests: the loader and every validation error, the
placeholders, the ownership check and the rendering (Task 220.110)."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from agent_test import checks, plans, surface
from agent_test.config import PLANS_DIR
from agent_test.plans import PlanError
from agent_test.workspace import SHARD_DIGITS

from .conftest import PLAN_FILES, SEED_ID, SEED_TITLE, SEED_VALUES, default_surface_answer, write_plans

_STEP = """
[[step]]
id = "dec.extra"
kind = "tool"
item = "get_dec"
instruction = "Call get_dec."
expected = "a document."
expect = [{ is_error = false }]
"""


def _surface(**changes: object) -> surface.Surface:
    answer = default_surface_answer()
    answer.update(changes)
    mcp_part = surface.parse_surface_answer(answer)
    return surface.Surface(
        tools=mcp_part.tools,
        resources=mcp_part.resources,
        resource_templates=mcp_part.resource_templates,
        prompts=mcp_part.prompts,
        cli_commands=("version", "diagram uc"),
    )


class _PlansCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-plans-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _load(self, changes: dict[str, str | None] | None = None) -> plans.PlanSet:
        return plans.load_plan_set(write_plans(self.tmp / "plans", changes))

    def _error(self, changes: dict[str, str | None]) -> str:
        with self.assertRaises(PlanError) as caught:
            self._load(changes)
        return str(caught.exception)

    def _dec(self, old: str, new: str) -> dict[str, str | None]:
        self.assertIn(old, PLAN_FILES["dec.toml"])
        return {"dec.toml": PLAN_FILES["dec.toml"].replace(old, new)}


class TestLoadPlanSet(_PlansCase):
    def test_the_test_plan_set_loads_in_index_order(self) -> None:
        result = self._load()

        self.assertEqual(result.areas, ("seed", "dec", "prompts"))
        self.assertEqual(result.seed.documents, (plans.SeedDocument("dec_main", "dec", SEED_TITLE),))
        self.assertEqual(result.plan("dec").servers, ("specmgr",))
        self.assertEqual(len(result.plan("dec").steps), 8)
        self.assertTrue(result.plan("prompts").is_prompt_plan)
        self.assertFalse(result.plan("dec").is_prompt_plan)

    def test_step_fields_are_read(self) -> None:
        steps = {step.id: step for step in self._load().plan("dec").steps}

        self.assertEqual(steps["dec.get"].kind, plans.STEP_TOOL)
        self.assertEqual(steps["dec.get"].item, "get_dec")
        self.assertEqual(steps["dec.headings"].read_uri, "specmgr://i18n/headings/de")
        self.assertEqual(steps["dec.version"].read_uri, "specmgr://version")
        self.assertIsNone(steps["dec.copy"].item)
        self.assertTrue(steps["dec.get-invalid"].expects_error)
        self.assertFalse(steps["dec.get"].expects_error)
        self.assertEqual(steps["dec.cli-diagram"].expected_failure_exit_code, 2)
        self.assertIsNone(steps["dec.cli-version"].expected_failure_exit_code)

    def test_the_shipped_plans_load(self) -> None:
        result = plans.load_plan_set(PLANS_DIR)

        self.assertEqual(result.areas[0], "seed")
        self.assertTrue(result.seed.documents)

    def test_selected_is_all_or_seed_plus_one_area(self) -> None:
        sut = self._load()

        self.assertEqual([plan.area for plan in sut.selected(None)], ["seed", "dec", "prompts"])
        self.assertEqual([plan.area for plan in sut.selected("dec")], ["seed", "dec"])
        self.assertEqual([plan.area for plan in sut.selected("seed")], ["seed"])
        with self.assertRaises(PlanError) as caught:
            sut.selected("nope")
        self.assertIn("no plan for the area 'nope'", str(caught.exception))

    def test_owners(self) -> None:
        result = self._load().owners()

        self.assertEqual(result[("tool", "create_dec")], "seed")
        self.assertEqual(result[("cli", "diagram uc")], "dec")
        self.assertEqual(result[("prompt", "create_dec")], "prompts")


class TestIndexErrors(_PlansCase):
    def test_index_problems(self) -> None:
        cases: list[tuple[dict[str, str | None], str]] = [
            ({"index.toml": None}, "index.toml: cannot be read"),
            ({"index.toml": "areas = ["}, "index.toml: not valid TOML"),
            ({"index.toml": "areas = []\n"}, "areas must be a non-empty list"),
            ({"index.toml": 'areas = "seed"\n'}, "areas must be a non-empty list"),
            ({"index.toml": 'areas = ["seed", "dec", "prompts"]\nextra = 1\n'}, "index.toml: unknown key(s) extra"),
            ({"index.toml": 'areas = ["dec", "seed", "prompts"]\n'}, "the first area must be seed"),
            ({"index.toml": 'areas = ["seed", "prompts", "dec"]\n'}, "the area prompts must be the last one"),
            ({"index.toml": 'areas = ["seed", "dec", "dec", "prompts"]\n'}, "the area dec is listed twice"),
            ({"index.toml": 'areas = ["seed", "Dec!", "dec", "prompts"]\n'}, "'Dec!' is not a valid area name"),
            ({"index.toml": 'areas = ["seed", "dec", "req", "prompts"]\n'}, "the area req has no plan file req.toml"),
            ({"index.toml": 'areas = ["seed", "dec"]\n'}, "prompts.toml: the plan file is not listed in index.toml"),
        ]
        for changes, message in cases:
            with self.subTest(message=message):
                self.assertIn(message, self._error(changes))

    def test_one_error_names_every_problem(self) -> None:
        result = self._error({"index.toml": 'areas = ["dec", "seed"]\n', "dec.toml": "area = ["})

        self.assertIn("3 problem(s)", result)
        self.assertIn("the first area must be seed", result)
        self.assertIn("prompts.toml: the plan file is not listed", result)
        self.assertIn("dec.toml: not valid TOML", result)


class TestPlanErrors(_PlansCase):
    def test_plan_level_problems(self) -> None:
        cases: list[tuple[dict[str, str | None], str]] = [
            (self._dec('area = "dec"', 'area = "other"'), "dec.toml: area must be 'dec'"),
            (self._dec('description = "the decision domain."', ""), "description must be a non-empty string"),
            (self._dec('area = "dec"', 'area = "dec"\nnotes = "x"'), "dec.toml: unknown key notes"),
            (self._dec('area = "dec"', 'area = "dec"\nservers = []'), "servers must be a non-empty list"),
            (self._dec('area = "dec"', 'area = "dec"\nservers = ["stdio"]'), "servers must be a non-empty list"),
            (
                self._dec('area = "dec"', 'area = "dec"\nservers = ["specmgr", "specmgr"]'),
                "servers must be a non-empty list",
            ),
            ({"dec.toml": 'area = "dec"\ndescription = "d"\n'}, "the plan needs at least one [[step]]"),
            (self._dec("[owns]", "[owns]\nskills = []"), "owns has the unknown key skills"),
            (self._dec('tools = ["get_dec", "list_dec"]', 'tools = "get_dec"'), "owns.tools must be a list"),
            (
                self._dec('tools = ["get_dec", "list_dec"]', 'tools = ["get_dec", "get_dec"]'),
                "owns.tools lists get_dec twice",
            ),
            (
                self._dec('tools = ["get_dec", "list_dec"]', 'tools = ["get_dec", "list_dec", "create_dec"]'),
                "the tool create_dec is owned by more than one area: seed, dec",
            ),
            (
                self._dec("[[step]]", '[[document]]\nname = "x"\ntype = "dec"\ntitle = "T"\n\n[[step]]'),
                "only the seed plan may declare a document",
            ),
        ]
        for changes, message in cases:
            with self.subTest(message=message):
                self.assertIn(message, self._error(changes))

    def test_the_seed_plan_runs_against_stdio_only(self) -> None:
        changes = {
            "seed.toml": PLAN_FILES["seed.toml"].replace('area = "seed"', 'area = "seed"\nservers = ["specmgr-sse"]')
        }

        self.assertIn("the seed plan runs against specmgr only", self._error(changes))

    def test_seed_document_problems(self) -> None:
        def seed(old: str, new: str) -> dict[str, str | None]:
            self.assertIn(old, PLAN_FILES["seed.toml"])
            return {"seed.toml": PLAN_FILES["seed.toml"].replace(old, new)}

        extra = '[[document]]\nname = "dec_main"\ntype = "dec"\ntitle = "Other"\n\n[[step]]'
        same_title = f'[[document]]\nname = "dec_two"\ntype = "dec"\ntitle = "{SEED_TITLE}"\n\n[[step]]'
        cases: list[tuple[dict[str, str | None], str]] = [
            (seed('name = "dec_main"', 'name = "Dec-Main"'), "document[0]: name must match"),
            (seed('type = "dec"', 'type = "DEC"'), "type must be a document type"),
            (seed(f'title = "{SEED_TITLE}"', 'title = " padded "'), "title must be a non-empty single line"),
            (seed('type = "dec"', 'type = "dec"\ncolour = "red"'), "document[0] has the unknown key colour"),
            (seed("[[step]]", extra), "the document name dec_main is used twice"),
            (seed("[[step]]", same_title), "two documents have the type dec and the title"),
        ]
        for changes, message in cases:
            with self.subTest(message=message):
                self.assertIn(message, self._error(changes))

    def test_step_problems(self) -> None:
        cases: list[tuple[dict[str, str | None], str]] = [
            (self._dec('id = "dec.get"', 'id = "Dec Get"'), "step[0]: id must match"),
            (self._dec('id = "dec.get"', 'id = "get"'), "the id must start with 'dec.'"),
            (self._dec('id = "dec.list"', 'id = "dec.get"'), "the step id dec.get is used twice"),
            (self._dec('id = "dec.get"', 'id = "dec.get"\nretries = 3'), "(dec.get): unknown key retries"),
            (self._dec('kind = "shell"', 'kind = "script"'), "kind must be one of tool, resource, prompt, cli, shell"),
            (self._dec('item = "list_dec"\n', ""), "(dec.list): a tool step needs item"),
            (self._dec('instruction = "Call list_dec."\n', ""), "(dec.list): a tool step needs instruction"),
            (self._dec('expected = "one row."\n', ""), "(dec.list): a tool step needs expected"),
            (self._dec('item = "list_dec"', 'item = ""'), "(dec.list): item must be a non-empty string"),
            (self._dec('item = "list_dec"', 'item = "list_dec"\ncommand = "ls"'), "a tool step has no command"),
            (self._dec('kind = "shell"', 'kind = "shell"\nitem = "version"'), "a shell step has no item"),
            (
                self._dec('uri = "specmgr://i18n/headings/de"\n', ""),
                "the item is a resource template, so the step needs uri",
            ),
            (
                self._dec('uri = "specmgr://i18n/headings/de"', 'uri = "specmgr://i18n/other/de"'),
                "does not match the template specmgr://i18n/headings/{language}",
            ),
            (
                self._dec('item = "specmgr://version"', 'item = "specmgr://version"\nuri = "specmgr://version"'),
                "uri is only for a resource template item",
            ),
            (
                self._dec("specmgr version", "specmgr versions"),
                "(dec.cli-version): command must run `specmgr version`",
            ),
            (self._dec("specmgr diagram uc not-an-id", "specmgr diagram\\nuc"), "command must be one line"),
            (self._dec("expect = [{ exit_code = 2 }]", "expect = []"), "expect must be a non-empty list"),
            (self._dec("expect = [{ exit_code = 2 }]", ""), "expect must be a non-empty list"),
            (self._dec("{ exit_code = 2 }", "{ exit_kode = 2 }"), "expect[0]: unknown key(s) exit_kode"),
            (self._dec("{ exit_code = 2 }", "{ is_error = true }"), "is_error is not for a cli step (use exit_code)"),
            (
                self._dec('{ regex = "not a canonical" }', "{ exit_code = 1 }"),
                "exit_code is only for a cli or shell step",
            ),
            (self._dec('kind = "shell"', 'kind = "prompt"\nitem = "create_dec"'), "a prompt step has no command"),
        ]
        for changes, message in cases:
            with self.subTest(message=message):
                self.assertIn(message, self._error(changes))

    def test_a_plan_cannot_mix_prompt_steps_with_other_steps(self) -> None:
        changes = {"prompts.toml": PLAN_FILES["prompts.toml"] + _STEP.replace("dec.extra", "prompts.extra")}

        self.assertIn("a plan with prompt steps must have prompt steps only", self._error(changes))

    def test_a_prompt_step_parses_its_transcript_requirements(self) -> None:
        changes = {
            "prompts.toml": PLAN_FILES["prompts.toml"]
            + "transcript = [{ tool = ['update', 'edit'], expect = [{ path = 'id', equals = '{{result.id}}' }] }]\n"
        }

        step = self._load(changes).plan("prompts").steps[0]

        self.assertEqual(len(step.transcript), 1)
        self.assertEqual(step.transcript[0].tools, ("update", "edit"))
        self.assertEqual(step.transcript[0].expect[0].value, "{{result.id}}")

    def test_bad_transcript_requirements_are_load_errors(self) -> None:
        cases = [
            ("transcript = []", "transcript must be a non-empty list of tables"),
            ("transcript = [{ tool = 'x', expect = [{ is_error = false }], extra = 1 }]", "unknown key extra"),
            ("transcript = [{ tool = [], expect = [{ is_error = false }] }]", "tool must be a tool name"),
            ("transcript = [{ tool = 'x', expect = [] }]", "expect must be a non-empty list"),
            (
                "transcript = [{ tool = 'x', expect = [{ exit_code = 0 }] }]",
                "exit_code is only for a cli or shell step",
            ),
        ]
        for line, message in cases:
            with self.subTest(message=message):
                self.assertIn(message, self._error({"prompts.toml": PLAN_FILES["prompts.toml"] + line + "\n"}))

    def test_only_a_prompt_step_has_a_transcript(self) -> None:
        changes = self._dec('item = "get_dec"\n', 'item = "get_dec"\ntranscript = []\n')

        self.assertIn("a tool step has no transcript", self._error(changes))

    def test_the_result_id_placeholder_is_only_for_the_transcript(self) -> None:
        changes = {
            "prompts.toml": PLAN_FILES["prompts.toml"].replace(
                "a decision about {{seed.dec_main}}", "a decision about {{result.id}}"
            )
        }

        self.assertIn("{{result.id}} is only for the transcript of a prompt step", self._error(changes))

    def test_resolve_step_keeps_the_result_id_and_fills_the_rest(self) -> None:
        changes = {
            "prompts.toml": PLAN_FILES["prompts.toml"]
            + "transcript = [{ tool = 'delete', expect = [{ regex = '{{seed.dec_main.title}}/{{result.id}}' }] }]\n"
        }
        step = self._load(changes).plan("prompts").steps[0]

        result = plans.resolve_step(step, SEED_VALUES)

        self.assertEqual(result.transcript[0].expect[0].value, re.escape(SEED_TITLE) + "/{{result.id}}")

    def test_a_prompt_step_takes_no_instruction(self) -> None:
        changes = {
            "prompts.toml": PLAN_FILES["prompts.toml"].replace(
                'item = "create_dec"', 'item = "create_dec"\ninstruction = "x"'
            )
        }

        self.assertIn("a prompt step has no instruction", self._error(changes))


class TestPlaceholders(_PlansCase):
    def test_unknown_placeholders_are_load_errors(self) -> None:
        cases: list[tuple[dict[str, str | None], str]] = [
            (
                self._dec("{{seed.dec_main}}", "{{seed.dec_other}}"),
                "step dec.get: unknown placeholder {{seed.dec_other}}",
            ),
            (self._dec("{{run.fixtures}}", "{{run.nowhere}}"), "step dec.copy: unknown placeholder {{run.nowhere}}"),
            (
                self._dec("{{seed.dec_main.title}}", "{{ seed.dec_main.title }}"),
                "unknown placeholder {{ seed.dec_main.title }}",
            ),
            (
                self._dec("{{seed.dec_main.title}}", "{{seed.dec_main.status}}"),
                "unknown placeholder {{seed.dec_main.status}}",
            ),
        ]
        for changes, message in cases:
            with self.subTest(message=message):
                self.assertIn(message, self._error(changes))

    def test_the_seed_plan_cannot_use_a_seed_placeholder(self) -> None:
        changes = {"seed.toml": PLAN_FILES["seed.toml"].replace("with the given content", "like {{seed.dec_main}}")}

        self.assertIn("step seed.dec_main: the seed plan cannot use {{seed.dec_main}}", self._error(changes))

    def test_substitute_fills_every_placeholder(self) -> None:
        result = plans.substitute("a {{server}} b {{seed.x}} {{seed.x}}", {"server": "specmgr", "seed.x": "1.5"})

        self.assertEqual(result, "a specmgr b 1.5 1.5")

    def test_substitute_escapes_for_a_regex(self) -> None:
        result = plans.substitute("^{{seed.x}}$", {"seed.x": "1.5"}, escape=True)

        self.assertEqual(result, "^1\\.5$")

    def test_an_unresolved_placeholder_is_an_error(self) -> None:
        with self.assertRaises(PlanError) as caught:
            plans.substitute("id {{seed.dec_main}}", {"server": "specmgr"})

        self.assertIn("the placeholder {{seed.dec_main}} has no value", str(caught.exception))

    def test_building_the_calls_without_the_seed_values_names_the_step(self) -> None:
        sut = self._load().plan("dec")

        with self.assertRaises(PlanError) as caught:
            plans.build_calls(sut)

        self.assertIn("step dec.get: the placeholder {{seed.dec_main}} has no value", str(caught.exception))

    def test_resolve_step_fills_texts_and_expressions(self) -> None:
        steps = {step.id: step for step in self._load().plan("dec").steps}
        values = plans.call_values("specmgr-sse", SEED_VALUES)

        got = plans.resolve_step(steps["dec.get"], values)
        version = plans.resolve_step(steps["dec.version"], values)
        copy = plans.resolve_step(steps["dec.copy"], values)

        self.assertEqual(got.instruction, f'Call get_dec with id "{SEED_ID}".')
        self.assertEqual(got.expected, f"the document {SEED_ID}.")
        self.assertEqual(got.expect[1].value, SEED_ID)
        self.assertIn('server "specmgr-sse"', version.instruction)
        self.assertEqual(copy.command, "cp /run-dir/fixtures/broken.md /run-dir/data/docs/dec/")
        self.assertEqual(steps["dec.get"].expect[1].value, "{{seed.dec_main}}")

    def test_a_regex_operand_gets_the_value_escaped(self) -> None:
        sut = self._load(self._dec('{ regex = "not a canonical" }', '{ regex = "^{{seed.dec_main.path}}$" }'))
        step = next(step for step in sut.plan("dec").steps if step.id == "dec.get-invalid")

        result = plans.resolve_step(step, plans.call_values("specmgr", {**SEED_VALUES, "seed.dec_main.path": "/a.md"}))

        self.assertEqual(result.expect[1].value, "^/a\\.md$")

    def test_the_shard_placeholder_is_known_and_gives_the_first_two_characters_of_the_id(self) -> None:
        variant = "{{run.docs_dir}}/dec/de/{{seed.dec_main.shard}}/{{seed.dec_main}}-"
        sut = self._load(self._dec('{ regex = "not a canonical" }', f"{{ contains = '{variant}' }}"))
        step = next(step for step in sut.plan("dec").steps if step.id == "dec.get-invalid")

        result = plans.resolve_step(step, plans.call_values("specmgr", SEED_VALUES))

        self.assertIn("seed.dec_main.shard", plans.seed_placeholder_names(sut.seed.documents))
        self.assertEqual(SEED_VALUES["seed.dec_main.shard"], SEED_ID[:SHARD_DIGITS])
        self.assertEqual(result.expect[1].value, f"/run-dir/data/docs/dec/de/{SEED_ID[:2]}/{SEED_ID}-")

    def test_a_feat_seed_has_no_shard_and_its_shard_placeholder_fails_at_plan_load(self) -> None:
        # review finding S2: a feature has no shard directory (its id is its folder name)
        feat = '\n[[document]]\nname = "feat_main"\ntype = "feat"\ntitle = "A feature"\n\n[[step]]'
        seed = PLAN_FILES["seed.toml"].replace("\n[[step]]", feat, 1)
        changes = {
            "seed.toml": seed,
            **self._dec('{ regex = "not a canonical" }', "{ contains = '{{seed.feat_main.shard}}' }"),
        }

        names = plans.seed_placeholder_names(
            plans.load_plan_set(write_plans(self.tmp / "ok", {"seed.toml": seed})).seed.documents
        )
        error = self._error(changes)

        self.assertIn("seed.feat_main.path", names)
        self.assertNotIn("seed.feat_main.shard", names)
        self.assertIn("unknown placeholder {{seed.feat_main.shard}}", error)

    def test_the_shard_width_has_one_definition(self) -> None:
        # review finding S1: the placement rule and the shard placeholder use the same constant
        self.assertEqual(SHARD_DIGITS, 2)
        self.assertFalse(hasattr(plans, "SEED_SHARD_DIGITS"))
        self.assertFalse(hasattr(checks, "SHARD_DIGITS") and checks.SHARD_DIGITS is not SHARD_DIGITS)


class TestOwnership(_PlansCase):
    def test_a_fully_owned_surface_has_no_problem(self) -> None:
        result = plans.check_ownership(self._load(), _surface())

        self.assertEqual(result.problems, [])
        self.assertEqual(result.unowned_count, 0)

    def test_an_unowned_item_fails_and_is_named(self) -> None:
        sut = _surface(
            tools=["create_dec", "get_dec", "list_dec", "delete", "edit"],
            resources=["specmgr://version", "specmgr://ears"],
        )

        result = plans.check_ownership(self._load(), sut)

        self.assertEqual(
            result.problems, ["no plan owns the tool(s): delete, edit", "no plan owns the resource(s): specmgr://ears"]
        )
        self.assertEqual(result.unowned, {"tool": ["delete", "edit"], "resource": ["specmgr://ears"]})

    def test_an_unowned_item_is_only_listed_when_the_ownership_is_not_enforced(self) -> None:
        sut = _surface(tools=["create_dec", "get_dec", "list_dec", "delete"])

        result = plans.check_ownership(self._load(), sut, enforce=False)

        self.assertEqual(result.problems, [])
        self.assertEqual(result.unowned, {"tool": ["delete"]})
        self.assertEqual(result.unowned_count, 1)

    def test_an_owned_item_that_is_not_registered_always_fails(self) -> None:
        sut = _surface(tools=["create_dec", "get_dec"], resource_templates=[])

        result = plans.check_ownership(self._load(), sut, enforce=False)

        self.assertIn("the area dec owns the tool list_dec, which is not registered", result.problems)
        self.assertIn("step dec.list exercises the tool list_dec, which is not registered", result.problems)
        self.assertIn(
            "the area dec owns the resource_template specmgr://i18n/headings/{language}, which is not registered",
            result.problems,
        )
        self.assertIn("the seed document dec_main has the type dec, which has no list tool", result.problems)

    def test_a_step_may_exercise_an_item_another_area_owns(self) -> None:
        sut = self._load({"dec.toml": PLAN_FILES["dec.toml"] + _STEP.replace('"get_dec"', '"create_dec"')})

        result = plans.check_ownership(sut, _surface())

        self.assertEqual(result.problems, [])

    def test_an_item_owned_twice_is_a_load_error(self) -> None:
        changes = self._dec(
            'resources = ["specmgr://version"]', 'resources = ["specmgr://version"]\nprompts = ["create_dec"]'
        )

        self.assertIn("the prompt create_dec is owned by more than one area: dec, prompts", self._error(changes))


class TestRendering(_PlansCase):
    def test_the_plan_text_has_the_preamble_the_steps_and_the_report_instruction(self) -> None:
        sut = self._load().plan("dec")

        result = plans.build_calls(sut, SEED_VALUES)

        self.assertEqual([call.name for call in result], ["dec"])
        text = result[0].prompt
        self.assertTrue(
            text.startswith('You are executing a scripted acceptance test of specmgr, area "dec": the decision domain.')
        )
        self.assertIn('The MCP server of this test is "specmgr". Its tools are named mcp__specmgr__<tool>', text)
        self.assertIn(
            f'Step dec.get -- tool get_dec\nCall get_dec with id "{SEED_ID}".\nExpected: the document {SEED_ID}.', text
        )
        self.assertIn("Step dec.headings -- resource specmgr://i18n/headings/de\n", text)
        self.assertIn(
            "Step dec.cli-version -- Bash\nRun exactly this command with the Bash tool:\n"
            'uv run --frozen --directory /run-dir/cli-checkout specmgr version; echo "EXIT=$?"\n',
            text,
        )
        self.assertIn("Step dec.cli-diagram -- Bash\nThe id is deliberately wrong.\nRun exactly this command", text)
        self.assertTrue(
            text.endswith('{"step": "<step id>", "result": "PASS" or "FAIL", "actual": "<short actual value>"}\n')
        )
        self.assertNotIn("{{", text)
        self.assertEqual(
            [text.index(f"Step {step.id} ") < text.index("When all steps are done") for step in sut.steps], [True] * 8
        )

    def test_the_preamble_keeps_one_call_at_a_time_and_separates_the_result_from_the_procedure(self) -> None:
        """Phase 250 (B): the rule stays; a broken rule is never a step FAIL."""
        text = plans.build_calls(self._load().plan("dec"), SEED_VALUES)[0].prompt
        rules = text.split("Rules:\n", 1)[1].split("\nSteps:\n", 1)[0]

        self.assertIn("never run two tool calls in parallel", rules)
        self.assertIn(
            "- The PASS or FAIL you report for a step is about the step's result only, never about how you did the "
            "steps. If you broke a rule (for example, you made two calls in parallel), do not report FAIL for that "
            "reason and do not repeat the step: report each step's result as it is.\n",
            rules,
        )
        self.assertLess(rules.index("A step PASSES when"), rules.index("The PASS or FAIL you report"))

    def test_a_step_that_expects_an_error_says_so(self) -> None:
        text = plans.build_calls(self._load().plan("dec"), SEED_VALUES)[0].prompt

        self.assertIn(f"Expected: an error about the id. {plans.EXPECTED_ERROR_SENTENCE}", text)
        self.assertIn("Expected: a usage error. The exit code 2 is expected", text)
        self.assertEqual(text.count(plans.EXPECTED_ERROR_SENTENCE), 1)

    def test_the_seed_plan_needs_no_seed_values(self) -> None:
        result = plans.build_calls(self._load().seed)

        self.assertEqual([(call.name, call.area, call.server) for call in result], [("seed", "seed", "specmgr")])
        self.assertIsNone(result[0].prompt_item)

    def test_one_call_per_server_entry(self) -> None:
        sut = self._load(self._dec('area = "dec"', 'area = "dec"\nservers = ["specmgr-sse", "specmgr-http"]')).plan(
            "dec"
        )

        result = plans.build_calls(sut, SEED_VALUES)

        self.assertEqual(
            [(call.name, call.server) for call in result],
            [("dec.specmgr-sse", "specmgr-sse"), ("dec.specmgr-http", "specmgr-http")],
        )
        self.assertIn('Read specmgr://version from the server "specmgr-http".', result[1].prompt)
        self.assertIn("mcp__specmgr-sse__<tool>", result[0].prompt)

    def test_a_prompt_step_is_its_own_call_with_the_slash_command(self) -> None:
        result = plans.build_calls(self._load().plan("prompts"), SEED_VALUES)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].name, "prompts.create_dec")
        self.assertEqual(result[0].prompt, f"/mcp__specmgr__create_dec a decision about {SEED_ID}")
        self.assertEqual(result[0].prompt_item, "create_dec")
        self.assertEqual([step.id for step in result[0].steps], ["prompts.create_dec"])

    def test_slash_command_without_arguments(self) -> None:
        self.assertEqual(plans.slash_command("specmgr-http", "repair", None), "/mcp__specmgr-http__repair")

    def test_runs_cli_item(self) -> None:
        self.assertTrue(
            plans.runs_cli_item("uv run --frozen --directory /x specmgr diagram  uc all; echo", "diagram uc")
        )
        self.assertTrue(plans.runs_cli_item("specmgr mcp", "mcp"))
        self.assertFalse(plans.runs_cli_item("specmgr mcp-docs", "mcp"))
        self.assertFalse(plans.runs_cli_item("specmgr diagram refs all", "diagram uc"))
        self.assertTrue(plans.runs_cli_item("python -m biz.dfch.specmgr version", "version"))
        self.assertFalse(plans.runs_cli_item("my-specmgr version", "version"))


if __name__ == "__main__":
    unittest.main()
