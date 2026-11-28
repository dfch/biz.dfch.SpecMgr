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
"""The shipped plan files and fixtures of Tasks 230.100 and 230.110.

Everything here loads the real files of `evals/agent-test/plans/` with the
real loader; nothing starts Docker or an agent:

- the `seed` plan: two documents per whole-body domain, created in an order
  in which a cited document exists, and one `list_references` step per
  domain;
- the 14 domain plans: what each one owns against a recorded surface
  (`fixtures/surface-recorded.json`, the `surface.json` of a real run
  without its counts), the required steps, the status steps against the
  state machines of `src/`, and that no step changes a seed document;
- the fixtures: each file exists, has its fixed id, and is as valid or as
  broken as its purpose needs;
- the plans against trimmed transcripts of a real run of them
  (`fixtures/shipped-*.ndjson`, `fixtures/shipped-seed-ids.json`).
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from agent_test import expressions, plans, surface, transcript
from agent_test.config import FIXTURES_SOURCE_DIR, PLANS_DIR
from agent_test.driver import parse_result_event
from agent_test.transcript import STATUS_MATCHED

from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools._status_fsm import _STATUS_TRANSITIONS_BY_TYPE
from biz.dfch.specmgr.general.tools.set_status import _ALLOWED_STATUSES_BY_TYPE
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.models.md._markdown import format_markdown_document
from biz.dfch.specmgr.plantuml.structure import check_structure

from .conftest import FIXTURES_DIR

DOMAINS: tuple[str, ...] = tuple(WHOLE_BODY_DOMAINS)

#: The fixed id of the parse-failure fixture of each domain.
BROKEN_IDS: dict[str, str] = {
    "req": "baddc0de-0277-4000-8000-000000000001",
    "uc": "baddc0de-0277-4000-8000-000000000002",
    "tsk": "baddc0de-0277-4000-8000-000000000003",
    "qa": "baddc0de-0277-4000-8000-000000000004",
    "prb": "baddc0de-0277-4000-8000-000000000005",
    "gol": "baddc0de-0277-4000-8000-000000000006",
    "rsk": "baddc0de-0277-4000-8000-000000000007",
    "dec": "baddc0de-0277-4000-8000-000000000008",
    "sop": "baddc0de-0277-4000-8000-000000000009",
    "feat": "feat-0-agent-test-broken",
    "vcr": "baddc0de-0277-4000-8000-000000000011",
    "sysrs": "baddc0de-0277-4000-8000-000000000012",
    "txt": "baddc0de-0277-4000-8000-000000000013",
    "set": "baddc0de-0277-4000-8000-000000000014",
}

#: The items of the `uc` domain that other areas own (Design Notes "Areas and ownership").
UC_ITEMS_OF_OTHER_AREAS: frozenset[str] = frozenset(
    {
        "get_uc_diagram",
        "get_uc_sequence_skeleton",
        "get_use_case_package_diagram",
        "validate_plantuml",
        "get_uc_plantuml_template",
        "get_uc_plantuml_example",
        "plantuml_encode",
        "specmgr://uc/plantuml",
        "specmgr://uc/plantuml-template",
        "specmgr://uc/plantuml-example",
    }
)

#: The generic tools: the `general` area owns them, every domain plan uses them.
GENERIC_TOOLS: tuple[str, ...] = ("update", "edit", "set_status", "set_classification", "delete", "validate")
MUTATION_TOOLS: tuple[str, ...] = ("update", "edit", "set_status", "set_classification", "delete")

#: The step every domain plan must have: the name after `<area>.`, its kind and its item
#: (`{d}` is the domain).
REQUIRED_STEPS: tuple[tuple[str, str, str | None], ...] = (
    ("template", "tool", "get_{d}_template"),
    ("example", "tool", "get_{d}_example"),
    ("schema", "tool", "get_{d}_schema"),
    ("validate-invalid", "tool", "validate"),
    ("create-invalid", "tool", "create_{d}"),
    ("create", "tool", "create_{d}"),
    ("get", "tool", "get_{d}"),
    ("get-raw-numbered", "tool", "get_{d}"),
    ("list", "tool", "list_{d}"),
    ("parse", "tool", "parse_{d}"),
    ("edit", "tool", "edit"),
    ("update-range", "tool", "update"),
    ("status-invalid", "tool", "set_status"),
    ("status-disallowed", "tool", "set_status"),
    ("status-allowed", "tool", "set_status"),
    ("classification", "tool", "set_classification"),
    ("get-wrong-format-id", "tool", "get_{d}"),
    ("get-absent-id", "tool", "get_{d}"),
    ("delete", "tool", "delete"),
    ("list-after-delete", "tool", "list_{d}"),
    ("resource-template", "resource", "specmgr://{d}/template"),
    ("resource-example", "resource", "specmgr://{d}/example"),
    ("broken-cp", "shell", None),
    ("broken-get", "tool", "get_{d}"),
    ("broken-list", "tool", "list_{d}"),
    ("broken-update", "tool", "update"),
    ("broken-edit", "tool", "edit"),
    ("broken-set-status", "tool", "set_status"),
    ("broken-set-classification", "tool", "set_classification"),
    ("broken-rm", "shell", None),
    ("broken-list-after", "tool", "list_{d}"),
)

#: The steps whose result is a raising usage error, and the non-raising error results.
RAISING_STEPS: tuple[str, ...] = ("get-wrong-format-id", "get-absent-id")
NON_RAISING_STEPS: tuple[str, ...] = (
    "validate-invalid",
    "create-invalid",
    "status-invalid",
    "status-disallowed",
    "broken-get",
    "broken-update",
    "broken-edit",
    "broken-set-status",
    "broken-set-classification",
)

_ID_TOKEN = re.compile(r"<ID-OF ([a-z0-9._-]+)>")


def _recorded_surface() -> surface.Surface:
    """Return the surface of a real run (`surface.json` without its counts)."""
    document = json.loads((FIXTURES_DIR / "surface-recorded.json").read_text(encoding="utf-8"))
    result = surface.Surface(
        tools=tuple(document["tools"]),
        resources=tuple(document["resources"]),
        resource_templates=tuple(document["resource_templates"]),
        prompts=tuple(
            surface.PromptInfo(entry["name"], tuple(entry["arguments"]), tuple(entry["required"]))
            for entry in document["prompts"]
        ),
        cli_commands=tuple(document["cli_commands"]),
    )
    return result


def _operand(step: plans.Step, operator: str, path: str | None = None) -> object:
    """Return the operand of the one top-level expression with an operator and a path."""
    found = [item.value for item in step.expect if item.operator == operator and item.path == path]
    assert len(found) == 1, (step.id, operator, path, found)
    result: object = found[0]
    return result


def _fixture_path(domain: str) -> Path:
    """Return the parse-failure fixture file of a domain."""
    folder = FIXTURES_SOURCE_DIR / "parse-failure" / domain
    if domain == "feat":
        result = folder / BROKEN_IDS[domain] / "README.md"
        return result
    files = sorted(folder.glob("*.md"))
    assert len(files) == 1, files
    result = files[0]
    return result


class _PlansCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.plan_set = plans.load_plan_set(PLANS_DIR)
        cls.surface = _recorded_surface()

    def steps(self, area: str) -> dict[str, plans.Step]:
        result = {step.id.split(".", 1)[1]: step for step in self.plan_set.plan(area).steps}
        return result


class TestIndex(_PlansCase):
    def test_seed_is_first_and_the_14_domains_follow_in_canonical_order(self) -> None:
        result = self.plan_set.areas

        self.assertEqual(result[: 1 + len(DOMAINS)], ("seed", *DOMAINS))
        self.assertEqual(len(DOMAINS), 14)

    def test_every_plan_runs_against_the_stdio_entry_only(self) -> None:
        for area in ("seed", *DOMAINS):
            with self.subTest(area):
                self.assertEqual(self.plan_set.plan(area).servers, ("specmgr",))


class TestSeedPlan(_PlansCase):
    def test_two_documents_per_domain_with_stable_names_and_distinct_titles(self) -> None:
        documents = self.plan_set.seed.documents

        self.assertEqual(len(documents), 28)
        for domain in DOMAINS:
            with self.subTest(domain):
                mine = [document for document in documents if document.type == domain]
                self.assertEqual([document.name for document in mine], [f"{domain}_main", f"{domain}_second"])
                self.assertEqual(len({document.title for document in mine}), 2)

    def test_one_create_step_per_document_that_names_its_exact_title(self) -> None:
        steps = self.steps("seed")
        for document in self.plan_set.seed.documents:
            with self.subTest(document.name):
                step = steps[document.name]
                self.assertEqual(step.item, f"create_{document.type}")
                heading = f"# Feature: {document.title}" if document.type == "feat" else f"# {document.title}"
                self.assertIn(f"\n{heading}\n", step.instruction)

    def test_a_cited_document_is_created_by_an_earlier_step(self) -> None:
        order = [step.id for step in self.plan_set.seed.steps]
        cited = 0
        for index, step in enumerate(self.plan_set.seed.steps):
            for target in _ID_TOKEN.findall(step.instruction):
                with self.subTest(step=step.id, target=target):
                    cited += 1
                    self.assertIn(target, order[:index])
                    self.assertIn("Replace each token", step.instruction)

        self.assertGreater(cited, 30)

    def test_every_domain_has_a_checked_document_with_a_resolved_reference(self) -> None:
        titles = {document.title for document in self.plan_set.seed.documents}
        steps = self.steps("seed")
        for domain in DOMAINS:
            with self.subTest(domain):
                step = steps[f"refs-{domain}"]
                self.assertEqual(step.item, "list_references")
                self.assertIn(f'- type: "{domain}"', step.instruction)
                self.assertGreaterEqual(_operand(step, "equals", "total"), 1)
                self.assertIn(_operand(step, "equals", "results.0.title"), titles)
                self.assertIs(_operand(step, "is_null", "results.0.error"), True)

    def test_the_seed_plan_uses_no_seed_placeholder_and_owns_nothing(self) -> None:
        self.assertEqual({kind: items for kind, items in self.plan_set.seed.owns.items() if items}, {})
        for step in self.plan_set.seed.steps:
            self.assertNotIn("{{seed.", step.instruction, step.id)


class TestOwnership(_PlansCase):
    def test_the_plans_fit_the_recorded_surface(self) -> None:
        result = plans.check_ownership(self.plan_set, self.surface, enforce=False)

        self.assertEqual(result.problems, [])

    def test_each_domain_owns_its_own_tools_and_resources(self) -> None:
        for domain in DOMAINS:
            with self.subTest(domain):
                tools = {
                    name
                    for name in self.surface.tools
                    if re.fullmatch(rf"(create|get|list|parse)_{domain}|get_{domain}_(template|example|schema)", name)
                }
                if domain == "feat":
                    tools.add("set_feat_id")
                resources = {
                    uri
                    for uri in self.surface.resources
                    if uri.startswith(f"specmgr://{domain}/") and uri not in UC_ITEMS_OF_OTHER_AREAS
                }
                owns = self.plan_set.plan(domain).owns

                self.assertEqual(len(tools), 8 if domain == "feat" else 7)
                self.assertEqual(set(owns[surface.KIND_TOOL]), tools)
                self.assertEqual(set(owns[surface.KIND_RESOURCE]), resources)
                others = (surface.KIND_RESOURCE_TEMPLATE, surface.KIND_PROMPT, surface.KIND_CLI)
                self.assertEqual([tuple(owns.get(kind, ())) for kind in others], [(), (), ()])

    def test_no_domain_owns_a_generic_tool_or_a_uc_diagram_item(self) -> None:
        owners = self.plan_set.owners()
        for (_, item), area in owners.items():
            if area in DOMAINS:
                self.assertNotIn(item, GENERIC_TOOLS, area)
                self.assertNotIn(item, UC_ITEMS_OF_OTHER_AREAS, area)

    def test_every_owned_item_is_exercised_by_its_own_plan(self) -> None:
        for domain in DOMAINS:
            plan = self.plan_set.plan(domain)
            exercised = {step.item for step in plan.steps}
            for kind in (surface.KIND_TOOL, surface.KIND_RESOURCE):
                for item in plan.owns[kind]:
                    with self.subTest(domain=domain, item=item):
                        self.assertIn(item, exercised)

    def test_every_domain_tool_and_resource_of_the_surface_has_an_owner(self) -> None:
        result = plans.check_ownership(self.plan_set, self.surface, enforce=False)
        unowned = set(result.unowned.get(surface.KIND_TOOL, [])) | set(result.unowned.get(surface.KIND_RESOURCE, []))
        domain_item = re.compile(rf"(create|get|list|parse)_({'|'.join(DOMAINS)})(_(template|example|schema))?")

        left = {
            item
            for item in unowned - UC_ITEMS_OF_OTHER_AREAS
            if domain_item.fullmatch(item)
            or item == "set_feat_id"
            or any(item.startswith(f"specmgr://{domain}/") for domain in DOMAINS)
        }

        self.assertEqual(left, set())


class TestDomainPlans(_PlansCase):
    def test_every_domain_plan_has_the_required_steps_in_order(self) -> None:
        for domain in DOMAINS:
            steps = self.steps(domain)
            names = list(steps)
            for name, kind, item in REQUIRED_STEPS:
                with self.subTest(domain=domain, step=name):
                    self.assertIn(name, steps)
                    self.assertEqual(steps[name].kind, kind)
                    self.assertEqual(steps[name].item, item.format(d=domain) if item else None)
            with self.subTest(domain=domain, check="order"):
                required = [name for name, _, _ in REQUIRED_STEPS]
                self.assertEqual([name for name in names if name in required], required)

    def test_the_parse_failure_steps_call_get_before_list(self) -> None:
        # DEC 3982712a: the first list_feat can show a broken feature as healthy.
        for domain in DOMAINS:
            with self.subTest(domain):
                names = list(self.steps(domain))
                self.assertLess(names.index("broken-get"), names.index("broken-list"))

    def test_a_raising_step_expects_an_error_and_a_non_raising_step_does_not(self) -> None:
        for domain in DOMAINS:
            steps = self.steps(domain)
            for name in RAISING_STEPS:
                with self.subTest(domain=domain, step=name):
                    self.assertTrue(steps[name].expects_error)
                    self.assertIn("an error", steps[name].expected)
            for name in NON_RAISING_STEPS:
                with self.subTest(domain=domain, step=name):
                    self.assertIs(_operand(steps[name], "is_error"), False)
                    self.assertIn("it is the expected result", steps[name].expected)

    def test_every_step_checks_more_than_the_error_flag(self) -> None:
        for domain in DOMAINS:
            for step in self.plan_set.plan(domain).steps:
                with self.subTest(step.id):
                    self.assertGreaterEqual(len(step.expect), 2)

    def test_the_status_steps_follow_the_state_machine_of_the_domain(self) -> None:
        for domain in DOMAINS:
            with self.subTest(domain):
                steps = self.steps(domain)
                vocabulary = _ALLOWED_STATUSES_BY_TYPE[domain]
                transitions = _STATUS_TRANSITIONS_BY_TYPE[domain]
                start = _operand(steps["create"], "equals", "status")
                invalid, refused, allowed = (steps[f"status-{name}"] for name in ("invalid", "disallowed", "allowed"))

                self.assertNotIn(_operand(invalid, "equals", "status"), vocabulary)
                self.assertEqual(_operand(invalid, "equals", "allowed_values"), sorted(vocabulary))
                self.assertIs(_operand(invalid, "equals", "valid"), False)
                self.assertEqual(_operand(refused, "equals", "from_status"), start)
                self.assertIn(_operand(refused, "equals", "to_status"), vocabulary - transitions[start] - {start})
                self.assertEqual(_operand(refused, "equals", "allowed_values"), sorted(transitions[start]))
                self.assertIs(_operand(refused, "equals", "valid"), False)
                self.assertIn(_operand(allowed, "equals", "status"), transitions[start])

    def test_no_step_changes_or_deletes_a_seed_document(self) -> None:
        for domain in DOMAINS:
            for step in self.plan_set.plan(domain).steps:
                if step.item in MUTATION_TOOLS:
                    with self.subTest(step.id):
                        target = next(line for line in step.instruction.splitlines() if line.startswith("- id: "))
                        self.assertNotIn("seed.", target)
                if step.kind == "shell":
                    with self.subTest(step.id):
                        self.assertIn(BROKEN_IDS[domain], step.command)

    def test_the_parse_failure_steps_use_the_fixed_id_and_pin_one_error_text(self) -> None:
        for domain in DOMAINS:
            with self.subTest(domain):
                steps = self.steps(domain)
                names = ("get", "update", "edit", "set-status", "set-classification")
                texts = {_operand(steps[f"broken-{name}"], "equals", "error") for name in names}
                listed = next(item for item in steps["broken-list"].expect if item.operator == "any_of")

                self.assertEqual(len(texts), 1)
                self.assertEqual({item.value for item in listed.alternatives}, texts)
                self.assertEqual(_operand(steps["broken-list"], "equals", "error_count"), 1)
                for name in names:
                    self.assertEqual(_operand(steps[f"broken-{name}"], "equals", "id"), BROKEN_IDS[domain])
                self.assertIn(_fixture_path(domain).name, steps["broken-cp"].command + "/README.md")
                self.assertTrue(steps["broken-rm"].command.startswith("rm {{run."))

    def test_the_feat_plan_has_its_own_steps(self) -> None:
        steps = self.steps("feat")

        self.assertEqual(steps["set-id"].item, "set_feat_id")
        self.assertTrue(steps["create-existing-id"].expects_error)
        self.assertTrue(steps["get-old-id"].expects_error)
        self.assertEqual(steps["broken-rmdir"].kind, "shell")


class TestFixtures(unittest.TestCase):
    def test_each_domain_has_one_broken_document_with_its_fixed_id(self) -> None:
        for domain in DOMAINS:
            with self.subTest(domain):
                path = _fixture_path(domain)
                text = path.read_text(encoding="utf-8")
                front = text.split("---\n")[1]

                self.assertIn(f"\nid: {BROKEN_IDS[domain]}\n", front)
                self.assertIn(f"\ntype: {domain}\n", front)
                if domain == "feat":
                    self.assertEqual(path.parent.name, BROKEN_IDS[domain])
                else:
                    self.assertTrue(path.name.startswith(f"{domain}-{BROKEN_IDS[domain]}-"))

    def test_each_broken_document_fails_in_the_body_not_in_the_frontmatter(self) -> None:
        for domain in DOMAINS:
            with self.subTest(domain):
                text = _fixture_path(domain).read_text(encoding="utf-8")

                result = validate(domain, text, full=True)

                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                self.assertIn("of the normalized body", result.errors[0].message)
                self.assertTrue(result.errors[0].message.startswith(f"{domain} validate: "), result.errors[0].message)

    def test_the_fixed_ids_are_distinct(self) -> None:
        self.assertEqual(len(set(BROKEN_IDS.values())), len(DOMAINS))
        self.assertEqual(set(BROKEN_IDS), set(DOMAINS))

    def test_the_valid_requirement_parses_and_the_broken_one_does_not(self) -> None:
        valid = validate("req", (FIXTURES_SOURCE_DIR / "req-valid.md").read_text(encoding="utf-8"), full=True)
        broken = validate("req", (FIXTURES_SOURCE_DIR / "req-broken.md").read_text(encoding="utf-8"), full=True)

        self.assertTrue(valid.valid, valid.errors)
        self.assertFalse(broken.valid)
        self.assertIn("Level", broken.errors[0].message)

    def test_the_non_canonical_markdown_is_changed_by_the_formatter(self) -> None:
        text = (FIXTURES_SOURCE_DIR / "non-canonical.md").read_text(encoding="utf-8")

        changed, formatted = format_markdown_document(text)

        self.assertTrue(changed)
        self.assertNotEqual(formatted, text)

    def test_the_broken_plantuml_source_has_structure_findings(self) -> None:
        text = (FIXTURES_SOURCE_DIR / "broken.puml").read_text(encoding="utf-8")

        result = check_structure(text)

        self.assertFalse(result.ok)
        self.assertTrue(any("@enduml" in finding.message for finding in result.errors), result.errors)


class TestShippedPlansAgainstTheRealTranscripts(unittest.TestCase):
    """The shipped `seed`, `dec` and `feat` plans against trimmed transcripts of a real run of them."""

    def test_every_step_of_the_real_run_matches_and_passes(self) -> None:
        plan_set = plans.load_plan_set(PLANS_DIR)
        seed_values = json.loads((FIXTURES_DIR / "shipped-seed-ids.json").read_text(encoding="utf-8"))
        for area in ("seed", "dec", "feat"):
            with self.subTest(area=area):
                path = FIXTURES_DIR / f"shipped-{area}.ndjson"
                plan = plan_set.plan(area)
                spec = plans.build_calls(plan, None if area == "seed" else seed_values)[0]
                report = transcript.parse_agent_report(parse_result_event(path).result_text)

                result = transcript.match_steps(spec.name, spec.steps, transcript.read_calls(path), spec.server, report)

                self.assertEqual([step.status for step in result], [STATUS_MATCHED] * len(spec.steps))
                self.assertEqual([step.step_id for step in result if not step.check_ok], [])
                self.assertEqual([step.agent_result for step in result], ["PASS"] * len(spec.steps))

    def test_the_recorded_seed_ids_name_every_seed_document(self) -> None:
        plan_set = plans.load_plan_set(PLANS_DIR)
        seed_values = json.loads((FIXTURES_DIR / "shipped-seed-ids.json").read_text(encoding="utf-8"))

        for document in plan_set.seed.documents:
            with self.subTest(document.name):
                self.assertEqual(seed_values[f"seed.{document.name}.title"], document.title)
                self.assertIn(f"seed.{document.name}", seed_values)

    def test_an_expression_of_a_shipped_plan_is_never_only_the_error_flag(self) -> None:
        plan_set = plans.load_plan_set(PLANS_DIR)
        for area in ("seed", *DOMAINS):
            for step in plan_set.plan(area).steps:
                with self.subTest(step.id):
                    self.assertTrue(any(item.operator != expressions.OP_IS_ERROR for item in step.expect))
