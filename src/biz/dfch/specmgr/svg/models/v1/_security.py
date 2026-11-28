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
    with a ``#fragment``, and ``@import`` is rejected.

A URL with a control character, and a reference that starts with ``//`` or ``\\\\``, is rejected
everywhere; schemes are compared without regard to case.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from xml.parsers import expat

from ._block import NAMESPACE_SEPARATOR, SVG_NAMESPACE, split_name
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

_ALLOWLIST_PACKAGE = "biz.dfch.specmgr.svg"
_ALLOWLIST_FILE = "svg_allowlist.json"
_ALLOWLIST_KEYS = frozenset({"svg_elements", "forbidden_attributes", "link_schemes", "image_data_types"})

_NO_NAMESPACE = ""
_EVENT_PREFIX = "on"
_BASE_ATTRIBUTE = "base"
_HREF_ATTRIBUTE = "href"
_LINK_ELEMENT = "a"
_IMAGE_ELEMENT = "image"
_STYLE_ELEMENT = "style"
_CSS_IMPORT = "@import"
_CSS_URL_OPEN = "url("
_CSS_URL_CLOSE = ")"
_FRAGMENT_PREFIX = "#"
_NETWORK_PATH_PREFIXES = ("//", "\\\\")
_QUOTES = "\"'"
_MAX_SHOWN = 40
_NOT_FOUND = -1

#: The kinds :func:`_classify_url` returns.
_KIND_FRAGMENT = "a same-document fragment"
_KIND_RELATIVE = "a relative reference"
_KIND_LINK = "a link"
_KIND_DATA_IMAGE = "an embedded raster image"
_KIND_EXTERNAL = "an external reference"
_KIND_NETWORK_PATH = "a network-path reference"
_KIND_CONTROL = "a URL with a control character"
_KIND_UNTERMINATED = "an unterminated `url(`"

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):")
_WHITESPACE = re.compile(r"\s+")
_URL_FUNCTION = re.compile(r"url\(", re.IGNORECASE)

#: The signature of the closure that records one finding: rule, cause, fix, line.
_Add = Callable[[str, str, str, int], None]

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
    """

    svg_elements: frozenset[str]
    forbidden_attributes: frozenset[str]
    link_schemes: frozenset[str]
    image_data_types: frozenset[str]


@dataclass(frozen=True)
class SecurityFinding:
    """One violation of the security profile.

    Attributes:
        rule: The rule name, one of the ``RULE_*`` constants of this module.
        cause: What was found, as one clause.
        fix: What the author does about it, as one clause.
        line: The 1-based file line of the element the finding is on.
    """

    rule: str
    cause: str
    fix: str
    line: int


@lru_cache(maxsize=1)
def load_allowlist() -> Allowlist:
    """Load the packaged allowlist data (cached for the life of the process).

    Returns
    -------
    Allowlist
        The four lists of ``svg/data/svg_allowlist.json``.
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
    cause = first.cause
    further = len(findings) - 1
    if further:
        cause += f" (and {further} more finding(s) of the security profile)"
    raise SvgSecurityError(describe(cause, first.fix, line=first.line))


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
    stack: list[tuple[str, str, int]] = []
    style_parts: list[str] = []

    def add(rule: str, cause: str, fix: str, line: int) -> None:
        result.append(SecurityFinding(rule=rule, cause=cause, fix=fix, line=line))

    def start(name: str, attrs: dict[str, str]) -> None:
        uri, local = split_name(name)
        line = parser.CurrentLineNumber
        stack.append((uri, local, line))
        if uri == SVG_NAMESPACE and local not in allowlist.svg_elements:
            add(
                RULE_SVG_ELEMENT,
                f"the SVG element `{local}` is not on the allowlist of drawing elements",
                _FIX_REMOVE,
                line,
            )
        elif uri == XHTML_NAMESPACE:
            cause = f"the XHTML element `{local}` is not accepted (no XHTML content, no `foreignObject`)"
            add(RULE_XHTML_ELEMENT, cause, "export the labels as SVG `text` elements, without `foreignObject`", line)
        for attr_name, value in attrs.items():
            _check_attribute(allowlist, uri, local, attr_name, value, line, add)

    def end(_name: str) -> None:
        uri, local, line = stack.pop()
        if uri == SVG_NAMESPACE and local == _STYLE_ELEMENT:
            _check_css("".join(style_parts), "the `style` element", line, add)
            style_parts.clear()

    def chars(text: str) -> None:
        if stack and stack[-1][0] == SVG_NAMESPACE and stack[-1][1] == _STYLE_ELEMENT:
            style_parts.append(text)

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    try:
        parser.Parse(data, True)
    except expat.ExpatError as error:
        raise syntax_error(error) from error
    return result


def _check_attribute(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    allowlist: Allowlist,
    uri: str,
    local: str,
    attr_name: str,
    value: str,
    line: int,
    add: _Add,
) -> None:
    """Apply the rules (b), (c) and (d) to one attribute of the element ``{uri}local``."""
    attr_uri, attr_local = split_name(attr_name)
    lowered = attr_local.lower()
    where = f"the attribute `{attr_local}` of the `{local}` element"

    if lowered.startswith(_EVENT_PREFIX):
        add(RULE_EVENT_ATTRIBUTE, f"{where} is an event handler (its name starts with `on`)", _FIX_REMOVE, line)
    if attr_uri == XML_NAMESPACE and attr_local == _BASE_ATTRIBUTE:
        add(
            RULE_XML_BASE,
            f"the `xml:base` attribute of the `{local}` element changes where references point",
            _FIX_REMOVE,
            line,
        )
    if lowered in allowlist.forbidden_attributes:
        add(RULE_URL_ATTRIBUTE, f"{where} can load a resource and is not accepted", _FIX_REMOVE, line)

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
            cause = f"`{attr_local}` of the `{local}` element is {kind} (`{_shown(value)}`); {accepted}"
            add(RULE_HREF, cause, _FIX_REFERENCE, line)

    _check_css(value, where, line, add)


def _check_css(css: str, where: str, line: int, add: _Add) -> None:
    """Apply rule (d) to one CSS text: no ``@import``, and ``url()`` only with a ``#fragment``."""
    lowered = css.lower()
    if _CSS_IMPORT in lowered:
        add(
            RULE_CSS_IMPORT,
            f"{where} holds a CSS `@import`",
            "remove the `@import` and put the rules into the file",
            line,
        )
    if _CSS_URL_OPEN not in lowered:
        return
    allowlist = load_allowlist()
    for match in _URL_FUNCTION.finditer(css):
        close = css.find(_CSS_URL_CLOSE, match.end())
        if close == _NOT_FOUND:
            kind, value = _KIND_UNTERMINATED, css[match.start() :]
        else:
            value = css[match.end() : close].strip().strip(_QUOTES).strip()
            kind = _classify_url(value, allowlist)
        if kind != _KIND_FRAGMENT:
            cause = f"a CSS `url()` in {where} is {kind} (`{_shown(value)}`); accepted: `url(#fragment)`"
            add(RULE_CSS_URL, cause, _FIX_REFERENCE, line)


def _classify_url(value: str, allowlist: Allowlist) -> str:
    """Return the kind of a URL value, one of the ``_KIND_*`` constants."""
    if _CONTROL.search(value):
        return _KIND_CONTROL
    value = value.strip(" ")
    if value.startswith(_FRAGMENT_PREFIX):
        return _KIND_FRAGMENT
    if value.startswith(_NETWORK_PATH_PREFIXES):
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


def _shown(value: str) -> str:
    """Return ``value`` shortened for a message, with control characters made visible."""
    shortened = value if len(value) <= _MAX_SHOWN else value[:_MAX_SHOWN] + "..."
    result = shortened.encode("unicode_escape").decode("ascii")
    return result
