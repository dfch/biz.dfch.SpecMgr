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

"""The ``svg`` registry entry and the temporary pending mapping (feat-275-svg Tasks 130.100 to 130.130).

- the registry entry (REQ-001, ACC-018): ``svg`` directly after ``set``, its adapters (base directory,
  ``.svg`` suffix and listing, ``load_by_id``, the ``parse_text`` wrapper that ignores ``language``), its
  FSM registration, and ``_path_safety`` accepting ``svg`` ids through ``UUID_DOMAINS`` unchanged;
- the pending mapping: every value names a known group, ``svg``'s pending set is exactly the groups of
  Task 130.110 minus ``validate`` (Task 130.120), minus ``set_status``/``set_classification`` (Task
  140.120), minus ``update``/``edit`` (Task 150.120), minus ``delete``/``repair``/``lint``/``config``
  (Task 160.140) and minus ``references``/``similarity``/``reference_graph`` (Task 170.130);
- the derivation: a pending domain is absent from each tool's MCP ``type`` schema, from its adapter tables
  and from its behavior (a direct call is a caller-usage ``ValueError`` before any filesystem access), and
  ``validate``, ``update``, ``edit``, ``set_status``, ``set_classification``, ``delete``,
  ``list_references``, ``find_related`` and ``get_reference_diagram`` are the generic tools whose schemas
  name ``svg``;
- since ``similarity`` left the pending set (Task 170.130), the similarity corpus holds ``svg`` files
  (valid, invalid-UTF-8 and truncated; ``find_similar_text``, ``find_related`` and the startup warmup
  never raise for them, a broken file is a failed hit embedded from the marker only), and an explicit
  ``target_types=["svg"]`` or source ``type="svg"`` is accepted.
"""

from __future__ import annotations

import asyncio
import importlib
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.general.tools import _domains
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._domains import (
    _INTEGRATION_PENDING,
    ALL_DOMAINS,
    INTEGRATION_GROUPS,
    UUID_DOMAINS,
    WHOLE_BODY_DOMAINS,
    integrated_domains,
    reject_pending_domain,
    whole_body_domain,
)
from biz.dfch.specmgr.general.tools._embedding_cache import _cache as embedding_cache_singleton
from biz.dfch.specmgr.general.tools._language_guard import LANGUAGE_AWARE_DOMAINS
from biz.dfch.specmgr.general.tools._path_safety import validate_id
from biz.dfch.specmgr.general.tools._similarity_corpus import SIMILARITY_DOMAINS, iter_candidate_paths
from biz.dfch.specmgr.general.tools._similarity_search import warmup_similarity_cache
from biz.dfch.specmgr.general.tools._status_fsm import _STATUS_TRANSITIONS_BY_TYPE, _STATUS_VOCABULARIES_BY_TYPE
from biz.dfch.specmgr.general.tools.find_related import find_related
from biz.dfch.specmgr.general.tools.find_similar_text import find_similar_text
from biz.dfch.specmgr.general.tools._listing import FAILED_TO_PARSE_MARKER
from biz.dfch.specmgr.svg.models.v1 import SvgDocument
from biz.dfch.specmgr.svg.models.v1.frontmatter import _ALLOWED_STATUSES as _SVG_ALLOWED_STATUSES
from biz.dfch.specmgr.svg.models.v1.frontmatter import _STATUS_TRANSITIONS as _SVG_STATUS_TRANSITIONS
from biz.dfch.specmgr.svg.tools._cache import reset_svg_cache
from biz.dfch.specmgr.svg.tools._io import load_by_id as load_svg_by_id
from biz.dfch.specmgr.svg.tools._paths import SVG_SUFFIX, svg_base_dir

from ...svg.models.v1._fixtures import PLAIN_BODY, SAMPLE_ID, document
from ._similarity_helpers import SimilarityTestCase

_SVG = "svg"

#: The integration groups ``svg`` is pending for after Phase 170 (Task 130.110, minus ``validate``, which
#: Task 130.120 removed in the same phase, minus ``set_status`` and ``set_classification``, which Task
#: 140.120 removed, minus ``update`` and ``edit``, which Task 150.120 removed, minus ``delete``,
#: ``repair``, ``lint`` and ``config``, which Task 160.140 removed, and minus ``references``,
#: ``similarity`` and ``reference_graph``, which Task 170.130 removed).
_SVG_PENDING = frozenset(
    {
        "list_languages",
        "translate",
        "i18n_drift",
    }
)

#: The groups ``svg`` is no longer pending for: their tools' schemas and adapter tables name ``svg``.
_SVG_INTEGRATED_GROUPS = frozenset(
    {
        "validate",
        "update",
        "edit",
        "set_status",
        "set_classification",
        "delete",
        "repair",
        "lint",
        "config",
        "references",
        "similarity",
        "reference_graph",
    }
)

#: The generic tools of the integrated groups that have a ``type`` schema (``repair`` is a prompt, ``lint``
#: a CLI command and ``config`` a resource; ``references`` is ``list_references``, ``similarity``
#: ``find_related`` and ``reference_graph`` ``get_reference_diagram``).
_SVG_INTEGRATED_TOOLS = frozenset(
    {
        "validate",
        "update",
        "edit",
        "set_status",
        "set_classification",
        "delete",
        "list_references",
        "find_related",
        "get_reference_diagram",
    }
)

#: The generic tools whose MCP ``type`` schema is derived from a group ``svg`` is still pending for.
_TOOL_GROUPS: dict[str, str] = {
    "list_languages": "list_languages",
    "check_translation_drift": "i18n_drift",
}

#: A canonical id that names no document.
_MISSING_ID = "5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b"


def _tool_schemas() -> dict[str, dict[str, Any]]:
    """The input schemas of the live registered tools, by name."""
    from biz.dfch.specmgr.server import mcp

    result = {tool.name: tool.input_schema for tool in asyncio.run(mcp.list_tools())}
    return result


class TestPendingMapping(unittest.TestCase):
    """The closed group set and the pending values (Task 130.110)."""

    def test_every_pending_value_is_a_known_integration_group(self) -> None:
        for domain, groups in _INTEGRATION_PENDING.items():
            with self.subTest(domain=domain):
                self.assertIn(domain, WHOLE_BODY_DOMAINS)
                self.assertLessEqual(groups, set(INTEGRATION_GROUPS))

    def test_the_group_names_are_distinct_and_the_plan_s_fifteen(self) -> None:
        self.assertEqual(len(INTEGRATION_GROUPS), len(set(INTEGRATION_GROUPS)))
        self.assertEqual(set(INTEGRATION_GROUPS), _SVG_PENDING | _SVG_INTEGRATED_GROUPS)

    def test_svg_is_pending_for_every_group_but_the_integrated_ones(self) -> None:
        self.assertEqual(_INTEGRATION_PENDING, {_SVG: _SVG_PENDING})
        self.assertFalse(_INTEGRATION_PENDING[_SVG] & _SVG_INTEGRATED_GROUPS)

    def test_integrated_domains_drops_exactly_the_pending_domains(self) -> None:
        for group in INTEGRATION_GROUPS:
            with self.subTest(group=group):
                expected = (
                    WHOLE_BODY_DOMAINS
                    if group in _SVG_INTEGRATED_GROUPS
                    else tuple(d for d in WHOLE_BODY_DOMAINS if d != _SVG)
                )
                self.assertEqual(integrated_domains(group), expected)
                self.assertEqual(
                    integrated_domains(group, UUID_DOMAINS), tuple(d for d in expected if d in UUID_DOMAINS)
                )

    def test_an_unknown_group_is_a_program_error(self) -> None:
        with self.assertRaises(AssertionError):
            integrated_domains("validat")
        with self.assertRaises(AssertionError):
            reject_pending_domain("validat", _SVG)

    def test_reject_pending_domain_rejects_only_a_pending_domain(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            reject_pending_domain("translate", _SVG)
        self.assertEqual(
            str(ctx.exception),
            f"unknown document type 'svg'; expected one of {', '.join(integrated_domains('translate'))}",
        )
        for group in sorted(_SVG_INTEGRATED_GROUPS):
            with self.subTest(group=group, type=_SVG):
                reject_pending_domain(group, _SVG)
        for group, type_ in (
            ("translate", "req"),
            ("translate", "bogus"),
        ):
            with self.subTest(group=group, type=type_):
                reject_pending_domain(group, type_)

    def test_reject_pending_domain_names_the_given_domain_tuple(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            reject_pending_domain("list_languages", _SVG, LANGUAGE_AWARE_DOMAINS)
        self.assertNotIn("feat", str(ctx.exception))
        self.assertNotIn("svg,", str(ctx.exception))


class TestSvgRegistryEntry(unittest.TestCase):
    """The ``svg`` registry entry (Task 130.100, REQ-001, ACC-018)."""

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.docs_root)}))
        reset_svg_cache()
        self.addCleanup(reset_svg_cache)

    def test_svg_is_registered_directly_after_set(self) -> None:
        self.assertEqual(WHOLE_BODY_DOMAINS[-2:], ("set", _SVG))
        self.assertIn(_SVG, UUID_DOMAINS)
        self.assertIn(_SVG, ALL_DOMAINS)
        self.assertIn(_SVG, LANGUAGE_AWARE_DOMAINS)

    def test_the_adapters_are_the_svg_domain_s_own(self) -> None:
        entry = whole_body_domain(_SVG)

        self.assertEqual(entry.name, _SVG)
        self.assertEqual(entry.suffix, SVG_SUFFIX)
        self.assertIs(entry.base_dir, svg_base_dir)
        self.assertIs(entry.load_by_id, load_svg_by_id)

    def test_iter_paths_lists_only_the_sharded_svg_files(self) -> None:
        base = svg_base_dir()
        shard = base / SAMPLE_ID[:2]
        shard.mkdir(parents=True)
        stored = shard / f"{SAMPLE_ID}-order-flow.svg"
        stored.write_text(document(PLAIN_BODY), encoding="utf-8")
        (shard / "note.md").write_text("# not an svg\n", encoding="utf-8")
        (base / "flat.svg").write_text(document(PLAIN_BODY), encoding="utf-8")

        self.assertEqual(list(whole_body_domain(_SVG).iter_paths(base)), [stored])
        path, doc = whole_body_domain(_SVG).load_by_id(base, SAMPLE_ID)
        self.assertEqual(path, stored)
        self.assertIsInstance(doc, SvgDocument)

    def test_parse_text_accepts_and_ignores_a_language_keyword(self) -> None:
        parse_text = whole_body_domain(_SVG).parse_text
        text = document(PLAIN_BODY)

        self.assertEqual(parse_text(text), parse_text(text, language="de"))
        self.assertEqual(parse_text(text, language=None).frontmatter.id, SAMPLE_ID)
        with self.assertRaises(AssertionError):
            parse_text(PLAIN_BODY, language="de")  # no block: the not-adopted failure, an AssertionError

    def test_the_status_machine_is_registered(self) -> None:
        self.assertIs(_STATUS_TRANSITIONS_BY_TYPE[_SVG], _SVG_STATUS_TRANSITIONS)
        self.assertIs(_STATUS_VOCABULARIES_BY_TYPE[_SVG], _SVG_ALLOWED_STATUSES)

    def test_path_safety_accepts_svg_ids_through_uuid_domains_unchanged(self) -> None:
        validate_id(_SVG, SAMPLE_ID)
        for bad in ("../x", "not-a-uuid", "SVG-" + SAMPLE_ID, SAMPLE_ID.upper(), ""):
            with self.subTest(id=bad):
                with self.assertRaises(ValueError):
                    validate_id(_SVG, bad)


class TestDerivationFromThePendingMapping(unittest.TestCase):
    """A pending domain is absent from each tool's ``Literal``, asserts and behavior (Task 130.110)."""

    def setUp(self) -> None:
        self.parent = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.docs_root = self.parent / "never-created"
        self.enterContext(mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.docs_root)}))

    def assert_untouched(self) -> None:
        self.assertFalse(self.docs_root.exists(), "a rejected type touched the docs directory")

    def test_only_the_integrated_tool_schemas_name_svg(self) -> None:
        schemas = _tool_schemas()
        for tool, group in _TOOL_GROUPS.items():
            with self.subTest(tool=tool):
                enum = schemas[tool]["properties"]["type"]["enum"]
                self.assertNotIn(_SVG, enum)
                self.assertEqual(set(enum), set(integrated_domains(group, ALL_DOMAINS)))
        for tool in sorted(_SVG_INTEGRATED_TOOLS):
            with self.subTest(tool=tool):
                self.assertEqual(schemas[tool]["properties"]["type"]["enum"], list(WHOLE_BODY_DOMAINS))

    def test_the_adapter_tables_leave_out_the_pending_domain(self) -> None:
        for module_name in ("update", "edit", "set_status", "set_classification", "delete"):
            with self.subTest(tool=module_name):
                module = importlib.import_module(f"biz.dfch.specmgr.general.tools.{module_name}")
                self.assertEqual(tuple(module._ADAPTERS), WHOLE_BODY_DOMAINS)
                self.assertEqual(tuple(module._LANGUAGE_ADAPTERS), LANGUAGE_AWARE_DOMAINS)
        validate_module = importlib.import_module("biz.dfch.specmgr.general.tools.validate")
        self.assertIn(_SVG, validate_module._ADAPTERS)
        set_status_module = importlib.import_module("biz.dfch.specmgr.general.tools.set_status")
        self.assertIs(set_status_module._ALLOWED_STATUSES_BY_TYPE[_SVG], _SVG_ALLOWED_STATUSES)
        variants = importlib.import_module("biz.dfch.specmgr.general.tools._language_variants")
        self.assertNotIn(_SVG, variants._ADAPTERS)
        # Task 170.130: the reference graph, list_references and the similarity corpus know svg.
        graph = importlib.import_module("biz.dfch.specmgr.general.tools._reference_graph")
        self.assertIn(_SVG, graph._SOURCE_LOADERS)
        self.assertIn(_SVG, graph._SCAN_READERS)
        self.assertEqual(graph.REFERENCE_GRAPH_DOMAINS, ALL_DOMAINS)
        references = importlib.import_module("biz.dfch.specmgr.general.tools.list_references")
        self.assertEqual(tuple(references._SOURCE_LOADERS), ALL_DOMAINS)
        self.assertEqual(SIMILARITY_DOMAINS, WHOLE_BODY_DOMAINS)

    def test_every_generic_tool_rejects_svg_before_any_filesystem_access(self) -> None:
        from biz.dfch.specmgr.general.tools.check_translation_drift import check_translation_drift
        from biz.dfch.specmgr.general.tools.list_languages import list_languages

        calls = {
            "list_languages": lambda: list_languages(type=_SVG, id=_MISSING_ID),
            "check_translation_drift": lambda: check_translation_drift(type=_SVG, id=_MISSING_ID, language="de"),
        }
        for name, call in calls.items():
            with self.subTest(tool=name):
                with self.assertRaises(ValueError) as ctx:
                    call()
                self.assertIn("unknown document type 'svg'", str(ctx.exception))
                self.assert_untouched()

    def test_the_translate_prompt_leaves_out_svg_and_repair_and_config_name_it(self) -> None:
        from biz.dfch.specmgr.general.prompts.repair import repair
        from biz.dfch.specmgr.general.prompts.translate_artifact import translate_artifact
        from biz.dfch.specmgr.general.resources.config import config_info

        with self.assertRaises(ValueError):
            translate_artifact(_SVG, _MISSING_ID, "de")
        self.assertIn("adopt_svg", repair(_SVG))  # Task 160.110
        self.assertIn(_SVG, config_info().domains)  # Task 160.130
        self.assert_untouched()

    def test_lint_accepts_svg_as_a_type(self) -> None:
        empty = self.parent / "empty"
        empty.mkdir()

        result = CliRunner().invoke(app, ["lint", "--type", _SVG, "--dir", str(empty)])

        self.assertEqual(result.exit_code, 0, result.output)  # Task 160.120
        self.assertIn("summary: linted=0 failed=0 skipped=0", result.output)

    def test_the_registry_lookup_itself_knows_svg(self) -> None:
        # The derivation is per consumer: the registry (and validate) know ``svg`` from Phase 130 on.
        self.assertIs(_domains.whole_body_domain(_SVG).suffix, SVG_SUFFIX)


class TestSimilarityIncludesSvg(SimilarityTestCase):
    """``svg`` files are similarity candidates since ``similarity`` left the pending set (Task 170.130)."""

    def setUp(self) -> None:
        super().setUp()
        reset_svg_cache()
        self.addCleanup(reset_svg_cache)

    def _place_svg_files(self) -> list[Path]:
        """A valid, an invalid-UTF-8 and a truncated ``svg`` file at shard positions, all with corpus words."""
        base = self.docs_root / "svg" / "en"
        texts: list[tuple[str, bytes]] = [
            ("0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c", document(PLAIN_BODY.replace("Order flow", "alpha beta")).encode()),
            ("1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", b"<svg alpha \xff\xfe beta gamma"),
            ("2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e", document(PLAIN_BODY).encode()[:-30] + b" alpha gamma"),
        ]
        result: list[Path] = []
        for id_, data in texts:
            path = base / id_[:2] / f"{id_}-alpha.svg"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            result.append(path)
        return result

    def test_the_default_corpus_holds_the_svg_files(self) -> None:
        paths = self._place_svg_files()
        self.seed_req("Some Doc", "alpha")

        candidates = list(iter_candidate_paths())

        self.assertEqual({domain for domain, _path in candidates}, {"req", _SVG})
        self.assertEqual([path for domain, path in candidates if domain == _SVG], sorted(paths))

    def test_find_similar_text_and_find_related_do_not_raise_and_mark_the_broken_files(self) -> None:
        valid, invalid_utf8, truncated = self._place_svg_files()
        source = self.seed_req("Some Doc", "alpha beta")
        self.seed_req("Other Doc", "alpha")
        fake = self.install_fake()

        text_hits = find_similar_text(query="alpha beta gamma", top_k=100)
        related_hits = find_related(type="req", id=source.id, top_k=100)

        for hits in (text_hits, related_hits):
            svg_hits = {Path(hit.path): hit for hit in hits if hit.type == _SVG}
            self.assertEqual(svg_hits[valid.resolve()].id, "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c")
            self.assertEqual(svg_hits[valid.resolve()].title, "alpha beta")
            for broken in (invalid_utf8, truncated):
                self.assertIsNone(svg_hits[broken.resolve()].id)
                self.assertEqual(svg_hits[broken.resolve()].title, FAILED_TO_PARSE_MARKER)
        # the broken files are embedded from the marker only, never from their raw text
        self.assertNotIn(" alpha gamma", "".join(fake.embed_inputs))
        self.assertNotIn("<svg alpha", "".join(fake.embed_inputs))

    def test_the_startup_warmup_does_not_raise_and_embeds_the_svg_files(self) -> None:
        self._place_svg_files()
        self.seed_req("Some Doc", "alpha")
        fake = self.install_fake()

        warmup_similarity_cache()

        # the req document, the valid and the truncated svg file are embedded and cached; the
        # invalid-UTF-8 file is embedded from the marker but never cached (the shared cache reads text)
        self.assertEqual(fake.embed_calls, 4)
        self.assertEqual(sorted(domain for domain, _path in embedding_cache_singleton._entries), ["req", _SVG, _SVG])

    def test_an_explicit_svg_target_or_source_is_accepted(self) -> None:
        self._place_svg_files()
        self.install_fake()
        source = self.seed_req("Some Doc", "alpha")

        only_svg = find_similar_text(query="alpha", target_types=[_SVG])
        related = find_related(type=_SVG, id="0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c", target_types=["req"])
        mixed = find_related(type="req", id=source.id, target_types=[_SVG])

        self.assertEqual({hit.type for hit in only_svg}, {_SVG})
        self.assertEqual([hit.id for hit in related], [source.id])
        self.assertEqual({hit.type for hit in mixed}, {_SVG})


if __name__ == "__main__":
    unittest.main()
