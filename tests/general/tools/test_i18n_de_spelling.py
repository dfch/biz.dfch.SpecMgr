# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""German "ss" spelling of the heading table (feat-349 REQ-003, ACC-003).

``de.json`` spells the ``sop`` heading ``Safety and Precautions`` with "ss" (``Sicherheit und Vorsichtsmassnahmen``),
never with the sharp s, and the heading lookup is an exact match, so:

- a German ``sop`` variant with the "ss" heading parses, and its ``safety_and_precautions`` section equals the EN
  document's (model level, ``parse_sop_body(..., language="de")``);
- the same variant with the heading spelled with ``ß`` is not mapped: ``parse_sop_body`` raises an error that names
  the ``ß`` heading, and ``get_sop(id, language="de")`` returns a ``ParseFailureResult`` whose error names it (the
  wording is not pinned at either level).

The "ss" heading is selected from ``de.json`` by its canonical value, never hard-coded; the ``ß`` spelling is derived
from it. ``## Safety and Precautions`` is optional in an SOP, so the precondition is that an unknown heading in its
position fails while the canonical English heading parses: the ``ß`` heading cannot pass (or fail) for the wrong
reason.
"""

from __future__ import annotations

from typing import Any

from biz.dfch.specmgr.general.models import ParseFailureResult
from biz.dfch.specmgr.general.models.heading_table import load_heading_table
from biz.dfch.specmgr.sop.models.v1 import parse_sop_body

from .test_i18n_all_domains import SPECS_BY_NAME, _TempDocsMixin, heading_for
from .test_i18n_fr_typography import _heading_lines, _rename_heading, _rewrite_body

_DE = "de"
_CANONICAL = "Safety and Precautions"
_SHARP_S = "\u00df"


def _ss_heading() -> str:
    """The ``de.json`` key of ``Safety and Precautions`` (the "ss" spelling)."""
    result = heading_for(_DE, _CANONICAL)
    return result


def _sharp_s_heading() -> str:
    """The same heading spelled with the sharp s, derived from the table key."""
    result = _ss_heading().replace("ss", _SHARP_S)
    return result


def _parses(body: str) -> bool:
    """Whether ``body`` parses as a German ``sop`` body (a parse error is ``False``, never raised)."""
    result = True
    try:
        parse_sop_body(body, language=_DE)
    except (AssertionError, ValueError):
        result = False
    return result


class TestTheGermanHeadingUsesSs(_TempDocsMixin):
    """REQ-003: the "ss" heading parses, the ``ß`` heading does not."""

    language = _DE

    def setUp(self) -> None:
        super().setUp()
        self.spec = SPECS_BY_NAME["sop"]

    def test_the_spellings_are_derived_from_the_table(self):
        key = _ss_heading()
        spelling = _sharp_s_heading()
        table = load_heading_table(_DE)

        self.assertEqual(key.count("ss"), 1, key)
        self.assertNotIn(_SHARP_S, key)
        self.assertNotEqual(spelling, key)
        self.assertIn(_SHARP_S, spelling)
        self.assertNotIn(spelling, table)
        self.assertNotIn(spelling, set(table.values()))

    def test_an_unknown_heading_in_that_position_breaks_the_parse(self):
        """The precondition: the section is optional, but an unknown H2 in its position is rejected, while the
        canonical English heading there parses."""
        body = self.spec.variant_body(_DE)
        key = _ss_heading()
        self.assertEqual(len(_heading_lines(body, key)), 1)

        self.assertTrue(_parses(_rename_heading(body, key, _CANONICAL)))
        self.assertFalse(_parses(_rename_heading(body, key, f"{key} (unknown)")))

    def test_the_variant_with_the_ss_heading_parses_to_the_en_section(self):
        body = self.spec.variant_body(_DE)
        self.assertEqual(len(_heading_lines(body, _ss_heading())), 1)

        variant = parse_sop_body(body, language=_DE)
        english = parse_sop_body(self.spec.en_body())

        self.assertIsNotNone(variant.safety_and_precautions)
        self.assertEqual(variant.safety_and_precautions, english.safety_and_precautions)

    def test_the_variant_with_the_sharp_s_heading_does_not_parse(self):
        body = _rename_heading(self.spec.variant_body(_DE), _ss_heading(), _sharp_s_heading())
        self.assertFalse(_parses(body))

        # The unmapped heading is the cause: the error's excerpt of the remaining text names it (wording not pinned).
        with self.assertRaises((AssertionError, ValueError)) as context:
            parse_sop_body(body, language=_DE)
        self.assertIn(_sharp_s_heading(), str(context.exception))

    def test_get_sop_returns_a_parse_failure_for_the_sharp_s_heading(self):
        self.spec.reset_cache()
        doc_id, _en_file, de_file = self.seed(self.spec)
        get_sop = self.spec.fn("get")
        control: Any = get_sop(doc_id, language=_DE)
        self.assertNotIsInstance(control, ParseFailureResult)  # the control, created through create_sop, parses
        self.assertIsNotNone(control.body.safety_and_precautions)

        # create_sop rejects the sharp-s body, so the seeded file is overwritten on disk; DocCache re-validates the
        # content hash, so no stale entry is returned.
        _rewrite_body(de_file, lambda body: _rename_heading(body, _ss_heading(), _sharp_s_heading()))
        result = get_sop(doc_id, language=_DE)

        self.assertIsInstance(result, ParseFailureResult)
        # The unmapped heading is the cause: the error's excerpt of the remaining text names it (wording not pinned).
        self.assertIn(_sharp_s_heading(), result.error)
