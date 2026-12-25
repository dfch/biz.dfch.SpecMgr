# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The ``set`` ``## Items`` tag alternations are derived from the shared vocabulary (feat-275-svg Task 170.105,
feat-326 Task 130.100).

Since feat-326 the vocabulary lives in the models layer (``models.md._reference_tags``), so
``set/models/v1/body.py`` builds its ``_ITEMS_UUID_PATTERN``/``_ITEMS_FEAT_PATTERN`` from it instead of listing
the tags by hand; this test pins both alternations to the vocabulary, in order, and to the scanner's
``_UUID_REFERENCE_TYPES``/``REFERENCE_TYPES``, and checks that every tag -- ``SOP``, ``TSK`` and ``SET``
included -- is accepted as an item.
"""

from __future__ import annotations

import re
import unittest

from biz.dfch.specmgr.general.tools._references import REFERENCE_TYPES, _UUID_REFERENCE_TYPES
from biz.dfch.specmgr.models.md._reference_tags import REFERENCE_TAGS, ReferenceIdShape
from biz.dfch.specmgr.set.models.v1 import body as set_body
from biz.dfch.specmgr.set.models.v1 import parse_set_body

_ID = "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"


def _alternation(pattern: str) -> tuple[str, ...]:
    """The tags of the ``(?P<tag>...)`` group of ``pattern``."""
    match = re.search(r"\(\?P<tag>([A-Z|]+)\)", pattern)
    assert match is not None, pattern
    result = tuple(match.group(1).split("|"))
    return result


def _bundle(items: str) -> str:
    """A minimal set body with ``items`` as its ``## Items`` list."""
    result = f"# A bundle\n\n## Description\n\nThe items.\n\n## Items\n\n{items}"
    return result


class TestItemsTagVocabulary(unittest.TestCase):
    """The ``## Items`` tags equal the shared reference-tag vocabulary."""

    def test_the_uuid_alternation_is_the_vocabularys_uuid_tags(self) -> None:
        expected = tuple(entry.tag for entry in REFERENCE_TAGS if entry.id_shape is ReferenceIdShape.UUID)

        self.assertEqual(_alternation(set_body._ITEMS_UUID_PATTERN), expected)
        self.assertEqual(expected, tuple(tag.upper() for tag in _UUID_REFERENCE_TYPES))

    def test_the_feat_alternation_is_the_vocabularys_feat_tag(self) -> None:
        self.assertEqual(_alternation(set_body._ITEMS_FEAT_PATTERN), ("FEAT",))
        self.assertEqual(REFERENCE_TYPES, _UUID_REFERENCE_TYPES + ("feat",))

    def test_every_tag_is_accepted_as_an_item(self) -> None:
        for tag in _UUID_REFERENCE_TYPES:
            with self.subTest(tag=tag):
                text = _bundle(f"- {tag.upper()} {_ID}: A title\n")
                self.assertEqual(parse_set_body(text).items.items[0].text, f"{tag.upper()} {_ID}: A title")

    def test_sop_tsk_and_set_are_accepted_together(self) -> None:
        text = _bundle(f"- SOP {_ID}: An SOP\n- TSK {_ID}: A task list\n- SET {_ID}: Another set\n")

        self.assertEqual(len(parse_set_body(text).items.items), 3)

    def test_an_svg_item_is_accepted_and_a_duplicate_svg_item_is_rejected(self) -> None:
        one = f"- SVG {_ID}: Order flow\n"

        self.assertEqual(len(parse_set_body(_bundle(f"{one}- REQ {_ID}: Same id, other tag\n")).items.items), 2)
        with self.assertRaises(ValueError):
            parse_set_body(_bundle(f"{one}{one}"))

    def test_a_duplicate_set_item_is_rejected(self) -> None:
        one = f"- SET {_ID}: A set\n"

        with self.assertRaises(ValueError):
            parse_set_body(_bundle(f"{one}{one}"))


if __name__ == "__main__":
    unittest.main()
