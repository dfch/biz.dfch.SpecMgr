# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full System Requirements Specification (SYSRS) document (frontmatter + body).

Mirrors `sop.models.v1.document.SopDocument`'s own frontmatter+body pairing.
``SysrsDocument`` holds no file/id/path information itself -- that lives on
``frontmatter.id``, same convention as ``SysrsFrontmatter.id``.

Frontmatter *stripping* is deliberately not this module's responsibility:
a caller splits a raw ``.md`` file's ``---...---`` block from its body via
``python-frontmatter`` (``frontmatter.loads(text)``), validates ``.metadata`` as
``SysrsFrontmatter`` and ``.content`` as ``Sysrs.from_text(...)`` separately,
then constructs a ``SysrsDocument`` from the two already-parsed pieces -- see
``sysrs/models/v1/parser.py::parse_sysrs`` for that glue.
"""

from __future__ import annotations

from pydantic import BaseModel

from .body import Sysrs
from .frontmatter import SysrsFrontmatter

__all__ = ["SysrsDocument"]


class SysrsDocument(BaseModel):
    """A full System Requirements Specification (SYSRS) document: YAML frontmatter and body.

    Attributes
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`SysrsFrontmatter`.
    body:
        The parsed SYSRS sections. See :class:`Sysrs`.
    """

    frontmatter: SysrsFrontmatter
    body: Sysrs
