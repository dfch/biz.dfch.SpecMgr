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

"""`agent_test.host` tests: the wrappers build argument vectors, no shell."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from agent_test import host as host_module
from agent_test.host import RETURNCODE_NOT_RUN, CommandResult, Host


class _RecordingHost(Host):
    def __init__(self) -> None:
        self.calls: list[tuple[list[str], Path | None]] = []

    def run(self, argv: list[str], *, cwd: Path | None = None, timeout: float = 60.0) -> CommandResult:
        self.calls.append((argv, cwd))
        return CommandResult(0, "out")


class TestHostWrappers(unittest.TestCase):
    def test_docker_prefixes_the_program(self) -> None:
        sut = _RecordingHost()

        result = sut.docker(["info"])

        self.assertTrue(result.ok)
        self.assertEqual(sut.calls, [(["docker", "info"], None)])

    def test_git_runs_in_the_repository(self) -> None:
        sut = _RecordingHost()

        sut.git(["status"], cwd=Path("/repo"))

        self.assertEqual(sut.calls, [(["git", "status"], Path("/repo"))])

    def test_ssh_is_non_interactive_and_separates_the_remote_command(self) -> None:
        sut = _RecordingHost()

        sut.ssh("farm", ["true"])

        argv = sut.calls[0][0]
        self.assertEqual(argv[0], "ssh")
        self.assertIn("BatchMode=yes", argv)
        self.assertEqual(argv[-3:], ["farm", "--", "true"])

    def test_ssh_rejects_a_host_that_would_parse_as_an_option(self) -> None:
        sut = _RecordingHost()

        with self.assertRaises(AssertionError):
            sut.ssh("-oProxyCommand=x", ["true"])

        self.assertEqual(sut.calls, [])


class TestHostRun(unittest.TestCase):
    def test_run_returns_the_exit_code_and_output(self) -> None:
        completed = subprocess.CompletedProcess(args=["x"], returncode=3, stdout="o", stderr="e")
        sut = Host()

        with mock.patch.object(host_module.subprocess, "run", return_value=completed) as run:
            result = sut.run(["x", "y"])

        self.assertEqual(result, CommandResult(3, "o", "e"))
        self.assertFalse(result.ok)
        self.assertEqual(run.call_args.args[0], ["x", "y"])
        self.assertNotIn("shell", run.call_args.kwargs)

    def test_run_reports_a_missing_program_as_not_run(self) -> None:
        sut = Host()

        with mock.patch.object(host_module.subprocess, "run", side_effect=FileNotFoundError("x")):
            result = sut.run(["x"])

        self.assertEqual(result.returncode, RETURNCODE_NOT_RUN)

    def test_run_reports_a_timeout_as_not_run(self) -> None:
        sut = Host()

        with mock.patch.object(host_module.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)):
            result = sut.run(["x"])

        self.assertEqual(result.returncode, RETURNCODE_NOT_RUN)


class TestHostStream(unittest.TestCase):
    """`stream` against a real, local child process (the Python interpreter)."""

    def test_stream_hands_over_every_line_and_captures_stderr(self) -> None:
        script = "import sys; print('one'); print('two', flush=True); sys.stderr.write('warn'); sys.exit(3)"
        lines: list[str] = []
        sut = Host()

        result = sut.stream([sys.executable, "-c", script], lines.append)

        self.assertEqual(lines, ["one", "two"])
        self.assertEqual(result, CommandResult(3, "", "warn"))

    def test_stream_reports_a_missing_program_as_not_run(self) -> None:
        sut = Host()

        result = sut.stream(["agent-test-no-such-program"], lambda line: None)

        self.assertEqual(result.returncode, RETURNCODE_NOT_RUN)

    def test_stream_kills_the_process_at_the_timeout(self) -> None:
        script = "import time; print('started', flush=True); time.sleep(60)"
        lines: list[str] = []
        sut = Host()

        result = sut.stream([sys.executable, "-c", script], lines.append, timeout=0.5)

        self.assertEqual(lines, ["started"])
        self.assertEqual(result.returncode, RETURNCODE_NOT_RUN)
        self.assertIn("TimeoutExpired", result.stderr)

    def test_stream_kills_the_process_when_the_callback_raises(self) -> None:
        script = "import time; print('started', flush=True); time.sleep(60)"
        sut = Host()

        def on_line(line: str) -> None:
            raise KeyboardInterrupt

        with mock.patch.object(host_module.subprocess, "Popen", wraps=host_module.subprocess.Popen) as popen:
            with self.assertRaises(KeyboardInterrupt):
                sut.stream([sys.executable, "-c", script], on_line)

        self.assertNotIn("shell", popen.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
