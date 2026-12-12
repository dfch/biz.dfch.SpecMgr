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

"""The host preflight (run-order step 1, Task 200.110).

Checks, before anything is cloned or started: the Docker daemon is
rootless, the images are present, the token file exists with mode 600,
`--ref` resolves to a commit in the local repository, and (only when the
OpenCode part is not skipped) the oc-farm host answers over ssh and
`oc-farm list` runs there (Task 400.140). It also records which harness
tree the run is measured with: its commit and whether it has uncommitted
changes (Task 400.160, never a problem).

The token file is only ever inspected with `stat`: its content is never
read here, so it cannot reach a log, an exception message or the recorded
preflight data. Every external call goes through the `Host` wrappers.
"""

from __future__ import annotations

import json
import stat
from dataclasses import dataclass, field
from pathlib import Path

from . import plans
from .config import RunConfig
from .host import Host
from .opencode import OC_FARM_PROGRAM, REMOTE_PATH_PREFIX

#: The `docker info` SecurityOptions entry a rootless daemon reports.
ROOTLESS_SECURITY_OPTION: str = "name=rootless"

#: The only accepted permission bits of the token file.
TOKEN_FILE_MODE: int = 0o600

#: The size of an empty file (an empty token file is a preflight problem).
EMPTY_FILE_SIZE: int = 0

#: The prefix that would make a ref or a host name parse as an option.
OPTION_PREFIX: str = "-"

#: The cheap oc-farm command of the preflight (Task 400.140): `oc-farm list`
#: reads oc-farm's own state and changes nothing; the OpenCode part runs the
#: same command, so a missing or broken oc-farm fails here, before any agent call.
OC_FARM_PROBE: str = f"{REMOTE_PATH_PREFIX}{OC_FARM_PROGRAM} list"


@dataclass
class PreflightResult:
    """The recorded preflight facts plus the abort decision.

    Attributes:
        problems: The failed checks, human-readable (empty when all hold).
        data: Every recorded fact (no secret; the token file's path and
            mode only).
    """

    problems: list[str] = field(default_factory=list)
    data: dict[str, object] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """Return True iff no check failed (the run may start)."""
        result = not self.problems
        return result

    def to_json(self) -> dict[str, object]:
        """Return the JSON payload of the preflight record."""
        result: dict[str, object] = dict(self.data)
        result["ok"] = self.ok
        result["problems"] = list(self.problems)
        return result


def docker_is_rootless(host: Host) -> bool | None:
    """Probe the Docker daemon mode.

    Args:
        host: The host tools.

    Returns:
        True for a rootless daemon, False for a rootful one, and None when
        the probe fails (docker missing, daemon unreachable, bad output).
    """
    assert isinstance(host, Host), type(host)
    proc = host.docker(["info", "--format", "{{json .SecurityOptions}}"])
    if not proc.ok:
        return None
    try:
        options = json.loads(proc.stdout or "null")
    except json.JSONDecodeError:
        return None
    if not isinstance(options, list):
        return None
    result = any(isinstance(option, str) and ROOTLESS_SECURITY_OPTION in option.split(",") for option in options)
    return result


def docker_image_id(host: Host, image: str) -> str | None:
    """Return the id of a locally present image.

    Args:
        host: The host tools.
        image: The image reference.

    Returns:
        The image id (`sha256:...`), or None when the image is absent.
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(image, str), type(image)
    assert image.strip() and not image.startswith(OPTION_PREFIX), image
    proc = host.docker(["image", "inspect", image, "--format", "{{.Id}}"])
    image_id = proc.stdout.strip()
    result: str | None = image_id if proc.ok and image_id else None
    return result


def resolve_ref(host: Host, repo_root: Path, ref: str) -> str | None:
    """Resolve a ref to a commit SHA in the local repository.

    Args:
        host: The host tools.
        repo_root: The local repository.
        ref: The commit or branch.

    Returns:
        The full commit SHA, or None when the ref does not resolve (a ref
        that starts with `-` never resolves; it is not passed to git).
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(repo_root, Path), type(repo_root)
    assert isinstance(ref, str), type(ref)
    if not ref.strip() or ref.startswith(OPTION_PREFIX):
        return None
    proc = host.git(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd=repo_root)
    sha = proc.stdout.strip()
    result: str | None = sha if proc.ok and sha else None
    return result


def check_token_file(token_file: Path) -> tuple[list[str], dict[str, object]]:
    """Check the token file by `stat` only (its content is never read).

    Args:
        token_file: The raw token file.

    Returns:
        (problems, facts): the failed checks and the recorded path/mode.
    """
    assert isinstance(token_file, Path), type(token_file)
    problems: list[str] = []
    facts: dict[str, object] = {"token_file": str(token_file), "token_file_mode": None}
    try:
        info = token_file.stat()
    except OSError:
        problems.append(f"token file not found: {token_file} (create it from `claude setup-token`, mode 600)")
        return problems, facts
    if not stat.S_ISREG(info.st_mode):
        problems.append(f"token file is not a regular file: {token_file}")
        return problems, facts
    mode = stat.S_IMODE(info.st_mode)
    facts["token_file_mode"] = f"{mode:03o}"
    if mode != TOKEN_FILE_MODE:
        problems.append(f"token file {token_file} has mode {mode:03o}, expected {TOKEN_FILE_MODE:03o}")
    if info.st_size == EMPTY_FILE_SIZE:
        problems.append(f"token file is empty: {token_file}")
    return problems, facts


def check_oc_host(host: Host, oc_host: str | None) -> list[str]:
    """Check that the oc-farm host answers over non-interactive ssh and oc-farm runs there.

    The second ssh call, `oc-farm list` (Task 400.140), is made only when the
    host answers.

    Args:
        host: The host tools.
        oc_host: The ssh host name or alias, or None when not given.

    Returns:
        The failed checks (empty when the host is reachable).
    """
    assert isinstance(host, Host), type(host)
    result: list[str] = []
    if oc_host is None or not oc_host.strip():
        result.append("no oc-farm host: give --oc-host <ssh-host> or --skip-opencode")
        return result
    if oc_host.startswith(OPTION_PREFIX):
        result.append(f"invalid --oc-host {oc_host!r}: an ssh host name or alias must not start with '-'")
        return result
    proc = host.ssh(oc_host, ["true"])
    if not proc.ok:
        result.append(f"oc-farm host {oc_host!r} is not reachable over ssh (or give --skip-opencode)")
        return result
    probe = host.ssh(oc_host, [OC_FARM_PROBE])
    if not probe.ok:
        result.append(
            f"`{OC_FARM_PROGRAM} list` failed on the oc-farm host {oc_host!r} (exit {probe.returncode}): "
            f"oc-farm is missing or broken (or give --skip-opencode)"
        )
    return result


def harness_tree_state(host: Host, harness_dir: Path) -> dict[str, object]:
    """Return which harness tree (plans included) a run is measured with (Task 400.160).

    Never a preflight problem: a harness outside a git repository is
    recorded with None values.

    Args:
        host: The host tools.
        harness_dir: The harness directory (`evals/agent-test/`, the parent
            of the plans directory).

    Returns:
        `commit`: the commit checked out in the harness's repository (HEAD),
        or None; `uncommitted_changes`: True when `git status --porcelain`
        lists a tracked change or an untracked file below the harness
        directory (ignored files, such as `work/`, do not count), or None
        when git fails.
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(harness_dir, Path), type(harness_dir)
    head = host.git(["rev-parse", "HEAD"], cwd=harness_dir)
    status = host.git(["status", "--porcelain", "--", "."], cwd=harness_dir)
    result: dict[str, object] = {
        "commit": (head.stdout.strip() or None) if head.ok else None,
        "uncommitted_changes": bool(status.stdout.strip()) if status.ok else None,
    }
    return result


def run_preflight(config: RunConfig, host: Host) -> PreflightResult:
    """Run every check of run-order step 1 and record the facts.

    All checks run (no early exit), so one preflight names every problem.

    Args:
        config: The run configuration.
        host: The host tools.

    Returns:
        The preflight result; `ok` is False when a check failed.
    """
    assert isinstance(config, RunConfig), type(config)
    assert isinstance(host, Host), type(host)
    result = PreflightResult()

    rootless = docker_is_rootless(host)
    result.data["docker_rootless"] = rootless
    if rootless is None:
        result.problems.append("docker is not available (the `docker info` probe failed)")
    elif not rootless:
        result.problems.append("the Docker daemon is not rootless (rootful Docker is not a supported target)")

    images: dict[str, str | None] = {}
    if rootless is not None:
        images[config.plantuml_image] = docker_image_id(host, config.plantuml_image)
        if images[config.plantuml_image] is None:
            result.problems.append(f"image {config.plantuml_image} is missing (docker pull {config.plantuml_image})")
        if not config.build_image:
            images[config.claude_image] = docker_image_id(host, config.claude_image)
            if images[config.claude_image] is None:
                result.problems.append(f"image {config.claude_image} is missing (run with --build-image)")
    result.data["images"] = images
    result.data["build_image"] = config.build_image

    token_problems, token_facts = check_token_file(config.token_file)
    result.problems.extend(token_problems)
    result.data.update(token_facts)

    commit_sha = resolve_ref(host, config.repo_root, config.ref)
    result.data["ref"] = config.ref
    result.data["commit_sha"] = commit_sha
    if commit_sha is None:
        result.problems.append(f"--ref {config.ref!r} does not resolve to a commit in {config.repo_root}")

    result.data["harness_tree"] = harness_tree_state(host, config.plans_dir.parent)

    if config.area is not None:
        areas, index_problems = plans.area_names(config.plans_dir)
        # an index with a problem lists no areas: report it, so no --area passes unchecked (Task 300.140)
        result.problems.extend(f"--area {config.area!r} cannot be checked: {problem}" for problem in index_problems)
        if areas and config.area not in areas:
            result.problems.append(f"--area {config.area!r} is not an area of the plans (areas: {', '.join(areas)})")

    runs_opencode = not config.skip_opencode and config.opencode_area_selected()
    result.data["skip_opencode"] = config.skip_opencode
    result.data["oc_host"] = config.oc_host if runs_opencode else None
    if runs_opencode:
        result.problems.extend(check_oc_host(host, config.oc_host))

    return result
