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

"""Fail when `NOTICE` does not match the direct runtime dependencies (feat-318, issue #318).

The scope is the direct dependencies of the package itself and of its
`cli`, `mcp` and `similarity` extras, read from `uv.lock` (the package's own
entry, which already resolves the extras' self-references). Test-only and
build-only packages are not distributed and not in scope.

Every package in scope needs exactly one `NOTICE` entry, and every entry a
package in scope. An entry is a block between two lines of dashes:

    <distribution name>[ (optional "<extra>" extra)]
    <copyright line of the package>
    License: <SPDX expression>
    <URL>

    <license text>

The entry's `License:` must equal the license the installed package
declares: its `License-Expression`; else its `License` field when every
identifier in it is a known SPDX identifier (`_KNOWN_SPDX_IDS`; a value such
as `UNKNOWN`, `BSD` or `Apache` is not); else its single
`License :: OSI Approved :: ...` classifier, mapped through
`_CLASSIFIER_TO_SPDX`. A package whose license cannot be determined is
reported; add its identifier or classifier to the tables. A package in scope
that is not installed is reported as such (run with `--all-extras`). The
`License:` line is read from the entry's header (the lines after the name
line up to the first blank line), never from the license text below it; a
block whose first line is a valid name line but whose header has no
`License:` line is reported. The block before the first line of dashes is
the project's own header and is never an entry.
Everything after the block headed `BUNDLED THIRD-PARTY CONTENT` (third-party
text shipped inside the package) is not checked.

Run it with every extra installed, so the metadata of every package in scope
is present: `uv run --frozen --all-extras python scripts/check_notice.py`.

Exit codes: 0 `NOTICE` matches, 1 at least one finding.
"""

from __future__ import annotations

import re
import sys
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.metadata import PackageMetadata, PackageNotFoundError, metadata
from pathlib import Path

#: The repository root (this script lives in `<root>/scripts/`).
_REPO_ROOT = Path(__file__).resolve().parent.parent

#: The package itself, as named in `uv.lock`.
_PROJECT_NAME = "biz-dfch-specmgr"

#: The extras whose direct dependencies are distributed with the package.
_RUNTIME_EXTRAS = ("cli", "mcp", "similarity")

#: The heading after which `NOTICE` lists bundled content, not dependencies.
_BUNDLED_HEADING = "BUNDLED THIRD-PARTY CONTENT"

#: A line of dashes separating two `NOTICE` blocks.
_SEPARATOR = re.compile(r"^-{20,}\s*$", re.MULTILINE)

#: The first line of an entry: the distribution name, optionally its extra.
_NAME_LINE = re.compile(r'^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)(?: \(optional "(?P<extra>[a-z0-9-]+)" extra\))?$')

#: The license line of an entry's header.
_LICENSE_LINE = re.compile(r"^License: (?P<license>.+?)\s*$")

#: The SPDX identifiers (licenses and exceptions) accepted in a package's
#: `License` metadata field. A value with any other word is not trusted.
_KNOWN_SPDX_IDS = frozenset(
    {
        "0BSD",
        "AGPL-3.0-only",
        "AGPL-3.0-or-later",
        "Apache-2.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "BSL-1.0",
        "CC0-1.0",
        "GPL-2.0-only",
        "GPL-2.0-or-later",
        "GPL-3.0-only",
        "GPL-3.0-or-later",
        "HPND",
        "ISC",
        "LGPL-2.1-only",
        "LGPL-2.1-or-later",
        "LGPL-3.0-only",
        "LGPL-3.0-or-later",
        "LLVM-exception",
        "MIT",
        "MPL-2.0",
        "PSF-2.0",
        "Python-2.0",
        "Unlicense",
        "Zlib",
    }
)


#: Trove license classifiers and their SPDX identifiers.
_CLASSIFIER_TO_SPDX = {
    "License :: OSI Approved :: MIT License": "MIT",
    "License :: OSI Approved :: Apache Software License": "Apache-2.0",
    "License :: OSI Approved :: ISC License (ISCL)": "ISC",
    "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
    "License :: OSI Approved :: Python Software Foundation License": "PSF-2.0",
}


@dataclass(frozen=True)
class NoticeEntry:
    """One dependency entry of `NOTICE`.

    Attributes:
        name: The distribution name, normalized (see `normalize_name`).
        license: The SPDX expression of the entry's `License:` line.
    """

    name: str
    license: str


def normalize_name(name: str) -> str:
    """Return the normalized distribution name (PEP 503: lowercase, runs of `-_.` as `-`).

    Args:
        name: A distribution name.

    Returns:
        The normalized name.
    """
    assert isinstance(name, str), type(name)
    assert name.strip()

    result = re.sub(r"[-_.]+", "-", name.strip()).lower()
    return result


def scope_from_lock(lock_text: str) -> list[str]:
    """Return the direct runtime dependencies of the package, read from `uv.lock`.

    Args:
        lock_text: The content of `uv.lock`.

    Returns:
        The sorted, normalized names of the direct dependencies of the package
        and of its `cli`, `mcp` and `similarity` extras, without the package itself.
    """
    assert isinstance(lock_text, str), type(lock_text)

    lock = tomllib.loads(lock_text)
    project = [package for package in lock.get("package", []) if package.get("name") == _PROJECT_NAME]
    assert len(project) == 1, f"uv.lock has {len(project)} entries for {_PROJECT_NAME}"
    names = {dependency["name"] for dependency in project[0].get("dependencies", [])}
    optional = project[0].get("optional-dependencies", {})
    for extra in _RUNTIME_EXTRAS:
        names.update(dependency["name"] for dependency in optional.get(extra, []))
    result = sorted(normalize_name(name) for name in names if normalize_name(name) != _PROJECT_NAME)
    return result


def parse_notice(notice_text: str) -> tuple[list[NoticeEntry], list[str]]:
    """Return the dependency entries of `NOTICE` and the blocks that could not be read.

    Args:
        notice_text: The content of `NOTICE`.

    Returns:
        The entries in file order, and one message per block that is not a
        readable entry although it looks like one: a header (the lines after
        the first line, up to the first blank line) with a `License:` line
        but an invalid first line, or a valid name line without a header
        `License:` line. Other blocks (section headings, license text after a
        line of dashes) are not entries; the block before the first line of
        dashes is the project's own header; parsing stops at the
        `BUNDLED THIRD-PARTY CONTENT` heading.
    """
    assert isinstance(notice_text, str), type(notice_text)

    entries: list[NoticeEntry] = []
    errors: list[str] = []
    for block in _SEPARATOR.split(notice_text)[1:]:
        lines = [line.rstrip() for line in block.strip().splitlines()]
        if not lines:
            continue
        if lines[0] == _BUNDLED_HEADING:
            break
        header = lines[1 : lines.index("")] if "" in lines else lines[1:]
        license_match = next((m for m in (_LICENSE_LINE.match(line) for line in header) if m), None)
        name_match = _NAME_LINE.match(lines[0])
        if license_match is None:
            if name_match is not None:
                errors.append(
                    f"NOTICE: {lines[0]}: the entry has no 'License: <SPDX expression>' line in its header "
                    "(fix: put it after the copyright line(s), before the first blank line)"
                )
            continue
        if name_match is None:
            errors.append(
                f"NOTICE: cannot read the entry starting with {lines[0]!r} "
                "(fix: the first line is one distribution name, optionally followed by ' (optional \"<extra>\" extra)')"
            )
            continue
        entries.append(NoticeEntry(normalize_name(name_match.group("name")), license_match.group("license")))
    result = (entries, errors)
    return result


def _parse_spdx_terms(tokens: list[str], position: int) -> int | None:
    """Parse `term ((AND|OR) term)*` from `tokens[position:]`; return the next position, or None.

    A term is a known identifier, optionally followed by `WITH` and a known
    exception identifier, or a parenthesized expression.
    """
    while True:
        if position < len(tokens) and tokens[position] == "(":
            inner = _parse_spdx_terms(tokens, position + 1)
            if inner is None or inner >= len(tokens) or tokens[inner] != ")":
                return None
            position = inner + 1
        elif position < len(tokens) and tokens[position] in _KNOWN_SPDX_IDS:
            position += 1
            if position < len(tokens) and tokens[position] == "WITH":
                if position + 1 >= len(tokens) or tokens[position + 1] not in _KNOWN_SPDX_IDS:
                    return None
                position += 2
        else:
            return None
        if position < len(tokens) and tokens[position] in ("AND", "OR"):
            position += 1
            continue
        return position


def is_known_spdx_expression(text: str) -> bool:
    """Return whether `text` is a well-formed SPDX expression of known identifiers only.

    Args:
        text: A `License` metadata value.

    Returns:
        True when `text` is a well-formed expression (identifiers and
        parenthesized expressions joined by `AND`/`OR`, an identifier
        optionally followed by `WITH` and an exception) whose identifiers
        are all in `_KNOWN_SPDX_IDS`; False otherwise (also for an empty
        value, a pasted license text, `AND MIT`, `MIT MIT` or unbalanced
        parentheses).
    """
    assert isinstance(text, str), type(text)

    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    end = _parse_spdx_terms(tokens, 0) if tokens else None
    result = end == len(tokens)
    return result


def declared_license(package_metadata: PackageMetadata) -> str | None:
    """Return the SPDX expression a package declares, or None when it cannot be determined.

    Args:
        package_metadata: The package's core metadata (`importlib.metadata.metadata`).

    Returns:
        `License-Expression`; else `License` when it is an SPDX expression
        of known identifiers (`is_known_spdx_expression`); else the single mapped `License :: OSI Approved :: ...`
        classifier; else None.
    """
    assert package_metadata is not None

    expression = package_metadata.get("License-Expression")
    if expression:
        return str(expression).strip()
    license_field = str(package_metadata.get("License") or "").strip()
    if is_known_spdx_expression(license_field):
        return license_field
    classifiers = package_metadata.get_all("Classifier") or []
    mapped = {_CLASSIFIER_TO_SPDX[c] for c in classifiers if c in _CLASSIFIER_TO_SPDX}
    result = mapped.pop() if len(mapped) == 1 else None
    return result


def find_problems(
    scope: list[str],
    entries: list[NoticeEntry],
    licenses: Mapping[str, str | None],
    not_installed: frozenset[str] = frozenset(),
) -> list[str]:
    """Return one message per mismatch between the scope and the `NOTICE` entries.

    Args:
        scope: The normalized names of the packages in scope.
        entries: The `NOTICE` entries.
        licenses: The declared license of each package in scope (None when undetermined).
        not_installed: The packages in scope that are not installed; their license is unknown.

    Returns:
        The findings, each naming the package and the fix; empty when `NOTICE` matches.
    """
    assert isinstance(scope, list), type(scope)
    assert isinstance(entries, list), type(entries)

    result: list[str] = []
    by_name: dict[str, NoticeEntry] = {}
    for entry in entries:
        if entry.name in by_name:
            result.append(f"NOTICE: {entry.name}: listed more than once (fix: keep one entry)")
        by_name[entry.name] = entry
    for name in scope:
        declared = licenses.get(name)
        if name in not_installed:
            result.append(
                f"NOTICE: {name}: not installed, so its declared license cannot be read "
                "(fix: run with every extra: uv run --frozen --all-extras python scripts/check_notice.py)"
            )
            continue
        if name not in by_name:
            result.append(
                f"NOTICE: {name}: a direct dependency without an entry "
                f"(fix: add an entry with 'License: {declared or '<SPDX expression>'}' and the license text)"
            )
            continue
        if declared is None:
            result.append(
                f"NOTICE: {name}: its declared license cannot be determined "
                "(fix: add its SPDX identifier to _KNOWN_SPDX_IDS or its license classifier to "
                "_CLASSIFIER_TO_SPDX in scripts/check_notice.py)"
            )
            continue
        if by_name[name].license != declared:
            result.append(
                f"NOTICE: {name}: the entry says 'License: {by_name[name].license}', "
                f"the package declares '{declared}' (fix: correct the entry and its license text)"
            )
    for name in sorted(set(by_name) - set(scope)):
        result.append(f"NOTICE: {name}: listed, but not a direct runtime dependency (fix: remove the entry)")
    return result


def main(repo_root: Path = _REPO_ROOT) -> int:
    """Check `NOTICE` against `uv.lock` and the installed packages; print every finding.

    Args:
        repo_root: The directory holding `uv.lock` and `NOTICE` (the repository root).

    Returns:
        The process exit code: 0 when `NOTICE` matches, 1 otherwise.
    """
    assert isinstance(repo_root, Path), type(repo_root)

    scope = scope_from_lock((repo_root / "uv.lock").read_text(encoding="utf-8"))
    entries, problems = parse_notice((repo_root / "NOTICE").read_text(encoding="utf-8"))
    licenses: dict[str, str | None] = {}
    not_installed: set[str] = set()
    for name in scope:
        try:
            licenses[name] = declared_license(metadata(name))
        except PackageNotFoundError:
            not_installed.add(name)
    problems += find_problems(scope, entries, licenses, frozenset(not_installed))
    if not problems:
        print(f"NOTICE: {len(scope)} direct runtime dependencies, all listed with their declared license")
        return 0
    for problem in problems:
        print(problem, file=sys.stderr)
    print(
        "NOTICE: run with every extra installed: uv run --frozen --all-extras python scripts/check_notice.py",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
