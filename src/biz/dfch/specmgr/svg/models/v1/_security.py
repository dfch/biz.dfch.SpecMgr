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

People open stored ``svg`` files in a browser or an IDE preview. The profile is a closed
allowlist: what is not on it is rejected. specmgr rejects; it never sanitizes. The profile
lowers the risk, but it is not a sanitizer guarantee.

The rules, checked in one expat pass with names by namespace URI and local name:

(a) Elements. An element in the SVG namespace is accepted only when its name is on the packaged
    list ``svg/data/svg_allowlist.json`` (the static drawing elements; no ``script``, no
    ``foreignObject``, no animation element). Every element in the XHTML namespace is rejected.
    Elements of any other namespace (editor data) are accepted.
(b) Attributes, in every namespace: no attribute whose name starts with ``on``; no
    ``xml:base``; none of the URL-loading attributes of the packaged list.
(c) ``href`` (in no namespace or in the XLink namespace) is accepted only as a ``#fragment``;
    on an SVG ``a`` element also as a relative reference or a link with a scheme of the
    packaged list; on an SVG ``image`` element also as a ``data:image/...`` URL of a raster
    type of the packaged list.
(d) CSS, in SVG ``style`` elements and in every attribute value: ``url()`` is accepted only
    with a ``#fragment``, and ``@import`` is rejected. The CSS is read the way a browser reads
    it: one pass of the CSS Syntax 3 tokenizer (:mod:`._css`, feat-275-svg Task 200.100) cuts it
    into tokens, so a comment outside a string is dropped and every backslash escape is decoded
    inside its own token (``@\\69mport`` is the at-keyword ``import``, ``u\\72l(`` a ``url``
    token), and every check runs over the tokens: an ``import`` at-keyword is rejected; a
    ``url`` token (an unquoted URL) and every string directly inside a ``url()``,
    ``image-set()``, ``image()`` or ``src()`` function (any vendor prefix) is a URL that is
    accepted only as a ``#fragment``; a ``url`` token, a string or one of these functions
    without its end is rejected.
(d') The text of an SVG ``style`` element is its direct character data only, so the element
    holds no child element: a browser joins the text around a child, so ``@imp<style/>ort``
    is an ``@import`` (Task 200.110).
(e) Processing instructions: a processing instruction outside the specmgr block is accepted only
    when its target is on the packaged list (the ``plantuml``/``plantuml-src`` instructions of
    the PlantUML exports); ``xml-stylesheet`` and every other target are rejected (Task 190.100).
    A processing instruction inside the block is the block rule's to reject.

A URL with a control character, and a network-path reference (the first two characters are each
``/`` or ``\\``: ``//``, ``\\\\``, ``/\\``, ``\\/``, Task 190.120), is rejected everywhere; schemes
are compared without regard to case.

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

from ._block import NAMESPACE_SEPARATOR, SVG_NAMESPACE, split_name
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

_ALLOWLIST_PACKAGE = "biz.dfch.specmgr.svg"
_ALLOWLIST_FILE = "svg_allowlist.json"
_ALLOWLIST_KEYS = frozenset(
    {"svg_elements", "forbidden_attributes", "link_schemes", "image_data_types", "processing_instruction_targets"}
)

_NO_NAMESPACE = ""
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

#: The CSS functions whose direct strings are URLs, matched by the end of the function's name, so
#: every vendor prefix (``-webkit-image-set``) is included: ``image-set()``, ``image()``, ``src()``.
_STRING_URL_FUNCTIONS = ("image-set", "image", "src")

#: The closing bracket of each CSS block (CSS Syntax 3, 5.4.8 "Consume a simple block").
_CLOSING_BRACKETS = {"(": ")", "[": "]", "{": "}"}

#: The signature of the closure that records one finding: rule, cause, fix, line, byte index.
_Add = Callable[[str, str, str, int, int], None]

_FIX_REMOVE = "remove it, or export the image without it (specmgr rejects, it never sanitizes)"
_FIX_REFERENCE = "embed the content and refer to it as `#id`, or remove the reference"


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
    """

    svg_elements: frozenset[str]
    forbidden_attributes: frozenset[str]
    link_schemes: frozenset[str]
    image_data_types: frozenset[str]
    processing_instruction_targets: frozenset[str]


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
        is_style: Whether the element is an SVG ``style`` element.
        parts: The direct character data of a ``style`` element, in document order.
    """

    line: int
    index: int
    is_block: bool
    is_style: bool
    parts: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Place:
    """The element an attribute is checked on: its name and where its start tag is."""

    uri: str
    local: str
    line: int
    index: int


@dataclass
class _CssBlock:
    """One open function or block of a CSS text.

    Attributes:
        closer: The bracket that closes it.
        function: For a function whose direct strings are URLs, the name a message shows; else ``None``.
        start: The index of the function or block in the preprocessed CSS text.
        reported: Whether an unterminated string inside it was reported already.
    """

    closer: str
    function: str | None
    start: int
    reported: bool = False


@lru_cache(maxsize=1)
def load_allowlist() -> Allowlist:
    """Load the packaged allowlist data (cached for the life of the process).

    Returns
    -------
    Allowlist
        The five lists of ``svg/data/svg_allowlist.json``.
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
    stack: list[_Open] = []

    def add(rule: str, cause: str, fix: str, line: int, index: int) -> None:
        result.append(SecurityFinding(rule=rule, cause=cause, fix=fix, line=line, index=index))

    def start(name: str, attrs: dict[str, str]) -> None:
        uri, local = split_name(name)
        line = parser.CurrentLineNumber
        index = parser.CurrentByteIndex
        if stack and stack[-1].is_style:
            cause = (
                f"the `style` element holds the element `{_name(local)}`; a style sheet is text only "
                "(a browser joins the text around it)"
            )
            add(RULE_STYLE_CHILD, cause, "write the style sheet as text, without child elements", line, index)
        is_svg = uri == SVG_NAMESPACE
        is_block = is_svg and local == _BLOCK_ELEMENT and attrs.get(_ID_ATTRIBUTE) == _BLOCK_ID
        stack.append(_Open(line=line, index=index, is_block=is_block, is_style=is_svg and local == _STYLE_ELEMENT))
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
        for attr_name, value in attrs.items():
            _check_attribute(allowlist, _Place(uri, local, line, index), attr_name, value, add)

    def end(_name: str) -> None:
        element = stack.pop()
        if element.is_style:
            _check_css("".join(element.parts), "the `style` element", element.line, element.index, add)

    def chars(text: str) -> None:
        # Only the direct character data of a `style` element is its style sheet (CDATA sections and the text
        # around a comment or a processing instruction are joined, as a browser joins them).
        if stack and stack[-1].is_style:
            stack[-1].parts.append(text)

    def instruction(target: str, _data: str) -> None:
        if any(entry.is_block for entry in stack) or target in allowlist.processing_instruction_targets:
            return
        targets = ", ".join(f"`{name}`" for name in sorted(allowlist.processing_instruction_targets))
        cause = (
            f"the processing instruction `<?{_name(target)}` is not accepted outside the specmgr block "
            f"(accepted targets: {targets})"
        )
        fix = "remove it (an `xml-stylesheet` instruction loads a style sheet or a transformation)"
        add(RULE_PROCESSING_INSTRUCTION, cause, fix, parser.CurrentLineNumber, parser.CurrentByteIndex)

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    parser.ProcessingInstructionHandler = instruction
    try:
        parser.Parse(data, True)
    except expat.ExpatError as error:
        raise syntax_error(error, index=parser.ErrorByteIndex) from error
    return result


def _check_attribute(allowlist: Allowlist, place: _Place, attr_name: str, value: str, add: _Add) -> None:
    """Apply the rules (b), (c) and (d) to one attribute of the element at ``place``."""
    uri, local, line, index = place.uri, place.local, place.line, place.index
    attr_uri, attr_local = split_name(attr_name)
    lowered = attr_local.lower()
    where = f"the attribute `{_name(attr_local)}` of the `{_name(local)}` element"

    if lowered.startswith(_EVENT_PREFIX):
        add(RULE_EVENT_ATTRIBUTE, f"{where} is an event handler (its name starts with `on`)", _FIX_REMOVE, line, index)
    if attr_uri == XML_NAMESPACE and attr_local == _BASE_ATTRIBUTE:
        add(
            RULE_XML_BASE,
            f"the `xml:base` attribute of the `{_name(local)}` element changes where references point",
            _FIX_REMOVE,
            line,
            index,
        )
    if lowered in allowlist.forbidden_attributes:
        add(RULE_URL_ATTRIBUTE, f"{where} can load a resource and is not accepted", _FIX_REMOVE, line, index)

    if lowered == _HREF_ATTRIBUTE and attr_uri in (_NO_NAMESPACE, XLINK_NAMESPACE):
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

    _check_css(value, where, line, index, add)


def _check_css(css: str, where: str, line: int, index: int, add: _Add) -> None:  # pylint: disable=too-many-branches
    """Apply rule (d) to one CSS text, over the tokens of one CSS Syntax 3 tokenizer pass (Task 200.100).

    An ``import`` at-keyword is rejected. A ``url`` token and every string directly inside a
    ``url()``, ``image-set()``, ``image()`` or ``src()`` function (any vendor prefix) is a URL that
    is accepted only as a ``#fragment``. A ``url`` token or a string without its end, and one of
    these functions that is still open at the end of the text, are rejected. Brackets are matched
    as CSS matches them: a ``)`` closes only a function or a ``(`` block, so a ``}`` inside a
    function does not end it.
    """
    if _PAREN_OPEN not in css and _AT not in css:
        # No function, `url` token or at-keyword without a literal `(` or `@` (an escape never makes one).
        return
    allowlist = load_allowlist()
    text = preprocess(css)
    stack: list[_CssBlock] = []
    for token in css_tokens(text):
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
            stack.append(_CssBlock(closer=_PAREN_CLOSE, function=_url_function(token.value), start=token.start))
        elif token.kind == KIND_OPEN:
            stack.append(_CssBlock(closer=_CLOSING_BRACKETS[token.value], function=None, start=token.start))
        elif token.kind == KIND_CLOSE:
            if stack and stack[-1].closer == token.value:
                stack.pop()
        elif token.kind == KIND_STRING and stack and stack[-1].function is not None:
            block = stack[-1]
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


def _shown(value: str, limit: int = _MAX_SHOWN) -> str:
    """Return ``value`` for a message: control and non-ASCII characters made visible, at most ``limit`` characters."""
    escaped = value.encode("unicode_escape").decode("ascii")
    result = escaped if len(escaped) <= limit else escaped[:limit] + _ELLIPSIS
    return result


def _name(name: str) -> str:
    """Return an element, attribute or target name of the content, shortened for a message."""
    result = _shown(name, _MAX_NAME)
    return result
