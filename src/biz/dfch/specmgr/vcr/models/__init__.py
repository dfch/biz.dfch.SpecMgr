# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Verification Case Record (VCR) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors ``dec/models``'s layout: a versioned sub-package (``v1``, ...)
holding the frontmatter/body classes, the document wrapper and parser for
``vcr`` documents, and the one-line ``VcrSummary`` for the paged
``list_vcr`` tool.
"""

from .v1 import (
    SCHEMA_COMMENT_VERSION,
    AcceptanceCriteria,
    AcceptanceCriterion,
    Coverage,
    MoreInformation,
    TestSteps,
    UpdateEntry,
    Updates,
    Vcr,
    VcrDocument,
    VcrFrontmatter,
    VcrSummary,
    Verifies,
    parse_vcr,
)

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "AcceptanceCriteria",
    "AcceptanceCriterion",
    "Coverage",
    "MoreInformation",
    "TestSteps",
    "UpdateEntry",
    "Updates",
    "Vcr",
    "VcrDocument",
    "VcrFrontmatter",
    "VcrSummary",
    "Verifies",
    "parse_vcr",
]
