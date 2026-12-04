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

"""Tests for ``parse_svg`` (REQ-004, REQ-006, REQ-008, REQ-009, REQ-016; ACC-003, the parse part of ACC-005).

Also the two pins on the failure exceptions: every ``parse_svg`` failure is an
``AssertionError``, a ``pydantic.ValidationError`` or a ``yaml.YAMLError`` (the three channels
the shared code catches), and every ``SvgParseError`` subclass survives the rebuild
``type(exc)(*exc.args)`` that ``DocCache`` does with a cached failure.
"""

from __future__ import annotations

import functools
import unittest
from unittest import mock
from xml.parsers import expat

import yaml
from pydantic import ValidationError

from biz.dfch.specmgr.svg.models.v1 import SvgDocument, parse_svg
from biz.dfch.specmgr.svg import models as svg_models
from biz.dfch.specmgr.svg.models.v1 import _errors as errors_module
from biz.dfch.specmgr.svg.models.v1 import parser as parser_module
from biz.dfch.specmgr.svg.models.v1._block import NOT_ADOPTED_MESSAGE
from biz.dfch.specmgr.svg.models.v1._errors import (
    SvgBlockError,
    SvgNotAdoptedError,
    SvgParseError,
    SvgPrecheckError,
    SvgRootError,
    SvgSecurityError,
    SvgSyntaxError,
    SvgTitleError,
)
from biz.dfch.specmgr.svg.models.v1._precheck import MAX_BLOCK_BYTES, MAX_BODY_BYTES

from ._fixtures import (
    PLAIN_BODY,
    SAMPLE_FRONTMATTER,
    SAMPLE_ID,
    SVG_OPEN,
    attack_files,
    corpus_files,
    document,
    frontmatter_text,
    raw_block,
    read_fixture,
    with_title,
)
from .test_precheck import _BILLION_LAUGHS, _EXTERNAL_ENTITY

_CAUGHT = (AssertionError, ValidationError, yaml.YAMLError)

#: Room for a tool prefix below the 300 characters at which the generic `validate` tool cuts a message.
_MAX_MESSAGE = 270

_BLOCK_OVERHEAD = len('\n<metadata id="specmgr"><![CDATA[\n\n]]></metadata>')


def _xml_escape(text: str) -> str:
    result = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return result


def _body_of_size(size: int) -> str:
    """Return a body with a root title that is exactly ``size`` bytes long."""
    frame = f"{SVG_OPEN}<title>Big</title><!----></svg>"
    result = frame.replace("<!---->", "<!--" + "x" * (size - len(frame)) + "-->")
    assert len(result.encode("utf-8")) == size
    return result


def _frontmatter_for_block_size(size: int) -> str:
    """Return a frontmatter text that makes the written block exactly ``size`` bytes long."""
    padding = size - _BLOCK_OVERHEAD - len(frontmatter_text(classification="").encode("utf-8"))
    result = frontmatter_text(classification="c" * padding)
    assert len(result.encode("utf-8")) + _BLOCK_OVERHEAD == size
    return result


@functools.lru_cache(maxsize=1)
def _failures() -> dict[str, tuple[str, type[Exception]]]:
    """Return the inputs that must fail, one per kind of failure, with the class that reports it."""
    result: dict[str, tuple[str, type[Exception]]] = {
        "empty text": ("", SvgSyntaxError),
        "not xml": ("hello", SvgSyntaxError),
        "truncated": (document()[:-20], SvgSyntaxError),
        "illegal xml character": (document().replace("Order", "Or\x01der"), SvgSyntaxError),
        "lone surrogate": (document().replace("Order", "Or\ud800der"), SvgPrecheckError),
        "lower-case doctype": (f"<!doctype svg>{document()}", SvgSyntaxError),
        "undefined entity": (document().replace("Order", "&nbsp;Order"), SvgSyntaxError),
        "second root element": (document() + "<svg/>", SvgSyntaxError),
        "doctype": ('<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "x.dtd">\n' + document(), SvgPrecheckError),
        "external entity": (_EXTERNAL_ENTITY, SvgPrecheckError),
        "billion laughs": (_BILLION_LAUGHS, SvgPrecheckError),
        "latin-1 declaration": ('<?xml version="1.0" encoding="ISO-8859-1"?>\n' + document(), SvgPrecheckError),
        "prefixed root": (
            '<svg:svg xmlns:svg="http://www.w3.org/2000/svg"><svg:title>a</svg:title></svg:svg>',
            SvgRootError,
        ),
        "self-closing root": ('<svg xmlns="http://www.w3.org/2000/svg"/>', SvgRootError),
        "non-svg root": ('<html xmlns="http://www.w3.org/1999/xhtml"><body/></html>', SvgRootError),
        "wrong namespace": ('<svg xmlns="http://www.w3.org/2000/SVG"><title>a</title></svg>', SvgRootError),
        "no namespace": ("<svg><title>a</title></svg>", SvgRootError),
        "script": (document(PLAIN_BODY.replace("<rect", "<script/><rect")), SvgSecurityError),
        "no block": (PLAIN_BODY, SvgNotAdoptedError),
        "two blocks": (document().replace("</svg>", '<metadata id="specmgr">x</metadata></svg>'), SvgBlockError),
        "id on a g element": (document(PLAIN_BODY).replace("<rect", '<g id="specmgr"/><rect'), SvgBlockError),
        "block with a child element": (
            raw_block(f'<![CDATA[\n{SAMPLE_FRONTMATTER}\n]]><rdf:RDF xmlns:rdf="urn:example:rdf"/>'),
            SvgBlockError,
        ),
        "block with a comment": (raw_block(f"<![CDATA[\n{SAMPLE_FRONTMATTER}\n]]><!-- c -->"), SvgBlockError),
        "block with a processing instruction": (
            raw_block(f"<![CDATA[\n{SAMPLE_FRONTMATTER}\n]]><?p i?>"),
            SvgBlockError,
        ),
        "empty block": (raw_block(""), SvgBlockError),
        "block without delimiters": (raw_block(f"id: {SAMPLE_ID}\ntype: svg"), SvgBlockError),
        "block without a closing delimiter": (raw_block(f"---\nid: {SAMPLE_ID}\ntype: svg"), SvgBlockError),
        "text after the frontmatter": (raw_block(f"{SAMPLE_FRONTMATTER}\nextra\n---"), SvgBlockError),
        "malformed yaml": (document(frontmatter=frontmatter_text(classification="[unclosed")), yaml.YAMLError),
        "wrong type": (document(frontmatter=frontmatter_text(type="set")), ValidationError),
        "non-canonical id": (document(frontmatter=frontmatter_text(id=SAMPLE_ID.upper())), ValidationError),
        "missing id": (document(frontmatter=frontmatter_text(id=None)), ValidationError),
        "non-semver version": (document(frontmatter=frontmatter_text(version="1.0")), ValidationError),
        "malformed timestamp": (document(frontmatter=frontmatter_text(updated="2026-11-28")), ValidationError),
        "out-of-vocabulary status": (document(frontmatter=frontmatter_text(status="done")), ValidationError),
        "value with the cdata end marker": (
            raw_block(_xml_escape("\n" + frontmatter_text(classification="a ]]> b") + "\n")),
            ValidationError,
        ),
        "missing root title": (document(f"{SVG_OPEN}<g><title>tooltip</title></g></svg>"), SvgTitleError),
        "empty root title": (document(f"{SVG_OPEN}<title> </title></svg>"), SvgTitleError),
        "body too large": (document(_body_of_size(MAX_BODY_BYTES + 1)), SvgPrecheckError),
        "block too large": (document(frontmatter=_frontmatter_for_block_size(MAX_BLOCK_BYTES + 1)), SvgBlockError),
    }
    return result


class TestParseSvg(unittest.TestCase):
    """Tests for accepted documents."""

    def test_a_document_parses_to_the_frontmatter_the_title_the_desc_and_the_text_set(self) -> None:
        result = parse_svg(document())

        self.assertIsInstance(result, SvgDocument)
        self.assertEqual(result.frontmatter.id, SAMPLE_ID)
        self.assertEqual(result.frontmatter.type, "svg")
        self.assertEqual(result.frontmatter.status, "draft")
        self.assertEqual(result.frontmatter.created, "2026-11-28T07:00:00.000+01:00")
        self.assertIsNone(result.frontmatter.classification)
        self.assertEqual(result.title, "Order flow")
        self.assertEqual(result.desc, "How an order moves through the shop.")
        self.assertEqual(result.text_set, "Order flow\nHow an order moves through the shop.")

    def test_the_body_is_not_part_of_the_model(self) -> None:
        self.assertEqual(set(SvgDocument.model_fields), {"frontmatter", "title", "desc", "text_set"})

    def test_a_document_without_a_root_desc_has_none(self) -> None:
        for desc in ("", "<desc/>", "<desc> \n </desc>", "<g><desc>nested</desc></g>"):
            with self.subTest(desc=desc):
                result = parse_svg(document(f"{SVG_OPEN}<title>Order flow</title>{desc}</svg>"))

                self.assertIsNone(result.desc)
                self.assertEqual(result.text_set, "Order flow")

    def test_the_text_set_holds_no_label_and_no_nested_title(self) -> None:
        body = (
            f"{SVG_OPEN}<title>Order flow</title><desc>Shop overview</desc>"
            "<g><title>tooltipword</title><desc>nesteddesc</desc><text>labelword</text></g></svg>"
        )

        result = parse_svg(document(body))

        self.assertEqual(result.text_set, "Order flow\nShop overview")

    def test_cdata_and_escaped_character_data_parse_to_the_identical_frontmatter(self) -> None:
        frontmatter = frontmatter_text(classification="'a < b & c > d'")
        as_cdata = raw_block(f"<![CDATA[\n{frontmatter}\n]]>")
        as_escaped = raw_block(_xml_escape(f"\n{frontmatter}\n"))

        first = parse_svg(as_cdata)
        second = parse_svg(as_escaped)

        self.assertEqual(first.frontmatter, second.frontmatter)
        self.assertEqual(first.frontmatter.classification, "a < b & c > d")
        self.assertEqual(first, second)

    def test_an_unquoted_timestamp_is_normalized_like_in_every_other_domain(self) -> None:
        text = document(frontmatter=frontmatter_text(created="2026-11-28 07:00:00.000+01:00"))

        self.assertEqual(parse_svg(text).frontmatter.created, "2026-11-28T07:00:00.000+01:00")

    def test_every_corpus_file_parses_once_it_has_a_title_and_a_block(self) -> None:
        for path in corpus_files():
            with self.subTest(file=path.name):
                text = document(with_title(read_fixture(path)))

                result = parse_svg(text)

                self.assertEqual(result.frontmatter.id, SAMPLE_ID)
                self.assertTrue(result.title)

    def test_a_file_with_a_byte_order_mark_is_accepted(self) -> None:
        text = document("﻿" + PLAIN_BODY)
        self.assertTrue(text.startswith("﻿<svg"))

        self.assertEqual(parse_svg(text).title, "Order flow")

    def test_a_body_of_exactly_the_limit_is_accepted_and_one_byte_more_is_rejected(self) -> None:
        self.assertEqual(parse_svg(document(_body_of_size(MAX_BODY_BYTES))).title, "Big")

        with self.assertRaises(SvgPrecheckError) as ctx:
            parse_svg(document(_body_of_size(MAX_BODY_BYTES + 1)))

        self.assertIn(
            f"is {MAX_BODY_BYTES + 1} bytes, more than the limit of {MAX_BODY_BYTES} bytes", str(ctx.exception)
        )
        self.assertIn("fix: reduce the image", str(ctx.exception))

    def test_a_block_of_exactly_the_limit_is_accepted_and_one_byte_more_is_rejected(self) -> None:
        at_limit = _frontmatter_for_block_size(MAX_BLOCK_BYTES)
        self.assertEqual(
            len(parse_svg(document(frontmatter=at_limit)).frontmatter.classification or ""),
            len(at_limit) - len(frontmatter_text(classification="")),
        )

        with self.assertRaises(SvgBlockError) as ctx:
            parse_svg(document(frontmatter=_frontmatter_for_block_size(MAX_BLOCK_BYTES + 1)))

        self.assertIn(
            f"the specmgr block is {MAX_BLOCK_BYTES + 1} bytes, more than the limit of {MAX_BLOCK_BYTES} bytes",
            str(ctx.exception),
        )
        self.assertIn("fix: shorten the frontmatter values", str(ctx.exception))

    def test_a_body_and_a_block_both_at_their_limits_are_accepted_together(self) -> None:
        text = document(_body_of_size(MAX_BODY_BYTES), _frontmatter_for_block_size(MAX_BLOCK_BYTES))
        self.assertEqual(len(text.encode("utf-8")), MAX_BODY_BYTES + MAX_BLOCK_BYTES)

        self.assertEqual(parse_svg(text).title, "Big")


class TestPackageExports(unittest.TestCase):
    """The names the ``svg.models`` packages export."""

    def test_the_models_package_exports_the_parser_and_the_main_classes(self) -> None:
        self.assertIs(svg_models.parse_svg, parse_svg)
        self.assertIs(svg_models.SvgDocument, SvgDocument)
        self.assertIs(svg_models.SvgParseError, SvgParseError)
        self.assertIs(svg_models.SvgNotAdoptedError, SvgNotAdoptedError)
        self.assertIs(svg_models.SvgSyntaxError, SvgSyntaxError)
        self.assertEqual(svg_models.SvgFrontmatter.model_fields["type"].default, "svg")

    def test_the_parser_module_exports_the_error_hierarchy(self) -> None:
        for name in (
            "SvgParseError",
            "SvgPrecheckError",
            "SvgSyntaxError",
            "SvgRootError",
            "SvgBlockError",
            "SvgNotAdoptedError",
            "SvgSecurityError",
            "SvgTitleError",
        ):
            with self.subTest(name=name):
                self.assertIs(getattr(parser_module, name), getattr(errors_module, name))


class TestParseSvgFailures(unittest.TestCase):
    """Tests for rejected documents: the class, the cause and the fix."""

    def test_every_failure_is_reported_by_its_class(self) -> None:
        for name, (text, expected) in _failures().items():
            with self.subTest(case=name):
                with self.assertRaises(expected):
                    parse_svg(text)

    def test_every_failure_is_one_of_the_three_caught_channels(self) -> None:
        texts = {name: text for name, (text, _) in _failures().items()}
        texts.update({f"attack {path.name}": document(with_title(read_fixture(path))) for path in attack_files()})
        for name, text in texts.items():
            with self.subTest(case=name):
                with self.assertRaises(_CAUGHT):
                    parse_svg(text)

    def test_every_svg_parse_error_names_a_fix(self) -> None:
        for name, (text, expected) in _failures().items():
            if not issubclass(expected, SvgParseError):
                continue
            with self.subTest(case=name):
                with self.assertRaises(SvgParseError) as ctx:
                    parse_svg(text)

                self.assertTrue(str(ctx.exception).startswith("svg: "))
                self.assertIn("; fix: ", str(ctx.exception))

    def test_no_svg_parse_error_is_longer_than_the_cap_of_the_validate_tool(self) -> None:
        for name, (text, expected) in _failures().items():
            if not issubclass(expected, SvgParseError):
                continue
            with self.subTest(case=name):
                with self.assertRaises(SvgParseError) as ctx:
                    parse_svg(text)

                self.assertLessEqual(len(str(ctx.exception)), _MAX_MESSAGE)

    def test_every_raised_svg_parse_error_survives_the_doc_cache_rebuild(self) -> None:
        for name, (text, expected) in _failures().items():
            if not issubclass(expected, SvgParseError):
                continue
            with self.subTest(case=name):
                with self.assertRaises(SvgParseError) as ctx:
                    parse_svg(text)
                error = ctx.exception

                rebuilt = type(error)(*error.args)

                self.assertIs(type(rebuilt), type(error))
                self.assertEqual(str(rebuilt), str(error))
                self.assertEqual(rebuilt.args, error.args)
                self.assertEqual(len(error.args), 1)

    def test_every_svg_parse_error_subclass_is_built_from_its_message_alone(self) -> None:
        subclasses = [
            value
            for value in vars(errors_module).values()
            if isinstance(value, type) and issubclass(value, SvgParseError)
        ]
        self.assertEqual(
            {cls.__name__ for cls in subclasses},
            {
                "SvgParseError",
                "SvgPrecheckError",
                "SvgSyntaxError",
                "SvgRootError",
                "SvgBlockError",
                "SvgNotAdoptedError",
                "SvgSecurityError",
                "SvgTitleError",
            },
        )
        raised = {expected for _, expected in _failures().values() if issubclass(expected, SvgParseError)}
        self.assertEqual(raised, set(subclasses) - {SvgParseError})
        for cls in subclasses:
            with self.subTest(cls=cls.__name__):
                error = cls("svg: a cause; fix: a fix")

                rebuilt = type(error)(*error.args)

                self.assertIsInstance(error, AssertionError)
                self.assertIs(type(rebuilt), cls)
                self.assertEqual(str(rebuilt), "svg: a cause; fix: a fix")
                self.assertEqual(vars(rebuilt), {})

    def test_the_xml_parser_is_not_called_for_a_doctype_or_an_entity(self) -> None:
        # Build the inputs before the patch: building them composes documents with expat, and the cached builder
        # runs on its first call, which may be this test's when it runs alone or first in its worker.
        failures = _failures()
        for name in ("external entity", "billion laughs", "doctype", "latin-1 declaration", "lone surrogate"):
            with self.subTest(case=name):
                with mock.patch.object(expat, "ParserCreate", side_effect=AssertionError("parser called")) as create:
                    with self.assertRaises(SvgPrecheckError):
                        parse_svg(failures[name][0])

                create.assert_not_called()

    def test_the_xml_parser_pin_would_notice_a_call(self) -> None:
        with mock.patch.object(expat, "ParserCreate", side_effect=RuntimeError("parser called")) as create:
            with self.assertRaises(RuntimeError):
                parse_svg(document())

        create.assert_called_once()

    def test_a_syntax_error_carries_the_expat_error_as_its_cause_only(self) -> None:
        with self.assertRaises(SvgSyntaxError) as ctx:
            parse_svg(document()[:-20])

        self.assertIsInstance(ctx.exception.__cause__, expat.ExpatError)
        self.assertRegex(str(ctx.exception), r"not well-formed XML: .+, at column \d+ \(file line \d+\); fix: ")

    def test_a_file_without_a_block_reports_the_general_adopt_pointer(self) -> None:
        for body in (PLAIN_BODY, read_fixture(corpus_files()[0])):
            with self.subTest(body=body[:40]):
                with self.assertRaises(SvgNotAdoptedError) as ctx:
                    parse_svg(body)

                self.assertEqual(str(ctx.exception), NOT_ADOPTED_MESSAGE)

    def test_a_missing_block_wins_over_a_missing_title(self) -> None:
        with self.assertRaises(SvgNotAdoptedError):
            parse_svg(f"{SVG_OPEN}<rect/></svg>")

    def test_the_security_profile_is_checked_before_the_block(self) -> None:
        with self.assertRaises(SvgSecurityError):
            parse_svg(PLAIN_BODY.replace("<rect", "<script/><rect"))

    def test_block_rejections_name_the_fix(self) -> None:
        cases = {
            "two blocks": "fix: keep the one block",
            "id on a g element": "fix: give that element another id",
            "block with a child element": "fix: remove it, or import the file again with `adopt_svg`",
            "block with a comment": "fix: remove it, or import the file again with `adopt_svg`",
            "block with a processing instruction": "fix: remove it, or import the file again with `adopt_svg`",
            "empty block": "fix: import the file again with `adopt_svg`",
            "block without delimiters": "fix: import the file again with `adopt_svg`",
            "text after the frontmatter": "fix: remove that text",
        }
        for name, fix in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(SvgBlockError) as ctx:
                    parse_svg(_failures()[name][0])

                self.assertIn(fix, str(ctx.exception))

    def test_title_rejections_name_the_fix(self) -> None:
        with self.assertRaises(SvgTitleError) as missing:
            parse_svg(_failures()["missing root title"][0])
        with self.assertRaises(SvgTitleError) as empty:
            parse_svg(_failures()["empty root title"][0])

        self.assertIn("has no `title` child element", str(missing.exception))
        self.assertIn("a nested `title` is a tooltip", str(missing.exception))
        self.assertIn("fix: add `<title>...</title>` as a child of the root `svg` element", str(missing.exception))
        self.assertIn("the root `title` element is empty", str(empty.exception))
        self.assertIn("fix: write the title text into the root `title` element", str(empty.exception))

    def test_frontmatter_value_failures_name_the_field_and_the_cause(self) -> None:
        cases = {
            "wrong type": ("field 'type'", "svg"),
            "non-canonical id": ("field 'id'", "canonical lowercase-hex UUID"),
            "missing id": ("field 'id'", "Field required"),
            "non-semver version": ("field 'version'", "version"),
            "malformed timestamp": ("field 'updated'", "date+time variant"),
            "out-of-vocabulary status": ("field 'status'", "status must be one of ['draft', 'final', 'review']"),
            "value with the cdata end marker": ("svg frontmatter block", "remove ']]>' from the value"),
        }
        for name, (where, cause) in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(ValidationError) as ctx:
                    parse_svg(_failures()[name][0])

                self.assertIn("svg frontmatter block", str(ctx.exception))
                self.assertIn(where, str(ctx.exception))
                self.assertIn(cause, str(ctx.exception))


class TestFrontmatterLineReferences(unittest.TestCase):
    """The line references of the frontmatter error channels are file lines."""

    def test_a_validation_error_names_the_file_line_of_the_field(self) -> None:
        text = document(frontmatter=frontmatter_text(status="done"))
        line = 1 + text[: text.index("status: done")].count("\n")
        self.assertEqual(line, 10)

        with self.assertRaises(ValidationError) as ctx:
            parse_svg(text)

        self.assertIn(f"field 'status' (document line {line})", str(ctx.exception))

    def test_the_line_follows_the_position_of_the_block(self) -> None:
        frontmatter = frontmatter_text(status="done")
        text = f'<?xml version="1.0"?>\n<!-- c -->\n{SVG_OPEN}\n<title>a</title>\n<g>\n<metadata id="specmgr">\n\n\n<![CDATA[\n\n{frontmatter}\n]]></metadata></g></svg>'
        line = 1 + text[: text.index("status: done")].count("\n")
        self.assertEqual(line, 18)

        with self.assertRaises(ValidationError) as ctx:
            parse_svg(text)

        self.assertIn(f"field 'status' (document line {line})", str(ctx.exception))

    def test_the_line_is_right_for_an_escaped_block_on_the_tag_line(self) -> None:
        frontmatter = frontmatter_text(status="done")
        text = raw_block(_xml_escape(frontmatter))
        line = 1 + text[: text.index("status: done")].count("\n")

        with self.assertRaises(ValidationError) as ctx:
            parse_svg(text)

        self.assertIn(f"field 'status' (document line {line})", str(ctx.exception))

    def test_a_yaml_error_names_the_file_line(self) -> None:
        text = document(frontmatter=frontmatter_text(classification="[unclosed"))
        line = 1 + text[: text.index("classification: [unclosed")].count("\n")

        with self.assertRaises(yaml.YAMLError) as ctx:
            parse_svg(text)

        self.assertIn("the frontmatter block", str(ctx.exception))
        self.assertIn(f"line {line},", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
