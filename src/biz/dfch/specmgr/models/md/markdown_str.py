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

"""Parse markdown into tokens using shared MarkdownIt instance.

Note: `md.parse(text, env)` accepts optional `env: dict` (EnvType) to pass data
between parsing rules and collect metadata like reference definitions.
"""

from __future__ import annotations

import re
import types
import typing
from typing import Any
from pydantic import BaseModel, PrivateAttr
from .alias_match import describe_alias
from ._markdown import consume_leading_lines, format_text, is_normalized, not_in_mdformat_message, parse, snippet

#: Class names of the generic, directly-reusable `models/md` leaf/section
#: types -- used by `_field_label` to decide whether a nested field's own
#: *type* carries enough independent domain identity to serve as a
#: document-relative path segment (REQ-001) on its own (a subclass of one
#: of these, e.g. `UpdateEntry(MarkdownSection3)`), or whether the type is
#: one of these generic classes used directly (e.g. a bare
#: `content: MarkdownParagraph` field), in which case the field's own
#: attribute name is the only thing that actually identifies it.
_GENERIC_LEAF_TYPE_NAMES = frozenset(
    {
        "MarkdownStr",
        "MarkdownSection",
        "MarkdownSection1",
        "MarkdownSection2",
        "MarkdownSection3",
        "MarkdownSection4",
        "MarkdownSection5",
        "MarkdownSection6",
        "MarkdownSection1WithComment",
        "MarkdownSection2WithComment",
        "MarkdownSection3WithComment",
        "MarkdownSection4WithComment",
        "MarkdownSection5WithComment",
        "MarkdownSection6WithComment",
        "MarkdownParagraph",
        "MarkdownListItem",
        "MarkdownListItemWithNotes",
        "MarkdownComment",
        "MarkdownCodeBlock",
        "MarkdownBlockQuote",
    }
)


def _field_label(name: str, type_: type) -> str:
    """Return the document-relative path label (REQ-001) for a nested field.

    `type_.__name__` when `type_` carries its own independent domain
    identity (any subclass not itself one of the generic engine types in
    `_GENERIC_LEAF_TYPE_NAMES`, e.g. `UpdateEntry`), since that identity is
    exactly what a reader sees in the document (a heading's text, an
    aliased list item). `name` (the field's own attribute name, e.g.
    `"content"`) when `type_` is one of those generic types used directly
    -- its class name alone (e.g. `"MarkdownParagraph"`) says nothing about
    *which* field failed, since the same generic type is reused verbatim
    across many unrelated fields throughout the codebase.

    Args:
        name: the field's attribute name.
        type_: the field's declared `MarkdownStr` (item) type.

    Returns:
        `type_.__name__` or `name`, per the rule above.
    """
    if type_.__name__ in _GENERIC_LEAF_TYPE_NAMES:
        result = name
    else:
        result = type_.__name__
    return result


def _child_path(path: str, label: str) -> str:
    """Append `label` to `path`, or return `label` alone if `path` is empty (the root case).

    Args:
        path: the containing class's own document-relative path (possibly
            `""` at the very root, before any segment has been chosen).
        label: the next path segment (see `_field_label`).

    Returns:
        `f"{path} > {label}"`, or just `label` when `path` is empty.
    """
    result = f"{path} > {label}" if path else label
    return result


def _is_heading_type(type_: type) -> bool:
    """Return whether `type_` is a heading-bearing (`MarkdownSection`-family) type.

    Duck-typed against the `@markdown` decorator's own metadata
    (`type_.__name__` is deliberately not checked via `issubclass`, since
    `markdown_section.py` imports this module and importing the reverse way
    here would be circular) -- `"heading_open"` is the `@markdown(type=...)`
    value every `MarkdownSection` subclass carries.

    Args:
        type_: a `MarkdownStr` subclass.

    Returns:
        `True` iff `type_`'s own `@markdown` metadata declares
        `type="heading_open"`.
    """
    metadata = getattr(type_, "_metadata", {})
    result = metadata.get("type") == "heading_open"
    return result


def _no_match_message(path: str, offset: int, type_: type, text: str, *, is_list: bool) -> str:
    """Build the "expected ..., found no match" message (REQ-001/REQ-002/REQ-003).

    Args:
        path: the document-relative path (REQ-001) of the missing field
            itself (already including the field's own label).
        offset: the 0-based line at which `text` (the not-yet-consumed
            remainder) starts, relative to the root document's own
            `mdformat`-normalized body (REQ-002) -- `0` at the very root.
            For an empty `text` (every line already consumed), `offset + 1`
            is the line after the last consumed line, which can be one past
            the end of the body (REQ-003).
        type_: the field's (or, for a list field, the item's) declared
            `MarkdownStr` type.
        text: the not-yet-consumed remainder of the parent's text, in which
            no match for `type_` could be found.
        is_list: whether this is a `list[type_]` field (mandatory list with
            zero matched items) rather than a scalar field.

    Returns:
        A message naming the path, the expected type (plus, for a
        heading-bearing type, the expected heading text/pattern -- REQ-003),
        a snippet of the unmatched remainder, and a 1-based line reference
        (REQ-002).
    """
    expected = f"list[{type_.__name__}]" if is_list else type_.__name__
    heading_hint = f" ({describe_alias(type_)})" if _is_heading_type(type_) else ""
    line_count = len(text.splitlines())
    return (
        f"{path}: expected {expected}{heading_hint}, found no match; remaining text starts at line "
        f"{offset + 1} of the normalized body ({line_count} line(s)) and begins with:\n{snippet(text)}"
    )


#: Matches a line starting with a bullet-list marker (`-`, `*`, `+`) followed by whitespace -- the
#: known trigger (feat-7 Task 0.29/GitHub issue #27) for "text left over": a paragraph continuation
#: line the author meant to keep flowing instead starts a brand-new CommonMark list, which the
#: engine has no declared field left to consume.
_LIST_MARKER_HINT_RE = re.compile(r"^[-*+]\s")


def _leftover_text_message(path: str, offset: int, remaining_text: str) -> str:
    """Build the "text left over after processing all fields" message (REQ-001/REQ-002/REQ-003).

    Args:
        path: the document-relative path (REQ-001) of the class whose
            declared fields failed to consume all of its own text.
        offset: the 0-based line at which `remaining_text` starts, relative
            to the root document's own `mdformat`-normalized body
            (REQ-002) -- `0` at the root.
        remaining_text: the non-empty leftover text.

    Returns:
        A message naming the path, a 1-based line reference and snippet of
        the leftover text, and, when the leftover text's first line starts
        with a bullet-list marker (the known trigger, REQ-007), a hint that
        such a line begins a new CommonMark list (REQ-003).
    """
    first_line = remaining_text.splitlines()[0] if remaining_text else ""
    hint = ""
    if _LIST_MARKER_HINT_RE.match(first_line):
        hint = (
            " likely cause: a line starting with '-', '*', or '+' begins a new CommonMark list, which "
            "the declared fields have nothing left to consume; if this was meant to continue the "
            "previous paragraph, remove the marker or indent the line so it belongs to the preceding "
            "block instead."
        )
    return (
        f"{path}: text left over after processing all fields, starting at line {offset + 1} of the "
        f"normalized body:\n{snippet(remaining_text)}{hint}"
    )


class MarkdownStr(BaseModel):
    """Markdown text parsed into token stream."""

    _value: str = ""
    _path: str = PrivateAttr(default="")
    _line: int = PrivateAttr(default=0)

    @classmethod
    def get_extent(cls, text: str) -> int:
        """Return the extent of the markdown token stream parsed from `text`, as a line count.

        The result is a count, not a 0-based line index, matching Python's own
        slicing/`len()`/`range()` convention: `text.splitlines()[:get_extent(text)]`
        yields exactly the lines covered by the extent. This also keeps `0`
        unambiguous as "no extent" -- a single-line extent returns `1`, never
        colliding with the no-extent sentinel the way a 0-based last-line-index
        would.

        NOTE that `text` must already be formatted with `mdformat`.

        Args:
            text: Markdown source, pre-formatted with `mdformat`.

        Returns:
            0: no extend found.
            int > 0: the number of lines, from the start of `text`, covered by
                the extent. Equivalent to the highest `token.map[1]` across all
                tokens with a 2-element `.map` (`token.map[1]` is already the
                exclusive-end line bound, so it doubles as a line count since
                every extent starts at line 0).
        """

        assert isinstance(text, str), type(text)
        assert is_normalized(text), not_in_mdformat_message(text)

        tokens = parse(text)

        result: int = 0
        for tok in tokens:
            m = tok.map
            if not m or len(m) != 2:
                continue
            result = max(result, m[1])

        return result

    @classmethod
    def _unwrap_optional(cls, annotation: Any) -> tuple[Any, bool]:
        """Return `(inner_type, is_optional)` for a field's raw annotation.

        Recognizes `Optional[X]` and PEP 604 `X | None` -- both of which are
        `typing.Union[X, None]` under the hood -- with exactly one non-`None`
        member, and unwraps them to `(X, True)`. Any other annotation
        (including plain `X`, or a `Union` with more than one non-`None`
        member) is returned unchanged as `(annotation, False)`.

        Args:
            annotation: a field's raw `model_fields[...].annotation`.

        Returns:
            `(inner_type, is_optional)`.
        """
        origin = typing.get_origin(annotation)
        if origin is typing.Union or origin is types.UnionType:
            args = typing.get_args(annotation)
            non_none = [a for a in args if a is not type(None)]
            if len(non_none) == 1 and type(None) in args:
                return non_none[0], True

        return annotation, False

    @classmethod
    def _unwrap_list(cls, annotation: Any) -> tuple[Any, bool]:
        """Return `(item_type, is_list)` for a field's (already `Optional`-unwrapped) annotation.

        Recognizes plain `list[X]` (`typing.get_origin(annotation) is list`)
        with exactly one type argument, and unwraps it to `(X, True)`. Any
        other annotation (including a bare `X`, or `tuple[X, ...]`/
        `Sequence[X]`, deliberately not supported) is returned unchanged as
        `(annotation, False)`.

        Callers apply this *after* `_unwrap_optional`, so `list[X] | None`
        first unwraps to `(list[X], True)` via `_unwrap_optional`, then to
        `(X, True)` here -- i.e. "optional" and "list" are independent axes,
        checked one after the other.

        Args:
            annotation: a field's annotation, already passed through
                `_unwrap_optional`.

        Returns:
            `(item_type, is_list)`.
        """
        origin = typing.get_origin(annotation)
        if origin is list:
            args = typing.get_args(annotation)
            if len(args) == 1:
                return args[0], True

        return annotation, False

    @classmethod
    def process_field(
        cls,
        name: str,
        type_: type[MarkdownStr],
        text: str,
        *,
        optional: bool = False,
        _path: str = "",
        _offset: int = 0,
    ) -> tuple[int, MarkdownStr | None]:
        """Resolve one nested field's extent and parsed instance from `text`.

        Args:
            name: the field's attribute name (used to build the document-
                relative path -- see `_field_label` -- and, on failure, the
                error message).
            type_: the field's declared `MarkdownStr` subclass.
            text: the not-yet-consumed remainder of the parent's markdown text;
                the field is assumed to start at the very first line of `text`.
            optional: whether the field is declared `Optional[type_]`/
                `type_ | None`. When `True` and `type_.get_extent(text)` finds
                no extent, this is not an error: the field is simply absent
                from `text` (e.g. an optional section whose heading doesn't
                appear next), and `(0, None)` is returned so the caller can
                move on to the next field without consuming any of `text`.
            _path: the calling container's own document-relative path
                (REQ-001), e.g. `"Task > RecentUpdates"` -- `""` at the root.
                Threaded down into `type_.from_text` (with this field's own
                label appended) so nested errors keep naming their real
                location instead of a bare class name.
            _offset: the 0-based line at which `text` starts, relative to the
                root document's own `mdformat`-normalized body (REQ-002) --
                `0` at the root.

        Returns:
            A `(extent, instance)` pair: `extent` is the number of leading
            lines of `text` this field consumes (see `MarkdownStr.get_extent`),
            and `instance` is the field's value, parsed via
            `type_.from_text` on exactly those `extent` leading lines -- or
            `(0, None)` for an absent optional field (see `optional` above).

        Raises:
            AssertionError: `optional` is `False` and `type_.get_extent(text)`
                finds no extent -- see `_no_match_message`.
        """
        assert isinstance(name, str), type(name)
        assert isinstance(type_, type) and issubclass(type_, MarkdownStr), type_
        assert isinstance(text, str), type(text)

        extent = type_.get_extent(text)
        if optional and extent == 0:
            result: tuple[int, MarkdownStr | None] = (0, None)
            return result

        label = _field_label(name, type_)
        field_path = _child_path(_path, label)

        assert extent > 0, _no_match_message(field_path, _offset, type_, text, is_list=False)

        lines = text.splitlines()
        field_text = format_text("\n".join(lines[:extent]))
        instance = type_.from_text(field_text, _path=field_path, _offset=_offset)

        result = (extent, instance)

        return result

    @classmethod
    def process_list_field(
        cls,
        name: str,
        item_type: type[MarkdownStr],
        text: str,
        *,
        optional: bool = False,
        _path: str = "",
        _offset: int = 0,
    ) -> tuple[str, list[MarkdownStr] | None]:
        """Resolve one repeated `list[MarkdownStr]` field's parsed items and new remainder from `text`.

        Repeats `process_field`'s single-item extent/slice/parse step against
        a local `remaining_text`, once per matched item, re-normalizing it
        with `consume_leading_lines` after every item consumed -- same
        reasoning as `from_text`'s own `remaining_text` handling: a raw
        substring of an already-`mdformat`-compliant document is not itself
        guaranteed `mdformat`-compliant (e.g. it can start with a blank line
        separating two items, which `mdformat` would strip). The loop stops
        as soon as `item_type.get_extent` finds no further extent.

        Unlike `process_field`, this does **not** return a single combined
        line-count `extent` for the caller to slice `text` with. Doing so
        would silently miscount: every intermediate re-normalization
        (`consume_leading_lines`) can drop lines (e.g. a blank line separating two
        items) that never show up in any individual item's own `get_extent`
        result, so a caller-side `text.splitlines()[extent:]` computed from a
        *summed* extent would not line up with `text`'s original line
        numbering (exactly the class of bug `from_text` itself already moved
        away from a line-index `cursor` to avoid). Returning the
        already-fully-reduced `remaining_text` string sidesteps this by
        construction, the same way `from_text` tracks its own state.

        The *first* item follows the same `optional` contract as
        `process_field`: no item found there is an absence, which is an
        error for a mandatory `list[X]` field, or `(text, None)` (untouched)
        for an optional `list[X] | None` field. Every *subsequent* item is
        implicitly optional -- no further item found there simply ends the
        list, with no `Optional[X]` needed on `item_type` itself.

        Args:
            name: the field's attribute name (used to build the document-
                relative path -- see `_field_label` -- and, on failure, the
                error message).
            item_type: the field's declared `MarkdownStr` subclass (the `X`
                in `list[X]`/`list[X] | None`).
            text: the not-yet-consumed remainder of the parent's markdown
                text; the first item, if any, is assumed to start at the very
                first line of `text`.
            optional: whether the field is declared `list[X] | None`. When
                `True` and no item at all is found, this is not an error:
                `(text, None)` is returned so the caller can move on to the
                next field without consuming any of `text`.
            _path: the calling container's own document-relative path
                (REQ-001) -- `""` at the root. Every matched item's own path
                is `_child_path(_path, _field_label(name, item_type))` (the
                item's own type identity when it has one, else `name`),
                threaded into each item's `from_text` call.
            _offset: the 0-based line at which `text` starts, relative to
                the root document's own `mdformat`-normalized body
                (REQ-002) -- `0` at the root. Each matched item's own
                `_offset` is tracked by measuring the actual line-count
                delta of `remaining_text` before/after that item is
                consumed (`consume_leading_lines`, not a summed
                `get_extent`), so per-item blank-line elision from
                re-normalization (see this docstring's own discussion
                above) never desynchronizes the running offset.

        Returns:
            A `(remaining_text, items)` pair: `remaining_text` is `text` with
            every matched item (and any separating blank lines) removed and
            re-normalized via `consume_leading_lines`, ready to be handed directly
            to the next declared field -- and `items` is the non-empty list
            of parsed instances, or `(text, None)` for an absent optional
            field (see `optional` above).

        Raises:
            AssertionError: `optional` is `False` and zero items are matched
                at all -- see `_no_match_message`.
        """
        assert isinstance(name, str), type(name)
        assert isinstance(item_type, type) and issubclass(item_type, MarkdownStr), item_type
        assert isinstance(text, str), type(text)

        label = _field_label(name, item_type)
        item_path = _child_path(_path, label)

        items: list[MarkdownStr] = []
        remaining_text = text
        item_offset = _offset
        while remaining_text:
            extent = item_type.get_extent(remaining_text)
            if extent == 0:
                break

            lines = remaining_text.splitlines()
            item_text = format_text("\n".join(lines[:extent]))
            items.append(item_type.from_text(item_text, _path=item_path, _offset=item_offset))

            remaining_text, consumed = consume_leading_lines(remaining_text, extent)
            item_offset += consumed

        if not items:
            if optional:
                result: tuple[str, list[MarkdownStr] | None] = (text, None)
                return result
            assert False, _no_match_message(item_path, _offset, item_type, text, is_list=True)

        result = (remaining_text, items)

        return result

    @classmethod
    def from_text(cls, text: str, *, _path: str = "", _offset: int = 0) -> MarkdownStr:
        """Create an instance from markdown text, splitting `text` among nested fields.

        If `cls` declares no nested `MarkdownStr` fields, `text` is stored verbatim
        in `_value` (leaf case).

        Otherwise `text` is split into one block per declared field, in
        declaration order. Each block's length is determined by calling that
        field's own `get_extent` on the not-yet-consumed remainder of `text` --
        this lets each field type decide its own boundary (e.g.
        `MarkdownSection.get_extent` stops at the next sibling/ancestor
        heading, while the base `MarkdownStr.get_extent` consumes everything
        remaining).

        The not-yet-consumed remainder is tracked as a string (`remaining_text`),
        re-normalized after every field is sliced off (by
        `consume_leading_lines`, which normalizes the rest by line operations
        that reproduce an `mdformat` render, see its docstring), rather than
        as a line-index `cursor` into the original `text`. A raw
        substring of an already-`mdformat`-compliant document is not itself
        guaranteed to be `mdformat`-compliant (e.g. it can start with a blank
        line that `mdformat` would strip), which is exactly what `get_extent`
        requires of its input -- so `remaining_text` is kept compliant by
        construction on every iteration instead of being handed to the next
        field's `get_extent` unnormalized. The step that slices a consumed
        scalar field off `remaining_text` goes through
        `consume_leading_lines`, and the running offset of the next field is
        advanced by the line count that step actually consumed (the
        before/after line-count delta, which includes the blank separator
        line the re-normalization removes), never by the field's own
        `get_extent` (feat-253). A list field's items are sliced off the
        same way inside `process_list_field`, and this method advances the
        offset by the before/after delta of the whole list, which equals the
        sum of those per-item counts. The per-item slice that builds an
        item's own text in `process_list_field` (its first `get_extent`
        lines) does not use the helper and does not move the offset.

        A field declared `Optional[X]`/`X | None` (see `_unwrap_optional`) is
        allowed a `0` extent: `process_field` reports it as `(0, None)`
        instead of raising, that field is left unset (pydantic default, i.e.
        `None`) rather than added to `kwargs`, `remaining_text` is left
        untouched (nothing was consumed), and the loop simply continues to
        the next declared field.

        A field declared `list[X]`/`list[X] | None` (see `_unwrap_list`) is
        handled by `process_list_field` instead of `process_field`: it
        repeatedly matches `X` against the not-yet-consumed remainder, once
        per item, until `X.get_extent` finds no further extent. The `list[X]`
        vs. `list[X] | None` distinction plays exactly the same role as it
        does for a scalar field -- a mandatory `list[X]` requires at least
        one matched item (else `process_list_field` raises), while
        `list[X] | None` allows zero items (the field is left `None`); once
        the first item is found, every subsequent item is implicitly
        optional regardless of which of the two was declared.

        Args:
            text: the markdown text to parse.
            _path: this instance's own document-relative path (REQ-001),
                already including its own label as chosen by the caller
                (`process_field`/`process_list_field`'s `_field_label`) --
                `""` at the very root, in which case `cls.__name__` is used
                instead (e.g. `"Task"` for a top-level `Task.from_text(...)`
                call made directly by a domain parser).
            _offset: the 0-based line at which `text` starts, relative to
                the root document's own `mdformat`-normalized body
                (REQ-002) -- `0` at the root.

        Raises:
            AssertionError: `text` is not `mdformat`-normalized (see
                `not_in_mdformat_message`), `text` contains raw HTML
                (REQ-005, see `parse`), a mandatory field/list field found
                no match (see `_no_match_message`), or the declared fields
                did not consume all of `text` (see `_leftover_text_message`).
        """
        assert isinstance(text, str), f"text: '{type(text)}' != 'str'."
        assert is_normalized(text), not_in_mdformat_message(text)

        own_path = _path or cls.__name__

        field_names = cls._get_field_names()

        if not field_names:
            # Nothing below calls `get_extent` on `text` for a leaf class reached
            # directly (as opposed to via a parent's `process_field`/
            # `process_list_field`, which already tokenizes it first) -- parse
            # here purely to enforce REQ-005's raw-HTML rejection at every entry
            # point, not just ones a composite parent happens to route through.
            parse(text)
            instance = cls()
            instance._value = text
            instance._path = own_path
            instance._line = _offset + 1
            return instance

        kwargs: dict[str, MarkdownStr | list[MarkdownStr]] = {}
        remaining_text = text
        remaining_offset = _offset
        for field_name in field_names:
            raw_field_type = cls.model_fields[field_name].annotation
            field_type, is_optional = cls._unwrap_optional(raw_field_type)
            item_type, is_list = cls._unwrap_list(field_type)

            if is_list:
                # `process_list_field` returns the already-fully-reduced remaining
                # text directly (see its docstring for why a combined line-count
                # extent would be unsafe here), so it is adopted as-is below
                # instead of going through the generic extent-based slicing. The
                # actually-consumed line count (used to advance `remaining_offset`)
                # is measured as a before/after line-count delta instead, for the
                # same reason (a summed `get_extent` would not account for
                # renormalization-elided separator lines). It equals the sum of the
                # per-item `consume_leading_lines` counts inside
                # `process_list_field`, so this branch and every other hand-off
                # (see `consume_leading_lines`) advance the offset the same way.
                assert isinstance(item_type, type) and issubclass(item_type, MarkdownStr), type(item_type)
                new_remaining_text, list_value = cls.process_list_field(
                    field_name,
                    item_type,
                    remaining_text,
                    optional=is_optional,
                    _path=own_path,
                    _offset=remaining_offset,
                )
                if list_value is None:
                    # Optional field with no item found in the remaining text: leave it
                    # unset (pydantic default, e.g. `None`) and don't consume any
                    # of `remaining_text` -- move on to the next field.
                    continue
                kwargs[field_name] = list_value
                consumed = len(remaining_text.splitlines()) - len(new_remaining_text.splitlines())
                remaining_offset += consumed
                remaining_text = new_remaining_text
                continue

            assert isinstance(field_type, type) and issubclass(field_type, MarkdownStr), type(field_type)
            extent, instance_value = cls.process_field(
                field_name, field_type, remaining_text, optional=is_optional, _path=own_path, _offset=remaining_offset
            )
            if instance_value is None:
                # Optional field with no extent in the remaining text: leave it
                # unset (pydantic default, e.g. `None`) and don't consume any
                # of `remaining_text` -- move on to the next field.
                continue
            kwargs[field_name] = instance_value

            # Advance by the actually-consumed line count, not by `extent`
            # (feat-253): the extent of a paragraph or block-quote-like leaf
            # field stops before its trailing blank separator line, which the
            # re-normalization removes, so `extent` alone would lose one line
            # per such field.
            remaining_text, consumed = consume_leading_lines(remaining_text, extent)
            remaining_offset += consumed

        assert remaining_text == "", _leftover_text_message(own_path, remaining_offset, remaining_text)

        instance = cls(**kwargs)  # type: ignore
        instance._value = text
        instance._path = own_path
        instance._line = _offset + 1
        return instance

    def __str__(self) -> str:
        """Return markdown representation."""
        result: list[str] = []

        field_names = self._get_field_names()
        if not field_names:
            return self._value

        for field_name in field_names:
            field = getattr(self, field_name)
            if field is None:
                # Absent optional field (see `_unwrap_optional`/`from_text`): nothing to render.
                continue
            if isinstance(field, list):
                # `list[MarkdownStr]`/`list[MarkdownStr] | None` field (see `_unwrap_list`):
                # render every item in order, same as a scalar field rendered once.
                for item in field:
                    assert isinstance(item, MarkdownStr), type(item)
                    result.append(str(item))
                continue
            assert isinstance(field, MarkdownStr), type(field)
            result.append(str(field))

        formatted = format_text("\n".join(result))
        return formatted

    def __repr__(self) -> str:
        """Return markdown representation."""
        return self.__str__()

    @classmethod
    def _get_field_names(cls) -> list[str]:
        """Enumerate all class attributes that are MarkdownStr subclasses, in order of definition.

        `Optional[X]`/`X | None` fields are included too (unwrapped via
        `_unwrap_optional` before the `issubclass` check) -- they are still
        `MarkdownStr` fields as far as `from_text`/`__str__` distribution is
        concerned, just ones that may end up unset (`None`) after `from_text`.

        `list[X]`/`list[X] | None` fields are included as well: `annotation`
        is unwrapped via `_unwrap_optional` and then `_unwrap_list` (in that
        order) before the `issubclass` check, so both axes -- optional and
        repeated -- are resolved down to the underlying `X` independently of
        each other.
        """
        field_names = []
        for field_name, field_info in cls.model_fields.items():
            # Check if the field type is a MarkdownStr subclass, possibly wrapped
            # in Optional[...] and/or list[...].
            field_type, _is_optional = cls._unwrap_optional(field_info.annotation)
            field_type, _is_list = cls._unwrap_list(field_type)
            try:
                if isinstance(field_type, type) and issubclass(field_type, MarkdownStr):
                    field_names.append(field_name)
            except TypeError:
                # Handle complex types (nested Optional/Union combinations, etc.)
                pass
        return field_names
