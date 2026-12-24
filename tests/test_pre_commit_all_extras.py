# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pin the uv rule of `.pre-commit-config.yaml`: every uv call of a local
hook is `uv run --frozen --all-extras ...`.

The hook tools come from the extras (reuse, vulture, pytest from `test`;
specmgr needs `cli`/`mcp`), and `uv run` without `--all-extras` does not
install extras: a checkout synced before an extra gained a tool failed with
"Failed to spawn: <tool>" (seen with `reuse` after feat-318). With the flag,
uv installs the missing tool by itself.

How the check reads a hook (feat-327):

- Every hook whose `language` is not `pygrep` or `fail` is a command hook and
  is parsed; a hook without `language` is parsed too. `pygrep` and `fail`
  hooks hold a regex or a message, not a command.
- The command line (`entry` split into shell words, plus `args`) is read word
  by word. The script of a `bash`/`sh` `-c` call is split and read the same
  way; the script word itself is never read again as an outer word. Shell
  options are the words that start with `-` or `+`, up to the first other
  word or `--`; `-o`/`+o`, `-O`/`+O`, `--rcfile`, `--init-file` and a short
  group ending in `o`/`O` (`-euo`) take the next word as their value; a short
  word (one `-` or `+`) that holds `c` makes the first non-option word after
  the options the script.
- Every shell word whose last path segment is `uv`/`uvx` starts a call,
  wherever it stands, except the value of a uv option inside a call
  (`--with uv`). So `python -m uv run ...` is checked like `uv run ...`, and
  `python -m uv --version` is rejected like `uv --version`.
- A uv call reads its options from a closed allowlist (uv 0.13.4): global
  options before and after `run`; after `run` also the required flags, the
  `uv run` flag `-m`/`--module` and the `uv run` value options. A value
  option takes the next word, the `--opt=value` form takes none, `--` ends
  the options. Reading stops at the first option that is on no list: only
  `unknown uv option <word>` is reported for that call, and the rest of the
  call is skipped (its `uv`/`uvx` words are counted, but start no call). The
  call ends at the next shell operator (`;`, `&&`, `||`, `|`), as a word of
  its own or at the end of a word (`x; uv run ...`), the same rule that lets
  a call start after `true;`. Forbidden options (they skip the install the
  rule relies on, or run outside the project) are named as forbidden, before
  or after `run`.
- Any `UV_NO_SYNC` or `UV_NO_PROJECT` text in a command hook is rejected (it
  skips the install the rule relies on), and so is any `UV_ISOLATED` text (it
  runs uv in an isolated environment, outside the project's environment). The
  text is searched in the raw text and in every shell word (the split `entry`
  plus `args`, and every split `-c` script), so a name that quotes split
  (`UV_NO_""SYNC`, `UV_NO_SY"NC"`) is rejected too, with the same message.
- The raw `uv`/`uvx` words of the text and the shell words that are `uv`/`uvx`
  (any position) must be equal in number, so a spelling the split does not
  see (`true&&uv`) and one the raw scan does not see (`u""v`) are rejected.

Known limits:

- Spellings that neither the split nor the raw scan resolves are not seen:
  command substitution (`$(printf u)v`), a variable holding `uv`, a script
  that calls uv internally.
- A `uv` word inside a quoted argument (`echo 'uv run'`) is no shell word of
  its own and is rejected by the count, although it runs nothing.
- `env -u UV_NO_SYNC uv run ...` protects the install but is rejected by the
  text rule (no hook needs it).
- `-qq`, `-vv` (repeated short flags), `-p3.12` (an attached short value) and
  `-p=3.12` are reported as unknown uv options, although uv accepts them.
- `bash -- -c 'cmd'` runs the file `-c`, not a command string; the check does
  not split `cmd`, so a `uv` word in it is rejected by the count
  (over-checking, harmless).
- A `uv` argument such as `echo uv` or `pip install uv` (any position other
  than a uv option value) is read as a call, with an imprecise message.
- A single `&` and a newline inside a `-c` script do not end a call: the
  message of a call may quote the call after it, and after an unknown option
  a later call is not reported until the first problem is fixed (the hook is
  still rejected).
- `--with=uv`, `-w=uv` and `--with-requirements=uv` are rejected by the count
  (the raw scan sees `uv`, the split does not), although they may be correct;
  `-w=uv` is also reported as an unknown option (as `-p=3.12` is).
- Accepted risk: `--directory` and `--project` accept any value, and the
  texts `UV_PROJECT` and `UV_PROJECT_ENVIRONMENT` are not rejected, although a
  value that points to another project or environment skips this project's
  extras.
- The allowlist is checked against uv 0.13.4, the version `uv.lock` pins; an
  option added to uv later is rejected as unknown until the allowlist names it.
"""

from __future__ import annotations

import copy
import posixpath
import re
import shlex
import unittest
from pathlib import Path
from typing import Any, NamedTuple

import yaml

_CONFIG_PATH: Path = Path(__file__).resolve().parents[1] / ".pre-commit-config.yaml"
"""The repository's pre-commit config, the file the rule pins."""

_LOCAL_REPO: str = "local"
"""The `repo` value of the local hook blocks."""

_EXCLUDED_LANGUAGES: frozenset[str] = frozenset({"pygrep", "fail"})
"""Hook languages whose `entry` is a regex or a message, not a command."""

_UV: str = "uv"
"""The uv program name."""

_UVX: str = "uvx"
"""The uvx program name (`uv tool run`); a call with it is always rejected."""

_UV_PROGRAMS: frozenset[str] = frozenset({_UV, _UVX})
"""The program names (the last path segment of a word) the check looks at."""

_RUN: str = "run"
"""The only uv subcommand a hook may use."""

_END_OF_OPTIONS: str = "--"
"""The word that ends the options of a uv call or a shell; the next word is the command or the script."""

_OPTION_PREFIX: str = "-"
"""The prefix of a uv option word."""

_LONG_OPTION_PREFIX: str = "--"
"""The prefix of a long option word (uv or shell)."""

_INLINE_VALUE_SEPARATOR: str = "="
"""The separator of the `--opt=value` form, which takes no next word."""

_ALL_EXTRAS: str = "--all-extras"
"""The flag the rule is about: `uv run` installs the extras only with it."""

_REQUIRED_OPTIONS: tuple[str, ...] = ("--frozen", _ALL_EXTRAS)
"""The flags every `uv run` call of a hook must carry after `run`."""

_GLOBAL_FLAGS: frozenset[str] = frozenset(
    {"-q", "--quiet", "-v", "--verbose", "--no-progress", "--offline", "--no-config"}
)
"""uv global flags, allowed before and after `run` (uv 0.13.4)."""

_GLOBAL_VALUE_OPTIONS: frozenset[str] = frozenset(
    {"--color", "--directory", "--project", "--config-file", "--cache-dir"}
)
"""uv global options that take a value, allowed before and after `run` (uv 0.13.4)."""

_RUN_FLAGS: frozenset[str] = frozenset({"-m", "--module"})
"""`uv run` flags other than the required ones, allowed after `run` (uv 0.13.4)."""

_RUN_VALUE_OPTIONS: frozenset[str] = frozenset(
    {
        "-p",
        "--python",
        "-w",
        "--with",
        "--with-editable",
        "--with-requirements",
        "--extra",
        "--group",
        "--package",
        "--env-file",
        "--index",
        "-i",
        "--index-url",
        "--extra-index-url",
        "-f",
        "--find-links",
    }
)
"""`uv run` options that take a value, allowed after `run` (uv 0.13.4)."""

_FORBIDDEN_FLAGS: frozenset[str] = frozenset(
    {"--no-sync", "--only-dev", "--no-project", "-s", "--script", "--gui-script"}
)
"""Flags that skip the install the rule relies on (`--no-sync`, `--only-dev`, `--no-project`), or run outside
the project (`-s`/`--script`, `--gui-script`)."""

_FORBIDDEN_VALUE_OPTIONS: frozenset[str] = frozenset({"--no-extra", "--only-group", "--no-group"})
"""Options with a value that skip the install the rule relies on."""

_NO_INSTALL_TEXTS: tuple[str, ...] = ("UV_NO_SYNC", "UV_NO_PROJECT")
"""Environment variable names that skip the install the rule relies on; rejected wherever they stand in a command
hook."""

_NO_INSTALL_REASON: str = "it skips the install the rule relies on"
"""Why the `_NO_INSTALL_TEXTS` are rejected, as the message says it."""

_ISOLATED_TEXTS: tuple[str, ...] = ("UV_ISOLATED",)
"""Environment variable names that run uv in an isolated environment, outside the project's environment (the
install still happens, but not in the environment the hook uses); rejected wherever they stand in a command
hook."""

_ISOLATED_REASON: str = "it runs uv in an isolated environment, outside the project's environment"
"""Why the `_ISOLATED_TEXTS` are rejected, as the message says it."""

_FORBIDDEN_TEXTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (_NO_INSTALL_TEXTS, _NO_INSTALL_REASON),
    (_ISOLATED_TEXTS, _ISOLATED_REASON),
)
"""Every forbidden environment variable name, grouped by its reason; one message per group found, in this
order."""

_SHELLS: frozenset[str] = frozenset({"bash", "sh"})
"""Shells whose `-c` script is split and checked as well."""

_SHELL_OPTION_PREFIXES: tuple[str, ...] = ("-", "+")
"""The prefixes of a shell option word (`-e`, `+e`)."""

_SHELL_LONG_VALUE_OPTIONS: frozenset[str] = frozenset({"--rcfile", "--init-file"})
"""Long shell options that take the next word as their value."""

_SHELL_VALUE_LETTERS: tuple[str, ...] = ("o", "O")
"""A short shell option group ending in one of these takes the next word (`-o pipefail`, `-euo pipefail`)."""

_SCRIPT_LETTER: str = "c"
"""A short shell option word holding this letter makes the first non-option word the script (`-c`, `-ec`)."""

_SHELL_OPERATORS: tuple[str, ...] = ("&&", "||", ";", "|")
"""Shell operators that end a call (its text in a message, and the rest skipped after an unknown uv option), as
a word of their own (`x ; uv`) or at the end of a word (`x; uv`); longest first, so a glued `||` is stripped
whole."""

_UV_WORD: re.Pattern[str] = re.compile(r"(?<![\w.-])uvx?(?![\w./-])")
"""A `uv`/`uvx` word in the raw text, also as the last segment of a path."""

_KNOWN_UV_HOOKS: tuple[str, ...] = (
    "reuse-lint-file",
    "reuse-lint",
    "vulture",
    "pytest",
    "specmgr-coverage-badge",
    "specmgr-corpus-sweep",
)
"""Hooks that run through uv today (one `bash -c`, one behind a script); guards a check that finds no call at all."""

_COVERAGE_BADGE_HOOK: str = "specmgr-coverage-badge"
"""The real hook whose `bash -c` script holds two uv calls."""

_MISSING_ALL_EXTRAS: str = f"missing {[_ALL_EXTRAS]}"
"""The message part of a call that lacks only `--all-extras`."""


class _UvOption(NamedTuple):
    """How a uv call reads one option word.

    Attributes:
        name: The option name (the part before `=` in the `--opt=value` form), or the word itself if unknown.
        known: False when the word is on no list; reading stops there.
        forbidden: True when the option skips the install the rule relies on, or runs outside the project.
        takes_value: True when the next word is the option's value.
    """

    name: str
    known: bool
    forbidden: bool
    takes_value: bool


class _UvCall(NamedTuple):
    """One parsed uv call.

    Attributes:
        words: The call's words, from the program to the next shell operator or the end (see `_call_extent`).
        problem: Why the call breaks the rule, or None when it follows it.
    """

    words: tuple[str, ...]
    problem: str | None


class _OptionRegion(NamedTuple):
    """What a uv call's option region (before or after `run`) holds.

    Attributes:
        end: The index of the first word after the region.
        consumed_uv: The `uv`/`uvx` words consumed as option values.
        forbidden: The forbidden option names, in order.
        present: Every known option name.
        unknown: The first word on no list (reading stopped there), or None.
    """

    end: int
    consumed_uv: int
    forbidden: tuple[str, ...]
    present: frozenset[str]
    unknown: str | None


class _ParsedCommand(NamedTuple):
    """The uv calls of a command line and its number of `uv`/`uvx` shell words.

    Attributes:
        calls: Every parsed uv call, in order.
        uv_words: The shell words whose last path segment is `uv`/`uvx`, in any position.
    """

    calls: tuple[_UvCall, ...]
    uv_words: int


def _load_config() -> dict[str, Any]:
    """Load `.pre-commit-config.yaml`.

    Returns:
        The config as a mapping.
    """
    result: dict[str, Any] = yaml.safe_load(_CONFIG_PATH.read_text(encoding="utf-8"))
    assert isinstance(result, dict), type(result)
    return result


def _local_hooks(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the hooks of the local repo blocks.

    Args:
        config: The loaded `.pre-commit-config.yaml`.

    Returns:
        Every hook of the local repo blocks of `config`, in file order.
    """
    assert isinstance(config, dict), type(config)

    result: list[dict[str, Any]] = [
        hook for repo in config["repos"] if repo["repo"] == _LOCAL_REPO for hook in repo["hooks"]
    ]
    return result


def _hook_text(hook: dict[str, Any]) -> tuple[str, list[str]]:
    """Return a hook's `entry` and `args`, after checking their types.

    Args:
        hook: A hook mapping of the config.

    Returns:
        The `entry` string and the `args` list (empty when the key is missing).
    """
    assert isinstance(hook, dict), type(hook)
    entry = hook.get("entry")
    assert isinstance(entry, str), f"entry must be a str, got {type(entry).__name__}"
    args = hook.get("args", [])
    assert isinstance(args, list), f"args must be a list, got {type(args).__name__}"
    assert all(isinstance(arg, str) for arg in args), f"args must hold str words: {args!r}"

    result: tuple[str, list[str]] = (entry, args)
    return result


def _is_command_hook(hook: dict[str, Any]) -> bool:
    """Tell whether a hook's `entry` is a command.

    Args:
        hook: A hook mapping of the config.

    Returns:
        False for a `pygrep` or `fail` hook, True otherwise (also without `language`).
    """
    assert isinstance(hook, dict), type(hook)

    result = hook.get("language") not in _EXCLUDED_LANGUAGES
    return result


def _is_uv_word(word: str) -> bool:
    """Tell whether a shell word names uv.

    Args:
        word: A shell word.

    Returns:
        True when the word's last path segment is `uv` or `uvx`.
    """
    assert isinstance(word, str), type(word)

    result = posixpath.basename(word) in _UV_PROGRAMS
    return result


def _uv_option(word: str, after_run: bool) -> _UvOption:
    """Read one uv option word against the allowlist.

    Args:
        word: A word that starts with `-` (not `--` alone).
        after_run: True after the `run` word, False before it.

    Returns:
        How the call reads the word.
    """
    assert isinstance(word, str), type(word)
    assert word.startswith(_OPTION_PREFIX), word
    assert isinstance(after_run, bool), type(after_run)

    flags = _GLOBAL_FLAGS | frozenset(_REQUIRED_OPTIONS) | _RUN_FLAGS if after_run else _GLOBAL_FLAGS
    value_options = _GLOBAL_VALUE_OPTIONS | _RUN_VALUE_OPTIONS if after_run else _GLOBAL_VALUE_OPTIONS
    forbidden = _FORBIDDEN_FLAGS | _FORBIDDEN_VALUE_OPTIONS

    result: _UvOption
    if word.startswith(_LONG_OPTION_PREFIX) and _INLINE_VALUE_SEPARATOR in word:
        name = word.split(_INLINE_VALUE_SEPARATOR, 1)[0]
        if name in forbidden:
            result = _UvOption(name, known=True, forbidden=True, takes_value=False)
        elif name in value_options:
            result = _UvOption(name, known=True, forbidden=False, takes_value=False)
        else:
            result = _UvOption(word, known=False, forbidden=False, takes_value=False)
    elif word in forbidden:
        result = _UvOption(word, known=True, forbidden=True, takes_value=word in _FORBIDDEN_VALUE_OPTIONS)
    elif word in flags:
        result = _UvOption(word, known=True, forbidden=False, takes_value=False)
    elif word in value_options:
        result = _UvOption(word, known=True, forbidden=False, takes_value=True)
    else:
        result = _UvOption(word, known=False, forbidden=False, takes_value=False)
    return result


def _is_uv_option_word(word: str) -> bool:
    """Tell whether a word in a uv call's option region is an option.

    Args:
        word: A shell word.

    Returns:
        True for a word that starts with `-`, except `--` (the end of the options).
    """
    assert isinstance(word, str), type(word)

    result = word.startswith(_OPTION_PREFIX) and word != _END_OF_OPTIONS
    return result


def _read_uv_options(words: list[str], start: int, after_run: bool) -> _OptionRegion:
    """Read the option words of a uv call from `words[start]` on.

    Args:
        words: The shell words of one command line or script.
        start: The index of the first word of the region.
        after_run: True after the `run` word, False before it.

    Returns:
        The region; reading stops at the first non-option word, at `--` or at the first unknown option.
    """
    assert isinstance(words, list), type(words)
    assert isinstance(start, int), type(start)
    assert 0 <= start <= len(words), start
    assert isinstance(after_run, bool), type(after_run)

    index = start
    consumed_uv = 0
    forbidden: list[str] = []
    present: set[str] = set()
    unknown: str | None = None
    while unknown is None and index < len(words) and _is_uv_option_word(words[index]):
        option = _uv_option(words[index], after_run)
        if not option.known:
            unknown = option.name
        elif option.forbidden:
            forbidden.append(option.name)
        present.add(option.name)
        if option.known and option.takes_value and index + 1 < len(words):
            index += 1
            consumed_uv += int(_is_uv_word(words[index]))
        index += 1

    result = _OptionRegion(index, consumed_uv, tuple(forbidden), frozenset(present), unknown)
    return result


def _call_extent(words: list[str], start: int) -> tuple[tuple[str, ...], int]:
    """Find where the uv call that starts at `words[start]` ends: at the next shell operator, standing as a word
    of its own or at the end of a word (the rule the call recognition follows for `true; uv`).

    Args:
        words: The shell words of one command line or script.
        start: The index of the `uv`/`uvx` word.

    Returns:
        The call's words (a glued operator stripped from the last one), and the index of the first word after the
        call (the operator word, or the word after the word that ends in an operator; `len(words)` without one).
    """
    assert isinstance(words, list), type(words)
    assert isinstance(start, int), type(start)
    assert 0 <= start < len(words), start

    result: tuple[tuple[str, ...], int] = (tuple(words[start:]), len(words))
    for index in range(start + 1, len(words)):
        word = words[index]
        operator = next((op for op in _SHELL_OPERATORS if word.endswith(op)), None)
        if word in _SHELL_OPERATORS:
            result = (tuple(words[start:index]), index)
            break
        if operator is not None:
            result = ((*words[start:index], word[: -len(operator)]), index + 1)
            break
    return result


def _read_uv_call(words: list[str], start: int) -> tuple[_UvCall, int, int]:
    """Parse the uv call that starts at `words[start]`.

    Args:
        words: The shell words of one command line or script.
        start: The index of the `uv`/`uvx` word.

    Returns:
        The call, the number of `uv`/`uvx` shell words it consumed (as option values, or in the rest of a call
        with an unknown option), and the index where reading goes on (the command after the call's options,
        or the first word after the call, as `_call_extent` finds it, after an unknown option).

    Raises:
        ValueError: A `-c` script in the skipped rest of a call cannot be split into shell words.
    """
    assert isinstance(words, list), type(words)
    assert isinstance(start, int), type(start)
    assert 0 <= start < len(words), start
    assert _is_uv_word(words[start]), words[start]

    text, end = _call_extent(words, start)
    quoted = repr(" ".join(text))

    problem: str | None = None
    consumed_uv = 0
    next_index = start + 1
    if posixpath.basename(words[start]) == _UVX:
        problem = f"{quoted}: uvx runs a tool outside the project environment; use uv run --frozen --all-extras"
    else:
        before = _read_uv_options(words, start + 1, after_run=False)
        consumed_uv = before.consumed_uv
        next_index = before.end
        is_run = before.end < len(words) and words[before.end] == _RUN
        if before.unknown is not None:
            problem = f"{quoted}: unknown uv option {before.unknown}"
            consumed_uv += _parse_words(words[before.end : end]).uv_words
            next_index = end
        elif not is_run:
            problem = f"{quoted}: not a `uv run` call; use uv run --frozen --all-extras"
        else:
            after = _read_uv_options(words, before.end + 1, after_run=True)
            consumed_uv += after.consumed_uv
            next_index = after.end
            if after.unknown is not None:
                problem = f"{quoted}: unknown uv option {after.unknown}"
                consumed_uv += _parse_words(words[after.end : end]).uv_words
                next_index = end
            else:
                if next_index < len(words) and words[next_index] == _END_OF_OPTIONS:
                    next_index += 1
                missing = [option for option in _REQUIRED_OPTIONS if option not in after.present]
                forbidden = [*before.forbidden, *after.forbidden]
                parts = ([f"missing {missing}"] if missing else []) + ([f"forbidden {forbidden}"] if forbidden else [])
                problem = f"{quoted}: {', '.join(parts)}" if parts else None

    result: tuple[_UvCall, int, int] = (_UvCall(text, problem), consumed_uv, next_index)
    return result


def _shell_options_end(words: list[str], shell: int) -> tuple[int, bool]:
    """Read the options of a `bash`/`sh` word.

    Args:
        words: The shell words of one command line or script.
        shell: The index of the shell word.

    Returns:
        The index of the first word after the options (the script when there is one), and whether a short
        option word holds `c` (a `-c` script).
    """
    assert isinstance(words, list), type(words)
    assert isinstance(shell, int), type(shell)
    assert 0 <= shell < len(words), shell

    index = shell + 1
    has_script = False
    while index < len(words):
        word = words[index]
        if word == _END_OF_OPTIONS:
            index += 1
            break
        if not word.startswith(_SHELL_OPTION_PREFIXES):
            break
        if word in _SHELL_LONG_VALUE_OPTIONS:
            index += 2
            continue
        if word.startswith(_LONG_OPTION_PREFIX):
            index += 1
            continue
        letters = word[1:]
        has_script = has_script or _SCRIPT_LETTER in letters
        index += 2 if letters.endswith(_SHELL_VALUE_LETTERS) else 1

    result: tuple[int, bool] = (min(index, len(words)), has_script)
    return result


def _parse_words(words: list[str]) -> _ParsedCommand:
    """Parse the uv calls of a list of shell words, also inside `bash`/`sh` `-c` scripts.

    Args:
        words: The shell words of one command line or script.

    Returns:
        The parsed calls and the number of `uv`/`uvx` shell words.

    Raises:
        ValueError: A `-c` script cannot be split into shell words.
    """
    assert isinstance(words, list), type(words)

    calls: list[_UvCall] = []
    uv_words = 0
    index = 0
    while index < len(words):
        word = words[index]
        if _is_uv_word(word):
            uv_words += 1
            call, consumed_uv, index = _read_uv_call(words, index)
            calls.append(call)
            uv_words += consumed_uv
            continue
        if posixpath.basename(word) in _SHELLS:
            options_end, has_script = _shell_options_end(words, index)
            uv_words += sum(_is_uv_word(option) for option in words[index + 1 : options_end])
            index = options_end
            if has_script and index < len(words):
                inner = _parse_words(shlex.split(words[index]))
                calls.extend(inner.calls)
                uv_words += inner.uv_words
                index += 1
            continue
        index += 1

    result = _ParsedCommand(tuple(calls), uv_words)
    return result


def _parse_hook(hook: dict[str, Any]) -> _ParsedCommand:
    """Parse a hook's command line (`entry` split into shell words, plus `args`).

    Args:
        hook: A hook mapping of the config.

    Returns:
        The parsed uv calls and the number of `uv`/`uvx` shell words; empty for a `pygrep`/`fail` hook.

    Raises:
        ValueError: The command line cannot be split into shell words.
    """
    entry, args = _hook_text(hook)

    result: _ParsedCommand = (
        _parse_words(shlex.split(entry) + args) if _is_command_hook(hook) else _ParsedCommand((), 0)
    )
    return result


def _hook_uv_calls(hook: dict[str, Any]) -> tuple[_UvCall, ...]:
    """Return the parsed uv calls of a hook (the shared helper of the checks and the known-hooks test).

    Args:
        hook: A hook mapping of the config.

    Returns:
        Every uv call of the hook's `entry` plus `args`, in order.

    Raises:
        ValueError: The command line cannot be split into shell words.
    """
    result = _parse_hook(hook).calls
    return result


def _shell_words(words: list[str]) -> list[str]:
    """Return the shell words of a command line together with the words of every `bash`/`sh` `-c` script in it.

    Args:
        words: The shell words of one command line or script.

    Returns:
        Every word of `words`, followed (after each `-c` script word) by the split words of that script, recursively.

    Raises:
        ValueError: A `-c` script cannot be split into shell words.
    """
    assert isinstance(words, list), type(words)

    result: list[str] = []
    index = 0
    while index < len(words):
        word = words[index]
        if posixpath.basename(word) in _SHELLS:
            options_end, has_script = _shell_options_end(words, index)
            result.extend(words[index:options_end])
            index = options_end
            if has_script and index < len(words):
                result.append(words[index])
                result.extend(_shell_words(shlex.split(words[index])))
                index += 1
            continue
        result.append(word)
        index += 1
    return result


def _forbidden_text_haystacks(entry: str, args: list[str]) -> list[str]:
    """Return the texts the forbidden names are searched in: the raw text and every shell word.

    Args:
        entry: A hook's `entry`.
        args: A hook's `args`.

    Returns:
        The raw text, followed by the shell words of `entry` plus `args` and of every `-c` script in them; only
        the raw text when the command line cannot be split (the split error is reported by the parse).
    """
    assert isinstance(entry, str), type(entry)
    assert isinstance(args, list), type(args)

    words: list[str]
    try:
        words = _shell_words(shlex.split(entry) + args)
    except ValueError:
        words = []

    result: list[str] = [" ".join([entry, *args]), *words]
    return result


def _hook_violations(hook: dict[str, Any]) -> list[str]:
    """Return every way a hook breaks the uv rule.

    Args:
        hook: A hook mapping of the config.

    Returns:
        One message per problem; empty when the hook follows the rule.
    """
    entry, args = _hook_text(hook)
    result: list[str] = []
    if not _is_command_hook(hook):
        return result

    text = " ".join([entry, *args])
    haystacks = _forbidden_text_haystacks(entry, args)
    for names, reason in _FORBIDDEN_TEXTS:
        found = [name for name in names if any(name in haystack for haystack in haystacks)]
        if found:
            result.append(f"{', '.join(found)} in the command: {reason}; remove it")

    try:
        parsed = _parse_hook(hook)
    except ValueError as ex:
        result.append(f"cannot split the command line into shell words: {ex}")
        return result

    result.extend(call.problem for call in parsed.calls if call.problem is not None)
    raw_count = len(_UV_WORD.findall(text))
    if raw_count != parsed.uv_words:
        result.append(
            f"found {raw_count} uv/uvx word(s) in the text but {parsed.uv_words} uv/uvx shell word(s); "
            "write each call as plain `uv run --frozen --all-extras <tool>`"
        )
    return result


def _drop_all_extras_words(words: list[str]) -> list[str]:
    """Remove every shell word equal to `--all-extras`, also inside `bash`/`sh` `-c` scripts.

    Args:
        words: The shell words of one command line or script.

    Returns:
        The words without `--all-extras`; a `-c` script word is split, filtered and joined again with `shlex.join`.

    Raises:
        ValueError: A `-c` script cannot be split into shell words.
    """
    assert isinstance(words, list), type(words)

    result: list[str] = []
    index = 0
    while index < len(words):
        word = words[index]
        if posixpath.basename(word) in _SHELLS:
            options_end, has_script = _shell_options_end(words, index)
            result.extend(words[index:options_end])
            index = options_end
            if has_script and index < len(words):
                result.append(shlex.join(_drop_all_extras_words(shlex.split(words[index]))))
                index += 1
            continue
        if word != _ALL_EXTRAS:
            result.append(word)
        index += 1
    return result


def _without_all_extras(hook: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a hook with every shell word equal to `--all-extras` removed from `entry` and `args`.

    `entry` is split into shell words (a `-c` script word too), the words equal to `--all-extras` are dropped
    and the rest is joined again with `shlex.join`, so a flag after a tab or given twice is removed and a longer
    word such as `--all-extras-x` is kept. The result is input for the check, not a runnable shell equivalent of
    the hook: the joined `entry` splits into the same words, but `shlex.join` quotes operators such as `&&`, so a
    shell would read them as arguments. A hook that is not a command hook (`pygrep`/`fail`) is returned as an
    unchanged copy.

    Args:
        hook: A hook mapping.

    Returns:
        The changed copy, or an unchanged copy for a `pygrep`/`fail` hook.

    Raises:
        ValueError: `entry` or a `-c` script in it cannot be split into shell words.
    """
    entry, args = _hook_text(hook)

    result = copy.deepcopy(hook)
    if not _is_command_hook(hook):
        return result
    result["entry"] = shlex.join(_drop_all_extras_words(shlex.split(entry)))
    if args:
        result["args"] = [arg for arg in args if arg != _ALL_EXTRAS]
    return result


_CALL: str = "uv run --frozen --all-extras pytest"
"""A correct call, used inside the shell samples."""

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
    "bash-e-c": {"entry": f"bash -e -c '{_CALL}'"},
    "bash-norc-c": {"entry": f"bash --norc -c '{_CALL}'"},
    "bash-o-pipefail-c": {"entry": f"bash -o pipefail -c '{_CALL}'"},
    "bash-euo-pipefail-c": {"entry": f"bash -euo pipefail -c '{_CALL}'"},
    "bash-plus-e-c": {"entry": f"bash +e -c '{_CALL}'"},
    "bash-c-e": {"entry": f"bash -c -e '{_CALL}'"},
    "bash-c-path-to-uv": {"entry": "bash -c '.venv/bin/uv run --frozen --all-extras pytest'"},
    "end-of-options": {"entry": "uv run --frozen --all-extras -- pytest"},
    "with-uv": {"entry": "uv run --frozen --all-extras --with uv pytest"},
    "bash-c-and": {"entry": f"bash -c 'true && {_CALL}'"},
    "short-python": {"entry": "uv run -p 3.12 --frozen --all-extras pytest"},
    "long-python": {"entry": "uv run --python 3.12 --frozen --all-extras pytest"},
    "with-x": {"entry": "uv run --frozen --all-extras --with x pytest"},
    "python-inline": {"entry": "uv run --frozen --all-extras --python=3.12 pytest"},
    "global-directory": {"entry": "uv --directory . run --frozen --all-extras pytest"},
    "global-color": {"entry": "uv --color always run --frozen --all-extras pytest"},
    "env-and-assignment": {"entry": f"bash -c 'env -u NAME SPECMGR_TESTS_NO_DOTENV=1 {_CALL}'"},
    "run-module": {"entry": "uv run --frozen --all-extras -m pytest"},
    "pygrep-regex": {"language": "pygrep", "entry": r"^\s*uv run UV_NO_SYNC"},
    "fail-message": {"language": "fail", "entry": "do not call uv here"},
}
"""Hooks the check must accept (the ACC-007 samples and the feat-325 samples)."""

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
"""Hooks the check must reject (the feat-325 samples)."""

_COUNT_HINT: str = "write each call as plain `uv run --frozen --all-extras <tool>`"
"""The fix the count mismatch message names."""

_HOOKS_REJECTED_WITH_MESSAGES: dict[str, tuple[dict[str, Any], list[str]]] = {
    "no-extra": (
        {"entry": "uv run --frozen --all-extras --no-extra test pytest"},
        ["'uv run --frozen --all-extras --no-extra test pytest': forbidden ['--no-extra']"],
    ),
    "only-dev": (
        {"entry": "uv run --frozen --all-extras --only-dev pytest"},
        ["'uv run --frozen --all-extras --only-dev pytest': forbidden ['--only-dev']"],
    ),
    "only-group": (
        {"entry": "uv run --frozen --all-extras --only-group lint pytest"},
        ["'uv run --frozen --all-extras --only-group lint pytest': forbidden ['--only-group']"],
    ),
    "no-project": (
        {"entry": "uv run --frozen --all-extras --no-project pytest"},
        ["'uv run --frozen --all-extras --no-project pytest': forbidden ['--no-project']"],
    ),
    "script": (
        {"entry": "uv run --frozen --all-extras --script x.py"},
        ["'uv run --frozen --all-extras --script x.py': forbidden ['--script']"],
    ),
    "value-then-forbidden": (
        {"entry": "uv run --frozen --all-extras --color always --no-project pytest"},
        ["'uv run --frozen --all-extras --color always --no-project pytest': forbidden ['--no-project']"],
    ),
    "unknown-option": (
        {"entry": "uv run --frozen --all-extras --unknown-option pytest"},
        ["'uv run --frozen --all-extras --unknown-option pytest': unknown uv option --unknown-option"],
    ),
    "unknown-stops-reading": (
        {"entry": "uv run --unknown-option --no-sync pytest"},
        ["'uv run --unknown-option --no-sync pytest': unknown uv option --unknown-option"],
    ),
    "flag-inline-value": (
        {"entry": "uv run --frozen=x --all-extras pytest"},
        ["'uv run --frozen=x --all-extras pytest': unknown uv option --frozen=x"],
    ),
    "forbidden-inline-value": (
        {"entry": "uv run --frozen --all-extras --no-extra=test pytest"},
        ["'uv run --frozen --all-extras --no-extra=test pytest': forbidden ['--no-extra']"],
    ),
    "forbidden-before-run": (
        {"entry": "uv --no-sync run --frozen --all-extras pytest"},
        ["'uv --no-sync run --frozen --all-extras pytest': forbidden ['--no-sync']"],
    ),
    "env-uv-no-sync": (
        {"entry": f"env UV_NO_SYNC=1 {_CALL}"},
        ["UV_NO_SYNC in the command: it skips the install the rule relies on; remove it"],
    ),
    "bash-c-export-uv-no-sync": (
        {"entry": f"bash -c 'export UV_NO_SYNC=1; {_CALL}'"},
        ["UV_NO_SYNC in the command: it skips the install the rule relies on; remove it"],
    ),
    "bash-c-glued-uv-no-sync": (
        {"entry": f"bash -c 'UV_NO_SYNC=1; {_CALL}'"},
        ["UV_NO_SYNC in the command: it skips the install the rule relies on; remove it"],
    ),
    "assignment-uv-no-project": (
        {"entry": f"A=1 UV_NO_PROJECT=1 {_CALL}"},
        ["UV_NO_PROJECT in the command: it skips the install the rule relies on; remove it"],
    ),
    "split-only-spelling": (
        {"entry": 'u""v run --frozen --all-extras pytest'},
        [f"found 0 uv/uvx word(s) in the text but 1 uv/uvx shell word(s); {_COUNT_HINT}"],
    ),
    "system-hides-uv": (
        {"language": "system", "entry": "'u'v run --frozen --all-extras pytest"},
        [f"found 0 uv/uvx word(s) in the text but 1 uv/uvx shell word(s); {_COUNT_HINT}"],
    ),
    "bash-c-glued-semicolon": (
        {"entry": "bash -c 'true; uv run --frozen pytest'"},
        ["'uv run --frozen pytest': missing ['--all-extras']"],
    ),
    "behind-a-script-missing": (
        {"entry": "scripts/guard.sh uv run --frozen pytest"},
        ["'uv run --frozen pytest': missing ['--all-extras']"],
    ),
    "python-m-uv-run": (
        {"entry": "python -m uv run --frozen pytest"},
        ["'uv run --frozen pytest': missing ['--all-extras']"],
    ),
    "bash-c-python3-m-uv-no-sync": (
        {"entry": "bash -c 'python3 -m uv run --no-sync pytest'"},
        ["'uv run --no-sync pytest': missing ['--frozen', '--all-extras'], forbidden ['--no-sync']"],
    ),
    "python-m-uv-version": (
        {"entry": "python -m uv --version"},
        ["'uv --version': unknown uv option --version"],
    ),
    "env-uv-isolated": (
        {"entry": f"env UV_ISOLATED=1 {_CALL}"},
        [
            "UV_ISOLATED in the command: it runs uv in an isolated environment, outside the project's environment; "
            "remove it"
        ],
    ),
    "unknown-skips-the-call": (
        {"entry": "uv run --unknown --with uv pytest"},
        ["'uv run --unknown --with uv pytest': unknown uv option --unknown"],
    ),
    "unknown-then-glued-semicolon": (
        {"entry": "bash -c 'uv run --bogus x; uv run --frozen pytest'"},
        ["'uv run --bogus x': unknown uv option --bogus", "'uv run --frozen pytest': missing ['--all-extras']"],
    ),
    "unknown-then-spaced-semicolon": (
        {"entry": "bash -c 'uv run --bogus x ; uv run --frozen pytest'"},
        ["'uv run --bogus x': unknown uv option --bogus", "'uv run --frozen pytest': missing ['--all-extras']"],
    ),
    "env-quote-hidden-uv-no-sync": (
        {"entry": f'env UV_NO_""SYNC=1 {_CALL}'},
        ["UV_NO_SYNC in the command: it skips the install the rule relies on; remove it"],
    ),
    "bash-c-export-quote-hidden-uv-no-sync": (
        {"entry": f"bash -c 'export UV_NO_SY\"NC\"=1; {_CALL}'"},
        ["UV_NO_SYNC in the command: it skips the install the rule relies on; remove it"],
    ),
    "env-quote-hidden-uv-isolated": (
        {"entry": f"env UV_ISO''LATED=1 {_CALL}"},
        [
            "UV_ISOLATED in the command: it runs uv in an isolated environment, outside the project's environment; "
            "remove it"
        ],
    ),
}
"""Hooks the check must reject, each with the exact messages (the ACC-006 samples and the owner's additions;
`python -m uv --version` moved here from the accepted samples when the `-m` exception was dropped; the
quote-hidden `UV_*` spellings of Phase 180)."""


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

    def test_rejected_hooks_name_only_the_cause(self) -> None:
        sut = _hook_violations

        for name, (hook, expected) in _HOOKS_REJECTED_WITH_MESSAGES.items():
            with self.subTest(name=name):
                result = sut(hook)

                self.assertEqual(result, expected)

    def test_accepted_hooks_without_all_extras_name_only_the_missing_flag(self) -> None:
        flagged = {
            name: [call for call in _hook_uv_calls(hook) if _ALL_EXTRAS in call.words]
            for name, hook in _HOOKS_ACCEPTED.items()
        }
        hooks = {name: hook for name, hook in _HOOKS_ACCEPTED.items() if flagged[name]}
        sut = _hook_violations

        for name, hook in hooks.items():
            with self.subTest(name=name):
                expected = [
                    f"{' '.join(word for word in call.words if word != _ALL_EXTRAS)!r}: {_MISSING_ALL_EXTRAS}"
                    for call in flagged[name]
                ]

                result = sut(_without_all_extras(hook))

                self.assertEqual(result, expected)

    def test_without_all_extras_removes_whole_words_only(self) -> None:
        cases: dict[str, tuple[dict[str, Any], str]] = {
            "tab": ({"entry": "uv run --frozen\t--all-extras pytest"}, "uv run --frozen pytest"),
            "doubled": ({"entry": "uv run --frozen --all-extras --all-extras pytest"}, "uv run --frozen pytest"),
            "longer-word": (
                {"entry": "uv run --frozen --all-extras-x pytest"},
                "uv run --frozen --all-extras-x pytest",
            ),
            "bash-c": ({"entry": f"bash -c '{_CALL}'"}, "bash -c 'uv run --frozen pytest'"),
            "pygrep-unchanged": (
                {"language": "pygrep", "entry": r"^\s*uv run --all-extras"},
                r"^\s*uv run --all-extras",
            ),
        }
        sut = _without_all_extras

        for name, (hook, expected) in cases.items():
            with self.subTest(name=name):
                result = sut(hook)

                self.assertEqual(result["entry"], expected)

    def test_hook_without_language_is_parsed(self) -> None:
        hook = {"entry": "uv run --frozen pytest"}
        sut = _hook_uv_calls

        result = sut(hook)

        self.assertEqual(
            result,
            (_UvCall(("uv", "run", "--frozen", "pytest"), f"'uv run --frozen pytest': {_MISSING_ALL_EXTRAS}"),),
        )

    def test_with_uv_is_one_call(self) -> None:
        hook = _HOOKS_ACCEPTED["with-uv"]
        sut = _parse_hook

        result = sut(hook)

        self.assertEqual((len(result.calls), result.uv_words), (1, 2))

    def test_bash_c_script_word_counts_once(self) -> None:
        hook = _HOOKS_ACCEPTED["bash-c-path-to-uv"]
        sut = _parse_hook

        result = sut(hook)

        self.assertEqual((len(result.calls), result.uv_words), (1, 1))

    def test_args_null_fails_with_an_assertion_naming_args(self) -> None:
        hook = {"entry": "uv run --frozen --all-extras pytest", "args": None}
        sut = _hook_violations

        with self.assertRaisesRegex(AssertionError, "args"):
            sut(hook)

    def test_args_string_fails_with_an_assertion_naming_args(self) -> None:
        hook = {"entry": "uv run", "args": "--frozen --all-extras pytest"}
        sut = _hook_violations

        with self.assertRaisesRegex(AssertionError, "args"):
            sut(hook)


class TestPreCommitAllExtras(unittest.TestCase):
    """Every uv call of a local hook in the repository's config follows the rule."""

    def test_every_local_hook_follows_the_uv_rule(self) -> None:
        hooks = _local_hooks(_load_config())
        sut = _hook_violations

        for hook in hooks:
            with self.subTest(hook=hook["id"]):
                result = sut(hook)

                self.assertEqual(result, [])

    def test_known_uv_hooks_are_found_and_parsed(self) -> None:
        hooks = {hook["id"]: hook for hook in _local_hooks(_load_config())}
        sut = _hook_uv_calls

        result: dict[str, int | None] = {
            hook_id: len(sut(hooks[hook_id])) if hook_id in hooks else None for hook_id in _KNOWN_UV_HOOKS
        }

        for hook_id, call_count in result.items():
            with self.subTest(hook=hook_id):
                self.assertIsNotNone(call_count, f"{hook_id} is not in the config")
                self.assertGreaterEqual(call_count, 1)

    def test_coverage_badge_hook_without_all_extras_in_its_second_call_has_a_violation(self) -> None:
        hook = copy.deepcopy(next(h for h in _local_hooks(_load_config()) if h["id"] == _COVERAGE_BADGE_HOOK))
        entry: str = hook["entry"]
        second = entry.rindex(f" {_ALL_EXTRAS}")
        hook["entry"] = entry[:second] + entry[second + len(_ALL_EXTRAS) + 1 :]
        sut = _hook_violations

        result = sut(hook)

        self.assertEqual(result, [f"'uv run --frozen specmgr coverage-badge': {_MISSING_ALL_EXTRAS}"])


if __name__ == "__main__":
    unittest.main()
