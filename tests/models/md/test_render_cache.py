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

# pylint: disable=protected-access  # these tests inspect the private render cache on purpose

"""Tests for the render cache of `models/md/_markdown.py` (feat-286, DEC 3c744957).

`format_text` memoizes `mdformat` renders: a bounded, process-wide, lock-guarded LRU maps an input
to the render computed from that exact input, and nothing else. Nothing about ``mdformat`` output
is assumed (it is not idempotent on every input: ``- ***`` renders as ``- ---``, which renders as
``---``), so every call returns the string an uncached render returns, and every parse result and
error text is the one of the engine before feat-286 (491b051d), whatever the cache holds.

The tests pin the cache mechanics (bound, eviction, oversize entries, thread accounting, no
duplicate copy), that `mdformat.text` is called in exactly one place, that `consume_leading_lines`
with `dedent=0` is exactly its pre-fix definition (a `format_text` render of the joined rest) and
with a `dedent` (feat-288) the render of the dedented rest, and that whole
documents -- among them the inputs the three reviews of the withdrawn render-free hand-off found --
parse identically with a cold cache, a warm cache, a one-character bound and concurrently. A
model-level property test (feat-288) parses generated lists with notes under markers of every
width and checks every child `_line` and the round trip.
"""

from __future__ import annotations

import ast
import json
import random
import re
import threading
import unittest
from collections.abc import Callable
from pathlib import Path
from unittest import mock

import mdformat

from biz.dfch.specmgr.models.md import (
    MarkdownCodeBlock,
    MarkdownComment,
    MarkdownListItem,
    MarkdownListItemWithNotes,
    MarkdownParagraph,
    MarkdownStr,
    _markdown,
)
from biz.dfch.specmgr.models.md._markdown import clear_normalization_cache, consume_leading_lines, format_text
from tests.test_parse_perf_golden import _parse_fn
from tests.test_parse_perf_golden import _walk as _golden_walk

#: The repository root (this file lives at ``tests/models/md/``).
_REPO_ROOT = Path(__file__).resolve().parents[3]
_SRC_DIR = _REPO_ROOT / "src"
_MARKDOWN_MODULE = _SRC_DIR / "biz" / "dfch" / "specmgr" / "models" / "md" / "_markdown.py"
_CORPUS_DIR = _REPO_ROOT / "tests" / "fixtures" / "parse-perf"

#: Corpus fixtures up to this size are checked hand-off by hand-off (the check renders every rest).
#: Since Phase 131 `consume_leading_lines` is `format_text` of the rest by construction, so this is a
#: regression net, not the primary proof (the goldens and the cache tests are); it is limited to the
#: small fixtures to keep it cheap -- the 200-unit synthetic documents alone cost about 33 s serial.
_MAX_CHECKED_BYTES = 10_000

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


def _pre_fix_consume(text: str, count: int) -> tuple[str, int]:
    """`consume_leading_lines` as defined before feat-286 (491b051d), with an uncached render."""
    lines = text.splitlines()
    rest_lines = lines[count:]
    rest = _render("\n".join(rest_lines)) if rest_lines else ""
    result = (rest, len(lines) - len(rest.splitlines()))
    return result


def _pre_fix_consume_dedented(text: str, count: int, dedent: int) -> tuple[str, int]:
    """`_pre_fix_consume` of the rest after the feat-288 dedent rule (D2): up to `dedent` leading spaces go."""
    lines = text.splitlines()
    leading_spaces = re.compile(f"^ {{0,{dedent}}}")
    rest_lines = [leading_spaces.sub("", line, count=1) for line in lines[count:]]
    rest = _render("\n".join(rest_lines)) if rest_lines else ""
    result = (rest, len(lines) - len(rest.splitlines()))
    return result


def _held_chars(lru: _markdown._TextLru) -> int:
    """The characters an LRU holds, recomputed from its entries."""
    result = sum(_markdown._TextLru.size(key, value) for key, value in lru.entries.items())
    return result


class _ColdCacheTestCase(unittest.TestCase):
    """Runs every test against an empty cache, and leaves it empty."""

    def setUp(self) -> None:
        """Empty the cache before and after the test."""
        clear_normalization_cache()
        self.addCleanup(clear_normalization_cache)


#: ``(input, render, render of the render)``: inputs on which ``mdformat`` is not idempotent (third
#: review, E1). The withdrawn design recorded a render's output as normalized; the cache must not.
_NON_IDEMPOTENT = (
    ("- ***\n", "- ---\n", "---\n"),
    ("Text with &#13; cr\n", "Text with \r cr\n", "Text with\ncr\n"),
    ("> a &#x2028; b\n", "> a \n>  b\n", "> a\n> b\n"),
    ("### H &#x2028;\n", "### H \u2028\n", "### H\n"),
)


class TestRenderCache(_ColdCacheTestCase):
    """`format_text` answers a repeated input from a bounded cache of the renders of that exact input."""

    def test_result_equals_an_uncached_render(self) -> None:
        """A first and a repeated call both return the render."""
        for text in ("# Title\n\n\n* a\n* b\n", "# Title\n\nParagraph.\n", *(case[0] for case in _NON_IDEMPOTENT)):
            with self.subTest(text=text):
                self.assertEqual(_render(text), format_text(text))
                self.assertEqual(_render(text), format_text(text))

    def test_repeated_input_is_not_rendered_again(self) -> None:
        """The second call for the same input is a cache hit."""
        text = "# Title\n\n\n* a\n"
        expected = format_text(text)
        with mock.patch.object(mdformat, "text", side_effect=AssertionError("rendered")):
            self.assertEqual(expected, format_text(text))

    def test_normalized_input_is_stored_once(self) -> None:
        """An input that renders to itself is its own cached value -- one object, counted once."""
        text = "# Title\n\nParagraph.\n"
        result = format_text(text)
        self.assertIs(text, result)
        self.assertIs(text, _markdown._render_cache.entries[text])
        self.assertEqual(len(text), _markdown._render_cache.chars)

    def test_an_output_is_not_stored_as_its_own_render(self) -> None:
        """Only the render of the very input is cached: `format_text` of an earlier output renders it."""
        output = format_text("# Title\n\n\n* a\n")
        self.assertEqual(["# Title\n\n\n* a\n"], list(_markdown._render_cache.entries))
        with mock.patch.object(mdformat, "text", wraps=mdformat.text) as render:
            self.assertEqual(output, format_text(output))
        self.assertEqual(1, render.call_count)

    def test_non_idempotent_renders_are_not_trusted(self) -> None:
        """E1 (third review): each step of a non-idempotent chain is the real render of its own input."""
        for text, first, second in _NON_IDEMPOTENT:
            with self.subTest(text=text):
                clear_normalization_cache()
                self.assertEqual(first, format_text(text))
                self.assertEqual(second, format_text(first))
                self.assertEqual(first, format_text(text))

    def test_a_non_normalized_text_never_passes_the_precondition(self) -> None:
        """`text == format_text(text)` is false for a non-normalized text, cold or warm, also for a render's output."""
        for text in (
            "# Title\n\n\n* a\n",
            *(case[0] for case in _NON_IDEMPOTENT),
            *(case[1] for case in _NON_IDEMPOTENT),
        ):
            with self.subTest(text=text):
                clear_normalization_cache()
                self.assertNotEqual(text, format_text(text))
                format_text(_render(text))
                self.assertNotEqual(text, format_text(text))

    def test_clear_empties_the_cache(self) -> None:
        """`clear_normalization_cache` empties the cache, counter included."""
        format_text("# Title\n\n\n* a\n")
        self.assertGreater(_markdown._render_cache.chars, 0)
        clear_normalization_cache()
        self.assertEqual({}, dict(_markdown._render_cache.entries))
        self.assertEqual(0, _markdown._render_cache.chars)

    def test_cache_is_bounded_and_evicts_least_recently_used(self) -> None:
        """Past the character bound the oldest entries go; the total stays within the bound."""
        with mock.patch.object(_markdown._render_cache, "max_chars", 100):
            texts = [f"paragraph number {index:03d}\n" for index in range(20)]
            for text in texts:
                format_text(text)
            cache = _markdown._render_cache
            self.assertLessEqual(cache.chars, 100)
            self.assertNotIn(texts[0], cache.entries)
            self.assertIn(texts[-1], cache.entries)
            self.assertEqual(_held_chars(cache), cache.chars)

    def test_recently_used_entry_survives_eviction(self) -> None:
        """A hit marks an entry as most recently used, so it outlives entries stored after it."""
        with mock.patch.object(_markdown._render_cache, "max_chars", 100):
            first = "paragraph number 000\n"
            format_text(first)
            for index in range(1, 20):
                format_text(f"paragraph number {index:03d}\n")
                format_text(first)
            self.assertIn(first, _markdown._render_cache.entries)

    def test_entry_over_the_bound_is_not_stored(self) -> None:
        """An entry larger than the bound is not stored, and evicts nothing."""
        lru = _markdown._render_cache
        with mock.patch.object(lru, "max_chars", 50):
            lru.put("small\n", "small\n")
            big = "x" * 200 + "\n"
            lru.put(big, big)
            self.assertEqual(["small\n"], list(lru.entries))
            self.assertEqual(len("small\n"), lru.chars)
            self.assertIsNone(lru.get(big))

    def test_oversized_text_is_rendered_but_not_cached(self) -> None:
        """`format_text` of a text larger than the bound returns the render and keeps no copy of it."""
        with mock.patch.object(_markdown._render_cache, "max_chars", 100):
            text = "# Title\n\n\n" + "word " * 60 + "\n"
            self.assertEqual(_render(text), format_text(text))
            self.assertEqual(0, _markdown._render_cache.chars)

    def test_concurrent_format_and_evict_keep_the_accounting_exact(self) -> None:
        """Eight threads rendering and evicting keep the counter exact; every result is the render."""
        errors: list[BaseException] = []
        texts = [f"# Title {number}\n\n\n* item {number}\n* other {number % 5}\n" for number in range(40)]
        expected = {text: _render(text) for text in texts}

        def work(seed: int) -> None:
            try:
                for index in range(150):
                    text = texts[(seed * 7 + index) % len(texts)]
                    output = format_text(text)
                    self.assertEqual(expected[text], output)
                    rest, _ = consume_leading_lines(output, 1)
                    self.assertEqual(_pre_fix_consume(output, 1)[0], rest)
            except BaseException as error:  # pylint: disable=broad-exception-caught  # re-raised below
                errors.append(error)

        with mock.patch.object(_markdown._render_cache, "max_chars", 600):
            threads = [threading.Thread(target=work, args=(seed,)) for seed in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual([], errors)
            cache = _markdown._render_cache
            self.assertEqual(_held_chars(cache), cache.chars)
            self.assertLessEqual(cache.chars, cache.max_chars)
            for key, value in cache.entries.items():
                self.assertEqual(_render(key), value)


def _mdformat_uses(path: Path) -> list[tuple[int, str]]:
    """Every absolute ``mdformat`` import and ``mdformat.text`` reference of a module, as ``(line, function)``."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    result: list[tuple[int, str]] = []

    def visit(node: ast.AST, function: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = node.name
        if isinstance(node, ast.Import) and any(alias.name.split(".")[0] == "mdformat" for alias in node.names):
            result.append((node.lineno, f"import in {function}"))
        if isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or "").split(".")[0] == "mdformat":
            result.append((node.lineno, f"from-import in {function}"))
        if (
            isinstance(node, ast.Attribute)
            and node.attr == "text"
            and isinstance(node.value, ast.Name)
            and node.value.id == "mdformat"
        ):
            result.append((node.lineno, function))
        for child in ast.iter_child_nodes(node):
            visit(child, function)

    visit(tree, "<module>")
    return result


class TestOnlyTheRenderFunctionCallsMdformat(unittest.TestCase):
    """Every render goes through `format_text` (and its cache): `mdformat.text` is used in `_markdown._render` only."""

    def test_no_other_module_uses_mdformat(self) -> None:
        """No module under ``src/`` except `_markdown.py` imports ``mdformat`` or references ``mdformat.text``."""
        offenders = {
            str(path.relative_to(_REPO_ROOT)): uses
            for path in sorted(_SRC_DIR.rglob("*.py"))
            if path != _MARKDOWN_MODULE and (uses := _mdformat_uses(path))
        }
        self.assertEqual({}, offenders)

    def test_markdown_module_calls_mdformat_text_in_render_only(self) -> None:
        """In `_markdown.py`, ``mdformat.text`` is referenced once, inside `_render`."""
        uses = [use for use in _mdformat_uses(_MARKDOWN_MODULE) if not use[1].startswith("import in")]
        self.assertEqual(["_render"], [function for _, function in uses])


#: A loose ordered list of more than nine items as ``mdformat`` renders it: zero-padded markers,
#: so the content of every item is indented by four (the notes of item 01).
_PADDED_LOOSE_LIST = (
    "01. item 1\n\n    notes of item 1\n\n" + "".join(f"{i:02d}. item {i}\n\n" for i in range(2, 12))[:-1]
)

#: The line separators other than ``\n`` that `str.splitlines` honours (``\r`` and ``\r\n`` included).
_FOREIGN_LINE_SEPARATORS = ("\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")

#: ``(name, text, count)``: hand-offs as the engine's callers make them, plus the inputs the reviews
#: of the withdrawn render-free hand-off found (every one of them a regression input now).
_HAND_OFF_CASES: tuple[tuple[str, str, int], ...] = (
    ("whitespace-only line in a fence, top level", "# T\n\n```\na\n   \nb\n```\n", 1),
    ("whitespace-only line in an HTML comment, top level", "# T\n\n<!--\nx\n   \ny\n-->\n", 1),
    ("whitespace-only line in a fence, list continuation", "- a\n\n  ```\n  x\n     \n  y\n  ```\n", 1),
    ("whitespace-only line in an HTML comment, list continuation", "- a\n\n  <!--\n  x\n     \n  y\n  -->\n", 1),
    ("one-line HTML comment in a list continuation", "- a\n\n  <!-- note -->\n\n  notes\n", 1),
    ("fenced code in a list continuation", "- a\n\n  ```python\n  x = 1\n\n  y\n  ```\n", 1),
    ("nested list in a list continuation", "- a\n\n  notes\n\n  - b\n  - c\n", 1),
    ("nested list with its own notes", "- a\n\n  - b\n\n    nested notes\n\n  - c\n", 1),
    ("block quote in a list continuation", "- a\n\n  > q\n  > r\n", 1),
    ("ordered list cut mid-list", "1. a\n2. b\n3. c\n", 1),
    ("zero-padded ordered list cut before item 10", "".join(f"{i:02d}. item\n" for i in range(1, 12)), 9),
    ("marker width 3, notes indented by 4 (issue #288)", "10. a\n\n    notes\n", 1),
    ("marker width 4, notes indented by 5", "100. a\n\n     notes\n", 1),
    ("zero-padded loose list cut after item 01 and its notes", _PADDED_LOOSE_LIST, 4),
    ("loose bullet list cut after the first item", "- a\n\n- b\n\n- c\n", 1),
    ("section body with a sub-section", "## A\n\ntext\n\n### B\n\nmore\n", 1),
    ("inside a fenced code block", "# T\n\n```\na\n   \nb\n```\n", 3),
    ("inside a multi-line HTML comment", "# T\n\n<!--\nx\n   \ny\n-->\n", 3),
    ("second of two adjacent bullet lists", "- a\n\n* b\n", 1),
    ("second of two adjacent ordered lists", "1. a\n2. b\n\n1) c\n2) d\n", 2),
    ("a reference definition whose reference was cut off", "see [foo][x]\n\n## S\n\npara\n\n[x]: http://u\n", 1),
    ("nested ATX heading cut inside a list item", "- a\n\n  ## H\n\n  text\n\n- b\n", 2),
    ("tight item with a two-block continuation", "- a\n  - sub\n  ```\n  x\n  ```\n", 1),
    ("tight item, heading and paragraph", "- a\n  # H\n  after\n", 1),
    ("loose list of paragraph-less items", "- a\n\n- # h\n- # g\n", 1),
    ("thematic break in a list item", "# T\n\n- ***\n", 1),
    ("entity for a carriage return", "# T\n\nText with &#13; cr\n", 1),
    ("entity for U+2028 in a block quote", "# T\n\n> a &#x2028; b\n", 1),
    ("empty rest: count at the end", "# T\n\nParagraph.\n", 3),
    ("empty rest: count past the end", "# T\n\nParagraph.\n", 7),
    ("whitespace-only rest", "Paragraph.\n\n   \n  \n", 1),
    ("empty text", "", 0),
) + tuple((f"line separator {sep!r}", f"# T\n\nline {sep}more\n", 1) for sep in _FOREIGN_LINE_SEPARATORS)


class TestConsumeLeadingLinesIsThePreFixDefinition(_ColdCacheTestCase):
    """`consume_leading_lines` renders the rest with `format_text`, exactly as before feat-286 (491b051d)."""

    def test_cases_cold_and_warm(self) -> None:
        """Each case equals the pre-fix definition with an uncached render, with a cold and with a warm cache."""
        for name, text, count in _HAND_OFF_CASES:
            with self.subTest(case=name):
                expected = _pre_fix_consume(text, count)
                clear_normalization_cache()
                self.assertEqual(expected, consume_leading_lines(text, count))
                self.assertEqual(expected, consume_leading_lines(text, count))

    def test_cases_after_their_outputs_are_cached(self) -> None:
        """Rendering every rest's own render first changes nothing: an output is never taken for normalized."""
        for name, text, count in _HAND_OFF_CASES:
            with self.subTest(case=name):
                expected = _pre_fix_consume(text, count)
                clear_normalization_cache()
                format_text(expected[0])
                format_text(text)
                self.assertEqual(expected, consume_leading_lines(text, count))

    def test_rest_is_rendered_through_format_text(self) -> None:
        """Every non-empty rest goes through `format_text` (and so through its cache)."""
        with mock.patch.object(_markdown, "format_text", wraps=_markdown.format_text) as render:
            consume_leading_lines("# Title\n\nParagraph.\n", 1)
            consume_leading_lines("# Title\n\nParagraph.\n", 3)
        self.assertEqual([mock.call("\nParagraph.")], render.call_args_list)


#: ``(name, text, count, dedent, expected)``: hand-offs with a `dedent` (feat-288, decisions D1/D2) as
#: `MarkdownListItem.from_text` makes them, with the item's content offset as `dedent`. Without the
#: dedent, the rows under a marker of three or more characters render the rest as a fenced block.
_DEDENT_CASES: tuple[tuple[str, str, int, int, tuple[str, int]], ...] = (
    ("10., one paragraph", "10. a\n\n    notes\n", 1, 4, ("notes\n", 2)),
    ("99., one paragraph", "99. a\n\n    notes\n", 1, 4, ("notes\n", 2)),
    ("100., one paragraph", "100. a\n\n     notes\n", 1, 5, ("notes\n", 2)),
    ("10., two paragraphs", "10. a\n\n    notes\n\n    more\n", 1, 4, ("notes\n\nmore\n", 2)),
    ("10., tight nested list (-1 without the dedent)", "10. a\n    - sub\n", 1, 4, ("- sub\n", 1)),
    ("100., loose nested list", "100. a\n\n     - nested\n", 1, 5, ("- nested\n", 2)),
    (
        "100., fenced block with an info string and a whitespace-only line",
        "100. a\n\n     ```text\n     x\n       \n     y\n     ```\n",
        1,
        5,
        ("```text\nx\n  \ny\n```\n", 2),
    ),
    ("-, multi-line HTML comment", "- a\n\n  <!-- c\n    more -->\n", 1, 2, ("<!-- c\n  more -->\n", 2)),
    ("1., multi-line HTML comment", "1. a\n\n   <!-- c\n     more -->\n", 1, 3, ("<!-- c\n  more -->\n", 2)),
    ("10., multi-line HTML comment", "10. a\n\n    <!-- c\n      more -->\n", 1, 4, ("<!-- c\n  more -->\n", 2)),
    (
        "-, multi-line HTML block that is not a comment",
        "- a\n\n  <div>\n    x\n  </div>\n",
        1,
        2,
        ("<div>\n  x\n</div>\n", 2),
    ),
    ("10., a paragraph at margin 0 after the notes", "10. a\n\n    notes\n\nafter\n", 1, 4, ("notes\n\nafter\n", 2)),
    ("a line indented by fewer spaces than the dedent", "- a\n\n  notes\n", 1, 4, ("notes\n", 2)),
    ("1., one paragraph (unchanged by the dedent)", "1. a\n\n   notes\n", 1, 3, ("notes\n", 2)),
    ("- [ ], one paragraph (unchanged by the dedent)", "- [ ] a\n\n  notes\n", 1, 2, ("notes\n", 2)),
    ("10., empty rest", "10. a\n", 1, 4, ("", 1)),
)


class TestConsumeLeadingLinesDedent(_ColdCacheTestCase):
    """`consume_leading_lines(..., dedent=n)` renders the D2-dedented rest with `format_text` (feat-288)."""

    def test_cases_cold_and_warm(self) -> None:
        """Each case has its expected value, equal to the uncached reference, with a cold and with a warm cache."""
        for name, text, count, dedent, expected in _DEDENT_CASES:
            with self.subTest(case=name):
                self.assertEqual(text, _render(text), "the input must be normalized")
                self.assertEqual(expected, _pre_fix_consume_dedented(text, count, dedent))
                clear_normalization_cache()
                self.assertEqual(expected, consume_leading_lines(text, count, dedent=dedent))
                self.assertEqual(expected, consume_leading_lines(text, count, dedent=dedent))

    def test_cases_after_their_outputs_are_cached(self) -> None:
        """Rendering every rest's own render and the undedented rest first changes nothing."""
        for name, text, count, dedent, expected in _DEDENT_CASES:
            with self.subTest(case=name):
                clear_normalization_cache()
                format_text(expected[0])
                format_text(text)
                consume_leading_lines(text, count)
                self.assertEqual(expected, consume_leading_lines(text, count, dedent=dedent))

    def test_dedent_zero_is_the_default(self) -> None:
        """`dedent=0` is the pre-fix definition: every hand-off case is unchanged."""
        for name, text, count in _HAND_OFF_CASES:
            with self.subTest(case=name):
                self.assertEqual(_pre_fix_consume(text, count), consume_leading_lines(text, count, dedent=0))
                self.assertEqual(_pre_fix_consume_dedented(text, count, 0), _pre_fix_consume(text, count))

    def test_dedent_is_keyword_only_and_not_negative(self) -> None:
        """`dedent` cannot be passed by position and must not be negative."""
        positional: tuple[str, int, int] = ("- a\n\n  notes\n", 1, 2)
        with self.assertRaises(TypeError):
            consume_leading_lines(*positional)
        with self.assertRaises(AssertionError):
            consume_leading_lines("- a\n\n  notes\n", 1, dedent=-1)

    def test_rest_is_rendered_through_format_text(self) -> None:
        """The dedented rest goes through `format_text` (and so through its cache)."""
        with mock.patch.object(_markdown, "format_text", wraps=_markdown.format_text) as render:
            consume_leading_lines("10. a\n\n    notes\n", 1, dedent=4)
        self.assertEqual([mock.call("\nnotes")], render.call_args_list)

    def test_concurrent_hand_offs_with_eviction(self) -> None:
        """Eight threads making the dedent hand-offs with a small bound all get the expected values."""
        errors: list[BaseException] = []

        def work(seed: int) -> None:
            try:
                for index in range(60):
                    _, text, count, dedent, expected = _DEDENT_CASES[(seed * 5 + index) % len(_DEDENT_CASES)]
                    self.assertEqual(expected, consume_leading_lines(text, count, dedent=dedent))
                    self.assertEqual(_pre_fix_consume(text, count), consume_leading_lines(text, count))
            except BaseException as error:  # pylint: disable=broad-exception-caught  # re-raised below
                errors.append(error)

        with mock.patch.object(_markdown._render_cache, "max_chars", 200):
            threads = [threading.Thread(target=work, args=(seed,)) for seed in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual([], errors)
            cache = _markdown._render_cache
            self.assertEqual(_held_chars(cache), cache.chars)
            self.assertLessEqual(cache.chars, cache.max_chars)


#: The inline pieces the generated paragraphs are built from: non-ASCII text, trailing spaces, an
#: inline ``<``, tabs, escapes, a hard break, code, emphasis, entities, a reference link and an autolink.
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
    "&#13;",
    "&#x2028;",
    "tab\there",
    "emoji 😀",
    "trail  ",
    "end\\",
    "[ref][r1]",
    "<https://e.x>",
    "ü\u00a0nbsp",
)


class _DocumentGenerator:
    """Builds random markdown documents from the block kinds of the second and third reviews' fuzz.

    Paragraphs; fenced code with blank and whitespace-only lines; HTML comments; block quotes;
    thematic breaks (also as a list item); setext and ATX headings; pipe tables; indented code;
    link reference definitions; bullet and ordered lists (1- to 3-digit and zero-padded markers,
    ``.`` and ``)``), tight and loose, with multi-block and paragraph-less items, nested lists and
    adjacent lists; headings nested in a list item's continuation; entities; and, rarely, a line
    separator other than ``\\n``.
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
        """A bullet or ordered list whose items hold an optional paragraph plus up to two nested blocks."""
        if self.random.random() < 0.4:
            bullet = self.random.choice("-*+")
            markers = [bullet] * self.random.randint(1, 3)
        else:
            start = self.random.choice([0, 1, 1, 7, 9, 98, 99, 100])
            delimiter = self.random.choice(".)")
            count = self.random.choice([1, 2, 3, 10, 11]) if depth == 0 else self.random.randint(1, 3)
            padded = self.random.random() < 0.2
            markers = [(f"{start + i:02d}" if padded else str(start + i)) + delimiter for i in range(count)]
        tight = self.random.random() < 0.4
        items = []
        for marker in markers:
            indent = " " * (len(marker) + 1)
            content = [] if self.random.random() < 0.1 else [self.paragraph()]
            content += [self.block(depth + 1) for _ in range(self.random.randint(0 if content else 1, 2))]
            if self.random.random() < 0.1:
                content.append(self.random.choice(["## Nested", "Setext nested\n======", "### Deep"]))
            lines = ("\n" if tight else "\n\n").join(content).split("\n")
            items.append(f"{marker} " + "\n".join([lines[0]] + [indent + line if line else "" for line in lines[1:]]))
        result = ("\n" if tight else "\n\n").join(items)
        return result

    def block(self, depth: int) -> str:
        """One random block; lists nest at most two levels deep."""
        kind = self.random.randint(0, 15 if depth < 2 else 10)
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
            result = self.random.choice(["---", "***", "___", "- ***", "- * * *"])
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
    """The cuts the engine's callers make in a text, as line counts.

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


class TestHandOffProperty(_ColdCacheTestCase):
    """Every hand-off at a caller's cut of a generated document equals the pre-fix definition.

    Deterministic (fixed seeds). Each document is rendered once (normalized or not, as the
    renders of non-idempotent inputs are not), cut where the engine's callers cut, and every
    `consume_leading_lines` result is compared with the pre-fix definition, with the cache warm
    from the earlier cuts of the same document and with outputs cached as inputs.
    """

    #: Generated documents per test method; two methods, so ``pytest -n auto`` spreads them.
    DOCUMENTS = 60

    def _run(self, seed: int) -> None:
        """Generate and check `DOCUMENTS` documents from ``seed``."""
        generator = _DocumentGenerator(seed)
        checked = 0
        for _ in range(self.DOCUMENTS):
            text = _render(generator.document())
            clear_normalization_cache()
            for count in _caller_cuts(text):
                expected = _pre_fix_consume(text, count)
                format_text(expected[0])
                self.assertEqual(expected, consume_leading_lines(text, count), f"cut {count} of {text!r}")
                checked += 1
        self.assertGreater(checked, 3 * self.DOCUMENTS)

    def test_seed_1(self) -> None:
        """Generated documents, seed 1."""
        self._run(1)

    def test_seed_2(self) -> None:
        """Generated documents, seed 2."""
        self._run(2)


class _GeneratedItem(MarkdownListItem):
    """A composite item with every child kind the generated lists put in an item's notes, in field order."""

    notes: list[MarkdownParagraph] | None = None
    nested: list[MarkdownListItemWithNotes] | None = None
    code: MarkdownCodeBlock | None = None
    comment: MarkdownComment | None = None


class _GeneratedList(MarkdownStr):
    """A generated document: an optional lead paragraph, then one list of composite items."""

    lead: MarkdownParagraph | None = None
    items: list[_GeneratedItem]


#: Fenced blocks of the generator's fenced kind that stay one block inside a list item.
_ITEM_FENCES = (
    "```\nx\n```",
    "```python\na\n   \nb\n```",
    "```\nx\n\n\ny\n```",
    "```\n\tz\n  w\n```",
    "```\n<div>\n```",
    "```\n   lead\n```",
)

#: HTML comments of the generator's comment kind, plus the multi-line comment of REQ-007.
_ITEM_COMMENTS = ("<!-- c -->", "<!--\nx\n   \ny\n-->", "<!--\n  indented\n-->", "<!-- c\n  more -->")

#: One generated list item: ``(marker, lead text, children)``; a child is ``(kind, payload)``, where
#: the kind is ``notes``, ``nested`` (payload: ``(tight, items)``), ``code`` or ``comment``.
_Item = tuple[str, str, list[tuple[str, object]]]


class _WideMarkerListGenerator(_DocumentGenerator):
    """Builds normalized lists of composite items with notes, under markers of every width (feat-288).

    Reuses the fixed-seed random source and the paragraphs of `_DocumentGenerator`. The markers are
    written the way ``mdformat`` writes them (consecutive, zero-padded to the widest number of the
    list), so the lists hold zero-padded items (``09.``, ``098.``) next to items numbered 10 or
    higher (``10.``, ``100.``). `emit` writes a list and records, for every item and every child, the
    1-based line on which it starts.
    """

    def note(self) -> str:
        """A generated paragraph that renders alone as one paragraph and has no line break but ``\\n``."""
        while True:
            result = _render(self.paragraph()).rstrip("\n")
            kinds = [token.type for token in _markdown.parse(result)]
            if kinds == ["paragraph_open", "inline", "paragraph_close"] and result.split("\n") == result.splitlines():
                return result

    def markers(self, top_level: bool, interrupts_paragraph: bool = False) -> list[str]:
        """Ordered markers as ``mdformat`` writes them, from 0 up to 110 (top level up to eleven items).

        A list that directly follows its parent item's line (``interrupts_paragraph``: a nested list in
        a tight top-level item) starts at 1: CommonMark lets only such an ordered list interrupt a
        paragraph, so any other start would be paragraph text, which ``mdformat`` escapes (``98\\.``),
        and the document would be skipped as not normalized. A nested list after a blank line (in a
        loose top-level item, tight or loose itself) interrupts nothing and may start at any number.
        """
        start = 1 if interrupts_paragraph else self.random.choice([0, 1, 1, 7, 9, 10, 98, 99, 100])
        count = self.random.choice([1, 2, 3, 10, 11]) if top_level else self.random.randint(1, 3)
        width = len(str(start + count - 1))
        result = [f"{number:0{width}d}." for number in range(start, start + count)]
        return result

    def nested_items(self, tight: bool, interrupts_paragraph: bool) -> list[_Item]:
        """A nested bullet or ordered list; in a loose list, an item may carry one note.

        ``interrupts_paragraph`` says whether the list directly follows its parent item's line (see
        `markers`); ``tight`` decides the notes only.
        """
        markers = (
            ["-"] * self.random.randint(1, 3)
            if self.random.random() < 0.4
            else self.markers(False, interrupts_paragraph)
        )
        result: list[_Item] = [
            (marker, "n", [] if tight or self.random.random() < 0.5 else [("notes", self.note())]) for marker in markers
        ]
        return result

    def items(self, tight: bool) -> list[_Item]:
        """The items of a top-level list; a tight list holds at most one tight nested list per item."""
        result: list[_Item] = []
        for marker in self.markers(True):
            children: list[tuple[str, object]] = []
            if tight:
                if self.random.random() < 0.5:
                    children.append(("nested", (True, self.nested_items(True, True))))
            else:
                children += [("notes", self.note()) for _ in range(self.random.randint(0, 2))]
                if self.random.random() < 0.3:
                    nested_tight = self.random.random() < 0.5
                    children.append(("nested", (nested_tight, self.nested_items(nested_tight, False))))
                if self.random.random() < 0.3:
                    children.append(("code", self.random.choice(_ITEM_FENCES)))
                if self.random.random() < 0.3:
                    children.append(("comment", self.random.choice(_ITEM_COMMENTS)))
            result.append((marker, self.note(), children))
        return result

    @staticmethod
    def emit(items: list[_Item], tight: bool, indent: str, lines: list[str], starts: list[int], loose: bool) -> None:
        """Append a list to ``lines``; append to ``starts`` the line of every item and every child, in order.

        A nested list is recorded through its items. A loose list separates its items and every child
        by a blank line, a tight one (``tight``) by none; ``loose`` writes every list loose (the
        round trip of a tight list, ACC-007).
        """
        tight = tight and not loose
        for index, (marker, lead, children) in enumerate(items):
            if index and not tight:
                lines.append("")
            starts.append(len(lines) + 1)
            content = indent + " " * (len(marker) + 1)
            lead_lines = lead.split("\n")
            lines.extend([f"{indent}{marker} {lead_lines[0]}"] + [content + line for line in lead_lines[1:]])
            for kind, payload in children:
                if not tight:
                    lines.append("")
                if kind == "nested":
                    assert isinstance(payload, tuple)
                    nested_tight, nested_items = payload
                    _WideMarkerListGenerator.emit(nested_items, nested_tight, content, lines, starts, loose)
                    continue
                assert isinstance(payload, str)
                starts.append(len(lines) + 1)
                lines.extend(content + line if line else "" for line in payload.split("\n"))


def _parsed_starts(document: _GeneratedList) -> list[int]:
    """The `_line` of every item and every child of a parsed list, in the order `emit` records them."""
    result: list[int] = []

    def visit(item: MarkdownListItem) -> None:
        result.append(item._line)
        for name in type(item)._get_field_names():
            value = getattr(item, name)
            for child in value if isinstance(value, list) else [] if value is None else [value]:
                if isinstance(child, MarkdownListItem):
                    visit(child)
                else:
                    result.append(child._line)

    for item in document.items:
        visit(item)
    return result


class TestWideMarkerNotesProperty(_ColdCacheTestCase):
    """Generated lists with notes under markers of every width parse with exact lines and round-trip (feat-288).

    Model-level, deterministic (fixed seeds; `DOCUMENTS` normalized documents per seed). Each document
    is an optional lead paragraph and one list of composite items whose notes hold paragraphs, a
    nested list (bullet or ordered, with its own notes), a fenced block and an HTML comment, under
    markers from ``0.`` to ``110.``, zero-padded as ``mdformat`` writes them; the top-level list is
    tight or loose. Oracles: every item's and child's `_line` is the line on which the generator wrote
    its first line (REQ-002); the fenced block's and the comment's values are the generated ones
    (REQ-003, REQ-007); and the round trip is the input byte for byte for a loose list and the
    input's loose form for a tight one (ACC-007). `TestHandOffProperty` checks the hand-off itself.
    """

    #: Normalized documents checked per test method.
    DOCUMENTS = 40

    def _run(self, seed: int) -> None:
        """Generate and check `DOCUMENTS` normalized documents from ``seed``."""
        generator = _WideMarkerListGenerator(seed)
        checked = wide_children = 0
        for _ in range(2 * self.DOCUMENTS):
            if checked == self.DOCUMENTS:
                break
            lead = ["Lead paragraph.", ""] if generator.random.random() < 0.5 else []
            tight = generator.random.random() < 0.3
            items = generator.items(tight)
            lines, starts, loose_lines = list(lead), [], list(lead)
            _WideMarkerListGenerator.emit(items, tight, "", lines, starts, False)
            _WideMarkerListGenerator.emit(items, tight, "", loose_lines, [], True)
            text, loose = "\n".join(lines) + "\n", "\n".join(loose_lines) + "\n"
            if format_text(text) != text or format_text(loose) != loose:
                continue  # context-dependent escaping of a generated paragraph (e.g. a trailing `*`)
            clear_normalization_cache()
            document = _GeneratedList.from_text(text)
            self.assertEqual(starts, _parsed_starts(document), text)
            for item, (marker, _, children) in zip(document.items, items):
                payloads = dict(children)
                if "code" in payloads:
                    self.assertEqual(f"{payloads['code']}\n", item.code._value if item.code else None, text)
                if "comment" in payloads:
                    self.assertEqual(f"{payloads['comment']}\n", item.comment.text if item.comment else None, text)
                if int(marker[:-1]) >= 10:
                    wide_children += len(children)
            self.assertEqual(loose, str(document), text)
            checked += 1
        self.assertEqual(self.DOCUMENTS, checked)
        self.assertGreater(wide_children, self.DOCUMENTS)

    def test_seed_1(self) -> None:
        """Generated lists, seed 1."""
        self._run(1)

    def test_seed_2(self) -> None:
        """Generated lists, seed 2."""
        self._run(2)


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
_REQ_TAG = "- Combustion Engines\n"
_TXT_FINDING = "- The 1-second budget was met with margin under nominal load.\n"
_DESCRIPTION = "## Description\n\n"

#: ``(name, type, text)``: whole documents whose parses the reviews of the withdrawn render-free
#: hand-off found to depend on the cache contents, plus plain examples. Some fail to parse, by
#: design (the pre-fix engine rejects them): their error text must not depend on the cache either.
_CACHE_INDEPENDENCE_DOCUMENTS: tuple[tuple[str, str, str], ...] = (
    # second review: adjacent lists, nested headings, foreign separators
    ("req adjacent tags", "req", _mutated("req", "- Vehicles\n", "- Vehicles\n\n* Adjacent tag\n* Second adjacent\n")),
    ("set adjacent items", "set", _mutated("set", "\n- UC 1c5da06e", "\n* UC 1c5da06e")),
    (
        "set nested heading in notes",
        "set",
        _mutated("set", _SET_NOTES, _SET_NOTES + "\n  ## Nested heading\n\n  text\n"),
    ),
    (
        "tsk adjacent ordered lists",
        "tsk",
        _mutated("tsk", "\n## Recent Updates", "\n1. a\n\n1) b\n\n## Recent Updates"),
    ),
    ("req foreign separator", "req", _mutated("req", _DESCRIPTION, _DESCRIPTION + "line \u2028more\n\n")),
    # third review, E1: inputs on which mdformat is not idempotent (rejected by the pre-fix engine)
    ("req thematic break in a list item", "req", _mutated("req", _DESCRIPTION, _DESCRIPTION + "- ***\n\n")),
    ("req entity carriage return", "req", _mutated("req", _DESCRIPTION, _DESCRIPTION + "Text with &#13; cr\n\n")),
    ("req entity U+2028 in a quote", "req", _mutated("req", _DESCRIPTION, _DESCRIPTION + "> a &#x2028; b\n\n")),
    (
        "set entity U+2028 in a heading",
        "set",
        _mutated("set", "### Why this grouping\n", "### H &#x2028;\n\n### Why this grouping\n"),
    ),
    ("txt trailing no-break space", "txt", _mutated("txt", _TXT_FINDING, _TXT_FINDING + "\nnbsp\u00a0\n")),
    # third review, E2: a tight list item whose continuation holds two or more blocks
    ("req tight tag, list and fence", "req", _mutated("req", _REQ_TAG, _REQ_TAG + "  - sub\n  ```\n  x\n  ```\n")),
    ("req tight tag, heading and paragraph", "req", _mutated("req", _REQ_TAG, _REQ_TAG + "  # H\n  after\n")),
    (
        "req tight tag, two fences",
        "req",
        _mutated("req", _REQ_TAG, _REQ_TAG + "  ```\n  x\n  ```\n  ```\n  y\n  ```\n"),
    ),
    # third review, E3: list looseness decided by cut-off items (paragraph-less items)
    ("req loose heading items", "req", _mutated("req", "- Vehicles\n", "- Vehicles\n\n- # h\n- # g\n")),
    ("txt loose heading items", "txt", _mutated("txt", _TXT_FINDING, _TXT_FINDING + "\n- # h\n- # g\n")),
    (
        "set description loose heading items",
        "set",
        _mutated("set", "### Why this grouping\n", "- a\n\n- # h\n- # g\n\n### Why this grouping\n"),
    ),
    # plain examples
    ("dec plain", "dec", _example("dec")),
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
    records: list[list] = []
    _golden_walk(document, records)
    result = json.dumps([document.model_dump(mode="json"), records, str(getattr(document, "body", ""))], sort_keys=True)
    return result


def _cold_outcomes() -> dict[str, str]:
    """Every document's outcome, each parsed from an empty cache."""
    result = {}
    for name, doc_type, text in _CACHE_INDEPENDENCE_DOCUMENTS:
        clear_normalization_cache()
        result[name] = _parse_outcome(doc_type, text)
    return result


class TestResultsDoNotDependOnTheCache(_ColdCacheTestCase):
    """Each document parses (or fails, with the same error text) identically, whatever the cache holds.

    The one-character bound stores nothing, so it is the engine before feat-286 exactly: the
    reference every other state is compared with.
    """

    def _uncached_outcomes(self) -> dict[str, str]:
        """Every document's outcome with a one-character bound (no entry is ever stored)."""
        with mock.patch.object(_markdown._render_cache, "max_chars", 1):
            result = _cold_outcomes()
            self.assertEqual(0, _markdown._render_cache.chars)
        return result

    def test_cold_cache(self) -> None:
        """A cold cache gives the uncached outcome."""
        self.assertEqual(self._uncached_outcomes(), _cold_outcomes())

    def test_warm_cache(self) -> None:
        """A cache warm from parsing every document, twice, in two orders, gives the uncached outcome."""
        expected = self._uncached_outcomes()
        clear_normalization_cache()
        for documents in (_CACHE_INDEPENDENCE_DOCUMENTS, tuple(reversed(_CACHE_INDEPENDENCE_DOCUMENTS))):
            for name, doc_type, text in documents:
                with self.subTest(case=name):
                    self.assertEqual(expected[name], _parse_outcome(doc_type, text))

    def test_flapping_document_stays_rejected(self) -> None:
        """E1 (third review): the `req` example with ``- ***`` fails cold, warm and after clearing, with one text."""
        doc_type, text = next(
            (t, x) for n, t, x in _CACHE_INDEPENDENCE_DOCUMENTS if n == "req thematic break in a list item"
        )
        outcomes = [_parse_outcome(doc_type, text), _parse_outcome(doc_type, text)]
        clear_normalization_cache()
        outcomes.append(_parse_outcome(doc_type, text))
        self.assertTrue(outcomes[0].startswith("AssertionError: "), outcomes[0])
        self.assertEqual([outcomes[0]] * 3, outcomes)

    def test_concurrent_parses_with_eviction(self) -> None:
        """Eight threads parsing every document at once, with a bound that evicts, give the uncached outcome."""
        expected = self._uncached_outcomes()
        clear_normalization_cache()
        actual: dict[int, dict[str, str]] = {}
        errors: list[BaseException] = []

        def work(seed: int) -> None:
            try:
                order = list(_CACHE_INDEPENDENCE_DOCUMENTS)
                random.Random(seed).shuffle(order)
                actual[seed] = {name: _parse_outcome(doc_type, text) for name, doc_type, text in order}
            except BaseException as error:  # pylint: disable=broad-exception-caught  # re-raised below
                errors.append(error)

        with mock.patch.object(_markdown._render_cache, "max_chars", 20_000):
            threads = [threading.Thread(target=work, args=(seed,)) for seed in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            cache = _markdown._render_cache
            self.assertEqual(_held_chars(cache), cache.chars)
        self.assertEqual([], errors)
        for seed in range(8):
            self.assertEqual(expected, actual[seed], f"thread {seed}")


class TestHandOffsOnTheCorpus(_ColdCacheTestCase):
    """Every hand-off of a corpus parse equals the pre-fix definition with an uncached render.

    A list item's hand-off passes its content offset as `dedent` (feat-288); it is compared with the
    pre-fix render of the D2-dedented rest (`_pre_fix_consume_dedented`), and with the undedented
    pre-fix result (`_pre_fix_consume`), since the dedent changes no hand-off of the corpus.
    """

    def _check(self, name: str) -> None:
        """Parse one fixture with a checking wrapper around the hand-off."""
        entry = next(
            e for e in json.loads((_CORPUS_DIR / "MANIFEST.json").read_text(encoding="utf-8")) if e["name"] == name
        )
        text = (_CORPUS_DIR / entry["file"]).read_text(encoding="utf-8")
        hand_offs = {"count": 0}
        original_hand_off = _markdown.consume_leading_lines

        def checking_hand_off(source: str, count: int, *, dedent: int = 0) -> tuple[str, int]:
            result = original_hand_off(source, count, dedent=dedent)
            self.assertEqual(_pre_fix_consume_dedented(source, count, dedent), result, f"{name}: hand-off differs")
            # The dedent changes no corpus hand-off (feat-288 D3 experiment, Task 100.120): pin it.
            # This pins today's corpus (no wide-marker continuation, no multi-line comment in a list
            # item); if such a fixture is ever added (a recorded decision, since the corpus bytes are
            # pinned), drop this assertion rather than treat it as a regression.
            self.assertEqual(_pre_fix_consume(source, count), result, f"{name}: dedent changed a hand-off")
            hand_offs["count"] += 1
            return result

        for module in _HAND_OFF_MODULES:
            patcher = mock.patch(f"biz.dfch.specmgr.models.md.{module}.consume_leading_lines", checking_hand_off)
            patcher.start()
            self.addCleanup(patcher.stop)
        _parse_fn(entry["type"])(text)
        self.assertGreater(hand_offs["count"], 0)


def _make_corpus_test(name: str) -> Callable[[TestHandOffsOnTheCorpus], None]:
    """Build the test method of one fixture."""

    def test(self: TestHandOffsOnTheCorpus) -> None:
        self._check(name)

    test.__doc__ = f"Fixture {name}: every hand-off equals the pre-fix definition."
    return test


for _entry in json.loads((_CORPUS_DIR / "MANIFEST.json").read_text(encoding="utf-8")):
    if _entry["bytes"] <= _MAX_CHECKED_BYTES:
        setattr(
            TestHandOffsOnTheCorpus,
            f"test_hand_offs__{_entry['name'].replace('-', '_')}",
            _make_corpus_test(_entry["name"]),
        )


if __name__ == "__main__":
    unittest.main()
