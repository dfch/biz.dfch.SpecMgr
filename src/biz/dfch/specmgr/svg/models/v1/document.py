# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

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

__all__ = ["SCHEMA_COMMENT_VERSION", "SvgDocument"]

#: The schema-layout version marker written into the ``$comment`` key of the generated JSON
#: Schema (``commands/schema.py``), the same marker every markdown domain carries.
SCHEMA_COMMENT_VERSION = "v1"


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
