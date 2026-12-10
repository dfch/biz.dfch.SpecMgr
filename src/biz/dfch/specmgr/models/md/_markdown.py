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

"""Markdown shared instance."""

import threading
import types
from collections import OrderedDict
from itertools import zip_longest

import frontmatter
import mdformat
from markdown_it import MarkdownIt
from markdown_it.token import Token

md = MarkdownIt("commonmark")

#: Token types that mark raw HTML (REQ-005). `"html_block"` always appears in
#: the flat top-level token list; `"html_inline"` only ever appears nested
#: inside an `"inline"` token's own `.children` (verified empirically -- the
#: shared `md` instance's default inline-token representation keeps inline
#: children nested, it does not flatten them into the top-level list), which
#: is why `_assert_no_raw_html` below recurses into `.children` rather than
#: scanning the top-level list alone.
_RAW_HTML_TOKEN_TYPE_BLOCK = "html_block"
_RAW_HTML_TOKEN_TYPE_INLINE = "html_inline"

#: Both `"html_block"` and `"html_inline"` are permitted when their own
#: `.content` starts with this prefix (an HTML comment, e.g. `<!-- note -->`)
#: -- see `_assert_no_raw_html` (feat-6-requirement-artifact Task 3.20). Any
#: other raw HTML (an actual tag) of either kind is still rejected.
_ALLOWED_RAW_HTML_PREFIX = "<!--"

#: `mdformat` options shared by every normalization call across `models/md/`.
#:
#: `number=True` switches `mdformat`'s ordered-list renderer from its default
#: behavior (collapsing every item's marker to `"1."`, since CommonMark only
#: treats a list's *first* number as semantically meaningful) to genuine
#: consecutive numbering (`"1."`, `"2."`, `"3."`, ...) derived from each
#: item's position. This is required for `MarkdownListItem`-based ordered
#: lists to round-trip their real numbering at all -- without it, the
#: `text == format_text(text)` invariant every `get_extent`/`from_text`
#: implementation asserts would hold, but only by *destroying* the original
#: sequential numbers on the very first normalization pass. It has no effect
#: on bullet lists, headings, or paragraphs.
#: Read-only (feat-286): the render cache below keys on the input text alone, so the
#: options must never change after import.
_MDFORMAT_OPTIONS = types.MappingProxyType({"number": True})

#: `mdformat.parser_extension` plugins enabled for every normalization call
#: across `models/md/`. `"simple_breaks"` (package `mdformat-simple-breaks`,
#: pinned exactly in `pyproject.toml`) overrides `mdformat`'s hardcoded `hr`
#: renderer (`"_" * 70`, not otherwise configurable -- see
#: executablebooks/mdformat#69) so a thematic break renders as a literal
#: `---` instead, regardless of whether the source used `---`, `***`, or
#: `___` (GitHub issue #47).
#: Read-only (feat-286) for the same reason as `_MDFORMAT_OPTIONS`.
_MDFORMAT_EXTENSIONS = frozenset({"simple_breaks"})

#: Upper bound, in characters, of the text held by the render cache (see
#: `format_text`): every key plus every value, a value that is its own key
#: counted once. When an insert pushes the total past it, the least recently
#: used entries are evicted; an entry larger than the bound is not stored at
#: all, so the bound holds without exception. The cache only ever holds text,
#: never parsed objects.
#:
#: Chosen by measurement (feat-286 Task 131.120, bounds of 0 to 32 million
#: characters on the frozen parse-performance corpus): 4 million is the
#: smallest bound whose speed lies within the +/-2% noise band of the best
#: bound, both for a whole-corpus pass without clearing (as a server runs) and
#: for every document parsed from an empty cache. Smaller bounds are slower
#: because the rest of a large document plus its render no longer fit (a
#: 279 KB feature README hands on rests of up to about 280,000 characters).
_RENDER_CACHE_MAX_CHARS = 4_000_000


class _TextLru:
    """A least-recently-used map of text to text, bounded by the total number of characters it holds.

    Not thread-safe on its own: every access goes through `_render_cache_lock`.

    Attributes:
        max_chars: the bound; an insert that pushes `chars` past it evicts
            the least recently used entries until `chars` is within it again.
            An entry that alone exceeds the bound is not stored at all, so
            `chars` never exceeds it.
        entries: the entries, least recently used first.
        chars: the number of characters held: every key plus every value,
            a value that is its own key (the same object) counted once.
    """

    def __init__(self, max_chars: int) -> None:
        """Create an empty map.

        Args:
            max_chars: the bound, in characters; must be positive.
        """
        assert isinstance(max_chars, int), type(max_chars)
        assert max_chars > 0, max_chars
        self.max_chars: int = max_chars
        self.entries: OrderedDict[str, str] = OrderedDict()
        self.chars: int = 0

    @staticmethod
    def size(key: str, value: str) -> int:
        """Return the number of characters one entry holds.

        Args:
            key: the entry's key.
            value: the entry's value.

        Returns:
            `len(key) + len(value)`, or `len(key)` when `value` is `key` itself.
        """
        result = len(key) + (0 if value is key else len(value))
        return result

    def get(self, key: str) -> str | None:
        """Return the value of `key`, marked as most recently used, or `None` when `key` is absent.

        Args:
            key: the key to look up.

        Returns:
            The value, or `None`.
        """
        result = self.entries.get(key)
        if result is not None:
            self.entries.move_to_end(key)
        return result

    def put(self, key: str, value: str) -> None:
        """Store `key -> value` as most recently used, then evict past the bound.

        An existing entry is only marked as most recently used: its value is
        the render of its key, which never changes. An entry larger than
        `max_chars` is not stored and evicts nothing: keeping it would let one
        oversized text exceed the bound.

        Args:
            key: the key.
            value: its value (`key` itself when the render equals the key).
        """
        if key in self.entries:
            self.entries.move_to_end(key)
            return
        size = self.size(key, value)
        if size > self.max_chars:
            return
        self.entries[key] = value
        self.chars += size
        while self.chars > self.max_chars:
            evicted_key, evicted_value = self.entries.popitem(last=False)
            self.chars -= self.size(evicted_key, evicted_value)

    def clear(self) -> None:
        """Remove every entry."""
        self.entries.clear()
        self.chars = 0


#: `input -> mdformat render of that exact input` (feat-286, DEC
#: 3c744957-494c-4afe-8490-f28c867357d7). Every value was computed by
#: `_render` from its own key; nothing else is ever stored (no render output
#: is assumed to be normalized, `mdformat` is not idempotent on every input).
#: A render is a pure function of its input, so an entry can never become
#: stale. An input whose render equals it is stored with the input object
#: itself as the value (the same object, counted once). The key is the input
#: alone, so the cache relies on `_MDFORMAT_OPTIONS`, `_MDFORMAT_EXTENSIONS`
#: (both read-only) and the installed `mdformat` plugins staying fixed for the
#: life of the process.
_render_cache = _TextLru(_RENDER_CACHE_MAX_CHARS)

#: Guards `_render_cache`: it is process-wide, and tool calls run in worker threads.
_render_cache_lock = threading.Lock()


def clear_normalization_cache() -> None:
    """Empty the render cache of `format_text`.

    Results never depend on the cache (see `format_text`), only the cost of
    the next parse does: benchmarks and tests call this to start from a cold
    state.
    """
    with _render_cache_lock:
        _render_cache.clear()


def _render(text: str) -> str:
    """Render `text` with `mdformat` and the shared options; the one place that calls `mdformat.text`.

    Args:
        text: Markdown source to normalize.

    Returns:
        The `mdformat`-normalized text.
    """
    result = mdformat.text(text, options=_MDFORMAT_OPTIONS, extensions=_MDFORMAT_EXTENSIONS)
    return result


def format_text(text: str) -> str:
    """Normalize `text` with the shared `mdformat` options (see `_MDFORMAT_OPTIONS`).

    Every module under `models/md/` must call this instead of calling
    `mdformat.text(text)` directly, so the whole engine normalizes
    consistently -- `get_extent`/`from_text`'s `text == format_text(text)`
    precondition would otherwise fail as soon as two call sites disagreed on
    options.

    Results are memoized (feat-286, DEC 3c744957-494c-4afe-8490-f28c867357d7):
    an input rendered before is answered from the bounded render cache
    (`_render_cache`) without rendering it again. The cache maps an input
    only to the render computed from that exact input, so the result is
    always the string an uncached render returns, whatever the cache holds;
    nothing about `mdformat` output (such as idempotence) is assumed.

    Args:
        text: Markdown source to normalize.

    Returns:
        The `mdformat`-normalized text (`text` itself when the render equals it).
    """
    assert isinstance(text, str), type(text)
    with _render_cache_lock:
        result = _render_cache.get(text)
    if result is None:
        rendered = _render(text)
        result = text if rendered == text else rendered
        with _render_cache_lock:
            _render_cache.put(text, result)
    return result


def consume_leading_lines(text: str, count: int, *, dedent: int = 0) -> tuple[str, int]:
    """Slice the first `count` lines off `text`, re-normalize the rest, and return it with the consumed line count.

    This is the one shared hand-off step of the `models/md` engine
    (feat-253): every site that cuts off the part of a text it has already
    handled and passes the rest on (the scalar-field and list-item loops of
    `MarkdownStr`, and the own-block hand-off of `MarkdownSection`,
    `MarkdownParagraph`, and `MarkdownListItem`) calls it and advances its
    0-based line offset by the returned count.

    The rest is re-normalized with `format_text`, because a raw substring of
    an `mdformat`-compliant text is not itself guaranteed to be compliant
    (e.g. it can start with the blank line that separated it from the
    consumed block, which `mdformat` strips). The consumed count is
    therefore measured as the before/after line-count delta
    (`len(text.splitlines()) - len(rest.splitlines())`), not taken as
    `count`: it is `count` plus every separator line the re-normalization
    removed. For an empty rest it is the line count of the whole `text`.

    The delta is exact only under one assumption: `format_text` of the
    sliced-off (and, with `dedent`, dedented) rest strips its leading blank
    lines but keeps the line count of its content (it never adds, joins, or
    splits a content line). The before/after delta of the list branch of
    `MarkdownStr.from_text` relied on the same assumption before this
    helper existed. The assumption fails when a line of the rest is
    indented by four or more spaces at margin 0: `mdformat` renders it as an
    indented code block, i.e. a fenced block, two lines longer (issue
    #288). A list item's continuation is indented by its content offset,
    which is four or more under a marker such as `10.` or `100.`, so
    `MarkdownListItem.from_text` passes that offset as `dedent`.

    With `dedent` (feat-288, decisions D1/D2), each line of the sliced-off
    rest loses `min(dedent, its leading spaces)` leading spaces before the
    rest is normalized: a line indented by fewer spaces loses only what it
    has, a line at margin 0 stays as it is, and fenced or comment content
    gets no special treatment (its lines are indented by the same offset
    as every other continuation line). The dedent removes characters,
    never lines, so `consumed` is still the measured before/after
    line-count delta. With `dedent=0` (the default) the function is exactly
    its pre-feat-288 definition.

    Args:
        text: `mdformat`-normalized markdown text.
        count: the number of leading lines of `text` already consumed by
            the caller (e.g. a field's extent, or the token-map end of a
            heading, paragraph, or list-item paragraph); must not be
            negative.
        dedent: keyword-only; the number of leading spaces to remove from
            each line of the rest (at most the spaces a line has) before it
            is normalized -- a list item's own content offset, `0` (no
            dedent) for every other caller; must not be negative.

    Returns:
        A `(rest, consumed)` pair: `rest` is the re-normalized remainder of
        `text` after its first `count` lines (`""` if nothing remains, also
        when `count` is at or past the end of `text`), and `consumed` is
        the number of lines of `text` that precede the first line of `rest`
        (the line count of the whole `text` for an empty `rest`). Under the
        assumption above, `consumed` is `count` plus the blank separator
        lines the re-normalization removed.
    """
    assert isinstance(text, str), type(text)
    assert isinstance(count, int), type(count)
    assert count >= 0, f"count: '{count}' must not be negative (it is a number of already-consumed lines)."
    assert isinstance(dedent, int), type(dedent)
    assert dedent >= 0, f"dedent: '{dedent}' must not be negative (it is a number of leading spaces)."

    lines = text.splitlines()
    rest_lines = lines[count:]
    if dedent:
        rest_lines = [line[min(dedent, len(line) - len(line.lstrip(" "))) :] for line in rest_lines]
    rest = format_text("\n".join(rest_lines)) if rest_lines else ""
    consumed = len(lines) - len(rest.splitlines())

    result = (rest, consumed)
    return result


def snippet(text: str, max_lines: int = 5, max_chars: int = 300) -> str:
    """Return a truncated snippet of `text` for use in an error message.

    Shared by every message-building helper across `models/md/` that needs
    to show the caller a short excerpt of the offending text (REQ-002),
    rather than dumping a whole (potentially huge) document into an
    exception message.

    Args:
        text: the markdown text to excerpt.
        max_lines: maximum number of lines to include before truncating.
        max_chars: maximum number of characters to include before truncating.

    Returns:
        A snippet of up to `max_lines` lines and `max_chars` characters,
        with a "... (truncated)" suffix if either limit was exceeded.
    """
    lines = text.splitlines()
    truncated_lines = lines[:max_lines]
    result = "\n".join(truncated_lines)

    if len(lines) > max_lines or len(result) > max_chars:
        result = result[:max_chars]
        result = f"{result}... (truncated)"
    return result


def _first_differing_line(actual: str, expected: str) -> tuple[int, str, str]:
    """Return the 1-based line number and both lines at the first point `actual`/`expected` differ.

    Args:
        actual: the text as received (not, or not yet, `mdformat`-normalized).
        expected: `format_text(actual)`, the normalized text.

    Returns:
        `(line_no, actual_line, expected_line)`. `line_no` is 1-based,
        relative to both `actual` and `expected`'s own line numbering (the
        two agree up to and including the returned line number minus one).
        `actual_line`/`expected_line` are `"<end of text>"` when one side
        has fewer lines than the other at that position. `(0, "", "")` if
        `actual == expected` (no difference at all -- unreachable via
        `not_in_mdformat_message` below, which is only ever called once the
        caller's own `text == format_text(text)` check has already failed).
    """
    actual_lines = actual.splitlines()
    expected_lines = expected.splitlines()
    for line_no, (actual_line, expected_line) in enumerate(zip_longest(actual_lines, expected_lines), start=1):
        if actual_line != expected_line:
            result = (
                line_no,
                actual_line if actual_line is not None else "<end of text>",
                expected_line if expected_line is not None else "<end of text>",
            )
            return result
    return 0, "", ""


def not_in_mdformat_message(text: str) -> str:
    """Build the enriched message for the `text == format_text(text)` precondition (REQ-002/REQ-003).

    Every `get_extent`/`from_text` implementation across `models/md/`
    asserts this precondition against its own `text` argument before doing
    anything else -- callers must always pre-normalize with `format_text`.
    A violation is usually a caller bug (an un-normalized slice handed to
    the engine), not a document-authoring mistake, so this message states
    exactly where `text` first diverges from its own `mdformat`-normalized
    form instead of the previous bare "text is not in 'mdformat'.".

    Args:
        text: the text that failed `text == format_text(text)`.

    Returns:
        A message naming the 1-based line (relative to `text`'s own
        numbering, stated as such) and content of the first line at which
        `text` and `format_text(text)` disagree -- or, when every line
        compares equal under `str.splitlines()` (e.g. `text` is missing
        its single trailing newline, which `splitlines()` does not turn
        into an extra empty line), a message naming that instead. In
        either case, the offending text is passed through `snippet()`
        before being embedded, so the message stays bounded regardless of
        `text`'s own size (issue #110), matching every sibling
        message-builder in this module (e.g. `_raw_html_message`).
    """
    assert isinstance(text, str), type(text)
    formatted = format_text(text)
    line_no, actual_line, expected_line = _first_differing_line(text, formatted)
    if line_no == 0:
        return (
            "text is not in 'mdformat' -- every line matches, but the text still differs (typically a "
            f"missing/extra trailing newline): got {snippet(text)!r}, mdformat produces {snippet(formatted)!r}"
        )
    return (
        f"text is not in 'mdformat' -- first difference at line {line_no} (relative to this text's own "
        f"numbering): got {actual_line!r}, mdformat produces {expected_line!r}"
    )


def format_markdown_document(text: str) -> tuple[bool, str]:
    """Normalize a whole markdown document, preserving any leading YAML frontmatter block.

    Parses `text` for a leading YAML frontmatter block (as recognized by the
    `frontmatter` library). If present, only the body is normalized via
    `format_text` and the frontmatter is re-serialized (key order may change,
    value types/quoting may normalize, but content is never altered). If no
    frontmatter is present, the whole text is normalized via `format_text`.
    Exactly one trailing newline is then enforced.

    This is the single shared implementation behind both the `mdformat`
    MCP tool (`general.tools.mdformat`) and the `mdformat` CLI command
    (`commands.mdformat`); both compare `text` against `formatted_text` to
    decide whether a file needs to be (re)written.

    Args:
        text: The complete file content (YAML frontmatter block and markdown
            body together, or plain markdown with no frontmatter).

    Returns:
        A `(changed, formatted_text)` pair. `changed` is `True` iff
        `formatted_text != text`.
    """
    assert isinstance(text, str), type(text)

    post = frontmatter.loads(text)
    if post.metadata:
        post.content = format_text(post.content)
        formatted_text = frontmatter.dumps(post)
    else:
        formatted_text = format_text(text)

    if not formatted_text.endswith("\n"):
        formatted_text += "\n"

    changed = formatted_text != text
    return changed, formatted_text


def _raw_html_message(tok: Token, own_map: tuple[int, int] | None) -> str:
    """Build the enriched raw-HTML rejection message for `tok` (REQ-002/REQ-003).

    Args:
        tok: the offending `"html_block"`/`"html_inline"` token.
        own_map: `tok.map` if it has one, else the nearest ancestor
            (block-level) token's own `.map` -- an `"html_inline"` token
            nested inside an `"inline"` token's `.children` never carries a
            `.map` of its own, so `_assert_no_raw_html` passes its parent's
            down as a fallback (see that function's docstring).

    Returns:
        A message naming the token kind/content, a line reference (when
        `own_map` is available) relative to whatever text `parse()` was
        called with, and a fix hint for the two documented remedies (wrap
        in a code span, or write it as an HTML comment).
    """
    where = f" at line {own_map[0] + 1} (relative to this text's own numbering)" if own_map else ""
    content = tok.content.strip()
    return (
        f"raw HTML is not permitted in a parsed document{where}: {tok.type} {content!r}; "
        f"fix: wrap it in a code span (e.g. `{content}`) or write it as an HTML comment "
        f"(e.g. `<!-- {content} -->`) instead"
    )


def _assert_no_raw_html(tokens: list[Token], _fallback_map: tuple[int, int] | None = None) -> None:
    """Raise if any token in `tokens` (recursively, including `.children`) is raw HTML.

    An `"html_block"` or `"html_inline"` token is permitted, not rejected,
    when its own `.content` starts with `_ALLOWED_RAW_HTML_PREFIX` (an HTML
    comment) -- both an already-established exception for `"html_block"`
    (e.g. `<!-- note -->` on its own line) and, since
    feat-6-requirement-artifact Task 3.20, the same exception for
    `"html_inline"` (e.g. an inline `MUST <!-- one of: ... -->` annotation on
    the same line as a value). Any other raw HTML (an actual tag, either
    kind) is still rejected.

    Args:
        tokens: a token list, or a token's own `.children`.
        _fallback_map: the nearest ancestor (block-level) token's own
            `.map`, used as the line reference for a nested child token
            (typically an `"html_inline"` token inside an `"inline"`
            token's `.children`) that has no `.map` of its own.
    """
    for tok in tokens:
        own_map = tok.map if tok.map else _fallback_map
        tok_type = tok.type.lower()
        if tok_type in (_RAW_HTML_TOKEN_TYPE_BLOCK, _RAW_HTML_TOKEN_TYPE_INLINE):
            assert tok.content.startswith(_ALLOWED_RAW_HTML_PREFIX), _raw_html_message(tok, own_map)

        if tok.children:
            _assert_no_raw_html(tok.children, _fallback_map=own_map)


def parse(text: str) -> list[Token]:
    """Tokenize `text` with the shared `md` instance, rejecting raw HTML (REQ-005).

    Every module under `models/md/` must call this instead of calling
    `md.parse(text)` directly, so raw HTML (both HTML blocks and inline HTML
    tags) is rejected consistently everywhere text gets tokenized -- the same
    "one shared call site" convention `format_text` above already
    establishes for `mdformat` normalization options.

    Args:
        text: Markdown source to tokenize.

    Returns:
        The token list `md.parse(text)` would have returned.

    Raises:
        AssertionError: `text` contains an `html_block` or `html_inline`
            token anywhere (including nested inside an `"inline"` token's
            `.children`) whose content is not an HTML comment. The message
            (see `_raw_html_message`) names the offending token/content, a
            line reference when available, and the fix (a code span or an
            HTML comment).
    """
    assert isinstance(text, str), type(text)
    tokens = md.parse(text)
    _assert_no_raw_html(tokens)
    return tokens
