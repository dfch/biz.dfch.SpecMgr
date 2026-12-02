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

"""Tests for ``parse_svg``, the example/template/schema tools and ``_write`` (feat-275-svg Phase 120)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest import mock

from pydantic.json_schema import GenerateJsonSchema

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools import _packaged_data
from biz.dfch.specmgr.svg.models.v1 import SCHEMA_COMMENT_VERSION, SvgDocument, SvgFrontmatter, parse_svg
from biz.dfch.specmgr.svg.models.v1._block import NOT_ADOPTED_MESSAGE
from biz.dfch.specmgr.svg.tools._write import compose_document, frontmatter_text, write_svg_file
from biz.dfch.specmgr.svg.tools.get_svg_example import get_svg_example
from biz.dfch.specmgr.svg.tools.get_svg_schema import get_svg_schema
from biz.dfch.specmgr.svg.tools.get_svg_template import get_svg_template
from biz.dfch.specmgr.svg.tools.parse_svg import parse_svg as parse_svg_tool

from ._helpers import NO_TITLE_BODY, PLAIN_BODY, TempDocsTestCase, document, split

_ID = "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"


class TestParseSvgTool(TempDocsTestCase):
    """``parse_svg``: any ``.svg`` path, the non-raising ``ValidateResult``, the file-access errors."""

    def test_parses_a_file_anywhere(self) -> None:
        path = self.source_file(document(PLAIN_BODY))

        result = parse_svg_tool(str(path))

        self.assertIsInstance(result, SvgDocument)
        assert isinstance(result, SvgDocument)
        self.assertEqual(result.frontmatter.id, _ID)

    def test_never_compares_the_id_with_the_file_name(self) -> None:
        path = self.source_file(document(PLAIN_BODY), name="ffffffff-ffff-4fff-8fff-ffffffffffff-other.svg")

        self.assertIsInstance(parse_svg_tool(str(path)), SvgDocument)

    def test_a_failure_is_a_validate_result(self) -> None:
        for name, text in (("not adopted", PLAIN_BODY), ("no title", document(NO_TITLE_BODY)), ("truncated", "<svg")):
            with self.subTest(case=name):
                result = parse_svg_tool(str(self.source_file(text)))
                self.assertIsInstance(result, ValidateResult)
                assert isinstance(result, ValidateResult)
                self.assertFalse(result.valid)
        result = parse_svg_tool(str(self.source_file(PLAIN_BODY)))
        assert isinstance(result, ValidateResult)
        self.assertIn(NOT_ADOPTED_MESSAGE[:60], result.errors[0].message)

    def test_the_suffix_and_the_file_access_errors(self) -> None:
        with self.assertRaises(ValueError):
            parse_svg_tool(str(self.source_file(document(PLAIN_BODY), name="x.md")))
        with self.assertRaises(FileNotFoundError):
            parse_svg_tool(str(self.parent / "missing.svg"))


class TestPackagedExampleTemplateSchema(unittest.TestCase):
    """The packaged example, template and schema."""

    def test_the_example_and_the_template_are_valid_documents(self) -> None:
        for name, text in (("example", get_svg_example()), ("template", get_svg_template())):
            with self.subTest(file=name):
                doc = parse_svg(text)
                self.assertEqual(doc.frontmatter.type, "svg")
                self.assertTrue(doc.title)
                self.assertTrue(doc.desc)
                self.assertTrue(text.split("\n", 2)[1].startswith("<svg "))
                self.assertTrue(text.split("\n", 3)[2].startswith('<metadata id="specmgr"><![CDATA['))

    def test_the_tools_return_the_packaged_files(self) -> None:
        self.assertEqual(get_svg_example(), _packaged_data.read_packaged_text("svg", "example", "svg"))
        self.assertEqual(get_svg_template(), _packaged_data.read_packaged_text("svg", "template", "svg"))
        self.assertEqual(get_svg_schema(), _packaged_data.read_packaged_text("svg", "schema", "json"))

    def test_the_schema_is_the_regenerated_svg_document_schema(self) -> None:
        schema_dict = SvgDocument.model_json_schema()
        schema_dict["$schema"] = GenerateJsonSchema.schema_dialect
        schema_dict["$comment"] = SCHEMA_COMMENT_VERSION

        self.assertEqual(get_svg_schema(), json.dumps(schema_dict, indent=2, sort_keys=True) + "\n")
        data = json.loads(get_svg_schema())
        self.assertEqual(set(data["properties"]), {"frontmatter", "title", "desc", "text_set"})

    def test_a_missing_packaged_file_raises(self) -> None:
        with mock.patch.object(_packaged_data, "packaged_data_path", return_value=Path("/nonexistent/x.svg")):
            for tool in (get_svg_example, get_svg_template, get_svg_schema):
                with self.subTest(tool=tool.__name__):
                    with self.assertRaises(FileNotFoundError):
                        tool()


class TestWrite(TempDocsTestCase):
    """``_write``: the frontmatter text, compose and validate, the replacing write."""

    def frontmatter(self) -> SvgFrontmatter:
        result = SvgFrontmatter(
            id=_ID, type="svg", status="draft", created="2026-11-29T10:11:12.345+01:00", version="1.0.0"
        )
        return result

    def test_the_frontmatter_text_is_the_markdown_domains_yaml(self) -> None:
        result = frontmatter_text(self.frontmatter())

        self.assertTrue(result.startswith("---\n"))
        self.assertTrue(result.endswith("\n---"))
        self.assertIn(f"id: {_ID}\n", result)
        self.assertIn("type: svg\n", result)

    def test_compose_document_round_trips(self) -> None:
        text, doc = compose_document(PLAIN_BODY, self.frontmatter())

        self.assertEqual(doc.frontmatter, self.frontmatter())
        self.assertEqual(split(text)[1], PLAIN_BODY)
        self.assertEqual(parse_svg(text), doc)

    def test_compose_document_validates_the_whole_text(self) -> None:
        with self.assertRaises(AssertionError):
            compose_document(NO_TITLE_BODY, self.frontmatter())

    def test_the_write_replaces_the_file_and_leaves_no_temporary_file(self) -> None:
        path = self.parent / "out.svg"
        path.write_text("old", encoding="utf-8")

        write_svg_file(path, "new")

        self.assertEqual(path.read_text(encoding="utf-8"), "new")
        self.assertEqual(sorted(p.name for p in self.parent.iterdir()), ["docs", "out.svg"])

    def test_a_failed_write_keeps_the_old_file(self) -> None:
        path = self.parent / "out.svg"
        path.write_text("old", encoding="utf-8")

        with mock.patch("os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                write_svg_file(path, "new")

        self.assertEqual(path.read_text(encoding="utf-8"), "old")
        self.assertEqual(sorted(p.name for p in self.parent.iterdir()), ["docs", "out.svg"])


if __name__ == "__main__":
    unittest.main()
