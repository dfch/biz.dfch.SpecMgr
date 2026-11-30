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

"""The OpenCode existence check on the oc-farm host (Phase 250, REQ-009, ACC-007).

The stage `opencode_check` runs after the Claude Code teardown. Its
inputs never come from `<run>/` (the agent could have changed it):

- the commit under test as a `git bundle`, made here from the LOCAL
  repository through a throwaway bare repository whose object store is the
  local repository's (an `alternates` file), so no ref is ever created in
  the local repository (`opencode-input/commit.bundle`);
- the installed harness setup as the `harness_install` check copied and
  verified it (`opencode-input/harness-setup/`) and the bundle's `path` and
  `sha256` list (`opencode-input/harness-bundle.json`);
- the discovered surface of this run (`surface.json`).

Before anything is copied to the oc-farm host, the files to copy are
scanned for the Claude token (`opencode_inputs`); a hit stops the part.

On the oc-farm host (every step is one non-interactive `ssh` command whose
argument vector is quoted with `shlex.join`; the remote sequence is
recorded in `opencode/commands.json`):

1. (after the inputs) `oc-farm launch --repo <public URL> --mcp-variant test`, with
   `OC_FARM_GOLDEN_DIR` set in the command (a non-interactive ssh command
   does not read `~/.bashrc`): the value of `--oc-golden-dir`, else the
   `export OC_FARM_GOLDEN_DIR=...` line of the remote `~/.bashrc`, read at
   run time (`opencode_golden_dir`); the instance id is the one of the
   `launched instance <id>` line, and its container is `oc-<id>`;
2. wait until the instance's OpenCode API answers (then its clone exists);
   the bundle and a tar of the setup are copied with `scp` into a staging
   directory of the instance's own run directory (removed by the purge);
3. in the clone `runs/<id>/src/<repo>`: `git fetch` of the bundle,
   `git checkout --detach <sha>`, then the clone's `.opencode/agent`,
   `command` and `skill` trees are replaced by the installed setup (so the
   check proves the INSTALLED files) and every file's sha256 is compared;
4. the test MCP entry is disconnected and connected again, so its server
   process starts on the commit under test, and `GET /api/mcp` is polled
   until the entry is `connected` (bounded; `failed` ends the wait);
5. the OpenCode API is read inside the instance (`docker exec` plus
   `curl`; the instance password is read from the secret file inside the
   container and handed to curl on its standard input, never in an
   argument vector): resources, commands, agents, skills, sessions; and
   the start time of the entry's server process is compared with the
   checkout;
6. `docker inspect` of the instance (facts and variable names only);
7. `oc-farm rm --purge --force` of exactly this instance, then
   `oc-farm list`, `docker ps -a`, `docker network ls` and the runs
   directory must no longer show it (full id and full name `oc-<id>`).
   This step runs also after a failure in any earlier step, for every
   instance this part launched, and never for another one.

`--force` is needed and safe. In oc-farm 0.2.0 (`rm.py`) it overrides two
refusals: the unclean clone of `rm --purge` (uncommitted or untracked
changes, a commit reachable from a local ref that is on no remote-tracking
ref, a stash, ...) and a busy instance (it would interrupt a running
turn). This part puts exactly such content into the clone on purpose (the
`refs/heads/agent-test-commit` ref of the bundle and the installed setup),
and both come from the dev host, where they still exist; there is no turn
to interrupt, because the part makes no model call (`GET /api/session` is
empty, and the `BUSY` column of `oc-farm list` right before the `rm` is
recorded). `rm` always writes a final archive first: `archive/<id>` (the
OpenCode database dump, not `src/`) and the `farm.db` rows stay on the
oc-farm host by oc-farm's design.

Each result is written to `checks/opencode_<name>.json` when it is known.

Verified live on the oc-farm host (oc-farm 0.2.0, OpenCode 2.2.5,
2026-11-30): `oc-farm` is a uv tool in `~/.local/bin`, which a
non-interactive ssh shell does not have on its PATH (hence
`REMOTE_PATH_PREFIX`); the `launched instance <id>` line, `oc-<id>` for the
container and the network; the clone exists only once the API answers (the
instance clones before it starts `opencode serve`), and the API answers
HTTP 000 for some seconds after the launch; the response envelope and the
payload shapes; a template item is `{server, name, uriTemplate,
description, mimeType}`; `disconnect` answers 204 and leaves the entry
`disabled`, `connect` answers 204 and restarts the server process (it took
8 s to 46 s, the commit's environment being synced); the default `specmgr`
entry runs `/opt/tools/bin/specmgr mcp`, so the process probe counts only
processes that run in the clone; installed skills have a `path` under the
clone's `.opencode/skill/`; `oc-farm list` prints the full id.
"""

from __future__ import annotations

import io
import json
import re
import shlex
import tarfile
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import container_checks, opencode_facts
from .checkbase import CHECK_FAILED, CHECK_OK, CHECK_SKIPPED, CheckOutcome, named, write_outcome
from .checks import OPENCODE_BUNDLE_MANIFEST_NAME, OPENCODE_INPUT_DIR_NAME, OPENCODE_SETUP_SNAPSHOT_NAME
from .config import RunConfig
from .host import CommandResult, Host

#: The area whose run produces the OpenCode part's input (the installed setup).
AREA_HARNESS: str = "harness"

#: The public repository the instance clones (oc-farm clones over HTTPS).
REPO_URL: str = "https://github.com/dfch/biz.dfch.SpecMgr.git"

#: The directory name of the clone inside the instance's run directory.
REPO_NAME: str = "biz.dfch.SpecMgr"

#: The MCP variant of the instance and the name of its test entry.
MCP_VARIANT: str = "test"
MCP_ENTRY: str = "specmgr-test"

#: oc-farm on the oc-farm host: the program, its root and the golden config
#: directory (`OC_FARM_GOLDEN_DIR`, exported only in that host's `~/.bashrc`).
OC_FARM_PROGRAM: str = "oc-farm"
OC_FARM_ROOT: str = "~/src/oc-farm"
OC_FARM_GOLDEN_VARIABLE: str = "OC_FARM_GOLDEN_DIR"

#: The fixed shell text in front of every remote command: oc-farm is a uv tool in
#: `~/.local/bin`, which only `~/.profile` puts on the PATH (a non-interactive
#: ssh command does not read it). Secret-free; the only unquoted text besides `cd`.
REMOTE_PATH_PREFIX: str = 'PATH="$HOME/.local/bin:$PATH"; export PATH; '

#: The clone inside the instance (the working directory of the test entry's server).
CONTAINER_CLONE: str = f"/home/oc/src/{REPO_NAME}"

#: The option that gives the golden directory, named in the failure without one.
GOLDEN_DIR_OPTION: str = "--oc-golden-dir"

#: Reads the golden directory's export line from the remote `~/.bashrc`.
GOLDEN_DIR_PROBE: str = f"grep -E '^[[:space:]]*export[[:space:]]+{OC_FARM_GOLDEN_VARIABLE}=' ~/.bashrc || true"

#: The prefix of an instance's container and network name (`oc-<id>`).
INSTANCE_NAME_PREFIX: str = "oc-"

#: The line of `oc-farm launch` that names the new instance.
_LAUNCHED = re.compile(
    r"^launched instance ([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\s*$", re.MULTILINE
)

#: The image line of `oc-farm launch` (`image: oc-farm:2.2.5 (sha256:...)`).
_LAUNCH_IMAGE = re.compile(r"^\s*image:\s*(\S+)\s*\((sha256:[0-9a-f]+)\)", re.MULTILINE)

#: A golden directory value the remote command may carry (absolute, no shell characters).
_SAFE_PATH = re.compile(r"/[A-Za-z0-9._/-]+")

#: The OpenCode server inside the instance and its basic-auth user; the
#: password is the instance's secret file, read inside the container.
OC_API_BASE: str = "http://127.0.0.1:4096"
OC_API_USER: str = "opencode"
OC_PASSWORD_FILE: str = "/run/secrets/oc-password"

#: The API routes the check reads.
ROUTE_MCP: str = "/api/mcp"
ROUTE_RESOURCES: str = "/api/mcp/resource"
ROUTE_COMMANDS: str = "/api/command"
ROUTE_AGENTS: str = "/api/agent"
ROUTE_SKILLS: str = "/api/skill"
ROUTE_SESSIONS: str = "/api/session"
ROUTE_CONNECT: str = f"/api/experimental/mcp/{MCP_ENTRY}/connect"
ROUTE_DISCONNECT: str = f"/api/experimental/mcp/{MCP_ENTRY}/disconnect"

#: The curl limit of a GET and of the connect call (a first start installs
#: the dependencies, 45 s to 90 s), in seconds.
GET_MAX_TIME_S: int = 30
CONNECT_MAX_TIME_S: int = 300

#: The HTTP status of a successful GET.
HTTP_OK: int = 200

#: The bound of the wait for the test entry, the pause between two polls.
CONNECT_TIMEOUT_S: float = 420.0
POLL_INTERVAL_S: float = 10.0

#: The timeouts of the remote commands.
SSH_TIMEOUT_S: float = 120.0
CONNECT_SSH_TIMEOUT_S: float = 360.0
LAUNCH_TIMEOUT_S: float = 300.0
COPY_TIMEOUT_S: float = 600.0
RM_TIMEOUT_S: float = 300.0
BUNDLE_TIMEOUT_S: float = 600.0

#: The results of this part inside the results directory.
OPENCODE_DIR_NAME: str = "opencode"
COMMANDS_FILE_NAME: str = "commands.json"
API_DIR_NAME: str = "api"
BUNDLE_FILE_NAME: str = "commit.bundle"
SETUP_TAR_NAME: str = "harness-setup.tar"
CHECK_PREFIX: str = "opencode_"

#: The ref the throwaway bundle repository gives the commit under test.
BUNDLE_REF: str = "refs/heads/agent-test-commit"

#: The staging directory inside the instance's run directory on the oc-farm host.
STAGING_DIR_NAME: str = "agent-test-input"

#: The harness setup trees in the clone that are replaced by the installed setup.
SETUP_TREES: tuple[str, ...] = ("agent", "command", "skill")

#: The marker lines of the in-container API reader.
_MARK_BEGIN: str = "@@agent-test-begin "
_MARK_STATUS: str = "@@agent-test-status "

#: The reader run inside the instance: `sh -c <script> sh <method> <max-time> <route>...`.
#: The password is read from the secret file and handed to curl as a config
#: on its standard input (`-K -`), so it is in no argument vector.
API_READER_SCRIPT: str = (
    "method=$1; maxtime=$2; shift 2; "
    'for route in "$@"; do '
    f"printf '%s%s\\n' '{_MARK_BEGIN}' \"$route\"; "
    f"printf 'user = \"%s:%s\"\\n' '{OC_API_USER}' \"$(cat '{OC_PASSWORD_FILE}')\" "
    f'| curl -sS -K - -X "$method" --max-time "$maxtime" -w \'\\n{_MARK_STATUS}%{{http_code}}\\n\' '
    f'"{OC_API_BASE}$route"; '
    "done"
)

#: The probe of the test entry's server processes inside the instance: their
#: start time (epoch seconds) and the working directory, from /proc.
PROCESS_PROBE_SCRIPT: str = (
    "import json,os,time\n"
    "tick=os.sysconf('SC_CLK_TCK'); up=float(open('/proc/uptime').read().split()[0]); now=time.time(); found=[]\n"
    "for pid in [p for p in os.listdir('/proc') if p.isdigit()]:\n"
    "    try:\n"
    "        args=open(f'/proc/{pid}/cmdline','rb').read().split(b'\\0')\n"
    "        args=[a.decode('utf-8','replace') for a in args if a]\n"
    "        if 'specmgr' not in ' '.join(args) or 'mcp' not in args: continue\n"
    f"        if not any(a.startswith('{CONTAINER_CLONE}') for a in args): continue\n"
    "        start=int(open(f'/proc/{pid}/stat').read().rsplit(')',1)[1].split()[19])/tick\n"
    "        found.append({'pid':int(pid),'args':args,'started_epoch':round(now-up+start,1)})\n"
    "    except OSError: pass\n"
    "print(json.dumps(found))\n"
)


@dataclass
class OpenCodeResult:
    """Everything the OpenCode part found.

    Attributes:
        status: `ok`, `failed` or `skipped`.
        reason: Why it was skipped or the first failure, else "".
        oc_host: The ssh host of oc-farm.
        commit_sha: The commit under test.
        instance: The launched instance (`id`, `container`, `clone`), or {}.
        mcp: The wait for the test entry (`entry`, `status`, `waited_s`, `polls`, ...).
        counts: The served and expected counts.
        sessions: The number of sessions, or None when not read.
        inspect: The recorded `docker inspect` facts.
        cleanup: The removal of the instance (`status`, `detail`).
        checks: One outcome per check of this part, in order.
        commands: The remote command sequence (argument vectors, exit codes).
    """

    status: str = CHECK_OK
    reason: str = ""
    oc_host: str = ""
    commit_sha: str = ""
    instance: dict[str, object] = field(default_factory=dict)
    mcp: dict[str, object] = field(default_factory=dict)
    counts: dict[str, object] = field(default_factory=dict)
    sessions: int | None = None
    inspect: dict[str, object] = field(default_factory=dict)
    cleanup: dict[str, object] = field(default_factory=dict)
    checks: list[CheckOutcome] = field(default_factory=list)
    commands: list[dict[str, object]] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        """Return True when a check of this part failed."""
        result = any(item.status == CHECK_FAILED for item in self.checks)
        return result

    def detail(self) -> str:
        """Return the one-line detail of the stage."""
        failed = [item.name for item in self.checks if item.status == CHECK_FAILED]
        counts = self.counts
        result = (
            f"{len(self.checks)} checks, failed: {', '.join(failed)}"
            if failed
            else f"{MCP_ENTRY} connected, {counts.get('resources_served')} resources, "
            f"{counts.get('prompts_served')} prompts, installed commands/agents/skills listed, "
            f"{self.sessions} sessions; instance {self.instance.get('id')} removed"
        )
        return result

    def to_json(self) -> dict[str, object]:
        """Return the report section of the part."""
        result: dict[str, object] = {
            "status": CHECK_FAILED if self.failed else self.status,
            "reason": self.reason,
            "oc_host": self.oc_host,
            "commit_sha": self.commit_sha,
            "instance": dict(self.instance),
            "mcp": dict(self.mcp),
            "counts": dict(self.counts),
            "sessions": self.sessions,
            "inspect": dict(self.inspect),
            "cleanup": dict(self.cleanup),
            "checks": [item.to_json() for item in self.checks],
            "commands": list(self.commands),
        }
        return result


def skip_reason(config: RunConfig) -> str | None:
    """Return why the OpenCode part does not run, or None when it runs.

    It runs in a full run and under `--area harness` (the area that
    installs the setup the part copies); `--skip-opencode` skips it.
    """
    assert isinstance(config, RunConfig), type(config)
    if config.skip_opencode:
        return "--skip-opencode given"
    if config.area is not None and config.area != AREA_HARNESS:
        result: str | None = (
            f"not a full run (--area {config.area}): the OpenCode part needs the installed setup of the "
            f"{AREA_HARNESS} area, so it runs only in a full run or under --area {AREA_HARNESS}"
        )
        return result
    if config.oc_host is None or not config.oc_host.strip():
        return "no --oc-host"
    return None


class StepFailed(RuntimeError):
    """One step of the part failed; the message names it."""


class StepRecorded(StepFailed):
    """A step failed and its own check already says so (no second `opencode_step` entry)."""


class Remote:
    """The commands on the oc-farm host, each one ssh call, every one recorded.

    Attributes:
        host: The host tools.
        oc_host: The ssh host name or alias.
        log: The recorded commands (argument vector, exit code, seconds).
    """

    def __init__(self, host: Host, oc_host: str) -> None:
        assert isinstance(host, Host), type(host)
        assert isinstance(oc_host, str) and oc_host.strip(), oc_host
        self.host = host
        self.oc_host = oc_host
        self.log: list[dict[str, object]] = []

    def run(self, argv: list[str], *, timeout: float = SSH_TIMEOUT_S, shell_prefix: str = "") -> CommandResult:
        """Run one argument vector on the oc-farm host.

        Args:
            argv: The remote argument vector (quoted with `shlex.join`).
            timeout: The timeout in seconds.
            shell_prefix: A fixed, secret-free shell text put in front of
                the quoted command (used only for `cd` into a `~` path).

        Returns:
            The command result.
        """
        assert isinstance(argv, list) and argv, argv
        command = f"{REMOTE_PATH_PREFIX}{shell_prefix}{shlex.join(argv)}"
        start = time.monotonic()
        result = self.host.ssh(self.oc_host, [command], timeout=timeout)
        self.log.append(
            {
                "argv": list(argv),
                "prefix": shell_prefix,
                "returncode": result.returncode,
                "seconds": round(time.monotonic() - start, 1),
            }
        )
        return result

    def copy(self, source: Path, target: str, *, timeout: float = COPY_TIMEOUT_S) -> CommandResult:
        """Copy one local file to the oc-farm host."""
        start = time.monotonic()
        result = self.host.scp(self.oc_host, source, target, timeout=timeout)
        self.log.append(
            {
                "scp": [source.name, target],
                "returncode": result.returncode,
                "seconds": round(time.monotonic() - start, 1),
            }
        )
        return result


def _tail(proc: CommandResult) -> str:
    """Return the last part of a command's output for a failure detail."""
    text = " ".join(f"{proc.stdout} {proc.stderr}".split())
    result = text[-400:] if text else f"exit code {proc.returncode}"
    return result


# -- the inputs ------------------------------------------------------------------


def make_bundle(host: Host, repo_root: Path, commit_sha: str, target: Path) -> None:
    """Make a `git bundle` of one commit from the local repository, creating no ref in it.

    Raises:
        StepFailed: A git command failed, or the bundle's head is not the commit.
    """
    assert re.fullmatch(r"[0-9a-f]{40}", commit_sha), commit_sha
    common = host.git(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=repo_root)
    if not common.ok or not common.stdout.strip():
        raise StepFailed(f"the git directory of {repo_root} is not found: {_tail(common)}")
    objects = Path(common.stdout.strip()) / "objects"
    with tempfile.TemporaryDirectory(prefix="agent-test-bundle-") as scratch:
        bare = Path(scratch) / "repo.git"
        for args, cwd in ((["init", "-q", "--bare", str(bare)], Path(scratch)),):
            proc = host.git(args, cwd=cwd)
            if not proc.ok:
                raise StepFailed(f"git {args[0]}: {_tail(proc)}")
        (bare / "objects" / "info").mkdir(parents=True, exist_ok=True)
        (bare / "objects" / "info" / "alternates").write_text(f"{objects}\n", encoding="utf-8")
        for args in (
            ["update-ref", BUNDLE_REF, commit_sha],
            ["bundle", "create", str(target), BUNDLE_REF],
            ["bundle", "verify", str(target)],
        ):
            proc = host.git(args, cwd=bare, timeout=BUNDLE_TIMEOUT_S)
            if not proc.ok:
                raise StepFailed(f"git {' '.join(args[:2])}: {_tail(proc)}")
        heads = host.git(["bundle", "list-heads", str(target)], cwd=bare)
    if not heads.ok or f"{commit_sha} {BUNDLE_REF}" not in heads.stdout:
        raise StepFailed(f"the bundle does not carry {commit_sha} as {BUNDLE_REF}: {_tail(heads)}")


def make_setup_tar(snapshot: Path, target: Path) -> list[str]:
    """Pack the setup snapshot as a tar of regular files (no owner, no mode beyond 644/755).

    Returns:
        The packed paths, relative to the snapshot, sorted.
    """
    assert snapshot.is_dir(), snapshot
    result: list[str] = []
    with tarfile.open(target, "w") as tar:
        for path in sorted(snapshot.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            relative = path.relative_to(snapshot).as_posix()
            data = path.read_bytes()
            info = tarfile.TarInfo(relative)
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
            result.append(relative)
    return result


@dataclass(frozen=True)
class Inputs:
    """The inputs of the part, all inside the results directory.

    Attributes:
        bundle: The git bundle of the commit under test.
        setup_tar: The tar of the installed setup snapshot.
        setup_files: The packed setup paths.
        manifest: The bundle's `path` and `sha256` per installed file.
        resources: The discovered resource URIs.
        templates: The discovered resource templates.
        prompts: The discovered prompt names.
    """

    bundle: Path
    setup_tar: Path
    setup_files: list[str]
    manifest: dict[str, str]
    resources: list[str]
    templates: list[str]
    prompts: list[str]


def prepare_inputs(host: Host, config: RunConfig, results_dir: Path, commit_sha: str) -> tuple[Inputs, CheckOutcome]:
    """Prepare the inputs from the results directory and the local repository (never `<run>/`).

    Raises:
        StepFailed: An input is missing, or the token is in a file to copy.
    """
    input_dir = results_dir / OPENCODE_INPUT_DIR_NAME
    snapshot = input_dir / OPENCODE_SETUP_SNAPSHOT_NAME
    manifest_file = input_dir / OPENCODE_BUNDLE_MANIFEST_NAME
    surface_file = results_dir / "surface.json"
    for needed in (snapshot, manifest_file, surface_file):
        if not needed.exists():
            raise StepFailed(
                f"the input {needed.relative_to(results_dir)} is missing (the harness_install check "
                "writes the setup snapshot; it runs in a full run and under --area harness)"
            )
    manifest_document = json.loads(manifest_file.read_text(encoding="utf-8"))
    manifest = {
        str(item["path"]): str(item["sha256"])
        for item in manifest_document.get("files") or []
        if isinstance(item, dict)
    }
    surface = json.loads(surface_file.read_text(encoding="utf-8"))
    out_dir = results_dir / OPENCODE_DIR_NAME
    out_dir.mkdir(parents=True, exist_ok=True)
    bundle = out_dir / BUNDLE_FILE_NAME
    make_bundle(host, config.repo_root, commit_sha, bundle)
    setup_tar = out_dir / SETUP_TAR_NAME
    files = make_setup_tar(snapshot, setup_tar)
    scanned = container_checks.scan_for_token(
        config.token_file, {"bundle": bundle, "setup": snapshot, "tar": setup_tar}
    )
    data: dict[str, object] = {
        "bundle_bytes": bundle.stat().st_size,
        "setup_files": len(files),
        "bundle_manifest_files": len(manifest),
        "token_scan": {"scanned_files": scanned.scanned, "files_with_the_token": scanned.found},
    }
    if scanned.found:
        raise StepFailed(f"the token is in a file meant for the oc-farm host: {named(sorted(scanned.found))}")
    inputs = Inputs(
        bundle=bundle,
        setup_tar=setup_tar,
        setup_files=files,
        manifest=manifest,
        resources=[str(item) for item in surface.get("resources") or []],
        templates=[str(item) for item in surface.get("resource_templates") or []],
        prompts=[str(item.get("name")) for item in surface.get("prompts") or [] if isinstance(item, dict)],
    )
    problems = [f"{path}: in the bundle but not in the setup snapshot" for path in sorted(set(manifest) - set(files))]
    problems += [f"{path}: in the setup snapshot but not in the bundle" for path in sorted(set(files) - set(manifest))]
    status = CHECK_FAILED if problems else CHECK_OK
    detail = (
        named(problems, separator="; ")
        if problems
        else f"bundle {data['bundle_bytes']} bytes at {commit_sha[:8]}, {len(files)} setup files, "
        f"no token in the {scanned.scanned} files to copy"
    )
    data["problems"] = problems
    result = (inputs, CheckOutcome(f"{CHECK_PREFIX}inputs", status, detail, data))
    return result


# -- the in-instance API ---------------------------------------------------------


def parse_api_output(text: str) -> dict[str, tuple[int, str]]:
    """Split the reader's output into (HTTP status, body) per route."""
    result: dict[str, tuple[int, str]] = {}
    route: str | None = None
    body: list[str] = []
    for line in text.split("\n"):
        if line.startswith(_MARK_BEGIN):
            route = line[len(_MARK_BEGIN) :]
            body = []
        elif line.startswith(_MARK_STATUS) and route is not None:
            code = line[len(_MARK_STATUS) :].strip()
            result[route] = (int(code) if code.isdigit() else 0, "\n".join(body))
            route = None
        elif route is not None:
            body.append(line)
    return result


@dataclass
class Instance:
    """One launched instance.

    Attributes:
        id: The instance id.
        container: The container name.
        run_dir: The instance's run directory on the oc-farm host (with `~`).
    """

    id: str
    container: str
    run_dir: str

    @property
    def clone(self) -> str:
        """Return the clone directory on the oc-farm host (with `~`)."""
        result = f"{self.run_dir}/src/{REPO_NAME}"
        return result


def _home_prefix(path: str) -> str:
    """Return a `cd` shell prefix for a `~`-relative directory (the only unquoted text)."""
    assert re.fullmatch(r"~(/[A-Za-z0-9._-]+)*", path), path
    result = f"cd {path} && "
    return result


class InstanceApi:
    """The OpenCode API inside one instance, read over `docker exec` on the oc-farm host."""

    def __init__(self, remote: Remote, container: str, api_dir: Path) -> None:
        self.remote = remote
        self.container = container
        self.api_dir = api_dir

    def call(
        self, method: str, routes: list[str], *, max_time: int = GET_MAX_TIME_S, timeout: float = SSH_TIMEOUT_S
    ) -> dict[str, tuple[int, str]]:
        """Call routes with one method; every answer is also written to `opencode/api/`."""
        argv = ["docker", "exec", self.container, "sh", "-c", API_READER_SCRIPT, "sh", method, str(max_time), *routes]
        proc = self.remote.run(argv, timeout=timeout)
        result = parse_api_output(proc.stdout)
        if not proc.ok and len(result) != len(routes):
            raise StepFailed(f"the API call {method} {' '.join(routes)} failed: {_tail(proc)}")
        self.api_dir.mkdir(parents=True, exist_ok=True)
        for route, (code, body) in result.items():
            name = f"{method.lower()}{route.replace('/', '_')}.json"
            (self.api_dir / name).write_text(
                json.dumps({"status": code, "body": body}, indent=2) + "\n", encoding="utf-8"
            )
        missing = [route for route in routes if route not in result]
        if missing:
            raise StepFailed(f"no answer for {', '.join(missing)}: {_tail(proc)}")
        return result

    def get_json(self, routes: list[str]) -> dict[str, object]:
        """GET routes, parse each body as JSON and unwrap the envelope's `data`.

        Raises:
            StepFailed: A route did not answer 200 with a JSON envelope.
        """
        answers = self.call("GET", routes)
        result: dict[str, object] = {}
        for route in routes:
            code, body = answers[route]
            if code != 200:
                raise StepFailed(f"GET {route} answered {code}: {body[:200]}")
            try:
                result[route] = opencode_facts.unwrap(json.loads(body), route)
            except json.JSONDecodeError as exc:
                raise StepFailed(f"GET {route} is not JSON: {exc}") from exc
            except opencode_facts.ShapeError as exc:
                raise StepFailed(f"unknown answer shape: {exc}") from exc
        return result


# -- the part --------------------------------------------------------------------


class _Part:
    """The state of one run of the part, so the cleanup knows what was launched."""

    def __init__(
        self,
        host: Host,
        config: RunConfig,
        results_dir: Path,
        commit_sha: str,
        progress: Callable[[str], None],
        sleep: Callable[[float], None],
        clock: Callable[[], float],
    ) -> None:
        assert config.oc_host is not None
        self.host = host
        self.config = config
        self.results_dir = results_dir
        self.commit_sha = commit_sha
        self.progress = progress
        self.sleep = sleep
        self.clock = clock
        self.remote = Remote(host, config.oc_host)
        self.found = OpenCodeResult(oc_host=config.oc_host, commit_sha=commit_sha)
        self.instance: Instance | None = None
        self.launched_ids: list[str] = []

    def record(self, name: str, status: str, detail: str, data: dict[str, object] | None = None) -> CheckOutcome:
        """Record one check outcome and write it at once."""
        outcome = CheckOutcome(f"{CHECK_PREFIX}{name}", status, detail, dict(data or {}), where="oc-farm")
        return self.keep(outcome)

    def keep(self, outcome: CheckOutcome) -> CheckOutcome:
        """Keep one outcome, write it, and say it."""
        self.found.checks.append(outcome)
        write_outcome(self.results_dir, outcome)
        self.progress(f"[opencode {outcome.name}] {outcome.status}: {outcome.detail}")
        if outcome.status == CHECK_FAILED and not self.found.reason:
            self.found.reason = f"{outcome.name}: {outcome.detail}"
        return outcome

    def write_commands(self) -> None:
        """Write the remote command sequence so far."""
        target = self.results_dir / OPENCODE_DIR_NAME / COMMANDS_FILE_NAME
        target.parent.mkdir(parents=True, exist_ok=True)
        self.found.commands = list(self.remote.log)
        target.write_text(json.dumps(self.remote.log, indent=2) + "\n", encoding="utf-8")

    # the steps -------------------------------------------------------------

    def golden_dir(self) -> str:
        """Return the golden directory: `--oc-golden-dir`, else the remote `~/.bashrc` export line.

        Raises:
            StepFailed: Neither gives a usable absolute path (the detail names the option).
        """
        source = GOLDEN_DIR_OPTION
        value = self.config.oc_golden_dir
        if value is None:
            source = "the remote ~/.bashrc"
            proc = self.remote.run(["sh", "-c", GOLDEN_DIR_PROBE])
            lines = [line for line in proc.stdout.splitlines() if line.strip()] if proc.ok else []
            value = parse_golden_export(lines[-1]) if lines else None
        if value is None or not _SAFE_PATH.fullmatch(value):
            detail = (
                f"no usable {OC_FARM_GOLDEN_VARIABLE}: give {GOLDEN_DIR_OPTION} <dir> or export it in the "
                f"oc-farm host's ~/.bashrc (found: {value!r} from {source})"
            )
            self.record("golden_dir", CHECK_FAILED, detail, {"value": value, "source": source})
            raise StepRecorded(detail)
        self.record("golden_dir", CHECK_OK, f"{value} (from {source})", {"value": value, "source": source})
        return value

    def launch(self, golden_dir: str) -> Instance:
        """Launch one instance with the test MCP variant; its container is `oc-<id>`."""
        argv = [
            "env",
            f"{OC_FARM_GOLDEN_VARIABLE}={golden_dir}",
            OC_FARM_PROGRAM,
            "launch",
            "--repo",
            REPO_URL,
            "--mcp-variant",
            MCP_VARIANT,
        ]
        proc = self.remote.run(argv, timeout=LAUNCH_TIMEOUT_S)
        instance_id = parse_launched_id(proc.stdout)
        if instance_id is not None and instance_id not in self.launched_ids:
            self.launched_ids.append(instance_id)
        if not proc.ok or instance_id is None:
            raise StepFailed(f"oc-farm launch failed: {_tail(proc)}")
        image = _LAUNCH_IMAGE.search(proc.stdout)
        if image is not None:
            self.found.instance["launch_image"] = {"ref": image.group(1), "id": image.group(2)}
        result = Instance(
            id=instance_id,
            container=f"{INSTANCE_NAME_PREFIX}{instance_id}",
            run_dir=f"{OC_FARM_ROOT}/runs/{instance_id}",
        )
        return result

    def place_commit_and_setup(self, inputs: Inputs, instance: Instance) -> None:
        """Copy the inputs, check out the commit and replace the setup trees; verify every sha256."""
        staging = f"{instance.run_dir}/{STAGING_DIR_NAME}"
        prefix = _home_prefix(instance.run_dir)
        proc = self.remote.run(["mkdir", "-p", STAGING_DIR_NAME], shell_prefix=prefix)
        if not proc.ok:
            raise StepFailed(f"the staging directory cannot be made: {_tail(proc)}")
        home = self.remote.run(["sh", "-c", "cd && pwd"])
        if not home.ok or not home.stdout.strip().startswith("/"):
            raise StepFailed(f"the home directory of the oc-farm host is not found: {_tail(home)}")
        absolute = staging.replace("~", home.stdout.strip(), 1)
        for source in (inputs.bundle, inputs.setup_tar):
            copied = self.remote.copy(source, f"{absolute}/{source.name}")
            if not copied.ok:
                raise StepFailed(f"scp of {source.name} failed: {_tail(copied)}")
        clone = _home_prefix(instance.clone)
        bundle = f"{absolute}/{BUNDLE_FILE_NAME}"
        for argv in (
            ["git", "fetch", "--quiet", bundle, f"{BUNDLE_REF}:{BUNDLE_REF}"],
            ["git", "checkout", "--quiet", "--detach", self.commit_sha],
            ["rm", "-rf", *[f".opencode/{tree}" for tree in SETUP_TREES]],
            ["mkdir", "-p", ".opencode"],
            ["tar", "-x", "-f", f"{absolute}/{SETUP_TAR_NAME}", "-C", ".opencode"],
        ):
            proc = self.remote.run(argv, shell_prefix=clone, timeout=COPY_TIMEOUT_S)
            if not proc.ok:
                raise StepFailed(f"{' '.join(argv[:2])} in the clone failed: {_tail(proc)}")
        head = self.remote.run(["git", "rev-parse", "HEAD"], shell_prefix=clone)
        stamp = self.remote.run(["date", "+%s"])
        sums = self.remote.run(
            ["sh", "-c", "cd .opencode && find agent command skill -type f -print0 | xargs -0 sha256sum"],
            shell_prefix=clone,
        )
        served: dict[str, str] = {}
        for line in sums.stdout.splitlines():
            parts = line.split(None, 1)
            if len(parts) == 2:
                served[parts[1].strip()] = parts[0]
        problems: list[str] = []
        if head.stdout.strip() != self.commit_sha:
            problems.append(f"the clone's HEAD is {head.stdout.strip()[:40]!r}, not {self.commit_sha}")
        problems += [f"{path}: not in the clone's .opencode/" for path in sorted(set(inputs.manifest) - set(served))]
        problems += [
            f"{path}: another sha256 in the clone"
            for path, sha in sorted(inputs.manifest.items())
            if path in served and served[path] != sha
        ]
        problems += [
            f"{path}: in the clone's setup trees but not installed"
            for path in sorted(set(served) - set(inputs.manifest))
        ]
        checkout_epoch = float(stamp.stdout.strip()) if stamp.ok and stamp.stdout.strip().isdigit() else None
        self.found.instance["checkout_epoch"] = checkout_epoch
        self.record(
            "checkout",
            CHECK_FAILED if problems or not sums.ok else CHECK_OK,
            named(problems, separator="; ")
            if problems
            else f"{REPO_NAME} at {self.commit_sha[:8]} (detached, from the bundle), the installed setup in place: "
            f"{len(served)} files, every sha256 matches",
            {"head": head.stdout.strip(), "files": len(served), "problems": problems},
        )

    def wait_api_up(self, api: InstanceApi) -> None:
        """Wait until the instance's OpenCode API answers (bounded).

        The instance clones the repository BEFORE its supervisor starts
        `opencode serve` (oc-farm `agentrun`), so an answering API also
        means that the clone `runs/<id>/src/<repo>` exists.
        """
        started = self.clock()
        polls = 0
        while True:  # curl answers HTTP 000 until the server listens
            polls += 1
            if api.call("GET", [ROUTE_MCP])[ROUTE_MCP][0] == HTTP_OK:
                break
            if CONNECT_TIMEOUT_S <= self.clock() - started:
                raise StepFailed(f"the OpenCode API did not answer within {CONNECT_TIMEOUT_S} s ({polls} polls)")
            self.sleep(POLL_INTERVAL_S)
        self.found.instance["api_up_after_s"] = round(self.clock() - started, 1)
        self.found.instance["api_polls"] = polls

    def wait_connected(self, api: InstanceApi) -> object:
        """Reconnect the test entry and poll `GET /api/mcp` until it is connected (bounded).

        Returns:
            The last `GET /api/mcp` answer.
        """
        started = self.clock()
        disconnect = api.call("POST", [ROUTE_DISCONNECT])[ROUTE_DISCONNECT][0]
        connect = api.call("POST", [ROUTE_CONNECT], max_time=CONNECT_MAX_TIME_S, timeout=CONNECT_SSH_TIMEOUT_S)
        connect_code = connect[ROUTE_CONNECT][0]
        polls = 0
        answer: object = None
        status: str | None = None
        error: str | None = None
        while True:
            polls += 1
            answer = api.get_json([ROUTE_MCP])[ROUTE_MCP]
            try:
                status, error = opencode_facts.mcp_entry_status(answer, MCP_ENTRY)
            except opencode_facts.ShapeError as exc:
                raise StepFailed(f"unknown answer shape: {exc}") from exc
            waited = round(self.clock() - started, 1)
            if status in (opencode_facts.MCP_CONNECTED, opencode_facts.MCP_FAILED):
                break
            if CONNECT_TIMEOUT_S <= waited:
                break
            self.sleep(POLL_INTERVAL_S)
        waited = round(self.clock() - started, 1)
        entries = {name: str(item.get("status")) for name, item in opencode_facts.mcp_entries(answer).items()}
        self.found.mcp = {
            "entry": MCP_ENTRY,
            "status": status,
            "error": error,
            "waited_s": waited,
            "polls": polls,
            "entries": entries,
            "disconnect_http": disconnect,
            "connect_http": connect_code,
        }
        if status == opencode_facts.MCP_CONNECTED:
            self.record("mcp", CHECK_OK, f"{MCP_ENTRY} connected after {waited} s ({polls} polls)", self.found.mcp)
        elif status is None:
            self.record(
                "mcp",
                CHECK_FAILED,
                f"{MCP_ENTRY} not listed after {waited} s ({polls} polls; listed: {entries or 'nothing'})",
                self.found.mcp,
            )
        else:
            self.record(
                "mcp",
                CHECK_FAILED,
                f"{MCP_ENTRY} is {status} after {waited} s ({polls} polls; timeout {CONNECT_TIMEOUT_S} s; "
                f"connect answered {connect_code})" + (f": {error}" if error else ""),
                self.found.mcp,
            )
        return answer

    def check_surface(self, inputs: Inputs, api: InstanceApi) -> None:
        """Read resources, commands, agents, skills and sessions and compare them."""
        answers = api.get_json([ROUTE_RESOURCES, ROUTE_COMMANDS, ROUTE_AGENTS, ROUTE_SKILLS, ROUTE_SESSIONS])
        try:
            resources, templates = opencode_facts.served_resources(answers[ROUTE_RESOURCES], MCP_ENTRY)
            commands = opencode_facts.item_names(answers[ROUTE_COMMANDS], ROUTE_COMMANDS, "name")
            agents = opencode_facts.item_names(answers[ROUTE_AGENTS], ROUTE_AGENTS, "id")
            skills = opencode_facts.item_names(answers[ROUTE_SKILLS], ROUTE_SKILLS, "id")
            skill_paths = dict(
                zip(skills, opencode_facts.item_names(answers[ROUTE_SKILLS], ROUTE_SKILLS, "path"), strict=True)
            )
        except opencode_facts.ShapeError as exc:
            raise StepFailed(f"unknown answer shape: {exc}") from exc
        problems = opencode_facts.compare_set("resource", inputs.resources, resources)
        problems += opencode_facts.compare_set("resource template", inputs.templates, templates)
        counts: dict[str, object] = {
            "resources_expected": len(inputs.resources),
            "resources_served": len(resources),
            "templates_expected": len(inputs.templates),
            "templates_served": len(templates),
        }
        self.record(
            "resources",
            CHECK_FAILED if problems else CHECK_OK,
            named(problems, separator="; ")
            if problems
            else f"{len(resources)} resources and {len(templates)} resource templates of {MCP_ENTRY}, "
            "equal to the discovered surface",
            {**counts, "problems": problems},
        )
        prompts = opencode_facts.compare_prompts(MCP_ENTRY, inputs.prompts, commands)
        counts.update(prompts.data)
        self.record(
            "prompts",
            CHECK_FAILED if prompts.problems else CHECK_OK,
            named(prompts.problems, separator="; ")
            if prompts.problems
            else f"every one of the {len(inputs.prompts)} prompts is the command {MCP_ENTRY}:<prompt>, no other",
            {**prompts.data, "problems": prompts.problems},
        )
        expected = opencode_facts.harness_names(sorted(inputs.manifest))
        listed = {
            opencode_facts.HARNESS_KIND_COMMAND: commands,
            opencode_facts.HARNESS_KIND_AGENT: agents,
            opencode_facts.HARNESS_KIND_SKILL: skills,
        }
        harness = opencode_facts.compare_harness(expected, listed)
        harness.problems.extend(
            opencode_facts.skill_path_problems(
                expected[opencode_facts.HARNESS_KIND_SKILL], skill_paths, f"{CONTAINER_CLONE}/.opencode/skill/"
            )
        )
        counts.update(harness.data)
        self.record(
            "harness",
            CHECK_FAILED if harness.problems else CHECK_OK,
            named(harness.problems, separator="; ")
            if harness.problems
            else "every installed command, agent and skill is listed: "
            + ", ".join(f"{len(expected[kind])} {kind}s" for kind in opencode_facts.HARNESS_KINDS),
            {**harness.data, "expected": expected, "problems": harness.problems},
        )
        self.found.counts = counts
        sessions = answers[ROUTE_SESSIONS]
        count = len(sessions) if isinstance(sessions, list) else None
        self.found.sessions = count
        self.record(
            "sessions",
            CHECK_OK if count == 0 else CHECK_FAILED,
            "no session: no model call was made"
            if count == 0
            else f"GET {ROUTE_SESSIONS} lists {count if count is not None else 'something that is not a list'}",
            {"sessions": count},
        )

    def check_server_process(self, instance: Instance) -> None:
        """The test entry's server process started after the checkout (it serves the commit under test)."""
        proc = self.remote.run(["docker", "exec", instance.container, "python3", "-c", PROCESS_PROBE_SCRIPT])
        try:
            processes = json.loads(proc.stdout.strip().splitlines()[-1]) if proc.ok and proc.stdout.strip() else None
        except json.JSONDecodeError:
            processes = None
        checkout = self.found.instance.get("checkout_epoch")
        problems: list[str] = []
        if not isinstance(processes, list) or not processes:
            problems.append(f"no `specmgr ... mcp` process found in the instance: {_tail(proc)}")
        elif not isinstance(checkout, float):
            problems.append("the time of the checkout is not known")
        else:
            early = [item for item in processes if not item.get("started_epoch", 0) > checkout]
            if early:
                problems.append(f"{len(early)} specmgr mcp processes started before the checkout")
        after = not problems
        self.found.mcp["started_after_checkout"] = after
        self.record(
            "server_process",
            CHECK_OK if after else CHECK_FAILED,
            named(problems, separator="; ")
            if problems
            else f"{len(processes or [])} specmgr mcp processes, all started after the checkout of "
            f"{self.commit_sha[:8]}",
            {"processes": processes, "checkout_epoch": checkout, "problems": problems},
        )

    def check_inspect(self, instance: Instance) -> None:
        """Record the instance's `docker inspect` (no value of a variable) and the PyPI rule."""
        proc = self.remote.run(["docker", "inspect", instance.container])
        try:
            document = json.loads(proc.stdout) if proc.ok else None
        except json.JSONDecodeError:
            document = None
        if not isinstance(document, list) or not document or not isinstance(document[0], dict):
            self.record("inspect", CHECK_FAILED, f"docker inspect of {instance.container} failed: {_tail(proc)}")
            return
        compared = opencode_facts.compare_inspect(document[0])
        self.found.inspect = compared.data
        data = dict(compared.data)
        self.record(
            "inspect",
            CHECK_FAILED if compared.problems else CHECK_OK,
            named(compared.problems, separator="; ")
            if compared.problems
            else f"image {str(data.get('image_id'))[:19]}..., CapDrop {data.get('cap_drop')}, no-new-privileges "
            f"{data.get('no_new_privileges')}, read-only root {data.get('read_only_root')}, "
            f"{len(data.get('env_names') or [])} variable names, no PyPI publishing variable",
            {**data, "problems": compared.problems},
        )

    def remove_all(self) -> None:
        """Remove every instance this part launched, then prove each is gone."""
        if not self.launched_ids:
            self.found.cleanup = {"status": CHECK_SKIPPED, "detail": "no instance was launched"}
            self.record("cleanup", CHECK_SKIPPED, "no instance was launched")
            return
        problems: list[str] = []
        rows: dict[str, str] = {}
        listed = self.remote.run([OC_FARM_PROGRAM, "list"])
        for instance_id in self.launched_ids:
            rows[instance_id] = next((line.strip() for line in listed.stdout.splitlines() if instance_id in line), "")
        self.found.cleanup = {"list_before_rm": rows}
        for instance_id in self.launched_ids:
            proc = self.remote.run([OC_FARM_PROGRAM, "rm", "--purge", "--force", instance_id], timeout=RM_TIMEOUT_S)
            done = [line.strip() for line in proc.stdout.splitlines() if line.strip().startswith(f"rm {instance_id}:")]
            self.found.cleanup.setdefault("rm_output", {})[instance_id] = done[-1] if done else _tail(proc)  # type: ignore[index]
            if not proc.ok:
                problems.append(f"oc-farm rm --purge --force {instance_id}: {_tail(proc)}")
            problems += self.leftovers(instance_id)
        detail = (
            named(problems, separator="; ")
            if problems
            else f"removed {', '.join(self.launched_ids)}: not in oc-farm list, no container, no network, "
            "no run directory"
        )
        self.found.cleanup.update(
            {"status": CHECK_FAILED if problems else CHECK_OK, "detail": detail, "instances": list(self.launched_ids)}
        )
        self.record(
            "cleanup",
            CHECK_FAILED if problems else CHECK_OK,
            detail,
            {"instances": list(self.launched_ids), "list_before_rm": rows, "problems": problems},
        )

    def leftovers(self, instance_id: str) -> list[str]:
        """Return what is left of one instance on the oc-farm host (full names only, never a prefix)."""
        result: list[str] = []
        name = f"{INSTANCE_NAME_PREFIX}{instance_id}"
        listed = self.remote.run([OC_FARM_PROGRAM, "list"])
        if not listed.ok:
            result.append(f"oc-farm list failed: {_tail(listed)}")
        elif instance_id in listed.stdout:
            result.append(f"oc-farm list still shows {instance_id}")
        for what, argv in (
            ("container", ["docker", "ps", "-a", "--format", "{{.Names}}"]),
            ("network", ["docker", "network", "ls", "--format", "{{.Name}}"]),
        ):
            proc = self.remote.run(argv)
            if not proc.ok:
                result.append(f"{' '.join(argv[:3])} failed: {_tail(proc)}")
            elif name in [line.strip() for line in proc.stdout.splitlines()]:
                result.append(f"the {what} {name} is left")
        runs = self.remote.run(["ls", "-1", "runs"], shell_prefix=_home_prefix(OC_FARM_ROOT))
        if instance_id in [line.strip() for line in runs.stdout.splitlines()]:
            result.append(f"the run directory runs/{instance_id} is left")
        return result

    def run(self) -> OpenCodeResult:
        """Run every step; the removal runs in any case."""
        try:
            try:
                inputs, prepared = prepare_inputs(self.host, self.config, self.results_dir, self.commit_sha)
            except StepFailed as exc:
                self.record("inputs", CHECK_FAILED, str(exc))
                return self.found
            # a snapshot that differs from the bundle is a failure, but the remote part still runs, so the
            # report also shows what OpenCode lists for it (a token hit or a missing input stops above)
            self.keep(CheckOutcome(prepared.name, prepared.status, prepared.detail, prepared.data, where="host"))
            self.instance = self.launch(self.golden_dir())
            self.found.instance.update(
                {"id": self.instance.id, "container": self.instance.container, "clone": self.instance.clone}
            )
            self.record(
                "launch",
                CHECK_OK,
                f"instance {self.instance.id}, container {self.instance.container}",
                dict(self.found.instance),
            )
            api = InstanceApi(self.remote, self.instance.container, self.results_dir / OPENCODE_DIR_NAME / API_DIR_NAME)
            self.wait_api_up(api)
            self.place_commit_and_setup(inputs, self.instance)
            self.wait_connected(api)
            self.check_surface(inputs, api)
            self.check_server_process(self.instance)
            self.check_inspect(self.instance)
        except StepRecorded:
            pass
        except StepFailed as exc:
            self.record("step", CHECK_FAILED, str(exc))
        finally:
            try:
                self.remove_all()
            finally:
                self.write_commands()
        return self.found


def run_opencode_check(
    host: Host,
    config: RunConfig,
    results_dir: Path,
    commit_sha: str,
    run_id: str,
    progress: Callable[[str], None] = print,
    *,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> OpenCodeResult:
    """Run the OpenCode part (see the module docstring).

    Args:
        host: The host tools.
        config: The run configuration (`oc_host` must be set).
        results_dir: The results directory (the inputs and the results).
        commit_sha: The commit under test.
        run_id: The run id (for the progress lines).
        progress: The sink of the progress lines.
        sleep: The pause between two polls (replaced in the unit tests).
        clock: The monotonic clock (replaced in the unit tests).

    Returns:
        The part's result; every check is already written.
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(config, RunConfig), type(config)
    assert skip_reason(config) is None, skip_reason(config)
    progress(f"[opencode] run {run_id}: oc-farm on {config.oc_host}, commit {commit_sha[:8]}")
    part = _Part(host, config, results_dir, commit_sha, progress, sleep, clock)
    result = part.run()
    return result


def parse_launched_id(output: str) -> str | None:
    """Return the id of the `launched instance <id>` line of `oc-farm launch`, or None."""
    match = _LAUNCHED.search(output)
    result = match.group(1) if match is not None else None
    return result


def parse_golden_export(line: str) -> str | None:
    """Return the value of an `export OC_FARM_GOLDEN_DIR=...` line (shell-quoted), or None."""
    try:
        words = shlex.split(line, comments=True)
    except ValueError:
        return None
    prefix = f"{OC_FARM_GOLDEN_VARIABLE}="
    found = [word[len(prefix) :] for word in words if word.startswith(prefix)]
    result = found[-1] if found and found[-1] else None
    return result
