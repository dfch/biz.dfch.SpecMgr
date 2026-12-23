# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Requirement (REQ) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``uc/models/v2`` layout: a free-function ``parse_req`` entry point,
document-level ``ReqDocument(frontmatter, body)`` wrapper, frontmatter and body
subclasses under this same package. Body classes map directly to heading sections
in a requirement markdown file -- see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    Characteristics,
    Decisions,
    Description,
    Goals,
    Level,
    MoreInformation,
    Notes,
    Priority,
    RelatedArtifacts,
    Requirement,
    Requirements,
    Risks,
    Source,
    Tags,
)
from .document import ReqDocument
from .frontmatter import ReqFrontmatter
from .parser import parse_req, parse_req_body
from .summary import ReqSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Characteristics",
    "Decisions",
    "Description",
    "Goals",
    "Level",
    "MoreInformation",
    "Notes",
    "Priority",
    "RelatedArtifacts",
    "ReqDocument",
    "Requirement",
    "ReqFrontmatter",
    "Requirements",
    "ReqSummary",
    "Risks",
    "Source",
    "Tags",
    "parse_req",
    "parse_req_body",
]
