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

"""Pydantic model for the result of ``adopt_svg`` (feat-275-svg Phase 120, REQ-013).

``adopt_svg`` reads an SVG file from a path and stores it as an ``svg`` document: either a new
document, or the existing document named by its ``id``. Unlike ``create_svg``, which returns the
frontmatter only, it also returns the absolute path of the stored document, because the stored
file is in general not the file the caller passed.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .frontmatter import SvgFrontmatter

__all__ = ["AdoptSvgResult"]


class AdoptSvgResult(BaseModel):
    """The result of a successful ``adopt_svg`` call.

    Attributes
    ----------
    frontmatter:
        The stored document's frontmatter, as written. See :class:`SvgFrontmatter`.
    path:
        The absolute (resolved) path of the stored document, at its shard position under the
        ``svg`` base directory of its language.
    """

    frontmatter: SvgFrontmatter
    path: str = Field(description="The absolute path of the stored document.")
