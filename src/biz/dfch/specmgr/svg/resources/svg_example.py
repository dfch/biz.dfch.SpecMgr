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

"""Resource: specmgr://svg/example (feat-275-svg Phase 120, REQ-014).

The read-only, addressable counterpart of the ``get_svg_example`` tool, for a host that wants the
text as context without an explicit tool call. Like every domain's resources, it reads the
packaged data file through the shared ``general.tools._packaged_data`` helper directly and does
not import from ``svg.tools``.
"""

from __future__ import annotations

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.resource(
    "specmgr://svg/example",
    name="svg_example",
    title="Svg (svg) Example",
    description=(
        "A complete, valid sample svg document as raw SVG text -- the specmgr frontmatter block, the root "
        "`title` and `desc`, and a small diagram drawn only with allowlisted elements."
    ),
    mime_type="image/svg+xml",
)
def svg_example() -> str:
    """Return the packaged ``svg/data/svg_example.svg`` text, verbatim.

    Returns
    -------
    str
        The packaged file's text, exactly as committed on disk.
    """
    return read_packaged_text("svg", "example", "svg")
