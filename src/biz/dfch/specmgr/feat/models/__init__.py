# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Feature (FEAT) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors ``dec/models``'s layout: a versioned sub-package (``v1``, ...)
holding the frontmatter/body classes, the document wrapper and parser for
``feat`` documents, and the one-line ``FeatSummary`` for the paged
``list_feat`` tool.
"""

from .v1 import (
    SCHEMA_COMMENT_VERSION,
    AcceptanceCriteria,
    AcceptanceCriterionItem,
    Blockers,
    Blocks,
    CurrentStatus,
    DecisionEntry,
    DecisionsMade,
    Dependencies,
    DependsOn,
    DesignNotes,
    ExplicitlyOutOfScope,
    Feature,
    FeatDocument,
    FeatFrontmatter,
    FeatSummary,
    Included,
    MoreInformation,
    Overview,
    Phase,
    Plan,
    Progress,
    RelatedDecisions,
    RelatedPrsCommits,
    Requirements,
    RequirementItem,
    Scope,
    TaskList,
    UpdateEntry,
    Updates,
    parse_feat,
)

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "AcceptanceCriteria",
    "AcceptanceCriterionItem",
    "Blockers",
    "Blocks",
    "CurrentStatus",
    "DecisionEntry",
    "DecisionsMade",
    "Dependencies",
    "DependsOn",
    "DesignNotes",
    "ExplicitlyOutOfScope",
    "Feature",
    "FeatDocument",
    "FeatFrontmatter",
    "FeatSummary",
    "Included",
    "MoreInformation",
    "Overview",
    "Phase",
    "Plan",
    "Progress",
    "RelatedDecisions",
    "RelatedPrsCommits",
    "Requirements",
    "RequirementItem",
    "Scope",
    "TaskList",
    "UpdateEntry",
    "Updates",
    "parse_feat",
]
