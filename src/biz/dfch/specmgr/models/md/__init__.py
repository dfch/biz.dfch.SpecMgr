# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Markdown base models."""

from .alias_type import AliasType
from .markdown import markdown
from .alias import alias
from ._util import checked_schema_version
from .frontmatter import MarkdownFrontmatter
from .markdown_str import MarkdownStr
from .markdown_block_quote import MarkdownBlockQuote
from .markdown_code_block import MarkdownCodeBlock
from .markdown_comment import MarkdownComment
from .markdown_list_item import MarkdownListItem, MarkdownListItemWithNotes
from .markdown_paragraph import MarkdownParagraph
from .markdown_section import MarkdownSection
from .markdown_section1 import MarkdownSection1
from .markdown_section2 import MarkdownSection2
from .markdown_section3 import MarkdownSection3
from .markdown_section4 import MarkdownSection4
from .markdown_section5 import MarkdownSection5
from .markdown_section6 import MarkdownSection6
from .markdown_section1_with_comment import MarkdownSection1WithComment
from .markdown_section2_with_comment import MarkdownSection2WithComment
from .markdown_section3_with_comment import MarkdownSection3WithComment
from .markdown_section4_with_comment import MarkdownSection4WithComment
from .markdown_section5_with_comment import MarkdownSection5WithComment
from .markdown_section6_with_comment import MarkdownSection6WithComment
from .common_sections import (
    SourceBase,
    AccountableBase,
    ResponsibleBase,
    SupportBase,
    ConsultedBase,
    InformedBase,
    RolesAndResponsibilitiesBase,
    RequirementsBase,
    DecisionsBase,
    GoalsBase,
    RisksBase,
    OtherArtifactsBase,
    RelatedArtifactsBase,
)

__all__ = [
    "markdown",
    "alias",
    "AliasType",
    "checked_schema_version",
    "MarkdownFrontmatter",
    "MarkdownStr",
    "MarkdownBlockQuote",
    "MarkdownCodeBlock",
    "MarkdownComment",
    "MarkdownListItem",
    "MarkdownListItemWithNotes",
    "MarkdownParagraph",
    "MarkdownSection",
    "MarkdownSection1",
    "MarkdownSection2",
    "MarkdownSection3",
    "MarkdownSection4",
    "MarkdownSection5",
    "MarkdownSection6",
    "MarkdownSection1WithComment",
    "MarkdownSection2WithComment",
    "MarkdownSection3WithComment",
    "MarkdownSection4WithComment",
    "MarkdownSection5WithComment",
    "MarkdownSection6WithComment",
    "SourceBase",
    "AccountableBase",
    "ResponsibleBase",
    "SupportBase",
    "ConsultedBase",
    "InformedBase",
    "RolesAndResponsibilitiesBase",
    "RequirementsBase",
    "DecisionsBase",
    "GoalsBase",
    "RisksBase",
    "OtherArtifactsBase",
    "RelatedArtifactsBase",
]
