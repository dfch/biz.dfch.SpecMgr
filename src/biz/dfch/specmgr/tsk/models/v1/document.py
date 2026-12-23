# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full TaskList document (frontmatter + body).

Mirrors `req.models.v1.document.ReqDocument`'s own frontmatter+body pairing.
``TskDocument`` holds no file/id/path information itself -- that lives on
``frontmatter.id``, same convention as ``ReqFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``TskFrontmatter`` and ``.content`` as ``Task.from_text(...)`` separately, then
constructs a ``TskDocument`` from the two already-parsed pieces -- there is no
``TskDocument.from_text``/parser function here.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Task
from .frontmatter import TskFrontmatter

__all__ = ["TskDocument"]


class TskDocument(BaseModel):
    """A full TaskList document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`TskFrontmatter`.
    body:
        The parsed task list sections. See :class:`Task`.
    """

    frontmatter: TskFrontmatter
    body: Task
