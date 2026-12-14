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

"""The agent driver interface, the stub driver and the Claude Code driver.

Task 200.120 (the interface, REQ-017) and Task 210.130 (Claude Code).

The runner keeps the agent behind ONE call:

    driver.run(AgentCall(prompt, cwd, mcp_config, transcript_path)) -> AgentResult

- `prompt` is either the plan text of one area or a slash command
  (`/mcp__<server>__<prompt> <arguments>`);
- `cwd` is the agent's working directory;
- `mcp_config` is the MCP config file of the call (one server entry);
- `transcript_path` is where the driver writes the call's full
  `stream-json` transcript, one JSON event per line.

The driver writes the transcript and returns the parsed final `result`
event. A driver raises `RuntimeError` when the call produced no `result`
event at all; a call that ran but failed is an `AgentResult` with
`is_error` True (the driver reads `is_error`, never `subtype`: an
unauthenticated call ends with `subtype: success`).

Another agent or model replaces Claude Code by providing another class
with this `run` method; nothing else in the pipeline knows the agent.
`StubDriver` is the implementation the unit tests use: it replays a
canned transcript, without Claude and without Docker.

`ClaudeCodeDriver` is the real one. A call is

    docker exec --workdir <cwd> <container> claude -p --output-format stream-json
        --verbose --dangerously-skip-permissions --strict-mcp-config
        --mcp-config <config> -- <prompt>

in the Claude Code container (`--mcp-config` takes several values, so
the prompt must follow a `--`; without it Claude Code reads the prompt as
a second config file). The `stream-json` output is teed while the
agent runs: every line goes to the call's transcript file, and a short
progress line per event goes to the terminal. The call's paths are host
paths inside the run directory; the driver maps them to the mount point
in the container. The driver knows no secret: the token is in the
container's environment only.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from .config import CONTAINER_RUN_DIR
from .host import Host

EVENT_TYPE_RESULT: str = "result"
EVENT_TYPE_SYSTEM: str = "system"
EVENT_TYPE_ASSISTANT: str = "assistant"
EVENT_SUBTYPE_INIT: str = "init"
#: The field of the synthetic `assistant` event that Claude Code writes for a
#: slash command it ran itself (an MCP prompt), and the outcome of a failed one.
#: A failed MCP prompt (the server's `prompts/get` raised) ends with a `result`
#: event with `is_error: false` and 0 turns, whose text is the error
#: ("ProtocolError: Internal server error"); this outcome is the only sign.
FIELD_LOCAL_COMMAND_OUTCOME: str = "local_command_outcome"
LOCAL_COMMAND_FAILED: str = "failed"
BLOCK_TYPE_TOOL_USE: str = "tool_use"
BLOCK_TYPE_TEXT: str = "text"

#: The prefix that would make a container name parse as an option.
OPTION_PREFIX: str = "-"

#: The separator between the options of `claude` and the prompt.
PROMPT_SEPARATOR: str = "--"

#: The fixed options of every `claude -p` call.
CLAUDE_BASE_COMMAND: tuple[str, ...] = (
    "claude",
    "-p",
    "--output-format",
    "stream-json",
    "--verbose",
    "--dangerously-skip-permissions",
    "--strict-mcp-config",
)

#: The longest agent text in a progress line and the longest error tail in
#: a message, in characters.
MAX_PROGRESS_TEXT_CHARS: int = 160
MAX_ERROR_CHARS: int = 600


@dataclass(frozen=True)
class AgentCall:
    """One agent call.

    Attributes:
        prompt: The plan text of one area, or a slash command.
        cwd: The agent's working directory.
        mcp_config: The MCP config file of the call.
        transcript_path: The file the driver writes the transcript to.
    """

    prompt: str
    cwd: Path
    mcp_config: Path
    transcript_path: Path


@dataclass(frozen=True)
class AgentResult:
    """The parsed final `result` event of one agent call.

    Attributes:
        is_error: True when the call failed (the field the verdict reads).
        subtype: The event's `subtype` (informational only).
        num_turns: The number of agent turns.
        duration_ms: The wall time the agent reports, in milliseconds.
        usage: The token usage object of the event.
        result_text: The agent's final text (its per-step JSON lines).
        raw: The whole event, as parsed.
        wall_time_s: The wall time the driver measured, in seconds (0.0
            when the driver does not measure it).
        agent_version: The agent's version from the `init` event (the
            Claude Code version), or "" when the transcript has none.
        mcp_servers: The status per MCP server entry from the `init`
            event (e.g. `{"specmgr": "connected"}`).
    """

    is_error: bool
    subtype: str = ""
    num_turns: int = 0
    duration_ms: int = 0
    usage: dict[str, object] = field(default_factory=dict)
    result_text: str = ""
    raw: dict[str, object] = field(default_factory=dict)
    wall_time_s: float = 0.0
    agent_version: str = ""
    mcp_servers: dict[str, str] = field(default_factory=dict)


class AgentDriver(Protocol):
    """The one interface between the runner and an agent."""

    def run(self, call: AgentCall) -> AgentResult:
        """Run one agent call, write its transcript, return its result event.

        Args:
            call: The call.

        Returns:
            The parsed final `result` event.

        Raises:
            RuntimeError: The call produced no `result` event.
        """
        ...


def read_events(transcript_path: Path) -> list[dict[str, object]]:
    """Read the events of a `stream-json` transcript.

    Lines that are not a JSON object are ignored (the stream may carry
    non-event output).

    Args:
        transcript_path: The transcript file, one JSON event per line.

    Returns:
        The events, in order.

    Raises:
        OSError: The transcript cannot be read.
    """
    assert isinstance(transcript_path, Path), type(transcript_path)
    result: list[dict[str, object]] = []
    for line in transcript_path.read_text(encoding="utf-8").splitlines():
        event = _parse_event(line)
        if event is not None:
            result.append(event)
    return result


def _parse_event(line: str) -> dict[str, object] | None:
    """Parse one transcript line; None when it is not a JSON object."""
    if not line.strip():
        return None
    try:
        candidate = json.loads(line)
    except json.JSONDecodeError:
        return None
    result: dict[str, object] | None = candidate if isinstance(candidate, dict) else None
    return result


def _is_init(event: dict[str, object]) -> bool:
    result = event.get("type") == EVENT_TYPE_SYSTEM and event.get("subtype") == EVENT_SUBTYPE_INIT
    return result


def _is_failed_local_command(event: dict[str, object]) -> bool:
    """Return True for the synthetic event of a slash command that failed."""
    outcome = event.get(FIELD_LOCAL_COMMAND_OUTCOME)
    result = isinstance(outcome, dict) and outcome.get("kind") == LOCAL_COMMAND_FAILED
    return result


def _mcp_server_status(event: dict[str, object]) -> dict[str, str]:
    """Return the status per MCP server entry of an `init` event."""
    result: dict[str, str] = {}
    servers = event.get("mcp_servers")
    if isinstance(servers, list):
        for server in servers:
            if isinstance(server, dict) and isinstance(server.get("name"), str):
                result[server["name"]] = str(server.get("status") or "")
    return result


def parse_result_event(transcript_path: Path) -> AgentResult:
    """Parse the final `result` event of a `stream-json` transcript.

    Lines that are not a JSON object are ignored; the last `result` event
    wins. The agent version and the MCP server status come from the first
    `system`/`init` event, when the transcript has one. A slash command that
    Claude Code reports as failed (`local_command_outcome.kind` is
    `failed`, e.g. an MCP prompt whose `prompts/get` raised) makes the
    call an error, although its `result` event says `is_error: false`.

    Args:
        transcript_path: The transcript file, one JSON event per line.

    Returns:
        The parsed result event.

    Raises:
        RuntimeError: The transcript has no `result` event.
        OSError: The transcript cannot be read.
    """
    assert isinstance(transcript_path, Path), type(transcript_path)
    event: dict[str, object] | None = None
    init: dict[str, object] | None = None
    failed_command = False
    for candidate in read_events(transcript_path):
        if candidate.get("type") == EVENT_TYPE_RESULT:
            event = candidate
        elif init is None and _is_init(candidate):
            init = candidate
        elif _is_failed_local_command(candidate):
            failed_command = True
    if event is None:
        raise RuntimeError(f"no result event in transcript {transcript_path}")
    usage = event.get("usage")
    num_turns = event.get("num_turns")
    duration_ms = event.get("duration_ms")
    text = event.get("result")
    version = init.get("claude_code_version") if init is not None else None
    result = AgentResult(
        # a result event without an explicit `is_error: false` is a failure
        is_error=event.get("is_error") is not False or failed_command,
        subtype=str(event.get("subtype") or ""),
        num_turns=num_turns if isinstance(num_turns, int) else 0,
        duration_ms=duration_ms if isinstance(duration_ms, int) else 0,
        usage=dict(usage) if isinstance(usage, dict) else {},
        result_text=text if isinstance(text, str) else "",
        raw=event,
        agent_version=version if isinstance(version, str) else "",
        mcp_servers=_mcp_server_status(init) if init is not None else {},
    )
    return result


class StubDriver:
    """An agent driver that replays canned transcripts (no Claude, no Docker).

    A call is answered with the canned transcript registered for the file
    name of its `transcript_path` (e.g. `seed.ndjson`), else with the
    default one. The canned file is copied to `transcript_path`, exactly
    as a real driver would leave it, and then parsed.

    Attributes:
        calls: Every call received, in order (for assertions).
    """

    def __init__(self, default: Path, by_transcript_name: Mapping[str, Path] | None = None) -> None:
        """Initialize the stub.

        Args:
            default: The canned transcript replayed for every call that
                has no entry in `by_transcript_name`.
            by_transcript_name: Canned transcripts per transcript file name.
        """
        assert isinstance(default, Path), type(default)
        self._default: Path = default
        self._by_name: dict[str, Path] = dict(by_transcript_name or {})
        self.calls: list[AgentCall] = []

    def run(self, call: AgentCall) -> AgentResult:
        """Replay the canned transcript of the call.

        Args:
            call: The call.

        Returns:
            The parsed final `result` event of the canned transcript.

        Raises:
            RuntimeError: The canned transcript has no `result` event.
        """
        assert isinstance(call, AgentCall), type(call)
        self.calls.append(call)
        source = self._by_name.get(call.transcript_path.name, self._default)
        call.transcript_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, call.transcript_path)
        result = parse_result_event(call.transcript_path)
        return result


def to_container_path(path: Path, run_dir: Path) -> str:
    """Map a host path inside the run directory to its path in the container.

    Args:
        path: The host path.
        run_dir: The run directory (mounted at `CONTAINER_RUN_DIR`).

    Returns:
        The absolute container path.

    Raises:
        RuntimeError: The path is not inside the run directory (the
            container has no other mount).
    """
    assert isinstance(path, Path), type(path)
    assert isinstance(run_dir, Path), type(run_dir)
    try:
        relative = path.resolve().relative_to(run_dir.resolve())
    except ValueError as exc:
        raise RuntimeError(f"{path} is not inside the run directory {run_dir}") from exc
    parts = relative.parts
    result = "/".join((CONTAINER_RUN_DIR, *parts)) if parts else CONTAINER_RUN_DIR
    return result


def progress_line(event: dict[str, object]) -> str | None:
    """Summarise one transcript event for the terminal.

    Tool results and other bulky events give no line; a line never holds
    a tool's input or output.

    Args:
        event: The event.

    Returns:
        The progress line, or None for an event that is not shown.
    """
    assert isinstance(event, dict), type(event)
    kind = event.get("type")
    if _is_init(event):
        servers = ", ".join(f"{name}={status}" for name, status in _mcp_server_status(event).items())
        result: str | None = f"init: version {event.get('claude_code_version')}, mcp {servers or 'none'}"
        return result
    if kind == EVENT_TYPE_ASSISTANT:
        message = event.get("message")
        blocks = message.get("content") if isinstance(message, dict) else None
        parts: list[str] = []
        for block in blocks if isinstance(blocks, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == BLOCK_TYPE_TOOL_USE:
                parts.append(f"tool {block.get('name')}")
            elif block.get("type") == BLOCK_TYPE_TEXT and isinstance(block.get("text"), str):
                parts.append("text " + " ".join(block["text"].split())[:MAX_PROGRESS_TEXT_CHARS])
        result = "; ".join(parts) if parts else None
        return result
    if kind == EVENT_TYPE_RESULT:
        result = (
            f"result: is_error={event.get('is_error')}, subtype={event.get('subtype')}, "
            f"turns={event.get('num_turns')}, duration_ms={event.get('duration_ms')}"
        )
        return result
    return None


class ClaudeCodeDriver:
    """The agent driver for Claude Code in the run's container (Task 210.130)."""

    def __init__(
        self,
        host: Host,
        container: str,
        run_dir: Path,
        progress: Callable[[str], None] = print,
        timeout: float | None = None,
    ) -> None:
        """Initialize the driver.

        Args:
            host: The host tools.
            container: The name of the Claude Code container.
            run_dir: The run directory (the container's only mount).
            progress: The sink of the live progress lines.
            timeout: The limit of one call in seconds, or None for no
                limit (REQ-015: a run has no fixed time limit).
        """
        assert isinstance(host, Host), type(host)
        assert isinstance(container, str), type(container)
        assert container.strip() and not container.startswith(OPTION_PREFIX), container
        assert isinstance(run_dir, Path), type(run_dir)
        assert callable(progress)
        self._host: Host = host
        self._container: str = container
        self._run_dir: Path = run_dir
        self._progress: Callable[[str], None] = progress
        self._timeout: float | None = timeout

    def command(self, call: AgentCall) -> list[str]:
        """Return the `docker` arguments of one call.

        Args:
            call: The call.

        Returns:
            The arguments after `docker`.

        Raises:
            RuntimeError: A path of the call is outside the run directory.
        """
        assert isinstance(call, AgentCall), type(call)
        assert call.prompt.strip(), "the prompt must not be empty"
        result = [
            "exec",
            "--workdir",
            to_container_path(call.cwd, self._run_dir),
            self._container,
            *CLAUDE_BASE_COMMAND,
            "--mcp-config",
            to_container_path(call.mcp_config, self._run_dir),
            PROMPT_SEPARATOR,
            call.prompt,
        ]
        return result

    def run(self, call: AgentCall) -> AgentResult:
        """Run one `claude -p` call, tee its stream, return its result event.

        Args:
            call: The call.

        Returns:
            The parsed final `result` event, with the measured wall time.

        Raises:
            RuntimeError: The call produced no `result` event (the message
                names the exit code and the end of the error output).
            OSError: The transcript cannot be written.
        """
        assert isinstance(call, AgentCall), type(call)
        argv = self.command(call)
        name = call.transcript_path.stem
        call.transcript_path.parent.mkdir(parents=True, exist_ok=True)
        start = time.monotonic()
        with call.transcript_path.open("w", encoding="utf-8") as transcript:

            def on_line(line: str) -> None:
                transcript.write(line + "\n")
                transcript.flush()
                event = _parse_event(line)
                summary = progress_line(event) if event is not None else None
                if summary is not None:
                    self._progress(f"[{name}] {summary}")

            proc = self._host.stream(["docker", *argv], on_line, timeout=self._timeout)
        wall_time_s = time.monotonic() - start
        try:
            parsed = parse_result_event(call.transcript_path)
        except RuntimeError as exc:
            tail = " ".join(proc.stderr.split())[-MAX_ERROR_CHARS:]
            raise RuntimeError(f"{exc} (claude exit code {proc.returncode}; {tail or 'no error output'})") from exc
        result = dataclasses.replace(parsed, wall_time_s=wall_time_s)
        return result
