# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Standard Operating Procedure (SOP) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``dec/models/v1`` layout: a free-function ``parse_sop`` entry
point, document-level ``SopDocument(frontmatter, body)`` wrapper,
frontmatter and body subclasses under this same package, and the
``SopSummary`` listing model for the (Phase-2) ``list_sop`` tool. Body
classes map directly to heading sections in an SOP markdown file --
see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    Accountable,
    Consulted,
    Decisions,
    Definitions,
    Goals,
    Informed,
    MoreInformation,
    Procedure,
    Purpose,
    RelatedArtifacts,
    Requirements,
    Responsible,
    Risks,
    RolesAndResponsibilities,
    SafetyAndPrecautions,
    Sop,
    Sops,
    Step,
    Support,
    UpdateEntry,
    Updates,
)
from .document import SopDocument
from .frontmatter import SopFrontmatter
from .parser import parse_sop, parse_sop_body
from .summary import SopSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Accountable",
    "Consulted",
    "Decisions",
    "Definitions",
    "Goals",
    "Informed",
    "MoreInformation",
    "Procedure",
    "Purpose",
    "RelatedArtifacts",
    "Requirements",
    "Responsible",
    "Risks",
    "RolesAndResponsibilities",
    "SafetyAndPrecautions",
    "Sop",
    "SopDocument",
    "SopFrontmatter",
    "SopSummary",
    "Sops",
    "Step",
    "Support",
    "UpdateEntry",
    "Updates",
    "parse_sop",
    "parse_sop_body",
]
