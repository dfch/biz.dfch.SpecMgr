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

# pylint: disable=protected-access  # these tests inspect the private normalization cache on purpose

"""Tests for the normalization fast path of `models/md/_markdown.py` (feat-286, DEC 3c744957).

Two mechanisms make a parse cheap without changing its result:

- `format_text` answers from a bounded, process-wide normalization cache; every normalized output
  is recorded as its own normalization (``mdformat`` output is idempotent);
- `consume_leading_lines` normalizes the rest of a text it hands on by line operations (dedent,
  leading blank lines removed, one final newline) instead of an ``mdformat`` render.

Both rely on properties of ``mdformat`` output. The corpus tests below check those properties on
every hand-off and every render of the frozen parse-performance corpus (all fixtures up to
60,000 bytes; the two largest feature READMEs are covered by the parse-result goldens of
``tests/test_parse_perf_golden.py``): each render-free rest must equal an uncached render of the
same lines, and each render's output must render to itself.
"""

from __future__ import annotations

import importlib
import json
import unittest
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from unittest import mock

import mdformat

from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.models.md import _markdown
from biz.dfch.specmgr.models.md._markdown import consume_leading_lines, format_text

#: The repository root (this file lives at ``tests/models/md/``).
_REPO_ROOT = Path(__file__).resolve().parents[3]
_CORPUS_DIR = _REPO_ROOT / "tests" / "fixtures" / "parse-perf"

#: Corpus fixtures up to this size are checked hand-off by hand-off (the check renders every rest).
_MAX_CHECKED_BYTES = 60_000

#: The `models/md` modules that import `consume_leading_lines` by name.
_HAND_OFF_MODULES = (
    "_markdown",
    "markdown_str",
    "markdown_section",
    "markdown_paragraph",
    "markdown_list_item",
)


def _render(text: str) -> str:
    """An uncached ``mdformat`` render with the engine's own options."""
    result = mdformat.text(text, options=_markdown._MDFORMAT_OPTIONS, extensions=_markdown._MDFORMAT_EXTENSIONS)
    return result


class TestNormalizationCache(unittest.TestCase):
    """`format_text` answers repeated texts from a bounded cache with unchanged results."""

    def setUp(self) -> None:
        """Run every test against a fresh, empty cache."""
        patchers = [
            mock.patch.object(_markdown, "_normalization_cache", OrderedDict()),
            mock.patch.object(_markdown, "_normalization_cache_chars", 0),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_result_equals_an_uncached_render(self) -> None:
        """A first and a repeated call both return the render."""
        text = "# Title\n\n\n* a\n* b\n"
        self.assertEqual(_render(text), format_text(text))
        self.assertEqual(_render(text), format_text(text))

    def test_output_is_recorded_as_its_own_normalization(self) -> None:
        """After one render, the normalized output is answered from the cache without rendering."""
        normalized = format_text("# Title\n\n\n* a\n")
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            self.assertEqual(normalized, format_text(normalized))

    def test_a_non_normalized_text_never_passes_the_precondition(self) -> None:
        """A cached non-normalized input maps to its normalized form, so `text == format_text(text)` stays false."""
        text = "# Title\n\n\n* a\n"
        format_text(text)
        self.assertNotEqual(text, format_text(text))

    def test_cache_is_bounded_and_evicts_least_recently_used(self) -> None:
        """Past the character bound the oldest entries go; the total stays within the bound."""
        with mock.patch.object(_markdown, "_NORMALIZATION_CACHE_MAX_CHARS", 100):
            texts = [f"paragraph number {index:03d}\n" for index in range(20)]
            for text in texts:
                format_text(text)
            self.assertLessEqual(_markdown._normalization_cache_chars, 100)
            self.assertNotIn(texts[0], _markdown._normalization_cache)
            self.assertIn(texts[-1], _markdown._normalization_cache)
            self.assertEqual(
                _markdown._normalization_cache_chars,
                sum(
                    len(key) + (0 if value is key else len(value))
                    for key, value in _markdown._normalization_cache.items()
                ),
            )


class TestRenderFreeHandOff(unittest.TestCase):
    """`consume_leading_lines` returns what a render of the rest would return, without rendering."""

    def test_list_item_continuation_is_dedented(self) -> None:
        """A list item's indented notes paragraph is handed on dedented, like a render does."""
        text = "- item text\n\n  Notes paragraph,\n  second line.\n"
        rest, consumed = consume_leading_lines(text, 1)
        self.assertEqual(_render("\n".join(text.splitlines()[1:])), rest)
        self.assertEqual("Notes paragraph,\nsecond line.\n", rest)
        self.assertEqual(2, consumed)

    def test_rest_is_recorded_as_normalized(self) -> None:
        """The handed-on rest passes the next precondition check without a render."""
        rest, _ = consume_leading_lines("# Title\n\nParagraph one.\n\nParagraph two.\n", 1)
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            self.assertEqual(rest, format_text(rest))

    def test_hand_off_does_not_render(self) -> None:
        """No `mdformat` render happens inside the hand-off itself."""
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            rest, consumed = consume_leading_lines("# Title\n\nParagraph.\n", 1)
        self.assertEqual(("Paragraph.\n", 2), (rest, consumed))


class TestFastPathMatchesRendersOnTheCorpus(unittest.TestCase):
    """Every hand-off and every render of a corpus parse satisfies the properties the fast path relies on."""

    def _check(self, name: str) -> None:
        """Parse one fixture with checking wrappers around the hand-off and the render."""
        entry = next(
            e for e in json.loads((_CORPUS_DIR / "MANIFEST.json").read_text(encoding="utf-8")) if e["name"] == name
        )
        text = (_CORPUS_DIR / entry["file"]).read_text(encoding="utf-8")
        hand_offs = {"count": 0}
        original_hand_off = _markdown.consume_leading_lines
        original_render = mdformat.text

        def checking_hand_off(source: str, count: int) -> tuple[str, int]:
            rest, consumed = original_hand_off(source, count)
            lines = source.splitlines()[count:]
            expected = _render("\n".join(lines)) if lines else ""
            self.assertEqual(expected, rest, f"{name}: render-free rest differs from a render")
            hand_offs["count"] += 1
            return rest, consumed

        def checking_render(md: str, *args, **kwargs) -> str:
            output = original_render(md, *args, **kwargs)
            self.assertEqual(output, original_render(output, *args, **kwargs), f"{name}: render is not idempotent")
            return output

        patchers = [
            mock.patch.object(
                importlib.import_module(f"biz.dfch.specmgr.models.md.{module}"),
                "consume_leading_lines",
                checking_hand_off,
            )
            for module in _HAND_OFF_MODULES
        ]
        patchers += [
            mock.patch.object(_markdown, "_normalization_cache", OrderedDict()),
            mock.patch.object(_markdown, "_normalization_cache_chars", 0),
            mock.patch.object(mdformat, "text", checking_render),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        outcome = validate(type=entry["type"], content=text, full=True)
        self.assertTrue(outcome.valid, outcome.errors)
        self.assertGreater(hand_offs["count"], 0)


def _make_corpus_test(name: str) -> Callable[[TestFastPathMatchesRendersOnTheCorpus], None]:
    """Build the test method of one fixture."""

    def test(self: TestFastPathMatchesRendersOnTheCorpus) -> None:
        self._check(name)

    test.__doc__ = f"Fixture {name}: every hand-off equals a render, every render is idempotent."
    return test


for _entry in json.loads((_CORPUS_DIR / "MANIFEST.json").read_text(encoding="utf-8")):
    if _entry["bytes"] <= _MAX_CHECKED_BYTES:
        setattr(
            TestFastPathMatchesRendersOnTheCorpus,
            f"test_fast_path__{_entry['name'].replace('-', '_')}",
            _make_corpus_test(_entry["name"]),
        )


if __name__ == "__main__":
    unittest.main()
