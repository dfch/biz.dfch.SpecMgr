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

"""``@mcp.tool()`` wrapper: get_svg_template (feat-275-svg Phase 120, REQ-014).

Returns the ``svg`` authoring template as raw SVG text: the packaged
``svg/data/svg_template.svg`` (every part present, placeholder content), read fresh on every
call through the shared ``general.tools._packaged_data`` helper.
"""

from __future__ import annotations

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.tool(
    name="get_svg_template",
    title="Get svg template",
    description=(
        "Return an svg document template as raw SVG text -- the specmgr frontmatter block, the root `title` "
        "and `desc`, and a placeholder drawing, populated with short placeholder ('blind text') content -- for "
        "use as a starting point. specmgr never draws images: a real image comes from a tool such as "
        "Structurizr or PlantUML and is stored with `create_svg` or `adopt_svg`."
    ),
)
def get_svg_template() -> str:
    """Return the packaged ``svg`` template's full text, verbatim.

    Returns
    -------
    str
        The template document's raw SVG text, including its specmgr block.
    """
    return read_packaged_text("svg", "template", "svg")
