# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Problem Statement (PRB) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``tsk/models/v1``/``qa/models/v2`` layout: a free-function
``parse_prb`` entry point, document-level ``PrbDocument(frontmatter, body)``
wrapper, frontmatter and body classes all live directly in this package.
Body classes map directly to heading sections in a ``prb`` markdown file --
see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    CurrentState,
    Decisions,
    FutureState,
    Gap,
    Goals,
    Impact,
    MoreInformation,
    OtherArtifacts,
    Prb,
    Question1,
    Question2,
    Question3,
    Question4,
    Question5,
    Question6,
    Question7,
    References,
    RelatedArtifacts,
    Requirements,
    Risks,
    Summary,
)
from .document import PrbDocument
from .frontmatter import PrbFrontmatter
from .parser import parse_prb, parse_prb_body
from .summary import PrbSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "CurrentState",
    "Decisions",
    "FutureState",
    "Gap",
    "Goals",
    "Impact",
    "MoreInformation",
    "OtherArtifacts",
    "Prb",
    "PrbDocument",
    "PrbFrontmatter",
    "PrbSummary",
    "Question1",
    "Question2",
    "Question3",
    "Question4",
    "Question5",
    "Question6",
    "Question7",
    "References",
    "RelatedArtifacts",
    "Requirements",
    "Risks",
    "Summary",
    "parse_prb",
    "parse_prb_body",
]
