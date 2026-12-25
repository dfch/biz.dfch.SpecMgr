# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""SVG (``svg``) frontmatter, narrowing the generic ``MarkdownFrontmatter`` (REQ-006, REQ-007).

``SvgFrontmatter`` has the fields and rules of every other UUID domain's frontmatter: it is the
same YAML text, held in the specmgr block of the SVG file instead of in front of a markdown body.
It narrows ``type`` to ``Literal["svg"]`` and ``status`` to the closed set
``draft``/``review``/``final``. Two rules are stricter than the shared base, because the
requirement states them for ``svg``:

- ``id`` is mandatory and must be a canonical lowercase UUID (8-4-4-4-12).
- No value may contain the CDATA end marker ``]]>``: specmgr writes the block as one CDATA
  section, and the marker would close it.

This module also owns the ``svg`` status state machine (feat-108-fsm): the
``_STATUS_TRANSITIONS`` table next to ``_ALLOWED_STATUSES``. It is registered with the generic
``set_status`` tool when ``svg`` enters the domain registry, not here.
"""

from __future__ import annotations

import re
from typing import ClassVar, Literal

from pydantic import Field, field_validator, model_validator

from biz.dfch.specmgr.models.md import MarkdownFrontmatter, checked_schema_version
from biz.dfch.specmgr.models.md.frontmatter import DEFAULT_STATUS

from ._util import SCHEMA_COMMENT_VERSION

__all__ = ["CDATA_END", "SvgFrontmatter"]

#: The CDATA end marker. A frontmatter value that contains it cannot be written into the
#: canonical block and is rejected (REQ-006).
CDATA_END = "]]>"

#: The canonical id shape of every UUID domain: lowercase hexadecimal, 8-4-4-4-12.
_UUID_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

#: Fixed, closed set of accepted ``status`` values for ``svg`` documents (REQ-007).
_ALLOWED_STATUSES = frozenset(
    {
        "draft",
        "review",
        "final",
    }
)

#: The authoring form of :data:`_STATUS_TRANSITIONS` (REQ-007): current status -> the allowed
#: next statuses. Exactly ``draft -> review``, ``review -> draft``, ``review -> final`` and
#: ``final -> draft``; ``draft -> final`` is not allowed, and there is no terminal state.
_STATUS_TRANSITIONS_RAW: dict[str, list[str]] = {
    "draft": ["review"],
    "review": ["draft", "final"],
    "final": ["draft"],
}

#: The ``svg`` status state machine (feat-108-fsm, REQ-007), normalized from
#: :data:`_STATUS_TRANSITIONS_RAW` to set semantics: current status -> the allowed target
#: statuses (a ``frozenset`` per entry, the shape
#: ``general.tools._status_fsm._STATUS_TRANSITIONS_BY_TYPE`` requires).
_STATUS_TRANSITIONS: dict[str, frozenset[str]] = {
    current: frozenset(targets) for current, targets in _STATUS_TRANSITIONS_RAW.items()
}

# Program invariants (import-time, feat-108-fsm REQ-001/REQ-003): the machine covers exactly the
# domain's own closed status vocabulary, every target is in the vocabulary, no state is its own
# target, and no state is terminal (REQ-007).
assert set(_STATUS_TRANSITIONS) == _ALLOWED_STATUSES, (
    "_STATUS_TRANSITIONS drifted from svg's own closed status vocabulary _ALLOWED_STATUSES -- every "
    "status must be a key exactly once (feat-108-fsm, REQ-001)"
)
for _current, _targets in _STATUS_TRANSITIONS.items():
    assert _targets <= _ALLOWED_STATUSES, (
        f"_STATUS_TRANSITIONS[{_current!r}] names target status(es) {sorted(_targets - _ALLOWED_STATUSES)} "
        f"outside svg's own closed status vocabulary (feat-108-fsm, REQ-001)"
    )
    assert _current not in _targets, f"_STATUS_TRANSITIONS[{_current!r}] names itself as a target"
    assert _targets, f"_STATUS_TRANSITIONS[{_current!r}] is terminal; svg has no terminal state (feat-275, REQ-007)"


class SvgFrontmatter(MarkdownFrontmatter):
    """SVG (``svg``) frontmatter: ``MarkdownFrontmatter`` narrowed for the ``svg`` document type.

    Parameters
    ----------
    id:
        The document id: mandatory, a canonical lowercase UUID (8-4-4-4-12). No parser, lookup
        or lint check compares it with the file name.
    type:
        Fixed discriminator, always ``"svg"``.
    status:
        One of ``"draft"``, ``"review"``, ``"final"``. Blank or absent defaults to ``"draft"``
        (the base's ``_default_blank_status_to_draft`` validator runs first).
    version:
        The schema version of this doc type, not a revision of the document. On read it must be one of
        the versions the type's schema history (``specmgr://schema-history/svg``) lists for the current
        major; :attr:`SCHEMA_VERSION` is the newest. Mandatory on read; SpecMgr always writes
        :attr:`SCHEMA_VERSION`. DO NOT CHANGE! (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC
        c9bd618f-8cf6-4edf-a759-fd81da4c4919)

    The fields ``created``, ``updated`` and ``classification`` are inherited unchanged from
    :class:`MarkdownFrontmatter`.
    """

    id: str = Field(json_schema_extra={"pattern": _UUID_PATTERN.pattern})  # type: ignore[assignment]

    type: Literal["svg"] = "svg"  # type: ignore

    #: The current schema version of this doc type, declared explicitly; its major is checked against
    #: ``SCHEMA_COMMENT_VERSION`` at import, and it must be the newest entry of its major in the schema
    #: history (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2). ``version`` must be a version
    #: the history lists for this major.
    SCHEMA_VERSION: ClassVar[str] = checked_schema_version("1.0.0", SCHEMA_COMMENT_VERSION)

    #: The packaged schema history of this doc type (``<package>/data/<file name>``), loaded lazily on the
    #: first validation; it lists the accepted versions (feat-326 REQ-012/REQ-015).
    SCHEMA_HISTORY_FILE: ClassVar[tuple[str, str] | None] = ("biz.dfch.specmgr.svg", "svg_schema_history.md")

    # Redeclared so the default is this type's own SCHEMA_VERSION (a ClassVar on a subclass does not
    # change the base field's default); the generated JSON Schema lists the accepted versions as `enum`
    # (added by `MarkdownFrontmatter`'s model-level `json_schema_extra`).
    version: str = Field(default=SCHEMA_VERSION)

    # The feat-189 Phase 120 (C13) precedent: the inherited `status` field is redeclared so the
    # generated JSON Schema carries the closed set as an `enum` key. This is schema-level
    # documentation only; `_validate_status` below is the sole enforcement point.
    status: str = Field(default=DEFAULT_STATUS, json_schema_extra={"enum": sorted(_ALLOWED_STATUSES)})

    @model_validator(mode="before")
    @classmethod
    def _reject_cdata_end(cls, data: object) -> object:
        """Reject any value that contains the CDATA end marker, whatever field holds it."""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and CDATA_END in value:
                    raise ValueError(
                        f"the value of {key!r} contains the CDATA end marker ']]>', which cannot be written into "
                        f"the specmgr block; remove ']]>' from the value"
                    )
        return data

    @field_validator("id")
    @classmethod
    def _validate_id(cls, value: str) -> str:
        if not _UUID_PATTERN.fullmatch(value):
            raise ValueError(
                f"id {value!r} is not a canonical lowercase-hex UUID (8-4-4-4-12); use the id specmgr assigned"
            )
        return value

    @field_validator("status")
    @classmethod
    def _validate_status(cls, value: str) -> str:
        if value not in _ALLOWED_STATUSES:
            raise ValueError(f"status must be one of {sorted(_ALLOWED_STATUSES)}, got {value!r}")
        return value
