# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The domain, tag and palette counts stated in the docstrings, comments and texts match the code (feat-275-svg Task 180.145).

Every new domain changes several counts the docstrings state in words or digits: the whole-body domains
(``WHOLE_BODY_DOMAINS``), the language-aware (i18n-eligible) domains (``LANGUAGE_AWARE_DOMAINS``), the UUID
domains (``UUID_DOMAINS``), the reference-graph domain order (``_DOMAIN_ORDER``), its palette (``_PALETTE``)
and the reference tags (``REFERENCE_TYPES``; the UUID tags without ``FEAT``). This test scans every ``.py``
file under ``src/``, every packaged ``data/*.md`` file, every ``.opencode/**/*.md`` file, ``README.md`` and
``AGENTS.md`` (feat-326 Task 130.120, REQ-004) for the phrases that state one of these counts and fails,
naming the file, when the stated count differs from the code -- so the next domain cannot leave a text
stale. Historical statements (what an earlier feature changed) must not use these phrases with a number,
except inside a dated amendment note of a packaged rulebook (a paragraph that starts with
``**§... amended <date>`` (or ``corrected``/``regenerated``)), which records the counts of its own time and is
skipped; a phrase that is deliberately about another set (``markdown i18n-eligible``) carries no number and
is not matched.
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from biz.dfch.specmgr.general.models.reference_graph import _DOMAIN_ORDER, _PALETTE
from biz.dfch.specmgr.general.tools._domains import FEAT, UUID_DOMAINS, WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools._language_guard import LANGUAGE_AWARE_DOMAINS
from biz.dfch.specmgr.general.tools._references import REFERENCE_TYPES

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_ROOT = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr"


def _scanned_files() -> list[Path]:
    """Every file the count phrases are checked in (REQ-004 of feat-326)."""
    result = sorted(_SRC_ROOT.rglob("*.py"))
    result += sorted(_SRC_ROOT.glob("*/data/*.md"))
    result += sorted((_REPO_ROOT / ".opencode").rglob("*.md"))
    result += [_REPO_ROOT / "README.md", _REPO_ROOT / "AGENTS.md"]
    return result


#: A dated amendment note of a packaged rulebook: from its bold ``**§<n> amended|corrected|regenerated <date>`` marker to
#: the end of its paragraph (a blank line). It records the counts of its own time, so it is not scanned.
_AMENDMENT_NOTE = re.compile(
    r"\*\*§[^*\n]*?(?:amended|corrected|regenerated) \d{4}-\d{2}-\d{2}.*?(?=\n\s*\n|\Z)", re.DOTALL
)

_WORDS: dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
}

_NUMBER = r"(?P<count>\d{1,2}|" + "|".join(_WORDS) + r")"

#: (description, pattern with a ``count`` group, the count the code has). A pattern is matched
#: case-insensitively over the file text with every run of whitespace collapsed to one space, so a phrase
#: may span a line break or a comment marker is not in the way (``#:`` and ``#`` are dropped first).
_RULES: tuple[tuple[str, str, int], ...] = (
    (
        "whole-body domains",
        rf"\b{_NUMBER}[ -]whole-body (?:domains|adapters|document types)\b",
        len(WHOLE_BODY_DOMAINS),
    ),
    (
        "language-aware domains",
        rf"\b{_NUMBER}[ -](?:i18n-eligible|language-aware) (?:domains|document domains)\b",
        len(LANGUAGE_AWARE_DOMAINS),
    ),
    ("language-variant document domains", rf"\bspans {_NUMBER} document domains\b", len(LANGUAGE_AWARE_DOMAINS)),
    ("UUID domains", rf"\b{_NUMBER} UUID domains\b", len(UUID_DOMAINS)),
    ("reference-graph domain order", rf"\b{_NUMBER}-domain (?:order|group order|scan|tuple)\b", len(_DOMAIN_ORDER)),
    ("all domains", rf"\ball {_NUMBER} domains\b", len(WHOLE_BODY_DOMAINS)),
    ("palette entries", rf"\b{_NUMBER}-entry (?:palette|skinparam)\b", len(_PALETTE)),
    (
        "reference tags",
        rf"\b{_NUMBER}[ -](?:reference tags|tag vocabulary|tags? of the shared)\b",
        len(REFERENCE_TYPES),
    ),
    ("UUID reference tags", rf"\b{_NUMBER} UUID reference tags\b", len(REFERENCE_TYPES) - 1),
    ("UUID tags", rf"\b{_NUMBER} UUID tags\b", len(REFERENCE_TYPES) - 1),
    ("N-tag vocabulary", rf"\b{_NUMBER}-tag\b", len(REFERENCE_TYPES)),
)


def _value(count: str) -> int:
    """The integer a matched count spells (digits or an English number word)."""
    result = int(count) if count.isdigit() else _WORDS[count.lower()]
    return result


def _normalized(text: str) -> str:
    """The text without dated amendment notes, comment markers dropped, every whitespace run one space."""
    result = " ".join(re.sub(r"(?m)^\s*#:?", " ", _AMENDMENT_NOTE.sub(" ", text)).split())
    return result


def _stale_counts(paths: list[Path]) -> tuple[list[str], int]:
    """The stale count phrases in ``paths`` (``file: rule: phrase``) and the number of matched phrases."""
    stale: list[str] = []
    matched = 0
    for path in paths:
        text = _normalized(path.read_text(encoding="utf-8"))
        for description, pattern, expected in _RULES:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                matched += 1
                if _value(match.group("count")) != expected:
                    stale.append(f"{path.name}: {description}: {match.group(0)!r} (the code has {expected})")
    result = (stale, matched)
    return result


class TestStatedCountsMatchTheCode(unittest.TestCase):
    """Every count phrase in a scanned docstring, comment or text states the current count."""

    def test_the_code_counts_are_the_feat_326_ones(self) -> None:
        # the anchor: a domain added later changes these numbers and, through the scan, every stale docstring
        self.assertEqual(len(WHOLE_BODY_DOMAINS), 15)
        self.assertEqual(len(LANGUAGE_AWARE_DOMAINS), 14)
        self.assertEqual(len(UUID_DOMAINS), 14)
        self.assertEqual(len(_DOMAIN_ORDER), 15)
        self.assertEqual(len(_PALETTE), 16)
        self.assertEqual(len(REFERENCE_TYPES), 15)
        self.assertIn(FEAT, REFERENCE_TYPES)

    def test_every_stated_count_matches(self) -> None:
        paths = _scanned_files()
        stale, matched = _stale_counts(paths)

        self.assertEqual(stale, [])
        self.assertGreater(matched, 20)  # the scan finds the phrases at all
        self.assertTrue(any(path.suffix == ".md" for path in paths))

    def test_a_planted_stale_tag_count_fails_in_a_py_and_an_md_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in (
                ("planted.py", '"""The shared 12-tag reference vocabulary."""\n'),
                ("planted.md", "The eleven UUID tags and the\n12-tag vocabulary.\n"),
                ("wrapped.md", "the 12\nreference tags\n"),
            ):
                with self.subTest(name=name):
                    path = Path(tmp) / name
                    path.write_text(text, encoding="utf-8")
                    stale, _matched = _stale_counts([path])
                    self.assertTrue(stale, text)

    def test_a_current_count_and_a_dated_amendment_note_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rulebook.md"
            path.write_text(
                "The 15-tag vocabulary, 14 UUID tags.\n\n"
                "**§1 amended 2026-11-30 (x):** the tag count moves from 11 to 12 (11 UUID tags plus `FEAT`),\n"
                "the 12-tag vocabulary.\n\nThe 15 reference tags.\n",
                encoding="utf-8",
            )
            stale, matched = _stale_counts([path])

        self.assertEqual(stale, [])
        self.assertEqual(matched, 4)  # "15-tag vocabulary" is both a tag-vocabulary and an N-tag phrase


if __name__ == "__main__":
    unittest.main()
