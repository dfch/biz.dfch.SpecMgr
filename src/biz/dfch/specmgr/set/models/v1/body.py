# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Set (SET) body models: a mandatory opaque `## Description` plus a mandatory mixed-tag `## Items` list.

Built on the generic `models.md` `MarkdownSection1`/`MarkdownSection2`/
`MarkdownListItemWithNotes` engine: each class below models one markdown
heading, and `Set` is the top-level H1 container. A `set` document bundles
one or more already-existing specmgr artifacts of any (mixed) type via
forward references only -- the items remain the source of truth, and nothing
in an item ever points back to the set. Since feat-326 (DEC
e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, reversing feat-173 REQ-007) `SET` is a
tag of the shared reference vocabulary, so any document may name a set, and a
set may list another set or itself (no check). See
`.specmgr/feat/feat-173-req-iso29148-level-set/README.md`'s Design Notes
(the 2026-11-01 finalized design) for the full rationale.

Field declaration order on `Set` enforces the markdown order (title ->
Description -> Items), since `models.md`'s `MarkdownStr.from_text`
distributes text among declared fields in that same order:

```
# {H1 title}

## Description                        description: Description (M, opaque)
{any markdown}

## Items                              items: Items (M, flat list, >=1 item)
- <TAG> <uuid-or-feat-id>: <title>
  (optional per-item notes paragraph)
```

There is nothing else: no `## Owner`, no `## Source`, no other section. A
`## Description` that carries a second top-level H2 (any heading other than
`## Items`), or any H2 after `## Items`, is left over after the last
declared field and rejected by the engine's own trailing-completeness error
-- no extra rule or custom error is needed (the TXT precedent keeps the
engine's default messages).

`Description` is a field-less `MarkdownSection2` leaf: the engine's
field-less-section rule (`MarkdownSection.from_text`'s leaf case) retains
the section's complete extent -- heading and body verbatim -- in `_value`,
so *any* markdown (paragraphs, lists, quotes, fenced code, nested H3 to H6)
round-trips without structural interpretation (the SYSRS `SystemPurpose`/
SOP `Purpose` free-form-prose precedent; the TXT opaque-body precedent for
why no field is declared). A fenced `## Items` line inside the description
yields no `heading_open` token, so it stays in the opaque content.

`Items`'s bullets are the shared 15-tag reference vocabulary in any mix
(`models.md._reference_tags.REFERENCE_TAGS`, the patterns derived from it):
the 14 UUID tags carry a canonical 8-4-4-4-12 hex id, `FEAT` carries the full
`feat-NNN-slug` id or the bare `feat-NNN` number (the same shapes the
`general.tools._references` extractor and `assert_feat_id` accept -- derived
from their single source in `models.md`, so the three cannot drift, the
feat-177 precedent). Each bullet is a
`MarkdownListItemWithNotes` (the SYSRS cross-reference-list shape): the
bullet line itself plus an optional per-bullet notes paragraph. Duplicate
`(tag, id)` pairs are rejected by the root's own `model_validator` (the VCR
`AC-NNN`/DEC `Option N` duplicate-number guard precedent).
"""

from __future__ import annotations

import re

from pydantic import Field, field_validator, model_validator

from ....models.md import (
    MarkdownListItemWithNotes,
    MarkdownSection1,
    MarkdownSection2,
    alias,
    AliasType,
)
from ....models.md._cross_reference import UUID_PATTERN
from ....models.md._reference_tags import FEAT_REFERENCE_ID_PATTERN, ReferenceIdShape, reference_tag_alternation

#: Matches a `## Items` bullet item text for the UUID reference tags:
#: `<TAG> <uuid>: <title>` -- every tag of the shared reference-tag vocabulary
#: (`models.md._reference_tags`) whose id is a UUID, in vocabulary order. The
#: alternation is derived from the vocabulary (feat-326 REQ-001), which lives in
#: the models layer so this base-library model can import it without the `mcp`
#: extra. Named groups so the root's
#: duplicate guard can extract the `(tag, id)` pair from a matched item.
#: `re.DOTALL` is required at match time: an item's `.text` keeps the
#: embedded newline of a soft-wrapped bullet line (`mdformat` does not
#: reflow), and `.` would not otherwise match it -- the same confirmed
#: behaviour the shared `validate_cross_reference_items` helper documents
#: (the SYSRS cross-reference-list precedent; such regexes must NOT call
#: `MarkdownListItem.single_line_text`, which is for non-DOTALL shapes).
_ITEMS_UUID_PATTERN = rf"^(?P<tag>{reference_tag_alternation(ReferenceIdShape.UUID)}) (?P<id>{UUID_PATTERN}): .+$"

#: Matches a `## Items` bullet item text for the `FEAT` reference tag:
#: `FEAT <feat-NNN-slug|feat-NNN>: <title>` -- the one tag whose id is not a
#: UUID (the full `feat-NNN-slug` shape or the bare `feat-NNN` number, the
#: vocabulary's shared `FEAT_REFERENCE_ID_PATTERN`, the same shapes the
#: `general.tools._references` extractor and `assert_feat_id` accept, so the
#: three cannot drift -- the feat-177 precedent). Carries the same `tag`/`id`
#: named groups as the UUID pattern so the root's duplicate guard extracts
#: both shapes uniformly.
_ITEMS_FEAT_PATTERN = (
    rf"^(?P<tag>{reference_tag_alternation(ReferenceIdShape.FEAT)}) (?P<id>{FEAT_REFERENCE_ID_PATTERN}): .+$"
)


class Description(MarkdownSection2):
    """`## Description` -- the set's own introductory free markdown. Mandatory, opaque.

    A field-less `MarkdownSection2` leaf: any markdown (paragraphs, lists,
    quotes, fenced code, nested H3 to H6 headings) is accepted verbatim and
    round-trips byte-for-byte -- the parser captures the section's complete
    extent without structural interpretation (the engine's field-less
    leaf-case rule, the SYSRS `SystemPurpose`/SOP `Purpose` free-form-prose
    precedent and the TXT opaque-body precedent).
    """


class Items(MarkdownSection2):
    """`## Items` -- the flat bullet list of bundled artifacts, in any mix of the 15 reference tags.
    Mandatory, at least one item.

    Parameters
    ----------
    items:
        Bullet list of `<TAG> <uuid-or-feat-id>: <title>` cross-references
        from the shared 15-tag reference vocabulary (the 14 UUID tags
        plus `FEAT`), any mix, each optionally followed by an indented notes
        paragraph (the `MarkdownListItemWithNotes` shape SYSRS uses). Must
        contain at least one item.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of `<TAG> <uuid-or-feat-id>: <title>` cross-references from the shared "
        "15-tag reference vocabulary (any mix); must contain at least one item.",
    )

    @field_validator("items")
    @classmethod
    def _validate_items(cls, items: list[MarkdownListItemWithNotes]) -> list[MarkdownListItemWithNotes]:
        """Enforce the `<TAG> <uuid-or-feat-id>: <title>` shape against every item's own bullet text.

        Each item's `.text` (the leading paragraph only -- a notes paragraph
        is a separate field, never part of the checked text) must fullmatch
        either the UUID-tag pattern or the `FEAT` pattern, with `re.DOTALL`
        (a soft-wrapped bullet title keeps its embedded newline, the
        `validate_cross_reference_items` precedent). A malformed bullet
        raises `ValueError`, which Pydantic channels into
        `ValidationError` with the engine's own field path and 1-based line.
        """
        for item in items:
            if not (
                re.fullmatch(_ITEMS_UUID_PATTERN, item.text, re.DOTALL)
                or re.fullmatch(_ITEMS_FEAT_PATTERN, item.text, re.DOTALL)
            ):
                raise ValueError(
                    f"item must match pattern {_ITEMS_UUID_PATTERN!r} or {_ITEMS_FEAT_PATTERN!r}, got {item.text!r}"
                )
        return items


@alias(value=".+", type=AliasType.REGEX)
class Set(MarkdownSection1):
    """The `set` body: a single H1 section with a mandatory opaque `## Description` and a mandatory
    `## Items` list.

    The H1 heading text is free-form. Deliberately a plain
    `MarkdownSection1` (no root comment field): a set document's fixed
    sections start directly under the H1.

    Parameters
    ----------
    description:
        `## Description` (opaque free markdown). Mandatory.
    items:
        `## Items` (>=1 mixed-tag `<TAG> <id>: <title>` bullet, optional
        per-bullet notes). Mandatory; last section.
    """

    description: Description = Field(description="`## Description` section (opaque free markdown). Mandatory.")
    items: Items = Field(description="`## Items` section (>=1 mixed-tag bullet). Mandatory; last.")

    @model_validator(mode="after")
    def _validate_item_pairs_unique(self) -> Set:
        """Reject duplicate `(tag, id)` pairs across `## Items`.

        Two bullets that reference the same artifact -- the same reference
        tag and the same id (the id lowercased; the tag arrives uppercase
        from the bullet pattern) -- are a duplicate and rejected (the VCR
        `AC-NNN`/DEC `Option N` duplicate-number guard precedent). The id
        is compared
        exactly as spelled in the bullet: the bare `feat-NNN` number and
        the full `feat-NNN-slug` id are two different spellings of one
        feature and are therefore two different pairs here (a resolver's
        concern, not the schema's). A duplicate raises `ValueError`, which
        Pydantic channels into `ValidationError`.
        """
        seen: set[tuple[str, str]] = set()
        for item in self.items.items:
            match = re.fullmatch(_ITEMS_UUID_PATTERN, item.text, re.DOTALL) or re.fullmatch(
                _ITEMS_FEAT_PATTERN, item.text, re.DOTALL
            )
            assert match, "the items field validator already enforced both patterns"
            pair = (match.group("tag"), match.group("id").lower())
            if pair in seen:
                raise ValueError(f"item {pair[0]} {pair[1]} is used by more than one `## Items` bullet")
            seen.add(pair)
        return self
