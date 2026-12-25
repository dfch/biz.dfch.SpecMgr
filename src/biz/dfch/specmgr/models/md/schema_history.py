# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The schema history of a doc type: format, parser and lazy, cached loader (feat-326 REQ-012/REQ-015).

Every doc type ships a packaged schema history, ``<domain>/data/<d>_schema_history.md``. It is the one
source of the versions a type accepts on read (the versions it lists for the current major; DEC
e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919), of the
JSON-schema ``enum`` of ``version`` and of the conversion steps an agent follows for a document at an
older major or an unlisted version.

The format (checked by :func:`parse_schema_history`, so a broken packaged file fails on its first load and
in the format test):

- the first line is an H1 (``# <title>``);
- then one ``## <version>`` entry per schema version, newest first (strictly descending, no duplicate), each
  version matching :data:`SCHEMA_VERSION_PATTERN` (``<major>.<minor>.0``, no patch level);
- each entry holds exactly the sub-headings :data:`ENTRY_SECTIONS`, in that order, each with non-empty text;
- the ``### Conversion`` text of every entry starts with :data:`CONVERSION_FIRST_STEP` (set only ``version``
  to the current value and run ``validate(full=True)``; convert the body only if that fails) and names no literal
  version to set (:data:`LITERAL_VERSION_TO_SET`);
- headings inside a fenced code block are text, not structure.

The loader is standard-library only and lives in the models layer, because the frontmatter validator needs
the accepted versions and ``models.md`` must not import ``general``. It reads the packaged file through
:mod:`importlib.resources` (the ``general/models/heading_table.py`` precedent) lazily, never at class
definition (a domain package is only partly initialized then), and caches the parsed history per
``(package, file name)`` under a lock. A failed load is never cached.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from types import MappingProxyType

__all__ = [
    "CONVERSION_FIRST_STEP",
    "ENTRY_SECTIONS",
    "LITERAL_VERSION_TO_SET",
    "SCHEMA_VERSION_PATTERN",
    "SchemaHistory",
    "SchemaHistoryEntry",
    "load_schema_history",
    "parse_schema_history",
    "parse_schema_version",
    "reset_schema_history_cache",
    "schema_history_path",
]

#: The grammar of a schema version (REQ-012): ``<major>.<minor>.0`` without leading zeros; there is no
#: patch level, the patch is always ``0``.
SCHEMA_VERSION_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.0$")

#: The fixed sub-headings of every history entry, in order (REQ-015).
ENTRY_SECTIONS: tuple[str, ...] = ("What Changed", "Sections Introduced", "Existing Documents", "Conversion")

#: The text every ``### Conversion`` starts with (REQ-015): pre-feat-307 documents carry revision-style
#: versions such as ``1.0.1``, and ``uc``/``qa`` documents may carry ``1.0.0`` with a body that already
#: parses as v2, so setting the version and validating comes first.
CONVERSION_FIRST_STEP = (
    "1. Set only the `version` line to the current version of this type (the newest entry of this history) and run "
    "`validate(full=True)` on the whole document. If it is valid, the conversion is done; convert the body "
    "only if it is not."
)

#: A ``### Conversion`` step that names a literal version to set (``the value to set is `1.1.0```, ``set the
#: version to `2.0.0```). Forbidden (feat-326 Phase 190, D3): the value to set is always the version of the newest
#: entry of the history, so an entry stays right when a newer one is added above it.
LITERAL_VERSION_TO_SET = re.compile(r"(?i)\b(?:value to set is|set\b[^.;\n]*?\bto)\s+`?\d+\.\d+\.\d+")

#: The subdirectory of a domain package that holds its packaged data.
_DATA_DIR = "data"

_HEADING = re.compile(r"^(#{1,6}) (.*?)\s*$")
_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")


@dataclass(frozen=True)
class SchemaHistoryEntry:
    """One ``## <version>`` entry of a schema history.

    Attributes
    ----------
    version:
        The schema version the entry describes, e.g. ``"1.1.0"``.
    sections:
        The text of each sub-heading of :data:`ENTRY_SECTIONS` (stripped), keyed by the sub-heading. A read-only
        mapping: the parsed history is cached and shared process-wide (feat-326 Phase 190, S2).
    """

    version: str
    sections: Mapping[str, str]


@dataclass(frozen=True)
class SchemaHistory:
    """A parsed schema history.

    Attributes
    ----------
    title:
        The text of the H1.
    entries:
        The entries, newest first.
    """

    title: str
    entries: tuple[SchemaHistoryEntry, ...]

    @property
    def versions(self) -> tuple[str, ...]:
        """Every listed version, newest first."""
        result = tuple(entry.version for entry in self.entries)
        return result

    def versions_of_major(self, major: int) -> tuple[str, ...]:
        """The listed versions whose major is ``major``, newest first (the accepted versions, REQ-012)."""
        result = tuple(version for version in self.versions if parse_schema_version(version)[0] == major)
        return result


def parse_schema_version(value: str) -> tuple[int, int]:
    """Return ``(major, minor)`` of a schema version, or raise ``ValueError`` when it breaks the grammar.

    Parameters
    ----------
    value:
        A version that should match :data:`SCHEMA_VERSION_PATTERN`.

    Returns
    -------
    tuple[int, int]
        The major and the minor component.

    Raises
    ------
    ValueError
        ``value`` is not a string matching :data:`SCHEMA_VERSION_PATTERN`.
    """
    match = SCHEMA_VERSION_PATTERN.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError(f"schema version must match '<major>.<minor>.0' (no leading zero), got {value!r}")
    result = (int(match.group(1)), int(match.group(2)))
    return result


def _structural_lines(text: str) -> list[tuple[int, str, bool]]:
    """Return ``(1-based line, line, inside a fence)`` for every line of ``text``."""
    result: list[tuple[int, str, bool]] = []
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        if fence is None:
            opened = _FENCE_OPEN.match(line)
            if opened:
                fence = opened.group(1)
                result.append((number, line, True))
                continue
            result.append((number, line, False))
            continue
        result.append((number, line, True))
        stripped = line.strip()
        if stripped.startswith(fence[0] * len(fence)) and not stripped.strip(fence[0]):
            fence = None
    return result


def parse_schema_history(text: str, source: str = "schema history") -> SchemaHistory:
    """Parse and check the text of a schema history (the format of the module docstring).

    Parameters
    ----------
    text:
        The markdown text of the history file.
    source:
        A name for the text in error messages (e.g. the file name).

    Returns
    -------
    SchemaHistory
        The parsed history, entries newest first.

    Raises
    ------
    ValueError
        The text breaks the format; the message names ``source``, the line and the rule.
    """
    assert isinstance(text, str), type(text)

    lines = _structural_lines(text)
    if not lines or not lines[0][1].startswith("# ") or not lines[0][1][2:].strip():
        raise ValueError(f"{source}: line 1 must be the H1 '# <title>'")
    title = lines[0][1][2:].strip()

    entries: list[SchemaHistoryEntry] = []
    version: str | None = None
    sections: dict[str, list[str]] = {}
    current: str | None = None

    def close_entry(at_line: int) -> None:
        assert version is not None
        if list(sections) != list(ENTRY_SECTIONS):
            raise ValueError(
                f"{source}: entry {version!r} (ending before line {at_line}) must hold exactly the sub-headings "
                f"{list(ENTRY_SECTIONS)} in this order, found {list(sections)}"
            )
        texts = {name: "\n".join(body).strip() for name, body in sections.items()}
        for name, body in texts.items():
            if not body:
                raise ValueError(f"{source}: entry {version!r}, '### {name}' must not be empty")
        if not texts["Conversion"].startswith(CONVERSION_FIRST_STEP):
            raise ValueError(
                f"{source}: entry {version!r}, '### Conversion' must start with the set-version-and-validate "
                f"step: {CONVERSION_FIRST_STEP!r}"
            )
        literal = LITERAL_VERSION_TO_SET.search(texts["Conversion"])
        if literal is not None:
            raise ValueError(
                f"{source}: entry {version!r}, '### Conversion' names a literal version to set ({literal.group(0)!r}); "
                "name 'the version of the newest entry of this history' instead"
            )
        entries.append(SchemaHistoryEntry(version=version, sections=MappingProxyType(texts)))

    for number, line, fenced in lines[1:]:
        heading = None if fenced else _HEADING.match(line)
        if heading is None:
            if current is not None:
                sections[current].append(line)
            elif line.strip() and version is not None:
                raise ValueError(f"{source}: line {number}: text before the first sub-heading of {version!r}")
            continue
        level, heading_text = len(heading.group(1)), heading.group(2)
        if level == 2:
            if version is not None:
                close_entry(number)
            parse_schema_version(heading_text)  # raises for a version that breaks the grammar
            version, sections, current = heading_text, {}, None
            continue
        if level == 3 and version is not None and heading_text in ENTRY_SECTIONS and heading_text not in sections:
            sections[heading_text] = []
            current = heading_text
            continue
        if level >= 4 and current is not None:
            sections[current].append(line)
            continue
        raise ValueError(f"{source}: line {number}: unexpected heading {line.strip()!r}")
    if version is None:
        raise ValueError(f"{source}: the history lists no '## <version>' entry")
    close_entry(len(lines) + 1)

    keys = [parse_schema_version(entry.version) for entry in entries]
    for newer, older, entry in zip(keys, keys[1:], entries[1:], strict=False):
        if not newer > older:
            raise ValueError(f"{source}: entries must be newest first without duplicates; {entry.version!r} is not")
    result = SchemaHistory(title=title, entries=tuple(entries))
    return result


def schema_history_path(package: str, file_name: str) -> Traversable:
    """Return the packaged ``<package>/data/<file_name>`` (nothing is read; the seam tests patch)."""
    assert isinstance(package, str) and package, package
    assert isinstance(file_name, str) and file_name, file_name

    result: Traversable = resources.files(package) / _DATA_DIR / file_name
    return result


#: Process-wide cache: ``(package, file name)`` -> the parsed history. A failed load is never stored.
_loaded: dict[tuple[str, str], SchemaHistory] = {}

#: Guards :data:`_loaded` (the MCP SDK thread-pools sync tool calls).
_load_lock = threading.Lock()


def load_schema_history(package: str, file_name: str) -> SchemaHistory:
    """Load and parse the packaged schema history ``<package>/data/<file_name>``, once per process.

    Parameters
    ----------
    package:
        The domain package that holds the file in its ``data/`` directory, e.g. ``"biz.dfch.specmgr.req"``.
    file_name:
        The file name, e.g. ``"req_schema_history.md"``.

    Returns
    -------
    SchemaHistory
        The parsed history.

    Raises
    ------
    ValueError
        The file is missing or breaks the format.
    """
    key = (package, file_name)
    with _load_lock:
        cached = _loaded.get(key)
        if cached is not None:
            return cached
        ref = schema_history_path(package, file_name)
        if not ref.is_file():
            raise ValueError(f"no packaged schema history at {package}/{_DATA_DIR}/{file_name}")
        result = parse_schema_history(ref.read_text(encoding="utf-8"), source=file_name)
        _loaded[key] = result
        return result


def reset_schema_history_cache() -> None:
    """Clear the cache (test-only hook)."""
    with _load_lock:
        _loaded.clear()
