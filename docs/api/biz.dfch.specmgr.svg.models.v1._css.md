# `biz.dfch.specmgr.svg.models.v1._css`

A CSS tokenizer for rule (d) of the security profile (feat-275-svg Task 200.100).

Rule (d) reads CSS the way a browser does: the text is cut into tokens by the tokenization of
CSS Syntax Module Level 3 (section 4), and every check runs over those tokens, never over the raw
text. So a comment outside a string is dropped (``ur/**/l(`` is no ``url(``, and a quote inside
``/*'*/`` starts no string), every backslash escape is decoded inside the one token it belongs to
(``@\69mport`` is the at-keyword ``import``, ``u\72l(`` a ``url`` token), and the end of a
string, a ``url`` token or a function is found where a browser finds it.

Only the tokens rule (d) needs carry their content: at-keywords, ``url`` tokens (unquoted URLs),
function tokens, strings and the brackets that open and close blocks. Every other token (an
identifier, a number, a hash, whitespace, a delimiter) is consumed exactly as CSS consumes it, so
the token boundaries stay right, but is not returned.

The tokenizer never raises and never rejects: a token that reaches the end of the text before its
end carries ``terminated=False``, and the caller decides.

## Classes

### `CssToken`

One token rule (d) reads.

Attributes:
    kind: One of the ``KIND_*`` constants of this module.
    value: The decoded content (see the ``KIND_*`` constants).
    start: The index in the preprocessed text at which the token starts.
    terminated: ``False`` when the token reached the end of the text before its own end (a
        string or a ``url`` token without its closing character), or a string was cut by a
        line break.


### `_Tokenizer`

The state of one tokenization: the preprocessed text and the current index.

**Methods:**

- `at(self, offset: 'int' = 0) -> 'str'`
  Return the code point at ``index + offset``, or an empty string past the end.

- `bad_url(self, start: 'int', content_start: 'int') -> 'CssToken'`
  Consume the remnants of a bad URL (4.3.14) and return the bad-url token with its raw text.

- `digits(self) -> 'None'`
  Consume a run of digits.

- `escaped(self) -> 'str'`
  Consume an escaped code point; ``index`` is after the backslash (4.3.7).

- `ident_like(self) -> 'Iterator[CssToken]'`
  Consume an ident-like token: an identifier, a function or a ``url`` token (4.3.4).

- `name(self) -> 'str'`
  Consume an ident sequence and return it decoded (4.3.11).

- `number(self) -> 'None'`
  Consume a numeric token: a number, then a unit or ``%`` (4.3.3, 4.3.12).

- `starts_ident(self) -> 'bool'`
  Whether the three code points at ``index`` start an ident sequence (4.3.9).

- `starts_number(self) -> 'bool'`
  Whether the three code points at ``index`` start a number (4.3.10).

- `string(self, quote: 'str') -> 'CssToken'`
  Consume a string that starts with ``quote`` at ``index`` (4.3.5).

- `tokens(self) -> 'Iterator[CssToken]'`
  Yield the tokens rule (d) reads (CSS Syntax 3, 4.3.1 "Consume a token").

- `url(self, start: 'int') -> 'CssToken'`
  Consume a ``url`` token; ``index`` is after ``url(`` (4.3.6).

- `valid_escape(self, offset: 'int' = 0) -> 'bool'`
  Whether the two code points at ``index + offset`` are a valid escape (4.3.8).


## Functions

### `_is_ident_char(char: 'str') -> 'bool'`

Whether ``char`` is an ident code point (an ident-start code point, a digit or ``-``).


### `_is_ident_start(char: 'str') -> 'bool'`

Whether ``char`` is an ident-start code point (a letter, ``_`` or a non-ASCII code point).


### `css_tokens(css: 'str', *, preprocessed: 'bool' = False) -> 'Iterator[CssToken]'`

Yield the tokens of ``css`` that rule (d) reads, in order (CSS Syntax 3, section 4).

The text is preprocessed first (section 3.3: ``CRLF``, ``CR`` and ``FF`` become ``LF``, ``NUL``
becomes U+FFFD), unless the caller already did that; every ``start`` refers to the
preprocessed text.

Parameters
----------
css:
    A CSS text: the text of a ``style`` element or an attribute value.
preprocessed:
    ``True`` when ``css`` is the result of :func:`preprocess` already, so it is not
    preprocessed a second time (feat-275-svg Task 210.130).

Yields
------
CssToken
    The at-keywords, ``url`` tokens, function tokens, strings and brackets.


### `preprocess(css: 'str') -> 'str'`

Return ``css`` preprocessed (CSS Syntax 3, section 3.3); preprocessing twice changes nothing.

Parameters
----------
css:
    A CSS text.

Returns
-------
str
    The text with ``CRLF``, ``CR`` and ``FF`` replaced by ``LF`` and ``NUL`` by U+FFFD.

