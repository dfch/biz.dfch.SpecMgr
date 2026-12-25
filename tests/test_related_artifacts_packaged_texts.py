# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The packaged templates, examples and prompts show the feat-326 reference sections (Phase 160, ACC-009).

REQ-011:

- the packaged template and example of each of the eight section types (`req`, `gol`, `dec`, `sop`, `rsk`,
  `prb`, `uc`, `vcr`) hold `## Related Artifacts` with `### Other Artifacts` and parse; the examples reference
  real-looking ids (no placeholder UUID), use a typed sub-section next to `### Other Artifacts` (`req`, `gol`,
  `dec`, `sop` have all four typed sub-sections; `rsk`, `prb`, `uc`, `vcr` at least one) and a `FEAT` id; the
  templates show both `FEAT` id shapes in the guidance;
- the rendered `create_<d>`/`update_<d>` prompts of the eight types name `### Other Artifacts`, the preference
  for the typed sub-section, the item shape `<TAG> <id>: <title>`, every tag of the vocabulary and both `FEAT`
  id shapes;
- the `set` template, example and prompts name `SOP`, `TSK` and `SET` (the example holds an item of each).
"""

from __future__ import annotations

import importlib
import re
import unittest
from collections.abc import Callable
from typing import Any

from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.models.md._reference_tags import REFERENCE_TAGS
from biz.dfch.specmgr.set.prompts.create_set import create_set
from biz.dfch.specmgr.set.prompts.update_set import update_set

#: The four types whose `## Related Artifacts` gained `### Other Artifacts` (REQ-007).
_SUB_SECTION_TYPES: tuple[str, ...] = ("req", "gol", "dec", "sop")

#: The four types that gained an optional `## Related Artifacts` (REQ-008).
_SECTION_TYPES: tuple[str, ...] = ("rsk", "prb", "uc", "vcr")

_TYPES = _SUB_SECTION_TYPES + _SECTION_TYPES

#: The prompt module and function names of each type (`rsk` uses `create_risk`/`update_risk`).
_PROMPTS: dict[str, tuple[str, str]] = {
    doc_type: (f"create_{doc_type}", f"update_{doc_type}") for doc_type in _TYPES if doc_type != "rsk"
} | {"rsk": ("create_risk", "update_risk")}

#: A well-formed id for the update prompts.
_ID = "2b263916-f331-4e9d-9ec4-4617c416abae"

#: A placeholder UUID of the templates (`00000000-0000-4000-8000-...`).
_PLACEHOLDER_UUID = re.compile(r"\b00000000-0000-4000-8000-\d{12}\b")

_VOCABULARY: tuple[str, ...] = tuple(entry.tag for entry in REFERENCE_TAGS)


def _parse(doc_type: str, text: str) -> Any:
    """Parse ``text`` with the type's own parser."""
    version = "v2" if doc_type == "uc" else "v1"
    models = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.models.{version}")
    result = getattr(models, f"parse_{doc_type}")(text)
    return result


def _prompt(doc_type: str, which: int) -> Callable[..., str]:
    """The `create` (``which=0``) or `update` (``which=1``) prompt function of ``doc_type``."""
    name = _PROMPTS[doc_type][which]
    result = getattr(importlib.import_module(f"biz.dfch.specmgr.{doc_type}.prompts.{name}"), name)
    return result


def _flat(text: str) -> str:
    """``text`` with every whitespace run collapsed to one space (prose wraps anywhere)."""
    result = " ".join(text.split())
    return result


def _section(text: str, heading: str) -> str:
    """The lines of ``text`` from the heading line ``heading`` to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    start = text.index(f"\n{heading}\n") + 1
    pattern = re.compile(rf"^#{{1,{level}}} ", re.MULTILINE)
    following = pattern.search(text, start + len(heading))
    result = text[start : following.start() if following else len(text)]
    return result


class TestPackagedTemplatesAndExamples(unittest.TestCase):
    """ACC-009: the packaged templates and examples of the eight types contain the section and parse."""

    def test_every_template_and_example_holds_other_artifacts_and_parses(self) -> None:
        for doc_type in _TYPES:
            for kind in ("template", "example"):
                with self.subTest(doc_type=doc_type, kind=kind):
                    text = read_packaged_text(doc_type, kind)

                    self.assertIn("\n## Related Artifacts\n", text)
                    self.assertIn("\n### Other Artifacts\n", _section(text, "## Related Artifacts"))
                    self.assertTrue(validate(type=doc_type, content=text, full=True).valid)
                    related = _parse(doc_type, text).body.related_artifacts
                    self.assertTrue(related.other_artifacts.items)

    def test_every_other_artifacts_item_uses_a_vocabulary_tag(self) -> None:
        for doc_type in _TYPES:
            for kind in ("template", "example"):
                with self.subTest(doc_type=doc_type, kind=kind):
                    items = _parse(doc_type, read_packaged_text(doc_type, kind)).body.related_artifacts
                    tags = [item.text.split()[0] for item in items.other_artifacts.items]
                    self.assertTrue(set(tags) <= set(_VOCABULARY), tags)

    def test_the_examples_use_real_looking_ids_a_typed_sub_section_and_a_feat_or_other_tag(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = read_packaged_text(doc_type, "example")
                related = _parse(doc_type, text).body.related_artifacts

                self.assertIsNone(_PLACEHOLDER_UUID.search(_section(text, "## Related Artifacts")))
                typed = [related.requirements, related.decisions, related.goals, related.risks]
                expected_typed = 4 if doc_type in _SUB_SECTION_TYPES else 1
                self.assertGreaterEqual(sum(section is not None for section in typed), expected_typed)
                other_tags = {item.text.split()[0] for item in related.other_artifacts.items}
                # every tag in `### Other Artifacts` is one without a typed sub-section in the example
                self.assertFalse(other_tags & {"REQ", "DEC", "GOL", "RSK"}, other_tags)
                self.assertGreaterEqual(len(other_tags), 2)

        feat_examples = [
            doc_type
            for doc_type in _TYPES
            if "\n- FEAT feat-" in _section(read_packaged_text(doc_type, "example"), "### Other Artifacts")
        ]
        self.assertGreaterEqual(len(feat_examples), 6, feat_examples)

    def test_the_examples_show_both_feat_id_shapes(self) -> None:
        texts = [_section(read_packaged_text(doc_type, "example"), "### Other Artifacts") for doc_type in _TYPES]
        self.assertTrue(any(re.search(r"^- FEAT feat-\d+-[a-z0-9-]+: ", t, re.MULTILINE) for t in texts))
        self.assertTrue(any(re.search(r"^- FEAT feat-\d+: ", t, re.MULTILINE) for t in texts))

    def test_the_templates_give_the_guidance(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                section = _flat(_section(read_packaged_text(doc_type, "template"), "### Other Artifacts"))

                self.assertIn("Any of the 15 reference tags is accepted here, in uppercase", section)
                self.assertIn("prefer the typed sub-sections above for REQ, DEC, GOL and RSK", section)
                self.assertIn("feat-NNN-slug", section)
                self.assertIn("bare feat-NNN id", section)

    def test_sop_keeps_sops_last(self) -> None:
        for kind in ("template", "example"):
            with self.subTest(kind=kind):
                related = _section(read_packaged_text("sop", kind), "## Related Artifacts")
                self.assertLess(related.index("### Other Artifacts"), related.index("### Sops"))


class TestPrompts(unittest.TestCase):
    """ACC-009: the create/update prompts of the eight types name `### Other Artifacts` and explain it."""

    def _assert_explains(self, text: str) -> None:
        flat = _flat(text)
        self.assertIn("`### Other Artifacts` for every other type", flat)
        self.assertIn("Prefer the typed sub-section where one exists", flat)
        self.assertIn("`<TAG> <id>: <title>`", flat)
        self.assertIn("one of the 15 reference tags in uppercase", flat)
        self.assertIn(", ".join(f"`{tag}`" for tag in _VOCABULARY), flat)
        self.assertIn("the full `feat-NNN-slug` or the bare `feat-NNN` id", flat)
        self.assertIn("the same `<TAG>` and id twice in `### Other Artifacts` is rejected", flat)

    def test_create_prompts(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                self._assert_explains(_prompt(doc_type, 0)("a topic"))

    def test_update_prompts(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _prompt(doc_type, 1)(_ID)
                self._assert_explains(text)
                self.assertIn(f'(`type="{doc_type}"`)', _flat(text))

    def test_the_new_holders_name_the_position(self) -> None:
        positions = {
            "rsk": ("`## Source`", "`## More Information`"),
            "prb": ("`## References`", "`## More Information`"),
            "uc": ("`## Open Issues`", "`## Related Information`"),
            "vcr": ("`## Acceptance Criteria`", "`## More Information`"),
        }
        for doc_type, (before, after) in positions.items():
            with self.subTest(doc_type=doc_type):
                flat = _flat(_prompt(doc_type, 1)(_ID))
                self.assertIn(f"`## Related Artifacts` (after {before}, before {after}", flat)

    def test_sop_names_sops_last(self) -> None:
        for which in (0, 1):
            with self.subTest(which=which):
                flat = _flat(_prompt("sop", which)("a topic" if which == 0 else _ID))
                self.assertIn("`SOP` in `### Sops`", flat)
                self.assertIn("stays the last sub-section", flat)


class TestSetTexts(unittest.TestCase):
    """ACC-009 / REQ-011: the `set` template, example and prompts name `SOP`, `TSK` and `SET`."""

    _NEW_TAGS = ("SOP", "TSK", "SET")

    def test_the_template_and_the_prompts_name_the_three_tags(self) -> None:
        texts = {
            "template": read_packaged_text("set", "template"),
            "create_set": create_set("a topic"),
            "update_set": update_set(_ID),
        }
        for name, text in texts.items():
            with self.subTest(text=name):
                flat = _flat(text)
                for tag in self._NEW_TAGS:
                    self.assertIn(f"`{tag}`", flat)
                self.assertIn("15 reference tags", flat)

    def test_the_example_holds_an_item_of_each_new_tag(self) -> None:
        text = read_packaged_text("set", "example")
        tags = [item.text.split()[0] for item in _parse("set", text).body.items.items]

        for tag in self._NEW_TAGS:
            self.assertIn(tag, tags)


if __name__ == "__main__":
    unittest.main()
