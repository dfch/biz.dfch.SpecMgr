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
    RULE_CSS_IMPORT,
    RULE_CSS_URL,
    RULE_EVENT_ATTRIBUTE,
    RULE_HREF,
    RULE_SVG_ELEMENT,
    RULE_URL_ATTRIBUTE,
    RULE_XHTML_ELEMENT,
    RULE_XML_BASE,
    check_security,
    load_allowlist,
    security_findings,
)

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

        self.assertEqual(sorted(raw), ["forbidden_attributes", "image_data_types", "link_schemes", "svg_elements"])
        self.assertEqual(sut.svg_elements, frozenset(raw["svg_elements"]))
        self.assertEqual(sut.forbidden_attributes, frozenset(raw["forbidden_attributes"]))
        self.assertEqual(sut.link_schemes, frozenset(raw["link_schemes"]))
        self.assertEqual(sut.image_data_types, frozenset(raw["image_data_types"]))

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


class TestElementRule(unittest.TestCase):
    """Rule (a): elements by namespace."""

    def test_element_names_are_case_sensitive(self) -> None:
        self.assertEqual(_rules("<Rect/>"), [RULE_SVG_ELEMENT])
        self.assertEqual(_rules("<foreignobject/>"), [RULE_SVG_ELEMENT])

    def test_every_xhtml_element_is_rejected(self) -> None:
        self.assertEqual(_rules('<p xmlns="http://www.w3.org/1999/xhtml">x</p>'), [RULE_XHTML_ELEMENT])

    def test_elements_of_other_namespaces_are_accepted(self) -> None:
        content = (
            '<metadata><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:script/></rdf:RDF>'
            '</metadata><script xmlns="">not an svg script</script>'
        )

        self.assertEqual(_rules(content), [])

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
        self.assertEqual(_rules('<use href="#a"/><use xlink:href=" #b"/><a href="#c"/><image href="#d"/>'), [])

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
        for href in ("//example.org/x", "\\\\server\\share"):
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

    def test_text_outside_style_elements_is_not_css(self) -> None:
        self.assertEqual(_rules("<text>@import url(https://example.org/)</text><desc>url(x)</desc>"), [])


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
