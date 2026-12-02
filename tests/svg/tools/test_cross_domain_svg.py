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

"""The cross-domain consumers for ``svg`` (feat-275-svg Phase 170, Tasks 170.100 to 170.130).

- ACC-013 (REQ-017): ``find_similar_text`` matches an ``svg`` document on a word of its root ``desc``,
  never on a word of a nested ``title`` or a ``text`` label; the embedding text is the root ``title``,
  the non-bookkeeping frontmatter and the root ``desc``; a truncated or invalid-UTF-8 file is a failed
  hit embedded from the marker only, and the markdown domains' similarity text and ``is_parseable`` are
  unchanged.
- ACC-014 (REQ-018): ``list_references`` on an ``svg`` source scans its text set only; an ``SVG <uuid>``
  reference in a markdown document resolves to the image's root ``title`` and path;
  ``get_reference_diagram`` renders the ``SVG`` stereotype coloured ``Plum``, with ``svg`` as a source
  and as a target, and ``get_reference_diagram_all`` includes the image; a ``set`` accepts an ``SVG`` item.
- ACC-015, the EN-only part (REQ-019): a ``de`` variant is never seen by ``find_related``,
  ``find_similar_text``, ``list_references`` or ``get_reference_diagram(_all)``.
- ACC-018, the ``SVG`` tag part: the tag resolves to the ``svg`` domain.
"""

from __future__ import annotations

from pathlib import Path

from biz.dfch.specmgr.general.models import ReferenceRow
from biz.dfch.specmgr.general.models.reference_graph import _DOMAIN_ORDER, _PALETTE
from biz.dfch.specmgr.general.tools._listing import FAILED_TO_PARSE_MARKER
from biz.dfch.specmgr.general.tools._references import (
    REFERENCE_TYPES,
    find_references,
    resolve_reference,
    source_reference_text,
)
from biz.dfch.specmgr.general.tools._similarity_corpus import candidate_similarity_text, is_parseable
from biz.dfch.specmgr.general.tools._similarity_text import compose_embedding_text, failed_similarity_text, first_h1
from biz.dfch.specmgr.general.tools.find_related import find_related
from biz.dfch.specmgr.general.tools.find_similar_text import find_similar_text
from biz.dfch.specmgr.general.tools.get_reference_diagram import get_reference_diagram
from biz.dfch.specmgr.general.tools.get_reference_diagram_all import get_reference_diagram_all
from biz.dfch.specmgr.general.tools.list_references import list_references
from biz.dfch.specmgr.set.models.v1 import parse_set_body
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter
from biz.dfch.specmgr.svg.tools._cache import reset_svg_cache
from biz.dfch.specmgr.svg.tools.create_svg import create_svg

from ...general.tools._similarity_helpers import SimilarityTestCase
from ..models.v1._fixtures import PLAIN_BODY, SVG_OPEN, document

_SVG = "svg"

#: Ids that name no document (the targets of the references in the nested labels).
_NESTED_TITLE_REQ = "aaaaaaaa-1111-4111-8111-111111111111"
_TEXT_LABEL_REQ = "bbbbbbbb-2222-4222-8222-222222222222"
_COMMENT_REQ = "cccccccc-3333-4333-8333-333333333333"


def _body(title: str, desc: str) -> str:
    """An SVG body with a root ``title`` and ``desc``, a nested ``title``, a ``text`` label and a comment.

    The nested ``title`` holds the word ``beta`` and a ``REQ`` reference, the ``text`` label the word
    ``alpha`` and another one, the comment a third one: none of them is part of the text set.
    """
    result = (
        f"{SVG_OPEN}\n"
        f"  <title>{title}</title>\n"
        f"  <desc>{desc}</desc>\n"
        f"  <!-- REQ {_COMMENT_REQ} -->\n"
        "  <g>\n"
        f"    <title>beta beta nested REQ {_NESTED_TITLE_REQ}</title>\n"
        '    <rect x="1" y="1" width="8" height="8"/>\n'
        f'    <text x="1" y="9">alpha alpha label REQ {_TEXT_LABEL_REQ}</text>\n'
        "  </g>\n"
        "</svg>\n"
    )
    return result


class _SvgCorpusTestCase(SimilarityTestCase):
    """A temporary docs root and feat dir (``SimilarityTestCase``) plus a fresh ``svg`` read cache."""

    def setUp(self) -> None:
        super().setUp()
        reset_svg_cache()
        self.addCleanup(reset_svg_cache)

    def create_svg_doc(self, title: str, desc: str) -> SvgFrontmatter:
        """Create an EN ``svg`` document through ``create_svg`` and return its frontmatter."""
        result = create_svg(_body(title, desc))
        assert isinstance(result, SvgFrontmatter), result
        return result

    def svg_path(self, id_: str, language: str = "en") -> Path:
        """The one stored file of ``id_`` in ``language``."""
        matches = sorted((self.docs_root / _SVG / language).rglob(f"{id_}-*.svg"))
        assert len(matches) == 1, matches
        result = matches[0]
        return result

    def place_broken(self, id_: str, data: bytes) -> Path:
        """Write ``data`` as a stored EN ``svg`` file at the shard position of ``id_``."""
        path = self.docs_root / _SVG / "en" / id_[:2] / f"{id_}-broken.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        result = path
        return result


class TestSvgSimilarityText(_SvgCorpusTestCase):
    """``candidate_similarity_text`` and ``is_parseable`` for ``svg`` and the markdown domains (Task 170.110)."""

    def test_the_embedding_text_is_title_frontmatter_and_desc(self) -> None:
        text = document(_body("Order flow", "gamma gamma described"))

        result = candidate_similarity_text(_SVG, text)

        self.assertEqual(result.title, "Order flow")
        self.assertEqual(result.id_, "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c")
        self.assertEqual(result.status, "draft")
        self.assertEqual(result.embedding_text, "Order flow\ngamma gamma described")
        for absent in ("beta", "alpha", "nested", "label", "REQ", "<svg", "specmgr"):
            self.assertNotIn(absent, result.embedding_text)

    def test_non_bookkeeping_frontmatter_fields_are_embedded(self) -> None:
        text = document(_body("Order flow", "gamma"))
        text = text.replace("classification: null", "classification: internal")

        result = candidate_similarity_text(_SVG, text)

        self.assertEqual(
            result.embedding_text,
            compose_embedding_text("Order flow", {"classification": "internal"}, "gamma"),
        )

    def test_an_image_without_desc_embeds_title_and_frontmatter_only(self) -> None:
        body = PLAIN_BODY.replace("  <desc>How an order moves through the shop.</desc>\n", "")

        result = candidate_similarity_text(_SVG, document(body))

        self.assertEqual(result.embedding_text, "Order flow\n")

    def test_every_failure_is_the_marker_only_candidate(self) -> None:
        valid = document(_body("Order flow", "gamma"))
        for name, text in (
            ("truncated", valid[:-30]),
            ("no block", _body("Order flow", "gamma")),
            ("bad yaml", valid.replace("status: draft", "status: [draft")),
            ("bad value", valid.replace("status: draft", "status: bogus")),
            ("not xml", "alpha beta gamma"),
            ("markdown", "---\nid: x\n---\n# Title\n"),
        ):
            with self.subTest(case=name):
                result = candidate_similarity_text(_SVG, text)
                self.assertEqual(result, failed_similarity_text(FAILED_TO_PARSE_MARKER))
                self.assertEqual(result.embedding_text, FAILED_TO_PARSE_MARKER)
                self.assertIsNone(result.id_)
                self.assertFalse(is_parseable(_SVG, text))
        self.assertTrue(is_parseable(_SVG, valid))

    def test_the_markdown_similarity_text_and_is_parseable_are_unchanged(self) -> None:
        req = self.seed_req("Some Doc", "alpha beta")
        path = self.path_for_id("req", req.id)
        text = path.read_text(encoding="utf-8")
        import frontmatter

        body = frontmatter.loads(text).content

        result = candidate_similarity_text("req", text)

        self.assertEqual(result.title, "Some Doc")
        self.assertEqual(result.embedding_text, compose_embedding_text(first_h1(body) or "", req.model_dump(), body))
        self.assertTrue(is_parseable("req", text))
        broken = "---\nid: [\n---\n# Broken\n"
        self.assertEqual(candidate_similarity_text("req", broken), failed_similarity_text(broken))
        self.assertFalse(is_parseable("req", broken))


class TestSvgSimilaritySearch(_SvgCorpusTestCase):
    """ACC-013: the text set decides the match; broken files never make a tool or the warmup raise."""

    def test_find_similar_text_matches_the_desc_but_not_a_nested_title_or_a_text_label(self) -> None:
        doc = self.create_svg_doc("Order flow", "gamma gamma")
        self.install_fake()

        desc_hits = find_similar_text(query="gamma", top_k=10)
        nested_hits = find_similar_text(query="beta", top_k=10)
        label_hits = find_similar_text(query="alpha", top_k=10)

        self.assertEqual([(hit.type, hit.id) for hit in desc_hits], [(_SVG, doc.id)])
        self.assertGreater(desc_hits[0].score, 0.99)
        self.assertEqual(desc_hits[0].title, "Order flow")
        self.assertEqual(Path(desc_hits[0].path), self.svg_path(doc.id).resolve())
        for hits in (nested_hits, label_hits):
            self.assertEqual([hit.score for hit in hits if hit.type == _SVG], [0.0])

    def test_find_related_from_and_to_an_svg_document(self) -> None:
        doc = self.create_svg_doc("Order flow", "gamma")
        req = self.seed_req("Some Doc", "gamma")
        self.install_fake()

        from_svg = find_related(type=_SVG, id=doc.id, top_k=10)
        to_svg = find_related(type="req", id=req.id, top_k=10)

        self.assertEqual([(hit.type, hit.id) for hit in from_svg], [("req", req.id)])
        self.assertEqual([(hit.type, hit.id) for hit in to_svg], [(_SVG, doc.id)])

    def test_a_truncated_and_an_invalid_utf8_file_are_failed_hits_embedded_from_the_marker(self) -> None:
        valid = document(_body("Order flow", "gamma"))
        truncated = self.place_broken("1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", valid.encode()[:-40] + b" gamma gamma")
        invalid = self.place_broken("2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e", b"<svg gamma \xff\xfe gamma")
        req = self.seed_req("Some Doc", "gamma")
        fake = self.install_fake()

        for hits in (find_similar_text(query="gamma", top_k=10), find_related(type="req", id=req.id, top_k=10)):
            with self.subTest(hits=hits):
                failed = {Path(hit.path): hit for hit in hits if hit.type == _SVG}
                self.assertEqual(set(failed), {truncated.resolve(), invalid.resolve()})
                for hit in failed.values():
                    self.assertIsNone(hit.id)
                    self.assertEqual(hit.title, FAILED_TO_PARSE_MARKER)
                    self.assertEqual(hit.status, FAILED_TO_PARSE_MARKER)
                    self.assertEqual(hit.score, 0.0)
        svg_inputs = [text for text in fake.embed_inputs if "gamma" not in text or text == FAILED_TO_PARSE_MARKER]
        self.assertIn(FAILED_TO_PARSE_MARKER, svg_inputs)
        self.assertFalse(any("<svg" in text for text in fake.embed_inputs))
        # Task 250.130 (G5): the direct assertion, per broken file -- the embedding text the cache stored
        # for it is exactly the marker (never its raw text, which holds "gamma")
        from biz.dfch.specmgr.general.tools._embedding_cache import _cache as embedding_cache

        entry = embedding_cache._entries.get((_SVG, truncated.resolve()))  # pylint: disable=protected-access
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry[2].embedding_text, FAILED_TO_PARSE_MARKER)
        self.assertIsNone(entry[2].id_)
        # the invalid-UTF-8 file is not cached (it has no text): every embedded document input is the req
        # document's own text or the marker -- no input carries either broken file's raw text
        req_text = candidate_similarity_text("req", self.path_for_id("req", req.id).read_text(encoding="utf-8"))
        self.assertEqual(set(fake.embed_inputs), {req_text.embedding_text, FAILED_TO_PARSE_MARKER})

    def test_a_broken_candidate_s_embedding_text_is_the_marker(self) -> None:
        # Task 250.130 (G5): the per-candidate entry point, directly
        valid = document(_body("Order flow", "gamma"))
        for name, text in (("truncated", valid[:-40] + " gamma gamma"), ("block-less", _body("Order flow", "gamma"))):
            with self.subTest(case=name):
                result = candidate_similarity_text(_SVG, text)

                self.assertEqual(result.embedding_text, FAILED_TO_PARSE_MARKER)
                self.assertEqual(result.title, FAILED_TO_PARSE_MARKER)
                self.assertEqual(result.status, FAILED_TO_PARSE_MARKER)
                self.assertIsNone(result.id_)
        self.assertNotEqual(candidate_similarity_text(_SVG, valid).embedding_text, FAILED_TO_PARSE_MARKER)

    def test_the_warmup_does_not_raise_with_broken_svg_files(self) -> None:
        from biz.dfch.specmgr.general.tools._embedding_cache import _cache as embedding_cache
        from biz.dfch.specmgr.general.tools._similarity_search import warmup_similarity_cache

        self.create_svg_doc("Order flow", "gamma")
        self.place_broken("1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", b"<svg")
        self.place_broken("2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e", b"<svg \xff")
        fake = self.install_fake()

        with self.assertNoLogs("biz.dfch.specmgr.general.tools._similarity_search", level="WARNING"):
            warmup_similarity_cache()

        self.assertEqual(fake.embed_calls, 3)
        self.assertEqual([domain for domain, _path in embedding_cache._entries], [_SVG, _SVG])

    def test_an_invalid_utf8_markdown_file_still_raises(self) -> None:
        req = self.seed_req("Some Doc", "gamma")
        path = self.path_for_id("req", req.id)
        (path.parent / "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c-x.md").write_bytes(b"# x \xff gamma")
        self.install_fake()

        with self.assertRaises(UnicodeDecodeError):
            find_similar_text(query="gamma")


class TestSvgReferences(_SvgCorpusTestCase):
    """ACC-014 and ACC-018 (the tag part): ``list_references`` for ``svg`` sources and targets."""

    def test_the_svg_tag_resolves_to_the_svg_domain(self) -> None:
        self.assertIn(_SVG, REFERENCE_TYPES)
        self.assertEqual(
            find_references("SVG 0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c and svg-0F3A9C1E-5B7D-4E2A-9C41-7D1E2F3A4B5C"),
            [(_SVG, "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c")] * 2,
        )
        row = resolve_reference(_SVG, "5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b")
        self.assertIsNone(row.title)
        self.assertIsNone(row.path)
        self.assertIn("5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b", row.error or "")

    def test_list_references_on_an_svg_scans_the_root_desc_only(self) -> None:
        req = self.seed_req("Some Doc", "gamma")
        doc = self.create_svg_doc("Order flow", f"Implements REQ {req.id} and REQ {req.id} again.")

        result = list_references(type=_SVG, id=doc.id)

        self.assertEqual(result.total, 1)
        self.assertEqual(result.error_count, 0)
        row = result.results[0]
        self.assertEqual((row.type, row.id, row.title), ("req", req.id, "Some Doc"))
        self.assertEqual(Path(row.path or ""), self.path_for_id("req", req.id).resolve())

    def test_a_reference_in_the_root_title_is_found_too(self) -> None:
        req = self.seed_req("Some Doc", "gamma")
        doc = self.create_svg_doc(f"Flow of REQ {req.id}", "No reference here.")

        result = list_references(type=_SVG, id=doc.id)

        self.assertEqual([(row.type, row.id) for row in result.results], [("req", req.id)])

    def test_source_reference_text_is_the_text_set_for_svg_and_the_body_for_markdown(self) -> None:
        doc = self.create_svg_doc("Order flow", "gamma")
        req = self.seed_req("Some Doc", "gamma")

        self.assertEqual(source_reference_text(_SVG, self.svg_path(doc.id)), "Order flow\ngamma")
        md_text = source_reference_text("req", self.path_for_id("req", req.id))
        self.assertTrue(md_text.startswith("# Some Doc\n"))
        self.assertNotIn("---", md_text.splitlines()[0])

    def test_an_svg_reference_in_markdown_resolves_to_the_svg_title_and_path(self) -> None:
        doc = self.create_svg_doc("Order flow", "gamma")
        note = self.seed_txt("Note", f"See SVG {doc.id} and svg-{doc.id.upper()} again.")

        result = list_references(type="txt", id=note.id)

        self.assertEqual(
            result.results,
            [ReferenceRow(type=_SVG, id=doc.id, title="Order flow", path=str(self.svg_path(doc.id).resolve()))],
        )

    def test_a_missing_svg_target_is_a_not_found_row(self) -> None:
        note = self.seed_txt("Note", "See SVG 5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b.")

        result = list_references(type="txt", id=note.id)

        self.assertEqual(result.error_count, 1)
        self.assertIsNone(result.results[0].title)

    def test_a_set_accepts_an_svg_item(self) -> None:
        doc = self.create_svg_doc("Order flow", "gamma")
        text = f"# A bundle\n\n## Description\n\nThe images.\n\n## Items\n\n- SVG {doc.id}: Order flow\n"

        parsed = parse_set_body(text)

        self.assertEqual(parsed.items.items[0].text, f"SVG {doc.id}: Order flow")


class TestSvgReferenceGraph(_SvgCorpusTestCase):
    """ACC-014: the ``SVG`` stereotype coloured ``Plum``, ``svg`` after ``set``, ``svg`` as source and target."""

    def test_domain_order_and_palette(self) -> None:
        self.assertEqual(len(_DOMAIN_ORDER), 15)
        self.assertEqual(_DOMAIN_ORDER[-2:], ("set", _SVG))
        self.assertEqual(_PALETTE[-3:], (("SET", "Wheat"), ("SVG", "Plum"), ("UNRESOLVED", "DarkRed")))

    def test_an_svg_source_renders_with_the_svg_stereotype(self) -> None:
        req = self.seed_req("Some Doc", "gamma")
        doc = self.create_svg_doc("Order flow", f"Implements REQ {req.id}.")

        rendered = get_reference_diagram(type=_SVG, id=doc.id)

        assert isinstance(rendered, str), rendered
        self.assertIn("  backgroundColor<<SVG>> Plum\n", rendered)
        self.assertIn(f'component "SVG" {{\ncomponent "Order flow" as [SVG-{doc.id}] <<SVG>>\n}}', rendered)
        self.assertIn(f"[SVG-{doc.id}] --> [REQ-{req.id}]", rendered)
        for absent in (_NESTED_TITLE_REQ, _TEXT_LABEL_REQ, _COMMENT_REQ):
            self.assertNotIn(absent, rendered)

    def test_an_svg_target_and_the_reverse_pass(self) -> None:
        doc = self.create_svg_doc("Order flow", "gamma")
        note = self.seed_txt("Note", f"See SVG {doc.id}.")

        forward = get_reference_diagram(type="txt", id=note.id)
        reverse = get_reference_diagram(type=_SVG, id=doc.id, reverse=True)

        assert isinstance(forward, str) and isinstance(reverse, str)
        self.assertIn(f'component "Order flow" as [SVG-{doc.id}] <<SVG>>', forward)
        self.assertIn(f"[TXT-{note.id}] --> [SVG-{doc.id}]", forward)
        self.assertIn(f"[TXT-{note.id}] --> [SVG-{doc.id}]", reverse)

    def test_the_registry_graph_holds_the_svg_node_and_skips_a_broken_file(self) -> None:
        req = self.seed_req("Some Doc", "gamma")
        doc = self.create_svg_doc("Order flow", f"Implements REQ {req.id}.")
        self.place_broken("1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", f"<svg><desc>REQ {req.id}</desc>".encode())

        rendered = get_reference_diagram_all()

        self.assertIn(f"[SVG-{doc.id}] --> [REQ-{req.id}]", rendered)
        self.assertNotIn("1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", rendered)
        self.assertLess(rendered.index('component "REQ" {'), rendered.index('component "SVG" {'))

    def test_a_broken_svg_source_is_a_parse_failure_result(self) -> None:
        from biz.dfch.specmgr.general.models import ParseFailureResult

        path = self.place_broken("1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", b"<svg")

        result = get_reference_diagram(type=_SVG, id="1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d")

        self.assertIsInstance(result, ParseFailureResult)
        assert isinstance(result, ParseFailureResult)
        self.assertEqual(Path(result.path), path.resolve())


class TestEnOnlyConsumersNeverSeeAnSvgVariant(_SvgCorpusTestCase):
    """ACC-015, the EN-only part (REQ-019): a ``de`` variant is invisible to the EN-only consumers."""

    def setUp(self) -> None:
        super().setUp()
        self.req = self.seed_req("Some Doc", "alpha")
        self.doc = self.create_svg_doc("Order flow", f"gamma REQ {self.req.id}")
        variant = create_svg(
            _body("Bestellablauf", f"beta beta REQ {self.req.id} TXT 5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b"),
            id=self.doc.id,
            language="de",
        )
        assert isinstance(variant, SvgFrontmatter), variant
        self.en_path = self.svg_path(self.doc.id).resolve()
        self.de_path = self.svg_path(self.doc.id, "de").resolve()
        self.assertNotEqual(self.en_path, self.de_path)
        self.assertEqual(self.en_path.name, self.de_path.name)

    def test_the_similarity_tools_see_the_en_document_only(self) -> None:
        self.install_fake()

        hits = find_similar_text(query="beta", top_k=100) + find_related(type="req", id=self.req.id, top_k=100)

        svg_paths = {Path(hit.path) for hit in hits if hit.type == _SVG}
        self.assertEqual(svg_paths, {self.en_path})
        self.assertTrue(all(hit.title == "Order flow" for hit in hits if hit.type == _SVG))

    def test_list_references_reads_and_resolves_the_en_document_only(self) -> None:
        note = self.seed_txt("Note", f"See SVG {self.doc.id}.")

        source_rows = list_references(type=_SVG, id=self.doc.id).results
        target_rows = list_references(type="txt", id=note.id).results

        self.assertEqual([(row.type, row.id) for row in source_rows], [("req", self.req.id)])  # the EN desc
        self.assertEqual([(row.title, row.path) for row in target_rows], [("Order flow", str(self.en_path))])

    def test_the_reference_diagrams_see_the_en_document_only(self) -> None:
        scoped = get_reference_diagram(type=_SVG, id=self.doc.id, reverse=True)
        registry = get_reference_diagram_all()

        for rendered in (scoped, registry):
            assert isinstance(rendered, str), rendered
            self.assertIn('component "Order flow"', rendered)
            self.assertNotIn("Bestellablauf", rendered)
            self.assertNotIn("5b0e8a43-2c1d-4f6e-9a7b-3c4d5e6f7a8b", rendered)
