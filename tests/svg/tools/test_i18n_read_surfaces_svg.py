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

"""Language variants, ``list_languages``, translation drift and the read surfaces of ``svg`` (feat-275-svg Phase 180).

- ACC-015 (REQ-019), the variant, ``list_languages`` and drift parts: a ``de`` variant created with the EN
  source's ``id`` lives at ``docs/svg/de/<id[:2]>/<same file name>`` and ``list_languages`` lists it (a
  block-less variant flagged ``parseable=False``); ``check_translation_drift(type="svg")`` reports
  staleness from the two frontmatters, an ``unparseable`` finding for a side that fails to parse, and
  never a ``missing``, ``extra`` or ``reordered`` finding (the result model is unchanged, and the tool
  description and ``specmgr://svg/rules`` say that structure is not compared); ``get_svg`` and
  ``list_svg`` reject ``language="zz"`` before any file access (``create_svg`` and ``adopt_svg``: their
  own tests).
- ACC-017 (REQ-011): for a healthy and for a block-less ``svg`` file, a call of each read surface --
  ``get_svg``, ``list_svg``, ``parse_svg``, ``validate``, ``list_languages``, ``check_translation_drift``,
  ``list_references``, ``find_related``, ``find_similar_text``, ``get_reference_diagram(_all)`` and
  ``specmgr lint`` -- leaves every file under the docs directory byte-unchanged and in place.

``svg`` is excluded from ``tests/general/tools/test_i18n_all_domains.py`` by design (Phase 130: an image
has no heading skeleton), so its i18n behaviour is covered here.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
from collections.abc import Callable
from pathlib import Path
from typing import Any
import unittest
from unittest import mock

from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.general.models import ParseFailureResult, ValidateResult
from biz.dfch.specmgr.general.models.translation_drift import TranslationDriftResult
from biz.dfch.specmgr.general.tools import _language_variants
from biz.dfch.specmgr.general.tools.check_translation_drift import check_translation_drift
from biz.dfch.specmgr.general.tools.find_related import find_related
from biz.dfch.specmgr.general.tools.find_similar_text import find_similar_text
from biz.dfch.specmgr.general.tools.get_reference_diagram import get_reference_diagram
from biz.dfch.specmgr.general.tools.get_reference_diagram_all import get_reference_diagram_all
from biz.dfch.specmgr.general.tools.list_languages import list_languages
from biz.dfch.specmgr.general.tools.list_references import list_references
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.svg.models.v1 import SvgDocument, SvgFrontmatter
from biz.dfch.specmgr.svg.resources.svg_rules import svg_rules
from biz.dfch.specmgr.svg.tools._cache import reset_svg_cache
from biz.dfch.specmgr.svg.tools.create_svg import create_svg
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.svg.tools.list_svg import list_svg
from biz.dfch.specmgr.svg.tools.parse_svg import parse_svg as parse_svg_tool

from ...general.tools._similarity_helpers import SimilarityTestCase
from ..models.v1._fixtures import PLAIN_BODY, SAMPLE_ID, SVG_OPEN, document, frontmatter_text
from ._helpers import TempDocsTestCase, snapshot

_SVG = "svg"

#: The modules, not the functions the package re-exports under the same names.
get_svg_module = importlib.import_module("biz.dfch.specmgr.svg.tools.get_svg")
list_svg_module = importlib.import_module("biz.dfch.specmgr.svg.tools.list_svg")

#: The structural finding kinds an image never produces (REQ-019).
_HEADING_KINDS = frozenset({"missing", "extra", "reordered"})

#: The fields of the unchanged ``TranslationDriftResult`` (REQ-019: the result model is unchanged).
_DRIFT_RESULT_FIELDS = frozenset(
    {
        "type",
        "id",
        "source_language",
        "language",
        "source_path",
        "variant_path",
        "in_sync",
        "structural",
        "stale",
        "source_updated",
        "variant_updated",
        "source_ahead_by_seconds",
        "staleness_error",
    }
)

_OLDER = "'2026-11-28T07:00:00.000+01:00'"
_NEWER = "'2026-11-29T07:00:00.000+01:00'"

#: A translated body with a structure the EN source does not have (two extra groups, another order).
_RESTRUCTURED_BODY = (
    f"{SVG_OPEN}\n"
    '  <g id="extra"><rect x="0" y="0" width="1" height="1"/></g>\n'
    "  <desc>Wie eine Bestellung durch den Shop geht.</desc>\n"
    "  <title>Bestellablauf</title>\n"
    '  <g id="more"><text x="1" y="9">Beschriftung</text></g>\n'
    "</svg>\n"
)


def _stored(body: str, updated: str) -> str:
    """The text of a stored file with ``body`` and an ``updated`` value (``created`` stays the sample's)."""
    result = document(body, frontmatter_text(updated=updated))
    return result


class TestSvgLanguageVariants(TempDocsTestCase):
    """The variant location and ``list_languages`` (ACC-015)."""

    #: The variant language (the ``...Fr`` subclasses at the end of the module rerun the class in ``fr``, feat-298).
    language = "de"

    def test_a_variant_lives_under_the_en_file_name_and_is_listed(self) -> None:
        source = create_svg(PLAIN_BODY)
        assert isinstance(source, SvgFrontmatter), source
        variant = create_svg(PLAIN_BODY.replace("Order flow", "Bestellablauf"), id=source.id, language=self.language)
        assert isinstance(variant, SvgFrontmatter), variant

        en_path = self.stored_files("en")[0]
        variant_path = self.stored_files(self.language)[0]
        self.assertEqual(variant_path, self.svg_dir(self.language) / source.id[:2] / en_path.name)
        self.assertEqual(variant_path.name, f"{source.id}-order-flow.svg")

        result = list_languages(type=_SVG, id=source.id)

        self.assertEqual(result.languages, ["en", self.language])
        self.assertEqual(
            [entry.path for entry in result.entries], [str(en_path.resolve()), str(variant_path.resolve())]
        )
        self.assertTrue(all(entry.parseable and entry.error is None for entry in result.entries))

    def test_a_block_less_variant_is_listed_as_unparseable_with_the_list_svg_error(self) -> None:
        self.place(document(), SAMPLE_ID)
        broken = self.place(PLAIN_BODY, SAMPLE_ID, language=self.language)

        result = list_languages(type=_SVG, id=SAMPLE_ID)

        self.assertEqual(result.languages, ["en", self.language])
        variant_entry = result.entries[1]
        self.assertFalse(variant_entry.parseable)
        self.assertEqual(variant_entry.path, str(broken.resolve()))
        failed_row = list_svg(language=self.language).results[0]
        self.assertEqual(variant_entry.error, failed_row.error)
        self.assertIn("adopt_svg", variant_entry.error)

    def test_a_variant_without_an_en_source_lists_no_en(self) -> None:
        self.place(document(), SAMPLE_ID, language=self.language)

        result = list_languages(type=_SVG, id=SAMPLE_ID)

        self.assertEqual(result.languages, [self.language])

    def test_a_markdown_or_other_file_next_to_the_variant_does_not_count(self) -> None:
        self.place(document(), SAMPLE_ID)
        stray = self.svg_dir(self.language) / SAMPLE_ID[:2] / f"{SAMPLE_ID}-order-flow.md"
        stray.parent.mkdir(parents=True)
        stray.write_text("# not an svg\n", encoding="utf-8")

        result = list_languages(type=_SVG, id=SAMPLE_ID)

        self.assertEqual(result.languages, ["en"])


class TestSvgLanguageVariantsOnce(TempDocsTestCase):
    """The language-independent ``list_languages``/``get_svg``/``list_svg`` checks (run once, not per variant
    language)."""

    def test_an_id_in_no_language_raises_the_svg_not_found_error(self) -> None:
        with self.assertRaises(LookupError) as ctx:
            list_languages(type=_SVG, id=SAMPLE_ID)

        self.assertIn("exists in any language", str(ctx.exception))

    def test_the_language_variants_adapter_carries_the_svg_suffix(self) -> None:
        self.assertEqual(_language_variants._ADAPTERS[_SVG].suffix, ".svg")

    def test_get_and_list_reject_an_unknown_language_before_any_file_access(self) -> None:
        for name, call, module, accessor in (
            ("get_svg", lambda: get_svg(SAMPLE_ID, language="zz"), get_svg_module, "svg_base_dir"),
            ("list_svg", lambda: list_svg(language="zz"), list_svg_module, "iter_svg_paths"),
        ):
            with self.subTest(tool=name):
                with mock.patch.object(module, accessor, side_effect=AssertionError("file access")):
                    with self.assertRaises(ValueError) as ctx:
                        call()
                self.assertIn("zz", str(ctx.exception))
        self.assertFalse((self.docs_root / _SVG).exists())


class TestSvgTranslationDrift(TempDocsTestCase):
    """``check_translation_drift(type="svg")``: staleness and ``unparseable`` only (ACC-015, REQ-019)."""

    #: The variant language (the ``...Fr`` subclasses at the end of the module rerun the class in ``fr``, feat-298).
    language = "de"

    def drift(self) -> TranslationDriftResult:
        result = check_translation_drift(type=_SVG, id=SAMPLE_ID, language=self.language)
        return result

    def test_a_newer_en_source_makes_the_variant_stale(self) -> None:
        self.place(_stored(PLAIN_BODY, _NEWER), SAMPLE_ID)
        self.place(
            _stored(PLAIN_BODY.replace("Order flow", "Bestellablauf"), _OLDER), SAMPLE_ID, language=self.language
        )

        result = self.drift()

        self.assertTrue(result.stale)
        self.assertEqual(result.source_ahead_by_seconds, 86400.0)
        self.assertEqual(result.structural, [])
        self.assertIsNone(result.staleness_error)
        self.assertFalse(result.in_sync)

    def test_equal_timestamps_are_in_sync(self) -> None:
        self.place(_stored(PLAIN_BODY, _OLDER), SAMPLE_ID)
        self.place(
            _stored(PLAIN_BODY.replace("Order flow", "Bestellablauf"), _OLDER), SAMPLE_ID, language=self.language
        )

        result = self.drift()

        self.assertFalse(result.stale)
        self.assertTrue(result.in_sync)

    def test_a_different_structure_is_never_a_heading_finding(self) -> None:
        self.place(_stored(PLAIN_BODY, _OLDER), SAMPLE_ID)
        self.place(_stored(_RESTRUCTURED_BODY, _NEWER), SAMPLE_ID, language=self.language)

        result = self.drift()

        self.assertEqual(result.structural, [])
        self.assertFalse(result.stale)
        self.assertTrue(result.in_sync)

    def test_a_block_less_variant_is_an_unparseable_finding_and_staleness_cannot_be_determined(self) -> None:
        self.place(_stored(PLAIN_BODY, _NEWER), SAMPLE_ID)
        broken = self.place(PLAIN_BODY, SAMPLE_ID, language=self.language)

        result = self.drift()

        self.assertEqual([finding.kind for finding in result.structural], ["unparseable"])
        finding = result.structural[0]
        self.assertEqual(finding.language, self.language)
        self.assertEqual(finding.error, list_svg(language=self.language).results[0].error)
        self.assertIn(str(broken.resolve()), finding.message)
        self.assertFalse(result.stale)
        self.assertIsNotNone(result.staleness_error)
        self.assertFalse(result.in_sync)

    def test_a_side_that_fails_after_its_block_still_reports_staleness(self) -> None:
        # the block is readable, the root title is missing: the file fails to parse, the timestamp is read
        self.place(_stored(PLAIN_BODY, _NEWER), SAMPLE_ID)
        self.place(
            _stored(PLAIN_BODY.replace("  <title>Order flow</title>\n", ""), _OLDER), SAMPLE_ID, language=self.language
        )

        result = self.drift()

        self.assertEqual([finding.kind for finding in result.structural], ["unparseable"])
        self.assertTrue(result.stale)
        self.assertIsNone(result.staleness_error)

    def test_both_sides_unparseable_are_two_findings_and_never_a_heading_finding(self) -> None:
        self.place("<svg", SAMPLE_ID)
        self.place(PLAIN_BODY, SAMPLE_ID, language=self.language)

        result = self.drift()

        self.assertEqual(
            [(f.kind, f.language) for f in result.structural], [("unparseable", "en"), ("unparseable", self.language)]
        )
        self.assertFalse({finding.kind for finding in result.structural} & _HEADING_KINDS)

    def test_a_missing_variant_raises_the_not_found_error(self) -> None:
        self.place(document(), SAMPLE_ID)

        with self.assertRaises(LookupError) as ctx:
            self.drift()

        self.assertIn(f"variant document ({self.language!r})", str(ctx.exception))


class TestSvgTranslationDriftOnce(unittest.TestCase):
    """The language-independent ``check_translation_drift`` checks of ``svg`` (run once, not per variant language)."""

    def test_the_result_model_is_unchanged(self) -> None:
        self.assertEqual(set(TranslationDriftResult.model_fields), _DRIFT_RESULT_FIELDS)

    def test_the_description_and_the_rulebook_say_structure_is_not_compared(self) -> None:
        from biz.dfch.specmgr.server import mcp

        tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
        description = " ".join(tools["check_translation_drift"].description.split())
        rules = " ".join(svg_rules().split())

        self.assertIn("For `svg` (an image) structure is not compared", description)
        self.assertIn("never `missing`, `extra` or `reordered`", description)
        self.assertIn("The structure of two language variants of an image is not compared", rules)
        self.assertIn("never a `missing`, `extra` or `reordered` finding", rules)
        self.assertIn(_SVG, tools["check_translation_drift"].input_schema["properties"]["type"]["enum"])
        self.assertIn(_SVG, tools["list_languages"].input_schema["properties"]["type"]["enum"])


class TestReadSurfacesLeaveTheFilesAlone(SimilarityTestCase):
    """Every REQ-011 read surface leaves every file under the docs directory byte-unchanged (ACC-017)."""

    #: The variant language (the ``...Fr`` subclasses at the end of the module rerun the class in ``fr``, feat-298).
    language = "de"

    def setUp(self) -> None:
        super().setUp()
        reset_svg_cache()
        self.addCleanup(reset_svg_cache)
        self.install_fake()
        self.req = self.seed_req("Some Doc", f"alpha SVG {SAMPLE_ID}")

    def place(self, text: str, language: str = "en") -> Path:
        """Write ``text`` as the stored file of :data:`SAMPLE_ID` in ``language``."""
        path = self.docs_root / _SVG / language / SAMPLE_ID[:2] / f"{SAMPLE_ID}-order-flow.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = path
        return result

    def lint(self, *args: str) -> Any:
        """Run ``specmgr lint`` from the parent of the docs root."""
        with contextlib.chdir(self.docs_root.parent):
            result = CliRunner().invoke(app, ["lint", *args])
        return result

    def surfaces(self, path: Path) -> dict[str, Callable[[], Any]]:
        """Every REQ-011 read surface, each called once on the ``svg`` document."""
        text = path.read_text(encoding="utf-8")
        result: dict[str, Callable[[], Any]] = {
            "get_svg": lambda: get_svg(SAMPLE_ID),
            "get_svg raw": lambda: get_svg(SAMPLE_ID, raw=True, numbered=True),
            f"get_svg {self.language}": lambda: get_svg(SAMPLE_ID, language=self.language),
            "list_svg": lambda: list_svg(),
            f"list_svg {self.language}": lambda: list_svg(language=self.language),
            "parse_svg": lambda: parse_svg_tool(str(path)),
            "validate full": lambda: validate(type=_SVG, content=text, full=True),
            "validate body": lambda: validate(type=_SVG, content=text),
            "list_languages": lambda: list_languages(type=_SVG, id=SAMPLE_ID),
            "check_translation_drift": lambda: check_translation_drift(type=_SVG, id=SAMPLE_ID, language=self.language),
            "list_references svg": lambda: list_references(type=_SVG, id=SAMPLE_ID),
            "list_references req": lambda: list_references(type="req", id=self.req.id),
            "find_similar_text": lambda: find_similar_text(query="order flow alpha", top_k=100),
            "find_related req": lambda: find_related(type="req", id=self.req.id, top_k=100),
            "find_related svg": lambda: find_related(type=_SVG, id=SAMPLE_ID, top_k=100),
            "get_reference_diagram svg": lambda: get_reference_diagram(type=_SVG, id=SAMPLE_ID, reverse=True),
            "get_reference_diagram req": lambda: get_reference_diagram(type="req", id=self.req.id, depth=2),
            "get_reference_diagram_all": lambda: get_reference_diagram_all(),
            "lint path": lambda: self.lint(str(path)),
            "lint type": lambda: self.lint("--type", _SVG),
            "lint all": lambda: self.lint("--all"),
        }
        return result

    def assert_every_surface_leaves_the_files_alone(self, path: Path) -> list[str]:
        """Call every surface; assert the docs tree is byte-identical after each; return the surfaces that raised."""
        before = snapshot(self.docs_root)
        raised: list[str] = []
        for name, call in self.surfaces(path).items():
            with self.subTest(surface=name):
                try:
                    call()
                except LookupError:  # a block-less document is not found by id on the surfaces that look it up
                    raised.append(name)
                self.assertEqual(snapshot(self.docs_root), before)
        return raised

    def test_a_healthy_svg_document(self) -> None:
        path = self.place(document())
        self.place(document(PLAIN_BODY.replace("Order flow", "Bestellablauf")), language=self.language)

        raised = self.assert_every_surface_leaves_the_files_alone(path)

        self.assertEqual(raised, [])
        self.assertIsInstance(get_svg(SAMPLE_ID), SvgDocument)

    def test_a_block_less_svg_file(self) -> None:
        path = self.place(PLAIN_BODY)
        self.place(PLAIN_BODY.replace("Order flow", "Bestellablauf"), language=self.language)

        raised = self.assert_every_surface_leaves_the_files_alone(path)

        # find_related and list_references look the source up by id, which a block-less file cannot give
        self.assertEqual(raised, ["list_references svg", "find_related svg"])
        self.assertIsInstance(get_svg(SAMPLE_ID), ParseFailureResult)
        self.assertIsInstance(get_reference_diagram(type=_SVG, id=SAMPLE_ID), ParseFailureResult)
        result = validate(type=_SVG, content=PLAIN_BODY, full=True)
        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)


# feat-298 (ACC-002, ACC-003, Task 120.110/120.130): the same cases for a French variant. An image has no heading
# mapping; ``fr`` needs only its shipped heading table to pass the language guard.


class TestSvgLanguageVariantsFr(TestSvgLanguageVariants):
    language = "fr"


class TestSvgTranslationDriftFr(TestSvgTranslationDrift):
    language = "fr"


class TestReadSurfacesLeaveTheFilesAloneFr(TestReadSurfacesLeaveTheFilesAlone):
    language = "fr"
