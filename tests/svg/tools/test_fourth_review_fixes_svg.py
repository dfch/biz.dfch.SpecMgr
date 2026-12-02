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
"""The fixes of the fourth review of feat-275-svg (Phase 220) at the tool level.

- Task 220.100 (review 4 E1): a ``title`` nested in a ``title`` or a ``desc`` opened an HTML RCDATA
  ``title`` when the SVG was inlined into an HTML page; it ended at the first ``</title>`` inside an
  XML comment, and the rest ran as HTML. An SVG ``title`` or ``desc`` holds character data only.
- Task 220.110 (review 4 E2): expat normalizes a literal TAB, LF or CR in an attribute value to a
  space, while the HTML parser keeps it and the URL parser removes it, so ``java<TAB>script:`` was a
  relative reference to the check and a ``javascript:`` link to the inlined page. An ``href`` holds
  no whitespace outside the base64 payload of an accepted ``data:image`` value.

Each text is the reviewer's exact text; ``evil.test`` is a reserved domain.
"""

from __future__ import annotations

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS, validate
from biz.dfch.specmgr.svg.tools.create_svg import create_svg

from ..models.v1._fixtures import SAMPLE_ID
from ._helpers import PLAIN_BODY, TempDocsTestCase, document

_SVG = "svg"

#: The reviewer's frame (``verify_r4.py``).
_S = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><title>T</title>{}</svg>'
_IMG = '<img src="http://evil.test/x.png" onerror="alert(1)">'

#: Review 4 E1: browser-confirmed when the file is inlined into an HTML page (Chromium).
_E1 = {
    "title in title": _S.format(f"<title>a<title><!-- </title>{_IMG} --></title></title>"),
    "title in desc": _S.format('<desc><title><!-- </title><img src="http://evil.test/y.png"> --></title></desc>'),
    "title in svg in title": _S.format(f"<title>x<svg><title><!--</title>{_IMG}--></title></svg></title>"),
    "title in a in title": _S.format(f'<title>x<a href="#a"><title><!--</title>{_IMG}--></title></a></title>'),
}

#: Review 4 E2: browser-confirmed when the file is inlined into an HTML page (Chromium).
_E2 = {
    "TAB in the scheme": _S.format('<a href="java\tscript:alert(1)"><rect width="9" height="9"/></a>'),
    "LF in the scheme": _S.format('<a href="java\nscript:alert(1)"><rect width="9" height="9"/></a>'),
    "TAB before the colon of xlink:href": _S.format(
        '<a xlink:href="javascript\t:alert(1)"><rect width="9" height="9"/></a>'
    ),
    "TAB in a network path": _S.format('<a href="/\t/evil.test/p"><rect width="50" height="50"/></a>'),
    "LF in a data scheme": _S.format(
        '<a href="data\n:text/html,&lt;script&gt;alert(1)&lt;/script&gt;"><rect width="9" height="9"/></a>'
    ),
}


def _message(result: object) -> str:
    """Return the one message of a rejecting ``ValidateResult``."""
    assert isinstance(result, ValidateResult), result
    assert not result.valid
    assert len(result.errors) == 1, result.errors
    message = result.errors[0].message
    return message


class TestTheBrowserConfirmedTextsAreRejected(TempDocsTestCase):
    """Tasks 220.100 and 220.110: every surface that accepts a body rejects the confirmed texts."""

    def assert_rejected_everywhere(self, cases: dict[str, str], cause: str) -> None:
        """Every text of ``cases`` is rejected by ``validate``, ``create_svg`` and ``update``; nothing is written."""
        stored = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")
        before = stored.read_bytes()
        for name, content in cases.items():
            for tool, call in (
                ("validate", lambda text: validate(type=_SVG, content=text, full=False)),
                ("create_svg", lambda text: create_svg(content=text)),
                ("update", lambda text: update(id=SAMPLE_ID, type=_SVG, content=text)),
            ):
                with self.subTest(case=name, tool=tool):
                    message = _message(call(content))
                    self.assertIn(cause, message)
                    self.assertIn("(file line 1); fix: ", message)
                    self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS)
        self.assertEqual(self.stored_files(), [stored])
        self.assertEqual(stored.read_bytes(), before)

    def test_the_nested_titles_of_review_4_e1(self) -> None:
        self.assert_rejected_everywhere(_E1, "element is read as HTML by an HTML page that inlines the SVG")

    def test_the_whitespace_in_an_href_of_review_4_e2(self) -> None:
        self.assert_rejected_everywhere(_E2, "element holds whitespace (`")

    def test_the_e2_message_shows_the_value_expat_reports(self) -> None:
        message = _message(validate(type=_SVG, content=_E2["TAB in the scheme"], full=False))

        self.assertIn("`href` of the `a` element holds whitespace (`java script:alert(1)`)", message)
        self.assertTrue(message.endswith("; fix: remove the whitespace, or write a space as `%20`"), message)
