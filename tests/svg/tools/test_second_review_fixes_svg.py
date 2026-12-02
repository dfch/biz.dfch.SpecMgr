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

"""The fixes of the second review of feat-275-svg (Phase 200) at the tool level.

- Task 200.100 (review 2 E1) and Task 200.110 (review 2 E2): the bypasses of rule (d) the reviewer
  confirmed in a browser are rejected by ``validate(type="svg", full=False)``, ``create_svg`` and
  ``update``.
- Task 200.120 (review 2 G2): a finding after a non-canonical block's end tag on the same line
  names the line on which the block ends; a finding before the block on its first line names that
  line.
- Task 200.130 (review 2 S3): a stored file that is no longer valid UTF-8 when its body is read is
  the ``ParseFailureResult``, never a bare ``UnicodeDecodeError``.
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
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter
from biz.dfch.specmgr.svg.tools.create_svg import create_svg

from ..models.v1._fixtures import SAMPLE_ID
from ._helpers import PLAIN_BODY, SVG_OPEN, TempDocsTestCase, document

edit_module = importlib.import_module("biz.dfch.specmgr.general.tools.edit")
set_classification_module = importlib.import_module("biz.dfch.specmgr.general.tools.set_classification")
set_status_module = importlib.import_module("biz.dfch.specmgr.general.tools.set_status")
update_module = importlib.import_module("biz.dfch.specmgr.general.tools.update")

_SVG = "svg"
_LINE = re.compile(r"\(file line (\d+)\); fix: ")

#: A block that spans lines 3 to 7 when it starts on line 3, not at the canonical place.
_BLOCK = '<metadata id="specmgr"><![CDATA[\n---\nid: x\n---\n]]></metadata>'

#: The text before the block: the root start tag on line 1 and the root title on line 2.
_HEAD = f"{SVG_OPEN}\n<title>T</title>\n"

#: The reviewer's browser-confirmed bypass texts (review 2 E1 and E2).
_BYPASSES = {
    "E1 style element": "<style>svg{background-image:image-set(/*'#*/\"http://evil.test/i.png\"/*'*/ 1x)}</style>",
    "E1 style attribute": (
        '<rect width="9" height="9" '
        "style=\"background-image:image-set(/*'#*/&quot;http://evil.test/a.png&quot;/*'*/ 1x)\"/>"
    ),
    "E1 -webkit-image-set": (
        "<style>svg{background-image:-webkit-image-set(/*'#*/\"http://evil.test/i.png\"/*'*/ 1x)}</style>"
    ),
    "E1 image()": "<style>svg{background-image:image(/*'#*/\"http://evil.test/i.png\"/*'*/)}</style>",
    "E1 @font-face src()": "<style>@font-face{font-family:f;src:src(/*'#*/\"http://evil.test/f.woff\"/*'*/)}</style>",
    "E2 nested @import": '<style>@imp<style>x{}</style>ort "http://evil.test/i.css";</style>',
    "E2 nested url()": "<style>svg{background:u<style>x{}</style>rl(http://evil.test/u.png)}</style>",
    "E2 nested image-set()": (
        '<style>svg{background-image:image-<style>x{}</style>set("http://evil.test/i.png" 1x)}</style>'
    ),
}


def _message(result: object) -> str:
    """Return the one message of a rejecting ``ValidateResult``."""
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


class TestTheBrowserConfirmedBypassesAreRejected(TempDocsTestCase):
    """Tasks 200.100 and 200.110: every surface that accepts a body rejects the bypasses."""

    def test_validate_create_and_update(self) -> None:
        stored = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")
        before = stored.read_bytes()
        for name, element in _BYPASSES.items():
            content = f"{_HEAD}{element}\n</svg>\n"
            with self.subTest(case=name, tool="validate"):
                self.assertIn("(file line 3)", _message(validate(type=_SVG, content=content, full=False)))
            with self.subTest(case=name, tool="create_svg"):
                self.assertIn("(file line 3)", _message(create_svg(content=content)))
            with self.subTest(case=name, tool="update"):
                self.assertIn("(file line 3)", _message(update(id=SAMPLE_ID, type=_SVG, content=content)))
        self.assertEqual(self.stored_files(), [stored])
        self.assertEqual(stored.read_bytes(), before)


class TestAFindingAfterANonCanonicalBlockNamesItsEndLine(TempDocsTestCase):
    """Task 200.120 (review 2 G2): exact lines around a block removed from the middle of a line."""

    def test_a_security_finding_after_the_end_tag(self) -> None:
        # Before the fix: line 3, the line on which the block starts.
        content = f"{_HEAD}{_BLOCK}<script/>\n</svg>\n"
        self.assertEqual(content.splitlines()[7 - 1], "]]></metadata><script/>")

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 7)
        self.assertEqual(_line(validate(type=_SVG, content="\ufeff" + content, full=False)), 7)
        self.assertEqual(_line(create_svg(content=content)), 7)

    def test_a_security_finding_before_the_start_tag(self) -> None:
        content = f"{_HEAD}<script/>{_BLOCK}\n</svg>\n"

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 3)

    def test_a_finding_on_a_later_line_is_shifted_by_the_block(self) -> None:
        content = f"{_HEAD}{_BLOCK}<g/>\n<script/>\n</svg>\n"

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 8)

    def test_a_syntax_error_after_the_end_tag(self) -> None:
        content = f"{_HEAD}<g>{_BLOCK}</h>\n</svg>\n"

        message = _message(validate(type=_SVG, content=content, full=False))

        self.assertIn("not well-formed XML", message)
        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 7)

    def test_an_empty_root_title_after_the_end_tag(self) -> None:
        content = f"{SVG_OPEN}\n<desc>d</desc>\n{_BLOCK}<title> </title>\n</svg>\n"

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 7)

    def test_update_whole_body(self) -> None:
        stored = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")
        before = stored.read_bytes()
        content = f"{_HEAD}{_BLOCK}<script/>\n</svg>\n"

        self.assertEqual(_line(update(id=SAMPLE_ID, type=_SVG, content=content)), 7)
        self.assertEqual(stored.read_bytes(), before)


class TestAFileThatBecameUndecodableIsAParseFailure(TempDocsTestCase):
    """Task 200.130 (review 2 S3): the read of the stored body is inside the failure channel."""

    def setUp(self) -> None:
        super().setUp()
        self.path = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")

    def break_after_lookup(self, module: object, name: str) -> None:
        """Patch ``module.name`` (a ``load_by_id``) to write bytes that are not UTF-8 after the lookup."""
        original = getattr(module, name)

        def lookup(base_dir: Path, id_: str) -> tuple[Path, SvgFrontmatter]:
            result = original(base_dir, id_)
            self.path.write_bytes(b"\xff\xfe<svg/>")
            return result

        self.enterContext(mock.patch.object(module, name, side_effect=lookup))

    def assert_failure(self, result: object) -> None:
        """``result`` is the ``ParseFailureResult`` that carries the decoding error; the file is unchanged."""
        self.assertIsInstance(result, ParseFailureResult)
        assert isinstance(result, ParseFailureResult)
        self.assertIn("can't decode byte 0xff", result.error)
        self.assertEqual(result.path, str(self.path.resolve()))
        self.assertEqual(result.id, SAMPLE_ID)
        self.assertEqual(self.path.read_bytes(), b"\xff\xfe<svg/>")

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
