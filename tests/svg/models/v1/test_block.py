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

"""Tests for the specmgr block and the body of ``svg`` (REQ-003 to REQ-005, REQ-008, REQ-009; ACC-002, ACC-003).

The corpus tests run over every file of ``tests/fixtures/svg/corpus/`` and check the two
properties of a write: P1 (``split(compose_edit(body, frontmatter)[0]) == (frontmatter, body)``) and
P2 (a write changes no character of the body, also compared as canonical XML). A "write" here is
``split`` followed by ``compose_edit``, which is what every specmgr write does to a stored file
(the text-only wrappers ``compose``/``insert_title``/``discard_block`` were removed in Task 250.140;
their tests run on the ``*_edit`` variants).
"""

from __future__ import annotations

import io
import unittest
from xml.etree import ElementTree

from biz.dfch.specmgr.svg.models.v1._block import (
    NOT_ADOPTED_MESSAGE,
    compose_edit,
    insert_title_edit,
    locate,
    render_block,
    split,
)
from biz.dfch.specmgr.svg.models.v1._errors import (
    SvgBlockError,
    SvgNotAdoptedError,
    SvgRootError,
    SvgSyntaxError,
    SvgTitleError,
)

from ._fixtures import (
    ATTACKS,
    CORPUS,
    PLAIN_BODY,
    SAMPLE_FRONTMATTER,
    SVG_OPEN,
    corpus_files,
    raw_block,
    read_fixture,
)

_BLOCK = render_block(SAMPLE_FRONTMATTER)
_CANONICAL = "\n" + _BLOCK


def _write(text: str) -> str:
    """Do what a specmgr write does to a stored file: remove the block, insert the canonical one."""
    frontmatter, body = split(text)
    result = compose_edit(body, frontmatter)[0]
    return result


def _canonical_xml(text: str) -> str:
    """Return the canonical XML (C14N 2.0) of ``text``."""
    result = ElementTree.canonicalize(from_file=io.BytesIO(text.encode("utf-8")))
    return result


def _xml_escape(text: str) -> str:
    result = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return result


def _as_escaped_text(written: str) -> str:
    """Rewrite the canonical block as escaped character data (what `xmllint --nocdata` does)."""
    escaped = f'<metadata id="specmgr">{_xml_escape(chr(10) + SAMPLE_FRONTMATTER + chr(10))}</metadata>'
    assert _BLOCK in written
    result = written.replace(_BLOCK, escaped)
    return result


def _as_moved(written: str) -> str:
    """Move the canonical block to the end of the root element."""
    assert _CANONICAL in written
    without = written.replace(_CANONICAL, "", 1)
    at = without.rindex("</svg>")
    result = without[:at] + _BLOCK + without[at:]
    return result


def _as_pretty_printed(written: str) -> str:
    """Indent the block and put line breaks around its CDATA section (what a formatter does)."""
    pretty = f'\n  <metadata id="specmgr">\n    <![CDATA[\n{SAMPLE_FRONTMATTER}\n]]>\n  </metadata>\n'
    assert _CANONICAL in written
    result = written.replace(_CANONICAL, pretty, 1)
    return result


_REWRITERS = {
    "escaped": _as_escaped_text,
    "moved": _as_moved,
    "pretty-printed": _as_pretty_printed,
}


class TestCorpusRoundTrip(unittest.TestCase):
    """ACC-002: the two properties of a write over the fixture corpus."""

    def test_the_corpus_holds_the_real_exports_and_the_input_forms(self) -> None:
        folders = {path.parent.name for path in corpus_files()}

        self.assertEqual(folders, {"structurizr-c4plantuml", "structurizr-plantuml", "plantuml", "forms"})
        self.assertEqual(len(list((CORPUS / "structurizr-c4plantuml").glob("*.svg"))), 4)
        self.assertEqual(len(list((CORPUS / "structurizr-plantuml").glob("*.svg"))), 8)
        self.assertEqual(len(list((CORPUS / "plantuml").glob("*.svg"))), 8)
        self.assertGreaterEqual(len(list((CORPUS / "forms").glob("*.svg"))), 16)

    def test_p1_split_gives_back_exactly_what_was_composed(self) -> None:
        for path in corpus_files():
            with self.subTest(file=path.name):
                body = read_fixture(path)

                written = compose_edit(body, SAMPLE_FRONTMATTER)[0]

                self.assertEqual(split(written), (SAMPLE_FRONTMATTER, body))

    def test_the_block_is_written_in_the_canonical_form_as_the_first_child_of_the_root(self) -> None:
        for path in corpus_files():
            with self.subTest(file=path.name):
                body = read_fixture(path)
                root_start_tag_end = locate(body).root_start_tag_end

                written = compose_edit(body, SAMPLE_FRONTMATTER)[0].encode("utf-8")

                expected = body.encode("utf-8")
                self.assertEqual(written[:root_start_tag_end], expected[:root_start_tag_end])
                self.assertTrue(written[root_start_tag_end:].startswith(_CANONICAL.encode("utf-8")))
                self.assertEqual(
                    written[root_start_tag_end + len(_CANONICAL.encode("utf-8")) :], expected[root_start_tag_end:]
                )

    def test_p2_a_write_changes_no_character_of_the_body(self) -> None:
        for path in corpus_files():
            with self.subTest(file=path.name):
                body = read_fixture(path)
                written = compose_edit(body, SAMPLE_FRONTMATTER)[0]

                rewritten = _write(written)

                self.assertEqual(rewritten, written)
                self.assertEqual(split(rewritten)[1], body)
                self.assertEqual(_canonical_xml(split(rewritten)[1]), _canonical_xml(body))

    def test_a_write_replaces_the_frontmatter_and_nothing_else(self) -> None:
        other = SAMPLE_FRONTMATTER.replace("status: draft", "status: review")
        for path in corpus_files():
            with self.subTest(file=path.name):
                body = read_fixture(path)
                written = compose_edit(body, SAMPLE_FRONTMATTER)[0]

                rewritten = compose_edit(split(written)[1], other)[0]

                self.assertEqual(split(rewritten), (other, body))

    def test_one_write_normalizes_a_rewritten_block_and_a_second_write_changes_nothing(self) -> None:
        for path in corpus_files():
            body = read_fixture(path)
            written = compose_edit(body, SAMPLE_FRONTMATTER)[0]
            for name, rewrite in _REWRITERS.items():
                with self.subTest(file=path.name, rewriter=name):
                    variant = rewrite(written)
                    self.assertNotEqual(variant, written)
                    frontmatter, variant_body = split(variant)
                    self.assertEqual(frontmatter, SAMPLE_FRONTMATTER)

                    first = _write(variant)
                    second = _write(first)

                    # The block is in the canonical form at the canonical place.
                    self.assertEqual(first, compose_edit(variant_body, SAMPLE_FRONTMATTER)[0])
                    at = locate(first).root_start_tag_end
                    self.assertTrue(first.encode("utf-8")[at:].startswith(_CANONICAL.encode("utf-8")))
                    self.assertEqual(first.count('id="specmgr"'), 1)
                    # P1 on the result, P2 against the body before the write, and stability.
                    self.assertEqual(split(first), (SAMPLE_FRONTMATTER, variant_body))
                    self.assertEqual(_canonical_xml(split(first)[1]), _canonical_xml(variant_body))
                    self.assertEqual(second, first)

    def test_an_escaped_or_moved_block_leaves_the_original_body(self) -> None:
        for path in corpus_files():
            body = read_fixture(path)
            written = compose_edit(body, SAMPLE_FRONTMATTER)[0]
            for name in ("escaped", "moved"):
                with self.subTest(file=path.name, rewriter=name):
                    self.assertEqual(_write(_REWRITERS[name](written)), written)

    def test_a_pretty_printed_block_leaves_a_body_that_differs_in_whitespace_only(self) -> None:
        body = read_fixture(CORPUS / "forms" / "plain.svg")
        variant = _as_pretty_printed(compose_edit(body, SAMPLE_FRONTMATTER)[0])

        variant_body = split(variant)[1]

        self.assertNotEqual(variant_body, body)
        self.assertEqual("".join(variant_body.split()), "".join(body.split()))


class TestLocate(unittest.TestCase):
    """Tests for ``locate``: the root form and the root title and desc."""

    def test_title_is_the_first_root_title_with_all_its_character_data(self) -> None:
        cases = {
            # An attack sample since feat-275-svg Task 220.100 (a `title` holds text only); `locate` still reads it.
            ATTACKS / "title-with-markup.svg": "Flow of orders",
            CORPUS / "forms" / "title-with-escaped-markup.svg": "Flow <of> orders",
            CORPUS / "forms" / "title-not-first.svg": "Late title",
            CORPUS / "forms" / "plain.svg": "Plain image",
            CORPUS / "forms" / "crlf.svg": "CRLF",
            CORPUS / "forms" / "bom.svg": "With BOM",
        }
        for path, expected in cases.items():
            with self.subTest(file=path.name):
                self.assertEqual(locate(read_fixture(path)).title_text, expected)

    def test_a_nested_title_is_not_the_artifact_title(self) -> None:
        located = locate(read_fixture(CORPUS / "forms" / "title-nested-only.svg"))

        self.assertIsNone(located.title)
        self.assertIsNone(located.title_text)

    def test_only_the_first_root_title_counts(self) -> None:
        text = f"{SVG_OPEN}<title> First\n one </title><title>Second</title></svg>"

        self.assertEqual(locate(text).title_text, "First one")

    def test_a_title_in_another_namespace_is_not_the_artifact_title(self) -> None:
        text = f'{SVG_OPEN}<x:title xmlns:x="urn:example">Other</x:title></svg>'

        self.assertIsNone(locate(text).title)

    def test_desc_is_the_first_root_desc_whitespace_normalized(self) -> None:
        located = locate(read_fixture(CORPUS / "forms" / "desc-only.svg"))

        self.assertEqual(located.desc_text, "Version 1.2 of the order flow. Drawn by hand.")
        self.assertIsNone(locate(read_fixture(CORPUS / "forms" / "plain.svg")).desc_text)

    def test_an_empty_root_title_is_located_with_empty_text(self) -> None:
        for title in ("<title/>", "<title></title>", "<title> \n </title>"):
            with self.subTest(title=title):
                self.assertEqual(locate(f"{SVG_OPEN}{title}</svg>").title_text, "")

    def test_a_greater_than_sign_in_a_root_attribute_does_not_end_the_start_tag(self) -> None:
        body = read_fixture(CORPUS / "forms" / "attribute-with-gt.svg")

        located = locate(body)

        self.assertEqual(body.encode("utf-8")[: located.root_start_tag_end].decode("utf-8").count("\n"), 0)
        self.assertTrue(body[: located.root_start_tag_end].endswith('data-note="a > b">'))

    def test_a_prefixed_root_is_rejected_with_the_fix(self) -> None:
        text = '<svg:svg xmlns:svg="http://www.w3.org/2000/svg"><svg:title>a</svg:title></svg:svg>'

        with self.assertRaises(SvgRootError) as ctx:
            locate(text)

        self.assertIn("namespace prefix (`svg:svg`)", str(ctx.exception))
        self.assertIn('fix: declare `xmlns="http://www.w3.org/2000/svg"` on the root', str(ctx.exception))

    def test_a_self_closing_root_is_rejected_with_the_fix(self) -> None:
        with self.assertRaises(SvgRootError) as ctx:
            locate('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>')

        self.assertIn("empty-element tag", str(ctx.exception))
        self.assertIn("fix: write the root with a start tag and an end tag", str(ctx.exception))

    def test_a_non_svg_root_is_rejected_with_the_fix(self) -> None:
        with self.assertRaises(SvgRootError) as ctx:
            locate('<html xmlns="http://www.w3.org/1999/xhtml"><body/></html>')

        self.assertIn("the root element is `html` in the namespace `http://www.w3.org/1999/xhtml`", str(ctx.exception))
        self.assertIn("fix: export the image as SVG", str(ctx.exception))

    def test_an_svg_root_in_the_wrong_namespace_is_rejected(self) -> None:
        for text, where in (
            ("<svg><title>a</title></svg>", "in no namespace"),
            ('<svg xmlns="http://www.w3.org/2000/SVG"><title>a</title></svg>', "`http://www.w3.org/2000/SVG`"),
            ('<svg xmlns="urn:example:not-svg"><title>a</title></svg>', "`urn:example:not-svg`"),
        ):
            with self.subTest(text=text):
                with self.assertRaises(SvgRootError) as ctx:
                    locate(text)

                self.assertIn(where, str(ctx.exception))
                self.assertIn("not `svg` in the SVG namespace", str(ctx.exception))

    def test_a_truncated_file_is_a_syntax_error_with_line_and_column(self) -> None:
        text = PLAIN_BODY[: PLAIN_BODY.index("<rect")]

        with self.assertRaises(SvgSyntaxError) as ctx:
            locate(text)

        message = str(ctx.exception)
        self.assertIn("not well-formed XML: no element found", message)
        self.assertIn("(file line 4)", message)
        self.assertIn("fix: export the image again", message)
        self.assertIsNotNone(ctx.exception.__cause__)

    def test_text_that_is_not_xml_is_a_syntax_error(self) -> None:
        for text in ("", "   ", "not xml at all", "<svg", f"{SVG_OPEN}<a></b></svg>", f"{SVG_OPEN}\x01</svg>"):
            with self.subTest(text=text):
                with self.assertRaises(SvgSyntaxError):
                    locate(text)


class TestSplit(unittest.TestCase):
    """Tests for ``split``: the block by its XML meaning and its rejections (ACC-003)."""

    def test_cdata_and_escaped_character_data_give_the_same_frontmatter(self) -> None:
        frontmatter = SAMPLE_FRONTMATTER.replace("classification: null", "classification: a < b & c > d")
        as_cdata = raw_block(f"<![CDATA[\n{frontmatter}\n]]>")
        as_escaped = raw_block(_xml_escape(f"\n{frontmatter}\n"))
        as_mixed = raw_block(f"\n<![CDATA[{frontmatter[:20]}]]>{_xml_escape(frontmatter[20:])}\n")

        self.assertEqual(split(as_cdata)[0], frontmatter)
        self.assertEqual(split(as_escaped)[0], frontmatter)
        self.assertEqual(split(as_mixed)[0], frontmatter)
        self.assertEqual(split(as_cdata)[1], split(as_escaped)[1])

    def test_whitespace_around_the_yaml_is_ignored(self) -> None:
        text = raw_block(f"\n\n   \t<![CDATA[\n\n{SAMPLE_FRONTMATTER}\n\n ]]>  \n")

        self.assertEqual(split(text)[0], SAMPLE_FRONTMATTER)

    def test_the_block_may_be_at_any_position(self) -> None:
        nested = f"{SVG_OPEN}<title>a</title><g><g>{_BLOCK}</g></g><rect/></svg>"
        last = f"{SVG_OPEN}<title>a</title><rect/>{_BLOCK}</svg>"

        self.assertEqual(split(nested), (SAMPLE_FRONTMATTER, f"{SVG_OPEN}<title>a</title><g><g></g></g><rect/></svg>"))
        self.assertEqual(split(last), (SAMPLE_FRONTMATTER, f"{SVG_OPEN}<title>a</title><rect/></svg>"))

    def test_only_a_line_break_directly_after_the_root_start_tag_is_removed_with_the_block(self) -> None:
        canonical = f"{SVG_OPEN}\n{_BLOCK}<title>a</title></svg>"
        no_break = f"{SVG_OPEN}{_BLOCK}<title>a</title></svg>"
        indented = f"{SVG_OPEN}\n  {_BLOCK}<title>a</title></svg>"
        later = f"{SVG_OPEN}<title>a</title>\n{_BLOCK}</svg>"

        self.assertEqual(split(canonical)[1], f"{SVG_OPEN}<title>a</title></svg>")
        self.assertEqual(split(no_break)[1], f"{SVG_OPEN}<title>a</title></svg>")
        self.assertEqual(split(indented)[1], f"{SVG_OPEN}\n  <title>a</title></svg>")
        self.assertEqual(split(later)[1], f"{SVG_OPEN}<title>a</title>\n</svg>")

    def test_a_self_closing_block_is_located_by_its_own_tag(self) -> None:
        text = f'{SVG_OPEN}<metadata id="specmgr"/><title>a</title></svg>'

        self.assertEqual(split(text), ("", f"{SVG_OPEN}<title>a</title></svg>"))

    def test_a_file_without_a_block_is_not_adopted(self) -> None:
        for body in (PLAIN_BODY, f'{SVG_OPEN}<metadata id="other">x</metadata><title>a</title></svg>'):
            with self.subTest(body=body):
                with self.assertRaises(SvgNotAdoptedError) as ctx:
                    split(body)

                self.assertEqual(str(ctx.exception), NOT_ADOPTED_MESSAGE)

    def test_the_not_adopted_message_names_adopt_svg_in_general_words(self) -> None:
        self.assertIn("call `adopt_svg` with this file's own path", NOT_ADOPTED_MESSAGE)
        self.assertIn("the id from its file name", NOT_ADOPTED_MESSAGE)
        self.assertNotIn("/", NOT_ADOPTED_MESSAGE.replace("adopt_svg", ""))

    def test_two_blocks_are_rejected_with_the_fix(self) -> None:
        text = f"{SVG_OPEN}\n{_BLOCK}\n<title>a</title>\n{_BLOCK}\n</svg>"

        with self.assertRaises(SvgBlockError) as ctx:
            split(text)

        message = str(ctx.exception)
        self.assertIn("the file has 2 specmgr blocks", message)
        # feat-275-svg Task 200.130 (review 2 S2): every line is named once
        self.assertIn('id="specmgr"; the other on line 2) (file line 14); fix: keep the one block', message)

    def test_several_blocks_name_every_line_once(self) -> None:
        # feat-275-svg Task 200.130 (review 2 S2): before, two blocks on line 3 read "lines 3, 3) (file line 3)"
        cases = {
            "both on one line": (
                f'{SVG_OPEN}\n<title>a</title>\n<metadata id="specmgr"/><metadata id="specmgr"/>\n</svg>',
                'id="specmgr") (file line 3)',
            ),
            "three blocks": (
                f"{SVG_OPEN}\n{_BLOCK}\n<title>a</title>\n{_BLOCK}\n{_BLOCK}\n</svg>",
                'id="specmgr"; the others on lines 2, 25) (file line 14)',
            ),
        }
        for name, (text, expected) in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(SvgBlockError) as ctx:
                    split(text)

                message = str(ctx.exception)
                self.assertIn(expected, message)
                self.assertNotIn("lines 3, 3", message)

    def test_another_element_with_the_id_is_rejected_with_the_fix(self) -> None:
        cases = {
            "g": (f'{SVG_OPEN}<title>a</title>\n<g id="specmgr"><rect/></g></svg>', 2),
            "rect": (f'{SVG_OPEN}{_BLOCK}<title>a</title>\n<rect id="specmgr"/></svg>', 12),
            "metadata": (
                f'{SVG_OPEN}<title>a</title>\n<x:metadata xmlns:x="urn:example" id="specmgr">a</x:metadata></svg>',
                2,
            ),
        }
        for local, (text, line) in cases.items():
            with self.subTest(element=local):
                with self.assertRaises(SvgBlockError) as ctx:
                    split(text)

                message = str(ctx.exception)
                self.assertIn(f'the `{local}` element carries id="specmgr"', message)
                self.assertIn(f"(file line {line})", message)
                self.assertIn("fix: give that element another id", message)

    def test_a_block_with_anything_but_character_data_is_rejected_with_the_fix(self) -> None:
        cases = {
            "a child element": f"<![CDATA[\n{SAMPLE_FRONTMATTER}\n]]><rdf/>",
            "a comment": f"<!-- note --><![CDATA[\n{SAMPLE_FRONTMATTER}\n]]>",
            "a processing instruction": f"<![CDATA[\n{SAMPLE_FRONTMATTER}\n]]><?tool data?>",
        }
        for what, content in cases.items():
            with self.subTest(what=what):
                with self.assertRaises(SvgBlockError) as ctx:
                    split(raw_block(content))

                message = str(ctx.exception)
                self.assertIn(f"the specmgr block holds {what}", message)
                self.assertIn("fix: remove it, or import the file again with `adopt_svg`", message)


class TestCompose(unittest.TestCase):
    """Tests for ``compose_edit`` and ``render_block``."""

    def test_the_canonical_block_form(self) -> None:
        self.assertEqual(_BLOCK, f'<metadata id="specmgr"><![CDATA[\n{SAMPLE_FRONTMATTER}\n]]></metadata>')

    def test_the_block_goes_directly_after_the_root_start_tag(self) -> None:
        result = compose_edit(PLAIN_BODY, SAMPLE_FRONTMATTER)[0]

        self.assertEqual(result, PLAIN_BODY.replace(SVG_OPEN, SVG_OPEN + _CANONICAL, 1))

    def test_a_byte_order_mark_and_crlf_line_endings_are_kept(self) -> None:
        for name in ("bom.svg", "crlf.svg"):
            with self.subTest(file=name):
                body = read_fixture(CORPUS / "forms" / name)

                result = compose_edit(body, SAMPLE_FRONTMATTER)[0]

                self.assertEqual(result.startswith("﻿"), body.startswith("﻿"))
                self.assertEqual(result.count("\r\n"), body.count("\r\n"))
                self.assertEqual(split(result)[1], body)

    def test_a_body_that_carries_the_id_is_rejected(self) -> None:
        for body in (
            compose_edit(PLAIN_BODY, SAMPLE_FRONTMATTER)[0],
            PLAIN_BODY.replace("<rect", '<rect id="specmgr"'),
        ):
            with self.subTest(body=body):
                with self.assertRaises(SvgBlockError) as ctx:
                    compose_edit(body, SAMPLE_FRONTMATTER)[0]

                self.assertIn('the body already carries an element with id="specmgr"', str(ctx.exception))

    def test_a_frontmatter_with_the_cdata_end_marker_is_rejected(self) -> None:
        with self.assertRaises(SvgBlockError) as ctx:
            compose_edit(PLAIN_BODY, SAMPLE_FRONTMATTER.replace("null", "a]]>b"))[0]

        self.assertIn("CDATA end marker `]]>`", str(ctx.exception))

    def test_a_frontmatter_that_is_empty_or_padded_is_rejected(self) -> None:
        for frontmatter in ("", "  ", SAMPLE_FRONTMATTER + "\n", "\n" + SAMPLE_FRONTMATTER):
            with self.subTest(frontmatter=frontmatter):
                with self.assertRaises(SvgBlockError):
                    compose_edit(PLAIN_BODY, frontmatter)[0]

    def test_a_body_in_a_rejected_form_is_rejected(self) -> None:
        with self.assertRaises(SvgRootError):
            compose_edit('<svg xmlns="http://www.w3.org/2000/svg"/>', SAMPLE_FRONTMATTER)[0]


class TestInsertTitle(unittest.TestCase):
    """Tests for ``insert_title_edit``."""

    def test_the_title_is_inserted_escaped_as_the_first_child_of_the_root(self) -> None:
        body = read_fixture(CORPUS / "forms" / "plain-no-title.svg")

        result = insert_title_edit(body, "Orders & <returns> ]]> done")[0]

        self.assertEqual(
            result,
            body.replace(SVG_OPEN, f"{SVG_OPEN}\n<title>Orders &amp; &lt;returns&gt; ]]&gt; done</title>", 1),
        )
        self.assertEqual(locate(result).title_text, "Orders & <returns> ]]> done")

    def test_with_the_block_composed_in_the_stored_order_is_block_then_title(self) -> None:
        body = insert_title_edit(read_fixture(CORPUS / "forms" / "plain-no-title.svg"), "Orders")[0]

        result = compose_edit(body, SAMPLE_FRONTMATTER)[0]

        self.assertIn(f"{SVG_OPEN}{_CANONICAL}\n<title>Orders</title>", result)

    def test_every_real_export_takes_an_inserted_title(self) -> None:
        for path in corpus_files():
            body = read_fixture(path)
            if locate(body).title is not None:
                continue
            with self.subTest(file=path.name):
                result = insert_title_edit(body, "Inserted")[0]

                self.assertEqual(locate(result).title_text, "Inserted")
                self.assertEqual(len(result), len(body) + len("\n<title>Inserted</title>"))

    def test_a_body_with_a_root_title_is_rejected_with_the_fix(self) -> None:
        with self.assertRaises(SvgTitleError) as ctx:
            insert_title_edit(PLAIN_BODY, "Another")[0]

        self.assertIn("already has a root `title` element", str(ctx.exception))
        self.assertIn("fix: leave the title out", str(ctx.exception))

    def test_a_body_with_an_empty_root_title_is_rejected(self) -> None:
        with self.assertRaises(SvgTitleError):
            insert_title_edit(f"{SVG_OPEN}<title/></svg>", "Another")[0]

    def test_an_empty_title_is_rejected(self) -> None:
        for title in ("", "  \n"):
            with self.subTest(title=title):
                with self.assertRaises(SvgTitleError):
                    insert_title_edit(f"{SVG_OPEN}<rect/></svg>", title)[0]


if __name__ == "__main__":
    unittest.main()
