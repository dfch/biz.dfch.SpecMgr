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

"""The host side of the runner's own MCP client (Task 220.100).

The runner talks to the server under test through `container_client.py`,
which runs inside the Claude Code container (`docker exec`) in the
environment of the server checkout. `ContainerClient` builds the
`docker exec` call, hands it to the `Host` wrappers and parses the one
result line. Each `run` starts its own stdio server process and runs all
its requests in one session.

What the runner reads here never counts for the coverage: the coverage
is taken from the agent's transcripts only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .config import CONTAINER_RUN_DIR
from .host import CommandResult, Host
from .workspace import CHECKOUT_NAME

#: The script that runs in the container, as text.
CLIENT_SCRIPT: str = (Path(__file__).resolve().parent / "container_client.py").read_text(encoding="utf-8")

#: The prefix of the script's result line (the same value as in the script).
RESULT_MARKER: str = "AGENT_TEST_CLIENT_RESULT="

OP_SURFACE: str = "surface"
OP_CALL_TOOL: str = "call_tool"
OP_READ_RESOURCE: str = "read_resource"

#: The server checkout inside the container.
CONTAINER_CHECKOUT: str = f"{CONTAINER_RUN_DIR}/{CHECKOUT_NAME}"

#: The command that starts the stdio server under test in the container.
SERVER_COMMAND: str = "uv"
SERVER_ARGS: tuple[str, ...] = ("run", "--frozen", "--directory", CONTAINER_CHECKOUT, "specmgr", "mcp")

#: The timeout of one client run in seconds.
CLIENT_TIMEOUT_S: float = 600.0

#: The longest tail of the error output that goes into a message.
MAX_ERROR_CHARS: int = 600


@dataclass(frozen=True)
class ToolAnswer:
    """The answer of one tool call of the runner's client.

    Attributes:
        is_error: True when the tool raised.
        text: The text content of the result.
    """

    is_error: bool
    text: str


def surface_request() -> dict[str, object]:
    """Return the request that lists the registered surface."""
    result: dict[str, object] = {"op": OP_SURFACE}
    return result


def call_tool_request(name: str, arguments: dict[str, object] | None = None) -> dict[str, object]:
    """Return the request that calls one tool."""
    assert isinstance(name, str) and name.strip(), name
    result: dict[str, object] = {"op": OP_CALL_TOOL, "name": name, "arguments": dict(arguments or {})}
    return result


def read_resource_request(uri: str) -> dict[str, object]:
    """Return the request that reads one resource."""
    assert isinstance(uri, str) and uri.strip(), uri
    result: dict[str, object] = {"op": OP_READ_RESOURCE, "uri": uri}
    return result


def parse_client_output(proc: CommandResult, expected: int) -> list[dict[str, object]]:
    """Parse the output of one client run.

    Args:
        proc: The result of the `docker exec` call.
        expected: The number of requests that were sent.

    Returns:
        One answer per request, in order.

    Raises:
        RuntimeError: The run failed or printed no valid result line.
    """
    assert isinstance(proc, CommandResult), type(proc)
    line = next((item for item in reversed(proc.stdout.splitlines()) if item.startswith(RESULT_MARKER)), None)
    if not proc.ok or line is None:
        tail = " ".join((proc.stderr or proc.stdout).split())[-MAX_ERROR_CHARS:]
        raise RuntimeError(f"the MCP client in the container failed (exit code {proc.returncode}): {tail}")
    try:
        answers = json.loads(line.removeprefix(RESULT_MARKER))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"the MCP client in the container printed no valid result: {exc}") from exc
    if (
        not isinstance(answers, list)
        or len(answers) != expected
        or not all(isinstance(answer, dict) for answer in answers)
    ):
        raise RuntimeError(f"the MCP client in the container gave no answer list of {expected} entries")
    result: list[dict[str, object]] = answers
    return result


class ContainerClient:
    """The runner's MCP client: one stdio server session per `run`, in the container."""

    def __init__(self, host: Host, container: str, timeout: float = CLIENT_TIMEOUT_S) -> None:
        """Initialize the client.

        Args:
            host: The host tools.
            container: The name of the Claude Code container.
            timeout: The limit of one run in seconds.
        """
        assert isinstance(host, Host), type(host)
        assert isinstance(container, str) and container.strip() and not container.startswith("-"), container
        self._host: Host = host
        self._container: str = container
        self._timeout: float = timeout

    def command(self, requests: list[dict[str, object]]) -> list[str]:
        """Return the `docker` arguments of one client run."""
        assert isinstance(requests, list) and requests, requests
        document = {"server": {"command": SERVER_COMMAND, "args": list(SERVER_ARGS)}, "requests": requests}
        result = [
            "exec",
            "--workdir",
            CONTAINER_CHECKOUT,
            self._container,
            "uv",
            "run",
            "--frozen",
            "python",
            "-c",
            CLIENT_SCRIPT,
            json.dumps(document),
        ]
        return result

    def run(self, requests: list[dict[str, object]]) -> list[dict[str, object]]:
        """Run the requests in one server session.

        Args:
            requests: The requests (see `surface_request`,
                `call_tool_request`, `read_resource_request`).

        Returns:
            One answer per request, in order.

        Raises:
            RuntimeError: The run failed.
        """
        proc = self._host.docker(self.command(requests), timeout=self._timeout)
        result = parse_client_output(proc, len(requests))
        return result

    def call_tools(self, calls: list[tuple[str, dict[str, object]]]) -> list[ToolAnswer]:
        """Call several tools in one server session.

        Args:
            calls: The `(tool name, arguments)` pairs.

        Returns:
            One answer per call, in order.

        Raises:
            RuntimeError: The run failed.
        """
        answers = self.run([call_tool_request(name, arguments) for name, arguments in calls])
        result = [
            ToolAnswer(is_error=answer.get("is_error") is True, text=str(answer.get("text") or ""))
            for answer in answers
        ]
        return result
