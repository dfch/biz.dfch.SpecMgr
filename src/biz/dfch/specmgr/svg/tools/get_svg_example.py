# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""``@mcp.tool()`` wrapper: get_svg_example (feat-275-svg Phase 120, REQ-014).

Returns a complete, valid sample ``svg`` document as raw SVG text: the packaged
``svg/data/svg_example.svg``, read fresh on every call through the shared
``general.tools._packaged_data`` helper, like every domain's ``get_<d>_example``.
"""

from __future__ import annotations

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.tool(
    name="get_svg_example",
    title="Get svg example",
    description=(
        "Return a complete, valid sample svg document as raw SVG text -- the specmgr frontmatter block (a "
        '`metadata` element with id="specmgr" holding the YAML frontmatter as CDATA) as the first child of the '
        "root `svg` element, the root `title` (the artifact title) and `desc`, and a small diagram drawn only "
        "with allowlisted elements -- for use as a learning example."
    ),
)
def get_svg_example() -> str:
    """Return the packaged ``svg`` example's full text, verbatim.

    Returns
    -------
    str
        The example document's raw SVG text, including its specmgr block.
    """
    return read_packaged_text("svg", "example", "svg")
