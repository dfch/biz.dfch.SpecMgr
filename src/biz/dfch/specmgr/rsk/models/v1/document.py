# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full Risk document (frontmatter + body).

Mirrors `req.models.v1.document.ReqDocument`'s own frontmatter+body pairing
(and `tsk.models.v1.document.TskDocument`). ``RskDocument`` holds no
file/id/path information itself -- that lives on ``frontmatter.id``, same
convention as ``ReqFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``RskFrontmatter`` and ``.content`` as ``Risk.from_text(...)`` separately, then
constructs a ``RskDocument`` from the two already-parsed pieces -- there is no
``RskDocument.from_text``/parser function here.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Risk
from .frontmatter import RskFrontmatter

__all__ = ["RskDocument"]


class RskDocument(BaseModel):
    """A full Risk document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`RskFrontmatter`.
    body:
        The parsed risk sections. See :class:`Risk`.
    """

    frontmatter: RskFrontmatter
    body: Risk
