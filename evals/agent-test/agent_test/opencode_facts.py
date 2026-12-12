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

"""The pure comparisons of the OpenCode part (Phase 250, ACC-007).

No function here runs a command: each takes what the oc-farm host or the
instance's OpenCode API answered (already parsed) and the expected values
of this run, and returns the problems (each naming the item) plus the
recorded facts. `opencode.py` runs the commands and calls these.

The rules:

- every answer is an envelope; the payload is its `data` (an answer of
  another shape is a `ShapeError` that fails the check, never an empty list);
- the MCP entry: the `GET /api/mcp` payload (a list of `{name, status:
  {status, error}}`) lists the test entry with the status `connected` (an
  empty list means "not populated yet"; `failed` ends the wait, and its
  `error` goes into the detail);
- resources: the URIs the test entry serves (`GET /api/mcp/resource`, the
  items whose `server` is the entry) are
  exactly the discovered resources of the commit; resource templates
  likewise (both as sets, and the counts are recorded);
- prompts: every discovered prompt is a command `<entry>:<prompt>` in
  `GET /api/command`, and no other `<entry>:` command exists;
- the installed harness files: the names derived from the bundle paths
  (`command/<name>.md`, `agent/<name>.md`, `skill/<name>/SKILL.md`) are
  each listed: a command by its `name` in `GET /api/command`, an agent and
  a skill by its `id` in `GET /api/agent` and `GET /api/skill` (their
  `name` is a display name);
- sessions: `GET /api/session` is an empty list (no model call was made);
- the instance's `docker inspect`: the hardening facts and the variable
  NAMES are recorded (never a value), and a PyPI publishing variable
  (`PYPI_*`, `TWINE_*`, `UV_PUBLISH_TOKEN`) fails the check (REQ-010 as
  narrowed for the instance).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

#: The status of a connected MCP entry in `GET /api/mcp`.
MCP_CONNECTED: str = "connected"

#: The status of an MCP entry that will not connect without a change.
MCP_FAILED: str = "failed"

#: The separator between the server name and the prompt name of a prompt command.
PROMPT_COMMAND_SEPARATOR: str = ":"

#: The kinds of installed harness files and their bundle path patterns.
HARNESS_KIND_COMMAND: str = "command"
HARNESS_KIND_AGENT: str = "agent"
HARNESS_KIND_SKILL: str = "skill"
HARNESS_KINDS: tuple[str, ...] = (HARNESS_KIND_COMMAND, HARNESS_KIND_AGENT, HARNESS_KIND_SKILL)
_HARNESS_PATTERNS: dict[str, re.Pattern[str]] = {
    HARNESS_KIND_COMMAND: re.compile(r"command/([^/]+)\.md"),
    HARNESS_KIND_AGENT: re.compile(r"agent/([^/]+)\.md"),
    HARNESS_KIND_SKILL: re.compile(r"skill/([^/]+)/SKILL\.md"),
}

#: The variable names that are PyPI publishing secrets (REQ-010 for the instance).
_PYPI_PUBLISHING = re.compile(r"(PYPI_.*|TWINE_.*|UV_PUBLISH_TOKEN)")

#: The capability every instance must drop.
CAP_DROP_ALL: str = "ALL"

#: The security option that forbids new privileges.
NO_NEW_PRIVILEGES: str = "no-new-privileges"


@dataclass(frozen=True)
class Compared:
    """The outcome of one comparison.

    Attributes:
        problems: What does not hold, each naming the item.
        data: The recorded facts.
    """

    problems: list[str] = field(default_factory=list)
    data: dict[str, object] = field(default_factory=dict)


def harness_names(paths: list[str]) -> dict[str, list[str]]:
    """Return the command, agent and skill names the installed bundle files define.

    Args:
        paths: The bundle file paths (relative to `.opencode/`).

    Returns:
        The sorted names per kind (`command`, `agent`, `skill`); a path
        that defines none (a skill's reference file) is not listed.
    """
    assert isinstance(paths, list), type(paths)
    result: dict[str, list[str]] = {kind: [] for kind in HARNESS_KINDS}
    for path in paths:
        for kind, pattern in _HARNESS_PATTERNS.items():
            match = pattern.fullmatch(path)
            if match is not None:
                result[kind].append(match.group(1))
    result = {kind: sorted(names) for kind, names in result.items()}
    return result


def pypi_publishing_variables(names: list[str]) -> list[str]:
    """Return the variable names that are PyPI publishing secrets, sorted."""
    result = sorted(name for name in names if _PYPI_PUBLISHING.fullmatch(name))
    return result


def env_names(env: object) -> list[str]:
    """Return the variable names of a `Config.Env` list (never a value), sorted and unique."""
    result = (
        sorted({str(item).split("=", 1)[0] for item in env if isinstance(item, str)}) if isinstance(env, list) else []
    )
    return result


def compare_inspect(inspected: dict[str, object]) -> Compared:
    """Record the instance's hardening and variable names; fail on a PyPI publishing variable.

    oc-farm's own hardening is recorded, not judged (feature decision of
    2026-11-27 11:10: the harness hardens only the Claude Code container);
    the only rule is the PyPI one of REQ-010.

    Args:
        inspected: The first object of `docker inspect <instance>`.

    Returns:
        The problems and the facts (the variable names, never a value).
    """
    assert isinstance(inspected, dict), type(inspected)
    config = inspected.get("Config") if isinstance(inspected.get("Config"), dict) else {}
    host_config = inspected.get("HostConfig") if isinstance(inspected.get("HostConfig"), dict) else {}
    network = inspected.get("NetworkSettings") if isinstance(inspected.get("NetworkSettings"), dict) else {}
    assert isinstance(config, dict) and isinstance(host_config, dict) and isinstance(network, dict)
    names = env_names(config.get("Env"))
    publishing = pypi_publishing_variables(names)
    ports = network.get("Ports") if isinstance(network.get("Ports"), dict) else {}
    assert isinstance(ports, dict)
    published = sorted(port for port, bindings in ports.items() if bindings)
    security = [str(item) for item in host_config.get("SecurityOpt") or []]
    nano_cpus = host_config.get("NanoCpus")
    data: dict[str, object] = {
        "image_id": inspected.get("Image"),
        "user": config.get("User"),
        "image_ref": config.get("Image"),
        "cap_drop": list(host_config.get("CapDrop") or []),
        "cap_add": list(host_config.get("CapAdd") or []),
        "no_new_privileges": any(item.split(":")[0].split("=")[0] == NO_NEW_PRIVILEGES for item in security),
        "security_opt": security,
        "privileged": host_config.get("Privileged"),
        "read_only_root": host_config.get("ReadonlyRootfs"),
        "memory": host_config.get("Memory"),
        "cpus": nano_cpus / 1e9 if isinstance(nano_cpus, int) and nano_cpus else None,
        "pids": host_config.get("PidsLimit"),
        "published_ports": published,
        "network_mode": host_config.get("NetworkMode"),
        "env_names": names,
        "pypi_publishing_variables": publishing,
    }
    problems = [f"the instance has the PyPI publishing variable {name}" for name in publishing]
    result = Compared(problems, data)
    return result


class ShapeError(ValueError):
    """An API answer does not have the shape OpenCode 2.2.5 gave on the oc-farm host."""


def unwrap(answer: object, route: str) -> object:
    """Return the payload of an OpenCode API answer.

    Every answer is an envelope with the payload under `data`
    (`{"location": {...}, "data": ...}`, and `{"data": [...], "cursor": ...}`
    for `GET /api/session`).

    Raises:
        ShapeError: The answer is not such an envelope.
    """
    if not isinstance(answer, dict) or "data" not in answer:
        raise ShapeError(f"{route}: the answer is not an envelope with `data` (keys: {_keys(answer)})")
    result = answer["data"]
    return result


def _keys(value: object) -> str:
    """Return the keys or the type of a value, for a shape error."""
    result = ", ".join(sorted(str(key) for key in value)) if isinstance(value, dict) else type(value).__name__
    return result


def mcp_entries(data: object) -> dict[str, dict[str, object]]:
    """Return every entry of the `GET /api/mcp` payload with its status and error.

    The payload is a list of `{"name": ..., "status": {"status": ..., "error": ...}}`.

    Raises:
        ShapeError: The payload has another shape.
    """
    if not isinstance(data, list):
        raise ShapeError(f"/api/mcp: the payload is not a list ({_keys(data)})")
    result: dict[str, dict[str, object]] = {}
    for item in data:
        status = item.get("status") if isinstance(item, dict) else None
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not isinstance(status, dict):
            raise ShapeError(f"/api/mcp: an entry without `name` and a `status` object ({_keys(item)})")
        result[item["name"]] = {"status": status.get("status"), "error": status.get("error")}
    return result


def mcp_entry_status(data: object, entry: str) -> tuple[str | None, str | None]:
    """Return (status, error) of one entry of the `GET /api/mcp` payload; (None, None) when it is not listed."""
    assert isinstance(entry, str) and entry, entry
    found = mcp_entries(data).get(entry)
    if found is None:
        return None, None
    status, error = found.get("status"), found.get("error")
    result = (str(status) if status is not None else None, str(error) if error is not None else None)
    return result


def served_resources(data: object, entry: str) -> tuple[list[str], list[str]]:
    """Return the resource URIs and the resource templates one entry serves.

    The `GET /api/mcp/resource` payload is `{"resources": [...], "templates": [...]}`;
    every item names its entry in `server`; a resource has `uri`, a template
    `uriTemplate` (or `uri`).

    Raises:
        ShapeError: The payload or an item has another shape (never an empty answer instead).
    """
    if not isinstance(data, dict) or not isinstance(data.get("resources"), list):
        raise ShapeError(f"/api/mcp/resource: the payload has no `resources` list ({_keys(data)})")
    templates_raw = data.get("templates", [])
    if not isinstance(templates_raw, list):
        raise ShapeError("/api/mcp/resource: `templates` is not a list")
    resources: list[str] = []
    templates: list[str] = []
    for kind, items, target, keys in (
        ("resource", data["resources"], resources, ("uri",)),
        ("template", templates_raw, templates, ("uriTemplate", "uri")),
    ):
        for item in items:
            uri = next(
                (item.get(key) for key in keys if isinstance(item, dict) and isinstance(item.get(key), str)), None
            )
            if not isinstance(item, dict) or not isinstance(item.get("server"), str) or uri is None:
                raise ShapeError(
                    f"/api/mcp/resource: a {kind} item without `server` and {' or '.join(keys)} ({_keys(item)})"
                )
            if item["server"] == entry:
                target.append(uri)
    return resources, templates


def item_names(data: object, route: str, key: str) -> list[str]:
    """Return the `key` of every item of a list payload (`name` for commands, `id` for agents and skills).

    Raises:
        ShapeError: The payload is not a list of objects with that key.
    """
    if not isinstance(data, list):
        raise ShapeError(f"{route}: the payload is not a list ({_keys(data)})")
    result: list[str] = []
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get(key), str):
            raise ShapeError(f"{route}: an item without `{key}` ({_keys(item)})")
        result.append(item[key])
    return result


def compare_set(kind: str, expected: list[str], served: list[str]) -> list[str]:
    """Return the problems of a served set that must equal an expected set, naming each item."""
    missing = sorted(set(expected) - set(served))
    extra = sorted(set(served) - set(expected))
    result = [f"{kind} {item}: not served" for item in missing] + [
        f"{kind} {item}: served but not discovered" for item in extra
    ]
    if len(served) != len(set(served)):
        result.append(f"a {kind} is listed twice: {sorted({item for item in served if served.count(item) > 1})}")
    return result


def compare_prompts(entry: str, expected: list[str], commands: list[str]) -> Compared:
    """Every discovered prompt is a command `<entry>:<prompt>`, and no other `<entry>:` command exists."""
    prefix = f"{entry}{PROMPT_COMMAND_SEPARATOR}"
    served = [name.removeprefix(prefix) for name in commands if name.startswith(prefix)]
    problems = compare_set("prompt", expected, served)
    result = Compared(problems, {"prompts_expected": len(expected), "prompts_served": len(served)})
    return result


def compare_harness(expected: dict[str, list[str]], listed: dict[str, list[str]]) -> Compared:
    """Every installed command, agent and skill is listed by name (more may be listed: the instance's own)."""
    problems: list[str] = []
    data: dict[str, object] = {}
    for kind in HARNESS_KINDS:
        names = expected.get(kind, [])
        present = set(listed.get(kind, []))
        problems += [f"installed {kind} {name}: not listed by OpenCode" for name in names if name not in present]
        data[f"{kind}s_expected"] = len(names)
        data[f"{kind}s_listed"] = sum(1 for name in names if name in present)
    result = Compared(problems, data)
    return result


def skill_path_problems(names: list[str], paths: dict[str, str], root: str) -> list[str]:
    """Every installed skill OpenCode lists was loaded from the clone's `.opencode/skill/` (not a global copy)."""
    result = [
        f"installed skill {name}: loaded from {paths[name]}, not from {root}"
        for name in names
        if name in paths and not paths[name].startswith(f"{root}{name}/")
    ]
    return result
