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

"""The frame of the deterministic checks (Phase 240).

A check is a name plus one function `(CheckContext) -> CheckOutcome`. The
`CheckContext` holds everything a check may read: the host tools, the run
configuration, the run's directories, the plans, the agent calls and what
their transcripts left behind, the seed ids, the surface and the baselines
taken at the start of the run. It is built by the pipeline, so a check
never needs the pipeline, and a unit test builds one by hand.

`run_checks` runs the checks in order. Each outcome is written to
`<results>/checks/<name>.json` as soon as the check is done (REQ-006); a
check that raises `RuntimeError`/`OSError` is a failed check with the
error as its detail, and the next check still runs.

Scope: a check with an `area` belongs to that area (the optional-feature
proofs of ACC-014, the harness-install comparison). In a full run it
always runs; under `--area` it runs only when it belongs to that area,
else it is `skipped` with the reason, so the report shows it as a part
that did not run (ACC-011). A check that needs the running environment
is `skipped` when the environment never came up (the run has then failed
in an earlier stage anyway).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .config import RunConfig
from .coverage import CallEvidence
from .driver import AgentResult
from .host import Host
from .mcpclient import ContainerClient
from .plans import CallSpec, PlanSet
from .surface import Surface

CHECK_OK: str = "ok"
CHECK_FAILED: str = "failed"
CHECK_SKIPPED: str = "skipped"

#: Where a check runs (the report names it).
WHERE_HOST: str = "host"
WHERE_CONTAINER: str = "container"
WHERE_TRANSCRIPTS: str = "transcripts"
WHERE_SERVER: str = "server"

#: The directory of the check results inside the results directory.
CHECKS_DIR_NAME: str = "checks"
CHECK_SUFFIX: str = ".json"

#: The longest detail of one check outcome, in characters (the result file has all).
MAX_DETAIL_CHARS: int = 600

#: The most names listed in a check's one-line detail.
MAX_DETAIL_NAMES: int = 10


@dataclass
class CheckContext:
    """Everything a check may read.

    Attributes:
        host: The host tools.
        config: The run configuration.
        run_id: The run id.
        run_dir: The run directory (the container's only mount).
        results_dir: The results directory (never mounted).
        container: The name of the Claude Code container.
        environment_ready: True when the environment came up completely.
        commit_sha: The commit under test, or None.
        plan_set: The loaded plans, or None.
        specs: The planned agent calls by name.
        agent_results: The parsed result event per call name.
        evidence: What each call's transcript left behind.
        seed_values: The resolved seed placeholder values.
        surface: The discovered surface, or None.
        checkout_baseline: The refs of the two checkouts right after the clone.
        sidecars: The names of the two sidecar containers.
        network: The name of the run's internal network.
        cache: Values one check leaves for a later one (e.g. a server read).
    """

    host: Host
    config: RunConfig
    run_id: str
    run_dir: Path
    results_dir: Path
    container: str
    environment_ready: bool = False
    commit_sha: str | None = None
    plan_set: PlanSet | None = None
    specs: dict[str, CallSpec] = field(default_factory=dict)
    agent_results: dict[str, AgentResult] = field(default_factory=dict)
    evidence: list[CallEvidence] = field(default_factory=list)
    seed_values: dict[str, str] = field(default_factory=dict)
    surface: Surface | None = None
    checkout_baseline: dict[str, dict[str, str]] = field(default_factory=dict)
    sidecars: tuple[str, ...] = ()
    network: str = ""
    cache: dict[str, object] = field(default_factory=dict)

    @property
    def area(self) -> str | None:
        """Return the area of `--area`, or None for a full run."""
        result = self.config.area
        return result

    def client(self) -> ContainerClient:
        """Return the runner's MCP client for the run's container."""
        result = ContainerClient(self.host, self.container)
        return result


@dataclass(frozen=True)
class CheckOutcome:
    """The outcome of one check.

    Attributes:
        name: The check name.
        status: One of `CHECK_OK`, `CHECK_FAILED`, `CHECK_SKIPPED`.
        detail: A one-line explanation.
        data: The recorded facts (written to the check's result file).
        area: The area the check belongs to, or None for a run-wide check.
        where: Where the check ran (one of the `WHERE_*` values).
    """

    name: str
    status: str
    detail: str = ""
    data: dict[str, object] = field(default_factory=dict)
    area: str | None = None
    where: str = WHERE_HOST

    def to_json(self) -> dict[str, object]:
        """Return the outcome as a JSON document."""
        result: dict[str, object] = {
            "name": self.name,
            "status": self.status,
            "detail": self.detail,
            "area": self.area,
            "where": self.where,
            "data": self.data,
        }
        return result


@dataclass(frozen=True)
class Check:
    """One deterministic check.

    Attributes:
        name: The check name (unique; names the result file).
        run: The check function; it returns status, detail and data.
        where: Where the check runs.
        area: The area the check belongs to, or None for a run-wide check.
        needs_environment: True when the check needs the running container.
    """

    name: str
    run: Callable[[CheckContext], CheckOutcome]
    where: str = WHERE_HOST
    area: str | None = None
    needs_environment: bool = False


def outcome(status: str, detail: str = "", data: dict[str, object] | None = None) -> CheckOutcome:
    """Return a check outcome without a name (`run_checks` fills it in)."""
    assert status in (CHECK_OK, CHECK_FAILED, CHECK_SKIPPED), status
    result = CheckOutcome(name="", status=status, detail=detail, data=dict(data or {}))
    return result


def passed_or_failed(problems: list[str], ok_detail: str, data: dict[str, object] | None = None) -> CheckOutcome:
    """Return `ok` with `ok_detail` when there is no problem, else `failed` naming the problems."""
    assert isinstance(problems, list), type(problems)
    recorded = dict(data or {})
    recorded["problems"] = list(problems)
    if problems:
        result = outcome(CHECK_FAILED, named(problems, separator="; "), recorded)
        return result
    result = outcome(CHECK_OK, ok_detail, recorded)
    return result


def named(items: list[str], *, separator: str = ", ") -> str:
    """Return items for a one-line detail, shortened after `MAX_DETAIL_NAMES` items."""
    shown = separator.join(items[:MAX_DETAIL_NAMES])
    result = shown if len(items) <= MAX_DETAIL_NAMES else f"{shown} and {len(items) - MAX_DETAIL_NAMES} more"
    if MAX_DETAIL_CHARS < len(result):
        result = f"{result[:MAX_DETAIL_CHARS]}..."
    return result


def scope_reason(check: Check, context: CheckContext) -> str | None:
    """Return why a check does not run in this run, or None when it runs."""
    if check.area is not None and context.area is not None and check.area != context.area:
        result: str | None = f"not in the scope of this run (--area {context.area}); it belongs to {check.area}"
        return result
    if check.needs_environment and not context.environment_ready:
        result = "the environment did not come up (an earlier stage failed)"
        return result
    return None


def check_path(results_dir: Path, name: str) -> Path:
    """Return the result file of one check."""
    assert isinstance(results_dir, Path), type(results_dir)
    result = results_dir / CHECKS_DIR_NAME / f"{name}{CHECK_SUFFIX}"
    return result


def write_outcome(results_dir: Path, recorded: CheckOutcome) -> Path:
    """Write one check outcome into the results directory.

    Raises:
        OSError: The file cannot be written.
    """
    result = check_path(results_dir, recorded.name)
    result.parent.mkdir(parents=True, exist_ok=True)
    result.write_text(json.dumps(recorded.to_json(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return result


def run_check(check: Check, context: CheckContext) -> CheckOutcome:
    """Run one check (or skip it) and write its outcome.

    Args:
        check: The check.
        context: The check context.

    Returns:
        The outcome with the check's name, area and place.
    """
    assert isinstance(check, Check), type(check)
    assert isinstance(context, CheckContext), type(context)
    reason = scope_reason(check, context)
    if reason is not None:
        found = outcome(CHECK_SKIPPED, reason)
    else:
        try:
            found = check.run(context)
        except (RuntimeError, OSError) as exc:
            found = outcome(CHECK_FAILED, f"{type(exc).__name__}: {' '.join(str(exc).split())[:MAX_DETAIL_CHARS]}")
    result = CheckOutcome(
        name=check.name, status=found.status, detail=found.detail, data=found.data, area=check.area, where=check.where
    )
    write_outcome(context.results_dir, result)
    return result


def run_checks(
    checks: list[Check], context: CheckContext, progress: Callable[[str], None] | None = None
) -> list[CheckOutcome]:
    """Run the checks in order; each outcome is written as soon as it is known.

    Args:
        checks: The checks.
        context: The check context.
        progress: Called with one line per check, or None.

    Returns:
        One outcome per check, in order.
    """
    assert isinstance(checks, list), type(checks)
    names = [check.name for check in checks]
    assert len(names) == len(set(names)), names
    result: list[CheckOutcome] = []
    for check in checks:
        recorded = run_check(check, context)
        result.append(recorded)
        if progress is not None:
            progress(f"[check {recorded.name}] {recorded.status}: {recorded.detail}")
    return result
