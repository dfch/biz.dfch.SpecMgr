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

"""The checks that read the transcripts and the data directory (Task 240.100).

They run in the `checks` stage, after the coverage and before the
teardown (several need the running container). In order:

- `steps` -- the verdict of every step with the rule of REQ-007 (see
  `judge_step`); a step to review (`STEP_REVIEW`) does not fail it;
- `mcp_connected` -- every agent call had its MCP server entry connected;
- `seed_set` -- the seed set still exists and parses through the server,
  and the data directory holds the seed documents and nothing else;
- `leftover_fixtures` -- no parse-failure fixture is left (by fixed id);
- `lint` -- `specmgr lint --all` over every document (English and the
  language variants), in the container, with no layout violation;
- `language_variants` -- every language variant left in the data
  directory parses through the server;
- `checkouts` -- both checkouts are at the commit, clean and with the refs
  of the clone;
- `repositories` -- the only repositories in the run directory are the two
  checkouts and the scratch repository;
- `data_location` -- every document path a tool reported, and every row
  of every listing, is inside the run's data directory;
- `config` -- `specmgr://config` reports every base directory inside it;
- `versions` -- the Python of the container is 3.13, the specmgr version;
- the ACC-014 proofs `proof_plantuml`, `proof_similarity`, `proof_sse`,
  `proof_http`, each belonging to its area;
- `harness_install` -- every bundle file installed with its `sha256`.

The container checks of ACC-008 (`container_checks.py`) follow them in
`default_checks`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from . import container_checks, expressions, seeds
from .checkbase import (
    CHECK_FAILED,
    CHECK_OK,
    CHECK_SKIPPED,
    WHERE_CONTAINER,
    WHERE_HOST,
    WHERE_SERVER,
    WHERE_TRANSCRIPTS,
    Check,
    CheckContext,
    CheckOutcome,
    named,
    outcome,
    passed_or_failed,
)
from .config import CONTAINER_RUN_DIR, CONTAINER_UV_PYTHON
from .coverage import CallEvidence
from .environment import CONTAINER_LOG_DIR, MCP_ENTRY_HTTP, MCP_ENTRY_SSE
from .mcpclient import read_resource_request
from .host import Host
from .plans import STEP_PROMPT, Plan
from .transcript import CALL_MCP, REPORT_FAIL, REPORT_PASS, STATUS_MATCHED, StepResult
from .workspace import (
    AGENT_CWD_NAME,
    CHECKOUT_NAME,
    CLI_CHECKOUT_NAME,
    DATA_DOCS_PATH,
    DATA_FEAT_PATH,
    HARNESS_SETUP_NAME,
    SHARD_DIGITS,
)

#: The inputs of the OpenCode part inside the results directory (written by
#: `harness_install`, read by `opencode.py`): the snapshot of the installed
#: setup and the bundle's `path`/`sha256` list.
OPENCODE_INPUT_DIR_NAME: str = "opencode-input"

#: The check that writes and verifies the OpenCode part's setup snapshot.
HARNESS_INSTALL_CHECK: str = "harness_install"
OPENCODE_SETUP_SNAPSHOT_NAME: str = "harness-setup"
OPENCODE_BUNDLE_MANIFEST_NAME: str = "harness-bundle.json"

#: The verdict of one step. `STEP_REVIEW` is the relaxed-but-visible verdict
#: of an `unconfirmed_agent_failure` (the check held, the agent reported FAIL;
#: owner decision 2026-11-30): it does not fail the step, the check or the
#: run, and it makes the run's verdict `pass-with-review` instead of `pass`.
STEP_PASS: str = "pass"
STEP_FAIL: str = "fail"
STEP_REVIEW: str = "review"

#: Why a step has its verdict.
REASON_OK: str = "ok"
REASON_CHECK_FAILED: str = "check_failed"
REASON_MISSING: str = "missing"
REASON_NOT_RUN: str = "not_run"
REASON_NO_AGENT_REPORT: str = "no_agent_report"
REASON_AGENT_FALSE_PASS: str = "agent_false_pass"
REASON_UNCONFIRMED_AGENT_FAILURE: str = "unconfirmed_agent_failure"

#: The longest actual text in a step verdict, in characters.
MAX_VERDICT_TEXT_CHARS: int = 400

#: The file with every step verdict, inside the results directory.
STEP_VERDICTS_FILE_NAME: str = "step-verdicts.json"

#: The `cache` keys the checks leave for the pipeline and the report.
CACHE_STEP_VERDICTS: str = "step_verdicts"
CACHE_CONFIG: str = "config"
CACHE_VERSIONS: str = "versions"

#: The MCP status of a connected server entry in the `init` event.
MCP_STATUS_CONNECTED: str = "connected"

#: The data directory as the container sees it.
CONTAINER_DATA_DIR: str = f"{CONTAINER_RUN_DIR}/data"

#: The directory of the parse-failure fixtures (one broken document per domain).
PARSE_FAILURE_DIR_NAME: str = "parse-failure"

#: The broken REQ the `repair` prompt step copies into the data directory
#: (a plan fixture outside `parse-failure/`, with a fixed id of its own).
REPAIR_FIXTURE_NAME: str = "req-broken.md"

#: A type directory under `data/docs/` (a document type name, as in a plan's
#: `type`). `feat` documents live under `data/feat/`, never under `data/docs/`.
_TYPE_DIR = re.compile(r"[a-z]+")
_UNSHARDED_TYPE: str = "feat"

#: A language directory inside a domain's base directory.
_LANGUAGE_DIR = re.compile(r"[a-z]{2}")

#: The English language directory (feat-245: `docs/<type>/en/`).
ENGLISH_LANGUAGE: str = "en"

#: A shard directory inside a language directory (feat-245: the first two
#: lower-case hex digits of the document id).
_SHARD_DIR = re.compile(r"[0-9a-f]{2}")

#: The file suffix of a document, and the types with another suffix
#: (feat-275: `svg` documents are `.svg` files; every other type is markdown).
DOCUMENT_SUFFIX: str = ".md"
DOCUMENT_SUFFIXES: dict[str, str] = {"svg": ".svg"}


def document_suffix(document_type: str) -> str:
    """Return the file suffix of a document of a type (`.md`, `.svg` for `svg`)."""
    assert isinstance(document_type, str), type(document_type)
    result = DOCUMENT_SUFFIXES.get(document_type, DOCUMENT_SUFFIX)
    return result


#: The frontmatter id line of a fixture.
_ID_LINE = re.compile(r"^id:\s*['\"]?([^'\"\s]+)['\"]?\s*$", re.MULTILINE)

#: The text of a layout-violation line of `specmgr lint` (`✗ <path> (<type>): layout violation: ...`).
_LAYOUT_VIOLATION: str = "): layout violation: "

#: The summary line of `specmgr lint`.
_LINT_SUMMARY = re.compile(r"summary: linted=(\d+) failed=(\d+) skipped=(\d+)(?: layout=(\d+))?")

#: The command of the lint check (run in the server checkout, in the container).
LINT_COMMAND: tuple[str, ...] = ("uv", "run", "--frozen", "specmgr", "lint", "--all")
LINT_TIMEOUT_S: float = 600.0

#: The command that prints the Python version of the server checkout's environment.
PYTHON_VERSION_COMMAND: tuple[str, ...] = (
    "uv",
    "run",
    "--frozen",
    "python",
    "-c",
    "import sys; print(sys.version.split()[0])",
)
VERSIONS_TIMEOUT_S: float = 300.0

#: The page size of the listings the checks read.
LIST_PAGE_SIZE: int = seeds.LIST_PAGE_SIZE

#: The resources the checks read through the runner's client.
URI_CONFIG: str = "specmgr://config"
URI_VERSION: str = "specmgr://version"
URI_HARNESS_BUNDLE: str = "specmgr://harness-bundle"

#: The areas the optional-feature proofs and the harness comparison belong to.
AREA_PLANTUML: str = "plantuml"
AREA_SIMILARITY: str = "similarity"
AREA_TRANSPORTS: str = "transports"
AREA_HARNESS: str = "harness"

#: The tools the proofs read from the transcripts.
TOOL_VALIDATE_PLANTUML: str = "validate_plantuml"
SIMILARITY_TOOLS: tuple[str, ...] = ("find_related", "find_similar_text")

#: The `checked_by` values of a real PlantUML backend, and the `source_state` of a usable one.
REAL_PLANTUML_BACKENDS: tuple[str, ...] = ("jar", "bin", "url")
PLANTUML_SOURCE_OK: str = "ok"
PLANTUML_SELECTED_NONE: str = "none"

#: The key of the `{available: false}` result of the similarity tools.
SIMILARITY_UNAVAILABLE_KEY: str = "available"

#: The files the CLI steps are documented to leave in the CLI checkout (none:
#: every CLI step that writes is followed by an empty `git status`).
CLI_CHECKOUT_ALLOWED_CHANGES: tuple[str, ...] = ()

#: Directories the repository walk does not enter.
_PRUNED_DIRS: frozenset[str] = frozenset({".git", ".venv", "node_modules", "__pycache__"})

#: The marker of a git repository.
GIT_DIR_NAME: str = ".git"

#: The timeout of one git command of a check.
GIT_TIMEOUT_S: float = 120.0


# -- the step verdicts -------------------------------------------------------


@dataclass(frozen=True)
class StepVerdict:
    """The verdict of one step (REQ-007).

    Attributes:
        call: The agent call.
        area: The area of the call.
        step_id: The step id.
        kind: The step kind.
        item: The exercised item.
        server: The MCP server entry of the call.
        verdict: `STEP_PASS`, `STEP_REVIEW` or `STEP_FAIL`.
        reason: Why (one of the `REASON_*` values).
        check_ok: True when the step matched and every expression held.
        agent_result: The agent's reported result (`PASS`, `FAIL`, other), or None.
        agent_actual: The agent's reported actual value, or None.
        disagreement: The kind of a disagreement, or None.
        expected: The expressions, as text.
        failed_checks: The expressions that did not hold, with their detail.
        actual_text: The start of the actual value from the transcript, or None.
        actual_is_error: The actual error flag, or None.
        actual_exit_code: The actual exit code, or None.
        note: Why a step is missing or has no result.
    """

    call: str
    area: str
    step_id: str
    kind: str
    item: str | None
    server: str | None
    verdict: str
    reason: str
    check_ok: bool
    agent_result: str | None = None
    agent_actual: str | None = None
    disagreement: str | None = None
    expected: tuple[str, ...] = ()
    failed_checks: tuple[str, ...] = ()
    actual_text: str | None = None
    actual_is_error: bool | None = None
    actual_exit_code: int | None = None
    note: str = ""

    def to_json(self) -> dict[str, object]:
        """Return the verdict as a JSON document."""
        result: dict[str, object] = {
            "call": self.call,
            "area": self.area,
            "step": self.step_id,
            "kind": self.kind,
            "item": self.item,
            "server": self.server,
            "verdict": self.verdict,
            "reason": self.reason,
            "check_ok": self.check_ok,
            "agent_result": self.agent_result,
            "agent_actual": self.agent_actual,
            "disagreement": self.disagreement,
            "expected": list(self.expected),
            "failed_checks": list(self.failed_checks),
            "actual": {
                "is_error": self.actual_is_error,
                "exit_code": self.actual_exit_code,
                "text": self.actual_text,
            },
            "note": self.note,
        }
        return result


def _shown_text(text: str, kind: str) -> str:
    """Return the part of an actual text a verdict keeps: the end of a prompt's final text (its `RESULT:` line)."""
    result = text[-MAX_VERDICT_TEXT_CHARS:] if kind == STEP_PROMPT else text[:MAX_VERDICT_TEXT_CHARS]
    return result


def judge_step(step: StepResult, area: str) -> StepVerdict:
    """Judge one matched (or missing) step with the rule of REQ-007.

    The rule: a plan-text step passes only when its check passes (the
    step matched a call of its item in the transcript and every
    expression held on the actual value from the transcript) AND the
    agent reported `PASS` for it. A check failure fails the step whatever
    the agent says; when the agent said `PASS` anyway, that is a
    disagreement (`agent_false_pass`). An agent `FAIL` that the check does
    not confirm is a disagreement (`unconfirmed_agent_failure`) that does
    NOT fail the step: its verdict is `STEP_REVIEW` (owner decision
    2026-11-30, "relaxed but visible"), and the run's verdict becomes
    `pass-with-review` when nothing else fails. A step the agent did not
    report fails (`no_agent_report`).

    A prompt step has no agent report by design (the call is the slash
    command, not a plan text): its check is the whole verdict. The step
    matches when the call produced a result event; its expressions hold
    on the call's error flag and its final text, which carries the
    `RESULT:` line the step asks for, and its `transcript` requirements
    hold on the tool calls of the call (REQ-007: the final text is the
    agent's own report, so it never decides alone). So a prompt step
    passes when the call ended without an error, the final text holds
    what the step expects, and the transcript shows the tool calls behind
    it.

    Args:
        step: The matched step.
        area: The area of the step's call.

    Returns:
        The verdict.
    """
    assert isinstance(step, StepResult), type(step)
    agent = step.agent_result
    if step.kind == STEP_PROMPT:
        reason = (
            REASON_OK if step.check_ok else (REASON_CHECK_FAILED if step.status == STATUS_MATCHED else REASON_MISSING)
        )
        disagreement = None
        agent = None
    elif step.check_ok and agent == REPORT_PASS:
        reason, disagreement = REASON_OK, None
    elif step.check_ok and agent == REPORT_FAIL:
        reason, disagreement = REASON_UNCONFIRMED_AGENT_FAILURE, REASON_UNCONFIRMED_AGENT_FAILURE
    elif step.check_ok:
        reason, disagreement = REASON_NO_AGENT_REPORT, None
    elif agent == REPORT_PASS:
        reason, disagreement = REASON_AGENT_FALSE_PASS, REASON_AGENT_FALSE_PASS
    else:
        reason = REASON_CHECK_FAILED if step.status == STATUS_MATCHED else REASON_MISSING
        disagreement = None
    actual = step.actual
    result = StepVerdict(
        call=step.call,
        area=area,
        step_id=step.step_id,
        kind=step.kind,
        item=step.item,
        server=step.server,
        verdict=_STEP_VERDICT_BY_REASON.get(reason, STEP_FAIL),
        reason=reason,
        check_ok=step.check_ok,
        agent_result=agent,
        agent_actual=step.agent_actual if step.kind != STEP_PROMPT else None,
        disagreement=disagreement,
        expected=tuple(check.expected for check in step.checks),
        failed_checks=tuple(f"{check.expected}: {check.detail}" for check in step.checks if not check.ok),
        actual_text=_shown_text(actual.text, step.kind) if actual is not None else None,
        actual_is_error=actual.is_error if actual is not None else None,
        actual_exit_code=actual.exit_code if actual is not None else None,
        note=step.note,
    )
    return result


#: The step verdict of each reason that does not fail the step; every other reason fails it.
_STEP_VERDICT_BY_REASON: dict[str, str] = {REASON_OK: STEP_PASS, REASON_UNCONFIRMED_AGENT_FAILURE: STEP_REVIEW}


def _not_run(
    call: str, plan: Plan, step_id: str, kind: str, item: str | None, server: str | None, note: str
) -> StepVerdict:
    result = StepVerdict(
        call=call,
        area=plan.area,
        step_id=step_id,
        kind=kind,
        item=item,
        server=server,
        verdict=STEP_FAIL,
        reason=REASON_NOT_RUN,
        check_ok=False,
        note=note,
    )
    return result


def judge_steps(context: CheckContext) -> list[StepVerdict]:
    """Judge every step of the selected plans, in plan order.

    The steps of every call that ran are judged, also those of a call that
    ran after another call failed (the area calls all run). A step whose
    call never ran (no transcript), or whose area was never planned
    because an earlier stage failed, is `not_run` and fails.

    Args:
        context: The check context (needs the plans).

    Returns:
        One verdict per step.
    """
    assert context.plan_set is not None
    by_name: dict[str, CallEvidence] = {call.spec.name: call for call in context.evidence}
    result: list[StepVerdict] = []
    for plan in context.plan_set.selected(context.area):
        specs = [spec for spec in context.specs.values() if spec.area == plan.area]
        if not specs:
            note = "the call was never planned (an earlier stage failed)"
            result.extend(_not_run(plan.area, plan, step.id, step.kind, step.item, None, note) for step in plan.steps)
            continue
        for spec in specs:
            found = by_name.get(spec.name)
            if found is None:
                note = "the call did not run or left no transcript"
                result.extend(
                    _not_run(spec.name, plan, step.id, step.kind, step.item, spec.server, note) for step in spec.steps
                )
                continue
            result.extend(judge_step(step, plan.area) for step in found.steps)
    return result


def check_steps(context: CheckContext) -> CheckOutcome:
    """Judge every step; fail when one step fails (REQ-007, ACC-004, ACC-005).

    A step to review (`STEP_REVIEW`, an unconfirmed agent failure) does not
    fail the check; it is listed in `review_steps` and named in the detail.
    """
    if context.plan_set is None:
        result = outcome(CHECK_SKIPPED, "no plans were loaded (an earlier stage failed)")
        return result
    verdicts = judge_steps(context)
    context.cache[CACHE_STEP_VERDICTS] = verdicts
    path = context.results_dir / STEP_VERDICTS_FILE_NAME
    path.write_text(json.dumps([item.to_json() for item in verdicts], indent=2, ensure_ascii=False) + "\n", "utf-8")
    failed = [item for item in verdicts if item.verdict == STEP_FAIL]
    review = [item for item in verdicts if item.verdict == STEP_REVIEW]
    passed = [item for item in verdicts if item.verdict == STEP_PASS]
    disagreements = [item for item in verdicts if item.disagreement is not None]
    reasons: dict[str, int] = {}
    for item in failed:
        reasons[item.reason] = reasons.get(item.reason, 0) + 1
    data: dict[str, object] = {
        "steps": len(verdicts),
        "passed": len(passed),
        "review": len(review),
        "failed": len(failed),
        "reasons": reasons,
        "disagreements": [item.to_json() for item in disagreements],
        "review_steps": [{"step": item.step_id, "call": item.call, "reason": item.reason} for item in review],
        "failed_steps": [{"step": item.step_id, "call": item.call, "reason": item.reason} for item in failed],
    }
    detail = (
        f"{len(passed)} of {len(verdicts)} steps passed, {len(review)} to review, {len(failed)} failed, "
        f"{len(disagreements)} disagreements"
    )
    if review:
        detail = f"{detail}; to review: {named([f'{item.step_id} ({item.reason})' for item in review])}"
    if failed:
        detail = f"{detail}; failed: {named([f'{item.step_id} ({item.reason})' for item in failed])}"
        result = outcome(CHECK_FAILED, detail, data)
        return result
    result = outcome(CHECK_OK, detail, data)
    return result


def check_mcp_connected(context: CheckContext) -> CheckOutcome:
    """Every agent call had its MCP server entry connected (the `init` event)."""
    problems: list[str] = []
    checked = 0
    for name, spec in context.specs.items():
        found = context.agent_results.get(name)
        if found is None:
            continue
        checked += 1
        status = found.mcp_servers.get(spec.server)
        if status != MCP_STATUS_CONNECTED:
            problems.append(f"{name}: {spec.server} was {status or 'not in the init event'}")
    result = passed_or_failed(problems, f"{checked} calls, each with its server entry connected", {"calls": checked})
    return result


# -- the data directory -------------------------------------------------------


def container_path(run_dir: Path, path: Path) -> str:
    """Return the container path of a host path inside the run directory."""
    relative = path.relative_to(run_dir)
    result = "/".join((CONTAINER_RUN_DIR, *relative.parts))
    return result


@dataclass(frozen=True)
class DataFiles:
    """The files of the run's data directory, as container paths.

    Attributes:
        english: Every English document: the sharded files under
            `data/docs/<type>/en/` and every file under `data/feat/`.
        variants: The sharded files per `(type, language)` directory
            (every language directory other than `en/`, also an empty one).
        misplaced: Every other file under `data/docs/` (outside the sharded
            layout, which the server does not see).
    """

    english: tuple[str, ...]
    variants: dict[tuple[str, str], tuple[str, ...]]
    misplaced: tuple[str, ...] = ()

    @property
    def documents(self) -> int:
        """The number of files `specmgr lint --all` must lint (every file but the misplaced ones)."""
        result = len(self.english) + sum(len(files) for files in self.variants.values())
        return result


def is_language_directory(relative: tuple[str, ...]) -> bool:
    """Return True for a `<type>/<language>` directory of the sharded layout of feat-245.

    The type is a type name other than `feat` (which lives under
    `data/feat/`), the language two lower-case letters. The one
    classification of the type and language segments: `is_sharded_placement`
    builds on it, and `data_files` takes the empty language directories
    from it.

    Args:
        relative: The path parts relative to `data/docs/`.
    """
    assert isinstance(relative, tuple), type(relative)
    if len(relative) != 2:
        return False
    document_type, language = relative
    result = (
        _TYPE_DIR.fullmatch(document_type) is not None
        and document_type != _UNSHARDED_TYPE
        and _LANGUAGE_DIR.fullmatch(language) is not None
    )
    return result


def is_sharded_placement(relative: tuple[str, ...]) -> bool:
    """Return True for a document path in the sharded layout of feat-245.

    The harness's own rule, independent of specmgr's layout code (the
    harness judges the commit under test and must see a file the server
    hides): `<type>/<language>/<shard>/<file><suffix>` relative to
    `data/docs/`, the type and the language as `is_language_directory`
    classifies them, the shard two lower-case hex digits, the file name
    starting with the shard (the id's first two characters), and the
    suffix the one of the type (`.svg` for `svg`, else `.md`).

    Args:
        relative: The path parts relative to `data/docs/`.
    """
    assert isinstance(relative, tuple), type(relative)
    if len(relative) != 4 or not is_language_directory(relative[:2]):
        return False
    document_type, _, shard, name = relative
    result = (
        _SHARD_DIR.fullmatch(shard) is not None
        and name.endswith(document_suffix(document_type))
        and name[:SHARD_DIGITS] == shard
    )
    return result


def data_files(run_dir: Path) -> DataFiles:
    """List every file of the data directory (`data/docs/` and `data/feat/`), at any depth.

    The layout is feat-245's: `data/docs/<type>/<language>/<shard>/<file>.md`
    (`.svg` for `svg`) for English (`en/`) and for every language variant.
    A sharded file
    under `en/` is English, one under another two-letter directory is a
    variant of that language; every other file under `data/docs/` is
    misplaced (it is still counted, so a check can name it). Every file
    under `data/feat/` is English (`feat` is single-language).
    """
    assert isinstance(run_dir, Path), type(run_dir)
    english: list[str] = []
    variants: dict[tuple[str, str], list[str]] = {}
    misplaced: list[str] = []
    docs = run_dir.joinpath(*DATA_DOCS_PATH)
    for type_dir in sorted(docs.iterdir()) if docs.is_dir() else []:
        for entry in sorted(type_dir.iterdir()) if type_dir.is_dir() else []:
            key = (type_dir.name, entry.name)
            if entry.is_dir() and is_language_directory(key) and entry.name != ENGLISH_LANGUAGE:
                variants.setdefault(key, [])
    for path in sorted(docs.rglob("*")) if docs.is_dir() else []:
        if not path.is_file():
            continue
        relative = path.relative_to(docs).parts
        shown = container_path(run_dir, path)
        if not is_sharded_placement(relative):
            misplaced.append(shown)
        elif relative[1] == ENGLISH_LANGUAGE:
            english.append(shown)
        else:
            variants.setdefault((relative[0], relative[1]), []).append(shown)
    feat = run_dir.joinpath(*DATA_FEAT_PATH)
    if feat.is_dir():
        english.extend(container_path(run_dir, path) for path in sorted(feat.rglob("*")) if path.is_file())
    result = DataFiles(
        english=tuple(english),
        variants={key: tuple(value) for key, value in variants.items()},
        misplaced=tuple(misplaced),
    )
    return result


def _json_value(text: str) -> object:
    """Return the JSON value of a result text (wrapper removed), or None."""
    is_json, value = expressions.json_root(text)
    result = value if is_json else None
    return result


def check_seed_set(context: CheckContext) -> CheckOutcome:
    """The seed set still exists and parses, and the data holds nothing else (ACC-004)."""
    if context.plan_set is None:
        result = outcome(CHECK_FAILED, "no plans were loaded, so the seed set is unknown")
        return result
    documents = context.plan_set.seed.documents
    if not documents:
        result = outcome(CHECK_FAILED, "the seed plan declares no document")
        return result
    if not context.seed_values:
        result = outcome(CHECK_FAILED, "the seed ids were never resolved (an earlier stage failed)")
        return result
    client = context.client()
    listings = seeds.list_documents(client, list(dict.fromkeys(document.type for document in documents)))
    problems: list[str] = []
    expected_ids: list[tuple[str, str]] = []
    for document in documents:
        expected = context.seed_values.get(f"seed.{document.name}", "")
        rows = [row for row in listings[document.type] if row.get("title") == document.title]
        if len(rows) != 1:
            problems.append(f"{document.name}: {len(rows)} {document.type} rows with the title {document.title!r}")
        elif rows[0].get("id") != expected:
            problems.append(f"{document.name}: the id is {rows[0].get('id')!r}, the seed id was {expected!r}")
        broken = [row for row in listings[document.type] if row.get("error")]
        if broken:
            problems.append(f"list_{document.type} has {len(broken)} failed rows")
        expected_ids.append((document.type, expected))
    answers = client.call_tools([(f"get_{kind}", {"id": identifier}) for kind, identifier in expected_ids])
    for document, answer in zip(documents, answers):
        value = _json_value(answer.text)
        if answer.is_error or not isinstance(value, dict) or "frontmatter" not in value or "error" in value:
            problems.append(
                f"{document.name}: get_{document.type} did not parse it: {' '.join(answer.text.split())[:200]}"
            )
    problems = list(dict.fromkeys(problems))
    files = data_files(context.run_dir)
    expected_paths = {context.seed_values.get(f"seed.{document.name}.path", "") for document in documents}
    extra = sorted((set(files.english) | set(files.misplaced)) - expected_paths)
    missing = sorted(expected_paths - set(files.english))
    if extra:
        problems.append(f"files in the data directory that are not seed documents: {named(extra)}")
    if missing:
        problems.append(f"seed documents missing in the data directory: {named(missing)}")
    data: dict[str, object] = {
        "documents": len(documents),
        "english_files": len(files.english),
        "extra": extra,
        "missing": missing,
    }
    result = passed_or_failed(
        problems, f"{len(documents)} seed documents exist and parse; the data directory holds nothing else", data
    )
    return result


def fixture_ids(fixtures_dir: Path) -> dict[str, str]:
    """Return the fixed id of every broken fixture (id to fixture file).

    That is every file under `parse-failure/` plus the `repair` prompt's
    fixture (`REPAIR_FIXTURE_NAME`), so a leftover of either is named by
    the leftover check, not only as an extra file of the seed check.

    Args:
        fixtures_dir: The fixtures directory of the harness.

    Returns:
        The id (a UUID, or the `feat-0-...` folder id) per fixture file.
    """
    assert isinstance(fixtures_dir, Path), type(fixtures_dir)
    root = fixtures_dir / PARSE_FAILURE_DIR_NAME
    paths = sorted(root.rglob("*")) if root.is_dir() else []
    paths.append(fixtures_dir / REPAIR_FIXTURE_NAME)
    result: dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            continue
        match = _ID_LINE.search(path.read_text(encoding="utf-8", errors="replace"))
        if match is not None:
            result[match.group(1)] = path.relative_to(fixtures_dir).as_posix()
    return result


def check_leftover_fixtures(context: CheckContext) -> CheckOutcome:
    """No parse-failure fixture is left in the data directory, looked up by its fixed id (ACC-004)."""
    ids = fixture_ids(context.config.fixtures_dir)
    if not ids:
        result = outcome(CHECK_FAILED, f"no parse-failure fixture with a fixed id under {PARSE_FAILURE_DIR_NAME}/")
        return result
    data_dir = context.run_dir / "data"
    found: list[str] = []
    for path in sorted(data_dir.rglob("*")) if data_dir.is_dir() else []:
        named_hit = any(identifier in path.name for identifier in ids)
        text_hit = path.is_file() and any(
            identifier in path.read_text(encoding="utf-8", errors="replace") for identifier in ids
        )
        if named_hit or text_hit:
            found.append(container_path(context.run_dir, path))
    data: dict[str, object] = {"fixture_ids": sorted(ids), "left": found}
    problems = [f"fixture left in the data directory: {path}" for path in found]
    result = passed_or_failed(problems, f"none of the {len(ids)} parse-failure fixtures is left", data)
    return result


def _exec(context: CheckContext, command: tuple[str, ...], timeout: float) -> tuple[int, str]:
    """Run a command in the server checkout in the container; return the exit code and the output."""
    workdir = f"{CONTAINER_RUN_DIR}/{CHECKOUT_NAME}"
    proc = context.host.docker(["exec", "--workdir", workdir, context.container, *command], timeout=timeout)
    result = (proc.returncode, proc.stdout + proc.stderr)
    return result


def check_lint(context: CheckContext) -> CheckOutcome:
    """`specmgr lint --all` over every document, in the container (ACC-004).

    The sweep lints the English documents and the language variants (each
    with its own heading table, feat-245), so the expected `linted` count
    is the English files plus the variant files of the data directory. The
    summary must report `layout=0`, and a misplaced file (outside the
    sharded layout, which the sweep does not see) fails the check by name.
    """
    files = data_files(context.run_dir)
    expected = files.documents
    code, output = _exec(context, LINT_COMMAND, LINT_TIMEOUT_S)
    match = _LINT_SUMMARY.search(output)
    failures = [line for line in output.splitlines() if line.startswith("✗")]
    violations = [line for line in failures if _LAYOUT_VIOLATION in line]
    parse_failures = [line for line in failures if _LAYOUT_VIOLATION not in line]
    variant_files = expected - len(files.english)
    data: dict[str, object] = {
        "command": " ".join(LINT_COMMAND),
        "exit_code": code,
        "summary": match.group(0) if match else None,
        "english_files": len(files.english),
        "variant_files": variant_files,
        "misplaced": list(files.misplaced),
        "failures": failures,
    }
    problems: list[str] = []
    if files.misplaced:
        problems.append(f"files outside the sharded layout in the data directory: {named(list(files.misplaced))}")
    if match is None:
        problems.append(f"no lint summary (exit code {code}): {' '.join(output.split())[-300:]}")
    else:
        linted, failed, layout = int(match.group(1)), int(match.group(2)), match.group(4)
        if failed:
            problems.append(f"{failed} documents failed to lint: {named(parse_failures)}")
        if layout is None:
            problems.append(f"the lint summary has no layout counter: {match.group(0)}")
        elif int(layout):
            problems.append(f"{layout} layout violations: {named(violations)}")
        if linted != expected:
            problems.append(
                f"lint took {linted} documents, the data directory has {expected} "
                f"({len(files.english)} English files, {variant_files} variant files)"
            )
    if code != 0 and not problems:
        problems.append(f"lint ended with exit code {code}")
    result = passed_or_failed(
        problems,
        f"{data['summary']} over {len(files.english)} English and {variant_files} variant documents, exit 0",
        data,
    )
    return result


def check_language_variants(context: CheckContext) -> CheckOutcome:
    """Every language variant left in the data directory parses through the server (ACC-004).

    The `i18n` area deletes the variants it creates, after its own steps
    read each one with `list_<d>(language=...)` (`error_count` 0), so at
    the end of a run normally no variant is left; the check then confirms
    that. A variant that is left is read through the server with
    `list_<d>(language=...)`; the `lint` check parses it too (the sweep of
    `specmgr lint --all` lints every language directory with its own
    heading table, feat-245).
    """
    found = data_files(context.run_dir).variants
    empty = sorted(f"{kind}/{language}" for (kind, language), files in found.items() if not files)
    variants = {key: files for key, files in found.items() if files}
    if not variants:
        result = outcome(
            CHECK_OK,
            f"no language variant is left in the data directory ({len(empty)} empty language directories; the "
            "i18n steps read each variant through the server before the area deleted them)",
            {"variants": {}, "empty_language_dirs": empty},
        )
        return result
    if not context.environment_ready:
        result = outcome(CHECK_FAILED, f"{len(variants)} variant directories are left and the server is not up")
        return result
    keys = sorted(variants)
    calls: list[tuple[str, dict[str, object]]] = [
        (f"list_{kind}", {"language": language, "max_results": LIST_PAGE_SIZE}) for kind, language in keys
    ]
    answers = context.client().call_tools(calls)
    problems: list[str] = []
    for (kind, language), answer in zip(keys, answers):
        value = _json_value(answer.text)
        files = len(variants[(kind, language)])
        if answer.is_error or not isinstance(value, dict):
            problems.append(f"list_{kind}(language={language}) failed: {' '.join(answer.text.split())[:200]}")
        elif value.get("error_count") != 0 or value.get("total") != files:
            problems.append(
                f"list_{kind}(language={language}): error_count {value.get('error_count')}, "
                f"total {value.get('total')}, {files} files"
            )
    data: dict[str, object] = {
        "variants": {f"{kind}/{language}": list(files) for (kind, language), files in variants.items()},
        "empty_language_dirs": empty,
    }
    result = passed_or_failed(problems, f"{len(keys)} variant directories, every variant parses", data)
    return result


# -- the checkouts and the repositories ---------------------------------------


def checkout_refs(host: Host, path: Path) -> dict[str, str]:
    """Return the refs of a repository (`refname` to object name).

    Args:
        host: The host tools.
        path: The repository.

    Raises:
        RuntimeError: git failed.
    """
    assert isinstance(host, Host), type(host)
    proc = host.git(["for-each-ref", "--format=%(refname) %(objectname)"], cwd=path, timeout=GIT_TIMEOUT_S)
    if not proc.ok:
        raise RuntimeError(f"git for-each-ref in {path.name} failed: {' '.join(proc.stderr.split())[:300]}")
    result: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        name, _, sha = line.strip().partition(" ")
        if name:
            result[name] = sha
    return result


def check_checkouts(context: CheckContext) -> CheckOutcome:
    """Both checkouts are at the commit, clean, with the refs of the clone (ACC-006)."""
    problems: list[str] = []
    data: dict[str, object] = {}
    for name, allowed in ((CHECKOUT_NAME, ()), (CLI_CHECKOUT_NAME, CLI_CHECKOUT_ALLOWED_CHANGES)):
        path = context.run_dir / name
        head = context.host.git(["rev-parse", "HEAD"], cwd=path, timeout=GIT_TIMEOUT_S)
        status = context.host.git(["status", "--porcelain", "--untracked-files=all"], cwd=path, timeout=GIT_TIMEOUT_S)
        if not head.ok or not status.ok:
            problems.append(f"{name}: git failed: {' '.join((head.stderr + status.stderr).split())[:300]}")
            continue
        changes = [line for line in status.stdout.splitlines() if line.strip() and line[3:] not in allowed]
        if head.stdout.strip() != context.commit_sha:
            problems.append(f"{name}: HEAD is {head.stdout.strip()}, not the commit {context.commit_sha}")
        if changes:
            problems.append(f"{name}: changed: {named(changes)}")
        refs = checkout_refs(context.host, path)
        baseline = context.checkout_baseline.get(name)
        if baseline is None:
            problems.append(f"{name}: no baseline of the refs was taken after the clone")
        elif refs != baseline:
            changed = sorted(set(refs.items()) ^ set(baseline.items()))
            problems.append(f"{name}: the refs changed: {named([f'{ref} {sha}' for ref, sha in changed])}")
        data[name] = {"head": head.stdout.strip(), "changes": changes, "refs": len(refs)}
    result = passed_or_failed(problems, "both checkouts are at the commit, clean and with the refs of the clone", data)
    return result


def find_repositories(run_dir: Path) -> list[str]:
    """Return every directory of the run directory that holds a `.git` entry (relative, sorted)."""
    assert isinstance(run_dir, Path), type(run_dir)
    result: list[str] = []
    for current, dirs, files in os.walk(run_dir):
        if GIT_DIR_NAME in dirs or GIT_DIR_NAME in files:
            result.append(Path(current).relative_to(run_dir).as_posix())
        dirs[:] = [name for name in dirs if name not in _PRUNED_DIRS]
    return sorted(result)


def check_repositories(context: CheckContext) -> CheckOutcome:
    """The scratch repository is the only repository an agent step could change (ACC-006).

    With `checkouts` (the two checkouts are unchanged) this proves that a
    prompt step changed no repository but the scratch repository: the run
    directory holds exactly the two checkouts and the scratch repository.
    The state of the scratch repository is recorded.
    """
    found = find_repositories(context.run_dir)
    expected = sorted((CHECKOUT_NAME, CLI_CHECKOUT_NAME, AGENT_CWD_NAME))
    problems = [f"an unexpected repository: {name}" for name in found if name not in expected]
    problems += [f"a repository is missing: {name}" for name in expected if name not in found]
    scratch = context.run_dir / AGENT_CWD_NAME
    commits = context.host.git(["rev-list", "--all", "--count"], cwd=scratch, timeout=GIT_TIMEOUT_S)
    status = context.host.git(["status", "--porcelain", "--untracked-files=all"], cwd=scratch, timeout=GIT_TIMEOUT_S)
    data: dict[str, object] = {
        "repositories": found,
        "scratch_commits": commits.stdout.strip() if commits.ok else None,
        "scratch_changes": len([line for line in status.stdout.splitlines() if line.strip()]) if status.ok else None,
    }
    result = passed_or_failed(problems, f"repositories: {', '.join(found)}", data)
    return result


# -- the server's view ---------------------------------------------------------


def read_resource_text(context: CheckContext, uri: str) -> str:
    """Read one resource through the runner's client.

    Raises:
        RuntimeError: The client run failed.
    """
    answers = context.client().run([read_resource_request(uri)])
    result = str(answers[0].get("text") or "")
    return result


def read_config(context: CheckContext) -> dict[str, object]:
    """Return `specmgr://config` as read by the runner's client (read once per run).

    Raises:
        RuntimeError: The read failed or is not a JSON object.
    """
    cached = context.cache.get(CACHE_CONFIG)
    if isinstance(cached, dict):
        return cached
    value = _json_value(read_resource_text(context, URI_CONFIG))
    if not isinstance(value, dict):
        raise RuntimeError(f"{URI_CONFIG} is not a JSON object")
    context.cache[CACHE_CONFIG] = value
    result: dict[str, object] = value
    return result


def _base_dirs(config_document: dict[str, object]) -> dict[str, str]:
    domains = config_document.get("domains")
    result: dict[str, str] = {}
    if isinstance(domains, dict):
        for name, entry in domains.items():
            base = entry.get("base_dir") if isinstance(entry, dict) else None
            result[str(name)] = base if isinstance(base, str) else ""
    return result


def check_config(context: CheckContext) -> CheckOutcome:
    """`specmgr://config` reports every base directory inside the run's data directory (ACC-006)."""
    bases = _base_dirs(read_config(context))
    problems = [
        f"{name}: {base or 'no base_dir'}"
        for name, base in bases.items()
        if not base.startswith(f"{CONTAINER_DATA_DIR}/")
    ]
    if not bases:
        problems.append(f"{URI_CONFIG} lists no domain")
    result = passed_or_failed(
        problems, f"{len(bases)} base directories, each inside {CONTAINER_DATA_DIR}/", {"base_dirs": bases}
    )
    return result


def _path_values(value: object, found: list[str]) -> None:
    """Collect the string values of every `path` key of a JSON value."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "path" and isinstance(item, str):
                found.append(item)
            _path_values(item, found)
    elif isinstance(value, list):
        for item in value:
            _path_values(item, found)


def check_data_location(context: CheckContext) -> CheckOutcome:
    """Every document the scripted pass created is inside the run's data directory (ACC-006).

    Two views: every absolute `path` value in a tool result of the
    transcripts, and every row of the listing of every domain read
    through the runner's client.
    """
    problems: list[str] = []
    reported = 0
    for call in context.evidence:
        for made in call.calls:
            if made.kind != CALL_MCP or made.is_error:
                continue
            paths: list[str] = []
            _path_values(_json_value(made.text), paths)
            for path in paths:
                reported += 1
                if path.startswith("/") and not path.startswith(f"{CONTAINER_DATA_DIR}/"):
                    problems.append(f"{call.spec.name}: {made.tool} reported {path}")
    bases = _base_dirs(read_config(context))
    listings = seeds.list_documents(context.client(), sorted(bases))
    rows = 0
    for name, entries in listings.items():
        for row in entries:
            rows += 1
            path = row.get("path")
            if not isinstance(path, str) or not path.startswith(f"{bases[name]}/"):
                problems.append(f"list_{name}: a row outside {bases[name]}: {path}")
    data: dict[str, object] = {"transcript_paths": reported, "listing_rows": rows}
    result = passed_or_failed(
        problems, f"{reported} reported paths and {rows} listing rows, all inside {CONTAINER_DATA_DIR}/", data
    )
    return result


def check_versions(context: CheckContext) -> CheckOutcome:
    """The container's Python is 3.13 (ACC-001); records the specmgr and Claude Code versions."""
    code, output = _exec(context, PYTHON_VERSION_COMMAND, VERSIONS_TIMEOUT_S)
    python = output.strip().splitlines()[-1].strip() if code == 0 and output.strip() else None
    version = _json_value(read_resource_text(context, URI_VERSION))
    agents = sorted({found.agent_version for found in context.agent_results.values() if found.agent_version})
    data: dict[str, object] = {
        "python": python,
        "specmgr": version.get("specmgr") if isinstance(version, dict) else None,
        "fastembed": version.get("fastembed") if isinstance(version, dict) else None,
        "claude_code": agents,
    }
    context.cache[CACHE_VERSIONS] = data
    problems: list[str] = []
    if python is None or not (python == CONTAINER_UV_PYTHON or python.startswith(f"{CONTAINER_UV_PYTHON}.")):
        problems.append(f"the Python of the container is {python}, not {CONTAINER_UV_PYTHON}")
    if not isinstance(data["specmgr"], str) or not data["specmgr"]:
        problems.append(f"{URI_VERSION} has no specmgr version")
    result = passed_or_failed(
        problems, f"Python {python}, specmgr {data['specmgr']}, Claude Code {', '.join(agents)}", data
    )
    return result


#: The logs of the two background servers in the container, and where they are kept.
SERVER_LOGS: tuple[str, ...] = ("mcp-sse.log", "mcp-streamable-http.log")
SERVER_LOGS_DIR_NAME: str = "server-logs"
_LOG_PROBLEM = re.compile(r"Traceback|\bERROR\b|Exception")


def check_server_logs(context: CheckContext) -> CheckOutcome:
    """Keep the logs of the `sse` and `streamable-http` servers in the results directory (before the teardown).

    The logs live in the container and are gone after the teardown; they
    are the only evidence when a network-transport call fails. The check
    records them and counts the lines that look like an error; it fails
    only when a log cannot be read.
    """
    target = context.results_dir / SERVER_LOGS_DIR_NAME
    target.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []
    data: dict[str, object] = {}
    summary: list[str] = []
    for name in SERVER_LOGS:
        proc = context.host.docker(["exec", context.container, "cat", f"{CONTAINER_LOG_DIR}/{name}"])
        if not proc.ok:
            problems.append(f"{name} could not be read (exit code {proc.returncode})")
            continue
        (target / name).write_text(proc.stdout, encoding="utf-8")
        lines = proc.stdout.splitlines()
        errors = sum(1 for line in lines if _LOG_PROBLEM.search(line))
        data[name] = {"lines": len(lines), "error_lines": errors}
        summary.append(f"{name}: {len(lines)} lines, {errors} error lines")
    result = passed_or_failed(problems, f"kept in {SERVER_LOGS_DIR_NAME}/: {'; '.join(summary)}", data)
    return result


# -- the optional-feature proofs (ACC-014) ------------------------------------


def _mcp_results(context: CheckContext, tool: str) -> list[tuple[str, object, bool]]:
    """Return `(call name, JSON value, is_error)` of every transcript call of one tool."""
    result: list[tuple[str, object, bool]] = []
    for call in context.evidence:
        for made in call.calls:
            if made.kind == CALL_MCP and made.tool == tool and made.has_result:
                result.append((call.spec.name, _json_value(made.text), made.is_error))
    return result


def check_proof_plantuml(context: CheckContext) -> CheckOutcome:
    """A real PlantUML backend ran: config selects one and a `validate_plantuml` result has it with `ok`."""
    plantuml = read_config(context).get("plantuml")
    selected = plantuml.get("selected") if isinstance(plantuml, dict) else None
    real = [
        name
        for name, value, is_error in _mcp_results(context, TOOL_VALIDATE_PLANTUML)
        if not is_error
        and isinstance(value, dict)
        and value.get("checked_by") in REAL_PLANTUML_BACKENDS
        and value.get("source_state") == PLANTUML_SOURCE_OK
    ]
    problems: list[str] = []
    if not isinstance(selected, str) or selected == PLANTUML_SELECTED_NONE:
        problems.append(f"{URI_CONFIG} reports plantuml.selected {selected!r}")
    if not real:
        problems.append(f"no {TOOL_VALIDATE_PLANTUML} result has a real backend in checked_by with source_state ok")
    data: dict[str, object] = {"selected": selected, "real_backend_results": len(real), "calls": sorted(set(real))}
    result = passed_or_failed(problems, f"selected {selected}; {len(real)} results checked by a real backend", data)
    return result


def check_proof_similarity(context: CheckContext) -> CheckOutcome:
    """`find_related` and `find_similar_text` each returned at least one hit over the seed documents."""
    seed_ids = {value for key, value in context.seed_values.items() if key.count(".") == 1}
    problems: list[str] = []
    data: dict[str, object] = {}
    summary: list[str] = []
    for tool in SIMILARITY_TOOLS:
        hits = 0
        for _name, value, is_error in _mcp_results(context, tool):
            if is_error or not isinstance(value, list):
                continue
            hits += sum(1 for hit in value if isinstance(hit, dict) and hit.get("id") in seed_ids)
        unavailable = [
            name
            for name, value, _is_error in _mcp_results(context, tool)
            if isinstance(value, dict) and SIMILARITY_UNAVAILABLE_KEY in value
        ]
        data[tool] = {"seed_hits": hits, "unavailable_results": unavailable}
        summary.append(f"{tool}: {hits} seed hits")
        if not hits:
            problems.append(f"{tool} returned no hit over the seed documents")
        if unavailable:
            problems.append(f"{tool} returned the {{available: false}} result in {named(unavailable)}")
    result = passed_or_failed(problems, "; ".join(summary), data)
    return result


def _proof_transport(context: CheckContext, entry: str) -> CheckOutcome:
    passed = [
        step.step_id
        for call in context.evidence
        for step in call.steps
        if step.server == entry and step.check_ok and step.actual is not None and step.actual.is_error is False
    ]
    problems = [] if passed else [f"no scripted step succeeded through the {entry} entry"]
    result = passed_or_failed(problems, f"{len(passed)} steps succeeded through {entry}", {"steps": passed})
    return result


def check_proof_sse(context: CheckContext) -> CheckOutcome:
    """At least one scripted step succeeded through the `specmgr-sse` entry."""
    result = _proof_transport(context, MCP_ENTRY_SSE)
    return result


def check_proof_http(context: CheckContext) -> CheckOutcome:
    """At least one scripted step succeeded through the `specmgr-http` entry."""
    result = _proof_transport(context, MCP_ENTRY_HTTP)
    return result


# -- the harness install (ACC-015) --------------------------------------------


def compare_harness_install(bundle: dict[str, object], setup_dir: Path) -> tuple[list[str], dict[str, object]]:
    """Compare every bundle file with the installed file of the same `path`.

    Args:
        bundle: The parsed `specmgr://harness-bundle` document.
        setup_dir: The harness setup directory of the run.

    Returns:
        The problems (each names the file) and the recorded facts.
    """
    assert isinstance(setup_dir, Path), type(setup_dir)
    entries = bundle.get("files")
    problems: list[str] = []
    if not isinstance(entries, list) or not entries:
        problems.append("the bundle has no files")
        return problems, {"files": 0}
    paths: set[str] = set()
    for entry in entries:
        path = entry.get("path") if isinstance(entry, dict) else None
        expected = entry.get("sha256") if isinstance(entry, dict) else None
        if (
            not isinstance(path, str)
            or not isinstance(expected, str)
            or path.startswith("/")
            or ".." in path.split("/")
        ):
            problems.append(f"a bundle entry without a usable path and sha256: {str(entry)[:120]}")
            continue
        paths.add(path)
        content = entry.get("content")
        if isinstance(content, str) and hashlib.sha256(content.encode("utf-8")).hexdigest() != expected:
            problems.append(f"{path}: the bundle's own sha256 does not match its content")
        installed = setup_dir / path
        if not installed.is_file():
            problems.append(f"{path}: not installed")
        elif hashlib.sha256(installed.read_bytes()).hexdigest() != expected:
            problems.append(f"{path}: the installed file has another sha256")
    found = {path.relative_to(setup_dir).as_posix() for path in setup_dir.rglob("*") if path.is_file()}
    problems += [f"{path}: installed but not in the bundle" for path in sorted(found - paths)]
    result = (problems, {"files": len(paths), "installed": len(found)})
    return result


def snapshot_setup(setup_dir: Path, snapshot_dir: Path) -> list[str]:
    """Copy the installed harness setup into the results directory (the OpenCode part's input).

    Only regular files are copied; a symbolic link is never followed and
    is reported instead, so the snapshot can hold nothing from outside the
    setup directory. An existing snapshot is replaced.

    Args:
        setup_dir: The harness setup directory of the run.
        snapshot_dir: The snapshot directory inside the results directory.

    Returns:
        The problems (each names the file); empty when the copy is complete.

    Raises:
        OSError: A file cannot be read or written.
    """
    assert isinstance(setup_dir, Path), type(setup_dir)
    assert isinstance(snapshot_dir, Path), type(snapshot_dir)
    if snapshot_dir.exists():
        shutil.rmtree(snapshot_dir)
    snapshot_dir.mkdir(parents=True)
    result: list[str] = []
    if not setup_dir.is_dir():
        result.append(f"the setup directory {setup_dir.name}/ does not exist")
        return result
    for path in sorted(setup_dir.rglob("*")):
        relative = path.relative_to(setup_dir).as_posix()
        if path.is_symlink():
            result.append(f"{relative}: installed as a symbolic link (not copied)")
        elif path.is_file():
            target = snapshot_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
    return result


def bundle_manifest(bundle: dict[str, object]) -> list[dict[str, str]]:
    """Return the `path` and `sha256` of every usable bundle entry (no content)."""
    entries = bundle.get("files")
    result = [
        {"path": entry["path"], "sha256": entry["sha256"]}
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict) and isinstance(entry.get("path"), str) and isinstance(entry.get("sha256"), str)
    ]
    return result


def check_harness_install(context: CheckContext) -> CheckOutcome:
    """Every bundle file is installed in `<run>/harness-setup/` with its `sha256` (ACC-015, REQ-018).

    The installed setup is first copied into the results directory
    (`opencode-input/harness-setup/`), and that copy is what is compared
    with the bundle: the OpenCode part (Phase 250) later reads exactly the
    files this check verified, never `<run>/`. The bundle's `path` and
    `sha256` list is kept next to it (`opencode-input/harness-bundle.json`).
    """
    bundle = _json_value(read_resource_text(context, URI_HARNESS_BUNDLE))
    if not isinstance(bundle, dict):
        result = outcome(CHECK_FAILED, f"{URI_HARNESS_BUNDLE} is not a JSON object")
        return result
    input_dir = context.results_dir / OPENCODE_INPUT_DIR_NAME
    snapshot = input_dir / OPENCODE_SETUP_SNAPSHOT_NAME
    problems = snapshot_setup(context.run_dir / HARNESS_SETUP_NAME, snapshot)
    (input_dir / OPENCODE_BUNDLE_MANIFEST_NAME).write_text(
        json.dumps({"files": bundle_manifest(bundle)}, indent=2) + "\n", encoding="utf-8"
    )
    compared, data = compare_harness_install(bundle, snapshot)
    problems += compared
    data["snapshot"] = f"{OPENCODE_INPUT_DIR_NAME}/{OPENCODE_SETUP_SNAPSHOT_NAME}"
    result = passed_or_failed(problems, f"{data['files']} bundle files installed, every sha256 matches", data)
    return result


# -- the default list -----------------------------------------------------------


def default_checks() -> list[Check]:
    """Return the checks of the `checks` stage, in order (Tasks 240.100, 240.110).

    Returns:
        A new list.
    """
    result = [
        Check("steps", check_steps, WHERE_TRANSCRIPTS),
        Check("mcp_connected", check_mcp_connected, WHERE_TRANSCRIPTS),
        Check("seed_set", check_seed_set, WHERE_SERVER, needs_environment=True),
        Check("leftover_fixtures", check_leftover_fixtures, WHERE_HOST),
        Check("lint", check_lint, WHERE_CONTAINER, needs_environment=True),
        Check("language_variants", check_language_variants, WHERE_SERVER),
        Check("checkouts", check_checkouts, WHERE_HOST),
        Check("repositories", check_repositories, WHERE_HOST),
        Check("config", check_config, WHERE_SERVER, needs_environment=True),
        Check("data_location", check_data_location, WHERE_SERVER, needs_environment=True),
        Check("versions", check_versions, WHERE_CONTAINER, needs_environment=True),
        Check("server_logs", check_server_logs, WHERE_CONTAINER, needs_environment=True),
        Check("proof_plantuml", check_proof_plantuml, WHERE_TRANSCRIPTS, AREA_PLANTUML, needs_environment=True),
        Check("proof_similarity", check_proof_similarity, WHERE_TRANSCRIPTS, AREA_SIMILARITY),
        Check("proof_sse", check_proof_sse, WHERE_TRANSCRIPTS, AREA_TRANSPORTS),
        Check("proof_http", check_proof_http, WHERE_TRANSCRIPTS, AREA_TRANSPORTS),
        Check(HARNESS_INSTALL_CHECK, check_harness_install, WHERE_HOST, AREA_HARNESS, needs_environment=True),
        *container_checks.default_container_checks(),
    ]
    return result
