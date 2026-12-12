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

"""The thin wrappers around the host tools (Docker, ssh, git).

Every external process the harness starts on the host goes through one
`Host` object, so a unit test replaces the whole boundary with a fake
that subclasses `Host` and overrides `run` (no test needs Docker, ssh or
the network). The wrappers only build an argument vector; they never use
a shell.

`run` captures the whole output of a short command; `stream` hands the
standard output of a long one (an agent call) to a callback line by line
while it runs, and has no timeout unless one is given.
"""

from __future__ import annotations

import subprocess
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

#: The return code reported when the process could not be started or timed out.
RETURNCODE_NOT_RUN: int = -1

#: The default timeout of one host command in seconds.
DEFAULT_TIMEOUT_S: float = 60.0

#: The connect timeout of the ssh reachability probe in seconds.
SSH_CONNECT_TIMEOUT_S: int = 10


@dataclass(frozen=True)
class CommandResult:
    """The outcome of one host command.

    Attributes:
        returncode: The exit code, or `RETURNCODE_NOT_RUN` when the process
            could not be started or timed out.
        stdout: The captured standard output.
        stderr: The captured standard error (or the start failure text).
    """

    returncode: int
    stdout: str = ""
    stderr: str = ""

    @property
    def ok(self) -> bool:
        """Return True iff the command ran and exited with 0."""
        result = self.returncode == 0
        return result


class Host:
    """The host tools the harness uses, as replaceable methods."""

    def run(self, argv: list[str], *, cwd: Path | None = None, timeout: float = DEFAULT_TIMEOUT_S) -> CommandResult:
        """Run one command without a shell and capture its output.

        Args:
            argv: The argument vector.
            cwd: The working directory, or None for the current one.
            timeout: The timeout in seconds.

        Returns:
            The command result; a start failure or a timeout is a result
            with `RETURNCODE_NOT_RUN`, never an exception.
        """
        assert isinstance(argv, list) and argv, argv
        assert all(isinstance(arg, str) for arg in argv), argv
        assert 0 < timeout, timeout
        try:
            proc = subprocess.run(  # noqa: S603 -- argument vector, no shell
                argv, cwd=cwd, capture_output=True, text=True, timeout=timeout
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            result = CommandResult(returncode=RETURNCODE_NOT_RUN, stderr=f"{type(exc).__name__}: {argv[0]}")
            return result
        result = CommandResult(returncode=proc.returncode, stdout=proc.stdout or "", stderr=proc.stderr or "")
        return result

    def stream(
        self,
        argv: list[str],
        on_line: Callable[[str], None],
        *,
        cwd: Path | None = None,
        timeout: float | None = None,
    ) -> CommandResult:
        """Run one command without a shell and hand over its output line by line.

        Args:
            argv: The argument vector.
            on_line: Called with every line of standard output (without
                its line ending) as soon as it is read.
            cwd: The working directory, or None for the current one.
            timeout: The timeout in seconds, or None for no limit.

        Returns:
            The command result with an empty `stdout` (the lines went to
            `on_line`) and the captured standard error; a start failure or
            a timeout is a result with `RETURNCODE_NOT_RUN`.
        """
        assert isinstance(argv, list) and argv, argv
        assert all(isinstance(arg, str) for arg in argv), argv
        assert callable(on_line)
        assert timeout is None or 0 < timeout, timeout
        with tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as stderr_file:
            try:
                proc = subprocess.Popen(  # noqa: S603 -- argument vector, no shell
                    argv,
                    cwd=cwd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=stderr_file,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
            except OSError as exc:
                result = CommandResult(returncode=RETURNCODE_NOT_RUN, stderr=f"{type(exc).__name__}: {argv[0]}")
                return result
            expired = threading.Event()

            def expire() -> None:
                expired.set()
                proc.kill()

            timer = threading.Timer(timeout, expire) if timeout is not None else None
            if timer is not None:
                timer.start()
            try:
                assert proc.stdout is not None
                for line in proc.stdout:
                    on_line(line.rstrip("\r\n"))
                returncode = proc.wait()
            except BaseException:
                proc.kill()
                proc.wait()
                raise
            finally:
                if timer is not None:
                    timer.cancel()
            stderr_file.seek(0)
            stderr = stderr_file.read()
        if expired.is_set():
            result = CommandResult(returncode=RETURNCODE_NOT_RUN, stderr=f"TimeoutExpired: {argv[0]}")
            return result
        result = CommandResult(returncode=returncode, stderr=stderr)
        return result

    def docker(self, args: list[str], *, timeout: float = DEFAULT_TIMEOUT_S) -> CommandResult:
        """Run `docker <args>` on the host.

        Args:
            args: The arguments after `docker`.
            timeout: The timeout in seconds.

        Returns:
            The command result.
        """
        assert isinstance(args, list) and args, args
        result = self.run(["docker", *args], timeout=timeout)
        return result

    def git(self, args: list[str], *, cwd: Path, timeout: float = DEFAULT_TIMEOUT_S) -> CommandResult:
        """Run `git <args>` in a repository on the host.

        Args:
            args: The arguments after `git`.
            cwd: The repository directory.
            timeout: The timeout in seconds.

        Returns:
            The command result.
        """
        assert isinstance(args, list) and args, args
        assert isinstance(cwd, Path), type(cwd)
        result = self.run(["git", *args], cwd=cwd, timeout=timeout)
        return result

    def ssh(self, host: str, command: list[str], *, timeout: float = DEFAULT_TIMEOUT_S) -> CommandResult:
        """Run a command on another host over non-interactive ssh.

        Args:
            host: The ssh host name or alias (must not start with `-`).
            command: The remote argument vector.
            timeout: The timeout in seconds.

        Returns:
            The command result.
        """
        assert isinstance(host, str), type(host)
        assert host.strip() and not host.startswith("-"), host
        assert isinstance(command, list) and command, command
        argv = ["ssh", "-o", "BatchMode=yes", "-o", f"ConnectTimeout={SSH_CONNECT_TIMEOUT_S}", host, "--", *command]
        result = self.run(argv, timeout=timeout)
        return result

    def scp(self, host: str, source: Path, target: str, *, timeout: float = DEFAULT_TIMEOUT_S) -> CommandResult:
        """Copy one local file to another host with non-interactive scp.

        Args:
            host: The ssh host name or alias (must not start with `-`).
            source: The local file.
            target: The absolute path on the other host (no shell
                characters: only letters, digits and `/._-`).

        Returns:
            The command result.
        """
        assert isinstance(host, str), type(host)
        assert host.strip() and not host.startswith("-"), host
        assert isinstance(source, Path), type(source)
        assert isinstance(target, str) and target.startswith("/"), target
        assert all(char.isalnum() or char in "/._-" for char in target), target
        argv = [
            "scp",
            "-q",
            "-o",
            "BatchMode=yes",
            "-o",
            f"ConnectTimeout={SSH_CONNECT_TIMEOUT_S}",
            "--",
            str(source),
            f"{host}:{target}",
        ]
        result = self.run(argv, timeout=timeout)
        return result
