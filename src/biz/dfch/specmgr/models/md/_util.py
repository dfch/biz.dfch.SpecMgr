# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared, private validation helpers for the ``models.md`` subpackage.

Per DEC bc5e18ad-6bbf-4265-bae4-3e34984a2d29, ``models.md`` owns its own small validator helpers;
the schema version helpers follow DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 (amending DEC
c9bd618f-8cf6-4edf-a759-fd81da4c4919).
"""

from __future__ import annotations

import re

from pydantic import ValidationError

from .schema_history import parse_schema_version

#: The shape of a ``SCHEMA_COMMENT_VERSION`` token, ``"v"`` followed by the major version.
_SCHEMA_TOKEN_PATTERN = re.compile(r"^v(?P<major>[1-9][0-9]*)$")

#: The signature of a version newer than the running SpecMgr knows (a newer major, or a newer minor of the
#: current major); frozen by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 (feat-326 REQ-013). Every message of
#: this case starts with it.
VERSION_NEWER_SIGNATURE = "written with a newer schema version"

#: The signature of every other version error (missing, blank, not a string, not ``<major>.<minor>.0``, an
#: older major, or a version of the current major that the history does not list); frozen by DEC
#: e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 (feat-326 REQ-013). Every message of this case starts with it.
VERSION_HISTORY_SIGNATURE = "not a version in the schema history"

#: The URI prefix of the schema history resource; the history message names ``<prefix><type>``.
SCHEMA_HISTORY_URI_PREFIX = "specmgr://schema-history/"


def checked_schema_version(version: str, token: str) -> str:
    """Return a doc type's explicit current schema version after checking it against its schema token.

    Replaces feat-307's ``schema_version_from_token`` (DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC
    c9bd618f-8cf6-4edf-a759-fd81da4c4919): the version is declared explicitly per type, since a minor
    bump does not change the ``SCHEMA_COMMENT_VERSION`` token (``vN``), and only its major is tied to the
    token. Each ``<Type>Frontmatter`` calls this once at class definition, so a mismatch fails at import.

    Parameters
    ----------
    version:
        The type's current schema version, ``<major>.<minor>.0`` (no patch level, no leading zero).
    token:
        The ``SCHEMA_COMMENT_VERSION`` token of the doc type, ``"v"`` followed by a major of at least 1
        without a leading zero (e.g. ``"v1"``, ``"v2"``, ``"v10"``).

    Returns
    -------
    str
        ``version`` unchanged.

    Raises
    ------
    ValueError
        ``token`` is not of the shape ``v<major>``, ``version`` breaks the ``<major>.<minor>.0`` grammar, or
        the major of ``version`` is not the major of ``token``.
    """
    match = _SCHEMA_TOKEN_PATTERN.fullmatch(token) if isinstance(token, str) else None
    if match is None:
        raise ValueError(
            f"schema comment version token must match 'v<major>' (major >= 1, no leading zero), got {token!r}"
        )
    major, _minor = parse_schema_version(version)
    if major != int(match.group("major")):
        raise ValueError(f"schema version {version!r} does not have the major of the schema token {token!r}")
    result = version
    return result


def _history_head(expected: str, doc_type: str) -> str:
    """The signature, the expected version and the URI that start every history message."""
    result = f"{VERSION_HISTORY_SIGNATURE}: expected {expected!r}, {SCHEMA_HISTORY_URI_PREFIX}{doc_type}; "
    return result


def version_history_message(expected: str, doc_type: str, found: object) -> str:
    """Return the validator text for a ``version`` value of the history case (REQ-013 cases 1 and 3).

    The signature, the expected (current) version, the schema history URI and the fix come first and the
    found value (``!r``, so a value with line breaks stays on one line) last, so the 300-character cap of
    ``ValidateResult`` can cut only the tail. The text is frozen by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2.
    """
    assert isinstance(expected, str) and expected, expected
    assert isinstance(doc_type, str) and doc_type, doc_type

    result = f"{_history_head(expected, doc_type)}set only this line, validate, convert if invalid. Found {found!r}"
    return result


def version_missing_message(expected: str, doc_type: str) -> str:
    """Return the validator text for a frontmatter that is read without a ``version`` key (history case).

    The error is an error of the field ``version`` (the enrichment prefix names the doc type and
    ``field 'version'``, but no line, since the key has none). Frozen by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2.
    """
    assert isinstance(expected, str) and expected, expected
    assert isinstance(doc_type, str) and doc_type, doc_type

    result = (
        f"{_history_head(expected, doc_type)}add only this line, validate, convert if invalid. Found no version key"
    )
    return result


def version_no_frontmatter_message(expected: str, doc_type: str) -> str:
    """Return the validator text for a document read with a missing or empty frontmatter (history case).

    A ``version:`` line alone, without the ``---`` delimiters, is not a frontmatter block, so the text tells
    the reader to add the whole block. Frozen by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 (shortened by three
    characters in feat-326 Phase 190, I1, for a margin under the 300-character cap).
    """
    assert isinstance(expected, str) and expected, expected
    assert isinstance(doc_type, str) and doc_type, doc_type

    result = (
        f"{_history_head(expected, doc_type)}add a top '---' block with version, validate, convert if invalid. "
        "Found no frontmatter"
    )
    return result


def version_newer_message(expected: str, found: object) -> str:
    """Return the validator text for a version newer than the running SpecMgr knows (REQ-013 case 2).

    Either a newer SpecMgr wrote the document (upgrade, touch nothing) or the version was raised by hand
    (ask the user; on confirmation set the line to the current version). Frozen by DEC
    e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2.
    """
    assert isinstance(expected, str) and expected, expected

    result = (
        f"{VERSION_NEWER_SIGNATURE}: upgrade SpecMgr, edit nothing; if raised by hand, ask the user, "
        f"then set this line to {expected!r}. Found {found!r}"
    )
    return result


class SchemaVersionNewerError(ValueError):
    """The version validator's error for a version newer than the running SpecMgr knows (REQ-013 case 2).

    A plain ``ValueError`` subclass, so pydantic renders it exactly like the other version errors (the text,
    :func:`version_newer_message`, is unchanged); its type is what lets ``specmgr lint`` and ``adopt_svg``
    recognise the newer case structurally, through :func:`is_schema_version_newer`, without matching text
    (feat-326 REQ-014).
    """


def is_schema_version_newer(error: BaseException) -> bool:
    """Return whether ``error`` is, or was caused by, a :class:`SchemaVersionNewerError` (feat-326 REQ-014).

    Walks ``error`` and its ``__cause__``/``__context__`` chain: the parse paths re-raise the enriched
    ``ValidationError`` (and the tool wrapping) ``from`` the original one, whose line error keeps the raised
    exception in its ``ctx["error"]``. A failure reconstructed by the read cache has no chain, so a caller
    that needs the answer parses the text itself (``specmgr lint`` and ``adopt_svg`` do).
    """
    assert isinstance(error, BaseException), type(error)

    result = False
    seen: set[int] = set()
    pending: list[BaseException | None] = [error]
    while pending and not result:
        current = pending.pop()
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        result = isinstance(current, SchemaVersionNewerError)
        if not result and isinstance(current, ValidationError):
            result = any(
                isinstance((detail.get("ctx") or {}).get("error"), SchemaVersionNewerError)
                for detail in current.errors()
            )
        pending.extend((current.__cause__, current.__context__))
    return result


def blank_to_none(value: str | None) -> str | None:
    """Normalize a blank/whitespace-only string to ``None``.

    Used by optional frontmatter fields (``created``, ``updated``) so that
    "absent" and "whitespace-only" are treated as the same state.
    """
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return value


def default_if_blank(value: object, default: str) -> object:
    """Normalize a blank/whitespace-only (or ``None``) value to ``default``.

    Used as a ``mode="before"`` validator for mandatory-but-defaulted string
    fields (``MarkdownFrontmatter.status``) so an explicit but empty YAML key
    is treated the same as the key being absent entirely, rather than
    reaching the field's own validation with a blank value.
    """
    if value is None:
        return default
    if isinstance(value, str) and not value.strip():
        return default
    return value
