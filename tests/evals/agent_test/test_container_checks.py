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

"""`agent_test.container_checks` tests (Task 240.110).

The ACC-008 negative cases with a mocked `docker inspect` (the token on
the command line, a missing `CapDrop`, an API key), the egress probe, the
host-repository snapshot of ACC-006 and the token scan of ACC-009. No
Docker: `docker` is answered by the `FakeHost`; the token is a fake one.
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from agent_test import checkbase, container_checks
from agent_test.config import RunConfig
from agent_test.host import CommandResult

from .conftest import FakeHost, write_token_file

_TOKEN = "sk-ant-oat01-fake-token-for-the-tests"
_NETWORK = "specmgr-agent-test-x-net"
_CONTAINER = "specmgr-agent-test-x-claude"
_SIDECARS = ("specmgr-agent-test-x-proxy", "specmgr-agent-test-x-plantuml")
_IMAGE = "sha256:" + "a" * 64


def _container(run_dir: Path) -> dict[str, object]:
    """Return a `docker inspect` document of a correctly hardened Claude Code container."""
    return {
        "Image": _IMAGE,
        "Path": "sleep",
        "Args": ["infinity"],
        "Config": {
            "User": "0:0",
            "Env": ["HOME=/root", f"CLAUDE_CODE_OAUTH_TOKEN={_TOKEN}", "GPG_KEY=ABC", "IS_SANDBOX=1"],
            "Cmd": ["sleep", "infinity"],
            "Entrypoint": None,
            "Labels": {"specmgr-agent-test.run": "x"},
        },
        "HostConfig": {
            "CapDrop": ["ALL"],
            "CapAdd": None,
            "SecurityOpt": ["no-new-privileges"],
            "Privileged": False,
            "Memory": 8 * 1024**3,
            "NanoCpus": 4_000_000_000,
            "PidsLimit": 4096,
            "Binds": [f"{run_dir}:/run-dir"],
        },
        "Mounts": [{"Type": "bind", "Source": str(run_dir), "Destination": "/run-dir", "RW": True}],
        "NetworkSettings": {"Networks": {_NETWORK: {}}},
    }


def _sidecar() -> dict[str, object]:
    return {
        "Config": {"Env": ["PATH=/usr/bin"], "Cmd": ["python3"]},
        "HostConfig": {"CapDrop": ["ALL"], "SecurityOpt": ["no-new-privileges"], "Privileged": False},
    }


def _image() -> dict[str, object]:
    return {"Id": _IMAGE, "Config": {"Env": ["PATH=/usr/bin", "GPG_KEY=ABC"], "Cmd": ["bash"]}}


class _Case(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-isolation-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.run_dir = self.tmp / "work" / "run"
        self.run_dir.mkdir(parents=True)
        (self.tmp / "results").mkdir()
        self.token_file = write_token_file(self.tmp, content=f"{_TOKEN}\n")
        self.config = RunConfig(ref="dev", token_file=self.token_file, work_root=self.tmp / "work")
        self.expected = container_checks.expected_hardening(self.config, self.run_dir, _NETWORK)

    def _analyze(
        self,
        container: dict[str, object],
        *,
        image: dict[str, object] | None = None,
        history: list[str] | None = None,
        sidecars: dict[str, dict[str, object]] | None = None,
        live: list[str] | None = None,
    ) -> tuple[list[str], dict[str, object]]:
        result = container_checks.analyze_inspect(
            container,
            image if image is not None else _image(),
            history if history is not None else ["/bin/sh -c pip install uv"],
            sidecars if sidecars is not None else {name: _sidecar() for name in _SIDECARS},
            live if live is not None else ["HOME", "CLAUDE_CODE_OAUTH_TOKEN"],
            _TOKEN,
            self.expected,
        )
        problems, data = result
        self.assertNotIn(_TOKEN, json.dumps([problems, data]), "a result must never hold the token")
        return result


class TestAnalyzeInspect(_Case):
    def test_a_correctly_hardened_container_has_no_problem(self) -> None:
        problems, data = self._analyze(_container(self.run_dir))

        self.assertEqual(problems, [])
        self.assertTrue(data["token_in_env"])
        self.assertTrue(data["api_key_absent"])
        self.assertEqual(data["mounts"], [{"destination": "/run-dir", "source": "<run>", "rw": True}])
        self.assertIn("GPG_KEY", data["env_names"])

    def test_the_token_on_the_command_line_fails_and_names_the_field(self) -> None:
        container = _container(self.run_dir)
        container["Args"] = ["-c", f"claude --token {_TOKEN}"]

        problems, data = self._analyze(container)

        self.assertEqual(problems, ["token: the token is outside the environment, in Args[1]"])
        self.assertEqual(data["token_elsewhere"], ["Args[1]"])

    def test_the_token_in_the_entrypoint_a_label_or_the_image_fails(self) -> None:
        container = _container(self.run_dir)
        container["Config"]["Entrypoint"] = [f"--token={_TOKEN}"]  # type: ignore[index]
        image = _image()
        image["Config"]["Env"].append(f"CLAUDE_CODE_OAUTH_TOKEN={_TOKEN}")  # type: ignore[index,union-attr]

        problems, _data = self._analyze(container, image=image, history=[f"RUN echo {_TOKEN}"])

        self.assertIn("token: the token is outside the environment, in Config.Entrypoint[0]", problems)
        self.assertIn("token: the token is in the image config, in Config.Env[2]", problems)
        self.assertIn("token: the token is in the image history, in 1 layers", problems)
        self.assertIn("token: the image's Env defines CLAUDE_CODE_OAUTH_TOKEN", problems)

    def test_a_token_missing_from_the_environment_fails(self) -> None:
        container = _container(self.run_dir)
        container["Config"]["Env"] = ["HOME=/root"]  # type: ignore[index]

        problems, _data = self._analyze(container)

        self.assertEqual(problems, ["token: CLAUDE_CODE_OAUTH_TOKEN with the token is in Config.Env 0 times, not once"])

    def test_a_missing_cap_drop_fails(self) -> None:
        container = _container(self.run_dir)
        container["HostConfig"]["CapDrop"] = None  # type: ignore[index]

        problems, _data = self._analyze(container)

        self.assertEqual(problems, ["container: CapDrop is [], not [ALL]"])

    def test_an_api_key_in_the_container_or_its_live_environment_fails(self) -> None:
        container = _container(self.run_dir)
        container["Config"]["Env"].append("ANTHROPIC_API_KEY=sk-ant-api-fake")  # type: ignore[index,union-attr]

        problems, data = self._analyze(container, live=["HOME", "ANTHROPIC_API_KEY"])

        self.assertEqual(
            problems,
            [
                "api key: ANTHROPIC_API_KEY is set in Config.Env",
                "api key: ANTHROPIC_API_KEY is set in the live environment",
            ],
        )
        self.assertFalse(data["api_key_absent"])

    def test_no_new_privileges_privileged_and_cap_add_are_checked(self) -> None:
        container = _container(self.run_dir)
        host = container["HostConfig"]
        host["SecurityOpt"] = []  # type: ignore[index]
        host["Privileged"] = True  # type: ignore[index]
        host["CapAdd"] = ["NET_ADMIN"]  # type: ignore[index]

        problems, _data = self._analyze(container)

        self.assertEqual(
            problems,
            [
                "container: CapAdd is ['NET_ADMIN']",
                "container: SecurityOpt [] has no no-new-privileges",
                "container: Privileged is True",
            ],
        )

    def test_other_limits_a_second_mount_and_another_network_fail(self) -> None:
        container = _container(self.run_dir)
        container["HostConfig"]["Memory"] = 0  # type: ignore[index]
        container["HostConfig"]["PidsLimit"] = None  # type: ignore[index]
        container["Mounts"].append({"Source": "/home", "Destination": "/home", "RW": True})  # type: ignore[union-attr]
        container["NetworkSettings"]["Networks"]["bridge"] = {}  # type: ignore[index]

        problems, _data = self._analyze(container)

        self.assertEqual(
            problems,
            [
                f"limits: HostConfig.Memory is 0, not {8 * 1024**3}",
                "limits: HostConfig.PidsLimit is None, not 4096",
                "mounts: 2 mounts, not the run directory only",
                f"network: the container is on ['bridge', '{_NETWORK}'], not only on {_NETWORK}",
            ],
        )

    def test_a_sidecar_with_the_token_or_without_hardening_fails(self) -> None:
        bad = _sidecar()
        bad["Config"]["Env"].append(f"T={_TOKEN}")  # type: ignore[index,union-attr]
        bad["HostConfig"]["CapDrop"] = []  # type: ignore[index]

        problems, _data = self._analyze(_container(self.run_dir), sidecars={"proxy": bad})

        self.assertEqual(
            problems,
            ["token: the token is in the sidecar proxy, in Config.Env[1]", "sidecar proxy: CapDrop is [], not [ALL]"],
        )

    def test_memory_bytes_reads_the_docker_suffixes(self) -> None:
        self.assertEqual(container_checks.memory_bytes("8g"), 8 * 1024**3)
        self.assertEqual(container_checks.memory_bytes("512m"), 512 * 1024**2)
        self.assertEqual(container_checks.memory_bytes("1024"), 1024)


class TestCheckContainerInspect(_Case):
    """The check end to end with a mocked `docker inspect` (ACC-008)."""

    def _context(self, container: dict[str, object], live_env: str = "HOME=/root\n") -> checkbase.CheckContext:
        host = FakeHost()
        documents = {_CONTAINER: container, **{name: _sidecar() for name in _SIDECARS}}

        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "inspect"]:
                return CommandResult(0, json.dumps([documents[argv[-1]]]))
            if argv[:3] == ["docker", "image", "inspect"]:
                return CommandResult(0, json.dumps([_image()]))
            if argv[:2] == ["docker", "history"]:
                return CommandResult(0, "/bin/sh -c pip install uv\n")
            if argv[:2] == ["docker", "exec"] and argv[-1] == "printenv":
                return CommandResult(0, live_env)
            return None

        host.override = override
        return checkbase.CheckContext(
            host=host,
            config=self.config,
            run_id="run",
            run_dir=self.run_dir,
            results_dir=self.tmp / "results",
            container=_CONTAINER,
            environment_ready=True,
            sidecars=_SIDECARS,
            network=_NETWORK,
        )

    def _run(self, context: checkbase.CheckContext) -> checkbase.CheckOutcome:
        check = checkbase.Check("container_inspect", container_checks.check_container_inspect, needs_environment=True)
        result = checkbase.run_check(check, context)
        written = (self.tmp / "results" / "checks" / "container_inspect.json").read_text(encoding="utf-8")
        self.assertNotIn(_TOKEN, written)
        return result

    def test_a_hardened_container_passes(self) -> None:
        result = self._run(self._context(_container(self.run_dir)))

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)

    def test_the_token_in_the_command_line_fails_and_names_the_check(self) -> None:
        container = _container(self.run_dir)
        container["Config"]["Cmd"] = ["claude", "--token", _TOKEN]  # type: ignore[index]

        result = self._run(self._context(container))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertEqual(result.name, "container_inspect")
        self.assertIn("token: the token is outside the environment, in Config.Cmd[2]", result.detail)
        self.assertEqual(result.data["cmd"], "<contains the token>")

    def test_a_missing_cap_drop_fails_and_names_the_check(self) -> None:
        container = _container(self.run_dir)
        del container["HostConfig"]["CapDrop"]  # type: ignore[union-attr]

        result = self._run(self._context(container))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("container: CapDrop is [], not [ALL]", result.detail)

    def test_an_api_key_in_the_live_environment_fails_and_names_the_check(self) -> None:
        result = self._run(self._context(_container(self.run_dir), live_env="HOME=/root\nANTHROPIC_API_KEY=x\n"))

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("api key: ANTHROPIC_API_KEY is set in the live environment", result.detail)

    def test_a_failed_inspect_fails_the_check_without_output(self) -> None:
        context = self._context(_container(self.run_dir))
        context.host.override = lambda argv: CommandResult(1, f"secret {_TOKEN}", "no such container")

        result = self._run(context)

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("gave no document (exit code 1)", result.detail)


class TestEgress(_Case):
    _GOOD = {
        "allowed_via_proxy": "HTTP/1.1 200 Connection established",
        "denied_via_proxy": "HTTP/1.1 403 Forbidden",
        "direct_address": "error: OSError: [Errno 101] Network is unreachable",
        "direct_host": "error: gaierror: [Errno -3] Temporary failure in name resolution",
    }

    def test_the_allowlist_works_and_the_other_ways_fail(self) -> None:
        self.assertEqual(container_checks.judge_egress(self._GOOD, "api.anthropic.com"), [])

    def test_a_reachable_other_host_or_a_direct_connection_fails(self) -> None:
        answer = dict(self._GOOD, denied_via_proxy="HTTP/1.1 200 Connection established", direct_address="connected")

        result = container_checks.judge_egress(answer, "api.anthropic.com")

        self.assertEqual(
            result,
            [
                "the host example.com outside the allowlist was reachable through the proxy",
                "a direct connection to 1.1.1.1 worked: connected",
            ],
        )

    def test_a_blocked_allowlisted_host_fails(self) -> None:
        answer = dict(self._GOOD, allowed_via_proxy="HTTP/1.1 502 Bad Gateway")

        result = container_checks.judge_egress(answer, "api.anthropic.com")

        self.assertEqual(
            result, ["the allowlisted host api.anthropic.com did not work through the proxy: HTTP/1.1 502 Bad Gateway"]
        )

    def test_the_check_runs_the_probe_in_the_container(self) -> None:
        host = FakeHost()
        host.override = lambda argv: CommandResult(0, json.dumps(self._GOOD) + "\n") if "python3" in argv else None
        context = checkbase.CheckContext(
            host=host,
            config=self.config,
            run_id="run",
            run_dir=self.run_dir,
            results_dir=self.tmp / "results",
            container=_CONTAINER,
            environment_ready=True,
        )

        result = container_checks.check_egress(context)

        self.assertEqual(result.status, checkbase.CHECK_OK, result.detail)
        probe = host.docker_calls("exec")[0]
        self.assertEqual(probe[:4], ["exec", _CONTAINER, "python3", "-c"])
        self.assertEqual(probe[5:], ["proxy", "8888", "api.anthropic.com", "example.com", "1.1.1.1", "443"])


class TestHostRepository(_Case):
    def setUp(self) -> None:
        super().setUp()
        self.repo = self.tmp / "repo"
        for relative in ("docs/req/a.md", ".specmgr/feat/x/README.md", "src/code.py"):
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("v1\n", encoding="utf-8")
        self.baseline = container_checks.HostRepositoryBaseline(
            self.repo, container_checks.snapshot_host_repository(self.repo)
        )

    def test_an_unchanged_repository_passes_and_files_outside_docs_and_specmgr_do_not_count(self) -> None:
        (self.repo / "src" / "code.py").write_text("v2\n", encoding="utf-8")

        result = container_checks.check_host_repository(self.baseline)

        self.assertEqual(result.status, checkbase.CHECK_OK)
        self.assertEqual(sorted(self.baseline.files), [".specmgr/feat/x/README.md", "docs/req/a.md"])

    def test_a_changed_an_added_and_a_removed_file_fail(self) -> None:
        (self.repo / "docs" / "req" / "a.md").write_text("v2\n", encoding="utf-8")
        (self.repo / ".specmgr" / "feat" / "x" / "README.md").unlink()
        (self.repo / "docs" / "new.md").write_text("new\n", encoding="utf-8")

        result = container_checks.check_host_repository(self.baseline)

        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertEqual(result.data["changed"], ["docs/req/a.md"])
        self.assertEqual(result.data["added"], ["docs/new.md"])
        self.assertEqual(result.data["removed"], [".specmgr/feat/x/README.md"])


class TestTokenScan(_Case):
    def test_a_token_in_a_results_file_is_found_by_name_and_count_only(self) -> None:
        results = self.tmp / "results"
        (results / "transcripts").mkdir()
        (results / "transcripts" / "seed.ndjson").write_text(f'{{"x": "{_TOKEN}"}}\n{_TOKEN}\n', encoding="utf-8")
        (results / "report.md").write_text("# fine\n", encoding="utf-8")
        record = self.tmp / "2026-01-01-abc.json"
        record.write_text("{}\n", encoding="utf-8")

        scan = container_checks.scan_for_token(self.token_file, {"results": results, record.name: record})
        result = container_checks.token_scan_outcome(scan)

        self.assertEqual(scan.scanned, 3)
        self.assertEqual(scan.found, {"results/transcripts/seed.ndjson": 2})
        self.assertEqual(result.status, checkbase.CHECK_FAILED)
        self.assertIn("results/transcripts/seed.ndjson", result.detail)
        self.assertNotIn(_TOKEN, json.dumps(result.to_json()))

    def test_a_token_in_the_run_record_is_found(self) -> None:
        record = self.tmp / "2026-01-01-abc.json"
        record.write_text(json.dumps({"leak": _TOKEN}), encoding="utf-8")

        scan = container_checks.scan_for_token(self.token_file, {"results": self.tmp / "results", record.name: record})

        self.assertEqual(scan.found, {record.name: 1})

    def test_clean_files_pass(self) -> None:
        (self.tmp / "results" / "report.json").write_text("{}\n", encoding="utf-8")

        result = container_checks.token_scan_outcome(
            container_checks.scan_for_token(self.token_file, {"results": self.tmp / "results"})
        )

        self.assertEqual(result.status, checkbase.CHECK_OK)
        self.assertEqual(result.detail, "the token is in none of the 1 files")

    def test_the_secret_paths_helper_returns_paths_never_values(self) -> None:
        document = copy.deepcopy({"a": [{"b": f"x{_TOKEN}y"}], _TOKEN: 1})

        result = container_checks.secret_paths(document, _TOKEN)

        self.assertEqual(result, ["a[0].b", "<key>"])


if __name__ == "__main__":
    unittest.main()
