# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Verification Case Record (VCR) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``dec/models/v1`` layout: a free-function ``parse_vcr`` entry
point, document-level ``VcrDocument(frontmatter, body)`` wrapper,
frontmatter and body subclasses under this same package, and the
``VcrSummary`` listing model for the (Phase-2) ``list_vcr`` tool. Body
classes map directly to heading sections in a verification case record
markdown file -- see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    AcceptanceCriteria,
    AcceptanceCriterion,
    Coverage,
    Decisions,
    Goals,
    MoreInformation,
    OtherArtifacts,
    RelatedArtifacts,
    Requirements,
    Risks,
    TestSteps,
    UpdateEntry,
    Updates,
    Vcr,
    Verifies,
)
from .document import VcrDocument
from .frontmatter import VcrFrontmatter
from .parser import parse_vcr, parse_vcr_body
from .summary import VcrSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "AcceptanceCriteria",
    "AcceptanceCriterion",
    "Coverage",
    "Decisions",
    "Goals",
    "MoreInformation",
    "OtherArtifacts",
    "RelatedArtifacts",
    "Requirements",
    "Risks",
    "TestSteps",
    "UpdateEntry",
    "Updates",
    "Vcr",
    "VcrDocument",
    "VcrFrontmatter",
    "VcrSummary",
    "Verifies",
    "parse_vcr",
    "parse_vcr_body",
]
