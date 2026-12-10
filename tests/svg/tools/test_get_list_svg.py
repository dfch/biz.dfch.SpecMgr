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

"""Tests for ``get_svg`` and ``list_svg`` (feat-275-svg Phase 120).

ACC-005 (the ``get_svg``/``list_svg`` part: the same verdict and the same ``error`` on both
surfaces, cold cache, warm cache and cache hit, and invalid UTF-8 handled like a markdown
document), ACC-009 (the ``list_svg``/``get_svg`` part), ACC-010 (the ``get_svg`` part), the
``language="zz"`` part of ACC-015 and the wrong-shard part of ACC-018.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from biz.dfch.specmgr.general.models import ParseFailureResult
from biz.dfch.specmgr.set.tools._cache import reset_set_cache
from biz.dfch.specmgr.set.tools.get_set import get_set
from biz.dfch.specmgr.set.tools.list_set import list_set
from biz.dfch.specmgr.svg.models.v1 import SvgDocument
from biz.dfch.specmgr.svg.models.v1._block import NOT_ADOPTED_MESSAGE
from biz.dfch.specmgr.svg.models.v1._precheck import MAX_BLOCK_BYTES, MAX_BODY_BYTES
from biz.dfch.specmgr.svg.tools._cache import reset_svg_cache
from biz.dfch.specmgr.svg.tools._paths import SvgNotFoundError
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.svg.tools.list_svg import list_svg

from ._helpers import PLAIN_BODY, SVG_OPEN, TempDocsTestCase, document, frontmatter_text, split

_ID = "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"
_SVG_NAMESPACE = "http://www.w3.org/2000/svg"


def _padded_body(size: int) -> str:
    """Return :data:`PLAIN_BODY` padded with a comment to exactly ``size`` UTF-8 bytes."""
    base = PLAIN_BODY.replace("</svg>\n", "<!---->\n</svg>\n")
    padding = size - len(base.encode("utf-8"))
    assert padding >= 0, padding
    result = base.replace("<!---->", f"<!--{'x' * padding}-->")
    return result


def _block_size(text: str) -> int:
    """Return the size of the canonical block of a file composed from :data:`PLAIN_BODY` (with its line break)."""
    result = len(text.encode("utf-8")) - len(PLAIN_BODY.encode("utf-8"))
    return result


def _oversized_block_file() -> str:
    """Return a file whose canonical block is exactly one byte over the block limit."""
    size = _block_size(document(PLAIN_BODY, frontmatter_text(classification="x")))
    result = document(PLAIN_BODY, frontmatter_text(classification="x" * (1 + MAX_BLOCK_BYTES + 1 - size)))
    assert _block_size(result) == MAX_BLOCK_BYTES + 1
    return result


def _rejected_files() -> dict[str, str]:
    """The ACC-005 inputs that are rejected (each a complete file text)."""
    plain = document(PLAIN_BODY)
    result = {
        "external entity": '<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>\n' + plain.replace("Order", "&x;"),
        "billion laughs": '<!DOCTYPE svg [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;&a;">]>\n' + plain,
        "body of 4 MiB + 1 byte": document(_padded_body(MAX_BODY_BYTES + 1)),
        "block of 64 KiB + 1 byte": _oversized_block_file(),
        "latin-1 declaration": '<?xml version="1.0" encoding="ISO-8859-1"?>\n' + plain,
        "prefixed root": plain.replace("<svg xmlns=", "<svg:svg xmlns:svg=").replace("</svg>", "</svg:svg>"),
        "self-closing root": f'<svg xmlns="{_SVG_NAMESPACE}"/>\n',
        "non-svg root": plain.replace("<svg ", "<html ").replace("</svg>", "</html>"),
        "svg root in the wrong namespace": plain.replace(_SVG_NAMESPACE, "http://example.com/not-svg"),
        "truncated": plain[:-20],
    }
    return result


class TestGetAndListGiveTheSameVerdict(TempDocsTestCase):
    """ACC-005: the same verdict and ``error`` on ``get_svg`` and ``list_svg``, whatever the cache holds."""

    def assert_same_failure(self, text: str) -> str:
        path = self.place(text, _ID)

        reset_svg_cache()
        cold = get_svg(_ID)
        listed = list_svg()
        warm = get_svg(_ID)
        hit = get_svg(_ID)
        reset_svg_cache()
        listed_first = list_svg()
        after_list = get_svg(_ID)

        for result in (cold, warm, hit, after_list):
            self.assertIsInstance(result, ParseFailureResult)
            assert isinstance(result, ParseFailureResult)
            self.assertEqual(result.path, str(path.resolve()))
            self.assertEqual(result.id, _ID)
        for page in (listed, listed_first):
            self.assertEqual((page.total, page.error_count), (1, 1))
            self.assertIsNone(page.results[0].id)
            self.assertEqual(page.results[0].path, str(path.resolve()))
        assert isinstance(cold, ParseFailureResult)
        errors = {cold.error, warm.error, hit.error, after_list.error}  # type: ignore[union-attr]
        errors.update(page.results[0].error for page in (listed, listed_first))
        self.assertEqual(len(errors), 1, errors)
        path.unlink()
        result = cold.error
        return result

    def test_every_rejected_input_is_the_same_failure_on_both_surfaces(self) -> None:
        for name, text in _rejected_files().items():
            with self.subTest(case=name):
                error = self.assert_same_failure(text)
                self.assertIn("fix:", error)

    def test_a_body_of_exactly_4_mib_and_a_bom_are_accepted(self) -> None:
        for name, text in (
            ("body of exactly 4 MiB", document(_padded_body(MAX_BODY_BYTES))),
            ("byte order mark", "﻿" + document(PLAIN_BODY)),
        ):
            with self.subTest(case=name):
                path = self.place(text, _ID)
                self.assertIsInstance(get_svg(_ID), SvgDocument)
                self.assertEqual(list_svg().error_count, 0)
                self.assertEqual(get_svg(_ID, raw=True), split(text)[1])
                path.unlink()

    def test_invalid_utf8_is_handled_like_a_markdown_document(self) -> None:
        self.place("", _ID).write_bytes(b"\xff\xfe<svg/>")
        markdown = self.docs_root / "set" / "en" / _ID[:2] / f"{_ID}-placed.md"
        markdown.parent.mkdir(parents=True)
        markdown.write_bytes(b"\xff\xfe# x")
        reset_set_cache()
        self.addCleanup(reset_set_cache)

        for svg_call, markdown_call in ((list_svg, list_set), (lambda: get_svg(_ID), lambda: get_set(_ID))):
            with self.subTest(call=svg_call):
                with self.assertRaises(Exception) as svg_ctx:
                    svg_call()
                with self.assertRaises(Exception) as markdown_ctx:
                    markdown_call()
                self.assertIs(type(svg_ctx.exception), type(markdown_ctx.exception))
                self.assertIsInstance(svg_ctx.exception, UnicodeDecodeError)
                self.assertEqual(str(svg_ctx.exception), str(markdown_ctx.exception))


class TestNotAdopted(TempDocsTestCase):
    """ACC-009 (the ``list_svg``/``get_svg`` part)."""

    def test_a_block_less_file_is_a_failed_row_and_a_parse_failure_result(self) -> None:
        path = self.place(PLAIN_BODY, _ID, slug="order-flow")

        listed = list_svg()
        result = get_svg(_ID)
        raw_result = get_svg(_ID, raw=True)

        self.assertIsInstance(result, ParseFailureResult)
        assert isinstance(result, ParseFailureResult)
        self.assertEqual(raw_result, result)
        row = listed.results[0]
        self.assertEqual(row.error, result.error)
        self.assertEqual(result.error, NOT_ADOPTED_MESSAGE)
        self.assertIn("adopt_svg", result.error)
        self.assertNotIn(_ID, result.error)
        self.assertNotIn(str(self.docs_root), result.error)
        self.assertEqual(row.path, str(path.resolve()))
        self.assertEqual(result.path, str(path.resolve()))
        self.assertEqual(row.ref, path.stem)

    def test_a_block_rewritten_as_escaped_text_is_healthy(self) -> None:
        text = document(PLAIN_BODY).replace("<![CDATA[", "").replace("]]>", "")
        self.place(text, _ID)

        result = get_svg(_ID)

        self.assertIsInstance(result, SvgDocument)
        self.assertEqual(list_svg().error_count, 0)
        self.assertEqual(list_svg().results[0].id, _ID)


class TestGetSvgRaw(TempDocsTestCase):
    """ACC-010 (the ``get_svg`` part): the body, without the block, windowed and numbered."""

    def setUp(self) -> None:
        super().setUp()
        self.place(document(PLAIN_BODY), _ID)

    def test_raw_returns_the_body_without_the_block(self) -> None:
        result = get_svg(_ID, raw=True)

        self.assertEqual(result, PLAIN_BODY)
        self.assertNotIn('id="specmgr"', result)

    def test_numbered_and_windowed(self) -> None:
        lines = PLAIN_BODY.splitlines()

        self.assertEqual(get_svg(_ID, raw=True, offset=2, limit=2), f"{lines[1]}\n{lines[2]}\n")
        self.assertEqual(get_svg(_ID, raw=True, offset=2, limit=2, numbered=True), f"2: {lines[1]}\n3: {lines[2]}\n")
        self.assertEqual(get_svg(_ID, raw=True, numbered=True).splitlines()[0], f"1: {SVG_OPEN}")
        self.assertEqual(get_svg(_ID, raw=True, offset=99), "")

    def test_non_raw_holds_no_body(self) -> None:
        result = get_svg(_ID)

        assert isinstance(result, SvgDocument)
        self.assertEqual(set(result.model_dump()), {"frontmatter", "title", "desc", "text_set"})
        self.assertEqual(result.title, "Order flow")
        self.assertEqual(result.desc, "How an order moves through the shop.")

    def test_read_arguments_without_raw_are_value_errors(self) -> None:
        for kwargs in ({"offset": 1}, {"limit": 1}, {"numbered": True}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    get_svg(_ID, **kwargs)  # type: ignore[arg-type]


class TestUsageAndLookup(TempDocsTestCase):
    """The id and language guards (ACC-015) and the lookup (ACC-018: a document in a wrong shard)."""

    def test_invalid_ids_and_languages_raise_before_any_file_access(self) -> None:
        for kwargs in (
            {"id": "../etc"},
            {"id": "not-a-uuid"},
            {"id": _ID, "language": "zz"},
            {"id": _ID, "language": "D"},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    get_svg(**kwargs)  # type: ignore[arg-type]
        for language in ("zz", "../x", ""):
            with self.subTest(language=language):
                with self.assertRaises(ValueError):
                    list_svg(language=language)
        self.assertEqual(list(self.docs_root.iterdir()), [])

    def test_an_unknown_id_is_not_found(self) -> None:
        with self.assertRaises(SvgNotFoundError):
            get_svg(_ID)

    def test_a_document_in_a_wrong_shard_is_listed_and_found_by_id(self) -> None:
        path = self.place(document(PLAIN_BODY), _ID, shard="ab")

        self.assertEqual(list_svg().results[0].path, str(path.resolve()))
        result = get_svg(_ID)
        self.assertIsInstance(result, SvgDocument)

    def test_files_outside_the_shards_are_not_listed(self) -> None:
        for relative in ("x.svg", "zz/x.svg", "ab/cd/x.svg"):
            target = self.svg_dir() / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(document(PLAIN_BODY), encoding="utf-8")
        (self.svg_dir() / "ab").mkdir(exist_ok=True)
        (self.svg_dir() / "ab" / f"{_ID}-x.md").write_text(document(PLAIN_BODY), encoding="utf-8")

        self.assertEqual(list_svg().total, 0)
        with self.assertRaises(SvgNotFoundError):
            get_svg(_ID)

    def test_list_svg_glob_and_language(self) -> None:
        self.place(document(PLAIN_BODY), _ID)
        self.place(document(PLAIN_BODY), _ID, language="de")

        self.assertEqual(list_svg(glob="0f3a*").total, 1)
        self.assertEqual(list_svg(glob="ffff*").total, 0)
        self.assertEqual(list_svg(language="de").results[0].path, str(Path(self.stored_files("de")[0]).resolve()))


if __name__ == "__main__":
    unittest.main()
