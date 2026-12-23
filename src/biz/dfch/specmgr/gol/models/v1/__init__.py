# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Goal (GOL) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``req/models/v1`` layout: a free-function ``parse_gol`` entry point,
document-level ``GolDocument(frontmatter, body)`` wrapper, frontmatter and body
subclasses under this same package, and the ``GolSummary`` listing model for
the (Phase-3) ``list_gol`` tool. Body classes map directly to heading sections
in a goal markdown file -- see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    Decisions,
    Description,
    Goal,
    Goals,
    MoreInformation,
    Notes,
    Priority,
    RelatedArtifacts,
    Requirements,
    Risks,
    Source,
    Tags,
)
from .document import GolDocument
from .frontmatter import GolFrontmatter
from .parser import parse_gol, parse_gol_body
from .summary import GolSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Decisions",
    "Description",
    "Goal",
    "Goals",
    "GolDocument",
    "GolFrontmatter",
    "GolSummary",
    "MoreInformation",
    "Notes",
    "Priority",
    "RelatedArtifacts",
    "Requirements",
    "Risks",
    "Source",
    "Tags",
    "parse_gol",
    "parse_gol_body",
]
