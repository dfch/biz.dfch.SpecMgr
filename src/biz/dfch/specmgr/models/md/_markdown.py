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

import re
import threading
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
#: `is_normalized(text)` precondition every `get_extent`/`from_text`
#: implementation asserts would hold, but only by *destroying* the original
#: sequential numbers on the very first normalization pass. It has no effect
#: on bullet lists, headings, or paragraphs.
_MDFORMAT_OPTIONS = {"number": True}

#: `mdformat.parser_extension` plugins enabled for every normalization call
#: across `models/md/`. `"simple_breaks"` (package `mdformat-simple-breaks`,
#: pinned exactly in `pyproject.toml`) overrides `mdformat`'s hardcoded `hr`
#: renderer (`"_" * 70`, not otherwise configurable -- see
#: executablebooks/mdformat#69) so a thematic break renders as a literal
#: `---` instead, regardless of whether the source used `---`, `***`, or
#: `___` (GitHub issue #47).
_MDFORMAT_EXTENSIONS = {"simple_breaks"}

#: Upper bound, in characters, of the text held by the normalization cache
#: (see `format_text`): keys plus values, a value that is its own key counted
#: once. When an insert pushes the total past it, the least recently used
#: entries are evicted. The cache only ever holds text, never parsed objects.
#:
#: Chosen by measurement (feat-286 Task 127.140, bounds of 1 to 32 million
#: characters per structure and clearing after every parse, on the frozen
#: parse-performance corpus): every bound parses at the same speed within the
#: +/-2% noise band, also the 279 KB feature README, because the engine only
#: re-reads texts it produced moments before, so the least recently used
#: entries are never needed again; clearing after every parse was 6% slower in
#: a whole-corpus pass. Unbounded, one parse of that README leaves 8.6 million
#: characters (17 MB: CPython stores text with a non-ASCII character such as
#: `—` at 2 bytes per character) and the whole corpus 27 million (40 MB); with
#: this bound, both structures together keep at most 2 million characters
#: (measured: 1.9 million, 3.9 MB, after the whole corpus). An entry larger
#: than the bound (a text of more than about 500,000 characters, rendered
#: or not) is not stored, so the bound holds without exception.
_NORMALIZATION_CACHE_MAX_CHARS = 1_000_000

#: Upper bound, in characters, of the text held by the known-normalized set
#: (see `is_normalized`), evicted the same way; chosen with
#: `_NORMALIZATION_CACHE_MAX_CHARS`.
_KNOWN_NORMALIZED_MAX_CHARS = 1_000_000

#: Opt-in verify mode of the render-free hand-off (feat-286): when `True`,
#: `consume_leading_lines` also renders every rest it normalized by line
#: operations with an uncached `mdformat` call and raises `AssertionError`
#: if the two differ. Off by default (it costs the renders the hand-off
#: saves); tests and the feature's verification scripts switch it on.
VERIFY_HAND_OFFS: bool = False


class _TextLru:
    """A least-recently-used map of text to text, bounded by the total number of characters it holds.

    Not thread-safe on its own: every access goes through `_normalization_lock`.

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

        An existing entry is only marked as most recently used: an entry
        states a fact about its key, so it never changes. An entry larger
        than `max_chars` is not stored and evicts nothing: keeping it would
        let one oversized text exceed the bound.

        Args:
            key: the key.
            value: its value (`key` itself to store a set member).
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


#: `input -> format_text(input)`, computed renders only (feat-286, DEC
#: 3c744957-494c-4afe-8490-f28c867357d7). An input that is already normalized
#: is stored as its own value (the same object, counted once). An entry
#: states a fact about its key string alone, so it can never become stale.
_normalization_cache = _TextLru(_NORMALIZATION_CACHE_MAX_CHARS)

#: Texts the engine knows to be normalized without having rendered them
#: (feat-286): the output of every render (`mdformat` output is idempotent,
#: except for an input holding a line separator other than `\n`, whose
#: output is not recorded: see `_FOREIGN_LINE_SEPARATOR`) and every rest
#: `consume_leading_lines` normalized by line operations.
#: Consulted only by `is_normalized`, the precondition check of the engine,
#: never by `format_text`, so no caller of `format_text` ever gets an
#: unrendered text back.
_known_normalized = _TextLru(_KNOWN_NORMALIZED_MAX_CHARS)

#: Guards `_normalization_cache` and `_known_normalized`: both are
#: process-wide, and tool calls run in worker threads.
_normalization_lock = threading.Lock()


def clear_normalization_cache() -> None:
    """Empty the normalization cache and the known-normalized set.

    Results never depend on the caches (see `format_text`), only the cost of
    the next parse does: benchmarks and tests call this to start from a cold
    state.
    """
    with _normalization_lock:
        _normalization_cache.clear()
        _known_normalized.clear()


def format_text(text: str) -> str:
    """Normalize `text` with the shared `mdformat` options (see `_MDFORMAT_OPTIONS`).

    Every module under `models/md/` must call this instead of calling
    `mdformat.text(text)` directly, so the whole engine normalizes
    consistently -- the `is_normalized(text)` precondition of
    `get_extent`/`from_text` would otherwise fail as soon as two call sites
    disagreed on options.

    Results are cached (feat-286, DEC 3c744957-494c-4afe-8490-f28c867357d7):
    a text rendered before is answered from the bounded normalization cache
    without rendering it again. The cache holds computed renders only, so
    the result is always identical to an uncached render.

    Args:
        text: Markdown source to normalize.

    Returns:
        The `mdformat`-normalized text (`text` itself when it is already
        normalized).
    """
    assert isinstance(text, str), type(text)
    with _normalization_lock:
        result = _normalization_cache.get(text)
    if result is not None:
        return result
    rendered = mdformat.text(text, options=_MDFORMAT_OPTIONS, extensions=_MDFORMAT_EXTENSIONS)
    result = text if rendered == text else rendered
    known = result is not text and _FOREIGN_LINE_SEPARATOR.search(text) is None
    with _normalization_lock:
        _normalization_cache.put(text, result)
        if known:
            _known_normalized.put(result, result)
    return result


def is_normalized(text: str) -> bool:
    """Return whether `text` is `mdformat`-normalized, i.e. `text == format_text(text)`.

    This is the precondition every `get_extent`/`from_text` implementation
    across `models/md/` asserts against its own `text` argument (with
    `not_in_mdformat_message` as the message). A text the engine knows to be
    normalized -- the output of an earlier render, or a rest handed on by
    `consume_leading_lines` -- is answered by a lookup; any other text is
    rendered (and cached) by `format_text`.

    Args:
        text: Markdown source.

    Returns:
        `True` iff `text` is normalized.
    """
    assert isinstance(text, str), type(text)
    with _normalization_lock:
        result = _known_normalized.get(text) is not None
    if not result:
        result = text == format_text(text)
    return result


#: The widest common indentation of a handed-on rest that `consume_leading_lines` removes by
#: line operations. CommonMark lets most blocks start with up to three spaces of indentation and
#: strips them, so an `mdformat` render of such a rest removes them too; a rest indented by four
#: spaces or more starts with an indented code block, which `mdformat` renders as a fenced one
#: (e.g. the notes of an ordered list item numbered `10.` or `01.`, whose content is indented by
#: four). Such a rest is rendered instead.
_MAX_LINE_OPERATION_MARGIN = 3

#: A handed-on rest with a margin that holds a line starting with this character (after its
#: indentation) is rendered instead of dedented: it may hold an HTML block (e.g. a multi-line
#: `<!-- ... -->` comment), whose inner lines an `mdformat` render keeps verbatim, with their
#: indentation, while a dedent would remove it. A deliberate over-approximation: it also matches
#: lines that cannot start an HTML block, such as an autolink (`<https://...>`) or a line of a
#: fenced code block starting with `<`; those rests are rendered too, which only costs a render.
_HTML_BLOCK_START = "<"


#: The first line of a handed-on rest (after its margin) that starts a list with a marker `mdformat`
#: gives only to the second of two adjacent lists: it alternates the marker of adjacent sibling
#: lists (bullets `-` then `*`, ordered `.` then `)`) to keep them apart, and never writes `+`. Cut
#: off from the list before it, such a list is the first one, and a render changes its marker
#: back. Such a rest is rendered instead. A list whose marker is the first list's is not affected:
#: the marker of every later list in the rest alternates as before, since only the parity of its
#: position among the adjacent lists counts.
_SECOND_LIST_MARKER = re.compile(r"(?:[*+]|[0-9]{1,9}\))(?:[ \t]|$)")

#: A line separator other than `\n` that `str.splitlines` honours. `consume_leading_lines` splits
#: and joins lines with `str.splitlines` and `"\n"`, which turns such a separator into `\n`, while a
#: render reads it as part of a line (e.g. it strips the trailing space before `\n` but keeps the
#: one before U+2028). A text that holds one is rendered instead. `mdformat` is also not
#: idempotent on such a text (its block-quote renderer splits the line there, and the next render
#: strips the trailing space left), so `format_text` does not record the render of an input that
#: holds one as known to be normalized.
_FOREIGN_LINE_SEPARATOR = re.compile("[\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]")

#: A line of a handed-on rest that may be a link reference definition (`[label]: url`). `mdformat`
#: moves every reference definition to the end of the document and drops the ones no reference
#: uses, so a rest whose definitions are used only by the part cut off renders without them. Such a
#: rest is rendered instead. A deliberate over-approximation: any line starting with `[` and
#: holding `]:` matches.
_REFERENCE_DEFINITION = re.compile(r"^[ \t]*\[.*\]:", re.MULTILINE)


def _leading_spaces(line: str) -> int:
    """Return the number of leading space characters of `line`.

    Args:
        line: one line of text.

    Returns:
        The length of the run of `" "` characters `line` starts with.
    """
    result = len(line) - len(line.lstrip(" "))
    return result


def _verify_hand_off(rest_lines: list[str], rest: str) -> None:
    """Check a render-free rest against an uncached `mdformat` render of the same lines (`VERIFY_HAND_OFFS`).

    Args:
        rest_lines: the raw lines of the rest, as cut off the handed-on text.
        rest: the rest `consume_leading_lines` normalized by line operations.

    Raises:
        AssertionError: the render differs from `rest`; the message shows both.
    """
    rendered = (
        mdformat.text("\n".join(rest_lines), options=_MDFORMAT_OPTIONS, extensions=_MDFORMAT_EXTENSIONS)
        if rest_lines
        else ""
    )
    assert rendered == rest, (
        "render-free hand-off differs from an mdformat render (VERIFY_HAND_OFFS): "
        f"got {snippet(rest)!r}, mdformat produces {snippet(rendered)!r}; "
        f"first difference at line {_first_differing_line(rest, rendered)[0]} of the rest"
    )


def _needs_render(text: str, rest_lines: list[str], joined: str, margin: int) -> bool:
    """Return whether `consume_leading_lines` must render a rest because line operations cannot reproduce the render.

    The conditions are listed in the docstring of `consume_leading_lines`;
    each over-approximates.

    Args:
        text: the whole handed-on text.
        rest_lines: the raw lines of the rest (`text.splitlines()[count:]`).
        joined: `rest_lines` joined with `"\\n"`.
        margin: the common indentation of the non-blank lines of `rest_lines`.

    Returns:
        `True` iff the rest must be rendered.
    """
    first_line = next((line for line in rest_lines if line.strip()), "")
    result = (
        margin > _MAX_LINE_OPERATION_MARGIN
        or (margin > 0 and any(line.lstrip().startswith(_HTML_BLOCK_START) for line in rest_lines))
        or first_line[margin : margin + 1] in (" ", "\t")
    )
    result = result or _SECOND_LIST_MARKER.match(first_line, margin) is not None
    result = result or _FOREIGN_LINE_SEPARATOR.search(text) is not None
    result = result or _REFERENCE_DEFINITION.search(joined) is not None
    return result


def consume_leading_lines(text: str, count: int) -> tuple[str, int]:
    """Slice the first `count` lines off `text`, normalize the rest, and return it with the consumed line count.

    This is the one shared hand-off step of the `models/md` engine
    (feat-253): every site that cuts off the part of a text it has already
    handled and passes the rest on (the scalar-field and list-item loops of
    `MarkdownStr`, and the own-block hand-off of `MarkdownSection`,
    `MarkdownParagraph`, and `MarkdownListItem`) calls it and advances its
    0-based line offset by the returned count.

    A raw substring of an `mdformat`-compliant text is not itself
    compliant: it can start with the blank line that separated it from the
    consumed block, and the continuation of a list item is indented. The
    callers cut `text` at a block boundary, with one exception:
    `MarkdownSection.get_extent` ends a section at any heading of its level
    or higher, also one nested in a list item's continuation, so a section
    hand-off can cut inside that list item (its rest starts with the
    indented heading; this is caught by the indented-first-line condition
    below). For a block-boundary cut the `format_text` render of the rest changes only these things: it removes
    the leading blank lines, removes the common indentation of a list
    item's continuation, and ends the text with one newline. The rest is
    therefore normalized by exactly those line operations, without a render
    (feat-286, DEC 3c744957-494c-4afe-8490-f28c867357d7): re-rendering the
    whole rest at every hand-off made a parse O(nodes x length), about 30%
    of all renders.

    The line operations reproduce the render exactly:

    - A rest with no common indentation (every top-level rest: `mdformat`
      fences code blocks, so its output never starts an unindented block
      with indentation) is not dedented at all, so whitespace-only lines
      inside a fenced code block or a multi-line HTML comment stay as the
      render keeps them.
    - A rest indented by a common margin of one to
      `_MAX_LINE_OPERATION_MARGIN` spaces (counted over its non-blank
      lines; a list item's continuation) loses at most that many leading
      spaces on every line. A whitespace-only line inside a fenced code
      block keeps whatever is left of it, as in the render.

    Where line operations cannot reproduce the render, the rest is rendered
    with `format_text` instead, which is what the hand-off did before
    feat-286. That is the case for:

    - a margin wider than `_MAX_LINE_OPERATION_MARGIN` (the rest is an
      indented code block to `mdformat`);
    - a margin with a line starting with `_HTML_BLOCK_START` (a possible
      HTML block, whose inner lines a render keeps verbatim);
    - a rest whose first non-blank line is indented beyond the margin: a
      cut inside a container (see below), whose rest a render dedents or
      reads as an indented code block;
    - a rest whose first line starts a list with a marker `mdformat` gives
      only to the second of two adjacent lists (`_SECOND_LIST_MARKER`): cut
      off from the list before it, a render gives it the first list's
      marker;
    - a rest that may hold a link reference definition
      (`_REFERENCE_DEFINITION`): a render drops the definitions only the
      cut-off part uses;
    - a `text` holding a line separator other than `\\n` that
      `str.splitlines` honours (`_FOREIGN_LINE_SEPARATOR`): a render reads
      it as part of a line.

    All of these are rare and small. Each condition over-approximates, so
    a rest that is handed on without a render equals the render; the
    property test of `tests/models/md/test_normalization_fast_path.py`
    checks this on generated documents. A render-free rest is therefore
    normalized on its own: no parse result depends on the contents of the
    caches.

    A render-free rest is recorded as known to be normalized (see
    `is_normalized`), so the next precondition check on it is a lookup; it
    is never handed out by `format_text`, which returns computed renders
    only. `VERIFY_HAND_OFFS` checks every render-free rest against an
    uncached render.

    The consumed count is measured as the before/after line-count delta
    (`len(text.splitlines()) - len(rest.splitlines())`), not taken as
    `count`. For an empty rest it is the line count of the whole `text`.
    For a render-free rest it is exactly `count` plus every separator line
    the line operations removed, because they never add, join, or split a
    content line; the before/after delta of the list branch of
    `MarkdownStr.from_text` relies on the same property. A rendered rest
    can add lines, though: `consume_leading_lines("10. a\n\n    notes\n", 1)`
    renders the notes as an indented code block and fences it, returning
    `("```\nnotes\n```\n", 0)` -- `consumed` is below `count`. That is the
    behaviour of the engine before feat-286 too, kept unchanged on purpose
    (a known limitation, GitHub issue #288).

    Args:
        text: `mdformat`-normalized markdown text.
        count: the number of leading lines of `text` already consumed by
            the caller (e.g. a field's extent, or the token-map end of a
            heading, paragraph, or list-item paragraph); must not be
            negative.

    Returns:
        A `(rest, consumed)` pair: `rest` is the normalized remainder of
        `text` after its first `count` lines (`""` if nothing remains, also
        when `count` is at or past the end of `text`), and `consumed` is
        the number of lines of `text` that precede the first line of `rest`
        (the line count of the whole `text` for an empty `rest`). For a
        render-free rest, `consumed` is `count` plus the blank separator
        lines the normalization removed (see above for a rendered rest).
    """
    assert isinstance(text, str), type(text)
    assert isinstance(count, int), type(count)
    assert count >= 0, f"count: '{count}' must not be negative (it is a number of already-consumed lines)."

    lines = text.splitlines()
    rest_lines = lines[count:]
    joined = "\n".join(rest_lines)
    margin = min((_leading_spaces(line) for line in rest_lines if line.strip()), default=0)
    if _needs_render(text, rest_lines, joined, margin):
        rest = format_text(joined)
    else:
        if margin > 0:
            rest_lines = [line[min(margin, _leading_spaces(line)) :] for line in rest_lines]
        first = 0
        while first < len(rest_lines) and not rest_lines[first].strip():
            first += 1
        body = "\n".join(rest_lines[first:]).rstrip("\n")
        rest = f"{body}\n" if body else ""
        if VERIFY_HAND_OFFS:
            _verify_hand_off(lines[count:], rest)
        if rest:
            with _normalization_lock:
                _known_normalized.put(rest, rest)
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
        caller's own `is_normalized(text)` check has already failed).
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
    """Build the enriched message for the `is_normalized(text)` precondition (REQ-002/REQ-003).

    Every `get_extent`/`from_text` implementation across `models/md/`
    asserts this precondition against its own `text` argument before doing
    anything else -- callers must always pre-normalize with `format_text`.
    A violation is usually a caller bug (an un-normalized slice handed to
    the engine), not a document-authoring mistake, so this message states
    exactly where `text` first diverges from its own `mdformat`-normalized
    form instead of the previous bare "text is not in 'mdformat'.".

    Args:
        text: the text that failed `is_normalized(text)` (i.e. `text != format_text(text)`).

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
