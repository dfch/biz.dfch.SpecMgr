# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""No hand-listed reference-tag list in ``src/``, and every prose list of the tags is the vocabulary
(feat-326-related-artifacts Phase 130, REQ-001/REQ-004, ACC-001/ACC-004).

The reference-tag vocabulary (``models.md._reference_tags.REFERENCE_TAGS``) is the single source of the
tags. Two checks keep it so:

- An AST check over every ``.py`` file in ``src/``: forbidden is an alternation in a string (``A|B|C``) or a
  tuple/list/set/dict literal holding three or more uppercase tag strings of the vocabulary, unless it is
  one of the allowed exceptions of REQ-001 (the vocabulary itself, and the reference-graph ``_PALETTE``,
  whose module is import-free and which ``tests/models/md/test_reference_tags.py`` keeps equal to the
  vocabulary). Patterns for one or two tags with a domain meaning (``vcr``'s ``(REQ|UC)``, the single-tag
  patterns of ``sysrs`` and ``models/md/common_sections.py``) are below the threshold and allowed. Lowercase
  domain lists are out of the check's reach by design. The check fails on a planted forbidden list.
- A prose pin over the texts the count test scans (``src/**/*.py``, the packaged ``data/*.md``,
  ``.opencode/**/*.md``, ``README.md``, ``AGENTS.md``): every run of five or more tags that names ``FEAT``,
  or of twelve or more tags, is the whole vocabulary (or its UUID tags) in vocabulary order -- except the reference-graph
  rulebook's palette-order list, which must be the palette's own order.
"""

from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

from biz.dfch.specmgr.general.models.reference_graph import _PALETTE
from biz.dfch.specmgr.models.md._reference_tags import REFERENCE_TAGS, ReferenceIdShape

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_ROOT = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr"

#: The uppercase tags of the vocabulary.
_TAGS: frozenset[str] = frozenset(entry.tag for entry in REFERENCE_TAGS)

#: The fewest tags that make a list or an alternation a tag list (REQ-001).
_THRESHOLD = 3

#: The allowed hand-listed tag lists (REQ-001): ``(path relative to src/biz/dfch/specmgr, assigned name)``.
_ALLOWED: frozenset[tuple[str, str]] = frozenset(
    {
        ("models/md/_reference_tags.py", "REFERENCE_TAGS"),  # the vocabulary itself
        ("general/models/reference_graph.py", "_PALETTE"),  # import-free; kept equal by a test
    }
)

_TAG_GROUP = "|".join(sorted(_TAGS, key=len, reverse=True))

#: An alternation of tags in a string: ``TAG|TAG|...``, bounded so a longer word is not a tag.
_ALTERNATION = re.compile(rf"(?<![A-Za-z0-9_])(?:{_TAG_GROUP})(?:\|(?:{_TAG_GROUP}))+(?![A-Za-z0-9_])")

#: The separators of a prose run: ``/``, ``,`` or ``|``; and ``and``/``or`` (optionally after a comma) as the final
#: one (``..., SVG and FEAT``; Phase 190, G3).
_PROSE_SEPARATOR = r"\s*[/,|]\s*"
_PROSE_FINAL_SEPARATOR = r",?\s+(?:and|or)\s+"

#: A prose run of tags (backticks removed first): tags separated by :data:`_PROSE_SEPARATOR`, the last one
#: optionally by :data:`_PROSE_FINAL_SEPARATOR`.
_PROSE_RUN = re.compile(
    rf"\b(?:{_TAG_GROUP})(?:{_PROSE_SEPARATOR}(?:{_TAG_GROUP}))*(?:{_PROSE_FINAL_SEPARATOR}(?:{_TAG_GROUP}))?\b"
)


def _assigned_names(tree: ast.AST) -> dict[int, str]:
    """The name each collection literal is assigned to, keyed by ``id()`` of the literal node."""
    result: dict[int, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            result[id(node.value)] = node.targets[0].id
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            result[id(node.value)] = node.target.id
    return result


def forbidden_tag_lists(source: str, relative_path: str) -> list[str]:
    """The forbidden tag lists in ``source`` (REQ-001), as ``path:line: what`` texts."""
    tree = ast.parse(source)
    names = _assigned_names(tree)
    collections = (ast.Tuple, ast.List, ast.Set, ast.Dict)
    nested: set[int] = set()
    problems: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, collections) and id(node) not in nested:
            inner = list(ast.walk(node))
            nested.update(id(child) for child in inner if child is not node and isinstance(child, collections))
            tags = [
                child.value
                for child in inner
                if isinstance(child, ast.Constant) and isinstance(child.value, str) and child.value in _TAGS
            ]
            name = names.get(id(node), "")
            if len(tags) >= _THRESHOLD and (relative_path, name) not in _ALLOWED:
                problems.append(f"{relative_path}:{node.lineno}: {name or 'a literal'} lists the tags {tags}")
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for match in _ALTERNATION.finditer(node.value):
                if len(match.group(0).split("|")) >= _THRESHOLD:
                    problems.append(f"{relative_path}:{node.lineno}: the alternation {match.group(0)!r}")
    result = problems
    return result


def _prose_files() -> list[Path]:
    """The texts the prose pin scans (the same set as ``tests/test_domain_count_wording.py``)."""
    result = sorted(_SRC_ROOT.rglob("*.py"))
    result += sorted(_SRC_ROOT.glob("*/data/*.md"))
    result += sorted((_REPO_ROOT / ".opencode").rglob("*.md"))
    result += [_REPO_ROOT / "README.md", _REPO_ROOT / "AGENTS.md"]
    return result


def prose_tag_runs(text: str) -> list[tuple[str, ...]]:
    """Every prose run of tags in ``text`` that is a tag list: five or more tags with ``FEAT``, or twelve or more.

    A shorter run (``Like DEC/GOL, FEAT has ...``, ``REQ/UC/TSK/QA/PRB``) groups domains in prose; it is no
    list of the reference tags.
    """
    flat = " ".join(text.replace("`", "").split())
    result: list[tuple[str, ...]] = []
    for match in _PROSE_RUN.finditer(flat):
        run = tuple(re.split(rf"{_PROSE_FINAL_SEPARATOR}|{_PROSE_SEPARATOR}", match.group(0)))
        if ("FEAT" in run and len(run) >= 5) or len(run) >= 12:
            result.append(run)
    return result


class TestNoHandListedTagList(unittest.TestCase):
    """REQ-001 / ACC-001: the AST check over ``src/``."""

    def test_src_has_no_forbidden_tag_list(self) -> None:
        problems: list[str] = []
        for path in sorted(_SRC_ROOT.rglob("*.py")):
            relative = path.relative_to(_SRC_ROOT).as_posix()
            problems += forbidden_tag_lists(path.read_text(encoding="utf-8"), relative)

        self.assertEqual(problems, [])

    def test_a_planted_forbidden_list_fails(self) -> None:
        for source in (
            'TAGS = ("REQ", "DEC", "GOL")\n',
            'TAGS: list[str] = ["SOP", "TSK", "SET", "FEAT"]\n',
            'PAIRS = {"REQ": 1, "UC": 2, "TSK": 3}\n',
            '_PALETTE = (("REQ", "LightBlue"), ("UC", "Pink"), ("TSK", "Honeydew"))\n',
            'PATTERN = r"^(?P<tag>GOL|PRB|SOP) x$"\n',
            'PATTERN = rf"\\b(REQ|UC|SET)[ -]+{x}"\n',
            'def f():\n    """The tags GOL|PRB|QA."""\n',
        ):
            with self.subTest(source=source):
                self.assertNotEqual(forbidden_tag_lists(source, "planted.py"), [])

    def test_each_listed_exception_passes(self) -> None:
        for source, path in (
            ('_VERIFIES_PATTERN = rf"^(?P<type>REQ|UC) x$"\n', "vcr/models/v1/body.py"),
            ('PATTERN = build_cross_reference_pattern("REQ")\n', "sysrs/models/v1/body.py"),
            ('_PATTERN = build_cross_reference_pattern("GOL")\n', "models/md/common_sections.py"),
            ('_TARGET_RESOLVERS = {"gol": a, "prb": b, "qa": c, "sop": d}\n', "general/tools/_references.py"),
            ('_DOMAIN_ORDER = ("req", "uc", "tsk", "qa")\n', "general/models/reference_graph.py"),
            (
                '_PALETTE = (("REQ", "LightBlue"), ("UC", "Pink"), ("TSK", "Honeydew"))\n',
                "general/models/reference_graph.py",
            ),
            ('REFERENCE_TAGS = (T("GOL", "gol"), T("PRB", "prb"), T("QA", "qa"))\n', "models/md/_reference_tags.py"),
            ('PAIR = ("REQ", "UC")\n', "anywhere.py"),
            ('TEXT = "the REQ/UC/TSK domains"\n', "anywhere.py"),
        ):
            with self.subTest(source=source):
                self.assertEqual(forbidden_tag_lists(source, path), [])


class TestProseTagListsAreTheVocabulary(unittest.TestCase):
    """REQ-004 / ACC-004: every prose list of the tags is the vocabulary in vocabulary order."""

    def test_every_prose_tag_list_is_the_vocabulary(self) -> None:
        vocabulary = tuple(entry.tag for entry in REFERENCE_TAGS)
        uuid_tags = tuple(entry.tag for entry in REFERENCE_TAGS if entry.id_shape is ReferenceIdShape.UUID)
        palette_order = tuple(tag for tag, _colour in _PALETTE if tag != "UNRESOLVED")
        problems: list[str] = []
        found = 0
        for path in _prose_files():
            for run in prose_tag_runs(path.read_text(encoding="utf-8")):
                found += 1
                is_palette = path.name == "general_reference_graph.md" and run == palette_order
                if run not in (vocabulary, uuid_tags) and not is_palette:
                    problems.append(f"{path.relative_to(_REPO_ROOT)}: {'/'.join(run)}")

        self.assertEqual(problems, [])
        self.assertGreaterEqual(found, 10)  # the scan finds the known lists at all

    def test_a_planted_stale_prose_list_is_found(self) -> None:
        self.assertEqual(
            prose_tag_runs(
                "the tags `GOL`, `PRB`, `QA`, `UC`, `REQ`, `RSK`, `DEC`, `VCR`, `SYSRS`, `TXT`,\n`SVG`, `FEAT`"
            ),
            [("GOL", "PRB", "QA", "UC", "REQ", "RSK", "DEC", "VCR", "SYSRS", "TXT", "SVG", "FEAT")],
        )
        self.assertEqual(prose_tag_runs("``GOL``/``PRB``/``QA``/``UC``/``FEAT``"), [("GOL", "PRB", "QA", "UC", "FEAT")])
        self.assertEqual(prose_tag_runs("like REQ/UC/TSK/QA/PRB, and Like DEC/GOL, FEAT has"), [])
        # Phase 190 (G3): ``and``/``or`` as the final separator, with or without a comma before it.
        stale = ("GOL", "PRB", "QA", "UC", "REQ", "RSK", "DEC", "VCR", "SYSRS", "TXT", "SVG", "FEAT")
        self.assertEqual(
            prose_tag_runs(
                "the tags `GOL`, `PRB`, `QA`, `UC`, `REQ`, `RSK`, `DEC`, `VCR`, `SYSRS`, `TXT`, `SVG` and\n`FEAT`"
            ),
            [stale],
        )
        self.assertEqual(prose_tag_runs("GOL/PRB/QA/UC/REQ/RSK/DEC/VCR/SYSRS/TXT/SVG, or FEAT"), [stale])
        self.assertEqual(
            prose_tag_runs("``GOL``, ``PRB``, ``QA``, ``UC`` or ``FEAT``"), [("GOL", "PRB", "QA", "UC", "FEAT")]
        )
        self.assertEqual(prose_tag_runs("REQ, DEC and GOL or FEAT"), [])


if __name__ == "__main__":
    unittest.main()
