# `biz.dfch.specmgr.models.md._markdown`

Markdown shared instance.

## Functions

### `_assert_no_raw_html(tokens: list[markdown_it.token.Token], _fallback_map: tuple[int, int] | None = None) -> None`

Raise if any token in `tokens` (recursively, including `.children`) is raw HTML.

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


### `_cached_normalization(text: str) -> str | None`

Return the cached normalization of `text`, or `None` when `text` is not cached.

Args:
    text: Markdown source.

Returns:
    The cached `format_text(text)`, marked as most recently used; `None`
    on a miss.


### `_first_differing_line(actual: str, expected: str) -> tuple[int, str, str]`

Return the 1-based line number and both lines at the first point `actual`/`expected` differ.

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


### `_raw_html_message(tok: markdown_it.token.Token, own_map: tuple[int, int] | None) -> str`

Build the enriched raw-HTML rejection message for `tok` (REQ-002/REQ-003).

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


### `_remember_normalization(text: str, normalized: str) -> None`

Record `format_text(text) == normalized`, evicting least recently used entries past the bound.

Args:
    text: Markdown source.
    normalized: Its `mdformat`-normalized form (`text` itself when `text`
        is already normalized).


### `consume_leading_lines(text: str, count: int) -> tuple[str, int]`

Slice the first `count` lines off `text`, normalize the rest, and return it with the consumed line count.

This is the one shared hand-off step of the `models/md` engine
(feat-253): every site that cuts off the part of a text it has already
handled and passes the rest on (the scalar-field and list-item loops of
`MarkdownStr`, and the own-block hand-off of `MarkdownSection`,
`MarkdownParagraph`, and `MarkdownListItem`) calls it and advances its
0-based line offset by the returned count.

A raw substring of an `mdformat`-compliant text is not itself
compliant: it can start with the blank line that separated it from the
consumed block, and the continuation of a list item is indented. Every
caller cuts `text` at a block boundary, though, and for such a cut the
`format_text` render of the rest changes exactly two things: it removes
the common indentation (a list item's continuation) and the leading
blank lines, and it ends the text with one newline. The rest is
therefore normalized by exactly those line operations, without a render
(feat-286, DEC 3c744957-494c-4afe-8490-f28c867357d7): re-rendering the
whole rest at every hand-off made a parse O(nodes x length), about 30%
of all renders. Over the frozen parse-performance corpus every one of
the 19,998 hand-offs equals the render it replaces; the rest is then
recorded as normalized (see `format_text`), so the next precondition
check on it is a lookup. A top-level rest is never indented
(`mdformat` fences code blocks), so the dedent only ever applies to a
list item's continuation.

The consumed count is measured as the before/after line-count delta
(`len(text.splitlines()) - len(rest.splitlines())`), not taken as
`count`: it is `count` plus every separator line the normalization
removed. For an empty rest it is the line count of the whole `text`.
The delta is exact because the normalization never adds, joins, or
splits a content line. The before/after delta of the list branch of
`MarkdownStr.from_text` relies on the same property.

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
    (the line count of the whole `text` for an empty `rest`). Under the
    property above, `consumed` is `count` plus the blank separator
    lines the normalization removed.


### `format_markdown_document(text: str) -> tuple[bool, str]`

Normalize a whole markdown document, preserving any leading YAML frontmatter block.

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


### `format_text(text: str) -> str`

Normalize `text` with the shared `mdformat` options (see `_MDFORMAT_OPTIONS`).

Every module under `models/md/` must call this instead of calling
`mdformat.text(text)` directly, so the whole engine normalizes
consistently -- `get_extent`/`from_text`'s `text == format_text(text)`
precondition would otherwise fail as soon as two call sites disagreed on
options.

Results are cached (feat-286, DEC 3c744957-494c-4afe-8490-f28c867357d7):
a text seen before -- in particular any text this function returned
before, which is recorded as normalized -- is answered from the bounded
normalization cache without rendering it again. The result is identical
to an uncached render.

Args:
    text: Markdown source to normalize.

Returns:
    The `mdformat`-normalized text.


### `not_in_mdformat_message(text: str) -> str`

Build the enriched message for the `text == format_text(text)` precondition (REQ-002/REQ-003).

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


### `parse(text: str) -> list[markdown_it.token.Token]`

Tokenize `text` with the shared `md` instance, rejecting raw HTML (REQ-005).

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


### `snippet(text: str, max_lines: int = 5, max_chars: int = 300) -> str`

Return a truncated snippet of `text` for use in an error message.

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

