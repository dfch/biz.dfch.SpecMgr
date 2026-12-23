# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full decision document (frontmatter + body).

Mirrors `gol.models.v1.document.GolDocument`'s own frontmatter+body pairing.
``DecDocument`` holds no file/id/path information itself -- that lives on
``frontmatter.id``, same convention as ``DecFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``DecFrontmatter`` and ``.content`` as ``Decision.from_text(...)`` separately,
then constructs a ``DecDocument`` from the two already-parsed pieces -- see
``dec/models/v1/parser.py::parse_dec`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Decision
from .frontmatter import DecFrontmatter

__all__ = ["DecDocument"]


class DecDocument(BaseModel):
    """A full decision document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`DecFrontmatter`.
    body:
        The parsed decision sections. See :class:`Decision`.
    """

    frontmatter: DecFrontmatter
    body: Decision
