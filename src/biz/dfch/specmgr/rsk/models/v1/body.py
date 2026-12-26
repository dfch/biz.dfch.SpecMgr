# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Risk (RSK) body models: whole-section fields under a single H1.

Built on the generic `models.md` `MarkdownSection1WithComment`/
`MarkdownSection2` engine, mirroring `req/models/v1/body.py`'s "one class per
heading" shape and `tsk/models/v1/body.py`'s free-form-H1 +
optional-leading-comment pattern. `Risk` is the top-level H1 container:

```
# {H1 title}
<!-- optional leading comment -->        comment: MarkdownComment | None

## Cause                                 cause: Cause
{root condition}
## Trigger                               trigger: Trigger
{what sets the risk event in motion}
## Consequence                           consequence: Consequence
{what happens if the risk event occurs}
## Scope                                 scope: Scope (>=1 item)
- {affected system / component}
## Initial Assessment                    initial_assessment: InitialAssessment
### Probability {1..5}
### Impact {1..5}
## Strategy                              strategy: Strategy (TARA word)
{transfer | accept | reduce | avoid}
## Mitigation                            mitigation: Mitigation
{treatment measures}
## Residual Assessment                   residual_assessment: ResidualAssessment
### Probability {1..5}
### Impact {1..5}
## Owner                                 owner: Owner | None
{responsible person / role}
## Tags                                  tags: Tags | None
- {tag}
## Source                                source: Source
{origin / authority}
## Related Artifacts                     related_artifacts: RelatedArtifacts | None
### Requirements / ### Decisions / ### Goals / ### Risks / ### Other Artifacts
## More Information                      more_information: MoreInformation | None
{free-form}
```

Field declaration order on `Risk` enforces the markdown order (title ->
optional comment (inherited) -> Cause -> Trigger -> Consequence -> Scope ->
Initial Assessment -> Strategy -> Mitigation -> Residual Assessment ->
optional Owner -> optional Tags -> Source (mandatory) -> optional Related
Artifacts (-> Requirements -> Decisions -> Goals -> Risks -> Other Artifacts,
feat-326-related-artifacts) -> optional More Information), since `models.md`'s `MarkdownStr.from_text` distributes text
among declared fields in that same order. `## Source` is mandatory on every
`rsk` document (feat-102-133-rsk-tags-source, GitHub issue #102) -- a risk
must always record where it originated.
"""

from __future__ import annotations

import re

from pydantic import Field, field_validator

from ....models.md import (
    MarkdownListItem,
    MarkdownListItemWithNotes,
    MarkdownParagraph,
    MarkdownSection1WithComment,
    MarkdownSection2,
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
from .assessment import InitialAssessment, ResidualAssessment


class Cause(MarkdownSection2):
    """`## Cause` -- why the risk exists (the root condition). Mandatory, free-form prose."""


class Trigger(MarkdownSection2):
    """`## Trigger` -- what sets the risk event in motion. Mandatory, free-form prose."""


class Consequence(MarkdownSection2):
    """`## Consequence` -- what happens if the risk event occurs. Mandatory, free-form prose."""


class Scope(MarkdownSection2):
    """`## Scope` -- bullet list of affected systems/components. Mandatory, at least one entry."""

    items: list[MarkdownListItem] = Field(
        min_length=1,
        description="Bullet list of affected systems/components; must contain at least one item.",
    )


#: The TARA 4-value closed set (`## Strategy`'s single-line value) --
#: Transfer, Accept, Reduce, Avoid (the TARA framework's risk-response
#: strategies, `.specmgr/feat/feat-15-add-artifact-type-risk/README.md`
#: Design Notes). Only these four words are accepted; anything else (e.g. the
#: TARRA-era words `tolerate`/`assign`/`recover`) is a validation error.
_TARA_PATTERN = r"^(transfer|accept|reduce|avoid)$"


class Strategy(MarkdownSection2):
    """`## Strategy` -- single-line TARA response strategy. Mandatory.

    One of the four TARA words: `transfer`, `accept`, `reduce`, `avoid`.
    """

    value: MarkdownParagraph = Field(
        # feat-189 Phase 135: the Phase 120 (C13) `enum` key on this field's
        # object-typed schema node was removed -- the MCP SDK validates every
        # `structuredContent` payload against the generated output schema,
        # and an object instance can never equal a string `enum` member
        # (round-trip-rerun.md, feat-189). The closed set already lives in
        # the description; `_validate_value` below remains the sole
        # enforcement point.
        description="Single-line TARA response strategy. One of `transfer`, `accept`, `reduce`, `avoid`.",
    )

    @field_validator("value")
    @classmethod
    def _validate_value(cls, value: MarkdownParagraph) -> MarkdownParagraph:
        """Enforce the TARA closed 4-value set against `value.text`.

        `value` is a `MarkdownParagraph` (a model, not a `str`), so a
        `Field(pattern=...)` string constraint cannot be applied directly --
        pydantic only applies `pattern` to string-typed schemas. This
        validator re-implements the same check against `value.text`, the
        paragraph's own inline text (mirroring `req`'s `Level`/`Priority`).
        """
        if not re.fullmatch(_TARA_PATTERN, value.text):
            raise ValueError(f"value must match pattern {_TARA_PATTERN!r}, got {value.text!r}")
        return value


class Mitigation(MarkdownSection2):
    """`## Mitigation` -- the treatment measures bridging the two assessments. Mandatory, free-form prose.

    `"none"` is a valid value when the strategy is `accept` (no measures
    taken).
    """


class Owner(MarkdownSection2):
    """`## Owner` -- single-line value naming the responsible person/role. Optional."""

    value: MarkdownParagraph = Field(description="Single-line value naming the responsible person or role.")


class Tags(MarkdownSection2):
    """`## Tags` -- bullet list of free-form labels for grouping/filtering
    risks. Optional.

    Structurally identical to `req`/`dec`/`gol`'s own `Tags` (issue #133):
    each item is a `MarkdownListItemWithNotes`, so a loose-list continuation
    paragraph under a tag is captured in the item's `notes` instead of being
    silently dropped.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of free-form labels for grouping/filtering risks; must contain at least one item.",
    )


class Source(SourceBase):
    """`## Source` -- single-line value naming the origin/authority of this
    risk (e.g. the QA document, discussion, or report it derives from).
    Mandatory.

    Subclasses the shared `models.md.SourceBase` (feat-29-dec-source-roles) --
    the field declaration itself lives there; this class exists so `rsk`
    still declares and owns its own concrete `Source` type. Note: the
    generated JSON Schema's `value` field description comes from
    `SourceBase` and is intentionally domain-neutral ("this document"),
    not the domain-specific "this risk" wording used above -- see
    `SourceBase`'s own comment for the rationale (REQ-016).
    """


class Requirements(RequirementsBase):
    """`### Requirements` under Related Artifacts -- cross-references to
    requirements.

    Subclasses the shared `models.md.RequirementsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `rsk` declares and owns its
    own concrete `Requirements` type (feat-326-related-artifacts).
    """


class Decisions(DecisionsBase):
    """`### Decisions` under Related Artifacts -- cross-references to
    decisions.

    Subclasses the shared `models.md.DecisionsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `rsk` declares and owns its
    own concrete `Decisions` type (feat-326-related-artifacts).
    """


class Goals(GoalsBase):
    """`### Goals` under Related Artifacts -- cross-references to goals.

    Subclasses the shared `models.md.GoalsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `rsk` declares and owns its
    own concrete `Goals` type (feat-326-related-artifacts).
    """


class Risks(RisksBase):
    """`### Risks` under Related Artifacts -- cross-references to risks.

    Subclasses the shared `models.md.RisksBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `rsk` declares and owns its
    own concrete `Risks` type (feat-326-related-artifacts).
    """


class OtherArtifacts(OtherArtifactsBase):
    """`### Other Artifacts` under Related Artifacts -- cross-references to
    artifacts of any type (any tag of the shared reference-tag vocabulary).

    Subclasses the shared `models.md.OtherArtifactsBase`
    (feat-326-related-artifacts) -- the field declaration, format validator
    and duplicate check live there; this class exists so `rsk` declares and
    owns its own concrete `OtherArtifacts` type.
    """


class RelatedArtifacts(RelatedArtifactsBase):
    """`## Related Artifacts` -- container for independent, all-optional
    `### ` cross-reference lists (requirements/decisions/goals/risks/other
    artifacts).
    Optional as a whole; no consistency check is enforced between the
    sub-lists.

    Subclasses the shared `models.md.RelatedArtifactsBase`
    (feat-326-related-artifacts, REQ-008) and re-declares every field with
    `rsk`'s own concrete sub-section classes (a heading derives from the
    runtime class name).
    """

    requirements: Requirements | None = Field(default=None, description="`### Requirements` sub-section. Optional.")
    decisions: Decisions | None = Field(default=None, description="`### Decisions` sub-section. Optional.")
    goals: Goals | None = Field(default=None, description="`### Goals` sub-section. Optional.")
    risks: Risks | None = Field(default=None, description="`### Risks` sub-section. Optional.")
    other_artifacts: OtherArtifacts | None = Field(
        default=None, description="`### Other Artifacts` sub-section (any reference tag). Optional."
    )


class MoreInformation(MarkdownSection2):
    """`## More Information` -- free-form optional supplementary text, no fixed format. Optional."""


@alias(value=".+", type=AliasType.REGEX)
class Risk(MarkdownSection1WithComment):
    """The `rsk` body: a single H1 section with the fields below.

    The H1 heading text is free-form. `comment` is inherited from
    `MarkdownSection1WithComment` (see its own docstring) -- not redeclared
    here.

    Parameters
    ----------
    comment:
        Optional explanatory HTML comment (`<!-- ... -->`) preceding `cause`.
        Inherited from `MarkdownSection1WithComment`.
    cause:
        `## Cause`. Mandatory.
    trigger:
        `## Trigger`. Mandatory.
    consequence:
        `## Consequence`. Mandatory.
    scope:
        `## Scope`. Mandatory, at least one entry.
    initial_assessment:
        `## Initial Assessment` (5x5, before mitigation). Mandatory.
    strategy:
        `## Strategy` (TARA 4-value closed set). Mandatory.
    mitigation:
        `## Mitigation`. Mandatory.
    residual_assessment:
        `## Residual Assessment` (5x5, after mitigation). Mandatory.
    owner:
        `## Owner`. Optional.
    tags:
        `## Tags`. Optional.
    source:
        `## Source`. Mandatory.
    related_artifacts:
        `## Related Artifacts` (feat-326-related-artifacts). Optional.
    more_information:
        `## More Information`. Optional.
    """

    cause: Cause = Field(description="`## Cause` section. Mandatory.")
    trigger: Trigger = Field(description="`## Trigger` section. Mandatory.")
    consequence: Consequence = Field(description="`## Consequence` section. Mandatory.")
    scope: Scope = Field(description="`## Scope` section (>=1 affected system/component). Mandatory.")
    initial_assessment: InitialAssessment = Field(
        description="`## Initial Assessment` section (5x5, before mitigation). Mandatory."
    )
    strategy: Strategy = Field(description="`## Strategy` section (TARA 4-value closed set). Mandatory.")
    mitigation: Mitigation = Field(description="`## Mitigation` section. Mandatory.")
    residual_assessment: ResidualAssessment = Field(
        description="`## Residual Assessment` section (5x5, after mitigation). Mandatory."
    )
    owner: Owner | None = Field(default=None, description="`## Owner` section. Optional.")
    tags: Tags | None = Field(default=None, description="`## Tags` section. Optional.")
    source: Source = Field(description="`## Source` section. Mandatory.")
    related_artifacts: RelatedArtifacts | None = Field(
        default=None, description="`## Related Artifacts` section. Optional."
    )
    more_information: MoreInformation | None = Field(
        default=None, description="`## More Information` section. Optional."
    )
