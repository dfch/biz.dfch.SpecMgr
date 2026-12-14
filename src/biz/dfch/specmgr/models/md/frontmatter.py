# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Generic base frontmatter model shared by every markdown-backed document type.

Per DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29 (REQ-006/Task 4.1 of
``feat-5-md-model-parser``): this is a *base* frontmatter model carrying only
the handful of fields every document type shares. A concrete document type
(e.g. ``uc``/``req``) defines its own frontmatter model that
subclasses :class:`MarkdownFrontmatter` and adds its own fields, narrowing
``type`` to a fixed ``Literal[...]`` value, e.g.::

    from typing import Literal

    class UcFrontmatter(MarkdownFrontmatter):
        type: Literal["uc"] = "uc"
        # ... uc-specific fields ...

This model has no shared base class and no shared validator module -- each document type owns its own frontmatter model.

The ``version`` field is the schema version of the doc type, not a revision of the doc (feat-307, DEC
c9bd618f-8cf6-4edf-a759-fd81da4c4919, amending DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29): each concrete
``<Type>Frontmatter`` derives its ``SCHEMA_VERSION`` from its ``SCHEMA_COMMENT_VERSION`` (``"vN"`` gives
``N.0.0``) and redeclares ``version`` with it as default; on read the value must be exactly that string and the key
must be present, and every SpecMgr write writes it. A wrong, blank, non-string or missing ``version`` is repaired by
hand (only that line); there is no migration tool.

This module has no import dependency on any other document-type package, consistent with ``models.md``'s existing
no-dependency invariant (DEC 832cd6c1-ef8a-4bfc-990e-a610823f61ae).
"""

from __future__ import annotations

import re
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from ._util import (
    blank_to_none,
    default_if_blank,
    version_mismatch_message,
    version_missing_message,
    version_no_frontmatter_message,
)

#: Default ``status`` value when omitted or blank/``None``.
DEFAULT_STATUS = "draft"

#: The validation-context key that marks a frontmatter as *read* from a document
#: (``_frontmatter_parse.parse_frontmatter`` sets it); on read, a missing ``version`` key is an
#: error, while keyword construction on the write path takes the default (feat-307 REQ-002).
READ_CONTEXT_KEY = "read"


def _add_version_to_required(schema: dict[str, Any]) -> None:
    """Append ``version`` to the generated JSON Schema's ``required`` list (feat-307 REQ-007).

    A callable, not a dict: pydantic applies a dict ``json_schema_extra`` with
    ``schema.update(extra)``, which would replace the generated ``required`` list (and drop, e.g.,
    ``SvgFrontmatter``'s ``id``) instead of extending it.
    """
    required = schema.setdefault("required", [])
    assert isinstance(required, list), type(required)
    if "version" not in required:
        required.append("version")


#: The date+time variant accepted for ``created``/``updated`` (feat-146,
#: DEC 8c889262-152b-4b8e-ae2c-75371f7a9edf): ``yyyy-MM-dd`` + (``T`` or
#: space) + ``HH:mm:ss.SSS`` (exactly three millisecond digits), followed by
#: either ``Z`` (UTC) or a signed ``±HH:mm`` offset. The machine-written
#: canonical form is the ``T``-separated one (the MCP is the only writer of
#: frontmatter; ``general.tools._timestamps.format_timestamp`` emits it);
#: the space separator remains accepted so existing space-form values keep
#: parsing until their next write converges them to ``T``. Date-only,
#: six-digit-fraction (microsecond), and timezone-less values all fail this
#: pattern -- ``created``/``updated`` are the two fields that are strictly
#: date+time-only (feat-38-39-41-43-44 D5, retained); the entry-heading
#: aliases of the seven log-entry domains (``tsk``'s ``RecentUpdates``,
#: ``dec``/``sop``/``vcr``/``sysrs``/``txt``'s ``Updates``, ``feat``'s
#: ``Updates``/``DecisionsMade``) enforce this same full date+time fragment
#: as of feat-146 Phase 2, so a date-only value is rejected everywhere, not
#: just here. Supersedes feat-38-39-41-43-44 D5's ``T`` rejection and D4's
#: space-canonical write form.
_DATE_TIME_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\.\d{3}(?:Z|[+-]\d{2}:\d{2})$")


class _AbsentVersion:
    """The private marker that stands for a ``version`` key missing from a frontmatter read from a document.

    ``MarkdownFrontmatter._mark_missing_version_on_read`` puts it under ``version`` (read context
    only) and ``MarkdownFrontmatter._validate_version`` always rejects it, so it never reaches a
    model, ``model_dump`` or a JSON schema. Its ``repr`` is what pydantic's ``input_value`` echo
    shows.
    """

    __slots__ = ("frontmatter_empty",)

    def __init__(self, frontmatter_empty: bool) -> None:
        """Create the marker; ``frontmatter_empty`` is true when the read frontmatter has no key at all."""
        self.frontmatter_empty = frontmatter_empty

    def __repr__(self) -> str:
        result = "<no version key>"
        return result


#: The marker for a read frontmatter that has keys but no ``version`` key.
_VERSION_KEY_MISSING = _AbsentVersion(frontmatter_empty=False)

#: The marker for a read frontmatter that is missing or empty (no key at all).
_FRONTMATTER_EMPTY = _AbsentVersion(frontmatter_empty=True)


class MarkdownFrontmatter(BaseModel):
    """The core YAML frontmatter fields shared by every markdown document type.

    Parameters
    ----------
    id:
        The specmgr-assigned document identifier (a server-generated
        identifier string), used to resolve ``id -> file path``. Optional,
        defaults to ``None`` so existing/hand-authored files without one
        still parse; they are just not addressable via id-based tools until
        one is assigned.
    type:
        The document-type discriminator (e.g. ``"uc"``, ``"req"``).
        Mandatory with no default on this base model -- every concrete
        document type must supply its own fixed value, typically by
        overriding this field as ``Literal["..."] = "..."`` in its own
        frontmatter subclass. This lets a generic loader read ``type``
        alone from a raw frontmatter block to decide which concrete
        subclass to validate the rest of the block against, without
        needing to know that beforehand. Must not be blank.
    created:
        Free-form date/timestamp the document was first created. Optional.
        The required shape is ``yyyy-MM-dd`` + (``T`` or space) +
        ``HH:mm:ss.SSS`` + ``Z``/``±HH:mm``; the machine-written canonical
        form is the ``T``-separated one (the MCP is the only writer of
        frontmatter). The generated JSON Schema carries a ``pattern`` key
        (derived from :data:`_DATE_TIME_PATTERN`, the same regex
        :meth:`_validate_date_time_format` enforces at runtime) documenting
        that shape -- this is schema-level documentation only, added via
        ``json_schema_extra`` rather than ``Field(pattern=...)`` so that
        pydantic-core does not itself enforce the pattern (which would fire
        before, and mask the message of, :meth:`_validate_date_time_format`).
    updated:
        Free-form date/timestamp the document was last updated. Optional.
        Carries the same schema-level ``pattern`` documentation as
        ``created`` (see above).
    status:
        Free-form lifecycle status. Defaults to ``"draft"`` -- both when
        the key is absent entirely and when it is present but blank (e.g. a
        template shipping a placeholder ``status:`` with nothing after the
        colon, which YAML parses as ``None``, not an absent key).
        Deliberately not restricted to a fixed set of values here: different
        document types may have different valid status vocabularies, and a
        subclass is free to add its own stricter validator.
    version:
        The schema version of the doc type, not a revision of the doc (DEC
        c9bd618f-8cf6-4edf-a759-fd81da4c4919). Must be exactly the class's
        :attr:`SCHEMA_VERSION`; a different, blank or non-string value is
        rejected. Defaults to :attr:`SCHEMA_VERSION` on the write path; on
        read (the ``read`` validation context set by ``parse_frontmatter``)
        a missing ``version`` key is rejected. Each ``<Type>Frontmatter``
        redeclares this field with its own ``SCHEMA_VERSION`` as default.
    classification:
        Free-text classification label for the document -- e.g. a security
        classification, a business-confidentiality level, or a
        project-specific taxonomy. Optional, defaults to ``None`` so every
        existing document without this key keeps parsing unchanged.
        Deliberately not restricted to a fixed set of values -- specmgr
        imposes no single classification scheme; blank/whitespace-only
        input normalizes to ``None``, same as ``created``/``updated``.
    """

    #: The schema version of this frontmatter's doc type (DEC c9bd618f). Each
    #: ``<Type>Frontmatter`` overrides it with the value derived from its own
    #: ``SCHEMA_COMMENT_VERSION`` and redeclares ``version`` with it as default.
    SCHEMA_VERSION: ClassVar[str] = "1.0.0"

    model_config = ConfigDict(json_schema_extra=_add_version_to_required)

    id: str | None = None
    type: str
    created: str | None = Field(default=None, json_schema_extra={"pattern": _DATE_TIME_PATTERN.pattern})
    updated: str | None = Field(default=None, json_schema_extra={"pattern": _DATE_TIME_PATTERN.pattern})
    status: str = DEFAULT_STATUS
    version: str = SCHEMA_VERSION
    classification: str | None = None

    @field_validator("type")
    @classmethod
    def _validate_type_non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("type must not be blank")
        return value

    @model_validator(mode="before")
    @classmethod
    def _mark_missing_version_on_read(cls, data: Any, info: ValidationInfo) -> Any:
        """Mark a frontmatter read from a document without a ``version`` key (feat-307 REQ-002).

        Runs only with the ``read`` validation context, which ``parse_frontmatter`` sets; keyword
        construction on the write path has no context and takes :attr:`SCHEMA_VERSION`. It does not
        raise: it puts a private :class:`_AbsentVersion` marker under ``version``, so
        :meth:`_validate_version` reports the missing key as an error of the field ``version``
        (``loc=('version',)``) and pydantic still validates, and reports, every other field in the
        same pass. The marker is always rejected, so it never reaches a model.
        """
        context = info.context
        if isinstance(context, dict) and context.get(READ_CONTEXT_KEY) and isinstance(data, dict):
            if "version" not in data:
                marker = _FRONTMATTER_EMPTY if not data else _VERSION_KEY_MISSING
                result = {**data, "version": marker}
                return result
        return data

    @field_validator("version", mode="before")
    @classmethod
    def _validate_version(cls, value: object) -> object:
        """Require exactly :attr:`SCHEMA_VERSION` (feat-307 REQ-002).

        ``mode="before"`` so a blank (``None``) or non-string value gets the version message, not
        pydantic's generic string type error, and so the :class:`_AbsentVersion` marker of
        :meth:`_mark_missing_version_on_read` gets the missing-key message (or, for a frontmatter
        that is missing or empty, the message that names the missing block).
        """
        if isinstance(value, _AbsentVersion):
            if value.frontmatter_empty:
                raise ValueError(version_no_frontmatter_message(cls.SCHEMA_VERSION))
            raise ValueError(version_missing_message(cls.SCHEMA_VERSION))
        if not (isinstance(value, str) and value == cls.SCHEMA_VERSION):
            raise ValueError(version_mismatch_message(cls.SCHEMA_VERSION, value))
        return value

    @field_validator("status", mode="before")
    @classmethod
    def _default_blank_status_to_draft(cls, value: object) -> object:
        return default_if_blank(value, DEFAULT_STATUS)

    @field_validator("created", "updated", "classification", mode="before")
    @classmethod
    def _optional_blank_to_none(cls, value: str | None) -> str | None:
        return blank_to_none(value)

    @field_validator("created", "updated", mode="after")
    @classmethod
    def _validate_date_time_format(cls, value: str | None) -> str | None:
        """Reject any non-``None`` ``created``/``updated`` value that isn't the date+time variant (feat-146).

        Runs after :meth:`_optional_blank_to_none` (mode="before" validators
        on a class run before mode="after" validators on the same class),
        so this validator only ever sees ``None`` or an already-non-blank
        string. ``None`` passes through unchanged; any other value must
        :func:`re.fullmatch` :data:`_DATE_TIME_PATTERN` -- date-only,
        six-digit-fraction (microsecond), and timezone-less values are all
        rejected here; both the ``T`` and the space separator are accepted
        (the machine-written canonical form is the ``T`` one).
        """
        if value is None:
            return value
        if not _DATE_TIME_PATTERN.fullmatch(value):
            raise ValueError(
                f"created/updated {value!r} must be the date+time variant "
                f"'yyyy-MM-dd' + 'T' or space + 'HH:mm:ss.SSS' followed by 'Z' or a signed '+HH:mm'/'-HH:mm' offset"
            )
        return value
