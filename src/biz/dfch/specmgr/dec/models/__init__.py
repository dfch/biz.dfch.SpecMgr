# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Decision (DEC) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors ``rsk/models``'s layout: a versioned sub-package (``v1``, ...)
holding the frontmatter/body classes, the document wrapper and parser for
``dec`` documents, and the one-line ``DecSummary`` for the paged
``list_dec`` tool.
"""

from .v1 import (
    SCHEMA_COMMENT_VERSION,
    Confirmation,
    Consequences,
    ConsideredOptions,
    Context,
    DecDocument,
    DecFrontmatter,
    DecSummary,
    Decision,
    DecisionDrivers,
    DecisionOutcome,
    Decisions,
    Goals,
    MoreInformation,
    Option,
    ProsAndCons,
    RelatedArtifacts,
    Requirements,
    Risks,
    UpdateEntry,
    Updates,
    parse_dec,
)

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Confirmation",
    "Consequences",
    "ConsideredOptions",
    "Context",
    "DecDocument",
    "DecFrontmatter",
    "DecSummary",
    "Decision",
    "DecisionDrivers",
    "DecisionOutcome",
    "Decisions",
    "Goals",
    "MoreInformation",
    "Option",
    "ProsAndCons",
    "RelatedArtifacts",
    "Requirements",
    "Risks",
    "UpdateEntry",
    "Updates",
    "parse_dec",
]
