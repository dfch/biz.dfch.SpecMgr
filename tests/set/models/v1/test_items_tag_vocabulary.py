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

"""The hand-listed ``set`` ``## Items`` tag alternation stays equal to the shared vocabulary (feat-275-svg Task 170.105).

``set/models/v1/body.py`` cannot import ``general/tools/_references.py`` (a base-library model module must
not pull in the ``mcp`` extra), so its ``_ITEMS_UUID_PATTERN`` lists the UUID tags by hand; this test may
import both and pins the alternation to the uppercased ``_UUID_REFERENCE_TYPES``, in order, so a new tag
cannot be missed again.
"""

from __future__ import annotations

import re
import unittest

from biz.dfch.specmgr.general.tools._references import REFERENCE_TYPES, _UUID_REFERENCE_TYPES
from biz.dfch.specmgr.set.models.v1 import body as set_body
from biz.dfch.specmgr.set.models.v1 import parse_set_body

_ID = "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"


class TestItemsTagVocabulary(unittest.TestCase):
    """The ``## Items`` UUID tags equal the shared reference-tag vocabulary minus ``FEAT``."""

    def test_the_alternation_is_the_uppercased_uuid_reference_types(self) -> None:
        match = re.search(r"\(\?P<tag>([A-Z|]+)\)", set_body._ITEMS_UUID_PATTERN)
        assert match is not None, set_body._ITEMS_UUID_PATTERN

        self.assertEqual(tuple(match.group(1).split("|")), tuple(tag.upper() for tag in _UUID_REFERENCE_TYPES))
        self.assertEqual(REFERENCE_TYPES, _UUID_REFERENCE_TYPES + ("feat",))

    def test_every_tag_is_accepted_as_an_item(self) -> None:
        for tag in _UUID_REFERENCE_TYPES:
            with self.subTest(tag=tag):
                text = f"# A bundle\n\n## Description\n\nThe items.\n\n## Items\n\n- {tag.upper()} {_ID}: A title\n"
                self.assertEqual(parse_set_body(text).items.items[0].text, f"{tag.upper()} {_ID}: A title")

    def test_an_svg_item_is_accepted_and_a_duplicate_svg_item_is_rejected(self) -> None:
        one = f"- SVG {_ID}: Order flow\n"
        text = f"# A bundle\n\n## Description\n\nThe images.\n\n## Items\n\n{one}- REQ {_ID}: Same id, other tag\n"

        self.assertEqual(len(parse_set_body(text).items.items), 2)
        with self.assertRaises(ValueError):
            parse_set_body(f"# A bundle\n\n## Description\n\nThe images.\n\n## Items\n\n{one}{one}")


if __name__ == "__main__":
    unittest.main()
