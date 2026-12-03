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

# pylint: disable=protected-access  # these tests inspect the private normalization caches on purpose

"""Tests for the normalization fast path of `models/md/_markdown.py` (feat-286, DEC 3c744957).

Three mechanisms make a parse cheap without changing its result:

- `format_text` answers from a bounded, process-wide cache of computed renders;
- `is_normalized`, the precondition check of the engine, also answers from a bounded set of texts
  the engine knows to be normalized without a render (every render's output, since ``mdformat``
  output is idempotent, and every rest handed on by `consume_leading_lines`);
- `consume_leading_lines` normalizes the rest of a text it hands on by line operations (leading
  blank lines removed, a list item continuation's margin removed, one final newline) instead of an
  ``mdformat`` render, except for the indented rests that line operations cannot reproduce.

The hand-off relies on properties of ``mdformat`` output. The table-driven tests compare it with an
uncached render for every edge case at a block-boundary cut, as the engine's callers make them, and
the corpus tests check every hand-off and every render of the frozen parse-performance corpus (all
fixtures up to 60,000 bytes, parsed by the model-level ``parse_<d>`` with `VERIFY_HAND_OFFS` on; the
two largest feature READMEs are covered by the parse-result goldens of
``tests/test_parse_perf_golden.py``).
"""

from __future__ import annotations

import importlib
import json
import random
import threading
import unittest
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from unittest import mock

import mdformat

from biz.dfch.specmgr.models.md import _markdown
from biz.dfch.specmgr.models.md._markdown import (
    clear_normalization_cache,
    consume_leading_lines,
    format_text,
    is_normalized,
)
from tests.test_parse_perf_golden import _parse_fn
from tests.test_parse_perf_golden import _walk as _golden_walk

#: The repository root (this file lives at ``tests/models/md/``).
_REPO_ROOT = Path(__file__).resolve().parents[3]
_CORPUS_DIR = _REPO_ROOT / "tests" / "fixtures" / "parse-perf"

#: Corpus fixtures up to this size are checked hand-off by hand-off (the check renders every rest).
_MAX_CHECKED_BYTES = 60_000

#: The `models/md` modules that import `consume_leading_lines` by name and call it.
_HAND_OFF_MODULES = (
    "markdown_str",
    "markdown_section",
    "markdown_paragraph",
    "markdown_list_item",
)


def _render(text: str) -> str:
    """An uncached ``mdformat`` render with the engine's own options."""
    result = mdformat.text(text, options=_markdown._MDFORMAT_OPTIONS, extensions=_markdown._MDFORMAT_EXTENSIONS)
    return result


def _held_chars(lru: _markdown._TextLru) -> int:
    """The characters an LRU holds, recomputed from its entries."""
    result = sum(_markdown._TextLru.size(key, value) for key, value in lru.entries.items())
    return result


def _node_records(document: object) -> list[list]:
    """Every node's golden record of a parsed document (class, _path, _line, _value)."""
    result: list[list] = []
    _golden_walk(document, result)
    return result


class _ColdCacheTestCase(unittest.TestCase):
    """Runs every test against empty caches, and leaves them empty."""

    def setUp(self) -> None:
        """Empty both caches before and after the test."""
        clear_normalization_cache()
        self.addCleanup(clear_normalization_cache)


class TestNormalizationCache(_ColdCacheTestCase):
    """`format_text` answers repeated texts from a bounded cache of computed renders."""

    def test_result_equals_an_uncached_render(self) -> None:
        """A first and a repeated call both return the render."""
        text = "# Title\n\n\n* a\n* b\n"
        self.assertEqual(_render(text), format_text(text))
        self.assertEqual(_render(text), format_text(text))

    def test_repeated_input_is_not_rendered_again(self) -> None:
        """The second call for the same input is a cache hit."""
        text = "# Title\n\n\n* a\n"
        expected = format_text(text)
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            self.assertEqual(expected, format_text(text))

    def test_normalized_input_is_stored_once(self) -> None:
        """S1: an input that renders to itself is its own cached value -- one object, counted once."""
        text = "# Title\n\nParagraph.\n"
        result = format_text(text)
        self.assertIs(text, result)
        self.assertIs(text, _markdown._normalization_cache.entries[text])
        self.assertEqual(len(text), _markdown._normalization_cache.chars)
        self.assertNotIn(text, _markdown._known_normalized.entries)

    def test_clear_empties_both_structures(self) -> None:
        """S2: `clear_normalization_cache` empties the cache and the known-normalized set, counters included."""
        format_text("# Title\n\n\n* a\n")
        consume_leading_lines("# Title\n\nParagraph.\n", 1)
        self.assertGreater(_markdown._normalization_cache.chars, 0)
        self.assertGreater(_markdown._known_normalized.chars, 0)
        clear_normalization_cache()
        for lru in (_markdown._normalization_cache, _markdown._known_normalized):
            self.assertEqual({}, dict(lru.entries))
            self.assertEqual(0, lru.chars)

    def test_cache_is_bounded_and_evicts_least_recently_used(self) -> None:
        """Past the character bound the oldest entries go; the total stays within the bound."""
        with mock.patch.object(_markdown._normalization_cache, "max_chars", 100):
            texts = [f"paragraph number {index:03d}\n" for index in range(20)]
            for text in texts:
                format_text(text)
            cache = _markdown._normalization_cache
            self.assertLessEqual(cache.chars, 100)
            self.assertNotIn(texts[0], cache.entries)
            self.assertIn(texts[-1], cache.entries)
            self.assertEqual(_held_chars(cache), cache.chars)

    def test_known_set_is_bounded_and_evicts_least_recently_used(self) -> None:
        """The known-normalized set is bounded by characters the same way."""
        with mock.patch.object(_markdown._known_normalized, "max_chars", 100):
            rests = [consume_leading_lines(f"# T\n\nparagraph number {index:03d}\n", 1)[0] for index in range(20)]
            known = _markdown._known_normalized
            self.assertLessEqual(known.chars, 100)
            self.assertNotIn(rests[0], known.entries)
            self.assertIn(rests[-1], known.entries)
            self.assertEqual(_held_chars(known), known.chars)

    def test_entry_over_the_bound_is_not_stored(self) -> None:
        """I3 (second review): an entry larger than the bound is not stored, and evicts nothing."""
        for label, lru in (("cache", _markdown._normalization_cache), ("known", _markdown._known_normalized)):
            with self.subTest(lru=label):
                with mock.patch.object(lru, "max_chars", 50):
                    lru.put("small\n", "small\n")
                    big = "x" * 200 + "\n"
                    lru.put(big, big)
                    self.assertEqual(["small\n"], list(lru.entries))
                    self.assertEqual(len("small\n"), lru.chars)
                    self.assertIsNone(lru.get(big))
                    lru.clear()

    def test_oversized_text_is_rendered_but_not_cached(self) -> None:
        """I3: `format_text` of a text larger than the bound returns the render and keeps no copy of it."""
        with (
            mock.patch.object(_markdown._normalization_cache, "max_chars", 100),
            mock.patch.object(_markdown._known_normalized, "max_chars", 100),
        ):
            text = "# Title\n\n\n" + "word " * 60 + "\n"
            self.assertEqual(_render(text), format_text(text))
            self.assertEqual(0, _markdown._normalization_cache.chars)
            self.assertEqual(0, _markdown._known_normalized.chars)

    def test_concurrent_format_and_evict_keep_the_accounting_exact(self) -> None:
        """G3: many threads rendering, handing off and evicting leave both counters equal to the held text."""
        errors: list[BaseException] = []

        def work(seed: int) -> None:
            try:
                for index in range(150):
                    number = (seed * 7 + index) % 40
                    text = f"# Title {number}\n\n\n* item {number}\n* other {index % 5}\n"
                    normalized = format_text(text)
                    self.assertTrue(is_normalized(normalized))
                    rest, _ = consume_leading_lines(normalized, 1)
                    self.assertTrue(is_normalized(rest))
            except BaseException as error:  # pylint: disable=broad-exception-caught  # re-raised below
                errors.append(error)

        with (
            mock.patch.object(_markdown._normalization_cache, "max_chars", 600),
            mock.patch.object(_markdown._known_normalized, "max_chars", 400),
        ):
            threads = [threading.Thread(target=work, args=(seed,)) for seed in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual([], errors)
            for lru in (_markdown._normalization_cache, _markdown._known_normalized):
                self.assertEqual(_held_chars(lru), lru.chars)
                self.assertLessEqual(lru.chars, lru.max_chars)


class TestKnownNormalized(_ColdCacheTestCase):
    """G2: engine-asserted facts answer the precondition check only, never `format_text`."""

    def test_a_non_normalized_text_never_passes_the_precondition(self) -> None:
        """A non-normalized input stays non-normalized, cached or not."""
        text = "# Title\n\n\n* a\n"
        self.assertFalse(is_normalized(text))
        self.assertFalse(is_normalized(text))

    def test_render_output_passes_the_precondition_without_a_render(self) -> None:
        """The output of a render is known to be normalized (idempotence)."""
        normalized = format_text("# Title\n\n\n* a\n")
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            self.assertTrue(is_normalized(normalized))

    def test_hand_off_rest_passes_the_precondition_without_a_render(self) -> None:
        """A handed-on rest is known to be normalized."""
        rest, _ = consume_leading_lines("# Title\n\nParagraph one.\n\nParagraph two.\n", 1)
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            self.assertTrue(is_normalized(rest))

    def test_format_text_never_returns_an_unrendered_rest(self) -> None:
        """`format_text` renders a handed-on rest instead of answering from the known set."""
        rest, _ = consume_leading_lines("# Title\n\nParagraph one.\n\nParagraph two.\n", 1)
        expected = _render(rest)
        with mock.patch.object(mdformat, "text", wraps=mdformat.text) as render:
            self.assertEqual(expected, format_text(rest))
        self.assertEqual(1, render.call_count)

    def test_format_text_never_returns_an_unrendered_output(self) -> None:
        """`format_text` of an earlier output is rendered too: only renders of the very input are cached."""
        normalized = format_text("# Title\n\n\n* a\n")
        with mock.patch.object(mdformat, "text", wraps=mdformat.text) as render:
            self.assertEqual(normalized, format_text(normalized))
        self.assertEqual(1, render.call_count)


#: A loose ordered list of more than nine items as ``mdformat`` renders it: zero-padded markers,
#: so the content of every item is indented by four (the notes of item 01).
_PADDED_LOOSE_LIST = (
    "01. item 1\n\n    notes of item 1\n\n" + "".join(f"{i:02d}. item {i}\n\n" for i in range(2, 12))[:-1]
)

#: G1 -- ``(name, text, count)``: a normalized text and a block-boundary cut of it, as the engine's
#: callers make them (after a heading, a paragraph, a list item's own paragraph, or a whole block).
_BLOCK_BOUNDARY_CUTS: tuple[tuple[str, str, int], ...] = (
    ("whitespace-only line in a fence, top level", "# T\n\n```\na\n   \nb\n```\n", 1),
    ("whitespace-only line in an HTML comment, top level", "# T\n\n<!--\nx\n   \ny\n-->\n", 1),
    ("whitespace-only line in a fence, list continuation", "- a\n\n  ```\n  x\n     \n  y\n  ```\n", 1),
    ("whitespace-only line in an HTML comment, list continuation", "- a\n\n  <!--\n  x\n     \n  y\n  -->\n", 1),
    ("one-line HTML comment in a list continuation", "- a\n\n  <!-- note -->\n\n  notes\n", 1),
    ("fenced code in a list continuation", "- a\n\n  ```python\n  x = 1\n\n  y\n  ```\n", 1),
    ("fenced code after notes in a list continuation", "- a\n\n  notes\n\n  ```\n  code\n  ```\n", 1),
    ("nested list in a list continuation", "- a\n\n  notes\n\n  - b\n  - c\n", 1),
    ("nested list with its own notes", "- a\n\n  - b\n\n    nested notes\n\n  - c\n", 1),
    ("block quote in a list continuation", "- a\n\n  > q\n  > r\n", 1),
    ("ordered list cut mid-list", "1. a\n2. b\n3. c\n", 1),
    ("zero-padded ordered list cut before item 02", "".join(f"{i:02d}. item\n" for i in range(1, 12)), 1),
    ("zero-padded ordered list cut before item 10", "".join(f"{i:02d}. item\n" for i in range(1, 12)), 9),
    ("marker width 2, notes indented by 3", "1. a\n\n   notes\n", 1),
    ("marker width 3, notes indented by 4", "10. a\n\n    notes\n", 1),
    ("zero-padded loose list cut after item 01 and its notes", _PADDED_LOOSE_LIST, 4),
    (
        "zero-padded loose list cut before item 10",
        _PADDED_LOOSE_LIST,
        _PADDED_LOOSE_LIST.splitlines().index("10. item 10"),
    ),
    ("item 01 of a zero-padded list, as its caller renders it alone", "1. item 1\n\n   notes of item 1\n", 1),
    ("marker width 4, notes indented by 5", "100. a\n\n     notes\n", 1),
    ("loose bullet list cut after the first item", "- a\n\n- b\n\n- c\n", 1),
    ("block quote, top level", "# T\n\n> quote\n> more\n", 1),
    ("section body with a sub-section", "## A\n\ntext\n\n### B\n\nmore\n", 1),
    ("empty rest: count at the end", "# T\n\nParagraph.\n", 3),
    ("empty rest: count past the end", "# T\n\nParagraph.\n", 7),
    ("empty text", "", 0),
)

#: ``(name, text, count)``: cuts that are not block boundaries. No caller makes them, and a
#: render-free rest cannot match a render there: a render re-reads the cut-open block (e.g. the
#: lines after a cut inside a fence are a paragraph plus a new, empty fence to ``mdformat``).
_NON_BOUNDARY_CUTS: tuple[tuple[str, str, int], ...] = (
    ("inside a fenced code block, top level", "# T\n\n```\na\n   \nb\n```\n", 3),
    ("inside a fenced code block, list continuation", "- a\n\n  ```\n  x\n  y\n  ```\n", 3),
    ("inside a multi-line HTML comment", "# T\n\n<!--\nx\n   \ny\n-->\n", 3),
)


class TestHandOffMatchesRenders(_ColdCacheTestCase):
    """G1: the render-free hand-off equals an uncached render at every block-boundary cut."""

    def test_block_boundary_cuts(self) -> None:
        """Each case's rest equals the render of the same lines, and `consumed` is the line-count delta."""
        for name, text, count in _BLOCK_BOUNDARY_CUTS:
            with self.subTest(case=name):
                self.assertEqual(text, _render(text), "the test text itself must be normalized")
                lines = text.splitlines()[count:]
                expected = _render("\n".join(lines)) if lines else ""
                with mock.patch.object(_markdown, "VERIFY_HAND_OFFS", True):
                    rest, consumed = consume_leading_lines(text, count)
                self.assertEqual(expected, rest)
                self.assertEqual(len(text.splitlines()) - len(rest.splitlines()), consumed)

    def test_whitespace_only_rest(self) -> None:
        """A rest of whitespace-only lines is empty, as its render (no normalized text ends this way)."""
        text = "Paragraph.\n\n   \n  \n"
        self.assertEqual(("", 4), consume_leading_lines(text, 1))
        self.assertEqual("", _render("\n".join(text.splitlines()[1:])))

    def test_whitespace_only_lines_are_kept(self) -> None:
        """E1: a whitespace-only line inside a fence or a comment is not emptied."""
        self.assertEqual("```\na\n   \nb\n```\n", consume_leading_lines("# T\n\n```\na\n   \nb\n```\n", 1)[0])
        self.assertEqual("```\nx\n   \ny\n```\n", consume_leading_lines("- a\n\n  ```\n  x\n     \n  y\n  ```\n", 1)[0])

    def test_non_boundary_cuts_do_not_match(self) -> None:
        """Documents the limit of the line operations: a cut inside a block differs from a render."""
        for name, text, count in _NON_BOUNDARY_CUTS:
            with self.subTest(case=name):
                lines = text.splitlines()[count:]
                self.assertNotEqual(_render("\n".join(lines)), consume_leading_lines(text, count)[0])

    def test_list_item_continuation_is_dedented(self) -> None:
        """A list item's indented notes paragraph is handed on dedented, like a render does."""
        text = "- item text\n\n  Notes paragraph,\n  second line.\n"
        rest, consumed = consume_leading_lines(text, 1)
        self.assertEqual(_render("\n".join(text.splitlines()[1:])), rest)
        self.assertEqual("Notes paragraph,\nsecond line.\n", rest)
        self.assertEqual(2, consumed)

    def test_hand_off_does_not_render(self) -> None:
        """No `mdformat` render happens inside a line-operation hand-off."""
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            self.assertEqual(("Paragraph.\n", 2), consume_leading_lines("# Title\n\nParagraph.\n", 1))
            self.assertEqual(("notes\n", 2), consume_leading_lines("- a\n\n  notes\n", 1))

    def test_rests_line_operations_cannot_reproduce_are_rendered(self) -> None:
        """A margin of four or more, or an HTML-looking line in an indented rest, is rendered."""
        for text in ("10. a\n\n    notes\n", "- a\n\n  <!-- note -->\n\n  notes\n"):
            with self.subTest(text=text):
                with mock.patch.object(mdformat, "text", wraps=mdformat.text) as render:
                    rest, _ = consume_leading_lines(text, 1)
                self.assertEqual(1, render.call_count)
                self.assertEqual(_render("\n".join(text.splitlines()[1:])), rest)


#: The line separators other than ``\n`` that `str.splitlines` honours (``\r`` and ``\r\n`` included).
_FOREIGN_LINE_SEPARATORS = ("\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", " ", " ")

#: E1 (second review) -- ``(name, text, count)``: block-boundary cuts whose rest an ``mdformat``
#: render changes because of what the cut removed, so line operations cannot reproduce it.
_CONTEXT_DEPENDENT_CUTS: tuple[tuple[str, str, int], ...] = (
    ("second of two adjacent bullet lists", "- a\n\n* b\n", 1),
    ("second of three adjacent bullet lists", "- a\n\n* b\n\n- c\n", 1),
    ("second adjacent bullet list cut mid-list", "- a\n\n* b\n* c\n", 3),
    ("second adjacent bullet list in a list continuation", "- x\n\n  - a\n\n  * b\n", 3),
    ("second of two adjacent ordered lists", "1. a\n2. b\n\n1) c\n2) d\n", 2),
    ("second adjacent ordered list cut mid-list", "1. a\n2. b\n\n1) c\n2) d\n", 4),
    ("second adjacent loose bullet list", "- a\n\n* b\n\n* c\n", 1),
    ("a reference definition whose reference was cut off", "see [foo][x]\n\n## S\n\npara\n\n[x]: http://u\n", 1),
    ("only the reference definition left", "see [foo][x]\n\n## S\n\npara\n\n[x]: http://u\n", 5),
    ("a reference definition and its reference", "# T\n\nsee [foo][x]\n\n[x]: http://u\n", 1),
)


class TestContextDependentRestsAreRendered(_ColdCacheTestCase):
    """E1 (second review): a rest that a render changes because of the cut-off part is rendered.

    ``mdformat`` alternates the marker of adjacent lists (``-``/``*``, ``.``/``)``), so the second of
    two adjacent lists, cut off from the first, renders with the first list's marker; it moves
    reference definitions to the end of the document and drops the unused ones; and it reads
    ``str.splitlines`` separators other than ``\\n`` as part of a line. Such a rest is rendered, so
    every rest equals its render and is normalized on its own: the precondition holds without the
    known-normalized set.
    """

    def _assert_rest_is_the_render(self, text: str, count: int) -> None:
        """The rest equals the render of the same lines, is normalized on its own, and verify mode agrees."""
        lines = text.splitlines()[count:]
        expected = _render("\n".join(lines)) if lines else ""
        with mock.patch.object(_markdown, "VERIFY_HAND_OFFS", True):
            rest, consumed = consume_leading_lines(text, count)
        self.assertEqual(expected, rest)
        self.assertEqual(rest, _render(rest), "the rest must be normalized on its own")
        self.assertEqual(len(text.splitlines()) - len(rest.splitlines()), consumed)

    def test_context_dependent_cuts(self) -> None:
        """Adjacent lists and reference definitions: the rest is the render."""
        for name, text, count in _CONTEXT_DEPENDENT_CUTS:
            with self.subTest(case=name):
                self.assertEqual(text, _render(text), "the test text itself must be normalized")
                self._assert_rest_is_the_render(text, count)

    def test_foreign_line_separators(self) -> None:
        """A trailing space before a line separator other than ``\\n``: the rest is the render."""
        for separator in _FOREIGN_LINE_SEPARATORS:
            with self.subTest(separator=separator):
                text = format_text(f"# T\n\nline {separator}more\n")
                self._assert_rest_is_the_render(text, 1)


#: E2 (second review) -- ``(name, raw text, line of the cut)``: `MarkdownSection.get_extent` stops at
#: any heading of its level or higher, also one nested in a list item's continuation, so its caller
#: cuts inside the container. The raw text is normalized first; the cut is the nested heading's line.
_MID_CONTAINER_CUTS: tuple[tuple[str, str, str], ...] = (
    ("nested ATX heading", "- a\n\n  ## H\n\n  text\n\n- b\n", "  ## H"),
    ("nested setext heading", "- a\n\n  Setext\n  ======\n\n  text\n\n- b\n", "  # Setext"),
    ("nested ATX heading, no list item after it", "- a\n\n  ## H\n\n  text\n", "  ## H"),
    ("heading in a nested item, inside a margin", "- x\n\n  - a\n\n    ## H\n\n    t\n\n  - b\n", "    ## H"),
)


class TestMidContainerCutsAreRendered(_ColdCacheTestCase):
    """E2 (second review): a rest whose first line is indented beyond its margin is rendered, as before feat-286."""

    def test_mid_container_cuts(self) -> None:
        """The rest equals the render of the same lines (the pre-fix hand-off), indentation removed."""
        for name, raw, cut_line in _MID_CONTAINER_CUTS:
            with self.subTest(case=name):
                text = _render(raw)
                count = text.splitlines().index(cut_line)
                expected = _render("\n".join(text.splitlines()[count:]))
                with mock.patch.object(_markdown, "VERIFY_HAND_OFFS", True):
                    rest, _ = consume_leading_lines(text, count)
                self.assertEqual(expected, rest)
                self.assertFalse(rest.startswith(" "))

    def test_error_text_matches_the_pre_fix_engine(self) -> None:
        """A heading nested in a `set` item's notes: the left-over text is quoted unindented, as before feat-286."""
        example = (_REPO_ROOT / "src/biz/dfch/specmgr/set/data/set_example.md").read_text(encoding="utf-8")
        notes = "  off against power output.\n"
        self.assertIn(notes, example)
        text = example.replace(notes, notes + "\n  ## Nested heading\n\n  nested text\n", 1)
        with self.assertRaises(AssertionError) as raised:
            _parse_fn("set")(text)
        self.assertIn(
            "starting at line 33 of the normalized body:\n## Nested heading\n\nnested text\n", str(raised.exception)
        )


class TestRenderOutputWithForeignSeparators(_ColdCacheTestCase):
    """A render output is known to be normalized only when ``mdformat`` is idempotent on it.

    ``mdformat`` is not idempotent on a block quote holding a line separator other than ``\\n``:
    its block-quote renderer splits the line there, and the next render strips the trailing space
    it left. Such an output must not pass the precondition from the known-normalized set, as it
    did not before feat-286.
    """

    def test_non_idempotent_output_fails_the_precondition(self) -> None:
        """The precondition on such an output renders it and fails, as an uncached check does."""
        for separator in _FOREIGN_LINE_SEPARATORS[1:]:
            with self.subTest(separator=separator):
                clear_normalization_cache()
                output = format_text(f"> quoted {separator}after\n")
                self.assertNotEqual(output, _render(output), "the case must be non-idempotent")
                self.assertFalse(is_normalized(output))


def _example(doc_type: str) -> str:
    """The packaged example document of a domain."""
    result = (_REPO_ROOT / f"src/biz/dfch/specmgr/{doc_type}/data/{doc_type}_example.md").read_text(encoding="utf-8")
    return result


def _mutated(doc_type: str, old: str, new: str) -> str:
    """The packaged example of a domain with the first ``old`` replaced by ``new``."""
    text = _example(doc_type)
    assert old in text, (doc_type, old)
    result = text.replace(old, new, 1)
    return result


_SET_NOTES = "  off against power output.\n"

#: ``(name, type, text)``: whole documents whose parse hands on the rests of E1 and E2 (second
#: review), plus plain examples of other types. Some fail to parse, by design: their error text
#: must not depend on the caches either.
_EVICTION_DOCUMENTS: tuple[tuple[str, str, str], ...] = (
    ("req adjacent tags", "req", _mutated("req", "- Vehicles\n", "- Vehicles\n\n* Adjacent tag\n* Second adjacent\n")),
    (
        "uc adjacent precondition",
        "uc",
        _mutated("uc", "\n### Success End Condition", "\n* Adjacent precondition\n\n### Success End Condition"),
    ),
    ("set adjacent items", "set", _mutated("set", "\n- UC 1c5da06e", "\n* UC 1c5da06e")),
    (
        "set nested heading in notes",
        "set",
        _mutated("set", _SET_NOTES, _SET_NOTES + "\n  ## Nested heading\n\n  text\n"),
    ),
    ("set setext heading in notes", "set", _mutated("set", _SET_NOTES, _SET_NOTES + "\n  Setext\n  ======\n")),
    (
        "feat adjacent requirement",
        "feat",
        _mutated("feat", "\n### Acceptance Criteria", "\n* REQ-003: adjacent list item.\n\n### Acceptance Criteria"),
    ),
    (
        "tsk adjacent ordered lists",
        "tsk",
        _mutated("tsk", "\n## Recent Updates", "\n1. a\n\n1) b\n\n## Recent Updates"),
    ),
    ("req foreign separator", "req", _mutated("req", "## Description\n\n", "## Description\n\nline  more\n\n")),
    ("dec plain", "dec", _example("dec")),
    ("sop plain", "sop", _example("sop")),
    ("vcr plain", "vcr", _example("vcr")),
    ("rsk plain", "rsk", _example("rsk")),
)


def _parse_outcome(doc_type: str, text: str) -> str:
    """The parse result as one comparable string: the model dump and every node's private record, or the error."""
    try:
        document = _parse_fn(doc_type)(text)
    except (AssertionError, ValueError) as error:
        result = f"{type(error).__name__}: {error}"
        return result
    result = json.dumps([document.model_dump(mode="json"), _node_records(document)], sort_keys=True)
    return result


class TestResultsDoNotDependOnTheCaches(_ColdCacheTestCase):
    """E1 (second review): with every known-normalized lookup missing, every parse gives the same result."""

    def test_known_normalized_set_misses_every_lookup(self) -> None:
        """Each document parses (or fails) identically with and without the known-normalized set."""
        for name, doc_type, text in _EVICTION_DOCUMENTS:
            with self.subTest(case=name):
                clear_normalization_cache()
                expected = _parse_outcome(doc_type, text)
                clear_normalization_cache()
                with mock.patch.object(_markdown._known_normalized, "get", return_value=None):
                    actual = _parse_outcome(doc_type, text)
                self.assertEqual(expected, actual)


#: The inline pieces the generated paragraphs are built from: non-ASCII text, trailing spaces, an
#: inline ``<``, tabs, escapes, a hard break, code, emphasis, a reference link and an autolink.
_WORDS = (
    "alpha",
    "beta",
    "Grüße",
    "naïve —",
    "x<y",
    "a | b | c",
    "`code`",
    "*em*",
    "1. not list",
    "\\*",
    "&amp;",
    "tab\there",
    "emoji 😀",
    "trail  ",
    "end\\",
    "[ref][r1]",
    "<https://e.x>",
    "ü nbsp",
)


class _DocumentGenerator:
    """Builds random markdown documents from the block kinds of the second review's fuzz (feat-286 G1).

    Paragraphs; fenced code with blank and whitespace-only lines; HTML comments; block quotes;
    thematic breaks; setext and ATX headings; pipe tables; indented code; link reference
    definitions; bullet and ordered lists (1- to 3-digit and zero-padded markers, ``.`` and ``)``),
    nested lists and adjacent lists; headings nested in a list item's continuation; and, rarely, a
    line separator other than ``\\n``.
    """

    def __init__(self, seed: int) -> None:
        """Create a generator with its own fixed-seed random source."""
        self.random = random.Random(seed)

    def paragraph(self) -> str:
        """One to three lines of random inline pieces."""
        lines = [
            " ".join(self.random.choice(_WORDS) for _ in range(self.random.randint(1, 4)))
            for _ in range(self.random.randint(1, 3))
        ]
        if self.random.random() < 0.03:
            lines[0] += " " + self.random.choice(_FOREIGN_LINE_SEPARATORS[1:]) + "after"
        result = "\n".join(lines)
        return result

    def list_block(self, depth: int) -> str:
        """A bullet or ordered list whose items hold a paragraph plus up to two nested blocks."""
        if self.random.random() < 0.4:
            bullet = self.random.choice("-*+")
            markers = [bullet] * self.random.randint(1, 3)
        else:
            start = self.random.choice([0, 1, 1, 7, 9, 98, 99, 100])
            delimiter = self.random.choice(".)")
            count = self.random.choice([1, 2, 3, 10, 11]) if depth == 0 else self.random.randint(1, 3)
            padded = self.random.random() < 0.2
            markers = [(f"{start + i:02d}" if padded else str(start + i)) + delimiter for i in range(count)]
        items = []
        for marker in markers:
            indent = " " * (len(marker) + 1)
            content = [self.paragraph()] + [self.block(depth + 1) for _ in range(self.random.randint(0, 2))]
            if self.random.random() < 0.1:
                content.append(self.random.choice(["## Nested", "Setext nested\n======", "### Deep"]))
            lines = "\n\n".join(content).split("\n")
            items.append(f"{marker} " + "\n".join([lines[0]] + [indent + line if line else "" for line in lines[1:]]))
        result = ("\n\n" if self.random.random() < 0.6 else "\n").join(items)
        return result

    def block(self, depth: int) -> str:
        """One random block; lists nest at most two levels deep."""
        kind = self.random.randint(0, 14 if depth < 2 else 9)
        if kind <= 1:
            result = self.paragraph()
        elif kind == 2:
            body = self.random.choice(["a\n   \nb", "x\n\n\ny", "\tz\n  w", "<div>", "   lead", " ", "", "a\n \n  \nb"])
            result = f"```{self.random.choice(['', 'python'])}\n{body}\n```"
        elif kind == 3:
            result = self.random.choice(
                ["<!-- c -->", "<!--\nx\n   \ny\n-->", "<!--\n  indented\n-->", "<!-- a\n\n b -->"]
            )
        elif kind == 4:
            result = "> " + self.paragraph().replace("\n", "\n> ")
        elif kind == 5:
            result = self.random.choice(["---", "***", "___"])
        elif kind == 6:
            result = f"Setext {self.random.choice(_WORDS)}\n{self.random.choice(['===', '---'])}"
        elif kind == 7:
            result = "| a | b |\n| - | - |\n| 1 | 2 |"
        elif kind == 8:
            result = "#" * self.random.randint(1, 6) + " H " + self.random.choice(_WORDS)
        elif kind == 9:
            result = "    indented code\n      more"
        elif kind == 10:
            result = "[r1]: https://example.com/" + self.random.choice(["a", "b c", "<x>"])
        elif kind == 11:
            result = self.list_block(depth) + "\n\n" + self.list_block(depth)
        else:
            result = self.list_block(depth)
        return result

    def document(self) -> str:
        """One to five top-level blocks."""
        result = "\n\n".join(self.block(0) for _ in range(self.random.randint(1, 5))) + "\n"
        return result


def _caller_cuts(text: str) -> list[int]:
    """The cuts the engine's callers make in a normalized text, as line counts.

    After every top-level block (the scalar-field loop, the own-block hand-offs) and after every
    top-level heading (a section's own heading), and before every heading at any depth
    (`MarkdownSection.get_extent` ends a section there, also inside a list item).
    """
    result: set[int] = set()
    depth = 0
    for token in _markdown.md.parse(text):
        if token.map and token.nesting >= 0 and depth == 0:
            result.add(token.map[1])
        if token.type == "heading_open":
            result.add(token.map[0])
        depth += token.nesting
    return sorted(result)


def _rendered_items(text: str) -> list[str]:
    """Every top-level list item of a normalized text, rendered alone as the list-item loop does."""
    result = []
    lines = text.splitlines()
    depth = 0
    for token in _markdown.md.parse(text):
        if token.type == "list_item_open" and depth == 1:
            result.append(_render("\n".join(lines[token.map[0] : token.map[1]])))
        depth += token.nesting
    return result


class TestHandOffProperty(_ColdCacheTestCase):
    """G1 (second review): every hand-off at a caller's cut of a generated document equals an uncached render.

    Deterministic (fixed seeds). Each document is normalized, cut where the engine's callers cut
    (`_caller_cuts`), and every list item is rendered alone, cut after its own paragraph and
    walked again, recursively, as `MarkdownListItem` hands on its notes. A text that is not
    normalized is skipped, as the engine's precondition rejects it.
    """

    #: Generated documents per test method; four methods, so ``pytest -n auto`` spreads them.
    DOCUMENTS = 80

    def _walk(self, text: str, depth: int, stats: Counter) -> None:
        """Check every caller cut of ``text``, then recurse into its list items' notes."""
        if _render(text) != text:
            stats["skipped"] += 1
            return
        for count in _caller_cuts(text):
            self._check(text, count, stats)
        if depth >= 3:
            return
        for item in _rendered_items(text):
            tokens = _markdown.md.parse(item)
            if len(tokens) >= 5 and tokens[2].type == "paragraph_open":
                count = tokens[2].map[1]
                rest = self._check(item, count, stats)
                if rest:
                    self._walk(rest, depth + 1, stats)

    def _check(self, text: str, count: int, stats: Counter) -> str:
        """Assert the hand-off equals an uncached render of the same lines; count render-free hand-offs."""
        lines = text.splitlines()[count:]
        expected = _render("\n".join(lines)) if lines else ""
        clear_normalization_cache()
        with mock.patch.object(_markdown, "format_text", wraps=_markdown.format_text) as render:
            rest, consumed = consume_leading_lines(text, count)
        self.assertEqual(expected, rest, f"cut {count} of {text!r}")
        self.assertEqual(len(text.splitlines()) - len(rest.splitlines()), consumed)
        stats["checked"] += 1
        stats["render_free"] += render.call_count == 0
        return rest

    def _run(self, seed: int) -> None:
        """Generate and check `DOCUMENTS` documents from ``seed``."""
        generator = _DocumentGenerator(seed)
        stats: Counter = Counter()
        for _ in range(self.DOCUMENTS):
            self._walk(_render(generator.document()), 0, stats)
        self.assertGreater(stats["checked"], 5 * self.DOCUMENTS)
        self.assertGreater(stats["render_free"], stats["checked"] // 2, "the property test must exercise the fast path")

    def test_seed_1(self) -> None:
        """Generated documents, seed 1."""
        self._run(1)

    def test_seed_2(self) -> None:
        """Generated documents, seed 2."""
        self._run(2)

    def test_seed_3(self) -> None:
        """Generated documents, seed 3."""
        self._run(3)

    def test_seed_4(self) -> None:
        """Generated documents, seed 4."""
        self._run(4)


class TestVerifyMode(_ColdCacheTestCase):
    """I2: `VERIFY_HAND_OFFS` checks every render-free rest against an uncached render."""

    def test_matching_hand_off_passes(self) -> None:
        """A block-boundary hand-off passes the check."""
        with mock.patch.object(_markdown, "VERIFY_HAND_OFFS", True):
            self.assertEqual(("Paragraph.\n", 2), consume_leading_lines("# Title\n\nParagraph.\n", 1))

    def test_mismatching_hand_off_raises(self) -> None:
        """A rest that differs from its render raises `AssertionError` naming the verify mode."""
        with mock.patch.object(_markdown, "VERIFY_HAND_OFFS", True):
            with self.assertRaisesRegex(AssertionError, "VERIFY_HAND_OFFS"):
                consume_leading_lines("# T\n\n```\na\n\nb\n```\n", 3)

    def test_off_by_default(self) -> None:
        """The verify mode is opt-in."""
        self.assertFalse(_markdown.VERIFY_HAND_OFFS)


class TestFastPathMatchesRendersOnTheCorpus(_ColdCacheTestCase):
    """Every hand-off and every render of a corpus parse satisfies the properties the fast path relies on."""

    def _check(self, name: str) -> None:
        """Parse one fixture with checking wrappers around the hand-off and the render, verify mode on."""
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
            expected = (
                original_render(
                    "\n".join(lines), options=_markdown._MDFORMAT_OPTIONS, extensions=_markdown._MDFORMAT_EXTENSIONS
                )
                if lines
                else ""
            )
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
            mock.patch.object(_markdown, "VERIFY_HAND_OFFS", True),
            mock.patch.object(mdformat, "text", checking_render),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        _parse_fn(entry["type"])(text)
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
