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

"""Pin the uv rule of `.pre-commit-config.yaml`: every uv call of a local
hook is `uv run --frozen --all-extras ...`.

The hook tools come from the extras (reuse, vulture, pytest from `test`;
specmgr needs `cli`/`mcp`), and `uv run` without `--all-extras` does not
install extras: a checkout synced before an extra gained a tool failed with
"Failed to spawn: <tool>" (seen with `reuse` after feat-318). With the flag,
uv installs the missing tool by itself.

The check splits each hook's command line (`entry` plus `args`) into shell
words, also inside a `bash -c`/`sh -c` script, and checks every `uv`/`uvx`
word it finds. A hook whose text holds more `uv`/`uvx` words than the split
finds calls fails too, so a spelling the split does not understand is never
skipped silently.
"""

from __future__ import annotations

import posixpath
import re
import shlex
import unittest
from pathlib import Path
from typing import Any

import yaml

_CONFIG_PATH: Path = Path(__file__).resolve().parents[1] / ".pre-commit-config.yaml"

_LOCAL_REPO: str = "local"
"""The `repo` value of the local hook blocks."""

_UV: str = "uv"
_UVX: str = "uvx"
_UV_PROGRAMS: frozenset[str] = frozenset({_UV, _UVX})
"""The program names (the last path segment of a word) the check looks at."""

_RUN: str = "run"
"""The only uv subcommand a hook may use."""

_REQUIRED_OPTIONS: tuple[str, ...] = ("--frozen", "--all-extras")
"""The options every `uv run` call of a hook must carry."""

_FORBIDDEN_OPTIONS: frozenset[str] = frozenset({"--no-sync"})
"""Options that skip the install the rule relies on."""

_SHELLS: frozenset[str] = frozenset({"bash", "sh"})
"""Shells whose `-c` script is split and checked as well."""

_OPTION_PREFIX: str = "-"
_LONG_OPTION_PREFIX: str = "--"
_SCRIPT_FLAG: str = "c"

_UV_WORD: re.Pattern[str] = re.compile(r"(?<![\w.-])uvx?(?![\w./-])")
"""A `uv`/`uvx` word in the raw text, also as the last segment of a path."""

_KNOWN_UV_HOOKS: tuple[str, ...] = ("reuse-lint-file", "reuse-lint", "vulture", "pytest")
"""Hooks that run through uv today; guards a check that finds no hook at all."""


def _load_config() -> dict[str, Any]:
    """Load `.pre-commit-config.yaml` as a mapping."""
    result: dict[str, Any] = yaml.safe_load(_CONFIG_PATH.read_text(encoding="utf-8"))
    assert isinstance(result, dict), type(result)
    return result


def _local_hooks(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Return every hook of the local repo blocks of `config`, in file order."""
    assert isinstance(config, dict), type(config)

    result: list[dict[str, Any]] = [
        hook for repo in config["repos"] if repo["repo"] == _LOCAL_REPO for hook in repo["hooks"]
    ]
    return result


def _is_script_flag(word: str) -> bool:
    """True for a short-option word of a shell that includes `c` (`-c`, `-ec`)."""
    assert isinstance(word, str), type(word)

    result = (
        word.startswith(_OPTION_PREFIX)
        and not word.startswith(_LONG_OPTION_PREFIX)
        and _SCRIPT_FLAG in word[len(_OPTION_PREFIX) :]
    )
    return result


def _uv_calls(words: list[str]) -> list[list[str]]:
    """Return each uv call in `words` as the words from the program to the end.

    The script of a `bash -c`/`sh -c` call is split into words and searched
    the same way.
    """
    assert isinstance(words, list), type(words)

    result: list[list[str]] = []
    for index, word in enumerate(words):
        if posixpath.basename(word) in _UV_PROGRAMS:
            result.append(words[index:])
            continue
        is_shell_script = (
            0 < index < len(words) - 1 and posixpath.basename(words[index - 1]) in _SHELLS and _is_script_flag(word)
        )
        if is_shell_script:
            result.extend(_uv_calls(shlex.split(words[index + 1])))
    return result


def _call_violation(call: list[str]) -> str | None:
    """Return why `call` breaks the rule, or None when it follows it."""
    assert isinstance(call, list), type(call)
    assert call

    program = posixpath.basename(call[0])
    if program == _UVX:
        return f"{' '.join(call)!r}: uvx runs a tool outside the project environment; use uv run --frozen --all-extras"

    rest = call[1:]
    position = 0
    while position < len(rest) and rest[position].startswith(_OPTION_PREFIX):
        position += 1
    if position == len(rest) or rest[position] != _RUN:
        return f"{' '.join(call)!r}: not a `uv run` call; use uv run --frozen --all-extras"

    options: list[str] = []
    for word in rest[position + 1 :]:
        if not word.startswith(_OPTION_PREFIX):
            break
        options.append(word.split("=", 1)[0])
    missing = [option for option in _REQUIRED_OPTIONS if option not in options]
    forbidden = [option for option in options if option in _FORBIDDEN_OPTIONS]
    if missing or forbidden:
        return f"{' '.join(call)!r}: missing {missing}, forbidden {forbidden}; use uv run --frozen --all-extras"

    return None


def _hook_violations(hook: dict[str, Any]) -> list[str]:
    """Return every way `hook` breaks the uv rule (empty when it follows it)."""
    assert isinstance(hook, dict), type(hook)

    entry = str(hook.get("entry", ""))
    args = [str(arg) for arg in hook.get("args", [])]
    raw_count = len(_UV_WORD.findall(" ".join([entry, *args])))
    if raw_count == 0:
        return []

    try:
        calls = _uv_calls(shlex.split(entry) + args)
    except ValueError as ex:
        return [f"cannot split the command line into shell words: {ex}"]

    result = [violation for violation in map(_call_violation, calls) if violation is not None]
    if len(calls) != raw_count:
        result.append(
            f"found {raw_count} uv/uvx word(s) but {len(calls)} call(s); write each call as "
            "`uv run --frozen --all-extras <tool>`"
        )
    return result


_HOOKS_ACCEPTED: dict[str, dict[str, Any]] = {
    "plain": {"entry": "uv run --frozen --all-extras reuse lint"},
    "options-reordered": {"entry": "uv run --all-extras --frozen vulture src/"},
    "double-space": {"entry": "uv  run --frozen --all-extras pytest"},
    "global-option": {"entry": "uv --quiet run --frozen --all-extras pytest"},
    "path-to-uv": {"entry": ".venv/bin/uv run --frozen --all-extras pytest"},
    "behind-a-script": {"entry": "scripts/guard.sh uv run --frozen --all-extras specmgr docs"},
    "bash-c-two-calls": {
        "entry": "bash -c 'uv run --frozen --all-extras pytest && uv run --frozen --all-extras specmgr x'"
    },
    "options-in-args": {"entry": "uv run", "args": ["--frozen", "--all-extras", "reuse", "lint"]},
    "no-uv": {"entry": "scripts/check.sh uv.lock"},
}
"""Hooks the check must accept."""

_HOOKS_REJECTED: dict[str, dict[str, Any]] = {
    "no-all-extras": {"entry": "uv run --frozen reuse lint"},
    "no-frozen": {"entry": "uv run --all-extras reuse lint"},
    "double-space": {"entry": "uv  run --frozen pytest"},
    "global-option": {"entry": "uv --quiet run --frozen pytest"},
    "path-to-uv": {"entry": "/usr/bin/uv run --frozen pytest"},
    "uvx": {"entry": "uvx reuse lint"},
    "uv-tool-run": {"entry": "uv tool run reuse lint"},
    "no-sync": {"entry": "uv run --frozen --all-extras --no-sync pytest"},
    "bash-c-second-call": {"entry": "bash -c 'uv run --frozen --all-extras pytest && uv run --frozen specmgr x'"},
    "bash-ec": {"entry": 'bash -ec "uv run --frozen pytest"'},
    "options-in-args": {"entry": "uv run", "args": ["--frozen", "reuse", "lint"]},
    "glued-to-shell-syntax": {"entry": "bash -c 'true&&uv run --frozen --all-extras pytest'"},
    "unbalanced-quote": {"entry": "uv run --frozen --all-extras 'pytest"},
}
"""Hooks the check must reject."""


class TestHookViolations(unittest.TestCase):
    """The check itself accepts the rule's spellings and rejects every other one."""

    def test_accepted_hooks_have_no_violation(self) -> None:
        sut = _hook_violations

        for name, hook in _HOOKS_ACCEPTED.items():
            with self.subTest(name=name):
                result = sut(hook)

                self.assertEqual(result, [])

    def test_rejected_hooks_have_a_violation(self) -> None:
        sut = _hook_violations

        for name, hook in _HOOKS_REJECTED.items():
            with self.subTest(name=name):
                result = sut(hook)

                self.assertNotEqual(result, [])


class TestPreCommitAllExtras(unittest.TestCase):
    """Every uv call of a local hook in the repository's config follows the rule."""

    def test_every_local_hook_follows_the_uv_rule(self) -> None:
        hooks = _local_hooks(_load_config())
        sut = _hook_violations

        for hook in hooks:
            with self.subTest(hook=hook["id"]):
                result = sut(hook)

                self.assertEqual(result, [])

    def test_known_uv_hooks_are_found_and_checked(self) -> None:
        hooks = {hook["id"]: hook for hook in _local_hooks(_load_config())}

        for hook_id in _KNOWN_UV_HOOKS:
            with self.subTest(hook=hook_id):
                self.assertIn(hook_id, hooks)

                result = _uv_calls(shlex.split(str(hooks[hook_id]["entry"])))

                self.assertGreaterEqual(len(result), 1)


if __name__ == "__main__":
    unittest.main()
