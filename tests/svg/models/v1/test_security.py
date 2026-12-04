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

"""Tests for the ``svg`` security profile (REQ-010, ACC-006).

The profile is tested from tables: every file of ``tests/fixtures/svg/attacks/`` is rejected
with the rule the table names, and every file of the fixture corpus is accepted.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from biz.dfch.specmgr.svg.models.v1 import _security
from biz.dfch.specmgr.svg.models.v1._errors import SvgPrecheckError, SvgSecurityError, SvgSyntaxError
from biz.dfch.specmgr.svg.models.v1._precheck import precheck
from biz.dfch.specmgr.svg.models.v1._security import (
    RULE_ATTRIBUTE_LINE_BREAK,
    RULE_COMMENT,
    RULE_CSS_IMPORT,
    RULE_CSS_URL,
    RULE_EVENT_ATTRIBUTE,
    RULE_FOREIGN_ELEMENT,
    RULE_HREF,
    RULE_INTEGRATION_POINT,
    RULE_PROCESSING_INSTRUCTION,
    RULE_STYLE_CHILD,
    RULE_SVG_ELEMENT,
    RULE_URL_ATTRIBUTE,
    RULE_XHTML_ELEMENT,
    RULE_XML_BASE,
    check_security,
    load_allowlist,
    security_findings,
)

from ._fixtures import ATTACKS as _FIXTURES
from ._fixtures import attack_files, corpus_files, read_fixture

_ALLOWLIST_FILE = Path(_security.__file__).resolve().parents[2] / "data" / "svg_allowlist.json"

_ALL_RULES = {
    RULE_SVG_ELEMENT,
    RULE_XHTML_ELEMENT,
    RULE_EVENT_ATTRIBUTE,
    RULE_XML_BASE,
    RULE_URL_ATTRIBUTE,
    RULE_HREF,
    RULE_CSS_URL,
    RULE_CSS_IMPORT,
    RULE_STYLE_CHILD,
    RULE_PROCESSING_INSTRUCTION,
    RULE_FOREIGN_ELEMENT,
    RULE_COMMENT,
    RULE_INTEGRATION_POINT,
    RULE_ATTRIBUTE_LINE_BREAK,
}

#: Every attack sample and the rule that must reject it (a file may violate further rules).
_ATTACKS: dict[str, str] = {
    # (a) elements
    "script-element.svg": RULE_SVG_ELEMENT,
    "script-external.svg": RULE_SVG_ELEMENT,
    "handler-element.svg": RULE_SVG_ELEMENT,
    "feimage-external.svg": RULE_SVG_ELEMENT,
    "animate-opacity.svg": RULE_SVG_ELEMENT,
    "animate-xlink-href.svg": RULE_SVG_ELEMENT,
    "animate-transform.svg": RULE_SVG_ELEMENT,
    "animate-motion.svg": RULE_SVG_ELEMENT,
    "set-href-javascript.svg": RULE_SVG_ELEMENT,
    "fo-base.svg": RULE_XHTML_ELEMENT,
    "fo-embed.svg": RULE_XHTML_ELEMENT,
    "fo-form-action.svg": RULE_XHTML_ELEMENT,
    "fo-iframe.svg": RULE_XHTML_ELEMENT,
    "fo-img-onerror.svg": RULE_XHTML_ELEMENT,
    "fo-img-srcset.svg": RULE_XHTML_ELEMENT,
    "fo-link-stylesheet.svg": RULE_XHTML_ELEMENT,
    "fo-meta-refresh.svg": RULE_XHTML_ELEMENT,
    "fo-object.svg": RULE_XHTML_ELEMENT,
    "fo-script.svg": RULE_XHTML_ELEMENT,
    "fo-style-import.svg": RULE_XHTML_ELEMENT,
    "xhtml-outside-fo.svg": RULE_XHTML_ELEMENT,
    # (b) attributes
    "onclick-rect.svg": RULE_EVENT_ATTRIBUTE,
    "onload-root.svg": RULE_EVENT_ATTRIBUTE,
    "on-attr-uppercase.svg": RULE_EVENT_ATTRIBUTE,
    "on-attr-foreign-namespace.svg": RULE_EVENT_ATTRIBUTE,
    "image-onload.svg": RULE_EVENT_ATTRIBUTE,
    "xml-base.svg": RULE_XML_BASE,
    "attr-ping.svg": RULE_URL_ATTRIBUTE,
    "attr-poster-foreign-namespace.svg": RULE_URL_ATTRIBUTE,
    "attr-background.svg": RULE_URL_ATTRIBUTE,
    "attr-formaction.svg": RULE_URL_ATTRIBUTE,
    # (c) href
    "a-javascript.svg": RULE_HREF,
    "a-javascript-leading-space.svg": RULE_HREF,
    "a-javascript-tab.svg": RULE_HREF,
    "a-javascript-uppercase.svg": RULE_HREF,
    "a-data-html.svg": RULE_HREF,
    "a-network-path.svg": RULE_HREF,
    "a-control-character.svg": RULE_HREF,
    "image-data-html.svg": RULE_HREF,
    "image-data-svg.svg": RULE_HREF,
    "image-http.svg": RULE_HREF,
    "use-external.svg": RULE_HREF,
    "use-network-path.svg": RULE_HREF,
    "use-backslash-network-path.svg": RULE_HREF,
    "a-slash-backslash-network-path.svg": RULE_HREF,  # feat-275-svg Task 190.120 (review G2)
    # (d) CSS
    "style-import.svg": RULE_CSS_IMPORT,
    "style-import-uppercase.svg": RULE_CSS_IMPORT,
    "style-url-external.svg": RULE_CSS_URL,
    "style-embedded-font.svg": RULE_CSS_URL,
    "style-attr-background.svg": RULE_CSS_URL,
    "style-attr-url-external.svg": RULE_CSS_URL,
    "style-attr-url-unterminated.svg": RULE_CSS_URL,
    "attr-url-external.svg": RULE_CSS_URL,
    "attr-url-uppercase.svg": RULE_CSS_URL,
    # (d) CSS escapes and string URLs, feat-275-svg Task 190.110 (review E2)
    "style-import-escaped.svg": RULE_CSS_IMPORT,
    "style-attr-url-escaped.svg": RULE_CSS_URL,
    "style-attr-image-set.svg": RULE_CSS_URL,
    "style-src-function.svg": RULE_CSS_URL,
    # (d) a quote inside a CSS comment hid the real string, feat-275-svg Task 200.100 (review 2 E1)
    "style-image-set-comment-quote.svg": RULE_CSS_URL,
    "style-attr-image-set-comment-quote.svg": RULE_CSS_URL,
    "style-webkit-image-set-comment-quote.svg": RULE_CSS_URL,
    "style-font-face-src-comment-quote.svg": RULE_CSS_URL,
    # (d') a child element split the text of a `style` element, feat-275-svg Task 200.110 (review 2 E2)
    "style-nested-import.svg": RULE_STYLE_CHILD,
    "style-nested-url.svg": RULE_STYLE_CHILD,
    "style-nested-image-set.svg": RULE_STYLE_CHILD,
    # (e) processing instructions, feat-275-svg Task 190.100 (review E1)
    "pi-stylesheet-css.svg": RULE_PROCESSING_INSTRUCTION,
    "pi-stylesheet-xsl.svg": RULE_PROCESSING_INSTRUCTION,
    "pi-stylesheet-css-inside.svg": RULE_PROCESSING_INSTRUCTION,
    "pi-stylesheet-xsl-inside.svg": RULE_PROCESSING_INSTRUCTION,
    # (d) a substitution function inside a URL function, feat-275-svg Task 210.100 (review 3 E1)
    "style-var-image-set.svg": RULE_CSS_URL,
    "style-var-webkit-image-set.svg": RULE_CSS_URL,
    "style-var-src.svg": RULE_CSS_URL,
    "style-var-fallback-image-set.svg": RULE_CSS_URL,
    "style-env-image-set.svg": RULE_CSS_URL,
    "style-if-image-set.svg": RULE_CSS_URL,
    "style-attr-function-image-set.svg": RULE_CSS_URL,
    "style-attr-root-var-image-set.svg": RULE_CSS_URL,
    "style-attr-mask-image-var.svg": RULE_CSS_URL,
    "style-attr-cursor-var.svg": RULE_CSS_URL,
    # the inline reading, feat-275-svg Task 210.110 (review 3 E2)
    "foreign-script.svg": RULE_FOREIGN_ELEMENT,
    "foreign-foreignobject-script.svg": RULE_FOREIGN_ELEMENT,
    "foreign-style-import.svg": RULE_FOREIGN_ELEMENT,
    "foreign-meta-refresh.svg": RULE_FOREIGN_ELEMENT,
    "foreign-iframe-srcdoc.svg": RULE_FOREIGN_ELEMENT,
    "xlink-rebound-image-href.svg": RULE_HREF,
    # the inline reading, feat-275-svg Task 210.110 (review 3 E3)
    "comment-abrupt.svg": RULE_COMMENT,
    "comment-abrupt-dash.svg": RULE_COMMENT,
    "title-comment-abrupt.svg": RULE_COMMENT,
    "pi-gt.svg": RULE_PROCESSING_INSTRUCTION,
    "pi-gt-before-root.svg": RULE_PROCESSING_INSTRUCTION,
    "title-cdata.svg": RULE_INTEGRATION_POINT,
    "desc-cdata.svg": RULE_INTEGRATION_POINT,
    # the inline reading, found while implementing Task 210.110
    "title-empty-element-tag.svg": RULE_INTEGRATION_POINT,
    "title-style-comment.svg": RULE_INTEGRATION_POINT,
    # a `title` or `desc` holds text only, feat-275-svg Task 220.100 (review 4 E1)
    "title-nested-title-rcdata.svg": RULE_INTEGRATION_POINT,
    "desc-nested-title-rcdata.svg": RULE_INTEGRATION_POINT,
    "title-svg-title-rcdata.svg": RULE_INTEGRATION_POINT,
    "title-a-title-rcdata.svg": RULE_INTEGRATION_POINT,
    "title-with-markup.svg": RULE_INTEGRATION_POINT,  # a corpus form until Phase 210
    # an `href` holds no whitespace, feat-275-svg Task 220.110 (review 4 E2)
    "a-href-tab-in-scheme.svg": RULE_HREF,
    "a-href-line-feed-in-scheme.svg": RULE_HREF,
    "a-xlink-href-tab-before-colon.svg": RULE_HREF,
    "a-href-tab-network-path.svg": RULE_HREF,
    "a-href-line-feed-data.svg": RULE_HREF,
    # no literal TAB, LF or CR in an attribute value, feat-275-svg Task 230.100 (review 5 E1): a line break
    # ends a CSS string under the HTML reading, so an inlined SVG fetches the `url()` after it
    "style-line-break-css-string-lf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-css-string-cr.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-css-string-crlf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-url-string-lf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-url-string-cr.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-url-string-crlf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-root-background-lf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-root-background-cr.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-root-background-crlf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-root-cursor-lf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-root-cursor-cr.svg": RULE_ATTRIBUTE_LINE_BREAK,
    "style-line-break-root-cursor-crlf.svg": RULE_ATTRIBUTE_LINE_BREAK,
    # namespace declarations, feat-275-svg Task 240.100 (review 6 G1, G2): an HTML page that inlines the SVG
    # reads a declaration as an ordinary attribute, whose value CSS `attr()` can read
    "ns-decl-attr-mask.svg": RULE_CSS_URL,
    "ns-decl-attr-imageset.svg": RULE_CSS_URL,
    "ns-decl-attr-root-bg.svg": RULE_CSS_URL,
    "ns-decl-attr-cursor.svg": RULE_CSS_URL,
    "ns-decl-prefix-onload.svg": RULE_EVENT_ATTRIBUTE,
    "ns-decl-prefix-src.svg": RULE_URL_ATTRIBUTE,
    "ns-decl-prefix-href.svg": RULE_HREF,
    "ns-decl-xlink-javascript.svg": RULE_HREF,
}

#: Room for a tool prefix below the 300 characters at which the generic `validate` tool cuts a message.
_MAX_MESSAGE = 270

_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><title>t</title>'


def _rules(content: str) -> list[str]:
    """Return the rule names of the findings for an SVG with ``content`` inside the root."""
    result = [finding.rule for finding in security_findings(precheck(f"{_OPEN}{content}</svg>"))]
    return result


class TestAttackSamples(unittest.TestCase):
    """ACC-006: every attack sample is rejected, by the rule the table names."""

    def test_the_table_covers_exactly_the_attack_folder(self) -> None:
        self.assertEqual(sorted(_ATTACKS), [path.name for path in attack_files()])

    def test_the_table_covers_every_rule(self) -> None:
        self.assertEqual(set(_ATTACKS.values()), _ALL_RULES)

    def test_every_attack_sample_is_rejected_by_its_rule(self) -> None:
        for path in attack_files():
            with self.subTest(file=path.name):
                text = read_fixture(path)

                rules = [finding.rule for finding in security_findings(precheck(text))]

                self.assertIn(_ATTACKS[path.name], rules)
                with self.assertRaises(SvgSecurityError) as ctx:
                    check_security(text)
                self.assertIn("; fix: ", str(ctx.exception))
                self.assertRegex(str(ctx.exception), r"\(file line \d+\); fix: ")

    def test_the_named_attacks_of_the_acceptance_criterion_are_present(self) -> None:
        named = {
            "script-element.svg",
            "fo-script.svg",
            "animate-xlink-href.svg",
            "set-href-javascript.svg",
            "on-attr-uppercase.svg",
            "a-javascript-tab.svg",
            "a-javascript-uppercase.svg",
            "a-data-html.svg",
            "image-data-svg.svg",
            "use-external.svg",
            "image-http.svg",
            "use-network-path.svg",
            "style-import.svg",
            "style-url-external.svg",
            "attr-url-external.svg",
            "style-embedded-font.svg",
            "xml-base.svg",
        }

        self.assertTrue(named <= set(_ATTACKS), sorted(named - set(_ATTACKS)))


class TestCorpusIsAccepted(unittest.TestCase):
    """ACC-006: every file of the fixture corpus is accepted."""

    def test_every_corpus_file_has_no_finding(self) -> None:
        files = corpus_files()
        self.assertGreaterEqual(len(files), 36)
        for path in files:
            with self.subTest(file=path.name):
                text = read_fixture(path)

                self.assertEqual(security_findings(precheck(text)), [])
                check_security(text)


class TestAllowlistData(unittest.TestCase):
    """The packaged allowlist data (REQ-010 (a))."""

    def test_the_packaged_file_is_what_the_loader_returns(self) -> None:
        raw = json.loads(_ALLOWLIST_FILE.read_text(encoding="utf-8"))

        sut = load_allowlist()

        self.assertEqual(
            sorted(raw),
            [
                "css_functions_in_url_functions",
                "forbidden_attributes",
                "image_data_types",
                "link_schemes",
                "processing_instruction_targets",
                "svg_elements",
            ],
        )
        self.assertEqual(sut.svg_elements, frozenset(raw["svg_elements"]))
        self.assertEqual(sut.forbidden_attributes, frozenset(raw["forbidden_attributes"]))
        self.assertEqual(sut.link_schemes, frozenset(raw["link_schemes"]))
        self.assertEqual(sut.image_data_types, frozenset(raw["image_data_types"]))
        self.assertEqual(sut.processing_instruction_targets, frozenset(raw["processing_instruction_targets"]))
        self.assertEqual(sut.css_functions_in_url_functions, frozenset(raw["css_functions_in_url_functions"]))

    def test_the_list_holds_no_active_element(self) -> None:
        sut = load_allowlist()

        for name in ("script", "foreignObject", "animate", "set", "animateTransform", "animateMotion", "handler"):
            with self.subTest(name=name):
                self.assertNotIn(name, sut.svg_elements)
        for name in ("svg", "g", "path", "text", "title", "desc", "metadata", "style", "a", "image", "use"):
            with self.subTest(name=name):
                self.assertIn(name, sut.svg_elements)

    def test_the_attribute_and_url_lists_are_the_ones_of_the_requirement(self) -> None:
        sut = load_allowlist()

        self.assertEqual(
            sut.forbidden_attributes,
            frozenset({"src", "srcset", "poster", "data", "action", "formaction", "ping", "background"}),
        )
        self.assertEqual(sut.link_schemes, frozenset({"http", "https", "mailto"}))
        self.assertEqual(sut.image_data_types, frozenset({"png", "jpeg", "gif", "webp"}))
        self.assertEqual(sut.processing_instruction_targets, frozenset({"plantuml", "plantuml-src"}))
        self.assertEqual(
            sut.css_functions_in_url_functions,
            frozenset(
                {
                    "url",
                    "image-set",
                    "image",
                    "src",
                    "type",
                    "linear-gradient",
                    "radial-gradient",
                    "conic-gradient",
                    "repeating-linear-gradient",
                    "repeating-radial-gradient",
                    "repeating-conic-gradient",
                }
            ),
        )


class TestElementRule(unittest.TestCase):
    """Rule (a): elements by namespace."""

    def test_element_names_are_case_sensitive(self) -> None:
        self.assertEqual(_rules("<Rect/>"), [RULE_SVG_ELEMENT])
        self.assertEqual(_rules("<foreignobject/>"), [RULE_SVG_ELEMENT])

    def test_every_xhtml_element_is_rejected(self) -> None:
        self.assertEqual(_rules('<p xmlns="http://www.w3.org/1999/xhtml">x</p>'), [RULE_XHTML_ELEMENT])

    def test_prefixed_elements_of_other_namespaces_are_accepted(self) -> None:
        content = (
            '<metadata><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:script/></rdf:RDF>'
            '</metadata><x:script xmlns:x="urn:example">an editor note</x:script>'
        )

        self.assertEqual(_rules(content), [])

    def test_unprefixed_elements_of_other_namespaces_are_rejected(self) -> None:
        # feat-275-svg Task 210.110 (review 3 E2): an HTML page that inlines the SVG ignores `xmlns` and reads
        # the element by its name; accepted before (also the element in no namespace, the first case).
        for content in (
            '<script xmlns="">not an svg script</script>',
            '<script xmlns="urn:x">x</script>',
            '<foreignObject xmlns="urn:x"><p/></foreignObject>',
            '<meta xmlns="urn:x" http-equiv="refresh" content="0"/>',
            '<g xmlns="urn:x"/>',
        ):
            with self.subTest(content=content):
                self.assertEqual(_rules(content)[0], RULE_FOREIGN_ELEMENT)

    def test_the_finding_carries_the_line_of_the_element(self) -> None:
        findings = security_findings(precheck(f"{_OPEN}\n<g>\n<script/>\n</g></svg>"))

        self.assertEqual([(finding.rule, finding.line) for finding in findings], [(RULE_SVG_ELEMENT, 3)])


class TestAttributeRule(unittest.TestCase):
    """Rule (b): attributes in every namespace."""

    def test_names_that_only_contain_on_are_accepted(self) -> None:
        self.assertEqual(_rules('<rect font-family="x" data-on="1" data-diagram-type="A" data-source-line="2"/>'), [])

    def test_xml_space_and_xml_lang_are_accepted(self) -> None:
        self.assertEqual(_rules('<text xml:space="preserve" xml:lang="en">x</text>'), [])

    def test_a_base_attribute_outside_the_xml_namespace_is_accepted(self) -> None:
        self.assertEqual(_rules('<rect base="x"/>'), [])

    def test_forbidden_attributes_are_matched_without_regard_to_case(self) -> None:
        self.assertEqual(_rules('<rect SRC="x"/>'), [RULE_URL_ATTRIBUTE])


class TestHrefRule(unittest.TestCase):
    """Rule (c): ``href`` and ``xlink:href``."""

    def test_a_fragment_is_accepted_everywhere(self) -> None:
        self.assertEqual(_rules('<use href="#a"/><use xlink:href="#b"/><a href="#c"/><image href="#d"/>'), [])

    def test_a_link_element_accepts_relative_references_and_the_three_schemes(self) -> None:
        for href in (
            "page.html",
            "../x/y.svg#z",
            "?q=1",
            "",
            "http://example.org/",
            "HTTPS://example.org/",
            "mailto:a@example.org",
        ):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<a href="{href}"><rect/></a>'), [])
                self.assertEqual(_rules(f'<a xlink:href="{href}"><rect/></a>'), [])

    def test_a_link_element_rejects_every_other_scheme(self) -> None:
        for href in (
            "javascript:alert(1)",
            "data:text/html,x",
            "data:image/png;base64,AAAA",
            "file:///etc/passwd",
            "ftp://x/",
            "vbscript:x",
        ):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<a href="{href}"><rect/></a>'), [RULE_HREF])

    def test_other_elements_reject_relative_references_and_links(self) -> None:
        for href in ("sprite.svg#a", "https://example.org/a.svg#b", "mailto:a@example.org", ""):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<use href="{href}"/>'), [RULE_HREF])
                self.assertEqual(_rules(f'<image href="{href}"/>'), [RULE_HREF])

    def test_an_image_element_accepts_the_four_raster_data_types(self) -> None:
        for kind in ("png", "jpeg", "gif", "webp", "PNG"):
            with self.subTest(kind=kind):
                self.assertEqual(_rules(f'<image href="data:image/{kind};base64,AAAA"/>'), [])
                self.assertEqual(_rules(f'<image xlink:href="DATA:image/{kind},AAAA"/>'), [])

    def test_an_image_element_accepts_a_data_url_wrapped_over_lines(self) -> None:
        self.assertEqual(_rules('<image href="data:image/png;base64,AAAA\nBBBB\n  CCCC"/>'), [])

    def test_an_image_element_rejects_other_data_types(self) -> None:
        for href in ("data:image/svg+xml;base64,AAAA", "data:image/pngx;base64,AAAA", "data:text/html,x", "data:,x"):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<image href="{href}"/>'), [RULE_HREF])

    def test_a_data_image_is_accepted_on_an_image_element_only(self) -> None:
        self.assertEqual(_rules('<use href="data:image/png;base64,AAAA"/>'), [RULE_HREF])

    def test_a_network_path_reference_is_rejected_on_a_link_element_too(self) -> None:
        # feat-275-svg Task 190.120: any two of `/` and `\` (`/\` and `\/` were accepted as relative references)
        for href in ("//example.org/x", "\\\\server\\share", "/\\evil.example", "\\/evil.example", " /\\evil.example"):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<a href="{href}"><rect/></a>'), [RULE_HREF])

    def test_a_control_character_is_rejected_on_a_link_element_too(self) -> None:
        for reference in ("&#9;", "&#10;", "&#13;", "&#127;"):
            with self.subTest(reference=reference):
                self.assertEqual(_rules(f'<a href="https://example.org/{reference}x"><rect/></a>'), [RULE_HREF])

    def test_an_href_in_another_namespace_is_not_a_reference(self) -> None:
        self.assertEqual(_rules('<rect xmlns:x="urn:example" x:href="https://example.org/"/>'), [])

    def test_the_message_names_what_is_accepted_and_the_fix(self) -> None:
        with self.assertRaises(SvgSecurityError) as ctx:
            check_security(f'{_OPEN}\n<use href="https://example.org/sprite.svg#a"/></svg>')

        message = str(ctx.exception)
        self.assertIn("`href` of the `use` element is a link (`https://example.org/sprite.svg#a`)", message)
        self.assertIn("accepted here: `#fragment`", message)
        self.assertIn("(file line 2)", message)
        self.assertIn("fix: embed the content and refer to it as `#id`", message)


class TestCssRule(unittest.TestCase):
    """Rule (d): CSS in ``style`` elements and in every attribute value."""

    def test_a_fragment_url_is_accepted_in_every_quoting(self) -> None:
        content = (
            "<style>.a { fill: url(#g); mask: url( '#m' ); filter: URL(\"#f\") }</style>"
            '<rect fill="url(#g)" style="clip-path: url(\'#c\')"/>'
        )

        self.assertEqual(_rules(content), [])

    def test_an_external_url_is_rejected_in_a_style_element_and_in_any_attribute(self) -> None:
        self.assertEqual(_rules("<style>.a { fill: url(https://example.org/a.svg#g) }</style>"), [RULE_CSS_URL])
        self.assertEqual(_rules('<rect style="fill: url(a.svg#g)"/>'), [RULE_CSS_URL])
        self.assertEqual(_rules('<rect mask="url(//example.org/m.svg#m)"/>'), [RULE_CSS_URL])
        self.assertEqual(_rules('<rect data-note="url(data:image/png;base64,AAAA)"/>'), [RULE_CSS_URL])

    def test_every_url_of_a_css_text_is_checked(self) -> None:
        self.assertEqual(
            _rules("<style>.a { fill: url(#g) } .b { fill: url(x.svg#g) } .c { fill: url(y.svg) }</style>"),
            [RULE_CSS_URL, RULE_CSS_URL],
        )

    def test_an_import_is_rejected_in_a_style_element_and_in_an_attribute(self) -> None:
        self.assertEqual(_rules('<style>@import "a.css";</style>'), [RULE_CSS_IMPORT])
        self.assertEqual(_rules("<rect style=\"@import 'a.css'\"/>"), [RULE_CSS_IMPORT])

    def test_a_style_element_in_cdata_is_checked(self) -> None:
        self.assertEqual(_rules("<style><![CDATA[@import url(a.css);]]></style>"), [RULE_CSS_IMPORT, RULE_CSS_URL])

    def test_css_escapes_are_decoded_before_matching(self) -> None:
        # feat-275-svg Task 190.110 (review E2): every form of a CSS escape (CSS Syntax 3, 4.3.7)
        cases = {
            '<style>@\\69mport "a.css";</style>': [RULE_CSS_IMPORT],
            "<style>@\\69 mport 'a.css';</style>": [RULE_CSS_IMPORT],
            "<style>@\\000069mport 'a.css';</style>": [RULE_CSS_IMPORT],
            "<style>@i\\mport 'a.css';</style>": [RULE_CSS_IMPORT],
            "<style>@IM\\PORT 'a.css';</style>": [RULE_CSS_IMPORT],
            # An escaped line break is no escape outside a string (CSS Syntax 3, 4.3.8): a browser reads the
            # at-rule `@im`, which it ignores, so this text holds no `@import` (feat-275-svg Task 200.100).
            "<style>@im\\\nport 'a.css';</style>": [],
            '<rect style="fill:u\\72l(https://example.org/x)"/>': [RULE_CSS_URL],
            '<rect style="fill:\\75 rl(https://example.org/x)"/>': [RULE_CSS_URL],
            '<rect fill="u\\rl(https://example.org/x)"/>': [RULE_CSS_URL],
            '<rect style="fill:url(\\68ttps://example.org/x)"/>': [RULE_CSS_URL],
        }
        for content, rules in cases.items():
            with self.subTest(content=content):
                self.assertEqual(_rules(content), rules)

    def test_a_backslash_that_decodes_to_nothing_harmful_is_accepted(self) -> None:
        self.assertEqual(_rules('<style>.a::before { content: "\\2192" } .b { fill: url(\\#g) }</style>'), [])
        self.assertEqual(_rules('<text font-family="a\\ b">x</text><desc>C:\\temp</desc>'), [])

    def test_the_strings_of_image_set_image_and_src_are_urls(self) -> None:
        # feat-275-svg Task 190.110 (review E2): `image-set('https://...')` passed as a string URL
        for function in ("image-set", "-webkit-image-set", "IMAGE-SET", "image", "src"):
            with self.subTest(function=function):
                self.assertEqual(
                    _rules(f"<rect style=\"mask: {function}('https://example.org/x.png' 1x)\"/>"), [RULE_CSS_URL]
                )
                self.assertEqual(_rules(f'<style>.a {{ mask: {function}("x.png" 1x) }}</style>'), [RULE_CSS_URL])
                self.assertEqual(_rules(f"<rect style=\"mask: {function}('#m' 1x, '#n' 2x)\"/>"), [])

    def test_a_url_inside_image_set_is_reported_once_and_unterminated_strings_are_rejected(self) -> None:
        self.assertEqual(_rules("<rect style=\"mask: image-set(url('x.png') 1x)\"/>"), [RULE_CSS_URL])
        self.assertEqual(_rules('<rect style="mask: image-set(url(#m) 1x, linear-gradient(red, blue) 2x)"/>'), [])
        self.assertEqual(_rules("<rect style=\"mask: image-set('#m' 1x\"/>"), [RULE_CSS_URL])
        self.assertEqual(_rules('<rect style="mask: src(\'x.png"/>'), [RULE_CSS_URL])

    def test_text_outside_style_elements_is_not_css(self) -> None:
        self.assertEqual(_rules("<text>@import url(https://example.org/)</text><desc>url(x)</desc>"), [])


class TestCssIsReadAsABrowserReadsIt(unittest.TestCase):
    """Rule (d) over the tokens of one CSS Syntax 3 tokenizer pass (feat-275-svg Task 200.100, review 2 E1)."""

    def test_a_quote_inside_a_comment_starts_no_string(self) -> None:
        # Before: the scan read `'#*/"https://...` as one string starting with `#`, and accepted it.
        for function in ("image-set", "-webkit-image-set", "image", "src", "url"):
            css = f"{function}(/*'#*/\"https://example.org/x.png\"/*'*/ 1x)"
            with self.subTest(function=function, where="style element"):
                self.assertEqual(_rules(f"<style>.a {{ mask: {css} }}</style>"), [RULE_CSS_URL])
            with self.subTest(function=function, where="style attribute"):
                attribute = css.replace('"', "&quot;")
                self.assertEqual(_rules(f'<rect style="mask: {attribute}"/>'), [RULE_CSS_URL])
        self.assertEqual(
            _rules("<style>@font-face { src: src(/*'#*/\"https://example.org/f.woff\"/*'*/) }</style>"),
            [RULE_CSS_URL],
        )

    def test_a_comment_is_dropped_everywhere_outside_a_string(self) -> None:
        cases = {
            "<style>/* x */@import 'a.css';</style>": [RULE_CSS_IMPORT],
            "<style>.a { fill: /*)*/url(https://example.org/x) }</style>": [RULE_CSS_URL],
            "<style>.a { mask: image-set(/*)*/'https://example.org/x.png' 1x) }</style>": [RULE_CSS_URL],
            # A comment inside a string is text of the string, and a string inside a comment is no string.
            "<style>.a::before { content: '/* url(https://example.org/x) */' }</style>": [],
            "<style>/* @import 'a.css'; url(https://example.org/x) */</style>": [],
            # `ur/**/l(` is the identifier `ur` and the function `l(`: no URL a browser loads.
            "<style>.a { fill: ur/**/l(https://example.org/x) }</style>": [],
        }
        for content, rules in cases.items():
            with self.subTest(content=content):
                self.assertEqual(_rules(content), rules)

    def test_a_string_ends_where_css_ends_it(self) -> None:
        cases = {
            # An escaped quote does not end the string, so the second string starts later.
            "<style>.a { mask: image-set('#\\'' 1x, 'https://example.org/x.png' 2x) }</style>": [RULE_CSS_URL],
            "<style>.a { mask: image-set(\"#a\" 1x, 'x.png' 2x) }</style>": [RULE_CSS_URL],
            # A `)` inside a string closes no function.
            "<style>.a { mask: image-set('#)' 1x, 'https://example.org/x.png' 2x) }</style>": [RULE_CSS_URL],
            # A `}` inside a function closes no block, so the string after it is still the function's.
            "<style>.a { mask: image-set(} 'https://example.org/x.png' 1x) }</style>": [RULE_CSS_URL],
        }
        for content, rules in cases.items():
            with self.subTest(content=content):
                self.assertEqual(_rules(content), rules)

    def test_every_string_of_a_quoted_url_is_checked(self) -> None:
        # Before: the text up to the first `)` was the URL, so `url('#)' '...')` passed (a browser drops the
        # declaration, so this is a stricter reading, not a bypass).
        self.assertEqual(_rules("<style>.a { fill: url('#)' 'https://example.org/x') }</style>"), [RULE_CSS_URL])
        self.assertEqual(_rules("<style>.a { fill: url( '#a' ) }</style>"), [])

    def test_an_unquoted_url_is_one_url_token(self) -> None:
        cases = {
            "<style>.a { fill: url( #a ) }</style>": [],
            "<style>.a { fill: url(#a\\)b) }</style>": [],
            "<style>.a { fill: url(https://example.org/x\\)) }</style>": [RULE_CSS_URL],
            # A bad URL (a space inside it) is checked by its raw text.
            "<style>.a { fill: url(#a b) }</style>": [],
            "<style>.a { fill: url(https://example.org/ x) }</style>": [RULE_CSS_URL],
            # A number with the unit `url` is no `url(` (a dimension token `1url`, then a `(`).
            "<style>.a { fill: 1url(https://example.org/x) }</style>": [],
        }
        for content, rules in cases.items():
            with self.subTest(content=content):
                self.assertEqual(_rules(content), rules)

    def test_only_the_import_at_keyword_is_rejected(self) -> None:
        cases = {
            "<style>@IMPORT 'a.css';</style>": [RULE_CSS_IMPORT],
            "<style>@media print { @import 'a.css'; }</style>": [RULE_CSS_IMPORT],
            # A string or an identifier that reads `@import` is no at-keyword.
            "<style>.a::before { content: '@import' }</style>": [],
            # The `@namespace` string is a namespace name, which a browser never loads.
            '<style>@namespace x "https://example.org/ns";</style>': [],
            "<style>@font-face { font-family: f; src: local(f) }</style>": [],
        }
        for content, rules in cases.items():
            with self.subTest(content=content):
                self.assertEqual(_rules(content), rules)

    def test_a_string_in_a_nested_other_function_is_not_a_url(self) -> None:
        self.assertEqual(_rules("<style>.a { mask: image-set(type('image/png') '#a' 1x) }</style>"), [])


class TestStyleElementChildRule(unittest.TestCase):
    """Rule (d'): an SVG ``style`` element holds text only (feat-275-svg Task 200.110, review 2 E2)."""

    def test_every_child_element_is_rejected(self) -> None:
        for child in ("<style>x{}</style>", "<g/>", '<f:x xmlns:f="urn:example"/>', "<script/>"):
            with self.subTest(child=child):
                self.assertIn(RULE_STYLE_CHILD, _rules(f"<style>.a {{ fill: red }}{child}</style>"))

    def test_the_text_around_a_child_is_joined_as_a_browser_joins_it(self) -> None:
        # Before: the inner `style` cleared the outer one's text, so `@imp` + `ort` were checked apart.
        self.assertEqual(_rules('<style>@imp<g/>ort "a.css";</style>'), [RULE_STYLE_CHILD, RULE_CSS_IMPORT])
        self.assertEqual(
            _rules("<style>svg { fill: u<g/>rl(https://example.org/x) }</style>"), [RULE_STYLE_CHILD, RULE_CSS_URL]
        )

    def test_comments_cdata_and_instructions_are_joined_and_accepted(self) -> None:
        self.assertEqual(_rules('<style>@imp<!-- x -->ort "a.css";</style>'), [RULE_CSS_IMPORT])
        self.assertEqual(_rules('<style>@imp<![CDATA[ort "a.css";]]></style>'), [RULE_CSS_IMPORT])
        self.assertEqual(_rules('<style>@imp<?plantuml x?>ort "a.css";</style>'), [RULE_CSS_IMPORT])
        self.assertEqual(_rules("<style><!-- x --><![CDATA[.a { fill: url(#g) }]]></style>"), [])

    def test_a_style_element_of_another_namespace_may_hold_elements(self) -> None:
        self.assertEqual(_rules('<f:style xmlns:f="urn:example"><f:x/></f:style>'), [])

    def test_the_finding_names_the_child_and_its_line(self) -> None:
        findings = security_findings(precheck(f"{_OPEN}\n<style>\n.a {{}}\n<g/></style></svg>"))

        self.assertEqual([(finding.rule, finding.line) for finding in findings], [(RULE_STYLE_CHILD, 4)])
        self.assertIn("the `style` element holds the element `g`", findings[0].cause)


class TestProcessingInstructionRule(unittest.TestCase):
    """Rule (e), feat-275-svg Task 190.100 (review E1): processing instructions outside the specmgr block."""

    def test_an_xml_stylesheet_instruction_is_rejected_before_the_root_and_inside_it(self) -> None:
        for kind in ("text/css", "text/xsl"):
            instruction = f'<?xml-stylesheet type="{kind}" href="https://example.org/x"?>'
            with self.subTest(kind=kind, where="before the root"):
                findings = security_findings(precheck(f"{instruction}\n{_OPEN}</svg>"))
                self.assertEqual(
                    [(finding.rule, finding.line) for finding in findings], [(RULE_PROCESSING_INSTRUCTION, 1)]
                )
            with self.subTest(kind=kind, where="inside the root"):
                findings = security_findings(precheck(f"{_OPEN}\n<g>\n{instruction}</g></svg>"))
                self.assertEqual(
                    [(finding.rule, finding.line) for finding in findings], [(RULE_PROCESSING_INSTRUCTION, 3)]
                )

    def test_the_listed_targets_are_accepted_and_the_targets_are_compared_case_sensitively(self) -> None:
        self.assertEqual(
            _rules("<?plantuml 1.2026.6?><?plantuml-src SoWkIImgAStDuNBAJrBGjLDmpCbCJbMmKiX8pSd9vt98pKi1IW80?>"), []
        )
        self.assertEqual(_rules("<?PlantUML 1.2026.6?>"), [RULE_PROCESSING_INSTRUCTION])
        self.assertEqual(_rules("<?tool data?>"), [RULE_PROCESSING_INSTRUCTION])

    def test_the_xml_declaration_is_not_a_processing_instruction(self) -> None:
        self.assertEqual(security_findings(precheck(f'<?xml version="1.0" encoding="UTF-8"?>\n{_OPEN}</svg>')), [])

    def test_an_instruction_inside_the_specmgr_block_is_left_to_the_block_rule(self) -> None:
        block = '<metadata id="specmgr"><![CDATA[x]]><?xml-stylesheet href="x.css"?></metadata>'
        other = '<metadata id="other"><?xml-stylesheet href="x.css"?></metadata>'

        self.assertEqual(_rules(block), [])
        self.assertEqual(_rules(other), [RULE_PROCESSING_INSTRUCTION])

    def test_the_message_names_the_target_the_accepted_targets_and_the_fix(self) -> None:
        with self.assertRaises(SvgSecurityError) as ctx:
            check_security(f'<?xml-stylesheet type="text/xsl" href="x.xsl"?>\n{_OPEN}</svg>')

        message = str(ctx.exception)
        # feat-275-svg Task 210.130 (review 3 I1): the accepted targets come before the target of the content,
        # so a long target is shortened in the message, never the list.
        self.assertIn(
            "outside the specmgr block only the processing instructions `plantuml`, `plantuml-src` are accepted, "
            "not `<?xml-stylesheet`",
            message,
        )
        self.assertIn("(file line 1); fix: remove it", message)


class TestCssFunctionsInsideUrlFunctions(unittest.TestCase):
    """Rule (d): only the listed functions inside a URL function (feat-275-svg Task 210.100, review 3 E1)."""

    def test_a_substitution_function_inside_a_url_function_is_rejected_at_any_depth(self) -> None:
        # Before: a string was a URL only directly inside the URL function, so `var()` moved it past the check.
        for function in ("image-set", "-webkit-image-set", "image", "src", "url"):
            for inner in ("var(--u)", "env(x, '#a')", "attr(data-u)", "inherit(--u)", "--fn(1)", "if(a:b)"):
                css = f"{function}({inner} 1x)"
                with self.subTest(function=function, inner=inner):
                    self.assertIn(RULE_CSS_URL, _rules(f"<style>.a {{ mask: {css} }}</style>"))
                    self.assertIn(RULE_CSS_URL, _rules(f'<rect style="mask: {css}"/>'))
        self.assertIn(RULE_CSS_URL, _rules("<style>.a { mask: image-set(linear-gradient(var(--c), red) 1x) }</style>"))
        self.assertIn(RULE_CSS_URL, _rules("<style>.a { mask: image-set((var(--u)) 1x) }</style>"))

    def test_the_listed_functions_are_accepted_inside_a_url_function(self) -> None:
        cases = (
            "image-set(url(#m) 1x, linear-gradient(red, blue) 2x)",
            "image-set('#a' type('image/png') 1x)",
            "image-set(-webkit-linear-gradient(red, blue) 1x, repeating-conic-gradient(red, blue) 2x)",
            "image-set(image('#a') 1x, -webkit-image-set('#b' 1x) 2x)",
            "IMAGE-SET(Radial-Gradient(red, blue) 1x)",
        )
        for css in cases:
            with self.subTest(css=css):
                self.assertEqual(_rules(f'<rect style="mask: {css}"/>'), [])

    def test_a_substitution_function_outside_a_url_function_is_accepted(self) -> None:
        self.assertEqual(_rules("<style>.a { fill: var(--c, red); width: calc(1px + env(x, 2px)) }</style>"), [])

    def test_a_string_in_a_block_inside_a_url_function_is_a_url(self) -> None:
        # Stricter than before: the nearest enclosing function decides, a `(` block is skipped.
        self.assertEqual(
            _rules("<style>.a { mask: image-set(('https://example.org/x.png') 1x) }</style>"), [RULE_CSS_URL]
        )

    def test_the_message_names_the_function_and_the_url_function(self) -> None:
        with self.assertRaises(SvgSecurityError) as ctx:
            check_security(f"{_OPEN}<style>.a {{ mask: -webkit-image-set(var(--u) 1x) }}</style></svg>")

        message = str(ctx.exception)
        self.assertIn("the CSS function `var()` inside a CSS `image-set()` in the `style` element", message)
        self.assertIn(
            "fix: write the `#fragment` URL directly inside the URL function, without another function", message
        )


class TestTheInlineReading(unittest.TestCase):
    """Rules (a), (b), (c), (d), (e), (f) and (g) for an SVG inlined into HTML (feat-275-svg Task 210.110)."""

    def test_a_rebound_xlink_prefix_is_checked_as_href(self) -> None:
        # Since Task 240.100 the rebinding declaration is a finding of its own (the first one); the `xlink:href`
        # attribute is still checked by rule (c) by its prefix, so a `#fragment` adds no second finding.
        self.assertEqual(
            _rules('<image xmlns:xlink="urn:x" xlink:href="https://example.org/x.png"/>'), [RULE_HREF, RULE_HREF]
        )
        self.assertEqual(
            _rules('<use xmlns:XLINK="urn:x" XLINK:HREF="https://example.org/x.svg#a"/>'), [RULE_HREF, RULE_HREF]
        )
        self.assertEqual(_rules('<use xmlns:xlink="urn:x" xlink:href="#a"/>'), [RULE_HREF])

    def test_an_xml_base_is_checked_by_its_prefix(self) -> None:
        self.assertEqual(_rules('<g xml:base="https://example.org/"/>'), ["xml-base"])

    def test_every_element_named_style_is_checked_as_css(self) -> None:
        self.assertEqual(_rules("<x:style xmlns:x='urn:x'>@import 'a.css';</x:style>"), [RULE_CSS_IMPORT])
        self.assertEqual(_rules("<x:STYLE xmlns:x='urn:x'>.a { fill: url(a.svg) }</x:STYLE>"), [RULE_CSS_URL])

    def test_a_comment_that_an_html_parser_ends_at_once_is_rejected(self) -> None:
        for comment in ("<!-->x-->", "<!--->x-->"):
            with self.subTest(comment=comment):
                self.assertEqual(_rules(comment), [RULE_COMMENT])
                findings = security_findings(precheck(f"{comment}\n{_OPEN}</svg>"))
                self.assertEqual([(finding.rule, finding.line) for finding in findings], [(RULE_COMMENT, 1)])
        self.assertEqual(_rules("<!-- > x --><!--x->--><!-- - -->"), [])

    def test_a_processing_instruction_with_a_gt_is_rejected(self) -> None:
        self.assertEqual(_rules("<?plantuml 1.2026.6 >x?>"), [RULE_PROCESSING_INSTRUCTION])
        self.assertEqual(_rules("<?plantuml-src SoWkI-_x?>"), [])

    def test_cdata_and_instructions_inside_an_integration_point_are_rejected(self) -> None:
        for element in ("title", "desc"):
            with self.subTest(element=element):
                self.assertEqual(_rules(f"<{element}>a<![CDATA[b]]></{element}>"), [RULE_INTEGRATION_POINT])
                self.assertEqual(_rules(f"<{element}>a<?plantuml x?></{element}>"), [RULE_INTEGRATION_POINT])
                # Phase 220 (Task 220.100): the `a` element is a finding of its own as well.
                self.assertEqual(
                    _rules(f"<g><{element}><a><![CDATA[b]]></a></{element}></g>"),
                    [RULE_INTEGRATION_POINT, RULE_INTEGRATION_POINT],
                )
        self.assertEqual(_rules("<g><![CDATA[b]]></g><style><![CDATA[.a{}]]></style><text><![CDATA[x]]></text>"), [])

    def test_an_empty_element_tag_inside_an_integration_point_is_rejected(self) -> None:
        self.assertEqual(_rules("<title>a<g/></title>"), [RULE_INTEGRATION_POINT])
        self.assertEqual(_rules('<desc><x:y xmlns:x="urn:x" /></desc>'), [RULE_INTEGRATION_POINT])
        self.assertEqual(_rules("<g><title>t</title><rect/></g>"), [])

    def test_a_comment_inside_a_style_element_inside_an_integration_point_is_rejected(self) -> None:
        # Phase 220 (Task 220.100): the `style` element and the comment are each a finding of the closed rule.
        self.assertEqual(
            _rules("<title><style><!-- x --></style></title>"), [RULE_INTEGRATION_POINT, RULE_INTEGRATION_POINT]
        )
        self.assertEqual(_rules("<style><!-- x --></style>"), [])

    def test_the_messages_name_the_inline_reading(self) -> None:
        cases = {
            '<script xmlns="urn:x"/>': "has no prefix, so an HTML page that inlines the SVG reads it",
            "<!-->x-->": "the comment's text starts with `>`, so an HTML page that inlines the SVG ends it at once",
            "<?plantuml >?>": "the processing instruction `<?plantuml` holds a `>`",
            "<title>t<![CDATA[x]]></title>": "a CDATA section inside the `title` element is read as HTML markup",
            "<desc><g/></desc>": "the element `g` inside the `desc` element is read as HTML",
        }
        for content, text in cases.items():
            with self.subTest(content=content):
                with self.assertRaises(SvgSecurityError) as ctx:
                    check_security(f"{_OPEN}{content}</svg>")
                self.assertIn(text, str(ctx.exception))


class TestTitleAndDescHoldTextOnly(unittest.TestCase):
    """Rule (g), closed (feat-275-svg Task 220.100, review 4 E1): a ``title`` or ``desc`` holds character data only."""

    def test_every_element_comment_cdata_section_and_instruction_inside_is_rejected_at_any_depth(self) -> None:
        for element in ("title", "desc"):
            for content in (
                "a<tspan>b</tspan>",
                "a<!-- note -->",
                "<!---->",
                "a<![CDATA[b]]>",
                "a<?plantuml x?>",
                '<x:y xmlns:x="urn:x">b</x:y>',
            ):
                with self.subTest(element=element, content=content):
                    self.assertEqual(_rules(f"<{element}>{content}</{element}>"), [RULE_INTEGRATION_POINT])
                    self.assertEqual(_rules(f"<g><{element}>{content}</{element}></g>"), [RULE_INTEGRATION_POINT])

    def test_a_nested_title_and_everything_inside_it_are_findings(self) -> None:
        self.assertEqual(
            _rules("<title>a<title><!-- </title><x> --></title></title>"),
            [RULE_INTEGRATION_POINT, RULE_INTEGRATION_POINT],
        )
        self.assertEqual(
            _rules('<desc><g><a href="#a"><title>b</title></a></g></desc>'),
            [RULE_INTEGRATION_POINT, RULE_INTEGRATION_POINT, RULE_INTEGRATION_POINT],
        )

    def test_a_foreign_object_is_rejected_and_its_content_follows_the_same_rule(self) -> None:
        self.assertEqual(
            _rules("<foreignObject>a<g>b</g><!-- c --></foreignObject>"),
            [RULE_SVG_ELEMENT, RULE_INTEGRATION_POINT, RULE_INTEGRATION_POINT],
        )
        self.assertEqual(_rules("<foreignObject>a</foreignObject>"), [RULE_SVG_ELEMENT])

    def test_character_data_and_references_are_accepted(self) -> None:
        for content in (
            "",
            "Flow of orders",
            "Flow &lt;of&gt; orders",
            "&lt;/title&gt;&lt;img src=x&gt;",
            "a\n b &#9;",
        ):
            with self.subTest(content=content):
                self.assertEqual(_rules(f"<title>{content}</title><desc>{content}</desc>"), [])

    def test_comments_and_elements_outside_title_and_desc_are_accepted(self) -> None:
        self.assertEqual(_rules("<!-- a --><g><!-- b --><text>t<tspan>u</tspan></text></g>"), [])
        self.assertEqual(_rules('<x:title xmlns:x="urn:x"><x:b/><!-- c --></x:title>'), [])

    def test_the_messages_name_the_element_and_keep_the_fix(self) -> None:
        cases = {
            "<title>a<tspan>b</tspan></title>": (
                "the element `tspan` inside the `title` element is read as HTML by an HTML page that inlines the SVG",
                "fix: write the content as text only (escape `<` as `&lt;`), or remove the element",
            ),
            "<desc>a<!-- b --></desc>": (
                "a comment inside the `desc` element is read as HTML by an HTML page that inlines the SVG",
                "fix: remove the comment",
            ),
        }
        for content, (cause, fix) in cases.items():
            with self.subTest(content=content):
                with self.assertRaises(SvgSecurityError) as ctx:
                    check_security(f"{_OPEN}{content}</svg>")
                self.assertIn(cause, str(ctx.exception))
                self.assertTrue(str(ctx.exception).endswith(fix), str(ctx.exception))


class TestHrefHoldsNoWhitespace(unittest.TestCase):
    """Rule (c), closed (feat-275-svg Task 220.110, review 4 E2): an ``href`` holds no whitespace."""

    def test_a_literal_tab_line_feed_or_carriage_return_is_rejected_on_every_element(self) -> None:
        for whitespace in ("\t", "\n", "\r", "\r\n", " "):
            for href in (f"java{whitespace}script:alert(1)", f"/{whitespace}/evil.example/p", f"a{whitespace}b.html"):
                for attribute in ("href", "xlink:href"):
                    with self.subTest(whitespace=whitespace, href=href, attribute=attribute):
                        self.assertEqual(_rules(f'<a {attribute}="{href}"><rect/></a>'), [RULE_HREF])
                        self.assertEqual(_rules(f'<use {attribute}="#a{whitespace}b"/>'), [RULE_HREF])

    def test_leading_and_trailing_whitespace_is_rejected(self) -> None:
        for href in (" #b", "#b ", "\t#b", " page.html", "https://example.org/\n"):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<a href="{href}"><rect/></a>'), [RULE_HREF])
        self.assertEqual(_rules('<use xlink:href=" #b"/>'), [RULE_HREF])

    def test_a_rebound_xlink_prefix_is_checked_for_whitespace(self) -> None:
        # The first finding is the rebinding declaration (Task 240.100), the second the whitespace of rule (c).
        findings = security_findings(
            precheck(f'{_OPEN}<a xmlns:xlink="urn:x" xlink:href="java\tscript:x"><rect/></a></svg>')
        )
        self.assertEqual([finding.rule for finding in findings], [RULE_HREF, RULE_HREF])
        self.assertIn("holds whitespace", findings[1].cause)

    def test_whitespace_inside_the_base64_payload_of_an_accepted_image_is_accepted(self) -> None:
        for href in ("data:image/png;base64,AAAA\nBBBB\n  CCCC", "data:image/gif;base64,\r\n AAAA\t"):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<image href="{href}"/>'), [])

    def test_whitespace_outside_the_base64_payload_is_rejected(self) -> None:
        for href in (
            " data:image/png;base64,AAAA",
            "data:image/png; base64,AAAA",
            "data\n:image/png;base64,AAAA",
            "data:image/png;base64 ,AAAA",
            "data:image/png,AA AA",
        ):
            with self.subTest(href=href):
                self.assertEqual(_rules(f'<image href="{href}"/>'), [RULE_HREF])

    def test_an_href_in_another_namespace_is_not_checked(self) -> None:
        self.assertEqual(_rules('<rect xmlns:x="urn:example" x:href="a b"/>'), [])

    def test_the_message_names_the_whitespace_and_keeps_the_fix(self) -> None:
        with self.assertRaises(SvgSecurityError) as ctx:
            check_security(f'{_OPEN}\n<a href="java\tscript:alert(1)"><rect/></a></svg>')

        message = str(ctx.exception)
        self.assertIn("`href` of the `a` element holds whitespace (`java script:alert(1)`)", message)
        self.assertIn("(file line 2)", message)
        self.assertTrue(message.endswith("fix: remove the whitespace, or write a space as `%20`"), message)


class TestNoLiteralLineBreakInAttributeValues(unittest.TestCase):
    """Rule (h) (feat-275-svg Task 230.100, review 5 E1): no literal TAB, LF or CR in an attribute value.

    Expat normalizes each of them to a space, while an HTML page that inlines the SVG keeps it, where it
    ends a CSS string; the rule reads the raw start tag.
    """

    _BREAKS = {"\t": "tab", "\n": "line feed", "\r": "carriage return", "\r\n": "carriage return"}

    def test_the_confirmed_attack_samples_hold_the_literal_character(self) -> None:
        for name in ("css-string", "url-string", "root-background", "root-cursor"):
            for form, expected in (("lf", b"\n"), ("cr", b"\r"), ("crlf", b"\r\n")):
                with self.subTest(name=name, form=form):
                    path = _FIXTURES / f"style-line-break-{name}-{form}.svg"
                    raw = path.read_bytes()
                    self.assertIn(b"(", raw)
                    self.assertEqual(raw.count(b"\r") + raw.count(b"\n"), len(expected))
                    self.assertIn(expected, raw)

                    findings = security_findings(precheck(read_fixture(path)))

                    self.assertEqual([finding.rule for finding in findings], [RULE_ATTRIBUTE_LINE_BREAK])

    def test_a_literal_tab_line_feed_or_carriage_return_is_rejected_in_every_attribute(self) -> None:
        for character in self._BREAKS:
            for element in (
                f"<rect style=\"--x:'a{character};mask-image:url(http://evil.test/x.png);'\"/>",
                f'<rect width="1{character}0"/>',
                f'<path d="M 0 0{character}L 1 1"/>',
                f'<text x="1" font-family="{character}a">t</text>',
                f'<rect xmlns:x="urn:example" x:href="a{character}b"/>',
                f"<x:data xmlns:x=\"urn:example\" x:value='a{character}b'/>",
                f'<g xmlns:x="urn:{character}example"/>',
                f'<g xmlns="http://www.w3.org/2000/svg{character}"/>',
            ):
                with self.subTest(character=character, element=element):
                    rules = _rules(element)
                    self.assertIn(RULE_ATTRIBUTE_LINE_BREAK, rules)

    def test_the_root_and_the_specmgr_block_element_are_checked_too(self) -> None:
        content = '<svg xmlns="http://www.w3.org/2000/svg" style="a\nb"><title>t</title></svg>'
        self.assertEqual(
            [finding.rule for finding in security_findings(precheck(content))], [RULE_ATTRIBUTE_LINE_BREAK]
        )

    def test_a_character_reference_is_not_a_literal_character(self) -> None:
        for reference in ("&#9;", "&#10;", "&#13;", "&#x9;", "&#xA;", "&#xD;"):
            with self.subTest(reference=reference):
                self.assertEqual(_rules(f'<rect width="1{reference}0" style="fill:red;{reference}stroke:blue"/>'), [])

    def test_a_line_break_between_attributes_is_accepted(self) -> None:
        self.assertEqual(_rules('<rect\n\twidth="10"\r\n height=\'10\'\rstyle = "fill:red"/>'), [])

    def test_a_quote_of_the_other_kind_does_not_end_the_value(self) -> None:
        self.assertEqual(_rules("<text font-family=\"'a b'\" style='font-family:\"x\"'>t</text>"), [])
        self.assertIn(RULE_ATTRIBUTE_LINE_BREAK, _rules("<text font-family=\"'a\nb'\">t</text>"))

    def test_an_href_is_left_to_rule_c_which_rejects_the_same_characters(self) -> None:
        for character in self._BREAKS:
            for element in (
                f'<a href="java{character}script:alert(1)"><rect/></a>',
                f'<use xlink:href="#a{character}b"/>',
                f'<image href="data:image/png{character};base64,AAAA"/>',
            ):
                with self.subTest(character=character, element=element):
                    self.assertEqual(_rules(element), [RULE_HREF])

    def test_a_line_break_inside_the_base64_payload_of_an_accepted_image_is_accepted(self) -> None:
        for character in self._BREAKS:
            for attribute in ("href", "xlink:href"):
                with self.subTest(character=character, attribute=attribute):
                    self.assertEqual(_rules(f'<image {attribute}="data:image/png;base64,AAAA{character}BBBB"/>'), [])

    def test_the_message_names_the_attribute_the_character_and_the_line(self) -> None:
        for character, shown in self._BREAKS.items():
            with self.subTest(character=character):
                with self.assertRaises(SvgSecurityError) as ctx:
                    check_security(f'{_OPEN}\n<g>\n<rect width="1" style="--x:\'a{character};b\'"/></g></svg>')

                message = str(ctx.exception)
                self.assertIn(f"the attribute `style` of the `rect` element holds a literal {shown}", message)
                self.assertIn("(file line 3)", message)
                self.assertTrue(message.endswith(f"fix: {_security._FIX_LINE_BREAK}"), message)
                self.assertLessEqual(len(message), _MAX_MESSAGE)


class TestNamespaceDeclarations(unittest.TestCase):
    """Rules (b), (c) and (d) for the namespace declarations (feat-275-svg Task 240.100, review 6 G1 and G2).

    Expat does not report a declaration as an attribute, while an HTML page that inlines the SVG reads it as an
    ordinary attribute (``xmlns:u``) whose value CSS ``attr()`` can read.
    """

    _EVIL = "http://evil.test/"

    def test_the_reviewers_css_values_are_rejected_by_rule_d(self) -> None:
        # Review 6 G1: each was accepted before Task 240.100 (`validate(type="svg", full=False)` gave `valid=True`).
        rect = 'width="100" height="100" style="mask-image:attr(xmlns\\:u type(*))"'
        for value in (
            f"url({self._EVIL}ns-mask.png)",
            f"image-set(&quot;{self._EVIL}ns-is.png&quot; 1x)",
            f"url({self._EVIL}ns-fill.svg#a)",
            f"url({self._EVIL}ns-cur.png), auto",
            f"URL({self._EVIL}x.png)",
            f"u\\72l({self._EVIL}x.png)",
            "image-set(var(--x) 1x)",
        ):
            with self.subTest(value=value):
                self.assertEqual(_rules(f'<rect xmlns:u="{value}" {rect}/>'), [RULE_CSS_URL])
        self.assertEqual(_rules('<g xmlns:u="@import x"/>'), [RULE_CSS_IMPORT])

    def test_a_declaration_on_the_root_is_checked(self) -> None:
        for value in (f"url({self._EVIL}ns-bg.png)", f"image-set(&quot;{self._EVIL}ns-bg-is.png&quot; 1x)"):
            with self.subTest(value=value):
                content = (
                    f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:u="{value}" '
                    'style="background-image:attr(xmlns\\:u type(*))"><title>t</title></svg>'
                )
                findings = security_findings(precheck(content))
                self.assertEqual([(finding.rule, finding.line) for finding in findings], [(RULE_CSS_URL, 1)])

    def test_the_default_declaration_is_checked_too(self) -> None:
        self.assertIn(RULE_CSS_URL, _rules(f'<x:g xmlns:x="urn:x"><g xmlns="url({self._EVIL}x.png)"/></x:g>'))

    def test_a_fragment_url_in_a_declaration_is_accepted(self) -> None:
        self.assertEqual(_rules('<rect xmlns:u="url(#a)"/>'), [])

    def test_a_prefix_is_checked_by_the_names_of_rule_b_without_regard_to_case(self) -> None:
        # Review 6 G2: each was accepted before Task 240.100 (and inert in Chromium).
        cases = {
            '<g xmlns:onload="alert(1)"/>': RULE_EVENT_ATTRIBUTE,
            '<a xmlns:onclick="alert(2)"><rect/></a>': RULE_EVENT_ATTRIBUTE,
            '<g xmlns:ONLOAD="urn:x"/>': RULE_EVENT_ATTRIBUTE,
            '<image xmlns:src="urn:x"/>': RULE_URL_ATTRIBUTE,
            '<g xmlns:Background="urn:x"/>': RULE_URL_ATTRIBUTE,
            '<a xmlns:href="javascript:alert(3)"><rect/></a>': RULE_HREF,
            '<a xmlns:HREF="https://example.org/ns"><rect/></a>': RULE_HREF,
        }
        for element, rule in cases.items():
            with self.subTest(element=element):
                self.assertEqual(_rules(element), [rule])

    def test_the_xlink_prefix_is_accepted_only_for_the_xlink_namespace(self) -> None:
        for value in ("javascript:alert(5)", "urn:x", "http://www.w3.org/1999/xlink/", "HTTP://www.w3.org/1999/xlink"):
            with self.subTest(value=value):
                self.assertEqual(_rules(f'<g xmlns:xlink="{value}"/>'), [RULE_HREF])
                self.assertEqual(_rules(f'<g xmlns:XLink="{value}"/>'), [RULE_HREF])
        self.assertEqual(_rules('<g xmlns:XLINK="http://www.w3.org/1999/xlink"/>'), [])

    def test_the_declarations_of_real_exports_are_accepted(self) -> None:
        for prefix, uri in (
            ("xlink", "http://www.w3.org/1999/xlink"),
            ("inkscape", "http://www.inkscape.org/namespaces/inkscape"),
            ("sodipodi", "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"),
            ("rdf", "http://www.w3.org/1999/02/22-rdf-syntax-ns#"),
            ("cc", "http://creativecommons.org/ns#"),
            ("dc", "http://purl.org/dc/elements/1.1/"),
            ("x", "adobe:ns:meta/"),
            ("ev", "http://www.w3.org/2001/xml-events"),
            ("ns1", "urn:example"),
        ):
            with self.subTest(prefix=prefix):
                self.assertEqual(_rules(f'<g xmlns:{prefix}="{uri}"/>'), [])

    def test_the_message_names_the_declaration_the_element_and_the_line(self) -> None:
        cases = {
            f'<rect xmlns:u="url({self._EVIL}a.png)"/>': (
                "a CSS `url()` in the namespace declaration `xmlns:u` of the `rect` element is a link",
                _security._FIX_REFERENCE,
            ),
            '<g xmlns:onload="x"/>': (
                "the namespace declaration `xmlns:onload` of the `g` element has a prefix that starts with `on`",
                _security._FIX_PREFIX,
            ),
            '<g xmlns:xlink="urn:x"/>': (
                "the namespace declaration `xmlns:xlink` of the `g` element binds `xlink:` to `urn:x`",
                "bind it to `http://www.w3.org/1999/xlink`, or remove the declaration",
            ),
        }
        for element, (cause, fix) in cases.items():
            with self.subTest(element=element):
                with self.assertRaises(SvgSecurityError) as ctx:
                    check_security(f"{_OPEN}\n<g>\n{element}</g></svg>")

                message = str(ctx.exception)
                self.assertIn(cause, message)
                self.assertIn("(file line 3)", message)
                self.assertTrue(message.endswith(f"fix: {fix}"), message)
                self.assertLessEqual(len(message), _MAX_MESSAGE)


class TestCheckSecurity(unittest.TestCase):
    """Tests for ``check_security`` as a whole."""

    def test_the_message_counts_the_further_findings(self) -> None:
        with self.assertRaises(SvgSecurityError) as ctx:
            check_security(f'{_OPEN}<script/><rect onclick="x"/><use href="a.svg#b"/></svg>')

        message = str(ctx.exception)
        self.assertIn("the SVG element `script` is not on the allowlist", message)
        self.assertIn("(and 2 more finding(s) of the security profile)", message)

    def test_the_messages_name_what_is_accepted_on_a_link_and_on_an_image(self) -> None:
        with self.assertRaises(SvgSecurityError) as link:
            check_security(f'{_OPEN}<a href="javascript:alert(1)"><rect/></a></svg>')
        with self.assertRaises(SvgSecurityError) as image:
            check_security(f'{_OPEN}<image href="data:image/svg+xml;base64,AAAA"/></svg>')

        self.assertIn(
            "accepted on `a`: `#fragment`, a relative reference, a http/https/mailto link", str(link.exception)
        )
        self.assertIn("accepted on `image`: `#fragment`, `data:image/gif|jpeg|png|webp`", str(image.exception))

    def test_no_message_for_an_attack_sample_is_longer_than_the_cap_of_the_validate_tool(self) -> None:
        for path in attack_files():
            with self.subTest(file=path.name):
                with self.assertRaises(SvgSecurityError) as ctx:
                    check_security(read_fixture(path))

                self.assertLessEqual(len(str(ctx.exception)), _MAX_MESSAGE)

    def test_the_precheck_runs_first(self) -> None:
        with self.assertRaises(SvgPrecheckError):
            check_security(f"<!DOCTYPE svg>{_OPEN}<script/></svg>")

    def test_text_that_is_not_well_formed_is_a_syntax_error(self) -> None:
        with self.assertRaises(SvgSyntaxError):
            check_security(f"{_OPEN}<script>")


if __name__ == "__main__":
    unittest.main()
