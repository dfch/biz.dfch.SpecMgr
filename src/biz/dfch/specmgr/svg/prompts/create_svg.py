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

"""``@mcp.prompt()``: create_svg (feat-275-svg Phase 120, REQ-014).

Returns instructional text -- not itself a tool call -- that guides an LLM through storing a new
``svg`` document with the ``svg`` tool surface (``list_svg``, ``adopt_svg``, ``create_svg``,
``specmgr://svg/rules``, the template/example/schema tools). The prompt has the same name as the
``create_svg`` tool; the MCP protocol keeps prompts and tools in separate registries, the
precedent of every markdown domain.

specmgr never draws an image: the narrated flow stores an SVG file that another tool produced
(``adopt_svg`` with its path) or a small SVG text (``create_svg``), with the root ``title``
from the image or from the ``title`` parameter. The text lives in the packaged
``svg/data/svg_create_instructions.md``, read fresh on every call; the ``$topic`` placeholder
uses ``string.Template``, so the file is free to use ``{...}`` braces.
"""

from __future__ import annotations

from string import Template

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.prompt(
    name="create_svg",
    title="Create an svg document",
    description=(
        "Guides the LLM through checking for an existing similar svg document, finding the SVG file another "
        "tool produced and its title, and driving adopt_svg/create_svg to store it as a new svg document. The "
        "structure reference is the `get_svg_schema` tool (the generated JSON Schema); the "
        "`get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample."
    ),
)
def create_svg(topic: str) -> str:
    """Return instructional text for storing a new ``svg`` document about ``topic``.

    Parameters
    ----------
    topic:
        Free-text description of the image to store (for example the diagram it shows, or the
        path of the file to adopt).

    Returns
    -------
    str
        Instructional text (auto-wrapped as a single ``UserMessage`` by the MCP SDK).
    """
    template = Template(read_packaged_text("svg", "create_instructions", "md"))
    return template.substitute(topic=topic)
