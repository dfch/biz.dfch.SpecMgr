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

"""Pytest conftest for the agent-test harness tests (feat-277, Phase 200).

Four responsibilities:

1. **The import path** -- `evals/` is not part of the wheel; this conftest
   puts the harness root (`evals/agent-test/`) on `sys.path` so
   `import agent_test` works from every test module here, mirroring the
   thin launcher `evals/agent-test/run.py`. The parent
   `tests/evals/conftest.py` still applies and is unchanged.

2. **The fakes** -- `FakeHost` replaces the Docker, git and ssh wrappers
   (`run` and `stream`), so no test here needs Docker, ssh, the network or
   a Claude token. It also answers the runner's MCP client and the CLI
   help walk from fixed tables (`surface_answer`, `tool_answers`,
   `cli_help`).

3. **The test plans** -- `PLAN_FILES` is a small, valid set of plan files
   that owns the whole fake surface; `write_plans` writes it (or a
   changed copy) into a directory.

4. **The guard of the committed run records** -- an autouse fixture makes
   every write of a JSON file into `evals/agent-test/results/` fail, so a
   test that forgets to give `out_dir` can never leave a run record in the
   repository.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

#: The repository root (this file is tests/evals/agent_test/conftest.py).
REPO_ROOT = Path(__file__).resolve().parents[3]

#: The harness root (evals/agent-test), home of the importable `agent_test`
#: package.
HARNESS_ROOT = REPO_ROOT / "evals" / "agent-test"

if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from agent_test import checks, envrules, mcpclient, pipeline, report  # noqa: E402 -- path setup must run first
from agent_test.host import RETURNCODE_NOT_RUN, CommandResult, Host  # noqa: E402 -- path setup must run first

#: The committed run records of the harness; no test may write there.
RECORDS_DIR = HARNESS_ROOT / "results"


@pytest.fixture(autouse=True)
def _no_run_record_in_the_repository(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Fail every JSON write into `evals/agent-test/results/` (a test must give its own `out_dir`)."""
    original = report.write_json

    def guarded(path: Path, document: object) -> Path:
        if path.resolve().is_relative_to(RECORDS_DIR.resolve()):
            raise AssertionError(f"a test tried to write a run record into {RECORDS_DIR}: {path.name}")
        return original(path, document)

    monkeypatch.setattr(report, "write_json", guarded)
    yield


#: The fixtures directory for this test package.
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

#: A commit SHA the fake git resolves (not a real commit).
FAKE_SHA = "0123456789abcdef0123456789abcdef01234567"

_ROOTLESS_OPTIONS = ["name=seccomp,profile=builtin", "name=rootless", "name=cgroupns"]
_ROOTFUL_OPTIONS = ["name=apparmor", "name=seccomp,profile=builtin", "name=cgroupns"]


#: The id and the title of the seed document the fake server lists.
SEED_ID = "74a05e4c-9248-4d51-a372-61da92a22657"
SEED_TITLE = "Use PostgreSQL as the agent-test database"
SEED_SHARD = SEED_ID[:2]
SEED_PATH = f"/run-dir/data/docs/dec/en/{SEED_SHARD}/{SEED_ID}-use-postgresql-as-the-agent-test-database.md"

#: The help texts of the fake CLI (the rich format of the real one).
_HELP_TOP = """
 Usage: specmgr [OPTIONS] COMMAND [ARGS]...

╭─ Options ────────────────────────────────────────────────╮
│ --help          Show this message and exit.              │
╰──────────────────────────────────────────────────────────╯
╭─ Commands ───────────────────────────────────────────────╮
│ version          Print the installed version.            │
│ diagram          Generate the deterministic PlantUML     │
│                  artifacts.                              │
╰──────────────────────────────────────────────────────────╯
"""
_HELP_DIAGRAM = """
 Usage: specmgr diagram [OPTIONS] COMMAND [ARGS]...

╭─ Options ────────────────────────────────────────────────╮
│ --help          Show this message and exit.              │
╰──────────────────────────────────────────────────────────╯
╭─ Commands ───────────────────────────────────────────────╮
│ uc    Write the UC diagrams.                             │
╰──────────────────────────────────────────────────────────╯
"""
_HELP_LEAF = """
 Usage: specmgr version [OPTIONS]

╭─ Options ────────────────────────────────────────────────╮
│ --help          Show this message and exit.              │
╰──────────────────────────────────────────────────────────╯
"""


def default_surface_answer() -> dict[str, object]:
    """Return the `surface` answer of the fake server (owned completely by `PLAN_FILES`)."""
    result: dict[str, object] = {
        "tools": ["create_dec", "get_dec", "list_dec"],
        "resources": ["specmgr://version"],
        "resource_templates": ["specmgr://i18n/headings/{language}"],
        "prompts": [{"name": "create_dec", "arguments": [{"name": "topic", "required": True}]}],
    }
    return result


def default_tool_answers() -> dict[str, dict[str, object]]:
    """Return the tool answers of the fake server: one seed decision in `list_dec`."""
    listing = {
        "total": 1,
        "offset": 0,
        "max_results": 100,
        "truncated": False,
        "results": [{"id": SEED_ID, "title": SEED_TITLE, "status": "draft", "path": SEED_PATH}],
        "error_count": 0,
    }
    result: dict[str, dict[str, object]] = {"list_dec": {"is_error": False, "text": json.dumps(listing)}}
    return result


def default_cli_help() -> dict[tuple[str, ...], str]:
    """Return the help text per command path of the fake CLI (`version`, `diagram uc`)."""
    result = {(): _HELP_TOP, ("version",): _HELP_LEAF, ("diagram",): _HELP_DIAGRAM, ("diagram", "uc"): _HELP_LEAF}
    return result


#: A small, valid set of plan files that owns the whole fake surface.
PLAN_FILES: dict[str, str] = {
    "index.toml": 'areas = ["seed", "dec", "prompts"]\n',
    "seed.toml": f"""
area = "seed"
description = "create the seed documents."

[owns]
tools = ["create_dec"]

[[document]]
name = "dec_main"
type = "dec"
title = "{SEED_TITLE}"

[[step]]
id = "seed.dec_main"
kind = "tool"
item = "create_dec"
instruction = "Call create_dec with the given content."
expected = "the frontmatter of the new document."
expect = [{{ is_error = false }}, {{ path = "id", exists = true }}]
""",
    "dec.toml": """
area = "dec"
description = "the decision domain."

[owns]
tools = ["get_dec", "list_dec"]
resources = ["specmgr://version"]
resource_templates = ["specmgr://i18n/headings/{language}"]
cli = ["version", "diagram uc"]

[[step]]
id = "dec.get"
kind = "tool"
item = "get_dec"
instruction = 'Call get_dec with id "{{seed.dec_main}}".'
expected = "the document {{seed.dec_main}}."
expect = [{ is_error = false }, { path = "frontmatter.id", equals = "{{seed.dec_main}}" }]

[[step]]
id = "dec.list"
kind = "tool"
item = "list_dec"
instruction = "Call list_dec."
expected = "one row."
expect = [{ path = "results", length = 1 }, { path = "results.0.title", equals = "{{seed.dec_main.title}}" }]

[[step]]
id = "dec.get-invalid"
kind = "tool"
item = "get_dec"
instruction = 'Call get_dec with id "not-a-uuid".'
expected = "an error about the id."
expect = [{ is_error = true }, { regex = "not a canonical" }]

[[step]]
id = "dec.version"
kind = "resource"
item = "specmgr://version"
instruction = 'Read specmgr://version from the server "{{server}}".'
expected = "the version."
expect = [{ is_error = false }, { path = "specmgr", exists = true }]

[[step]]
id = "dec.headings"
kind = "resource"
item = "specmgr://i18n/headings/{language}"
uri = "specmgr://i18n/headings/de"
instruction = "Read the German heading table."
expected = "a JSON object."
expect = [{ is_error = false }]

[[step]]
id = "dec.cli-version"
kind = "cli"
item = "version"
command = "uv run --frozen --directory {{run.cli_checkout}} specmgr version"
expected = "the version and exit code 0."
expect = [{ exit_code = 0 }, { regex = '\\d+\\.\\d+' }]

[[step]]
id = "dec.copy"
kind = "shell"
command = "cp {{run.fixtures}}/broken.md {{run.docs_dir}}/dec/"
expected = "exit code 0."
expect = [{ exit_code = 0 }]

[[step]]
id = "dec.cli-diagram"
kind = "cli"
item = "diagram uc"
instruction = "The id is deliberately wrong."
command = "uv run --frozen --directory {{run.cli_checkout}} specmgr diagram uc not-an-id"
expected = "a usage error."
expect = [{ exit_code = 2 }]
""",
    "prompts.toml": """
area = "prompts"
description = "every registered prompt."

[owns]
prompts = ["create_dec"]

[[step]]
id = "prompts.create_dec"
kind = "prompt"
item = "create_dec"
arguments = "a decision about {{seed.dec_main}}"
expect = [{ is_error = false }]
""",
}


#: The placeholder values of the seed document of `PLAN_FILES`.
SEED_VALUES: dict[str, str] = {
    "seed.dec_main": SEED_ID,
    "seed.dec_main.id": SEED_ID,
    "seed.dec_main.path": SEED_PATH,
    "seed.dec_main.title": SEED_TITLE,
    "seed.dec_main.shard": SEED_SHARD,
}


def write_plans(directory: Path, changes: dict[str, str | None] | None = None) -> Path:
    """Write `PLAN_FILES` into a directory, with some files changed or left out.

    Args:
        directory: The target directory (created when missing).
        changes: The new text per file name; None leaves the file out.

    Returns:
        The directory.
    """
    directory.mkdir(parents=True, exist_ok=True)
    files: dict[str, str | None] = {**PLAN_FILES, **(changes or {})}
    for name, text in files.items():
        if text is not None:
            (directory / name).write_text(text, encoding="utf-8")
    return directory


def stub_transcripts() -> dict[str, Path]:
    """Return the canned transcript per call of `PLAN_FILES` (a run in which everything passes)."""
    result = {
        "seed.ndjson": FIXTURES_DIR / "real-seed.ndjson",
        "dec.ndjson": FIXTURES_DIR / "plan-dec.ndjson",
        "prompts.create_dec.ndjson": FIXTURES_DIR / "plan-prompt.ndjson",
    }
    return result


#: The checks a stub run can pass without a server, a container or data files
#: (the other checks are tested one by one in test_checks.py).
STUB_CHECK_NAMES: tuple[str, ...] = ("steps", "mcp_connected", "checkouts", "repositories")


def stub_checks() -> list[checks.Check]:
    """Return the checks of a stub pipeline run (see `STUB_CHECK_NAMES`)."""
    result = [check for check in checks.default_checks() if check.name in STUB_CHECK_NAMES]
    return result


def stub_stages() -> list[pipeline.Stage]:
    """Return the default stages with the `checks` stage limited to `stub_checks`."""
    result = pipeline.replace_stage(
        pipeline.default_stages(), pipeline.STAGE_CHECKS, pipeline.make_checks_stage(stub_checks)
    )
    return result


def default_registry() -> list[dict[str, object]]:
    """Return a registry dump in which every variable follows its rule."""
    result: list[dict[str, object]] = [
        {
            "name": rule.name,
            "default": None,
            "owner": "test",
            "is_set": rule.kind == envrules.RULE_SET,
            "value": rule.value,
        }
        for rule in envrules.VARIABLE_RULES
    ]
    return result


class FakeHost(Host):
    """A `Host` whose `run` answers from fixed tables and records every call.

    The preflight probes (`docker info`, `docker image inspect`,
    `git rev-parse --verify`, `ssh`) answer from the constructor's tables.
    Every other Docker and git command of the run succeeds by default;
    `override` replaces the answer of chosen commands, and `observe` is
    called for every command before it is answered.

    Attributes:
        calls: Every argument vector received, in order.
        registry: The `_envregistry` dump the container reports.
        head: The commit a clone reports as its HEAD.
        present: The Docker object names `docker ps`/`network ls` still list.
        surface_answer: The `surface` answer of the runner's MCP client.
        tool_answers: The answer per tool name of the runner's MCP client.
        cli_help: The help text per command path of the CLI help walk.
        git_refs: The refs `git for-each-ref` lists in every repository.
        git_status: The `git status --porcelain` output per repository directory name.
        resource_answers: The text per URI of a resource read of the runner's MCP client.
        client_requests: Every request list the MCP client was run with.
        stream_lines: The lines a `stream` call plays to its callback.
        stream_result: The result of a `stream` call.
        override: Returns the answer of a command, or None for the default.
        observe: Called with every argument vector.
    """

    def __init__(
        self,
        *,
        docker_available: bool = True,
        rootless: bool = True,
        images: dict[str, str] | None = None,
        refs: dict[str, str] | None = None,
        ssh_hosts: set[str] | None = None,
    ) -> None:
        self.docker_available = docker_available
        self.rootless = rootless
        self.images = dict(images or {})
        self.refs = dict(refs or {})
        self.ssh_hosts = set(ssh_hosts or set())
        self.calls: list[list[str]] = []
        self.registry: list[dict[str, object]] = default_registry()
        self.head: str = FAKE_SHA
        self.present: list[str] = []
        self.surface_answer: dict[str, object] = default_surface_answer()
        self.tool_answers: dict[str, dict[str, object]] = default_tool_answers()
        self.cli_help: dict[tuple[str, ...], str] = default_cli_help()
        self.git_refs: dict[str, str] = {"refs/remotes/origin/HEAD": FAKE_SHA, "refs/heads/dev": FAKE_SHA}
        self.git_status: dict[str, str] = {}
        self.resource_answers: dict[str, str] = {}
        self.client_requests: list[list[dict[str, object]]] = []
        self.stream_lines: list[str] = []
        self.stream_result: CommandResult = CommandResult(0)
        self.override: Callable[[list[str]], CommandResult | None] | None = None
        self.observe: Callable[[list[str]], None] | None = None

    def run(self, argv: list[str], *, cwd: Path | None = None, timeout: float = 60.0) -> CommandResult:
        self.calls.append(list(argv))
        if self.observe is not None:
            self.observe(list(argv))
        if self.override is not None:
            forced = self.override(list(argv))
            if forced is not None:
                return forced
        result = CommandResult(returncode=1, stderr="unexpected command")
        if argv[0] == "docker":
            result = self._docker(argv[1:])
        elif argv[0] == "git":
            result = self._git(argv[1:], cwd)
        elif argv[0] == "ssh":
            target = argv[argv.index("--") - 1]
            result = CommandResult(0) if target in self.ssh_hosts else CommandResult(255, stderr="no route")
        return result

    def stream(
        self,
        argv: list[str],
        on_line: Callable[[str], None],
        *,
        cwd: Path | None = None,
        timeout: float | None = None,
    ) -> CommandResult:
        self.calls.append(list(argv))
        if self.observe is not None:
            self.observe(list(argv))
        for line in self.stream_lines:
            on_line(line)
        return self.stream_result

    def _git(self, args: list[str], cwd: Path | None) -> CommandResult:
        if args[0] == "rev-parse" and args[-1] == "HEAD":
            return CommandResult(0, f"{self.head}\n")
        if args[0] == "rev-parse":
            sha = self.refs.get(args[-1].removesuffix("^{commit}"))
            return CommandResult(0, f"{sha}\n") if sha else CommandResult(1)
        if args[0] == "clone":
            # a real clone leaves a repository: the repositories check looks for it
            Path(args[-1]).joinpath(".git").mkdir(parents=True, exist_ok=True)
            return CommandResult(0)
        if args[0] == "init" and cwd is not None:
            cwd.joinpath(".git").mkdir(parents=True, exist_ok=True)
            return CommandResult(0)
        if args[0] == "checkout":
            return CommandResult(0)
        if args[0] == "for-each-ref":
            return CommandResult(0, "".join(f"{ref} {sha}\n" for ref, sha in self.git_refs.items()))
        if args[0] == "status":
            return CommandResult(0, self.git_status.get(cwd.name if cwd is not None else "", ""))
        if args[0] == "rev-list":
            return CommandResult(0, "0\n")
        return CommandResult(1, stderr="unexpected git command")

    def _docker(self, args: list[str]) -> CommandResult:
        if not self.docker_available:
            return CommandResult(RETURNCODE_NOT_RUN, stderr="FileNotFoundError: docker")
        if args[0] == "info":
            options = _ROOTLESS_OPTIONS if self.rootless else _ROOTFUL_OPTIONS
            return CommandResult(0, json.dumps(options) + "\n")
        if args[:2] == ["image", "inspect"]:
            image_id = self.images.get(args[2])
            return CommandResult(0, f"{image_id}\n") if image_id else CommandResult(1, stderr="No such image")
        if args[0] == "build":
            self.images[args[args.index("--tag") + 1]] = "sha256:built"
            return CommandResult(0)
        if args[0] == "exec" and envrules.REGISTRY_DUMP_SCRIPT in args:
            return CommandResult(0, json.dumps(self.registry) + "\n")
        if args[0] == "exec" and mcpclient.CLIENT_SCRIPT in args:
            return self._client(json.loads(args[-1])["requests"])
        if args[0] == "exec" and args[-1] == "--help":
            path = tuple(args[args.index("specmgr") + 1 : -1])
            text = self.cli_help.get(path)
            return CommandResult(0, text) if text is not None else CommandResult(2, stderr="No such command")
        if args[0] == "ps" or args[:2] == ["network", "ls"]:
            return CommandResult(0, "".join(f"{name}\n" for name in self.present))
        if args[0] in ("run", "exec", "rm", "network"):
            return CommandResult(0)
        return CommandResult(1, stderr="unexpected docker command")

    def _client(self, requests: list[dict[str, object]]) -> CommandResult:
        """Answer one run of the runner's MCP client from the tables."""
        self.client_requests.append(requests)
        answers: list[dict[str, object]] = []
        for request in requests:
            if request["op"] == mcpclient.OP_SURFACE:
                answers.append(self.surface_answer)
            elif request["op"] == mcpclient.OP_CALL_TOOL:
                missing = {"is_error": True, "text": f"Unknown tool: {request['name']}"}
                answers.append(self.tool_answers.get(str(request["name"]), missing))
            else:
                answers.append({"text": self.resource_answers.get(str(request.get("uri")), "")})
        return CommandResult(0, f"server log line\n{mcpclient.RESULT_MARKER}{json.dumps(answers)}\n")

    def commands(self, program: str) -> list[list[str]]:
        """Return the recorded calls of one program (`docker`, `git`, `ssh`)."""
        result = [call for call in self.calls if call[0] == program]
        return result

    def docker_calls(self, *subcommand: str) -> list[list[str]]:
        """Return the recorded `docker <subcommand...>` calls, without `docker`."""
        prefix = ["docker", *subcommand]
        result = [call[1:] for call in self.calls if call[: len(prefix)] == prefix]
        return result


def write_token_file(directory: Path, *, mode: int = 0o600, content: str = "fake-token-not-a-secret\n") -> Path:
    """Write a fake token file (never a real token) and return its path."""
    result = directory / "claude-token"
    result.write_text(content, encoding="utf-8")
    result.chmod(mode)
    return result
