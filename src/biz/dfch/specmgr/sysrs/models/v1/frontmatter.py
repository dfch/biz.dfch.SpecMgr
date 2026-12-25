# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""System Requirements Specification (SYSRS) frontmatter, narrowing `feat-5-md-model-parser`'s generic
`MarkdownFrontmatter`.

Mirrors the pattern established by `sop/models/v1/frontmatter.py::SopFrontmatter`
(and, further back, `gol/models/v1/frontmatter.py::GolFrontmatter`/
`dec/models/v1/frontmatter.py::DecFrontmatter`): a subtype of
`MarkdownFrontmatter` that restricts `type` to a fixed ``Literal["sysrs"]``
and narrows the free-form ``status`` to `sysrs`'s own closed five-value
lifecycle set (``draft`` -> ``review`` -> ``approved`` -> ``active`` ->
``retired``) -- see `.specmgr/feat/feat-32-sysrs/README.md` Design Notes
("Confirmed frontmatter shape", decided 2026-09-01, mirroring `sop`'s
shipped set verbatim, including its GOL/DEC error-message pattern).
``approved`` and ``active`` are kept distinct, same rationale as `sop`:
this system does not model an effective-date/rollout gap, so the
transition from ``approved`` to ``active`` is a manual ``set_status``
call, not automatic.

This module also owns the SYSRS status state machine (feat-108-fsm,
GitHub issue #108): the ``_STATUS_TRANSITIONS`` table, next to
``_ALLOWED_STATUSES``, enforced by the generic ``set_status`` tool
post-load/pre-write (REQ-001/REQ-002).
"""

from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import Field, field_validator

from biz.dfch.specmgr.models.md import MarkdownFrontmatter, checked_schema_version
from biz.dfch.specmgr.models.md.frontmatter import DEFAULT_STATUS

from ._util import SCHEMA_COMMENT_VERSION

#: Fixed, closed set of accepted ``status`` values for SYSRS documents -- a
#: five-value lifecycle: ``draft`` (still being written), ``review`` (under
#: review by the responsible authority), ``approved`` (signed off, not yet
#: in force), ``active`` (currently in force -- the specification of record
#: for the system), or ``retired`` (no longer in force, kept for reference).
_ALLOWED_STATUSES = frozenset(
    {
        "draft",
        "review",
        "approved",
        "active",
        "retired",
    }
)

#: The authoring form of :data:`_STATUS_TRANSITIONS` (feat-108-fsm, GitHub issue #108, REQ-007):
#: the SYSRS status state machine as a plain mapping of current status to a list of the
#: allowed next statuses. The machine is cycling-friendly (``review`` may return to ``draft``,
#: ``approved`` may return to ``review``, ``retired`` may return to ``active``); this domain
#: has no terminal state (every current status carries at least one allowed target).
_STATUS_TRANSITIONS_RAW: dict[str, list[str]] = {
    "draft": ["review", "approved"],
    "review": ["approved", "draft"],
    "approved": ["active", "retired", "review"],
    "active": ["retired", "review"],
    "retired": ["active", "review"],
}

#: The SYSRS status state machine (feat-108-fsm, GitHub issue #108, REQ-001/REQ-002),
#: normalized from :data:`_STATUS_TRANSITIONS_RAW` to set semantics: current status -> the
#: allowed target statuses (a ``frozenset`` per entry, the shape
#: ``general.tools._status_fsm._STATUS_TRANSITIONS_BY_TYPE``'s own per-entry validity check
#: requires). The generic ``set_status`` tool enforces this machine post-load/pre-write
#: (immediately after the unchanged-status no-op comparison): a transition not in the current
#: state's target set is rejected before any write with the non-raising
#: ``InvalidStatusTransitionResult`` (its ``allowed_values`` are the current state's targets,
#: sorted); this domain has no terminal state (every current status carries at least one
#: allowed target).
_STATUS_TRANSITIONS: dict[str, frozenset[str]] = {
    current: frozenset(targets) for current, targets in _STATUS_TRANSITIONS_RAW.items()
}

# Program invariants (import-time, feat-108-fsm REQ-001/REQ-003): the machine covers exactly the
# domain's own closed status vocabulary -- so a document's on-disk status is always a key and
# the "current not a key" case is structurally unreachable -- and every target is in-vocabulary.
assert set(_STATUS_TRANSITIONS) == _ALLOWED_STATUSES, (
    "_STATUS_TRANSITIONS drifted from sysrs's own closed status vocabulary _ALLOWED_STATUSES -- every "
    "status must be a key exactly once (feat-108-fsm, REQ-001)"
)
for _current, _targets in _STATUS_TRANSITIONS.items():
    assert _targets <= _ALLOWED_STATUSES, (
        f"_STATUS_TRANSITIONS[{_current!r}] names target status(es) {sorted(_targets - _ALLOWED_STATUSES)} "
        f"outside sysrs's own closed status vocabulary (feat-108-fsm, REQ-001)"
    )


class SysrsFrontmatter(MarkdownFrontmatter):
    """System Requirements Specification (SYSRS) frontmatter: `MarkdownFrontmatter` narrowed for the ``sysrs``
    document type.

    Parameters
    ----------
    type:
        Fixed discriminator, always ``"sysrs"``. Narrows the base's
        mandatory, default-less ``str`` field to a ``Literal["sysrs"] =
        "sysrs"``, so a document omitting ``type`` entirely still parses
        as a SYSRS document.
    status:
        One of ``"draft"``, ``"review"``, ``"approved"``, ``"active"``,
        ``"retired"``. Narrows the base's free-form ``str = "draft"``
        default to this closed five-value set. Blank/absent still defaults
        to ``"draft"`` (inherited from the base's
        `_default_blank_status_to_draft` validator, which runs before this
        one). ``approved`` (signed off) and ``active`` (currently in
        force) are distinct: the transition between them is a manual
        ``set_status`` call, not automatic.
    version:
        The schema version of this doc type, not a revision of the document. On read it must be one of
        the versions the type's schema history (``specmgr://schema-history/sysrs``) lists for the current
        major; :attr:`SCHEMA_VERSION` is the newest. Mandatory on read; SpecMgr always writes
        :attr:`SCHEMA_VERSION`. DO NOT CHANGE! (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC
        c9bd618f-8cf6-4edf-a759-fd81da4c4919)

    All other fields (``id``, ``created``, ``updated``,
    ``classification``) are inherited unchanged from :class:`MarkdownFrontmatter`.
    """

    type: Literal["sysrs"] = "sysrs"  # type: ignore

    #: The current schema version of this doc type, declared explicitly; its major is checked against
    #: ``SCHEMA_COMMENT_VERSION`` at import, and it must be the newest entry of its major in the schema
    #: history (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2). ``version`` must be a version
    #: the history lists for this major.
    SCHEMA_VERSION: ClassVar[str] = checked_schema_version("1.0.0", SCHEMA_COMMENT_VERSION)

    #: The packaged schema history of this doc type (``<package>/data/<file name>``), loaded lazily on the
    #: first validation; it lists the accepted versions (feat-326 REQ-012/REQ-015).
    SCHEMA_HISTORY_FILE: ClassVar[tuple[str, str] | None] = ("biz.dfch.specmgr.sysrs", "sysrs_schema_history.md")

    # Redeclared so the default is this type's own SCHEMA_VERSION (a ClassVar on a subclass does not
    # change the base field's default); the generated JSON Schema lists the accepted versions as `enum`
    # (added by `MarkdownFrontmatter`'s model-level `json_schema_extra`).
    version: str = Field(default=SCHEMA_VERSION)

    # feat-189 Phase 120 (C13): redeclare the inherited `status` field (the
    # only way to attach `json_schema_extra` to it) so the generated JSON
    # Schema carries this same closed set as an `enum` key -- schema-level
    # documentation only, in the `MarkdownFrontmatter.created`/`.updated`
    # `pattern`-metadata precedent: pydantic-core never enforces it, and
    # `_validate_status` below remains the sole enforcement point. The
    # default stays the base's own `"draft"`.
    status: str = Field(default=DEFAULT_STATUS, json_schema_extra={"enum": sorted(_ALLOWED_STATUSES)})

    @field_validator("status")
    @classmethod
    def _validate_status(cls, value: str) -> str:
        if value not in _ALLOWED_STATUSES:
            raise ValueError(f"status must be one of {sorted(_ALLOWED_STATUSES)}, got {value!r}")
        return value
