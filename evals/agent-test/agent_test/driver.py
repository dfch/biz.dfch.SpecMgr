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

"""The agent driver interface and the stub driver (Task 200.120, REQ-017).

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
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

#: The `type` of the final event of a `stream-json` transcript.
EVENT_TYPE_RESULT: str = "result"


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
    """

    is_error: bool
    subtype: str = ""
    num_turns: int = 0
    duration_ms: int = 0
    usage: dict[str, object] = field(default_factory=dict)
    result_text: str = ""
    raw: dict[str, object] = field(default_factory=dict)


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


def parse_result_event(transcript_path: Path) -> AgentResult:
    """Parse the final `result` event of a `stream-json` transcript.

    Lines that are not a JSON object are ignored (the stream may carry
    non-event output); the last `result` event wins.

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
    for line in transcript_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            candidate = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict) and candidate.get("type") == EVENT_TYPE_RESULT:
            event = candidate
    if event is None:
        raise RuntimeError(f"no result event in transcript {transcript_path}")
    usage = event.get("usage")
    num_turns = event.get("num_turns")
    duration_ms = event.get("duration_ms")
    text = event.get("result")
    result = AgentResult(
        # a result event without an explicit `is_error: false` is a failure
        is_error=event.get("is_error") is not False,
        subtype=str(event.get("subtype") or ""),
        num_turns=num_turns if isinstance(num_turns, int) else 0,
        duration_ms=duration_ms if isinstance(duration_ms, int) else 0,
        usage=dict(usage) if isinstance(usage, dict) else {},
        result_text=text if isinstance(text, str) else "",
        raw=event,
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


class UnavailableDriver:
    """The placeholder for the Claude Code driver until Task 210.130.

    Every call fails loudly, so a run started before the real driver
    exists can never report a pass.
    """

    def run(self, call: AgentCall) -> AgentResult:
        """Refuse the call.

        Args:
            call: The call.

        Raises:
            RuntimeError: Always.
        """
        assert isinstance(call, AgentCall), type(call)
        raise RuntimeError("the Claude Code driver is not implemented yet (Task 210.130)")
