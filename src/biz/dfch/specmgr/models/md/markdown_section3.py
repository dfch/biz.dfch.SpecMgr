# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Markdown section starting with h3 heading."""

from __future__ import annotations

from .markdown_section import MarkdownSection
from .markdown import markdown


@markdown(type="heading_open", tag="h3")
class MarkdownSection3(MarkdownSection):
    """Markdown content starting with an h3 heading.

    A heading deeper than h3 (level > 3, a nested subsection) is allowed
    and silently retained inside the section's extent, while a heading of
    the same or a higher level (level <= 3) ends the section. This is
    enforced procedurally by `MarkdownSection.get_extent`'s own stop
    condition plus `MarkdownStr.from_text`'s trailing-completeness check,
    not by any model validator (none exists).
    """
