# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full Standard Operating Procedure document (frontmatter + body).

Mirrors `dec.models.v1.document.DecDocument`'s own frontmatter+body pairing.
``SopDocument`` holds no file/id/path information itself -- that lives on
``frontmatter.id``, same convention as ``SopFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``SopFrontmatter`` and ``.content`` as ``Sop.from_text(...)`` separately,
then constructs a ``SopDocument`` from the two already-parsed pieces -- see
``sop/models/v1/parser.py::parse_sop`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Sop
from .frontmatter import SopFrontmatter

__all__ = ["SopDocument"]


class SopDocument(BaseModel):
    """A full Standard Operating Procedure document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`SopFrontmatter`.
    body:
        The parsed SOP sections. See :class:`Sop`.
    """

    frontmatter: SopFrontmatter
    body: Sop
