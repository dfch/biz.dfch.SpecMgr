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

"""The plan files: loader, validation, placeholders, ownership, rendering (Task 220.110).

The scripted test plan is `plans/index.toml` (the area order) plus one
TOML file per area (`plans/<area>.toml`). The format is documented for
plan authors in `evals/agent-test/README.md`; this module is its
implementation:

- `load_plan_set` reads and validates every file and raises ONE
  `PlanError` that names every problem found;
- `check_ownership` compares the plans with the discovered surface (an
  item owned twice is found at load time; here: an owned or exercised
  item that is not registered, and a registered item that no plan owns);
- `substitute`/`resolve_step` fill the placeholders (`{{server}}`,
  `{{run.<name>}}`, `{{seed.<name>}}`);
- `build_calls` turns one plan into the agent calls of the run: one call
  with the rendered plan text per MCP server entry of the area, or, for
  a plan of prompt steps, one call per step whose prompt is the slash
  command `/mcp__<server>__<prompt> <arguments>`.
"""

from __future__ import annotations

import dataclasses
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import expressions
from .config import CONTAINER_RUN_DIR
from .environment import MCP_ENTRY_HTTP, MCP_ENTRY_SSE, MCP_ENTRY_STDIO
from .expressions import Expression
from .surface import (
    CLI_PROGRAM,
    KIND_CLI,
    KIND_PROMPT,
    KIND_RESOURCE,
    KIND_RESOURCE_TEMPLATE,
    KIND_TOOL,
    Surface,
    template_pattern,
)
from .workspace import (
    AGENT_CWD_NAME,
    CHECKOUT_NAME,
    CLI_CHECKOUT_NAME,
    DATA_DOCS_PATH,
    DATA_FEAT_PATH,
    DIAGRAMS_NAME,
    FIXTURES_NAME,
    HARNESS_SETUP_NAME,
)

#: The file that gives the area order, and the name it reserves.
INDEX_NAME: str = "index"
PLAN_SUFFIX: str = ".toml"

#: The areas with a fixed position.
AREA_SEED: str = "seed"
AREA_PROMPTS: str = "prompts"

#: The step kinds. `shell` exercises no item (e.g. a `cp` of a fixture).
STEP_TOOL: str = "tool"
STEP_RESOURCE: str = "resource"
STEP_PROMPT: str = "prompt"
STEP_CLI: str = "cli"
STEP_SHELL: str = "shell"
STEP_KINDS: tuple[str, ...] = (STEP_TOOL, STEP_RESOURCE, STEP_PROMPT, STEP_CLI, STEP_SHELL)

#: The step kinds whose actual value is a Bash result.
BASH_STEP_KINDS: tuple[str, ...] = (STEP_CLI, STEP_SHELL)

#: The MCP server entries a plan can run against.
SERVER_ENTRIES: tuple[str, ...] = (MCP_ENTRY_STDIO, MCP_ENTRY_SSE, MCP_ENTRY_HTTP)

#: The keys of the `[owns]` table and the surface kind of each.
OWNS_KINDS: dict[str, str] = {
    "tools": KIND_TOOL,
    "resources": KIND_RESOURCE,
    "resource_templates": KIND_RESOURCE_TEMPLATE,
    "prompts": KIND_PROMPT,
    "cli": KIND_CLI,
}

_PLAN_KEYS: frozenset[str] = frozenset({"area", "description", "servers", "owns", "step", "document"})
_STEP_KEYS: frozenset[str] = frozenset(
    {"id", "kind", "item", "instruction", "expected", "expect", "uri", "command", "arguments", "transcript"}
)
_REQUIREMENT_KEYS: frozenset[str] = frozenset({"tool", "expect"})
_DOCUMENT_KEYS: frozenset[str] = frozenset({"name", "type", "title"})

#: The step fields a kind needs and the ones it may also have; every
#: other field is an error for that kind (`id`, `kind`, `expect` always).
_REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    STEP_TOOL: ("item", "instruction", "expected"),
    STEP_RESOURCE: ("item", "instruction", "expected"),
    STEP_PROMPT: ("item",),
    STEP_CLI: ("item", "command", "expected"),
    STEP_SHELL: ("command", "expected"),
}
_OPTIONAL_FIELDS: dict[str, tuple[str, ...]] = {
    STEP_TOOL: (),
    STEP_RESOURCE: ("uri",),
    STEP_PROMPT: ("arguments", "transcript"),
    STEP_CLI: ("instruction",),
    STEP_SHELL: ("instruction",),
}

_AREA_PATTERN = re.compile(r"[a-z][a-z0-9-]*")
_STEP_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9._-]*")
_SEED_NAME_PATTERN = re.compile(r"[a-z][a-z0-9_]*")
_TYPE_PATTERN = re.compile(r"[a-z]+")

#: A placeholder: `{{name}}`.
_PLACEHOLDER = re.compile(r"\{\{([^{}]*)\}\}")

PLACEHOLDER_SERVER: str = "server"

#: The id the agent's `RESULT: <id> ...` line names; filled in only when a
#: prompt step's `transcript` requirements are checked, so it may appear
#: only there (it is unknown until the call has ended).
PLACEHOLDER_RESULT_ID: str = "result.id"
_LATE_PLACEHOLDERS: frozenset[str] = frozenset({PLACEHOLDER_RESULT_ID})
PLACEHOLDER_SEED_PREFIX: str = "seed."

#: The attributes of a seed document a placeholder can name
#: (`{{seed.<name>}}` is the id). `id`, `path` and `title` are the values of
#: the document's listing row; `shard` is derived from the id (Phase 270).
SEED_ATTRIBUTES: tuple[str, ...] = ("id", "path", "title", "shard")

#: The derived seed attribute `{{seed.<name>.shard}}`: the first
#: `SHARD_DIGITS` characters of the id (`workspace.SHARD_DIGITS`), the name
#: of the document's shard directory in the sharded layout of feat-245
#: (`docs/<type>/<language>/<shard>/<id>-<slug>.<suffix>`). A placeholder
#: cannot slice an id, so a path check of a seed document's variant names
#: its shard through this attribute and keeps an exact `contains` check.
#: A `feat` document has no shard (its id is its folder name under
#: `data/feat/`), so a `feat` seed has no `shard` attribute and a
#: `{{seed.<feat seed>.shard}}` placeholder fails at plan load.
SEED_SHARD_ATTRIBUTE: str = "shard"

#: The document type without a shard directory (Phase 280, review finding S2).
UNSHARDED_TYPE: str = "feat"

#: The `{{run.<name>}}` values: fixed paths inside the container.
RUN_VALUES: dict[str, str] = {
    "run.dir": CONTAINER_RUN_DIR,
    "run.checkout": f"{CONTAINER_RUN_DIR}/{CHECKOUT_NAME}",
    "run.cli_checkout": f"{CONTAINER_RUN_DIR}/{CLI_CHECKOUT_NAME}",
    "run.docs_dir": "/".join((CONTAINER_RUN_DIR, *DATA_DOCS_PATH)),
    "run.feat_dir": "/".join((CONTAINER_RUN_DIR, *DATA_FEAT_PATH)),
    "run.fixtures": f"{CONTAINER_RUN_DIR}/{FIXTURES_NAME}",
    "run.agent_cwd": f"{CONTAINER_RUN_DIR}/{AGENT_CWD_NAME}",
    "run.harness_setup": f"{CONTAINER_RUN_DIR}/{HARNESS_SETUP_NAME}",
    "run.diagrams": f"{CONTAINER_RUN_DIR}/{DIAGRAMS_NAME}",
}

#: What the agent appends to every Bash command of a plan, and the text
#: of a result line it produces.
EXIT_ECHO: str = '; echo "EXIT=$?"'

#: The sentences the renderer adds to a step whose expected result is an
#: error (the agent otherwise reports the expected error as a failure).
EXPECTED_ERROR_SENTENCE: str = (
    "This step is expected to end with an error: the error is the PASS result. "
    "Do not retry it and do not work around it."
)
EXPECTED_EXIT_SENTENCE: str = (
    "The exit code {code} is expected: a non-zero exit code is the PASS result here. Do not retry it."
)

#: The fixed preamble of a plan text (`{area}`, `{description}`, `{server}`).
#: The one-call-at-a-time rule stays (Phase 250, 2026-11-30): a transcript
#: records the order in which the agent emitted parallel calls, and the
#: matcher pairs every result by `tool_use_id`, so the matching itself is
#: deterministic; but the transcript does not record the order in which
#: parallel calls RAN, so a step that reads what the step before it changed
#: could see either state, and two calls of the same item in one message
#: bind to their steps by emission order only. The rule after the PASS rule
#: keeps a broken procedure out of the agent's step results.
_PREAMBLE_HEAD: str = 'You are executing a scripted acceptance test of specmgr, area "{area}": {description}'
_RULES: tuple[str, ...] = (
    "Do the steps in the given order. Do not skip, repeat, reorder or add steps, and do not ask questions.",
    "Do one step at a time: wait for the result of a step before you start the next one, "
    "and never run two tool calls in parallel.",
    'The MCP server of this test is "{server}". Its tools are named mcp__{server}__<tool>; '
    "load them with ToolSearch first when they are deferred. "
    'Read an MCP resource with the tool ReadMcpResourceTool and the server "{server}".',
    "A Bash step gives the exact command. Run it with the Bash tool as one call, exactly as written, "
    'including the final echo "EXIT=$?".',
    "Make exactly one call of the named tool, resource or command per step. "
    "Do not retry a step, whatever its result is.",
    "A step PASSES when its actual result matches its expected result. "
    "When the expected result is an error, the error is the PASS result.",
    "The PASS or FAIL you report for a step is about the step's result only, never about how you did the steps. "
    "If you broke a rule (for example, you made two calls in parallel), do not report FAIL for that reason and "
    "do not repeat the step: report each step's result as it is.",
    "Use no specmgr tool, resource or command that the steps do not name.",
)
_PREAMBLE: str = _PREAMBLE_HEAD + "\n\nRules:\n" + "".join(f"- {rule}\n" for rule in _RULES) + "\nSteps:\n"

#: The report instruction at the end of a plan text.
_REPORT_INSTRUCTION: str = (
    "When all steps are done, finish with exactly one JSON object per line, one per step, in step order, "
    "and nothing else (no heading, no code fence, no other text):\n"
    '{"step": "<step id>", "result": "PASS" or "FAIL", "actual": "<short actual value>"}\n'
)


class PlanError(RuntimeError):
    """The plan files are not valid; the message names every problem."""


@dataclass(frozen=True)
class TranscriptRequirement:
    """A tool call a prompt step's transcript must hold (REQ-007).

    The requirement holds when at least one MCP call of one of `tools`,
    on the call's server and with a result, satisfies every expression;
    the order of the calls does not matter.

    Attributes:
        tools: The bare tool names, any of which may make the call.
        expect: The expressions over that call's result; they may use
            `{{result.id}}`.
    """

    tools: tuple[str, ...]
    expect: tuple[Expression, ...]


@dataclass(frozen=True)
class Step:
    """One step of a plan.

    Attributes:
        id: The step id (`<area>.<name>`), unique over all plans.
        kind: One of `STEP_KINDS`.
        item: The exercised item: a tool name, a resource URI or
            resource template, a prompt name or a CLI command path; None
            for a `shell` step.
        instruction: What the agent must do (optional for Bash steps,
            empty for a prompt step).
        expected: The expected result, for the agent to read.
        expect: The machine-checked expressions; all must hold.
        uri: The concrete URI to read when `item` is a resource template.
        command: The exact Bash command of a `cli` or `shell` step.
        arguments: The text after the slash command of a `prompt` step.
        transcript: The tool calls a `prompt` step's transcript must hold,
            so its outcome never rests on the agent's `RESULT:` line alone.
    """

    id: str
    kind: str
    item: str | None
    instruction: str
    expected: str
    expect: tuple[Expression, ...]
    uri: str | None = None
    command: str | None = None
    arguments: str | None = None
    transcript: tuple[TranscriptRequirement, ...] = ()

    @property
    def read_uri(self) -> str | None:
        """Return the URI a `resource` step reads (the item unless it is a template)."""
        result = self.uri if self.uri is not None else self.item
        return result

    @property
    def expects_error(self) -> bool:
        """Return True when a top-level expression is `is_error = true`."""
        result = any(item.operator == expressions.OP_IS_ERROR and item.value is True for item in self.expect)
        return result

    @property
    def expected_failure_exit_code(self) -> int | None:
        """Return the non-zero exit code a top-level expression expects, or None."""
        result = next(
            (
                item.value
                for item in self.expect
                if item.operator == expressions.OP_EXIT_CODE and isinstance(item.value, int) and item.value != 0
            ),
            None,
        )
        return result


@dataclass(frozen=True)
class SeedDocument:
    """One document the seed plan creates and later plans refer to.

    Attributes:
        name: The placeholder name (`{{seed.<name>}}`).
        type: The document type (`dec`); the runner reads `list_<type>`.
        title: The exact title (the H1) the seed step gives the document;
            it identifies the document in the listing.
    """

    name: str
    type: str
    title: str


@dataclass(frozen=True)
class Plan:
    """One area's plan file.

    Attributes:
        area: The area name (the file stem).
        description: One sentence about the area, for the agent.
        servers: The MCP server entries the area runs against, one agent
            call (or one call per prompt step) per entry.
        owns: The owned item names per surface kind.
        steps: The steps, in order.
        documents: The seed documents (the seed plan only).
        path: The plan file.
    """

    area: str
    description: str
    servers: tuple[str, ...]
    owns: dict[str, tuple[str, ...]]
    steps: tuple[Step, ...]
    documents: tuple[SeedDocument, ...] = ()
    path: Path | None = None

    @property
    def is_prompt_plan(self) -> bool:
        """Return True when the plan's steps are prompt steps (one call each)."""
        result = bool(self.steps) and all(step.kind == STEP_PROMPT for step in self.steps)
        return result


@dataclass(frozen=True)
class PlanSet:
    """Every plan, in run order.

    Attributes:
        plans: The plans, the seed plan first.
    """

    plans: tuple[Plan, ...]

    @property
    def areas(self) -> tuple[str, ...]:
        """Return the area names in run order."""
        result = tuple(plan.area for plan in self.plans)
        return result

    @property
    def seed(self) -> Plan:
        """Return the seed plan."""
        result = self.plans[0]
        assert result.area == AREA_SEED, result.area
        return result

    def plan(self, area: str) -> Plan:
        """Return the plan of one area.

        Raises:
            PlanError: No plan has that area name.
        """
        found = next((plan for plan in self.plans if plan.area == area), None)
        if found is None:
            raise PlanError(f"no plan for the area {area!r} (areas: {', '.join(self.areas)})")
        return found

    def owners(self) -> dict[tuple[str, str], str]:
        """Return the owning area per `(kind, item)`."""
        result: dict[tuple[str, str], str] = {}
        for plan in self.plans:
            for kind, items in plan.owns.items():
                for item in items:
                    result[(kind, item)] = plan.area
        return result

    def selected(self, area: str | None) -> tuple[Plan, ...]:
        """Return the plans of a run: all, or the seed plan and one area (`--area`).

        Raises:
            PlanError: `area` is not an area of the plans.
        """
        if area is None:
            return self.plans
        chosen = self.plan(area)
        result = (self.seed,) if chosen.area == AREA_SEED else (self.seed, chosen)
        return result


@dataclass(frozen=True)
class CallSpec:
    """One agent call of the scripted pass.

    Attributes:
        name: The call name (the transcript is `<name>.ndjson`).
        area: The area the call belongs to.
        server: The MCP server entry of the call.
        prompt: The rendered plan text, or the slash command.
        steps: The steps of the call, with every placeholder filled in.
        prompt_item: The prompt a slash-command call invokes, else None.
    """

    name: str
    area: str
    server: str
    prompt: str
    steps: tuple[Step, ...]
    prompt_item: str | None = None


@dataclass
class OwnershipReport:
    """The outcome of the ownership check.

    Attributes:
        problems: The problems that fail the run.
        unowned: The registered items no plan owns, per surface kind
            (a problem only while the ownership is enforced).
    """

    problems: list[str] = field(default_factory=list)
    unowned: dict[str, list[str]] = field(default_factory=dict)

    @property
    def unowned_count(self) -> int:
        """Return the number of registered items no plan owns."""
        result = sum(len(items) for items in self.unowned.values())
        return result


# -- placeholders ------------------------------------------------------------


def placeholders(text: str) -> list[str]:
    """Return the placeholder names in a text, in order."""
    assert isinstance(text, str), type(text)
    result = [match.group(1) for match in _PLACEHOLDER.finditer(text)]
    return result


def seed_placeholder_names(documents: tuple[SeedDocument, ...]) -> set[str]:
    """Return every placeholder name the seed documents define."""
    result: set[str] = set()
    for document in documents:
        base = f"{PLACEHOLDER_SEED_PREFIX}{document.name}"
        result.add(base)
        result.update(f"{base}.{attribute}" for attribute in seed_attributes(document.type))
    return result


def seed_attributes(document_type: str) -> tuple[str, ...]:
    """Return the attributes a seed document of a type has (no `shard` for `feat`)."""
    assert isinstance(document_type, str), type(document_type)
    result = tuple(
        attribute
        for attribute in SEED_ATTRIBUTES
        if attribute != SEED_SHARD_ATTRIBUTE or document_type != UNSHARDED_TYPE
    )
    return result


def substitute(text: str, values: dict[str, str], *, escape: bool = False, keep: frozenset[str] = frozenset()) -> str:
    """Fill the placeholders of a text.

    Args:
        text: The text.
        values: The value per placeholder name.
        escape: True to insert each value regex-escaped (a `regex`
            operand).
        keep: The placeholder names left as they are (filled in later).

    Returns:
        The text with every placeholder replaced.

    Raises:
        PlanError: A placeholder has no value.
    """
    assert isinstance(text, str), type(text)
    assert isinstance(values, dict), type(values)

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in keep:
            return match.group(0)
        if name not in values:
            raise PlanError(f"the placeholder {{{{{name}}}}} has no value")
        found = values[name]
        return re.escape(found) if escape else found

    result = _PLACEHOLDER.sub(replace, text)
    return result


def resolve_step(step: Step, values: dict[str, str]) -> Step:
    """Return a step with every placeholder filled in.

    Raises:
        PlanError: A placeholder has no value.
    """
    assert isinstance(step, Step), type(step)

    def text(value: str | None) -> str | None:
        return None if value is None else substitute(value, values)

    def operand(value: str, operator: str) -> str:
        return substitute(value, values, escape=operator == expressions.OP_REGEX)

    def late_operand(value: str, operator: str) -> str:
        return substitute(value, values, escape=operator == expressions.OP_REGEX, keep=_LATE_PLACEHOLDERS)

    try:
        result = dataclasses.replace(
            step,
            instruction=substitute(step.instruction, values),
            expected=substitute(step.expected, values),
            uri=text(step.uri),
            command=text(step.command),
            arguments=text(step.arguments),
            expect=tuple(expressions.map_strings(item, operand) for item in step.expect),
            transcript=tuple(
                dataclasses.replace(
                    requirement,
                    expect=tuple(expressions.map_strings(item, late_operand) for item in requirement.expect),
                )
                for requirement in step.transcript
            ),
        )
    except PlanError as exc:
        raise PlanError(f"step {step.id}: {exc}") from exc
    return result


def call_values(server: str, seed_values: dict[str, str] | None = None) -> dict[str, str]:
    """Return the placeholder values of one call.

    Args:
        server: The MCP server entry of the call.
        seed_values: The resolved `seed.*` values, or None before the
            seed ids are resolved.
    """
    assert server in SERVER_ENTRIES, server
    result = {PLACEHOLDER_SERVER: server, **RUN_VALUES, **(seed_values or {})}
    return result


# -- loading -----------------------------------------------------------------


def _read_toml(path: Path, problems: list[str]) -> dict[str, object] | None:
    """Read one TOML file; a problem and None when it cannot be read."""
    try:
        with path.open("rb") as stream:
            result: dict[str, object] = tomllib.load(stream)
    except OSError as exc:
        problems.append(f"{path.name}: cannot be read ({type(exc).__name__})")
        return None
    except tomllib.TOMLDecodeError as exc:
        problems.append(f"{path.name}: not valid TOML: {exc}")
        return None
    return result


def _string_list(value: object) -> list[str] | None:
    """Return a list of non-empty strings, or None when the value is not one."""
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        return None
    result: list[str] = list(value)
    return result


def _duplicates(values: list[str]) -> list[str]:
    result = sorted({value for value in values if values.count(value) > 1})
    return result


def _load_index(plans_dir: Path, problems: list[str]) -> list[str]:
    """Read `index.toml` and return the area order (empty on a problem)."""
    index_path = plans_dir / f"{INDEX_NAME}{PLAN_SUFFIX}"
    document = _read_toml(index_path, problems)
    if document is None:
        return []
    where = index_path.name
    unknown = sorted(set(document) - {"areas"})
    if unknown:
        problems.append(f"{where}: unknown key(s) {', '.join(unknown)}")
    areas = _string_list(document.get("areas"))
    if not areas:
        problems.append(f"{where}: areas must be a non-empty list of area names")
        return []
    for area in areas:
        if not _AREA_PATTERN.fullmatch(area) or area == INDEX_NAME:
            problems.append(f"{where}: {area!r} is not a valid area name")
    for area in _duplicates(areas):
        problems.append(f"{where}: the area {area} is listed twice")
    if areas[0] != AREA_SEED:
        problems.append(f"{where}: the first area must be {AREA_SEED}")
    if AREA_PROMPTS in areas and areas[-1] != AREA_PROMPTS:
        problems.append(f"{where}: the area {AREA_PROMPTS} must be the last one")
    listed = {f"{area}{PLAN_SUFFIX}" for area in areas}
    present = {path.name for path in plans_dir.glob(f"*{PLAN_SUFFIX}")} - {index_path.name}
    for name in sorted(listed - present):
        problems.append(f"{where}: the area {name.removesuffix(PLAN_SUFFIX)} has no plan file {name}")
    for name in sorted(present - listed):
        problems.append(f"{name}: the plan file is not listed in {where}")
    result = [area for index, area in enumerate(areas) if area not in areas[:index]]
    return result


def area_names(plans_dir: Path) -> tuple[list[str], list[str]]:
    """Return the areas listed in `index.toml`, in order, and the index's problems.

    A cheap read for the preflight's `--area` check; the full validation
    of the plans stays with `load_plan_set`.

    Returns:
        (the area names, or an empty list when the index has a problem;
        the problems of `index.toml`, empty when it has none).
    """
    assert isinstance(plans_dir, Path), type(plans_dir)
    problems: list[str] = []
    areas = _load_index(plans_dir, problems)
    result = ([] if problems else areas, problems)
    return result


def _parse_owns(value: object, where: str, problems: list[str]) -> dict[str, tuple[str, ...]]:
    """Parse the `[owns]` table."""
    result: dict[str, tuple[str, ...]] = {kind: () for kind in OWNS_KINDS.values()}
    if value is None:
        return result
    if not isinstance(value, dict):
        problems.append(f"{where}: owns must be a table")
        return result
    for key in sorted(set(value) - set(OWNS_KINDS)):
        problems.append(f"{where}: owns has the unknown key {key} (keys: {', '.join(OWNS_KINDS)})")
    for key, kind in OWNS_KINDS.items():
        if key not in value:
            continue
        items = _string_list(value[key])
        if items is None:
            problems.append(f"{where}: owns.{key} must be a list of item names")
            continue
        for item in _duplicates(items):
            problems.append(f"{where}: owns.{key} lists {item} twice")
        result[kind] = tuple(items)
    return result


def _parse_documents(value: object, area: str, where: str, problems: list[str]) -> tuple[SeedDocument, ...]:
    """Parse the `[[document]]` tables of the seed plan."""
    if value is None:
        return ()
    if area != AREA_SEED:
        problems.append(f"{where}: only the {AREA_SEED} plan may declare a document")
        return ()
    if not isinstance(value, list):
        problems.append(f"{where}: document must be an array of tables")
        return ()
    result: list[SeedDocument] = []
    for index, raw in enumerate(value):
        place = f"{where}: document[{index}]"
        if not isinstance(raw, dict):
            problems.append(f"{place} must be a table")
            continue
        for key in sorted(set(raw) - _DOCUMENT_KEYS):
            problems.append(f"{place} has the unknown key {key}")
        name, kind, title = raw.get("name"), raw.get("type"), raw.get("title")
        if not isinstance(name, str) or not _SEED_NAME_PATTERN.fullmatch(name):
            problems.append(f"{place}: name must match {_SEED_NAME_PATTERN.pattern}")
            continue
        if not isinstance(kind, str) or not _TYPE_PATTERN.fullmatch(kind):
            problems.append(f"{place} ({name}): type must be a document type such as dec")
            continue
        if not isinstance(title, str) or not title.strip() or title != title.strip() or "\n" in title:
            problems.append(f"{place} ({name}): title must be a non-empty single line without outer white space")
            continue
        result.append(SeedDocument(name=name, type=kind, title=title))
    for name in _duplicates([document.name for document in result]):
        problems.append(f"{where}: the document name {name} is used twice")
    for kind, title in sorted(
        {(d.type, d.title) for d in result if sum(o.type == d.type and o.title == d.title for o in result) > 1}
    ):
        problems.append(f"{where}: two documents have the type {kind} and the title {title!r}")
    return tuple(result)


def _command_pattern(item: str) -> re.Pattern[str]:
    """Return the pattern a Bash command must contain to run a CLI item."""
    words = r"\s+".join(re.escape(word) for word in item.split())
    result = re.compile(rf"(?<![\w-]){re.escape(CLI_PROGRAM)}\s+{words}(?![\w-])")
    return result


def runs_cli_item(command: str, item: str) -> bool:
    """Return True when a Bash command runs the CLI item (`specmgr <item> ...`)."""
    assert isinstance(command, str), type(command)
    assert isinstance(item, str) and item.strip(), item
    result = _command_pattern(item).search(command) is not None
    return result


def _parse_step(raw: object, area: str, where: str, problems: list[str]) -> Step | None:
    """Parse one `[[step]]` table; None when it has a problem."""
    if not isinstance(raw, dict):
        problems.append(f"{where} must be a table")
        return None
    before = len(problems)
    step_id = raw.get("id")
    if not isinstance(step_id, str) or not _STEP_ID_PATTERN.fullmatch(step_id):
        problems.append(f"{where}: id must match {_STEP_ID_PATTERN.pattern}")
        return None
    where = f"{where} ({step_id})"
    if not step_id.startswith(f"{area}."):
        problems.append(f"{where}: the id must start with '{area}.'")
    for key in sorted(set(raw) - _STEP_KEYS):
        problems.append(f"{where}: unknown key {key}")
    kind = raw.get("kind")
    if kind not in STEP_KINDS:
        problems.append(f"{where}: kind must be one of {', '.join(STEP_KINDS)}")
        return None
    allowed = {"id", "kind", "expect", *_REQUIRED_FIELDS[kind], *_OPTIONAL_FIELDS[kind]}
    for key in sorted((set(raw) & _STEP_KEYS) - allowed):
        problems.append(f"{where}: a {kind} step has no {key}")
    values: dict[str, str | None] = {}
    for key in ("item", "instruction", "expected", "uri", "command", "arguments"):
        value = raw.get(key)
        if value is None:
            if key in _REQUIRED_FIELDS[kind]:
                problems.append(f"{where}: a {kind} step needs {key}")
            values[key] = None
        elif not isinstance(value, str) or not value.strip():
            problems.append(f"{where}: {key} must be a non-empty string")
            values[key] = None
        else:
            values[key] = value
    item, command, uri = values["item"], values["command"], values["uri"]
    if command is not None and "\n" in command.strip():
        problems.append(f"{where}: command must be one line")
    if kind == STEP_CLI and item is not None and command is not None and not runs_cli_item(command, item):
        problems.append(f"{where}: command must run `{CLI_PROGRAM} {item}`")
    if kind == STEP_RESOURCE and item is not None:
        is_template = "{" in item
        if is_template and uri is None:
            problems.append(f"{where}: the item is a resource template, so the step needs uri")
        elif not is_template and uri is not None:
            problems.append(f"{where}: uri is only for a resource template item")
        elif is_template and uri is not None and "{{" not in uri and not template_pattern(item).fullmatch(uri):
            problems.append(f"{where}: uri {uri} does not match the template {item}")
    expect = _parse_expect(raw.get("expect"), kind, where, problems)
    transcript = _parse_transcript(raw.get("transcript"), where, problems)
    if len(problems) != before:
        return None
    result = Step(
        id=step_id,
        kind=kind,
        item=item,
        instruction=(values["instruction"] or "").strip(),
        expected=(values["expected"] or "").strip(),
        expect=expect,
        uri=uri,
        command=command.strip() if command is not None else None,
        arguments=values["arguments"],
        transcript=transcript,
    )
    return result


def _parse_transcript(value: object, where: str, problems: list[str]) -> tuple[TranscriptRequirement, ...]:
    """Parse the `transcript` list of a prompt step (absent: no requirement)."""
    if value is None:
        return ()
    if not isinstance(value, list) or not value:
        problems.append(f"{where}: transcript must be a non-empty list of tables")
        return ()
    result: list[TranscriptRequirement] = []
    for index, table in enumerate(value):
        at = f"{where}: transcript[{index}]"
        if not isinstance(table, dict):
            problems.append(f"{at} must be a table")
            continue
        for key in sorted(set(table) - _REQUIREMENT_KEYS):
            problems.append(f"{at}: unknown key {key}")
        tool = table.get("tool")
        tools = [tool] if isinstance(tool, str) else _string_list(tool)
        if not tools or any(not name.strip() for name in tools):
            problems.append(f"{at}: tool must be a tool name or a non-empty list of tool names")
            continue
        expect = _parse_expect(table.get("expect"), STEP_TOOL, at, problems)
        if expect:
            result.append(TranscriptRequirement(tools=tuple(tools), expect=expect))
    return tuple(result)


def _parse_expect(value: object, kind: str, where: str, problems: list[str]) -> tuple[Expression, ...]:
    """Parse the `expect` list of a step."""
    if not isinstance(value, list) or not value:
        problems.append(f"{where}: expect must be a non-empty list of expressions")
        return ()
    result: list[Expression] = []
    for index, table in enumerate(value):
        try:
            expression = expressions.parse_expression(table, f"{where}: expect[{index}]")
        except expressions.ExpressionError as exc:
            problems.append(str(exc))
            continue
        for used in _operators(expression):
            if used == expressions.OP_EXIT_CODE and kind not in BASH_STEP_KINDS:
                problems.append(f"{where}: expect[{index}]: exit_code is only for a cli or shell step")
            if used == expressions.OP_IS_ERROR and kind in BASH_STEP_KINDS:
                problems.append(f"{where}: expect[{index}]: is_error is not for a {kind} step (use exit_code)")
        result.append(expression)
    return tuple(result)


def _operators(expression: Expression) -> list[str]:
    """Return the operators of an expression and of its alternatives."""
    result = [expression.operator]
    for item in expression.alternatives:
        result.extend(_operators(item))
    return result


def _strings(items: tuple[Expression, ...]) -> list[str]:
    """Return every string operand of the expressions."""
    result: list[str] = []

    def collect(value: str, operator: str) -> str:
        result.append(value)
        return value

    for expression in items:
        expressions.map_strings(expression, collect)
    return result


def _own_texts(step: Step) -> list[str]:
    """Return the texts of a step without its transcript requirements."""
    result = [step.instruction, step.expected, step.uri or "", step.command or "", step.arguments or ""]
    result.extend(_strings(step.expect))
    return result


def _transcript_texts(step: Step) -> list[str]:
    """Return the texts of a step's transcript requirements."""
    result = [text for requirement in step.transcript for text in _strings(requirement.expect)]
    return result


def _step_texts(step: Step) -> list[str]:
    """Return every text of a step that may hold a placeholder."""
    result = _own_texts(step) + _transcript_texts(step)
    return result


def _load_plan(path: Path, area: str, problems: list[str]) -> Plan | None:
    """Read and validate one plan file; None when it cannot be read."""
    document = _read_toml(path, problems)
    if document is None:
        return None
    where = path.name
    for key in sorted(set(document) - _PLAN_KEYS):
        problems.append(f"{where}: unknown key {key}")
    if document.get("area") != area:
        problems.append(f"{where}: area must be {area!r} (the file name)")
    description = document.get("description")
    if not isinstance(description, str) or not description.strip():
        problems.append(f"{where}: description must be a non-empty string")
        description = ""
    servers = [MCP_ENTRY_STDIO] if "servers" not in document else _string_list(document["servers"])
    if not servers or any(server not in SERVER_ENTRIES for server in servers) or _duplicates(servers):
        problems.append(f"{where}: servers must be a non-empty list of distinct entries of {', '.join(SERVER_ENTRIES)}")
        servers = [MCP_ENTRY_STDIO]
    if area == AREA_SEED and servers != [MCP_ENTRY_STDIO]:
        problems.append(f"{where}: the {AREA_SEED} plan runs against {MCP_ENTRY_STDIO} only")
    raw_steps = document.get("step")
    steps: list[Step] = []
    if not isinstance(raw_steps, list) or not raw_steps:
        problems.append(f"{where}: the plan needs at least one [[step]]")
    else:
        for index, raw in enumerate(raw_steps):
            step = _parse_step(raw, area, f"{where}: step[{index}]", problems)
            if step is not None:
                steps.append(step)
    for step_id in _duplicates([step.id for step in steps]):
        problems.append(f"{where}: the step id {step_id} is used twice")
    kinds = {step.kind for step in steps}
    if STEP_PROMPT in kinds and kinds != {STEP_PROMPT}:
        problems.append(f"{where}: a plan with prompt steps must have prompt steps only (each is its own agent call)")
    result = Plan(
        area=area,
        description=" ".join(description.split()),
        servers=tuple(servers),
        owns=_parse_owns(document.get("owns"), where, problems),
        steps=tuple(steps),
        documents=_parse_documents(document.get("document"), area, where, problems),
        path=path,
    )
    return result


def _check_placeholders(plans: list[Plan], problems: list[str]) -> None:
    """Check that every placeholder of every step is a known one."""
    seed = next((plan for plan in plans if plan.area == AREA_SEED), None)
    seed_names = seed_placeholder_names(seed.documents) if seed is not None else set()
    known = {PLACEHOLDER_SERVER, *RUN_VALUES}
    for plan in plans:
        where = plan.path.name if plan.path is not None else plan.area
        for step in plan.steps:
            own = {name for text in _own_texts(step) for name in placeholders(text)}
            for name in sorted({name for text in _step_texts(step) for name in placeholders(text)}):
                if name in known:
                    continue
                if name in _LATE_PLACEHOLDERS:
                    if name in own:
                        problems.append(
                            f"{where}: step {step.id}: {{{{{name}}}}} is only for the transcript of a prompt step"
                        )
                    continue
                if name in seed_names and plan.area != AREA_SEED:
                    continue
                if name in seed_names:
                    problems.append(f"{where}: step {step.id}: the {AREA_SEED} plan cannot use {{{{{name}}}}}")
                else:
                    problems.append(f"{where}: step {step.id}: unknown placeholder {{{{{name}}}}}")


def _check_double_owners(plans: list[Plan], problems: list[str]) -> None:
    """Check that no item is owned by two areas."""
    owners: dict[tuple[str, str], list[str]] = {}
    for plan in plans:
        for kind, items in plan.owns.items():
            for item in dict.fromkeys(items):
                owners.setdefault((kind, item), []).append(plan.area)
    for (kind, item), areas in sorted(owners.items()):
        if len(areas) > 1:
            problems.append(f"the {kind} {item} is owned by more than one area: {', '.join(areas)}")


def load_plan_set(plans_dir: Path) -> PlanSet:
    """Load and validate every plan file.

    Args:
        plans_dir: The directory with `index.toml` and the plan files.

    Returns:
        The plans in run order.

    Raises:
        PlanError: A file is missing or not valid; the message names
            every problem.
    """
    assert isinstance(plans_dir, Path), type(plans_dir)
    problems: list[str] = []
    areas = _load_index(plans_dir, problems)
    plans: list[Plan] = []
    for area in areas:
        path = plans_dir / f"{area}{PLAN_SUFFIX}"
        if path.is_file():
            plan = _load_plan(path, area, problems)
            if plan is not None:
                plans.append(plan)
    _check_placeholders(plans, problems)
    _check_double_owners(plans, problems)
    if problems:
        raise PlanError(f"{len(problems)} problem(s) in the plan files of {plans_dir}: " + "; ".join(problems))
    result = PlanSet(plans=tuple(plans))
    return result


# -- ownership ---------------------------------------------------------------


def _step_item_kinds(step: Step) -> tuple[str, ...]:
    """Return the surface kinds the item of a step may belong to."""
    result = {
        STEP_TOOL: (KIND_TOOL,),
        STEP_RESOURCE: (KIND_RESOURCE_TEMPLATE,) if step.uri is not None else (KIND_RESOURCE,),
        STEP_PROMPT: (KIND_PROMPT,),
        STEP_CLI: (KIND_CLI,),
        STEP_SHELL: (),
    }[step.kind]
    return result


def check_ownership(plan_set: PlanSet, surface: Surface, *, enforce: bool = True) -> OwnershipReport:
    """Compare the plans with the discovered surface.

    Always a problem: an owned item that is not registered, a step whose
    item is not registered, and a seed document type without a
    `list_<type>` tool. A registered item that no plan owns is a problem
    while `enforce` is True; otherwise it is only listed in `unowned`.

    Args:
        plan_set: The plans.
        surface: The discovered surface.
        enforce: False to tolerate registered items without an owner.

    Returns:
        The report; the run fails when `problems` is not empty.
    """
    assert isinstance(plan_set, PlanSet), type(plan_set)
    assert isinstance(surface, Surface), type(surface)
    result = OwnershipReport()
    owners = plan_set.owners()
    for (kind, item), area in sorted(owners.items()):
        if item not in surface.items(kind):
            result.problems.append(f"the area {area} owns the {kind} {item}, which is not registered")
    for plan in plan_set.plans:
        for step in plan.steps:
            kinds = _step_item_kinds(step)
            if kinds and not any(step.item in surface.items(kind) for kind in kinds):
                result.problems.append(f"step {step.id} exercises the {kinds[0]} {step.item}, which is not registered")
    for document in plan_set.seed.documents:
        if f"list_{document.type}" not in surface.tools:
            result.problems.append(
                f"the seed document {document.name} has the type {document.type}, which has no list tool"
            )
    for kind in OWNS_KINDS.values():
        missing = [item for item in surface.items(kind) if (kind, item) not in owners]
        if missing:
            result.unowned[kind] = missing
            if enforce:
                result.problems.append(f"no plan owns the {kind}(s): {', '.join(missing)}")
    return result


# -- rendering ---------------------------------------------------------------


def slash_command(server: str, prompt: str, arguments: str | None) -> str:
    """Return the slash command that invokes one MCP prompt."""
    assert server in SERVER_ENTRIES, server
    assert isinstance(prompt, str) and prompt.strip(), prompt
    result = f"/mcp__{server}__{prompt}"
    if arguments:
        result = f"{result} {arguments}"
    return result


def bash_command(step: Step) -> str:
    """Return the command of a Bash step as the agent must run it."""
    assert step.command is not None, step.id
    result = f"{step.command}{EXIT_ECHO}"
    return result


def render_step(step: Step) -> str:
    """Render one resolved step of a plan text."""
    assert isinstance(step, Step), type(step)
    assert step.kind != STEP_PROMPT, step.id
    if step.kind == STEP_TOOL:
        head = f"tool {step.item}"
    elif step.kind == STEP_RESOURCE:
        head = f"resource {step.read_uri}"
    else:
        head = "Bash"
    lines = [f"Step {step.id} -- {head}"]
    if step.instruction:
        lines.append(step.instruction)
    if step.kind in BASH_STEP_KINDS:
        lines.append("Run exactly this command with the Bash tool:")
        lines.append(bash_command(step))
    expected = f"Expected: {step.expected}"
    if step.expects_error:
        expected = f"{expected} {EXPECTED_ERROR_SENTENCE}"
    code = step.expected_failure_exit_code
    if code is not None:
        expected = f"{expected} {EXPECTED_EXIT_SENTENCE.format(code=code)}"
    lines.append(expected)
    result = "\n".join(lines)
    return result


def render_plan_text(plan: Plan, server: str, steps: tuple[Step, ...]) -> str:
    """Render the plan text handed to the agent for one call.

    Args:
        plan: The plan.
        server: The MCP server entry of the call.
        steps: The plan's steps with every placeholder filled in.

    Returns:
        The fixed preamble, the steps and the report instruction.
    """
    assert isinstance(plan, Plan), type(plan)
    assert server in SERVER_ENTRIES, server
    preamble = _PREAMBLE.format(area=plan.area, description=plan.description, server=server)
    body = "\n\n".join(render_step(step) for step in steps)
    result = f"{preamble}\n{body}\n\n{_REPORT_INSTRUCTION}"
    return result


def build_calls(plan: Plan, seed_values: dict[str, str] | None = None) -> list[CallSpec]:
    """Return the agent calls of one plan, in order.

    A plan of prompt steps gives one call per step and server entry; any
    other plan gives one call per server entry, named `<area>` (one
    entry) or `<area>.<entry>` (several).

    Args:
        plan: The plan.
        seed_values: The resolved `seed.*` placeholder values (None for
            the seed plan itself).

    Returns:
        The calls.

    Raises:
        PlanError: A placeholder has no value.
    """
    assert isinstance(plan, Plan), type(plan)
    result: list[CallSpec] = []
    several = len(plan.servers) > 1
    for server in plan.servers:
        values = call_values(server, seed_values)
        steps = tuple(resolve_step(step, values) for step in plan.steps)
        if plan.is_prompt_plan:
            for step in steps:
                assert step.item is not None, step.id
                result.append(
                    CallSpec(
                        name=f"{step.id}.{server}" if several else step.id,
                        area=plan.area,
                        server=server,
                        prompt=slash_command(server, step.item, step.arguments),
                        steps=(step,),
                        prompt_item=step.item,
                    )
                )
        else:
            result.append(
                CallSpec(
                    name=f"{plan.area}.{server}" if several else plan.area,
                    area=plan.area,
                    server=server,
                    prompt=render_plan_text(plan, server, steps),
                    steps=steps,
                )
            )
    return result
