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

"""The coverage check (Task 220.120, REQ-003, ACC-003, ACC-011).

Every registered item of the discovered surface must be exercised by the
scripted pass. What counts, per kind:

- a tool: an MCP tool call with its bare name (the server prefix
  stripped) in a transcript of the scripted pass;
- a resource: a `ReadMcpResourceTool` read of its URI;
- a resource template: a read of a URI that matches the template and is
  not a registered resource itself;
- a prompt: the slash-command invocation the runner sent, when that
  call's result event has `is_error` false;
- a CLI command: a `cli` step of that command that was matched to a Bash
  call whose output ends with `EXIT=<n>`.

Built-in tools never count, and the runner's own reads never count: the
coverage is taken from the agent's transcripts and from the calls the
runner sent, nothing else.

Coverage goes through the owner (Task 400.150): an owned item counts as
covered only when its owning area exercised it. An item that only other
areas exercised is `missing`, and `coverage.json` names those areas
(`exercised_only_by`); an item without an owner counts when any area
exercised it.

Without `--area` the scope is the whole surface. With `--area` the scope
is the items that area owns. An item in the scope that was not exercised
is `missing`; the check fails when a missing item has an owner, and,
while the ownership is enforced, also when it has none.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .driver import AgentResult
from .plans import STEP_CLI, CallSpec, PlanSet
from .surface import (
    ITEM_KINDS,
    KIND_CLI,
    KIND_PROMPT,
    KIND_RESOURCE,
    KIND_RESOURCE_TEMPLATE,
    KIND_TOOL,
    Surface,
    matching_template,
)
from .transcript import CALL_MCP, CALL_RESOURCE, STATUS_MATCHED, StepResult, ToolCall

#: The scope name of a run without `--area`.
SCOPE_ALL: str = "all"


@dataclass(frozen=True)
class Exercise:
    """One place an item was exercised.

    Attributes:
        call: The agent call (the transcript is `<call>.ndjson`).
        area: The area of the call.
        server: The MCP server entry that was used.
        step: The step the exercising call was matched to, or None for a
            call outside the steps.
    """

    call: str
    area: str
    server: str | None
    step: str | None

    def to_json(self) -> dict[str, object]:
        """Return the exercise as a JSON object."""
        result: dict[str, object] = {"call": self.call, "area": self.area, "server": self.server, "step": self.step}
        return result


@dataclass(frozen=True)
class CallEvidence:
    """What one agent call of the scripted pass left behind.

    Attributes:
        spec: The call.
        calls: The tool calls of its transcript.
        steps: Its matched step results.
        agent_result: Its parsed result event, or None when it produced none.
    """

    spec: CallSpec
    calls: tuple[ToolCall, ...] = ()
    steps: tuple[StepResult, ...] = ()
    agent_result: AgentResult | None = None


@dataclass(frozen=True)
class ItemCoverage:
    """The coverage of one registered item.

    Attributes:
        kind: The surface kind.
        item: The item name.
        owner: The owning area, or None when no plan owns the item.
        exercised: Where the item was exercised (empty when missing).
    """

    kind: str
    item: str
    owner: str | None
    exercised: tuple[Exercise, ...] = ()

    @property
    def covered(self) -> bool:
        """Return True when the owning area exercised the item (Task 400.150).

        An item without an owner counts when any area exercised it.
        """
        result = any(self.owner is None or entry.area == self.owner for entry in self.exercised)
        return result

    @property
    def other_areas(self) -> tuple[str, ...]:
        """Return the areas other than the owner that exercised the item, in order."""
        result = tuple(
            dict.fromkeys(entry.area for entry in self.exercised if self.owner is not None and entry.area != self.owner)
        )
        return result


@dataclass(frozen=True)
class CoverageResult:
    """The outcome of the coverage check.

    Attributes:
        scope: `SCOPE_ALL`, or the area of `--area`.
        enforce_ownership: The value of the ownership setting of the run.
        registered: The number of registered items per kind.
        items: The items in the scope, in surface order.
        areas_run: The areas whose calls were read.
    """

    scope: str
    enforce_ownership: bool
    registered: dict[str, int]
    items: tuple[ItemCoverage, ...]
    areas_run: tuple[str, ...] = field(default_factory=tuple)

    def covered(self, kind: str | None = None) -> list[ItemCoverage]:
        """Return the covered items (of one kind)."""
        result = [item for item in self.items if item.covered and kind in (None, item.kind)]
        return result

    def missing(self, kind: str | None = None) -> list[ItemCoverage]:
        """Return the items of the scope that are not covered (of one kind).

        Not covered: not exercised at all, or, for an owned item, exercised
        only outside its owning area (Task 400.150).
        """
        result = [item for item in self.items if not item.covered and kind in (None, item.kind)]
        return result

    def failing(self) -> list[ItemCoverage]:
        """Return the missing items that fail the check."""
        result = [item for item in self.missing() if item.owner is not None or self.enforce_ownership]
        return result

    @property
    def ok(self) -> bool:
        """Return True when no missing item fails the check."""
        result = not self.failing()
        return result

    def to_json(self) -> dict[str, object]:
        """Return the result as a JSON document (`coverage.json`)."""
        kinds: dict[str, object] = {}
        for kind in ITEM_KINDS:
            in_scope = [item for item in self.items if item.kind == kind]
            kinds[kind] = {
                "registered": self.registered.get(kind, 0),
                "in_scope": len(in_scope),
                "covered": [
                    {"item": item.item, "owner": item.owner, "by": [entry.to_json() for entry in item.exercised]}
                    for item in in_scope
                    if item.covered
                ],
                "missing": [
                    {"item": item.item, "owner": item.owner, "exercised_only_by": list(item.other_areas)}
                    for item in in_scope
                    if not item.covered
                ],
            }
        result: dict[str, object] = {
            "ok": self.ok,
            "scope": self.scope,
            "enforce_ownership": self.enforce_ownership,
            "areas_run": list(self.areas_run),
            "counts": {
                "in_scope": len(self.items),
                "covered": len(self.covered()),
                "missing": len(self.missing()),
                "failing": len(self.failing()),
            },
            "failing": [
                {"kind": item.kind, "item": item.item, "owner": item.owner, "exercised_only_by": list(item.other_areas)}
                for item in self.failing()
            ],
            "kinds": kinds,
        }
        return result


def _collect(evidence: list[CallEvidence], surface: Surface) -> dict[tuple[str, str], list[Exercise]]:
    """Return where each item was exercised, per `(kind, item)`."""
    result: dict[tuple[str, str], list[Exercise]] = {}

    def add(kind: str, item: str, entry: Exercise) -> None:
        result.setdefault((kind, item), []).append(entry)

    for call in evidence:
        spec = call.spec
        step_of_call = {step.call_index: step for step in call.steps if step.call_index is not None}
        for made in call.calls:
            matched = step_of_call.get(made.index)
            entry = Exercise(spec.name, spec.area, made.server, matched.step_id if matched is not None else None)
            if made.kind == CALL_MCP and made.tool is not None:
                add(KIND_TOOL, made.tool, entry)
            elif made.kind == CALL_RESOURCE and made.uri is not None:
                template = matching_template(made.uri, surface)
                if template is not None:
                    add(KIND_RESOURCE_TEMPLATE, template, entry)
                else:
                    add(KIND_RESOURCE, made.uri, entry)
        for step in call.steps:
            if step.kind == STEP_CLI and step.status == STATUS_MATCHED and step.item is not None:
                if step.actual is not None and step.actual.exit_code is not None:
                    add(KIND_CLI, step.item, Exercise(spec.name, spec.area, None, step.step_id))
        if spec.prompt_item is not None and call.agent_result is not None and not call.agent_result.is_error:
            add(KIND_PROMPT, spec.prompt_item, Exercise(spec.name, spec.area, spec.server, spec.steps[0].id))
    return result


def compute_coverage(
    surface: Surface,
    plan_set: PlanSet,
    evidence: list[CallEvidence],
    *,
    area: str | None = None,
    enforce_ownership: bool = True,
) -> CoverageResult:
    """Compute the coverage of the scripted pass.

    Args:
        surface: The discovered surface.
        plan_set: The plans (for the owners).
        evidence: What each agent call of the scripted pass left behind.
        area: The area of `--area`, or None for the whole surface.
        enforce_ownership: The ownership setting of the run.

    Returns:
        The coverage result; `ok` is the verdict of the check.
    """
    assert isinstance(surface, Surface), type(surface)
    assert isinstance(plan_set, PlanSet), type(plan_set)
    assert isinstance(evidence, list), type(evidence)
    owners = plan_set.owners()
    exercised = _collect(evidence, surface)
    items: list[ItemCoverage] = []
    for kind in ITEM_KINDS:
        for item in surface.items(kind):
            owner = owners.get((kind, item))
            if area is not None and owner != area:
                continue
            items.append(ItemCoverage(kind, item, owner, tuple(exercised.get((kind, item), ()))))
    result = CoverageResult(
        scope=area if area is not None else SCOPE_ALL,
        enforce_ownership=enforce_ownership,
        registered=surface.counts(),
        items=tuple(items),
        areas_run=tuple(dict.fromkeys(call.spec.area for call in evidence)),
    )
    return result
