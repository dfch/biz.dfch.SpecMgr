# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full verification case record document (frontmatter + body).

Mirrors `dec.models.v1.document.DecDocument`'s own frontmatter+body pairing.
``VcrDocument`` holds no file/id/path information itself -- that lives on
``frontmatter.id``, same convention as ``VcrFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``VcrFrontmatter`` and ``.content`` as ``Vcr.from_text(...)`` separately,
then constructs a ``VcrDocument`` from the two already-parsed pieces -- see
``vcr/models/v1/parser.py::parse_vcr`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Vcr
from .frontmatter import VcrFrontmatter

__all__ = ["VcrDocument"]


class VcrDocument(BaseModel):
    """A full verification case record document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`VcrFrontmatter`.
    body:
        The parsed verification case record sections. See :class:`Vcr`.
    """

    frontmatter: VcrFrontmatter
    body: Vcr
