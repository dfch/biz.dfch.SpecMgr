# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the ``adopt_svg`` tool (feat-275-svg Phase 120): ACC-007, ACC-008, the ``adopt_svg`` parts of ACC-011 and ACC-015."""

from __future__ import annotations

import importlib
import itertools
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models import ParseFailureResult, ValidateResult
from biz.dfch.specmgr.svg.models.v1 import AdoptSvgResult, SvgDocument, SvgFrontmatter
from biz.dfch.specmgr.svg.tools._paths import SvgNotFoundError
from biz.dfch.specmgr.svg.tools.adopt_svg import adopt_svg
from biz.dfch.specmgr.svg.tools.create_svg import create_svg
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.svg.tools.list_svg import list_svg

from ..models.v1._fixtures import SAMPLE_ID
from ._helpers import CORPUS, NO_TITLE_BODY, PLAIN_BODY, SVG_OPEN, TempDocsTestCase, document, read_fixture, split

#: The module, not the function the package re-exports under the same name.
adopt_svg_module = importlib.import_module("biz.dfch.specmgr.svg.tools.adopt_svg")

_OTHER_ID = "9a8b7c6d-1111-4222-8333-444455556666"

_BLOCK = '<metadata id="specmgr"><![CDATA[\n---\nid: x\n---\n]]></metadata>'

_REGENERATED_BODY = (
    f'{SVG_OPEN}\n  <rect x="2" y="2" width="6" height="6" fill="#aa7744"/>\n  <circle cx="5" cy="5" r="1"/>\n</svg>\n'
)


class TestAdoptSvgNew(TempDocsTestCase):
    """ACC-007: a file outside the docs directory becomes a new document; the source stays."""

    def test_creates_the_document_and_returns_the_frontmatter_and_the_stored_path(self) -> None:
        source = self.source_file(PLAIN_BODY)

        result = adopt_svg(str(source))

        self.assertIsInstance(result, AdoptSvgResult)
        assert isinstance(result, AdoptSvgResult)
        stored = Path(result.path)
        self.assertTrue(stored.is_absolute())
        self.assertEqual(
            stored, (self.svg_dir() / result.frontmatter.id[:2] / f"{result.frontmatter.id}-order-flow.svg").resolve()
        )
        self.assertEqual(split(stored.read_text(encoding="utf-8"))[1], PLAIN_BODY)
        self.assertEqual(result.frontmatter.status, "draft")
        self.assertEqual(result.frontmatter.created, result.frontmatter.updated)
        self.assertEqual(source.read_text(encoding="utf-8"), PLAIN_BODY)

    def test_the_title_parameter_and_the_create_svg_cases(self) -> None:
        source = self.source_file(NO_TITLE_BODY)
        result = adopt_svg(str(source), title="A & B")
        assert isinstance(result, AdoptSvgResult)
        self.assertEqual(get_svg(result.frontmatter.id).title, "A & B")
        self.assertEqual(source.read_text(encoding="utf-8"), NO_TITLE_BODY)

        for name, text, title in (
            ("no title", NO_TITLE_BODY, None),
            ("title for a titled file", PLAIN_BODY, "x"),
            ("two blocks", PLAIN_BODY.replace("<title>", f"{_BLOCK}\n{_BLOCK}\n  <title>", 1), None),
        ):
            with self.subTest(case=name):
                before = self.stored_files()
                outcome = adopt_svg(str(self.source_file(text, name="case.svg")), title=title)
                self.assertIsInstance(outcome, ValidateResult)
                self.assertEqual(self.stored_files(), before)

    def test_a_structurizr_export_without_a_root_title(self) -> None:
        source = CORPUS / "structurizr-plantuml" / "structurizr-Context.svg"
        before = source.read_bytes()

        result = adopt_svg(str(source), title="System context")

        assert isinstance(result, AdoptSvgResult)
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual(list_svg().results[0].title, "System context")

    def test_a_file_that_fails_validation_changes_nothing(self) -> None:
        source = self.source_file(PLAIN_BODY.replace("<rect", "<script/>\n  <rect", 1))

        result = adopt_svg(str(source))

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(self.docs_root.joinpath("svg").exists())


class TestAdoptSvgAcc001Cases(TempDocsTestCase):
    """Task 250.130 (G2): the ACC-001 cases ``create_svg`` is pinned on, through ``adopt_svg`` (ACC-007)."""

    def test_the_stored_file_has_the_canonical_block_first_and_the_body_unchanged(self) -> None:
        result = adopt_svg(str(self.source_file(PLAIN_BODY)))

        assert isinstance(result, AdoptSvgResult)
        text = Path(result.path).read_text(encoding="utf-8")
        self.assertTrue(text.startswith(f'{SVG_OPEN}\n<metadata id="specmgr"><![CDATA[\n---\n'), text[:200])
        self.assertEqual(split(text)[1], PLAIN_BODY)
        self.assertEqual(result.frontmatter.version, "1.0.0")
        self.assertIsNone(result.frontmatter.classification)

    def test_a_block_in_the_file_is_discarded_and_gets_a_fresh_block_and_a_new_id(self) -> None:
        stale = document(PLAIN_BODY).replace(SAMPLE_ID, _OTHER_ID)
        invalid_yaml = PLAIN_BODY.replace(
            "<title>", '<metadata id="specmgr"><![CDATA[not: [valid yaml]]></metadata>\n  <title>', 1
        )
        for name, text in (("another document's block", stale), ("invalid yaml", invalid_yaml)):
            with self.subTest(case=name):
                source = self.source_file(text, name="with-block.svg")

                result = adopt_svg(str(source))

                self.assertIsInstance(result, AdoptSvgResult, result)
                assert isinstance(result, AdoptSvgResult)
                self.assertNotEqual(result.frontmatter.id, _OTHER_ID)
                self.assertNotEqual(result.frontmatter.id, SAMPLE_ID)
                self.assertEqual(result.frontmatter.status, "draft")
                self.assertEqual(get_svg(result.frontmatter.id).frontmatter, result.frontmatter)
                # the source keeps its old block: adopt_svg copies, it never changes the file it reads
                self.assertEqual(source.read_text(encoding="utf-8"), text)

    def test_content_failures_write_nothing(self) -> None:
        cases = (
            ("g with the id", PLAIN_BODY.replace("<rect", '<g id="specmgr"/>\n  <rect', 1), None, 'id="specmgr"'),
            ("empty root title", PLAIN_BODY.replace("<title>Order flow</title>", "<title>  </title>"), None, "empty"),
            # an XML-illegal character (U+0001) inside the file: not well-formed XML 1.0
            ("xml-illegal character", PLAIN_BODY.replace("Order flow", "Order\x01flow"), None, "line 2"),
        )
        for name, text, title, needle in cases:
            with self.subTest(case=name):
                source = self.source_file(text, name="case.svg")

                outcome = adopt_svg(str(source), title=title)

                self.assertIsInstance(outcome, ValidateResult)
                assert isinstance(outcome, ValidateResult)
                self.assertFalse(outcome.valid)
                self.assertIn(needle, outcome.errors[0].message)
                self.assertFalse(self.docs_root.joinpath("svg").exists())
                self.assertEqual(source.read_text(encoding="utf-8"), text)


class TestAdoptSvgCallerUsage(TempDocsTestCase):
    """ACC-007/ACC-011/ACC-015: caller-usage errors raise before any file access; a missing path is FileNotFoundError."""

    def assert_rejected_before_file_access(self, **kwargs: object) -> None:
        # ``path`` names no file: a call that reached the read would raise ``FileNotFoundError``, not ``ValueError``.
        with self.assertRaises(ValueError):
            adopt_svg(**kwargs)  # type: ignore[arg-type]
        self.assertEqual(list(self.docs_root.iterdir()), [])

    def test_a_path_without_the_svg_suffix(self) -> None:
        for path in ("diagram.png", "diagram.svg.bak", "diagram", "diagram.SVG"):
            with self.subTest(path=path):
                self.assert_rejected_before_file_access(path=str(self.parent / path))

    def test_language_id_and_title_usage(self) -> None:
        path = str(self.parent / "x.svg")
        self.assert_rejected_before_file_access(path=path, language="zz")
        self.assert_rejected_before_file_access(path=path, language="DE")
        self.assert_rejected_before_file_access(path=path, language="de")
        self.assert_rejected_before_file_access(path=path, id="not-a-uuid")
        self.assert_rejected_before_file_access(path=path, id="../../etc")
        self.assert_rejected_before_file_access(path=path, title="a]]>b")
        self.assert_rejected_before_file_access(path=path, title="a\x01b")

    def test_a_missing_path_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            adopt_svg(str(self.parent / "missing.svg"))


class TestAdoptSvgAgain(TempDocsTestCase):
    """ACC-008: importing a file again for an existing document's ``id``."""

    def create(self, body: str = PLAIN_BODY) -> SvgFrontmatter:
        result = create_svg(body)
        assert isinstance(result, SvgFrontmatter), result
        return result

    def test_a_healthy_document_keeps_its_frontmatter_id_path_and_file_name(self) -> None:
        created = self.create()
        [stored] = self.stored_files()

        with mock.patch.object(adopt_svg_module, "now_timestamp", return_value="2099-01-02T03:04:05.678+01:00"):
            result = adopt_svg(str(self.source_file(_REGENERATED_BODY)), id=created.id)

        assert isinstance(result, AdoptSvgResult)
        self.assertEqual(self.stored_files(), [stored])
        self.assertEqual(Path(result.path), stored.resolve())
        self.assertEqual(result.frontmatter, created.model_copy(update={"updated": "2099-01-02T03:04:05.678+01:00"}))
        body = split(stored.read_text(encoding="utf-8"))[1]
        self.assertEqual(body, _REGENERATED_BODY.replace(SVG_OPEN, f"{SVG_OPEN}\n<title>Order flow</title>"))

    def test_a_passed_title_is_used_instead_of_the_stored_one(self) -> None:
        created = self.create()

        adopt_svg(str(self.source_file(_REGENERATED_BODY)), id=created.id, title="New title")

        self.assertEqual(get_svg(created.id).title, "New title")
        self.assertTrue(self.stored_files()[0].name.endswith("-order-flow.svg"))

    def test_a_stored_file_whose_block_was_removed_gets_a_fresh_block_with_the_same_id(self) -> None:
        created = self.create()
        [stored] = self.stored_files()
        stored.write_text(PLAIN_BODY, encoding="utf-8")  # an optimizer removed the block
        self.assertIsInstance(get_svg(created.id), ParseFailureResult)

        result = adopt_svg(str(stored), id=created.id)

        assert isinstance(result, AdoptSvgResult)
        self.assertEqual(result.frontmatter.id, created.id)
        self.assertEqual(result.frontmatter.status, "draft")
        self.assertEqual(self.stored_files(), [stored])
        self.assertEqual(split(stored.read_text(encoding="utf-8"))[1], PLAIN_BODY)
        self.assertIsInstance(get_svg(created.id), SvgDocument)

    def _set_stored_version(self, stored: Path, version: str) -> bytes:
        text = stored.read_text(encoding="utf-8")
        changed = text.replace("version: 1.0.0", f"version: {version}", 1)
        assert changed != text
        stored.write_text(changed, encoding="utf-8")
        result = stored.read_bytes()
        return result

    def test_a_stored_block_with_a_newer_version_is_refused_and_left_unchanged(self) -> None:
        """feat-326 ACC-012: a block written with a newer schema version may come from a newer SpecMgr.

        ``warm`` (Phase 190, G4): the failure is already in the read cache (a ``get_svg`` before ``adopt_svg``), whose
        reconstructed failure has no exception chain; the newer case is still recognised."""
        for language, version, warm in itertools.product(("en", "de"), ("1.4.0", "2.0.0"), (False, True)):
            with self.subTest(language=language, version=version, warm=warm):
                created = self.create()
                if language != "en":
                    variant = create_svg(PLAIN_BODY, id=created.id, language=language)
                    assert isinstance(variant, SvgFrontmatter), variant
                [stored] = [path for path in self.stored_files(language) if created.id in path.name]
                before = self._set_stored_version(stored, version)
                if warm:
                    cached = get_svg(created.id, language=language)
                    assert isinstance(cached, ParseFailureResult), cached
                    self.assertIn("written with a newer schema version", cached.error)

                result = adopt_svg(str(self.source_file(_REGENERATED_BODY)), id=created.id, language=language)

                assert isinstance(result, ValidateResult), result
                self.assertFalse(result.valid)
                self.assertIn("written with a newer schema version", result.errors[0].message)
                self.assertIn(f"Found '{version}'", result.errors[0].message)
                self.assertLessEqual(len(result.errors[0].message), 320)
                self.assertEqual(stored.read_bytes(), before)
                stored.unlink()

    def test_a_stored_block_with_an_unlisted_version_still_gets_a_fresh_block(self) -> None:
        """feat-326: only the newer case is refused; a history-signature block is imported again as before."""
        created = self.create()
        [stored] = self.stored_files()
        self._set_stored_version(stored, "1.0.1")

        result = adopt_svg(str(stored), id=created.id)

        assert isinstance(result, AdoptSvgResult), result
        self.assertEqual(result.frontmatter.version, "1.0.0")
        self.assertIsInstance(get_svg(created.id), SvgDocument)

    def test_a_block_less_stored_file_without_a_title_takes_the_title_parameter(self) -> None:
        created = self.create()
        [stored] = self.stored_files()
        stored.write_text(NO_TITLE_BODY.replace("<rect", "<title></title><rect", 1), encoding="utf-8")

        refused = adopt_svg(str(self.source_file(NO_TITLE_BODY)), id=created.id)
        self.assertIsInstance(refused, ValidateResult)
        result = adopt_svg(str(self.source_file(NO_TITLE_BODY)), id=created.id, title="Recovered")

        self.assertIsInstance(result, AdoptSvgResult)
        self.assertEqual(get_svg(created.id).title, "Recovered")

    def test_a_broken_stored_file_carries_its_title_over_when_it_still_gives_one(self) -> None:
        created = self.create()
        [stored] = self.stored_files()
        stored.write_text(PLAIN_BODY, encoding="utf-8")

        result = adopt_svg(str(self.source_file(_REGENERATED_BODY)), id=created.id)

        self.assertIsInstance(result, AdoptSvgResult)
        self.assertEqual(get_svg(created.id).title, "Order flow")

    def test_a_not_well_formed_stored_file_and_a_file_without_title_name_the_title_parameter(self) -> None:
        created = self.create()
        [stored] = self.stored_files()
        stored.write_text(document(PLAIN_BODY)[:-30], encoding="utf-8")
        before = stored.read_bytes()

        result = adopt_svg(str(self.source_file(_REGENERATED_BODY)), id=created.id)

        self.assertIsInstance(result, ValidateResult)
        assert isinstance(result, ValidateResult)
        self.assertIn("`title` parameter", result.errors[0].message)
        self.assertEqual(stored.read_bytes(), before)

    def test_a_block_in_the_incoming_file_is_discarded(self) -> None:
        created = self.create()
        incoming = document(_REGENERATED_BODY.replace("<rect", "<title>T</title><rect", 1)).replace(
            "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c", _OTHER_ID
        )

        result = adopt_svg(str(self.source_file(incoming)), id=created.id)

        assert isinstance(result, AdoptSvgResult)
        self.assertEqual(result.frontmatter.id, created.id)
        self.assertEqual(result.frontmatter.created, created.created)
        self.assertNotIn(_OTHER_ID, self.stored_files()[0].read_text(encoding="utf-8"))

    def test_an_en_id_that_names_no_document_is_not_found(self) -> None:
        with self.assertRaises(SvgNotFoundError):
            adopt_svg(str(self.source_file(PLAIN_BODY)), id=_OTHER_ID)
        self.assertFalse(self.svg_dir().exists())

    def test_de_creates_the_variant_and_then_imports_it_again(self) -> None:
        created = self.create()
        en_before = self.stored_files()[0].read_bytes()

        first = adopt_svg(
            str(self.source_file(PLAIN_BODY.replace("Order flow", "Ablauf"))), id=created.id, language="de"
        )
        assert isinstance(first, AdoptSvgResult)
        [variant] = self.stored_files("de")
        self.assertEqual(variant.name, self.stored_files()[0].name)
        self.assertEqual(Path(first.path), variant.resolve())

        second = adopt_svg(str(self.source_file(_REGENERATED_BODY)), id=created.id, language="de")
        assert isinstance(second, AdoptSvgResult)
        self.assertEqual(self.stored_files("de"), [variant])
        self.assertEqual(second.frontmatter.created, first.frontmatter.created)
        self.assertEqual(get_svg(created.id, language="de").title, "Ablauf")
        self.assertEqual(self.stored_files()[0].read_bytes(), en_before)

    def test_de_without_an_en_source_is_not_found(self) -> None:
        with self.assertRaises(SvgNotFoundError):
            adopt_svg(str(self.source_file(PLAIN_BODY)), id=_OTHER_ID, language="de")

    def test_an_undecodable_stored_file_gives_no_title(self) -> None:
        # Task 250.130 (G7): a stored file that is not valid UTF-8 is unreadable like any other one; no title
        # is carried over (the decode error used to escape from _readable_title).
        created = self.create()
        [stored] = self.stored_files()
        readable = stored.read_bytes()
        stored.write_bytes(readable.replace(b"Order flow", b"Order \xff flow", 1))

        self.assertIsNone(adopt_svg_module._readable_title(stored))  # pylint: disable=protected-access

        stored.write_bytes(readable)
        self.assertEqual(adopt_svg_module._readable_title(stored), "Order flow")  # pylint: disable=protected-access
        self.assertEqual(get_svg(created.id).title, "Order flow")

    def test_a_stored_file_replaced_by_an_undecodable_one_after_the_lookup_needs_the_title(self) -> None:
        # The lookup reports the stored file as broken (no block); the file is then replaced by one that is
        # not UTF-8 before its title is read: the call needs the title parameter instead of raising.
        created = self.create()
        [stored] = self.stored_files()
        block_less = split(stored.read_text(encoding="utf-8"))[1]
        stored.write_text(block_less, encoding="utf-8")
        real_readable_title = adopt_svg_module._readable_title  # pylint: disable=protected-access

        def _replace_then_read(path: Path) -> str | None:
            path.write_bytes(block_less.encode("utf-8").replace(b"Order flow", b"Order \xff flow", 1))
            return real_readable_title(path)

        with mock.patch.object(adopt_svg_module, "_readable_title", _replace_then_read):
            result = adopt_svg(str(self.source_file(NO_TITLE_BODY)), id=created.id)

        self.assertIsInstance(result, ValidateResult)
        assert isinstance(result, ValidateResult)
        self.assertIn("`title` parameter", result.errors[0].message)

    def test_a_new_variant_without_a_title_is_a_content_failure(self) -> None:
        created = self.create()

        result = adopt_svg(str(self.source_file(NO_TITLE_BODY)), id=created.id, language="de")

        self.assertIsInstance(result, ValidateResult)
        self.assertEqual(self.stored_files("de"), [])

    def test_a_corpus_export_regenerated_for_its_document(self) -> None:
        context = read_fixture(CORPUS / "structurizr-plantuml" / "structurizr-Context.svg")
        key = read_fixture(CORPUS / "structurizr-plantuml" / "structurizr-Context-key.svg")
        first = adopt_svg(str(self.source_file(context, name="context.svg")), title="Context")
        assert isinstance(first, AdoptSvgResult)

        second = adopt_svg(str(self.source_file(key, name="context.svg")), id=first.frontmatter.id)

        assert isinstance(second, AdoptSvgResult)
        self.assertEqual(second.path, first.path)
        self.assertEqual(get_svg(first.frontmatter.id).title, "Context")


if __name__ == "__main__":
    unittest.main()
