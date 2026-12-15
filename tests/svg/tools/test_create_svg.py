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

"""Tests for the ``create_svg`` tool (feat-275-svg Phase 120): ACC-001, the ``title`` part of ACC-011, ACC-015."""

from __future__ import annotations

import importlib
import re
import unittest
from unittest import mock

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter as _SchemaFrontmatter
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter, parse_svg
from biz.dfch.specmgr.svg.models.v1._block import locate
from biz.dfch.specmgr.svg.tools._paths import SvgNotFoundError
from biz.dfch.specmgr.svg.tools.create_svg import create_svg
from biz.dfch.specmgr.svg.tools.get_svg import get_svg

from ._helpers import CORPUS, NO_TITLE_BODY, PLAIN_BODY, SVG_OPEN, TempDocsTestCase, document, read_fixture, split

#: The module, not the function the package re-exports under the same name.
create_svg_module = importlib.import_module("biz.dfch.specmgr.svg.tools.create_svg")

_OTHER_ID = "9a8b7c6d-1111-4222-8333-444455556666"

#: The canonical block of REQ-005 directly after the root start tag, preceded by one line break.
_CANONICAL_BLOCK = re.compile(
    r'\A(?P<open><svg [^>]*>)\n<metadata id="specmgr"><!\[CDATA\[\n---\n(?P<yaml>.*?)\n---\n\]\]></metadata>',
    re.DOTALL,
)


class TestCreateSvg(TempDocsTestCase):
    """ACC-001: the stored file, the block, the fresh frontmatter and the unchanged body."""

    def test_writes_the_sharded_file_with_the_canonical_block_and_the_body_unchanged(self) -> None:
        result = create_svg(PLAIN_BODY)

        self.assertIsInstance(result, SvgFrontmatter)
        path = self.svg_dir() / result.id[:2] / f"{result.id}-order-flow.svg"
        self.assertEqual(self.stored_files(), [path])
        text = path.read_text(encoding="utf-8")
        self.assertIsNotNone(_CANONICAL_BLOCK.match(text), text[:300])
        self.assertEqual(split(text)[1], PLAIN_BODY)
        self.assertEqual(parse_svg(text).frontmatter, result)

    def test_the_frontmatter_is_fresh(self) -> None:
        result = create_svg(PLAIN_BODY)

        assert isinstance(result, SvgFrontmatter)
        self.assertEqual(result.type, "svg")
        self.assertEqual(result.status, "draft")
        self.assertEqual(result.version, _SchemaFrontmatter.SCHEMA_VERSION)
        self.assertEqual(result.version, "2.0.0" if result.type in ("uc", "qa") else "1.0.0")
        self.assertEqual(result.version, "1.0.0")
        self.assertIsNotNone(result.created)
        self.assertEqual(result.created, result.updated)
        self.assertIsNone(result.classification)

    def test_returns_the_frontmatter_only(self) -> None:
        result = create_svg(PLAIN_BODY)

        self.assertEqual(type(result), SvgFrontmatter)

    def test_the_body_equals_the_content_for_every_lf_corpus_file(self) -> None:
        for path in sorted(CORPUS.rglob("*.svg")):
            content = read_fixture(path)
            if "\r" in content:
                continue  # CRLF is normalized by the shared read path, like a markdown document (issue #279)
            with self.subTest(file=path.name):
                title = None if locate(content).title is not None else "Inserted title"
                result = create_svg(content, title=title)
                self.assertIsInstance(result, SvgFrontmatter, result)
                body = get_svg(result.id, raw=True)
                expected = content if title is None else body
                self.assertEqual(body, expected)
                if title is not None:
                    self.assertIn("<title>Inserted title</title>", body)

    def test_a_block_in_the_content_is_discarded_and_gets_a_fresh_block_and_a_new_id(self) -> None:
        stale = document(PLAIN_BODY).replace("0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c", _OTHER_ID)
        invalid_yaml = PLAIN_BODY.replace(
            "<title>", '<metadata id="specmgr"><![CDATA[not: [valid yaml]]></metadata>\n  <title>', 1
        )
        for name, content in (("another document's block", stale), ("invalid yaml", invalid_yaml)):
            with self.subTest(case=name):
                result = create_svg(content)
                self.assertIsInstance(result, SvgFrontmatter, result)
                assert isinstance(result, SvgFrontmatter)
                self.assertNotEqual(result.id, _OTHER_ID)
                stored = get_svg(result.id)
                self.assertEqual(stored.frontmatter, result)

    def test_two_blocks_and_a_foreign_element_with_the_id_are_content_failures(self) -> None:
        block = '<metadata id="specmgr"><![CDATA[\n---\nid: x\n---\n]]></metadata>'
        two_blocks = PLAIN_BODY.replace("<title>", f"{block}\n{block}\n  <title>", 1)
        foreign = PLAIN_BODY.replace("<rect", '<g id="specmgr"/>\n  <rect', 1)
        for name, content in (("two blocks", two_blocks), ("g with the id", foreign)):
            with self.subTest(case=name):
                result = create_svg(content)
                self.assertIsInstance(result, ValidateResult)
                assert isinstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                self.assertLessEqual(len(result.errors[0].message), _MAX_VALIDATE_ERROR_CHARS)
                self.assertIn('id="specmgr"', result.errors[0].message)
                self.assertEqual(self.stored_files(), [])

    def test_the_title_parameter_is_inserted_xml_escaped(self) -> None:
        result = create_svg(NO_TITLE_BODY, title="Orders & <Payments>")

        assert isinstance(result, SvgFrontmatter)
        body = get_svg(result.id, raw=True)
        self.assertEqual(
            body, NO_TITLE_BODY.replace(SVG_OPEN, f"{SVG_OPEN}\n<title>Orders &amp; &lt;Payments&gt;</title>")
        )
        self.assertEqual(get_svg(result.id).title, "Orders & <Payments>")
        self.assertEqual(self.stored_files()[0].name, f"{result.id}-orders-payments.svg")

    def test_title_content_failures_write_nothing(self) -> None:
        empty_title = PLAIN_BODY.replace("<title>Order flow</title>", "<title>  </title>")
        cases = (
            ("no root title and no title parameter", NO_TITLE_BODY, None, "`title` parameter"),
            ("empty root title", empty_title, None, "empty"),
            ("a title parameter for content with a root title", PLAIN_BODY, "Another", "already has a root `title`"),
        )
        for name, content, title, needle in cases:
            with self.subTest(case=name):
                result = create_svg(content, title=title)
                self.assertIsInstance(result, ValidateResult)
                assert isinstance(result, ValidateResult)
                self.assertIn(needle, result.errors[0].message)
                self.assertEqual(self.stored_files(), [])

    def test_content_failures_of_the_input_form_and_the_profile_write_nothing(self) -> None:
        cases = {
            "doctype": "<!DOCTYPE svg>\n" + PLAIN_BODY,
            "script": PLAIN_BODY.replace("<rect", "<script>alert(1)</script>\n  <rect", 1),
            "truncated": PLAIN_BODY[:-10],
            "illegal character in content": PLAIN_BODY.replace("Order flow", "Order\x01flow"),
            "not svg": "<html/>",
        }
        for name, content in cases.items():
            with self.subTest(case=name):
                result = create_svg(content)
                self.assertIsInstance(result, ValidateResult)
                self.assertEqual(self.stored_files(), [])
        self.assertFalse(self.docs_root.joinpath("svg").exists())


class TestCreateSvgCallerUsage(TempDocsTestCase):
    """ACC-011 (the ``title`` part) and the id/language rules: ``ValueError`` before any file access."""

    def assert_rejected_before_file_access(self, **kwargs: object) -> ValueError:
        with mock.patch.object(create_svg_module, "prepare_body", side_effect=AssertionError("content was read")):
            with self.assertRaises(ValueError) as ctx:
                create_svg(**kwargs)  # type: ignore[arg-type]
        self.assertEqual(list(self.docs_root.iterdir()), [])
        result = ctx.exception
        return result

    def test_a_title_that_cannot_be_written_as_xml(self) -> None:
        for title in ("a ]]> b", "a\x01b", "a￾b", "   "):
            with self.subTest(title=title):
                self.assert_rejected_before_file_access(content=NO_TITLE_BODY, title=title)

    def test_the_cdata_end_and_the_control_character_name_the_cause(self) -> None:
        self.assertIn("]]>", str(self.assert_rejected_before_file_access(content=NO_TITLE_BODY, title="x]]>")))
        self.assertIn("U+0001", str(self.assert_rejected_before_file_access(content=NO_TITLE_BODY, title="x\x01")))

    def test_language_zz_and_malformed_languages(self) -> None:
        for language in ("zz", "DE", "../x", ""):
            with self.subTest(language=language):
                error = self.assert_rejected_before_file_access(content=PLAIN_BODY, language=language)
                self.assertIn("zz" if language == "zz" else "language", str(error))

    def test_the_feat_197_id_rules(self) -> None:
        self.assert_rejected_before_file_access(content=PLAIN_BODY, id=_OTHER_ID)
        self.assert_rejected_before_file_access(content=PLAIN_BODY, language="de")
        self.assert_rejected_before_file_access(content=PLAIN_BODY, language="de", id="../etc")
        self.assert_rejected_before_file_access(content=PLAIN_BODY, language="de", id="not-a-uuid")


class TestCreateSvgVariant(TempDocsTestCase):
    """ACC-015: a variant (``de``; ``fr`` in the subclass) under the EN source's file name; the feat-197 not-found and
    exists errors."""

    #: The variant language; the ``...Fr`` subclass reruns the class in ``fr`` (feat-298, ACC-002).
    language = "de"

    def test_a_variant_lives_under_the_same_file_name(self) -> None:
        source = create_svg(PLAIN_BODY)
        assert isinstance(source, SvgFrontmatter)

        variant = create_svg(PLAIN_BODY.replace("Order flow", "Bestellablauf"), id=source.id, language=self.language)

        assert isinstance(variant, SvgFrontmatter)
        self.assertEqual(variant.id, source.id)
        self.assertEqual(variant.status, "draft")
        en_path = self.stored_files()[0]
        variant_path = self.svg_dir(self.language) / source.id[:2] / en_path.name
        self.assertEqual(self.stored_files(self.language), [variant_path])
        self.assertEqual(get_svg(source.id, language=self.language).title, "Bestellablauf")
        self.assertEqual(get_svg(source.id).title, "Order flow")

    def test_a_missing_en_source_is_not_found(self) -> None:
        with self.assertRaises(SvgNotFoundError):
            create_svg(PLAIN_BODY, id=_OTHER_ID, language=self.language)
        self.assertEqual(self.stored_files(self.language), [])

    def test_an_existing_variant_is_never_overwritten(self) -> None:
        source = create_svg(PLAIN_BODY)
        assert isinstance(source, SvgFrontmatter)
        create_svg(PLAIN_BODY, id=source.id, language=self.language)
        before = self.stored_files(self.language)[0].read_bytes()

        with self.assertRaises(FileExistsError):
            create_svg(PLAIN_BODY.replace("Order flow", "Neu"), id=source.id, language=self.language)

        self.assertEqual(self.stored_files(self.language)[0].read_bytes(), before)

    def test_a_variant_content_failure_writes_nothing(self) -> None:
        source = create_svg(PLAIN_BODY)
        assert isinstance(source, SvgFrontmatter)

        result = create_svg(NO_TITLE_BODY, id=source.id, language=self.language)

        self.assertIsInstance(result, ValidateResult)
        self.assertEqual(self.stored_files(self.language), [])


class TestCreateSvgVariantFr(TestCreateSvgVariant):
    """The same variant cases in ``fr`` (feat-298 Task 120.135, ACC-002)."""

    language = "fr"


if __name__ == "__main__":
    unittest.main()
