# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Decision (DEC) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``gol/models/v1`` layout: a free-function ``parse_dec`` entry
point, document-level ``DecDocument(frontmatter, body)`` wrapper,
frontmatter and body subclasses under this same package, and the
``DecSummary`` listing model for the (Phase-2) ``list_dec`` tool. Body
classes map directly to heading sections in a decision markdown file --
see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    Confirmation,
    Consequences,
    ConsideredOptions,
    Context,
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
)
from .document import DecDocument
from .frontmatter import DecFrontmatter
from .parser import parse_dec, parse_dec_body
from .summary import DecSummary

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
    "parse_dec_body",
]
