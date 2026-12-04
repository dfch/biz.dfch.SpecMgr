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

"""Regression tests for the notes hand-off of list items under every marker width (feat-288, issue #288).

The test matrix of the feat-288 plan (Design Notes "Test matrix", REQ-006): for each marker
(`-`, `- [ ]`, `- [x]`, `1.`, `9.`, `10.`, `99.`, `100.`, and `10)`, which normalization turns into
`10.`) and each child kind (paragraph, two paragraphs, loose and tight nested list, fenced block,
fenced block with an info string, fenced block with a whitespace-only line, one-line and multi-line
HTML comment), one test method checks one row: the item alone, or the same item inside a three-item
list whose markers keep the item's width.

Oracles: each child `_line` is the 1-based line of the input text on which the child's first line
stands, and the round trip (`str()`) equals the input byte for byte, except for a tight nested list,
which round-trips to its loose form (ACC-007).

Rows that fail before the fix carry `@unittest.expectedFailure` (ACC-012), applied by
`_fails_before_fix` when the methods are generated: every row under a marker of three or more
characters, and the multi-line comment row under every marker (REQ-007). The fix (Phase 110) removes
the markers; pytest reports an unexpected success as a failure, so a marker left in place fails the
suite.

`TestWideMarkerRegressionDocuments` covers ACC-011 over the two test documents of the corpus
(REQ 93ec3501-192d-4bf4-b884-741e4e2da510 and REQ e453d32c-70ba-4f11-a877-49ffb3adaf62). They are
read from the repository root, not through `get_req` (the test suite isolates `SPECMGR_DOCS_DIR`),
and their variants are built in memory, never written.
"""

from __future__ import annotations

import unittest
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from biz.dfch.specmgr.models.md import (
    MarkdownCodeBlock,
    MarkdownComment,
    MarkdownListItem,
    MarkdownListItemWithNotes,
    MarkdownStr,
)
from biz.dfch.specmgr.models.md._markdown import format_text
from biz.dfch.specmgr.req.models.v1 import parse_req

#: The repository root (this file lives at ``tests/models/md/``).
_REPO_ROOT = Path(__file__).resolve().parents[3]

#: The error text of a model whose declared fields leave text unconsumed.
_LEFT_OVER = "text left over after processing all fields"


class _ItemWithNested(MarkdownListItem):
    """A composite item whose notes hold a nested list."""

    nested: list[MarkdownListItemWithNotes] | None = None


class _ItemWithCode(MarkdownListItem):
    """A composite item whose notes hold a fenced code block."""

    code: MarkdownCodeBlock | None = None


class _ItemWithComment(MarkdownListItem):
    """A composite item whose notes hold an HTML comment."""

    comment: MarkdownComment | None = None


class _NotesList(MarkdownStr):
    """A list of items with paragraph notes."""

    items: list[MarkdownListItemWithNotes]


class _NestedList(MarkdownStr):
    """A list of items with a nested list."""

    items: list[_ItemWithNested]


class _CodeList(MarkdownStr):
    """A list of items with a fenced code block."""

    items: list[_ItemWithCode]


class _CommentList(MarkdownStr):
    """A list of items with an HTML comment."""

    items: list[_ItemWithComment]


#: The list container of each item class.
_LIST_OF: dict[type[MarkdownListItem], type[MarkdownStr]] = {
    MarkdownListItemWithNotes: _NotesList,
    _ItemWithNested: _NestedList,
    _ItemWithCode: _CodeList,
    _ItemWithComment: _CommentList,
}


@dataclass(frozen=True)
class _Marker:
    """One marker of the matrix and the list shape that keeps its width.

    Attributes:
        name: the method-name fragment.
        marker: the marker as written in the input (`10)` is normalized to `10.` before the parse).
        offset: the item's content offset in spaces.
        others: the markers of the two other items of the three-item list.
        last: the item is the last of the three-item list (else the first).
        fails_before_fix: every row of this marker fails before the fix.
    """

    name: str
    marker: str
    offset: int
    others: tuple[str, str]
    last: bool
    fails_before_fix: bool


_MARKERS: tuple[_Marker, ...] = (
    _Marker("bullet", "-", 2, ("-", "-"), False, False),
    _Marker("checkbox_open", "- [ ]", 2, ("- [ ]", "- [ ]"), False, False),
    _Marker("checkbox_done", "- [x]", 2, ("- [x]", "- [x]"), False, False),
    _Marker("ordered_1", "1.", 3, ("2.", "3."), False, False),
    _Marker("ordered_9", "9.", 3, ("7.", "8."), True, False),
    _Marker("ordered_10", "10.", 4, ("11.", "12."), False, True),
    _Marker("ordered_99", "99.", 4, ("97.", "98."), True, True),
    _Marker("ordered_100", "100.", 5, ("101.", "102."), False, True),
    _Marker("paren_10", "10)", 4, ("11)", "12)"), False, True),
)


@dataclass(frozen=True)
class _Kind:
    """One child kind of the matrix.

    Attributes:
        name: the method-name fragment.
        item_type: the class the item is parsed as.
        continuation: the item's continuation lines, without the item's indentation (`""` is a blank line).
        child_lines: the expected `_line` of each child, relative to the item's own line (1).
        check_value: checks the parsed children's values.
        loose_continuation: for a tight kind, the continuation of its loose form (the round trip of ACC-007).
    """

    name: str
    item_type: type[MarkdownListItem]
    continuation: tuple[str, ...]
    child_lines: tuple[int, ...]
    check_value: Callable[[unittest.TestCase, MarkdownListItem], None]
    loose_continuation: tuple[str, ...] | None = None


def _children(item: MarkdownListItem) -> list[MarkdownStr]:
    """The declared children of a composite item, lists flattened, in field order."""
    result: list[MarkdownStr] = []
    for name in type(item)._get_field_names():
        value = getattr(item, name)
        if value is None:
            continue
        result.extend(value if isinstance(value, list) else [value])
    return result


def _check_texts(*expected: str) -> Callable[[unittest.TestCase, MarkdownListItem], None]:
    """A value check: the children's `text`, in order."""

    def check(test: unittest.TestCase, item: MarkdownListItem) -> None:
        test.assertEqual(list(expected), [getattr(child, "text") for child in _children(item)])

    return check


def _check_code(value: str) -> Callable[[unittest.TestCase, MarkdownListItem], None]:
    """A value check: the code block's `_value`, fences and info string included (REQ-003)."""

    def check(test: unittest.TestCase, item: MarkdownListItem) -> None:
        assert isinstance(item, _ItemWithCode), type(item)
        assert item.code is not None
        test.assertEqual(value, item.code._value)

    return check


#: The multi-line comment kind: it fails before the fix under every marker (REQ-007, ACC-010).
_MULTI_LINE_COMMENT = "multi_line_comment"

_KINDS: tuple[_Kind, ...] = (
    _Kind("paragraph", MarkdownListItemWithNotes, ("", "notes"), (3,), _check_texts("notes")),
    _Kind(
        "two_paragraphs",
        MarkdownListItemWithNotes,
        ("", "notes", "", "more"),
        (3, 5),
        _check_texts("notes", "more"),
    ),
    _Kind("loose_nested_list", _ItemWithNested, ("", "- nested"), (3,), _check_texts("nested")),
    _Kind("tight_nested_list", _ItemWithNested, ("- sub",), (2,), _check_texts("sub"), ("", "- sub")),
    _Kind("fenced_block", _ItemWithCode, ("", "```", "x", "```"), (3,), _check_code("```\nx\n```\n")),
    _Kind(
        "fenced_block_info_string",
        _ItemWithCode,
        ("", "```text", "x", "```"),
        (3,),
        _check_code("```text\nx\n```\n"),
    ),
    _Kind(
        "fenced_block_whitespace_line",
        _ItemWithCode,
        ("", "```", "x", "  ", "y", "```"),
        (3,),
        _check_code("```\nx\n  \ny\n```\n"),
    ),
    _Kind("one_line_comment", _ItemWithComment, ("", "<!-- c -->"), (3,), _check_texts("<!-- c -->\n")),
    _Kind(
        _MULTI_LINE_COMMENT,
        _ItemWithComment,
        ("", "<!-- c", "  more -->"),
        (3,),
        _check_texts("<!-- c\n  more -->\n"),
    ),
)


def _fails_before_fix(marker: _Marker, kind: _Kind) -> bool:
    """Whether a matrix row fails before the fix (Design Notes "Result today", ACC-012)."""
    result = marker.fails_before_fix or kind.name == _MULTI_LINE_COMMENT
    return result


def _item_lines(marker: str, offset: int, continuation: tuple[str, ...]) -> list[str]:
    """The lines of one item: its own line `<marker> a`, then the continuation indented by `offset`."""
    result = [f"{marker} a"] + [" " * offset + line if line else "" for line in continuation]
    return result


def _join(items: list[list[str]], tight: bool) -> tuple[str, list[int]]:
    """Join items into a list text; also return the 1-based line of each item."""
    lines: list[str] = []
    starts: list[int] = []
    for index, item in enumerate(items):
        if index and not tight:
            lines.append("")
        starts.append(len(lines) + 1)
        lines.extend(item)
    result = ("\n".join(lines) + "\n", starts)
    return result


@dataclass(frozen=True)
class _Row:
    """One row of the matrix: an input text, its expected round trip and the expected child lines."""

    text: str
    round_trip: str
    child_lines: tuple[int, ...]
    target: int


def _row(marker: _Marker, kind: _Kind, in_list: bool) -> _Row:
    """Build one matrix row (the item alone, or inside the three-item list of its marker)."""
    tight = kind.loose_continuation is not None
    shapes = [kind.continuation] + ([kind.loose_continuation] if tight else [])
    texts: list[str] = []
    starts: list[int] = []
    for continuation in shapes:
        assert continuation is not None
        item = _item_lines(marker.marker, marker.offset, continuation)
        if in_list:
            others = [[f"{other} {name}"] for other, name in zip(marker.others, ("b", "c"))]
            items = others + [item] if marker.last else [item] + others
        else:
            items = [item]
        text, item_starts = _join(items, tight=continuation is kind.continuation and tight)
        texts.append(format_text(text) if marker.marker.endswith(")") else text)
        starts.append(item_starts[-1] if in_list and marker.last else item_starts[0])
    target = 2 if in_list and marker.last else 0
    lines = tuple(starts[0] + line - 1 for line in kind.child_lines)
    result = _Row(texts[0], texts[-1], lines, target)
    return result


def _parse_row(kind: _Kind, row: _Row, in_list: bool) -> tuple[MarkdownStr, MarkdownListItem]:
    """Parse a row; return the parsed root and the item under test."""
    if not in_list:
        item = kind.item_type.from_text(row.text)
        result = (item, item)
        return result
    root = _LIST_OF[kind.item_type].from_text(row.text)
    items = getattr(root, "items")
    result = (root, items[row.target])
    return result


class TestWideMarkerMatrix(unittest.TestCase):
    """The test matrix of the feat-288 plan: one method per marker, child kind and shape (REQ-006)."""

    def _check_row(self, marker: _Marker, kind: _Kind, in_list: bool) -> None:
        """One row: child `_line` values (ACC-002, ACC-004), values (ACC-005, ACC-010), round trip (ACC-007)."""
        row = _row(marker, kind, in_list)
        root, item = _parse_row(kind, row, in_list)
        self.assertEqual(list(row.child_lines), [child._line for child in _children(item)])
        kind.check_value(self, item)
        self.assertEqual(row.round_trip, str(root))


def _make_matrix_test(marker: _Marker, kind: _Kind, in_list: bool) -> Callable[[TestWideMarkerMatrix], None]:
    """Build the test method of one matrix row, marked as an expected failure when it fails before the fix."""

    def test(self: TestWideMarkerMatrix) -> None:
        self._check_row(marker, kind, in_list)

    shape = "in a three-item list" if in_list else "alone"
    test.__doc__ = f"Marker {marker.marker!r}, kind {kind.name}, {shape}: child lines, values and round trip."
    result = unittest.expectedFailure(test) if _fails_before_fix(marker, kind) else test
    return result


for _marker in _MARKERS:
    for _kind in _KINDS:
        for _in_list, _shape in ((False, "alone"), (True, "in_list")):
            setattr(
                TestWideMarkerMatrix,
                f"test_{_marker.name}__{_kind.name}__{_shape}",
                _make_matrix_test(_marker, _kind, _in_list),
            )


class TestWideMarkerMatrixInputs(unittest.TestCase):
    """The matrix inputs are what the plan says they are; these pass before and after the fix."""

    def test_every_input_is_normalized(self) -> None:
        """Every row's input and round-trip text is `mdformat`-normalized as written."""
        for marker in _MARKERS:
            for kind in _KINDS:
                for in_list in (False, True):
                    with self.subTest(marker=marker.marker, kind=kind.name, in_list=in_list):
                        row = _row(marker, kind, in_list)
                        self.assertEqual(row.text, format_text(row.text))
                        self.assertEqual(row.round_trip, format_text(row.round_trip))

    def test_paren_delimiter_is_normalized_to_period(self) -> None:
        """A `10)` input is the `10.` input once normalized (ACC-006), so it is parsed like `10.`."""
        paren = next(m for m in _MARKERS if m.marker == "10)")
        period = next(m for m in _MARKERS if m.marker == "10.")
        for kind in _KINDS:
            for in_list in (False, True):
                with self.subTest(kind=kind.name, in_list=in_list):
                    self.assertEqual(_row(period, kind, in_list), _row(paren, kind, in_list))


def _ten_item_list(note_under: int) -> str:
    """The ten-item list of ACC-002 (`01. i1` ... `10. i10`), with a note under one item."""
    parts = [f"{number:02d}. i{number}\n" + ("\n    note\n" if number == note_under else "") for number in range(1, 11)]
    result = "\n".join(parts)
    return result


class TestWideMarkerAnchors(unittest.TestCase):
    """The anchors of the acceptance criteria that the matrix does not cover as written."""

    def test_ten_item_list_inputs_are_normalized(self) -> None:
        """The ten-item lists are normalized as written (zero-padded markers)."""
        for note_under in (1, 10):
            text = _ten_item_list(note_under)
            self.assertEqual(text, format_text(text))

    @unittest.expectedFailure
    def test_acc_001_note_under_item_10(self) -> None:
        """ACC-001: `10. a` with a note parses into one notes paragraph at line 3."""
        item = MarkdownListItemWithNotes.from_text("10. a\n\n    notes\n")
        assert item.notes is not None
        self.assertEqual(["notes"], [note.text for note in item.notes])
        self.assertEqual([3], [note._line for note in item.notes])

    @unittest.expectedFailure
    def test_acc_002_ten_item_list_note_under_item_10(self) -> None:
        """ACC-002: in the ten-item list, item 10 is at line 19 and its note at line 21; the round trip is exact."""
        text = _ten_item_list(10)
        root = _NotesList.from_text(text)
        item = root.items[9]
        self.assertEqual(19, item._line)
        assert item.notes is not None
        self.assertEqual([21], [note._line for note in item.notes])
        self.assertEqual(text, str(root))

    def test_acc_006_ten_item_list_note_under_item_01(self) -> None:
        """ACC-006 control: the note of `01.` in the ten-item list is at line 3 (rendered alone the item is `1.`)."""
        text = _ten_item_list(1)
        root = _NotesList.from_text(text)
        item = root.items[0]
        self.assertEqual(1, item._line)
        assert item.notes is not None
        self.assertEqual([3], [note._line for note in item.notes])
        self.assertEqual(21, root.items[9]._line)
        self.assertEqual(text, str(root))

    def test_acc_005_whitespace_line_holds_seven_spaces(self) -> None:
        """ACC-005: in the `100.` anchor the whitespace-only fence line holds 7 spaces (5 + 2)."""
        marker = next(m for m in _MARKERS if m.marker == "100.")
        kind = next(k for k in _KINDS if k.name == "fenced_block_whitespace_line")
        row = _row(marker, kind, in_list=False)
        self.assertEqual("100. a\n\n     ```\n     x\n       \n     y\n     ```\n", row.text)


def _invalid_child_test(marker: _Marker) -> Callable[[TestWideMarkerAnchors], None]:
    """ACC-003: a paragraph followed by a list in the notes is rejected at line 5, the line of `- x`."""

    def test(self: TestWideMarkerAnchors) -> None:
        indent = " " * marker.offset
        text = format_text(f"{marker.marker} a\n\n{indent}note\n\n{indent}- x\n")
        with self.assertRaises(AssertionError) as context:
            MarkdownListItemWithNotes.from_text(text)
        self.assertIn(f"{_LEFT_OVER}, starting at line 5 of the normalized body", str(context.exception))

    test.__doc__ = f"ACC-003, marker {marker.marker!r}: the invalid child is reported at line 5."
    result = unittest.expectedFailure(test) if marker.fails_before_fix else test
    return result


for _marker in _MARKERS:
    setattr(TestWideMarkerAnchors, f"test_acc_003_{_marker.name}__invalid_child_line", _invalid_child_test(_marker))


#: The two test documents of the corpus (Task 100.130).
_WIDE_MARKER_REQ_ID = "93ec3501-192d-4bf4-b884-741e4e2da510"
_COMMENT_REQ_ID = "e453d32c-70ba-4f11-a877-49ffb3adaf62"

#: The line of tag 10 of REQ 93ec3501-192d-4bf4-b884-741e4e2da510 and the note the tests add under it.
_TAG_10_LINE = "10. wide-marker\n"
_TAG_10_NOTE = "\n    Tag 10 note: a note under an item numbered 10 or higher.\n"

#: The end of the `test-document` tag note of REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 and the comment inserted after it.
_TAG_NOTE_END = "before you change it.\n"
_COMMENT = "\n  <!-- reviewer note\n    keep this tag -->\n"


def _req_text(doc_id: str) -> str:
    """The text of a requirement of the repository, found by id in the sharded layout."""
    matches = sorted((_REPO_ROOT / "docs" / "req" / "en" / doc_id[:2]).glob(f"{doc_id}-*.md"))
    assert len(matches) == 1, matches
    result = matches[0].read_text(encoding="utf-8")
    return result


def _with_inserted(text: str, anchor: str, insert: str) -> str:
    """`text` with `insert` placed directly after the only occurrence of `anchor`."""
    assert text.count(anchor) == 1, (anchor, text.count(anchor))
    result = text.replace(anchor, anchor + insert, 1)
    return result


class TestWideMarkerRegressionDocuments(unittest.TestCase):
    """ACC-011 over the two test documents of the corpus."""

    def test_stored_wide_marker_document_parses(self) -> None:
        """REQ 93ec3501-192d-4bf4-b884-741e4e2da510 as stored parses, with a note under tag 1 at line 28 only."""
        items = parse_req(_req_text(_WIDE_MARKER_REQ_ID)).body.tags.items
        self.assertEqual(11, len(items))
        self.assertEqual([[28]] + [[]] * 10, [[note._line for note in item.notes or []] for item in items])

    @unittest.expectedFailure
    def test_wide_marker_document_with_tag_10_note_parses(self) -> None:
        """REQ 93ec3501-192d-4bf4-b884-741e4e2da510 with a note under tag 10 parses, the note at line 48."""
        text = _with_inserted(_req_text(_WIDE_MARKER_REQ_ID), _TAG_10_LINE, _TAG_10_NOTE)
        items = parse_req(text).body.tags.items
        self.assertEqual(46, items[9]._line)
        notes = items[9].notes
        assert notes is not None
        self.assertEqual([48], [note._line for note in notes])
        self.assertEqual(["Tag 10 note: a note under an item numbered 10 or higher."], [note.text for note in notes])

    def test_comment_document_with_comment_is_rejected_at_line_30(self) -> None:
        """REQ e453d32c-70ba-4f11-a877-49ffb3adaf62 with a comment in a tag note is rejected at line 30."""
        text = _with_inserted(_req_text(_COMMENT_REQ_ID), _TAG_NOTE_END, _COMMENT)
        with self.assertRaises(AssertionError) as context:
            parse_req(text)
        self.assertIn(f"{_LEFT_OVER}, starting at line 30 of the normalized body", str(context.exception))

    @unittest.expectedFailure
    def test_comment_document_error_quotes_comment_with_own_indentation(self) -> None:
        """The error quotes the comment's second line with its own indentation only (REQ-007)."""
        text = _with_inserted(_req_text(_COMMENT_REQ_ID), _TAG_NOTE_END, _COMMENT)
        with self.assertRaises(AssertionError) as context:
            parse_req(text)
        self.assertIn("<!-- reviewer note\n  keep this tag -->", str(context.exception))


if __name__ == "__main__":
    unittest.main()
