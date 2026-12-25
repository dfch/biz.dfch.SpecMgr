# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Requirement (REQ) models: whole-section fields under a single H1.

Built on the generic `models.md` `MarkdownSectionN`/`MarkdownParagraph`/
`MarkdownListItem` engine: each class below models one markdown heading
(`## `/`### `) or list, and `Requirement` is the top-level H1 container.
"""

import re

from pydantic import Field, field_validator

from ....models.md import (
    MarkdownSection1,
    MarkdownSection2,
    MarkdownSection2WithComment,
    MarkdownParagraph,
    MarkdownListItem,
    MarkdownListItemWithNotes,
    MarkdownComment,
    DecisionsBase,
    GoalsBase,
    RequirementsBase,
    RisksBase,
    OtherArtifactsBase,
    RelatedArtifactsBase,
    SourceBase,
    alias,
    AliasType,
)


class Description(MarkdownSection2):
    """`## Description` -- free-form prose giving context/rationale for the
    requirement statement above it. Mandatory.
    """


class Characteristics(MarkdownSection2):
    """`## Characteristics` -- bullet list of ISO 25010:2023 quality attributes this
    requirement concerns ("Functional Suitability", "Performance", "User Interaction",
    "Compatibility", "Maintainability", "Security", "Reliability", "Safety").
    Mandatory. At least one characteristic.
    """

    items: list[MarkdownListItem] = Field(
        min_length=1,
        max_length=9,
        description="Bullet list of ISO 25010:2023 quality attributes; must contain at least one item.",
    )


_LEVEL_PATTERN = r"^(BRS|StRS|SyRS|SRS)$"


class Level(MarkdownSection2WithComment):
    """`## Level` -- single-line value giving the requirement's
    ISO/IEC/IEEE 29148:2018 requirement specification kind (one of
    `BRS`, `StRS`, `SyRS`, `SRS`, the standard's own §3.2 abbreviations).
    Mandatory. May be preceded by an explanatory HTML comment
    (e.g. naming the allowed kinds).
    """

    comment: MarkdownComment | None = Field(
        default=None,
        description="Optional explanatory HTML comment (`<!-- ... -->`) preceding `value`, "
        "e.g. naming the allowed ISO/IEC/IEEE 29148:2018 requirement specification kinds.",
    )
    value: MarkdownParagraph = Field(
        # feat-189 Phase 135: the Phase 120 (C13) `enum` key on this field's
        # object-typed schema node was removed -- the MCP SDK validates every
        # `structuredContent` payload against the generated output schema,
        # and an object instance can never equal a string `enum` member
        # (round-trip-rerun.md, feat-189). The closed set now lives in the
        # description; `_validate_value` below remains the sole enforcement
        # point.
        description=(
            "Single-line value giving the requirement's ISO/IEC/IEEE 29148:2018 requirement "
            "specification kind. One of `BRS`, `StRS`, `SyRS`, `SRS` (the standard's §3.2 "
            "abbreviations; §5.4 maps the four kinds to the standard's requirement levels, "
            "§9.3-9.6 give their normative content clauses)."
        ),
    )

    @field_validator("value")
    @classmethod
    def _validate_value(cls, value: MarkdownParagraph) -> MarkdownParagraph:
        """Enforce `_LEVEL_PATTERN` against `value.text`.

        `value` is a `MarkdownParagraph` (a model, not a `str`), so a
        `Field(pattern=...)` string constraint cannot be applied directly --
        pydantic only applies `pattern` to string-typed schemas. This
        validator re-implements the same check against `value.text`, the
        paragraph's own inline text.
        """
        if not re.fullmatch(_LEVEL_PATTERN, value.text):
            raise ValueError(f"value must match pattern {_LEVEL_PATTERN!r}, got {value.text!r}")
        return value


_PRIORITY_PATTERN = r"^(0|[1-9][0-9]?)$"  # 0-99, no leading zeros other than "0" itself


class Priority(MarkdownSection2WithComment):
    """`## Priority` -- single-line value giving the requirement's relative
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
            "Single-line value giving the requirement's relative importance (0 to 99, lower number"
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
    requirements. Optional.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of free-form labels for grouping/filtering requirements; "
        "must contain at least one item.",
    )


class Source(SourceBase):
    """`## Source` -- single-line value naming the origin/authority of this
    requirement. Mandatory.

    Subclasses the shared `models.md.SourceBase` (feat-29-dec-source-roles) --
    the field declaration itself lives there; this class exists so `req`
    still declares and owns its own concrete `Source` type. Note: the
    generated JSON Schema's `value` field description comes from
    `SourceBase` and is intentionally domain-neutral ("this document"),
    not the domain-specific "this requirement" wording used above --
    see `SourceBase`'s own comment for the rationale (REQ-016).
    """


class Requirements(RequirementsBase):
    """`### Requirements` under Related Artifacts -- cross-references to
    other requirements.

    Subclasses the shared `models.md.RequirementsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `req` still declares and
    owns its own concrete `Requirements` type.
    """


class Decisions(DecisionsBase):
    """`### Decisions` under Related Artifacts -- cross-references to
    decisions.

    Subclasses the shared `models.md.DecisionsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `req` still declares and
    owns its own concrete `Decisions` type.
    """


class Goals(GoalsBase):
    """`### Goals` under Related Artifacts -- cross-references to goals.

    Subclasses the shared `models.md.GoalsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `req` still declares and
    owns its own concrete `Goals` type.
    """


class Risks(RisksBase):
    """`### Risks` under Related Artifacts -- cross-references to risks.

    Subclasses the shared `models.md.RisksBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `req` still declares and
    owns its own concrete `Risks` type.
    """


class OtherArtifacts(OtherArtifactsBase):
    """`### Other Artifacts` under Related Artifacts -- cross-references to
    artifacts of any type (any tag of the shared reference-tag vocabulary).

    Subclasses the shared `models.md.OtherArtifactsBase`
    (feat-326-related-artifacts) -- the field declaration, format validator
    and duplicate check live there; this class exists so `req` still
    declares and owns its own concrete `OtherArtifacts` type.
    """


class RelatedArtifacts(RelatedArtifactsBase):
    """`## Related Artifacts` -- container for independent, all-optional
    `### ` cross-reference lists (requirements/decisions/goals/risks/other
    artifacts).
    Optional as a whole; no consistency check is enforced between the
    sub-lists.

    Subclasses the shared `models.md.RelatedArtifactsBase`
    (feat-326-related-artifacts) and re-declares every field with `req`'s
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
class Requirement(MarkdownSection1):
    """The requirement body: a single H1 section with the fields below.

    The H1 heading text is free-form.

    Parameters
    ----------
    statement:
        The lead paragraph right after the H1. Mandatory.
    description:
        `## Description`. Optional.
    characteristics:
        `## Characteristics`. Mandatory.
    level:
        `## Level`. Mandatory. The requirement's ISO/IEC/IEEE 29148:2018
        requirement specification kind (one of `BRS`, `StRS`, `SyRS`, `SRS`).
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
        "requirement statement itself. Mandatory."
    )
    description: Description | None = Field(description="`## Description` section. Optional.")
    characteristics: Characteristics = Field(description="`## Characteristics` section. Mandatory.")
    level: Level = Field(description="`## Level` section. Mandatory.")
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
