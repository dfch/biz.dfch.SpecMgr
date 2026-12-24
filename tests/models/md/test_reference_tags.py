# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The shared reference-tag vocabulary ``models.md._reference_tags`` (feat-326-related-artifacts Phase 130).

- REQ-003 / ACC-003: every domain of the shared domain registry (``general.tools._domains``) is a tag of the
  vocabulary or opts out with a reason; the check fails for a monkeypatched registry with a new domain that
  is in neither, and for an opt-out entry without a reason. The opt-out list is empty.
- REQ-001 / ACC-001: the scanner's ``_UUID_REFERENCE_TYPES``/``REFERENCE_TYPES`` and both patterns, ``set``'s
  ``## Items`` patterns, the ``### Other Artifacts`` item pattern (``common_sections``, Phase 140) and the
  ``list_references`` tool description are derived from the vocabulary; the
  import-free reference-graph tables (``_PALETTE`` without ``UNRESOLVED``, ``_DOMAIN_ORDER``) equal it.
"""

from __future__ import annotations

import asyncio
import re
import unittest
from unittest import mock

from biz.dfch.specmgr.general.models import reference_graph
from biz.dfch.specmgr.general.tools import _domains, _references
from biz.dfch.specmgr.models.md import _reference_tags, common_sections
from biz.dfch.specmgr.models.md._cross_reference import UUID_PATTERN
from biz.dfch.specmgr.models.md._reference_tags import (
    FEAT_REFERENCE_ID_PATTERN,
    REFERENCE_TAG_OPT_OUTS,
    REFERENCE_TAGS,
    ReferenceIdShape,
    ReferenceTag,
    build_reference_item_pattern,
    reference_tag_alternation,
    reference_tag_domains,
    reference_tag_list,
)
from biz.dfch.specmgr.set.models.v1 import body as set_body
from biz.dfch.specmgr.server import mcp


def _completeness_problems() -> list[str]:
    """Every violation of the REQ-003 rule, read from the modules at call time (so a test can patch them)."""
    registry = tuple(_domains.WHOLE_BODY_DOMAINS)
    tags = {entry.domain for entry in _reference_tags.REFERENCE_TAGS}
    opt_outs = dict(_reference_tags.REFERENCE_TAG_OPT_OUTS)
    problems: list[str] = []
    for domain in registry:
        if domain not in tags and domain not in opt_outs:
            problems.append(f"{domain}: neither a reference tag nor an opt-out with a reason")
        if domain in tags and domain in opt_outs:
            problems.append(f"{domain}: both a reference tag and an opt-out")
    for domain, reason in _reference_tags.REFERENCE_TAG_OPT_OUTS:
        if not reason.strip():
            problems.append(f"{domain}: opt-out without a reason")
        if domain not in registry:
            problems.append(f"{domain}: opt-out of a domain that is not in the registry")
    for domain in sorted(tags - set(registry)):
        problems.append(f"{domain}: reference tag of a domain that is not in the registry")
    result = problems
    return result


class TestVocabulary(unittest.TestCase):
    """The vocabulary itself."""

    def test_every_doc_type_is_a_tag_in_the_recorded_order(self) -> None:
        self.assertEqual(
            reference_tag_domains(),
            (
                "gol",
                "prb",
                "qa",
                "uc",
                "req",
                "rsk",
                "dec",
                "vcr",
                "sysrs",
                "txt",
                "svg",
                "sop",
                "tsk",
                "set",
                "feat",
            ),
        )
        self.assertEqual(set(reference_tag_domains()), set(_domains.WHOLE_BODY_DOMAINS))

    def test_only_feat_has_the_feat_id_shape(self) -> None:
        self.assertEqual(reference_tag_domains(ReferenceIdShape.FEAT), ("feat",))
        self.assertEqual(len(reference_tag_domains(ReferenceIdShape.UUID)), 14)
        self.assertEqual(set(reference_tag_domains(ReferenceIdShape.UUID)), set(_domains.UUID_DOMAINS))

    def test_tag_and_domain_agree(self) -> None:
        for entry in REFERENCE_TAGS:
            with self.subTest(tag=entry.tag):
                self.assertEqual(entry.domain, entry.tag.lower())
        with self.assertRaises(AssertionError):
            ReferenceTag("REQ", "uc", ReferenceIdShape.UUID)
        with self.assertRaises(AssertionError):
            ReferenceTag("req", "req", ReferenceIdShape.UUID)

    def test_the_derived_texts(self) -> None:
        self.assertEqual(reference_tag_list(), "GOL/PRB/QA/UC/REQ/RSK/DEC/VCR/SYSRS/TXT/SVG/SOP/TSK/SET/FEAT")
        self.assertEqual(reference_tag_alternation(ReferenceIdShape.FEAT), "FEAT")
        self.assertEqual(reference_tag_list(separator=", ").count(", "), len(REFERENCE_TAGS) - 1)


class TestRegistryCompleteness(unittest.TestCase):
    """REQ-003 / ACC-003: every registry domain is a tag or opts out with a reason."""

    def test_the_branch_is_complete_and_the_opt_out_list_is_empty(self) -> None:
        self.assertEqual(_completeness_problems(), [])
        self.assertEqual(REFERENCE_TAG_OPT_OUTS, ())

    def test_a_new_registry_domain_without_a_tag_fails(self) -> None:
        with mock.patch.object(_domains, "WHOLE_BODY_DOMAINS", _domains.WHOLE_BODY_DOMAINS + ("ac",)):
            self.assertEqual(_completeness_problems(), ["ac: neither a reference tag nor an opt-out with a reason"])

    def test_a_new_registry_domain_with_an_opt_out_and_a_reason_passes(self) -> None:
        with (
            mock.patch.object(_domains, "WHOLE_BODY_DOMAINS", _domains.WHOLE_BODY_DOMAINS + ("ac",)),
            mock.patch.object(_reference_tags, "REFERENCE_TAG_OPT_OUTS", (("ac", "never referenced by design"),)),
        ):
            self.assertEqual(_completeness_problems(), [])

    def test_a_new_registry_domain_with_a_tag_passes(self) -> None:
        tags = REFERENCE_TAGS + (ReferenceTag("AC", "ac", ReferenceIdShape.UUID),)
        with (
            mock.patch.object(_domains, "WHOLE_BODY_DOMAINS", _domains.WHOLE_BODY_DOMAINS + ("ac",)),
            mock.patch.object(_reference_tags, "REFERENCE_TAGS", tags),
        ):
            self.assertEqual(_completeness_problems(), [])

    def test_an_opt_out_without_a_reason_fails(self) -> None:
        tags = tuple(entry for entry in REFERENCE_TAGS if entry.domain != "set")
        for reason in ("", "   "):
            with (
                self.subTest(reason=reason),
                mock.patch.object(_reference_tags, "REFERENCE_TAGS", tags),
                mock.patch.object(_reference_tags, "REFERENCE_TAG_OPT_OUTS", (("set", reason),)),
            ):
                self.assertEqual(_completeness_problems(), ["set: opt-out without a reason"])

    def test_a_domain_that_is_a_tag_and_opts_out_fails(self) -> None:
        with mock.patch.object(_reference_tags, "REFERENCE_TAG_OPT_OUTS", (("set", "a reason"),)):
            self.assertEqual(_completeness_problems(), ["set: both a reference tag and an opt-out"])


class TestDerivedFromTheVocabulary(unittest.TestCase):
    """REQ-001 / ACC-001: every consumer derives its tag list from the vocabulary."""

    def test_the_scanner_constants(self) -> None:
        self.assertEqual(_references.REFERENCE_TYPES, reference_tag_domains())
        self.assertEqual(_references._UUID_REFERENCE_TYPES, reference_tag_domains(ReferenceIdShape.UUID))
        self.assertEqual(set(_references._TARGET_RESOLVERS), set(reference_tag_domains()))

    def test_the_scanner_patterns(self) -> None:
        self.assertEqual(
            _references._REFERENCE_PATTERN.pattern,
            r"\b(" + reference_tag_alternation(ReferenceIdShape.UUID) + r")[ \t-]+(" + UUID_PATTERN + r")(?![0-9a-f])",
        )
        self.assertEqual(
            _references._FEAT_REFERENCE_PATTERN.pattern,
            r"\b(FEAT)[ \t-]+(" + FEAT_REFERENCE_ID_PATTERN + r")(?![0-9a-z-])",
        )
        self.assertEqual(FEAT_REFERENCE_ID_PATTERN, "feat-[0-9]+(?:-[a-z0-9-]+)?")

    def test_the_set_items_patterns(self) -> None:
        self.assertIn(f"(?P<tag>{reference_tag_alternation(ReferenceIdShape.UUID)})", set_body._ITEMS_UUID_PATTERN)
        self.assertIn(f"(?P<tag>{reference_tag_alternation(ReferenceIdShape.FEAT)})", set_body._ITEMS_FEAT_PATTERN)
        self.assertIn(f"(?P<id>{FEAT_REFERENCE_ID_PATTERN})", set_body._ITEMS_FEAT_PATTERN)

    def test_the_other_artifacts_pattern(self) -> None:
        pattern = build_reference_item_pattern()
        uuid_tags = reference_tag_alternation(ReferenceIdShape.UUID)
        feat_tags = reference_tag_alternation(ReferenceIdShape.FEAT)

        self.assertEqual(
            pattern,
            rf"^(?:(?P<uuid_tag>{uuid_tags}) (?P<uuid_id>{UUID_PATTERN})"
            rf"|(?P<feat_tag>{feat_tags}) (?P<feat_id>{FEAT_REFERENCE_ID_PATTERN})): .+$",
        )
        self.assertEqual(common_sections._OTHER_ARTIFACTS_PATTERN, pattern)

    def test_the_list_references_description(self) -> None:
        tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
        description = tools["list_references"].description or ""

        self.assertIn(f"the UUID tags {reference_tag_list(ReferenceIdShape.UUID)}, each", description)
        self.assertIn(f"plus {reference_tag_list(ReferenceIdShape.FEAT)}, carrying", description)
        runs = re.findall(r"\b[A-Z]{2,5}(?:/[A-Z]{2,5}){2,}\b", description)
        self.assertEqual(runs, [reference_tag_list(ReferenceIdShape.UUID)])


class TestReferenceGraphTables(unittest.TestCase):
    """The import-free reference-graph tables stay equal to the vocabulary (the REQ-001 exception)."""

    def test_the_palette_without_unresolved_is_the_vocabulary(self) -> None:
        palette = [tag for tag, _colour in reference_graph._PALETTE if tag != "UNRESOLVED"]

        self.assertEqual(len(palette), len(set(palette)))
        self.assertEqual(set(palette), {entry.tag for entry in REFERENCE_TAGS})
        self.assertEqual(reference_graph._PALETTE[-1][0], "UNRESOLVED")

    def test_the_domain_order_is_the_vocabulary(self) -> None:
        self.assertEqual(len(reference_graph._DOMAIN_ORDER), len(set(reference_graph._DOMAIN_ORDER)))
        self.assertEqual(set(reference_graph._DOMAIN_ORDER), set(reference_tag_domains()))


if __name__ == "__main__":
    unittest.main()
