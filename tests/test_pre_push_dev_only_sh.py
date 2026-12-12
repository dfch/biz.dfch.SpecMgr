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

"""Tests for `scripts/pre_push_dev_only.sh`, the dev-only, HEAD-only guard of the
`specmgr-corpus-sweep` pre-push hook (feat-240-full-corpus-lint, Task 120.140).

The guard runs its arguments only for a push of the checked-out `HEAD` to `dev`
(REQ-005 to REQ-008): a push to any other branch exits 0 and runs nothing; a push to
`dev` of another commit exits 1 with a message naming the refused commit and the fix; a
push of `HEAD` to `dev` runs the arguments with `SPECMGR_DOCS_DIR=docs` and `SPECMGR_FEAT_DIR=.specmgr/feat`,
whatever the caller's environment sets, and passes the command's exit code on (a
non-zero exit blocks the push). A push to `dev` that names no pushed commit -- pre-commit
4.6.1 sets `PRE_COMMIT_REMOTE_BRANCH` but no `PRE_COMMIT_TO_REF` when the push carries the
remote's whole history, e.g. `dev` pushed to an empty remote -- runs the arguments too
(Phase 150 E2: nothing to compare with `HEAD`, so the working tree is checked as it is) --
unless `PRE_COMMIT_LOCAL_BRANCH` (the local side of the refspec, e.g. `refs/heads/dev`,
`HEAD`, a raw sha) resolves to a commit other than `HEAD`, which is refused like any other
push of a commit other than `HEAD` (Task 150.230, the owner's safe variant). A call without a
command is a usage error (exit 2).

Every case runs the real script in its own throwaway git repository under a
`tempfile` directory (robust under pytest-xdist; this repository's git state is never
touched), with the `PRE_COMMIT_*` variables pre-commit sets for a pre-push hook given
explicitly and every ambient `GIT_*`/`PRE_COMMIT_*` variable removed. The command the
guard runs is a small `sh -c` probe that records its environment and arguments in a
file, so "runs nothing" is observable as a missing file.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests._git_env import clean_git_env

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD = REPO_ROOT / "scripts" / "pre_push_dev_only.sh"

#: The remote branch value pre-commit sets for a push to `dev`.
DEV_BRANCH = "refs/heads/dev"

#: The probe the guard runs: writes its two variables and its arguments to `probe.out`
#: in the working directory, then exits with the code given as its first argument.
PROBE = [
    "sh",
    "-c",
    'printf "%s\\n%s\\n%s\\n" "$SPECMGR_DOCS_DIR" "$SPECMGR_FEAT_DIR" "$*" > probe.out; exit "$1"',
    "probe",
]

#: The file the probe writes.
PROBE_OUT = "probe.out"


class PrePushDevOnlyTestCase(unittest.TestCase):
    """The guard's three steps and its usage error, each in a throwaway git repository."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="pre-push-dev-only-")
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name)
        self._git("init", "--quiet")
        self._git("commit", "--quiet", "--allow-empty", "-m", "first")
        self.first = self._git("rev-parse", "HEAD")
        self._git("commit", "--quiet", "--allow-empty", "-m", "second")
        self.head = self._git("rev-parse", "HEAD")

    def _git(self, *args: str) -> str:
        """Run a git command in the throwaway repository and return its stripped stdout."""
        command = [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            *args,
        ]
        completed = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, env=clean_git_env())
        assert completed.returncode == 0, completed.stderr
        result = completed.stdout.strip()
        return result

    def _run(self, args: list[str], **variables: str) -> subprocess.CompletedProcess[str]:
        """Run the guard in the throwaway repository with `variables` added to a clean environment."""
        env = {key: value for key, value in clean_git_env().items() if not key.startswith("PRE_COMMIT_")}
        env.update(variables)
        result = subprocess.run([str(GUARD), *args], cwd=self.repo, capture_output=True, text=True, env=env)
        return result

    def _probe_lines(self) -> list[str]:
        result = (self.repo / PROBE_OUT).read_text(encoding="utf-8").splitlines()
        return result

    def test_guard_is_an_executable_file(self) -> None:
        self.assertTrue(GUARD.is_file())
        self.assertTrue(os.access(GUARD, os.X_OK))

    def test_no_command_is_a_usage_error(self) -> None:
        result = self._run([], PRE_COMMIT_REMOTE_BRANCH=DEV_BRANCH, PRE_COMMIT_TO_REF=self.head)

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("no command given", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_a_push_to_another_branch_exits_0_and_runs_nothing(self) -> None:
        for branch in ("refs/heads/main", "refs/heads/feat-x", "refs/heads/dev-x", "refs/tags/dev", "dev", ""):
            with self.subTest(branch=branch):
                result = self._run([*PROBE, "0"], PRE_COMMIT_REMOTE_BRANCH=branch, PRE_COMMIT_TO_REF=self.head)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "")
                self.assertFalse((self.repo / PROBE_OUT).exists())

    def test_no_remote_branch_exits_0_and_runs_nothing(self) -> None:
        result = self._run([*PROBE, "0"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, "")
        self.assertFalse((self.repo / PROBE_OUT).exists())

    def test_a_push_to_dev_of_another_commit_is_refused(self) -> None:
        result = self._run([*PROBE, "0"], PRE_COMMIT_REMOTE_BRANCH=DEV_BRANCH, PRE_COMMIT_TO_REF=self.first)

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"refusing to push {self.first} to dev", result.stderr)
        self.assertIn(self.head, result.stderr)
        self.assertIn("HEAD:dev", result.stderr)
        self.assertIn("git push --no-verify", result.stderr)
        self.assertFalse((self.repo / PROBE_OUT).exists())

    def test_a_push_of_head_to_dev_runs_the_command_with_the_repository_tree(self) -> None:
        result = self._run([*PROBE, "0", "a b"], PRE_COMMIT_REMOTE_BRANCH=DEV_BRANCH, PRE_COMMIT_TO_REF=self.head)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._probe_lines(), ["docs", ".specmgr/feat", "0 a b"])

    def test_the_callers_environment_cannot_redirect_the_command(self) -> None:
        result = self._run(
            [*PROBE, "0"],
            PRE_COMMIT_REMOTE_BRANCH=DEV_BRANCH,
            PRE_COMMIT_TO_REF=self.head,
            SPECMGR_DOCS_DIR="/elsewhere/docs",
            SPECMGR_FEAT_DIR="/elsewhere/feat",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._probe_lines()[:2], ["docs", ".specmgr/feat"])

    def test_the_commands_exit_code_is_passed_on(self) -> None:
        result = self._run([*PROBE, "7"], PRE_COMMIT_REMOTE_BRANCH=DEV_BRANCH, PRE_COMMIT_TO_REF=self.head)

        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertTrue((self.repo / PROBE_OUT).exists())

    def _push_to_dev(self, **variables: str) -> subprocess.CompletedProcess[str]:
        """The guard for a push to `dev` with only `variables` added (a whole-history push sets no
        `PRE_COMMIT_TO_REF`), after removing an earlier probe output."""
        (self.repo / PROBE_OUT).unlink(missing_ok=True)
        result = self._run([*PROBE, "0"], PRE_COMMIT_REMOTE_BRANCH=DEV_BRANCH, **variables)
        return result

    def test_a_whole_history_push_of_head_runs_the_command(self) -> None:
        """Task 150.230: the local side resolves to `HEAD` (a branch name, `HEAD`, the raw sha)."""
        self._git("branch", "-f", "pushed", self.head)
        for local_branch in ("refs/heads/pushed", "HEAD", self.head):
            with self.subTest(local_branch=local_branch):
                result = self._push_to_dev(PRE_COMMIT_LOCAL_BRANCH=local_branch)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("whole history", result.stderr)
                self.assertIn(f"its local side {local_branch} is the checked-out HEAD", result.stderr)
                self.assertNotIn("no comparable pushed commit", result.stderr)
                self.assertEqual(self._probe_lines(), ["docs", ".specmgr/feat", "0"])

    def test_a_whole_history_push_of_another_commit_is_refused(self) -> None:
        """Task 150.230: the local side resolves to a commit other than `HEAD`; the message names
        the pushed ref, its commit, `HEAD` and the fixes, and nothing runs."""
        self._git("branch", "-f", "pushed", self.first)
        for local_branch in ("refs/heads/pushed", "HEAD~1", self.first):
            with self.subTest(local_branch=local_branch):
                result = self._push_to_dev(PRE_COMMIT_LOCAL_BRANCH=local_branch)

                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(f"refusing to push {local_branch} ({self.first}) to dev", result.stderr)
                self.assertIn(f"checked-out HEAD ({self.head})", result.stderr)
                self.assertIn("HEAD:dev", result.stderr)
                self.assertIn("git push --no-verify", result.stderr)
                self.assertFalse((self.repo / PROBE_OUT).exists())

    def test_a_whole_history_push_with_an_unset_or_unresolvable_local_side_runs_the_command(self) -> None:
        """Phase 150 E2 and Task 150.230: pre-commit's whole-history branch (`dev` pushed to an empty
        remote) sets the remote branch but no `PRE_COMMIT_TO_REF` (unset; an empty value is read the
        same way). With no comparable pushed commit -- `PRE_COMMIT_LOCAL_BRANCH` unset, empty, or a
        name that does not resolve (which must not abort the script under `set -euo pipefail`) --
        the guard runs the command on the working tree with the repository's own tree, whatever
        the caller's `SPECMGR_DOCS_DIR`, and says so in a stderr note; only a local side resolving
        to a commit other than `HEAD` is refused."""
        local_sides = ({}, {"PRE_COMMIT_LOCAL_BRANCH": ""}, {"PRE_COMMIT_LOCAL_BRANCH": "refs/heads/no-such"})
        for to_ref in ({}, {"PRE_COMMIT_TO_REF": ""}):
            for local_side in local_sides:
                variables = {**to_ref, **local_side}
                with self.subTest(variables=variables):
                    result = self._push_to_dev(SPECMGR_DOCS_DIR="/elsewhere/docs", **variables)

                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("refusing", result.stderr)
                    self.assertIn("whole history", result.stderr)
                    self.assertIn("no comparable pushed commit", result.stderr)
                    self.assertNotIn("is the checked-out HEAD", result.stderr)
                    self.assertEqual(self._probe_lines(), ["docs", ".specmgr/feat", "0"])

    def test_the_pushed_commit_wins_over_the_local_side(self) -> None:
        """Task 160.140: whenever `PRE_COMMIT_TO_REF` is set, it alone is compared with `HEAD` and
        `PRE_COMMIT_LOCAL_BRANCH` is ignored. `TO_REF` at `HEAD` runs the command although the local
        side names another commit; `TO_REF` at another commit is refused, naming that commit,
        although the local side is `HEAD`."""
        self._git("branch", "-f", "pushed", self.first)

        result = self._push_to_dev(PRE_COMMIT_TO_REF=self.head, PRE_COMMIT_LOCAL_BRANCH="refs/heads/pushed")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("refusing", result.stderr)
        self.assertNotIn("whole history", result.stderr)
        self.assertEqual(self._probe_lines(), ["docs", ".specmgr/feat", "0"])

        result = self._push_to_dev(PRE_COMMIT_TO_REF=self.first, PRE_COMMIT_LOCAL_BRANCH="HEAD")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"refusing to push {self.first} to dev", result.stderr)
        self.assertIn(f"checked-out HEAD ({self.head})", result.stderr)
        self.assertNotIn("whole history", result.stderr)
        self.assertFalse((self.repo / PROBE_OUT).exists())
