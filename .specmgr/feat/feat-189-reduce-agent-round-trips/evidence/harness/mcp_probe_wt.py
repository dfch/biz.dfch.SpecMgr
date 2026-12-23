# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# feat-189 Phase 130 (Task 130.100): worktree-surface variant of the
# feat-128 Phase 100 throwaway MCP client (evidence/harness/mcp_probe.py).
# Connects to the WORKTREE specmgr MCP server (.venv/bin/specmgr) with a
# controlled CWD, so the server resolves its document base dirs relative
# to that CWD exactly like the agent sessions do. Everything else is
# unchanged from the baseline.

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

WT = Path("/home/user/src/biz.dfch.SpecMgr.worktrees/feat-189-reduce-agent-round-trips")

CMD = [
    str(WT / ".venv" / "bin" / "specmgr"),
    "mcp",
]


async def run(action: str, cwd: Path, argv: list[str]) -> None:
    server_params = StdioServerParameters(command=CMD[0], args=CMD[1:], cwd=str(cwd))
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            if action == "list":
                tools = await session.list_tools()
                print(f"TOOL COUNT: {len(tools.tools)}")
                print("TOOLS:")
                for t in tools.tools:
                    print(f"  {t.name}")
                    print(f"    description: {t.description}")
                prompts = await session.list_prompts()
                print(f"PROMPT COUNT: {len(prompts.prompts)}")
                print("PROMPTS:")
                for p in prompts.prompts:
                    args = ",".join(a.name for a in (p.arguments or []))
                    print(f"  {p.name}({args})")
                    print(f"    title: {p.title}")
                    print(f"    description: {p.description}")
                resources = await session.list_resources()
                print(f"RESOURCE COUNT: {len(resources.resources)}")
                print("RESOURCES:")
                for r in resources.resources:
                    print(f"  {r.uri}")
                    print(f"    name: {r.name}")
                    print(f"    title: {r.title}")
                    print(f"    description: {r.description}")
            elif action == "get_prompt":
                name = argv[0]
                arguments = json.loads(argv[1]) if len(argv) > 1 else {}
                result = await session.get_prompt(name, arguments)
                for message in result.messages:
                    content = message.content
                    text = getattr(content, "text", str(content))
                    print(text)
            elif action == "call_tool":
                name = argv[0]
                arguments = json.loads(argv[1]) if len(argv) > 1 else {}
                result = await session.call_tool(name, arguments)
                print(json.dumps(result.model_dump(), indent=1, default=str))
            elif action == "read_resource":
                uri = argv[0]
                result = await session.read_resource(uri)
                for content in result.contents:
                    text = getattr(content, "text", None)
                    print(text if text is not None else str(content))
            else:
                print(f"unknown action {action}", file=sys.stderr)
                sys.exit(2)


def main() -> int:
    action = sys.argv[1]
    cwd = Path(sys.argv[2])
    argv = sys.argv[3:]
    asyncio.run(run(action, cwd, argv))
    return 0


if __name__ == "__main__":
    sys.exit(main())
