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

"""The report, the run record and the terminal summary (Task 240.120).

`build_report` turns everything a run recorded into one JSON document,
`report.json` in the results directory. `render_markdown` renders the
same document as `report.md` for a human: the verdict and the scope at
the top, then the disagreements to review (the steps whose check held
while the agent reported FAIL; they make the verdict `pass-with-review`),
the stages (which failed, which were skipped and why), the
checks, the areas, every disagreement, the failed steps with expected
and actual, the prompts (ACC-016), every registered item with its result
and where it was exercised (ACC-003), and one row per step with expected
and actual (ACC-004).

`build_run_record` keeps the small part that is committed to compare
releases (`results/<date>-<short-sha>.json`): the verdict, the scope, the
result per area, the ids of the failed, the disagreeing and the
to-review steps, the skipped parts with reasons, the commit, the
versions, the image ids, the limits, the `_envregistry` states, wall time
and token usage per call and in total, and the counts. It holds no
transcript, no agent text, no secret, and no host path: `scrub` replaces
every host directory of the run with a placeholder, and the name of the
oc-farm host and every path on it (the oc-farm root with the instance's run
directory, the golden directory) with theirs (`remote_replacements`, owner
decision I1 of 2026-12-04).

Scope: a run with `--area` is a partial run. Its record says so in
`scope` (`full_run: false`, the area, the areas that did not run) and in
its file name (`...-area-<name>.json`), and the summary says "NOT a full
run", so it can never be mistaken for a full one.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .checkbase import CHECK_FAILED, CHECK_SKIPPED, CheckOutcome
from .checks import STEP_FAIL, STEP_PASS, STEP_REVIEW, StepVerdict
from .config import RunConfig
from .coverage import CoverageResult
from .driver import AgentResult
from .envrules import VariableState
from .opencode import CHECK_PREFIX as OPENCODE_CHECK_PREFIX
from .opencode import OC_FARM_ROOT
from .plans import STEP_PROMPT, CallSpec, PlanSet

#: The schema name of the report and the run record.
REPORT_SCHEMA: str = "agent-test-report/1"
RECORD_SCHEMA: str = "agent-test-run-record/1"

#: The file names of the report in the results directory.
REPORT_JSON_NAME: str = "report.json"
REPORT_MD_NAME: str = "report.md"

#: The suffix of a run record and the infix of a partial run's record.
RECORD_SUFFIX: str = ".json"
RECORD_AREA_INFIX: str = "-area-"

#: The length of the short commit SHA in a record name.
SHORT_SHA_CHARS: int = 8

#: The results of an area and of an item.
AREA_PASS: str = "pass"
AREA_PASS_WITH_REVIEW: str = "pass-with-review"
AREA_FAIL: str = "fail"
AREA_SKIPPED: str = "skipped"
AREA_NOT_JUDGED: str = "not judged"
ITEM_MISSING: str = "missing"
ITEM_EXERCISED: str = "exercised"

#: The stage statuses the report treats specially (the values of `pipeline`).
STAGE_FAILED: str = "failed"
STAGE_SKIPPED: str = "skipped"
STAGE_PLACEHOLDER: str = "placeholder"
STAGE_OPENCODE_CHECK: str = "opencode_check"

#: The OpenCode section of a report written before its stage ran.
OPENCODE_NOT_RUN: str = "not run"

#: The keys of the OpenCode section that stay in the report only (long lists).
OPENCODE_REPORT_ONLY_KEYS: tuple[str, ...] = ("commands",)

#: The usage fields summed into the token totals.
USAGE_FIELDS: tuple[str, ...] = (
    "input_tokens",
    "output_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
)

#: The longest cell text in a markdown table.
MAX_CELL_CHARS: int = 160

#: The most "exercised by" entries shown per item in report.md.
MAX_EXERCISES_SHOWN: int = 3

#: The placeholders of the host directories in a run record.
PLACEHOLDER_RESULTS: str = "<results>"
PLACEHOLDER_RUN: str = "<run>"
PLACEHOLDER_WORK: str = "<work>"
PLACEHOLDER_REPO: str = "<repo>"
PLACEHOLDER_OUT: str = "<out>"
PLACEHOLDER_TOKEN_FILE: str = "<token-file>"
PLACEHOLDER_HOME: str = "~"

#: The placeholders of the oc-farm host and its paths in a run record (owner
#: decision I1, 2026-12-04: a committed record names no ssh alias or host name
#: and no path on the oc-farm host).
PLACEHOLDER_OC_HOST: str = "<oc-host>"
PLACEHOLDER_OC_FARM: str = "<oc-farm>"
PLACEHOLDER_OC_GOLDEN_DIR: str = "<oc-golden-dir>"

#: The OpenCode check that records the golden directory in its `data.value`.
OPENCODE_GOLDEN_DIR_CHECK: str = f"{OPENCODE_CHECK_PREFIX}golden_dir"


@dataclass(frozen=True)
class StageRecord:
    """One stage's outcome, as the report sees it.

    Attributes:
        name: The stage name.
        status: The stage status.
        detail: The one-line detail.
        wall_time_s: The stage's wall time.
    """

    name: str
    status: str
    detail: str
    wall_time_s: float


@dataclass
class ReportInput:
    """Everything the report is built from.

    Attributes:
        run_id: The run id.
        config: The run configuration.
        verdict: The verdict.
        commit_sha: The commit under test, or None.
        harness_tree: The harness tree the run is measured with (Task 400.160):
            `commit` and `uncommitted_changes`, or None when the preflight
            did not record it.
        started_utc: The start of the run (ISO 8601, UTC).
        ended_utc: The time of the report (ISO 8601, UTC).
        wall_time_s: The wall time of the run up to the report.
        stages: The stage outcomes so far.
        plan_set: The plans, or None.
        specs: The planned agent calls by name.
        agent_results: The parsed result event per call name.
        step_verdicts: The step verdicts, or None when the steps were not judged.
        checks: The check outcomes.
        coverage: The coverage result, or None.
        surface_counts: The registered items per kind.
        image_ids: The image id per image reference.
        variables: The `_envregistry` states.
        versions: The versions the checks read.
        run_dir_policy: What happens to the run directory after the report.
        run_record: The file name of the run record, or "" when none is written.
        token_scan: The outcome of the token scan, or None while it is pending.
        opencode: The OpenCode part's summary (`opencode.OpenCodeSummary.to_json`),
            or None when its stage never ran.
    """

    run_id: str
    config: RunConfig
    verdict: str
    commit_sha: str | None = None
    harness_tree: dict[str, object] | None = None
    started_utc: str = ""
    ended_utc: str = ""
    wall_time_s: float = 0.0
    stages: list[StageRecord] = field(default_factory=list)
    plan_set: PlanSet | None = None
    specs: dict[str, CallSpec] = field(default_factory=dict)
    agent_results: dict[str, AgentResult] = field(default_factory=dict)
    step_verdicts: list[StepVerdict] | None = None
    checks: list[CheckOutcome] = field(default_factory=list)
    coverage: CoverageResult | None = None
    surface_counts: dict[str, int] = field(default_factory=dict)
    image_ids: dict[str, str | None] = field(default_factory=dict)
    variables: list[VariableState] = field(default_factory=list)
    versions: dict[str, object] = field(default_factory=dict)
    run_dir_policy: str = ""
    run_record: str = ""
    token_scan: CheckOutcome | None = None
    opencode: dict[str, object] | None = None


def token_totals(usage: dict[str, object]) -> dict[str, int]:
    """Return the token counts of one usage object, plus their total."""
    result = {name: int(value) for name in USAGE_FIELDS if isinstance(value := usage.get(name), int)}
    result["total"] = sum(result.values())
    return result


def _add(total: dict[str, int], part: dict[str, int]) -> None:
    for name, value in part.items():
        total[name] = total.get(name, 0) + value


def _call_rows(data: ReportInput) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for name, spec in data.specs.items():
        found = data.agent_results.get(name)
        result.append(
            {
                "name": name,
                "area": spec.area,
                "server": spec.server,
                "ran": found is not None,
                "is_error": found.is_error if found is not None else None,
                "num_turns": found.num_turns if found is not None else 0,
                "wall_time_s": round(found.wall_time_s, 1) if found is not None else 0.0,
                "duration_ms": found.duration_ms if found is not None else 0,
                "tokens": token_totals(found.usage) if found is not None else {"total": 0},
            }
        )
    return result


def _area_rows(data: ReportInput, calls: list[dict[str, object]]) -> list[dict[str, object]]:
    if data.plan_set is None:
        return []
    selected = {plan.area for plan in data.plan_set.selected(data.config.area)}
    result: list[dict[str, object]] = []
    for plan in data.plan_set.plans:
        own_calls = [call for call in calls if call["area"] == plan.area]
        tokens: dict[str, int] = {}
        for call in own_calls:
            tokens_of_call = call["tokens"]
            assert isinstance(tokens_of_call, dict)
            _add(tokens, tokens_of_call)
        row: dict[str, object] = {
            "area": plan.area,
            "calls": len(own_calls),
            "turns": sum(int(call["num_turns"]) for call in own_calls),
            "wall_time_s": round(sum(float(call["wall_time_s"]) for call in own_calls), 1),
            "tokens": tokens.get("total", 0),
        }
        if plan.area not in selected:
            row.update({"status": AREA_SKIPPED, "reason": f"--area {data.config.area}", "steps": 0})
            result.append(row)
            continue
        verdicts = [item for item in data.step_verdicts or [] if item.area == plan.area]
        failed = [item for item in verdicts if item.verdict == STEP_FAIL]
        review = [item for item in verdicts if item.verdict == STEP_REVIEW]
        status = AREA_NOT_JUDGED
        if data.step_verdicts is not None:
            status = AREA_FAIL if failed else (AREA_PASS_WITH_REVIEW if review else AREA_PASS)
        row.update(
            {
                "status": status,
                "reason": ""
                if data.step_verdicts is not None
                else "the steps were not judged (the checks did not run)",
                "steps": len(verdicts),
                "passed": sum(1 for item in verdicts if item.verdict == STEP_PASS),
                "review": len(review),
                "failed": len(failed),
                "disagreements": sum(1 for item in verdicts if item.disagreement is not None),
            }
        )
        result.append(row)
    return result


def _item_rows(data: ReportInput) -> list[dict[str, object]]:
    if data.coverage is None:
        return []
    by_item: dict[tuple[str | None, str | None], list[StepVerdict]] = {}
    for verdict in data.step_verdicts or []:
        by_item.setdefault((verdict.kind, verdict.item), []).append(verdict)
    result: list[dict[str, object]] = []
    for item in data.coverage.items:
        judged = [verdict for key, verdicts in by_item.items() if key[1] == item.item for verdict in verdicts]
        if not item.covered:
            status = ITEM_MISSING
        elif not judged:
            status = ITEM_EXERCISED
        else:
            found = {verdict.verdict for verdict in judged}
            status = STEP_FAIL if STEP_FAIL in found else (STEP_REVIEW if STEP_REVIEW in found else STEP_PASS)
        result.append(
            {
                "kind": item.kind,
                "item": item.item,
                "owner": item.owner,
                "result": status,
                "steps": len(judged),
                "exercised_by": [entry.to_json() for entry in item.exercised],
            }
        )
    return result


def _prompt_rows(data: ReportInput) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for verdict in data.step_verdicts or []:
        if verdict.kind != STEP_PROMPT:
            continue
        found = data.agent_results.get(verdict.call)
        text = verdict.actual_text or ""
        result_line = next((line for line in reversed(text.splitlines()) if line.startswith("RESULT:")), "")
        result.append(
            {
                "prompt": verdict.item,
                "step": verdict.step_id,
                "call": verdict.call,
                "invoked": found is not None and not found.is_error,
                "result": verdict.verdict,
                "reason": verdict.reason,
                "result_line": result_line,
                "failed_checks": list(verdict.failed_checks),
            }
        )
    return result


def _skipped_parts(data: ReportInput, areas: list[dict[str, object]]) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    for stage in data.stages:
        if stage.status in (STAGE_SKIPPED, STAGE_PLACEHOLDER):
            result.append({"part": f"stage {stage.name}", "reason": stage.detail})
    for check in data.checks:
        if check.status == CHECK_SKIPPED:
            result.append({"part": f"check {check.name}", "reason": check.detail})
    for area in areas:
        if area["status"] == AREA_SKIPPED:
            result.append({"part": f"area {area['area']}", "reason": str(area["reason"])})
    return result


def _opencode_section(data: ReportInput) -> dict[str, object]:
    """Return the OpenCode part of the report (ACC-007).

    The stage's own summary when it ran; else the stage's skipped entry
    with its reason (`--skip-opencode`, not a full run, an earlier stage
    failed), or `not run` when the report is written before the stage.
    """
    if data.opencode is not None:
        result = dict(data.opencode)
        return result
    stage = next((item for item in data.stages if item.name == STAGE_OPENCODE_CHECK), None)
    if stage is None:
        result = {"status": OPENCODE_NOT_RUN, "reason": "the stage did not run before this report"}
        return result
    result = {"status": stage.status, "reason": stage.detail}
    return result


def _opencode_record(section: object) -> dict[str, object] | None:
    """Return the OpenCode part of the run record: the report's section without the long lists."""
    if not isinstance(section, dict):
        return None
    result = {key: value for key, value in section.items() if key not in OPENCODE_REPORT_ONLY_KEYS}
    checks = section.get("checks")
    if isinstance(checks, list):
        result["checks"] = [
            {"name": item.get("name"), "status": item.get("status"), "detail": item.get("detail")}
            for item in checks
            if isinstance(item, dict)
        ]
    return result


def scope_statement(config: RunConfig, plan_set: PlanSet | None) -> str:
    """Return the one sentence that states the scope of a run."""
    if config.area is None:
        count = len(plan_set.plans) if plan_set is not None else 0
        result = f"full run: all {count} areas" if count else "full run"
    else:
        result = (
            f"PARTIAL run (--area {config.area}): only the seed area and {config.area} ran; "
            "the coverage and the proofs are limited to that area; this is NOT a full run"
        )
    if not config.enforce_ownership:
        result = f"{result}; ownership NOT enforced (--no-enforce-ownership)"
    return result


def build_report(data: ReportInput) -> dict[str, object]:
    """Build the report document (`report.json`).

    Args:
        data: The report input.

    Returns:
        The report as a JSON document.
    """
    assert isinstance(data, ReportInput), type(data)
    config = data.config
    calls = _call_rows(data)
    areas = _area_rows(data, calls)
    tokens: dict[str, int] = {}
    for call in calls:
        part = call["tokens"]
        assert isinstance(part, dict)
        _add(tokens, part)
    verdicts = data.step_verdicts or []
    failed_steps = [item for item in verdicts if item.verdict == STEP_FAIL]
    review_steps = [item for item in verdicts if item.verdict == STEP_REVIEW]
    selected = [plan.area for plan in data.plan_set.selected(config.area)] if data.plan_set is not None else []
    result: dict[str, object] = {
        "schema": REPORT_SCHEMA,
        "run_id": data.run_id,
        "verdict": data.verdict,
        "scope": {
            "full_run": config.area is None,
            "area": config.area,
            "statement": scope_statement(config, data.plan_set),
            "areas_run": selected,
            "ownership_enforced": config.enforce_ownership,
        },
        "ref": config.ref,
        "commit_sha": data.commit_sha,
        "harness_tree": dict(data.harness_tree) if data.harness_tree is not None else None,
        "started_utc": data.started_utc,
        "ended_utc": data.ended_utc,
        "wall_time_s": {
            "total": round(data.wall_time_s, 1),
            "agent_calls": round(sum(float(call["wall_time_s"]) for call in calls), 1),
        },
        "versions": {**data.versions, "harness_python": sys.version.split()[0]},
        "images": {
            "claude_code": {"ref": config.claude_image, "id": data.image_ids.get(config.claude_image)},
            "plantuml": {"ref": config.plantuml_image, "id": data.image_ids.get(config.plantuml_image)},
        },
        "limits": {"memory": config.memory_limit, "cpus": config.cpu_limit, "pids": config.pids_limit},
        "egress_allowlist": list(config.egress_allowlist),
        "variables": [
            {
                "name": item.name,
                "rule": item.rule,
                "expected": item.expected,
                "state": item.state,
                "problem": item.problem,
            }
            for item in data.variables
        ],
        "surface": dict(data.surface_counts),
        "stages": [
            {"name": item.name, "status": item.status, "wall_time_s": round(item.wall_time_s, 1), "detail": item.detail}
            for item in data.stages
        ],
        "failed_stages": [item.name for item in data.stages if item.status == STAGE_FAILED],
        "checks": [item.to_json() for item in data.checks],
        "failed_checks": [item.name for item in data.checks if item.status == CHECK_FAILED],
        "token_scan": data.token_scan.to_json() if data.token_scan is not None else {"status": "pending"},
        "skipped": _skipped_parts(data, areas),
        "opencode": _opencode_section(data),
        "areas": areas,
        "calls": calls,
        "tokens": tokens,
        "coverage": data.coverage.to_json() if data.coverage is not None else None,
        "step_counts": {
            "judged": data.step_verdicts is not None,
            "total": len(verdicts),
            "passed": sum(1 for item in verdicts if item.verdict == STEP_PASS),
            "review": len(review_steps),
            "failed": len(failed_steps),
            "disagreements": sum(1 for item in verdicts if item.disagreement is not None),
        },
        "disagreements": [item.to_json() for item in verdicts if item.disagreement is not None],
        "review_steps": [item.to_json() for item in review_steps],
        "failed_steps": [item.to_json() for item in failed_steps],
        "prompts": _prompt_rows(data),
        "items": _item_rows(data),
        "steps": [item.to_json() for item in verdicts],
        "run_dir": data.run_dir_policy,
        "run_record": data.run_record,
    }
    return result


def build_run_record(report: dict[str, object]) -> dict[str, object]:
    """Return the small run record of a report (committed to compare releases).

    No transcript, no agent text, no step texts: the record keeps the
    verdict, the scope, the per-area and per-call numbers, the versions,
    the images, the variables and the counts.
    """
    assert isinstance(report, dict), type(report)
    coverage = report.get("coverage")
    coverage_summary: dict[str, object] | None = None
    if isinstance(coverage, dict):
        coverage_summary = {
            "scope": coverage.get("scope"),
            "counts": coverage.get("counts"),
            "per_kind": {
                kind: {
                    "registered": entry.get("registered"),
                    "in_scope": entry.get("in_scope"),
                    "missing": entry.get("missing"),
                }
                for kind, entry in (coverage.get("kinds") or {}).items()
                if isinstance(entry, dict)
            },
            "failing": coverage.get("failing"),
        }
    disagreements = report.get("disagreements") or []
    failed_steps = report.get("failed_steps") or []
    review_steps = report.get("review_steps") or []
    assert isinstance(disagreements, list) and isinstance(failed_steps, list) and isinstance(review_steps, list)
    result: dict[str, object] = {
        "schema": RECORD_SCHEMA,
        "run_id": report.get("run_id"),
        "verdict": report.get("verdict"),
        "scope": report.get("scope"),
        "ref": report.get("ref"),
        "commit_sha": report.get("commit_sha"),
        "harness_tree": report.get("harness_tree"),
        "started_utc": report.get("started_utc"),
        "ended_utc": report.get("ended_utc"),
        "wall_time_s": report.get("wall_time_s"),
        "versions": report.get("versions"),
        "images": report.get("images"),
        "limits": report.get("limits"),
        "egress_allowlist": report.get("egress_allowlist"),
        "variables": [
            {
                "name": item.get("name"),
                "rule": item.get("rule"),
                "state": item.get("state"),
                "problem": item.get("problem"),
            }
            for item in report.get("variables") or []
            if isinstance(item, dict)
        ],
        "surface": report.get("surface"),
        "coverage": coverage_summary,
        "steps": {
            **(report.get("step_counts") or {}),
            "failed_steps": [
                {"step": item.get("step"), "reason": item.get("reason")}
                for item in failed_steps
                if isinstance(item, dict)
            ],
            "disagreement_steps": [
                {"step": item.get("step"), "kind": item.get("disagreement")}
                for item in disagreements
                if isinstance(item, dict)
            ],
            "review_steps": [
                {"step": item.get("step"), "call": item.get("call"), "kind": item.get("disagreement")}
                for item in review_steps
                if isinstance(item, dict)
            ],
        },
        "areas": report.get("areas"),
        "calls": report.get("calls"),
        "tokens": report.get("tokens"),
        "stages": [
            {
                "name": item.get("name"),
                "status": item.get("status"),
                "wall_time_s": item.get("wall_time_s"),
                "detail": item.get("detail"),
            }
            for item in report.get("stages") or []
            if isinstance(item, dict)
        ],
        "checks": [
            {
                "name": item.get("name"),
                "status": item.get("status"),
                "area": item.get("area"),
                "where": item.get("where"),
                "detail": item.get("detail"),
            }
            for item in report.get("checks") or []
            if isinstance(item, dict)
        ],
        "token_scan": report.get("token_scan"),
        "skipped": report.get("skipped"),
        "opencode": _opencode_record(report.get("opencode")),
        "run_dir": report.get("run_dir"),
    }
    return result


def host_replacements(config: RunConfig, run_id: str) -> list[tuple[str, str]]:
    """Return the host directories of a run with their placeholders, longest first."""
    pairs = [
        (config.results_dir(run_id), PLACEHOLDER_RESULTS),
        (config.run_dir(run_id), PLACEHOLDER_RUN),
        (config.work_root, PLACEHOLDER_WORK),
        (config.out_dir, PLACEHOLDER_OUT),
        (config.token_file, PLACEHOLDER_TOKEN_FILE),
        (config.repo_root, PLACEHOLDER_REPO),
        (Path.home(), PLACEHOLDER_HOME),
    ]
    found: dict[str, str] = {}
    for path, placeholder in pairs:
        for form in {str(path), str(path.expanduser().resolve())}:
            if form and form != "/" and form not in found:
                found[form] = placeholder
    result = sorted(found.items(), key=lambda pair: len(pair[0]), reverse=True)
    return result


def _golden_dirs(document: dict[str, object]) -> list[str]:
    """Return every golden directory value the OpenCode checks of a report recorded."""
    opencode = document.get("opencode")
    sections = [document.get("checks"), opencode.get("checks") if isinstance(opencode, dict) else None]
    found: list[str] = []
    for checks in sections:
        for item in checks if isinstance(checks, list) else []:
            if not isinstance(item, dict) or item.get("name") != OPENCODE_GOLDEN_DIR_CHECK:
                continue
            data = item.get("data")
            value = data.get("value") if isinstance(data, dict) else None
            if isinstance(value, str) and value.strip():
                found.append(value)
    result = list(dict.fromkeys(found))
    return result


def remote_replacements(config: RunConfig, document: dict[str, object]) -> list[tuple[str, str]]:
    """Return the paths on the oc-farm host with their placeholders (owner decision I1).

    The golden directory (from `--oc-golden-dir` or as the OpenCode part
    recorded it, also in its `~` form) and the oc-farm root, under which
    every instance's run directory and clone lie. The host name itself is
    replaced by `host_pattern`, as a whole word only.

    Args:
        config: The run configuration.
        document: The report document (`build_report`).
    """
    assert isinstance(document, dict), type(document)
    pairs: list[tuple[str, str]] = [(OC_FARM_ROOT, PLACEHOLDER_OC_FARM)]
    values = [*_golden_dirs(document), *([config.oc_golden_dir] if config.oc_golden_dir else [])]
    home = str(Path.home())
    for value in dict.fromkeys(values):
        pairs.append((value, PLACEHOLDER_OC_GOLDEN_DIR))
        if value.startswith(f"{home}/"):
            pairs.append((f"{PLACEHOLDER_HOME}{value[len(home) :]}", PLACEHOLDER_OC_GOLDEN_DIR))
    result = sorted(dict(pairs).items(), key=lambda pair: len(pair[0]), reverse=True)
    return result


def host_pattern(config: RunConfig) -> re.Pattern[str] | None:
    """Return the pattern of the oc-farm host name as a whole word, or None without `--oc-host`."""
    host = (config.oc_host or "").strip()
    if not host:
        return None
    result = re.compile(rf"(?<![\w.-]){re.escape(host)}(?![\w-])")
    return result


def scrub(
    value: object, replacements: list[tuple[str, str]], patterns: list[tuple[re.Pattern[str], str]] | None = None
) -> object:
    """Return a JSON value with every host directory replaced by its placeholder.

    Args:
        value: The JSON value.
        replacements: Exact texts and their placeholders, longest first.
        patterns: Patterns and their placeholders, applied after the texts
            (the oc-farm host name as a whole word).
    """
    if isinstance(value, str):
        text = value
        for raw, placeholder in replacements:
            text = text.replace(raw, placeholder)
        for pattern, placeholder in patterns or []:
            text = pattern.sub(placeholder, text)
        return text
    if isinstance(value, dict):
        result_dict = {
            str(scrub(key, replacements, patterns)): scrub(item, replacements, patterns) for key, item in value.items()
        }
        return result_dict
    if isinstance(value, list):
        result_list = [scrub(item, replacements, patterns) for item in value]
        return result_list
    return value


def record_replacements(
    config: RunConfig, run_id: str, document: dict[str, object]
) -> tuple[list[tuple[str, str]], list[tuple[re.Pattern[str], str]]]:
    """Return everything `scrub` replaces in the run record: the host directories, the oc-farm paths, the host."""
    texts = dict(remote_replacements(config, document))
    texts.update({raw: placeholder for raw, placeholder in host_replacements(config, run_id) if raw not in texts})
    replacements = sorted(texts.items(), key=lambda pair: len(pair[0]), reverse=True)
    pattern = host_pattern(config)
    patterns = [(pattern, PLACEHOLDER_OC_HOST)] if pattern is not None else []
    result = (replacements, patterns)
    return result


def record_path(out_dir: Path, date: str, commit_sha: str | None, area: str | None, run_id: str) -> Path:
    """Return the file of a run record, free of a collision.

    The name is `<date>-<short sha>.json`, with `-area-<area>` for a
    partial run; when that file exists (a second run of one commit on one
    day), the run id is appended: `<date>-<short sha>-<run id>.json`.

    Args:
        out_dir: The directory of the run records.
        date: The UTC date of the run (`yyyy-MM-dd`).
        commit_sha: The commit under test, or None.
        area: The area of `--area`, or None.
        run_id: The run id.

    Returns:
        A path that does not exist yet.
    """
    assert isinstance(out_dir, Path), type(out_dir)
    short = (commit_sha or "unknown")[:SHORT_SHA_CHARS]
    stem = f"{date}-{short}"
    if area is not None:
        stem = f"{stem}{RECORD_AREA_INFIX}{area}"
    result = out_dir / f"{stem}{RECORD_SUFFIX}"
    if result.exists():
        result = out_dir / f"{stem}-{run_id}{RECORD_SUFFIX}"
    return result


def write_json(path: Path, document: object) -> Path:
    """Write a JSON document (indented, UTF-8, trailing newline)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


# -- report.md ------------------------------------------------------------------


def _cell(value: object) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split()).replace("|", "\\|")
    if MAX_CELL_CHARS < len(text):
        text = f"{text[:MAX_CELL_CHARS]}..."
    return text


def _table(headers: list[str], rows: list[list[object]]) -> list[str]:
    result = [f"| {' | '.join(headers)} |", f"| {' | '.join('---' for _ in headers)} |"]
    result += [f"| {' | '.join(_cell(value) for value in row)} |" for row in rows]
    return result


def _actual_text(step: dict[str, object]) -> str:
    actual = step.get("actual") if isinstance(step.get("actual"), dict) else {}
    assert isinstance(actual, dict)
    parts: list[str] = []
    if actual.get("is_error") is not None:
        parts.append(f"is_error {str(actual['is_error']).lower()}")
    if actual.get("exit_code") is not None:
        parts.append(f"exit {actual['exit_code']}")
    if actual.get("text"):
        parts.append(str(actual["text"]))
    result = "; ".join(parts) if parts else "(no actual value)"
    return result


def _failure_text(step: dict[str, object]) -> str:
    """Return why a failed step failed, for report.md."""
    failed = "; ".join(step.get("failed_checks") or [])  # type: ignore[arg-type]
    if failed:
        return failed
    if step.get("check_ok"):
        result = f"nothing in the check: it held; the step fails because the agent reported {step.get('agent_result')}"
        return result
    result = str(step.get("note") or "-")
    return result


def _harness_tree_line(tree: object) -> str:
    """Return the harness-tree line of report.md (Task 400.160)."""
    commit = tree.get("commit") if isinstance(tree, dict) else None
    changes = tree.get("uncommitted_changes") if isinstance(tree, dict) else None
    state = {True: "with uncommitted changes", False: "no uncommitted changes"}.get(changes, "changes unknown")
    result = f"- Harness tree (the plans): commit `{commit or 'unknown'}`, {state}"
    return result


def _coverage_line(coverage: dict[str, object] | None) -> str:
    """Return the coverage line of report.md."""
    counts = coverage.get("counts") if isinstance(coverage, dict) else None
    if not isinstance(counts, dict):
        return "- Coverage: not computed"
    result = (
        f"- Coverage (scope {coverage.get('scope')}): {counts.get('covered')} of {counts.get('in_scope')} items "
        f"exercised, {counts.get('missing')} missing, {counts.get('failing')} failing"
    )
    return result


def _opencode_lines(section: object) -> list[str]:
    """Render the OpenCode section of the report (ACC-007)."""
    if not isinstance(section, dict):
        return ["Not recorded."]
    status = str(section.get("status"))
    result = [f"- Status: {status}" + (f" ({section['reason']})" if section.get("reason") else "")]
    if status in (STAGE_SKIPPED, OPENCODE_NOT_RUN) or "checks" not in section:
        return result
    instance = section.get("instance") if isinstance(section.get("instance"), dict) else {}
    assert isinstance(instance, dict)
    mcp = section.get("mcp") if isinstance(section.get("mcp"), dict) else {}
    assert isinstance(mcp, dict)
    counts = section.get("counts") if isinstance(section.get("counts"), dict) else {}
    assert isinstance(counts, dict)
    inspect = section.get("inspect") if isinstance(section.get("inspect"), dict) else {}
    assert isinstance(inspect, dict)
    cleanup = section.get("cleanup") if isinstance(section.get("cleanup"), dict) else {}
    assert isinstance(cleanup, dict)
    result += [
        f"- Host `{section.get('oc_host')}`, instance `{instance.get('id')}`, container `{instance.get('container')}`, "
        f"image `{inspect.get('image_id')}`, commit `{section.get('commit_sha')}`",
        f"- MCP entry `{mcp.get('entry')}`: {mcp.get('status')} after {mcp.get('waited_s')} s "
        f"({mcp.get('polls')} polls); its server process started after the checkout: "
        f"{mcp.get('started_after_checkout')}",
        f"- Served by the entry: {counts.get('resources_served')} resources (expected "
        f"{counts.get('resources_expected')}), {counts.get('templates_served')} resource templates (expected "
        f"{counts.get('templates_expected')}), {counts.get('prompts_served')} prompts as commands (expected "
        f"{counts.get('prompts_expected')})",
        f"- Installed harness files listed: commands {counts.get('commands_listed')} of "
        f"{counts.get('commands_expected')}, agents {counts.get('agents_listed')} of {counts.get('agents_expected')}, "
        f"skills {counts.get('skills_listed')} of {counts.get('skills_expected')}",
        f"- Sessions: {section.get('sessions')} (no model call is made)",
        f"- Instance hardening: CapDrop {inspect.get('cap_drop')}, no-new-privileges "
        f"{inspect.get('no_new_privileges')}, read-only root {inspect.get('read_only_root')}, memory "
        f"{inspect.get('memory')}, CPUs {inspect.get('cpus')}, pids {inspect.get('pids')}, published ports "
        f"{inspect.get('published_ports')}, {len(inspect.get('env_names') or [])} variable names, PyPI publishing "
        f"variables {inspect.get('pypi_publishing_variables')}",
        f"- Cleanup: {cleanup.get('status')} ({cleanup.get('detail')})",
        "",
    ]
    checks = [item for item in section.get("checks") or [] if isinstance(item, dict)]
    result += _table(
        ["check", "status", "detail"], [[item.get("name"), item.get("status"), item.get("detail")] for item in checks]
    )
    return result


def render_markdown(report: dict[str, object]) -> str:
    """Render the report document as markdown (`report.md`)."""
    scope = report.get("scope") if isinstance(report.get("scope"), dict) else {}
    assert isinstance(scope, dict)
    versions = report.get("versions") if isinstance(report.get("versions"), dict) else {}
    assert isinstance(versions, dict)
    images = report.get("images") if isinstance(report.get("images"), dict) else {}
    assert isinstance(images, dict)
    counts = report.get("step_counts") if isinstance(report.get("step_counts"), dict) else {}
    assert isinstance(counts, dict)
    tokens = report.get("tokens") if isinstance(report.get("tokens"), dict) else {}
    assert isinstance(tokens, dict)
    wall = report.get("wall_time_s") if isinstance(report.get("wall_time_s"), dict) else {}
    assert isinstance(wall, dict)
    coverage = report.get("coverage") if isinstance(report.get("coverage"), dict) else None
    review_steps = [item for item in report.get("review_steps") or [] if isinstance(item, dict)]
    lines = [f"# Agent acceptance test of specmgr: {str(report.get('verdict')).upper()}", ""]
    if review_steps:
        named_steps = ", ".join(f"`{item.get('step')}`" for item in review_steps)
        lines += [
            f"> **{len(review_steps)} disagreement(s) to review.** Every check passed, but for "
            f"{named_steps} the agent reported FAIL while the check "
            "held. These steps do not fail the run; read the agent's reason and the transcript value in "
            '"Disagreements to review" below.',
            "",
        ]
    lines += [
        f"- Scope: {scope.get('statement')}",
        f"- Run: `{report.get('run_id')}`, ref `{report.get('ref')}`, commit `{report.get('commit_sha')}`",
        _harness_tree_line(report.get("harness_tree")),
        f"- Time: {report.get('started_utc')} to {report.get('ended_utc')} (UTC), wall time {wall.get('total')} s, "
        f"of it {wall.get('agent_calls')} s in agent calls",
        f"- Versions: specmgr {versions.get('specmgr')}, "
        f"Claude Code {', '.join(versions.get('claude_code') or []) or '-'}, "
        f"Python in the container {versions.get('python')}, fastembed {versions.get('fastembed')}",
        f"- Images: Claude Code `{(images.get('claude_code') or {}).get('id')}`, "
        f"PlantUML `{(images.get('plantuml') or {}).get('id')}`",
        f"- Steps: {counts.get('passed')} of {counts.get('total')} passed, {counts.get('review', 0)} to review, "
        f"{counts.get('failed')} failed, {counts.get('disagreements')} disagreements"
        + ("" if counts.get("judged") else " (the steps were NOT judged: the checks did not run)"),
        _coverage_line(coverage),
        f"- Agent calls: {len(report.get('calls') or [])}, tokens {tokens.get('total', 0)} "
        f"(input {tokens.get('input_tokens', 0)}, output {tokens.get('output_tokens', 0)}, "
        f"cache creation {tokens.get('cache_creation_input_tokens', 0)}, "
        f"cache read {tokens.get('cache_read_input_tokens', 0)})",
        f"- Run directory: {report.get('run_dir')}",
        f"- Run record: {report.get('run_record') or 'not written'}",
        "",
    ]
    failed_stages = report.get("failed_stages") or []
    failed_checks = report.get("failed_checks") or []
    if failed_stages or failed_checks:
        lines += [
            "## What failed",
            "",
            f"- Failed stages: {', '.join(failed_stages) or 'none'}",
            f"- Failed checks: {', '.join(failed_checks) or 'none'}",
            "",
        ]
    lines += ["## Disagreements to review", ""]
    if review_steps:
        lines += [
            "The check of each step below held (its actual value from the transcript matched the expected "
            "result), but the agent reported FAIL. Such a step does not fail the step, the check or the run "
            "(owner decision 2026-11-30); it makes the verdict `pass-with-review` (exit code 3). Decide per "
            "step whether the agent saw a real problem the expressions miss.",
            "",
        ]
        lines += _table(
            ["step", "call", "item", "agent's reason", "actual from the transcript", "expected"],
            [
                [
                    item["step"],
                    item["call"],
                    item.get("item") or "-",
                    item.get("agent_actual") or "-",
                    _actual_text(item),
                    "; ".join(item.get("expected") or []) or "-",
                ]
                for item in review_steps
            ],
        )
        lines.append("")
    else:
        lines += ["None.", ""]
    lines += ["## Stages", ""]
    lines += _table(
        ["stage", "status", "s", "detail"],
        [[item["name"], item["status"], item["wall_time_s"], item["detail"]] for item in report.get("stages") or []],
    )
    lines += ["", "The `report` and `cleanup` stages run after this report is written (see the terminal summary)."]
    lines += ["", "## Checks", ""]
    lines += _table(
        ["check", "status", "area", "where", "detail"],
        [
            [item["name"], item["status"], item.get("area") or "-", item.get("where"), item["detail"]]
            for item in [*(report.get("checks") or []), report.get("token_scan") or {}]
            if isinstance(item, dict) and item.get("name")
        ],
    )
    skipped = [item for item in report.get("skipped") or [] if isinstance(item, dict)]
    lines += ["", "## Skipped parts", ""]
    areas_skipped = [
        str(item["part"]).removeprefix("area ") for item in skipped if str(item["part"]).startswith("area ")
    ]
    lines += [f"- {item['part']}: {item['reason']}" for item in skipped if not str(item["part"]).startswith("area ")]
    if areas_skipped:
        lines.append(f"- areas not run ({skipped[-1]['reason']}): {', '.join(areas_skipped)}")
    if not skipped:
        lines.append("- none")
    lines += ["", "## OpenCode part", ""]
    lines += _opencode_lines(report.get("opencode"))
    lines += ["", "## Areas", ""]
    lines += _table(
        ["area", "result", "steps", "passed", "to review", "failed", "disagreements", "calls", "turns", "s", "tokens"],
        [
            [
                item["area"],
                item["status"] + (f" ({item['reason']})" if item.get("reason") else ""),
                item.get("steps", 0),
                item.get("passed", "-"),
                item.get("review", "-"),
                item.get("failed", "-"),
                item.get("disagreements", "-"),
                item["calls"],
                item["turns"],
                item["wall_time_s"],
                item["tokens"],
            ]
            for item in report.get("areas") or []
        ],
    )
    disagreements = report.get("disagreements") or []
    lines += ["", "## Disagreements between the checks and the agent", ""]
    if disagreements:
        lines += _table(
            ["step", "call", "kind", "agent said", "agent's actual", "check", "actual from the transcript"],
            [
                [
                    item["step"],
                    item["call"],
                    item["disagreement"],
                    item["agent_result"],
                    item.get("agent_actual") or "",
                    "; ".join(item.get("failed_checks") or []) or ("ok" if item["check_ok"] else item.get("note", "")),
                    _actual_text(item),
                ]
                for item in disagreements
            ],
        )
    else:
        lines.append("None.")
    failed_steps = report.get("failed_steps") or []
    lines += ["", "## Failed steps", ""]
    if failed_steps:
        for item in failed_steps:
            lines += [
                f"### {item['step']} ({item['reason']})",
                "",
                f"- Call `{item['call']}`, item `{item['item']}`, agent said {item.get('agent_result') or '-'}",
                f"- Expected: {'; '.join(item.get('expected') or []) or '-'}",
                f"- Failed: {_failure_text(item)}",
                f"- Agent's actual: {_cell(item.get('agent_actual') or '-')}",
                f"- Actual: {_cell(_actual_text(item))}",
                "",
            ]
    else:
        lines += ["None.", ""]
    prompts = report.get("prompts") or []
    lines += ["## Prompts", ""]
    lines += (
        _table(
            ["prompt", "step", "invoked", "result", "RESULT line"],
            [[item["prompt"], item["step"], item["invoked"], item["result"], item["result_line"]] for item in prompts],
        )
        if prompts
        else ["No prompt step ran."]
    )
    lines += ["", "## Registered items", ""]
    items = report.get("items") or []
    if items:
        rows: list[list[object]] = []
        for item in items:
            exercised = item.get("exercised_by") or []
            shown = ", ".join(
                f"{entry.get('step') or entry.get('call')} ({entry.get('area')})"
                for entry in exercised[:MAX_EXERCISES_SHOWN]
            )
            if MAX_EXERCISES_SHOWN < len(exercised):
                shown = f"{shown} and {len(exercised) - MAX_EXERCISES_SHOWN} more"
            rows.append([item["kind"], item["item"], item.get("owner") or "-", item["result"], shown or "-"])
        lines += _table(["kind", "item", "owner", "result", "exercised by (step, area)"], rows)
    else:
        lines.append("Not computed.")
    lines += ["", "## Steps", ""]
    steps = report.get("steps") or []
    if steps:
        current = None
        for item in steps:
            if item["area"] != current:
                current = item["area"]
                lines += ["", f"### {current}", ""] if lines[-1] != "" else [f"### {current}", ""]
                lines += _table(["step", "item", "result", "expected", "actual"], [])
            shown = item["verdict"] if item["reason"] == "ok" else f"{item['verdict']} ({item['reason']})"
            cells = [item["step"], item.get("item") or "-", shown, "; ".join(item.get("expected") or [])]
            lines.append(f"| {' | '.join(_cell(value) for value in cells)} | {_cell(_actual_text(item))} |")
    else:
        lines.append("The steps were not judged.")
    variables = report.get("variables") or []
    lines += ["", "## `_envregistry` variables", ""]
    lines += _table(
        ["variable", "rule", "state", "problem"],
        [[item["name"], item.get("rule") or "-", item["state"], item.get("problem") or ""] for item in variables],
    )
    result = "\n".join(lines) + "\n"
    return result


def summary_lines(report: dict[str, object], report_md: Path, record: Path | None) -> list[str]:
    """Return the terminal summary of a run."""
    scope = report.get("scope") if isinstance(report.get("scope"), dict) else {}
    assert isinstance(scope, dict)
    counts = report.get("step_counts") if isinstance(report.get("step_counts"), dict) else {}
    assert isinstance(counts, dict)
    tokens = report.get("tokens") if isinstance(report.get("tokens"), dict) else {}
    assert isinstance(tokens, dict)
    wall = report.get("wall_time_s") if isinstance(report.get("wall_time_s"), dict) else {}
    assert isinstance(wall, dict)
    coverage = report.get("coverage") if isinstance(report.get("coverage"), dict) else {}
    assert isinstance(coverage, dict)
    covered = coverage.get("counts") if isinstance(coverage.get("counts"), dict) else {}
    assert isinstance(covered, dict)
    checks = [item for item in report.get("checks") or [] if isinstance(item, dict)]
    by_status: dict[str, int] = {}
    for item in checks:
        by_status[str(item.get("status"))] = by_status.get(str(item.get("status")), 0) + 1
    skipped = report.get("skipped") or []
    opencode = report.get("opencode") if isinstance(report.get("opencode"), dict) else {}
    assert isinstance(opencode, dict)
    result = [
        f"=== {str(report.get('verdict')).upper()} === {scope.get('statement')}",
        f"opencode: {opencode.get('status', OPENCODE_NOT_RUN)}"
        + (f" ({opencode['reason']})" if opencode.get("reason") else ""),
        f"stages failed: {', '.join(report.get('failed_stages') or []) or 'none'}",
        f"checks: {', '.join(f'{count} {status}' for status, count in sorted(by_status.items())) or 'none'}"
        + (f" (failed: {', '.join(report.get('failed_checks') or [])})" if report.get("failed_checks") else ""),
        f"steps: {counts.get('passed')} of {counts.get('total')} passed, {counts.get('review', 0)} to review, "
        f"{counts.get('failed')} failed, {counts.get('disagreements')} disagreements",
        f"coverage: {covered.get('covered')} of {covered.get('in_scope')} items (scope: {coverage.get('scope')})",
        f"agent calls: {len(report.get('calls') or [])}, {wall.get('agent_calls')} s; run {wall.get('total')} s; "
        f"tokens {tokens.get('total', 0)}",
        f"skipped parts: {len(skipped)}"
        + (
            f" ({', '.join(str(item.get('part')) for item in skipped[:6])}{' ...' if len(skipped) > 6 else ''})"
            if skipped
            else ""
        ),
        f"report: {report_md}",
        f"run record: {record if record is not None else 'not written'}",
        f"run directory: {report.get('run_dir')}",
    ]
    review_steps = [item for item in report.get("review_steps") or [] if isinstance(item, dict)]
    if review_steps:
        result[1:1] = [
            f"TO REVIEW: {len(review_steps)} step(s) where every check held but the agent reported FAIL: "
            f"{', '.join(str(item.get('step')) for item in review_steps)} "
            "(see 'Disagreements to review' in report.md)"
        ]
    return result
