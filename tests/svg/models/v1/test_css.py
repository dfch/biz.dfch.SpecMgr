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

"""Tests for the CSS tokenizer of rule (d) (feat-275-svg Task 200.100, CSS Syntax 3 section 4)."""

from __future__ import annotations

import unittest

from biz.dfch.specmgr.svg.models.v1._css import (
    KIND_AT_KEYWORD,
    KIND_BAD_URL,
    KIND_CLOSE,
    KIND_FUNCTION,
    KIND_OPEN,
    KIND_STRING,
    KIND_URL,
    css_tokens,
    preprocess,
)


def _tokens(css: str) -> list[tuple[str, str, bool]]:
    """Return ``(kind, value, terminated)`` for every token of ``css``."""
    result = [(token.kind, token.value, token.terminated) for token in css_tokens(css)]
    return result


class TestCssTokens(unittest.TestCase):
    """The tokens rule (d) reads."""

    def test_comments_are_dropped_outside_strings_only(self) -> None:
        self.assertEqual(
            _tokens("/*'*/'a'/* x */\"/* y */\""),
            [(KIND_STRING, "a", True), (KIND_STRING, "/* y */", True)],
        )
        self.assertEqual(_tokens("/* never closed 'a'"), [])

    def test_at_keywords_decode_their_escapes(self) -> None:
        self.assertEqual(
            _tokens("@\\69mport @\\000069 mport @IM\\PORT"),
            [(KIND_AT_KEYWORD, "import", True), (KIND_AT_KEYWORD, "import", True), (KIND_AT_KEYWORD, "IMPORT", True)],
        )
        self.assertEqual(_tokens("@ import @1x"), [])

    def test_url_tokens_and_quoted_url_functions(self) -> None:
        self.assertEqual(_tokens("url( #a )"), [(KIND_URL, "#a", True)])
        self.assertEqual(_tokens("u\\72l(\\68ttp://x)"), [(KIND_URL, "http://x", True)])
        self.assertEqual(_tokens("URL(#a"), [(KIND_URL, "#a", False)])
        self.assertEqual(_tokens("url(#a b)"), [(KIND_BAD_URL, "#a b", True)])
        self.assertEqual(_tokens("url(a'b\\)c) x"), [(KIND_BAD_URL, "a'b\\)c", True)])
        self.assertEqual(
            _tokens("url( 'x' )"),
            [(KIND_FUNCTION, "url", True), (KIND_STRING, "x", True), (KIND_CLOSE, ")", True)],
        )

    def test_functions_blocks_and_strings(self) -> None:
        self.assertEqual(
            _tokens('-webkit-image-set(\'a\' 1x, "b\\"c" 2x) {[x]}'),
            [
                (KIND_FUNCTION, "-webkit-image-set", True),
                (KIND_STRING, "a", True),
                (KIND_STRING, 'b"c', True),
                (KIND_CLOSE, ")", True),
                (KIND_OPEN, "{", True),
                (KIND_OPEN, "[", True),
                (KIND_CLOSE, "]", True),
                (KIND_CLOSE, "}", True),
            ],
        )

    def test_unterminated_and_bad_strings(self) -> None:
        self.assertEqual(_tokens("'abc"), [(KIND_STRING, "abc", False)])
        self.assertEqual(_tokens("'ab\nc'"), [(KIND_STRING, "ab", False), (KIND_STRING, "", False)])
        self.assertEqual(_tokens("'a\\\nb'"), [(KIND_STRING, "ab", True)])

    def test_numbers_hashes_and_cdc_are_consumed_whole(self) -> None:
        # `1url` and `1.5e3url` are dimensions followed by a `(` block; after `10%` the `url(x)` is a url token.
        self.assertEqual(
            _tokens("1url(x) 1.5e3url(x) 10%url(x)"),
            [(KIND_OPEN, "(", True), (KIND_CLOSE, ")", True)] * 2 + [(KIND_URL, "x", True)],
        )
        self.assertEqual(_tokens("#url(x)"), [(KIND_OPEN, "(", True), (KIND_CLOSE, ")", True)])
        self.assertEqual(_tokens("-->url(#a) <!--"), [(KIND_URL, "#a", True)])

    def test_escapes_out_of_range_become_the_replacement_character(self) -> None:
        self.assertEqual(_tokens("@\\0 \\D800 \\110000"), [(KIND_AT_KEYWORD, "���", True)])

    def test_preprocessing(self) -> None:
        self.assertEqual(preprocess("a\r\nb\rc\fd\x00"), "a\nb\nc\nd�")
        self.assertEqual(preprocess(preprocess("a\r\nb")), "a\nb")
