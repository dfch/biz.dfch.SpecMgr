# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Set (SET) frontmatter, narrowing `feat-5-md-model-parser`'s generic `MarkdownFrontmatter`.

Mirrors the pattern established by `txt/models/v1/frontmatter.py::TxtFrontmatter`:
a subtype of `MarkdownFrontmatter` that restricts `type` to a fixed
``Literal["set"]`` and narrows the free-form ``status`` to SET's own closed
four-value set ``draft``/``progress``/``done``/``review`` -- the SET-specific
lifecycle (a bundle under review is a distinct state from one in work, unlike
the deliberately lighter TXT three-value set). See
`.specmgr/feat/feat-173-req-iso29148-level-set/README.md` (the 2026-11-01
Decisions Made entry) for the full rationale.

This module also owns the set status state machine (feat-108-fsm, GitHub
issue #108): the ``_STATUS_TRANSITIONS`` table, next to
``_ALLOWED_STATUSES``, enforced by the generic ``set_status`` tool
post-load/pre-write (REQ-001/REQ-002).
"""

from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import Field, field_validator

from biz.dfch.specmgr.models.md import MarkdownFrontmatter, checked_schema_version
from biz.dfch.specmgr.models.md.frontmatter import DEFAULT_STATUS

from ._util import SCHEMA_COMMENT_VERSION

#: Fixed, closed set of accepted ``status`` values for set documents:
#: ``draft`` (not started), ``progress`` (in work), ``done`` (finished),
#: ``review`` (under review). SET-specific: a convenience bundle has a
#: distinct review state (someone checking the bundled items), unlike the
#: deliberately lighter TXT three-value set.
_ALLOWED_STATUSES = frozenset(
    {
        "draft",
        "progress",
        "done",
        "review",
    }
)

#: The authoring form of :data:`_STATUS_TRANSITIONS` (feat-108-fsm, GitHub issue #108, REQ-007):
#: the set status state machine as a plain mapping of current status to a list of the
#: allowed next statuses. The machine is cycling-friendly (``progress`` may return to
#: ``draft``, ``review`` may return to ``progress``, ``done`` may return to ``progress`` or
#: ``review``); this domain has no terminal state (every current status carries at least one
#: allowed target).
_STATUS_TRANSITIONS_RAW: dict[str, list[str]] = {
    "draft": ["progress", "review"],
    "progress": ["review", "done", "draft"],
    "review": ["done", "progress"],
    "done": ["progress", "review"],
}

#: The set status state machine (feat-108-fsm, GitHub issue #108, REQ-001/REQ-002),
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
    "_STATUS_TRANSITIONS drifted from set's own closed status vocabulary _ALLOWED_STATUSES -- every "
    "status must be a key exactly once (feat-108-fsm, REQ-001)"
)
for _current, _targets in _STATUS_TRANSITIONS.items():
    assert _targets <= _ALLOWED_STATUSES, (
        f"_STATUS_TRANSITIONS[{_current!r}] names target status(es) {sorted(_targets - _ALLOWED_STATUSES)} "
        f"outside set's own closed status vocabulary (feat-108-fsm, REQ-001)"
    )


class SetFrontmatter(MarkdownFrontmatter):
    """Set (SET) frontmatter: `MarkdownFrontmatter` narrowed for the ``set`` document type.

    Parameters
    ----------
    type:
        Fixed discriminator, always ``"set"``. Narrows the base's mandatory,
        default-less ``str`` field to a ``Literal["set"] = "set"``, so a document
        omitting ``type`` entirely still parses as a set document.
    status:
        One of ``"draft"``, ``"progress"``, ``"done"``, ``"review"``. Narrows
        the base's free-form ``str = "draft"`` default to this closed
        four-value set. Blank/absent still defaults to ``"draft"`` (inherited
        from the base's ``_default_blank_status_to_draft`` validator, which
        runs before this one).
    version:
        The schema version of this doc type, not a revision of the document. On read it must be one of
        the versions the type's schema history (``specmgr://schema-history/set``) lists for the current
        major; :attr:`SCHEMA_VERSION` is the newest. Mandatory on read; SpecMgr always writes
        :attr:`SCHEMA_VERSION`. DO NOT CHANGE! (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC
        c9bd618f-8cf6-4edf-a759-fd81da4c4919)

    All other fields (``id``, ``created``, ``updated``,
    ``classification``) are inherited unchanged from
    :class:`MarkdownFrontmatter`.
    """

    type: Literal["set"] = "set"  # type: ignore

    #: The current schema version of this doc type, declared explicitly; its major is checked against
    #: ``SCHEMA_COMMENT_VERSION`` at import, and it must be the newest entry of its major in the schema
    #: history (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2). ``version`` must be a version
    #: the history lists for this major.
    SCHEMA_VERSION: ClassVar[str] = checked_schema_version("1.0.0", SCHEMA_COMMENT_VERSION)

    #: The packaged schema history of this doc type (``<package>/data/<file name>``), loaded lazily on the
    #: first validation; it lists the accepted versions (feat-326 REQ-012/REQ-015).
    SCHEMA_HISTORY_FILE: ClassVar[tuple[str, str] | None] = ("biz.dfch.specmgr.set", "set_schema_history.md")

    # Redeclared so the default is this type's own SCHEMA_VERSION (a ClassVar on a subclass does not
    # change the base field's default); the generated JSON Schema lists the accepted versions as `enum`
    # (added by `MarkdownFrontmatter`'s model-level `json_schema_extra`).
    version: str = Field(default=SCHEMA_VERSION)

    # feat-189 Phase 120 (C13) precedent: redeclare the inherited `status`
    # field (the only way to attach `json_schema_extra` to it) so the
    # generated JSON Schema carries this same closed set as an `enum` key --
    # schema-level documentation only: pydantic-core never enforces it, and
    # `_validate_status` below remains the sole enforcement point. The
    # default stays the base's own `"draft"`.
    status: str = Field(default=DEFAULT_STATUS, json_schema_extra={"enum": sorted(_ALLOWED_STATUSES)})

    @field_validator("status")
    @classmethod
    def _validate_status(cls, value: str) -> str:
        if value not in _ALLOWED_STATUSES:
            raise ValueError(f"status must be one of {sorted(_ALLOWED_STATUSES)}, got {value!r}")
        return value
