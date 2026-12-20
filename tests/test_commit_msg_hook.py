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

"""Pin of the ``no-claude-co-author`` commit-msg hook (feat-297, ACC-005).

The hook in ``.pre-commit-config.yaml`` rejects a commit message holding a
``Co-authored-by: Claude ...`` trailer. This test pins the hook fields and the
top-level ``default_install_hook_types``, and runs the hook's own entry regex over
the ACC-001 message table the way pygrep does (each line searched on its own,
``--ignore-case``), so a config edit that weakens the rule fails the suite.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import Any

import yaml

_REPO_ROOT: Path = Path(__file__).resolve().parents[1]
"""The repository root (the directory holding ``.pre-commit-config.yaml``)."""

_CONFIG_PATH: Path = _REPO_ROOT / ".pre-commit-config.yaml"
"""The pre-commit configuration under test."""

_HOOK_ID: str = "no-claude-co-author"
"""The id of the commit-msg hook under test."""

_EXPECTED_ENTRY: str = r"^\s*co-authored-by:\s*claude"
"""The pygrep pattern the hook must carry (REQ-001)."""

_EXPECTED_INSTALL_HOOK_TYPES: list[str] = ["pre-commit", "pre-push", "commit-msg"]
_EXPECTED_DEFAULT_STAGES: list[str] = ["pre-commit"]
"""The hook types one ``pre-commit install`` must install (REQ-002)."""

_MESSAGES_REJECTED: dict[str, str] = {
    "claude-noreply": "feat: x\n\nBody.\n\nCo-authored-by: Claude <noreply@anthropic.com>\n",
    "claude-opus-title-case-key": "feat: x\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n",
    "upper-case-key-lower-name": "feat: x\n\nCO-AUTHORED-BY: claude\n",
    "indented-trailer": "feat: x\n\n    Co-authored-by: Claude <noreply@anthropic.com>\n",
}
"""ACC-001 messages the hook must fail (REQ-001)."""

_MESSAGES_ACCEPTED: dict[str, str] = {
    "human-co-author": "feat: x\n\nCo-authored-by: Ronald Rink <8310360+dfch@users.noreply.github.com>\n",
    "dependabot-co-author": (
        "chore(deps): bump x\n\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>\n"
    ),
    "claude-md-mention": "docs: update CLAUDE.md\n\nThe CLAUDE.md file mentions claude in prose.\n",
    "no-trailers": "fix: parse notes of wide markers\n\nA plain body without any trailer.\n",
}
"""ACC-001 messages the hook must pass (REQ-005)."""


def _load_config() -> dict[str, Any]:
    """Load ``.pre-commit-config.yaml`` as a mapping."""
    result: dict[str, Any] = yaml.safe_load(_CONFIG_PATH.read_text(encoding="utf-8"))
    assert isinstance(result, dict), type(result)
    return result


def _find_hook(config: dict[str, Any], hook_id: str) -> dict[str, Any]:
    """Return the single hook named ``hook_id`` from a local repo block of ``config``."""
    assert isinstance(hook_id, str), type(hook_id)
    assert hook_id.strip()

    matches: list[dict[str, Any]] = [
        hook for repo in config["repos"] if repo["repo"] == "local" for hook in repo["hooks"] if hook["id"] == hook_id
    ]
    assert len(matches) == 1, f"expected exactly one local {hook_id!r} hook, found {len(matches)}"
    result = matches[0]
    return result


def _pygrep_rejects(entry: str, args: list[str], message: str) -> bool:
    """Apply ``entry`` the way pygrep does: True when any line of ``message`` matches.

    pygrep searches each line on its own (``re.search`` per line, so ``^`` anchors at the
    line start) and honours ``--ignore-case``; ``re.MULTILINE`` over the whole text is the
    same per-line semantics.
    """
    assert isinstance(entry, str), type(entry)
    assert isinstance(args, list), type(args)
    assert isinstance(message, str), type(message)

    flags = re.MULTILINE
    if "--ignore-case" in args or "-i" in args:
        flags |= re.IGNORECASE
    result = re.search(entry, message, flags) is not None
    return result


class TestNoClaudeCoAuthorHookConfig(unittest.TestCase):
    """The hook fields and the install hook types are pinned (ACC-005, REQ-001, REQ-002)."""

    def setUp(self) -> None:
        self.config = _load_config()
        self.hook = _find_hook(self.config, _HOOK_ID)

    def test_default_install_hook_types_install_both_stages(self) -> None:
        self.assertEqual(self.config.get("default_install_hook_types"), _EXPECTED_INSTALL_HOOK_TYPES)

    def test_default_stages_keep_file_hooks_out_of_commit_msg(self) -> None:
        """Hooks without ``stages`` run at ``pre-commit`` only, not again at ``commit-msg``."""
        self.assertEqual(self.config.get("default_stages"), _EXPECTED_DEFAULT_STAGES)

    def test_hook_is_pygrep(self) -> None:
        self.assertEqual(self.hook.get("language"), "pygrep")

    def test_hook_entry_is_the_trailer_pattern(self) -> None:
        self.assertEqual(self.hook.get("entry"), _EXPECTED_ENTRY)

    def test_hook_ignores_case(self) -> None:
        self.assertEqual(self.hook.get("args"), ["--ignore-case"])

    def test_hook_runs_at_commit_msg_stage_only(self) -> None:
        self.assertEqual(self.hook.get("stages"), ["commit-msg"])

    def test_hook_has_no_file_filter_that_could_skip_the_message(self) -> None:
        for field in ("files", "exclude", "types", "types_or", "exclude_types", "always_run"):
            with self.subTest(field=field):
                self.assertNotIn(field, self.hook)


class TestNoClaudeCoAuthorHookPattern(unittest.TestCase):
    """The configured entry regex over the ACC-001 message table (ACC-005, REQ-001, REQ-005)."""

    def setUp(self) -> None:
        hook = _find_hook(_load_config(), _HOOK_ID)
        self.entry: str = hook["entry"]
        self.args: list[str] = hook.get("args", [])

    def test_claude_trailers_are_rejected(self) -> None:
        for name, message in _MESSAGES_REJECTED.items():
            with self.subTest(name=name):
                self.assertTrue(_pygrep_rejects(self.entry, self.args, message), message)

    def test_other_messages_are_accepted(self) -> None:
        for name, message in _MESSAGES_ACCEPTED.items():
            with self.subTest(name=name):
                self.assertFalse(_pygrep_rejects(self.entry, self.args, message), message)


if __name__ == "__main__":
    unittest.main()
