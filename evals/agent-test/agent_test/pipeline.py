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

"""The pipeline: an ordered list of replaceable stages (Task 200.120).

A run is `run_pipeline(context, stages)`. A stage is a name plus one
function `(RunContext) -> StageOutcome`; `default_stages()` returns the
stages in the run order of the plan's Design Notes, and `replace_stage`
swaps one stage (the unit tests replace the stages that need Docker,
ssh or Claude) without touching the runner or any other stage.

The stages: `preflight`, `prepare_run` (the snapshot of the host
repository, the run directory with the two clones, the fixtures and the
scratch repository, the refs of the clones), `build_image`,
`start_environment` (network, sidecars, the Claude Code container,
`uv sync`, the variable rules, the two network-transport servers, the
MCP configs), `discover_surface` (the registered MCP surface and the CLI
help walk), `load_plans` (the plan files, the ownership check, the seed
call), `seed_call`, `resolve_seed_ids` (the seed ids through the runner's
own MCP client, then the area calls with every placeholder filled in),
`area_calls`, `coverage` (the steps matched to the transcripts and
checked, and the coverage of the surface), `checks` (the deterministic
checks of `checks.py` and `container_checks.py`, before the teardown,
because several need the running container), `teardown`,
`final_checks` (the host repository unchanged, after the teardown),
`report` (`report.md`, `report.json`, the run record, then the token
scan over all of them) and `cleanup` (the run directory of a passing run
is removed unless `--keep-run-dir` is given; a run that did not pass keeps
it, Task 400.180; the results directory stays).
`opencode_check` (after the teardown, Phase 250) runs the OpenCode
existence check on the oc-farm host (`opencode.py`); `--skip-opencode`
skips it, and so does `--area` of any area other than `harness`.

Every result a stage produces is written to the results directory as
soon as it is known (`surface.json`, `plans.json`, `prompts/<call>.txt`,
`seed-ids.json`, `steps.json`, `coverage.json`, `checks/<check>.json`,
`step-verdicts.json`, `checks.json`, `report.json`, `report.md`), never to
the mounted run directory.

The verdict: a run with a failed stage is `fail`, a run in which a
stage reported the status `placeholder` is `incomplete` (no shipped stage
does; it guards a replaced stage that is not implemented); a run with
neither is
`pass-with-review` when at least one step is to review (an unconfirmed
agent failure: the check held, the agent reported FAIL; owner decision
2026-11-30), else `pass`; a `warning` (the run directory could not be
removed) does not change it. A stage fails by raising `RuntimeError`/`OSError` or by
returning a `failed` outcome; after a failure only the stages marked
`always` (coverage, checks, teardown, opencode_check, final_checks, report, cleanup)
still run, so the steps of every call that ran are still judged and the
report says which stages failed and which were skipped. Any other
exception type is a harness bug, and a `KeyboardInterrupt` is the owner
stopping the run: in both cases the `always` stages still run, so the
containers, the network and the token env file are removed, and then the
exception propagates.
"""

from __future__ import annotations

import datetime
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import (
    checkbase,
    checks,
    container_checks,
    coverage,
    environment,
    mcpclient,
    opencode,
    plans,
    preflight,
    report,
    seeds,
    surface,
    transcript,
    workspace,
)
from .config import RunConfig
from .driver import AgentCall, AgentDriver, AgentResult
from .host import Host

STATUS_OK: str = "ok"
STATUS_FAILED: str = "failed"
STATUS_SKIPPED: str = "skipped"
STATUS_PLACEHOLDER: str = "placeholder"
STATUS_WARNING: str = "warning"

#: The detail of a stage that the owner stopped with Ctrl-C.
DETAIL_INTERRUPTED: str = "interrupted"

VERDICT_PASS: str = "pass"
VERDICT_FAIL: str = "fail"
VERDICT_INCOMPLETE: str = "incomplete"
#: Every check passed, but at least one step is to review (`checks.STEP_REVIEW`).
VERDICT_PASS_WITH_REVIEW: str = "pass-with-review"

STAGE_PREFLIGHT: str = "preflight"
STAGE_PREPARE_RUN: str = "prepare_run"
STAGE_BUILD_IMAGE: str = "build_image"
STAGE_START_ENVIRONMENT: str = "start_environment"
STAGE_DISCOVER_SURFACE: str = "discover_surface"
STAGE_LOAD_PLANS: str = "load_plans"
STAGE_SEED_CALL: str = "seed_call"
STAGE_RESOLVE_SEED_IDS: str = "resolve_seed_ids"
STAGE_AREA_CALLS: str = "area_calls"
STAGE_COVERAGE: str = "coverage"
STAGE_CHECKS: str = "checks"
STAGE_TEARDOWN: str = "teardown"
STAGE_OPENCODE_CHECK: str = "opencode_check"
STAGE_FINAL_CHECKS: str = "final_checks"
STAGE_REPORT: str = "report"
STAGE_CLEANUP: str = "cleanup"

#: `RunContext.state` keys the stages of this module read or write.
STATE_PREFLIGHT: str = "preflight"
STATE_COMMIT_SHA: str = "commit_sha"
STATE_SEED_CALL: str = "seed_call"
STATE_AREA_CALLS: str = "area_calls"
STATE_AGENT_RESULTS: str = "agent_results"
STATE_WORKSPACE: str = "workspace"
STATE_IMAGE_IDS: str = "image_ids"
STATE_ENVIRONMENT: str = "environment"
STATE_SURFACE: str = "surface"
STATE_PLANS: str = "plans"
STATE_OWNERSHIP: str = "ownership"
STATE_CALL_SPECS: str = "call_specs"
STATE_SEED_VALUES: str = "seed_values"
STATE_STEP_RESULTS: str = "step_results"
STATE_COVERAGE: str = "coverage"
STATE_EVIDENCE: str = "evidence"
STATE_ENVIRONMENT_READY: str = "environment_ready"
STATE_HOST_BASELINE: str = "host_baseline"
STATE_CHECKOUT_BASELINE: str = "checkout_baseline"
STATE_CHECKS: str = "checks"
STATE_STEP_VERDICTS: str = "step_verdicts"
STATE_VERSIONS: str = "versions"
STATE_STAGE_RESULTS: str = "stage_results"
STATE_STARTED_UTC: str = "started_utc"
STATE_STARTED_MONOTONIC: str = "started_monotonic"
STATE_REPORT_PATHS: str = "report_paths"
STATE_REPORT_INPUT: str = "report_input"
STATE_SUMMARY: str = "summary"
STATE_OPENCODE: str = "opencode"

#: The run directory policy of a passing run, before and after the `cleanup`
#: stage (Task 300.140): the report states the intent first, and the
#: `cleanup` stage rewrites it with the outcome of the removal.
RUN_DIR_TO_BE_REMOVED: str = "to be removed after the report (the results directory stays)"
RUN_DIR_REMOVED: str = "removed after the report (the results directory stays)"
RUN_DIR_REMOVAL_FAILED: str = "kept: the removal after the report failed ({error})"
RUN_DIR_ABSENT: str = "no run directory to remove"

#: The name of the seed area (it always runs first).
AREA_SEED: str = plans.AREA_SEED

#: The result files of the stages of this module, inside the results directory.
SURFACE_FILE_NAME: str = "surface.json"
PLANS_FILE_NAME: str = "plans.json"
SEED_IDS_FILE_NAME: str = "seed-ids.json"
STEPS_FILE_NAME: str = "steps.json"
COVERAGE_FILE_NAME: str = "coverage.json"
CHECKS_FILE_NAME: str = "checks.json"
PROMPTS_DIR_NAME: str = "prompts"
PROMPT_SUFFIX: str = ".txt"

#: The most item names and the most characters of a list in a stage's
#: one-line detail (the result file has all).
MAX_DETAIL_ITEMS: int = 10
MAX_DETAIL_CHARS: int = 600

#: The agent's working directory inside the run directory.
AGENT_CWD_NAME: str = workspace.AGENT_CWD_NAME

#: The directory of the transcripts inside the results directory.
TRANSCRIPTS_DIR_NAME: str = workspace.TRANSCRIPTS_DIR_NAME

#: The suffix of a transcript file (`<call name>.ndjson`).
TRANSCRIPT_SUFFIX: str = ".ndjson"

#: The stdio MCP config file a call uses unless its plan names another
#: (written by the `start_environment` stage).
DEFAULT_MCP_CONFIG_NAME: str = environment.mcp_config_path(Path(), environment.MCP_ENTRY_STDIO).name


@dataclass(frozen=True)
class StageOutcome:
    """The outcome of one stage.

    Attributes:
        status: One of the `STATUS_*` values.
        detail: A one-line explanation for the progress line and the report.
    """

    status: str
    detail: str = ""


@dataclass(frozen=True)
class StageResult:
    """One stage's recorded outcome.

    Attributes:
        name: The stage name.
        outcome: The outcome.
        wall_time_s: The stage's wall time in seconds.
    """

    name: str
    outcome: StageOutcome
    wall_time_s: float


@dataclass(frozen=True)
class PlannedCall:
    """One agent call the plan stages prepared for the call stages.

    Attributes:
        name: The call name; the transcript is `<name>.ndjson`.
        prompt: The plan text of the area, or a slash command.
        mcp_config: The MCP config file, or None for the stdio default.
    """

    name: str
    prompt: str
    mcp_config: Path | None = None


@dataclass
class RunContext:
    """Everything the stages of one run share.

    Attributes:
        config: The run configuration.
        host: The host tools (Docker, ssh, git).
        driver: The agent driver.
        run_id: The run id (names the run and the results directory).
        progress: The sink of the live progress lines.
        state: The values one stage leaves for a later one, by `STATE_*` key.
    """

    config: RunConfig
    host: Host
    driver: AgentDriver
    run_id: str
    progress: Callable[[str], None] = print
    state: dict[str, object] = field(default_factory=dict)

    @property
    def run_dir(self) -> Path:
        """Return the run directory (the only mount of the container)."""
        result = self.config.run_dir(self.run_id)
        return result

    @property
    def results_dir(self) -> Path:
        """Return the results directory (never mounted)."""
        result = self.config.results_dir(self.run_id)
        return result


#: The signature of a stage function.
StageFunction = Callable[[RunContext], StageOutcome]


@dataclass(frozen=True)
class Stage:
    """One replaceable step of the pipeline.

    Attributes:
        name: The stage name (one of the `STAGE_*` values).
        run: The stage function.
        always: True when the stage also runs after an earlier failure.
    """

    name: str
    run: StageFunction
    always: bool = False


@dataclass(frozen=True)
class PipelineResult:
    """The outcome of one pipeline run.

    Attributes:
        verdict: One of the `VERDICT_*` values.
        stages: The recorded outcome of every stage, in order.
    """

    verdict: str
    stages: list[StageResult]


def stage_preflight(context: RunContext) -> StageOutcome:
    """Run the host preflight and keep its record (run-order step 1)."""
    assert isinstance(context, RunContext), type(context)
    checked = preflight.run_preflight(context.config, context.host)
    context.state[STATE_PREFLIGHT] = checked.to_json()
    context.state[STATE_COMMIT_SHA] = checked.data.get("commit_sha")
    if not checked.ok:
        result = StageOutcome(STATUS_FAILED, "; ".join(checked.problems))
        return result
    result = StageOutcome(STATUS_OK, f"commit {checked.data.get('commit_sha')}")
    return result


def stage_prepare_run(context: RunContext) -> StageOutcome:
    """Create and fill the run directory and its sibling results directory.

    Run-order step 1, host side: the directories, the two clones of the
    commit under test, the fixtures copy and the scratch repository. An
    existing run directory is an error (a run never reuses one).
    """
    assert isinstance(context, RunContext), type(context)
    commit_sha = context.state.get(STATE_COMMIT_SHA)
    if not isinstance(commit_sha, str) or not commit_sha:
        raise RuntimeError("no commit to clone (the preflight stage must resolve --ref first)")
    repo_root = context.config.repo_root
    context.state[STATE_HOST_BASELINE] = container_checks.HostRepositoryBaseline(
        repo_root, container_checks.snapshot_host_repository(repo_root)
    )
    context.state[STATE_WORKSPACE] = workspace.prepare_workspace(
        context.host, context.config, context.run_id, commit_sha
    )
    context.state[STATE_CHECKOUT_BASELINE] = {
        name: checks.checkout_refs(context.host, context.run_dir / name)
        for name in (workspace.CHECKOUT_NAME, workspace.CLI_CHECKOUT_NAME)
    }
    result = StageOutcome(STATUS_OK, f"{context.run_dir} at {commit_sha}")
    return result


def stage_build_image(context: RunContext) -> StageOutcome:
    """Build the Claude Code image when `--build-image` is given, record the image ids."""
    assert isinstance(context, RunContext), type(context)
    config = context.config
    image_ids: dict[str, str | None] = {}
    context.state[STATE_IMAGE_IDS] = image_ids
    image_ids[config.plantuml_image] = environment.image_id(context.host, config.plantuml_image)
    if not config.build_image:
        image_ids[config.claude_image] = environment.image_id(context.host, config.claude_image)
        result = StageOutcome(STATUS_SKIPPED, f"--build-image not given; {image_ids[config.claude_image]}")
        return result
    context.progress(f"[{STAGE_BUILD_IMAGE}] docker build of {config.claude_image} (this can take minutes)")
    image_ids[config.claude_image] = environment.build_image(context.host, config)
    result = StageOutcome(STATUS_OK, f"{config.claude_image} {image_ids[config.claude_image]}")
    return result


def stage_start_environment(context: RunContext) -> StageOutcome:
    """Bring the Docker environment up (run-order steps 1 and 2, container side).

    The `Environment` is put into the state before the first Docker
    object is created, so the teardown stage removes whatever exists
    after a failure at any step.
    """
    assert isinstance(context, RunContext), type(context)
    live = environment.Environment(names=environment.resource_names(context.run_id), run_id=context.run_id)
    context.state[STATE_ENVIRONMENT] = live
    image_ids = context.state.get(STATE_IMAGE_IDS)
    if isinstance(image_ids, dict):
        live.image_ids = dict(image_ids)
    environment.start_environment(context.host, context.config, live, context.run_dir)
    context.state[STATE_ENVIRONMENT_READY] = True
    result = StageOutcome(
        STATUS_OK, f"{live.names.claude} up, {len(live.variables)} variables checked, {len(live.mcp_configs)} configs"
    )
    return result


def stage_teardown(context: RunContext) -> StageOutcome:
    """Remove the run's containers, network and token env file (also after a failure)."""
    assert isinstance(context, RunContext), type(context)
    live = context.state.get(STATE_ENVIRONMENT)
    if not isinstance(live, environment.Environment) or not live.started:
        result = StageOutcome(STATUS_SKIPPED, "nothing was started")
        return result
    found = environment.teardown(context.host, live)
    if found:
        result = StageOutcome(STATUS_FAILED, "; ".join(found))
        return result
    result = StageOutcome(STATUS_OK, f"removed {live.names.prefix}-*")
    return result


def write_result(context: RunContext, name: str, document: object) -> Path:
    """Write one result document into the results directory, as JSON.

    Args:
        context: The run context.
        name: The file name inside the results directory.
        document: The JSON document.

    Returns:
        The written file.

    Raises:
        OSError: The file cannot be written.
    """
    assert isinstance(context, RunContext), type(context)
    assert isinstance(name, str) and name.strip(), name
    result = report.write_json(context.results_dir / name, document)
    return result


def _named(items: list[str]) -> str:
    """Return item names for a one-line detail, shortened after `MAX_DETAIL_ITEMS`."""
    shown = ", ".join(items[:MAX_DETAIL_ITEMS])
    result = shown if len(items) <= MAX_DETAIL_ITEMS else f"{shown} and {len(items) - MAX_DETAIL_ITEMS} more"
    return result


def _client(context: RunContext) -> mcpclient.ContainerClient:
    """Return the runner's MCP client for the run's Claude Code container."""
    result = mcpclient.ContainerClient(context.host, environment.resource_names(context.run_id).claude)
    return result


def stage_discover_surface(context: RunContext) -> StageOutcome:
    """Read the registered surface of the commit under test (run-order step 3).

    The MCP surface through the runner's own client and the CLI surface
    from the help walk, both inside the Claude Code container. The
    surface is written to `surface.json`.
    """
    assert isinstance(context, RunContext), type(context)
    found = surface.discover_surface(context.host, environment.resource_names(context.run_id).claude)
    context.state[STATE_SURFACE] = found
    write_result(context, SURFACE_FILE_NAME, found.to_json())
    counts = found.counts()
    result = StageOutcome(
        STATUS_OK,
        f"{counts[surface.KIND_TOOL]} tools, {counts[surface.KIND_RESOURCE]} resources, "
        f"{counts[surface.KIND_RESOURCE_TEMPLATE]} resource templates, {counts[surface.KIND_PROMPT]} prompts, "
        f"{counts[surface.KIND_CLI]} CLI commands",
    )
    return result


def _planned(context: RunContext, spec: plans.CallSpec) -> PlannedCall:
    """Turn one call of the plans into a planned call, and keep its prompt as a result."""
    specs = context.state.setdefault(STATE_CALL_SPECS, {})
    assert isinstance(specs, dict), type(specs)
    if spec.name in specs:
        raise RuntimeError(f"two agent calls have the name {spec.name}")
    specs[spec.name] = spec
    prompt_file = context.results_dir / PROMPTS_DIR_NAME / f"{spec.name}{PROMPT_SUFFIX}"
    prompt_file.parent.mkdir(parents=True, exist_ok=True)
    prompt_file.write_text(spec.prompt, encoding="utf-8")
    result = PlannedCall(
        name=spec.name, prompt=spec.prompt, mcp_config=environment.mcp_config_path(context.run_dir, spec.server)
    )
    return result


def stage_load_plans(context: RunContext) -> StageOutcome:
    """Load the plan files, check the ownership and plan the seed call.

    The ownership check needs the plans and the surface, so it runs here,
    after the discovery and before the first agent call: an owned or
    exercised item that is not registered always fails the stage, and a
    registered item that no plan owns fails it while
    `RunConfig.enforce_ownership` is True. The outcome is written to
    `plans.json`.
    """
    assert isinstance(context, RunContext), type(context)
    found = context.state.get(STATE_SURFACE)
    if not isinstance(found, surface.Surface):
        raise RuntimeError("no surface was discovered (the discover_surface stage must run first)")
    config = context.config
    plan_set = plans.load_plan_set(config.plans_dir)
    selected = plan_set.selected(config.area)
    ownership = plans.check_ownership(plan_set, found, enforce=config.enforce_ownership)
    context.state[STATE_PLANS] = plan_set
    context.state[STATE_OWNERSHIP] = ownership
    write_result(
        context,
        PLANS_FILE_NAME,
        {
            "areas": list(plan_set.areas),
            "selected": [plan.area for plan in selected],
            "steps": {plan.area: [step.id for step in plan.steps] for plan in plan_set.plans},
            "owns": {plan.area: {kind: list(items) for kind, items in plan.owns.items()} for plan in plan_set.plans},
            "ownership": {
                "enforced": config.enforce_ownership,
                "problems": ownership.problems,
                "unowned": ownership.unowned,
            },
        },
    )
    if ownership.problems:
        detail = "; ".join(ownership.problems)
        if MAX_DETAIL_CHARS < len(detail):
            detail = f"{detail[:MAX_DETAIL_CHARS]}... ({PLANS_FILE_NAME} has the whole list)"
        result = StageOutcome(STATUS_FAILED, detail)
        return result
    context.state[STATE_SEED_CALL] = _planned(context, plans.build_calls(plan_set.seed)[0])
    context.state[STATE_AREA_CALLS] = []
    detail = f"{len(plan_set.plans)} plans, {sum(len(plan.steps) for plan in plan_set.plans)} steps"
    if config.area is not None:
        detail = f"{detail}; --area {config.area}"
    if ownership.unowned_count:
        detail = f"{detail}; {ownership.unowned_count} registered items have no owner (ownership not enforced)"
    result = StageOutcome(STATUS_OK, detail)
    return result


def stage_resolve_seed_ids(context: RunContext) -> StageOutcome:
    """Read the seed ids and plan the area calls (run-order step 5).

    The runner reads `list_<type>` through its own MCP client, finds each
    declared seed document by its title, fills the placeholders of the
    selected plans and plans one agent call per area (and server entry),
    or one per prompt step. The values are written to `seed-ids.json`.
    """
    assert isinstance(context, RunContext), type(context)
    plan_set = context.state.get(STATE_PLANS)
    if not isinstance(plan_set, plans.PlanSet):
        raise RuntimeError("no plans were loaded (the load_plans stage must run first)")
    values = seeds.resolve_seed_values(_client(context), plan_set.seed.documents)
    context.state[STATE_SEED_VALUES] = values
    write_result(context, SEED_IDS_FILE_NAME, values)
    planned: list[PlannedCall] = []
    for plan in plan_set.selected(context.config.area):
        if plan.area != AREA_SEED:
            planned.extend(_planned(context, spec) for spec in plans.build_calls(plan, values))
    context.state[STATE_AREA_CALLS] = planned
    result = StageOutcome(
        STATUS_OK, f"{len(plan_set.seed.documents)} seed documents resolved, {len(planned)} area calls planned"
    )
    return result


def run_planned_call(context: RunContext, planned: PlannedCall) -> AgentResult:
    """Run one planned call through the context's driver and record it.

    Args:
        context: The run context.
        planned: The planned call.

    Returns:
        The parsed result event of the call.

    Raises:
        RuntimeError: The driver's call produced no result event.
    """
    assert isinstance(context, RunContext), type(context)
    assert isinstance(planned, PlannedCall), type(planned)
    assert planned.name.strip()
    call = AgentCall(
        prompt=planned.prompt,
        cwd=context.run_dir / AGENT_CWD_NAME,
        mcp_config=planned.mcp_config or context.run_dir / DEFAULT_MCP_CONFIG_NAME,
        transcript_path=context.results_dir / TRANSCRIPTS_DIR_NAME / f"{planned.name}{TRANSCRIPT_SUFFIX}",
    )
    result = context.driver.run(call)
    recorded = context.state.setdefault(STATE_AGENT_RESULTS, {})
    assert isinstance(recorded, dict), type(recorded)
    recorded[planned.name] = result
    return result


def stage_seed_call(context: RunContext) -> StageOutcome:
    """Run the seed area call (run-order step 4)."""
    assert isinstance(context, RunContext), type(context)
    planned = context.state.get(STATE_SEED_CALL)
    if not isinstance(planned, PlannedCall):
        raise RuntimeError("no seed call was planned (the load_plans stage must set it)")
    agent_result = run_planned_call(context, planned)
    if agent_result.is_error:
        result = StageOutcome(STATUS_FAILED, f"the {planned.name} call ended with an error ({agent_result.subtype})")
        return result
    result = StageOutcome(STATUS_OK, f"{agent_result.num_turns} turns, {agent_result.duration_ms} ms")
    return result


def stage_area_calls(context: RunContext) -> StageOutcome:
    """Run one agent call per planned area, in plan order (run-order step 6).

    Every planned call runs even when an earlier one ended with an error
    or produced no result event at all (a crashed or killed `claude`, an
    API outage), so one run reports every area.
    """
    assert isinstance(context, RunContext), type(context)
    planned_calls = context.state.get(STATE_AREA_CALLS)
    if not isinstance(planned_calls, list):
        raise RuntimeError("no area calls were planned (the resolve_seed_ids stage must set them)")
    if not planned_calls:
        result = StageOutcome(STATUS_SKIPPED, "no area call is planned (only the seed area runs)")
        return result
    failed: list[str] = []
    for planned in planned_calls:
        assert isinstance(planned, PlannedCall), type(planned)
        context.progress(f"[{STAGE_AREA_CALLS}] {planned.name}")
        try:
            if run_planned_call(context, planned).is_error:
                failed.append(planned.name)
        except (RuntimeError, OSError) as error:
            context.progress(f"[{STAGE_AREA_CALLS}] {planned.name}: {error}")
            failed.append(f"{planned.name} (no result: {error})")
    if failed:
        result = StageOutcome(STATUS_FAILED, f"calls ended with an error: {', '.join(failed)}")
        return result
    result = StageOutcome(STATUS_OK, f"{len(planned_calls)} calls")
    return result


def collect_evidence(context: RunContext) -> list[coverage.CallEvidence]:
    """Read what every agent call of the scripted pass left behind.

    For each planned call whose transcript exists: its tool calls, its
    steps matched to those calls and checked (a slash-command call: its
    one step checked against the result event), and its result event.

    Raises:
        OSError: A transcript cannot be read.
    """
    assert isinstance(context, RunContext), type(context)
    specs = context.state.get(STATE_CALL_SPECS)
    agent_results = context.state.get(STATE_AGENT_RESULTS)
    result: list[coverage.CallEvidence] = []
    for spec in specs.values() if isinstance(specs, dict) else []:
        assert isinstance(spec, plans.CallSpec), type(spec)
        path = context.results_dir / TRANSCRIPTS_DIR_NAME / f"{spec.name}{TRANSCRIPT_SUFFIX}"
        if not path.is_file():
            continue
        agent_result = agent_results.get(spec.name) if isinstance(agent_results, dict) else None
        assert agent_result is None or isinstance(agent_result, AgentResult), type(agent_result)
        calls = transcript.read_calls(path)
        if spec.prompt_item is not None:
            steps = [transcript.check_prompt_step(spec.name, spec.steps[0], spec.server, agent_result, calls)]
        else:
            report = transcript.parse_agent_report(agent_result.result_text) if agent_result is not None else {}
            steps = transcript.match_steps(spec.name, spec.steps, calls, spec.server, report)
        result.append(coverage.CallEvidence(spec, tuple(calls), tuple(steps), agent_result))
    return result


def stage_coverage(context: RunContext) -> StageOutcome:
    """Match the steps to the transcripts and check the coverage (REQ-003).

    Writes `steps.json` (one entry per step of every call that ran:
    expected, actual from the transcript, the outcome per expression and
    the agent's own report) and `coverage.json` (covered and missing
    items per kind, with where each was exercised). The stage fails when
    the coverage check fails; whether a step's check passed is weighed by
    the `checks` stage (Phase 240), not here. Under `--area` the coverage
    is limited to the items that area owns. The stage also runs after a
    failed agent call, over the calls that did run; it is skipped when no
    agent call ran at all.
    """
    assert isinstance(context, RunContext), type(context)
    found = context.state.get(STATE_SURFACE)
    plan_set = context.state.get(STATE_PLANS)
    if not isinstance(found, surface.Surface) or not isinstance(plan_set, plans.PlanSet):
        result = StageOutcome(STATUS_SKIPPED, "no surface or no plans (an earlier stage failed)")
        return result
    evidence = collect_evidence(context)
    if not evidence:
        result = StageOutcome(STATUS_SKIPPED, "no agent call ran")
        return result
    context.state[STATE_EVIDENCE] = evidence
    step_results = [step for call in evidence for step in call.steps]
    context.state[STATE_STEP_RESULTS] = step_results
    write_result(context, STEPS_FILE_NAME, [step.to_json() for step in step_results])
    for call in evidence:
        matched = sum(step.status == transcript.STATUS_MATCHED for step in call.steps)
        passed = sum(step.check_ok for step in call.steps)
        context.progress(
            f"[{STAGE_COVERAGE}] {call.spec.name}: {matched} of {len(call.steps)} steps matched, {passed} checks ok"
        )
    computed = coverage.compute_coverage(
        found, plan_set, evidence, area=context.config.area, enforce_ownership=context.config.enforce_ownership
    )
    context.state[STATE_COVERAGE] = computed
    write_result(context, COVERAGE_FILE_NAME, computed.to_json())
    detail = f"{len(computed.covered())} of {len(computed.items)} items covered (scope: {computed.scope})"
    failing = computed.failing()
    if failing:
        never = [f"{item.kind} {item.item}" for item in failing if not item.other_areas]
        elsewhere = [
            f"{item.kind} {item.item} (by {', '.join(item.other_areas)}, owner {item.owner})"
            for item in failing
            if item.other_areas
        ]
        parts = [f"never exercised: {_named(never)}"] if never else []
        if elsewhere:
            parts.append(f"exercised only outside the owning area: {_named(elsewhere)}")
        result = StageOutcome(STATUS_FAILED, f"{detail}; {'; '.join(parts)}")
        return result
    tolerated = len(computed.missing())
    if tolerated:
        detail = f"{detail}; {tolerated} missing items have no owner (ownership not enforced)"
    result = StageOutcome(STATUS_OK, detail)
    return result


def check_context(context: RunContext) -> checkbase.CheckContext:
    """Build the context of the deterministic checks from the run's state."""
    assert isinstance(context, RunContext), type(context)
    state = context.state
    names = environment.resource_names(context.run_id)
    plan_set = state.get(STATE_PLANS)
    found = state.get(STATE_SURFACE)
    commit_sha = state.get(STATE_COMMIT_SHA)
    specs = state.get(STATE_CALL_SPECS)
    agent_results = state.get(STATE_AGENT_RESULTS)
    evidence = state.get(STATE_EVIDENCE)
    seed_values = state.get(STATE_SEED_VALUES)
    baseline = state.get(STATE_CHECKOUT_BASELINE)
    result = checkbase.CheckContext(
        host=context.host,
        config=context.config,
        run_id=context.run_id,
        run_dir=context.run_dir,
        results_dir=context.results_dir,
        container=names.claude,
        environment_ready=state.get(STATE_ENVIRONMENT_READY) is True,
        commit_sha=commit_sha if isinstance(commit_sha, str) else None,
        plan_set=plan_set if isinstance(plan_set, plans.PlanSet) else None,
        specs=dict(specs) if isinstance(specs, dict) else {},
        agent_results=dict(agent_results) if isinstance(agent_results, dict) else {},
        evidence=list(evidence) if isinstance(evidence, list) else [],
        seed_values=dict(seed_values) if isinstance(seed_values, dict) else {},
        surface=found if isinstance(found, surface.Surface) else None,
        checkout_baseline=dict(baseline) if isinstance(baseline, dict) else {},
        sidecars=(names.proxy, names.plantuml),
        network=names.network,
    )
    return result


def _counted(outcomes: list[checkbase.CheckOutcome]) -> str:
    """Return the one-line count of check outcomes, naming the failed ones."""
    counts: dict[str, int] = {}
    for item in outcomes:
        counts[item.status] = counts.get(item.status, 0) + 1
    result = ", ".join(f"{count} {status}" for status, count in sorted(counts.items()))
    failed = [item.name for item in outcomes if item.status == checkbase.CHECK_FAILED]
    if failed:
        result = f"{result} ({_named(failed)})"
    return result


def make_checks_stage(factory: Callable[[], list[checkbase.Check]] = checks.default_checks) -> StageFunction:
    """Return the `checks` stage function over the checks a factory returns.

    Args:
        factory: Returns the checks, in order (default: every check of
            Tasks 240.100 and 240.110).

    Returns:
        The stage function.
    """

    def run(context: RunContext) -> StageOutcome:
        assert isinstance(context, RunContext), type(context)
        if not isinstance(context.state.get(STATE_WORKSPACE), dict):
            result = StageOutcome(STATUS_SKIPPED, "nothing to check: the run directory was never prepared")
            return result
        found = check_context(context)
        outcomes = checkbase.run_checks(factory(), found, context.progress)
        context.state[STATE_CHECKS] = outcomes
        verdicts = found.cache.get(checks.CACHE_STEP_VERDICTS)
        if isinstance(verdicts, list):
            context.state[STATE_STEP_VERDICTS] = verdicts
        versions = found.cache.get(checks.CACHE_VERSIONS)
        if isinstance(versions, dict):
            context.state[STATE_VERSIONS] = versions
        write_result(context, CHECKS_FILE_NAME, [item.to_json() for item in outcomes])
        failed = any(item.status == checkbase.CHECK_FAILED for item in outcomes)
        result = StageOutcome(STATUS_FAILED if failed else STATUS_OK, f"{len(outcomes)} checks: {_counted(outcomes)}")
        return result

    return run


def stage_final_checks(context: RunContext) -> StageOutcome:
    """Compare the host repository with its snapshot of the run start (ACC-006, after the teardown)."""
    assert isinstance(context, RunContext), type(context)
    baseline = context.state.get(STATE_HOST_BASELINE)
    if not isinstance(baseline, container_checks.HostRepositoryBaseline):
        result = StageOutcome(STATUS_SKIPPED, "no snapshot of the host repository was taken")
        return result
    found = container_checks.check_host_repository(baseline)
    checkbase.write_outcome(context.results_dir, found)
    outcomes = context.state.setdefault(STATE_CHECKS, [])
    assert isinstance(outcomes, list), type(outcomes)
    outcomes.append(found)
    result = StageOutcome(STATUS_FAILED if found.status == checkbase.CHECK_FAILED else STATUS_OK, found.detail)
    return result


def _utc_now() -> str:
    result = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return result


def report_input(context: RunContext, verdict: str) -> report.ReportInput:
    """Collect what the report is built from."""
    assert isinstance(context, RunContext), type(context)
    state = context.state
    stage_results = state.get(STATE_STAGE_RESULTS)
    started = state.get(STATE_STARTED_MONOTONIC)
    live = state.get(STATE_ENVIRONMENT)
    found = state.get(STATE_SURFACE)
    image_ids = state.get(STATE_IMAGE_IDS)
    computed = state.get(STATE_COVERAGE)
    verdicts = state.get(STATE_STEP_VERDICTS)
    outcomes = state.get(STATE_CHECKS)
    versions = state.get(STATE_VERSIONS)
    opencode_summary = state.get(STATE_OPENCODE)
    base = check_context(context)
    keep = context.config.keep_run_dir
    preflight_data = state.get(STATE_PREFLIGHT)
    harness_tree = preflight_data.get("harness_tree") if isinstance(preflight_data, dict) else None
    result = report.ReportInput(
        run_id=context.run_id,
        config=context.config,
        verdict=verdict,
        commit_sha=base.commit_sha,
        harness_tree=dict(harness_tree) if isinstance(harness_tree, dict) else None,
        started_utc=str(state.get(STATE_STARTED_UTC) or ""),
        ended_utc=_utc_now(),
        wall_time_s=time.monotonic() - started if isinstance(started, float) else 0.0,
        stages=[
            report.StageRecord(item.name, item.outcome.status, item.outcome.detail, item.wall_time_s)
            for item in (stage_results if isinstance(stage_results, list) else [])
        ],
        plan_set=base.plan_set,
        specs=base.specs,
        agent_results=base.agent_results,
        step_verdicts=list(verdicts) if isinstance(verdicts, list) else None,
        checks=list(outcomes) if isinstance(outcomes, list) else [],
        coverage=computed if isinstance(computed, coverage.CoverageResult) else None,
        surface_counts=found.counts() if isinstance(found, surface.Surface) else {},
        image_ids=dict(image_ids) if isinstance(image_ids, dict) else {},
        variables=list(live.variables) if isinstance(live, environment.Environment) else [],
        versions=dict(versions) if isinstance(versions, dict) else {},
        run_dir_policy=run_dir_policy(keep, verdict),
        opencode=dict(opencode_summary) if isinstance(opencode_summary, dict) else None,
    )
    return result


def run_dir_policy(keep: bool, verdict: str) -> str:
    """Return what happens to the run directory after the report (Task 400.180).

    Args:
        keep: The value of `--keep-run-dir`.
        verdict: The verdict of the run.

    Returns:
        The policy text of the report: kept for `--keep-run-dir` and for
        every verdict but `pass` (the raw evidence survives), else the
        intent to remove it, which the `cleanup` stage replaces with the
        outcome of the removal (Task 300.140).
    """
    assert isinstance(keep, bool), type(keep)
    assert isinstance(verdict, str), type(verdict)
    if keep:
        result = "kept (--keep-run-dir)"
    elif verdict != VERDICT_PASS:
        result = f"kept (the run did not pass: {verdict})"
    else:
        result = RUN_DIR_TO_BE_REMOVED
    return result


def _write_report(context: RunContext, data: report.ReportInput, record: Path | None) -> dict[str, object]:
    """Write report.json, report.md and (when a path is given) the run record; return the report."""
    document = report.build_report(data)
    write_result(context, report.REPORT_JSON_NAME, document)
    (context.results_dir / report.REPORT_MD_NAME).write_text(report.render_markdown(document), encoding="utf-8")
    if record is not None:
        replacements, patterns = report.record_replacements(context.config, context.run_id, document)
        report.write_json(record, report.scrub(report.build_run_record(document), replacements, patterns))
    return document


def stage_report(context: RunContext) -> StageOutcome:
    """Write the report and the run record, then scan every result for the token (ACC-009).

    The verdict is the one of the stages so far; the token scan runs over
    the whole results directory and the run record after they are
    written, and a hit fails the run: the report and the record are
    written again with the scan's outcome, and a record that holds the
    token is deleted, so it can never be committed.
    """
    assert isinstance(context, RunContext), type(context)
    stage_results = context.state.get(STATE_STAGE_RESULTS)
    verdict = _verdict(stage_results if isinstance(stage_results, list) else [], _step_verdicts(context))
    data = report_input(context, verdict)
    record: Path | None = None
    if data.commit_sha is not None:
        date = (data.started_utc or _utc_now())[:10]
        record = report.record_path(context.config.out_dir, date, data.commit_sha, context.config.area, context.run_id)
        data.run_record = record.name
    _write_report(context, data, record)
    roots = {"results": context.results_dir}
    if record is not None:
        roots[record.name] = record
    try:
        scanned = container_checks.token_scan_outcome(container_checks.scan_for_token(context.config.token_file, roots))
    except (RuntimeError, OSError) as exc:
        scanned = checkbase.CheckOutcome(
            "token_scan", checkbase.CHECK_FAILED, f"the token scan failed: {type(exc).__name__}: {exc}"
        )
    data.token_scan = scanned
    leaked = scanned.status == checkbase.CHECK_FAILED
    if leaked:
        data.verdict = VERDICT_FAIL
        data.run_dir_policy = run_dir_policy(context.config.keep_run_dir, data.verdict)
        found = scanned.data.get("files_with_the_token")
        if record is not None and isinstance(found, dict) and record.name in found:
            record.unlink(missing_ok=True)
            record = None
            data.run_record = "deleted: it held the token"
    checkbase.write_outcome(context.results_dir, scanned)
    document = _write_report(context, data, record)
    context.state[STATE_REPORT_INPUT] = data
    context.state[STATE_REPORT_PATHS] = {
        "report_md": context.results_dir / report.REPORT_MD_NAME,
        "report_json": context.results_dir / report.REPORT_JSON_NAME,
        "record": record,
    }
    context.state[STATE_SUMMARY] = report.summary_lines(document, context.results_dir / report.REPORT_MD_NAME, record)
    status = STATUS_FAILED if leaked else STATUS_OK
    result = StageOutcome(status, f"verdict {data.verdict}; token scan: {scanned.detail}")
    return result


def stage_cleanup(context: RunContext) -> StageOutcome:
    """Remove the run directory after the report of a passing run, unless `--keep-run-dir` is given.

    The results directory (transcripts, check results, report) stays.
    The directory is kept when the report was not written, and when the
    run did not pass (`fail`, `incomplete`, `pass-with-review`), so the raw
    evidence survives (Task 400.180). A failed removal is a `warning`: it
    does not change the verdict. For a passing run the report, the run
    record and the summary are written again with the outcome of the
    removal (removed, or kept because the removal failed), in place of the
    intent the `report` stage wrote (Task 300.140).
    """
    assert isinstance(context, RunContext), type(context)
    if context.config.keep_run_dir:
        result = StageOutcome(STATUS_SKIPPED, f"--keep-run-dir given; {context.run_dir} is kept")
        return result
    if not isinstance(context.state.get(STATE_REPORT_PATHS), dict):
        result = StageOutcome(STATUS_SKIPPED, "the report was not written, so the run directory is kept")
        return result
    stage_results = context.state.get(STATE_STAGE_RESULTS)
    verdict = _verdict(stage_results if isinstance(stage_results, list) else [], _step_verdicts(context))
    if verdict != VERDICT_PASS:
        result = StageOutcome(STATUS_SKIPPED, f"the run did not pass ({verdict}); {context.run_dir} is kept")
        return result
    if not context.run_dir.exists():
        result = _restate_run_dir(context, RUN_DIR_ABSENT, StageOutcome(STATUS_SKIPPED, "no run directory"))
        return result
    try:
        shutil.rmtree(context.run_dir)
    except OSError as exc:
        error = f"{type(exc).__name__}: {exc}"
        result = _restate_run_dir(
            context,
            RUN_DIR_REMOVAL_FAILED.format(error=error),
            StageOutcome(STATUS_WARNING, f"the run directory could not be removed: {error}"),
        )
        return result
    result = _restate_run_dir(context, RUN_DIR_REMOVED, StageOutcome(STATUS_OK, f"removed {context.run_dir}"))
    return result


def _restate_run_dir(context: RunContext, policy: str, outcome: StageOutcome) -> StageOutcome:
    """Write the report, the run record and the summary again with the outcome of the removal.

    Args:
        context: The run context (the `report` stage has run).
        policy: The run directory text of the outcome.
        outcome: The outcome of the removal.

    Returns:
        The outcome, a `warning` when the report could not be written again.
    """
    data = context.state.get(STATE_REPORT_INPUT)
    paths = context.state.get(STATE_REPORT_PATHS)
    if not isinstance(data, report.ReportInput) or not isinstance(paths, dict):
        return outcome
    record = paths.get("record")
    record = record if isinstance(record, Path) else None
    data.run_dir_policy = policy
    try:
        document = _write_report(context, data, record)
    except OSError as exc:
        result = StageOutcome(
            STATUS_WARNING, f"{outcome.detail}; the report could not be written again: {type(exc).__name__}: {exc}"
        )
        return result
    context.state[STATE_SUMMARY] = report.summary_lines(document, context.results_dir / report.REPORT_MD_NAME, record)
    return outcome


def stage_opencode_check(context: RunContext) -> StageOutcome:
    """Run the OpenCode existence check on the oc-farm host (Phase 250, REQ-009, ACC-007).

    Skipped with `--skip-opencode`, and under `--area` of any area other
    than `harness` (the part needs the installed setup that only the
    harness area produces). Its inputs come from the results directory
    and the local repository only (see `opencode.py`); every result is
    written to `checks/opencode_*.json` and its summary is kept for the
    report.

    It is an `always` stage, so a failed step of the Claude Code part
    (e.g. an agent disagreement) does not hide the OpenCode result; it
    runs whenever the `harness_install` check verified the setup snapshot.
    It is skipped with the reason after Ctrl-C, and after an earlier failed
    stage that left no verified snapshot; without a verified snapshot and
    without an earlier failure it fails.
    """
    assert isinstance(context, RunContext), type(context)
    reason = opencode.skip_reason(context.config)
    if reason is not None:
        result = StageOutcome(STATUS_SKIPPED, reason)
        return result
    stage_results = context.state.get(STATE_STAGE_RESULTS)
    earlier = (
        [item for item in stage_results if isinstance(item, StageResult)] if isinstance(stage_results, list) else []
    )
    if any(item.outcome.detail == DETAIL_INTERRUPTED for item in earlier):
        result = StageOutcome(STATUS_SKIPPED, "not run: the run was interrupted")
        return result
    outcomes_so_far = context.state.get(STATE_CHECKS)
    verified = any(
        isinstance(item, checkbase.CheckOutcome)
        and item.name == checks.HARNESS_INSTALL_CHECK
        and item.status == checkbase.CHECK_OK
        for item in (outcomes_so_far if isinstance(outcomes_so_far, list) else [])
    )
    if not verified:
        failed = [item.name for item in earlier if item.outcome.status == STATUS_FAILED]
        detail = f"no setup snapshot verified by the {checks.HARNESS_INSTALL_CHECK} check"
        if failed:
            result = StageOutcome(STATUS_SKIPPED, f"not run: {detail} (stage {failed[0]} failed)")
            return result
        result = StageOutcome(STATUS_FAILED, detail)
        return result
    commit_sha = context.state.get(STATE_COMMIT_SHA)
    if not isinstance(commit_sha, str) or not commit_sha:
        raise RuntimeError("no commit under test (the preflight stage must resolve --ref first)")
    found = opencode.run_opencode_check(
        context.host, context.config, context.results_dir, commit_sha, context.run_id, context.progress
    )
    context.state[STATE_OPENCODE] = found.to_json()
    outcomes = context.state.setdefault(STATE_CHECKS, [])
    assert isinstance(outcomes, list), type(outcomes)
    outcomes.extend(found.checks)
    result = StageOutcome(STATUS_FAILED if found.failed else STATUS_OK, found.detail())
    return result


def default_stages() -> list[Stage]:
    """Return the stages of a run, in run order.

    Returns:
        A new list; replace entries with `replace_stage`.
    """
    result = [
        Stage(STAGE_PREFLIGHT, stage_preflight),
        Stage(STAGE_PREPARE_RUN, stage_prepare_run),
        Stage(STAGE_BUILD_IMAGE, stage_build_image),
        Stage(STAGE_START_ENVIRONMENT, stage_start_environment),
        Stage(STAGE_DISCOVER_SURFACE, stage_discover_surface),
        Stage(STAGE_LOAD_PLANS, stage_load_plans),
        Stage(STAGE_SEED_CALL, stage_seed_call),
        Stage(STAGE_RESOLVE_SEED_IDS, stage_resolve_seed_ids),
        Stage(STAGE_AREA_CALLS, stage_area_calls),
        Stage(STAGE_COVERAGE, stage_coverage, always=True),
        Stage(STAGE_CHECKS, make_checks_stage(), always=True),
        Stage(STAGE_TEARDOWN, stage_teardown, always=True),
        Stage(STAGE_OPENCODE_CHECK, stage_opencode_check, always=True),
        Stage(STAGE_FINAL_CHECKS, stage_final_checks, always=True),
        Stage(STAGE_REPORT, stage_report, always=True),
        Stage(STAGE_CLEANUP, stage_cleanup, always=True),
    ]
    return result


def replace_stage(stages: list[Stage], name: str, run: StageFunction) -> list[Stage]:
    """Return the stages with one stage's function replaced.

    Args:
        stages: The stages.
        name: The name of the stage to replace.
        run: The new stage function.

    Returns:
        A new list, same order and same `always` flags.

    Raises:
        KeyError: No stage has that name.
    """
    assert isinstance(stages, list), type(stages)
    assert isinstance(name, str), type(name)
    assert callable(run)
    if name not in [stage.name for stage in stages]:
        raise KeyError(name)
    result = [Stage(stage.name, run, stage.always) if stage.name == name else stage for stage in stages]
    return result


def _step_verdicts(context: RunContext) -> list[checks.StepVerdict]:
    """Return the step verdicts the `checks` stage left, or an empty list."""
    found = context.state.get(STATE_STEP_VERDICTS)
    result = [item for item in found if isinstance(item, checks.StepVerdict)] if isinstance(found, list) else []
    return result


def _verdict(results: list[StageResult], step_verdicts: list[checks.StepVerdict] | None = None) -> str:
    """Derive the verdict from the stage outcomes and the step verdicts.

    `fail` beats `incomplete`, which beats `pass-with-review`: a step to
    review never hides a failure, and it only turns a `pass` into a
    `pass-with-review`.
    """
    statuses = {entry.outcome.status for entry in results}  # a warning changes nothing
    result = VERDICT_PASS
    if STATUS_FAILED in statuses:
        result = VERDICT_FAIL
    elif STATUS_PLACEHOLDER in statuses:
        result = VERDICT_INCOMPLETE
    elif any(item.verdict == checks.STEP_REVIEW for item in step_verdicts or []):
        result = VERDICT_PASS_WITH_REVIEW
    return result


def run_pipeline(context: RunContext, stages: list[Stage]) -> PipelineResult:
    """Run the stages in order and derive the verdict.

    Args:
        context: The run context.
        stages: The stages, in run order.

    Returns:
        The verdict and the recorded outcome of every stage.
    """
    assert isinstance(context, RunContext), type(context)
    assert isinstance(stages, list) and stages, stages
    results: list[StageResult] = []
    context.state[STATE_STAGE_RESULTS] = results
    context.state.setdefault(STATE_STARTED_UTC, _utc_now())
    context.state.setdefault(STATE_STARTED_MONOTONIC, time.monotonic())
    failed_stage: str | None = None
    unexpected: BaseException | None = None
    for stage in stages:
        if failed_stage is not None and not stage.always:
            outcome = StageOutcome(STATUS_SKIPPED, f"not run: stage {failed_stage} failed")
            results.append(StageResult(stage.name, outcome, 0.0))
            context.progress(f"[{stage.name}] {outcome.status}: {outcome.detail}")
            continue
        start = time.monotonic()
        try:
            outcome = stage.run(context)
        except (RuntimeError, OSError) as exc:
            outcome = StageOutcome(STATUS_FAILED, f"{type(exc).__name__}: {exc}")
        except KeyboardInterrupt as exc:  # the owner stopped the run: tear down, then re-raise
            outcome = StageOutcome(STATUS_FAILED, DETAIL_INTERRUPTED)
            unexpected = unexpected or exc
        except Exception as exc:  # noqa: BLE001 -- a harness bug: finish the `always` stages, then re-raise
            outcome = StageOutcome(STATUS_FAILED, f"harness bug: {type(exc).__name__}: {exc}")
            unexpected = unexpected or exc
        results.append(StageResult(stage.name, outcome, time.monotonic() - start))
        context.progress(f"[{stage.name}] {outcome.status}: {outcome.detail}")
        if outcome.status == STATUS_FAILED and failed_stage is None:
            failed_stage = stage.name
    if unexpected is not None:
        raise unexpected
    result = PipelineResult(verdict=_verdict(results, _step_verdicts(context)), stages=results)
    return result
