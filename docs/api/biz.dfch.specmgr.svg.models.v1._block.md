# `biz.dfch.specmgr.svg.models.v1._block`

The specmgr block and the body of an ``svg`` file (feat-275-svg Phase 100, REQ-003 to REQ-005, REQ-008, REQ-009).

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

## Classes

### `Located`

The result of :func:`locate`: the bytes and the spans the block and title operations need.

Attributes:
    data: The UTF-8 encoding of the text; every index refers to it.
    root_start_tag_end: The byte index after the ``>`` of the root start tag.
    marked: Every element that carries ``id="specmgr"``, in the order the elements end.
    title: The first ``title`` element that is a direct child of the root, or ``None``.
    desc: The first ``desc`` element that is a direct child of the root, or ``None``.


### `_Element`

One element the locator keeps: its name, its byte span and what it holds.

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


## Functions

### `_check_root(data: 'bytes', root: '_Element') -> 'int'`

Check the form of the root element and return the index after its start tag (REQ-009).


### `_escape(text: 'str') -> 'str'`

Escape character data for XML element content.


### `_insert_after_root_start_tag(located: 'Located', element: 'str') -> 'tuple[str, LineEdit]'`

Return the located text with a line break and ``element`` inserted after the root start tag, and the edit.


### `_reject_foreign_marked(located: 'Located') -> 'None'`

Raise when an element other than an SVG ``metadata`` element carries ``id="specmgr"`` (REQ-004).


### `_reject_several_blocks(blocks: 'tuple[_Element, ...]') -> 'None'`

Raise when a text holds more than one specmgr block (REQ-004).


### `_removal_start(located: 'Located', block: '_Element') -> 'int'`

Return the byte index at which the removal of ``block`` starts (the line break rule).


### `_tag_end(data: 'bytes', start: 'int') -> 'int'`

Return the index after the ``>`` that closes the tag starting at ``start`` (quote-aware).


### `body_size(located: 'Located', block: '_Element') -> 'int'`

Return the size of the body in bytes: the located bytes without ``block``.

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


### `compose(body: 'str', frontmatter_text: 'str') -> 'str'`

Insert the canonical specmgr block into a body (REQ-005).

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


### `compose_edit(body: 'str', frontmatter_text: 'str') -> 'tuple[str, LineEdit]'`

Return :func:`compose`'s file text and the edit that inserted the block.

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


### `discard_block(text: 'str') -> 'str'`

Return the body of submitted content: ``text`` with its one specmgr block removed unread (REQ-012).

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


### `discard_block_edit(text: 'str') -> 'tuple[str, LineEdit | None]'`

Return :func:`discard_block`'s body and the edit that removed the block (``None`` without one).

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


### `insert_title(body: 'str', title: 'str') -> 'str'`

Insert a root ``title`` element, as the first child of the root, into a body that has none (REQ-008).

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


### `insert_title_edit(body: 'str', title: 'str') -> 'tuple[str, LineEdit]'`

Return :func:`insert_title`'s body and the edit that inserted the ``title`` element.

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


### `locate(text: 'str') -> 'Located'`

Pre-check ``text`` and locate the root, the marked elements and the root title and desc.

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


### `locate_bytes(data: 'bytes') -> 'Located'`

Locate the spans in pre-checked bytes; see :func:`locate`.

Parameters
----------
data:
    The UTF-8 encoding of a text that passed :func:`~._precheck.precheck`. Never call this
    with bytes that did not: the pre-check is what makes the XML parsing safe.

Returns
-------
Located
    The byte spans.


### `remove_block(located: 'Located', block: '_Element') -> 'bytes'`

Return the body: the located bytes without ``block``.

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


### `render_block(frontmatter_text: 'str') -> 'str'`

Return the one canonical written form of the specmgr block (REQ-005).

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


### `single_block(located: 'Located') -> '_Element'`

Return the one specmgr block of a located file, or raise for every other case (REQ-004).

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


### `split(text: 'str') -> 'tuple[str, str]'`

Split the text of an ``svg`` file into its frontmatter text and its body (REQ-003, REQ-004).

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


### `split_name(name: 'str') -> 'tuple[str, str]'`

Split a name expat reports with namespace processing into (namespace URI, local name).

Parameters
----------
name:
    The element or attribute name as expat reports it.

Returns
-------
tuple[str, str]
    The namespace URI (an empty string for no namespace) and the local name.

