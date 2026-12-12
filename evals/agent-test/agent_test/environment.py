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
"""The Docker environment of a run: image, network, sidecars, container.

Tasks 210.100 (image build), 210.110 (network, sidecars, teardown) and
210.120 (the container side of run-order steps 1 and 2).

The objects of one run, all named `specmgr-agent-test-<run id>-...`:

- the network `...-net`, created `--internal` (no route out);
- the egress proxy sidecar `...-proxy`, from the Claude Code image, on
  `bridge` and on the network (alias `proxy`), with the proxy script
  mounted read-only; it allows `CONNECT` to the allowlist on port 443;
- the PlantUML sidecar `...-plantuml`, on the network only (alias
  `plantuml`);
- the Claude Code container `...-claude`, on the network only, with the
  run directory as its only mount, started once (`sleep infinity`); every
  later step is a `docker exec`.

The Claude token reaches the Claude Code container through a temporary
env file (mode 600, outside the run directory) that is given to
`docker run --env-file` and deleted as soon as `docker run` returned,
whether it worked or not. The token is never an argument, never in a
message of this module and never in the recorded state.

Everything here goes through the `Host` wrappers; `teardown` removes
exactly the objects named above and nothing else.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import envrules
from .config import (
    CONTAINER_CLAUDE_CONFIG_DIR,
    CONTAINER_HOME,
    CONTAINER_PROXY_SCRIPT,
    CONTAINER_RUN_DIR,
    CONTAINER_UV_PYTHON,
    DOCKERFILE,
    EGRESS_PROXY_SCRIPT,
    MCP_HTTP_PORT,
    MCP_LOOPBACK_HOST,
    MCP_SSE_PORT,
    PLANTUML_ALIAS,
    PLANTUML_PORT,
    PROXY_ALIAS,
    PROXY_PORT,
    RESOURCE_PREFIX,
    RunConfig,
)
from .host import CommandResult, Host
from .workspace import CHECKOUT_NAME, CLI_CHECKOUT_NAME

#: The variable the token is passed in.
TOKEN_VARIABLE: str = "CLAUDE_CODE_OAUTH_TOKEN"

#: The variable that must never be set in the container (REQ-010).
API_KEY_VARIABLE: str = "ANTHROPIC_API_KEY"

#: The permission bits of the temporary token env file.
ENV_FILE_MODE: int = 0o600

#: The text a token value is replaced with in a message.
REDACTED: str = "<redacted>"

#: The hardening flags of every container the harness starts (REQ-011).
HARDENING_ARGS: tuple[str, ...] = ("--cap-drop", "ALL", "--security-opt", "no-new-privileges")

#: The user of the Claude Code container and the proxy sidecar: under
#: rootless Docker, uid 0 in the container is the host user, so the mount
#: is writable.
CONTAINER_USER: str = "0:0"

#: The Docker network the proxy sidecar reaches the outside through.
BRIDGE_NETWORK: str = "bridge"

#: The limits of the proxy sidecar.
PROXY_MEMORY_LIMIT: str = "256m"
PROXY_PIDS_LIMIT: int = 128

#: The limits of the PlantUML sidecar (a JVM server: more memory and
#: threads than the proxy, still bounded like every other container).
PLANTUML_MEMORY_LIMIT: str = "1g"
PLANTUML_PIDS_LIMIT: int = 512

#: The label every object of a run carries.
LABEL_RUN: str = f"{RESOURCE_PREFIX}.run"

#: The names of the three MCP server entries and their config files.
MCP_ENTRY_STDIO: str = "specmgr"
MCP_ENTRY_SSE: str = "specmgr-sse"
MCP_ENTRY_HTTP: str = "specmgr-http"
MCP_CONFIG_PREFIX: str = "mcp-"
MCP_CONFIG_SUFFIX: str = ".json"

#: The transports of the two background servers and their URL paths.
TRANSPORT_SSE: str = "sse"
TRANSPORT_HTTP: str = "streamable-http"
MCP_SSE_PATH: str = "/sse"
MCP_HTTP_PATH: str = "/mcp"

#: The `type` values of the two network entries in a Claude Code MCP config.
MCP_TYPE_SSE: str = "sse"
MCP_TYPE_HTTP: str = "http"

#: The directory of the background servers' logs inside the container.
CONTAINER_LOG_DIR: str = "/tmp/agent-test"  # noqa: S108 -- inside the container, not on the host

#: Timeouts in seconds.
BUILD_TIMEOUT_S: float = 3600.0
START_TIMEOUT_S: float = 120.0
SYNC_TIMEOUT_S: float = 1200.0
REGISTRY_TIMEOUT_S: float = 300.0
READY_TIMEOUT_S: int = 180
REMOVE_TIMEOUT_S: float = 120.0

#: The longest tail of a command's error output that goes into a message.
MAX_ERROR_CHARS: int = 600

#: The stderr text Docker prints for an object that does not exist (a
#: teardown treats that as removed).
_NOT_FOUND_MARKERS: tuple[str, ...] = ("no such container", "not found", "no such network")

#: The probe that waits, inside the container, until a URL answers without
#: the proxy (any HTTP status counts as an answer).
_HTTP_READY_SCRIPT: str = (
    "import sys, time, urllib.error, urllib.request\n"
    "opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))\n"
    "deadline = time.monotonic() + int(sys.argv[2])\n"
    "while True:\n"
    "    try:\n"
    "        opener.open(sys.argv[1], timeout=5).close()\n"
    "        break\n"
    "    except urllib.error.HTTPError:\n"
    "        break\n"
    "    except OSError:\n"
    "        if time.monotonic() > deadline:\n"
    "            sys.exit(1)\n"
    "        time.sleep(1)\n"
)

#: The probe that waits, inside the container, until a TCP port accepts.
_TCP_READY_SCRIPT: str = (
    "import socket, sys, time\n"
    "deadline = time.monotonic() + int(sys.argv[3])\n"
    "while True:\n"
    "    try:\n"
    "        socket.create_connection((sys.argv[1], int(sys.argv[2])), timeout=2).close()\n"
    "        break\n"
    "    except OSError:\n"
    "        if time.monotonic() > deadline:\n"
    "            sys.exit(1)\n"
    "        time.sleep(0.5)\n"
)

#: The wrapper that starts a background server with its output in a log
#: file (`$1` is the log file, the rest is the command).
_BACKGROUND_SCRIPT: str = 'log="$1"; shift; mkdir -p "$(dirname "$log")"; exec "$@" >"$log" 2>&1'


@dataclass(frozen=True)
class ResourceNames:
    """The Docker object names of one run.

    Attributes:
        prefix: The common prefix (`specmgr-agent-test-<run id>`).
        network: The internal network.
        proxy: The egress proxy sidecar.
        plantuml: The PlantUML sidecar.
        claude: The Claude Code container.
    """

    prefix: str
    network: str
    proxy: str
    plantuml: str
    claude: str

    @property
    def containers(self) -> tuple[str, str, str]:
        """Return the three container names, in removal order."""
        result = (self.claude, self.plantuml, self.proxy)
        return result


def resource_names(run_id: str) -> ResourceNames:
    """Return the Docker object names of one run.

    Args:
        run_id: The run id (letters, digits, `_`, `.`, `-`).

    Returns:
        The names.
    """
    assert isinstance(run_id, str), type(run_id)
    assert run_id.strip() and all(char.isalnum() or char in "_.-" for char in run_id), run_id
    prefix = f"{RESOURCE_PREFIX}-{run_id}"
    result = ResourceNames(
        prefix=prefix,
        network=f"{prefix}-net",
        proxy=f"{prefix}-proxy",
        plantuml=f"{prefix}-plantuml",
        claude=f"{prefix}-claude",
    )
    return result


@dataclass
class Environment:
    """The live state of one run's Docker environment.

    Created before the first Docker object, so a teardown after any
    failure knows what may exist.

    Attributes:
        names: The Docker object names.
        run_id: The run id.
        env_file: The temporary token env file while it exists, else None.
        started: True once the first Docker object may exist.
        image_ids: The image id per image reference.
        variables: The evaluated `_envregistry` variables (run record).
        mcp_configs: The MCP config file per server entry name.
    """

    names: ResourceNames
    run_id: str
    env_file: Path | None = None
    started: bool = False
    image_ids: dict[str, str | None] = field(default_factory=dict)
    variables: list[envrules.VariableState] = field(default_factory=list)
    mcp_configs: dict[str, Path] = field(default_factory=dict)


def _tail(text: str) -> str:
    """Return the end of a command's error output, on one line."""
    result = " ".join(text.split())[-MAX_ERROR_CHARS:]
    return result


def _require(proc: CommandResult, what: str, secret: str | None = None) -> CommandResult:
    """Raise when a command failed.

    Args:
        proc: The command result.
        what: What the command was meant to do (the message subject).
        secret: A value that must not appear in the message, or None.

    Returns:
        The command result, when it is ok.

    Raises:
        RuntimeError: The command failed.
    """
    if proc.ok:
        return proc
    detail = _tail(proc.stderr or proc.stdout)
    if secret:
        detail = detail.replace(secret, REDACTED)
    raise RuntimeError(f"{what} failed (exit code {proc.returncode}): {detail}")


# -- the image ---------------------------------------------------------------


def build_image_args(config: RunConfig) -> list[str]:
    """Return the `docker build` arguments of the Claude Code image."""
    assert isinstance(config, RunConfig), type(config)
    result = [
        "build",
        "--provenance=false",
        "--tag",
        config.claude_image,
        "--file",
        str(DOCKERFILE),
        str(DOCKERFILE.parent),
    ]
    return result


def image_id(host: Host, image: str) -> str | None:
    """Return the id of a locally present image, or None."""
    assert isinstance(host, Host), type(host)
    assert isinstance(image, str) and image.strip() and not image.startswith("-"), image
    proc = host.docker(["image", "inspect", image, "--format", "{{.Id}}"])
    found = proc.stdout.strip()
    result: str | None = found if proc.ok and found else None
    return result


def build_image(host: Host, config: RunConfig) -> str:
    """Build the Claude Code image and return its id (Task 210.100).

    Args:
        host: The host tools.
        config: The run configuration.

    Returns:
        The image id (`sha256:...`).

    Raises:
        RuntimeError: The build failed or the image is missing after it.
    """
    assert isinstance(host, Host), type(host)
    _require(host.docker(build_image_args(config), timeout=BUILD_TIMEOUT_S), f"docker build of {config.claude_image}")
    result = image_id(host, config.claude_image)
    if result is None:
        raise RuntimeError(f"image {config.claude_image} is missing after the build")
    return result


# -- the token env file ------------------------------------------------------


def default_secret_dir() -> Path:
    """Return the default directory of the temporary token env file.

    Returns:
        `$XDG_RUNTIME_DIR` (a per-user, memory-backed directory) when it
        is a directory, else the system temporary directory.
    """
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
    result = Path(runtime_dir) if runtime_dir and Path(runtime_dir).is_dir() else Path(tempfile.gettempdir())
    return result


def read_token(token_file: Path) -> str:
    """Read the raw token file.

    Args:
        token_file: The raw token file.

    Returns:
        The token.

    Raises:
        RuntimeError: The file is not one token (the message never holds
            a part of the content).
        OSError: The file cannot be read.
    """
    assert isinstance(token_file, Path), type(token_file)
    result = token_file.read_text(encoding="utf-8").strip()
    if not result or any(char.isspace() for char in result):
        raise RuntimeError(f"token file {token_file} does not hold exactly one token (empty, or white space inside)")
    return result


def write_token_env_file(token: str, run_dir: Path, secret_dir: Path | None = None) -> Path:
    """Write the temporary env file that carries the token.

    Args:
        token: The token.
        run_dir: The run directory; the env file must be outside it.
        secret_dir: The directory to write to, or None for the default.

    Returns:
        The env file (mode 600, a fresh unique name).

    Raises:
        RuntimeError: The directory is inside the run directory.
        OSError: The file cannot be written.
    """
    assert isinstance(token, str) and token.strip(), "the token must not be empty"
    assert isinstance(run_dir, Path), type(run_dir)
    directory = (secret_dir if secret_dir is not None else default_secret_dir()).resolve()
    if directory.is_relative_to(run_dir.resolve()):
        raise RuntimeError(f"the token env file directory {directory} is inside the run directory")
    descriptor, name = tempfile.mkstemp(prefix=f"{RESOURCE_PREFIX}-", suffix=".env", dir=directory)
    result = Path(name)
    try:
        os.fchmod(descriptor, ENV_FILE_MODE)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(f"{TOKEN_VARIABLE}={token}\n")
    except BaseException:
        remove_env_file(result)
        raise
    return result


def remove_env_file(env_file: Path | None) -> None:
    """Delete the temporary env file if it exists (never raises)."""
    if env_file is not None:
        with contextlib.suppress(OSError):
            env_file.unlink(missing_ok=True)


# -- the docker commands -----------------------------------------------------


def _labels(run_id: str) -> list[str]:
    result = ["--label", f"{LABEL_RUN}={run_id}"]
    return result


def network_create_args(names: ResourceNames, run_id: str) -> list[str]:
    """Return the `docker network create` arguments of the internal network."""
    result = ["network", "create", "--internal", *_labels(run_id), names.network]
    return result


def proxy_run_args(config: RunConfig, names: ResourceNames, run_id: str) -> list[str]:
    """Return the `docker run` arguments of the egress proxy sidecar."""
    assert isinstance(config, RunConfig), type(config)
    result = [
        "run",
        "--detach",
        "--name",
        names.proxy,
        *_labels(run_id),
        "--network",
        BRIDGE_NETWORK,
        "--user",
        CONTAINER_USER,
        *HARDENING_ARGS,
        "--memory",
        PROXY_MEMORY_LIMIT,
        "--pids-limit",
        str(PROXY_PIDS_LIMIT),
        "--volume",
        f"{EGRESS_PROXY_SCRIPT}:{CONTAINER_PROXY_SCRIPT}:ro",
        config.claude_image,
        "python3",
        CONTAINER_PROXY_SCRIPT,
        "--allow",
        ",".join(config.egress_allowlist),
        "--port",
        str(config.egress_port),
        "--listen-port",
        str(PROXY_PORT),
    ]
    return result


def proxy_connect_args(names: ResourceNames) -> list[str]:
    """Return the `docker network connect` arguments of the proxy sidecar."""
    result = ["network", "connect", "--alias", PROXY_ALIAS, names.network, names.proxy]
    return result


def plantuml_run_args(config: RunConfig, names: ResourceNames, run_id: str) -> list[str]:
    """Return the `docker run` arguments of the PlantUML sidecar."""
    assert isinstance(config, RunConfig), type(config)
    result = [
        "run",
        "--detach",
        "--name",
        names.plantuml,
        *_labels(run_id),
        "--network",
        names.network,
        "--network-alias",
        PLANTUML_ALIAS,
        *HARDENING_ARGS,
        "--memory",
        PLANTUML_MEMORY_LIMIT,
        "--pids-limit",
        str(PLANTUML_PIDS_LIMIT),
        config.plantuml_image,
    ]
    return result


def container_environment() -> dict[str, str]:
    """Return every non-secret variable of the Claude Code container.

    Returns:
        The fixed variables (Claude Code, uv, the proxy) plus the `set`
        rules of the `_envregistry` variables. The token is not here.
    """
    proxy_url = f"http://{PROXY_ALIAS}:{PROXY_PORT}"
    no_proxy = ",".join((PLANTUML_ALIAS, "localhost", MCP_LOOPBACK_HOST))
    result = {
        "HOME": CONTAINER_HOME,
        "CLAUDE_CONFIG_DIR": CONTAINER_CLAUDE_CONFIG_DIR,
        "IS_SANDBOX": "1",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "DISABLE_AUTOUPDATER": "1",
        "UV_PYTHON_DOWNLOADS": "never",
        "UV_PYTHON": CONTAINER_UV_PYTHON,
        "UV_LINK_MODE": "copy",
        "HTTPS_PROXY": proxy_url,
        "HTTP_PROXY": proxy_url,
        "NO_PROXY": no_proxy,
        "https_proxy": proxy_url,
        "http_proxy": proxy_url,
        "no_proxy": no_proxy,
    }
    result.update(envrules.set_variables())
    assert TOKEN_VARIABLE not in result and API_KEY_VARIABLE not in result
    return result


def claude_run_args(config: RunConfig, names: ResourceNames, run_id: str, run_dir: Path, env_file: Path) -> list[str]:
    """Return the `docker run` arguments of the Claude Code container.

    The token is not in the result: only the path of the env file is.
    """
    assert isinstance(config, RunConfig), type(config)
    assert isinstance(run_dir, Path), type(run_dir)
    assert isinstance(env_file, Path), type(env_file)
    environment: list[str] = []
    for name, value in container_environment().items():
        environment += ["--env", f"{name}={value}"]
    result = [
        "run",
        "--detach",
        "--init",
        "--name",
        names.claude,
        *_labels(run_id),
        "--network",
        names.network,
        "--user",
        CONTAINER_USER,
        *HARDENING_ARGS,
        "--memory",
        config.memory_limit,
        "--cpus",
        config.cpu_limit,
        "--pids-limit",
        str(config.pids_limit),
        "--env-file",
        str(env_file),
        *environment,
        "--volume",
        f"{run_dir}:{CONTAINER_RUN_DIR}",
        "--workdir",
        CONTAINER_RUN_DIR,
        config.claude_image,
        "sleep",
        "infinity",
    ]
    return result


def exec_args(
    names: ResourceNames, command: list[str], *, workdir: str | None = None, detach: bool = False
) -> list[str]:
    """Return the `docker exec` arguments of one command in the Claude Code container."""
    assert isinstance(command, list) and command, command
    result = ["exec"]
    if detach:
        result.append("--detach")
    if workdir is not None:
        result += ["--workdir", workdir]
    result += [names.claude, *command]
    return result


def server_command(transport: str, port: int) -> list[str]:
    """Return the command of one background network-transport server."""
    assert transport in (TRANSPORT_SSE, TRANSPORT_HTTP), transport
    result = [
        "uv",
        "run",
        "--frozen",
        "--directory",
        f"{CONTAINER_RUN_DIR}/{CHECKOUT_NAME}",
        "specmgr",
        "mcp",
        "--transport",
        transport,
        "--host",
        MCP_LOOPBACK_HOST,
        "--port",
        str(port),
    ]
    return result


# -- the MCP configs ---------------------------------------------------------


def mcp_config_documents() -> dict[str, dict[str, object]]:
    """Return the three MCP configs, one server entry each.

    Returns:
        The config document per server entry name (`specmgr`,
        `specmgr-sse`, `specmgr-http`).
    """
    stdio_entry: dict[str, object] = {
        "command": "uv",
        "args": ["run", "--frozen", "--directory", f"{CONTAINER_RUN_DIR}/{CHECKOUT_NAME}", "specmgr", "mcp"],
    }
    sse_entry: dict[str, object] = {
        "type": MCP_TYPE_SSE,
        "url": f"http://{MCP_LOOPBACK_HOST}:{MCP_SSE_PORT}{MCP_SSE_PATH}",
    }
    http_entry: dict[str, object] = {
        "type": MCP_TYPE_HTTP,
        "url": f"http://{MCP_LOOPBACK_HOST}:{MCP_HTTP_PORT}{MCP_HTTP_PATH}",
    }
    result: dict[str, dict[str, object]] = {
        MCP_ENTRY_STDIO: {"mcpServers": {MCP_ENTRY_STDIO: stdio_entry}},
        MCP_ENTRY_SSE: {"mcpServers": {MCP_ENTRY_SSE: sse_entry}},
        MCP_ENTRY_HTTP: {"mcpServers": {MCP_ENTRY_HTTP: http_entry}},
    }
    return result


def mcp_config_path(run_dir: Path, entry: str) -> Path:
    """Return the config file of one server entry (`<run>/mcp-<entry>.json`)."""
    assert isinstance(run_dir, Path), type(run_dir)
    assert isinstance(entry, str) and entry.strip(), entry
    result = run_dir / f"{MCP_CONFIG_PREFIX}{entry}{MCP_CONFIG_SUFFIX}"
    return result


def write_mcp_configs(run_dir: Path) -> dict[str, Path]:
    """Write the three MCP configs into the run directory.

    Args:
        run_dir: The run directory.

    Returns:
        The config file per server entry name.
    """
    assert isinstance(run_dir, Path), type(run_dir)
    result: dict[str, Path] = {}
    for entry, document in mcp_config_documents().items():
        path = mcp_config_path(run_dir, entry)
        path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        result[entry] = path
    return result


# -- start and teardown ------------------------------------------------------


def start_network_and_sidecars(host: Host, config: RunConfig, environment: Environment) -> None:
    """Create the internal network and the two sidecars (Task 210.110).

    Raises:
        RuntimeError: A Docker command failed.
    """
    names = environment.names
    environment.started = True
    _require(host.docker(network_create_args(names, environment.run_id)), f"creating the network {names.network}")
    _require(
        host.docker(proxy_run_args(config, names, environment.run_id), timeout=START_TIMEOUT_S),
        f"starting the egress proxy {names.proxy}",
    )
    _require(host.docker(proxy_connect_args(names)), f"connecting {names.proxy} to {names.network}")
    _require(
        host.docker(plantuml_run_args(config, names, environment.run_id), timeout=START_TIMEOUT_S),
        f"starting the PlantUML sidecar {names.plantuml}",
    )


def start_claude_container(host: Host, config: RunConfig, environment: Environment, run_dir: Path) -> None:
    """Start the Claude Code container with the token from a temporary env file.

    The env file exists only while `docker run` runs: it is deleted when
    the command returned, whether it worked or not.

    Raises:
        RuntimeError: The token file is unusable or `docker run` failed.
        OSError: The token file or the env file cannot be read or written.
    """
    names = environment.names
    environment.started = True
    token = read_token(config.token_file)
    environment.env_file = write_token_env_file(token, run_dir, config.secret_dir)
    try:
        proc = host.docker(
            claude_run_args(config, names, environment.run_id, run_dir, environment.env_file), timeout=START_TIMEOUT_S
        )
    finally:
        remove_env_file(environment.env_file)
        environment.env_file = None
    _require(proc, f"starting the Claude Code container {names.claude}", secret=token)


def wait_for_plantuml(host: Host, environment: Environment) -> None:
    """Wait until the PlantUML sidecar answers from inside the container."""
    url = f"http://{PLANTUML_ALIAS}:{PLANTUML_PORT}/"
    command = ["python3", "-c", _HTTP_READY_SCRIPT, url, str(READY_TIMEOUT_S)]
    proc = host.docker(exec_args(environment.names, command), timeout=READY_TIMEOUT_S + START_TIMEOUT_S)
    _require(proc, f"waiting for the PlantUML sidecar at {url}")


def sync_checkouts(host: Host, environment: Environment) -> None:
    """Run `uv sync --frozen --all-extras` in both checkouts, in the container."""
    for checkout in (CHECKOUT_NAME, CLI_CHECKOUT_NAME):
        workdir = f"{CONTAINER_RUN_DIR}/{checkout}"
        proc = host.docker(
            exec_args(environment.names, ["uv", "sync", "--frozen", "--all-extras"], workdir=workdir),
            timeout=SYNC_TIMEOUT_S,
        )
        _require(proc, f"uv sync --frozen --all-extras in {workdir}")


def check_variables(host: Host, environment: Environment) -> None:
    """Read the `_envregistry` of the checkout and apply the rules of REQ-008.

    Raises:
        RuntimeError: The registry cannot be read, a registered variable
            has no rule, or a variable's state differs from its rule.
    """
    workdir = f"{CONTAINER_RUN_DIR}/{CHECKOUT_NAME}"
    command = ["uv", "run", "--frozen", "python", "-c", envrules.REGISTRY_DUMP_SCRIPT]
    proc = host.docker(exec_args(environment.names, command, workdir=workdir), timeout=REGISTRY_TIMEOUT_S)
    _require(proc, "reading the _envregistry of the checkout")
    environment.variables = envrules.evaluate(envrules.parse_registry_dump(proc.stdout))
    found = envrules.problems(environment.variables)
    if found:
        raise RuntimeError("the _envregistry variable rules do not hold: " + "; ".join(found))


def start_servers(host: Host, environment: Environment) -> None:
    """Start the `sse` and the `streamable-http` server in the background.

    Raises:
        RuntimeError: A server did not start or did not open its port.
    """
    names = environment.names
    for transport, port in ((TRANSPORT_SSE, MCP_SSE_PORT), (TRANSPORT_HTTP, MCP_HTTP_PORT)):
        log = f"{CONTAINER_LOG_DIR}/mcp-{transport}.log"
        command = ["sh", "-c", _BACKGROUND_SCRIPT, "sh", log, *server_command(transport, port)]
        _require(host.docker(exec_args(names, command, detach=True)), f"starting the {transport} server")
        probe = ["python3", "-c", _TCP_READY_SCRIPT, MCP_LOOPBACK_HOST, str(port), str(READY_TIMEOUT_S)]
        proc = host.docker(exec_args(names, probe), timeout=READY_TIMEOUT_S + START_TIMEOUT_S)
        if not proc.ok:
            tail = host.docker(exec_args(names, ["tail", "-n", "20", log]))
            raise RuntimeError(f"the {transport} server did not open port {port}: {_tail(tail.stdout or tail.stderr)}")


def start_environment(host: Host, config: RunConfig, environment: Environment, run_dir: Path) -> None:
    """Bring the whole environment up (run-order steps 1 and 2, container side).

    Args:
        host: The host tools.
        config: The run configuration.
        environment: The live state; filled in as the steps succeed.
        run_dir: The prepared run directory.

    Raises:
        RuntimeError: A step failed; `teardown` removes what exists.
        OSError: The token file or the env file cannot be read or written.
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(config, RunConfig), type(config)
    assert isinstance(environment, Environment), type(environment)
    assert isinstance(run_dir, Path), type(run_dir)
    start_network_and_sidecars(host, config, environment)
    start_claude_container(host, config, environment, run_dir)
    wait_for_plantuml(host, environment)
    sync_checkouts(host, environment)
    check_variables(host, environment)
    start_servers(host, environment)
    environment.mcp_configs = write_mcp_configs(run_dir)


def _removed(proc: CommandResult) -> bool:
    """Return True when a remove command worked or the object did not exist."""
    text = proc.stderr.lower()
    result = proc.ok or any(marker in text for marker in _NOT_FOUND_MARKERS)
    return result


def leftovers(host: Host, names: ResourceNames) -> list[str]:
    """List the Docker objects of the run that still exist.

    Args:
        host: The host tools.
        names: The Docker object names of the run.

    Returns:
        The names of the run's containers and network that still exist.

    Raises:
        RuntimeError: Docker could not be asked.
    """
    assert isinstance(host, Host), type(host)
    containers = _require(
        host.docker(["ps", "--all", "--filter", f"name={names.prefix}", "--format", "{{.Names}}"]),
        "listing the containers",
    )
    networks = _require(
        host.docker(["network", "ls", "--filter", f"name={names.prefix}", "--format", "{{.Name}}"]),
        "listing the networks",
    )
    result = [line.strip() for line in (containers.stdout + networks.stdout).splitlines() if line.strip()]
    return result


def teardown(host: Host, environment: Environment) -> list[str]:
    """Remove the run's containers, its network and the token env file.

    Every removal is tried even when an earlier one failed; an object
    that does not exist counts as removed. Only the objects named by
    `environment.names` are touched.

    Args:
        host: The host tools.
        environment: The live state of the run.

    Returns:
        The problems (empty when nothing of the run is left).
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(environment, Environment), type(environment)
    names = environment.names
    result: list[str] = []
    remove_env_file(environment.env_file)
    if environment.env_file is not None and environment.env_file.exists():
        result.append(f"the token env file {environment.env_file} could not be deleted")
    environment.env_file = None
    for container in names.containers:
        proc = host.docker(["rm", "--force", "--volumes", container], timeout=REMOVE_TIMEOUT_S)
        if not _removed(proc):
            result.append(f"removing the container {container} failed: {_tail(proc.stderr)}")
    proc = host.docker(["network", "rm", names.network], timeout=REMOVE_TIMEOUT_S)
    if not _removed(proc):
        result.append(f"removing the network {names.network} failed: {_tail(proc.stderr)}")
    try:
        left = leftovers(host, names)
    except RuntimeError as exc:
        result.append(str(exc))
    else:
        if left:
            result.append("still present after the teardown: " + ", ".join(left))
    return result
