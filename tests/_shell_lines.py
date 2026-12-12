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

"""Shared shell-continuation folding for tests that scan shell text line by line.

Moved, unchanged apart from the public names, from `tests/commands/test_lint.py`
(feat-240-full-corpus-lint, Phase 160 G2), so `tests/test_release_sh.py` folds
backslash-continued commands the same way. The consumers are
`tests/commands/test_lint.py` and `tests/test_release_sh.py`. Not a `test_*.py`
file, so the test-file count in `docs/GENERATED.md` is unchanged.
"""


def logical_line_spans(text: str) -> list[tuple[int, int, str]]:
    """The physical lines of ``text`` folded at shell-style continuations, with their spans.

    A physical line whose last character is a backslash is joined with the
    next physical line (the backslash is dropped, a single space inserted),
    so an invocation split across lines by trailing-backslash continuations
    is scanned as the single logical line the shell executes it as
    (feat-218 Phase 160, I4: before the fold, a continuation-split
    invocation -- the command on line N ending in a backslash, a sweep flag
    on line N+1 -- escaped the per-physical-line command-name-plus-flag
    check). Each logical line
    reports the 1-based numbers of the FIRST and the LAST physical line it
    spans, so a violation's file:line points at the line a reader sees the
    invocation begin on, and the feat-240 allowed-place check can require
    every physical line of it to lie inside an allowed YAML string.
    """
    lines = text.splitlines()
    result: list[tuple[int, int, str]] = []
    index = 0
    while index < len(lines):
        start = index
        logical = lines[index]
        while logical.endswith("\\") and index + 1 < len(lines):
            logical = logical[:-1] + " " + lines[index + 1]
            index += 1
        result.append((start + 1, index + 1, logical))
        index += 1
    return result


def logical_lines(text: str) -> list[tuple[int, str]]:
    """The logical lines of ``text`` (:func:`logical_line_spans`), each with its FIRST physical line number."""
    result = [(first, logical) for first, _, logical in logical_line_spans(text)]
    return result
