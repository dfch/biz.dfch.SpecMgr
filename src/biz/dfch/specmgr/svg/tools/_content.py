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
  ``]]>``, a character XML 1.0 does not allow, or a blank value). Until ``svg`` enters the
  domain registry (Phase 130) the type-free primitives are used directly: ``assert_no_traversal``
  and ``assert_uuid`` (what ``validate_id`` composes for a UUID domain), ``assert_language``, and
  an explicit ``resolve_heading_table`` for a non-default language (REQ-019: a language is valid
  for ``svg`` exactly when a packaged heading table exists, although ``svg`` applies no heading
  mapping). Task 130.125 switches them to ``validate_id``/``guard_language``.
- **Content**, raised in the shared channels and returned by the tools as the non-raising
  ``ValidateResult``: :func:`prepare_body` removes one specmgr block from the submitted content
  without reading it and applies the title rules of REQ-012.
"""

from __future__ import annotations

import re

from ...general.models.heading_table import resolve_heading_table
from ...general.tools._path_safety import DEFAULT_LANGUAGE, assert_language, assert_no_traversal, assert_uuid
from ..models.v1 import SvgTitleError
from ..models.v1._block import discard_block, insert_title, locate
from ..models.v1._errors import describe
from ..models.v1._text import normalize_text
from ..models.v1.frontmatter import CDATA_END

__all__ = [
    "check_id",
    "check_id_and_language",
    "check_language",
    "check_title_argument",
    "check_xml_writable",
    "prepare_body",
]

#: A character XML 1.0 does not allow (its ``Char`` production is #x9, #xA, #xD, #x20-#xD7FF,
#: #xE000-#xFFFD and #x10000-#x10FFFF).
_XML_ILLEGAL_CHARACTER = re.compile("[^\t\n\r\x20-퟿-�\U00010000-\U0010ffff]")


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
    assert_language(language)
    if language != DEFAULT_LANGUAGE:
        resolve_heading_table(language)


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
    assert_no_traversal(id_)
    assert_uuid(id_)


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


def prepare_body(content: str, title: str | None, *, fallback_title: str | None = None) -> str:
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
    str
        The body.

    Raises
    ------
    SvgParseError
        A content failure (see above, and the input-form checks of the pre-check and the root).
    """
    assert isinstance(content, str), type(content)
    assert title is None or isinstance(title, str), type(title)
    assert fallback_title is None or isinstance(fallback_title, str), type(fallback_title)

    body = discard_block(content)
    if title is not None:
        result = insert_title(body, title)
        return result
    if locate(body).title is not None:
        result = body
        return result
    if fallback_title is None:
        cause = "the image has no root `title` element (the artifact title) and no `title` parameter was passed"
        fix = (
            "pass the artifact title as the `title` parameter (it is inserted as the root `title`), or add "
            "`<title>...</title>` as a child of the root `svg` element"
        )
        raise SvgTitleError(describe(cause, fix))
    result = insert_title(body, fallback_title)
    return result
