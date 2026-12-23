# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full goal document (frontmatter + body).

Mirrors `req.models.v1.document.ReqDocument`/`prb.models.v1.document.PrbDocument`'s
own frontmatter+body pairing. ``GolDocument`` holds no file/id/path information
itself -- that lives on ``frontmatter.id``, same convention as
``GolFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``GolFrontmatter`` and ``.content`` as ``Goal.from_text(...)`` separately, then
constructs a ``GolDocument`` from the two already-parsed pieces -- see
``gol/models/v1/parser.py::parse_gol`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Goal
from .frontmatter import GolFrontmatter

__all__ = ["GolDocument"]


class GolDocument(BaseModel):
    """A full goal document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`GolFrontmatter`.
    body:
        The parsed goal sections. See :class:`Goal`.
    """

    frontmatter: GolFrontmatter
    body: Goal
