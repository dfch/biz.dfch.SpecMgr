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

"""The generic ``validate`` tool for ``type="svg"`` (feat-275-svg Tasks 130.120 and 130.130).

ACC-012: ``full=False`` checks a body (one specmgr block in the text is removed first) and accepts
exactly what ``create_svg`` accepts without a ``title`` parameter; ``full=True`` checks a complete
stored file and reports a missing block as ``valid=False`` with the ``adopt_svg`` pointer of
REQ-016; neither raises ``ValueError``. The ``validate`` part of ACC-005: every rejected input form
is ``valid=False`` and never raises. Nothing is read from or written to disk.
"""

from __future__ import annotations

import unittest

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.svg.tools.create_svg import create_svg

from ._helpers import NO_TITLE_BODY, PLAIN_BODY, SVG_OPEN, TempDocsTestCase, document, frontmatter_text, snapshot
from .test_get_list_svg import _rejected_files

#: The second block of a text with two blocks (REQ-004).
_SECOND_BLOCK = '<metadata id="specmgr"><![CDATA[\n---\nid: x\n---\n]]></metadata>'


def _bodies() -> dict[str, str]:
    """Named SVG texts covering every acceptance path of ``validate(full=False)`` and ``create_svg``."""
    result = {
        "plain body": PLAIN_BODY,
        "body with a block": document(PLAIN_BODY),
        "body with a block holding invalid YAML": document(PLAIN_BODY, "---\nid: [\n---"),
        "body with another document's block": document(
            PLAIN_BODY, frontmatter_text(id="11111111-2222-4333-8444-555555555555")
        ),
        "body without a root title": NO_TITLE_BODY,
        "body with an empty root title": PLAIN_BODY.replace("Order flow", ""),
        "body with two blocks": document(PLAIN_BODY).replace("</svg>", f"{_SECOND_BLOCK}\n</svg>"),
        "id specmgr on a g element": PLAIN_BODY.replace("</svg>", '<g id="specmgr"/>\n</svg>'),
        "script element": PLAIN_BODY.replace("</svg>", "<script>alert(1)</script>\n</svg>"),
        "U+0001 in the content": PLAIN_BODY.replace("Order flow", "Order\x01flow"),
        "empty text": "",
    }
    result.update(_rejected_files())
    return result


class TestValidateBody(unittest.TestCase):
    """``validate(type="svg", full=False)`` checks a body (ACC-012)."""

    def test_a_body_with_a_root_title_is_valid_with_and_without_a_block(self) -> None:
        for name in ("plain body", "body with a block", "body with another document's block"):
            with self.subTest(case=name):
                self.assertEqual(validate(type="svg", content=_bodies()[name]), ValidateResult(valid=True, errors=[]))

    def test_a_block_holding_invalid_yaml_is_discarded_unread(self) -> None:
        result = validate(type="svg", content=_bodies()["body with a block holding invalid YAML"], full=False)

        self.assertTrue(result.valid, result)

    def test_a_body_without_or_with_an_empty_root_title_is_invalid(self) -> None:
        for name in ("body without a root title", "body with an empty root title"):
            with self.subTest(case=name):
                result = validate(type="svg", content=_bodies()[name], full=False)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                self.assertIn("title", result.errors[0].message)

    def test_two_blocks_and_a_foreign_specmgr_id_are_invalid(self) -> None:
        for name in ("body with two blocks", "id specmgr on a g element"):
            with self.subTest(case=name):
                result = validate(type="svg", content=_bodies()[name], full=False)
                self.assertFalse(result.valid)
                self.assertIn("specmgr", result.errors[0].message)

    def test_a_security_profile_failure_is_invalid(self) -> None:
        result = validate(type="svg", content=_bodies()["script element"], full=False)

        self.assertFalse(result.valid)
        self.assertIn("script", result.errors[0].message)


class TestValidateStoredFile(unittest.TestCase):
    """``validate(type="svg", full=True)`` checks a complete stored file (ACC-012)."""

    def test_a_stored_file_is_valid(self) -> None:
        self.assertEqual(
            validate(type="svg", content=document(PLAIN_BODY), full=True), ValidateResult(valid=True, errors=[])
        )

    def test_a_text_without_a_block_is_invalid_with_the_adopt_svg_pointer(self) -> None:
        result = validate(type="svg", content=PLAIN_BODY, full=True)

        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("adopt_svg", result.errors[0].message)

    def test_an_invalid_block_is_invalid(self) -> None:
        for name, text in (
            ("wrong type", document(PLAIN_BODY, frontmatter_text(type="req"))),
            ("out-of-vocabulary status", document(PLAIN_BODY, frontmatter_text(status="done"))),
            ("invalid YAML", document(PLAIN_BODY, "---\nid: [\n---")),
            ("two blocks", document(PLAIN_BODY).replace("</svg>", f"{_SECOND_BLOCK}\n</svg>")),
        ):
            with self.subTest(case=name):
                result = validate(type="svg", content=text, full=True)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)


class TestValidateNeverRaisesForSvg(unittest.TestCase):
    """Neither value of ``full`` raises ``ValueError`` for ``svg``: no shape check (REQ-015, ACC-005, ACC-012)."""

    def test_every_rejected_input_form_is_invalid_and_never_raises(self) -> None:
        for name, text in _rejected_files().items():
            for full in (False, True):
                with self.subTest(case=name, full=full):
                    result = validate(type="svg", content=text, full=full)
                    if name == "block of 64 KiB + 1 byte" and not full:
                        # full=False removes one block without reading it (REQ-012), its size included.
                        self.assertTrue(result.valid, result)
                    else:
                        self.assertFalse(result.valid, name)
                        self.assertEqual(len(result.errors), 1)

    def test_the_named_root_and_truncation_cases_are_invalid_on_both_values_of_full(self) -> None:
        for name in ("non-svg root", "svg root in the wrong namespace", "truncated"):
            for full in (False, True):
                with self.subTest(case=name, full=full):
                    result = validate(type="svg", content=_rejected_files()[name], full=full)
                    self.assertFalse(result.valid)

    def test_no_input_raises(self) -> None:
        for name, text in _bodies().items():
            for full in (False, True):
                with self.subTest(case=name, full=full):
                    self.assertIsInstance(validate(type="svg", content=text, full=full), ValidateResult)

    def test_a_message_is_capped_like_every_other_validate_message(self) -> None:
        result = validate(type="svg", content=f"{SVG_OPEN}\n<title>t</title>\n" + "<g>" * 200 + "\n</svg>\n")

        self.assertFalse(result.valid)
        self.assertLessEqual(len(result.errors[0].message), 300 + len("... (truncated)"))


class TestValidateAcceptsExactlyWhatCreateAccepts(TempDocsTestCase):
    """``validate(full=False)`` accepts exactly the content ``create_svg`` accepts without ``title`` (ACC-012)."""

    def test_the_verdicts_agree_on_every_input(self) -> None:
        for name, text in _bodies().items():
            with self.subTest(case=name):
                verdict = validate(type="svg", content=text, full=False).valid
                created = create_svg(text)
                self.assertEqual(verdict, not isinstance(created, ValidateResult), name)

    def test_validate_touches_no_file(self) -> None:
        (self.docs_root / "svg" / "en").mkdir(parents=True)
        before = snapshot(self.docs_root)

        for text in _bodies().values():
            for full in (False, True):
                validate(type="svg", content=text, full=full)

        self.assertEqual(snapshot(self.docs_root), before)
        self.assertEqual(sorted(path.name for path in self.docs_root.rglob("*")), ["en", "svg"])


if __name__ == "__main__":
    unittest.main()
