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

"""Tests for the OpenCode part with a mocked oc-farm host (feat-277, Task 250.110).

No ssh, no Docker, no network, no token: `FakeFarm` answers every `ssh`
and `scp` argument vector of the part (and the local git commands of the
bundle) from tables, and records them.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agent_test import checkbase, checks, opencode, pipeline, report
from agent_test.config import RunConfig
from agent_test.host import CommandResult

from .conftest import FAKE_SHA, FakeHost, write_token_file

INSTANCE_ID = "5f0c2a8e-1b2c-4d3e-8f9a-0123456789ab"
CONTAINER = f"oc-{INSTANCE_ID}"
#: Another instance on the oc-farm host with the same first 8 characters: never touched.
OTHER_INSTANCE_ID = "5f0c2a8e-9999-4d3e-8f9a-0123456789ab"
OTHER_CONTAINER = f"oc-{OTHER_INSTANCE_ID}"
GOLDEN_DIR = "/home/farmer/src/llmops/feat-11/config/golden"
LOCATION = {"directory": "/home/oc/src/biz.dfch.SpecMgr"}
FAKE_PASSWORD = "fake-instance-password-not-a-secret"

#: The installed setup of the tests (path -> content).
SETUP: dict[str, str] = {
    "agent/doc-repairer.md": "agent\n",
    "command/repair.md": "command\n",
    "skill/repair/SKILL.md": "skill\n",
    "skill/repair/references/notes.md": "notes\n",
}

#: The discovered surface of the tests.
SURFACE: dict[str, object] = {
    "resources": ["specmgr://version", "specmgr://config"],
    "resource_templates": ["specmgr://i18n/headings/{language}"],
    "prompts": [{"name": "create_dec", "arguments": [], "required": []}, {"name": "repair"}],
}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _entry(name: str, status: str, error: str | None = None) -> dict[str, object]:
    """Return one `GET /api/mcp` item as OpenCode 2.2.5 gives it."""
    found: dict[str, object] = {"status": status}
    if error is not None:
        found["error"] = error
    return {"name": name, "status": found}


def _resource(server: str, uri: str) -> dict[str, object]:
    return {"server": server, "name": uri.rsplit("/", 1)[-1], "uri": uri, "description": "", "mimeType": "text/plain"}


LAUNCH_OUTPUT = f"""launched instance {INSTANCE_ID}
  slot: 3
  container: {CONTAINER} (ip 172.30.0.5)
  network: {CONTAINER}
  image: oc-farm:2.2.5 (sha256:077661ad0000)
  versions: host 0.2.0, image 0.2.0
"""


class FakeFarm:
    """The oc-farm host and the local git of the bundle, as an override of `FakeHost.run`.

    The API answers have the shapes OpenCode 2.2.5 gave on the oc-farm host:
    every answer an envelope with `data`, `/api/mcp` a list of
    `{name, status: {status, error}}` (empty right after the launch),
    `/api/mcp/resource` `{resources, templates}` with `server` per item,
    agents and skills with `id` and a display `name`.
    """

    def __init__(self, scratch: Path) -> None:
        self.scratch = scratch
        self.containers = [OTHER_CONTAINER]
        self.networks = ["bridge", OTHER_CONTAINER]
        self.instances = [OTHER_INSTANCE_ID]
        self.bashrc = f'export OC_FARM_GOLDEN_DIR="{GOLDEN_DIR}"\n'
        # the first answer is read by the wait for the API, the rest by the poll after the reconnect
        self.mcp_answers: list[object] = [
            [],
            [],
            [_entry("asdste100", "connected"), _entry("specmgr-test", "pending")],
        ]
        self.mcp_final: object = [_entry("specmgr", "connected"), _entry("specmgr-test", "connected")]
        self.resources: object = {
            "resources": [
                _resource("specmgr-test", "specmgr://version"),
                _resource("specmgr-test", "specmgr://config"),
                _resource("specmgr", "specmgr://other"),
            ],
            "templates": [
                {"server": "specmgr-test", "name": "headings", "uriTemplate": "specmgr://i18n/headings/{language}"},
                {"server": "specmgr", "name": "headings", "uriTemplate": "specmgr://i18n/headings/{language}"},
            ],
        }
        self.commands: list[object] = [
            {"name": "specmgr-test:create_dec", "description": ""},
            {"name": "specmgr-test:repair", "description": ""},
            {"name": "specmgr:create_dec", "description": ""},
            {"name": "repair", "description": ""},
            {"name": "init", "description": ""},
        ]
        self.agents: list[object] = [{"id": "build", "name": "Build"}, {"id": "doc-repairer", "name": "Doc Repairer"}]
        self.skills: list[object] = [
            {"id": "opencode", "name": "OpenCode", "path": "/builtin/opencode.md"},
            {"id": "repair", "name": "repair", "path": "/home/oc/src/biz.dfch.SpecMgr/.opencode/skill/repair/SKILL.md"},
        ]
        self.sessions: list[object] = []
        self.disconnect_code = 204
        self.api_down_answers = 1  # the server answers only some seconds after the launch (HTTP 000)
        self.env = [
            "BRANCH=dev",
            "GIT_TOKEN=",
            "GIT_USERNAME=",
            "HOME=/home/oc",
            f"OC_INSTANCE_ID={INSTANCE_ID}",
            "PATH=/usr/bin",
            "UV_PYTHON=/usr/bin/python3",
        ]
        self.clone_files: dict[str, str] = {path: _sha(text) for path, text in SETUP.items()}
        self.head = FAKE_SHA
        self.process_epoch = 2000.0
        self.fail: set[str] = set()
        self.ssh_commands: list[str] = []
        self.remote_argvs: list[list[str]] = []
        self.scp_targets: list[str] = []

    def __call__(self, argv: list[str]) -> CommandResult | None:
        if argv[0] == "git":
            return self._git(argv[1:])
        if argv[0] == "scp":
            self.scp_targets.append(argv[-1])
            return CommandResult(1, stderr="lost connection") if "scp" in self.fail else CommandResult(0)
        if argv[0] != "ssh":
            return None
        command = argv[-1]
        assert command.startswith(opencode.REMOTE_PATH_PREFIX), command
        command = command.removeprefix(opencode.REMOTE_PATH_PREFIX)
        self.ssh_commands.append(command)
        if command.startswith("cd "):
            command = command.split(" && ", 1)[1]
        remote = shlex.split(command)
        self.remote_argvs.append(remote)
        return self._remote(remote)

    def _git(self, args: list[str]) -> CommandResult:
        if args[0] == "rev-parse":
            return CommandResult(0, f"{self.scratch}/.git\n")
        if args[:2] == ["bundle", "create"]:
            Path(args[2]).write_bytes(b"# v2 git bundle\n")
            return CommandResult(0)
        if args[:2] == ["bundle", "list-heads"]:
            return CommandResult(0, f"{FAKE_SHA} {opencode.BUNDLE_REF}\n")
        if args[0] == "init":
            Path(args[-1]).joinpath("objects").mkdir(parents=True, exist_ok=True)
        return CommandResult(0)

    def _api(self, remote: list[str]) -> CommandResult:
        method, routes = remote[7], remote[9:]
        if self.api_down_answers:
            self.api_down_answers -= 1
            down = "".join(f"@@agent-test-begin {route}\n\n@@agent-test-status 000\n" for route in routes)
            return CommandResult(7, down, "curl: (7) Failed to connect to 127.0.0.1 port 4096")
        bodies: list[str] = []
        for route in routes:
            code, body = 200, ""
            if method == "POST":
                code = self.disconnect_code if route == opencode.ROUTE_DISCONNECT else 204
            elif route == opencode.ROUTE_SESSIONS:
                body = json.dumps({"data": self.sessions, "cursor": {"previous": None, "next": None}})
            else:
                table = {
                    opencode.ROUTE_RESOURCES: self.resources,
                    opencode.ROUTE_COMMANDS: self.commands,
                    opencode.ROUTE_AGENTS: self.agents,
                    opencode.ROUTE_SKILLS: self.skills,
                }
                payload = (
                    (self.mcp_answers.pop(0) if self.mcp_answers else self.mcp_final)
                    if route == opencode.ROUTE_MCP
                    else table[route]
                )
                body = json.dumps({"location": LOCATION, "data": payload})
            bodies.append(f"@@agent-test-begin {route}\n{body}\n@@agent-test-status {code}\n")
        return CommandResult(0, "".join(bodies))

    def _remote(self, remote: list[str]) -> CommandResult:
        name = " ".join(remote[:2])
        if any(marker in " ".join(remote) for marker in self.fail):
            return CommandResult(1, stderr=f"failed: {name}")
        if remote[:2] == ["sh", "-c"] and "OC_FARM_GOLDEN_DIR" in remote[2]:
            return CommandResult(0, self.bashrc)
        if remote[0] == "env" and remote[2:4] == ["oc-farm", "launch"]:
            self.containers.append(CONTAINER)
            self.networks.append(CONTAINER)
            self.instances.append(INSTANCE_ID)
            return CommandResult(0, LAUNCH_OUTPUT)
        if remote[:2] == ["docker", "ps"]:
            return CommandResult(0, "".join(f"{item}\n" for item in self.containers))
        if remote[:3] == ["docker", "network", "ls"]:
            return CommandResult(0, "".join(f"{item}\n" for item in self.networks))
        if remote[:2] == ["docker", "exec"] and remote[3:5] == ["sh", "-c"]:
            return self._api(remote)
        if remote[:2] == ["docker", "exec"] and remote[3] == "python3":
            clone = "/home/oc/src/biz.dfch.SpecMgr"
            found = [
                {
                    "pid": 7,
                    "args": ["uv", "run", "--directory", clone, "specmgr", "mcp"],
                    "started_epoch": self.process_epoch,
                }
            ]
            return CommandResult(0, json.dumps(found) + "\n")
        if remote[:2] == ["docker", "inspect"]:
            inspected = {
                "Image": "sha256:077661ad",
                "Config": {"Image": "oc-farm:2.2.5", "User": "1001:1001", "Env": self.env},
                "HostConfig": {
                    "CapDrop": ["ALL"],
                    "SecurityOpt": ["no-new-privileges"],
                    "ReadonlyRootfs": True,
                    "Memory": 17179869184,
                    "NanoCpus": 8000000000,
                    "PidsLimit": 4096,
                },
                "NetworkSettings": {"Ports": {}},
            }
            return CommandResult(0, json.dumps([inspected]))
        if remote[:3] == ["oc-farm", "rm", "--purge"]:
            target = remote[-1]
            self.instances = [item for item in self.instances if item != target]
            self.containers = [item for item in self.containers if item != f"oc-{target}"]
            self.networks = [item for item in self.networks if item != f"oc-{target}"]
            return CommandResult(0)
        if remote[:2] == ["oc-farm", "list"]:
            header = "SLOT  UUID  REPO  BRANCH  STATE  BUSY\n"
            return CommandResult(
                0, header + "".join(f"01    {item}  {opencode.REPO_URL}  -  running  idle\n" for item in self.instances)
            )
        if remote[:2] == ["ls", "-1"]:
            return CommandResult(0, "".join(f"{item}\n" for item in self.instances))
        if remote == ["sh", "-c", "cd && pwd"]:
            return CommandResult(0, "/home/farmer\n")
        if remote[:3] == ["git", "rev-parse", "HEAD"]:
            return CommandResult(0, f"{self.head}\n")
        if remote[:2] == ["date", "+%s"]:
            return CommandResult(0, "1000\n")
        if remote[:2] == ["sh", "-c"] and "sha256sum" in remote[2]:
            return CommandResult(0, "".join(f"{sha}  {path}\n" for path, sha in self.clone_files.items()))
        return CommandResult(0)


class _Case(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="agent-test-opencode-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.results = self.tmp / "work" / "run.results"
        self.config = RunConfig(
            ref="dev",
            token_file=write_token_file(self.tmp),
            out_dir=self.tmp / "records",
            work_root=self.tmp / "work",
            oc_host="farm",
            repo_root=self.tmp,
        )
        self.farm = FakeFarm(self.tmp)
        self.host = FakeHost()
        self.host.override = self.farm
        self._inputs()
        self.lines: list[str] = []
        self.sleeps: list[float] = []
        self.now = [0.0]

    def _inputs(self, setup: dict[str, str] | None = None) -> None:
        input_dir = self.results / checks.OPENCODE_INPUT_DIR_NAME
        snapshot = input_dir / checks.OPENCODE_SETUP_SNAPSHOT_NAME
        for path, text in (setup if setup is not None else SETUP).items():
            target = snapshot / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        manifest = [{"path": path, "sha256": _sha(text)} for path, text in SETUP.items()]
        (input_dir / checks.OPENCODE_BUNDLE_MANIFEST_NAME).write_text(json.dumps({"files": manifest}))
        (self.results / "surface.json").write_text(json.dumps(SURFACE))

    def _sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now[0] += seconds

    def _run(self) -> opencode.OpenCodeResult:
        result = opencode.run_opencode_check(
            self.host,
            self.config,
            self.results,
            FAKE_SHA,
            "run",
            self.lines.append,
            sleep=self._sleep,
            clock=lambda: self.now[0],
        )
        return result

    def _status(self, found: opencode.OpenCodeResult) -> dict[str, str]:
        return {item.name: item.status for item in found.checks}

    def _detail(self, found: opencode.OpenCodeResult, name: str) -> str:
        return next(item.detail for item in found.checks if item.name == name)


class TestPassingPart(_Case):
    def test_the_polled_empty_list_then_connected_passes_and_removes_the_instance(self) -> None:
        found = self._run()

        self.assertFalse(found.failed, [item.to_json() for item in found.checks])
        self.assertEqual(
            list(self._status(found)),
            [
                "opencode_inputs",
                "opencode_golden_dir",
                "opencode_launch",
                "opencode_checkout",
                "opencode_mcp",
                "opencode_resources",
                "opencode_prompts",
                "opencode_harness",
                "opencode_sessions",
                "opencode_server_process",
                "opencode_inspect",
                "opencode_cleanup",
            ],
        )
        self.assertEqual(found.mcp["polls"], 3)
        self.assertEqual(self.sleeps, [opencode.POLL_INTERVAL_S] * 3)  # the API down once, then the list twice
        self.assertEqual(found.instance["api_polls"], 2)
        first_api = next(i for i, argv in enumerate(self.farm.remote_argvs) if argv[:2] == ["docker", "exec"])
        fetch = next(i for i, argv in enumerate(self.farm.remote_argvs) if argv[:2] == ["git", "fetch"])
        self.assertLess(first_api, fetch)  # the clone exists only once the API answers
        self.assertIn("running  idle", found.cleanup["list_before_rm"][INSTANCE_ID])
        self.assertEqual(found.counts["resources_served"], 2)
        self.assertEqual(found.counts["templates_served"], 1)
        self.assertEqual(found.counts["prompts_served"], 2)
        self.assertEqual(found.sessions, 0)
        self.assertEqual(self.farm.instances, [OTHER_INSTANCE_ID])
        self.assertEqual(self.farm.containers, [OTHER_CONTAINER])
        for name in self._status(found):
            self.assertTrue(checkbase.check_path(self.results, name).is_file(), name)
        commands = json.loads((self.results / "opencode" / "commands.json").read_text())
        self.assertEqual(commands[1]["argv"][2:4], ["oc-farm", "launch"])
        self.assertEqual(found.instance["container"], CONTAINER)
        self.assertEqual(found.instance["launch_image"], {"ref": "oc-farm:2.2.5", "id": "sha256:077661ad0000"})
        self.assertEqual(found.mcp["connect_http"], 204)
        self.assertEqual(found.inspect["user"], "1001:1001")
        self.assertIn("GIT_TOKEN", found.inspect["env_names"])

    def test_the_launch_sets_the_golden_dir_and_the_test_variant(self) -> None:
        self._run()

        launch = next(argv for argv in self.farm.remote_argvs if argv[2:4] == ["oc-farm", "launch"])
        self.assertEqual(launch[1], f"OC_FARM_GOLDEN_DIR={GOLDEN_DIR}")
        self.assertIn("--mcp-variant", launch)
        self.assertEqual(launch[launch.index("--mcp-variant") + 1], "test")
        self.assertEqual(launch[launch.index("--repo") + 1], opencode.REPO_URL)

    def test_the_rm_uses_purge_and_force_for_exactly_the_launched_instance(self) -> None:
        self._run()

        removals = [argv for argv in self.farm.remote_argvs if argv[:2] == ["oc-farm", "rm"]]
        self.assertEqual(removals, [["oc-farm", "rm", "--purge", "--force", INSTANCE_ID]])

    def test_the_commit_and_the_setup_go_into_the_clone(self) -> None:
        self._run()

        self.assertEqual(
            self.farm.scp_targets,
            [
                f"farm:/home/farmer/src/oc-farm/runs/{INSTANCE_ID}/agent-test-input/commit.bundle",
                f"farm:/home/farmer/src/oc-farm/runs/{INSTANCE_ID}/agent-test-input/harness-setup.tar",
            ],
        )
        clone_commands = [command for command in self.farm.ssh_commands if f"src/{opencode.REPO_NAME} && " in command]
        self.assertTrue(any("git checkout --quiet --detach " + FAKE_SHA in command for command in clone_commands))
        self.assertTrue(
            any("rm -rf .opencode/agent .opencode/command .opencode/skill" in command for command in clone_commands)
        )
        with tarfile_open(self.results / "opencode" / "harness-setup.tar") as tar:
            self.assertEqual(sorted(tar.getnames()), sorted(SETUP))

    def test_the_report_section_names_the_counts_and_the_cleanup(self) -> None:
        section = self._run().to_json()

        lines = report._opencode_lines(section)  # noqa: SLF001 -- the rendering of the section

        self.assertEqual(section["status"], "ok")
        self.assertIn("- Sessions: 0 (no model call is made)", lines)
        self.assertTrue(any("2 resources (expected 2)" in line for line in lines))
        self.assertTrue(any(line.startswith("- Cleanup: ok") for line in lines))
        record = report._opencode_record(section)  # noqa: SLF001
        assert record is not None
        self.assertNotIn("commands", record)


class TestFailures(_Case):
    def test_a_failed_test_entry_ends_the_wait_and_fails(self) -> None:
        self.farm.mcp_answers = [[], [_entry("specmgr-test", "failed", "Connection closed: spawn uv ENOENT")]]

        found = self._run()

        self.assertEqual(self._status(found)["opencode_mcp"], checkbase.CHECK_FAILED)
        self.assertIn("specmgr-test is failed after", self._detail(found, "opencode_mcp"))
        self.assertIn("connect answered 204): Connection closed: spawn uv ENOENT", self._detail(found, "opencode_mcp"))
        self.assertEqual(found.mcp["error"], "Connection closed: spawn uv ENOENT")
        self.assertEqual(self.sleeps, [opencode.POLL_INTERVAL_S])  # only the wait for the API
        self.assertEqual(self._status(found)["opencode_cleanup"], checkbase.CHECK_OK)

    def test_a_timeout_fails_with_the_bound(self) -> None:
        self.farm.mcp_answers = []
        self.farm.mcp_final = []

        found = self._run()

        self.assertEqual(self._status(found)["opencode_mcp"], checkbase.CHECK_FAILED)
        self.assertIn("specmgr-test not listed after", self._detail(found, "opencode_mcp"))
        self.assertGreaterEqual(self.now[0], opencode.CONNECT_TIMEOUT_S)
        self.assertEqual(self._status(found)["opencode_cleanup"], checkbase.CHECK_OK)

    def test_resource_counts_that_differ_from_the_surface_fail_naming_the_item(self) -> None:
        assert isinstance(self.farm.resources, dict)
        del self.farm.resources["resources"][1]

        found = self._run()

        self.assertEqual(self._status(found)["opencode_resources"], checkbase.CHECK_FAILED)
        self.assertIn("resource specmgr://config: not served", self._detail(found, "opencode_resources"))
        self.assertEqual(found.counts["resources_served"], 1)

    def test_a_missing_prompt_command_fails(self) -> None:
        self.farm.commands = [item for item in self.farm.commands if item["name"] != "specmgr-test:repair"]  # type: ignore[index]

        found = self._run()

        self.assertEqual(self._status(found)["opencode_prompts"], checkbase.CHECK_FAILED)
        self.assertIn("prompt repair: not served", self._detail(found, "opencode_prompts"))

    def test_a_missing_installed_command_agent_and_skill_fail(self) -> None:
        self.farm.commands = [item for item in self.farm.commands if item["name"] != "repair"]  # type: ignore[index]
        self.farm.agents = [{"id": "build", "name": "doc-repairer"}]  # a display name never counts
        self.farm.skills = [item for item in self.farm.skills if item["id"] != "repair"]  # type: ignore[index]

        found = self._run()

        detail = self._detail(found, "opencode_harness")
        self.assertEqual(self._status(found)["opencode_harness"], checkbase.CHECK_FAILED)
        self.assertIn("installed command repair: not listed by OpenCode", detail)
        self.assertIn("installed agent doc-repairer: not listed by OpenCode", detail)
        self.assertIn("installed skill repair: not listed by OpenCode", detail)

    def test_a_skill_removed_from_the_snapshot_fails_on_both_sides(self) -> None:
        shutil.rmtree(self.results / checks.OPENCODE_INPUT_DIR_NAME / checks.OPENCODE_SETUP_SNAPSHOT_NAME)
        self._inputs({path: text for path, text in SETUP.items() if not path.startswith("skill/")})
        # what the real instance then shows: the skill is neither in the clone nor listed
        self.farm.skills = [item for item in self.farm.skills if item["id"] != "repair"]  # type: ignore[index]
        self.farm.clone_files = {
            path: sha for path, sha in self.farm.clone_files.items() if not path.startswith("skill/")
        }

        found = self._run()

        status = self._status(found)
        self.assertEqual(status["opencode_inputs"], checkbase.CHECK_FAILED)
        self.assertIn(
            "skill/repair/SKILL.md: in the bundle but not in the setup snapshot", self._detail(found, "opencode_inputs")
        )
        self.assertIn("skill/repair/SKILL.md: not in the clone's .opencode/", self._detail(found, "opencode_checkout"))
        self.assertIn("installed skill repair: not listed by OpenCode", self._detail(found, "opencode_harness"))
        self.assertEqual(status["opencode_cleanup"], checkbase.CHECK_OK)
        self.assertEqual(self.farm.instances, [OTHER_INSTANCE_ID])

    def test_a_session_that_is_not_zero_fails(self) -> None:
        self.farm.sessions = [{"id": "ses_1"}]

        found = self._run()

        self.assertEqual(self._status(found)["opencode_sessions"], checkbase.CHECK_FAILED)
        self.assertEqual(found.sessions, 1)

    def test_a_pypi_publishing_variable_in_the_instance_fails(self) -> None:
        self.farm.env = [*self.farm.env, "TWINE_PASSWORD=never-shown"]

        found = self._run()

        self.assertEqual(self._status(found)["opencode_inspect"], checkbase.CHECK_FAILED)
        self.assertIn("TWINE_PASSWORD", self._detail(found, "opencode_inspect"))
        self.assertNotIn("never-shown", json.dumps(found.to_json()))

    def test_a_server_process_older_than_the_checkout_fails(self) -> None:
        self.farm.process_epoch = 999.0

        found = self._run()

        self.assertEqual(self._status(found)["opencode_server_process"], checkbase.CHECK_FAILED)
        self.assertFalse(found.mcp["started_after_checkout"])

    def test_a_wrong_head_and_a_changed_file_in_the_clone_fail_the_checkout(self) -> None:
        self.farm.head = "f" * 40
        self.farm.clone_files["command/repair.md"] = "0" * 64

        found = self._run()

        detail = self._detail(found, "opencode_checkout")
        self.assertIn(f"the clone's HEAD is '{'f' * 40}', not {FAKE_SHA}", detail)
        self.assertIn("command/repair.md: another sha256 in the clone", detail)

    def test_a_failure_midway_still_removes_exactly_the_launched_instance(self) -> None:
        self.farm.fail = {"scp"}

        found = self._run()

        status = self._status(found)
        self.assertEqual(status["opencode_step"], checkbase.CHECK_FAILED)
        self.assertIn("scp of commit.bundle failed", self._detail(found, "opencode_step"))
        self.assertEqual(status["opencode_cleanup"], checkbase.CHECK_OK)
        self.assertEqual(self.farm.instances, [OTHER_INSTANCE_ID])
        self.assertEqual(self.farm.containers, [OTHER_CONTAINER])
        removals = [argv for argv in self.farm.remote_argvs if argv[:2] == ["oc-farm", "rm"]]
        self.assertEqual(removals, [["oc-farm", "rm", "--purge", "--force", INSTANCE_ID]])
        self.assertNotIn("opencode_mcp", status)

    def test_a_failed_launch_removes_nothing_else(self) -> None:
        self.farm.fail = {"launch"}

        found = self._run()

        self.assertEqual(self._status(found)["opencode_step"], checkbase.CHECK_FAILED)
        self.assertEqual(self._status(found)["opencode_cleanup"], checkbase.CHECK_SKIPPED)
        self.assertFalse(any(argv[:2] == ["oc-farm", "rm"] for argv in self.farm.remote_argvs))

    def test_a_leftover_after_the_rm_fails_the_cleanup(self) -> None:
        original = self.farm._remote  # noqa: SLF001

        def keep_the_run_directory(remote: list[str]) -> CommandResult:
            if remote[:2] == ["ls", "-1"]:
                return CommandResult(0, f"{INSTANCE_ID}\n")
            return original(remote)

        self.farm._remote = keep_the_run_directory  # type: ignore[method-assign]  # noqa: SLF001

        found = self._run()

        self.assertEqual(self._status(found)["opencode_cleanup"], checkbase.CHECK_FAILED)
        self.assertIn(f"the run directory runs/{INSTANCE_ID} is left", self._detail(found, "opencode_cleanup"))

    def test_the_token_in_a_file_to_copy_stops_the_part_before_any_remote_command(self) -> None:
        token = self.config.token_file.read_text().strip()
        snapshot = self.results / checks.OPENCODE_INPUT_DIR_NAME / checks.OPENCODE_SETUP_SNAPSHOT_NAME
        (snapshot / "command" / "repair.md").write_text(f"leak {token}\n")

        found = self._run()

        self.assertEqual(self._status(found)["opencode_inputs"], checkbase.CHECK_FAILED)
        self.assertIn("the token is in a file meant for the oc-farm host", self._detail(found, "opencode_inputs"))
        self.assertEqual(self.farm.remote_argvs, [])
        self.assertNotIn(token, json.dumps(found.to_json()))

    def test_an_unknown_resource_shape_fails_loudly_instead_of_an_empty_answer(self) -> None:
        self.farm.resources = [_resource("specmgr-test", "specmgr://version")]

        found = self._run()

        self.assertEqual(self._status(found)["opencode_step"], checkbase.CHECK_FAILED)
        self.assertIn(
            "unknown answer shape: /api/mcp/resource: the payload has no `resources` list",
            self._detail(found, "opencode_step"),
        )
        self.assertEqual(self._status(found)["opencode_cleanup"], checkbase.CHECK_OK)

    def test_a_resource_item_without_server_fails_loudly(self) -> None:
        assert isinstance(self.farm.resources, dict)
        self.farm.resources["templates"] = [{"client": "specmgr-test", "uriTemplate": "x://{y}"}]

        found = self._run()

        self.assertIn("a template item without `server` and uriTemplate or uri", self._detail(found, "opencode_step"))

    def test_an_answer_without_the_envelope_fails_loudly(self) -> None:
        original = self.farm._api  # noqa: SLF001

        def bare(remote: list[str]) -> CommandResult:
            answer = original(remote)
            prefix = json.dumps({"location": LOCATION, "data": None})[:-5]  # '{"location": {...}, "data": '
            text = answer.stdout
            while prefix in text:
                start = text.index(prefix)
                end = text.index("\n@@agent-test-status", start)
                text = text[:start] + text[start + len(prefix) : end - 1] + text[end:]
            return CommandResult(0, text)

        self.farm._api = bare  # type: ignore[method-assign]  # noqa: SLF001

        found = self._run()

        self.assertIn("/api/mcp: the answer is not an envelope with `data`", self._detail(found, "opencode_step"))

    def test_a_failed_disconnect_is_recorded_and_the_part_goes_on(self) -> None:
        self.farm.disconnect_code = 404

        found = self._run()

        self.assertFalse(found.failed, found.reason)
        self.assertEqual(found.mcp["disconnect_http"], 404)

    def test_the_golden_dir_option_wins_and_the_bashrc_is_not_read(self) -> None:
        self.config = dataclasses.replace(self.config, oc_golden_dir="/opt/golden")

        found = self._run()

        self.assertEqual(self._detail(found, "opencode_golden_dir"), "/opt/golden (from --oc-golden-dir)")
        self.assertFalse(
            any("OC_FARM_GOLDEN_DIR" in " ".join(argv[:3]) and argv[0] == "sh" for argv in self.farm.remote_argvs)
        )
        launch = next(argv for argv in self.farm.remote_argvs if argv[2:4] == ["oc-farm", "launch"])
        self.assertEqual(launch[1], "OC_FARM_GOLDEN_DIR=/opt/golden")
        recorded = json.loads(checkbase.check_path(self.results, "opencode_golden_dir").read_text())
        self.assertEqual(recorded["data"], {"value": "/opt/golden", "source": "--oc-golden-dir"})

    def test_no_golden_dir_fails_naming_the_option_and_launches_nothing(self) -> None:
        self.farm.bashrc = "export PATH=/usr/bin\n"

        found = self._run()

        self.assertEqual(self._status(found)["opencode_golden_dir"], checkbase.CHECK_FAILED)
        self.assertIn("give --oc-golden-dir <dir>", self._detail(found, "opencode_golden_dir"))
        self.assertFalse(any(argv[2:4] == ["oc-farm", "launch"] for argv in self.farm.remote_argvs))
        self.assertEqual(self._status(found)["opencode_cleanup"], checkbase.CHECK_SKIPPED)

    def test_a_leftover_network_fails_the_cleanup_and_a_same_prefix_instance_is_kept(self) -> None:
        original = self.farm._remote  # noqa: SLF001

        def keep_the_network(remote: list[str]) -> CommandResult:
            answer = original(remote)
            if remote[:3] == ["oc-farm", "rm", "--purge"]:
                self.farm.networks.append(CONTAINER)
            return answer

        self.farm._remote = keep_the_network  # type: ignore[method-assign]  # noqa: SLF001

        found = self._run()

        self.assertIn(f"the network {CONTAINER} is left", self._detail(found, "opencode_cleanup"))
        self.assertIn(OTHER_CONTAINER, self.farm.containers)
        self.assertNotIn(f"the container {OTHER_CONTAINER} is left", self._detail(found, "opencode_cleanup"))

    def test_a_skill_loaded_from_elsewhere_than_the_clone_fails(self) -> None:
        self.farm.skills = [
            {"id": "repair", "name": "repair", "path": "/home/oc/.config/opencode/skill/repair/SKILL.md"}
        ]

        found = self._run()

        self.assertIn(
            "installed skill repair: loaded from /home/oc/.config/opencode/skill/repair/SKILL.md, not from "
            "/home/oc/src/biz.dfch.SpecMgr/.opencode/skill/",
            self._detail(found, "opencode_harness"),
        )

    def test_an_api_that_never_answers_fails_with_the_bound(self) -> None:
        self.farm.api_down_answers = 10_000

        found = self._run()

        self.assertIn("the OpenCode API did not answer within", self._detail(found, "opencode_step"))
        self.assertEqual(self._status(found)["opencode_cleanup"], checkbase.CHECK_OK)

    def test_the_process_probe_counts_only_servers_in_the_clone(self) -> None:
        self.assertIn("/home/oc/src/biz.dfch.SpecMgr", opencode.PROCESS_PROBE_SCRIPT)
        proc = subprocess.run(  # noqa: S603 -- the probe over this machine's /proc
            [sys.executable, "-I", "-c", opencode.PROCESS_PROBE_SCRIPT], capture_output=True, text=True, check=False
        )

        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), [])  # no process here runs in /home/oc/src/biz.dfch.SpecMgr


class TestParsing(unittest.TestCase):
    def test_the_id_comes_from_the_launched_instance_line_only(self) -> None:
        output = f"using profile 11111111-2222-4333-8444-555555555555\n{LAUNCH_OUTPUT}"

        self.assertEqual(opencode.parse_launched_id(output), INSTANCE_ID)
        self.assertIsNone(opencode.parse_launched_id(f"error: no slot for {INSTANCE_ID}\n"))

    def test_the_golden_export_line_is_parsed_with_shell_quoting(self) -> None:
        self.assertEqual(opencode.parse_golden_export(f'export OC_FARM_GOLDEN_DIR="{GOLDEN_DIR}"'), GOLDEN_DIR)
        self.assertEqual(opencode.parse_golden_export("  export OC_FARM_GOLDEN_DIR=/a/b # note"), "/a/b")
        self.assertIsNone(opencode.parse_golden_export("export OC_FARM_GOLDEN_DIR="))
        self.assertIsNone(opencode.parse_golden_export('export OC_FARM_GOLDEN_DIR="/a'))


class TestPassword(_Case):
    def test_no_argument_vector_carries_a_password_or_a_user_option(self) -> None:
        self._run()

        for argv in self.host.calls:
            self.assertNotIn(FAKE_PASSWORD, " ".join(argv))
        for remote in self.farm.remote_argvs:
            self.assertNotIn("-u", remote)
            self.assertNotIn("--user", remote)

    def test_the_reader_hands_the_password_to_curl_on_stdin_only(self) -> None:
        if shutil.which("sh") is None:
            self.skipTest("no sh")
        secret = self.tmp / "oc-password"
        secret.write_text(FAKE_PASSWORD)
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        argv_log = self.tmp / "curl-argv"
        stdin_log = self.tmp / "curl-stdin"
        fake_curl = bin_dir / "curl"
        fake_curl.write_text(
            f'#!/bin/sh\nprintf "%s\\n" "$@" >> {argv_log}\ncat >> {stdin_log}\nprintf "{{}}\\n@@agent-test-status 200\\n"\n'
        )
        fake_curl.chmod(0o755)
        script = opencode.API_READER_SCRIPT.replace(opencode.OC_PASSWORD_FILE, str(secret))

        proc = subprocess.run(  # noqa: S603 -- fixed argument vector
            ["sh", "-c", script, "sh", "GET", "30", "/api/session"],
            capture_output=True,
            text=True,
            env={**os.environ, "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}"},
            check=False,
        )

        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn(FAKE_PASSWORD, argv_log.read_text())
        self.assertIn(f'user = "{opencode.OC_API_USER}:{FAKE_PASSWORD}"', stdin_log.read_text())
        self.assertIn("30", argv_log.read_text().splitlines())
        self.assertEqual(opencode.parse_api_output(proc.stdout), {"/api/session": (200, "{}")})


class TestSkipAndPipeline(_Case):
    def test_skip_reasons(self) -> None:
        self.assertEqual(
            opencode.skip_reason(dataclasses.replace(self.config, skip_opencode=True)), "--skip-opencode given"
        )
        reason = opencode.skip_reason(dataclasses.replace(self.config, area="dec"))
        assert reason is not None
        self.assertTrue(reason.startswith("not a full run (--area dec)"))
        self.assertIsNone(opencode.skip_reason(dataclasses.replace(self.config, area="harness")))
        self.assertIsNone(opencode.skip_reason(self.config))

    def test_the_skipped_part_is_in_the_report_section_with_its_reason(self) -> None:
        data = report.ReportInput(
            run_id="run",
            config=dataclasses.replace(self.config, skip_opencode=True),
            verdict="pass",
            stages=[report.StageRecord("opencode_check", "skipped", "--skip-opencode given", 0.0)],
        )

        document = report.build_report(data)

        self.assertEqual(document["opencode"], {"status": "skipped", "reason": "--skip-opencode given"})
        self.assertEqual(report.build_run_record(document)["opencode"], document["opencode"])
        self.assertIn("- Status: skipped (--skip-opencode given)", report.render_markdown(document))

    def test_the_stage_keeps_the_section_and_the_checks(self) -> None:
        self.farm.mcp_answers = []  # connected at the first poll: the stage uses the real clock
        self.farm.api_down_answers = 0
        context = pipeline.RunContext(config=self.config, host=self.host, driver=None, run_id="run")  # type: ignore[arg-type]
        context.state[pipeline.STATE_COMMIT_SHA] = FAKE_SHA
        context.state[pipeline.STATE_CHECKS] = [checkbase.CheckOutcome("harness_install", checkbase.CHECK_OK)]
        self.assertEqual(context.results_dir, self.results)

        outcome = pipeline.stage_opencode_check(context)

        self.assertEqual(outcome.status, pipeline.STATUS_OK, outcome.detail)
        self.assertEqual(context.state[pipeline.STATE_OPENCODE]["status"], "ok")  # type: ignore[index]
        names = [item.name for item in context.state[pipeline.STATE_CHECKS]]  # type: ignore[union-attr]
        self.assertIn("opencode_cleanup", names)

    def test_the_stage_runs_after_a_failed_checks_stage_when_the_snapshot_is_verified(self) -> None:
        self.farm.mcp_answers = []
        self.farm.api_down_answers = 0
        context = pipeline.RunContext(config=self.config, host=self.host, driver=None, run_id="run")  # type: ignore[arg-type]
        context.state[pipeline.STATE_COMMIT_SHA] = FAKE_SHA
        context.state[pipeline.STATE_CHECKS] = [
            checkbase.CheckOutcome("steps", checkbase.CHECK_FAILED, "4 disagreements"),
            checkbase.CheckOutcome("harness_install", checkbase.CHECK_OK),
        ]
        failed = pipeline.StageResult("checks", pipeline.StageOutcome(pipeline.STATUS_FAILED, "1 failed"), 0.0)
        context.state[pipeline.STATE_STAGE_RESULTS] = [failed]

        outcome = pipeline.stage_opencode_check(context)

        self.assertEqual(outcome.status, pipeline.STATUS_OK, outcome.detail)
        self.assertTrue(any(argv[:3] == ["oc-farm", "rm", "--purge"] for argv in self.farm.remote_argvs))

    def test_the_stage_is_skipped_without_a_verified_snapshot_after_a_failure_and_after_ctrl_c(self) -> None:
        context = pipeline.RunContext(config=self.config, host=self.host, driver=None, run_id="run")  # type: ignore[arg-type]
        context.state[pipeline.STATE_COMMIT_SHA] = FAKE_SHA
        failed = pipeline.StageResult("seed_call", pipeline.StageOutcome(pipeline.STATUS_FAILED, "error"), 0.0)
        context.state[pipeline.STATE_STAGE_RESULTS] = [failed]

        after_failure = pipeline.stage_opencode_check(context)
        interrupted = pipeline.StageResult(
            "area_calls", pipeline.StageOutcome(pipeline.STATUS_FAILED, "interrupted"), 0.0
        )
        context.state[pipeline.STATE_STAGE_RESULTS] = [interrupted]
        context.state[pipeline.STATE_CHECKS] = [checkbase.CheckOutcome("harness_install", checkbase.CHECK_OK)]
        after_ctrl_c = pipeline.stage_opencode_check(context)

        self.assertEqual(after_failure.status, pipeline.STATUS_SKIPPED)
        self.assertIn("(stage seed_call failed)", after_failure.detail)
        self.assertEqual(
            after_ctrl_c, pipeline.StageOutcome(pipeline.STATUS_SKIPPED, "not run: the run was interrupted")
        )
        self.assertEqual(self.farm.remote_argvs, [])

    def test_the_stage_is_skipped_under_another_area(self) -> None:
        context = pipeline.RunContext(
            config=dataclasses.replace(self.config, area="dec"),
            host=self.host,
            driver=None,
            run_id="run",  # type: ignore[arg-type]
        )

        outcome = pipeline.stage_opencode_check(context)

        self.assertEqual(outcome.status, pipeline.STATUS_SKIPPED)
        self.assertEqual(self.farm.remote_argvs, [])


def tarfile_open(path: Path):  # noqa: ANN201 -- a test helper
    import tarfile

    return tarfile.open(path)
