# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full Problem Statement (PRB) document (frontmatter + body).

Mirrors `tsk.models.v1.document.TskDocument`/`qa.models.v2.document.QaDocument`'s
own frontmatter+body pairing. ``PrbDocument`` holds no file/id/path information
itself -- that lives on ``frontmatter.id``, same convention as
``TskFrontmatter.id``/``QaFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``PrbFrontmatter`` and ``.content`` as ``Prb.from_text(...)`` separately, then
constructs a ``PrbDocument`` from the two already-parsed pieces -- see
``prb/models/v1/parser.py::parse_prb`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Prb
from .frontmatter import PrbFrontmatter

__all__ = ["PrbDocument"]


class PrbDocument(BaseModel):
    """A full Problem Statement (PRB) document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`PrbFrontmatter`.
    body:
        The parsed problem statement sections. See :class:`Prb`.
    """

    frontmatter: PrbFrontmatter
    body: Prb
