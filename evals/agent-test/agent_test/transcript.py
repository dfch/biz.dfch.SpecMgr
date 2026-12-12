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

"""The transcript reader and the step matcher (Task 220.120).

`read_calls` turns one `stream-json` transcript into the ordered list of
the agent's tool calls, each with its result:

- an MCP tool call is a `tool_use` block named `mcp__<server>__<tool>`;
  the server prefix is stripped, and the server entry stays available
  (`specmgr`, `specmgr-sse` or `specmgr-http`);
- a resource read is the built-in `ReadMcpResourceTool` with the input
  `{"server", "uri"}`; its text is the text of the read contents;
- a Bash call is the built-in `Bash`; when its output ends with a line
  `EXIT=<n>`, that is the exit code and the rest is the output;
- every other tool (`ToolSearch`, `Read`, ...) is a built-in that the
  matcher and the coverage ignore.

A result belongs to its call by `tool_use_id`, so results that arrive in
another order than the calls are still paired correctly.

`match_steps` matches the steps of one call to the tool calls in order:
step k is the next call of its declared item after the match of step
k-1. A step without such a call is `missing`; when a call of its item
exists only before the previous match, the note says so (a call out of
order). Each matched step is checked with its `expect` expressions
against the actual value from the transcript. The agent's own report
(`parse_agent_report`) is recorded next to it but never used as the
actual value (REQ-007); weighing the two is the job of the checks.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import expressions
from .driver import BLOCK_TYPE_TEXT, BLOCK_TYPE_TOOL_USE, EVENT_TYPE_ASSISTANT, AgentResult, read_events
from .expressions import Actual, CheckResult
from .plans import (
    BASH_STEP_KINDS,
    PLACEHOLDER_RESULT_ID,
    SERVER_ENTRIES,
    STEP_CLI,
    STEP_PROMPT,
    STEP_RESOURCE,
    STEP_SHELL,
    STEP_TOOL,
    PlanError,
    Step,
    TranscriptRequirement,
    runs_cli_item,
    substitute,
)

EVENT_TYPE_USER: str = "user"
BLOCK_TYPE_TOOL_RESULT: str = "tool_result"

#: The built-in tools the matcher reads.
TOOL_READ_RESOURCE: str = "ReadMcpResourceTool"
TOOL_BASH: str = "Bash"

#: The kinds of a transcript call.
CALL_MCP: str = "mcp"
CALL_RESOURCE: str = "resource"
CALL_BASH: str = "bash"
CALL_BUILTIN: str = "builtin"

#: The status of a step after the matching.
STATUS_MATCHED: str = "matched"
STATUS_MISSING: str = "missing"

#: The agent's two report values.
REPORT_PASS: str = "PASS"
REPORT_FAIL: str = "FAIL"

#: The longest actual text kept in a step result, in characters (the
#: transcript holds the whole text).
MAX_ACTUAL_TEXT_CHARS: int = 2000

_MCP_TOOL_NAME = re.compile(r"mcp__(.+?)__(.+)")
_EXIT_LINE = re.compile(r"EXIT=(\d+)")

#: The id of the agent's `RESULT: <id> ...` line (the last one counts).
_RESULT_ID = re.compile(r"^RESULT:\s*(\S+)", re.MULTILINE)
#: The note Claude Code appends to a Bash result after a command that changed
#: the directory (`cd ...`): it comes after the command's own output, so after
#: the `EXIT=<n>` line too (seen for real in Phase 230).
_CWD_RESET_LINE = re.compile(r"Shell cwd was reset to .+")


@dataclass(frozen=True)
class ToolCall:
    """One tool call of the agent, with its result.

    Attributes:
        index: The position of the call in the transcript (0-based).
        tool_use_id: The id that pairs the call with its result.
        name: The tool name as the agent called it.
        kind: One of `CALL_MCP`, `CALL_RESOURCE`, `CALL_BASH`, `CALL_BUILTIN`.
        server: The MCP server entry (an MCP tool call or a resource read).
        tool: The bare tool name of an MCP tool call (prefix stripped).
        uri: The URI of a resource read.
        command: The command of a Bash call.
        has_result: False when the transcript has no result for the call.
        is_error: The error flag of the result.
        text: The result text (a Bash call: without the `EXIT=` line; a
            resource read: the text of the read contents).
        exit_code: The exit code of a Bash call whose output ends with
            `EXIT=<n>`, else None.
    """

    index: int
    tool_use_id: str
    name: str
    kind: str
    server: str | None = None
    tool: str | None = None
    uri: str | None = None
    command: str | None = None
    has_result: bool = False
    is_error: bool = False
    text: str = ""
    exit_code: int | None = None

    def actual(self) -> Actual:
        """Return the actual value of the call for the expressions."""
        result = Actual(
            is_error=None if self.kind == CALL_BASH else self.is_error, text=self.text, exit_code=self.exit_code
        )
        return result


@dataclass(frozen=True)
class AgentStepReport:
    """One line of the agent's final report.

    Attributes:
        result: `PASS` or `FAIL` (upper case), or the raw value.
        actual: The agent's short actual value.
    """

    result: str
    actual: str


@dataclass(frozen=True)
class StepResult:
    """One step of one call, matched and checked.

    Attributes:
        call: The call name.
        step_id: The step id.
        kind: The step kind.
        item: The exercised item (None for a `shell` step).
        status: `STATUS_MATCHED` or `STATUS_MISSING`.
        check_ok: True when the step matched and every expression holds.
        checks: The outcome per expression (empty for a missing step).
        actual: The actual value from the transcript (None when missing).
        server: The MCP server entry the matched call used.
        call_index: The position of the matched call in the transcript.
        tool_use_id: The id of the matched call.
        agent_result: The agent's reported result, or None.
        agent_actual: The agent's reported actual value, or None.
        note: Why the step is missing (empty otherwise).
    """

    call: str
    step_id: str
    kind: str
    item: str | None
    status: str
    check_ok: bool
    checks: tuple[CheckResult, ...] = ()
    actual: Actual | None = None
    server: str | None = None
    call_index: int | None = None
    tool_use_id: str | None = None
    agent_result: str | None = None
    agent_actual: str | None = None
    note: str = ""

    def to_json(self) -> dict[str, object]:
        """Return the step result as a JSON document (one entry of `steps.json`)."""
        actual: dict[str, object] | None = None
        if self.actual is not None:
            actual = {
                "is_error": self.actual.is_error,
                "exit_code": self.actual.exit_code,
                "text": self.actual.text[:MAX_ACTUAL_TEXT_CHARS],
                "text_chars": len(self.actual.text),
            }
        result: dict[str, object] = {
            "call": self.call,
            "step": self.step_id,
            "kind": self.kind,
            "item": self.item,
            "status": self.status,
            "check_ok": self.check_ok,
            "expected": [check.expected for check in self.checks],
            "checks": [{"expected": check.expected, "ok": check.ok, "detail": check.detail} for check in self.checks],
            "actual": actual,
            "server": self.server,
            "call_index": self.call_index,
            "tool_use_id": self.tool_use_id,
            "agent_result": self.agent_result,
            "agent_actual": self.agent_actual,
            "note": self.note,
        }
        return result


@dataclass
class _Pending:
    """A tool call whose result has not been read yet."""

    index: int
    tool_use_id: str
    name: str
    input: dict[str, object]
    has_result: bool = False
    is_error: bool = False
    content: object = None
    extra: dict[str, object] = field(default_factory=dict)


def _blocks(event: dict[str, object]) -> list[dict[str, object]]:
    """Return the content blocks of an `assistant` or `user` event."""
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    result = [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []
    return result


def content_text(content: object) -> str:
    """Return the text of a `tool_result` content (a string or a list of blocks)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block["text"]
            for block in content
            if isinstance(block, dict) and block.get("type") == BLOCK_TYPE_TEXT and isinstance(block.get("text"), str)
        ]
        result = "\n".join(parts)
        return result
    return ""


def split_exit(text: str) -> tuple[str, int | None]:
    """Split the output of a Bash call into the output and the exit code.

    Args:
        text: The result text of the Bash call.

    Returns:
        `(output, exit code)` when the last non-empty line is
        `EXIT=<n>`, else `(text, None)`. A trailing note of Claude Code
        that the shell's directory was reset is not part of the output.
    """
    assert isinstance(text, str), type(text)
    lines = text.rstrip().splitlines()
    while lines and _CWD_RESET_LINE.fullmatch(lines[-1].strip()):
        lines = lines[:-1]
    match = _EXIT_LINE.fullmatch(lines[-1].strip()) if lines else None
    if match is None:
        return text, None
    result = ("\n".join(lines[:-1]), int(match.group(1)))
    return result


def _resource_text(text: str) -> str:
    """Return the text of the contents of a resource read result."""
    try:
        document = json.loads(text)
    except json.JSONDecodeError:
        return text
    contents = document.get("contents") if isinstance(document, dict) else None
    if not isinstance(contents, list):
        return text
    parts = [item["text"] for item in contents if isinstance(item, dict) and isinstance(item.get("text"), str)]
    result = "\n".join(parts)
    return result


def _to_call(pending: _Pending) -> ToolCall:
    """Classify one call and normalise its result."""
    text = content_text(pending.content)
    values = pending.input
    base = {
        "index": pending.index,
        "tool_use_id": pending.tool_use_id,
        "name": pending.name,
        "has_result": pending.has_result,
        "is_error": pending.is_error,
    }
    mcp_name = _MCP_TOOL_NAME.fullmatch(pending.name)
    if mcp_name is not None and mcp_name.group(1) in SERVER_ENTRIES:
        result = ToolCall(kind=CALL_MCP, server=mcp_name.group(1), tool=mcp_name.group(2), text=text, **base)
        return result
    server, uri = values.get("server"), values.get("uri")
    if pending.name == TOOL_READ_RESOURCE and server in SERVER_ENTRIES and isinstance(uri, str):
        assert isinstance(server, str)
        shown = text if pending.is_error else _resource_text(text)
        result = ToolCall(kind=CALL_RESOURCE, server=server, uri=uri, text=shown, **base)
        return result
    command = values.get("command")
    if pending.name == TOOL_BASH and isinstance(command, str):
        output, exit_code = split_exit(text)
        result = ToolCall(kind=CALL_BASH, command=command, text=output, exit_code=exit_code, **base)
        return result
    result = ToolCall(kind=CALL_BUILTIN, text=text, **base)
    return result


def calls_from_events(events: list[dict[str, object]]) -> list[ToolCall]:
    """Return the tool calls of a list of transcript events, in call order."""
    assert isinstance(events, list), type(events)
    pending: list[_Pending] = []
    by_id: dict[str, _Pending] = {}
    for event in events:
        kind = event.get("type")
        if kind == EVENT_TYPE_ASSISTANT:
            for block in _blocks(event):
                if block.get("type") != BLOCK_TYPE_TOOL_USE or not isinstance(block.get("name"), str):
                    continue
                values = block.get("input")
                entry = _Pending(
                    index=len(pending),
                    tool_use_id=str(block.get("id") or ""),
                    name=str(block["name"]),
                    input=dict(values) if isinstance(values, dict) else {},
                )
                pending.append(entry)
                by_id[entry.tool_use_id] = entry
        elif kind == EVENT_TYPE_USER:
            for block in _blocks(event):
                target = by_id.get(str(block.get("tool_use_id") or ""))
                if block.get("type") != BLOCK_TYPE_TOOL_RESULT or target is None or target.has_result:
                    continue
                target.has_result = True
                target.is_error = block.get("is_error") is True
                target.content = block.get("content")
    result = [_to_call(entry) for entry in pending]
    return result


def read_calls(transcript_path: Path) -> list[ToolCall]:
    """Read the tool calls of one transcript file, in call order.

    Raises:
        OSError: The transcript cannot be read.
    """
    assert isinstance(transcript_path, Path), type(transcript_path)
    result = calls_from_events(read_events(transcript_path))
    return result


def parse_agent_report(result_text: str) -> dict[str, AgentStepReport]:
    """Parse the agent's final JSON lines (`{"step", "result", "actual"}`).

    Lines that are not such an object are ignored; a later line for the
    same step replaces an earlier one.

    Args:
        result_text: The agent's final text.

    Returns:
        The report per step id.
    """
    assert isinstance(result_text, str), type(result_text)
    result: dict[str, AgentStepReport] = {}
    for line in result_text.splitlines():
        text = line.strip()
        if not text.startswith("{"):
            continue
        try:
            entry = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict) or "step" not in entry or isinstance(entry["step"], dict | list):
            continue
        actual = entry.get("actual")
        result[str(entry["step"])] = AgentStepReport(
            result=str(entry.get("result") or "").upper(),
            actual=actual if isinstance(actual, str) else json.dumps(actual, ensure_ascii=False),
        )
    return result


def _normalise(command: str) -> str:
    result = " ".join(command.split())
    return result


def call_exercises(call: ToolCall, step: Step, server: str) -> bool:
    """Return True when a transcript call is a call of the step's declared item.

    Args:
        call: The transcript call.
        step: The step (with every placeholder filled in).
        server: The MCP server entry of the agent call.
    """
    if step.kind == STEP_TOOL:
        result = call.kind == CALL_MCP and call.tool == step.item and call.server == server
    elif step.kind == STEP_RESOURCE:
        result = call.kind == CALL_RESOURCE and call.uri == step.read_uri and call.server == server
    elif step.kind == STEP_CLI:
        assert step.item is not None
        result = call.kind == CALL_BASH and call.command is not None and runs_cli_item(call.command, step.item)
    elif step.kind == STEP_SHELL:
        assert step.command is not None
        result = (
            call.kind == CALL_BASH and call.command is not None and _normalise(step.command) in _normalise(call.command)
        )
    else:
        result = False
    return result


def _check(step: Step, actual: Actual) -> tuple[CheckResult, ...]:
    result = tuple(expressions.evaluate(expression, actual) for expression in step.expect)
    return result


def match_steps(
    call_name: str,
    steps: tuple[Step, ...],
    calls: list[ToolCall],
    server: str,
    report: dict[str, AgentStepReport] | None = None,
) -> list[StepResult]:
    """Match the steps of one plan-text call to its transcript calls and check them.

    Args:
        call_name: The call name.
        steps: The steps of the call, in order, with every placeholder
            filled in (no prompt steps).
        calls: The transcript calls, in call order.
        server: The MCP server entry of the call.
        report: The agent's report per step id, or None.

    Returns:
        One result per step, in step order.
    """
    assert isinstance(call_name, str) and call_name, call_name
    assert server in SERVER_ENTRIES, server
    reported = report or {}
    result: list[StepResult] = []
    cursor = 0
    for step in steps:
        assert step.kind != STEP_PROMPT, step.id
        agent = reported.get(step.id)
        common = {
            "call": call_name,
            "step_id": step.id,
            "kind": step.kind,
            "item": step.item,
            "agent_result": agent.result if agent is not None else None,
            "agent_actual": agent.actual if agent is not None else None,
        }
        found = next((call for call in calls[cursor:] if call_exercises(call, step, server)), None)
        if found is None:
            earlier = next((call for call in calls[:cursor] if call_exercises(call, step, server)), None)
            what = step.item if step.kind != STEP_SHELL else "the command"
            note = f"no call of {what} after the previous step's call"
            if earlier is not None:
                note = f"{note}; an earlier call exists at position {earlier.index} (out of order)"
            result.append(StepResult(status=STATUS_MISSING, check_ok=False, note=note, **common))
            continue
        cursor = found.index + 1
        note = ""
        if not found.has_result:
            checks: tuple[CheckResult, ...] = ()
            note = "the call has no result in the transcript"
        elif step.kind in BASH_STEP_KINDS and found.exit_code is None:
            checks = _check(step, found.actual())
            note = "the Bash output does not end with an EXIT=<n> line"
        else:
            checks = _check(step, found.actual())
        result.append(
            StepResult(
                status=STATUS_MATCHED,
                check_ok=found.has_result and all(check.ok for check in checks),
                checks=checks,
                actual=found.actual() if found.has_result else None,
                server=found.server if found.server is not None else server,
                call_index=found.index,
                tool_use_id=found.tool_use_id,
                note=note,
                **common,
            )
        )
    return result


def result_id(text: str) -> str | None:
    """Return the id of the last `RESULT: <id> ...` line of a text, or None."""
    found = _RESULT_ID.findall(text)
    result = found[-1] if found else None
    return result


def check_requirement(
    requirement: TranscriptRequirement, calls: list[ToolCall], server: str, reported_id: str | None
) -> CheckResult:
    """Check one transcript requirement of a prompt step (REQ-007).

    It holds when at least one MCP call of one of its tools, on `server`
    and with a result, satisfies every expression, `{{result.id}}` filled
    in with the id of the agent's `RESULT:` line.

    Args:
        requirement: The requirement (every other placeholder filled in).
        calls: The transcript calls of the prompt call.
        server: The MCP server entry of the call.
        reported_id: The id of the agent's `RESULT:` line, or None.
    """
    tools = " or ".join(requirement.tools)
    expected = f"transcript: a call of {tools}: " + "; ".join(expressions.describe(item) for item in requirement.expect)
    try:
        values = {} if reported_id is None else {PLACEHOLDER_RESULT_ID: reported_id}
        checks_of = tuple(
            expressions.map_strings(
                item, lambda value, operator: substitute(value, values, escape=operator == expressions.OP_REGEX)
            )
            for item in requirement.expect
        )
    except PlanError:
        result = CheckResult(expected=expected, ok=False, detail="the final text has no RESULT: line with an id")
        return result
    candidates = [
        call
        for call in calls
        if call.kind == CALL_MCP and call.tool in requirement.tools and call.server == server and call.has_result
    ]
    if not candidates:
        result = CheckResult(expected=expected, ok=False, detail=f"no call of {tools} with a result")
        return result
    detail = ""
    for call in candidates:
        outcomes = [expressions.evaluate(item, call.actual()) for item in checks_of]
        if all(outcome.ok for outcome in outcomes):
            result = CheckResult(expected=expected, ok=True)
            return result
        failed = next(outcome for outcome in outcomes if not outcome.ok)
        detail = (
            f"{len(candidates)} call(s), none holds; "
            f"the last (position {call.index}): {failed.expected}: {failed.detail}"
        )
    result = CheckResult(expected=expected, ok=False, detail=detail)
    return result


def check_prompt_step(
    call_name: str,
    step: Step,
    server: str,
    agent_result: AgentResult | None,
    calls: list[ToolCall] | None = None,
) -> StepResult:
    """Check the one step of a slash-command call against its result event and transcript.

    A prompt has no tool call of its own in the transcript: the step is
    matched by the invocation the runner sent. Its expressions hold on the
    error flag and the final text of the call (the `RESULT:` line), and
    each of its transcript requirements must hold on the tool calls the
    prompt flow made (REQ-007: the outcome is the `RESULT:` line and the
    transcript, never the agent's line alone).

    Args:
        call_name: The call name.
        step: The prompt step.
        server: The MCP server entry of the call.
        agent_result: The parsed result event, or None when the call did
            not run or produced none.
        calls: The transcript calls of the prompt call (None: none).
    """
    assert step.kind == STEP_PROMPT, step.id
    if agent_result is None:
        result = StepResult(
            call=call_name,
            step_id=step.id,
            kind=step.kind,
            item=step.item,
            status=STATUS_MISSING,
            check_ok=False,
            note="the call has no result event",
        )
        return result
    actual = Actual(is_error=agent_result.is_error, text=agent_result.result_text)
    reported_id = result_id(agent_result.result_text)
    checks = _check(step, actual) + tuple(
        check_requirement(requirement, calls or [], server, reported_id) for requirement in step.transcript
    )
    result = StepResult(
        call=call_name,
        step_id=step.id,
        kind=step.kind,
        item=step.item,
        status=STATUS_MATCHED,
        check_ok=all(check.ok for check in checks),
        checks=checks,
        actual=actual,
        server=server,
    )
    return result
    actual = Actual(is_error=agent_result.is_error, text=agent_result.result_text)
    checks = _check(step, actual)
    result = StepResult(
        call=call_name,
        step_id=step.id,
        kind=step.kind,
        item=step.item,
        status=STATUS_MATCHED,
        check_ok=all(check.ok for check in checks),
        checks=checks,
        actual=actual,
        server=server,
    )
    return result
