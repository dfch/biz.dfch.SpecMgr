# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Markdown section starting with h6 heading."""

from __future__ import annotations

from .markdown_section import MarkdownSection
from .markdown import markdown


@markdown(type="heading_open", tag="h6")
class MarkdownSection6(MarkdownSection):
    """Markdown content starting with an h6 heading.

    No heading deeper than h6 exists, so `MarkdownSection6` is always a
    leaf with respect to nesting: any following heading (all are level
    <= 6) ends the section. This is enforced procedurally by
    `MarkdownSection.get_extent`'s own stop condition plus
    `MarkdownStr.from_text`'s trailing-completeness check, not by any
    model validator (none exists).
    """
