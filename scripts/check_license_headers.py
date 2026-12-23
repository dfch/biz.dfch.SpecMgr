# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Fail when a Python file does not carry the project's license header (feat-322, issue #322).

Every tracked `.py` file starts (after a shebang line, if any) with the two
SPDX lines of `HEADER`, then a blank line whenever more follows, and holds no
other license or copyright line in its leading comment block and no former
GNU notice text in its leading comments or its module docstring (DEC
a19d1390-b71d-41f3-99a9-3dce605f81b1). Code and strings below the module
docstring may name these texts.

The one implementation of the check: `tests/test_license_headers.py` and the
`license-headers` pre-commit hook both call `header_problems`.

Usage: `uv run --frozen python scripts/check_license_headers.py [path ...]`;
without a path it checks every tracked `.py` file (`git ls-files`). It prints
one `path: problem` line per problem.

Exit codes: 0 every file has the header, 1 at least one problem.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

#: The repository root (this file lives at ``scripts/check_license_headers.py``).
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: The project license (SPDX identifier).
LICENSE_ID = "AGPL-3.0-only"

# REUSE-IgnoreStart -- check data, not this file's license or copyright (feat-322)
#: The two lines every Python file starts with.
HEADER = (
    "# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch",
    f"# SPDX-License-Identifier: {LICENSE_ID}",
)

#: Text that only the former GNU notice or the former license identifier holds.
_FORBIDDEN = (
    "AGPL-3.0-or-later",
    "any later version",
    "This program is free software",
    "# Copyright (C) ",
)
# REUSE-IgnoreEnd

#: A further license or copyright line in the leading comment block holds one of these (case-insensitive).
_FURTHER_TAGS = ("spdx-", "copyright")


def _module_docstring(text: str) -> str:
    """The module docstring of a Python file, or an empty string (none, or the file does not parse)."""
    try:
        result = ast.get_docstring(ast.parse(text), clean=False) or ""
    except (SyntaxError, ValueError):
        result = ""
    return result


def header_problems(text: str) -> list[str]:
    """The problems of a Python file's license header (empty when the header is correct).

    Args:
        text: The content of the file.

    Returns:
        One message per problem.
    """
    assert isinstance(text, str), type(text)

    result: list[str] = []
    lines = text.split("\n")
    if lines and lines[0].startswith("#!"):
        lines = lines[1:]
    if tuple(lines[:2]) != HEADER:
        result.append(f"does not start with the two SPDX lines {HEADER!r}")
    elif len(lines) > 2 and lines[2] != "":
        result.append("the two SPDX lines are not followed by a blank line")
    # Only the leading comment block is a header; code and strings may name these texts.
    leading: list[str] = []
    for line in lines:
        if line and not line.startswith("#"):
            break
        leading.append(line)
    for number, line in enumerate(leading):
        if number < len(HEADER) and line == HEADER[number]:
            continue
        lowered = line.lower()
        if any(tag in lowered for tag in _FURTHER_TAGS):
            result.append(f"holds a further license or copyright line in its leading comments: {line!r}")
    head = "\n".join(leading)
    docstring = _module_docstring(text)
    for token in _FORBIDDEN:
        if token in head:
            result.append(f"holds {token!r} in its leading comments (former GNU notice or license identifier)")
        if token in docstring:
            result.append(f"holds {token!r} in its module docstring (former GNU notice or license identifier)")
    return result


def tracked_python_files(repo_root: Path = _REPO_ROOT) -> list[Path]:
    """Every tracked `.py` file of the repository (`git ls-files`).

    Args:
        repo_root: The repository root.

    Returns:
        The absolute paths, in `git ls-files` order.
    """
    completed = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.py"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    result = [repo_root / path for path in completed.stdout.split("\0") if path]
    return result


def file_problems(path: Path) -> list[str]:
    """The problems of one file, each as a `path: problem` line.

    Args:
        path: The file to check.

    Returns:
        One line per problem.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        result = [f"{path}: cannot be read as UTF-8 ({error})"]
    else:
        result = [f"{path}: {problem}" for problem in header_problems(text)]
    return result


def main(argv: list[str]) -> int:
    """Check the given files, or every tracked `.py` file; print every problem.

    Args:
        argv: The paths to check (the command-line arguments); empty for every tracked `.py` file.

    Returns:
        The process exit code: 0 when every file has the header, 1 otherwise.
    """
    paths = [Path(arg) for arg in argv] if argv else tracked_python_files()
    problems = [line for path in paths for line in file_problems(path)]
    for line in problems:
        print(line)
    result = 1 if problems else 0
    if not problems:
        print(f"license headers: {len(paths)} files checked, no problem")
    return result


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
