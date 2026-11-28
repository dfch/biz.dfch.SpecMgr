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

Two responsibilities:

1. **The import path** -- `evals/` is not part of the wheel; this conftest
   puts the harness root (`evals/agent-test/`) on `sys.path` so
   `import agent_test` works from every test module here, mirroring the
   thin launcher `evals/agent-test/run.py`. The parent
   `tests/evals/conftest.py` still applies and is unchanged.

2. **The fakes** -- `FakeHost` replaces the Docker, git and ssh wrappers,
   so no test here needs Docker, ssh, the network or a Claude token.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

#: The repository root (this file is tests/evals/agent_test/conftest.py).
REPO_ROOT = Path(__file__).resolve().parents[3]

#: The harness root (evals/agent-test), home of the importable `agent_test`
#: package.
HARNESS_ROOT = REPO_ROOT / "evals" / "agent-test"

if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from agent_test.host import RETURNCODE_NOT_RUN, CommandResult, Host  # noqa: E402 -- path setup must run first

#: The fixtures directory for this test package.
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

#: A commit SHA the fake git resolves (not a real commit).
FAKE_SHA = "0123456789abcdef0123456789abcdef01234567"

_ROOTLESS_OPTIONS = ["name=seccomp,profile=builtin", "name=rootless", "name=cgroupns"]
_ROOTFUL_OPTIONS = ["name=apparmor", "name=seccomp,profile=builtin", "name=cgroupns"]


class FakeHost(Host):
    """A `Host` whose `run` answers from fixed tables and records every call.

    Attributes:
        calls: Every argument vector received, in order.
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

    def run(self, argv: list[str], *, cwd: Path | None = None, timeout: float = 60.0) -> CommandResult:
        self.calls.append(list(argv))
        result = CommandResult(returncode=1, stderr="unexpected command")
        if argv[0] == "docker":
            result = self._docker(argv[1:])
        elif argv[0] == "git" and argv[1] == "rev-parse":
            ref = argv[-1].removesuffix("^{commit}")
            sha = self.refs.get(ref)
            result = CommandResult(0, f"{sha}\n") if sha else CommandResult(1)
        elif argv[0] == "ssh":
            target = argv[argv.index("--") - 1]
            result = CommandResult(0) if target in self.ssh_hosts else CommandResult(255, stderr="no route")
        return result

    def _docker(self, args: list[str]) -> CommandResult:
        if not self.docker_available:
            return CommandResult(RETURNCODE_NOT_RUN, stderr="FileNotFoundError: docker")
        if args[0] == "info":
            options = _ROOTLESS_OPTIONS if self.rootless else _ROOTFUL_OPTIONS
            return CommandResult(0, json.dumps(options) + "\n")
        if args[:2] == ["image", "inspect"]:
            image_id = self.images.get(args[2])
            return CommandResult(0, f"{image_id}\n") if image_id else CommandResult(1, stderr="No such image")
        return CommandResult(1, stderr="unexpected docker command")

    def commands(self, program: str) -> list[list[str]]:
        """Return the recorded calls of one program (`docker`, `git`, `ssh`)."""
        result = [call for call in self.calls if call[0] == program]
        return result


def write_token_file(directory: Path, *, mode: int = 0o600, content: str = "fake-token-not-a-secret\n") -> Path:
    """Write a fake token file (never a real token) and return its path."""
    result = directory / "claude-token"
    result.write_text(content, encoding="utf-8")
    result.chmod(mode)
    return result
