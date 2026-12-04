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
