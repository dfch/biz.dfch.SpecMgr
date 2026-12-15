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

"""Compose, validate and write an ``svg`` document (feat-275-svg Phase 120, REQ-005).

Every write of an ``svg`` document has the same three steps, and this module is the one place
that does them, for ``create_svg``, ``adopt_svg`` and the generic tools' ``svg`` adapters
(``set_status`` and ``set_classification`` since feat-275 Phase 140, through
:func:`recompose_stored`; ``update`` and ``edit`` since Phase 150, through :func:`compose_body`):

1. :func:`frontmatter_text` serializes the frontmatter exactly as the markdown domains do
   (``python-frontmatter``'s YAML handler over ``model_dump()``, ``set.tools._write``), so the
   YAML in the specmgr block is the same text a markdown document carries.
2. :func:`compose_document` puts the block, in its one canonical form, into the body
   (``_block.compose_edit``: the first child of the root, preceded by one line break) and validates
   the complete new text in full with ``parse_svg`` (REQ-009, REQ-010). A failure raises in the
   shared channels (``SvgParseError``, ``pydantic.ValidationError``, ``yaml.YAMLError``) and
   nothing is written.
3. :func:`write_svg_file` replaces the file. The text is written with the markdown domains'
   ``write_text(text, encoding="utf-8")`` (so line endings are handled identically), into a
   temporary file next to the target that is then renamed over it with ``os.replace``: a reader
   never sees a half-written image, and a write that fails leaves the old file in place. The
   temporary name does not end in ``.svg``, so no listing ever picks it up.

:func:`recompose_stored` is the block-only rewrite of a stored document (feat-275 Task 140.100,
REQ-005, REQ-015): it re-reads the stored file, splits it into its block and its body, and composes
the unchanged body with a new frontmatter (step 2). The body is therefore never re-rendered: P2 of
REQ-005 holds character for character, and a block that another tool rewrote (escaped text,
another position, pretty-printed) is put into the canonical form by this write.

:func:`compose_body` is step 2 with the P1 check, for a new body (the generic ``update`` and ``edit``
tools' ``svg`` adapters, feat-275 Tasks 150.100 and 150.110), and :func:`stored_body` is the body of
a stored file, the text those two tools address (the text ``get_svg(raw=True)`` returns).

**The caller's lines (feat-275 Task 190.130).** A rejection names the line of the text the caller
submitted, not of the composed text: :func:`submitted_body` removes one block from submitted
content and returns the :class:`~..models.v1._lines.LineMap` of that removal, the content tools
extend it by the inserted root ``title``, and :func:`compose_document` checks the body and the
composed text inside ``reported_lines`` with the map extended by the inserted block.

**One read (Task 190.170).** :func:`stored_body` reads the stored file once and validates exactly
that text through the cache before it splits it, so a file that changed after the caller's lookup
is the non-raising ``ParseFailureResult`` (its ``error`` the ``list_svg`` failed row's), never a
bare ``SvgParseError``.
"""

from __future__ import annotations

import os
from pathlib import Path

import frontmatter

from ...general.models import ParseFailureResult
from ...general.models.validate_result import _CAUGHT_EXCEPTIONS
from ..models.v1 import SvgDocument, SvgFrontmatter, parse_svg
from ..models.v1._block import compose_edit, discard_block_edit, split
from ..models.v1._errors import reported_lines
from ..models.v1._lines import LineMap
from ._cache import read_svg_text

__all__ = [
    "compose_body",
    "compose_document",
    "frontmatter_text",
    "recompose_stored",
    "stored_body",
    "submitted_body",
    "write_svg_file",
]

_TEMPORARY_PREFIX = "."
_TEMPORARY_SUFFIX = ".tmp"


def frontmatter_text(frontmatter_: SvgFrontmatter) -> str:
    """Serialize ``frontmatter_`` as the ``---`` delimited YAML text of the specmgr block.

    Parameters
    ----------
    frontmatter_:
        The already-constructed, already-validated frontmatter.

    Returns
    -------
    str
        The ``---`` delimited YAML, without whitespace around it (the form
        ``_block.render_block`` takes).
    """
    assert isinstance(frontmatter_, SvgFrontmatter), type(frontmatter_)

    # The type's schema version is always written, whatever the object holds (feat-307, DEC c9bd618f).
    post = frontmatter.Post(content="", **(frontmatter_.model_dump() | {"version": type(frontmatter_).SCHEMA_VERSION}))
    result = frontmatter.dumps(post).strip()
    return result


def submitted_body(content: str) -> tuple[str, LineMap]:
    """Return the body of submitted content (one specmgr block removed unread) and the map of its lines.

    Parameters
    ----------
    content:
        The submitted SVG text (``create_svg``/``adopt_svg``/``update``/``validate`` content, or
        the result of an ``edit`` or of an ``update`` line-range splice).

    Returns
    -------
    tuple[str, LineMap]
        The body and the :class:`~..models.v1._lines.LineMap` from the body's lines to the lines
        of ``content``.

    Raises
    ------
    SvgParseError
        As ``_block.discard_block_edit`` (its lines are lines of ``content``).
    """
    assert isinstance(content, str), type(content)

    body, edit = discard_block_edit(content)
    result = (body, LineMap().then(edit))
    return result


def compose_document(
    body: str, frontmatter_: SvgFrontmatter, *, line_map: LineMap | None = None
) -> tuple[str, SvgDocument]:
    """Compose the complete file text from ``body`` and ``frontmatter_`` and validate it in full.

    Parameters
    ----------
    body:
        The body: the text of an ``svg`` file without a specmgr block.
    frontmatter_:
        The frontmatter to write into the block.
    line_map:
        The map from the lines of ``body`` to the lines of the caller's text (see
        :func:`submitted_body`); ``None`` when ``body`` is the caller's text. Every rejection
        names a line of the caller's text.

    Returns
    -------
    tuple[str, SvgDocument]
        The complete file text and the document ``parse_svg`` parsed from it.

    Raises
    ------
    SvgParseError
        The composed text is not accepted (input form, security profile, root ``title``).
    pydantic.ValidationError
        A frontmatter value fails validation when the text is parsed back.
    yaml.YAMLError
        The frontmatter cannot be read back (never expected for a serialized model).
    """
    assert isinstance(body, str), type(body)
    assert isinstance(frontmatter_, SvgFrontmatter), type(frontmatter_)
    assert line_map is None or isinstance(line_map, LineMap), type(line_map)

    body_map = LineMap() if line_map is None else line_map
    with reported_lines(body_map):
        text, edit = compose_edit(body, frontmatter_text(frontmatter_))
    with reported_lines(body_map.then(edit)):
        doc = parse_svg(text)
    # The parsed-back block holds exactly the written frontmatter: ``frontmatter_`` with the type's
    # schema version (the write override of ``frontmatter_text``, feat-307).
    written = frontmatter_.model_copy(update={"version": type(frontmatter_).SCHEMA_VERSION})
    assert doc.frontmatter.model_dump() == written.model_dump(), (doc.frontmatter, written)
    result = (text, doc)
    return result


def recompose_stored(path: Path, frontmatter_: SvgFrontmatter, id_: str) -> str | ParseFailureResult:
    """Return the new text of the stored file at ``path``: its body unchanged, ``frontmatter_`` in the block.

    The file is read once like every read surface (``read_text(encoding="utf-8")``), split into
    its block and its body (:func:`stored_body`), and the body is composed with ``frontmatter_``
    and validated in full (:func:`compose_document`). The old block is discarded whatever form it
    had; the body is not changed by one character (REQ-005 P2). Nothing is written.

    Parameters
    ----------
    path:
        The stored file of an existing ``svg`` document (already resolved and confined by the
        caller, inside the document lock).
    frontmatter_:
        The new frontmatter, already constructed and validated.
    id_:
        The document's id, for the ``ParseFailureResult``.

    Returns
    -------
    str | ParseFailureResult
        The complete new file text, for :func:`write_svg_file`; or, when the stored file no longer
        parses (it changed after the caller read it), the non-raising ``ParseFailureResult``.

    Raises
    ------
    SvgParseError
        The composed text is not accepted.
    pydantic.ValidationError
        A frontmatter value fails validation when the composed text is parsed back.
    yaml.YAMLError
        The frontmatter cannot be read back (never expected for a serialized model).
    """
    assert isinstance(path, Path), type(path)
    assert isinstance(frontmatter_, SvgFrontmatter), type(frontmatter_)

    body = stored_body(path, id_)
    if isinstance(body, ParseFailureResult):
        return body
    result = compose_body(body, frontmatter_)
    return result


def stored_body(path: Path, id_: str) -> str | ParseFailureResult:
    """Return the body of the stored file at ``path``: its text without the specmgr block (REQ-003).

    The file is read once like every read surface (``read_text(encoding="utf-8")``), that text is
    validated through the cache (``_cache.read_svg_text``) and then split with ``_block.split``;
    the result is the text ``get_svg(raw=True)`` returns, so the generic ``update`` tool's
    coordinates and the generic ``edit`` tool's ``old_str`` address exactly this text and never
    the block.

    Parameters
    ----------
    path:
        The stored file of an existing ``svg`` document (already resolved and confined by the
        caller, inside the document lock).
    id_:
        The document's id, for the ``ParseFailureResult``.

    Returns
    -------
    str | ParseFailureResult
        The body; or, when the file no longer parses (it changed after the caller's lookup), the
        non-raising ``ParseFailureResult`` whose ``error`` is the ``list_svg`` failed row's; a file
        that is no longer valid UTF-8 is a ``ParseFailureResult`` whose ``error`` is the text of
        the ``UnicodeDecodeError`` (Task 200.130).
    """
    assert isinstance(path, Path), type(path)
    assert isinstance(id_, str), type(id_)

    try:
        # Inside the failure channel: a file that became undecodable after the caller's lookup is a
        # parse failure too, never a bare `UnicodeDecodeError` (feat-275-svg Task 200.130, review 2 S3).
        text = path.read_text(encoding="utf-8")
        read_svg_text(path, text)
    except (*_CAUGHT_EXCEPTIONS, UnicodeDecodeError) as error:
        result_failure = ParseFailureResult(error=str(error), path=str(path.resolve()), id=id_)
        return result_failure
    _stored_frontmatter, result = split(text)
    return result


def compose_body(body: str, frontmatter_: SvgFrontmatter, *, line_map: LineMap | None = None) -> str:
    """Return the complete file text of ``body`` with ``frontmatter_`` in the canonical block, validated in full.

    :func:`compose_document` plus the stronger P1 check of REQ-005: the composed text parses back to
    exactly ``frontmatter_`` (not only to the same ``id``). Nothing is written.

    Parameters
    ----------
    body:
        The body: the text of an ``svg`` file without a specmgr block.
    frontmatter_:
        The frontmatter to write into the block, already constructed and validated.
    line_map:
        The map from the lines of ``body`` to the lines of the caller's text (see
        :func:`submitted_body`); ``None`` when ``body`` is the caller's text.

    Returns
    -------
    str
        The complete new file text, for :func:`write_svg_file`.

    Raises
    ------
    SvgParseError
        The composed text is not accepted (input form, security profile, root ``title``, a block
        inside ``body``).
    pydantic.ValidationError
        A frontmatter value fails validation when the composed text is parsed back.
    yaml.YAMLError
        The frontmatter cannot be read back (never expected for a serialized model).
    AssertionError
        The composed text does not give back ``frontmatter_`` (REQ-005 P1).
    """
    assert isinstance(body, str), type(body)
    assert isinstance(frontmatter_, SvgFrontmatter), type(frontmatter_)

    text, doc = compose_document(body, frontmatter_, line_map=line_map)
    assert doc.frontmatter == frontmatter_, "the composed block does not give back the frontmatter (REQ-005 P1)"
    result = text
    return result


def write_svg_file(path: Path, text: str) -> None:
    """Replace the file at ``path`` with ``text`` (see the module docstring for the temporary file).

    Parameters
    ----------
    path:
        The destination file path; its directory exists.
    text:
        The complete, already validated file text (from :func:`compose_document`).
    """
    assert isinstance(path, Path), type(path)
    assert isinstance(text, str), type(text)

    temporary = path.with_name(f"{_TEMPORARY_PREFIX}{path.name}{_TEMPORARY_SUFFIX}")
    try:
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
