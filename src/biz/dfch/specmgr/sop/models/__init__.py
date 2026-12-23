# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Standard Operating Procedure (SOP) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors ``dec/models``'s layout: a versioned sub-package (``v1``, ...)
holding the frontmatter/body classes, the document wrapper and parser for
``sop`` documents, and the one-line ``SopSummary`` for the paged
``list_sop`` tool.
"""

from .v1 import (
    SCHEMA_COMMENT_VERSION,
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
    SopDocument,
    SopFrontmatter,
    SopSummary,
    Sops,
    Step,
    Support,
    UpdateEntry,
    Updates,
    parse_sop,
)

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
]
