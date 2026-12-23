# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Markdown section starting with h5 heading."""

from __future__ import annotations

from .markdown_section import MarkdownSection
from .markdown import markdown


@markdown(type="heading_open", tag="h5")
class MarkdownSection5(MarkdownSection):
    """Markdown content starting with an h5 heading.

    A heading deeper than h5 (level > 5, a nested subsection) is allowed
    and silently retained inside the section's extent, while a heading of
    the same or a higher level (level <= 5) ends the section. This is
    enforced procedurally by `MarkdownSection.get_extent`'s own stop
    condition plus `MarkdownStr.from_text`'s trailing-completeness check,
    not by any model validator (none exists).
    """
