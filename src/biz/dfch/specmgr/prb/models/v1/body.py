# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Problem Statement (PRB) body models: whole-section fields under a single H1.

Built on the generic `models.md` `MarkdownSection1WithComment`/
`MarkdownSection2`/`MarkdownSection3`/`@alias` engine, applying the same
"one class per heading" shape already used by `req/models/v1/body.py`/
`tsk/models/v1/body.py`/`qa/models/v2/body.py`. `Prb` is the top-level H1
container:

```
# {H1 title}                                    Prb (free-form title)
<!-- optional leading comment -->               comment: MarkdownComment | None (inherited)
{fixed-template lead sentence}                  problem_statement: MarkdownParagraph

## Current State                                current_state: CurrentState
### Summary                                     summary: Summary
### What Is the Problem?                         question_1: Question1 | None
### Why Is It a Problem?                         question_2: Question2 | None
### Where Is the Problem Observed?               question_3: Question3 | None
### Who Is Impacted?                             question_4: Question4 | None
### When Was the Problem First Observed?         question_5: Question5 | None
### How Is the Problem Observed?                 question_6: Question6 | None
### How Often Is the Problem Observed?           question_7: Question7 | None

## Gap                                           gap: Gap
## Impact                                        impact: Impact | None
## Future State                                  future_state: FutureState
## References                                    references: References | None
## Related Artifacts                             related_artifacts: RelatedArtifacts | None
### Requirements                                 requirements: Requirements | None
### Decisions                                    decisions: Decisions | None
### Goals                                        goals: Goals | None
### Risks                                        risks: Risks | None
### Other Artifacts                              other_artifacts: OtherArtifacts | None
## More Information                              more_information: MoreInformation | None
```

Field declaration order on `Prb`/`CurrentState` enforces markdown order
(title -> optional comment (inherited) -> `problem_statement` ->
`current_state` -> `gap` -> `impact` -> `future_state` -> `references` ->
`related_artifacts` -> `more_information`, and within `CurrentState`:
`summary` -> `question_1` .. `question_7`), since `models.md`'s `MarkdownStr.from_text` distributes
text among declared fields in that same order. `problem_statement` is
declared *first* among `Prb`'s own fields precisely because `comment` is
*inherited* from `MarkdownSection1WithComment` rather than declared on
`Prb` itself -- Pydantic orders `model_fields` base-class-first, so
declaring `problem_statement` first among `Prb`'s own fields is what
actually places it between `comment` and `current_state` (mirroring
`general.models.rasci.Rasci.intro`/`general.models.ears.Ears.intro`'s
mandatory-lead-paragraph-under-the-H1 shape, though neither of those has
an inherited field ahead of its own `intro`).

Every `Question{N}`/`Summary`/`Gap`/`Impact`/`FutureState`/`References`/
`MoreInformation` class is a bare leaf subclass with no further declared
fields -- the same "opaque, captures any remaining markdown verbatim"
pattern already used by REQ's `MoreInformation`/`Notes` and QA's
`RawRequirements`/`MoreInformation`.

**No `Root Cause` section** exists; the mandatory `problem_statement` lead
sentence's `because [underlying cause]` clause carries the best-known
cause by design (see the feature README's Scope/Design Notes) -- formal
root-cause analysis remains a separate, later activity.
"""

from __future__ import annotations

import re

from pydantic import Field, field_validator

from ....models.md import (
    MarkdownParagraph,
    MarkdownSection1WithComment,
    MarkdownSection2,
    MarkdownSection3,
    DecisionsBase,
    GoalsBase,
    RequirementsBase,
    RisksBase,
    OtherArtifactsBase,
    RelatedArtifactsBase,
    alias,
    AliasType,
)

#: The fixed Problem Statement template skeleton (GitHub issue #132): every
#: `problem_statement` lead sentence must fill in the four bracketed blanks
#: while keeping the surrounding wording, punctuation, and single trailing
#: period verbatim. The four blanks are matched with non-capturing groups
#: (`(?:.+)`) -- `fullmatch()`'s truthiness is all that is ever checked, the
#: groups themselves are never read, so there is no reason to pay for named
#: captures (REQ-011). `re.DOTALL` is required: a soft-wrapped sentence's
#: `.text` retains the embedded line breaks of its continuation lines
#: (`mdformat` does not reflow), and `.` would not otherwise match them --
#: the same reasoning as `general.models.rasci._ROLE_ITEM_PATTERN`. The
#: three fixed joiners (`is causing`/`for`/`because`) use `\s+`, not a
#: literal single space, for the same reason: a soft-wrap can land exactly
#: at one of those spaces, turning it into an embedded `\n` in `.text`, and
#: a literal `" "` would not match that `\n` even under `re.DOTALL` (which
#: only makes `.` match `\n`, not a literal space) -- `\s+` matches both a
#: plain space and a soft-wrapped newline in its place (REQ-010).
#:
#: `_validate_problem_statement` below applies this pattern via `fullmatch()`,
#: not `match()`/`search()` -- belt-and-suspenders with the pattern's own
#: `^`/`$` anchors -- so a partial match against only a prefix or suffix of
#: `value.text` is rejected, without needing to cross-reference that
#: validator to confirm it.
#:
#: Known, accepted trade-off (REQ-013): each blank's `(?:.+)` is greedy and
#: can backtrack across an embedded joiner phrase inside a *blank's own*
#: free text. For example, a `[Current state]` blank whose own text
#: literally contains the substring " is causing " can still produce a
#: false-positive match against a sentence that does not actually follow
#: the intended 4-blank structure -- the regex has no way to distinguish
#: "the real joiner" from "a joiner-shaped substring that happens to sit
#: inside a blank's free text". This is deliberately left unfixed (see the
#: feature README's Decisions Made log, 2026-09-19 17:15:00.000Z entry): a
#: per-blank diagnosis would need partial-match logic and would reintroduce
#: the very same ambiguity it would be meant to resolve, for marginal
#: benefit over the existing, already-actionable error (the full template
#: plus the actual offending text).
_PROBLEM_STATEMENT_PATTERN = re.compile(
    r"^(?:.+)\s+is\s+causing\s+(?:.+),"
    r"\s+for\s+(?:.+)\s+because\s+(?:.+)\.$",
    re.DOTALL,
)

# --------------------------------------------------------------------------
# `## Current State`
# --------------------------------------------------------------------------


class Summary(MarkdownSection3):
    """`### Summary` under `## Current State` -- free-form synthesis of the current state. Mandatory.

    Leaf class (no declared fields), mirroring `MoreInformation`/`Notes`:
    captures whatever markdown text follows the heading verbatim, with no
    further structure imposed. Must always carry *some* text (even a short
    placeholder at creation time), even if all 7 5W2H questions below are
    still unanswered.
    """


# feat-189 Phase 135: the Phase 120 (C13) per-class singleton `enum` keys on
# these seven `QuestionN` classes' object-typed JSON Schema entries were
# removed -- the MCP SDK validates every `structuredContent` payload against
# the generated output schema, and an object instance can never equal a
# string `enum` member (round-trip-rerun.md, feat-189). Each class's fixed
# heading -- the `@alias` REGEX below, enforced by `match_alias` at parse
# time -- remains documented in the class's own docstring, which is the
# generated `description`.
@alias(value=r"What Is the Problem\?", type=AliasType.REGEX)
class Question1(MarkdownSection3):
    """`### What Is the Problem?` under `## Current State` -- the 1st 5W2H question. Optional.

    Leaf class (no declared fields) -- captures the answer text verbatim.
    """


@alias(value=r"Why Is It a Problem\?", type=AliasType.REGEX)
class Question2(MarkdownSection3):
    """`### Why Is It a Problem?` under `## Current State` -- the 2nd 5W2H question. Optional.

    Leaf class (no declared fields) -- captures the answer text verbatim.
    """


@alias(value=r"Where Is the Problem Observed\?", type=AliasType.REGEX)
class Question3(MarkdownSection3):
    """`### Where Is the Problem Observed?` under `## Current State` -- the 3rd 5W2H question. Optional.

    Leaf class (no declared fields) -- captures the answer text verbatim.
    """


@alias(value=r"Who Is Impacted\?", type=AliasType.REGEX)
class Question4(MarkdownSection3):
    """`### Who Is Impacted?` under `## Current State` -- the 4th 5W2H question. Optional.

    Leaf class (no declared fields) -- captures the answer text verbatim.
    """


@alias(value=r"When Was the Problem First Observed\?", type=AliasType.REGEX)
class Question5(MarkdownSection3):
    """`### When Was the Problem First Observed?` under `## Current State` -- the 5th 5W2H question. Optional.

    Leaf class (no declared fields) -- captures the answer text verbatim.
    """


@alias(value=r"How Is the Problem Observed\?", type=AliasType.REGEX)
class Question6(MarkdownSection3):
    """`### How Is the Problem Observed?` under `## Current State` -- the 6th 5W2H question. Optional.

    Leaf class (no declared fields) -- captures the answer text verbatim.
    """


@alias(value=r"How Often Is the Problem Observed\?", type=AliasType.REGEX)
class Question7(MarkdownSection3):
    """`### How Often Is the Problem Observed?` under `## Current State` -- the 7th 5W2H question. Optional.

    Leaf class (no declared fields) -- captures the answer text verbatim.
    """


class CurrentState(MarkdownSection2):
    """`## Current State` -- the factual, evidence-led description of the current state. Mandatory.

    Structured around the classic 5W2H ("What/Why/Where/Who/When/How/How
    Often") interview questions, each under its own fixed, optional H3
    heading, plus a mandatory `### Summary` synthesizing whichever answers
    are actually present.

    Parameters
    ----------
    summary:
        `### Summary`. Mandatory -- a freshly created `prb` document may
        have zero questions answered yet, but must always carry *some*
        `Summary` text.
    question_1:
        `### What Is the Problem?`. Optional.
    question_2:
        `### Why Is It a Problem?`. Optional.
    question_3:
        `### Where Is the Problem Observed?`. Optional.
    question_4:
        `### Who Is Impacted?`. Optional.
    question_5:
        `### When Was the Problem First Observed?`. Optional.
    question_6:
        `### How Is the Problem Observed?`. Optional.
    question_7:
        `### How Often Is the Problem Observed?`. Optional.
    """

    summary: Summary = Field(description="`### Summary` section. Mandatory.")
    question_1: Question1 | None = Field(default=None, description="`### What Is the Problem?` section. Optional.")
    question_2: Question2 | None = Field(default=None, description="`### Why Is It a Problem?` section. Optional.")
    question_3: Question3 | None = Field(
        default=None, description="`### Where Is the Problem Observed?` section. Optional."
    )
    question_4: Question4 | None = Field(default=None, description="`### Who Is Impacted?` section. Optional.")
    question_5: Question5 | None = Field(
        default=None, description="`### When Was the Problem First Observed?` section. Optional."
    )
    question_6: Question6 | None = Field(
        default=None, description="`### How Is the Problem Observed?` section. Optional."
    )
    question_7: Question7 | None = Field(
        default=None, description="`### How Often Is the Problem Observed?` section. Optional."
    )


# --------------------------------------------------------------------------
# `## Gap` / `## Impact` / `## Future State` / `## References` / `## More Information`
# --------------------------------------------------------------------------


class Gap(MarkdownSection2):
    """`## Gap` -- the measurable, actual-vs-expected difference between current and future state. Mandatory.

    Leaf class (no declared fields), mirroring `MoreInformation`/`Notes`:
    captures whatever markdown text follows the heading verbatim, with no
    further structure imposed. Kept a pure measurement, deliberately not
    conflated with `Impact` (the consequence of the gap).
    """


class Impact(MarkdownSection2):
    """`## Impact` -- the business/cost/safety consequence of the gap. Optional.

    Leaf class (no declared fields) -- captures the text verbatim. Placed
    between `Gap` and `Future State` (current state -> gap -> why it
    matters -> target state).
    """


class FutureState(MarkdownSection2):
    """`## Future State` -- the desired/target condition once the problem is resolved. Mandatory.

    Leaf class (no declared fields) -- captures the text verbatim.
    """


class References(MarkdownSection2):
    """`## References` -- free-form cross-references to other artifacts/tickets. Optional.

    Leaf class (no declared fields) -- opaque free text for v1, matching
    `MoreInformation`/`Notes` elsewhere (no structured cross-referencing,
    see the feature README's Scope).
    """


class Requirements(RequirementsBase):
    """`### Requirements` under Related Artifacts -- cross-references to
    requirements.

    Subclasses the shared `models.md.RequirementsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `prb` declares and owns its
    own concrete `Requirements` type (feat-326-related-artifacts).
    """


class Decisions(DecisionsBase):
    """`### Decisions` under Related Artifacts -- cross-references to
    decisions.

    Subclasses the shared `models.md.DecisionsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `prb` declares and owns its
    own concrete `Decisions` type (feat-326-related-artifacts).
    """


class Goals(GoalsBase):
    """`### Goals` under Related Artifacts -- cross-references to goals.

    Subclasses the shared `models.md.GoalsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `prb` declares and owns its
    own concrete `Goals` type (feat-326-related-artifacts).
    """


class Risks(RisksBase):
    """`### Risks` under Related Artifacts -- cross-references to risks.

    Subclasses the shared `models.md.RisksBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `prb` declares and owns its
    own concrete `Risks` type (feat-326-related-artifacts).
    """


class OtherArtifacts(OtherArtifactsBase):
    """`### Other Artifacts` under Related Artifacts -- cross-references to
    artifacts of any type (any tag of the shared reference-tag vocabulary).

    Subclasses the shared `models.md.OtherArtifactsBase`
    (feat-326-related-artifacts) -- the field declaration, format validator
    and duplicate check live there; this class exists so `prb` declares and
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
    `prb`'s own concrete sub-section classes (a heading derives from the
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


# --------------------------------------------------------------------------
# `Prb`: the top-level H1 container
# --------------------------------------------------------------------------


@alias(value=".+", type=AliasType.REGEX)
class Prb(MarkdownSection1WithComment):
    """The `prb` body: a single H1 section with the fields below.

    The H1 heading text is free-form. `comment` is inherited from
    `MarkdownSection1WithComment` (see its own docstring) -- not
    redeclared here.

    Parameters
    ----------
    comment:
        Optional explanatory HTML comment (`<!-- ... -->`) preceding
        `problem_statement`. Inherited from `MarkdownSection1WithComment`.
    problem_statement:
        The mandatory lead paragraph directly under the H1 title (no
        heading of its own), holding exactly one sentence following the
        fixed template `[Current state] is causing [specific issue], for
        [stakeholder] because [underlying cause].`. Mandatory. Declared
        first among `Prb`'s own fields so it lands between the inherited
        `comment` and `current_state` (see the module docstring).
    current_state:
        `## Current State`. Mandatory.
    gap:
        `## Gap`. Mandatory.
    impact:
        `## Impact`. Optional.
    future_state:
        `## Future State`. Mandatory.
    references:
        `## References`. Optional.
    related_artifacts:
        `## Related Artifacts` (feat-326-related-artifacts). Optional.
    more_information:
        `## More Information`. Optional.
    """

    problem_statement: MarkdownParagraph = Field(
        description=(
            "Mandatory lead paragraph directly under the H1 title, holding exactly one sentence "
            "following the fixed template `[Current state] is causing [specific issue], for "
            "[stakeholder] because [underlying cause].`."
        ),
        # feat-189 Phase 120 (C13): the `_PROBLEM_STATEMENT_PATTERN`
        # skeleton as a `pattern` key in the generated JSON Schema --
        # metadata only (the field's own schema is a `$ref` to
        # `MarkdownParagraph`, so the key lands sibling to the `$ref`): the
        # pattern's own `re.DOTALL` flag is a Python-engine detail (soft-
        # wrapped sentences), not part of the schema-level shape, and
        # `_validate_problem_statement` below remains the sole enforcement
        # point.
        json_schema_extra={"pattern": _PROBLEM_STATEMENT_PATTERN.pattern},
    )
    current_state: CurrentState = Field(description="`## Current State` section. Mandatory.")
    gap: Gap = Field(description="`## Gap` section. Mandatory.")
    impact: Impact | None = Field(default=None, description="`## Impact` section. Optional.")
    future_state: FutureState = Field(description="`## Future State` section. Mandatory.")
    references: References | None = Field(default=None, description="`## References` section. Optional.")
    related_artifacts: RelatedArtifacts | None = Field(
        default=None, description="`## Related Artifacts` section. Optional."
    )
    more_information: MoreInformation | None = Field(
        default=None, description="`## More Information` section. Optional."
    )

    @field_validator("problem_statement")
    @classmethod
    def _validate_problem_statement(cls, value: MarkdownParagraph) -> MarkdownParagraph:
        """Enforce the fixed Problem Statement template skeleton against `value.text`.

        `value` is a `MarkdownParagraph` (a model, not a `str`), so a
        `Field(pattern=...)` string constraint cannot be applied directly --
        pydantic only applies `pattern` to string-typed schemas. This
        validator re-implements the same check against `value.text`, the
        paragraph's own inline text, mirroring
        `rsk.models.v1.body.Strategy._validate_value`.
        """
        if not _PROBLEM_STATEMENT_PATTERN.fullmatch(value.text):
            raise ValueError(
                "problem_statement must match the template "
                "'[Current state] is causing [specific issue], for [stakeholder] because "
                f"[underlying cause].', got {value.text!r}"
            )
        return value
