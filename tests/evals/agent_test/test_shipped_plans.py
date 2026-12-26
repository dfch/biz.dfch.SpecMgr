# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The shipped plan files and fixtures of Tasks 230.100 and 230.110.

Everything here loads the real files of `evals/agent-test/plans/` with the
real loader; nothing starts Docker or an agent:

- the `seed` plan: two documents per whole-body domain, created in an order
  in which a cited document exists, and one `list_references` step per
  domain;
- the 15 domain plans: what each one owns against a recorded surface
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
import tempfile
import unittest
from pathlib import Path

from agent_test import expressions, plans, surface, transcript
from agent_test.config import FIXTURES_SOURCE_DIR, PLANS_DIR
from agent_test.driver import parse_result_event
from agent_test.transcript import STATUS_MATCHED
from agent_test.workspace import SHARD_DIGITS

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
    "svg": "baddc0de-0277-4000-8000-000000000015",
}

#: The file suffix of a document per domain (feat-275: `svg` is the one non-markdown domain).
SUFFIXES: dict[str, str] = {domain: ".svg" if domain == "svg" else ".md" for domain in WHOLE_BODY_DOMAINS}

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
    files = sorted(folder.glob(f"*{SUFFIXES[domain]}"))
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
    def test_seed_is_first_and_the_15_domains_follow_in_canonical_order(self) -> None:
        result = self.plan_set.areas

        self.assertEqual(result[: 1 + len(DOMAINS)], ("seed", *DOMAINS))
        self.assertEqual(len(DOMAINS), 15)

    def test_every_plan_runs_against_the_stdio_entry_only(self) -> None:
        for area in ("seed", *DOMAINS):
            with self.subTest(area):
                self.assertEqual(self.plan_set.plan(area).servers, ("specmgr",))


class TestSeedPlan(_PlansCase):
    def test_two_documents_per_domain_with_stable_names_and_distinct_titles(self) -> None:
        documents = self.plan_set.seed.documents

        self.assertEqual(len(documents), 2 * len(DOMAINS))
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
                heading = {"feat": f"# Feature: {document.title}", "svg": f"<title>{document.title}</title>"}.get(
                    document.type, f"# {document.title}"
                )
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

                if domain == "svg":
                    tools.add("adopt_svg")
                self.assertEqual(len(tools), 8 if domain in ("feat", "svg") else 7)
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

    def test_every_area_has_a_step_for_every_item_it_owns(self) -> None:
        # Coverage goes through the owner (Task 400.150): an owned item that only another area
        # exercises fails a real run, so every area, every kind, needs its own step for it.
        owned = 0
        for plan in self.plan_set.plans:
            exercised = {step.item for step in plan.steps}
            for kind, items in plan.owns.items():
                for item in items:
                    owned += 1
                    with self.subTest(area=plan.area, kind=kind, item=item):
                        self.assertIn(item, exercised)
        self.assertGreater(owned, 0)

    def test_every_domain_tool_and_resource_of_the_surface_has_an_owner(self) -> None:
        result = plans.check_ownership(self.plan_set, self.surface, enforce=False)
        unowned = set(result.unowned.get(surface.KIND_TOOL, [])) | set(result.unowned.get(surface.KIND_RESOURCE, []))
        domain_item = re.compile(rf"(create|get|list|parse)_({'|'.join(DOMAINS)})(_(template|example|schema))?")

        left = {
            item
            for item in unowned - UC_ITEMS_OF_OTHER_AREAS
            if domain_item.fullmatch(item)
            or item in ("set_feat_id", "adopt_svg")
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

    def test_every_fixture_path_is_in_the_english_shard_of_its_fixed_id(self) -> None:
        for domain in DOMAINS:
            if domain == "feat":
                continue
            with self.subTest(domain):
                steps = self.steps(domain)
                shard = BROKEN_IDS[domain][:2]
                target = f"{{{{run.docs_dir}}}}/{domain}/en/{shard}/{_fixture_path(domain).name}"
                texts = [
                    step.command or ""
                    for step in self.plan_set.plan(domain).steps
                    if step.id.split(".", 1)[1].startswith("broken-")
                ]
                texts.extend(
                    str(item.value)
                    for step in self.plan_set.plan(domain).steps
                    for item in step.expect
                    if item.path == "path" and BROKEN_IDS[domain] in str(item.value)
                )

                self.assertTrue(
                    steps["broken-cp"].command.startswith(f"mkdir -p {{{{run.docs_dir}}}}/{domain}/en/{shard} && cp "),
                    steps["broken-cp"].command,
                )
                self.assertTrue(steps["broken-cp"].command.endswith(f" {{{{run.docs_dir}}}}/{domain}/en/{shard}/"))
                self.assertEqual(steps["broken-rm"].command, f"rm {target}")
                self.assertIn(target, steps["broken-unchanged"].command)
                for text in texts:
                    for found in re.findall(r"\{\{run\.docs_dir\}\}/\S*?\.(?:md|svg)", text):
                        self.assertEqual(found, target)

    def test_the_created_document_path_is_checked_in_the_shard_of_its_id(self) -> None:
        for domain in DOMAINS:
            if domain == "feat":
                continue
            with self.subTest(domain):
                operand = next(
                    item.value for item in self.steps(domain)["delete"].expect if item.operator == expressions.OP_REGEX
                )

                self.assertTrue(
                    str(operand).startswith(f"^{{{{run.docs_dir}}}}/{domain}/en/([0-9a-f]{{2}})/\\1"), operand
                )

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
                    # the name `create_<d>` writes in the sharded layout of feat-245 (no type prefix)
                    self.assertTrue(path.name.startswith(f"{BROKEN_IDS[domain]}-"), path.name)

    def test_each_broken_document_fails_in_the_body_not_in_the_frontmatter(self) -> None:
        for domain in DOMAINS:
            with self.subTest(domain):
                text = _fixture_path(domain).read_text(encoding="utf-8")

                result = validate(domain, text, full=True)

                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                # svg (feat-275) names the line of the file; the markdown domains the line of the normalized body
                where = "(file line " if domain == "svg" else "of the normalized body"
                self.assertIn(where, result.errors[0].message)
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

    def _transcript_path(self, area: str) -> Path:
        """The recorded transcript of ``area``; for ``dec`` a copy whose ``version`` results are moved to ``1.1.0``.

        The recorded run predates the ``dec`` schema version bump of feat-326 Phase 170 (``1.0.0`` -> ``1.1.0``,
        REQ-016), after which the plan expects ``1.1.0`` from a fresh write; a run of today's SpecMgr returns that
        value. Only the eight ``"version":"1.0.0"`` values of the recorded tool results change; the file stays as
        recorded.
        """
        path = FIXTURES_DIR / f"shipped-{area}.ndjson"
        if area != "dec":
            return path
        text = path.read_text(encoding="utf-8")
        old, new = '\\"version\\":\\"1.0.0\\"', '\\"version\\":\\"1.1.0\\"'
        self.assertEqual(text.count(old), 8)
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        result = tmp / path.name
        result.write_text(text.replace(old, new), encoding="utf-8")
        return result

    def test_every_step_of_the_real_run_matches_and_passes(self) -> None:
        plan_set = plans.load_plan_set(PLANS_DIR)
        seed_values = json.loads((FIXTURES_DIR / "shipped-seed-ids.json").read_text(encoding="utf-8"))
        for area in ("seed", "dec", "feat"):
            with self.subTest(area=area):
                path = self._transcript_path(area)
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


#: The areas of Tasks 230.120 to 230.140, in run order after the 15 domains (`prompts` last).
CROSS_CUTTING_AREAS: tuple[str, ...] = (
    "i18n",
    "references-diagrams",
    "general",
    "similarity",
    "plantuml",
    "resources",
    "transports",
    "cli",
    "harness",
    "prompts",
)

#: The 14 language-aware domains (every whole-body domain except `feat`).
LANGUAGE_DOMAINS: tuple[str, ...] = tuple(domain for domain in DOMAINS if domain != "feat")

#: The tools that only read: the `transports` area may call nothing else.
READ_ONLY_TOOLS: frozenset[str] = frozenset({"get_dec", "list_req", "list_references", "validate"})

#: The single-word arguments of each prompt step (the declared arguments the slash command fills).
_WORD = re.compile(r"\S+")


def _argument(step: plans.Step, name: str) -> str:
    """Return the value of one `- name: value` line of a tool step's instruction."""
    line = next(line for line in step.instruction.splitlines() if line.startswith(f"- {name}: "))
    result = line.split(": ", 1)[1]
    return result


class TestCrossCuttingIndex(_PlansCase):
    def test_the_cross_cutting_areas_follow_the_domains_and_prompts_is_last(self) -> None:
        self.assertEqual(self.plan_set.areas, ("seed", *DOMAINS, *CROSS_CUTTING_AREAS))
        self.assertEqual(self.plan_set.areas[-1], "prompts")

    def test_only_transports_runs_against_the_network_entries(self) -> None:
        for area in CROSS_CUTTING_AREAS:
            with self.subTest(area):
                expected = ("specmgr-sse", "specmgr-http") if area == "transports" else ("specmgr",)
                self.assertEqual(self.plan_set.plan(area).servers, expected)


class TestFullOwnership(_PlansCase):
    def test_the_shipped_plans_own_every_recorded_item_exactly_once_with_ownership_enforced(self) -> None:
        result = plans.check_ownership(self.plan_set, self.surface, enforce=True)
        owners = self.plan_set.owners()
        registered = (
            {(surface.KIND_TOOL, item) for item in self.surface.tools}
            | {(surface.KIND_RESOURCE, item) for item in self.surface.resources}
            | {(surface.KIND_RESOURCE_TEMPLATE, item) for item in self.surface.resource_templates}
            | {(surface.KIND_PROMPT, prompt.name) for prompt in self.surface.prompts}
            | {(surface.KIND_CLI, item) for item in self.surface.cli_commands}
        )

        self.assertEqual(result.problems, [])
        self.assertEqual({kind: items for kind, items in result.unowned.items() if items}, {})
        self.assertEqual(set(owners), registered)
        self.assertEqual(len(registered), 230)

    def test_each_cross_cutting_area_owns_what_the_design_notes_assign_to_it(self) -> None:
        owners = self.plan_set.owners()
        by_area: dict[str, set[str]] = {}
        for (_, item), area in owners.items():
            by_area.setdefault(area, set()).add(item)
        expected = {
            "i18n": {"list_languages", "check_translation_drift"},
            "references-diagrams": {
                "list_references",
                "get_reference_diagram",
                "get_reference_diagram_all",
                "get_uc_diagram",
                "get_uc_sequence_skeleton",
                "get_use_case_package_diagram",
            },
            "general": {*GENERIC_TOOLS, "mdformat"},
            "similarity": {"find_related", "find_similar_text"},
            "plantuml": {
                "validate_plantuml",
                "plantuml_encode",
                "get_uc_plantuml_template",
                "get_uc_plantuml_example",
                "specmgr://uc/plantuml",
                "specmgr://uc/plantuml-template",
                "specmgr://uc/plantuml-example",
            },
            "harness": {"specmgr://harness-bundle"},
            "cli": set(self.surface.cli_commands),
            "prompts": {prompt.name for prompt in self.surface.prompts},
        }
        for area, items in expected.items():
            with self.subTest(area):
                self.assertEqual(by_area.get(area, set()), items)
        with self.subTest("resources"):
            others = {
                "specmgr://harness-bundle",
                *(item for item in expected["plantuml"] if item.startswith("specmgr://")),
            }
            cross_cutting = {
                uri for uri in self.surface.resources if not any(uri.startswith(f"specmgr://{d}/") for d in DOMAINS)
            }
            self.assertEqual(by_area["resources"], (cross_cutting - others) | set(self.surface.resource_templates))
        with self.subTest("transports"):
            self.assertNotIn("transports", by_area)

    def test_every_item_a_cross_cutting_area_owns_is_exercised_by_its_own_plan(self) -> None:
        for area in CROSS_CUTTING_AREAS:
            plan = self.plan_set.plan(area)
            exercised = {step.item for step in plan.steps}
            for kind, items in plan.owns.items():
                for item in items:
                    with self.subTest(area=area, kind=kind, item=item):
                        self.assertIn(item, exercised)

    def test_every_step_of_a_cross_cutting_area_checks_more_than_the_error_flag(self) -> None:
        for area in CROSS_CUTTING_AREAS:
            for step in self.plan_set.plan(area).steps:
                with self.subTest(step.id):
                    self.assertTrue(any(item.operator != expressions.OP_IS_ERROR for item in step.expect))


class TestI18nPlan(_PlansCase):
    def test_each_language_aware_domain_gets_a_variant_that_is_read_listed_and_deleted(self) -> None:
        steps = self.steps("i18n")
        for domain in LANGUAGE_DOMAINS:
            with self.subTest(domain):
                create, get, listed, english, deleted = (
                    steps[f"{name}-{domain}"] for name in ("create", "get", "list-de", "list-en", "delete")
                )
                self.assertEqual(create.item, f"create_{domain}")
                self.assertEqual(_argument(create, "language"), '"de"')
                self.assertEqual(_argument(create, "id"), f'"{{{{seed.{domain}_main}}}}"')
                self.assertEqual(_operand(create, "equals", "id"), f"{{{{seed.{domain}_main}}}}")
                self.assertEqual((get.item, _argument(get, "language")), (f"get_{domain}", '"de"'))
                self.assertEqual((listed.item, _argument(listed, "language")), (f"list_{domain}", '"de"'))
                self.assertEqual(_operand(listed, "equals", "total"), 1)
                self.assertEqual(english.item, f"list_{domain}")
                self.assertEqual(_operand(english, "equals", "total"), 2)
                self.assertEqual((deleted.item, _argument(deleted, "language")), ("delete", '"de"'))

    def test_the_variants_use_the_shipped_german_heading_table(self) -> None:
        table = json.loads(
            (Path(__file__).resolve().parents[3] / "src/biz/dfch/specmgr/general/data/headings/de.json").read_text(
                encoding="utf-8"
            )
        )
        steps = self.steps("i18n")
        for domain in LANGUAGE_DOMAINS:
            with self.subTest(domain):
                if domain == "svg":
                    # an svg image has no headings: only its root title is German
                    self.assertIn("<title>Kontextdiagramm des Partnerportals</title>", steps["create-svg"].instruction)
                    continue
                headings = re.findall(r"^#{2,6} (.+)$", steps[f"create-{domain}"].instruction, re.MULTILINE)
                translated = [heading for heading in headings if heading in table]
                self.assertGreaterEqual(len(translated), 1)
                self.assertNotIn("Updates", headings)

    def test_the_language_tools_drift_cases_a_mutation_with_language_and_the_feat_rejection(self) -> None:
        steps = self.steps("i18n")

        self.assertIs(_operand(steps["drift-clean"], "equals", "in_sync"), True)
        self.assertIs(_operand(steps["drift-missing"], "equals", "in_sync"), False)
        self.assertEqual(_operand(steps["languages"], "equals", "languages"), ["en", "de"])
        self.assertEqual(_operand(steps["languages-after"], "equals", "languages"), ["en"])
        for name in ("edit-de", "update-de", "status-de", "classification-de"):
            with self.subTest(name):
                self.assertEqual(_argument(steps[name], "language"), '"de"')
                self.assertIn(steps[name].item, MUTATION_TOOLS)
        for name in ("feat-languages", "feat-drift", "feat-status"):
            with self.subTest(name):
                self.assertTrue(steps[name].expects_error)
                self.assertIn("feat documents are always English", _operand(steps[name], "contains"))
        self.assertEqual(steps["no-variant-left"].kind, "shell")

    def test_every_variant_path_names_the_shard_of_its_seed_document(self) -> None:
        # review finding G1: two checks per language-aware domain (the listed path and the deleted path)
        steps = self.steps("i18n")
        for domain in LANGUAGE_DOMAINS:
            with self.subTest(domain):
                shard = f"{{{{seed.{domain}_main.shard}}}}"
                listed = _operand(steps[f"list-de-{domain}"], expressions.OP_CONTAINS, "results.0.path")
                deleted = _operand(steps[f"delete-{domain}"], expressions.OP_REGEX, "")

                self.assertEqual(listed, f"{{{{run.docs_dir}}}}/{domain}/de/{shard}/{{{{seed.{domain}_main}}}}-")
                self.assertTrue(
                    deleted.startswith(f"^{{{{run.docs_dir}}}}/{domain}/de/{shard}/{{{{seed.{domain}_main}}}}-"),
                    deleted,
                )
                self.assertTrue(deleted.endswith(f"\\{SUFFIXES[domain]}$"), deleted)
        texts = "\n".join(str(item.value) for step in steps.values() for item in step.expect)

        def contained(step: plans.Step) -> str:
            return " ".join(str(item.value) for item in step.expect if item.operator == expressions.OP_CONTAINS)

        # plus the variant path of `languages` and the existing-variant error of `create-existing` (both dec)
        self.assertIn(
            "{{run.docs_dir}}/dec/de/{{seed.dec_main.shard}}/{{seed.dec_main}}-", contained(steps["languages"])
        )
        self.assertIn(
            "{{run.docs_dir}}/dec/de/{{seed.dec_main.shard}}/{{seed.dec_main}}-", contained(steps["create-existing"])
        )
        # plus the French round trip (Task 400.170): its listed and its deleted path
        self.assertEqual(texts.count(".shard}}"), 2 * len(LANGUAGE_DOMAINS) + 2 + 2)

    def test_one_french_round_trip_that_is_deleted_again(self) -> None:
        # Task 400.170: create, get, list and delete of one French variant, with the shipped French table
        table = json.loads(
            (Path(__file__).resolve().parents[3] / "src/biz/dfch/specmgr/general/data/headings/fr.json").read_text(
                encoding="utf-8"
            )
        )
        steps = self.steps("i18n")
        names = ("create-fr-gol", "get-fr-gol", "list-fr-gol", "delete-fr-gol")
        create, get, listed, deleted = (steps[name] for name in names)
        order = list(steps)

        self.assertEqual([order.index(name) for name in names], sorted(order.index(name) for name in names))
        self.assertGreater(order.index("delete-fr-gol"), order.index("delete-svg"))
        self.assertLess(order.index("delete-fr-gol"), order.index("no-variant-left"))
        self.assertEqual(
            [(step.item, _argument(step, "language")) for step in (create, get, listed, deleted)],
            [("create_gol", '"fr"'), ("get_gol", '"fr"'), ("list_gol", '"fr"'), ("delete", '"fr"')],
        )
        self.assertEqual(_argument(create, "id"), '"{{seed.gol_main}}"')
        headings = re.findall(r"^#{2,6} (.+)$", create.instruction, re.MULTILINE)
        self.assertGreaterEqual(
            len([heading for heading in headings if heading in table and heading != table[heading]]), 2
        )
        self.assertEqual(_operand(get, "equals", "body.priority.text"), "Priority")
        self.assertEqual(_operand(listed, "equals", "total"), 1)
        self.assertIn("gol/fr/", _operand(deleted, expressions.OP_REGEX, ""))
        self.assertIn("fr", steps["no-variant-left"].command or "")

    def test_no_i18n_step_changes_an_english_seed_document(self) -> None:
        for step in self.plan_set.plan("i18n").steps:
            if step.item in MUTATION_TOOLS:
                with self.subTest(step.id):
                    self.assertIn("- language: ", step.instruction)


class TestReferencesDiagramsPlan(_PlansCase):
    def test_the_diagram_cases_and_the_broken_fixture_are_covered(self) -> None:
        steps = self.steps("references-diagrams")

        def contained(name: str) -> str:
            return " ".join(str(item.value) for item in steps[name].expect if item.operator == expressions.OP_CONTAINS)

        self.assertEqual(contained("diagram-cycle").count("-[#red]->"), 2)
        self.assertIn("<<UNRESOLVED>>", contained("diagram-unresolved"))
        self.assertEqual(_argument(steps["diagram-reverse"], "reverse"), "true")
        self.assertEqual(_argument(steps["diagram-no-feat"], "include_feat"), "false")
        self.assertTrue(steps["diagram-wrong-depth"].expects_error)
        self.assertEqual(_operand(steps["broken-uc-diagram"], "equals", "id"), BROKEN_IDS["uc"])
        self.assertEqual(_operand(steps["broken-reference-diagram"], "equals", "id"), BROKEN_IDS["uc"])
        self.assertIn(BROKEN_IDS["uc"], steps["broken-cp"].command)
        self.assertTrue(steps["broken-rm"].command.startswith("rm {{run."))
        self.assertEqual(_operand(steps["broken-list-after"], "equals", "total"), 2)

    def test_every_fixture_path_is_in_the_english_shard_of_the_broken_use_case(self) -> None:
        # review finding G1: the sharded paths of feat-245 (Task 270.110)
        steps = self.steps("references-diagrams")
        name = _fixture_path("uc").name
        target = f"{{{{run.docs_dir}}}}/uc/en/ba/{name}"
        paths = [str(item.value) for step in steps.values() for item in step.expect if item.path == "path"]

        self.assertEqual(
            steps["broken-cp"].command,
            f"mkdir -p {{{{run.docs_dir}}}}/uc/en/ba && cp {{{{run.fixtures}}}}/parse-failure/uc/{name} "
            "{{run.docs_dir}}/uc/en/ba/",
        )
        self.assertEqual(steps["broken-rm"].command, f"rm {target}")
        self.assertGreaterEqual(len(paths), 3)
        self.assertEqual(set(paths), {target})


class TestGeneralPlan(_PlansCase):
    def test_the_generic_tools_work_on_an_own_document_that_is_deleted_again(self) -> None:
        steps = self.steps("general")
        for step in steps.values():
            if step.item in MUTATION_TOOLS:
                with self.subTest(step.id):
                    self.assertNotIn("seed.", _argument(step, "id"))
        self.assertEqual(steps["create"].item, "create_txt")
        self.assertEqual(steps["delete"].item, "delete")
        self.assertEqual(_operand(steps["list-after"], "equals", "total"), 2)
        self.assertIs(_operand(steps["update-whole-body"], "is_null", "snippet"), True)
        self.assertIs(_operand(steps["mdformat-changed"], "equals", ""), True)
        self.assertIs(_operand(steps["mdformat-unchanged"], "equals", ""), False)
        self.assertTrue(steps["format-rm"].command.startswith("rm {{run.dir}}/"))

    def test_the_deleted_document_path_is_checked_in_the_shard_of_its_id(self) -> None:
        # review finding G1: the created-document regex of Task 270.140
        operand = _operand(self.steps("general")["delete"], expressions.OP_REGEX, "")

        self.assertEqual(
            operand, "^{{run.docs_dir}}/txt/en/([0-9a-f]{2})/\\1[0-9a-f-]{34}-agent-test-general-notes\\.md$"
        )


class TestSimilarityPlan(_PlansCase):
    def test_an_unavailable_result_fails_every_step_and_the_hit_steps_name_a_top_hit(self) -> None:
        steps = self.plan_set.plan("similarity").steps
        hits = 0
        for step in steps:
            if step.expects_error:
                continue
            with self.subTest(step.id):
                self.assertIs(_operand(step, "exists", "available"), False)
                if step.id != "similarity.similar-min-score":
                    hits += 1
                    self.assertGreaterEqual(_operand(step, "min_length", ""), 1)
                    self.assertTrue(_operand(step, "equals", "0.id"))
        self.assertGreaterEqual(hits, 6)
        self.assertEqual({step.item for step in steps}, {"find_related", "find_similar_text"})


class TestPlantumlPlan(_PlansCase):
    def test_the_valid_diagram_needs_the_real_backend_and_its_encoding_matches_the_cli_area(self) -> None:
        steps = self.steps("plantuml")
        cli = self.steps("cli")
        text = (FIXTURES_SOURCE_DIR / "valid.puml").read_text(encoding="utf-8")

        self.assertEqual(_operand(steps["validate-valid"], "equals", "checked_by"), "url")
        self.assertEqual(_operand(steps["validate-valid"], "equals", "source_state"), "ok")
        self.assertEqual(_operand(steps["validate-backend-invalid"], "equals", "checked_by"), "url")
        self.assertIs(_operand(steps["validate-backend-invalid"], "equals", "valid"), False)
        self.assertTrue(check_structure(text).ok)
        self.assertIn(text.rstrip("\n"), steps["encode"].instruction)
        encoding = _operand(steps["encode"], "equals", "")
        self.assertIn("{{run.fixtures}}/valid.puml", cli["plantuml-encode"].command)
        self.assertEqual(_operand(cli["plantuml-encode"], "regex"), f"^{encoding}\\s*$")


class TestResourcesPlan(_PlansCase):
    def test_the_config_puts_every_base_directory_inside_the_run_directory(self) -> None:
        step = self.steps("resources")["config"]
        for domain in DOMAINS:
            with self.subTest(domain):
                base = _operand(step, "equals", f"domains.{domain}.base_dir")
                # review finding G1: the English base directory of feat-245, not only the prefix
                expected = "{{run.feat_dir}}" if domain == "feat" else f"{{{{run.docs_dir}}}}/{domain}/en"
                self.assertEqual(base, expected)
        self.assertEqual(_operand(step, "length", "domains"), len(DOMAINS))
        self.assertEqual(_operand(step, "equals", "plantuml.selected"), "url")
        self.assertIs(_operand(step, "equals", "similarity.disabled"), False)

    def test_the_template_is_read_with_concrete_uris(self) -> None:
        steps = [
            step for step in self.plan_set.plan("resources").steps if step.item == "specmgr://i18n/headings/{language}"
        ]

        self.assertEqual(
            [step.uri for step in steps],
            [f"specmgr://i18n/headings/{lang}" for lang in ("de", "fr", "en", "zz", "DE")],
        )
        self.assertEqual([step.expects_error for step in steps], [False, False, True, True, True])

    def test_the_french_table_step_checks_mapped_headings_of_the_shipped_table(self) -> None:
        # Task 400.170: two or three headings of the shipped French table
        table = json.loads(
            (Path(__file__).resolve().parents[3] / "src/biz/dfch/specmgr/general/data/headings/fr.json").read_text(
                encoding="utf-8"
            )
        )
        step = self.steps("resources")["headings-fr"]
        checked = {item.path: item.value for item in step.expect if item.operator == expressions.OP_EQUALS}

        self.assertGreaterEqual(len(checked), 2)
        for heading, canonical in checked.items():
            with self.subTest(heading):
                self.assertEqual(table[heading], canonical)


class TestTransportsPlan(_PlansCase):
    def test_transports_owns_nothing_and_only_reads(self) -> None:
        plan = self.plan_set.plan("transports")

        self.assertEqual({kind: items for kind, items in plan.owns.items() if items}, {})
        self.assertEqual({step.kind for step in plan.steps}, {"tool", "resource"})
        self.assertLessEqual({step.item for step in plan.steps if step.kind == "tool"}, READ_ONLY_TOOLS)
        self.assertTrue(any(step.expects_error for step in plan.steps))

    def test_one_call_per_network_entry(self) -> None:
        seed_values = json.loads((FIXTURES_DIR / "shipped-seed-ids.json").read_text(encoding="utf-8"))
        calls = plans.build_calls(self.plan_set.plan("transports"), seed_values)

        self.assertEqual(
            [(call.name, call.server) for call in calls],
            [
                ("transports.specmgr-sse", "specmgr-sse"),
                ("transports.specmgr-http", "specmgr-http"),
            ],
        )


class TestCliPlan(_PlansCase):
    def test_every_cli_command_runs_in_the_cli_checkout_with_outputs_under_the_run_directory(self) -> None:
        steps = [step for step in self.plan_set.plan("cli").steps if step.kind == "cli"]

        self.assertEqual({step.item for step in steps}, set(self.surface.cli_commands))
        for step in steps:
            with self.subTest(step.id):
                self.assertIn("uv run --frozen --directory {{run.cli_checkout}} specmgr ", step.command)
                self.assertNotIn("{{run.checkout}}", step.command)
                self.assertTrue(plans.runs_cli_item(step.command, step.item))
                self.assertTrue(any(item.operator == expressions.OP_EXIT_CODE for item in step.expect))
                for out in re.findall(r"--out (\S+)", step.command):
                    self.assertTrue(out.startswith("{{run.diagrams}}/"), out)

    def test_the_documented_expected_results(self) -> None:
        steps = self.steps("cli")

        self.assertEqual(_operand(steps["coverage-badge"], "exit_code"), 1)
        self.assertEqual(_operand(steps["lint-path-broken"], "exit_code"), 1)
        contained = [
            item.value for item in steps["lint-path-broken"].expect if item.operator == expressions.OP_CONTAINS
        ]
        self.assertIn(f"repair via: /repair tsk {BROKEN_IDS['tsk']}", contained)
        self.assertEqual(_operand(steps["lint-unrecognized"], "exit_code"), 2)
        self.assertIn("--check", steps["diagram-uc-check"].command)
        self.assertIn("--check", steps["diagram-refs-check"].command)
        self.assertIn("--dry-run", steps["mdformat-dry-run"].command)
        for name in ("docs-status", "mcp-docs-status", "schema-status", "harness-bundle-status", "final-status"):
            with self.subTest(name):
                self.assertEqual(steps[name].command, "git -C {{run.cli_checkout}} status --porcelain")
        self.assertIn("timeout", steps["mcp"].command)
        self.assertIn("initialize", steps["mcp"].command)


class TestHarnessPlan(_PlansCase):
    def test_the_bundle_is_installed_into_the_given_setup_root(self) -> None:
        steps = self.steps("harness")
        bundle = json.loads(
            (
                Path(__file__).resolve().parents[3] / "src/biz/dfch/specmgr/general/data/general_harness_bundle.json"
            ).read_text(encoding="utf-8")
        )

        self.assertEqual(steps["bundle-install"].item, "specmgr://harness-bundle")
        self.assertIn("{{run.harness_setup}}", steps["bundle-install"].instruction)
        self.assertIn("there is nobody to ask", steps["bundle-install"].instruction)
        listed = _operand(steps["installed-files"], "regex")
        for entry in bundle["files"]:
            with self.subTest(entry["path"]):
                self.assertIn(re.escape(f"./{entry['path']}"), listed)


class TestPromptsRepairPlan(_PlansCase):
    def test_the_repair_step_copies_the_fixture_into_the_english_shard_of_its_id(self) -> None:
        # review finding G1: the server sees the copied fixture only in the sharded layout (Task 270.120)
        step = self.steps("prompts")["repair"]
        identifier = "baddc0de-0277-4000-8000-0000000000f1"
        target = "{{run.docs_dir}}/req/en/ba/baddc0de-0277-4000-8000-0000000000f1-broken-requirement-fixture.md"

        self.assertTrue(step.arguments.startswith(f"req {identifier} "), step.arguments[:60])
        self.assertIn(
            f"mkdir -p {{{{run.docs_dir}}}}/req/en/ba && cp {{{{run.fixtures}}}}/req-broken.md {target}", step.arguments
        )
        self.assertEqual(identifier[:SHARD_DIGITS], "ba")


class TestPromptsPlan(_PlansCase):
    def test_every_prompt_step_requires_registered_tool_calls_in_its_transcript(self) -> None:
        # review finding G2: the outcome is the RESULT: line and the transcript, never the line alone (REQ-007)
        for step in self.plan_set.plan("prompts").steps:
            with self.subTest(step.id):
                self.assertTrue(step.transcript, "the step has no transcript requirement")
                for requirement in step.transcript:
                    self.assertLessEqual(set(requirement.tools), set(self.surface.tools))

    def test_every_step_with_an_id_result_ties_a_tool_result_to_that_id(self) -> None:
        for step in self.plan_set.plan("prompts").steps:
            if step.item in ("generate_uc_sequence_diagram", "refine_feat", "review_feat"):
                continue  # the result is a path, or the only call is a raw read without the id
            with self.subTest(step.id):
                operands = [
                    str(expression.value)
                    for requirement in step.transcript
                    for top in requirement.expect
                    for expression in (top, *top.alternatives)
                ]
                self.assertTrue(any("{{result.id}}" in operand for operand in operands), operands)

    def test_one_step_per_registered_prompt_with_its_declared_arguments_as_single_words(self) -> None:
        plan = self.plan_set.plan("prompts")
        declared = {prompt.name: prompt for prompt in self.surface.prompts}

        self.assertTrue(plan.is_prompt_plan)
        self.assertEqual(sorted(step.item for step in plan.steps), sorted(declared))
        for step in plan.steps:
            with self.subTest(step.id):
                words = _WORD.findall(step.arguments or "")
                self.assertGreaterEqual(len(words), len(declared[step.item].required) + 1)
                self.assertNotIn('"', " ".join(words[: len(declared[step.item].arguments)]))
                self.assertIn("RESULT: ", step.arguments)
                self.assertTrue(
                    any(item.operator == expressions.OP_REGEX and "RESULT: " in str(item.value) for item in step.expect)
                )

    def test_every_document_a_prompt_creates_is_deleted_by_a_later_prompt_step(self) -> None:
        steps = self.steps("prompts")
        order = list(steps)
        for name in order:
            if name.startswith("create_") and name != "create_feat":
                domain = {"create_task": "tsk", "create_risk": "rsk"}.get(name, name.removeprefix("create_"))
                update = {"tsk": "update_task", "rsk": "update_risk"}.get(domain, f"update_{domain}")
                with self.subTest(name):
                    self.assertLess(order.index(name), order.index(update))
                    self.assertIn(f"delete it with the tool delete (type {domain}", steps[update].arguments)
        self.assertIn("delete the feature with the tool delete", steps["compact_history"].arguments)
        self.assertIn("delete the repaired requirement", steps["repair"].arguments)
        self.assertIn("delete the variant", steps["translate_artifact"].arguments)

    def test_the_code_oriented_prompts_work_on_the_dedicated_feature_and_the_scratch_repository(self) -> None:
        steps = self.steps("prompts")
        for name in ("implement_feat", "review_feat", "refine_feat"):
            with self.subTest(name):
                self.assertTrue(steps[name].arguments.startswith("feat-0-agent-prompt-greeting "))
                self.assertIn("{{run.agent_cwd}}", steps[name].arguments)
        self.assertTrue(steps["implement_task"].arguments.startswith("by-title "))
        for step in self.plan_set.plan("prompts").steps:
            with self.subTest(step.id):
                self.assertNotIn(
                    "{{seed.", (step.arguments or "").split(" ", 1)[0] if step.item.startswith("update") else ""
                )


class TestNewFixtures(unittest.TestCase):
    def test_the_valid_plantuml_source_passes_the_structure_check(self) -> None:
        result = check_structure((FIXTURES_SOURCE_DIR / "valid.puml").read_text(encoding="utf-8"))

        self.assertTrue(result.ok, result.errors)

    def test_every_fixture_a_cross_cutting_step_names_exists(self) -> None:
        plan_set = plans.load_plan_set(PLANS_DIR)
        named = set()
        for area in CROSS_CUTTING_AREAS:
            for step in plan_set.plan(area).steps:
                text = " ".join(filter(None, (step.instruction, step.command, step.arguments)))
                named.update(re.findall(r"\{\{run\.fixtures\}\}/(\S+?\.(?:md|puml))", text))

        self.assertGreaterEqual(len(named), 6)
        for name in sorted(named):
            with self.subTest(name):
                self.assertTrue((FIXTURES_SOURCE_DIR / name).is_file())

    def test_the_failed_prompt_transcript_fixture_exists(self) -> None:
        self.assertTrue((FIXTURES_DIR / "real-prompt-failed.ndjson").is_file())
