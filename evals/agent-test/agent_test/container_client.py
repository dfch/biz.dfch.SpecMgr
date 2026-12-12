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

"""The runner's MCP client, run INSIDE the Claude Code container (Task 220.100).

This file is never imported by the harness: `mcpclient.py` reads its text
and runs it in the container as

    uv run --frozen python -c <this file> <request JSON>

with the server checkout as the working directory, because the `mcp`
package and the code of the commit under test live in that environment.
It needs the standard library and `mcp` only.

The request is one JSON object:

    {"server": {"command": "uv", "args": [...]},
     "requests": [{"op": "surface"},
                  {"op": "call_tool", "name": "list_dec", "arguments": {}},
                  {"op": "read_resource", "uri": "specmgr://version"}]}

The script starts the server over stdio, runs the requests in order in
one session and prints one line `AGENT_TEST_CLIENT_RESULT=<JSON list>`
with one answer per request:

- `surface`: `{"tools": [...], "resources": [...], "resource_templates":
  [...], "prompts": [{"name", "arguments": [{"name", "required"}]}]}`;
- `call_tool`: `{"is_error": bool, "text": "<the text content>"}`;
- `read_resource`: `{"text": "<the text content>"}`.

The MCP SDK's stdio client gives the server process only a reduced
default environment, so the script passes its own, full environment
explicitly: the variable rules of the run (`SPECMGR_DOCS_DIR`, ...) must
reach the server.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

#: The prefix of the one result line (the server may write other lines).
RESULT_MARKER: str = "AGENT_TEST_CLIENT_RESULT="

OP_SURFACE: str = "surface"
OP_CALL_TOOL: str = "call_tool"
OP_READ_RESOURCE: str = "read_resource"


def _attribute(value: object, *names: str) -> object:
    """Return the first attribute that exists (the SDK renamed some fields)."""
    for name in names:
        if hasattr(value, name):
            found: object = getattr(value, name)
            return found
    raise AttributeError(f"{type(value).__name__} has none of {names}")


async def _pages(method: object, *attributes: str) -> list[object]:
    """Call a `list_*` method until its cursor is exhausted."""
    result: list[object] = []
    cursor: object = None
    while True:
        if cursor is None:
            page = await method()  # type: ignore[operator]
        else:
            try:
                from mcp import types  # noqa: PLC0415 -- only present in the container

                page = await method(params=types.PaginatedRequestParams(cursor=cursor))  # type: ignore[operator]
            except (TypeError, AttributeError):
                page = await method(cursor=cursor)  # type: ignore[operator]
        items = _attribute(page, *attributes)
        assert isinstance(items, list), type(items)
        result.extend(items)
        cursor = getattr(page, "next_cursor", None) or getattr(page, "nextCursor", None)
        if not cursor:
            return result


def _text(blocks: object) -> str:
    """Join the text of the content blocks of a result."""
    parts = [block.text for block in blocks or [] if isinstance(getattr(block, "text", None), str)]  # type: ignore[attr-defined]
    result = "\n".join(parts)
    return result


async def _surface(session: object) -> dict[str, object]:
    """List the registered tools, resources, resource templates and prompts."""
    tools = await _pages(session.list_tools, "tools")  # type: ignore[attr-defined]
    resources = await _pages(session.list_resources, "resources")  # type: ignore[attr-defined]
    templates = await _pages(session.list_resource_templates, "resource_templates", "resourceTemplates")  # type: ignore[attr-defined]
    prompts = await _pages(session.list_prompts, "prompts")  # type: ignore[attr-defined]
    result: dict[str, object] = {
        "tools": [tool.name for tool in tools],  # type: ignore[attr-defined]
        "resources": [str(resource.uri) for resource in resources],  # type: ignore[attr-defined]
        "resource_templates": [str(_attribute(template, "uri_template", "uriTemplate")) for template in templates],
        "prompts": [
            {
                "name": prompt.name,  # type: ignore[attr-defined]
                "arguments": [
                    {"name": argument.name, "required": bool(argument.required)}
                    for argument in (prompt.arguments or [])  # type: ignore[attr-defined]
                ],
            }
            for prompt in prompts
        ],
    }
    return result


async def _answer(session: object, request: dict[str, object]) -> dict[str, object]:
    """Run one request."""
    operation = request.get("op")
    if operation == OP_SURFACE:
        result = await _surface(session)
        return result
    if operation == OP_CALL_TOOL:
        called = await session.call_tool(request["name"], request.get("arguments") or {})  # type: ignore[attr-defined]
        flag = getattr(called, "is_error", None)
        if flag is None:
            flag = getattr(called, "isError", False)
        result = {"is_error": bool(flag), "text": _text(called.content)}
        return result
    if operation == OP_READ_RESOURCE:
        read = await session.read_resource(request["uri"])  # type: ignore[attr-defined]
        result = {"text": _text(read.contents)}
        return result
    raise ValueError(f"unknown op {operation!r}")


async def _run(document: dict[str, object]) -> list[dict[str, object]]:
    """Start the server over stdio and run every request in one session."""
    from mcp.client.session import ClientSession  # noqa: PLC0415 -- only present in the container
    from mcp.client.stdio import StdioServerParameters, stdio_client  # noqa: PLC0415

    server = document["server"]
    assert isinstance(server, dict), type(server)
    requests = document["requests"]
    assert isinstance(requests, list), type(requests)
    parameters = StdioServerParameters(command=server["command"], args=list(server["args"]), env=dict(os.environ))
    result: list[dict[str, object]] = []
    async with stdio_client(parameters) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        for request in requests:
            result.append(await _answer(session, request))
    return result


def main(argv: list[str]) -> int:
    """Run the request given as the one argument and print the result line."""
    document = json.loads(argv[1])
    answers = asyncio.run(_run(document))
    print(RESULT_MARKER + json.dumps(answers), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
