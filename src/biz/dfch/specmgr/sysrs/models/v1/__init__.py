# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""System Requirements Specification (SYSRS) models -- Pydantic schema and parser powered by the generic
``models/md`` engine.

Mirrors the ``sop/models/v1`` layout: a free-function ``parse_sysrs`` entry
point, document-level ``SysrsDocument(frontmatter, body)`` wrapper,
frontmatter and body subclasses under this same package, and the
``SysrsSummary`` listing model for the (Phase-3) ``list_sysrs`` tool. Body
classes map directly to heading sections in a SYSRS markdown file --
see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    AssumptionsAndDependencies,
    BusinessContext,
    BusinessContextAndGoals,
    Compatibility,
    Decisions,
    DefinitionsAndAcronyms,
    EnvironmentalConditions,
    Flexibility,
    FunctionalSuitability,
    Goals,
    InformationManagement,
    InteractionCapability,
    Maintainability,
    MoreInformation,
    OperationalConceptAndScenarios,
    OtherCharacteristics,
    Appendix,
    PackagingHandlingShippingAndTransportation,
    PerformanceEfficiency,
    PhysicalCharacteristics,
    PolicyAndRegulation,
    ProblemStatement,
    References,
    Reliability,
    Requirements,
    Risks,
    Safety,
    Security,
    StakeholderNeedsAndElicitation,
    SystemContext,
    SystemFunctions,
    SystemIntegration,
    SystemModesAndStates,
    SystemOverview,
    SystemPurpose,
    SystemScope,
    Sysrs,
    SystemLifeCycleSustainment,
    UpdateEntry,
    Updates,
    UserCharacteristics,
    Verification,
)
from .document import SysrsDocument
from .frontmatter import SysrsFrontmatter
from .parser import parse_sysrs, parse_sysrs_body
from .summary import SysrsSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Appendix",
    "AssumptionsAndDependencies",
    "BusinessContext",
    "BusinessContextAndGoals",
    "Compatibility",
    "Decisions",
    "DefinitionsAndAcronyms",
    "EnvironmentalConditions",
    "Flexibility",
    "FunctionalSuitability",
    "Goals",
    "InformationManagement",
    "InteractionCapability",
    "Maintainability",
    "MoreInformation",
    "OperationalConceptAndScenarios",
    "OtherCharacteristics",
    "PackagingHandlingShippingAndTransportation",
    "PerformanceEfficiency",
    "PhysicalCharacteristics",
    "PolicyAndRegulation",
    "ProblemStatement",
    "References",
    "Reliability",
    "Requirements",
    "Risks",
    "Safety",
    "Security",
    "StakeholderNeedsAndElicitation",
    "SystemContext",
    "SystemFunctions",
    "SystemIntegration",
    "SystemLifeCycleSustainment",
    "SystemModesAndStates",
    "SystemOverview",
    "SystemPurpose",
    "SystemScope",
    "Sysrs",
    "SysrsDocument",
    "SysrsFrontmatter",
    "SysrsSummary",
    "UpdateEntry",
    "Updates",
    "UserCharacteristics",
    "Verification",
    "parse_sysrs",
    "parse_sysrs_body",
]
