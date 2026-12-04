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

"""The surface discovery (run-order step 3, Task 220.100, REQ-003).

The tested surface is read at run time, never from a list in the
harness:

- the MCP surface (tools, resources, resource templates, prompts with
  their arguments) through the runner's own client, over stdio, inside
  the Claude Code container (`mcpclient.ContainerClient`);
- the CLI surface by walking the help: `specmgr --help` lists the
  commands, and a command whose own help lists commands again is a
  group, whose commands are walked in turn. A CLI item is the path of a
  leaf command (`version`, `diagram uc`); a group itself is not an item.

`Surface` is what the ownership check and the coverage check compare the
plans and the transcripts with.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import mcpclient
from .host import CommandResult, Host

KIND_TOOL: str = "tool"
KIND_RESOURCE: str = "resource"
KIND_RESOURCE_TEMPLATE: str = "resource_template"
KIND_PROMPT: str = "prompt"
KIND_CLI: str = "cli"

#: The item kinds of the surface, in report order.
ITEM_KINDS: tuple[str, ...] = (KIND_TOOL, KIND_RESOURCE, KIND_RESOURCE_TEMPLATE, KIND_PROMPT, KIND_CLI)

#: The program of the CLI surface.
CLI_PROGRAM: str = "specmgr"

#: The help option.
HELP_OPTION: str = "--help"

#: The variables that make the help output wide and plain, so that no
#: command name is wrapped or coloured.
HELP_ENVIRONMENT: tuple[str, ...] = ("COLUMNS=200", "NO_COLOR=1", "TERM=dumb")

#: The deepest command path the walk follows (a guard against a loop).
MAX_CLI_DEPTH: int = 4

#: The timeout of one help call in seconds.
HELP_TIMEOUT_S: float = 300.0

#: The longest tail of the error output that goes into a message.
MAX_ERROR_CHARS: int = 600

#: The separator of the words of a CLI item.
CLI_PATH_SEPARATOR: str = " "

#: The title line of the commands panel in the rich help, and of the
#: commands section in the plain help.
_PANEL_START = re.compile(r"^\s*╭─+\s*Commands\s*─")
_PANEL_END = re.compile(r"^\s*╰─")
_PANEL_ROW = re.compile(r"^\s*│ (\S+)")
_PLAIN_START = re.compile(r"^Commands:\s*$")
_PLAIN_ROW = re.compile(r"^  (\S+)")

#: A placeholder in a resource template (`{language}`).
_TEMPLATE_PLACEHOLDER = re.compile(r"\{[^{}/]+\}")


@dataclass(frozen=True)
class PromptInfo:
    """One registered prompt.

    Attributes:
        name: The prompt name.
        arguments: The argument names, in declared order.
        required: The names of the required arguments.
    """

    name: str
    arguments: tuple[str, ...] = ()
    required: tuple[str, ...] = ()


@dataclass(frozen=True)
class Surface:
    """The registered surface of the commit under test.

    Attributes:
        tools: The tool names.
        resources: The resource URIs.
        resource_templates: The resource templates (`specmgr://x/{y}`).
        prompts: The prompts.
        cli_commands: The paths of the leaf CLI commands (`diagram uc`).
    """

    tools: tuple[str, ...] = ()
    resources: tuple[str, ...] = ()
    resource_templates: tuple[str, ...] = ()
    prompts: tuple[PromptInfo, ...] = field(default_factory=tuple)
    cli_commands: tuple[str, ...] = ()

    def items(self, kind: str) -> tuple[str, ...]:
        """Return the item names of one kind, in registration order."""
        assert kind in ITEM_KINDS, kind
        result = {
            KIND_TOOL: self.tools,
            KIND_RESOURCE: self.resources,
            KIND_RESOURCE_TEMPLATE: self.resource_templates,
            KIND_PROMPT: tuple(prompt.name for prompt in self.prompts),
            KIND_CLI: self.cli_commands,
        }[kind]
        return result

    def counts(self) -> dict[str, int]:
        """Return the number of items per kind."""
        result = {kind: len(self.items(kind)) for kind in ITEM_KINDS}
        return result

    def to_json(self) -> dict[str, object]:
        """Return the surface as a JSON document (`surface.json`)."""
        result: dict[str, object] = {
            "counts": self.counts(),
            "tools": list(self.tools),
            "resources": list(self.resources),
            "resource_templates": list(self.resource_templates),
            "prompts": [
                {"name": prompt.name, "arguments": list(prompt.arguments), "required": list(prompt.required)}
                for prompt in self.prompts
            ],
            "cli_commands": list(self.cli_commands),
        }
        return result


def template_pattern(template: str) -> re.Pattern[str]:
    """Return the pattern a concrete URI must match to belong to a template.

    Args:
        template: The resource template (`specmgr://i18n/headings/{language}`).

    Returns:
        A pattern for `fullmatch`; each `{name}` matches one non-empty
        path segment.
    """
    assert isinstance(template, str) and template, template
    parts: list[str] = []
    position = 0
    for match in _TEMPLATE_PLACEHOLDER.finditer(template):
        parts.append(re.escape(template[position : match.start()]))
        parts.append("[^/]+")
        position = match.end()
    parts.append(re.escape(template[position:]))
    result = re.compile("".join(parts))
    return result


def matching_template(uri: str, surface: Surface) -> str | None:
    """Return the template a read URI belongs to, or None.

    A URI that is a registered resource itself never counts for a template.
    """
    assert isinstance(uri, str), type(uri)
    assert isinstance(surface, Surface), type(surface)
    if uri in surface.resources:
        return None
    result = next(
        (template for template in surface.resource_templates if template_pattern(template).fullmatch(uri)), None
    )
    return result


def _strings(value: object, what: str) -> tuple[str, ...]:
    """Return a list of strings of the client's answer as a tuple."""
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise RuntimeError(f"the surface answer has no valid list of {what}")
    duplicates = sorted({item for item in value if value.count(item) > 1})
    if duplicates:
        raise RuntimeError(f"the surface answer lists {what} twice: {', '.join(duplicates)}")
    result = tuple(value)
    return result


def parse_surface_answer(answer: dict[str, object]) -> Surface:
    """Parse the `surface` answer of the runner's client (no CLI commands yet).

    Args:
        answer: The answer of the `surface` request.

    Returns:
        The MCP part of the surface.

    Raises:
        RuntimeError: The answer is malformed.
    """
    assert isinstance(answer, dict), type(answer)
    prompts: list[PromptInfo] = []
    raw_prompts = answer.get("prompts")
    if not isinstance(raw_prompts, list):
        raise RuntimeError("the surface answer has no valid list of prompts")
    for raw in raw_prompts:
        if not isinstance(raw, dict) or not isinstance(raw.get("name"), str) or not raw["name"]:
            raise RuntimeError("the surface answer has a prompt without a name")
        arguments = [item for item in raw.get("arguments") or [] if isinstance(item, dict)]
        prompts.append(
            PromptInfo(
                name=raw["name"],
                arguments=tuple(str(item.get("name")) for item in arguments),
                required=tuple(str(item.get("name")) for item in arguments if item.get("required") is True),
            )
        )
    _strings([prompt.name for prompt in prompts], "prompts")
    result = Surface(
        tools=_strings(answer.get("tools"), "tools"),
        resources=_strings(answer.get("resources"), "resources"),
        resource_templates=_strings(answer.get("resource_templates"), "resource templates"),
        prompts=tuple(prompts),
    )
    return result


def parse_help_commands(help_text: str) -> list[str]:
    """Return the command names a help text lists.

    Reads the `Commands` panel of the rich help (Typer) and, as a
    fallback, the `Commands:` section of the plain help (Click). A row
    starts with the command name; a wrapped description line starts with
    white space and is skipped.

    Args:
        help_text: The output of `<command> --help`.

    Returns:
        The command names in listed order; empty for a leaf command.
    """
    assert isinstance(help_text, str), type(help_text)
    result: list[str] = []
    in_panel = False
    in_plain = False
    for line in help_text.splitlines():
        if in_panel:
            if _PANEL_END.match(line):
                in_panel = False
                continue
            row = _PANEL_ROW.match(line)
            if row:
                result.append(row.group(1))
        elif in_plain:
            row = _PLAIN_ROW.match(line)
            if row:
                result.append(row.group(1))
            elif line.strip() and not line.startswith(" "):
                in_plain = False
        elif _PANEL_START.match(line):
            in_panel = True
        elif _PLAIN_START.match(line):
            in_plain = True
    return result


def help_command(path: tuple[str, ...]) -> list[str]:
    """Return the command that prints the help of one command path, in the container."""
    result = ["env", *HELP_ENVIRONMENT, "uv", "run", "--frozen", CLI_PROGRAM, *path, HELP_OPTION]
    return result


def discover_cli(host: Host, container: str) -> tuple[str, ...]:
    """Walk the CLI help of the checkout under test.

    Args:
        host: The host tools.
        container: The name of the Claude Code container.

    Returns:
        The paths of the leaf commands, in help order (`diagram uc`).

    Raises:
        RuntimeError: A help call failed, the top-level help lists no
            command, or the walk is deeper than `MAX_CLI_DEPTH`.
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(container, str) and container.strip() and not container.startswith("-"), container

    def read_help(path: tuple[str, ...]) -> str:
        argv = ["exec", "--workdir", mcpclient.CONTAINER_CHECKOUT, container, *help_command(path)]
        proc: CommandResult = host.docker(argv, timeout=HELP_TIMEOUT_S)
        if not proc.ok:
            tail = " ".join((proc.stderr or proc.stdout).split())[-MAX_ERROR_CHARS:]
            name = CLI_PATH_SEPARATOR.join((CLI_PROGRAM, *path, HELP_OPTION))
            raise RuntimeError(f"`{name}` failed (exit code {proc.returncode}): {tail}")
        return proc.stdout

    leaves: list[str] = []

    def walk(path: tuple[str, ...], commands: list[str]) -> None:
        if MAX_CLI_DEPTH < len(path) + 1:
            raise RuntimeError(f"the CLI help walk is deeper than {MAX_CLI_DEPTH} levels at {path}")
        for name in commands:
            child = (*path, name)
            below = parse_help_commands(read_help(child))
            if below:
                walk(child, below)
            else:
                leaves.append(CLI_PATH_SEPARATOR.join(child))

    top = parse_help_commands(read_help(()))
    if not top:
        raise RuntimeError(f"`{CLI_PROGRAM} {HELP_OPTION}` lists no command")
    walk((), top)
    result = tuple(leaves)
    return result


def discover_surface(host: Host, container: str) -> Surface:
    """Discover the whole surface of the checkout under test.

    Args:
        host: The host tools.
        container: The name of the Claude Code container.

    Returns:
        The surface.

    Raises:
        RuntimeError: The client run or a help call failed, or the
            surface has no tool at all.
    """
    client = mcpclient.ContainerClient(host, container)
    answer = client.run([mcpclient.surface_request()])[0]
    mcp_surface = parse_surface_answer(answer)
    if not mcp_surface.tools:
        raise RuntimeError("the server under test registers no tool")
    result = Surface(
        tools=mcp_surface.tools,
        resources=mcp_surface.resources,
        resource_templates=mcp_surface.resource_templates,
        prompts=mcp_surface.prompts,
        cli_commands=discover_cli(host, container),
    )
    return result
