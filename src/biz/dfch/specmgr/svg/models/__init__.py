# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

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
