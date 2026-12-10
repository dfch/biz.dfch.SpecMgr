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

"""The fixes of the third review of feat-275-svg (Phase 210) at the tool level.

- Task 210.100 (review 3 E1): a substitution function (``var()``, ``env()``, ``if()``) inside a
  URL function moved a string URL past rule (d); the browser-confirmed texts are rejected.
- Task 210.110 (review 3 E2, E3): the texts that ran script or fetched only when the SVG was
  inlined into an HTML page are rejected.
- Task 210.120 (review 3 G1): lines are counted as expat counts them, so a finding after a removed
  block in content with lone CR line breaks names the caller's line.
- Task 210.130 (review 3 S1, I1): the CSS text is preprocessed once; a long processing-instruction
  target no longer pushes the accepted targets out of the message.

Each text is the reviewer's exact text; ``evil.test`` is a reserved domain.
"""

from __future__ import annotations

import re
from unittest import mock

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS, validate
from biz.dfch.specmgr.svg.models.v1 import _css, _security
from biz.dfch.specmgr.svg.models.v1._lines import line_breaks, line_edit
from biz.dfch.specmgr.svg.tools.create_svg import create_svg

from ..models.v1._fixtures import SAMPLE_ID
from ._helpers import PLAIN_BODY, TempDocsTestCase, document

_SVG = "svg"
_LINE = re.compile(r"\(file line (\d+)\); fix: ")

_H = (
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100" height="100">\n'
    "<title>T</title>\n"
)
_T = '\n<rect width="10" height="10"/></svg>\n'
_H2 = '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">\n'
_E = "http://evil.test/"


def _style(css: str) -> str:
    """Return the reviewer's SVG with ``css`` in a ``style`` element."""
    result = f"{_H}<style>{css}</style>{_T}"
    return result


#: Review 3 E1: browser-confirmed when the file is opened directly (Chromium 153).
_E1 = {
    "var() in image-set()": _style(f'svg{{--u:"{_E}var.png";background-image:image-set(var(--u) 1x)}}'),
    "var() in the root style attribute": _H.replace(
        'height="100"',
        f'height="100" style="--u:&quot;{_E}varattr.png&quot;;background-image:image-set(var(--u) 1x)"',
        1,
    )
    + _T,
    "var() in -webkit-image-set()": _style(
        f'svg{{--u:"{_E}varwk.png";background-image:-webkit-image-set(var(--u) 1x)}}'
    ),
    "var() in src()": _style(f'svg{{--u:"{_E}varsrc.png";background-image:src(var(--u))}}'),
    "the var() fallback": _style(f'svg{{background-image:image-set(var(--nope,"{_E}fb.png") 1x)}}'),
    "env()": _style(f'svg{{background-image:image-set(env(x,"{_E}env.png") 1x)}}'),
    "if()": _style(f'svg{{background-image:image-set(if(supports(display:block):"{_E}if.png";else:"#a") 1x)}}'),
    "mask-image in a rect style attribute": _H
    + f'<rect width="10" height="10" style="mask-image:image-set(var(--u) 1x);--u:&quot;{_E}mask.png&quot;"/>'
    + _T,
    "cursor in a rect style attribute": _H
    + f'<rect width="10" height="10" style="--u:&quot;{_E}cur.png&quot;;cursor:image-set(var(--u) 1x),auto"/>'
    + _T,
}

_IMG = "<img src=x onerror=\"new Image().src='http://evil.test/{}'\">"

#: Review 3 E2 and E3: browser-confirmed when the file is inlined into an HTML page (Chromium 153).
_INLINE = {
    "E2 foreign-namespace script": f'{_H}<script xmlns="urn:x">new Image().src="{_E}ons-script"</script>{_T}',
    "E2 foreign-namespace foreignObject": (
        f'{_H}<foreignObject xmlns="urn:x" width="10" height="10"><script>new Image().src="{_E}fo"</script>'
        f"</foreignObject>{_T}"
    ),
    "E2 foreign-namespace style": f'{_H}<style xmlns="urn:x">@import url({_E}ons-style.css);</style>{_T}',
    "E2 rebound xlink prefix": (
        f'{_H}<image xmlns:xlink="urn:x" xlink:href="{_E}rebound.png" width="10" height="10"/>{_T}'
    ),
    "E2 foreign-namespace meta": (
        f'{_H}<meta xmlns="urn:x" http-equiv="refresh" content="0;url={_E}meta-refresh"/>{_T}'
    ),
    "E2 foreign-namespace p and iframe": (
        f'{_H}<p xmlns="urn:x"/><iframe xmlns="urn:x" srcdoc="&lt;img src={_E}srcdoc.png&gt;"></iframe>{_T}'
    ),
    "E3 abrupt comment": (f'{_H2}<title>T</title>\n<!--><script>new Image().src="{_E}comment-abrupt"</script>-->{_T}'),
    "E3 abrupt comment with a dash": (
        f'{_H2}<title>T</title>\n<!---><script>new Image().src="{_E}comment-dash"</script>-->{_T}'
    ),
    "E3 processing instruction with a gt": (
        f'{_H2}<title>T</title>\n<?plantuml ><script>new Image().src="{_E}pi-gt"</script>?>{_T}'
    ),
    "E3 processing instruction with a gt before the root": (
        f"<?plantuml-src >{_IMG.format('pi-prolog')}?>\n{_H2}<title>T</title>{_T}"
    ),
    "E3 CDATA in title": f"{_H2}<title>T<![CDATA[>{_IMG.format('title-cdata')}]]></title>{_T}",
    "E3 CDATA in desc": f"{_H2}<title>T</title><desc><![CDATA[>{_IMG.format('desc-cdata')}]]></desc>{_T}",
    "E3 abrupt comment in title": f"{_H2}<title>T<!-->{_IMG.format('title-comment')}--></title>{_T}",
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


class TestTheBrowserConfirmedTextsAreRejected(TempDocsTestCase):
    """Tasks 210.100 and 210.110: every surface that accepts a body rejects the confirmed texts."""

    def assert_rejected_everywhere(self, cases: dict[str, str]) -> None:
        """Every text of ``cases`` is rejected by ``validate``, ``create_svg`` and ``update``; nothing is written."""
        stored = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")
        before = stored.read_bytes()
        for name, content in cases.items():
            with self.subTest(case=name, tool="validate"):
                self.assertIn("; fix: ", _message(validate(type=_SVG, content=content, full=False)))
            with self.subTest(case=name, tool="create_svg"):
                self.assertIn("; fix: ", _message(create_svg(content=content)))
            with self.subTest(case=name, tool="update"):
                self.assertIn("; fix: ", _message(update(id=SAMPLE_ID, type=_SVG, content=content)))
        self.assertEqual(self.stored_files(), [stored])
        self.assertEqual(stored.read_bytes(), before)

    def test_the_substitution_functions_of_review_3_e1(self) -> None:
        self.assert_rejected_everywhere(_E1)

    def test_the_inline_texts_of_review_3_e2_and_e3(self) -> None:
        self.assert_rejected_everywhere(_INLINE)

    def test_the_e1_message_names_the_function(self) -> None:
        message = _message(validate(type=_SVG, content=_E1["env()"], full=False))

        self.assertIn("the CSS function `env()` inside a CSS `image-set()` in the `style` element", message)
        self.assertEqual(_line(validate(type=_SVG, content=_E1["env()"], full=False)), 3)


#: A block written with lone CR line breaks: it spans five lines as expat counts them.
_CR_BLOCK = '<metadata id="specmgr"><![CDATA[\r---\rid: x\r---\r]]></metadata>'

_BAD = '<rect style="fill:url(http://e.test/x)"/>'


class TestLinesAreCountedAsExpatCountsThem(TempDocsTestCase):
    """Task 210.120 (review 3 G1): ``CRLF``, a lone ``CR`` and ``LF`` are one line break each."""

    def test_line_breaks(self) -> None:
        self.assertEqual(line_breaks(b"a\nb\r\nc\rd"), 3)
        self.assertEqual(line_breaks("a\nb\r\nc\rd"), 3)
        self.assertEqual(line_breaks(b"\r\r\n\n"), 3)
        # A CRLF cut by the span is one line break in total, counted where its CR is.
        self.assertEqual(line_breaks(b"a\r\nb", 0, 2) + line_breaks(b"a\r\nb", 2), 1)
        self.assertEqual(line_edit(b"a\rb\r<x/>", 4, 8, b"").line, 3)

    def test_cr_only_content_after_a_removed_block(self) -> None:
        # Before the fix: line 4 (only `\n` was counted, so the CR-only block counted as one line).
        content = f"{_H2}<title>T</title>\n{_CR_BLOCK}\n{_BAD}\n</svg>\n".replace("\n", "\r")

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 8)
        self.assertEqual(_line(create_svg(content=content)), 8)

    def test_a_cr_only_block_in_lf_content(self) -> None:
        # Before the fix: line 4. Expat counts the four CR line breaks of the block, so `_BAD` is on line 8.
        content = f"{_H2}<title>T</title>\n{_CR_BLOCK}\n{_BAD}\n</svg>\n"

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 8)
        self.assertEqual(_line(create_svg(content=content)), 8)

    def test_update_whole_body(self) -> None:
        stored = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")
        before = stored.read_bytes()
        content = f"{_H2}<title>T</title>\n{_CR_BLOCK}\n{_BAD}\n</svg>\n".replace("\n", "\r")

        self.assertEqual(_line(update(id=SAMPLE_ID, type=_SVG, content=content)), 8)
        self.assertEqual(stored.read_bytes(), before)

    def test_a_doctype_after_lone_cr_line_breaks(self) -> None:
        content = f"{_H2}\r\r<!DOCTYPE svg>\r<title>T</title></svg>"

        self.assertEqual(_line(validate(type=_SVG, content=content, full=False)), 4)


class TestPreprocessingAndTheTargetList(TempDocsTestCase):
    """Task 210.130 (review 3 S1, I1)."""

    def test_the_css_text_is_preprocessed_once(self) -> None:
        # Before: `_check_css` preprocessed the text and `css_tokens` preprocessed it again.
        original = _css.preprocess
        with mock.patch.object(_css, "preprocess", wraps=original) as tokenizer_side:
            with mock.patch.object(_security, "preprocess", wraps=original) as checker_side:
                validate(type=_SVG, content=_style("svg{fill:url(#a)}"), full=False)

        self.assertEqual(checker_side.call_count, 1)
        self.assertEqual(tokenizer_side.call_count, 0)

    def test_a_long_target_keeps_the_accepted_targets_in_the_message(self) -> None:
        # Before: the cause ended with the accepted targets, and a long target pushed them out of the cap.
        content = f"{_H}<?{'x' * 200} x?>{_T}"

        message = _message(validate(type=_SVG, content=content, full=False))

        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS)
        self.assertIn("only the processing instructions `plantuml`, `plantuml-src` are accepted", message)
        self.assertTrue(
            message.endswith(
                "; fix: remove it (an `xml-stylesheet` instruction loads a style sheet or a transformation)"
            )
        )
