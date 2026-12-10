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

"""The security profile of an ``svg`` file or body (feat-275-svg Phase 100, REQ-010).

People open stored ``svg`` files in a browser or an IDE preview, embed them through ``img``, and
inline them into HTML pages (documentation sites do). The profile is a closed allowlist: what is
not on it is rejected. specmgr rejects; it never sanitizes. The profile is meant to hold under both
readings of a file: as an SVG document (opened directly, or through ``img``) and as SVG markup that
an HTML parser reads when the file's text is inlined into an HTML page (feat-275-svg Task 210.110,
owner decision 2026-12-01). It lowers the risk, but it is not a sanitizer guarantee.

The rules, checked in one expat pass with names by namespace URI, local name and prefix:

(a) Elements. An element in the SVG namespace is accepted only when its name is on the packaged
    list ``svg/data/svg_allowlist.json`` (the static drawing elements; no ``script``, no
    ``foreignObject``, no animation element). Every element in the XHTML namespace is rejected.
    An element of any other namespace (editor data) is accepted only when it is written with a
    prefix (``inkscape:``, ``sodipodi:``, ``rdf:``); an unprefixed one, also one in no namespace,
    is rejected, because an HTML parser ignores the ``xmlns`` declaration and reads
    ``<script xmlns="urn:x">`` as a script (Task 210.110).
(b) Attributes, in every namespace: no attribute whose name starts with ``on``; no
    ``xml:base`` (by the XML namespace or by the prefix ``xml:``); none of the URL-loading
    attributes of the packaged list. The same names hold for the prefix of a namespace declaration
    (Task 240.100, review 6 G2), compared without regard to case: no ``xmlns:on...`` and no
    ``xmlns:`` with a prefix of the packaged list; ``xmlns:href`` is rejected under rule ``href``, and
    ``xmlns:xlink`` is accepted only for the XLink namespace (the namespace an HTML parser maps
    ``xlink:`` to), so both readings give ``xlink:href`` the same meaning. Expat does not report a
    declaration as an attribute; it is read from expat's namespace-declaration handler.
(c) ``href`` (in no namespace, in the XLink namespace, or written with the prefix ``xlink:`` bound to
    any namespace, since an HTML parser maps the prefix, not the URI; Task 210.110) is accepted only
    as a ``#fragment``; on an SVG ``a`` element also as a relative reference or a link with a scheme of
    the packaged list; on an SVG ``image`` element also as a ``data:image/...`` URL of a raster type of
    the packaged list. An accepted ``href`` holds no whitespace (any place, leading and trailing
    included), except inside the base64 payload of an accepted ``data:image/...;base64,`` URL (Task
    220.110): every space the check sees may be a normalized TAB, LF or CR (rule (h)), which an HTML
    parser keeps and the URL parser removes (``java<TAB>script:`` is a relative reference to the
    check and a ``javascript:`` link to an inlined page; ``/<TAB>/host`` becomes a network-path
    reference). So rule (c) is the part of rule (h) for an ``href`` it checks.
(d) CSS, in every element named ``style`` (in any namespace, Task 210.110) and in every attribute
    value: ``url()`` is accepted only with a ``#fragment``, and ``@import`` is rejected. The CSS is
    read the way a browser reads it: one pass of the CSS Syntax 3 tokenizer (:mod:`._css`,
    feat-275-svg Task 200.100) cuts it into tokens, so a comment outside a string is dropped and
    every backslash escape is decoded inside its own token (``@\\69mport`` is the at-keyword
    ``import``, ``u\\72l(`` a ``url`` token), and every check runs over the tokens: an ``import``
    at-keyword is rejected; a ``url`` token (an unquoted URL) and every string whose nearest
    enclosing function is a ``url()``, ``image-set()``, ``image()`` or ``src()`` function (any
    vendor prefix) is a URL that is accepted only as a ``#fragment``; inside such a URL function,
    at any depth, a function is accepted only when it is on the packaged list (the URL functions,
    ``type()`` and the gradient functions), so ``var()``, ``env()``, ``if()``, ``attr()`` and a
    custom ``--name()``, which can substitute a string URL this check never sees, are rejected
    (Task 210.100); a ``url`` token, a string or one of these functions without its end is
    rejected. The CSS of an attribute value is the value expat reports, after its normalization;
    rule (h) makes an HTML parser read the same text. "Every attribute value" includes the value of
    every namespace declaration (``xmlns``, ``xmlns:x``), as expat's namespace-declaration handler
    reports it (Task 240.100, review 6 G1): an HTML parser reads a declaration as an ordinary
    attribute, whose value CSS ``attr()`` can read (``style="mask-image:attr(xmlns\\:u type(*))"``).
(d') The text of an SVG ``style`` element is its direct character data only, so the element
    holds no child element: a browser joins the text around a child, so ``@imp<style/>ort``
    is an ``@import`` (Task 200.110).
(e) Processing instructions: a processing instruction outside the specmgr block is accepted only
    when its target is on the packaged list (the ``plantuml``/``plantuml-src`` instructions of
    the PlantUML exports); ``xml-stylesheet`` and every other target are rejected (Task 190.100).
    An accepted one may not hold a ``>``, where an HTML parser ends it (Task 210.110). A
    processing instruction inside the block is the block rule's to reject.
(f) Comments (Task 210.110): a comment whose text starts with ``>`` or ``->`` is rejected, because
    an HTML parser ends ``<!-->`` and ``<!--->`` at once. An XML comment holds no ``--``, so in SVG
    content (where the HTML tokenizer stays in its data state, see below) every other comment ends
    at the same ``-->`` under both parsers; inside an integration point no comment is accepted
    (rule (g)), because there an open RCDATA element would end before the ``-->`` (Task 220.100).
(g) HTML integration points (Task 210.110, closed by Task 220.100): an HTML parser reads the content
    of an SVG ``title``, ``desc`` or ``foreignObject`` element as HTML, so such an element holds
    character data only. Inside one, at any depth, every element (with an end tag or as an
    empty-element tag, of any namespace), comment, CDATA section and processing instruction is
    rejected; text and character and entity references are accepted (``&lt;`` stays text under both
    parsers). ``foreignObject`` itself is not on the element list (rule (a)).
(h) Line breaks in attribute values (Task 230.100, review 5 E1): a literal TAB, LF or CR inside any
    attribute value is rejected (rule ``attribute-line-break``), on every element, in every namespace,
    the namespace declarations (``xmlns``, ``xmlns:x``) included. This is the general consequence of
    the XML attribute-value normalization: expat replaces each of these characters with a space before
    any rule sees the value, while an HTML parser keeps it, and a line break ends a CSS string
    (``style="--x:'a<LF>;mask-image:url(http://...);'"`` is one string to rule (d), while an inlined
    page ends the string at the line break and loads the ``url()``). The rule therefore reads the raw
    start tag (from the byte index of its ``<`` to its quote-aware end, :func:`._block.tag_end`). A
    character reference (``&#10;``) is not a literal character and is checked as written. An ``href``
    rule (c) checks is left to rule (c), which rejects the same characters except inside the base64
    payload of an accepted ``data:image`` URL.

The inline reading depends on these switches of the HTML tokenizer state (HTML Living Standard
13.2.5 and 13.2.6), which this profile keeps out of reach. In SVG content (foreign content) the tree
builder never switches the tokenizer: it stays in the data state, so a ``title`` or ``style`` of the
SVG namespace is an ordinary element, a comment ends at its ``-->`` (``<!-->``/``<!--->`` at once,
rule (f)), a processing instruction is a bogus comment that ends at the first ``>`` (rule (e)), and
a CDATA section is read as one. An integration point switches to HTML content (the "in body"
insertion mode): there a start tag of ``title`` or ``textarea`` switches to the RCDATA state, one of
``style``, ``xmp``, ``iframe``, ``noembed``, ``noframes`` (and ``noscript``) to the RAWTEXT state,
``script`` to the script data state and ``plaintext`` to the PLAINTEXT state, in which a comment is
text and the element ends at the first matching end tag (``</title>`` inside an XML comment, review
4 E1); a CDATA section or a processing instruction is a bogus comment that ends at the first ``>``;
an empty-element tag of an HTML element is not closed. Rule (g) rejects every element, comment,
CDATA section and processing instruction there, so no such switch can happen. No element of the
list (rule (a)) is one of the HTML elements that end SVG content ("breakout" elements such as ``p``,
``img``, ``font``).

The two readings differ in these places, and each is closed by a rule or changes no verdict:

- In an attribute value the HTML tokenizer keeps a literal TAB, LF or CR (the input stream makes a
  CR and a CR LF pair an LF), while expat normalizes each to a space; in CSS a line break ends a
  string, and the URL parser removes every TAB, LF and CR and the leading and trailing spaces and
  controls. Rule (h) rejects the characters in every attribute value, rule (c) in an ``href``
  (Tasks 220.110 and 230.100, review 4 E2, review 5 E1).
- The HTML tokenizer-state switches listed above: rules (e), (f) and (g).
- An ``xmlns`` declaration and a prefix: an HTML parser maps the prefixes ``xlink:`` and ``xml:``
  and ignores every other declaration, rules (a), (b) and (c) (Task 210.110).
- A namespace declaration itself: expat does not report it as an attribute, while an HTML parser
  reads it as an ordinary attribute (``xmlns:u``), whose value CSS ``attr()`` can read; rules (b),
  (c) and (d) check the declarations (Task 240.100, review 6 G1, G2) and rule (h) their raw values.
- Content before and after the root element: rules (e) and (f) hold there as everywhere (expat
  reports those processing instructions and comments too). The XML declaration is a bogus comment to
  an HTML parser, which ends it at the first ``>``; expat accepts no ``>`` inside a well-formed XML
  declaration, so nothing after it becomes markup. A byte order mark becomes a text character of an
  HTML page that inlines the file. No verdict changes (review 6 I1).
- Duplicate and case-varied attribute names: XML rejects a duplicate name, but ``href`` and ``HREF``
  are two attributes to XML, while an HTML parser lowercases every name and keeps the first of the
  same name. Every rule compares attribute names without regard to case and checks every spelling
  as written, so whichever one an HTML parser keeps has been checked (review 6 I1).
- NEL (U+0085) and LS (U+2028), and XML 1.1: an XML 1.1 parser reads both as line ends, expat (XML
  1.0, also for a ``version="1.1"`` declaration) and every browser read them as ordinary characters,
  and in CSS neither ends a string (only LF, CR and FF do), so no verdict changes (review 6 I1).
- A character reference from ``&#x80;`` to ``&#x9F;`` is a C1 control character to expat, while an
  HTML parser maps it to a Windows-1252 character (``&#x80;`` is the euro sign U+20AC, review 5
  I1). It is not exploitable: under both readings it is a non-ASCII character that the URL parser
  does not remove, that cannot be part of a URL scheme and that CSS reads as part of a name, so no
  verdict changes.

A URL with a control character is rejected everywhere: in an attribute value such a character
reaches the check only through a character reference (``&#9;``), because expat normalizes a literal
TAB, LF and CR to a space (review 4 D2) and rule (h) rejects the literal character. A
network-path reference (the first two characters are each ``/`` or ``\\``: ``//``, ``\\\\``,
``/\\``, ``\\/``, Task 190.120) is rejected everywhere; schemes are compared without regard to case.

Known behaviour, not a finding: a ``#fragment`` URL in an image or font context (``background-image:
url(#a)``, ``cursor:url(#a),auto``, an ``@font-face`` ``src:url(#a)``, ``image-set("#a" 1x)``, ``<image
href="#a">``) makes a browser request the document's own URL (for an inlined SVG, the URL of the host
page or of its ``<base>``), never a URL the SVG's author controls; ``mask-image:url(#b)`` requests
nothing (review 6 D1).

Remaining risk, named because the profile is no sanitizer guarantee: an ``attr()`` outside a URL
function, a string in ``@font-face`` ``src`` and in ``@namespace``, and a ``-webkit-cross-fade()``
string are not checked as URLs (no browser was found to load them). A viewer that follows neither
the HTML parsing rules nor CSS Syntax 3 is outside the profile. (The risk named in Phase 210, a
``style`` element inside an integration point read as HTML raw text, is gone: rule (g) rejects every
element there, Task 220.100.)

Every user-supplied part of a message (a name, a URL) is shortened, so a message keeps its cause,
its line and its fix within the cap of the ``ValidateResult`` (Task 190.140).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources
from xml.parsers import expat

from ._block import NAMESPACE_SEPARATOR, SVG_NAMESPACE, tag_end
from ._css import KIND_AT_KEYWORD, KIND_BAD_URL, KIND_CLOSE, KIND_FUNCTION, KIND_OPEN, KIND_STRING, KIND_URL
from ._css import css_tokens, preprocess
from ._errors import SvgSecurityError, describe, syntax_error
from ._precheck import ENCODING, precheck

__all__ = [
    "Allowlist",
    "SecurityFinding",
    "check_security",
    "load_allowlist",
    "raise_for_findings",
    "security_findings",
]

#: The XHTML namespace URI; every element in it is rejected.
XHTML_NAMESPACE = "http://www.w3.org/1999/xhtml"

#: The XLink namespace URI; ``xlink:href`` is checked like ``href``.
XLINK_NAMESPACE = "http://www.w3.org/1999/xlink"

#: The XML namespace URI (the ``xml:`` prefix); ``xml:base`` is rejected.
XML_NAMESPACE = "http://www.w3.org/XML/1998/namespace"

#: The rule names a :class:`SecurityFinding` carries, one per rule of the profile.
RULE_SVG_ELEMENT = "svg-element"
RULE_XHTML_ELEMENT = "xhtml-element"
RULE_EVENT_ATTRIBUTE = "event-attribute"
RULE_XML_BASE = "xml-base"
RULE_URL_ATTRIBUTE = "url-attribute"
RULE_HREF = "href"
RULE_CSS_URL = "css-url"
RULE_CSS_IMPORT = "css-import"
RULE_STYLE_CHILD = "style-child"
RULE_PROCESSING_INSTRUCTION = "processing-instruction"
RULE_FOREIGN_ELEMENT = "foreign-element"
RULE_COMMENT = "comment"
RULE_INTEGRATION_POINT = "html-integration-point"
RULE_ATTRIBUTE_LINE_BREAK = "attribute-line-break"

_ALLOWLIST_PACKAGE = "biz.dfch.specmgr.svg"
_ALLOWLIST_FILE = "svg_allowlist.json"
_ALLOWLIST_KEYS = frozenset(
    {
        "svg_elements",
        "forbidden_attributes",
        "link_schemes",
        "image_data_types",
        "processing_instruction_targets",
        "css_functions_in_url_functions",
    }
)

_NO_NAMESPACE = ""
_XLINK_PREFIX = "xlink"
_XML_PREFIX = "xml"
_XMLNS = "xmlns"
_EVENT_PREFIX = "on"
_BASE_ATTRIBUTE = "base"
_HREF_ATTRIBUTE = "href"
_LINK_ELEMENT = "a"
_IMAGE_ELEMENT = "image"
_STYLE_ELEMENT = "style"
_BLOCK_ELEMENT = "metadata"
_ID_ATTRIBUTE = "id"
_BLOCK_ID = "specmgr"
_CSS_IMPORT = "import"
_CSS_URL = "url"
_FRAGMENT_PREFIX = "#"
_SLASHES = "/\\"
_PAREN_OPEN = "("
_TAG_CLOSE = ">"
_COMMENT_STARTS = (">", "->")
_PAREN_CLOSE = ")"
_AT = "@"
_NETWORK_PATH_LENGTH = 2
_MAX_SHOWN = 40
_MAX_NAME = 32
_ELLIPSIS = "..."

#: The kinds :func:`_classify_url` returns.
_KIND_FRAGMENT = "a same-document fragment"
_KIND_RELATIVE = "a relative reference"
_KIND_LINK = "a link"
_KIND_DATA_IMAGE = "an embedded raster image"
_KIND_EXTERNAL = "an external reference"
_KIND_NETWORK_PATH = "a network-path reference"
_KIND_CONTROL = "a URL with a control character"
_KIND_UNTERMINATED = "an unterminated `url(`"
_KIND_UNTERMINATED_FUNCTION = "an unterminated function"

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")
_WHITESPACE = re.compile(r"\s+")
_ANY_WHITESPACE = re.compile(r"\s")
_DATA_COMMA = ","
_BASE64_SUFFIX = ";base64"

#: The raw name of a start tag (everything after ``<`` up to the first whitespace, ``/`` or ``>``).
_RAW_TAG_NAME = re.compile(rb"<[^\s/>]+")

#: One attribute of a raw, well-formed start tag: its name as written and its quoted value (quotes included).
_RAW_ATTRIBUTE = re.compile(rb"""([^\s=/>]+)\s*=\s*("[^"]*"|'[^']*')""")

#: A literal TAB, LF or CR, which expat normalizes to a space in an attribute value (Task 230.100).
_LITERAL_BREAK = re.compile(rb"[\t\n\r]")

#: The name a message gives each literal character of :data:`_LITERAL_BREAK`.
_BREAK_NAMES = {b"\t": "tab", b"\n": "line feed", b"\r": "carriage return"}

#: The CSS functions whose direct strings are URLs, matched by the end of the function's name, so
#: every vendor prefix (``-webkit-image-set``) is included: ``image-set()``, ``image()``, ``src()``.
_STRING_URL_FUNCTIONS = ("image-set", "image", "src")

#: A vendor prefix of a CSS function name (``-webkit-``), removed before the name is compared with the list of
#: the functions accepted inside a URL function. A custom function (``--name()``) has no vendor prefix.
_VENDOR_PREFIX = re.compile(r"^-[a-z0-9]+-(?=[a-z])")

#: The SVG elements whose content an HTML parser reads as HTML when the SVG is inlined into an HTML page (the
#: HTML integration points of the SVG namespace, HTML Living Standard 13.2.6.5).
_INTEGRATION_POINTS = frozenset({"title", "desc", "foreignObject"})

#: The closing bracket of each CSS block (CSS Syntax 3, 5.4.8 "Consume a simple block").
_CLOSING_BRACKETS = {"(": ")", "[": "]", "{": "}"}

#: The signature of the closure that records one finding: rule, cause, fix, line, byte index.
_Add = Callable[[str, str, str, int, int], None]

_FIX_REMOVE = "remove it, or export the image without it (specmgr rejects, it never sanitizes)"
_FIX_REFERENCE = "embed the content and refer to it as `#id`, or remove the reference"
_FIX_SUBSTITUTION = "write the `#fragment` URL directly inside the URL function, without another function"
_FIX_TEXT_ONLY = "write the content as text only (escape `<` as `&lt;`), or remove the element"
_FIX_WHITESPACE = "remove the whitespace, or write a space as `%20`"
_FIX_LINE_BREAK = "replace each tab and line break in the value with a space"
_FIX_PREFIX = "rename the prefix, or remove the declaration"
_INLINED = "an HTML page that inlines the SVG"


@dataclass(frozen=True)
class Allowlist:
    """The packaged data of the security profile (``svg/data/svg_allowlist.json``).

    Attributes:
        svg_elements: The local names of the accepted elements of the SVG namespace.
        forbidden_attributes: The local names of the URL-loading attributes that are rejected.
        link_schemes: The URL schemes accepted for the ``href`` of an SVG ``a`` element.
        image_data_types: The ``data:image/...`` subtypes accepted for the ``href`` of an SVG ``image`` element.
        processing_instruction_targets: The targets of the processing instructions accepted outside the
            specmgr block (compared case-sensitively, as XML names are).
        css_functions_in_url_functions: The CSS functions accepted inside a URL function (``url()``,
            ``image-set()``, ``image()``, ``src()``), compared without regard to case and without a vendor
            prefix (feat-275-svg Task 210.100).
    """

    svg_elements: frozenset[str]
    forbidden_attributes: frozenset[str]
    link_schemes: frozenset[str]
    image_data_types: frozenset[str]
    processing_instruction_targets: frozenset[str]
    css_functions_in_url_functions: frozenset[str]


@dataclass(frozen=True)
class SecurityFinding:
    """One violation of the security profile.

    Attributes:
        rule: The rule name, one of the ``RULE_*`` constants of this module.
        cause: What was found, as one clause.
        fix: What the author does about it, as one clause.
        line: The 1-based file line of the element the finding is on.
        index: The byte index of the element (or processing instruction) the finding is on, in
            the checked bytes; it places the finding exactly when a block was removed from the
            middle of the line (Task 200.120).
    """

    rule: str
    cause: str
    fix: str
    line: int
    index: int | None = None


@dataclass
class _Open:
    """One open element of the expat pass.

    Attributes:
        line: The 1-based file line of the start tag.
        index: The byte index of the start tag.
        is_block: Whether the element is the specmgr block.
        is_style: Whether the element is named ``style`` (in any namespace); its text is CSS.
        is_svg_style: Whether the element is an SVG ``style`` element, which holds no child element.
        integration_point: The name of the HTML integration point (``title``, ``desc``, ``foreignObject``)
            the element is or is inside of, or ``None``: an HTML page that inlines the SVG reads the
            content of such an element as HTML (feat-275-svg Task 210.110).
        parts: The direct character data of a ``style`` element, in document order.
    """

    line: int
    index: int
    is_block: bool
    is_style: bool
    is_svg_style: bool = False
    integration_point: str | None = None
    parts: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Place:
    """The element an attribute is checked on: its name and where its start tag is."""

    uri: str
    local: str
    line: int
    index: int


@dataclass(frozen=True)
class _Name:
    """An element or attribute name as expat reports it with namespace prefixes (Task 210.110).

    Attributes:
        uri: The namespace URI, an empty string for no namespace.
        local: The local name.
        prefix: The prefix the name is written with, or ``None`` for an unprefixed name.
    """

    uri: str
    local: str
    prefix: str | None


@dataclass
class _CssBlock:
    """One open function or block of a CSS text.

    Attributes:
        closer: The bracket that closes it.
        function: For a function whose strings are URLs, the name a message shows; else ``None``.
        is_function: Whether it is a function (else a ``(``, ``[`` or ``{`` block).
        start: The index of the function or block in the preprocessed CSS text.
        reported: Whether an unterminated string inside it was reported already.
    """

    closer: str
    function: str | None
    is_function: bool
    start: int
    reported: bool = False


@lru_cache(maxsize=1)
def load_allowlist() -> Allowlist:
    """Load the packaged allowlist data (cached for the life of the process).

    Returns
    -------
    Allowlist
        The six lists of ``svg/data/svg_allowlist.json``.
    """
    source = resources.files(_ALLOWLIST_PACKAGE) / "data" / _ALLOWLIST_FILE
    raw = json.loads(source.read_text(encoding=ENCODING))
    assert isinstance(raw, dict), type(raw)
    assert set(raw) == _ALLOWLIST_KEYS, sorted(raw)
    for key, values in raw.items():
        assert isinstance(values, list) and values, key
        assert all(isinstance(value, str) and value for value in values), key
        assert len(set(values)) == len(values), f"{key} holds a duplicate"

    result = Allowlist(
        svg_elements=frozenset(raw["svg_elements"]),
        forbidden_attributes=frozenset(value.lower() for value in raw["forbidden_attributes"]),
        link_schemes=frozenset(value.lower() for value in raw["link_schemes"]),
        image_data_types=frozenset(value.lower() for value in raw["image_data_types"]),
        processing_instruction_targets=frozenset(raw["processing_instruction_targets"]),
        css_functions_in_url_functions=frozenset(value.lower() for value in raw["css_functions_in_url_functions"]),
    )
    return result


def check_security(text: str) -> None:
    """Pre-check ``text`` and reject it when it is not within the security profile.

    Parameters
    ----------
    text:
        The complete text of an ``svg`` file or body.

    Raises
    ------
    SvgSecurityError
        The text violates the profile; the message names the first finding, its line and the
        fix, and the number of further findings.
    SvgParseError
        The text fails the pre-check or is not well-formed XML.
    """
    assert isinstance(text, str), type(text)

    raise_for_findings(security_findings(precheck(text)))


def raise_for_findings(findings: list[SecurityFinding]) -> None:
    """Raise :class:`SvgSecurityError` for a list of findings that is not empty.

    Parameters
    ----------
    findings:
        The findings of :func:`security_findings`.

    Raises
    ------
    SvgSecurityError
        ``findings`` is not empty.
    """
    assert isinstance(findings, list), type(findings)

    if not findings:
        return
    first = findings[0]
    further = len(findings) - 1
    note = f" (and {further} more finding(s) of the security profile)" if further else ""
    raise SvgSecurityError(describe(first.cause, first.fix, line=first.line, index=first.index, note=note))


def security_findings(data: bytes) -> list[SecurityFinding]:
    """Return every violation of the security profile in pre-checked bytes, in document order.

    Parameters
    ----------
    data:
        The UTF-8 encoding of a text that passed :func:`~._precheck.precheck`. Never call this
        with bytes that did not: the pre-check is what makes the XML parsing safe.

    Returns
    -------
    list[SecurityFinding]
        The findings; an empty list means the content is accepted.

    Raises
    ------
    SvgSyntaxError
        The bytes are not well-formed XML.
    """
    assert isinstance(data, bytes), type(data)

    allowlist = load_allowlist()
    result: list[SecurityFinding] = []
    parser = expat.ParserCreate(namespace_separator=NAMESPACE_SEPARATOR)
    parser.namespace_prefixes = True
    stack: list[_Open] = []
    declarations: list[tuple[str | None, str]] = []

    def add(rule: str, cause: str, fix: str, line: int, index: int) -> None:
        result.append(SecurityFinding(rule=rule, cause=cause, fix=fix, line=line, index=index))

    def in_block() -> bool:
        return any(entry.is_block for entry in stack)

    def integration_point() -> str | None:
        return stack[-1].integration_point if stack else None

    def declaration(prefix: str | None, uri: str | None) -> None:
        # Task 240.100: expat reports a namespace declaration here, before the start tag it is written in, and
        # never as an attribute; it is checked with that start tag.
        declarations.append((prefix, uri or _NO_NAMESPACE))

    def start(name: str, attrs: dict[str, str]) -> None:
        qualified = _split(name)
        uri, local = qualified.uri, qualified.local
        line = parser.CurrentLineNumber
        index = parser.CurrentByteIndex
        if stack and stack[-1].is_svg_style:
            cause = (
                f"the `style` element holds the element `{_name(local)}`; a style sheet is text only "
                "(a browser joins the text around it)"
            )
            add(RULE_STYLE_CHILD, cause, "write the style sheet as text, without child elements", line, index)
        inside = integration_point()
        if inside is not None:
            # Task 220.100: an integration point holds character data only, so every element inside it is rejected.
            cause = f"the element `{_name(local)}` inside the `{inside}` element is read as HTML by {_INLINED}"
            add(RULE_INTEGRATION_POINT, cause, _FIX_TEXT_ONLY, line, index)
        is_svg = uri == SVG_NAMESPACE
        is_block = is_svg and local == _BLOCK_ELEMENT and attrs.get(_ID_ATTRIBUTE) == _BLOCK_ID
        entering = local if is_svg and local in _INTEGRATION_POINTS else None
        is_style = local.lower() == _STYLE_ELEMENT
        stack.append(
            _Open(
                line=line,
                index=index,
                is_block=is_block,
                is_style=is_style,
                is_svg_style=is_svg and local == _STYLE_ELEMENT,
                integration_point=inside or entering,
            )
        )
        if is_svg and local not in allowlist.svg_elements:
            add(
                RULE_SVG_ELEMENT,
                f"the SVG element `{_name(local)}` is not on the allowlist of drawing elements",
                _FIX_REMOVE,
                line,
                index,
            )
        elif uri == XHTML_NAMESPACE:
            cause = f"the XHTML element `{_name(local)}` is not accepted (no XHTML content, no `foreignObject`)"
            fix = "export the labels as SVG `text` elements, without `foreignObject`"
            add(RULE_XHTML_ELEMENT, cause, fix, line, index)
        elif not is_svg and qualified.prefix is None:
            namespace = f"the namespace `{_shown(uri)}`" if uri else "no namespace"
            cause = (
                f"the element `{_name(local)}` in {namespace} has no prefix, so {_INLINED} reads it as an SVG "
                "or HTML element"
            )
            fix = 'write editor data with a namespace prefix (`<x:name xmlns:x="...">`), or remove it'
            add(RULE_FOREIGN_ELEMENT, cause, fix, line, index)
        place = _Place(uri, local, line, index)
        for prefix, uri_value in declarations:
            _check_declaration(allowlist, place, prefix, uri_value, add)
        declarations.clear()
        for attr_name, value in attrs.items():
            _check_attribute(allowlist, place, _split(attr_name), value, add)
        _check_line_breaks(data, place, attrs, add)

    def end(_name: str) -> None:
        element = stack.pop()
        if element.is_style:
            _check_css("".join(element.parts), "the `style` element", element.line, element.index, add)

    def chars(text: str) -> None:
        # Only the direct character data of a `style` element is its style sheet (CDATA sections and the text
        # around a comment or a processing instruction are joined, as a browser joins them).
        if stack and stack[-1].is_style:
            stack[-1].parts.append(text)

    def instruction(target: str, data_: str) -> None:
        if in_block():
            return
        line, index = parser.CurrentLineNumber, parser.CurrentByteIndex
        if target not in allowlist.processing_instruction_targets:
            targets = ", ".join(f"`{name}`" for name in sorted(allowlist.processing_instruction_targets))
            cause = (
                f"outside the specmgr block only the processing instructions {targets} are accepted, "
                f"not `<?{_name(target)}`"
            )
            fix = "remove it (an `xml-stylesheet` instruction loads a style sheet or a transformation)"
            add(RULE_PROCESSING_INSTRUCTION, cause, fix, line, index)
        elif _TAG_CLOSE in data_:
            cause = f"the processing instruction `<?{_name(target)}` holds a `>`, where {_INLINED} ends it"
            add(RULE_PROCESSING_INSTRUCTION, cause, "remove the `>` from the instruction, or remove it", line, index)
        inside = integration_point()
        if inside is not None:
            cause = f"a processing instruction inside the `{inside}` element is read as HTML by {_INLINED}"
            add(RULE_INTEGRATION_POINT, cause, "remove the processing instruction", line, index)

    def comment(text: str) -> None:
        if in_block():
            return
        line, index = parser.CurrentLineNumber, parser.CurrentByteIndex
        opening = next((candidate for candidate in _COMMENT_STARTS if text.startswith(candidate)), None)
        if opening is not None:
            cause = f"the comment's text starts with `{opening}`, so {_INLINED} ends it at once (`<!--{opening}`)"
            add(RULE_COMMENT, cause, "start the comment's text with a space, or remove the comment", line, index)
        inside = integration_point()
        if inside is not None:
            cause = f"a comment inside the `{inside}` element is read as HTML by {_INLINED}"
            add(RULE_INTEGRATION_POINT, cause, "remove the comment", line, index)

    def cdata() -> None:
        inside = integration_point()
        if inside is not None:
            cause = f"a CDATA section inside the `{inside}` element is read as HTML markup by {_INLINED}"
            fix = "write the text as escaped character data (`&lt;`), without a CDATA section"
            add(RULE_INTEGRATION_POINT, cause, fix, parser.CurrentLineNumber, parser.CurrentByteIndex)

    parser.StartNamespaceDeclHandler = declaration
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    parser.ProcessingInstructionHandler = instruction
    parser.CommentHandler = comment
    parser.StartCdataSectionHandler = cdata
    try:
        parser.Parse(data, True)
    except expat.ExpatError as error:
        raise syntax_error(error, index=parser.ErrorByteIndex) from error
    return result


def _split(name: str) -> _Name:
    """Split a name expat reports with namespace prefixes into its namespace URI, local name and prefix."""
    uri, separator, rest = name.partition(NAMESPACE_SEPARATOR)
    if not separator:
        result_plain = _Name(uri=_NO_NAMESPACE, local=name, prefix=None)
        return result_plain
    local, separator, prefix = rest.partition(NAMESPACE_SEPARATOR)
    result = _Name(uri=uri, local=local, prefix=prefix if separator else None)
    return result


def _check_attribute(allowlist: Allowlist, place: _Place, attr_name: _Name, value: str, add: _Add) -> None:
    """Apply the rules (b), (c) and (d) to one attribute of the element at ``place``.

    An attribute written with the prefix ``xlink:`` or ``xml:`` is checked by that prefix as well as by its
    namespace URI, because an HTML page that inlines the SVG maps the prefix, not the URI (Task 210.110).
    """
    uri, local, line, index = place.uri, place.local, place.line, place.index
    attr_uri, attr_local = attr_name.uri, attr_name.local
    prefix = (attr_name.prefix or "").lower()
    lowered = attr_local.lower()
    where = f"the attribute `{_name(attr_local)}` of the `{_name(local)}` element"

    if lowered.startswith(_EVENT_PREFIX):
        add(RULE_EVENT_ATTRIBUTE, f"{where} is an event handler (its name starts with `on`)", _FIX_REMOVE, line, index)
    if (attr_uri == XML_NAMESPACE or prefix == _XML_PREFIX) and lowered == _BASE_ATTRIBUTE:
        add(
            RULE_XML_BASE,
            f"the `xml:base` attribute of the `{_name(local)}` element changes where references point",
            _FIX_REMOVE,
            line,
            index,
        )
    if lowered in allowlist.forbidden_attributes:
        add(RULE_URL_ATTRIBUTE, f"{where} can load a resource and is not accepted", _FIX_REMOVE, line, index)

    if _is_href(attr_name):
        kind = _classify_url(value, allowlist)
        allowed = {_KIND_FRAGMENT}
        accepted = "accepted here: `#fragment`"
        if uri == SVG_NAMESPACE and local == _LINK_ELEMENT:
            allowed |= {_KIND_LINK, _KIND_RELATIVE}
            schemes = "/".join(sorted(allowlist.link_schemes))
            accepted = f"accepted on `a`: `#fragment`, a relative reference, a {schemes} link"
        if uri == SVG_NAMESPACE and local == _IMAGE_ELEMENT:
            allowed |= {_KIND_DATA_IMAGE}
            types = "|".join(sorted(allowlist.image_data_types))
            accepted = f"accepted on `image`: `#fragment`, `data:image/{types}`"
        if kind not in allowed:
            cause = f"`{_name(attr_local)}` of the `{_name(local)}` element is {kind} (`{_shown(value)}`); {accepted}"
            add(RULE_HREF, cause, _FIX_REFERENCE, line, index)
        elif _holds_whitespace(value, kind):
            cause = (
                f"`{_name(attr_local)}` of the `{_name(local)}` element holds whitespace (`{_shown(value)}`), "
                f"where {_INLINED} may keep a tab or a line break that its URL parser removes"
            )
            add(RULE_HREF, cause, _FIX_WHITESPACE, line, index)

    _check_css(value, where, line, index, add)


def _check_declaration(allowlist: Allowlist, place: _Place, prefix: str | None, value: str, add: _Add) -> None:
    """Apply the rules (b), (c) and (d) to one namespace declaration of the element at ``place`` (Task 240.100).

    Expat does not report a namespace declaration as an attribute, but an HTML page that inlines the SVG reads it
    as an ordinary attribute (``xmlns:u``), whose value CSS ``attr()`` can read (review 6 G1). So its value, as
    expat reports it (entity references decoded, normalized like an attribute value), is checked by rule (d), and
    its prefix by the names of rule (b), compared without regard to case as an HTML parser compares them: a prefix
    that starts with ``on`` or is one of the URL-loading attribute names, and the prefix ``href``, are rejected
    (review 6 G2). The prefix ``xlink`` is accepted only when it is bound to the XLink namespace, the namespace an
    HTML parser maps ``xlink:`` to, so both readings give ``xlink:href`` the same meaning.
    """
    written = f"{_XMLNS}:{prefix}" if prefix else _XMLNS
    where = f"the namespace declaration `{_name(written)}` of the `{_name(place.local)}` element"
    line, index = place.line, place.index
    lowered = (prefix or "").lower()
    if lowered.startswith(_EVENT_PREFIX):
        cause = f"{where} has a prefix that starts with `on`, the name of an event handler"
        add(RULE_EVENT_ATTRIBUTE, cause, _FIX_PREFIX, line, index)
    if lowered in allowlist.forbidden_attributes:
        cause = f"{where} has the name of an attribute that can load a resource as its prefix"
        add(RULE_URL_ATTRIBUTE, cause, _FIX_PREFIX, line, index)
    if lowered == _HREF_ATTRIBUTE:
        add(RULE_HREF, f"{where} has the prefix `href`, the name of a link", _FIX_PREFIX, line, index)
    if lowered == _XLINK_PREFIX and value != XLINK_NAMESPACE:
        cause = f"{where} binds `xlink:` to `{_shown(value)}`, not to the XLink namespace an inlining HTML page uses"
        add(RULE_HREF, cause, f"bind it to `{XLINK_NAMESPACE}`, or remove the declaration", line, index)
    _check_css(value, where, line, index, add)


def _is_href(attr_name: _Name) -> bool:
    """Whether an attribute is an ``href`` rule (c) checks: in no namespace, in the XLink namespace, or ``xlink:``."""
    prefix = (attr_name.prefix or "").lower()
    result = attr_name.local.lower() == _HREF_ATTRIBUTE and (
        attr_name.uri in (_NO_NAMESPACE, XLINK_NAMESPACE) or prefix == _XLINK_PREFIX
    )
    return result


def _check_line_breaks(data: bytes, place: _Place, attrs: dict[str, str], add: _Add) -> None:
    """Apply rule (h) to the start tag at ``place``: no literal TAB, LF or CR inside an attribute value (Task 230.100).

    Expat has normalized each of these characters in an attribute value to a space already, so the rule reads the
    raw start tag (from the byte index of its ``<`` to its quote-aware end) and every attribute written in it, the
    namespace declarations (``xmlns``, ``xmlns:x``) included, which expat does not report as attributes. An HTML
    page that inlines the SVG keeps the character, where it ends a CSS string (review 5 E1). A character reference
    (``&#10;``) is not a literal character. An ``href`` that rule (c) checks is left to rule (c), which rejects
    every space in it (each may be one of these characters) outside the base64 payload of an accepted
    ``data:image`` URL, so the exception of that payload holds here too.
    """
    written = {_written_name(_split(name)): _split(name) for name in attrs}
    tag = data[place.index : tag_end(data, place.index)]
    name = _RAW_TAG_NAME.match(tag)
    assert name is not None, place.index
    for match in _RAW_ATTRIBUTE.finditer(tag, name.end()):
        found = _LITERAL_BREAK.search(match.group(2))
        if found is None:
            continue
        attr_raw = match.group(1).decode(ENCODING)
        attr_name = written.get(attr_raw)
        if attr_name is not None and _is_href(attr_name):
            continue
        cause = (
            f"the attribute `{_name(attr_raw)}` of the `{_name(place.local)}` element holds a literal "
            f"{_BREAK_NAMES[found.group()]}, a space to XML but kept by {_INLINED}"
        )
        add(RULE_ATTRIBUTE_LINE_BREAK, cause, _FIX_LINE_BREAK, place.line, place.index)


def _written_name(attr_name: _Name) -> str:
    """Return an attribute name as it is written in the start tag (``prefix:local``, or ``local`` without one)."""
    result = f"{attr_name.prefix}:{attr_name.local}" if attr_name.prefix else attr_name.local
    return result


def _check_css(css: str, where: str, line: int, index: int, add: _Add) -> None:  # pylint: disable=too-many-branches
    """Apply rule (d) to one CSS text, over the tokens of one CSS Syntax 3 tokenizer pass (Task 200.100).

    An ``import`` at-keyword is rejected. A ``url`` token and every string whose nearest enclosing
    function is a ``url()``, ``image-set()``, ``image()`` or ``src()`` function (any vendor prefix) is
    a URL that is accepted only as a ``#fragment``. Inside such a URL function, at any depth, only the
    functions of the packaged list are accepted: every other one (``var()``, ``env()``, ``if()``,
    ``attr()``, a custom ``--name()``) can substitute a string URL that is never seen here, and is
    rejected (Task 210.100). A ``url`` token or a string without its end, and a URL function that is
    still open at the end of the text, are rejected. Brackets are matched as CSS matches them: a
    ``)`` closes only a function or a ``(`` block, so a ``}`` inside a function does not end it.
    """
    if _PAREN_OPEN not in css and _AT not in css:
        # No function, `url` token or at-keyword without a literal `(` or `@` (an escape never makes one).
        return
    allowlist = load_allowlist()
    text = preprocess(css)
    stack: list[_CssBlock] = []
    for token in css_tokens(text, preprocessed=True):
        if token.kind == KIND_AT_KEYWORD:
            if token.value.lower() == _CSS_IMPORT:
                fix = "remove the `@import` and put the rules into the file"
                add(RULE_CSS_IMPORT, f"{where} holds a CSS `@import`", fix, line, index)
        elif token.kind in (KIND_URL, KIND_BAD_URL):
            kind = _classify_url(token.value, allowlist) if token.terminated else _KIND_UNTERMINATED
            if kind != _KIND_FRAGMENT:
                value = token.value if token.terminated else text[token.start :]
                cause = f"a CSS `url()` in {where} is {kind} (`{_shown(value)}`); accepted: `url(#fragment)`"
                add(RULE_CSS_URL, cause, _FIX_REFERENCE, line, index)
        elif token.kind == KIND_FUNCTION:
            outer = _open_url_function(stack)
            if outer is not None and not _accepted_inside_url_function(token.value, allowlist):
                cause = (
                    f"the CSS function `{_name(token.value)}()` inside a CSS `{outer}()` in {where} can substitute "
                    "a URL; accepted there: strings, `url()`, `type()`, the gradient functions"
                )
                add(RULE_CSS_URL, cause, _FIX_SUBSTITUTION, line, index)
            function = _url_function(token.value)
            stack.append(_CssBlock(closer=_PAREN_CLOSE, function=function, is_function=True, start=token.start))
        elif token.kind == KIND_OPEN:
            closer = _CLOSING_BRACKETS[token.value]
            stack.append(_CssBlock(closer=closer, function=None, is_function=False, start=token.start))
        elif token.kind == KIND_CLOSE:
            if stack and stack[-1].closer == token.value:
                stack.pop()
        elif token.kind == KIND_STRING:
            block = _nearest_function(stack)
            if block is None or block.function is None:
                continue
            if token.terminated:
                kind, value = _classify_url(token.value, allowlist), token.value
            else:
                kind, value = _KIND_UNTERMINATED_FUNCTION, text[token.start :]
                block.reported = True
            if kind != _KIND_FRAGMENT:
                add(RULE_CSS_URL, _string_cause(block.function, where, kind, value), _FIX_REFERENCE, line, index)
    for block in stack:
        if block.function is not None and not block.reported:
            cause = _string_cause(block.function, where, _KIND_UNTERMINATED_FUNCTION, text[block.start :])
            add(RULE_CSS_URL, cause, _FIX_REFERENCE, line, index)


def _open_url_function(stack: list[_CssBlock]) -> str | None:
    """Return the name of the innermost open URL function on ``stack``, at any depth, or ``None``."""
    result = next((block.function for block in reversed(stack) if block.function is not None), None)
    return result


def _nearest_function(stack: list[_CssBlock]) -> _CssBlock | None:
    """Return the innermost open function on ``stack`` (a ``(``, ``[`` or ``{`` block is skipped), or ``None``."""
    result = next((block for block in reversed(stack) if block.is_function), None)
    return result


def _accepted_inside_url_function(name: str, allowlist: Allowlist) -> bool:
    """Whether the CSS function ``name`` is accepted inside a URL function (the packaged list, Task 210.100)."""
    lowered = name.lower()
    result = _VENDOR_PREFIX.sub("", lowered) in allowlist.css_functions_in_url_functions
    return result


def _url_function(name: str) -> str | None:
    """Return the name a message shows for a function whose direct strings are URLs, or ``None`` for another one."""
    lowered = name.lower()
    if lowered == _CSS_URL:
        return _CSS_URL
    result = next((base for base in _STRING_URL_FUNCTIONS if lowered.endswith(base)), None)
    return result


def _string_cause(function: str, where: str, kind: str, value: str) -> str:
    """Return the cause for a string of the URL function ``function`` that is not a ``#fragment``."""
    if function == _CSS_URL:
        result_url = f"a CSS `url()` in {where} is {kind} (`{_shown(value)}`); accepted: `url(#fragment)`"
        return result_url
    result = f"a string in a CSS `{function}()` in {where} is {kind} (`{_shown(value)}`); accepted: `#fragment`"
    return result


def _classify_url(value: str, allowlist: Allowlist) -> str:
    """Return the kind of a URL value, one of the ``_KIND_*`` constants."""
    if _CONTROL.search(value):
        return _KIND_CONTROL
    value = value.strip(" ")
    if value.startswith(_FRAGMENT_PREFIX):
        return _KIND_FRAGMENT
    if len(value) >= _NETWORK_PATH_LENGTH and value[0] in _SLASHES and value[1] in _SLASHES:
        return _KIND_NETWORK_PATH
    match = _SCHEME.match(value)
    if match is None:
        return _KIND_RELATIVE
    scheme = match.group(1).lower()
    if scheme in allowlist.link_schemes:
        return _KIND_LINK
    compact = _WHITESPACE.sub("", value).lower()
    if any(compact.startswith((f"data:image/{kind};", f"data:image/{kind},")) for kind in allowlist.image_data_types):
        return _KIND_DATA_IMAGE
    result = _KIND_EXTERNAL
    return result


def _holds_whitespace(value: str, kind: str) -> bool:
    """Whether an accepted ``href`` value holds whitespace outside the base64 payload of a ``data:image`` URL.

    Expat has normalized a literal TAB, LF and CR in an attribute value to a space already, so every
    space may be a normalized tab or line break, which an HTML parser keeps and the URL parser
    removes (``java<TAB>script:`` is a ``javascript:`` link there; feat-275-svg Task 220.110). Only
    the payload after the comma of an accepted ``data:image/...;base64,`` URL may hold whitespace
    (a base64 decoder skips it, and it is after the scheme and the media type).
    """
    head, comma, _payload = value.partition(_DATA_COMMA)
    if kind == _KIND_DATA_IMAGE and comma and head.lower().endswith(_BASE64_SUFFIX):
        result_payload = _ANY_WHITESPACE.search(head) is not None
        return result_payload
    result = _ANY_WHITESPACE.search(value) is not None
    return result


def _shown(value: str, limit: int = _MAX_SHOWN) -> str:
    """Return ``value`` for a message: control and non-ASCII characters made visible, at most ``limit`` characters."""
    escaped = value.encode("unicode_escape").decode("ascii")
    result = escaped if len(escaped) <= limit else escaped[:limit] + _ELLIPSIS
    return result


def _name(name: str) -> str:
    """Return an element, attribute or target name of the content, shortened for a message."""
    result = _shown(name, _MAX_NAME)
    return result
