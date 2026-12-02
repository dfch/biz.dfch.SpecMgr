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

"""Argument checks and body preparation shared by ``create_svg`` and ``adopt_svg`` (feat-275-svg Phase 120).

Two kinds of checks, on two channels (REQ-012, REQ-015, ACC-011):

- **Caller usage**, before any file access, raised as ``ValueError``: the shape of ``id`` and
  ``language`` and the feat-197 rule for them (:func:`check_id_and_language`), and a ``title``
  parameter that cannot be written as XML (:func:`check_title_argument`: the CDATA end marker
  ``]]>``, a character XML 1.0 does not allow, or a blank value). The generic
  ``set_status``/``set_classification`` tools use :func:`check_xml_writable` and
  :func:`check_block_size` (a frontmatter whose specmgr block would exceed
  ``MAX_BLOCK_BYTES``, feat-275 Task 250.110) on the same channel. Since ``svg`` is in the domain
  registry (feat-275 Task 130.125) the registry-aware checks of every other domain are used:
  ``validate_id("svg", ...)`` for the id and ``guard_language("svg", ...)`` for the language
  (REQ-019: a language is valid for ``svg`` exactly when a packaged heading table exists,
  although ``svg`` applies no heading mapping; ``guard_language`` resolves the table for every
  non-default language of a language-aware domain).
- **Content**, raised in the shared channels and returned by the tools as the non-raising
  ``ValidateResult``: :func:`prepare_body` removes one specmgr block from the submitted content
  without reading it and applies the title rules of REQ-012; :func:`validate_body` is the
  ``validate(type="svg", full=False)`` check of a body (REQ-015). Both report every rejection
  with the line of the submitted content, not of the text composed from it (feat-275-svg Task
  190.130, the ``LineMap`` of ``_write.submitted_body``).

``guard_language`` is imported inside :func:`check_language`, not at module level: its module
imports the domain registry, which imports this package's ``_io`` module, and the first import of
any ``svg.tools`` module runs this package's ``__init__`` (every tool, and so this module) -- a
module-level import here would be an import cycle whenever the registry is imported first (the
reason ``_path_safety`` defers its own registry import).
"""

from __future__ import annotations

import re

from ...general.tools._path_safety import DEFAULT_LANGUAGE, validate_id
from ...general.tools._timestamps import now_timestamp
from ...models.md import CURRENT_SCHEMA_VERSION
from ..models.v1 import SvgFrontmatter, SvgTitleError
from ..models.v1._block import insert_title_edit, locate, render_block
from ..models.v1._errors import describe, reported_lines
from ..models.v1._lines import LineMap
from ..models.v1._precheck import ENCODING, MAX_BLOCK_BYTES
from ..models.v1._text import normalize_text
from ..models.v1.frontmatter import _ALLOWED_STATUSES, CDATA_END
from ._paths import SVG_TYPE_NAME
from ._write import compose_document, frontmatter_text, submitted_body

__all__ = [
    "check_block_size",
    "check_id",
    "check_id_and_language",
    "check_language",
    "check_title_argument",
    "check_xml_writable",
    "prepare_body",
    "provisional_frontmatter",
    "validate_body",
]

#: A character XML 1.0 does not allow (its ``Char`` production is #x9, #xA, #xD, #x20-#xD7FF,
#: #xE000-#xFFFD and #x10000-#x10FFFF).
_XML_ILLEGAL_CHARACTER = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def check_xml_writable(name: str, value: str) -> None:
    """Raise ``ValueError`` when ``value`` cannot be written into an ``svg`` file as XML text.

    Parameters
    ----------
    name:
        The parameter name, named in the message.
    value:
        The caller-supplied value.

    Raises
    ------
    ValueError
        ``value`` contains the CDATA end marker ``]]>`` or a character XML 1.0 does not allow.
    """
    assert isinstance(name, str) and name.strip(), name
    assert isinstance(value, str), type(value)

    if CDATA_END in value:
        raise ValueError(
            f"{name} {value!r} contains the CDATA end marker {CDATA_END!r}, which cannot be written into an svg "
            f"file; remove {CDATA_END!r} from the {name}"
        )
    match = _XML_ILLEGAL_CHARACTER.search(value)
    if match is not None:
        raise ValueError(
            f"{name} {value!r} contains the character U+{ord(match.group()):04X}, which XML 1.0 does not allow, so it "
            f"cannot be written into an svg file; remove that character from the {name}"
        )


def provisional_frontmatter(id_: str, status: str | None, classification: str | None) -> SvgFrontmatter:
    """Return the frontmatter a write would carry, built before any file access (feat-275 Task 250.110).

    The caller's values, every field that is read from the stored file only at its written length:
    ``created`` and ``updated`` the current timestamp, ``version`` the current schema version, and,
    when ``status`` is ``None``, the longest status of the closed vocabulary. Used only to measure
    the specmgr block (:func:`check_block_size`); never written.

    Parameters
    ----------
    id_:
        The document id (already checked by ``validate_id``).
    status:
        The new status, or ``None`` when the status is the stored one.
    classification:
        The new classification, or ``None`` when the classification is the stored one or none.

    Returns
    -------
    SvgFrontmatter
        The provisional frontmatter.
    """
    assert isinstance(id_, str), type(id_)
    assert status is None or isinstance(status, str), type(status)
    assert classification is None or isinstance(classification, str), type(classification)

    if status is None:
        status = sorted(_ALLOWED_STATUSES, key=lambda value: (-len(value), value))[0]
    now = now_timestamp()
    result = SvgFrontmatter(
        id=id_.lower(),
        status=status,
        classification=classification,
        created=now,
        updated=now,
        version=CURRENT_SCHEMA_VERSION,
    )
    return result


def check_block_size(frontmatter_: SvgFrontmatter, fix: str) -> None:
    """Raise ``ValueError`` when the specmgr block of ``frontmatter_`` would exceed ``MAX_BLOCK_BYTES``.

    feat-275-svg Task 250.110 (full review G1): the size is the one ``_block.single_block`` measures
    for the canonical block, the block in its written form (``_block.render_block`` over
    :func:`~._write.frontmatter_text`) plus the one line break that precedes it, in UTF-8 bytes. The
    generic ``set_status``/``set_classification`` tools call it before any file access with a
    provisional frontmatter (the caller's values, every other field at its written length) and
    again with the exact new frontmatter before the file is read for the rewrite, so an oversized
    block is a caller-usage error and never an ``SvgBlockError`` raised from inside the write.

    Parameters
    ----------
    frontmatter_:
        The frontmatter to measure (its values already writable as XML, :func:`check_xml_writable`).
    fix:
        The fix the message names.

    Raises
    ------
    ValueError
        The block would be larger than ``MAX_BLOCK_BYTES``.
    """
    assert isinstance(frontmatter_, SvgFrontmatter), type(frontmatter_)
    assert isinstance(fix, str) and fix.strip(), fix

    size = len(("\n" + render_block(frontmatter_text(frontmatter_))).encode(ENCODING))
    if size > MAX_BLOCK_BYTES:
        raise ValueError(
            f"the frontmatter makes the specmgr block {size} bytes, more than the limit of {MAX_BLOCK_BYTES} bytes, "
            f"so it cannot be written into an svg file; {fix}"
        )


def check_title_argument(title: str | None) -> None:
    """Raise ``ValueError`` for a ``title`` parameter that cannot be inserted as the root ``title``.

    Parameters
    ----------
    title:
        The caller-supplied ``title`` parameter, or ``None`` when it was not passed.

    Raises
    ------
    ValueError
        ``title`` is blank, contains ``]]>``, or contains a character XML 1.0 does not allow.
    """
    if title is None:
        return
    assert isinstance(title, str), type(title)

    check_xml_writable("title", title)
    if not normalize_text(title):
        raise ValueError(
            f"title {title!r} is blank; pass the artifact title as text, or omit `title` when the image has a root "
            f"`title` element"
        )


def check_language(language: str) -> None:
    """Raise ``ValueError`` for a ``language`` that is not valid for ``svg``, before any file access (REQ-019).

    Parameters
    ----------
    language:
        The caller-supplied ``language`` parameter.

    Raises
    ------
    ValueError
        ``language`` is not an ISO 639-1-shaped lowercase two-letter code, or a non-default
        ``language`` has no packaged heading-mapping table (the markdown domains' wording).
    """
    # Deferred past module import: an import cycle otherwise (see the module docstring).
    from ...general.tools._language_guard import guard_language  # noqa: PLC0415

    guard_language(SVG_TYPE_NAME, language)


def check_id(id_: str) -> None:
    """Raise ``ValueError`` for an ``id`` that is not a bare canonical UUID, before any file access.

    Parameters
    ----------
    id_:
        The caller-supplied id.

    Raises
    ------
    ValueError
        ``id_`` is empty, carries a path separator or a ``..`` sequence, or is not a canonical
        lowercase-hex UUID (the messages of ``validate_id``).
    """
    validate_id(SVG_TYPE_NAME, id_)


def check_id_and_language(id_: str | None, language: str) -> None:
    """Apply the feat-197 ``id``/``language`` rule of ``create_svg``, before any file access.

    A non-default ``language`` requires the shared ``id`` of the EN source; the default
    language forbids it (a new EN document always gets a fresh id).

    Parameters
    ----------
    id_:
        The caller-supplied ``id``, or ``None``.
    language:
        The caller-supplied ``language``, already checked by :func:`check_language`.

    Raises
    ------
    ValueError
        ``id_`` is missing for a non-default ``language``, given for the default language, or
        not a well-formed id.
    """
    if language != DEFAULT_LANGUAGE:
        if id_ is None:
            raise ValueError(
                f"id is required to create a {language!r} variant: pass the shared id of the existing EN "
                f"source document (a translation reuses its id; no fresh id is assigned)"
            )
        check_id(id_)
    elif id_ is not None:
        raise ValueError(
            f"id {id_!r} can only be given together with a non-default language: a new {DEFAULT_LANGUAGE!r} "
            f"document always gets a freshly assigned id"
        )


def prepare_body(content: str, title: str | None, *, fallback_title: str | None = None) -> tuple[str, LineMap]:
    """Return the body to compose: the content without its block, with the title rules applied (REQ-012).

    1. One specmgr block in ``content`` is removed without reading it; two blocks, or
       ``id="specmgr"`` on another element, are a content failure (REQ-004).
    2. When the body has no root ``title`` element, the ``title`` parameter (or, for
       ``adopt_svg``'s import-again case, the stored document's title in ``fallback_title``) is
       inserted as one, XML-escaped, as the first child of the root; with neither, the content
       fails and the message names the ``title`` parameter.
    3. A ``title`` parameter for a body that already has a root ``title`` is a content failure.

    An empty root ``title`` is left to the full validation of the composed text, which rejects
    it.

    Parameters
    ----------
    content:
        The submitted SVG text.
    title:
        The ``title`` parameter, already checked by :func:`check_title_argument`, or ``None``.
    fallback_title:
        The title to insert when the body has no root ``title`` and ``title`` is ``None``.

    Returns
    -------
    tuple[str, LineMap]
        The body, and the map from its lines to the lines of ``content`` (for
        ``compose_document``'s ``line_map``).

    Raises
    ------
    SvgParseError
        A content failure (see above, and the input-form checks of the pre-check and the root);
        its line is a line of ``content``.
    """
    assert isinstance(content, str), type(content)
    assert title is None or isinstance(title, str), type(title)
    assert fallback_title is None or isinstance(fallback_title, str), type(fallback_title)

    body, line_map = submitted_body(content)
    with reported_lines(line_map):
        inserted = title if title is not None else fallback_title
        if title is None and locate(body).title is not None:
            result_unchanged = (body, line_map)
            return result_unchanged
        if inserted is None:
            cause = "the image has no root `title` element (the artifact title) and no `title` parameter was passed"
            fix = (
                "pass the artifact title as the `title` parameter (it is inserted as the root `title`), or add "
                "`<title>...</title>` as a child of the root `svg` element"
            )
            raise SvgTitleError(describe(cause, fix))
        body_with_title, edit = insert_title_edit(body, inserted)
    result = (body_with_title, line_map.then(edit))
    return result


#: The id of the placeholder frontmatter :func:`validate_body` composes a body with: a canonical
#: UUID that specmgr never assigns (the nil UUID with the version-4 and variant bits set).
_VALIDATE_PLACEHOLDER_ID = "00000000-0000-4000-8000-000000000000"


def validate_body(content: str) -> None:
    """Check ``content`` as an ``svg`` body: the ``validate(type="svg", full=False)`` check (REQ-015).

    One specmgr block in ``content`` is removed without reading it (the rule of REQ-012:
    two blocks, or ``id="specmgr"`` on another element, are a content failure); the body is then
    composed with a fresh placeholder frontmatter and validated in full like every write
    (REQ-008 to REQ-010: input form, security profile, a non-empty root ``title``). The accepted
    set is therefore exactly what ``create_svg`` accepts without a ``title`` parameter. Nothing is
    read from or written to disk.

    Parameters
    ----------
    content:
        The submitted SVG text.

    Raises
    ------
    SvgParseError
        ``content`` is not an acceptable body.
    pydantic.ValidationError
        Never expected (the placeholder frontmatter is valid); part of the shared channels.
    """
    assert isinstance(content, str), type(content)

    body, line_map = submitted_body(content)
    now = now_timestamp()
    placeholder = SvgFrontmatter(
        id=_VALIDATE_PLACEHOLDER_ID,
        type="svg",
        status="draft",
        created=now,
        updated=now,
        version=CURRENT_SCHEMA_VERSION,
    )
    compose_document(body, placeholder, line_map=line_map)
