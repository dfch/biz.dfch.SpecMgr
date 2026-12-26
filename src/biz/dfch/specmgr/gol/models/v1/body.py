# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Goal (GOL) models: whole-section fields under a single H1.

Built on the generic `models.md` `MarkdownSectionN`/`MarkdownParagraph`/
`MarkdownListItem` engine: each class below models one markdown heading
(`## `/`### `) or list, and `Goal` is the top-level H1 container.

`Goal` mirrors `req/models/v1/body.py::Requirement` with exactly two
deliberate omissions (see the feature README's Scope/Design Notes): no
`Characteristics` section (ISO 25010:2023 quality attributes are a
requirement-level attribute -- a business goal states *what* to achieve,
not *which quality dimension* it loads) and no `Level` section (the
ISO/IEC/IEEE 29148:2018 requirement-specification kind is a
requirement-level attribute -- a business goal states *what* to achieve,
not which specification kind the requirements below it are). Consequently
the only mandatory body fields are `statement` and `Source`; the rest are
optional. Field declaration order on `Goal`/`RelatedArtifacts` enforces
markdown order (statement -> `Description` -> `Priority` -> `Tags` ->
`Source` -> `Related Artifacts` -> `More Information` -> `Notes`, and
within `RelatedArtifacts`: `Requirements` -> `Decisions` -> `Goals` ->
`Risks` -> `Other Artifacts`), since `models.md`'s `MarkdownStr.from_text`
distributes text among declared fields in that same order.
"""

import re

from pydantic import Field, field_validator

from ....models.md import (
    MarkdownSection1,
    MarkdownSection2,
    MarkdownSection2WithComment,
    MarkdownParagraph,
    MarkdownListItemWithNotes,
    MarkdownComment,
    DecisionsBase,
    GoalsBase,
    RequirementsBase,
    RisksBase,
    OtherArtifactsBase,
    RelatedArtifactsBase,
    alias,
    AliasType,
)


class Description(MarkdownSection2):
    """`## Description` -- free-form prose giving context/rationale for the
    goal statement above it. Optional.
    """


_PRIORITY_PATTERN = r"^(0|[1-9][0-9]?)$"  # 0-99, no leading zeros other than "0" itself


class Priority(MarkdownSection2WithComment):
    """`## Priority` -- single-line value giving the goal's relative
    priority (e.g. a numeric rank). Optional. May be preceded by an
    explanatory HTML comment (e.g. describing the numeric range).
    """

    comment: MarkdownComment | None = Field(
        default=None,
        description="Optional explanatory HTML comment (`<!-- ... -->`) preceding `value`, "
        "e.g. describing the numeric range.",
    )
    value: MarkdownParagraph = Field(
        description=(
            "Single-line value giving the goal's relative importance (0 to 99, lower number"
            " is more important, e.g. 50)."
        ),
    )

    @field_validator("value")
    @classmethod
    def _validate_value(cls, value: MarkdownParagraph) -> MarkdownParagraph:
        """Enforce `_PRIORITY_PATTERN` against `value.text`.

        `value` is a `MarkdownParagraph` (a model, not a `str`), so a
        `Field(pattern=...)` string constraint cannot be applied directly --
        pydantic only applies `pattern` to string-typed schemas. This
        validator re-implements the same check against `value.text`, the
        paragraph's own inline text.
        """
        if not re.fullmatch(_PRIORITY_PATTERN, value.text):
            raise ValueError(f"value must match pattern {_PRIORITY_PATTERN!r}, got {value.text!r}")
        return value


class Tags(MarkdownSection2):
    """`## Tags` -- bullet list of free-form labels for grouping/filtering
    goals. Optional.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of free-form labels for grouping/filtering goals; must contain at least one item.",
    )


class Source(MarkdownSection2):
    """`## Source` -- single-line value naming the origin/authority of this
    goal. Mandatory.
    """

    value: MarkdownParagraph = Field(description="Single-line value naming the origin/authority of this goal.")


class Requirements(RequirementsBase):
    """`### Requirements` under Related Artifacts -- cross-references to
    other requirements.

    Subclasses the shared `models.md.RequirementsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `gol` still declares and
    owns its own concrete `Requirements` type.
    """


class Decisions(DecisionsBase):
    """`### Decisions` under Related Artifacts -- cross-references to
    decisions.

    Subclasses the shared `models.md.DecisionsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `gol` still declares and
    owns its own concrete `Decisions` type.
    """


class Goals(GoalsBase):
    """`### Goals` under Related Artifacts -- cross-references to goals.

    Subclasses the shared `models.md.GoalsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `gol` still declares and
    owns its own concrete `Goals` type.
    """


class Risks(RisksBase):
    """`### Risks` under Related Artifacts -- cross-references to risks.

    Subclasses the shared `models.md.RisksBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `gol` still declares and
    owns its own concrete `Risks` type.
    """


class OtherArtifacts(OtherArtifactsBase):
    """`### Other Artifacts` under Related Artifacts -- cross-references to
    artifacts of any type (any tag of the shared reference-tag vocabulary).

    Subclasses the shared `models.md.OtherArtifactsBase`
    (feat-326-related-artifacts) -- the field declaration, format validator
    and duplicate check live there; this class exists so `gol` still
    declares and owns its own concrete `OtherArtifacts` type.
    """


class RelatedArtifacts(RelatedArtifactsBase):
    """`## Related Artifacts` -- container for independent, all-optional
    `### ` cross-reference lists (requirements/decisions/goals/risks/other
    artifacts).
    Optional as a whole; no consistency check is enforced between the
    sub-lists.

    Subclasses the shared `models.md.RelatedArtifactsBase`
    (feat-326-related-artifacts) and re-declares every field with `gol`'s
    own concrete sub-section classes (a heading derives from the runtime
    class name).
    """

    requirements: Requirements | None = Field(default=None, description="`### Requirements` sub-section. Optional.")
    decisions: Decisions | None = Field(default=None, description="`### Decisions` sub-section. Optional.")
    goals: Goals | None = Field(default=None, description="`### Goals` sub-section. Optional.")
    risks: Risks | None = Field(default=None, description="`### Risks` sub-section. Optional.")
    other_artifacts: OtherArtifacts | None = Field(
        default=None, description="`### Other Artifacts` sub-section (any reference tag). Optional."
    )


class MoreInformation(MarkdownSection2):
    """`## More Information` -- free-form optional supplementary text, no
    fixed format. Optional.
    """


class Notes(MarkdownSection2):
    """`## Notes` -- free-form optional remarks (e.g. change history). Optional."""


@alias(value=".+", type=AliasType.REGEX)
class Goal(MarkdownSection1):
    """The goal body: a single H1 section with the fields below.

    The H1 heading text is free-form. Mirrors `Requirement` (REQ) minus
    `Characteristics` and minus `Level` -- see the module docstring.

    Parameters
    ----------
    statement:
        The lead paragraph right after the H1. Mandatory.
    description:
        `## Description`. Optional.
    priority:
        `## Priority`. Optional.
    tags:
        `## Tags`. Optional.
    source:
        `## Source`. Mandatory.
    related_artifacts:
        `## Related Artifacts`. Optional.
    more_information:
        `## More Information`. Optional.
    notes:
        `## Notes`. Optional.
    """

    statement: MarkdownParagraph = Field(
        description="The lead paragraph directly under the H1, before any H2 section -- the "
        "goal statement itself. Mandatory."
    )
    description: Description | None = Field(default=None, description="`## Description` section. Optional.")
    priority: Priority | None = Field(default=None, description="`## Priority` section. Optional.")
    tags: Tags | None = Field(default=None, description="`## Tags` section. Optional.")
    source: Source = Field(description="`## Source` section. Mandatory.")
    related_artifacts: RelatedArtifacts | None = Field(
        default=None, description="`## Related Artifacts` section. Optional."
    )
    more_information: MoreInformation | None = Field(
        default=None, description="`## More Information` section. Optional."
    )
    notes: Notes | None = Field(default=None, description="`## Notes` section. Optional.")
