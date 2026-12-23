# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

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
