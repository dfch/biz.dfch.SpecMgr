# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full requirement document (frontmatter + body).

``ReqDocument`` holds
no file/id/path information itself -- that lives on ``frontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``ReqFrontmatter`` and ``.content`` as ``Requirement.from_text(...)`` separately, then
constructs a ``ReqDocument`` from the two already-parsed pieces -- there is no
``ReqDocument.from_text``/parser function here.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Requirement
from .frontmatter import ReqFrontmatter

__all__ = ["ReqDocument"]


class ReqDocument(BaseModel):
    """A full requirement document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`ReqFrontmatter`.
    body:
        The parsed requirement sections. See :class:`Requirement`.
    """

    frontmatter: ReqFrontmatter
    body: Requirement
