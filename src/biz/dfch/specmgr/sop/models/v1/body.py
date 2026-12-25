# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Standard Operating Procedure (SOP) body models: whole-section fields under a single H1.

Built on the generic `models.md` `MarkdownSection1`/`MarkdownSection2`/
`MarkdownSection3`/`UpdateEntryContent`/`MarkdownListItem` engine: each class
below models one markdown heading (`## `/`### `) or list, and `Sop` is the
top-level H1 container. An SOP is built on the generic engine with the simple
surface used by GOL/RSK/QA/DEC (see `.specmgr/feat/feat-30-sop/README.md`
Design Notes).

Field declaration order on `Sop`/`RolesAndResponsibilities`/`Procedure`/
`RelatedArtifacts`/`Updates` enforces markdown order (Purpose -> Scope ->
Definitions -> Roles and Responsibilities (-> Accountable -> Responsible ->
Support -> Consulted -> Informed) -> Safety and Precautions -> Procedure
(-> Step 1: -> Step 2: -> ...) -> Related Artifacts (-> Requirements ->
Decisions -> Goals -> Risks -> Other Artifacts -> Sops) -> More Information ->
Updates (-> entry 1 -> entry 2 -> ...)), since `models.md`'s
`MarkdownStr.from_text` distributes text among declared fields in that same
order.
"""

from __future__ import annotations

import re

from pydantic import Field, computed_field, field_validator, model_validator

from ....models.md import (
    MarkdownListItemWithNotes,
    MarkdownSection1,
    MarkdownSection2,
    MarkdownSection2WithComment,
    MarkdownSection3,
    MarkdownStr,
    AccountableBase,
    ResponsibleBase,
    SupportBase,
    ConsultedBase,
    InformedBase,
    DecisionsBase,
    GoalsBase,
    RequirementsBase,
    RisksBase,
    OtherArtifactsBase,
    RelatedArtifactsBase,
    RolesAndResponsibilitiesBase,
    alias,
    AliasType,
)
from ....models.md._cross_reference import UUID_PATTERN, validate_cross_reference_items
from ....models.md._ordering import validate_newest_first


class Purpose(MarkdownSection2):
    """`## Purpose` -- why this SOP exists and the outcome it produces.
    Mandatory, free-form prose (DEC's `Context` precedent: opaque free text,
    no declared nested fields).
    """


class Scope(MarkdownSection2):
    """`## Scope` -- what this SOP covers (and, optionally, what it does not).
    Optional, free-form prose."""


class Definitions(MarkdownSection2):
    """`## Definitions` -- terms-of-art used by this SOP, defined for the
    reader. Optional, free-form prose."""


class Accountable(AccountableBase):
    """`### Accountable` under `## Roles and Responsibilities` -- the single
    owner who is ultimately answerable for the SOP.

    Subclasses the shared `models.md.AccountableBase` (feat-29-dec-source-roles)
    -- see the general `specmgr://rasci` resource for RASCI role definitions.
    """


class Responsible(ResponsibleBase):
    """`### Responsible` under `## Roles and Responsibilities` -- those who do
    the work the SOP describes.

    Subclasses the shared `models.md.ResponsibleBase` (feat-29-dec-source-roles)
    -- see the general `specmgr://rasci` resource for RASCI role definitions.
    """


class Support(SupportBase):
    """`### Support` under `## Roles and Responsibilities` -- those who
    provide resources or assistance to the responsible parties.

    Subclasses the shared `models.md.SupportBase` (feat-29-dec-source-roles)
    -- see the general `specmgr://rasci` resource for RASCI role definitions.
    """


class Consulted(ConsultedBase):
    """`### Consulted` under `## Roles and Responsibilities` -- those whose
    opinions are sought before or during the work.

    Subclasses the shared `models.md.ConsultedBase` (feat-29-dec-source-roles)
    -- see the general `specmgr://rasci` resource for RASCI role definitions.
    """


class Informed(InformedBase):
    """`### Informed` under `## Roles and Responsibilities` -- those who are
    kept up to date on progress or outcomes.

    Subclasses the shared `models.md.InformedBase` (feat-29-dec-source-roles)
    -- see the general `specmgr://rasci` resource for RASCI role definitions.
    """


class RolesAndResponsibilities(RolesAndResponsibilitiesBase):
    """`## Roles and Responsibilities` -- the RASCI responsibility assignment
    for this SOP. Optional as a whole; once present, `### Accountable` and
    `### Responsible` are both mandatory (strict-RACI "always has an owner and
    a doer"), while `### Support`/`### Consulted`/`### Informed` stay
    independently optional and MAY each be present with zero list items. See
    the general `specmgr://rasci` resource for RASCI role definitions.

    Subclasses the shared `models.md.RolesAndResponsibilitiesBase`
    (feat-29-dec-source-roles), which also carries the `@alias(value="Roles
    and Responsibilities", ...)` override this class needs -- inherited
    automatically, not redeclared here. The fields below narrow the base
    class's field types to `sop`'s own concrete `Accountable`/`Responsible`/
    `Support`/`Consulted`/`Informed` subclasses declared above.

    Parameters
    ----------
    accountable:
        `### Accountable` sub-section (single paragraph). Mandatory once this
        container is present.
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

    accountable: Accountable = Field(  # type: ignore
        description="`### Accountable` sub-section (single paragraph). Mandatory once this container is present."
    )
    responsible: Responsible = Field(  # type: ignore
        description="`### Responsible` sub-section (bullet list, >=1 item). Mandatory once this container is present."
    )
    support: Support | None = Field(  # type: ignore
        default=None, description="`### Support` sub-section. Optional; MAY be empty."
    )
    consulted: Consulted | None = Field(  # type: ignore
        default=None, description="`### Consulted` sub-section. Optional; MAY be empty."
    )
    informed: Informed | None = Field(  # type: ignore
        default=None, description="`### Informed` sub-section. Optional; MAY be empty."
    )


@alias(value="Safety and Precautions", type=AliasType.LITERAL)
class SafetyAndPrecautions(MarkdownSection2):
    """`## Safety and Precautions` -- warnings and precautions to read before
    following the procedure. Optional, free-form prose.

    The class name `SafetyAndPrecautions` does not match the heading's wording
    ("Safety and Precautions"), so the alias is pinned LITERAL (the implicit
    `SPACE_SEPARATED` alias would expect "Safety And Precautions").
    """


#: Matches a `### Step {N}: {name}` heading line as retained in a leaf
#: `MarkdownSection3`'s `.text` (first line), capturing the step number
#: (group 1) and its name (group 2). Mirrors `Step`'s own `@alias`, which
#: sees the heading text without the `###` marker, and DEC's `Option`'s
#: `_OPTION_HEADING_PATTERN` (the value is carried by the heading and
#: extracted at access time, never stored).
_STEP_HEADING_PATTERN = re.compile(r"### Step (\d+): (.+)")


@alias(value=r"^Step \d+: .+$", type=AliasType.REGEX)
class Step(MarkdownSection3):
    """`### Step {N}: {name}` under `## Procedure` -- one step of the procedure.

    A leaf H3 section: the number and the name both live in the heading
    itself (e.g. `### Step 1: Provision the account`), constrained by the
    regex `@alias` above and enforced by `match_alias` (`re.fullmatch`) at
    parse time -- a missing colon/title (`### Step 1`), a non-numeric number
    (`### Step one: X`), or a title-less heading (`### Step 1:`) all fail the
    parse eagerly. The number may carry leading zeros (`### Step 01: X`); it
    is normalized to an integer by the computed `number` below. Step numbers
    need not be contiguous (gaps are allowed, numbers are never renumbered);
    duplicates are rejected by `Sop`'s own after-validator (the
    `ValidationError` channel). Any body text under the heading is absorbed
    into the leaf like every other leaf `MarkdownSection`.

    Parameters
    ----------
    number:
        Computed. The step's number (e.g. `1` for `### Step 1: X`, also `1`
        for `### Step 01: X`). Never stored separately -- derived from the
        retained heading text.
    name:
        Computed. The step's name (the heading text after `": "`). Never
        stored separately -- derived from the retained heading text.
    """

    @computed_field  # type: ignore
    @property
    def number(self) -> int:
        """The step's number carried by this heading (e.g. `1` for `### Step 1: X`).

        Returns:
            The integer number parsed from the retained heading text
            (leading zeros accepted: `### Step 01: X` yields `1`).

        Raises:
            AssertionError: the retained heading text does not match
                `Step`'s declared `@alias` (unreachable via the engine:
                `match_alias` already enforced it at parse time).
        """
        heading_line = self.text.splitlines()[0].strip() if self.text else ""
        match = _STEP_HEADING_PATTERN.fullmatch(heading_line)
        assert match, f"Step: expected heading '### Step N: <name>', got {heading_line!r}"
        result: int = int(match.group(1))
        return result

    @computed_field  # type: ignore
    @property
    def name(self) -> str:
        """The step's name carried by this heading (e.g. `X` for `### Step 1: X`).

        Returns:
            The name parsed from the retained heading text (the heading
            text after `": "`, colons inside the name included).

        Raises:
            AssertionError: the retained heading text does not match
                `Step`'s declared `@alias` (unreachable via the engine:
                `match_alias` already enforced it at parse time).
        """
        heading_line = self.text.splitlines()[0].strip() if self.text else ""
        match = _STEP_HEADING_PATTERN.fullmatch(heading_line)
        assert match, f"Step: expected heading '### Step N: <name>', got {heading_line!r}"
        result: str = match.group(2)
        return result


class Procedure(MarkdownSection2):
    """`## Procedure` -- the structured, ordered set of steps a reader follows.
    Mandatory; present only if it carries at least one `### Step {N}: {name}`
    entry (``min_length=1``) -- an H2 with zero steps is a structural error.

    Parameters
    ----------
    steps:
        The `### Step {N}: {name}` entries, in document order. Requires at
        least one step.
    """

    steps: list[Step] = Field(
        min_length=1,
        description="Dynamic collection of `### Step {N}: {name}` entries, in document order. "
        "Must contain at least one step.",
    )


class Requirements(RequirementsBase):
    """`### Requirements` under Related Artifacts -- cross-references to
    requirements.

    Subclasses the shared `models.md.RequirementsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `sop` still declares and
    owns its own concrete `Requirements` type.
    """


class Decisions(DecisionsBase):
    """`### Decisions` under Related Artifacts -- cross-references to
    decisions.

    Subclasses the shared `models.md.DecisionsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `sop` still declares and
    owns its own concrete `Decisions` type.
    """


class Goals(GoalsBase):
    """`### Goals` under Related Artifacts -- cross-references to goals.

    Subclasses the shared `models.md.GoalsBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `sop` still declares and
    owns its own concrete `Goals` type.
    """


class Risks(RisksBase):
    """`### Risks` under Related Artifacts -- cross-references to risks.

    Subclasses the shared `models.md.RisksBase`
    (feat-135-related-artifacts-risks) -- the field declaration and format
    validator live there; this class exists so `sop` still declares and
    owns its own concrete `Risks` type.
    """


class OtherArtifacts(OtherArtifactsBase):
    """`### Other Artifacts` under Related Artifacts -- cross-references to
    artifacts of any type (any tag of the shared reference-tag vocabulary).

    Subclasses the shared `models.md.OtherArtifactsBase`
    (feat-326-related-artifacts) -- the field declaration, format validator
    and duplicate check live there; this class exists so `sop` still
    declares and owns its own concrete `OtherArtifacts` type.
    """


_SOPS_PATTERN = rf"^SOP {UUID_PATTERN}: .+$"


class Sops(MarkdownSection3):
    """`### Sops` under Related Artifacts -- cross-references to other,
    related/superseding SOPs. A self-cross-reference sub-list (GOL's
    self-referencing `Goals` sub-list precedent).

    Has no cross-domain twin (no other domain has a self-cross-reference
    sub-list of this shape), so unlike `Requirements`/`Decisions`/`Goals`/
    `Risks` above it is not built on a shared `models.md` base class --
    it enforces the same `"SOP <uuid>: <title>"` format via its own inline
    `field_validator`, calling the same shared
    `models.md._cross_reference.validate_cross_reference_items` primitive
    those base classes use internally (feat-135-related-artifacts-risks).

    Parameters
    ----------
    items:
        Bullet list of `SOP <uuid>: <title>` cross-references, each
        optionally followed by an indented notes paragraph. Must contain at
        least one item.
    """

    items: list[MarkdownListItemWithNotes] = Field(
        min_length=1,
        description="Bullet list of `SOP <uuid>: <title>` cross-references, each optionally followed by an "
        "indented notes paragraph; must contain at least one item.",
    )

    @field_validator("items")
    @classmethod
    def _validate_items(cls, items: list[MarkdownListItemWithNotes]) -> list[MarkdownListItemWithNotes]:
        return validate_cross_reference_items(items, _SOPS_PATTERN)


class RelatedArtifacts(RelatedArtifactsBase):
    """`## Related Artifacts` -- container for independent, all-optional
    `### ` cross-reference lists (requirements/decisions/goals/risks/other
    artifacts/sops).
    Optional as a whole; no consistency check is enforced between the
    sub-lists.

    Subclasses the shared `models.md.RelatedArtifactsBase`
    (feat-326-related-artifacts) and re-declares every field with `sop`'s
    own concrete sub-section classes (a heading derives from the runtime
    class name). The `### Sops` sub-list is a self-cross-reference (a `sop`
    document may reference other, related/superseding SOPs); it is declared
    here only, so it comes last, after `### Other Artifacts` (pydantic keeps
    the parent's field order for the re-declared fields).
    """

    requirements: Requirements | None = Field(default=None, description="`### Requirements` sub-section. Optional.")
    decisions: Decisions | None = Field(default=None, description="`### Decisions` sub-section. Optional.")
    goals: Goals | None = Field(default=None, description="`### Goals` sub-section. Optional.")
    risks: Risks | None = Field(default=None, description="`### Risks` sub-section. Optional.")
    other_artifacts: OtherArtifacts | None = Field(
        default=None, description="`### Other Artifacts` sub-section (any reference tag). Optional."
    )
    sops: Sops | None = Field(default=None, description="`### Sops` sub-section (self-cross-reference). Optional.")


class MoreInformation(MarkdownSection2):
    """`## More Information` -- free-form optional supplementary text, no
    fixed format. Optional."""


#: Matches a `### {ISO8601 timestamp} ( - | : ) {title}` heading line as
#: retained in a composite `MarkdownSection3`'s `.text` (which carries the
#: heading's inline content without the `###` marker), capturing the
#: timestamp (named group `timestamp`) and the title (named group `title`).
#: Mirrors `UpdateEntry`'s own `@alias`, which sees the heading text without
#: the `###` marker, and DEC's `Option`/RSK's `Probability`/`Impact`
#: computed-field precedent (the value is carried by the heading and
#: extracted at access time, never stored). Unlike DEC's leaf `Option`,
#: `UpdateEntry` is a *composite* (it has a mandatory `content` field),
#: so its `.text` returns only the heading text, not the full extent --
#: hence no `### ` prefix here.
_UPDATE_ENTRY_HEADING_PATTERN = re.compile(
    r"(?P<timestamp>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\.\d{3}(?:Z|[+-]\d{2}:\d{2}))(?: - | : )(?P<title>.+)"
)


class UpdateEntryContent(MarkdownStr):
    """`UpdateEntry.content`'s opaque markdown blob -- any markdown content, not just plain paragraphs.

    Leaf class (no declared fields) applying no `@markdown` type/tag
    restriction of its own -- unlike `MarkdownParagraph`/`MarkdownSection*`/
    `MarkdownComment`. Because of that, `get_extent`/`from_text` fall back to
    the unmodified `MarkdownStr` base implementation, which simply consumes
    everything remaining in the given text regardless of its shape. Since
    `content` is the sole (and last) field on `UpdateEntry` -- nothing
    follows it before the next heading -- "everything remaining" is exactly
    correct, and no custom stop-condition override is needed.

    Mandatory: `UpdateEntry` declares `content` non-`Optional`, so the
    engine's existing mandatory-field zero-extent check (the base
    `MarkdownStr.get_extent` returning `0` for blank text) still rejects a
    heading with no body content -- no new validator code.

    Adds a `text` computed property (mirroring `qa`'s `IntroductionBody.text`
    idiom, feat-114) so this otherwise-private `_value` is reachable through
    `model_dump()`/`model_dump_json()`.
    """

    @computed_field  # type: ignore
    @property
    def text(self) -> str:
        """Return this update entry's raw markdown text verbatim (or `""` if unset)."""
        return self._value


@alias(value=r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\.\d{3}(?:Z|[+-]\d{2}:\d{2})(?: - | : ).+$", type=AliasType.REGEX)
class UpdateEntry(MarkdownSection3):
    """`### {ISO8601 timestamp} ( - | : ) {title}` under `## Updates` -- one update entry.

    The H3 heading text carries a full ISO 8601 date+time timestamp and a
    title, joined by either ``" - "`` (space, hyphen, space) or ``" : "``
    (space, colon, space): e.g. `### 2026-08-30 14:30:00.000+02:00 -
    Approved` or `### 2026-08-30T14:30:00.000+02:00 : Approved`. The
    em-dash separator is rejected. The format is ``yyyy-MM-dd`` + (``T`` or
    space) + ``HH:mm:ss.SSS`` with an explicit UTC offset (``+02:00``,
    ``-05:00``) or ``Z`` for UTC -- the same full format as frontmatter
    ``created``/``updated`` (both separators accepted, date-only rejected;
    DEC 8c889262-152b-4b8e-ae2c-75371f7a9edf); this format is scoped to
    `## Updates` entry headings only, which are hand/LLM-authored body
    content. Constrained by the regex `@alias` above and enforced by
    `match_alias` (`re.fullmatch`) at parse time -- a wrong timestamp
    format (including a date-only value), a missing offset, an em-dash
    separator, or a missing `` - ``/`` : `` title all fail the parse
    eagerly.

    Parameters
    ----------
    content:
        This entry's own update text, directly under the H3 heading (any
        markdown content, not just a single paragraph). Mandatory.
    timestamp:
        Computed. The ISO8601 timestamp carried by the heading. Never stored
        separately -- derived from the retained heading text.
    title:
        Computed. The title carried by the heading (the text after
        ``" - "``/``" : "``). Never stored separately -- derived from the
        retained heading text.

    Raises:
        AssertionError: the retained heading text does not match
            `UpdateEntry`'s declared `@alias` (unreachable via the engine:
            `match_alias` already enforced it at parse time).
    """

    content: UpdateEntryContent = Field(
        description="This entry's own update text, directly under the H3 heading (any markdown content). Mandatory."
    )

    @computed_field  # type: ignore
    @property
    def timestamp(self) -> str:
        """The ISO8601 timestamp carried by this heading (e.g. `2026-08-30 14:30:00.000+02:00`).

        Returns:
            The timestamp parsed from the retained heading text.

        Raises:
            AssertionError: the retained heading text does not match
                `UpdateEntry`'s declared `@alias` (unreachable via the
                engine: `match_alias` already enforced it at parse time).
        """
        heading_line = self.text.splitlines()[0].strip() if self.text else ""
        match = _UPDATE_ENTRY_HEADING_PATTERN.fullmatch(heading_line)
        assert match, f"UpdateEntry: expected heading '### <ISO8601> ( - | : ) <title>', got {heading_line!r}"
        result: str = match.group("timestamp")
        return result

    @computed_field  # type: ignore
    @property
    def title(self) -> str:
        """The title carried by this heading (e.g. `Approved` for `### 2026-08-30 14:30:00.000+02:00 - Approved`).

        Returns:
            The title parsed from the retained heading text (the text after
            ``" - "``/``" : "``).

        Raises:
            AssertionError: the retained heading text does not match
                `UpdateEntry`'s declared `@alias` (unreachable via the
                engine: `match_alias` already enforced it at parse time).
        """
        heading_line = self.text.splitlines()[0].strip() if self.text else ""
        match = _UPDATE_ENTRY_HEADING_PATTERN.fullmatch(heading_line)
        assert match, f"UpdateEntry: expected heading '### <ISO8601> ( - | : ) <title>', got {heading_line!r}"
        result: str = match.group("title")
        return result


class Updates(MarkdownSection2WithComment):
    """`## Updates` -- a dynamic, newest-first list of ISO8601-timestamped `### ` update
    entries. Optional as a whole, and the last section of the document if
    present. May be preceded by an explanatory HTML comment (e.g. an
    ordering hint).

    Mirrors `tsk`/`dec`'s `Updates`/`RecentUpdates` container shape: no
    dedicated per-entry tools -- entries are prepended (newest-first) by
    editing the whole body.

    Parameters
    ----------
    comment:
        Optional explanatory HTML comment (`<!-- ... -->`), e.g.
        `<!-- Newest entry first -- prepend new entries directly below
        this comment. -->`. Inherited from `MarkdownSection2WithComment`.
    updates:
        The dynamic collection of `### ` entries, in document order,
        newest-first (enforced, see `_validate_newest_first`). Requires
        at least one entry (``min_length=1``) -- an H2 with zero entries is
        a structural error.
    """

    updates: list[UpdateEntry] = Field(
        min_length=1,
        description="Dynamic collection of `### {ISO8601 timestamp} ( - | : ) {title}` entries, in document "
        "order, newest-first. Must contain at least one entry.",
    )

    @model_validator(mode="after")
    def _validate_newest_first(self) -> Updates:
        """Reject entries that are not in newest-first order.

        Delegates to the shared `models.md._ordering.validate_newest_first`
        helper (full date+time aware-datetime comparison, equal values
        allowed) -- mirrors `feat.models.v1.body.Updates._validate_newest_first`
        without duplicating its logic. Raises on the first out-of-order pair.
        """
        validate_newest_first([update.timestamp for update in self.updates], "Updates")
        return self


@alias(value=".+", type=AliasType.REGEX)
class Sop(MarkdownSection1):
    """The `sop` body: a single H1 section with the fields below.

    The H1 heading text is free-form. Built on the generic `models.md` engine
    with the simple surface used by GOL/RSK/QA/DEC -- see the module
    docstring.

    Parameters
    ----------
    purpose:
        `## Purpose`. Mandatory.
    scope:
        `## Scope`. Optional.
    definitions:
        `## Definitions`. Optional.
    roles_and_responsibilities:
        `## Roles and Responsibilities` (RASCI composite). Optional.
    safety_and_precautions:
        `## Safety and Precautions`. Optional.
    procedure:
        `## Procedure` (`### Step {N}: {name}` entries, >=1). Mandatory.
    related_artifacts:
        `## Related Artifacts` (five all-optional H3 bullet lists). Optional.
    more_information:
        `## More Information`. Optional.
    updates:
        `## Updates` (>=1 entry if present). Optional; last section.
    """

    purpose: Purpose = Field(description="`## Purpose` section. Mandatory.")
    scope: Scope | None = Field(default=None, description="`## Scope` section. Optional.")
    definitions: Definitions | None = Field(default=None, description="`## Definitions` section. Optional.")
    roles_and_responsibilities: RolesAndResponsibilities | None = Field(
        default=None, description="`## Roles and Responsibilities` section (RASCI composite). Optional."
    )
    safety_and_precautions: SafetyAndPrecautions | None = Field(
        default=None, description="`## Safety and Precautions` section. Optional."
    )
    procedure: Procedure = Field(description="`## Procedure` section (>=1 step). Mandatory.")
    related_artifacts: RelatedArtifacts | None = Field(
        default=None, description="`## Related Artifacts` section. Optional."
    )
    more_information: MoreInformation | None = Field(
        default=None, description="`## More Information` section. Optional."
    )
    updates: Updates | None = Field(default=None, description="`## Updates` section. Optional; last.")

    @model_validator(mode="after")
    def _validate_step_numbers_unique(self) -> Sop:
        """Reject duplicate step numbers across `## Procedure`.

        `Step.number`/`.name` are `@computed_field`s -- Pydantic only
        evaluates a computed field's getter on access (e.g. during
        `model_dump()`/serialization), never during construction/validation
        of the underlying model itself. Accessing `.number` here therefore
        both forces every step's number to evaluate eagerly and checks the
        cross-field invariant: no two steps may carry the same number
        (`### Step 1` and `### Step 01` are the same number and therefore a
        duplicate). Gaps are allowed (steps are never renumbered). A
        duplicate raises `ValueError`, which Pydantic channels into
        `ValidationError` (the value-violation channel, mirroring DEC's
        `Decision` option-number after-validator and the RSK cross-field
        precedent). `procedure` is mandatory, so `self.procedure.steps` is
        always present.
        """
        seen: set[int] = set()
        for step in self.procedure.steps:
            number = step.number
            if number in seen:
                raise ValueError(f"step number {number} is used by more than one `### Step` heading")
            seen.add(number)
        return self
