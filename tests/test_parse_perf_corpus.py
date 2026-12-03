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

"""Hash guard of the frozen parse-performance corpus (feat-286, GitHub issue #286, Task 100.120).

``tests/fixtures/parse-perf/`` holds renamed, id-neutralized copies of specmgr documents that
the parse benchmark measures. Every later measurement is only comparable to the baseline if the
corpus is byte-identical, so this test pins every fixture to the ``sha256``/``bytes``/``lines``
recorded in ``MANIFEST.json`` (REQ-002, ACC-002). A new measurement point is a new fixture and
a new manifest entry, never an edit of an existing one.

It also pins the isolation rules (ACC-001): fixtures carry a sentinel frontmatter ``id``, never
a real document id, and no fixture has a ``.md`` extension or matches the ``specmgr-lint``
pre-commit hook's file pattern, so no document scan, listing tool or lint gate ever selects one.

The test never parses a fixture: it only guards the bytes the benchmark measures. Parsing the
corpus is the job of ``tests/test_parse_perf_golden.py`` (parse results) and
``tests/models/md/test_normalization_fast_path.py`` (the normalization fast path).
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

import yaml

from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS

#: The repository root (this file lives at ``tests/test_parse_perf_corpus.py``).
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: The corpus directory and its manifest.
_CORPUS_DIR = _REPO_ROOT / "tests" / "fixtures" / "parse-perf"
_MANIFEST = _CORPUS_DIR / "MANIFEST.json"

#: The fixture file extension: deliberately not ``.md``.
_FIXTURE_SUFFIX = ".mdtxt"

#: Sentinel id shapes: a fake UUID (``...-8286-`` for the issue number) or a ``feat-0-perf-`` id.
_SENTINEL_PATTERN = re.compile(r"^(00000000-0000-4000-8286-[0-9a-f]{12}|feat-0-perf-[a-z0-9]+-\d+)$")

#: Whole-body domains whose body is not parsed by the ``models/md`` engine, so the parse-performance
#: corpus does not measure them: ``svg`` (feat-275) reads its documents with a stdlib XML reader and
#: only shares the frontmatter helpers.
_NOT_MARKDOWN_PARSED = frozenset({"svg"})

#: Every manifest entry must carry these keys.
_REQUIRED_KEYS = {
    "name",
    "file",
    "type",
    "size_class",
    "source_path",
    "source_commit",
    "generator",
    "counter",
    "sentinel_id",
    "sha256",
    "bytes",
    "lines",
    "md_block_tokens",
    "model_nodes",
}


def _manifest() -> list[dict]:
    """The parsed ``MANIFEST.json`` entries."""
    result = json.loads(_MANIFEST.read_text(encoding="utf-8"))
    return result


def _frontmatter_id(data: bytes) -> str:
    """The ``id`` value of a fixture's leading YAML frontmatter block."""
    text = data.decode("utf-8")
    match = re.match(r"\A---\n(.*?\n)---\n", text, flags=re.DOTALL)
    assert match, "fixture has no leading frontmatter block"
    result = str(yaml.safe_load(match.group(1))["id"])
    return result


def _lint_hook_pattern() -> re.Pattern[str]:
    """The ``files:`` pattern of the ``specmgr-lint`` hook in ``.pre-commit-config.yaml``."""
    config = yaml.safe_load((_REPO_ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    hooks = [hook for repo in config["repos"] for hook in repo["hooks"] if hook["id"] == "specmgr-lint"]
    assert len(hooks) == 1, hooks
    result = re.compile(hooks[0]["files"])
    return result


class TestParsePerfCorpusManifest(unittest.TestCase):
    """The manifest and the fixture files agree byte for byte."""

    def test_manifest_entries_are_complete_and_unique(self) -> None:
        """Every entry has every key, and names, files, counters and sentinel ids are unique."""
        entries = _manifest()
        self.assertTrue(entries)
        for entry in entries:
            self.assertEqual(_REQUIRED_KEYS, set(entry), entry.get("name"))
        for key in ("name", "file", "counter", "sentinel_id"):
            values = [entry[key] for entry in entries]
            self.assertEqual(len(values), len(set(values)), key)

    def test_every_fixture_matches_its_recorded_hash_size_and_lines(self) -> None:
        """A changed byte in any fixture fails here (REQ-002, ACC-002)."""
        for entry in _manifest():
            with self.subTest(fixture=entry["name"]):
                data = (_CORPUS_DIR / entry["file"]).read_bytes()
                self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry["bytes"], len(data))
                self.assertEqual(entry["lines"], data.decode("utf-8").count("\n"))

    def test_directory_holds_exactly_the_manifest_fixtures(self) -> None:
        """No fixture file is missing from the manifest, and no manifest entry is missing a file."""
        on_disk = {path.name for path in _CORPUS_DIR.iterdir() if path.name != _MANIFEST.name}
        in_manifest = {entry["file"] for entry in _manifest()}
        self.assertEqual(in_manifest, on_disk)

    def test_every_markdown_whole_body_type_is_covered(self) -> None:
        """The corpus measures every whole-body domain the ``models/md`` engine parses (ACC-001)."""
        self.assertLessEqual(_NOT_MARKDOWN_PARSED, set(WHOLE_BODY_DOMAINS), "stale exclusion")
        covered = {entry["type"] for entry in _manifest()}
        self.assertEqual(set(WHOLE_BODY_DOMAINS) - _NOT_MARKDOWN_PARSED, covered)

    def test_file_name_follows_the_naming_rule(self) -> None:
        """``<type>-<size-class>-<n>.mdtxt``, with the entry's own type and size class."""
        for entry in _manifest():
            with self.subTest(fixture=entry["name"]):
                self.assertEqual(f"{entry['name']}{_FIXTURE_SUFFIX}", entry["file"])
                self.assertRegex(entry["name"], rf"^{re.escape(entry['type'])}-{re.escape(entry['size_class'])}-\d+$")


class TestParsePerfCorpusIsolation(unittest.TestCase):
    """Fixtures can never be mistaken for, or selected as, real documents (ACC-001)."""

    def test_frontmatter_id_is_the_recorded_sentinel(self) -> None:
        """Every fixture's frontmatter ``id`` is its sentinel, never a real document id."""
        for entry in _manifest():
            with self.subTest(fixture=entry["name"]):
                self.assertRegex(entry["sentinel_id"], _SENTINEL_PATTERN)
                data = (_CORPUS_DIR / entry["file"]).read_bytes()
                self.assertEqual(entry["sentinel_id"], _frontmatter_id(data))

    def test_no_fixture_is_a_markdown_file(self) -> None:
        """Document scans glob ``*.md``; no corpus file may match."""
        for path in _CORPUS_DIR.iterdir():
            if path.name == _MANIFEST.name:
                continue
            with self.subTest(file=path.name):
                self.assertEqual(_FIXTURE_SUFFIX, path.suffix)

    def test_lint_hook_never_selects_a_fixture(self) -> None:
        """The ``specmgr-lint`` pre-commit hook's file pattern matches no corpus path."""
        pattern = _lint_hook_pattern()
        for path in _CORPUS_DIR.iterdir():
            relative = path.relative_to(_REPO_ROOT).as_posix()
            with self.subTest(path=relative):
                self.assertIsNone(pattern.search(relative))


if __name__ == "__main__":
    unittest.main()
