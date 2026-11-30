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
    with a ``#fragment``, and ``@import`` is rejected. CSS backslash escapes (``@\69mport``,
    ``u\72l(``) are decoded before the text is matched, and every string in an ``image-set()``,
    ``image()`` or ``src()`` function (any vendor prefix) is a URL that is accepted only as a
    ``#fragment`` (feat-275-svg Task 190.110).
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


## Functions

### `_check_attribute(allowlist: 'Allowlist', uri: 'str', local: 'str', attr_name: 'str', value: 'str', line: 'int', add: '_Add') -> 'None'`

Apply the rules (b), (c) and (d) to one attribute of the element ``{uri}local``.


### `_check_css(css: 'str', where: 'str', line: 'int', add: '_Add') -> 'None'`

Apply rule (d) to one CSS text: no ``@import``, and every URL only as a ``#fragment``.

The CSS backslash escapes are decoded first (:func:`_decode_css_escapes`), so ``@\69mport``
and ``u\72l(`` are matched as ``@import`` and ``url(``. The URLs are the arguments of
``url()`` and the strings in ``image-set()``, ``image()`` and ``src()``.


### `_check_css_urls(css: 'str', where: 'str', line: 'int', add: '_Add') -> 'None'`

Report every CSS ``url()`` of ``css`` that is not a ``#fragment``.


### `_classify_url(value: 'str', allowlist: 'Allowlist') -> 'str'`

Return the kind of a URL value, one of the ``_KIND_*`` constants.


### `_decode_css_escapes(css: 'str') -> 'str'`

Return ``css`` with every CSS backslash escape replaced by the character it stands for (CSS Syntax 3).


### `_function_strings(css: 'str', start: 'int') -> 'list[tuple[str, str]]'`

Return ``(kind, value)`` for every string of the function whose arguments start at ``start`` that is no fragment.

Only the strings directly inside the function are read (a nested ``url()`` is checked as a
``url()``). A function or a string without its end is reported as unterminated.


### `_name(name: 'str') -> 'str'`

Return an element, attribute or target name of the content, shortened for a message.


### `_shown(value: 'str', limit: 'int' = 40) -> 'str'`

Return ``value`` for a message: control and non-ASCII characters made visible, at most ``limit`` characters.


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

