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

"""The specmgr block and the body of an ``svg`` file (feat-275-svg Phase 100, REQ-003 to REQ-005, REQ-008, REQ-009).

An ``svg`` document is one SVG file with two parts. The specmgr block is the one ``metadata``
element in the SVG namespace whose ``id`` attribute is ``specmgr``; its character data is the
YAML frontmatter. The body is the text of the file with the block removed.

This module finds the two parts and puts them together again:

- :func:`locate` parses the text once with ``xml.parsers.expat`` and returns the byte spans of
  the root start tag, of every element that carries ``id="specmgr"``, and of the root ``title``
  and ``desc`` elements. No hand-written XML scanner is used: expat reports the byte index of
  every start and end tag (``CurrentByteIndex``) on the UTF-8 encoding of the text.
- :func:`split` returns the frontmatter text and the body of a file with one block.
- :func:`compose` inserts the block, in its one canonical form, into a body.
- :func:`insert_title` inserts a root ``title`` element into a body that has none.

:func:`discard_block_edit`, :func:`insert_title_edit` and :func:`compose_edit` return the same
texts together with the :class:`~._lines.LineEdit` of the change, so a tool that checks the
composed text can report the lines of the text its caller submitted (feat-275-svg Task 190.130).

The block is read by its XML meaning: a CDATA section and the equivalent escaped character data
give the same frontmatter text, and the block may be at any position. It is written in one form
at one place: ``<metadata id="specmgr"><![CDATA[`` + line break + the YAML + line break +
``]]></metadata>``, directly after the root start tag and preceded by one line break.
:func:`split` removes the block and, when the block is in exactly that place, the line break
before it. That pairing gives the two properties of every write:

- P1: ``split(compose(body, frontmatter)) == (frontmatter, body)``.
- P2: a write (``split``, then ``compose``) changes no character of the body.

Two facts about expat's byte indices are used. It reports an end tag at its ``</``, but an
empty-element tag at the byte after the tag, so an element's end is taken from its own start
tag. And the end of a start tag is found by a quote-aware match, because ``>`` is legal inside
an attribute value.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from xml.parsers import expat

from ._errors import (
    SvgBlockError,
    SvgNotAdoptedError,
    SvgRootError,
    SvgTitleError,
    describe,
    reported_line,
    syntax_error,
)
from ._lines import LineEdit, line_edit
from ._precheck import ENCODING, MAX_BLOCK_BYTES, check_body_size, precheck
from ._text import normalize_text
from .frontmatter import CDATA_END

__all__ = [
    "BLOCK_ELEMENT",
    "BLOCK_ID",
    "NAMESPACE_SEPARATOR",
    "NOT_ADOPTED_MESSAGE",
    "SVG_NAMESPACE",
    "Located",
    "compose",
    "compose_edit",
    "discard_block",
    "discard_block_edit",
    "insert_title",
    "insert_title_edit",
    "locate",
    "render_block",
    "split",
    "split_name",
    "tag_end",
]

#: The SVG namespace URI.
SVG_NAMESPACE = "http://www.w3.org/2000/svg"

#: The ``id`` attribute value that marks the specmgr block.
BLOCK_ID = "specmgr"

#: The local name of the element that holds the specmgr block.
BLOCK_ELEMENT = "metadata"

#: The separator expat puts between a namespace URI and a local name. U+001F is not a legal XML
#: character, so it cannot occur in either part.
NAMESPACE_SEPARATOR = "\x1f"

#: The message of :class:`SvgNotAdoptedError` (REQ-016). It names the fix in general words and
#: holds no path and no id, because the parser never sees the file name; it is therefore
#: byte-identical on every surface that reports the same file.
NOT_ADOPTED_MESSAGE = describe(
    'the file has no specmgr block (no `metadata` element with id="specmgr"), so it is an SVG file but not a '
    "specmgr document",
    "call `adopt_svg` with this file's own path and, to keep the document's id, with the id from its file name",
)

_ROOT_ELEMENT = "svg"
_TITLE_ELEMENT = "title"
_DESC_ELEMENT = "desc"
_ID_ATTRIBUTE = "id"
_ROOT_CHILD_DEPTH = 1
_NO_NAMESPACE = ""
_PREFIX_SEPARATOR = b":"
_EMPTY_ELEMENT_TAG_END = b"/>"
_TAG_CLOSE = b">"
_LINE_BREAK = "\n"
_LINE_BREAK_BYTES = b"\n"
_SINGLE_BLOCK = 1

#: One complete tag, from ``<`` to its ``>``; a ``>`` inside a quoted attribute value is skipped.
_TAG = re.compile(rb"""<(?:[^>"']|"[^"]*"|'[^']*')*>""")

#: The raw name in a start tag: everything between ``<`` and the first whitespace, ``/`` or ``>``.
_TAG_NAME = re.compile(rb"<([^\s/>]+)")

_FIX_REIMPORT = "remove it, or import the file again with `adopt_svg` and the document's id"


@dataclass
class _Element:
    """One element the locator keeps: its name, its byte span and what it holds.

    Attributes:
        uri: The namespace URI, or an empty string for no namespace.
        local: The local name.
        start: The byte index of the ``<`` of the start tag.
        line: The 1-based file line of the start tag.
        depth: The nesting depth; the root is 0.
        marked: Whether the element carries ``id="specmgr"``.
        end: The byte index after the element's last byte; -1 until the element ends.
        parts: The character data, in document order.
        text_line: The file line of the first character that is not whitespace, or ``None``.
        child_elements: The number of child elements.
        comments: The number of comments directly inside the element.
        instructions: The number of processing instructions directly inside the element.
    """

    uri: str
    local: str
    start: int
    line: int
    depth: int
    marked: bool
    end: int = -1
    parts: list[str] = field(default_factory=list)
    text_line: int | None = None
    child_elements: int = 0
    comments: int = 0
    instructions: int = 0

    @property
    def text(self) -> str:
        """The character data of the element as one string."""
        result = "".join(self.parts)
        return result

    @property
    def is_block(self) -> bool:
        """Whether the element is a specmgr block: an SVG ``metadata`` element with the id."""
        result = self.marked and self.uri == SVG_NAMESPACE and self.local == BLOCK_ELEMENT
        return result


@dataclass(frozen=True)
class Located:
    """The result of :func:`locate`: the bytes and the spans the block and title operations need.

    Attributes:
        data: The UTF-8 encoding of the text; every index refers to it.
        root_start_tag_end: The byte index after the ``>`` of the root start tag.
        marked: Every element that carries ``id="specmgr"``, in the order the elements end.
        title: The first ``title`` element that is a direct child of the root, or ``None``.
        desc: The first ``desc`` element that is a direct child of the root, or ``None``.
    """

    data: bytes
    root_start_tag_end: int
    marked: tuple[_Element, ...]
    title: _Element | None
    desc: _Element | None

    @property
    def title_text(self) -> str | None:
        """The whitespace-normalized text of the root ``title``, or ``None`` when there is none."""
        result = None if self.title is None else normalize_text(self.title.text)
        return result

    @property
    def desc_text(self) -> str | None:
        """The whitespace-normalized text of the root ``desc``, or ``None`` when there is none."""
        result = None if self.desc is None else normalize_text(self.desc.text)
        return result


def split_name(name: str) -> tuple[str, str]:
    """Split a name expat reports with namespace processing into (namespace URI, local name).

    Parameters
    ----------
    name:
        The element or attribute name as expat reports it.

    Returns
    -------
    tuple[str, str]
        The namespace URI (an empty string for no namespace) and the local name.
    """
    assert isinstance(name, str), type(name)

    if NAMESPACE_SEPARATOR in name:
        uri, local = name.split(NAMESPACE_SEPARATOR, 1)
        result = uri, local
        return result
    result = _NO_NAMESPACE, name
    return result


def locate(text: str) -> Located:
    """Pre-check ``text`` and locate the root, the marked elements and the root title and desc.

    Parameters
    ----------
    text:
        The complete text of an ``svg`` file or body.

    Returns
    -------
    Located
        The byte spans, on the UTF-8 encoding of ``text``.

    Raises
    ------
    SvgParseError
        The text fails the pre-check, is not well-formed XML, or its root element is not an
        unprefixed ``svg`` element with content in the SVG namespace.
    """
    assert isinstance(text, str), type(text)

    result = locate_bytes(precheck(text))
    return result


def locate_bytes(data: bytes) -> Located:  # pylint: disable=too-many-statements
    """Locate the spans in pre-checked bytes; see :func:`locate`.

    Parameters
    ----------
    data:
        The UTF-8 encoding of a text that passed :func:`~._precheck.precheck`. Never call this
        with bytes that did not: the pre-check is what makes the XML parsing safe.

    Returns
    -------
    Located
        The byte spans.
    """
    assert isinstance(data, bytes), type(data)

    parser = expat.ParserCreate(namespace_separator=NAMESPACE_SEPARATOR)
    stack: list[_Element] = []
    roots: list[_Element] = []
    marked: list[_Element] = []
    titles: list[_Element] = []
    descs: list[_Element] = []

    def start(name: str, attrs: dict[str, str]) -> None:
        uri, local = split_name(name)
        element = _Element(
            uri=uri,
            local=local,
            start=parser.CurrentByteIndex,
            line=parser.CurrentLineNumber,
            depth=len(stack),
            marked=attrs.get(_ID_ATTRIBUTE) == BLOCK_ID,
        )
        if stack:
            stack[-1].child_elements += 1
        else:
            roots.append(element)
        stack.append(element)

    def end(_name: str) -> None:
        element = stack.pop()
        is_root_text = element.depth == _ROOT_CHILD_DEPTH and element.uri == SVG_NAMESPACE
        is_title = is_root_text and element.local == _TITLE_ELEMENT
        is_desc = is_root_text and element.local == _DESC_ELEMENT
        if not (element.marked or is_title or is_desc):
            return
        # expat reports an end tag at its `</`, but an empty-element tag (`<a/>`) at the byte AFTER the tag, so
        # the index alone cannot tell `<a/></b>` from `<a></a>`: the element's own start tag decides.
        own_tag_end = tag_end(data, element.start)
        if data[own_tag_end - len(_EMPTY_ELEMENT_TAG_END) : own_tag_end] == _EMPTY_ELEMENT_TAG_END:
            element.end = own_tag_end
        else:
            element.end = data.index(_TAG_CLOSE, parser.CurrentByteIndex) + len(_TAG_CLOSE)
        if element.marked:
            marked.append(element)
        if is_title and not titles:
            titles.append(element)
        if is_desc and not descs:
            descs.append(element)

    def chars(text: str) -> None:
        if not stack:
            return
        top = stack[-1]
        top.parts.append(text)
        if top.text_line is None and text.strip():
            leading = text[: len(text) - len(text.lstrip())]
            top.text_line = parser.CurrentLineNumber + leading.count(_LINE_BREAK)
        # The text of a root title or desc is all its character data, the text of its child elements included.
        if len(stack) > _ROOT_CHILD_DEPTH + 1:
            stack[_ROOT_CHILD_DEPTH].parts.append(text)

    def comment(_text: str) -> None:
        if stack:
            stack[-1].comments += 1

    def instruction(_target: str, _data: str) -> None:
        if stack:
            stack[-1].instructions += 1

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    parser.CommentHandler = comment
    parser.ProcessingInstructionHandler = instruction
    try:
        parser.Parse(data, True)
    except expat.ExpatError as error:
        raise syntax_error(error, index=parser.ErrorByteIndex) from error

    root = roots[0]
    root_start_tag_end = _check_root(data, root)
    result = Located(
        data=data,
        root_start_tag_end=root_start_tag_end,
        marked=tuple(marked),
        title=titles[0] if titles else None,
        desc=descs[0] if descs else None,
    )
    return result


def tag_end(data: bytes, start: int) -> int:
    """Return the index after the ``>`` that closes the tag starting at ``start`` (quote-aware)."""
    match = _TAG.match(data, start)
    assert match is not None, start
    result = match.end()
    return result


def _check_root(data: bytes, root: _Element) -> int:
    """Check the form of the root element and return the index after its start tag (REQ-009)."""
    if root.uri != SVG_NAMESPACE or root.local != _ROOT_ELEMENT:
        namespace = f"the namespace `{root.uri}`" if root.uri else "no namespace"
        cause = f"the root element is `{root.local}` in {namespace}, not `svg` in the SVG namespace"
        fix = f'export the image as SVG; the root start tag must be `<svg xmlns="{SVG_NAMESPACE}" ...>`'
        raise SvgRootError(describe(cause, fix, line=root.line))

    name_match = _TAG_NAME.match(data, root.start)
    assert name_match is not None, root.start
    raw_name = name_match.group(1)
    if _PREFIX_SEPARATOR in raw_name:
        cause = f"the root element is written with a namespace prefix (`{raw_name.decode(ENCODING)}`)"
        fix = f'declare `xmlns="{SVG_NAMESPACE}"` on the root and write the SVG elements without a prefix'
        raise SvgRootError(describe(cause, fix, line=root.line))

    result = tag_end(data, root.start)
    if data[result - len(_EMPTY_ELEMENT_TAG_END) : result] == _EMPTY_ELEMENT_TAG_END:
        cause = "the root element is an empty-element tag (`<svg .../>`), so the image has no content"
        fix = "write the root with a start tag and an end tag (`<svg ...>...</svg>`)"
        raise SvgRootError(describe(cause, fix, line=root.line))
    return result


def single_block(located: Located) -> _Element:
    """Return the one specmgr block of a located file, or raise for every other case (REQ-004).

    Parameters
    ----------
    located:
        The result of :func:`locate`.

    Returns
    -------
    _Element
        The block: the one SVG ``metadata`` element with ``id="specmgr"``, holding only
        character data and not larger than the block limit (measured with the line break
        that is removed with it, so the block and the body together are exactly the file).

    Raises
    ------
    SvgNotAdoptedError
        The file has no block.
    SvgBlockError
        Another element carries the id, the file has more than one block, the block holds a
        child element, a comment or a processing instruction, or the block is too large.
    """
    assert isinstance(located, Located), type(located)

    _reject_foreign_marked(located)
    blocks = located.marked
    if not blocks:
        raise SvgNotAdoptedError(NOT_ADOPTED_MESSAGE)
    _reject_several_blocks(blocks)

    result = blocks[0]
    for count, what in (
        (result.child_elements, "a child element"),
        (result.comments, "a comment"),
        (result.instructions, "a processing instruction"),
    ):
        if count:
            cause = f"the specmgr block holds {what}; it may hold only character data (the YAML frontmatter)"
            raise SvgBlockError(describe(cause, _FIX_REIMPORT, line=result.line, index=result.start))

    size = result.end - _removal_start(located, result)
    if size > MAX_BLOCK_BYTES:
        cause = f"the specmgr block is {size} bytes, more than the limit of {MAX_BLOCK_BYTES} bytes"
        fix = "shorten the frontmatter values (the block holds the frontmatter only)"
        raise SvgBlockError(describe(cause, fix, line=result.line, index=result.start))
    return result


def _reject_foreign_marked(located: Located) -> None:
    """Raise when an element other than an SVG ``metadata`` element carries ``id="specmgr"`` (REQ-004)."""
    for element in located.marked:
        if not element.is_block:
            cause = (
                f'the `{element.local}` element carries id="{BLOCK_ID}", which is reserved for the specmgr block '
                f"(an SVG `{BLOCK_ELEMENT}` element)"
            )
            raise SvgBlockError(describe(cause, "give that element another id", line=element.line, index=element.start))


def _reject_several_blocks(blocks: tuple[_Element, ...]) -> None:
    """Raise when a text holds more than one specmgr block (REQ-004)."""
    if len(blocks) > _SINGLE_BLOCK:
        # The message names the line of the second block as its file line, and every other line once
        # (feat-275-svg Task 200.130, review 2 S2).
        reported = blocks[_SINGLE_BLOCK]
        shown = reported_line(reported.line, reported.start)
        others = sorted({reported_line(element.line, element.start) for element in blocks} - {shown})
        where = ""
        if others:
            noun = "the other on line" if len(others) == _SINGLE_BLOCK else "the others on lines"
            where = f"; {noun} {', '.join(str(line) for line in others)}"
        cause = f'the file has {len(blocks)} specmgr blocks (`{BLOCK_ELEMENT}` elements with id="{BLOCK_ID}"{where})'
        fix = "keep the one block that holds this document's frontmatter and remove the others"
        raise SvgBlockError(describe(cause, fix, line=reported.line, index=reported.start))


def discard_block(text: str) -> str:
    """Return the body of submitted content: ``text`` with its one specmgr block removed unread (REQ-012).

    Wherever a body is submitted (``create_svg``, ``adopt_svg``, and later ``update`` and
    ``validate(full=False)``), one block inside it is removed without looking at what it holds:
    invalid YAML, a child element, a comment and another document's ``id`` are all discarded
    with it. A text without a block is returned unchanged. The same line break rule as
    :func:`remove_block` applies, so a block in the canonical place is removed with the line
    break before it.

    Parameters
    ----------
    text:
        The submitted content: the text of an ``svg`` file, with or without a block.

    Returns
    -------
    str
        The body: ``text`` without its block.

    Raises
    ------
    SvgParseError
        The text fails the pre-check, is not well-formed XML, or its root element is not an
        unprefixed ``svg`` element with content in the SVG namespace.
    SvgBlockError
        The text holds more than one block, or an element other than an SVG ``metadata``
        element carries ``id="specmgr"`` (REQ-004).
    SvgPrecheckError
        The body without the block is larger than the body limit.
    """
    assert isinstance(text, str), type(text)

    result, _edit = discard_block_edit(text)
    return result


def discard_block_edit(text: str) -> tuple[str, LineEdit | None]:
    """Return :func:`discard_block`'s body and the edit that removed the block (``None`` without one).

    Parameters
    ----------
    text:
        The submitted content.

    Returns
    -------
    tuple[str, LineEdit | None]
        The body and the :class:`~._lines.LineEdit` of the removal.

    Raises
    ------
    SvgParseError
        As :func:`discard_block`.
    """
    assert isinstance(text, str), type(text)

    located = locate(text)
    _reject_foreign_marked(located)
    blocks = located.marked
    if not blocks:
        result_unchanged = (text, None)
        return result_unchanged
    _reject_several_blocks(blocks)
    block = blocks[0]
    body = remove_block(located, block).decode(ENCODING)
    result = (body, line_edit(located.data, _removal_start(located, block), block.end, b""))
    return result


def remove_block(located: Located, block: _Element) -> bytes:
    """Return the body: the located bytes without ``block``.

    When the block is in the canonical place, directly after the root start tag and one line
    break, that line break is removed with it; a block found elsewhere is removed alone.

    Parameters
    ----------
    located:
        The result of :func:`locate`.
    block:
        The block to remove, one of ``located.marked``.

    Returns
    -------
    bytes
        The body.

    Raises
    ------
    SvgPrecheckError
        The body is larger than the body limit.
    """
    assert isinstance(located, Located), type(located)
    assert isinstance(block, _Element), type(block)

    check_body_size(body_size(located, block))
    data = located.data
    result = data[: _removal_start(located, block)] + data[block.end :]
    return result


def body_size(located: Located, block: _Element) -> int:
    """Return the size of the body in bytes: the located bytes without ``block``.

    The body and the block together are exactly the file: a line break that is removed with the
    block (see :func:`remove_block`) counts as part of the block.

    Parameters
    ----------
    located:
        The result of :func:`locate`.
    block:
        The block, one of ``located.marked``.

    Returns
    -------
    int
        The number of bytes :func:`remove_block` returns.
    """
    assert isinstance(located, Located), type(located)
    assert isinstance(block, _Element), type(block)

    result = len(located.data) - (block.end - _removal_start(located, block))
    return result


def _removal_start(located: Located, block: _Element) -> int:
    """Return the byte index at which the removal of ``block`` starts (the line break rule)."""
    data = located.data
    result = block.start
    line_break_start = result - len(_LINE_BREAK_BYTES)
    if line_break_start == located.root_start_tag_end and data[line_break_start:result] == _LINE_BREAK_BYTES:
        result = line_break_start
    return result


def split(text: str) -> tuple[str, str]:
    """Split the text of an ``svg`` file into its frontmatter text and its body (REQ-003, REQ-004).

    Parameters
    ----------
    text:
        The complete text of a file with exactly one specmgr block.

    Returns
    -------
    tuple[str, str]
        The frontmatter text (the character data of the block, read by its XML meaning, with
        the whitespace around it removed) and the body (``text`` without the block).

    Raises
    ------
    SvgParseError
        The text is not in the accepted input form, has no block (:class:`SvgNotAdoptedError`),
        or its block is not accepted.
    """
    assert isinstance(text, str), type(text)

    located = locate(text)
    block = single_block(located)
    body = remove_block(located, block)
    result = block.text.strip(), body.decode(ENCODING)
    return result


def render_block(frontmatter_text: str) -> str:
    """Return the one canonical written form of the specmgr block (REQ-005).

    Parameters
    ----------
    frontmatter_text:
        The ``---`` delimited YAML frontmatter, without whitespace around it.

    Returns
    -------
    str
        ``<metadata id="specmgr"><![CDATA[`` + line break + the YAML + line break +
        ``]]></metadata>``.

    Raises
    ------
    SvgBlockError
        The frontmatter text is empty, has whitespace around it, or contains ``]]>``.
    """
    assert isinstance(frontmatter_text, str), type(frontmatter_text)

    if not frontmatter_text or frontmatter_text != frontmatter_text.strip():
        cause = "the frontmatter text for the specmgr block is empty or has whitespace around it"
        raise SvgBlockError(describe(cause, "pass the `---` delimited YAML text without surrounding whitespace"))
    if CDATA_END in frontmatter_text:
        cause = f"the frontmatter contains the CDATA end marker `{CDATA_END}`, which would close the specmgr block"
        raise SvgBlockError(describe(cause, f"remove `{CDATA_END}` from the frontmatter value"))
    result = (
        f'<{BLOCK_ELEMENT} {_ID_ATTRIBUTE}="{BLOCK_ID}"><![CDATA[{_LINE_BREAK}{frontmatter_text}{_LINE_BREAK}'
        f"{CDATA_END}</{BLOCK_ELEMENT}>"
    )
    return result


def compose(body: str, frontmatter_text: str) -> str:
    """Insert the canonical specmgr block into a body (REQ-005).

    The block becomes the first child of the root element: it is inserted directly after the
    root start tag, preceded by one line break. No character of ``body`` is changed.

    Parameters
    ----------
    body:
        The text of an ``svg`` file without a specmgr block.
    frontmatter_text:
        The ``---`` delimited YAML frontmatter, without whitespace around it.

    Returns
    -------
    str
        The complete file text. The caller validates it in full (``parse_svg``) before it
        replaces a file.

    Raises
    ------
    SvgParseError
        The body is not in the accepted input form or already carries an element with
        ``id="specmgr"``, or the frontmatter text cannot be written.
    """
    assert isinstance(body, str), type(body)
    assert isinstance(frontmatter_text, str), type(frontmatter_text)

    result, _edit = compose_edit(body, frontmatter_text)
    return result


def compose_edit(body: str, frontmatter_text: str) -> tuple[str, LineEdit]:
    """Return :func:`compose`'s file text and the edit that inserted the block.

    Parameters
    ----------
    body:
        The text of an ``svg`` file without a specmgr block.
    frontmatter_text:
        The ``---`` delimited YAML frontmatter, without whitespace around it.

    Returns
    -------
    tuple[str, LineEdit]
        The complete file text and the :class:`~._lines.LineEdit` of the insertion.

    Raises
    ------
    SvgParseError
        As :func:`compose`.
    """
    assert isinstance(body, str), type(body)
    assert isinstance(frontmatter_text, str), type(frontmatter_text)

    block = render_block(frontmatter_text)
    located = locate(body)
    if located.marked:
        element = located.marked[0]
        cause = f'the body already carries an element with id="{BLOCK_ID}" (`{element.local}`)'
        raise SvgBlockError(
            describe(cause, "remove that element from the body first", line=element.line, index=element.start)
        )
    result = _insert_after_root_start_tag(located, block)
    return result


def insert_title(body: str, title: str) -> str:
    """Insert a root ``title`` element, as the first child of the root, into a body that has none (REQ-008).

    Parameters
    ----------
    body:
        The text of an ``svg`` file whose root has no ``title`` child element.
    title:
        The title text; it is XML-escaped.

    Returns
    -------
    str
        The body with ``<title>...</title>`` inserted directly after the root start tag,
        preceded by one line break.

    Raises
    ------
    SvgParseError
        The body is not in the accepted input form.
    SvgTitleError
        The body already has a root ``title``, or ``title`` is empty.
    """
    assert isinstance(body, str), type(body)
    assert isinstance(title, str), type(title)

    result, _edit = insert_title_edit(body, title)
    return result


def insert_title_edit(body: str, title: str) -> tuple[str, LineEdit]:
    """Return :func:`insert_title`'s body and the edit that inserted the ``title`` element.

    Parameters
    ----------
    body:
        The text of an ``svg`` file whose root has no ``title`` child element.
    title:
        The title text; it is XML-escaped.

    Returns
    -------
    tuple[str, LineEdit]
        The body with the root ``title`` and the :class:`~._lines.LineEdit` of the insertion.

    Raises
    ------
    SvgParseError
        As :func:`insert_title`.
    """
    assert isinstance(body, str), type(body)
    assert isinstance(title, str), type(title)

    if not normalize_text(title):
        raise SvgTitleError(describe("the title to insert is empty", "pass a title that is not empty"))
    located = locate(body)
    if located.title is not None:
        cause = "the image already has a root `title` element, so no title can be inserted"
        fix = "leave the title out, or change the existing root `title` in the image"
        raise SvgTitleError(describe(cause, fix, line=located.title.line, index=located.title.start))
    element = f"<{_TITLE_ELEMENT}>{_escape(title)}</{_TITLE_ELEMENT}>"
    result = _insert_after_root_start_tag(located, element)
    return result


def _insert_after_root_start_tag(located: Located, element: str) -> tuple[str, LineEdit]:
    """Return the located text with a line break and ``element`` inserted after the root start tag, and the edit."""
    at = located.root_start_tag_end
    data = located.data
    inserted = _LINE_BREAK_BYTES + element.encode(ENCODING)
    result = ((data[:at] + inserted + data[at:]).decode(ENCODING), line_edit(data, at, at, inserted))
    return result


def _escape(text: str) -> str:
    """Escape character data for XML element content."""
    result = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return result
