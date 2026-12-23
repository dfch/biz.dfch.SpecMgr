# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a parsed ``svg`` document (feat-275-svg Phase 100).

``SvgDocument`` holds what a non-raw read returns: the frontmatter, the title, the ``desc`` and
the text set. The body (the SVG text without the specmgr block) is deliberately not part of the
model, so the read cache, the JSON schema and a non-raw read never hold megabytes of image
text; a raw read splits the file text again. Like every other document model, it holds no
file, path or language information.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .frontmatter import SvgFrontmatter

__all__ = ["SvgDocument"]


class SvgDocument(BaseModel):
    """A parsed ``svg`` document: the frontmatter and the text parts of the body.

    Attributes
    ----------
    frontmatter:
        The frontmatter held in the specmgr block. See :class:`SvgFrontmatter`.
    title:
        The artifact title: the whitespace-normalized text of the root ``title`` element.
        Mandatory and not empty.
    desc:
        The whitespace-normalized text of the root ``desc`` element, or ``None`` when the image
        has none or it is empty.
    text_set:
        The text the similarity search embeds and the reference scan reads: the title and,
        on a second line, the ``desc``.
    """

    frontmatter: SvgFrontmatter
    title: str = Field(min_length=1, description="The whitespace-normalized text of the root `title` element.")
    desc: str | None = Field(default=None, description="The whitespace-normalized text of the root `desc` element.")
    text_set: str = Field(description="The root `title` text and the root `desc` text; nothing else is searched.")
