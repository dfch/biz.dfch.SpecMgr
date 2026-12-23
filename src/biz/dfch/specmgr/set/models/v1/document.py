# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full set document (frontmatter + body).

Mirrors `txt.models.v1.document.TxtDocument`'s own frontmatter+body pairing.
``SetDocument`` holds no file/id/path information itself -- that lives on
``frontmatter.id``, same convention as ``SetFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``SetFrontmatter`` and ``.content`` as ``Set.from_text(...)`` separately,
then constructs a ``SetDocument`` from the two already-parsed pieces -- see
``set/models/v1/parser.py::parse_set`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Set
from .frontmatter import SetFrontmatter

__all__ = ["SetDocument"]


class SetDocument(BaseModel):
    """A full set document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`SetFrontmatter`.
    body:
        The parsed set sections. See :class:`Set`.
    """

    frontmatter: SetFrontmatter
    body: Set
