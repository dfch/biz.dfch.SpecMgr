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

"""SVG (``svg``) models v1 -- the frontmatter model, the document model and the parser.

The modules, in the order a parse runs through them:

- ``_errors``: the ``SvgParseError(AssertionError)`` hierarchy every failure is raised as.
- ``_precheck``: the raw-text pre-check that runs before any XML parsing.
- ``_block``: the specmgr block and the body (``locate``, ``split``, ``compose``,
  ``insert_title``), located by byte span with ``xml.parsers.expat``.
- ``_security``: the closed security allowlist (``svg/data/svg_allowlist.json``).
- ``_text``: the text set used by the similarity search and the reference scan.
- ``frontmatter``: ``SvgFrontmatter`` and the status state machine.
- ``document`` / ``parser``: ``SvgDocument`` and ``parse_svg``.
"""

from ._errors import (
    SvgBlockError,
    SvgNotAdoptedError,
    SvgParseError,
    SvgPrecheckError,
    SvgRootError,
    SvgSecurityError,
    SvgSyntaxError,
    SvgTitleError,
)
from .document import SvgDocument
from .frontmatter import SvgFrontmatter
from .parser import parse_svg

__all__ = [
    "SvgBlockError",
    "SvgDocument",
    "SvgFrontmatter",
    "SvgNotAdoptedError",
    "SvgParseError",
    "SvgPrecheckError",
    "SvgRootError",
    "SvgSecurityError",
    "SvgSyntaxError",
    "SvgTitleError",
    "parse_svg",
]
