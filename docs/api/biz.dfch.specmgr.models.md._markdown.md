# `biz.dfch.specmgr.models.md._markdown`

Markdown shared instance.

## Classes

### `_TextLru`

A least-recently-used map of text to text, bounded by the total number of characters it holds.

Not thread-safe on its own: every access goes through `_normalization_lock`.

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

  An existing entry is only marked as most recently used: an entry
  states a fact about its key, so it never changes. An entry larger
  than `max_chars` is not stored and evicts nothing: keeping it would
  let one oversized text exceed the bound.

  Args:
      key: the key.
      value: its value (`key` itself to store a set member).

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
    caller's own `is_normalized(text)` check has already failed).


### `_leading_spaces(line: str) -> int`

Return the number of leading space characters of `line`.

Args:
    line: one line of text.

Returns:
    The length of the run of `" "` characters `line` starts with.


### `_needs_render(text: str, rest_lines: list[str], joined: str, margin: int) -> bool`

Return whether `consume_leading_lines` must render a rest because line operations cannot reproduce the render.

The conditions are listed in the docstring of `consume_leading_lines`;
each over-approximates.

Args:
    text: the whole handed-on text.
    rest_lines: the raw lines of the rest (`text.splitlines()[count:]`).
    joined: `rest_lines` joined with `"\n"`.
    margin: the common indentation of the non-blank lines of `rest_lines`.

Returns:
    `True` iff the rest must be rendered.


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


### `_verify_hand_off(rest_lines: list[str], rest: str) -> None`

Check a render-free rest against an uncached `mdformat` render of the same lines (`VERIFY_HAND_OFFS`).

Args:
    rest_lines: the raw lines of the rest, as cut off the handed-on text.
    rest: the rest `consume_leading_lines` normalized by line operations.

Raises:
    AssertionError: the render differs from `rest`; the message shows both.


### `clear_normalization_cache() -> None`

Empty the normalization cache and the known-normalized set.

Results never depend on the caches (see `format_text`), only the cost of
the next parse does: benchmarks and tests call this to start from a cold
state.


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
    - a `text` holding a line separator other than `\n` that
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
    can add lines, though: `consume_leading_lines("10. a

    notes
", 1)`
    renders the notes as an indented code block and fences it, returning
    `("```
notes
```
", 0)` -- `consumed` is below `count`. That is the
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


### `is_normalized(text: str) -> bool`

Return whether `text` is `mdformat`-normalized, i.e. `text == format_text(text)`.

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


### `not_in_mdformat_message(text: str) -> str`

Build the enriched message for the `is_normalized(text)` precondition (REQ-002/REQ-003).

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

