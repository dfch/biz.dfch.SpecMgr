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

"""The ``svg`` tools use the registry-aware id and language checks (feat-275-svg Task 130.125).

Since ``svg`` is in the domain registry, ``svg.tools._content`` delegates to ``validate_id("svg", ...)`` and
``guard_language("svg", ...)`` (which resolves the heading table of a non-default language of a language-aware
domain), instead of the type-free primitives and the explicit ``resolve_heading_table`` of Phase 120. The
messages are unchanged: the Phase 120 tool tests (ACC-015's ``language="zz"`` rejections included) still pass
as they are; this module pins the delegation and that ``guard_language`` accepts ``svg``.
"""

from __future__ import annotations

import inspect
import unittest
from unittest import mock

from biz.dfch.specmgr.general.tools import _language_guard, _path_safety
from biz.dfch.specmgr.general.tools._language_guard import guard_language
from biz.dfch.specmgr.svg.tools import _content

from ..models.v1._fixtures import SAMPLE_ID


class TestRegistryAwareChecks(unittest.TestCase):
    """``check_id``/``check_language`` delegate to ``validate_id``/``guard_language`` with ``type="svg"``."""

    def test_check_id_delegates_to_validate_id(self) -> None:
        with mock.patch.object(_content, "validate_id", wraps=_path_safety.validate_id) as spy:
            _content.check_id(SAMPLE_ID)

        spy.assert_called_once_with("svg", SAMPLE_ID)

    def test_check_language_delegates_to_guard_language(self) -> None:
        with mock.patch.object(_language_guard, "guard_language", wraps=guard_language) as spy:
            _content.check_language("de")

        spy.assert_called_once_with("svg", "de")

    def test_guard_language_accepts_svg_and_resolves_the_heading_table(self) -> None:
        guard_language("svg", "en")
        guard_language("svg", "de")
        with self.assertRaises(ValueError) as ctx:
            guard_language("svg", "zz")
        self.assertIn("no heading-mapping table", str(ctx.exception))
        with self.assertRaises(ValueError):
            guard_language("svg", "../x")

    def test_the_type_free_primitives_and_the_explicit_table_call_are_gone(self) -> None:
        source = inspect.getsource(_content)

        for name in ("assert_uuid", "assert_no_traversal", "assert_language", "resolve_heading_table"):
            with self.subTest(name=name):
                self.assertNotIn(f"import {name}", source)
                self.assertNotIn(f"{name}(", source)


if __name__ == "__main__":
    unittest.main()
