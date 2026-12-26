# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Dedicated tests for the RSK sentinel document (feat-81-83-validation Phase 3, Task 3.2).

Parses ``_SENTINEL_RSK_TEXT`` via the real ``parse_rsk`` pipeline directly,
independent of ``list_rsk``'s own tests, so a future RSK schema change (a
new mandatory section, a changed ``_TARA_PATTERN``, a renamed heading)
surfaces here first, at the narrowest and fastest possible test, rather than
only indirectly through ``list_rsk``.
"""

from __future__ import annotations

import importlib
import unittest
from pathlib import Path
from unittest.mock import patch

from biz.dfch.specmgr.general.tools._listing import FAILED_TO_PARSE_MARKER
from biz.dfch.specmgr.rsk.models.v1 import LEVEL_VERY_HIGH, RskDocument, RskFrontmatter, parse_rsk
from biz.dfch.specmgr.rsk.tools import _sentinel as _sentinel_module
from biz.dfch.specmgr.rsk.tools._sentinel import _SENTINEL_RSK_DOCUMENT, _SENTINEL_RSK_TEXT, build_failed_rsk_summary

from ...models.md._schema_history_fixtures import injected_history


class TestSentinelRskTextParsesSuccessfully(unittest.TestCase):
    """Tests that `_SENTINEL_RSK_TEXT` parses successfully, on its own."""

    def test_parses_into_an_rsk_document(self) -> None:
        sut = parse_rsk(_SENTINEL_RSK_TEXT)

        self.assertIsInstance(sut, RskDocument)

    def test_module_level_sentinel_document_matches_a_fresh_parse(self) -> None:
        fresh = parse_rsk(_SENTINEL_RSK_TEXT)

        self.assertEqual(fresh.frontmatter.status, _SENTINEL_RSK_DOCUMENT.frontmatter.status)
        self.assertEqual(fresh.body.text, _SENTINEL_RSK_DOCUMENT.body.text)

    def test_is_deliberately_worst_case_severity(self) -> None:
        sut = _SENTINEL_RSK_DOCUMENT

        self.assertEqual(sut.body.initial_assessment.probability.value, 5)
        self.assertEqual(sut.body.initial_assessment.impact.value, 5)
        self.assertEqual(sut.body.initial_assessment.level, LEVEL_VERY_HIGH)
        self.assertEqual(sut.body.residual_assessment.probability.value, 5)
        self.assertEqual(sut.body.residual_assessment.impact.value, 5)
        self.assertEqual(sut.body.residual_assessment.level, LEVEL_VERY_HIGH)

    def test_strategy_is_the_passive_accept_value(self) -> None:
        self.assertEqual(_SENTINEL_RSK_DOCUMENT.body.strategy.value.text, "accept")

    def test_frontmatter_status_is_the_passive_dropped_value(self) -> None:
        self.assertEqual(_SENTINEL_RSK_DOCUMENT.frontmatter.status, "dropped")

    def test_scope_first_entry_is_unknown(self) -> None:
        self.assertEqual(_SENTINEL_RSK_DOCUMENT.body.scope.items[0].text, "unknown")

    def test_version_is_derived_from_the_schema_version(self) -> None:
        # feat-307 Task 180.120: the sentinel carries RskFrontmatter.SCHEMA_VERSION, never a hand-typed value.
        self.assertIn(f"\nversion: {RskFrontmatter.SCHEMA_VERSION}\n", _SENTINEL_RSK_TEXT)
        self.assertEqual(_SENTINEL_RSK_DOCUMENT.frontmatter.version, RskFrontmatter.SCHEMA_VERSION)

    def test_version_is_the_bumped_schema_version(self) -> None:
        # feat-326 Phase 170 (REQ-016): rsk moved to 1.1.0; the sentinel follows without a change of its own.
        self.assertEqual(RskFrontmatter.SCHEMA_VERSION, "1.1.0")
        self.assertIn("\nversion: 1.1.0\n", _SENTINEL_RSK_TEXT)
        self.assertEqual(_SENTINEL_RSK_DOCUMENT.frontmatter.version, "1.1.0")

    def test_version_follows_a_changed_schema_version(self) -> None:
        # A hand-typed version would make the reloaded sentinel fail to parse under a changed SCHEMA_VERSION. The
        # schema history is patched too: the constant must be its newest entry (feat-326 REQ-012).
        changed = "9.0.0"
        try:
            with (
                patch.object(RskFrontmatter, "SCHEMA_VERSION", changed),
                patch.object(RskFrontmatter, "schema_history", injected_history(changed)),
            ):
                reloaded = importlib.reload(_sentinel_module)

                self.assertEqual(reloaded._SENTINEL_RSK_DOCUMENT.frontmatter.version, changed)
        finally:
            importlib.reload(_sentinel_module)


class TestBuildFailedRskSummary(unittest.TestCase):
    """Tests for build_failed_rsk_summary (the sentinel -> RskSummary construction site)."""

    def test_overrides_id_title_status_path_and_error(self) -> None:
        path = Path("/tmp/some-risk.md")
        error = ValueError("boom")

        sut = build_failed_rsk_summary(path, error)

        self.assertIsNone(sut.id)
        self.assertEqual(sut.title, FAILED_TO_PARSE_MARKER)
        self.assertEqual(sut.status, FAILED_TO_PARSE_MARKER)
        self.assertEqual(Path(sut.path), path.resolve())
        self.assertEqual(sut.error, "boom")

    def test_ref_is_the_real_paths_stem(self) -> None:
        path = Path("/tmp/some-risk.md")

        sut = build_failed_rsk_summary(path, ValueError("boom"))

        self.assertEqual(sut.ref, "some-risk")

    def test_risk_specific_fields_are_genuinely_derived_worst_case_severity(self) -> None:
        sut = build_failed_rsk_summary(Path("/tmp/some-risk.md"), ValueError("boom"))

        self.assertEqual(sut.initial_level, LEVEL_VERY_HIGH)
        self.assertEqual(sut.residual_level, LEVEL_VERY_HIGH)
        self.assertEqual(sut.residual_probability, 5)
        self.assertEqual(sut.residual_impact, 5)
        self.assertEqual(sut.residual_product, 25)
        self.assertEqual(sut.strategy, "accept")
        self.assertEqual(sut.scope, "unknown")


if __name__ == "__main__":
    unittest.main()
