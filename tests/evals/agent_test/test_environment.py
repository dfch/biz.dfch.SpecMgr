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
"""`agent_test.environment` tests: the Docker commands, the token env file, the teardown.

Docker is the `FakeHost`; the token is a fake value in a temporary file.
Nothing here starts a container or touches the network.
"""

from __future__ import annotations

import json
import stat
import tempfile
import re
import unittest
from pathlib import Path
from unittest import mock

from agent_test import environment
from agent_test.config import DEFAULT_CLAUDE_IMAGE, DEFAULT_PLANTUML_IMAGE, EGRESS_PROXY_SCRIPT, RunConfig
from agent_test.host import CommandResult

from .conftest import FakeHost, write_token_file

_RUN_ID = "20260101T000000Z"
_PREFIX = f"specmgr-agent-test-{_RUN_ID}"
_FAKE_TOKEN = "fake-token-value-not-a-secret-0000"


def _value_after(args: list[str], option: str) -> str:
    return args[args.index(option) + 1]


def _values_after(args: list[str], option: str) -> list[str]:
    return [args[index + 1] for index, arg in enumerate(args) if arg == option]


class _EnvironmentCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-environment-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.secret_dir = self.tmp / "secret"
        self.secret_dir.mkdir()
        self.config = RunConfig(
            ref="dev",
            token_file=write_token_file(self.tmp, content=f"{_FAKE_TOKEN}\n"),
            work_root=self.tmp / "work",
            secret_dir=self.secret_dir,
        )
        self.run_dir = self.config.run_dir(_RUN_ID)
        self.run_dir.mkdir(parents=True)
        self.names = environment.resource_names(_RUN_ID)
        self.live = environment.Environment(names=self.names, run_id=_RUN_ID)
        self.host = FakeHost(images={DEFAULT_CLAUDE_IMAGE: "sha256:aaa", DEFAULT_PLANTUML_IMAGE: "sha256:bbb"})

    def _env_files(self) -> list[Path]:
        return sorted(self.secret_dir.iterdir())

    def _assert_no_token(self, text: str) -> None:
        self.assertNotIn(_FAKE_TOKEN, text)


class TestNames(unittest.TestCase):
    def test_every_object_has_the_harness_prefix_and_the_run_id(self) -> None:
        result = environment.resource_names(_RUN_ID)

        self.assertEqual(result.network, f"{_PREFIX}-net")
        self.assertEqual(result.containers, (f"{_PREFIX}-claude", f"{_PREFIX}-plantuml", f"{_PREFIX}-proxy"))

    def test_run_id_with_another_character_is_refused(self) -> None:
        for run_id in ("", "a b", "a/b", "x;rm"):
            with self.subTest(run_id), self.assertRaises(AssertionError):
                environment.resource_names(run_id)


class TestCommandConstruction(_EnvironmentCase):
    def test_network_is_internal(self) -> None:
        result = environment.network_create_args(self.names, _RUN_ID)

        self.assertEqual(result[:3], ["network", "create", "--internal"])
        self.assertEqual(result[-1], f"{_PREFIX}-net")

    def test_proxy_sidecar_starts_on_bridge_from_the_claude_image_with_the_allowlist(self) -> None:
        result = environment.proxy_run_args(self.config, self.names, _RUN_ID)

        self.assertEqual(_value_after(result, "--name"), f"{_PREFIX}-proxy")
        self.assertEqual(_value_after(result, "--network"), "bridge")
        self.assertEqual(_value_after(result, "--cap-drop"), "ALL")
        self.assertEqual(_value_after(result, "--security-opt"), "no-new-privileges")
        self.assertEqual(_value_after(result, "--volume"), f"{EGRESS_PROXY_SCRIPT}:/opt/agent-test/egress_proxy.py:ro")
        image = result.index(DEFAULT_CLAUDE_IMAGE)
        self.assertEqual(
            result[image + 1 :],
            [
                "python3",
                "/opt/agent-test/egress_proxy.py",
                "--allow",
                "api.anthropic.com,pypi.org,files.pythonhosted.org",
                "--port",
                "443",
                "--listen-port",
                "8888",
            ],
        )
        self.assertNotIn("--env-file", result)

    def test_proxy_sidecar_joins_the_internal_network_as_proxy(self) -> None:
        result = environment.proxy_connect_args(self.names)

        self.assertEqual(result, ["network", "connect", "--alias", "proxy", f"{_PREFIX}-net", f"{_PREFIX}-proxy"])

    def test_plantuml_sidecar_is_on_the_internal_network_only(self) -> None:
        result = environment.plantuml_run_args(self.config, self.names, _RUN_ID)

        self.assertEqual(_values_after(result, "--network"), [f"{_PREFIX}-net"])
        self.assertEqual(_value_after(result, "--network-alias"), "plantuml")
        self.assertEqual(_value_after(result, "--memory"), environment.PLANTUML_MEMORY_LIMIT)
        self.assertEqual(_value_after(result, "--pids-limit"), str(environment.PLANTUML_PIDS_LIMIT))
        self.assertEqual(result[-1], DEFAULT_PLANTUML_IMAGE)
        self.assertNotIn("--env-file", result)
        self.assertNotIn("--publish", result)

    def test_claude_container_has_the_hardening_flags_and_the_limits(self) -> None:
        env_file = self.secret_dir / "x.env"

        result = environment.claude_run_args(self.config, self.names, _RUN_ID, self.run_dir, env_file)

        self.assertEqual(_value_after(result, "--user"), "0:0")
        self.assertEqual(_value_after(result, "--cap-drop"), "ALL")
        self.assertEqual(_value_after(result, "--security-opt"), "no-new-privileges")
        self.assertEqual(_value_after(result, "--memory"), "8g")
        self.assertEqual(_value_after(result, "--cpus"), "4")
        self.assertEqual(_value_after(result, "--pids-limit"), "4096")
        self.assertEqual(_values_after(result, "--network"), [f"{_PREFIX}-net"])
        self.assertEqual(_values_after(result, "--volume"), [f"{self.run_dir}:/run-dir"])
        self.assertEqual(result[-3:], [DEFAULT_CLAUDE_IMAGE, "sleep", "infinity"])
        for forbidden in ("--privileged", "--cap-add", "--publish", "--network=host"):
            self.assertNotIn(forbidden, result)

    def test_claude_container_environment(self) -> None:
        env_file = self.secret_dir / "x.env"

        args = environment.claude_run_args(self.config, self.names, _RUN_ID, self.run_dir, env_file)
        result = dict(item.split("=", 1) for item in _values_after(args, "--env"))

        self.assertEqual(result["IS_SANDBOX"], "1")
        self.assertEqual(result["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"], "1")
        self.assertEqual(result["DISABLE_AUTOUPDATER"], "1")
        self.assertEqual(result["UV_PYTHON_DOWNLOADS"], "never")
        self.assertEqual(result["HOME"], "/root")
        self.assertEqual(result["CLAUDE_CONFIG_DIR"], "/root/.claude")
        self.assertEqual(result["HTTPS_PROXY"], "http://proxy:8888")
        self.assertEqual(result["HTTP_PROXY"], "http://proxy:8888")
        self.assertEqual(result["NO_PROXY"], "plantuml,localhost,127.0.0.1")
        self.assertEqual(result["SPECMGR_DOCS_DIR"], "/run-dir/data/docs")
        self.assertEqual(result["SPECMGR_FEAT_DIR"], "/run-dir/data/feat")
        self.assertEqual(result["SPECMGR_PLANTUML_URL"], "http://plantuml:8080")
        self.assertEqual(result["FASTEMBED_CACHE_PATH"], "/opt/fastembed-cache")
        self.assertNotIn("ANTHROPIC_API_KEY", result)
        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", result)

    def test_token_is_passed_by_env_file_path_only(self) -> None:
        env_file = environment.write_token_env_file(_FAKE_TOKEN, self.run_dir, self.secret_dir)

        result = environment.claude_run_args(self.config, self.names, _RUN_ID, self.run_dir, env_file)

        self.assertEqual(_values_after(result, "--env-file"), [str(env_file)])
        self._assert_no_token(" ".join(result))

    def test_build_uses_the_harness_dockerfile_and_the_configured_tag(self) -> None:
        result = environment.build_image_args(self.config)

        self.assertEqual(result[0], "build")
        self.assertEqual(_value_after(result, "--tag"), DEFAULT_CLAUDE_IMAGE)
        dockerfile = Path(_value_after(result, "--file"))
        self.assertEqual(dockerfile.name, "Dockerfile")
        self.assertTrue(dockerfile.is_file())
        self.assertEqual(result[-1], str(dockerfile.parent))

    def test_exec_args(self) -> None:
        result = environment.exec_args(self.names, ["uv", "sync"], workdir="/run-dir/checkout", detach=True)

        self.assertEqual(
            result, ["exec", "--detach", "--workdir", "/run-dir/checkout", f"{_PREFIX}-claude", "uv", "sync"]
        )

    def test_server_command_names_transport_host_and_port(self) -> None:
        result = environment.server_command("streamable-http", 8766)

        self.assertEqual(result[:6], ["uv", "run", "--frozen", "--directory", "/run-dir/checkout", "specmgr"])
        self.assertEqual(result[6:], ["mcp", "--transport", "streamable-http", "--host", "127.0.0.1", "--port", "8766"])


class TestDockerfile(unittest.TestCase):
    def test_dockerfile_holds_no_secret_and_installs_for_all_users(self) -> None:
        text = environment.DOCKERFILE.read_text(encoding="utf-8")
        instructions = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))

        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", instructions)
        self.assertNotIn("ANTHROPIC_API_KEY", instructions)
        self.assertIn("FROM python:3.13", instructions)
        self.assertIn("install -m 0755", instructions)
        self.assertIn("/usr/local/bin/claude", instructions)
        self.assertIn("/opt/fastembed-cache", instructions)
        self.assertIn("BAAI/bge-small-en-v1.5", instructions)

    def test_python_is_pinned_to_the_patch_version_of_the_ci_docs_check(self) -> None:
        text = environment.DOCKERFILE.read_text(encoding="utf-8")
        workflow = (environment.DOCKERFILE.parents[3] / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        pinned = re.search(r"--python (3\.13\.\d+) specmgr docs", workflow)

        self.assertIsNotNone(pinned)
        assert pinned is not None
        self.assertIn(f"\nFROM python:{pinned.group(1)}-slim\n", text)


class TestTokenEnvFile(_EnvironmentCase):
    def test_env_file_has_mode_600_and_one_assignment(self) -> None:
        result = environment.write_token_env_file(_FAKE_TOKEN, self.run_dir, self.secret_dir)

        self.assertEqual(stat.S_IMODE(result.stat().st_mode), 0o600)
        self.assertEqual(result.read_text(encoding="utf-8"), f"CLAUDE_CODE_OAUTH_TOKEN={_FAKE_TOKEN}\n")
        self.assertEqual(result.parent, self.secret_dir.resolve())

    def test_env_file_inside_the_run_directory_is_refused(self) -> None:
        inside = self.run_dir / "secret"
        inside.mkdir()

        with self.assertRaisesRegex(RuntimeError, "inside the run directory") as raised:
            environment.write_token_env_file(_FAKE_TOKEN, self.run_dir, inside)

        self._assert_no_token(str(raised.exception))
        self.assertEqual(list(inside.iterdir()), [])

    def test_default_directory_is_outside_the_run_directory(self) -> None:
        result = environment.default_secret_dir()

        self.assertTrue(result.is_dir())
        self.assertFalse(result.resolve().is_relative_to(self.run_dir.resolve()))

    def test_default_directory_prefers_the_runtime_directory(self) -> None:
        with mock.patch.dict(environment.os.environ, {"XDG_RUNTIME_DIR": str(self.secret_dir)}):
            self.assertEqual(environment.default_secret_dir(), self.secret_dir)
        with mock.patch.dict(environment.os.environ, {"XDG_RUNTIME_DIR": str(self.tmp / "missing")}):
            self.assertEqual(environment.default_secret_dir(), Path(tempfile.gettempdir()))

    def test_read_token_strips_the_line_ending(self) -> None:
        self.assertEqual(environment.read_token(self.config.token_file), _FAKE_TOKEN)

    def test_token_file_with_white_space_inside_is_refused_without_its_content(self) -> None:
        for content in ("", "\n", f"{_FAKE_TOKEN}\nSECOND=line\n", f"{_FAKE_TOKEN} x"):
            token_file = write_token_file(self.tmp, content=content)
            with self.subTest(content), self.assertRaises(RuntimeError) as raised:
                environment.read_token(token_file)
            self._assert_no_token(str(raised.exception))

    def test_env_file_exists_during_docker_run_and_is_deleted_after_the_start(self) -> None:
        seen: list[tuple[int, str]] = []

        def observe(argv: list[str]) -> None:
            if argv[:2] == ["docker", "run"] and "--env-file" in argv:
                path = Path(_value_after(argv, "--env-file"))
                seen.append((stat.S_IMODE(path.stat().st_mode), path.read_text(encoding="utf-8")))

        self.host.observe = observe

        environment.start_claude_container(self.host, self.config, self.live, self.run_dir)

        self.assertEqual(seen, [(0o600, f"CLAUDE_CODE_OAUTH_TOKEN={_FAKE_TOKEN}\n")])
        self.assertEqual(self._env_files(), [])
        self.assertIsNone(self.live.env_file)

    def test_env_file_is_deleted_when_docker_run_fails_and_the_message_has_no_token(self) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "run"]:
                return CommandResult(125, stderr=f"docker: invalid env file: {_FAKE_TOKEN} is bad")
            return None

        self.host.override = override

        with self.assertRaises(RuntimeError) as raised:
            environment.start_claude_container(self.host, self.config, self.live, self.run_dir)

        self.assertEqual(self._env_files(), [])
        self.assertIsNone(self.live.env_file)
        self._assert_no_token(str(raised.exception))
        self.assertIn("<redacted>", str(raised.exception))
        self.assertTrue(self.live.started)

    def test_env_file_is_deleted_when_docker_run_raises(self) -> None:
        def observe(argv: list[str]) -> None:
            if argv[:2] == ["docker", "run"]:
                raise KeyboardInterrupt

        self.host.observe = observe

        with self.assertRaises(KeyboardInterrupt):
            environment.start_claude_container(self.host, self.config, self.live, self.run_dir)

        self.assertEqual(self._env_files(), [])

    def test_no_recorded_command_holds_the_token(self) -> None:
        environment.start_environment(self.host, self.config, self.live, self.run_dir)

        self._assert_no_token(json.dumps(self.host.calls))


class TestMcpConfigs(_EnvironmentCase):
    def test_three_configs_with_one_server_entry_each(self) -> None:
        result = environment.write_mcp_configs(self.run_dir)

        self.assertEqual(sorted(result), ["specmgr", "specmgr-http", "specmgr-sse"])
        for entry, path in result.items():
            with self.subTest(entry):
                document = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(list(document), ["mcpServers"])
                self.assertEqual(list(document["mcpServers"]), [entry])
                self.assertEqual(path.parent, self.run_dir)

    def test_stdio_entry_starts_the_server_from_the_checkout(self) -> None:
        result = environment.mcp_config_documents()["specmgr"]["mcpServers"]

        self.assertEqual(
            result,
            {
                "specmgr": {
                    "command": "uv",
                    "args": ["run", "--frozen", "--directory", "/run-dir/checkout", "specmgr", "mcp"],
                }
            },
        )

    def test_network_entries(self) -> None:
        documents = environment.mcp_config_documents()

        self.assertEqual(
            documents["specmgr-sse"]["mcpServers"], {"specmgr-sse": {"type": "sse", "url": "http://127.0.0.1:8765/sse"}}
        )
        self.assertEqual(
            documents["specmgr-http"]["mcpServers"],
            {"specmgr-http": {"type": "http", "url": "http://127.0.0.1:8766/mcp"}},
        )

    def test_stdio_config_has_the_name_the_pipeline_defaults_to(self) -> None:
        result = environment.mcp_config_path(self.run_dir, "specmgr")

        self.assertEqual(result, self.run_dir / "mcp-specmgr.json")


class TestStartEnvironment(_EnvironmentCase):
    def test_steps_run_in_the_run_order(self) -> None:
        environment.start_environment(self.host, self.config, self.live, self.run_dir)

        docker = [call[1:] for call in self.host.commands("docker")]
        summary: list[str] = []
        for args in docker:
            if args[0] == "exec":
                command = args[args.index(self.names.claude) + 1 :]
                summary.append("exec " + " ".join(command[:3] if command[0] == "uv" else command[:1]))
            elif args[0] == "network":
                summary.append(" ".join(args[:2]))
            else:
                summary.append(f"{args[0]} {_value_after(args, '--name')}")
        self.assertEqual(
            summary,
            [
                "network create",
                f"run {_PREFIX}-proxy",
                "network connect",
                f"run {_PREFIX}-plantuml",
                f"run {_PREFIX}-claude",
                "exec python3",
                "exec uv sync --frozen",
                "exec uv sync --frozen",
                "exec uv run --frozen",
                "exec sh",
                "exec python3",
                "exec sh",
                "exec python3",
            ],
        )

    def test_uv_sync_runs_in_both_checkouts_with_all_extras(self) -> None:
        environment.start_environment(self.host, self.config, self.live, self.run_dir)

        syncs = [
            call for call in self.host.docker_calls("exec") if call[-4:] == ["uv", "sync", "--frozen", "--all-extras"]
        ]

        self.assertEqual(
            [_value_after(call, "--workdir") for call in syncs], ["/run-dir/checkout", "/run-dir/cli-checkout"]
        )

    def test_both_network_servers_are_started_detached_on_loopback(self) -> None:
        environment.start_environment(self.host, self.config, self.live, self.run_dir)

        servers = [call for call in self.host.docker_calls("exec") if "--detach" in call]

        self.assertEqual(len(servers), 2)
        self.assertEqual(_value_after(servers[0], "--transport"), "sse")
        self.assertEqual(_value_after(servers[0], "--port"), "8765")
        self.assertEqual(_value_after(servers[1], "--transport"), "streamable-http")
        self.assertEqual(_value_after(servers[1], "--port"), "8766")
        for call in servers:
            self.assertEqual(_value_after(call, "--host"), "127.0.0.1")

    def test_state_is_filled(self) -> None:
        environment.start_environment(self.host, self.config, self.live, self.run_dir)

        self.assertTrue(self.live.started)
        self.assertEqual(len(self.live.variables), len(self.host.registry))
        self.assertEqual(sorted(self.live.mcp_configs), ["specmgr", "specmgr-http", "specmgr-sse"])
        self.assertTrue((self.run_dir / "mcp-specmgr.json").is_file())

    def test_unknown_registry_variable_fails_before_the_servers_start(self) -> None:
        self.host.registry.append({"name": "SPECMGR_BRAND_NEW", "default": None, "is_set": False, "value": None})

        with self.assertRaisesRegex(RuntimeError, "SPECMGR_BRAND_NEW is registered by the checkout but has no rule"):
            environment.start_environment(self.host, self.config, self.live, self.run_dir)

        self.assertEqual([call for call in self.host.docker_calls("exec") if "--detach" in call], [])
        self.assertEqual(self.live.mcp_configs, {})
        self.assertEqual([state.problem is not None for state in self.live.variables].count(True), 1)

    def test_registry_read_imports_run_in_the_server_checkout(self) -> None:
        environment.start_environment(self.host, self.config, self.live, self.run_dir)

        reads = [call for call in self.host.docker_calls("exec") if environment.envrules.REGISTRY_DUMP_SCRIPT in call]

        self.assertEqual(len(reads), 1)
        self.assertEqual(_value_after(reads[0], "--workdir"), "/run-dir/checkout")

    def test_failed_step_names_the_step_and_stops(self) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[:3] == ["docker", "exec", "--workdir"] and "sync" in argv:
                return CommandResult(2, stderr="error: no route to pypi.org")
            return None

        self.host.override = override

        with self.assertRaisesRegex(RuntimeError, r"uv sync --frozen --all-extras in /run-dir/checkout failed .*pypi"):
            environment.start_environment(self.host, self.config, self.live, self.run_dir)

        self.assertEqual(self.live.mcp_configs, {})

    def test_server_that_does_not_open_its_port_reports_its_log(self) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "exec"] and "8765" in argv and "python3" in argv:
                return CommandResult(1)
            if argv[:2] == ["docker", "exec"] and "tail" in argv:
                return CommandResult(0, "Traceback: address already in use\n")
            return None

        self.host.override = override

        with self.assertRaisesRegex(RuntimeError, "the sse server did not open port 8765: Traceback"):
            environment.start_environment(self.host, self.config, self.live, self.run_dir)


class TestBuildImage(_EnvironmentCase):
    def test_build_returns_the_image_id(self) -> None:
        result = environment.build_image(self.host, self.config)

        self.assertEqual(result, "sha256:built")
        self.assertEqual(len(self.host.docker_calls("build")), 1)

    def test_failed_build_raises(self) -> None:
        self.host.override = lambda argv: CommandResult(1, stderr="step 4 failed") if argv[1] == "build" else None

        with self.assertRaisesRegex(RuntimeError, "docker build of specmgr-agent-test:local failed .*step 4 failed"):
            environment.build_image(self.host, self.config)


class TestTeardown(_EnvironmentCase):
    def test_removes_the_three_containers_then_the_network(self) -> None:
        result = environment.teardown(self.host, self.live)

        self.assertEqual(result, [])
        self.assertEqual(
            [call[-1] for call in self.host.docker_calls("rm")],
            [f"{_PREFIX}-claude", f"{_PREFIX}-plantuml", f"{_PREFIX}-proxy"],
        )
        self.assertEqual(self.host.docker_calls("network", "rm"), [["network", "rm", f"{_PREFIX}-net"]])

    def test_only_objects_of_this_run_are_named(self) -> None:
        environment.teardown(self.host, self.live)

        for call in self.host.commands("docker"):
            targets = [
                arg
                for arg in call[2:]
                if not arg.startswith("-") and arg not in ("rm", "ls", "{{.Names}}", "{{.Name}}")
            ]
            for target in targets:
                with self.subTest(call=call):
                    self.assertIn(_PREFIX, target)

    def test_missing_objects_count_as_removed(self) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "rm"]:
                return CommandResult(1, stderr=f"Error response from daemon: No such container: {argv[-1]}")
            if argv[:3] == ["docker", "network", "rm"]:
                return CommandResult(1, stderr=f"Error response from daemon: network {argv[-1]} not found")
            return None

        self.host.override = override

        self.assertEqual(environment.teardown(self.host, self.live), [])

    def test_every_removal_is_tried_and_every_failure_is_reported(self) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "rm"] and argv[-1].endswith("-claude"):
                return CommandResult(1, stderr="permission denied")
            return None

        self.host.override = override
        self.host.present = [f"{_PREFIX}-claude"]

        result = environment.teardown(self.host, self.live)

        self.assertEqual(len(self.host.docker_calls("rm")), 3)
        self.assertEqual(len(self.host.docker_calls("network", "rm")), 1)
        self.assertEqual(len(result), 2)
        self.assertIn("removing the container", result[0])
        self.assertIn(f"still present after the teardown: {_PREFIX}-claude", result[1])

    def test_leftover_env_file_is_deleted(self) -> None:
        self.live.env_file = environment.write_token_env_file(_FAKE_TOKEN, self.run_dir, self.secret_dir)

        result = environment.teardown(self.host, self.live)

        self.assertEqual(result, [])
        self.assertEqual(self._env_files(), [])
        self.assertIsNone(self.live.env_file)

    def test_teardown_after_a_failed_start_removes_what_was_started(self) -> None:
        def override(argv: list[str]) -> CommandResult | None:
            if argv[:2] == ["docker", "run"] and f"{_PREFIX}-plantuml" in argv:
                return CommandResult(125, stderr="no such image")
            return None

        self.host.override = override
        with self.assertRaises(RuntimeError):
            environment.start_environment(self.host, self.config, self.live, self.run_dir)
        self.host.override = None

        result = environment.teardown(self.host, self.live)

        self.assertEqual(result, [])
        self.assertEqual(len(self.host.docker_calls("rm")), 3)
        self.assertEqual(self._env_files(), [])


if __name__ == "__main__":
    unittest.main()
