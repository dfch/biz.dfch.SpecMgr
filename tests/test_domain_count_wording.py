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

"""The domain, tag and palette counts stated in the ``src/`` docstrings and comments match the code (feat-275-svg Task 180.145).

Every new domain changes several counts the docstrings state in words or digits: the whole-body domains
(``WHOLE_BODY_DOMAINS``), the language-aware (i18n-eligible) domains (``LANGUAGE_AWARE_DOMAINS``), the UUID
domains (``UUID_DOMAINS``), the reference-graph domain order (``_DOMAIN_ORDER``), its palette (``_PALETTE``)
and the reference tags (``REFERENCE_TYPES``; the UUID tags without ``FEAT``). This test scans every ``.py``
file under ``src/`` for the phrases that state one of these counts and fails, naming the file and the line,
when the stated count differs from the code -- so the next domain cannot leave a docstring stale. Historical
statements (what an earlier feature changed) must not use these phrases with a number; a phrase that is
deliberately about another set (``markdown i18n-eligible``) carries no number and is not matched.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from biz.dfch.specmgr.general.models.reference_graph import _DOMAIN_ORDER, _PALETTE
from biz.dfch.specmgr.general.tools._domains import FEAT, UUID_DOMAINS, WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools._language_guard import LANGUAGE_AWARE_DOMAINS
from biz.dfch.specmgr.general.tools._references import REFERENCE_TYPES

_SRC_ROOT = Path(__file__).resolve().parents[1] / "src" / "biz" / "dfch" / "specmgr"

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
)


def _value(count: str) -> int:
    """The integer a matched count spells (digits or an English number word)."""
    result = int(count) if count.isdigit() else _WORDS[count.lower()]
    return result


def _normalized(text: str) -> str:
    """The text with comment markers dropped and every whitespace run collapsed to one space."""
    result = " ".join(re.sub(r"(?m)^\s*#:?", " ", text).split())
    return result


class TestStatedCountsMatchTheCode(unittest.TestCase):
    """Every count phrase in a ``src/`` docstring or comment states the current count."""

    def test_the_code_counts_are_the_feat_275_ones(self) -> None:
        # the anchor: a domain added later changes these numbers and, through the scan, every stale docstring
        self.assertEqual(len(WHOLE_BODY_DOMAINS), 15)
        self.assertEqual(len(LANGUAGE_AWARE_DOMAINS), 14)
        self.assertEqual(len(UUID_DOMAINS), 14)
        self.assertEqual(len(_DOMAIN_ORDER), 15)
        self.assertEqual(len(_PALETTE), 16)
        self.assertEqual(len(REFERENCE_TYPES), 12)
        self.assertIn(FEAT, REFERENCE_TYPES)

    def test_every_stated_count_matches(self) -> None:
        stale: list[str] = []
        matched = 0
        for path in sorted(_SRC_ROOT.rglob("*.py")):
            text = _normalized(path.read_text(encoding="utf-8"))
            for description, pattern, expected in _RULES:
                for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                    matched += 1
                    if _value(match.group("count")) != expected:
                        stale.append(
                            f"{path.relative_to(_SRC_ROOT)}: {description}: {match.group(0)!r} (the code has {expected})"
                        )

        self.assertEqual(stale, [])
        self.assertGreater(matched, 20)  # the scan finds the phrases at all


if __name__ == "__main__":
    unittest.main()
