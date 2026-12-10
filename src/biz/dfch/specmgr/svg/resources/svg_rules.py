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

"""Resource: specmgr://svg/rules (feat-275-svg Phase 120, REQ-010, REQ-014, REQ-016, REQ-017).

The ``svg`` domain rulebook, raw markdown domain-knowledge guidance in the ``specmgr://uc/plantuml``
shape: the body model, the accepted input form, the closed security allowlist (its lists equal
the packaged ``svg/data/svg_allowlist.json`` the parser reads, pinned by a test), the text set,
the language variants and the recovery of a file whose specmgr block another tool removed. It
reads the packaged ``svg/data/svg_rules.md`` through the shared
``general.tools._packaged_data`` helper.
"""

from __future__ import annotations

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.resource(
    "specmgr://svg/rules",
    name="svg_rules",
    title="Svg (svg) Rules",
    description=(
        "The svg rulebook, as raw markdown: the body model (the specmgr block and the body), the accepted "
        "input form and the fix for each rejection (a DOCTYPE, another encoding, a prefixed or self-closing "
        "root), the closed security allowlist and its limit (it lowers the risk but is not a sanitizer "
        "guarantee), the text set searched by the similarity and reference tools, the language variants, and "
        "the recovery of a file whose specmgr block another tool removed (`adopt_svg` with the document id)."
    ),
    mime_type="text/markdown",
)
def svg_rules() -> str:
    """Return the packaged ``svg/data/svg_rules.md`` text, verbatim.

    Returns
    -------
    str
        The packaged file's text, exactly as committed on disk.
    """
    return read_packaged_text("svg", "rules", "md")
