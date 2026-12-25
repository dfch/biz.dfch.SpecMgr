# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Use Case models v2 -- rebuilt on `feat-5-md-model-parser`'s generic `models/md` engine.

The original custom-parser implementation this package supersedes lives in
`uc/models/v1/`. `parse_uc` (Task 1.8) is the
`UcDocument`-level `from_text` entry point; `render_uc_diagram` (Task 2.1's
v1 equivalent) is ported in `uc/models/v2/renderer.py` (feat-185-uc-diagrams,
Phase 110) -- alongside the rulebook's package-diagram and sequence-skeleton
renderers (`render_use_case_package` / `render_uc_sequence_skeleton`), all
deterministic over their parsed-model inputs, the normative spec being the
frozen rulebook `specmgr://uc/plantuml` (`uc/data/uc_plantuml.md`).
"""

from ._util import SCHEMA_COMMENT_VERSION
from .document import UcDocument
from .frontmatter import UcFrontmatter
from .parser import parse_uc, parse_uc_body
from .renderer import PackageDocument, render_uc_diagram, render_uc_sequence_skeleton, render_use_case_package
from .summary import UcSummary
from .use_case import (
    Assumptions,
    ChannelsToPrimaryActor,
    ChannelsToSecondaryActors,
    CharacteristicInformation,
    Decisions,
    Extension,
    ExtensionItem,
    Extensions,
    FailedEndCondition,
    Frequency,
    GoalInContext,
    Goals,
    Level,
    MainSuccessScenario,
    Notes,
    OpenIssues,
    OtherArtifacts,
    PerformanceTarget,
    Preconditions,
    PrimaryActor,
    Priority,
    RelatedArtifacts,
    RelatedInformation,
    RelatedUseCases,
    Requirements,
    Risks,
    Scope,
    SecondaryActors,
    SubVariation,
    SubVariations,
    SuccessEndCondition,
    Trigger,
    UseCase,
)

__all__ = [
    "Decisions",
    "Goals",
    "OtherArtifacts",
    "PackageDocument",
    "SCHEMA_COMMENT_VERSION",
    "Assumptions",
    "ChannelsToPrimaryActor",
    "ChannelsToSecondaryActors",
    "CharacteristicInformation",
    "Extension",
    "ExtensionItem",
    "Extensions",
    "FailedEndCondition",
    "Frequency",
    "GoalInContext",
    "Level",
    "MainSuccessScenario",
    "Notes",
    "OpenIssues",
    "PerformanceTarget",
    "Preconditions",
    "Priority",
    "PrimaryActor",
    "RelatedArtifacts",
    "RelatedInformation",
    "RelatedUseCases",
    "Requirements",
    "Risks",
    "Scope",
    "SecondaryActors",
    "SubVariation",
    "SubVariations",
    "SuccessEndCondition",
    "Trigger",
    "UcDocument",
    "UcFrontmatter",
    "UcSummary",
    "UseCase",
    "parse_uc",
    "parse_uc_body",
    "render_uc_diagram",
    "render_uc_sequence_skeleton",
    "render_use_case_package",
]
