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

"""The pipeline skeleton: an ordered list of replaceable stages (Task 200.120).

A run is `run_pipeline(context, stages)`. A stage is a name plus one
function `(RunContext) -> StageOutcome`; `default_stages()` returns the
stages in the run order of the plan's Design Notes, and a later phase
swaps a placeholder for its implementation with `replace_stage` without
touching the runner or any other stage.

What is real in Phase 200: `preflight`, `prepare_run` (the two run
directories only), `seed_call` and `area_calls` (they drive whatever
`AgentDriver` the context holds). Every other stage is a named
placeholder that does nothing and reports `placeholder`.

The verdict is honest about that: a run with a failed stage is `fail`, a
run in which a placeholder stage ran is `incomplete`, and only a run with
neither is `pass`. A stage fails by raising `RuntimeError`/`OSError` or by
returning a `failed` outcome; after a failure only the stages marked
`always` (teardown, report) still run. Any other exception type is a
harness bug: the `always` stages still run, then it propagates.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import preflight
from .config import RunConfig
from .driver import AgentCall, AgentDriver, AgentResult
from .host import Host

STATUS_OK: str = "ok"
STATUS_FAILED: str = "failed"
STATUS_SKIPPED: str = "skipped"
STATUS_PLACEHOLDER: str = "placeholder"

VERDICT_PASS: str = "pass"
VERDICT_FAIL: str = "fail"
VERDICT_INCOMPLETE: str = "incomplete"

STAGE_PREFLIGHT: str = "preflight"
STAGE_PREPARE_RUN: str = "prepare_run"
STAGE_BUILD_IMAGE: str = "build_image"
STAGE_START_ENVIRONMENT: str = "start_environment"
STAGE_DISCOVER_SURFACE: str = "discover_surface"
STAGE_LOAD_PLANS: str = "load_plans"
STAGE_SEED_CALL: str = "seed_call"
STAGE_RESOLVE_SEED_IDS: str = "resolve_seed_ids"
STAGE_AREA_CALLS: str = "area_calls"
STAGE_CHECKS: str = "checks"
STAGE_TEARDOWN: str = "teardown"
STAGE_OPENCODE_CHECK: str = "opencode_check"
STAGE_REPORT: str = "report"

#: `RunContext.state` keys the stages of this module read or write.
STATE_PREFLIGHT: str = "preflight"
STATE_COMMIT_SHA: str = "commit_sha"
STATE_SEED_CALL: str = "seed_call"
STATE_AREA_CALLS: str = "area_calls"
STATE_AGENT_RESULTS: str = "agent_results"

#: The name of the seed area (it always runs first).
AREA_SEED: str = "seed"

#: The agent's working directory inside the run directory.
AGENT_CWD_NAME: str = "agent-cwd"

#: The directory of the transcripts inside the results directory.
TRANSCRIPTS_DIR_NAME: str = "transcripts"

#: The suffix of a transcript file (`<call name>.ndjson`).
TRANSCRIPT_SUFFIX: str = ".ndjson"

#: The stdio MCP config file a call uses unless its plan names another
#: (written by Task 210.120).
DEFAULT_MCP_CONFIG_NAME: str = "mcp-specmgr.json"

#: The seed prompt until the plan loader exists (Task 220.110).
PLACEHOLDER_SEED_PROMPT: str = "PLACEHOLDER: the seed area plan is not loaded yet (Task 220.110)."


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


def _placeholder(task: str) -> StageFunction:
    """Return a no-op stage function that names the task that fills it in."""

    def run(context: RunContext) -> StageOutcome:
        result = StageOutcome(STATUS_PLACEHOLDER, f"not implemented yet ({task})")
        return result

    return run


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
    """Create the run directory and its sibling results directory.

    Only the directories the call stages need exist after this stage; the
    clones, the fixtures and the scratch repository are Task 210.120. An
    existing run directory is an error (a run never reuses one).
    """
    assert isinstance(context, RunContext), type(context)
    context.run_dir.mkdir(parents=True, exist_ok=False)
    context.results_dir.mkdir(parents=True, exist_ok=False)
    (context.run_dir / AGENT_CWD_NAME).mkdir()
    (context.results_dir / TRANSCRIPTS_DIR_NAME).mkdir()
    result = StageOutcome(STATUS_OK, str(context.run_dir))
    return result


def stage_build_image(context: RunContext) -> StageOutcome:
    """Build the Claude Code image when `--build-image` is given (Task 210.100)."""
    assert isinstance(context, RunContext), type(context)
    if not context.config.build_image:
        result = StageOutcome(STATUS_SKIPPED, "--build-image not given")
        return result
    result = StageOutcome(STATUS_PLACEHOLDER, "not implemented yet (Task 210.100)")
    return result


def stage_load_plans(context: RunContext) -> StageOutcome:
    """Prepare the planned calls; a placeholder seed call until Task 220.110."""
    assert isinstance(context, RunContext), type(context)
    context.state[STATE_SEED_CALL] = PlannedCall(name=AREA_SEED, prompt=PLACEHOLDER_SEED_PROMPT)
    context.state[STATE_AREA_CALLS] = []
    result = StageOutcome(STATUS_PLACEHOLDER, "not implemented yet (Task 220.110)")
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

    Every planned call runs even when an earlier one ended with an error,
    so one run reports every area.
    """
    assert isinstance(context, RunContext), type(context)
    planned_calls = context.state.get(STATE_AREA_CALLS)
    if not isinstance(planned_calls, list) or not planned_calls:
        result = StageOutcome(STATUS_PLACEHOLDER, "no area call is planned yet (Tasks 220.110, 230.110)")
        return result
    failed: list[str] = []
    for planned in planned_calls:
        assert isinstance(planned, PlannedCall), type(planned)
        context.progress(f"[{STAGE_AREA_CALLS}] {planned.name}")
        if run_planned_call(context, planned).is_error:
            failed.append(planned.name)
    if failed:
        result = StageOutcome(STATUS_FAILED, f"calls ended with an error: {', '.join(failed)}")
        return result
    result = StageOutcome(STATUS_OK, f"{len(planned_calls)} calls")
    return result


def stage_opencode_check(context: RunContext) -> StageOutcome:
    """Run the OpenCode existence check unless it is skipped (Phase 250)."""
    assert isinstance(context, RunContext), type(context)
    if context.config.skip_opencode:
        result = StageOutcome(STATUS_SKIPPED, "--skip-opencode given")
        return result
    result = StageOutcome(STATUS_PLACEHOLDER, "not implemented yet (Task 250.100)")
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
        Stage(STAGE_START_ENVIRONMENT, _placeholder("Tasks 210.110, 210.120")),
        Stage(STAGE_DISCOVER_SURFACE, _placeholder("Task 220.100")),
        Stage(STAGE_LOAD_PLANS, stage_load_plans),
        Stage(STAGE_SEED_CALL, stage_seed_call),
        Stage(STAGE_RESOLVE_SEED_IDS, _placeholder("Task 220.110")),
        Stage(STAGE_AREA_CALLS, stage_area_calls),
        Stage(STAGE_CHECKS, _placeholder("Tasks 240.100, 240.110")),
        Stage(STAGE_TEARDOWN, _placeholder("Tasks 210.110, 210.120"), always=True),
        Stage(STAGE_OPENCODE_CHECK, stage_opencode_check),
        Stage(STAGE_REPORT, _placeholder("Task 240.120"), always=True),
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


def _verdict(results: list[StageResult]) -> str:
    """Derive the verdict from the stage outcomes."""
    statuses = {entry.outcome.status for entry in results}
    result = VERDICT_PASS
    if STATUS_FAILED in statuses:
        result = VERDICT_FAIL
    elif STATUS_PLACEHOLDER in statuses:
        result = VERDICT_INCOMPLETE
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
    failed_stage: str | None = None
    unexpected: Exception | None = None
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
        except Exception as exc:  # noqa: BLE001 -- a harness bug: finish the `always` stages, then re-raise
            outcome = StageOutcome(STATUS_FAILED, f"harness bug: {type(exc).__name__}: {exc}")
            unexpected = unexpected or exc
        results.append(StageResult(stage.name, outcome, time.monotonic() - start))
        context.progress(f"[{stage.name}] {outcome.status}: {outcome.detail}")
        if outcome.status == STATUS_FAILED and failed_stage is None:
            failed_stage = stage.name
    if unexpected is not None:
        raise unexpected
    result = PipelineResult(verdict=_verdict(results), stages=results)
    return result
