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

"""The generic ``set_status`` and ``set_classification`` tools for ``svg`` (feat-275-svg Phase 140).

ACC-004 (the four transitions of REQ-007 through the generic tool; the full matrix also runs in
``tests/general/tools/test_set_status_fsm_domains.py``) and ACC-011 (the body byte-identical and only
the block different after both tools; a ``classification`` with ``]]>`` or U+0001 a ``ValueError``
before any file access, for EN and for a variant), plus the REQ-005 write properties (a non-canonical
block becomes canonical, a second write changes nothing but the timestamp), the result channels
(``InvalidStatusResult``, ``InvalidStatusTransitionResult``, ``ParseFailureResult``, not-found) and the
feat-197 language rules (REQ-019). Task 250.110 (full review G1): a frontmatter whose specmgr block would
exceed ``MAX_BLOCK_BYTES`` is a caller-usage ``ValueError`` (before any file access for an oversized
``classification``; with the exact new frontmatter before the rewrite for ``set_status``), never an
``SvgBlockError`` from inside the write.
"""

from __future__ import annotations

import importlib
import os
import re
from pathlib import Path
from unittest import mock
from xml.sax.saxutils import escape

from biz.dfch.specmgr.general.models import (
    InvalidStatusResult,
    InvalidStatusTransitionResult,
    ParseFailureResult,
)
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools.set_classification import set_classification
from biz.dfch.specmgr.general.tools.set_status import set_status
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter, parse_svg
from biz.dfch.specmgr.svg.models.v1._block import compose_edit, render_block
from biz.dfch.specmgr.svg.models.v1._precheck import MAX_BLOCK_BYTES
from biz.dfch.specmgr.svg.tools._paths import SvgNotFoundError
from biz.dfch.specmgr.svg.tools._write import frontmatter_text as serialize_frontmatter
from biz.dfch.specmgr.svg.tools.create_svg import create_svg
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.svg.tools.list_svg import list_svg

from ..models.v1._fixtures import SAMPLE_FRONTMATTER, SAMPLE_ID
from ._helpers import CORPUS, PLAIN_BODY, SVG_OPEN, TempDocsTestCase, document, read_fixture, snapshot, split

#: The modules, not the functions the package re-exports under the same names.
set_classification_module = importlib.import_module("biz.dfch.specmgr.general.tools.set_classification")
update_module = importlib.import_module("biz.dfch.specmgr.general.tools.update")

_SVG = "svg"

#: A canonical id that names no document.
_MISSING_ID = "5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b"

#: Every pair of distinct states and whether REQ-007 allows it.
_ALLOWED_PAIRS = {("draft", "review"), ("review", "draft"), ("review", "final"), ("final", "draft")}

#: The two calls under test, each changing the block of document ``id_`` (``language`` optional).
_WRITES = {
    "set_status": lambda id_, **kw: set_status(id=id_, type=_SVG, status="review", **kw),
    "set_classification": lambda id_, **kw: set_classification(id=id_, type=_SVG, classification="internal", **kw),
}


def _moved_block_file(frontmatter_text: str) -> str:
    """A file whose block another tool rewrote: escaped character data, pretty-printed, at the end of the root."""
    escaped = escape(f"\n    {frontmatter_text}\n  ")
    result = (
        f"{SVG_OPEN}\n"
        "  <title>Order flow</title>\n"
        "  <desc>How an order moves through the shop.</desc>\n"
        '  <rect x="1" y="1" width="8" height="8"/>\n'
        f'  <metadata id="specmgr">{escaped}</metadata>\n'
        "</svg>\n"
    )
    return result


def _as_escaped_text(written: str) -> str:
    """Rewrite the canonical block as escaped character data (what `xmllint --nocdata` does)."""
    block = render_block(SAMPLE_FRONTMATTER)
    assert block in written
    result = written.replace(
        block, f'<metadata id="specmgr">{escape(chr(10) + SAMPLE_FRONTMATTER + chr(10))}</metadata>'
    )
    return result


def _as_moved(written: str) -> str:
    """Move the canonical block to the end of the root element."""
    block = render_block(SAMPLE_FRONTMATTER)
    assert "\n" + block in written
    without = written.replace("\n" + block, "", 1)
    at = without.rindex("</svg>")
    result = without[:at] + block + without[at:]
    return result


def _as_pretty_printed(written: str) -> str:
    """Indent the block and put line breaks around its CDATA section (what a formatter does)."""
    block = render_block(SAMPLE_FRONTMATTER)
    pretty = f'\n  <metadata id="specmgr">\n    <![CDATA[\n{SAMPLE_FRONTMATTER}\n]]>\n  </metadata>\n'
    assert "\n" + block in written
    result = written.replace("\n" + block, pretty, 1)
    return result


#: The three ways another tool rewrites a block (escaped text, another position, pretty-printed; ACC-002).
_REWRITERS = {"escaped": _as_escaped_text, "moved": _as_moved, "pretty-printed": _as_pretty_printed}


class _SvgWriteTestCase(TempDocsTestCase):
    """A stored EN document with :data:`SAMPLE_ID` and the helpers the tests share."""

    def setUp(self) -> None:
        super().setUp()
        self.path = self.place(document(PLAIN_BODY), SAMPLE_ID, slug="order-flow")

    def text(self, path: Path | None = None) -> str:
        """Return the text of ``path`` (the stored EN document by default)."""
        result = (path or self.path).read_text(encoding="utf-8")
        return result

    def assert_canonical_with_body(self, text: str, body: str, frontmatter_: SvgFrontmatter) -> None:
        """``text`` is ``body`` with the canonical block of ``frontmatter_`` (REQ-005 P1 and P2)."""
        self.assertEqual(split(text)[1], body)
        self.assertEqual(parse_svg(text).frontmatter, frontmatter_)
        self.assertEqual(text, compose_edit(body, serialize_frontmatter(frontmatter_))[0])
        self.assertIn(f">\n{render_block(serialize_frontmatter(frontmatter_))}", text)


class TestSetStatusSvg(_SvgWriteTestCase):
    """ACC-004 and the ``set_status`` part of ACC-011."""

    def test_a_transition_rewrites_the_block_only(self) -> None:
        before = self.text()

        result = set_status(id=SAMPLE_ID, type=_SVG, status="review")

        self.assertIsInstance(result, SvgFrontmatter)
        assert isinstance(result, SvgFrontmatter)
        self.assertEqual(result.status, "review")
        self.assertNotEqual(result.updated, parse_svg(before).frontmatter.updated)
        after = self.text()
        self.assertEqual(split(after)[1], split(before)[1])
        self.assertEqual(split(after)[1], PLAIN_BODY)
        self.assertNotEqual(after, before)
        self.assertEqual(after, document(PLAIN_BODY, serialize_frontmatter(result)))
        self.assertEqual(get_svg(SAMPLE_ID).frontmatter, result)
        self.assertEqual([path.name for path in self.stored_files()], [self.path.name])

    def test_exactly_the_four_transitions_of_req_007_are_allowed(self) -> None:
        walks = {"draft": (), "review": ("review",), "final": ("review", "final")}
        for current, walk in walks.items():
            for target in walks:
                if target == current:
                    continue
                with self.subTest(current=current, target=target):
                    self.path.write_text(document(PLAIN_BODY), encoding="utf-8")
                    for step in walk:
                        self.assertIsInstance(set_status(id=SAMPLE_ID, type=_SVG, status=step), SvgFrontmatter)
                    before = self.text()

                    result = set_status(id=SAMPLE_ID, type=_SVG, status=target)

                    if (current, target) in _ALLOWED_PAIRS:
                        self.assertIsInstance(result, SvgFrontmatter)
                        self.assertEqual(parse_svg(self.text()).frontmatter.status, target)
                        self.assertEqual(split(self.text())[1], PLAIN_BODY)
                    else:
                        self.assertIsInstance(result, InvalidStatusTransitionResult)
                        assert isinstance(result, InvalidStatusTransitionResult)
                        self.assertEqual((result.type, result.from_status, result.to_status), (_SVG, current, target))
                        self.assertEqual(self.text(), before)
        self.assertEqual(len(_ALLOWED_PAIRS), 4)

    def test_draft_to_final_is_rejected_and_nothing_is_written(self) -> None:
        before = self.path.read_bytes()

        result = set_status(id=SAMPLE_ID, type=_SVG, status="final")

        self.assertIsInstance(result, InvalidStatusTransitionResult)
        assert isinstance(result, InvalidStatusTransitionResult)
        self.assertEqual(result.allowed_values, ["review"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_the_same_status_is_a_no_op(self) -> None:
        before = self.path.read_bytes()
        mtime = self.path.stat().st_mtime_ns

        result = set_status(id=SAMPLE_ID, type=_SVG, status="draft")

        self.assertIsInstance(result, SvgFrontmatter)
        assert isinstance(result, SvgFrontmatter)
        self.assertEqual(result, parse_svg(before.decode("utf-8")).frontmatter)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.path.stat().st_mtime_ns, mtime)

    def test_an_out_of_vocabulary_status_returns_invalid_status_result_before_any_file_access(self) -> None:
        missing_root = self.parent / "never-created"
        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(missing_root)}):
            result = set_status(id=SAMPLE_ID, type=_SVG, status="done")

        self.assertIsInstance(result, InvalidStatusResult)
        assert isinstance(result, InvalidStatusResult)
        self.assertEqual(result.allowed_values, ["draft", "final", "review"])
        self.assertFalse(missing_root.exists())


class TestSetClassificationSvg(_SvgWriteTestCase):
    """The ``set_classification`` part of ACC-011."""

    def test_the_classification_is_set_and_the_body_is_byte_identical(self) -> None:
        before = self.text()

        result = set_classification(id=SAMPLE_ID, type=_SVG, classification="internal")

        self.assertIsInstance(result, SvgFrontmatter)
        assert isinstance(result, SvgFrontmatter)
        self.assertEqual(result.classification, "internal")
        self.assertEqual(result.status, "draft")
        after = self.text()
        self.assertEqual(split(after)[1], split(before)[1])
        self.assertEqual(after, document(PLAIN_BODY, serialize_frontmatter(result)))
        self.assertEqual(get_svg(SAMPLE_ID).frontmatter.classification, "internal")

    def test_a_blank_value_clears_the_classification(self) -> None:
        set_classification(id=SAMPLE_ID, type=_SVG, classification="internal")

        result = set_classification(id=SAMPLE_ID, type=_SVG, classification="   ")

        self.assertIsInstance(result, SvgFrontmatter)
        assert isinstance(result, SvgFrontmatter)
        self.assertIsNone(result.classification)
        self.assertIsNone(parse_svg(self.text()).frontmatter.classification)
        self.assertEqual(split(self.text())[1], PLAIN_BODY)

    def test_values_that_xml_can_carry_round_trip_through_the_block(self) -> None:
        for value in ("a & b < c > d", "quote \" and ' apostrophe", "tab\tand\r\nbreaks", "a]]b ]] >", "Ünïcödé 😀"):
            with self.subTest(value=value):
                result = set_classification(id=SAMPLE_ID, type=_SVG, classification=value)

                self.assertIsInstance(result, SvgFrontmatter)
                self.assertEqual(parse_svg(self.text()).frontmatter.classification, value)
                self.assertEqual(split(self.text())[1], PLAIN_BODY)

    def test_a_value_that_cannot_be_written_as_xml_is_a_value_error_before_any_file_access(self) -> None:
        for language in ("en", "de"):
            for value, cause in (
                ("secret ]]> payload", "CDATA end marker"),
                ("bad\x01value", "U+0001"),
                ("form\x0cfeed", "U+000C"),
                ("￾", "U+FFFE"),
            ):
                with self.subTest(language=language, value=value):
                    missing_root = self.parent / "never-created"
                    env = mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(missing_root)})
                    with env, self.assertRaises(ValueError) as ctx:
                        set_classification(id=SAMPLE_ID, type=_SVG, classification=value, language=language)

                    self.assertIn(cause, str(ctx.exception))
                    self.assertIn("classification", str(ctx.exception))
                    self.assertFalse(missing_root.exists())

    def test_the_guard_runs_before_the_lookup_and_leaves_the_stored_file_unchanged(self) -> None:
        before = snapshot(self.docs_root)
        for id_ in (SAMPLE_ID, _MISSING_ID):
            with self.subTest(id=id_):
                with self.assertRaises(ValueError):
                    set_classification(id=id_, type=_SVG, classification="secret ]]> payload")
        self.assertEqual(snapshot(self.docs_root), before)

    def test_the_guard_applies_to_svg_only(self) -> None:
        # A markdown domain keeps its free-text contract: the value reaches the lookup (not found here).
        with self.assertRaises(LookupError):
            set_classification(id=_MISSING_ID, type="txt", classification="secret ]]> payload\x01")


def _block_size(frontmatter_: SvgFrontmatter) -> int:
    """The size ``_block.single_block`` measures for the canonical block of ``frontmatter_`` (UTF-8 bytes)."""
    result = len(("\n" + render_block(serialize_frontmatter(frontmatter_))).encode("utf-8"))
    return result


class TestBlockSizeGuard(_SvgWriteTestCase):
    """Task 250.110 (G1): an oversized specmgr block is a ``ValueError`` naming the limit and the fix."""

    #: The block size these tests compute includes the ``updated`` timestamp a write sets. ``now_timestamp``
    #: renders the local UTC offset, ``Z`` under UTC (CI) and ``+01:00`` here, so the written block would be
    #: five bytes shorter on a UTC machine than the fixture's ``+01:00`` timestamps. The clock is pinned to a
    #: timestamp of the fixture's length so the exact-limit cases do not depend on the machine's time zone.
    _PINNED_NOW = "2026-12-02T12:00:00.000+01:00"

    def setUp(self) -> None:
        super().setUp()
        for module in (
            "biz.dfch.specmgr.general.tools.set_status",
            "biz.dfch.specmgr.general.tools.set_classification",
            "biz.dfch.specmgr.svg.tools._content",
        ):
            patcher = mock.patch.object(importlib.import_module(module), "now_timestamp", lambda: self._PINNED_NOW)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _frontmatter_at_the_limit(self) -> SvgFrontmatter:
        """The stored frontmatter (status ``draft``) with a classification that fills the block exactly."""
        stored = parse_svg(self.text()).frontmatter
        base = stored.model_copy(update={"classification": "x"})
        length = 1 + MAX_BLOCK_BYTES - _block_size(base)
        result = stored.model_copy(update={"classification": "x" * length})
        self.assertEqual(_block_size(result), MAX_BLOCK_BYTES)
        return result

    def test_an_oversized_classification_is_a_value_error_before_any_file_access(self) -> None:
        for language in ("en", "de"):
            with self.subTest(language=language):
                missing_root = self.parent / "never-created"
                env = mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(missing_root)})
                with env, self.assertRaises(ValueError) as ctx:
                    set_classification(id=SAMPLE_ID, type=_SVG, classification="x" * 70_000, language=language)

                message = str(ctx.exception)
                self.assertNotIsInstance(ctx.exception, AssertionError)
                self.assertIn(f"more than the limit of {MAX_BLOCK_BYTES} bytes", message)
                self.assertIn("shorten the classification", message)
                # the message does not echo the 70 000-character value
                self.assertLess(len(message), 400)
                self.assertFalse(missing_root.exists())

    def test_an_oversized_classification_leaves_every_file_unchanged(self) -> None:
        before = snapshot(self.docs_root)
        for id_ in (SAMPLE_ID, _MISSING_ID):
            with self.subTest(id=id_):
                # a missing id proves the guard runs before the lookup: not SvgNotFoundError
                with self.assertRaises(ValueError):
                    set_classification(id=id_, type=_SVG, classification="x" * 70_000)
        self.assertEqual(snapshot(self.docs_root), before)

    def test_a_classification_that_fits_is_written(self) -> None:
        value = "x" * 60_000

        result = set_classification(id=SAMPLE_ID, type=_SVG, classification=value)

        self.assertIsInstance(result, SvgFrontmatter)
        self.assertEqual(get_svg(SAMPLE_ID).frontmatter.classification, value)

    def test_set_status_that_grows_a_full_block_is_a_value_error_and_writes_nothing(self) -> None:
        # The stored block holds exactly MAX_BLOCK_BYTES with status `draft`; `review` adds one byte. The
        # stored classification is unknown before the lookup, so the adapter's exact check catches it.
        full = self._frontmatter_at_the_limit()
        self.path.write_text(compose_edit(PLAIN_BODY, serialize_frontmatter(full))[0], encoding="utf-8")
        self.assertEqual(get_svg(SAMPLE_ID).frontmatter.classification, full.classification)
        before = snapshot(self.docs_root)

        with self.assertRaises(ValueError) as ctx:
            set_status(id=SAMPLE_ID, type=_SVG, status="review")

        self.assertNotIsInstance(ctx.exception, AssertionError)
        self.assertIn(
            f"{MAX_BLOCK_BYTES + 1} bytes, more than the limit of {MAX_BLOCK_BYTES} bytes", str(ctx.exception)
        )
        self.assertIn("set_classification", str(ctx.exception))
        self.assertEqual(snapshot(self.docs_root), before)

    def test_set_classification_that_overflows_the_exact_block_is_a_value_error(self) -> None:
        # The provisional check uses the longest status; a classification of the exact limit length plus
        # one byte is rejected whatever path reports it, and nothing is written.
        full = self._frontmatter_at_the_limit()
        before = snapshot(self.docs_root)
        assert full.classification is not None

        with self.assertRaises(ValueError) as ctx:
            set_classification(id=SAMPLE_ID, type=_SVG, classification=full.classification + "x")

        self.assertIn(f"more than the limit of {MAX_BLOCK_BYTES} bytes", str(ctx.exception))
        self.assertEqual(snapshot(self.docs_root), before)

    def test_the_guard_applies_to_svg_only(self) -> None:
        # A markdown domain keeps its contract: the value reaches the lookup (not found here).
        with self.assertRaises(LookupError):
            set_classification(id=_MISSING_ID, type="txt", classification="x" * 70_000)


class TestBlockOnlyWrites(_SvgWriteTestCase):
    """REQ-005: a non-canonical block becomes canonical on the next write; the body never changes."""

    def test_a_rewritten_moved_pretty_printed_block_becomes_canonical(self) -> None:
        for name, write in _WRITES.items():
            with self.subTest(tool=name):
                original = _moved_block_file(SAMPLE_FRONTMATTER)
                self.path.write_text(original, encoding="utf-8")
                body = split(original)[1]
                self.assertEqual(parse_svg(original).frontmatter.id, SAMPLE_ID)

                result = write(SAMPLE_ID)

                self.assertIsInstance(result, SvgFrontmatter)
                assert isinstance(result, SvgFrontmatter)
                self.assert_canonical_with_body(self.text(), body, result)
                self.assertNotIn("&#", self.text())

    def test_after_one_tool_write_a_second_write_changes_nothing(self) -> None:
        # Task 250.130 (G3, ACC-002 at tool level): an escaped, a moved and a pretty-printed block each
        # become canonical on the first write of each block- or body-writing tool; a second write of the
        # same values (the timestamp held fixed) leaves the file byte-identical.
        body = PLAIN_BODY
        canonical = document(body)
        stamp = "2026-12-02T12:00:00.000+01:00"
        writes = {
            "set_classification": (
                set_classification_module,
                lambda: set_classification(id=SAMPLE_ID, type=_SVG, classification="internal"),
            ),
            "update": (update_module, lambda: update(id=SAMPLE_ID, type=_SVG, content=body)),
        }
        for rewriter_name, rewrite in _REWRITERS.items():
            for tool_name, (module, write) in writes.items():
                with self.subTest(rewriter=rewriter_name, tool=tool_name):
                    variant = rewrite(canonical)
                    self.assertNotEqual(variant, canonical)
                    self.path.write_text(variant, encoding="utf-8")
                    with mock.patch.object(module, "now_timestamp", return_value=stamp):
                        write()
                        first = self.path.read_bytes()
                        write()
                        second = self.path.read_bytes()

                    text = first.decode("utf-8")
                    self.assertNotEqual(text, variant)
                    frontmatter_ = parse_svg(text).frontmatter
                    self.assertEqual(frontmatter_.updated, stamp)
                    # set_classification keeps the stored body (the variant's, whitespace included);
                    # update replaces it with the submitted one
                    expected_body = split(variant)[1] if tool_name == "set_classification" else body
                    self.assertEqual(text, compose_edit(expected_body, serialize_frontmatter(frontmatter_))[0])
                    self.assertEqual(second, first)

    def test_a_second_write_changes_only_the_block(self) -> None:
        set_status(id=SAMPLE_ID, type=_SVG, status="review")
        first = self.text()

        result = set_classification(id=SAMPLE_ID, type=_SVG, classification="internal")

        assert isinstance(result, SvgFrontmatter)
        second = self.text()
        self.assertEqual(split(second)[1], split(first)[1])
        self.assertEqual(second, document(PLAIN_BODY, serialize_frontmatter(result)))

    def test_corpus_bodies_stay_character_for_character(self) -> None:
        files = sorted(CORPUS.rglob("*.svg"))
        self.assertTrue(files)
        for source in files:
            with self.subTest(file=source.name):
                created = create_svg(read_fixture(source))
                if not isinstance(created, SvgFrontmatter):
                    continue  # a corpus file without a root title: not a create_svg input
                stored = next(path for path in self.stored_files() if created.id in path.name)
                body = split(self.text(stored))[1]

                for name, write in _WRITES.items():
                    with self.subTest(tool=name):
                        result = write(created.id)

                        assert isinstance(result, SvgFrontmatter)
                        self.assert_canonical_with_body(self.text(stored), body, result)


class TestResultChannels(_SvgWriteTestCase):
    """The not-found error and the ``ParseFailureResult`` of a stored file without a valid block."""

    def test_a_missing_id_raises_the_domain_s_not_found_error(self) -> None:
        for name in _WRITES:
            with self.subTest(tool=name):
                with self.assertRaises(SvgNotFoundError):
                    _WRITES[name](_MISSING_ID)

    def test_a_block_less_file_returns_the_parse_failure_result_and_is_not_changed(self) -> None:
        broken = self.place(PLAIN_BODY, _MISSING_ID, slug="broken")
        failed_row = next(row for row in list_svg(max_results=100).results if row.path == str(broken.resolve()))
        before = broken.read_bytes()

        for name, write in _WRITES.items():
            with self.subTest(tool=name):
                result = write(_MISSING_ID)

                self.assertIsInstance(result, ParseFailureResult)
                assert isinstance(result, ParseFailureResult)
                self.assertEqual(result.path, str(broken.resolve()))
                self.assertEqual(result.id, _MISSING_ID)
                self.assertEqual(result.error, failed_row.error)
                self.assertEqual(broken.read_bytes(), before)


class TestLanguageVariants(_SvgWriteTestCase):
    """REQ-019: a variant is changed alone (per variant language)."""

    #: The variant language; the ``...Fr`` subclass reruns the class in ``fr`` (feat-298, ACC-002).
    language = "de"

    def test_a_variant_is_changed_and_the_en_document_is_not(self) -> None:
        variant = create_svg(PLAIN_BODY, id=SAMPLE_ID, language=self.language)
        self.assertIsInstance(variant, SvgFrontmatter)
        variant_path = self.stored_files(self.language)[0]
        en_before = self.path.read_bytes()

        for name, write in _WRITES.items():
            with self.subTest(tool=name):
                variant_before = self.text(variant_path)

                result = write(SAMPLE_ID, language=self.language)

                self.assertIsInstance(result, SvgFrontmatter)
                self.assertEqual(split(self.text(variant_path))[1], split(variant_before)[1])
                self.assertNotEqual(self.text(variant_path), variant_before)
                self.assertEqual(self.path.read_bytes(), en_before)
        self.assertEqual(get_svg(SAMPLE_ID, language=self.language).frontmatter.status, "review")
        self.assertEqual(get_svg(SAMPLE_ID, language=self.language).frontmatter.classification, "internal")
        self.assertEqual(get_svg(SAMPLE_ID).frontmatter.status, "draft")

    def test_a_missing_variant_raises_the_not_found_error(self) -> None:
        for name, write in _WRITES.items():
            with self.subTest(tool=name):
                with self.assertRaises(SvgNotFoundError):
                    write(SAMPLE_ID, language=self.language)


class TestLanguageGuard(_SvgWriteTestCase):
    """REQ-019: a language without a table is rejected before any file access (language-independent: runs once)."""

    def test_a_language_without_a_table_is_rejected_before_any_file_access(self) -> None:
        before = snapshot(self.docs_root)
        for name, write in _WRITES.items():
            for language in ("zz", "DE", "../x"):
                with self.subTest(tool=name, language=language):
                    with self.assertRaises(ValueError) as ctx:
                        write(SAMPLE_ID, language=language)
                    self.assertTrue(re.search(r"heading-mapping table|ISO 639-1-shaped", str(ctx.exception)))
        self.assertEqual(snapshot(self.docs_root), before)


class TestLanguageVariantsFr(TestLanguageVariants):
    """The same variant cases in ``fr`` (feat-298 Task 120.135, ACC-002)."""

    language = "fr"
