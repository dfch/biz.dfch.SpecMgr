# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the ``svg`` text set (REQ-017)."""

from __future__ import annotations

import unittest

from biz.dfch.specmgr.svg.models.v1._text import compose_text_set, normalize_text


class TestNormalizeText(unittest.TestCase):
    """Tests for ``normalize_text``."""

    def test_runs_of_whitespace_become_one_space_and_ends_are_trimmed(self) -> None:
        self.assertEqual(normalize_text("  Order\n\t flow \r\n of   goods  "), "Order flow of goods")

    def test_whitespace_only_gives_an_empty_string(self) -> None:
        self.assertEqual(normalize_text(" \n\t "), "")


class TestComposeTextSet(unittest.TestCase):
    """Tests for ``compose_text_set``."""

    def test_title_and_desc_are_on_two_lines(self) -> None:
        result = compose_text_set("Order  flow", " How an order\nmoves. ")

        self.assertEqual(result, "Order flow\nHow an order moves.")

    def test_a_missing_or_empty_desc_gives_the_title_only(self) -> None:
        self.assertEqual(compose_text_set("Order flow", None), "Order flow")
        self.assertEqual(compose_text_set("Order flow", "  \n "), "Order flow")


if __name__ == "__main__":
    unittest.main()
