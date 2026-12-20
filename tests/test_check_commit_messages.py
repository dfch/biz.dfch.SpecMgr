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

"""Pin of the commit-message range check (feat-297, REQ-003, REQ-004).

``scripts/check-commit-messages.sh`` runs the commit-msg hooks of
``.pre-commit-config.yaml`` over every commit message of a revision range, and
``.github/workflows/commit-messages.yml`` runs it on pull requests and on pushes
to ``dev``/``main``. This test pins the workflow (triggers, permissions, the
checkout and setup-uv pins shared with ``ci.yml``, the range selection through
``env``) and runs the script end to end in a throwaway repository: a fake ``uv``
on ``PATH`` runs this environment's own pre-commit, and the repository's config
holds the real ``no-claude-co-author`` hook copied from ``.pre-commit-config.yaml``.
"""

from __future__ import annotations

import importlib.util
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

_REPO_ROOT: Path = Path(__file__).resolve().parents[1]
"""The repository root."""

_SCRIPT_PATH: Path = _REPO_ROOT / "scripts" / "check-commit-messages.sh"
"""The range check script under test."""

_WORKFLOW_PATH: Path = _REPO_ROOT / ".github" / "workflows" / "commit-messages.yml"
"""The CI workflow under test."""

_CI_WORKFLOW_PATH: Path = _REPO_ROOT / ".github" / "workflows" / "ci.yml"
"""The main CI workflow whose action pins the new workflow must reuse."""

_PRE_COMMIT_CONFIG_PATH: Path = _REPO_ROOT / ".pre-commit-config.yaml"
"""The pre-commit configuration holding the commit-msg hook."""

_HOOK_ID: str = "no-claude-co-author"
"""The commit-msg hook the script must run."""

_ZERO_SHA: str = "0" * 40
"""The ``before`` value of a push that creates a branch."""

_FAKE_UV: str = """#!/usr/bin/env bash
# Fake `uv` for tests/test_check_commit_messages.py: accept exactly the
# `uv run --frozen pre-commit ...` call of the script and run this
# environment's own pre-commit.
if [ "$1 $2 $3" != "run --frozen pre-commit" ]; then
  echo "unexpected uv call: $*" >&2
  exit 97
fi
shift 3
exec "$FAKE_UV_PYTHON" -m pre_commit "$@"
"""
"""The ``uv`` shim the end-to-end tests put first on ``PATH``."""

_GOOD_MESSAGE: str = "test: good commit\n\nCo-authored-by: Ronald Rink <rr@example.com>\n"
"""A commit message the hook passes."""

_BAD_MESSAGE: str = "test: bad commit\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
"""A commit message the hook fails."""


def _load_yaml(path: Path) -> dict[Any, Any]:
    """Load a YAML file as a mapping."""
    result: dict[Any, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(result, dict), type(result)
    return result


def _clean_git_env() -> dict[str, str]:
    """A copy of the current environment with every ``GIT_*`` variable removed.

    A git hook exports ``GIT_DIR``/``GIT_INDEX_FILE``; a fixture git command that
    inherits them acts on the real repository (``.specmgr/conventions.md``).
    """
    result = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return result


def _uses_of(workflow: dict[Any, Any]) -> list[str]:
    """Every ``uses:`` value of every step of every job of ``workflow``."""
    result = [step["uses"] for job in workflow["jobs"].values() for step in job["steps"] if "uses" in step]
    return result


def _action_pin(workflow: dict[Any, Any], action: str) -> set[str]:
    """The set of ``action@ref`` values ``workflow`` uses for ``action``."""
    assert isinstance(action, str), type(action)

    result = {uses for uses in _uses_of(workflow) if uses.split("@", 1)[0] == action}
    return result


class TestCommitMessagesWorkflow(unittest.TestCase):
    """The workflow triggers, permissions, pins and range selection (REQ-004)."""

    def setUp(self) -> None:
        self.workflow = _load_yaml(_WORKFLOW_PATH)
        self.ci = _load_yaml(_CI_WORKFLOW_PATH)
        jobs = self.workflow["jobs"]
        self.assertEqual(len(jobs), 1)
        self.steps: list[dict[str, Any]] = next(iter(jobs.values()))["steps"]

    def _step_using(self, action: str) -> dict[str, Any]:
        matches = [step for step in self.steps if step.get("uses", "").split("@", 1)[0] == action]
        self.assertEqual(len(matches), 1, action)
        return matches[0]

    def _check_step(self) -> dict[str, Any]:
        matches = [step for step in self.steps if "check-commit-messages.sh" in step.get("run", "")]
        self.assertEqual(len(matches), 1)
        return matches[0]

    def test_triggers_are_pull_request_and_push_to_dev_and_main(self) -> None:
        # PyYAML (YAML 1.1) reads the bare key `on` as the boolean True.
        triggers = self.workflow[True]
        self.assertEqual(set(triggers), {"pull_request", "push"})
        self.assertEqual(triggers["push"], {"branches": ["dev", "main"]})

    def test_permissions_are_contents_read_only(self) -> None:
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})

    def test_checkout_has_full_history_and_no_credentials(self) -> None:
        sut = self._step_using("actions/checkout")
        self.assertEqual(sut["with"]["fetch-depth"], 0)
        self.assertIs(sut["with"]["persist-credentials"], False)

    def test_action_pins_match_ci(self) -> None:
        for action in ("actions/checkout", "astral-sh/setup-uv"):
            with self.subTest(action=action):
                pins = _action_pin(self.workflow, action)
                self.assertEqual(len(pins), 1, pins)
                self.assertEqual(pins, _action_pin(self.ci, action))
                ref = next(iter(pins)).split("@", 1)[1]
                self.assertRegex(ref, r"^[0-9a-f]{40}$")

    def test_event_values_reach_the_script_through_env_only(self) -> None:
        sut = self._check_step()
        self.assertNotIn("${{", sut["run"])
        self.assertEqual(
            sut["env"],
            {
                "EVENT": "${{ github.event_name }}",
                "PR_BASE": "${{ github.event.pull_request.base.sha }}",
                "PR_HEAD": "${{ github.event.pull_request.head.sha }}",
                "BEFORE": "${{ github.event.before }}",
                "AFTER": "${{ github.event.after }}",
            },
        )

    def test_range_selection_covers_pr_push_and_new_branch(self) -> None:
        sut = self._check_step()["run"]
        self.assertIn('scripts/check-commit-messages.sh "$PR_BASE..$PR_HEAD"', sut)
        self.assertIn(f'"$BEFORE" = "{_ZERO_SHA}"', sut)
        self.assertIn('scripts/check-commit-messages.sh "$AFTER^!"', sut)
        self.assertIn('scripts/check-commit-messages.sh "$BEFORE..$AFTER"', sut)

    def test_pre_commit_comes_from_the_locked_dev_extra(self) -> None:
        runs = [step.get("run", "") for step in self.steps]
        self.assertTrue(any("uv sync --frozen" in run and "--extra dev" in run for run in runs), runs)


class TestCheckCommitMessagesScriptFile(unittest.TestCase):
    """The script file itself (REQ-003)."""

    def test_script_is_executable(self) -> None:
        sut = _SCRIPT_PATH.stat().st_mode
        self.assertTrue(sut & stat.S_IXUSR)

    def test_script_runs_pre_commit_through_uv_at_commit_msg_stage(self) -> None:
        sut = _SCRIPT_PATH.read_text(encoding="utf-8")
        self.assertIn("set -euo pipefail", sut)
        self.assertIn("uv run --frozen pre-commit run --hook-stage commit-msg", sut)
        self.assertIn('--commit-msg-filename "$tmp/message"', sut)


@unittest.skipUnless(importlib.util.find_spec("pre_commit") is not None, "pre-commit (dev extra) not installed")
class TestCheckCommitMessagesScriptRun(unittest.TestCase):
    """The script over a throwaway repository with one good and one bad commit (ACC-003)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.repo = root / "repo"
        self.repo.mkdir()
        bin_dir = root / "bin"
        bin_dir.mkdir()
        fake_uv = bin_dir / "uv"
        fake_uv.write_text(_FAKE_UV, encoding="utf-8")
        fake_uv.chmod(0o755)
        self.env = _clean_git_env()
        self.env["PATH"] = f"{bin_dir}{os.pathsep}{self.env.get('PATH', '')}"
        self.env["FAKE_UV_PYTHON"] = sys.executable
        self.env["PRE_COMMIT_HOME"] = str(root / "pre-commit-home")

        hook = next(
            hook
            for repo in _load_yaml(_PRE_COMMIT_CONFIG_PATH)["repos"]
            if repo["repo"] == "local"
            for hook in repo["hooks"]
            if hook["id"] == _HOOK_ID
        )
        config = {"default_stages": ["pre-commit"], "repos": [{"repo": "local", "hooks": [hook]}]}
        (self.repo / ".pre-commit-config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
        self._git("init", "-q")
        self._git("add", ".pre-commit-config.yaml")
        self.base = self._commit("chore: base\n")
        self.good = self._commit(_GOOD_MESSAGE)
        self.bad = self._commit(_BAD_MESSAGE)

    def _git(self, *args: str) -> str:
        completed = subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false", *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            env=self.env,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return completed.stdout.strip()

    def _commit(self, message: str) -> str:
        self._git("commit", "-q", "--allow-empty", "--no-verify", "-m", message)
        return self._git("rev-parse", "HEAD")

    def _run(self, revision_range: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [str(_SCRIPT_PATH), revision_range],
            cwd=self.repo,
            capture_output=True,
            text=True,
            env=self.env,
            check=False,
        )
        return result

    def test_range_with_a_bad_commit_fails_and_names_only_it(self) -> None:
        sut = self._run(f"{self.base}..{self.bad}")
        self.assertEqual(sut.returncode, 1, sut.stdout + sut.stderr)
        self.assertIn(f"::error::commit {self.bad}:", sut.stdout)
        self.assertNotIn(f"::error::commit {self.good}:", sut.stdout)
        self.assertIn("test: bad commit", sut.stdout)
        self.assertIn(_HOOK_ID, sut.stdout)
        self.assertIn("checked: 2, failed: 1", sut.stdout)

    def test_range_with_good_commits_only_passes(self) -> None:
        sut = self._run(f"{self.base}..{self.good}")
        self.assertEqual(sut.returncode, 0, sut.stdout + sut.stderr)
        self.assertNotIn("::error::", sut.stdout)
        self.assertIn("checked: 1, failed: 0", sut.stdout)

    def test_single_commit_range_checks_only_that_commit(self) -> None:
        sut = self._run(f"{self.bad}^!")
        self.assertEqual(sut.returncode, 1, sut.stdout + sut.stderr)
        self.assertIn("checked: 1, failed: 1", sut.stdout)

    def test_unknown_revision_fails(self) -> None:
        sut = self._run("no-such-ref..HEAD")
        self.assertNotEqual(sut.returncode, 0)
        self.assertNotIn("checked:", sut.stdout)


if __name__ == "__main__":
    unittest.main()
