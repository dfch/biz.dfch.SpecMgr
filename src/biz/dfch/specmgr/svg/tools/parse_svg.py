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

"""``@mcp.tool()`` wrapper: parse_svg (feat-275-svg Phase 120, REQ-014).

Reads an SVG file from disk and parses it into a structured :class:`SvgDocument`, mirroring
``set.tools.parse_set``: read the path, then parse with the domain's free function. Like every
``parse_<d>`` it reads any path it is given (the path is not confined to the docs directory) and
never compares the frontmatter ``id`` with the file name (REQ-006); like ``adopt_svg`` it
accepts only a path with the suffix ``.svg`` (REQ-013). It takes no ``language`` parameter:
``svg`` applies no heading mapping, so the file's position under the base directory changes
nothing.

A content-validation failure of an existing file is returned as the non-raising
``ValidateResult`` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e); the ``OSError``-family errors of
``Path.read_text()`` for a missing or unreadable path still raise, and a file with undecodable
bytes raises ``UnicodeDecodeError`` from the same read, exactly like a markdown document.
"""

from __future__ import annotations

from pathlib import Path

from ...general.models import ValidateResult, ValidationErrorEntry
from ...general.tools.validate import _CAUGHT_EXCEPTIONS, _MAX_VALIDATE_ERROR_CHARS
from ...models.md._errors import wrap_tool_errors
from ...models.md._markdown import snippet
from ...server import mcp
from ..models.v1 import SvgDocument, parse_svg as _parse_svg
from ._paths import SVG_SUFFIX, SVG_TYPE_NAME


@mcp.tool(
    name="parse_svg",
    title="Parse svg",
    description=(
        "Parse an svg file (an SVG image with the specmgr frontmatter block) from disk into a structured "
        "`SvgDocument`: the frontmatter, the artifact title (the root `title` text), the root `desc` text and "
        "the text set; never the image body. `path` is any readable path with the suffix `.svg` (else a "
        "`ValueError` before any file access). An existing file that fails to parse (not in the accepted input "
        "form, outside the security allowlist, no or an invalid specmgr block, no root `title`) returns a "
        "non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the "
        "generic `validate` tool caps it) instead of raising (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e); a "
        "missing or unreadable path still raises the `OSError`-family file-access error from `Path.read_text()`. "
        "An SVG file without a specmgr block is not a document yet: `adopt_svg` stores it as one."
    ),
)
def parse_svg(path: str) -> SvgDocument | ValidateResult:
    """Parse the ``svg`` file at ``path`` into a :class:`SvgDocument`.

    Parameters
    ----------
    path:
        The filesystem path of the ``.svg`` file (absolute, or relative to the server's working
        directory).

    Returns
    -------
    SvgDocument | ValidateResult
        The parsed, validated document, or, for an existing file that fails to parse, the
        non-raising ``ValidateResult`` with the message capped at 300 characters.

    Raises
    ------
    ValueError
        ``path`` does not have the suffix ``.svg`` (before any file access).
    FileNotFoundError / PermissionError / OSError
        A file-access failure reading ``path``.
    """
    doc_path = Path(path)
    if doc_path.suffix != SVG_SUFFIX:
        raise ValueError(
            f"path {path!r} does not have the suffix {SVG_SUFFIX!r}; parse_svg reads an SVG file (`*{SVG_SUFFIX}`)"
        )
    text = doc_path.read_text(encoding="utf-8")
    try:
        with wrap_tool_errors(domain=SVG_TYPE_NAME, tool="parse_svg"):
            return _parse_svg(text)
    except _CAUGHT_EXCEPTIONS as ex:
        message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
        return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
