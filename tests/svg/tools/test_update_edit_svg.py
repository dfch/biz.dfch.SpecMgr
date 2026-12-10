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

"""The generic ``update`` and ``edit`` tools for ``svg`` (feat-275-svg Phase 150).

ACC-010: ``update`` with a whole body and with a line range, and ``edit`` with an exact match, change
the body (the file without the specmgr block, the text ``get_svg(raw=True)`` returns) as for a markdown
document and return their usual results; ``edit`` with ``old_str='id="specmgr"'`` finds no match; after
each, the stored file differs from its previous text only in the block and in the addressed part of the
body; a result without a root ``title`` is a ``ValidateResult`` with nothing written. ACC-012 (the
``update`` part): whole-body ``update`` accepts exactly what ``validate(type="svg", full=False)``
accepts, over the shared inputs of ``test_validate_svg``. Plus REQ-012 (one block in the submitted
content removed unread, two blocks or a foreign ``id="specmgr"`` a content failure), the result
channels (``ParseFailureResult``, not-found, coordinate ``ValueError``) and the feat-197 language rules
(REQ-019).
"""

from __future__ import annotations

import re
from pathlib import Path

from biz.dfch.specmgr.general.models import ParseFailureResult, UpdateResult, ValidateResult
from biz.dfch.specmgr.general.tools.edit import edit
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter, parse_svg
from biz.dfch.specmgr.svg.models.v1._block import compose_edit, discard_block_edit
from biz.dfch.specmgr.svg.tools._paths import SvgNotFoundError
from biz.dfch.specmgr.svg.tools._splice import changed_range, splice_svg_body
from biz.dfch.specmgr.svg.tools._write import frontmatter_text as serialize_frontmatter
from biz.dfch.specmgr.svg.tools.create_svg import create_svg
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.svg.tools.list_svg import list_svg

from ..models.v1._fixtures import SAMPLE_ID, with_title
from ._helpers import (
    CORPUS,
    NO_TITLE_BODY,
    PLAIN_BODY,
    SVG_OPEN,
    TempDocsTestCase,
    document,
    frontmatter_text,
    read_fixture,
    snapshot,
    split,
)
from .test_validate_svg import _SECOND_BLOCK, _bodies

_SVG = "svg"

#: A canonical id that names no document.
_MISSING_ID = "5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b"

#: :data:`PLAIN_BODY` with another title (a valid whole-body replacement).
_NEW_BODY = PLAIN_BODY.replace("Order flow", "Order flow, revised")

#: :data:`PLAIN_BODY` ending directly after ``</svg>``, as most diagram exports do.
_NO_FINAL_BREAK_BODY = PLAIN_BODY.removesuffix("\n")

#: A body without a final line break whose root ``desc`` holds a U+2028 line separator (a line
#: terminator of ``str.splitlines``, so the ``desc`` spans body lines 3 and 4).
_SEPARATOR_BODY = (
    f"{SVG_OPEN}\n"
    "  <title>Order flow</title>\n"
    "  <desc>first second</desc>\n"
    '  <rect x="1" y="1" width="8" height="8"/>\n'
    "</svg>"
)


class _SvgBodyTestCase(TempDocsTestCase):
    """A stored EN document with :data:`SAMPLE_ID` and the helpers the tests share."""

    def setUp(self) -> None:
        super().setUp()
        self.path = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")

    def text(self, path: Path | None = None) -> str:
        """Return the text of ``path`` (the stored EN document by default)."""
        result = (path or self.path).read_text(encoding="utf-8")
        return result

    def store(self, body: str, path: Path | None = None) -> str:
        """Store ``body`` with the sample frontmatter at ``path`` (the EN document by default); return the text."""
        text = document(body)
        (path or self.path).write_text(text, encoding="utf-8")
        result = text
        return result

    def assert_stored(self, body: str, frontmatter_: SvgFrontmatter, path: Path | None = None) -> None:
        """The stored file is exactly ``body`` with the canonical block of ``frontmatter_`` (REQ-005 P1, P2)."""
        text = self.text(path)
        self.assertEqual(split(text)[1], body)
        self.assertEqual(text, compose_edit(body, serialize_frontmatter(frontmatter_))[0])
        self.assertEqual(parse_svg(text).frontmatter, frontmatter_)

    def assert_carried_over(self, before: str, frontmatter_: SvgFrontmatter) -> None:
        """Every frontmatter field of ``before`` is kept, only ``updated`` changed."""
        previous = parse_svg(before).frontmatter
        self.assertNotEqual(frontmatter_.updated, previous.updated)
        self.assertEqual(frontmatter_.model_copy(update={"updated": previous.updated}), previous)


class TestUpdateWholeBody(_SvgBodyTestCase):
    """ACC-010 (whole body): the body is replaced, the frontmatter carried over, the block canonical."""

    def test_the_body_is_replaced_and_only_updated_changes(self) -> None:
        before = self.text()

        result = update(id=SAMPLE_ID, type=_SVG, content=_NEW_BODY)

        self.assertIsInstance(result, UpdateResult)
        assert isinstance(result, UpdateResult)
        self.assertIsNone(result.snippet)
        self.assertIsInstance(result.frontmatter, SvgFrontmatter)
        assert isinstance(result.frontmatter, SvgFrontmatter)
        self.assert_carried_over(before, result.frontmatter)
        self.assert_stored(_NEW_BODY, result.frontmatter)
        self.assertEqual(get_svg(SAMPLE_ID, raw=True), _NEW_BODY)
        self.assertEqual(get_svg(SAMPLE_ID).frontmatter, result.frontmatter)
        self.assertEqual([path.name for path in self.stored_files()], [self.path.name])

    def test_a_block_in_the_content_is_discarded_unread(self) -> None:
        cases = {
            "this document's block": document(_NEW_BODY),
            "another document's block": document(
                _NEW_BODY, frontmatter_text(id="11111111-2222-4333-8444-555555555555")
            ),
            "a block holding invalid YAML": document(_NEW_BODY, "---\nid: [\n---"),
            "a block holding a child element": _NEW_BODY.replace(
                "</svg>", '<metadata id="specmgr"><g/></metadata>\n</svg>'
            ),
        }
        for name, content in cases.items():
            with self.subTest(case=name):
                self.store(PLAIN_BODY)

                result = update(id=SAMPLE_ID, type=_SVG, content=content)

                assert isinstance(result, UpdateResult)
                assert isinstance(result.frontmatter, SvgFrontmatter)
                self.assertEqual(result.frontmatter.id, SAMPLE_ID)
                self.assert_stored(discard_block_edit(content)[0], result.frontmatter)

    def test_a_content_failure_returns_validate_result_and_writes_nothing(self) -> None:
        cases = {
            "no root title": NO_TITLE_BODY,
            "an empty root title": PLAIN_BODY.replace("Order flow", ""),
            "two blocks": document(PLAIN_BODY).replace("</svg>", f"{_SECOND_BLOCK}\n</svg>"),
            "id specmgr on a g element": PLAIN_BODY.replace("</svg>", '<g id="specmgr"/>\n</svg>'),
            "a script element": PLAIN_BODY.replace("</svg>", "<script>alert(1)</script>\n</svg>"),
            "not SVG": "# a markdown body\n",
        }
        before = snapshot(self.docs_root)
        for name, content in cases.items():
            with self.subTest(case=name):
                result = update(id=SAMPLE_ID, type=_SVG, content=content)

                self.assertIsInstance(result, ValidateResult)
                assert isinstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertTrue(result.errors[0].message.startswith("svg update (body): "))
                self.assertEqual(snapshot(self.docs_root), before)

    def test_a_rewritten_block_becomes_canonical(self) -> None:
        moved = PLAIN_BODY.replace("</svg>", f'<metadata id="specmgr">\n{frontmatter_text()}\n</metadata>\n</svg>')
        self.path.write_text(moved, encoding="utf-8")

        result = update(id=SAMPLE_ID, type=_SVG, content=_NEW_BODY)

        assert isinstance(result, UpdateResult)
        assert isinstance(result.frontmatter, SvgFrontmatter)
        self.assert_stored(_NEW_BODY, result.frontmatter)


class TestUpdateLineRange(_SvgBodyTestCase):
    """ACC-010 (line range): only the addressed lines of the body change."""

    def test_the_coordinates_are_the_numbered_raw_read_s(self) -> None:
        numbered = get_svg(SAMPLE_ID, raw=True, numbered=True)
        assert isinstance(numbered, str)
        title_line = next(line for line in numbered.splitlines() if "<title>" in line)
        offset = int(title_line.split(":", 1)[0])

        result = update(id=SAMPLE_ID, type=_SVG, content="  <title>Renamed</title>", offset=offset, limit=1)

        assert isinstance(result, UpdateResult)
        assert isinstance(result.frontmatter, SvgFrontmatter)
        self.assertEqual(
            result.snippet,
            f"  1: {SVG_OPEN}\n- 2:   <title>Order flow</title>\n+ 2:   <title>Renamed</title>\n"
            "  3:   <desc>How an order moves through the shop.</desc>\n"
            '  4:   <rect x="1" y="1" width="8" height="8"/>\n',
        )
        self.assert_stored(PLAIN_BODY.replace("Order flow", "Renamed"), result.frontmatter)

    def test_every_range_shape_changes_only_the_addressed_lines(self) -> None:
        for body in (PLAIN_BODY, _NO_FINAL_BREAK_BODY):
            lines = body.splitlines(keepends=True)
            shapes = {
                "replace one line": (4, 1, '  <circle r="1"/>', [*lines[:3], '  <circle r="1"/>\n', *lines[4:]]),
                "pure insert": (4, 0, "  <g/>\n  <g/>", [*lines[:3], "  <g/>\n", "  <g/>\n", *lines[3:]]),
                "delete a line": (3, 1, "", [*lines[:2], *lines[3:]]),
                "replace through the end": (
                    5,
                    None,
                    "</svg>",
                    [*lines[:4], "</svg>\n" if body.endswith("\n") else "</svg>"],
                ),
            }
            for name, (offset, limit, content, expected_lines) in shapes.items():
                with self.subTest(body_ends_with_break=body.endswith("\n"), shape=name):
                    before = self.store(body)

                    result = update(id=SAMPLE_ID, type=_SVG, content=content, offset=offset, limit=limit)

                    assert isinstance(result, UpdateResult)
                    assert isinstance(result.frontmatter, SvgFrontmatter)
                    self.assertIsNotNone(result.snippet)
                    self.assert_carried_over(before, result.frontmatter)
                    self.assert_stored("".join(expected_lines), result.frontmatter)

    def test_a_body_without_a_final_line_break_keeps_its_unaddressed_text(self) -> None:
        self.store(_SEPARATOR_BODY)

        result = update(id=SAMPLE_ID, type=_SVG, content="  <title>Renamed</title>", offset=2, limit=1)

        assert isinstance(result, UpdateResult)
        assert isinstance(result.frontmatter, SvgFrontmatter)
        body = split(self.text())[1]
        self.assertEqual(body, _SEPARATOR_BODY.replace("Order flow", "Renamed"))
        self.assertTrue(body.endswith("</svg>"))
        self.assertIn("first second", body)

    def test_corpus_bodies_change_only_in_the_addressed_line(self) -> None:
        files = sorted(CORPUS.rglob("*.svg"))
        self.assertTrue(files)
        for source in files:
            with self.subTest(file=source.name):
                self.store(with_title(discard_block_edit(read_fixture(source))[0]))
                body = get_svg(SAMPLE_ID, raw=True)
                assert isinstance(body, str)
                lines = body.splitlines()
                last = len(lines)

                same = update(id=SAMPLE_ID, type=_SVG, content=lines[-1], offset=last, limit=1)
                assert isinstance(same, UpdateResult)
                assert isinstance(same.frontmatter, SvgFrontmatter)
                self.assert_stored(body, same.frontmatter)

                appended = update(id=SAMPLE_ID, type=_SVG, content="<!-- appended -->", offset=last + 1)
                assert isinstance(appended, UpdateResult)
                assert isinstance(appended.frontmatter, SvgFrontmatter)
                stored = split(self.text())[1]
                self.assertTrue(stored.startswith(body if body.endswith("\n") else f"{body}\n"))
                self.assertEqual(stored.endswith("\n"), body.endswith("\n"))
                self.assertEqual(stored.rstrip("\n").rsplit("\n", 1)[1], "<!-- appended -->")

    def test_a_block_in_the_fragment_is_discarded_and_the_snippet_shows_the_change(self) -> None:
        fragment = f'<metadata id="specmgr">{frontmatter_text(id=_MISSING_ID)}</metadata>\n  <g/>'

        result = update(id=SAMPLE_ID, type=_SVG, content=fragment, offset=4, limit=0)

        assert isinstance(result, UpdateResult)
        assert isinstance(result.frontmatter, SvgFrontmatter)
        self.assertEqual(result.frontmatter.id, SAMPLE_ID)
        lines = PLAIN_BODY.splitlines(keepends=True)
        expected = "".join([*lines[:3], "\n", "  <g/>\n", *lines[3:]])
        self.assert_stored(expected, result.frontmatter)
        self.assertEqual(
            result.snippet,
            "  2:   <title>Order flow</title>\n  3:   <desc>How an order moves through the shop.</desc>\n"
            "+ 4: \n+ 5:   <g/>\n"
            '  6:   <rect x="1" y="1" width="8" height="8"/>\n  7: </svg>\n',
        )

    def test_a_result_without_a_root_title_returns_validate_result_and_writes_nothing(self) -> None:
        before = snapshot(self.docs_root)
        for offset, limit, content in ((2, 1, ""), (2, 1, "  <title></title>"), (5, 0, "<g id='specmgr'/>")):
            with self.subTest(offset=offset, content=content):
                result = update(id=SAMPLE_ID, type=_SVG, content=content, offset=offset, limit=limit)

                self.assertIsInstance(result, ValidateResult)
                self.assertEqual(snapshot(self.docs_root), before)

    def test_misused_coordinates_raise_value_error_and_write_nothing(self) -> None:
        before = snapshot(self.docs_root)
        for offset, limit in ((0, None), (7, None), (2, -1), (5, 2)):
            with self.subTest(offset=offset, limit=limit):
                with self.assertRaises(ValueError) as ctx:
                    update(id=SAMPLE_ID, type=_SVG, content="x", offset=offset, limit=limit)
                self.assertRegex(str(ctx.exception), r"^(offset|limit)")
        with self.assertRaises(ValueError):
            update(id=SAMPLE_ID, type=_SVG, content="x", limit=1)
        self.assertEqual(snapshot(self.docs_root), before)


class TestEdit(_SvgBodyTestCase):
    """ACC-010 (edit): an exact match on the body; the block is never matched."""

    def test_an_exact_match_changes_only_the_replaced_text(self) -> None:
        for body in (PLAIN_BODY, _NO_FINAL_BREAK_BODY, _SEPARATOR_BODY):
            with self.subTest(body=body):
                before = self.store(body)

                result = edit(id=SAMPLE_ID, type=_SVG, old_str="Order flow", new_str="Order &amp; flow")

                self.assertIsInstance(result, SvgFrontmatter)
                assert isinstance(result, SvgFrontmatter)
                self.assert_carried_over(before, result)
                self.assert_stored(body.replace("Order flow", "Order &amp; flow"), result)
                self.assertEqual(get_svg(SAMPLE_ID).title, "Order & flow")

    def test_the_block_is_never_matched(self) -> None:
        before = snapshot(self.docs_root)
        for old_str in ('id="specmgr"', "<metadata", "status: draft", f"id: {SAMPLE_ID}", "CDATA"):
            with self.subTest(old_str=old_str):
                with self.assertRaises(ValueError) as ctx:
                    edit(id=SAMPLE_ID, type=_SVG, old_str=old_str, new_str="x")
                self.assertTrue(str(ctx.exception).startswith("Could not find oldString in the file."))
        self.assertEqual(snapshot(self.docs_root), before)

    def test_multiple_matches_need_replace_all(self) -> None:
        self.store(PLAIN_BODY.replace("</svg>", '  <rect x="2" y="2" width="8" height="8"/>\n</svg>'))
        with self.assertRaises(ValueError) as ctx:
            edit(id=SAMPLE_ID, type=_SVG, old_str='width="8"', new_str='width="6"')
        self.assertTrue(str(ctx.exception).startswith("Found multiple matches for oldString."))

        result = edit(id=SAMPLE_ID, type=_SVG, old_str='width="8"', new_str='width="6"', replace_all=True)

        assert isinstance(result, SvgFrontmatter)
        body = split(self.text())[1]
        self.assertEqual(body.count('width="6"'), 2)
        self.assertNotIn('width="8"', body)

    def test_a_result_without_a_root_title_or_with_a_foreign_marker_writes_nothing(self) -> None:
        before = snapshot(self.docs_root)
        cases = {
            "title removed": ("  <title>Order flow</title>\n", ""),
            "title emptied": ("Order flow", " "),
            "id specmgr on a g element": ("</svg>", '<g id="specmgr"/>\n</svg>'),
            "two blocks": ("</svg>", f"{_SECOND_BLOCK}\n{_SECOND_BLOCK}\n</svg>"),
        }
        for name, (old_str, new_str) in cases.items():
            with self.subTest(case=name):
                result = edit(id=SAMPLE_ID, type=_SVG, old_str=old_str, new_str=new_str)

                self.assertIsInstance(result, ValidateResult)
                assert isinstance(result, ValidateResult)
                self.assertTrue(result.errors[0].message.startswith("svg edit (body): "))
                self.assertEqual(snapshot(self.docs_root), before)

    def test_one_block_brought_in_by_the_replacement_is_discarded_unread(self) -> None:
        result = edit(id=SAMPLE_ID, type=_SVG, old_str="</svg>", new_str=f"{_SECOND_BLOCK}\n</svg>")

        assert isinstance(result, SvgFrontmatter)
        self.assertEqual(result.id, SAMPLE_ID)
        self.assert_stored(PLAIN_BODY.replace("</svg>", "\n</svg>"), result)


class TestUpdateAcceptsExactlyWhatValidateAccepts(_SvgBodyTestCase):
    """ACC-012: whole-body ``update`` accepts exactly what ``validate(type="svg", full=False)`` accepts."""

    def test_the_verdicts_agree_on_every_input(self) -> None:
        for name, text in _bodies().items():
            with self.subTest(case=name):
                self.store(PLAIN_BODY)
                verdict = validate(type=_SVG, content=text, full=False).valid

                result = update(id=SAMPLE_ID, type=_SVG, content=text)

                self.assertEqual(verdict, isinstance(result, UpdateResult), name)
                if not verdict:
                    self.assertEqual(self.text(), document(PLAIN_BODY))


class TestResultChannels(_SvgBodyTestCase):
    """The not-found error and the ``ParseFailureResult`` of a stored file without a valid block."""

    def test_a_missing_id_raises_the_domain_s_not_found_error(self) -> None:
        with self.assertRaises(SvgNotFoundError):
            update(id=_MISSING_ID, type=_SVG, content=_NEW_BODY)
        with self.assertRaises(SvgNotFoundError):
            update(id=_MISSING_ID, type=_SVG, content="x", offset=1)
        with self.assertRaises(SvgNotFoundError):
            edit(id=_MISSING_ID, type=_SVG, old_str="a", new_str="b")

    def test_a_block_less_file_returns_the_parse_failure_result_and_is_not_changed(self) -> None:
        broken = self.place(PLAIN_BODY, _MISSING_ID, slug="broken")
        failed_row = next(row for row in list_svg(max_results=100).results if row.path == str(broken.resolve()))
        before = broken.read_bytes()
        calls = {
            "update (whole body)": lambda: update(id=_MISSING_ID, type=_SVG, content=_NEW_BODY),
            "update (range)": lambda: update(id=_MISSING_ID, type=_SVG, content="x", offset=1, limit=1),
            "edit": lambda: edit(id=_MISSING_ID, type=_SVG, old_str="Order", new_str="Shop"),
        }
        for name, call in calls.items():
            with self.subTest(tool=name):
                result = call()

                self.assertIsInstance(result, ParseFailureResult)
                assert isinstance(result, ParseFailureResult)
                self.assertEqual(result.path, str(broken.resolve()))
                self.assertEqual(result.id, _MISSING_ID)
                self.assertEqual(result.error, failed_row.error)
                self.assertEqual(broken.read_bytes(), before)

    def test_an_invalid_id_is_rejected_before_any_file_access(self) -> None:
        before = snapshot(self.docs_root)
        for bad in ("../x", "not-a-uuid", SAMPLE_ID.upper()):
            with self.subTest(id=bad):
                with self.assertRaises(ValueError):
                    update(id=bad, type=_SVG, content=_NEW_BODY)
                with self.assertRaises(ValueError):
                    edit(id=bad, type=_SVG, old_str="a", new_str="b")
        self.assertEqual(snapshot(self.docs_root), before)


class TestLanguageVariants(_SvgBodyTestCase):
    """REQ-019: a variant is changed alone (per variant language)."""

    #: The variant language; the ``...Fr`` subclass reruns the class in ``fr`` (feat-298, ACC-002).
    language = "de"

    def test_a_variant_is_changed_and_the_en_document_is_not(self) -> None:
        variant = create_svg(PLAIN_BODY.replace("Order flow", "Bestellablauf"), id=SAMPLE_ID, language=self.language)
        self.assertIsInstance(variant, SvgFrontmatter)
        variant_path = self.stored_files(self.language)[0]
        self.assertEqual(variant_path.name, self.path.name)
        en_before = self.path.read_bytes()
        calls = {
            "update (whole body)": lambda: update(
                id=SAMPLE_ID, type=_SVG, content=PLAIN_BODY.replace("Order flow", "Neu"), language=self.language
            ),
            "update (range)": lambda: update(
                id=SAMPLE_ID, type=_SVG, content="  <title>Neuer</title>", offset=2, limit=1, language=self.language
            ),
            "edit": lambda: edit(id=SAMPLE_ID, type=_SVG, old_str="Neuer", new_str="Neuester", language=self.language),
        }
        for name, call in calls.items():
            with self.subTest(tool=name):
                result = call()

                self.assertNotIsInstance(result, (ValidateResult, ParseFailureResult))
                self.assertEqual(self.path.read_bytes(), en_before)
        self.assertEqual(get_svg(SAMPLE_ID, language=self.language).title, "Neuester")
        self.assertEqual(get_svg(SAMPLE_ID).title, "Order flow")

    def test_a_missing_variant_raises_the_not_found_error(self) -> None:
        with self.assertRaises(SvgNotFoundError):
            update(id=SAMPLE_ID, type=_SVG, content=_NEW_BODY, language=self.language)
        with self.assertRaises(SvgNotFoundError):
            edit(id=SAMPLE_ID, type=_SVG, old_str="Order", new_str="Shop", language=self.language)


class TestSpliceHelpers(TempDocsTestCase):
    """The pure splice and changed-range helpers of ``svg.tools._splice``."""

    def test_the_final_line_break_and_foreign_terminators_are_kept(self) -> None:
        cases = {
            ("a\nb\nc", 2, 1, "x"): "a\nx\nc",
            ("a\nb\nc\n", 2, 1, "x"): "a\nx\nc\n",
            ("a\nb", 3, None, "c"): "a\nb\nc",
            ("a\nb\n", 3, None, "c"): "a\nb\nc\n",
            ("a\nb", 2, None, ""): "a",
            ("a b\nc", 3, 1, "x"): "a b\nx",
            ("a b\nc", 1, 0, "x\ny"): "x\ny\na b\nc",
            ("", 1, None, "x"): "x\n",
        }
        for (body, offset, limit, content), expected in cases.items():
            with self.subTest(body=body, offset=offset, limit=limit, content=content):
                self.assertEqual(splice_svg_body(body, offset, limit, content), expected)

    def test_the_coordinate_messages_are_the_shared_splice_s(self) -> None:
        for offset, limit in ((0, None), (5, None), (1, -1), (2, 3)):
            with self.subTest(offset=offset, limit=limit):
                with self.assertRaises(ValueError):
                    splice_svg_body("a\nb\nc", offset, limit, "x")

    def test_changed_range_is_the_smallest_range(self) -> None:
        self.assertEqual(changed_range("a\nb\nc\n", "a\nx\ny\nc\n"), (2, 1))
        self.assertEqual(changed_range("a\nb\n", "a\nb\nc\n"), (3, 0))
        self.assertEqual(changed_range("a\na\n", "a\na\na\n"), (3, 0))
        self.assertEqual(changed_range("a\nb\nc\n", "a\nc\n"), (2, 1))


class TestLanguageGuard(_SvgBodyTestCase):
    """REQ-019: a language without a table is rejected before any file access (language-independent: runs once)."""

    def test_a_language_without_a_table_is_rejected_before_any_file_access(self) -> None:
        before = snapshot(self.docs_root)
        for language in ("zz", "DE", "../x"):
            with self.subTest(language=language):
                for call in (
                    lambda: update(id=SAMPLE_ID, type=_SVG, content=_NEW_BODY, language=language),
                    lambda: edit(id=SAMPLE_ID, type=_SVG, old_str="a", new_str="b", language=language),
                ):
                    with self.assertRaises(ValueError) as ctx:
                        call()
                    self.assertTrue(re.search(r"heading-mapping table|ISO 639-1-shaped", str(ctx.exception)))
        self.assertEqual(snapshot(self.docs_root), before)


class TestLanguageVariantsFr(TestLanguageVariants):
    """The same variant cases in ``fr`` (feat-298 Task 120.135, ACC-002)."""

    language = "fr"
