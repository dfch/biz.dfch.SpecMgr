# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""``SOP``, ``TSK`` and ``SET`` are reference tags (feat-326-related-artifacts Phase 130, REQ-002, ACC-002).

For each of the three tags: ``list_references`` on a document holding ``<TAG> <uuid>`` returns a resolved
row for an existing target and a not-found row for a missing one; ``get_reference_diagram`` draws the edge
to the target node in the type's palette colour; ``parse_set`` accepts an item with the tag; and the dated
amendment note in the reference-graph rulebook is pinned. The targets are created from the packaged
examples through the domains' own ``create_<d>`` tools in an isolated ``SPECMGR_DOCS_DIR``.
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models.reference_graph import _PALETTE
from biz.dfch.specmgr.general.models.update_result import UpdateResult
from biz.dfch.specmgr.general.resources.reference_graph import reference_graph
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools.get_reference_diagram import get_reference_diagram
from biz.dfch.specmgr.general.tools.list_references import list_references
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.set.tools.create_set import create_set
from biz.dfch.specmgr.set.tools.get_set_example import get_set_example
from biz.dfch.specmgr.set.tools.parse_set import parse_set
from biz.dfch.specmgr.sop.tools.create_sop import create_sop
from biz.dfch.specmgr.sop.tools.get_sop_example import get_sop_example
from biz.dfch.specmgr.tsk.tools.create_tsk import create_tsk
from biz.dfch.specmgr.tsk.tools.get_tsk_example import get_tsk_example
from biz.dfch.specmgr.txt.tools.create_txt import create_txt

from ._reference_graph_helpers import _reset_caches

#: Well-formed ids that are never created (the not-found rows).
_MISSING: dict[str, str] = {
    "sop": "5e0d0000-0000-4000-8000-000000000001",
    "tsk": "75c00000-0000-4000-8000-000000000002",
    "set": "5e700000-0000-4000-8000-000000000003",
}

#: The expected palette colour per new tag (the entries the palette already had as sources).
_COLOURS: dict[str, str] = {"SOP": "PowderBlue", "TSK": "Honeydew", "SET": "Wheat"}


def _body(markdown: str) -> str:
    """The body of a packaged example (the text after its frontmatter block)."""
    result = markdown.split("---\n", 2)[2].lstrip("\n")
    return result


def _h1(markdown: str) -> str:
    """The H1 title of a markdown body."""
    match = re.search(r"^# (.+)$", markdown, re.MULTILINE)
    assert match is not None
    result = match.group(1)
    return result


class TestSopTskSetReferences(unittest.TestCase):
    """The three new tags resolve, dangle, draw and bundle like every other UUID tag."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: str(root / "docs")}))
        _reset_caches()
        self.addCleanup(_reset_caches)
        self.targets: dict[str, tuple[str, str]] = {}
        for tag, create, example in (
            ("sop", create_sop, get_sop_example),
            ("tsk", create_tsk, get_tsk_example),
            ("set", create_set, get_set_example),
        ):
            body = _body(example())
            frontmatter = create(body)
            self.targets[tag] = (frontmatter.id, _h1(body))
        lines = [f"{tag.upper()} {self.targets[tag][0]}: present" for tag in ("sop", "tsk", "set")]
        lines += [f"{tag.upper()} {_MISSING[tag]}: missing" for tag in ("sop", "tsk", "set")]
        source = (
            "# Source With New Tags\n\n"
            + "\n\n".join(lines)
            + "\n\n## Updates\n\n### 2026-12-24 10:00:00.000Z - Created\n\nCreated.\n"
        )
        self.source_id = create_txt(source).id

    def test_list_references_resolves_an_existing_target_and_reports_a_missing_one(self) -> None:
        result = list_references("txt", self.source_id)

        self.assertEqual(result.total, 6)
        self.assertEqual(result.error_count, 3)
        rows = {(row.type, row.id): row for row in result.results}
        for tag, (target_id, title) in self.targets.items():
            with self.subTest(tag=tag):
                found = rows[(tag, target_id)]
                self.assertIsNone(found.error)
                self.assertEqual(found.title, title)
                assert found.path is not None
                self.assertTrue(Path(found.path).is_file())
                self.assertIn(f"/{tag}/en/", found.path)

                missing = rows[(tag, _MISSING[tag])]
                self.assertIsNone(missing.title)
                self.assertIsNone(missing.path)
                self.assertIsNotNone(missing.error)

    def test_the_diagram_draws_each_edge_to_a_node_in_the_palette_colour(self) -> None:
        diagram = get_reference_diagram("txt", self.source_id)
        assert isinstance(diagram, str)

        for tag, (target_id, _title) in self.targets.items():
            upper = tag.upper()
            with self.subTest(tag=tag):
                self.assertIn(f"backgroundColor<<{upper}>> {_COLOURS[upper]}", diagram)
                self.assertIn((upper, _COLOURS[upper]), _PALETTE)
                self.assertIn(f'component "{upper}" {{', diagram)
                self.assertRegex(diagram, rf"\[{upper}-{target_id}\][^\n]*<<{upper}>>")
                self.assertIn(f"[TXT-{self.source_id}] --> [{upper}-{target_id}]", diagram)
                # a missing target is the unresolved node, not a node of the type's group
                self.assertRegex(diagram, rf"\[{upper}-{_MISSING[tag]}\][^\n]*<<UNRESOLVED>>")

    def test_a_set_that_lists_itself_is_a_cycle(self) -> None:
        set_id = self.targets["set"][0]
        example = _body(get_set_example())
        own = example.rstrip("\n") + f"\n\n- SET {set_id}: Itself\n"
        result = update(id=set_id, type="set", content=own)
        self.assertIsInstance(result, UpdateResult)

        diagram = get_reference_diagram("set", set_id)
        assert isinstance(diagram, str)

        self.assertIn(f"[SET-{set_id}] -[#red]-> [SET-{set_id}]", diagram)


class TestParseSetAcceptsTheNewTags(unittest.TestCase):
    """``parse_set`` accepts an ``## Items`` bullet with each of the three tags."""

    def test_each_tag_is_an_item(self) -> None:
        example = get_set_example()
        for tag in ("SOP", "TSK", "SET"):
            with self.subTest(tag=tag):
                text = example.rstrip("\n") + f"\n\n- {tag} 0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c: New tag item\n"
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "set.md"
                    path.write_text(text, encoding="utf-8")
                    document = parse_set(str(path))
                self.assertIn(
                    f"{tag} 0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c: New tag item",
                    [item.text for item in document.body.items.items],
                )


class TestReferenceGraphRulebookAmendment(unittest.TestCase):
    """The dated amendment note of the ``specmgr://reference-graph`` rulebook (REQ-002)."""

    def test_the_note_is_present(self) -> None:
        text = " ".join(reference_graph().split())

        self.assertIn("**§1 amended 2026-12-24 (feat-326-related-artifacts Phase 130, REQ-002):**", text)
        self.assertIn("`SOP`, `TSK` and `SET` join the reference-tag vocabulary", text)
        self.assertIn("the tag count moves from 12 to 15 (14 UUID tags plus `FEAT`)", text)
        self.assertIn("A set that lists itself is a self-loop, drawn as a cycle (§4).", text)
        self.assertIn("the 15-tag `<TYPE> <id>` reference vocabulary", text)


if __name__ == "__main__":
    unittest.main()
