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

"""The review fixes of feat-275-svg Phase 190 at the tool level.

- Task 190.130 (review E3): a rejection names the line of the text the caller submitted (for
  ``update`` in line-range mode and ``edit``, of the resulting body), not of the text composed
  from it, on every surface that composes before it checks: ``validate(full=False)``,
  ``create_svg``, ``adopt_svg``, ``update`` and ``edit``.
- Task 190.140 (review G5): every rejection keeps its cause, its line and its complete fix within
  the 300-character cap of the ``ValidateResult``, for every rule of the security profile and for
  the other rejections whose cause holds a name or a value of the content.
- Task 190.160 (review I1): ``adopt_svg`` checks the source file's size with ``stat()`` before it
  reads the file.
- Task 190.170 (review S4): a stored file that changes between the lookup and the read of its body
  is the ``ParseFailureResult``, never a bare ``SvgParseError``.
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models import ParseFailureResult, ValidateResult
from biz.dfch.specmgr.general.tools.edit import edit
from biz.dfch.specmgr.general.tools.set_classification import set_classification
from biz.dfch.specmgr.general.tools.set_status import set_status
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS, validate
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter
from biz.dfch.specmgr.svg.models.v1._errors import MAX_MESSAGE_CHARS
from biz.dfch.specmgr.svg.models.v1._precheck import MAX_BLOCK_BYTES, MAX_BODY_BYTES, precheck
from biz.dfch.specmgr.svg.models.v1._security import (
    RULE_ATTRIBUTE_LINE_BREAK,
    RULE_COMMENT,
    RULE_CSS_IMPORT,
    RULE_CSS_URL,
    RULE_EVENT_ATTRIBUTE,
    RULE_FOREIGN_ELEMENT,
    RULE_HREF,
    RULE_INTEGRATION_POINT,
    RULE_PROCESSING_INSTRUCTION,
    RULE_STYLE_CHILD,
    RULE_SVG_ELEMENT,
    RULE_URL_ATTRIBUTE,
    RULE_XHTML_ELEMENT,
    RULE_XML_BASE,
    security_findings,
)
from biz.dfch.specmgr.svg.tools.adopt_svg import adopt_svg
from biz.dfch.specmgr.svg.tools.create_svg import create_svg
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.svg.tools.list_svg import list_svg

from ..models.v1._fixtures import SAMPLE_ID
from ._helpers import PLAIN_BODY, SVG_OPEN, TempDocsTestCase, document

#: The modules whose ``load_by_id`` a test patches (the packages re-export the functions under the same names).
edit_module = importlib.import_module("biz.dfch.specmgr.general.tools.edit")
set_classification_module = importlib.import_module("biz.dfch.specmgr.general.tools.set_classification")
set_status_module = importlib.import_module("biz.dfch.specmgr.general.tools.set_status")
update_module = importlib.import_module("biz.dfch.specmgr.general.tools.update")
get_svg_module = importlib.import_module("biz.dfch.specmgr.svg.tools.get_svg")

_SVG = "svg"
_LINE = re.compile(r"\(file line (\d+)\); fix: ")
_TRUNCATED = "... (truncated)"

#: A six-line body whose ``script`` element is on line 4 (the reviewer's E3 sample).
_SCRIPT_ON_LINE_4 = f"{SVG_OPEN}\n<title>T</title>\n<g>\n<script>x</script>\n</g>\n</svg>\n"

#: A five-line body without a root ``title`` whose ``script`` element is on line 3.
_NO_TITLE_SCRIPT_ON_LINE_3 = f"{SVG_OPEN}\n<g>\n<script>x</script>\n</g>\n</svg>\n"


def _message(result: object) -> str:
    """Return the one message of a ``ValidateResult``."""
    assert isinstance(result, ValidateResult), result
    assert not result.valid
    assert len(result.errors) == 1, result.errors
    message = result.errors[0].message
    return message


def _line(result: object) -> int:
    """Return the file line a rejection names."""
    match = _LINE.search(_message(result))
    assert match is not None, _message(result)
    result_line = int(match.group(1))
    return result_line


class TestValidateReportsTheCallersLine(TempDocsTestCase):
    """Task 190.130: ``validate(type="svg", full=False)``."""

    def test_a_security_finding_names_the_line_of_the_content(self) -> None:
        # Before the fix: line 15 (the composed text, with the 11-line block after the root start tag).
        self.assertEqual(_line(validate(type=_SVG, content=_SCRIPT_ON_LINE_4, full=False)), 4)

    def test_a_finding_on_the_root_start_tag_names_line_1(self) -> None:
        content = _SCRIPT_ON_LINE_4.replace("<script>x</script>", "<rect/>").replace("viewBox", 'onload="x" viewBox')

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 1)

    def test_an_empty_root_title_names_its_line(self) -> None:
        content = f"{SVG_OPEN}\n<desc>d</desc>\n\n<title> </title>\n</svg>\n"

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 4)

    def test_a_block_removed_from_the_content_does_not_shift_the_line(self) -> None:
        content = (
            f"{SVG_OPEN}\n<title>T</title>\n"
            '<metadata id="specmgr"><![CDATA[\n---\nanything\n---\n]]></metadata>\n'
            "<g>\n<script>x</script>\n</g>\n</svg>\n"
        )
        self.assertEqual(content.splitlines()[9 - 1], "<script>x</script>")

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 9)

    def test_full_true_names_the_line_of_the_stored_file(self) -> None:
        text = document(PLAIN_BODY.replace("<rect", "<script/><rect"))
        expected = next(number for number, line in enumerate(text.splitlines(), 1) if "<script/>" in line)

        self.assertEqual(_line(validate(type=_SVG, content=text, full=True)), expected)


class TestCreateAndAdoptReportTheCallersLine(TempDocsTestCase):
    """Task 190.130: ``create_svg`` and ``adopt_svg`` (with the inserted root ``title`` and block)."""

    def test_create_svg_with_and_without_a_title_parameter(self) -> None:
        self.assertEqual(_line(create_svg(content=_NO_TITLE_SCRIPT_ON_LINE_3, title="T")), 3)
        self.assertEqual(_line(create_svg(content=_SCRIPT_ON_LINE_4)), 4)
        self.assertEqual(self.stored_files(), [])

    def test_adopt_svg_for_a_new_document(self) -> None:
        source = self.source_file(_NO_TITLE_SCRIPT_ON_LINE_3)

        self.assertEqual(_line(adopt_svg(path=str(source), title="T")), 3)
        self.assertEqual(self.stored_files(), [])

    def test_adopt_svg_importing_again_with_the_stored_title(self) -> None:
        stored = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")
        before = stored.read_bytes()
        source = self.source_file(_NO_TITLE_SCRIPT_ON_LINE_3)

        self.assertEqual(_line(adopt_svg(path=str(source), id=SAMPLE_ID)), 3)
        self.assertEqual(stored.read_bytes(), before)


class TestUpdateAndEditReportTheLineOfTheResultingBody(TempDocsTestCase):
    """Task 190.130: ``update`` (whole body and line range) and ``edit``."""

    def setUp(self) -> None:
        super().setUp()
        self.path = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")
        self.before = self.path.read_bytes()
        self.assertEqual(PLAIN_BODY.splitlines()[3], '  <rect x="1" y="1" width="8" height="8"/>')

    def tearDown(self) -> None:
        self.assertEqual(self.path.read_bytes(), self.before)
        super().tearDown()

    def test_update_whole_body(self) -> None:
        self.assertEqual(_line(update(id=SAMPLE_ID, type=_SVG, content=_SCRIPT_ON_LINE_4)), 4)

    def test_update_line_range(self) -> None:
        self.assertEqual(_line(update(id=SAMPLE_ID, type=_SVG, content="  <script/>\n", offset=4, limit=1)), 4)
        self.assertEqual(_line(update(id=SAMPLE_ID, type=_SVG, content="<g/>\n<script/>\n", offset=3, limit=0)), 4)

    def test_edit(self) -> None:
        result = edit(id=SAMPLE_ID, type=_SVG, old_str="  <rect", new_str="  <script/><rect")

        self.assertEqual(_line(result), 4)


_LONG = "n" * 400
_FOREIGN = f'f:{_LONG} xmlns:f="urn:example"'
_FAR = "\n" * 123_456
_SECOND_FINDING = '<rect onclick="x"/>'

#: Per rule of the security profile, a worst case: long names, a long non-ASCII value, a six-digit
#: line, and a second finding (so the message carries the count of further findings).
_WORST_CASES = {
    RULE_SVG_ELEMENT: f"<{_LONG}/>",
    RULE_XHTML_ELEMENT: f'<h:{_LONG} xmlns:h="http://www.w3.org/1999/xhtml"/>',
    RULE_EVENT_ATTRIBUTE: f'<{_FOREIGN} on{_LONG}="x"/>',
    RULE_XML_BASE: f'<{_FOREIGN} xml:base="https://example.org/"/>',
    RULE_URL_ATTRIBUTE: f'<{_FOREIGN} src="x"/>',
    RULE_HREF: f'<a href="javascript:{"é" * 300}"><rect/></a>',
    RULE_CSS_URL: f'<{_FOREIGN} {_LONG}="fill: url(https://{"é" * 300})"/>',
    RULE_CSS_IMPORT: f'<{_FOREIGN} {_LONG}="@import x"/>',
    RULE_PROCESSING_INSTRUCTION: f"<?{_LONG} x?>",
    RULE_STYLE_CHILD: f"<style><{_FOREIGN}/></style>",  # feat-275-svg Task 200.110
    # feat-275-svg Tasks 210.100 and 210.110
    RULE_FOREIGN_ELEMENT: f'<{_LONG} xmlns="urn:{_LONG}"/>',
    RULE_COMMENT: f"<!-->{_LONG}-->",
    RULE_INTEGRATION_POINT: f"<desc><{_FOREIGN}/></desc>",
    RULE_ATTRIBUTE_LINE_BREAK: f'<{_FOREIGN} f:{_LONG}="a\r\nb"/>',  # feat-275-svg Task 230.100
}

#: Further worst cases of rules that got a second cause in Phase 210 (the rule is the same).
_MORE_WORST_CASES = {
    "css-url: a function inside a URL function": f'<{_FOREIGN} {_LONG}="mask: -{_LONG}-image-set(--{_LONG}(x))"/>',
    "processing-instruction: a `>` in the data": f"<?plantuml {_LONG}>?>",
    "html-integration-point: CDATA": f"<desc><![CDATA[{_LONG}]]></desc>",
    # feat-275-svg Tasks 220.100 and 220.110 (the closed rules for `title`, `desc` and `href`)
    "html-integration-point: an element with an end tag": f"<desc><{_FOREIGN}>x</f:{_LONG}></desc>",
    "html-integration-point: a comment": f"<title><!-- {_LONG} --></title>",
    "html-integration-point: a processing instruction": f"<desc><?plantuml {_LONG}?></desc>",
    "href: whitespace": f'<{_FOREIGN}><a href="java script:{"é" * 300}"><rect/></a></f:{_LONG}>',
    # feat-275-svg Task 230.100 (no literal TAB, LF or CR in an attribute value, also not in a namespace URI)
    "attribute-line-break: a namespace declaration": f'<{_FOREIGN} xmlns:{_LONG}="urn:\tx"/>',
    # feat-275-svg Task 240.100 (rules (b), (c) and (d) for the namespace declarations)
    "css-url: a namespace declaration": f'<{_FOREIGN} xmlns:{_LONG}="fill: url(https://{"é" * 300})"/>',
    "css-import: a namespace declaration": f'<{_FOREIGN} xmlns:{_LONG}="@import x"/>',
    "event-attribute: a namespace declaration": f'<{_FOREIGN} xmlns:on{_LONG}="urn:x"/>',
    "url-attribute: a namespace declaration": f'<{_FOREIGN} xmlns:src="urn:x"/>',
    "href: a namespace declaration": f'<{_FOREIGN} xmlns:href="urn:x"/>',
    "href: a rebound xlink prefix": f'<{_FOREIGN} xmlns:xlink="urn:{"é" * 300}"/>',
}


class TestEveryMessageKeepsItsFix(TempDocsTestCase):
    """Task 190.140: the capped message still holds the cause, the line and the complete fix."""

    def assert_whole(self, message: str, fix: str) -> None:
        """``message`` is not truncated and ends with the complete ``fix``."""
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS)
        self.assertNotIn(_TRUNCATED, message)
        self.assertTrue(message.endswith(f"; fix: {fix}"), message)

    def test_every_rule_of_the_security_profile(self) -> None:
        self.assertEqual(
            set(_WORST_CASES),
            {
                RULE_SVG_ELEMENT,
                RULE_XHTML_ELEMENT,
                RULE_EVENT_ATTRIBUTE,
                RULE_XML_BASE,
                RULE_URL_ATTRIBUTE,
                RULE_HREF,
                RULE_CSS_URL,
                RULE_CSS_IMPORT,
                RULE_PROCESSING_INSTRUCTION,
                RULE_STYLE_CHILD,
                RULE_FOREIGN_ELEMENT,
                RULE_COMMENT,
                RULE_INTEGRATION_POINT,
                RULE_ATTRIBUTE_LINE_BREAK,
            },
        )
        for rule, element in [*_WORST_CASES.items(), *_MORE_WORST_CASES.items()]:
            with self.subTest(rule=rule):
                content = f"{SVG_OPEN}<title>t</title>{_FAR}{element}{_SECOND_FINDING}</svg>"
                findings = security_findings(precheck(content))
                self.assertEqual(findings[0].rule, rule.split(":")[0])
                self.assertGreater(len(findings), 1)

                message = _message(validate(type=_SVG, content=content, full=False))

                self.assert_whole(message, findings[0].fix)
                self.assertIn(f"(and {len(findings) - 1} more finding(s) of the security profile)", message)
                self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), findings[0].line)
                self.assertEqual(findings[0].line, 1 + len(_FAR))

    def test_every_message_fits_the_longest_tool_label(self) -> None:
        # Task 250.110 (D7): the labels on the paths that cap a ValidateResult message; the longest is
        # create_svg's. set_status/set_classification raise and are not capped.
        for label in (
            "svg create_svg (body): ",
            "svg adopt_svg (body): ",
            "svg validate (body): ",
            "svg validate: ",
            "svg update (body): ",
            "svg edit (body): ",
            "svg parse_svg: ",
        ):
            with self.subTest(label=label):
                self.assertLessEqual(MAX_MESSAGE_CHARS + len(label), _MAX_VALIDATE_ERROR_CHARS)

    def test_the_other_rejections_that_hold_a_name_or_a_value(self) -> None:
        cases = {
            "root element": (f'<{_LONG} xmlns="urn:{_LONG}"><title>t</title></{_LONG}>', "export the image as SVG"),
            "foreign id": (
                f'{SVG_OPEN}<title>t</title>{_FAR}<{_LONG} id="specmgr"/></svg>',
                "give that element another id",
            ),
            "encoding": (
                f'<?xml version="1.0" encoding="{"x" * 400}"?>\n{SVG_OPEN}<title>t</title></svg>',
                'save the file as UTF-8 and write `encoding="UTF-8"` in the XML declaration, or remove the declaration',
            ),
            "syntax": (f"{SVG_OPEN}<title>t</title>{_FAR}<{_LONG}></svg>", "export the image again, or repair"),
        }
        for name, (content, fix_start) in cases.items():
            with self.subTest(case=name):
                message = _message(validate(type=_SVG, content=content, full=False))

                self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS)
                self.assertNotIn(_TRUNCATED, message)
                self.assertIn(f"; fix: {fix_start}", message)


class TestAdoptChecksTheSizeBeforeReading(TempDocsTestCase):
    """Task 190.160 (review I1): the source file's size is checked with ``stat()`` first."""

    def test_a_file_larger_than_both_limits_is_rejected_unread(self) -> None:
        source = self.parent / "elsewhere" / "huge.svg"
        source.parent.mkdir(parents=True)
        size = MAX_BODY_BYTES + MAX_BLOCK_BYTES + 1
        with source.open("wb") as handle:
            handle.truncate(size)

        with mock.patch.object(Path, "read_text", side_effect=AssertionError("the file was read")) as read_text:
            result = adopt_svg(path=str(source), title="T")

        read_text.assert_not_called()
        message = _message(result)
        self.assertIn(f"the file is {size} bytes, more than the limits of the body", message)
        self.assertTrue(
            message.endswith("; fix: reduce the image, for example embed smaller raster images or simplify the paths")
        )
        self.assertEqual(self.stored_files(), [])

    def test_a_missing_file_still_raises_the_oserror(self) -> None:
        with self.assertRaises(FileNotFoundError):
            adopt_svg(path=str(self.parent / "missing.svg"), title="T")


class TestAChangedFileIsAParseFailure(TempDocsTestCase):
    """Task 190.170 (review S4): the file changes between the lookup and the read of its body."""

    def setUp(self) -> None:
        super().setUp()
        self.path = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")

    def break_after_lookup(self, module: object, name: str) -> None:
        """Patch ``module.name`` (a ``load_by_id``) to remove the block from the file after the lookup."""
        original = getattr(module, name)

        def lookup(base_dir: Path, id_: str) -> tuple[Path, SvgFrontmatter]:
            result = original(base_dir, id_)
            self.path.write_text(PLAIN_BODY, encoding="utf-8")
            return result

        self.enterContext(mock.patch.object(module, name, side_effect=lookup))

    def assert_failure(self, result: object) -> None:
        """``result`` is the ``ParseFailureResult`` of the broken file, the error of its ``list_svg`` row."""
        self.assertIsInstance(result, ParseFailureResult)
        assert isinstance(result, ParseFailureResult)
        rows = list_svg().results
        self.assertEqual(len(rows), 1)
        self.assertEqual(result.error, rows[0].error)
        self.assertIn("no specmgr block", result.error)
        self.assertEqual(result.path, str(self.path.resolve()))
        self.assertEqual(result.id, SAMPLE_ID)
        self.assertEqual(self.path.read_text(encoding="utf-8"), PLAIN_BODY)

    def test_get_svg_raw(self) -> None:
        self.break_after_lookup(get_svg_module, "load_by_id")

        self.assert_failure(get_svg(id=SAMPLE_ID, raw=True))

    def test_update_line_range(self) -> None:
        self.break_after_lookup(update_module, "load_svg_by_id")

        self.assert_failure(update(id=SAMPLE_ID, type=_SVG, content="  <circle r='1'/>\n", offset=4, limit=1))

    def test_edit(self) -> None:
        self.break_after_lookup(edit_module, "load_svg_by_id")

        self.assert_failure(edit(id=SAMPLE_ID, type=_SVG, old_str="<rect", new_str="<rect id='r'"))

    def test_set_status(self) -> None:
        self.break_after_lookup(set_status_module, "load_svg_by_id")

        self.assert_failure(set_status(id=SAMPLE_ID, type=_SVG, status="review"))

    def test_set_classification(self) -> None:
        self.break_after_lookup(set_classification_module, "load_svg_by_id")

        self.assert_failure(set_classification(id=SAMPLE_ID, type=_SVG, classification="internal"))
