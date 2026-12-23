# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full free-form text document (frontmatter + body).

Mirrors `vcr.models.v1.document.VcrDocument`'s own frontmatter+body pairing.
``TxtDocument`` holds no file/id/path information itself -- that lives on
``frontmatter.id``, same convention as ``TxtFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``TxtFrontmatter`` and ``.content`` as ``Txt.from_text(...)`` separately,
then constructs a ``TxtDocument`` from the two already-parsed pieces -- see
``txt/models/v1/parser.py::parse_txt`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Txt
from .frontmatter import TxtFrontmatter

__all__ = ["TxtDocument"]


class TxtDocument(BaseModel):
    """A full free-form text document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`TxtFrontmatter`.
    body:
        The parsed free-form text sections. See :class:`Txt`.
    """

    frontmatter: TxtFrontmatter
    body: Txt
