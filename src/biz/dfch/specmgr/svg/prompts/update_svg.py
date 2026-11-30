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

"""``@mcp.prompt()``: update_svg (feat-275-svg Phase 120, REQ-014).

Returns instructional text -- not itself a tool call -- that guides an LLM through revising an
existing ``svg`` document by id: reading it with ``get_svg``, importing a regenerated image
again with ``adopt_svg(path, id=...)``, and changing the body, the status or the
classification through the generic ``update``/``edit``/``set_status``/``set_classification``
tools with ``type="svg"`` (dispatch-only, DEC 36905d5b-8057-4294-8665-c7eed5534db0;
``set_status``/``set_classification`` accept ``type="svg"`` since Phase 140 of feat-275-svg,
``update``/``edit`` from Phase 150 on). Like every markdown
domain's update prompt it accepts an optional ``instructions`` argument; when absent the text
tells the LLM to ask the user first. The text lives in the packaged
``svg/data/svg_update_instructions.md``, read fresh on every call (``string.Template``).
"""

from __future__ import annotations

from string import Template

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.prompt(
    name="update_svg",
    title="Update an svg document",
    description=(
        "Guides the LLM through revising an existing svg document by id: reading current state, importing a "
        "regenerated image again or applying the requested change with the right tool, and validating. The "
        "structure reference is the `get_svg_schema` tool (the generated JSON Schema); the "
        "`get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample."
    ),
)
def update_svg(id: str, instructions: str | None = None) -> str:  # pylint: disable=redefined-builtin
    """Return instructional text for revising the ``svg`` document identified by ``id``.

    Parameters
    ----------
    id:
        The existing document's specmgr-assigned identifier.
    instructions:
        Free-text description of the requested change; when absent, the text tells the LLM to
        ask the user first.

    Returns
    -------
    str
        Instructional text (auto-wrapped as a single ``UserMessage`` by the MCP SDK).
    """
    template = Template(read_packaged_text("svg", "update_instructions", "md"))
    return template.substitute(
        id=id,
        instructions=instructions or "(not given -- ask the user before making any change)",
    )
