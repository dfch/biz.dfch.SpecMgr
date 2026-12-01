# `biz.dfch.specmgr.svg.models.v1._security`

The security profile of an ``svg`` file or body (feat-275-svg Phase 100, REQ-010).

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
    every backslash escape is decoded inside its own token (``@\69mport`` is the at-keyword
    ``import``, ``u\72l(`` a ``url`` token), and every check runs over the tokens: an ``import``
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
    attribute, whose value CSS ``attr()`` can read (``style="mask-image:attr(xmlns\:u type(*))"``).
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
network-path reference (the first two characters are each ``/`` or ``\``: ``//``, ``\\``,
``/\``, ``\/``, Task 190.120) is rejected everywhere; schemes are compared without regard to case.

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
    css_functions_in_url_functions: The CSS functions accepted inside a URL function (``url()``,
        ``image-set()``, ``image()``, ``src()``), compared without regard to case and without a vendor
        prefix (feat-275-svg Task 210.100).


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
    function: For a function whose strings are URLs, the name a message shows; else ``None``.
    is_function: Whether it is a function (else a ``(``, ``[`` or ``{`` block).
    start: The index of the function or block in the preprocessed CSS text.
    reported: Whether an unterminated string inside it was reported already.


### `_Name`

An element or attribute name as expat reports it with namespace prefixes (Task 210.110).

Attributes:
    uri: The namespace URI, an empty string for no namespace.
    local: The local name.
    prefix: The prefix the name is written with, or ``None`` for an unprefixed name.


### `_Open`

One open element of the expat pass.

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


### `_Place`

The element an attribute is checked on: its name and where its start tag is.


## Functions

### `_accepted_inside_url_function(name: 'str', allowlist: 'Allowlist') -> 'bool'`

Whether the CSS function ``name`` is accepted inside a URL function (the packaged list, Task 210.100).


### `_check_attribute(allowlist: 'Allowlist', place: '_Place', attr_name: '_Name', value: 'str', add: '_Add') -> 'None'`

Apply the rules (b), (c) and (d) to one attribute of the element at ``place``.

An attribute written with the prefix ``xlink:`` or ``xml:`` is checked by that prefix as well as by its
namespace URI, because an HTML page that inlines the SVG maps the prefix, not the URI (Task 210.110).


### `_check_css(css: 'str', where: 'str', line: 'int', index: 'int', add: '_Add') -> 'None'`

Apply rule (d) to one CSS text, over the tokens of one CSS Syntax 3 tokenizer pass (Task 200.100).

An ``import`` at-keyword is rejected. A ``url`` token and every string whose nearest enclosing
function is a ``url()``, ``image-set()``, ``image()`` or ``src()`` function (any vendor prefix) is
a URL that is accepted only as a ``#fragment``. Inside such a URL function, at any depth, only the
functions of the packaged list are accepted: every other one (``var()``, ``env()``, ``if()``,
``attr()``, a custom ``--name()``) can substitute a string URL that is never seen here, and is
rejected (Task 210.100). A ``url`` token or a string without its end, and a URL function that is
still open at the end of the text, are rejected. Brackets are matched as CSS matches them: a
``)`` closes only a function or a ``(`` block, so a ``}`` inside a function does not end it.


### `_check_declaration(allowlist: 'Allowlist', place: '_Place', prefix: 'str | None', value: 'str', add: '_Add') -> 'None'`

Apply the rules (b), (c) and (d) to one namespace declaration of the element at ``place`` (Task 240.100).

Expat does not report a namespace declaration as an attribute, but an HTML page that inlines the SVG reads it
as an ordinary attribute (``xmlns:u``), whose value CSS ``attr()`` can read (review 6 G1). So its value, as
expat reports it (entity references decoded, normalized like an attribute value), is checked by rule (d), and
its prefix by the names of rule (b), compared without regard to case as an HTML parser compares them: a prefix
that starts with ``on`` or is one of the URL-loading attribute names, and the prefix ``href``, are rejected
(review 6 G2). The prefix ``xlink`` is accepted only when it is bound to the XLink namespace, the namespace an
HTML parser maps ``xlink:`` to, so both readings give ``xlink:href`` the same meaning.


### `_check_line_breaks(data: 'bytes', place: '_Place', attrs: 'dict[str, str]', add: '_Add') -> 'None'`

Apply rule (h) to the start tag at ``place``: no literal TAB, LF or CR inside an attribute value (Task 230.100).

Expat has normalized each of these characters in an attribute value to a space already, so the rule reads the
raw start tag (from the byte index of its ``<`` to its quote-aware end) and every attribute written in it, the
namespace declarations (``xmlns``, ``xmlns:x``) included, which expat does not report as attributes. An HTML
page that inlines the SVG keeps the character, where it ends a CSS string (review 5 E1). A character reference
(``&#10;``) is not a literal character. An ``href`` that rule (c) checks is left to rule (c), which rejects
every space in it (each may be one of these characters) outside the base64 payload of an accepted
``data:image`` URL, so the exception of that payload holds here too.


### `_classify_url(value: 'str', allowlist: 'Allowlist') -> 'str'`

Return the kind of a URL value, one of the ``_KIND_*`` constants.


### `_holds_whitespace(value: 'str', kind: 'str') -> 'bool'`

Whether an accepted ``href`` value holds whitespace outside the base64 payload of a ``data:image`` URL.

Expat has normalized a literal TAB, LF and CR in an attribute value to a space already, so every
space may be a normalized tab or line break, which an HTML parser keeps and the URL parser
removes (``java<TAB>script:`` is a ``javascript:`` link there; feat-275-svg Task 220.110). Only
the payload after the comma of an accepted ``data:image/...;base64,`` URL may hold whitespace
(a base64 decoder skips it, and it is after the scheme and the media type).


### `_is_href(attr_name: '_Name') -> 'bool'`

Whether an attribute is an ``href`` rule (c) checks: in no namespace, in the XLink namespace, or ``xlink:``.


### `_name(name: 'str') -> 'str'`

Return an element, attribute or target name of the content, shortened for a message.


### `_nearest_function(stack: 'list[_CssBlock]') -> '_CssBlock | None'`

Return the innermost open function on ``stack`` (a ``(``, ``[`` or ``{`` block is skipped), or ``None``.


### `_open_url_function(stack: 'list[_CssBlock]') -> 'str | None'`

Return the name of the innermost open URL function on ``stack``, at any depth, or ``None``.


### `_shown(value: 'str', limit: 'int' = 40) -> 'str'`

Return ``value`` for a message: control and non-ASCII characters made visible, at most ``limit`` characters.


### `_split(name: 'str') -> '_Name'`

Split a name expat reports with namespace prefixes into its namespace URI, local name and prefix.


### `_string_cause(function: 'str', where: 'str', kind: 'str', value: 'str') -> 'str'`

Return the cause for a string of the URL function ``function`` that is not a ``#fragment``.


### `_url_function(name: 'str') -> 'str | None'`

Return the name a message shows for a function whose direct strings are URLs, or ``None`` for another one.


### `_written_name(attr_name: '_Name') -> 'str'`

Return an attribute name as it is written in the start tag (``prefix:local``, or ``local`` without one).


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

