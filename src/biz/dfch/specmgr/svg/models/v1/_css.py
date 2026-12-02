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

"""A CSS tokenizer for rule (d) of the security profile (feat-275-svg Task 200.100).

Rule (d) reads CSS the way a browser does: the text is cut into tokens by the tokenization of
CSS Syntax Module Level 3 (section 4), and every check runs over those tokens, never over the raw
text. So a comment outside a string is dropped (``ur/**/l(`` is no ``url(``, and a quote inside
``/*'*/`` starts no string), every backslash escape is decoded inside the one token it belongs to
(``@\\69mport`` is the at-keyword ``import``, ``u\\72l(`` a ``url`` token), and the end of a
string, a ``url`` token or a function is found where a browser finds it.

Only the tokens rule (d) needs carry their content: at-keywords, ``url`` tokens (unquoted URLs),
function tokens, strings and the brackets that open and close blocks. Every other token (an
identifier, a number, a hash, whitespace, a delimiter) is consumed exactly as CSS consumes it, so
the token boundaries stay right, but is not returned.

The tokenizer never raises and never rejects: a token that reaches the end of the text before its
end carries ``terminated=False``, and the caller decides.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

__all__ = [
    "KIND_AT_KEYWORD",
    "KIND_BAD_URL",
    "KIND_CLOSE",
    "KIND_FUNCTION",
    "KIND_OPEN",
    "KIND_STRING",
    "KIND_URL",
    "CssToken",
    "css_tokens",
    "preprocess",
]

#: An at-keyword (``@import``); ``value`` is the decoded name without the ``@``.
KIND_AT_KEYWORD = "at-keyword"

#: An unquoted ``url(...)``; ``value`` is the decoded URL.
KIND_URL = "url"

#: An unquoted ``url(...)`` that CSS reads as a bad URL; ``value`` is the raw text up to its ``)``.
KIND_BAD_URL = "bad-url"

#: A function token (``image-set(``, and ``url(`` followed by a quoted URL); ``value`` is the decoded name.
KIND_FUNCTION = "function"

#: A string; ``value`` is the decoded string. A string cut by a line break (a bad string) is not terminated.
KIND_STRING = "string"

#: A ``(``, ``[`` or ``{`` that opens a block; ``value`` is the bracket.
KIND_OPEN = "open"

#: A ``)``, ``]`` or ``}``; ``value`` is the bracket.
KIND_CLOSE = "close"

_URL_NAME = "url"
_OPEN_BRACKETS = frozenset("([{")
_CLOSE_BRACKETS = frozenset(")]}")
_PAREN_OPEN = "("
_PAREN_CLOSE = ")"
_QUOTES = frozenset("\"'")
_NEWLINE = "\n"
_WHITESPACE = frozenset(" \t\n")
_BACKSLASH = "\\"
_AT = "@"
_HASH = "#"
_HYPHEN = "-"
_PLUS = "+"
_FULL_STOP = "."
_PERCENT = "%"
_UNDERSCORE = "_"
_EXPONENT = frozenset("eE")
_SIGNS = frozenset("+-")
_DIGITS = frozenset("0123456789")
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
_COMMENT_OPEN = "/*"
_COMMENT_CLOSE = "*/"
_CDO = "<!--"
_CDC_TAIL = "->"
_MAX_HEX_DIGITS = 6
_HEX = 16
_FIRST_NON_ASCII = 0x80
_MAX_CODE_POINT = 0x10FFFF
_SURROGATES = range(0xD800, 0xE000)
_NOT_FOUND = -1
_END = ""
_REPLACEMENT_CHARACTER = "\N{REPLACEMENT CHARACTER}"

#: The code points that make an unquoted URL a bad URL (CSS Syntax 3, "non-printable code point").
_NON_PRINTABLE = frozenset(chr(code) for code in [*range(0x00, 0x09), 0x0B, *range(0x0E, 0x20), 0x7F])


@dataclass(frozen=True)
class CssToken:
    """One token rule (d) reads.

    Attributes:
        kind: One of the ``KIND_*`` constants of this module.
        value: The decoded content (see the ``KIND_*`` constants).
        start: The index in the preprocessed text at which the token starts.
        terminated: ``False`` when the token reached the end of the text before its own end (a
            string or a ``url`` token without its closing character), or a string was cut by a
            line break.
    """

    kind: str
    value: str
    start: int
    terminated: bool = True


def css_tokens(css: str, *, preprocessed: bool = False) -> Iterator[CssToken]:
    """Yield the tokens of ``css`` that rule (d) reads, in order (CSS Syntax 3, section 4).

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
    """
    assert isinstance(css, str), type(css)
    assert isinstance(preprocessed, bool), type(preprocessed)

    text = css if preprocessed else preprocess(css)
    yield from _Tokenizer(text).tokens()


def preprocess(css: str) -> str:
    """Return ``css`` preprocessed (CSS Syntax 3, section 3.3); preprocessing twice changes nothing.

    Parameters
    ----------
    css:
        A CSS text.

    Returns
    -------
    str
        The text with ``CRLF``, ``CR`` and ``FF`` replaced by ``LF`` and ``NUL`` by U+FFFD.
    """
    assert isinstance(css, str), type(css)

    result = css.replace("\r\n", _NEWLINE).replace("\r", _NEWLINE).replace("\f", _NEWLINE)
    result = result.replace("\x00", _REPLACEMENT_CHARACTER)
    return result


def _is_ident_start(char: str) -> bool:
    """Whether ``char`` is an ident-start code point (a letter, ``_`` or a non-ASCII code point)."""
    result = char != _END and (
        (char.isascii() and char.isalpha()) or char == _UNDERSCORE or ord(char) >= _FIRST_NON_ASCII
    )
    return result


def _is_ident_char(char: str) -> bool:
    """Whether ``char`` is an ident code point (an ident-start code point, a digit or ``-``)."""
    result = _is_ident_start(char) or char in _DIGITS or char == _HYPHEN
    return result


class _Tokenizer:
    """The state of one tokenization: the preprocessed text and the current index."""

    def __init__(self, text: str) -> None:
        """Start at the beginning of ``text``."""
        self.text = text
        self.index = 0

    def at(self, offset: int = 0) -> str:
        """Return the code point at ``index + offset``, or an empty string past the end."""
        position = self.index + offset
        result = self.text[position] if position < len(self.text) else _END
        return result

    def tokens(self) -> Iterator[CssToken]:  # pylint: disable=too-many-branches
        """Yield the tokens rule (d) reads (CSS Syntax 3, 4.3.1 "Consume a token")."""
        text = self.text
        while self.index < len(text):
            start = self.index
            char = text[start]
            if text.startswith(_COMMENT_OPEN, start):
                close = text.find(_COMMENT_CLOSE, start + len(_COMMENT_OPEN))
                self.index = len(text) if close == _NOT_FOUND else close + len(_COMMENT_CLOSE)
            elif char in _WHITESPACE:
                self.index += 1
            elif char in _QUOTES:
                yield self.string(char)
            elif char == _HASH:
                self.index += 1
                if _is_ident_char(self.at()) or self.valid_escape():
                    self.name()
            elif char in _OPEN_BRACKETS:
                self.index += 1
                yield CssToken(KIND_OPEN, char, start)
            elif char in _CLOSE_BRACKETS:
                self.index += 1
                yield CssToken(KIND_CLOSE, char, start)
            elif char in _DIGITS or char in (_PLUS, _FULL_STOP):
                if self.starts_number():
                    self.number()
                else:
                    self.index += 1
            elif char == _HYPHEN:
                if self.starts_number():
                    self.number()
                elif text.startswith(_CDC_TAIL, start + 1):
                    self.index += 1 + len(_CDC_TAIL)
                elif self.starts_ident():
                    yield from self.ident_like()
                else:
                    self.index += 1
            elif text.startswith(_CDO, start):
                self.index += len(_CDO)
            elif char == _AT:
                self.index += 1
                if self.starts_ident():
                    yield CssToken(KIND_AT_KEYWORD, self.name(), start)
            elif char == _BACKSLASH:
                if self.valid_escape():
                    yield from self.ident_like()
                else:
                    self.index += 1
            elif _is_ident_start(char):
                yield from self.ident_like()
            else:
                self.index += 1

    def valid_escape(self, offset: int = 0) -> bool:
        """Whether the two code points at ``index + offset`` are a valid escape (4.3.8)."""
        result = self.at(offset) == _BACKSLASH and self.at(offset + 1) != _NEWLINE
        return result

    def starts_ident(self) -> bool:
        """Whether the three code points at ``index`` start an ident sequence (4.3.9)."""
        first = self.at()
        if first == _HYPHEN:
            second = self.at(1)
            result_hyphen = _is_ident_start(second) or second == _HYPHEN or self.valid_escape(1)
            return result_hyphen
        if first == _BACKSLASH:
            result_escape = self.valid_escape()
            return result_escape
        result = _is_ident_start(first)
        return result

    def starts_number(self) -> bool:
        """Whether the three code points at ``index`` start a number (4.3.10)."""
        first, second, third = self.at(), self.at(1), self.at(2)
        if first in _SIGNS:
            result_sign = second in _DIGITS or (second == _FULL_STOP and third in _DIGITS)
            return result_sign
        if first == _FULL_STOP:
            result_stop = second in _DIGITS
            return result_stop
        result = first in _DIGITS
        return result

    def digits(self) -> None:
        """Consume a run of digits."""
        while self.at() in _DIGITS:
            self.index += 1

    def number(self) -> None:
        """Consume a numeric token: a number, then a unit or ``%`` (4.3.3, 4.3.12)."""
        if self.at() in _SIGNS:
            self.index += 1
        self.digits()
        if self.at() == _FULL_STOP and self.at(1) in _DIGITS:
            self.index += 1
            self.digits()
        if self.at() in _EXPONENT:
            digit_at = 2 if self.at(1) in _SIGNS else 1
            if self.at(digit_at) in _DIGITS:
                self.index += digit_at
                self.digits()
        if self.starts_ident():
            self.name()
        elif self.at() == _PERCENT:
            self.index += 1

    def escaped(self) -> str:
        """Consume an escaped code point; ``index`` is after the backslash (4.3.7)."""
        char = self.at()
        if char == _END:
            return _REPLACEMENT_CHARACTER
        if char in _HEX_DIGITS:
            end = self.index
            while end < len(self.text) and end - self.index < _MAX_HEX_DIGITS and self.text[end] in _HEX_DIGITS:
                end += 1
            code_point = int(self.text[self.index : end], _HEX)
            self.index = end
            if self.at() in _WHITESPACE:
                self.index += 1
            valid = 0 < code_point <= _MAX_CODE_POINT and code_point not in _SURROGATES
            result_hex = chr(code_point) if valid else _REPLACEMENT_CHARACTER
            return result_hex
        self.index += 1
        result = char
        return result

    def name(self) -> str:
        """Consume an ident sequence and return it decoded (4.3.11)."""
        parts: list[str] = []
        while True:
            char = self.at()
            if _is_ident_char(char):
                parts.append(char)
                self.index += 1
            elif self.valid_escape():
                self.index += 1
                parts.append(self.escaped())
            else:
                break
        result = "".join(parts)
        return result

    def string(self, quote: str) -> CssToken:
        """Consume a string that starts with ``quote`` at ``index`` (4.3.5)."""
        start = self.index
        self.index += 1
        parts: list[str] = []
        while True:
            char = self.at()
            if char == _END:
                result_open = CssToken(KIND_STRING, "".join(parts), start, terminated=False)
                return result_open
            if char == quote:
                self.index += 1
                break
            if char == _NEWLINE:
                # A bad string: the line break is not consumed, and the string ends before it.
                result_bad = CssToken(KIND_STRING, "".join(parts), start, terminated=False)
                return result_bad
            if char == _BACKSLASH:
                if self.at(1) == _END:
                    self.index += 1
                elif self.at(1) == _NEWLINE:
                    self.index += 2
                else:
                    self.index += 1
                    parts.append(self.escaped())
                continue
            parts.append(char)
            self.index += 1
        result = CssToken(KIND_STRING, "".join(parts), start)
        return result

    def ident_like(self) -> Iterator[CssToken]:
        """Consume an ident-like token: an identifier, a function or a ``url`` token (4.3.4)."""
        start = self.index
        name = self.name()
        if self.at() != _PAREN_OPEN:
            return
        self.index += 1
        if name.lower() == _URL_NAME:
            while self.at() in _WHITESPACE and self.at(1) in _WHITESPACE:
                self.index += 1
            first, second = self.at(), self.at(1)
            quoted = first in _QUOTES or (first in _WHITESPACE and second in _QUOTES)
            if not quoted:
                yield self.url(start)
                return
        yield CssToken(KIND_FUNCTION, name, start)

    def url(self, start: int) -> CssToken:
        """Consume a ``url`` token; ``index`` is after ``url(`` (4.3.6)."""
        while self.at() in _WHITESPACE:
            self.index += 1
        content_start = self.index
        parts: list[str] = []
        while True:
            char = self.at()
            if char == _END:
                result_open = CssToken(KIND_URL, "".join(parts), start, terminated=False)
                return result_open
            if char == _PAREN_CLOSE:
                self.index += 1
                break
            if char in _WHITESPACE:
                while self.at() in _WHITESPACE:
                    self.index += 1
                if self.at() == _END:
                    result_open_space = CssToken(KIND_URL, "".join(parts), start, terminated=False)
                    return result_open_space
                if self.at() == _PAREN_CLOSE:
                    self.index += 1
                    break
                result_bad = self.bad_url(start, content_start)
                return result_bad
            if char in _QUOTES or char == _PAREN_OPEN or char in _NON_PRINTABLE:
                result_bad_char = self.bad_url(start, content_start)
                return result_bad_char
            if char == _BACKSLASH:
                if not self.valid_escape():
                    result_bad_escape = self.bad_url(start, content_start)
                    return result_bad_escape
                self.index += 1
                parts.append(self.escaped())
                continue
            parts.append(char)
            self.index += 1
        result = CssToken(KIND_URL, "".join(parts), start)
        return result

    def bad_url(self, start: int, content_start: int) -> CssToken:
        """Consume the remnants of a bad URL (4.3.14) and return the bad-url token with its raw text."""
        while True:
            char = self.at()
            if char == _END:
                result_open = CssToken(KIND_BAD_URL, self.text[content_start:], start, terminated=False)
                return result_open
            if char == _PAREN_CLOSE:
                raw = self.text[content_start : self.index]
                self.index += 1
                result = CssToken(KIND_BAD_URL, raw, start)
                return result
            if self.valid_escape():
                self.index += 1
                self.escaped()
            else:
                self.index += 1
