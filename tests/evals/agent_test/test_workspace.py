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
"""`agent_test.workspace` tests: the run directory of run-order step 1 (Task 210.120)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent_test import workspace
from agent_test.config import RunConfig
from agent_test.host import CommandResult

from .conftest import FAKE_SHA, FakeHost, write_token_file

_RUN_ID = "20260101T000000Z"


class TestPrepareWorkspace(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-workspace-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.fixtures = self.tmp / "fixtures-source"
        (self.fixtures / "sub").mkdir(parents=True)
        (self.fixtures / ".gitkeep").write_text("", encoding="utf-8")
        (self.fixtures / "broken-req.md").write_text("x", encoding="utf-8")
        (self.fixtures / "sub" / "broken.puml").write_text("y", encoding="utf-8")
        self.config = RunConfig(
            ref="dev",
            token_file=write_token_file(self.tmp),
            repo_root=self.tmp / "repo",
            work_root=self.tmp / "work",
            fixtures_dir=self.fixtures,
        )
        self.host = FakeHost()
        self.run_dir = self.config.run_dir(_RUN_ID)

    def test_creates_the_layout_of_the_run_and_the_results_directory(self) -> None:
        result = workspace.prepare_workspace(self.host, self.config, _RUN_ID, FAKE_SHA)

        for name in ("data/docs", "data/feat", "agent-cwd", "harness-setup", "diagrams", "fixtures"):
            with self.subTest(name):
                self.assertTrue((self.run_dir / name).is_dir())
        self.assertTrue((self.config.results_dir(_RUN_ID) / "transcripts").is_dir())
        self.assertEqual(list((self.run_dir / "data" / "docs").iterdir()), [])
        self.assertEqual(result["commit_sha"], FAKE_SHA)
        self.assertEqual(result["fixtures"], 2)

    def test_clones_the_commit_twice_without_local_and_detached(self) -> None:
        workspace.prepare_workspace(self.host, self.config, _RUN_ID, FAKE_SHA)

        clones = [call for call in self.host.commands("git") if call[1] == "clone"]
        checkouts = [call for call in self.host.commands("git") if call[1] == "checkout"]
        self.assertEqual(
            [call[-1] for call in clones], [str(self.run_dir / "checkout"), str(self.run_dir / "cli-checkout")]
        )
        for call in clones:
            self.assertIn("--no-local", call)
            self.assertEqual(call[-2], str(self.tmp / "repo"))
        self.assertEqual(checkouts, [["git", "checkout", "--quiet", "--detach", FAKE_SHA]] * 2)

    def test_scratch_repository_is_initialised(self) -> None:
        workspace.prepare_workspace(self.host, self.config, _RUN_ID, FAKE_SHA)

        self.assertIn(["git", "init", "--quiet"], self.host.commands("git"))

    def test_fixtures_are_copied_without_the_gitkeep(self) -> None:
        workspace.prepare_workspace(self.host, self.config, _RUN_ID, FAKE_SHA)

        result = sorted(str(path.relative_to(self.run_dir)) for path in (self.run_dir / "fixtures").rglob("*"))

        self.assertEqual(result, ["fixtures/broken-req.md", "fixtures/sub", "fixtures/sub/broken.puml"])

    def test_missing_fixtures_directory_gives_an_empty_one(self) -> None:
        config = RunConfig(
            ref="dev",
            token_file=self.config.token_file,
            repo_root=self.tmp,
            work_root=self.tmp / "work",
            fixtures_dir=self.tmp / "none",
        )

        result = workspace.prepare_workspace(self.host, config, _RUN_ID, FAKE_SHA)

        self.assertEqual(result["fixtures"], 0)

    def test_existing_run_directory_is_an_error(self) -> None:
        self.run_dir.mkdir(parents=True)

        with self.assertRaises(FileExistsError):
            workspace.prepare_workspace(self.host, self.config, _RUN_ID, FAKE_SHA)

    def test_failed_clone_raises(self) -> None:
        self.host.override = lambda argv: (
            CommandResult(128, stderr="fatal: boom") if argv[:2] == ["git", "clone"] else None
        )

        with self.assertRaisesRegex(RuntimeError, "git clone --no-local .* failed: fatal: boom"):
            workspace.prepare_workspace(self.host, self.config, _RUN_ID, FAKE_SHA)

    def test_clone_at_another_commit_raises(self) -> None:
        self.host.head = "f" * 40

        with self.assertRaisesRegex(RuntimeError, f"expected {FAKE_SHA}"):
            workspace.prepare_workspace(self.host, self.config, _RUN_ID, FAKE_SHA)

    def test_commit_that_would_parse_as_an_option_is_refused(self) -> None:
        with self.assertRaises(AssertionError):
            workspace.clone_commit(self.host, self.tmp, "--upload-pack=x", self.tmp / "c")

        self.assertEqual(self.host.commands("git"), [])


if __name__ == "__main__":
    unittest.main()
