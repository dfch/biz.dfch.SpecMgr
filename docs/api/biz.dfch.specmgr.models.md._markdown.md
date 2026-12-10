# `biz.dfch.specmgr.models.md._markdown`

Markdown shared instance.

## Classes

### `_TextLru`

A least-recently-used map of text to text, bounded by the total number of characters it holds.

Not thread-safe on its own: every access goes through `_render_cache_lock`.

Attributes:
    max_chars: the bound; an insert that pushes `chars` past it evicts
        the least recently used entries until `chars` is within it again.
        An entry that alone exceeds the bound is not stored at all, so
        `chars` never exceeds it.
    entries: the entries, least recently used first.
    chars: the number of characters held: every key plus every value,
        a value that is its own key (the same object) counted once.

**Methods:**

- `clear(self) -> None`
  Remove every entry.

- `get(self, key: str) -> str | None`
  Return the value of `key`, marked as most recently used, or `None` when `key` is absent.

  Args:
      key: the key to look up.

  Returns:
      The value, or `None`.

- `put(self, key: str, value: str) -> None`
  Store `key -> value` as most recently used, then evict past the bound.

  An existing entry is only marked as most recently used: its value is
  the render of its key, which never changes. An entry larger than
  `max_chars` is not stored and evicts nothing: keeping it would let one
  oversized text exceed the bound.

  Args:
      key: the key.
      value: its value (`key` itself when the render equals the key).

- `size(key: str, value: str) -> int`
  Return the number of characters one entry holds.

  Args:
      key: the entry's key.
      value: the entry's value.

  Returns:
      `len(key) + len(value)`, or `len(key)` when `value` is `key` itself.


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


### `_render(text: str) -> str`

Render `text` with `mdformat` and the shared options; the one place that calls `mdformat.text`.

Args:
    text: Markdown source to normalize.

Returns:
    The `mdformat`-normalized text.


### `clear_normalization_cache() -> None`

Empty the render cache of `format_text`.

Results never depend on the cache (see `format_text`), only the cost of
the next parse does: benchmarks and tests call this to start from a cold
state.


### `consume_leading_lines(text: str, count: int, *, dedent: int = 0) -> tuple[str, int]`

Slice the first `count` lines off `text`, re-normalize the rest, and return it with the consumed line count.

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

