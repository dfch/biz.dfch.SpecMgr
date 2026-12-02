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

"""SVG (``svg``) models -- the versioned schema and parser of ``svg`` documents.

Mirrors the layout of the markdown domains: one versioned sub-package (``v1``). Unlike theirs,
the parser is not built on the generic ``models/md`` engine; it reads XML with the Python
standard library (DEC 917cd16a-6509-4428-b196-a3f250b379ca).
"""

from .v1 import (
    SvgDocument,
    SvgFrontmatter,
    SvgNotAdoptedError,
    SvgParseError,
    SvgSyntaxError,
    parse_svg,
)

__all__ = [
    "SvgDocument",
    "SvgFrontmatter",
    "SvgNotAdoptedError",
    "SvgParseError",
    "SvgSyntaxError",
    "parse_svg",
]
