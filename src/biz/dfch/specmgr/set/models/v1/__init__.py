# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Set (SET) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``txt/models/v1`` layout: a free-function ``parse_set`` entry
point, document-level ``SetDocument(frontmatter, body)`` wrapper,
frontmatter and body subclasses under this same package, and the
``SetSummary`` listing model for the paged ``list_set`` tool. Body classes
map directly to the structure of a set markdown file -- a mandatory opaque
``## Description`` plus a mandatory mixed-tag ``## Items`` list -- see
``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import Description, Items, Set
from .document import SetDocument
from .frontmatter import SetFrontmatter
from .parser import parse_set, parse_set_body
from .summary import SetSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Description",
    "Items",
    "Set",
    "SetDocument",
    "SetFrontmatter",
    "SetSummary",
    "parse_set",
    "parse_set_body",
]
