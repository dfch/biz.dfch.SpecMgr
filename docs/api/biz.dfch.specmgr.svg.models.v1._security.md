# `biz.dfch.specmgr.svg.models.v1._security`

The security profile of an ``svg`` file or body (feat-275-svg Phase 100, REQ-010).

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
    inside its own token (``@\69mport`` is the at-keyword ``import``, ``u\72l(`` a ``url``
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
``/`` or ``\``: ``//``, ``\\``, ``/\``, ``\/``, Task 190.120), is rejected everywhere; schemes
are compared without regard to case.

Every user-supplied part of a message (a name, a URL) is shortened, so a message keeps its cause,
its line and its fix within the cap of the ``ValidateResult`` (Task 190.140).

## Classes

### `Allowlist`

The packaged data of the security profile (``svg/data/svg_allowlist.json``).

Attributes:
    svg_elements: The local names of the accepted elements of the SVG namespace.
    forbidden_attributes: The local names of the URL-loading attributes that are rejected.
    link_schemes: The URL schemes accepted for the ``href`` of an SVG ``a`` element.
    image_data_types: The ``data:image/...`` subtypes accepted for the ``href`` of an SVG ``image`` element.
    processing_instruction_targets: The targets of the processing instructions accepted outside the
        specmgr block (compared case-sensitively, as XML names are).


### `SecurityFinding`

One violation of the security profile.

Attributes:
    rule: The rule name, one of the ``RULE_*`` constants of this module.
    cause: What was found, as one clause.
    fix: What the author does about it, as one clause.
    line: The 1-based file line of the element the finding is on.
    index: The byte index of the element (or processing instruction) the finding is on, in
        the checked bytes; it places the finding exactly when a block was removed from the
        middle of the line (Task 200.120).


### `_CssBlock`

One open function or block of a CSS text.

Attributes:
    closer: The bracket that closes it.
    function: For a function whose direct strings are URLs, the name a message shows; else ``None``.
    start: The index of the function or block in the preprocessed CSS text.
    reported: Whether an unterminated string inside it was reported already.


### `_Open`

One open element of the expat pass.

Attributes:
    line: The 1-based file line of the start tag.
    index: The byte index of the start tag.
    is_block: Whether the element is the specmgr block.
    is_style: Whether the element is an SVG ``style`` element.
    parts: The direct character data of a ``style`` element, in document order.


### `_Place`

The element an attribute is checked on: its name and where its start tag is.


## Functions

### `_check_attribute(allowlist: 'Allowlist', place: '_Place', attr_name: 'str', value: 'str', add: '_Add') -> 'None'`

Apply the rules (b), (c) and (d) to one attribute of the element at ``place``.


### `_check_css(css: 'str', where: 'str', line: 'int', index: 'int', add: '_Add') -> 'None'`

Apply rule (d) to one CSS text, over the tokens of one CSS Syntax 3 tokenizer pass (Task 200.100).

An ``import`` at-keyword is rejected. A ``url`` token and every string directly inside a
``url()``, ``image-set()``, ``image()`` or ``src()`` function (any vendor prefix) is a URL that
is accepted only as a ``#fragment``. A ``url`` token or a string without its end, and one of
these functions that is still open at the end of the text, are rejected. Brackets are matched
as CSS matches them: a ``)`` closes only a function or a ``(`` block, so a ``}`` inside a
function does not end it.


### `_classify_url(value: 'str', allowlist: 'Allowlist') -> 'str'`

Return the kind of a URL value, one of the ``_KIND_*`` constants.


### `_name(name: 'str') -> 'str'`

Return an element, attribute or target name of the content, shortened for a message.


### `_shown(value: 'str', limit: 'int' = 40) -> 'str'`

Return ``value`` for a message: control and non-ASCII characters made visible, at most ``limit`` characters.


### `_string_cause(function: 'str', where: 'str', kind: 'str', value: 'str') -> 'str'`

Return the cause for a string of the URL function ``function`` that is not a ``#fragment``.


### `_url_function(name: 'str') -> 'str | None'`

Return the name a message shows for a function whose direct strings are URLs, or ``None`` for another one.


### `check_security(text: 'str') -> 'None'`

Pre-check ``text`` and reject it when it is not within the security profile.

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


### `raise_for_findings(findings: 'list[SecurityFinding]') -> 'None'`

Raise :class:`SvgSecurityError` for a list of findings that is not empty.

Parameters
----------
findings:
    The findings of :func:`security_findings`.

Raises
------
SvgSecurityError
    ``findings`` is not empty.


### `security_findings(data: 'bytes') -> 'list[SecurityFinding]'`

Return every violation of the security profile in pre-checked bytes, in document order.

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

