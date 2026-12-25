# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared base classes for whole-section fields that recur, byte-identically, across domains.

Extracted during feat-29-dec-source-roles (GitHub issue #29) when `dec` needed
the same `## Source` shape `req` already had, and the same RASCI
(`## Roles and Responsibilities`) shape `sop` already had. Rather than a third
(or, for RASCI, a second) independent copy of these field/validator
definitions, each domain now declares its own thin concrete subclass of the
base classes below, keeping domain-first ownership (every domain still
declares and imports its own class in its own package -- see
`.specmgr/feat/feat-29-dec-source-roles/README.md`'s "Decisions Made" log for
the full rationale) while sharing the actual field declarations.

`@alias` and inheritance: `@alias(...)` sets `cls._alias_metadata` as a plain
Python class attribute at decoration time; `match_alias()`
(`alias_match.py`) reads it via `getattr(cls, "_alias_metadata", None)`,
which follows normal MRO-based attribute lookup. A subclass that never
redeclares `_alias_metadata` therefore inherits it from whichever ancestor
declared it (verified empirically during feat-29's planning). Consequently
`RolesAndResponsibilitiesBase` below carries the one `@alias` override this
family needs (its class name would otherwise derive a wrong default heading,
"Roles And Responsibilities" with a capital "And"); every domain's own
`RolesAndResponsibilities` subclass inherits that override automatically and
must not redeclare it. `SourceBase`/`AccountableBase`/`ResponsibleBase`/
`SupportBase`/`ConsultedBase`/`InformedBase` need no `@alias` at all, since
their default `SPACE_SEPARATED`-derived heading text (computed from the
*actual* runtime class's own `__name__` at match time, not at decoration
time) already equals the desired heading text once a domain's own
single-word-named concrete subclass (`Source`, `Accountable`, ...) is used
as the actual field type -- see the field-narrowing note below.

Field-narrowing pattern: `RolesAndResponsibilitiesBase` types its
`accountable`/`responsible`/`support`/`consulted`/`informed` fields to the
*Base leaf classes declared here, but every domain's own concrete
`RolesAndResponsibilities` subclass re-declares those same fields narrowed to
that domain's own concrete `Accountable`/`Responsible`/`Support`/`Consulted`/
`Informed` subclasses (verified with a standalone Pydantic v2 test during
planning: a subclass may narrow an inherited field's type to a subtype, and
Pydantic validates against the narrowed type, not the parent's declared
type). This is what makes `cls.__name__` resolve to the domain's own class
name (e.g. "Accountable", not "AccountableBase") at parse time, which is
required for the default `SPACE_SEPARATED` alias match to succeed.

`RequirementsBase`/`DecisionsBase`/`GoalsBase`/`RisksBase` (added
feat-135-related-artifacts-risks, REQ-010) follow the same thin-subclass
precedent as `SourceBase`, but need no field-narrowing trick at all: since
the enforced cross-reference format per role (`"REQ <uuid>: <title>"`,
`"DEC <uuid>: <title>"`, `"GOL <uuid>: <title>"`, `"RSK <uuid>: <title>"`) is
identical regardless of which domain (`req`/`gol`/`dec`/`sop`) hosts the
sub-section, there is no per-domain item-subtype variance to narrow -- each
base class below is already a complete, ready-to-use `### ` cross-reference
list class. A domain subclass is a bare pass-through
(`class Requirements(RequirementsBase): ...` with a domain-specific
docstring only), and its default `SPACE_SEPARATED` alias (derived from its
own single-word
class name at parse time, same mechanism as `SourceBase`) already matches
its heading with no `@alias` override needed.

`OtherArtifactsBase` and `RelatedArtifactsBase` (added
feat-326-related-artifacts, REQ-005/REQ-006): `OtherArtifactsBase` is the
catch-all `### Other Artifacts` list that accepts every tag of the shared
reference-tag vocabulary (`models.md._reference_tags`), a thin-subclass base
like `RequirementsBase`. `RelatedArtifactsBase` is the `## Related Artifacts`
container of the five sub-sections; it uses the field-narrowing pattern of
`RolesAndResponsibilitiesBase` (each domain re-declares every field with its
own concrete sub-section classes).
"""

from __future__ import annotations

import re

from pydantic import Field, field_validator

from ._cross_reference import build_cross_reference_pattern, validate_cross_reference_items
from ._reference_tags import build_reference_item_pattern, reference_tag_list
from .alias import alias
from .alias_type import AliasType
from .markdown_list_item import MarkdownListItem, MarkdownListItemWithNotes
from .markdown_paragraph import MarkdownParagraph
from .markdown_section2 import MarkdownSection2
from .markdown_section3 import MarkdownSection3


class SourceBase(MarkdownSection2):
    """`## Source` -- single-line value naming the origin/authority of this document. Mandatory.

    Shared base for every domain's own `Source` (currently `req`, `dec`).
    Domain subclasses are thin pass-throughs (`class Source(SourceBase): ...`)
    with a domain-specific docstring only -- the default `SPACE_SEPARATED`
    alias already matches `"## Source"` for a subclass named `Source`, so no
    `@alias` override is needed here or in any subclass.

    Parameters
    ----------
    value:
        Single-line value naming the origin/authority of this document. Mandatory.
    """

    # Intentionally domain-neutral ("this document", not "this requirement"/"this decision"):
    # every domain-specific subclass (`req.Source`, `dec.Source`, ...) inherits this exact
    # `Field(description=...)` verbatim into its own generated JSON Schema, so wording specific
    # to one domain here would be misleading for every other domain that reuses this base
    # (feat-29-dec-source-roles, REQ-016). Domain-specific wording belongs on the concrete
    # subclass's own class-level docstring instead (see `req.Source`/`dec.Source`), not here.
    value: MarkdownParagraph = Field(description="Single-line value naming the origin/authority of this document.")


class AccountableBase(MarkdownSection3):
    """`### Accountable` under `## Roles and Responsibilities` -- the single owner
    ultimately answerable for this document. Mandatory once the container is present.

    A single mandatory paragraph (never a bullet list): exactly one owner,
    structurally discouraging multiple owners. See the general
    `specmgr://rasci` resource for RASCI role definitions. Shared base for
    every domain's own `Accountable` (currently `sop`, `dec`).

    Parameters
    ----------
    value:
        The single paragraph naming the accountable party. Mandatory; never a bullet list.
    """

    value: MarkdownParagraph = Field(
        description="The single paragraph naming the accountable party. Mandatory; never a bullet list."
    )


class ResponsibleBase(MarkdownSection3):
    """`### Responsible` under `## Roles and Responsibilities` -- those who do
    the work this document describes. Mandatory once the container is present.

    A mandatory bullet list (>=1 entry). See the general `specmgr://rasci`
    resource for RASCI role definitions. Shared base for every domain's own
    `Responsible` (currently `sop`, `dec`).

    Parameters
    ----------
    items:
        Bullet list naming the responsible parties; must contain at least one item.
    """

    items: list[MarkdownListItem] = Field(
        min_length=1,
        description="Bullet list naming the responsible parties; must contain at least one item.",
    )


class SupportBase(MarkdownSection3):
    """`### Support` under `## Roles and Responsibilities` -- those who
    provide resources or assistance to the responsible parties. Optional.

    An optional bullet list that MAY be present with zero list items (an
    intentional "considered, currently empty" placeholder distinct from
    omitting the heading entirely). See the general `specmgr://rasci`
    resource for RASCI role definitions. Shared base for every domain's own
    `Support` (currently `sop`, `dec`).

    Parameters
    ----------
    items:
        Bullet list naming the support parties, or ``None`` when the heading
        is present with no items. Optional as a whole.
    """

    items: list[MarkdownListItem] | None = Field(
        default=None,
        description="Bullet list naming the support parties, or ``None`` when the heading is present "
        "with no items. Optional; the heading MAY appear with zero items.",
    )


class ConsultedBase(MarkdownSection3):
    """`### Consulted` under `## Roles and Responsibilities` -- those whose
    opinions are sought before or during the work. Optional.

    An optional bullet list that MAY be present with zero list items (an
    intentional "considered, currently empty" placeholder distinct from
    omitting the heading entirely). See the general `specmgr://rasci`
    resource for RASCI role definitions. Shared base for every domain's own
    `Consulted` (currently `sop`, `dec`).

    Parameters
    ----------
    items:
        Bullet list naming the consulted parties, or ``None`` when the heading
        is present with no items. Optional as a whole.
    """

    items: list[MarkdownListItem] | None = Field(
        default=None,
        description="Bullet list naming the consulted parties, or ``None`` when the heading is present "
        "with no items. Optional; the heading MAY appear with zero items.",
    )


class InformedBase(MarkdownSection3):
    """`### Informed` under `## Roles and Responsibilities` -- those who are
    kept up to date on progress or outcomes. Optional.

    An optional bullet list that MAY be present with zero list items (an
    intentional "considered, currently empty" placeholder distinct from
    omitting the heading entirely). See the general `specmgr://rasci`
    resource for RASCI role definitions. Shared base for every domain's own
    `Informed` (currently `sop`, `dec`).

    Parameters
    ----------
    items:
        Bullet list naming the informed parties, or ``None`` when the heading
        is present with no items. Optional as a whole.
    """

    items: list[MarkdownListItem] | None = Field(
        default=None,
        description="Bullet list naming the informed parties, or ``None`` when the heading is present "
        "with no items. Optional; the heading MAY appear with zero items.",
    )


@alias(value="Roles and Responsibilities", type=AliasType.LITERAL)
class RolesAndResponsibilitiesBase(MarkdownSection2):
    """`## Roles and Responsibilities` -- the RASCI responsibility assignment
    for this document. `### Accountable` and `### Responsible` are both
    mandatory (strict-RACI "always has an owner and a doer") once this
    container itself is present, while `### Support`/`### Consulted`/
    `### Informed` stay independently optional and MAY each be present with
    zero list items. See the general `specmgr://rasci` resource for RASCI
    role definitions.

    Shared base for every domain's own `RolesAndResponsibilities` (currently
    `sop`, `dec`). Carries the one `@alias` override this family needs
    (see this module's own docstring) -- domain subclasses inherit it
    automatically and must not redeclare `@alias` themselves. Whether the
    container itself is optional (`sop`) or mandatory (`dec`) on the parent
    document is decided by each domain's own top-level body field
    declaration, not by this shared class.

    Every domain's own concrete subclass re-declares the five fields below,
    narrowed to that domain's own concrete `Accountable`/`Responsible`/
    `Support`/`Consulted`/`Informed` subclasses (see this module's own
    docstring for why the narrowing is required, not just cosmetic).

    Parameters
    ----------
    accountable:
        `### Accountable` sub-section (single paragraph). Mandatory once this container is present.
    responsible:
        `### Responsible` sub-section (bullet list, >=1 item). Mandatory once
        this container is present.
    support:
        `### Support` sub-section (bullet list, MAY be empty). Optional.
    consulted:
        `### Consulted` sub-section (bullet list, MAY be empty). Optional.
    informed:
        `### Informed` sub-section (bullet list, MAY be empty). Optional.
    """

    accountable: AccountableBase = Field(
        description="`### Accountable` sub-section (single paragraph). Mandatory once this container is present."
    )
    responsible: ResponsibleBase = Field(
        description="`### Responsible` sub-section (bullet list, >=1 item). Mandatory once this container is present."
    )
    support: SupportBase | None = Field(default=None, description="`### Support` sub-section. Optional; MAY be empty.")
    consulted: ConsultedBase | None = Field(
        default=None, description="`### Consulted` sub-section. Optional; MAY be empty."
    )
    informed: InformedBase | None = Field(
        default=None, description="`### Informed` sub-section. Optional; MAY be empty."
    )


_REQUIREMENTS_PATTERN = build_cross_reference_pattern("REQ")


class RequirementsBase(MarkdownSection3):
    """`### Requirements` under `## Related Artifacts` -- cross-reference
    list to other requirements. Optional as a whole; at least one item when
    present.

    Shared base for every domain's own `Requirements` (currently `req`,
    `gol`, `dec`, `sop`). Domain subclasses are thin pass-throughs
    (`class Requirements(RequirementsBase): ...`) with a domain-specific
    docstring only -- the default `SPACE_SEPARATED` alias already matches
    `"### Requirements"` for a subclass named `Requirements`, so no `@alias`
    override is needed here or in any subclass.

    Parameters
    ----------
    items:
        Bullet list of `REQ <uuid>: <title>` cross-references, each
        optionally followed by an indented notes paragraph. Must contain at
        least one item.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of `REQ <uuid>: <title>` cross-references, each optionally followed by an "
        "indented notes paragraph; must contain at least one item.",
    )

    @field_validator("items")
    @classmethod
    def _validate_items(cls, items: list[MarkdownListItemWithNotes]) -> list[MarkdownListItemWithNotes]:
        return validate_cross_reference_items(items, _REQUIREMENTS_PATTERN)


_DECISIONS_PATTERN = build_cross_reference_pattern("DEC")


class DecisionsBase(MarkdownSection3):
    """`### Decisions` under `## Related Artifacts` -- cross-reference list
    to decisions. Optional as a whole; at least one item when present.

    `DEC`-only.

    Shared base for every domain's own `Decisions` (currently `req`, `gol`,
    `dec`, `sop`). Domain subclasses are thin pass-throughs
    (`class Decisions(DecisionsBase): ...`) with a domain-specific docstring
    only -- the default `SPACE_SEPARATED` alias already matches
    `"### Decisions"` for a subclass named `Decisions`, so no `@alias`
    override is needed here or in any subclass.

    Parameters
    ----------
    items:
        Bullet list of `DEC <uuid>: <title>` cross-references, each
        optionally followed by an indented notes paragraph. Must contain at
        least one item.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of `DEC <uuid>: <title>` cross-references, each optionally followed by an "
        "indented notes paragraph; must contain at least one item.",
    )

    @field_validator("items")
    @classmethod
    def _validate_items(cls, items: list[MarkdownListItemWithNotes]) -> list[MarkdownListItemWithNotes]:
        return validate_cross_reference_items(items, _DECISIONS_PATTERN)


_GOALS_PATTERN = build_cross_reference_pattern("GOL")


class GoalsBase(MarkdownSection3):
    """`### Goals` under `## Related Artifacts` -- cross-reference list to
    goals. Optional as a whole; at least one item when present.

    Shared base for every domain's own `Goals` (currently `req`, `gol`,
    `dec`, `sop`). Domain subclasses are thin pass-throughs
    (`class Goals(GoalsBase): ...`) with a domain-specific docstring only --
    the default `SPACE_SEPARATED` alias already matches `"### Goals"` for a
    subclass named `Goals`, so no `@alias` override is needed here or in
    any subclass.

    Parameters
    ----------
    items:
        Bullet list of `GOL <uuid>: <title>` cross-references, each
        optionally followed by an indented notes paragraph. Must contain at
        least one item.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of `GOL <uuid>: <title>` cross-references, each optionally followed by an "
        "indented notes paragraph; must contain at least one item.",
    )

    @field_validator("items")
    @classmethod
    def _validate_items(cls, items: list[MarkdownListItemWithNotes]) -> list[MarkdownListItemWithNotes]:
        return validate_cross_reference_items(items, _GOALS_PATTERN)


_RISKS_PATTERN = build_cross_reference_pattern("RSK")


class RisksBase(MarkdownSection3):
    """`### Risks` under `## Related Artifacts` -- cross-reference list to
    risks. Optional as a whole; at least one item when present.

    Shared base for every domain's own `Risks` (currently `req`, `gol`,
    `dec`, `sop`). Domain subclasses are thin pass-throughs
    (`class Risks(RisksBase): ...`) with a domain-specific docstring only --
    the default `SPACE_SEPARATED` alias already matches `"### Risks"` for a
    subclass named `Risks`, so no `@alias` override is needed here or in
    any subclass.

    Parameters
    ----------
    items:
        Bullet list of `RSK <uuid>: <title>` cross-references, each
        optionally followed by an indented notes paragraph. Must contain at
        least one item.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of `RSK <uuid>: <title>` cross-references, each optionally followed by an "
        "indented notes paragraph; must contain at least one item.",
    )

    @field_validator("items")
    @classmethod
    def _validate_items(cls, items: list[MarkdownListItemWithNotes]) -> list[MarkdownListItemWithNotes]:
        return validate_cross_reference_items(items, _RISKS_PATTERN)


#: The full-line pattern of an `### Other Artifacts` item: any tag of the shared reference-tag vocabulary
#: with its id shape (derived from the vocabulary, REQ-001/REQ-006).
_OTHER_ARTIFACTS_PATTERN = build_reference_item_pattern()

#: How many characters of a rejected item's text the `### Other Artifacts` error quotes (REQ-006: the
#: whole item does not fit the 300-character `ValidateResult` cap next to the wrapping and the tag list).
OTHER_ARTIFACTS_ITEM_PREFIX_CHARS = 40

#: The longest the quoted (``repr``) prefix in an `### Other Artifacts` error label may be: the 40 characters plus
#: the two quotes. Escaping makes ``repr`` longer than the text (a backslash becomes 2 characters, a non-printable
#: character up to 10, e.g. ``\U000e0001``), so the quoted text is cut to this fixed length and the ellipsis appended,
#: which bounds the label whatever the text holds (feat-326 Phase 190, G2; comment corrected in Phase 200, S1).
OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS = OTHER_ARTIFACTS_ITEM_PREFIX_CHARS + 2

#: The position of the first item: positions in an `### Other Artifacts` error are 1-based.
_FIRST_ITEM_POSITION = 1

#: Appended to the quoted item prefix when the item text is longer than the prefix.
_ITEM_PREFIX_ELLIPSIS = "..."


def _other_artifacts_item_label(position: int, text: str) -> str:
    """Name an item by its 1-based ``position`` and the first characters of its ``text`` (REQ-006)."""
    assert isinstance(position, int) and position >= _FIRST_ITEM_POSITION, position
    assert isinstance(text, str), type(text)

    prefix = text[:OTHER_ARTIFACTS_ITEM_PREFIX_CHARS]
    quoted = repr(prefix)
    cut = len(text) > OTHER_ARTIFACTS_ITEM_PREFIX_CHARS or len(quoted) > OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS
    quoted = quoted[:OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS]
    ellipsis = _ITEM_PREFIX_ELLIPSIS if cut else ""
    result = f"item {position} {quoted}{ellipsis}"
    return result


class OtherArtifactsBase(MarkdownSection3):
    """`### Other Artifacts` under `## Related Artifacts` -- cross-references
    to artifacts of any type. Optional as a whole; at least one item when
    present (feat-326-related-artifacts, REQ-005/REQ-006).

    The catch-all of `## Related Artifacts`: every tag of the shared
    reference-tag vocabulary (`models.md._reference_tags`) is accepted, the
    tags that have their own sub-section included, so a reference may also
    appear in a typed sub-section. The item rules follow `set`'s `## Items`:
    the tag is uppercase, `FEAT` takes the full `feat-NNN-slug` or the bare
    `feat-NNN`, every other tag a canonical lowercase UUID, and a `(tag, id)`
    pair appears at most once in the list (the id compared as spelled, so a
    bare and a full `FEAT` id of one feature are two pairs). A rejected item
    is named by its 1-based position and its first
    `OTHER_ARTIFACTS_ITEM_PREFIX_CHARS` characters (quoted, the quoted text
    cut to `OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS`), followed by the accepted
    tags (never the regex), so the error fits the 300-character
    `ValidateResult` cap.

    Shared base for every domain's own `OtherArtifacts`. A domain subclass
    is a bare pass-through (`class OtherArtifacts(OtherArtifactsBase): ...`)
    whose default `SPACE_SEPARATED` alias matches `"### Other Artifacts"`.

    Parameters
    ----------
    items:
        Bullet list of `<TAG> <id>: <title>` cross-references with any tag
        of the shared reference-tag vocabulary, each optionally followed by
        an indented notes paragraph. Must contain at least one item.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of `<TAG> <id>: <title>` cross-references with any tag of the shared "
        "reference-tag vocabulary (`FEAT` with a full `feat-NNN-slug` or bare `feat-NNN` id, every other tag "
        "with a UUID), each optionally followed by an indented notes paragraph; must contain at least one item; "
        "a `(tag, id)` pair at most once.",
    )

    @field_validator("items")
    @classmethod
    def _validate_items(cls, items: list[MarkdownListItemWithNotes]) -> list[MarkdownListItemWithNotes]:
        """Enforce the item pattern on every item and reject a duplicate `(tag, id)` pair.

        Raises:
            ValueError: an item does not match, or repeats the pair of an
                earlier item -- channeled by Pydantic into
                `pydantic.ValidationError`.
        """
        first_position: dict[tuple[str, str], int] = {}
        for position, item in enumerate(items, start=_FIRST_ITEM_POSITION):
            match = re.fullmatch(_OTHER_ARTIFACTS_PATTERN, item.text, re.DOTALL)
            if match is None:
                raise ValueError(
                    f"{_other_artifacts_item_label(position, item.text)}: not '<TAG> <id>: <title>'; TAG one of "
                    f"{reference_tag_list()}, FEAT id feat-NNN-slug or feat-NNN, other ids a UUID"
                )
            tag = match.group("uuid_tag") or match.group("feat_tag")
            doc_id = (match.group("uuid_id") or match.group("feat_id")).lower()
            pair = (tag, doc_id)
            if pair in first_position:
                raise ValueError(
                    f"{_other_artifacts_item_label(position, item.text)}: duplicate {tag} {doc_id}, "
                    f"already item {first_position[pair]}"
                )
            first_position[pair] = position
        return items


class RelatedArtifactsBase(MarkdownSection2):
    """`## Related Artifacts` -- container for five independent, all-optional
    `### ` cross-reference lists: `### Requirements`, `### Decisions`,
    `### Goals`, `### Risks` and `### Other Artifacts`, in this order.
    Optional as a whole; no consistency check is enforced between the
    sub-lists (feat-326-related-artifacts, REQ-005).

    Shared base for every domain's own `RelatedArtifacts`. Every domain's
    concrete subclass re-declares all five fields, narrowed to that domain's
    own concrete `Requirements`/`Decisions`/`Goals`/`Risks`/`OtherArtifacts`
    subclasses (the RASCI field-narrowing precedent: a heading derives from
    the runtime class name, so a field typed with a `...Base` class would look
    for a heading such as "Requirements Base"). Pydantic keeps the parent's
    field order for a re-declared field, so a field a domain adds (`sop`'s
    `### Sops`) comes after `### Other Artifacts`.

    Parameters
    ----------
    requirements:
        `### Requirements` sub-section. Optional.
    decisions:
        `### Decisions` sub-section. Optional.
    goals:
        `### Goals` sub-section. Optional.
    risks:
        `### Risks` sub-section. Optional.
    other_artifacts:
        `### Other Artifacts` sub-section (any reference tag). Optional.
    """

    requirements: RequirementsBase | None = Field(default=None, description="`### Requirements` sub-section. Optional.")
    decisions: DecisionsBase | None = Field(default=None, description="`### Decisions` sub-section. Optional.")
    goals: GoalsBase | None = Field(default=None, description="`### Goals` sub-section. Optional.")
    risks: RisksBase | None = Field(default=None, description="`### Risks` sub-section. Optional.")
    other_artifacts: OtherArtifactsBase | None = Field(
        default=None, description="`### Other Artifacts` sub-section (any reference tag). Optional."
    )
