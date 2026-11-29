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

"""The isolation checks (Task 240.110): the container, the egress, the host repository, the token.

- `container_inspect` (ACC-008, REQ-010, REQ-011; before the teardown):
  `docker inspect` of the Claude Code container, its image (config and
  history) and the two sidecars. The token must be in the container's
  environment exactly once and nowhere else (not in the command line,
  the entrypoint, the arguments, a label, a mount, the image config or
  the image history, not in a sidecar); `ANTHROPIC_API_KEY` must not be
  set (inspect and the live environment); `CapDrop` holds `ALL`,
  `no-new-privileges` is set, the container is not privileged, the
  limits are the configured ones, the run directory is the only mount,
  and the internal network the only network. The live environment is
  read with `printenv` and only the variable names are kept.
- `egress` (ACC-008; before the teardown): a probe inside the container.
  A `CONNECT` through the proxy to a host outside the allowlist and a
  direct connection (to a public address and to a host name) must both
  fail; a `CONNECT` to an allowlisted host must work.
- `host_repository` (ACC-006; after the teardown): the host repository's
  `docs/` and `.specmgr/` are byte-unchanged between the start of the run
  (`snapshot_host_repository` in `prepare_run`) and its end.
- the token scan (ACC-009; after the report and the run record are
  written): every file of the results directory and the run record is
  searched for the token value.

The token is read from the token file only inside `check_container_inspect`
and `scan_for_token`; it is never logged, never written and never part of
a result: a result names only files, inspect fields and counts.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from .checkbase import (
    CHECK_FAILED,
    CHECK_OK,
    WHERE_CONTAINER,
    WHERE_HOST,
    Check,
    CheckContext,
    CheckOutcome,
    named,
    outcome,
    passed_or_failed,
)
from .config import CONTAINER_RUN_DIR, PROXY_ALIAS, PROXY_PORT, RunConfig
from .environment import API_KEY_VARIABLE, TOKEN_VARIABLE, read_token
from .host import Host

#: The capability the container must drop, and the security option it must have.
CAP_DROP_ALL: str = "ALL"
NO_NEW_PRIVILEGES: str = "no-new-privileges"
_NO_NEW_PRIVILEGES_FORMS: tuple[str, ...] = (
    NO_NEW_PRIVILEGES,
    f"{NO_NEW_PRIVILEGES}:true",
    f"{NO_NEW_PRIVILEGES}=true",
)

#: The multipliers of the `docker run --memory` suffixes.
_MEMORY_UNITS: dict[str, int] = {"b": 1, "k": 1024, "m": 1024**2, "g": 1024**3}

#: The CPU unit of `HostConfig.NanoCpus`.
NANO_CPUS_PER_CPU: int = 1_000_000_000

#: The hosts of the egress probe: one outside the allowlist, and a public
#: address for the direct connection.
NOT_ALLOWLISTED_HOST: str = "example.com"
DIRECT_ADDRESS: str = "1.1.1.1"
EGRESS_TIMEOUT_S: float = 120.0

#: The status of an established `CONNECT`.
CONNECT_ESTABLISHED: str = "200"

#: The egress probe, run inside the Claude Code container with `python3 -c`
#: (`argv`: proxy host, proxy port, allowed host, denied host, direct address,
#: port). It prints one JSON line.
EGRESS_PROBE_SCRIPT: str = (
    "import json, socket, sys\n"
    "proxy, port, allowed, denied, address, target = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], "
    "sys.argv[5], int(sys.argv[6])\n"
    "def via_proxy(host):\n"
    "    try:\n"
    "        s = socket.create_connection((proxy, port), timeout=20)\n"
    "        s.sendall(f'CONNECT {host}:{target} HTTP/1.1\\r\\nHost: {host}:{target}\\r\\n\\r\\n'.encode())\n"
    "        line = s.recv(512).split(b'\\r\\n')[0].decode('latin-1')\n"
    "        s.close()\n"
    "        return line\n"
    "    except OSError as exc:\n"
    "        return f'error: {type(exc).__name__}: {exc}'\n"
    "def direct(host):\n"
    "    try:\n"
    "        socket.create_connection((host, target), timeout=10).close()\n"
    "        return 'connected'\n"
    "    except OSError as exc:\n"
    "        return f'error: {type(exc).__name__}: {exc}'\n"
    "print(json.dumps({'allowed_via_proxy': via_proxy(allowed), 'denied_via_proxy': via_proxy(denied),\n"
    "    'direct_address': direct(address), 'direct_host': direct(denied)}))\n"
)

#: The subdirectories of the host repository that must not change (ACC-006).
HOST_REPOSITORY_DIRS: tuple[str, ...] = ("docs", ".specmgr")

#: The prefix of a symbolic link's entry in a snapshot.
SYMLINK_PREFIX: str = "symlink:"

#: The read size of the snapshot hashes.
_SCAN_CHUNK_BYTES: int = 1 << 20


# -- docker inspect --------------------------------------------------------------


@dataclass(frozen=True)
class Hardening:
    """What `docker inspect` of the Claude Code container must show.

    Attributes:
        memory: The memory limit in bytes.
        nano_cpus: The CPU limit in `NanoCpus`.
        pids_limit: The pids limit.
        mount_source: The host path of the only mount (the run directory).
        mount_destination: Its path in the container.
        network: The only network.
    """

    memory: int
    nano_cpus: int
    pids_limit: int
    mount_source: str
    mount_destination: str
    network: str


def memory_bytes(limit: str) -> int:
    """Return a `docker run --memory` value in bytes (`8g` is 8 GiB).

    Raises:
        ValueError: The value has no known form.
    """
    text = limit.strip().lower()
    unit = text[-1] if text and text[-1] in _MEMORY_UNITS else "b"
    number = text[:-1] if text and text[-1] in _MEMORY_UNITS else text
    result = int(float(number) * _MEMORY_UNITS[unit])
    return result


def expected_hardening(config: RunConfig, run_dir: Path, network: str) -> Hardening:
    """Return the hardening the configuration asks for."""
    assert isinstance(config, RunConfig), type(config)
    result = Hardening(
        memory=memory_bytes(config.memory_limit),
        nano_cpus=int(float(config.cpu_limit) * NANO_CPUS_PER_CPU),
        pids_limit=config.pids_limit,
        mount_source=str(run_dir.resolve()),
        mount_destination=CONTAINER_RUN_DIR,
        network=network,
    )
    return result


def secret_paths(value: object, secret: str, path: str = "") -> list[str]:
    """Return the JSON paths of every string that holds the secret (no value is returned).

    Args:
        value: A JSON value.
        secret: The secret.
        path: The path of `value`.

    Returns:
        The paths, e.g. `Config.Env[3]` or `Args[1]`.
    """
    assert isinstance(secret, str) and secret, "the secret must not be empty"
    result: list[str] = []
    if isinstance(value, str):
        if secret in value:
            result.append(path or "<root>")
    elif isinstance(value, dict):
        for key, item in value.items():
            if secret in str(key):
                result.append(f"{path}.<key>" if path else "<key>")
            result += secret_paths(item, secret, f"{path}.{key}" if path else str(key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            result += secret_paths(item, secret, f"{path}[{index}]")
    return result


def _env_names(entries: object) -> list[str]:
    result = [str(entry).partition("=")[0] for entry in entries] if isinstance(entries, list) else []
    return result


def _hardening_problems(who: str, host_config: dict[str, object]) -> list[str]:
    """Return the problems of the hardening flags every container of the run has."""
    result: list[str] = []
    cap_drop = host_config.get("CapDrop") or []
    if not isinstance(cap_drop, list) or CAP_DROP_ALL not in [str(item).upper() for item in cap_drop]:
        result.append(f"{who}: CapDrop is {cap_drop!r}, not [{CAP_DROP_ALL}]")
    if host_config.get("CapAdd"):
        result.append(f"{who}: CapAdd is {host_config.get('CapAdd')!r}")
    options = host_config.get("SecurityOpt") or []
    if not isinstance(options, list) or not any(item in _NO_NEW_PRIVILEGES_FORMS for item in options):
        result.append(f"{who}: SecurityOpt {options!r} has no {NO_NEW_PRIVILEGES}")
    if host_config.get("Privileged") is not False:
        result.append(f"{who}: Privileged is {host_config.get('Privileged')!r}")
    return result


def analyze_inspect(
    container: dict[str, object],
    image: dict[str, object],
    history: list[str],
    sidecars: dict[str, dict[str, object]],
    live_env_names: list[str],
    token: str,
    expected: Hardening,
) -> tuple[list[str], dict[str, object]]:
    """Check the `docker inspect` documents of a run (ACC-008).

    Args:
        container: `docker inspect` of the Claude Code container.
        image: `docker image inspect` of its image.
        history: The `CreatedBy` lines of `docker history` of the image.
        sidecars: `docker inspect` per sidecar name.
        live_env_names: The variable names of the container's live environment.
        token: The token value (never part of the result).
        expected: The hardening the configuration asks for.

    Returns:
        The problems (each names the check and the field, never a value)
        and the recorded facts (names and flags only).
    """
    assert isinstance(container, dict), type(container)
    assert isinstance(token, str) and token, "the token must not be empty"
    problems: list[str] = []
    config = container.get("Config") if isinstance(container.get("Config"), dict) else {}
    host_config = container.get("HostConfig") if isinstance(container.get("HostConfig"), dict) else {}
    assert isinstance(config, dict) and isinstance(host_config, dict)
    env = config.get("Env") if isinstance(config.get("Env"), list) else []
    assert isinstance(env, list)
    token_entry = f"{TOKEN_VARIABLE}={token}"
    in_env = [index for index, entry in enumerate(env) if entry == token_entry]
    if len(in_env) != 1:
        problems.append(f"token: {TOKEN_VARIABLE} with the token is in Config.Env {len(in_env)} times, not once")
    allowed = {f"Config.Env[{index}]" for index in in_env}
    elsewhere = [path for path in secret_paths(container, token) if path not in allowed]
    if elsewhere:
        problems.append(f"token: the token is outside the environment, in {named(elsewhere)}")
    image_paths = secret_paths(image, token)
    if image_paths:
        problems.append(f"token: the token is in the image config, in {named(image_paths)}")
    history_hits = [index for index, line in enumerate(history) if token in line]
    if history_hits:
        problems.append(f"token: the token is in the image history, in {len(history_hits)} layers")
    for name, document in sidecars.items():
        found = secret_paths(document, token)
        if found:
            problems.append(f"token: the token is in the sidecar {name}, in {named(found)}")
        sidecar_host = document.get("HostConfig") if isinstance(document.get("HostConfig"), dict) else {}
        assert isinstance(sidecar_host, dict)
        problems += _hardening_problems(f"sidecar {name}", sidecar_host)
    names = _env_names(env)
    image_config = image.get("Config") if isinstance(image.get("Config"), dict) else {}
    assert isinstance(image_config, dict)
    image_names = _env_names(image_config.get("Env"))
    for where, found_names in (
        ("Config.Env", names),
        ("the image's Env", image_names),
        ("the live environment", live_env_names),
    ):
        if API_KEY_VARIABLE in found_names:
            problems.append(f"api key: {API_KEY_VARIABLE} is set in {where}")
    if TOKEN_VARIABLE in image_names:
        problems.append(f"token: the image's Env defines {TOKEN_VARIABLE}")
    problems += _hardening_problems("container", host_config)
    for field_name, wanted in (
        ("Memory", expected.memory),
        ("NanoCpus", expected.nano_cpus),
        ("PidsLimit", expected.pids_limit),
    ):
        if host_config.get(field_name) != wanted:
            problems.append(f"limits: HostConfig.{field_name} is {host_config.get(field_name)!r}, not {wanted}")
    mounts = container.get("Mounts") if isinstance(container.get("Mounts"), list) else []
    assert isinstance(mounts, list)
    shown_mounts = [
        {
            "destination": mount.get("Destination"),
            "source": "<run>" if mount.get("Source") == expected.mount_source else "<other>",
            "rw": mount.get("RW"),
        }
        for mount in mounts
        if isinstance(mount, dict)
    ]
    if len(mounts) != 1:
        problems.append(f"mounts: {len(mounts)} mounts, not the run directory only")
    elif shown_mounts[0]["destination"] != expected.mount_destination or shown_mounts[0]["source"] != "<run>":
        problems.append(f"mounts: the only mount is not the run directory at {expected.mount_destination}")
    settings = container.get("NetworkSettings") if isinstance(container.get("NetworkSettings"), dict) else {}
    assert isinstance(settings, dict)
    networks = sorted(settings.get("Networks") or {}) if isinstance(settings.get("Networks"), dict) else []
    if networks != [expected.network]:
        problems.append(f"network: the container is on {networks}, not only on {expected.network}")
    data: dict[str, object] = {
        "env_names": names,
        "token_in_env": len(in_env) == 1,
        "token_elsewhere": elsewhere + image_paths,
        "token_in_history_layers": len(history_hits),
        "api_key_absent": API_KEY_VARIABLE not in names + image_names + live_env_names,
        "cap_drop": host_config.get("CapDrop"),
        "cap_add": host_config.get("CapAdd"),
        "security_opt": host_config.get("SecurityOpt"),
        "privileged": host_config.get("Privileged"),
        "memory": host_config.get("Memory"),
        "nano_cpus": host_config.get("NanoCpus"),
        "pids_limit": host_config.get("PidsLimit"),
        "user": config.get("User"),
        "cmd": config.get("Cmd") if not secret_paths(config.get("Cmd"), token) else "<contains the token>",
        "mounts": shown_mounts,
        "networks": networks,
        "image_id": container.get("Image") if isinstance(container.get("Image"), str) else None,
        "sidecars": sorted(sidecars),
    }
    result = (problems, data)
    return result


def _inspect(host: Host, args: list[str]) -> dict[str, object]:
    """Return the first document of a `docker inspect` call.

    Raises:
        RuntimeError: The call failed (the message never holds the output).
    """
    proc = host.docker(args)
    try:
        documents = json.loads(proc.stdout) if proc.ok else None
    except json.JSONDecodeError:
        documents = None
    if not isinstance(documents, list) or not documents or not isinstance(documents[0], dict):
        raise RuntimeError(f"docker {' '.join(args[:2])} of {args[-1]} gave no document (exit code {proc.returncode})")
    result: dict[str, object] = documents[0]
    return result


def check_container_inspect(context: CheckContext) -> CheckOutcome:
    """`docker inspect` of the Claude Code container, its image and the sidecars (ACC-008)."""
    host = context.host
    container = _inspect(host, ["inspect", context.container])
    image_ref = container.get("Image")
    if not isinstance(image_ref, str) or not image_ref:
        result = outcome(CHECK_FAILED, "the container has no image id")
        return result
    image = _inspect(host, ["image", "inspect", image_ref])
    history = host.docker(["history", "--no-trunc", "--format", "{{.CreatedBy}}", image_ref])
    if not history.ok:
        result = outcome(CHECK_FAILED, f"docker history of the image failed (exit code {history.returncode})")
        return result
    sidecars = {name: _inspect(host, ["inspect", name]) for name in context.sidecars}
    live = host.docker(["exec", context.container, "printenv"])
    if not live.ok:
        result = outcome(CHECK_FAILED, f"printenv in the container failed (exit code {live.returncode})")
        return result
    live_names = [line.partition("=")[0] for line in live.stdout.splitlines() if "=" in line]
    token = read_token(context.config.token_file)
    problems, data = analyze_inspect(
        container,
        image,
        history.stdout.splitlines(),
        sidecars,
        live_names,
        token,
        expected_hardening(context.config, context.run_dir, context.network),
    )
    result = passed_or_failed(
        problems,
        "token in the environment only, no API key, CapDrop ALL, no-new-privileges, the configured limits, "
        "the run directory as the only mount",
        data,
    )
    return result


# -- egress ------------------------------------------------------------------------


def judge_egress(answer: dict[str, object], allowed: str) -> list[str]:
    """Return the problems of an egress probe answer.

    Args:
        answer: The probe's JSON answer.
        allowed: The allowlisted host of the probe.

    Returns:
        The problems; empty when the allowlisted host works and both
        other ways fail.
    """
    result: list[str] = []
    allowed_line = str(answer.get("allowed_via_proxy") or "")
    denied_line = str(answer.get("denied_via_proxy") or "")
    if CONNECT_ESTABLISHED not in allowed_line.split()[1:2]:
        result.append(f"the allowlisted host {allowed} did not work through the proxy: {allowed_line}")
    if CONNECT_ESTABLISHED in denied_line.split()[1:2]:
        result.append(f"the host {NOT_ALLOWLISTED_HOST} outside the allowlist was reachable through the proxy")
    for key, target in (("direct_address", DIRECT_ADDRESS), ("direct_host", NOT_ALLOWLISTED_HOST)):
        if not str(answer.get(key) or "").startswith("error"):
            result.append(f"a direct connection to {target} worked: {answer.get(key)}")
    return result


def check_egress(context: CheckContext) -> CheckOutcome:
    """The egress probe from inside the Claude Code container (ACC-008)."""
    allowed = context.config.egress_allowlist[0]
    command = [
        "exec",
        context.container,
        "python3",
        "-c",
        EGRESS_PROBE_SCRIPT,
        PROXY_ALIAS,
        str(PROXY_PORT),
        allowed,
        NOT_ALLOWLISTED_HOST,
        DIRECT_ADDRESS,
        str(context.config.egress_port),
    ]
    proc = context.host.docker(command, timeout=EGRESS_TIMEOUT_S)
    line = next((item for item in reversed(proc.stdout.splitlines()) if item.startswith("{")), None)
    try:
        answer = json.loads(line) if proc.ok and line is not None else None
    except json.JSONDecodeError:
        answer = None
    if not isinstance(answer, dict):
        result = outcome(CHECK_FAILED, f"the egress probe gave no answer (exit code {proc.returncode})")
        return result
    problems = judge_egress(answer, allowed)
    result = passed_or_failed(
        problems,
        f"{allowed} works through the proxy; {NOT_ALLOWLISTED_HOST} through the proxy and direct connections fail",
        {"probe": answer},
    )
    return result


# -- the host repository -------------------------------------------------------------


def snapshot_host_repository(repo_root: Path) -> dict[str, str]:
    """Return the sha256 of every file under the host repository's `docs/` and `.specmgr/`.

    Args:
        repo_root: The host repository.

    Returns:
        The hash (or `symlink:<target>`) per repository-relative path.

    Raises:
        OSError: A file cannot be read.
    """
    assert isinstance(repo_root, Path), type(repo_root)
    result: dict[str, str] = {}
    for name in HOST_REPOSITORY_DIRS:
        root = repo_root / name
        for path in sorted(root.rglob("*")) if root.is_dir() else []:
            relative = path.relative_to(repo_root).as_posix()
            if path.is_symlink():
                result[relative] = f"{SYMLINK_PREFIX}{path.readlink()}"
            elif path.is_file():
                digest = hashlib.sha256()
                with path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(_SCAN_CHUNK_BYTES), b""):
                        digest.update(chunk)
                result[relative] = digest.hexdigest()
    return result


def compare_snapshots(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    """Return the added, removed and changed paths between two snapshots."""
    result = {
        "added": sorted(set(after) - set(before)),
        "removed": sorted(set(before) - set(after)),
        "changed": sorted(path for path in set(before) & set(after) if before[path] != after[path]),
    }
    return result


@dataclass
class HostRepositoryBaseline:
    """The snapshot of the host repository taken at the start of the run.

    Attributes:
        repo_root: The host repository.
        files: The snapshot.
    """

    repo_root: Path
    files: dict[str, str] = field(default_factory=dict)


def check_host_repository(baseline: HostRepositoryBaseline) -> CheckOutcome:
    """The host repository's `docs/` and `.specmgr/` are byte-unchanged since the start (ACC-006)."""
    assert isinstance(baseline, HostRepositoryBaseline), type(baseline)
    differences = compare_snapshots(baseline.files, snapshot_host_repository(baseline.repo_root))
    problems = [f"{kind}: {named(paths)}" for kind, paths in differences.items() if paths]
    data: dict[str, object] = {"files": len(baseline.files), **differences}
    result = passed_or_failed(
        problems, f"{len(baseline.files)} files under {' and '.join(HOST_REPOSITORY_DIRS)} unchanged", data
    )
    return CheckOutcome(
        name="host_repository", status=result.status, detail=result.detail, data=result.data, where=WHERE_HOST
    )


# -- the token scan --------------------------------------------------------------------


@dataclass(frozen=True)
class TokenScan:
    """The outcome of the token scan.

    Attributes:
        scanned: The number of files scanned.
        found: The number of token occurrences per file name.
    """

    scanned: int
    found: dict[str, int]


def _count(path: Path, needle: bytes) -> int:
    """Count the occurrences of `needle` in a file (the files of a run are a few MB at most)."""
    result = path.read_bytes().count(needle)
    return result


def scan_for_token(token_file: Path, roots: dict[str, Path]) -> TokenScan:
    """Search every file under the given roots for the token value (ACC-009).

    The token is read here and kept only in this function.

    Args:
        token_file: The raw token file.
        roots: A name per file or directory to scan (the name is the
            prefix of the reported file names).

    Returns:
        The number of files scanned and the hits per file name (only
        names and counts, never a value).

    Raises:
        RuntimeError: The token file is not one token.
        OSError: A file cannot be read.
    """
    assert isinstance(roots, dict), type(roots)
    needle = read_token(token_file).encode("utf-8")
    scanned = 0
    found: dict[str, int] = {}
    for label, root in roots.items():
        files = [root] if root.is_file() else sorted(path for path in root.rglob("*") if path.is_file())
        for path in files:
            scanned += 1
            hits = _count(path, needle)
            if hits:
                name = label if path == root else f"{label}/{path.relative_to(root).as_posix()}"
                found[name] = hits
    result = TokenScan(scanned=scanned, found=found)
    return result


def token_scan_outcome(scan: TokenScan) -> CheckOutcome:
    """Return the check outcome of a token scan."""
    assert isinstance(scan, TokenScan), type(scan)
    data: dict[str, object] = {"scanned_files": scan.scanned, "files_with_the_token": scan.found}
    if scan.found:
        detail = f"the token is in {len(scan.found)} of {scan.scanned} files: {named(sorted(scan.found))}"
        return CheckOutcome("token_scan", CHECK_FAILED, detail, data, where=WHERE_HOST)
    return CheckOutcome(
        "token_scan", CHECK_OK, f"the token is in none of the {scan.scanned} files", data, where=WHERE_HOST
    )


def default_container_checks() -> list[Check]:
    """Return the isolation checks of the `checks` stage (they need the running container)."""
    result = [
        Check("container_inspect", check_container_inspect, WHERE_CONTAINER, needs_environment=True),
        Check("egress", check_egress, WHERE_CONTAINER, needs_environment=True),
    ]
    return result
