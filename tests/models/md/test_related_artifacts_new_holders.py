# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""`## Related Artifacts` in `rsk`, `prb`, `uc` v2 and `vcr` (feat-326-related-artifacts Phase 150, ACC-006).

REQ-008, for each of the four types:

- the domain declares its own `RelatedArtifacts` on the shared `RelatedArtifactsBase`, re-declaring every
  field with its own concrete sub-section classes, and the body field sits at the fixed position (`rsk`
  after `## Source`, `prb` after `## References`, `uc` after `## Open Issues`, `vcr` after
  `## Acceptance Criteria`);
- a document with `## Related Artifacts` (all five sub-sections, or only `### Other Artifacts`) at that
  position parses; the section before the preceding section or after the following one is rejected;
- a document without it parses as before (`related_artifacts` is `None`): every document of the type in
  `docs/`, and the packaged example and template without the section they show since Phase 160 (REQ-011;
  the tests here start from the packaged document without it,
  `_related_artifacts_fixtures.packaged_without_section`);
- for `uc`, the UC rulebook lists `## Related Artifacts` as ignored content with a dated amendment, and the
  per-UC usecase diagram and the sequence skeleton of a UC with the section equal those without it.

The REQ-006 worst case for the four types is pinned in `test_other_artifacts.py`.
"""

from __future__ import annotations

import importlib
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any

from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.models.md import OtherArtifactsBase, RelatedArtifactsBase
from biz.dfch.specmgr.prb.models.v1 import parse_prb
from biz.dfch.specmgr.rsk.models.v1 import parse_rsk
from biz.dfch.specmgr.uc.models.v2 import parse_uc, render_uc_diagram, render_uc_sequence_skeleton
from biz.dfch.specmgr.vcr.models.v1 import parse_vcr

from ._related_artifacts_fixtures import packaged_without_section

_REPO_ROOT = Path(__file__).resolve().parents[3]

#: The four types that gain an optional `## Related Artifacts` (REQ-008).
_TYPES: tuple[str, ...] = ("rsk", "prb", "uc", "vcr")

_PARSE: dict[str, Callable[[str], Any]] = {"rsk": parse_rsk, "prb": parse_prb, "uc": parse_uc, "vcr": parse_vcr}

#: The body model module of each type (`uc` is v2 only).
_BODY_MODULE: dict[str, str] = {
    "rsk": "biz.dfch.specmgr.rsk.models.v1.body",
    "prb": "biz.dfch.specmgr.prb.models.v1.body",
    "uc": "biz.dfch.specmgr.uc.models.v2.use_case",
    "vcr": "biz.dfch.specmgr.vcr.models.v1.body",
}

#: The body container class of each type.
_BODY_CLASS: dict[str, str] = {"rsk": "Risk", "prb": "Prb", "uc": "UseCase", "vcr": "Vcr"}

#: REQ-008: `(preceding H2, following H2)` -- `## Related Artifacts` goes between them.
_POSITION: dict[str, tuple[str, str]] = {
    "rsk": ("Source", "More Information"),
    "prb": ("References", "More Information"),
    "uc": ("Open Issues", "Related Information"),
    "vcr": ("Acceptance Criteria", "More Information"),
}

_UUID_A = "11111111-1111-4111-8111-111111111111"
_UUID_B = "22222222-2222-4222-8222-222222222222"

#: A `## Related Artifacts` with all five sub-sections in their order.
_FULL_SECTION = (
    "## Related Artifacts\n\n"
    "### Requirements\n\n"
    f"- REQ {_UUID_A}: A requirement\n\n"
    "### Decisions\n\n"
    f"- DEC {_UUID_A}: A decision\n\n"
    "### Goals\n\n"
    f"- GOL {_UUID_A}: A goal\n\n"
    "### Risks\n\n"
    f"- RSK {_UUID_B}: A risk\n\n"
    "### Other Artifacts\n\n"
    f"- UC {_UUID_A}: A use case\n\n"
    "  Notes on the use case.\n\n"
    "- FEAT feat-326: The feature, bare id\n"
    f"- REQ {_UUID_A}: The same requirement as in the typed sub-section\n\n"
)

#: A `## Related Artifacts` with `### Other Artifacts` only.
_OTHER_ONLY_SECTION = (
    f"## Related Artifacts\n\n### Other Artifacts\n\n- PRB {_UUID_B}: A problem\n- VCR {_UUID_A}: A record\n\n"
)

#: The UC rulebook (`specmgr://uc/plantuml`).
_RULEBOOK = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr" / "uc" / "data" / "uc_plantuml.md"


def _example(doc_type: str, kind: str = "example") -> str:
    """The packaged example or template (frontmatter and body) without its `## Related Artifacts`."""
    result = packaged_without_section(doc_type, kind)
    return result


def _insert_before(text: str, heading: str, section: str) -> str:
    """``text`` with ``section`` inserted on the line of the H2 ``heading``."""
    anchor = f"\n## {heading}\n"
    assert text.count(anchor) == 1, (heading, text.count(anchor))
    position = text.index(anchor) + 1
    result = text[:position] + section + text[position:]
    return result


def _with_section(doc_type: str, text: str, section: str) -> str:
    """``text`` with ``section`` at its REQ-008 position (before the following H2)."""
    result = _insert_before(text, _POSITION[doc_type][1], section)
    return result


class TestModels(unittest.TestCase):
    """REQ-008: each type's own classes on the shared bases, and the body field position."""

    def test_every_type_re_declares_every_field_with_its_own_classes(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                body = importlib.import_module(_BODY_MODULE[doc_type])
                related = body.RelatedArtifacts
                self.assertTrue(issubclass(related, RelatedArtifactsBase))
                self.assertTrue(issubclass(body.OtherArtifacts, OtherArtifactsBase))
                self.assertEqual(
                    list(related.model_fields), ["requirements", "decisions", "goals", "risks", "other_artifacts"]
                )
                owners = {
                    "requirements": body.Requirements,
                    "decisions": body.Decisions,
                    "goals": body.Goals,
                    "risks": body.Risks,
                    "other_artifacts": body.OtherArtifacts,
                }
                for name, cls in owners.items():
                    self.assertEqual(related.model_fields[name].annotation, cls | None, name)
                    self.assertEqual(cls.__module__, _BODY_MODULE[doc_type], name)

    def test_the_body_field_sits_at_the_fixed_position(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                container = getattr(importlib.import_module(_BODY_MODULE[doc_type]), _BODY_CLASS[doc_type])
                fields = list(container.model_fields)
                index = fields.index("related_artifacts")
                before, after = (heading.lower().replace(" ", "_") for heading in _POSITION[doc_type])
                self.assertEqual(fields[index - 1], before)
                self.assertEqual(fields[index + 1], after)
                field = container.model_fields["related_artifacts"]
                self.assertFalse(field.is_required())
                self.assertIsNone(field.default)


class TestAtTheDefinedPosition(unittest.TestCase):
    """ACC-006: `## Related Artifacts` at the REQ-008 position parses."""

    def test_all_five_sub_sections_parse(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _with_section(doc_type, _example(doc_type), _FULL_SECTION)

                document = _PARSE[doc_type](text)

                related = document.body.related_artifacts
                self.assertEqual(related.requirements.items[0].text, f"REQ {_UUID_A}: A requirement")
                self.assertEqual(related.decisions.items[0].text, f"DEC {_UUID_A}: A decision")
                self.assertEqual(related.goals.items[0].text, f"GOL {_UUID_A}: A goal")
                self.assertEqual(related.risks.items[0].text, f"RSK {_UUID_B}: A risk")
                other = related.other_artifacts.items
                self.assertEqual(
                    [item.text.split(":", 1)[0] for item in other], [f"UC {_UUID_A}", "FEAT feat-326", f"REQ {_UUID_A}"]
                )
                self.assertEqual([str(note).strip() for note in other[0].notes], ["Notes on the use case."])
                self.assertTrue(validate(type=doc_type, content=text, full=True).valid)

    def test_other_artifacts_alone_parses(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _with_section(doc_type, _example(doc_type), _OTHER_ONLY_SECTION)

                related = _PARSE[doc_type](text).body.related_artifacts

                self.assertIsNone(related.requirements)
                self.assertIsNone(related.decisions)
                self.assertIsNone(related.goals)
                self.assertIsNone(related.risks)
                self.assertEqual(len(related.other_artifacts.items), 2)

    def test_the_template_with_the_section_validates(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _with_section(doc_type, _example(doc_type, "template"), _FULL_SECTION)

                self.assertTrue(validate(type=doc_type, content=text, full=True).valid)

    def test_the_rest_of_the_document_is_unchanged(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                plain = _PARSE[doc_type](_example(doc_type)).body.model_dump(mode="json")
                with_section = _PARSE[doc_type](_with_section(doc_type, _example(doc_type), _FULL_SECTION))
                dump = with_section.body.model_dump(mode="json")
                self.assertIsNotNone(dump.pop("related_artifacts"))
                self.assertIsNone(plain.pop("related_artifacts"))
                self.assertEqual(dump, plain)

    def test_a_malformed_item_is_rejected(self) -> None:
        section = f"## Related Artifacts\n\n### Other Artifacts\n\n- XYZ {_UUID_A}: unknown tag\n\n"
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _with_section(doc_type, _example(doc_type), section)

                result = validate(type=doc_type, content=text, full=True)

                self.assertFalse(result.valid)
                self.assertIn(f"item 1 'XYZ {_UUID_A}'...: not '<TAG> <id>: <title>'", result.errors[0].message)

    def test_sub_sections_out_of_order_are_rejected(self) -> None:
        section = (
            f"## Related Artifacts\n\n### Other Artifacts\n\n- UC {_UUID_A}: X\n\n"
            f"### Requirements\n\n- REQ {_UUID_A}: Y\n\n"
        )
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _with_section(doc_type, _example(doc_type), section)

                self.assertFalse(validate(type=doc_type, content=text, full=True).valid)


class TestAtAnotherPosition(unittest.TestCase):
    """ACC-006: `## Related Artifacts` at another position is rejected."""

    def test_before_the_preceding_section(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _insert_before(_example(doc_type), _POSITION[doc_type][0], _OTHER_ONLY_SECTION)

                self.assertFalse(validate(type=doc_type, content=text, full=True).valid)
                with self.assertRaises(AssertionError):
                    _PARSE[doc_type](text)

    def test_after_the_following_section(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _example(doc_type).rstrip("\n") + "\n\n" + _OTHER_ONLY_SECTION

                self.assertFalse(validate(type=doc_type, content=text, full=True).valid)


class TestWithoutTheSection(unittest.TestCase):
    """ACC-006: a document without `## Related Artifacts` parses as before."""

    def test_repository_documents(self) -> None:
        for doc_type in _TYPES:
            for path in sorted((_REPO_ROOT / "docs" / doc_type).rglob("*.md")):
                with self.subTest(path=str(path.relative_to(_REPO_ROOT))):
                    document = _PARSE[doc_type](path.read_text(encoding="utf-8"))
                    self.assertIsNone(document.body.related_artifacts)

    def test_packaged_example_and_template(self) -> None:
        """Without the section the packaged documents parse as before, and the rest of the model is the same."""
        for doc_type in _TYPES:
            for kind in ("example", "template"):
                with self.subTest(doc_type=doc_type, kind=kind):
                    document = _PARSE[doc_type](_example(doc_type, kind))
                    self.assertIsNone(document.body.related_artifacts)
                    full = _PARSE[doc_type](read_packaged_text(doc_type, kind))
                    full_dump = full.body.model_dump(mode="json")
                    self.assertIsNotNone(full_dump.pop("related_artifacts"))
                    plain_dump = document.body.model_dump(mode="json")
                    plain_dump.pop("related_artifacts")
                    self.assertEqual(full_dump, plain_dump)


class TestUcRulebookAndDiagrams(unittest.TestCase):
    """REQ-008: the UC rulebook amendment, and the UC renderers ignore the section."""

    def test_the_rulebook_lists_the_section_as_ignored_content(self) -> None:
        rulebook = _RULEBOOK.read_text(encoding="utf-8")
        start = rulebook.index("### 2.12 Ignored content (closed list)")
        end = rulebook.index("\n## 3. ", start)
        ignored = rulebook[start:end]

        self.assertIn("\n- `## Related Artifacts`", ignored)
        self.assertLess(ignored.index("- `## Open Issues`"), ignored.index("- `## Related Artifacts`"))
        self.assertLess(ignored.index("- `## Related Artifacts`"), ignored.index("- `## Related Information`"))
        self.assertIn("**Amended 2026-12-25 (feat-326-related-artifacts Phase 150, REQ-008):**", ignored)

    def test_the_diagrams_ignore_the_section(self) -> None:
        plain = parse_uc(_example("uc")).body
        with_section = parse_uc(_with_section("uc", _example("uc"), _FULL_SECTION)).body
        self.assertIsNotNone(with_section.related_artifacts)

        self.assertEqual(render_uc_diagram(with_section), render_uc_diagram(plain))
        self.assertEqual(render_uc_sequence_skeleton(with_section), render_uc_sequence_skeleton(plain))


if __name__ == "__main__":
    unittest.main()
