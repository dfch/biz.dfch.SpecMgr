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

"""Parse the text of an ``svg`` file into an :class:`SvgDocument` (feat-275-svg Phase 100).

``parse_svg`` is the single text-to-model parse boundary of the domain. Like every markdown
parser it never sees the file name and has no ``language`` parameter (``svg`` applies no heading
mapping). It runs these steps, and the first failure wins:

1. The raw-text pre-check (``_precheck``): UTF-8, the size, no DOCTYPE and no entity, the
   declared encoding. No XML is parsed before it passes.
2. The XML parse and the root form (``_block.locate_bytes``).
3. The security profile (``_security``).
4. The specmgr block (``_block.single_block``): exactly one, an SVG ``metadata`` element,
   character data only, within the size limits. A file without a block is not adopted.
5. The frontmatter in the block (``SvgFrontmatter``).
6. The root ``title``: present and not empty.

Failure channels (the three the shared code catches, nothing else):

- :class:`SvgParseError` (an ``AssertionError``) and its subclasses for steps 1 to 4 and 6.
- ``yaml.YAMLError`` for malformed frontmatter YAML and ``pydantic.ValidationError`` for a
  frontmatter value that fails validation (step 5). Both are enriched by the shared
  ``parse_frontmatter``, and their line references are file lines: the frontmatter text is
  handed over with as many leading line breaks as there are file lines before it.
"""

from __future__ import annotations

import re
from datetime import datetime

from biz.dfch.specmgr.models.md._frontmatter_parse import parse_frontmatter
from biz.dfch.specmgr.models.md._timestamps import normalize_yaml_datetime

from ._block import Located, _Element, body_size, locate_bytes, single_block
from ._errors import (
    SvgBlockError,
    SvgNotAdoptedError,
    SvgParseError,
    SvgPrecheckError,
    SvgRootError,
    SvgSecurityError,
    SvgSyntaxError,
    SvgTitleError,
    describe,
)
from ._precheck import check_body_size, precheck
from ._security import raise_for_findings, security_findings
from ._text import compose_text_set
from .document import SvgDocument
from .frontmatter import SvgFrontmatter

__all__ = [
    "SvgBlockError",
    "SvgNotAdoptedError",
    "SvgParseError",
    "SvgPrecheckError",
    "SvgRootError",
    "SvgSecurityError",
    "SvgSyntaxError",
    "SvgTitleError",
    "parse_svg",
]

_DOMAIN = "svg"
_LINE_BREAK = "\n"
_FIRST_LINE = 1

#: A YAML frontmatter delimiter line (the pattern ``python-frontmatter`` splits on).
_DELIMITER = re.compile(r"^-{3,}\s*$")

#: The fewest lines a frontmatter text has: the opening and the closing delimiter.
_MIN_FRONTMATTER_LINES = 2


def parse_svg(text: str) -> SvgDocument:
    """Parse the complete text of an ``svg`` file into an :class:`SvgDocument`.

    Parameters
    ----------
    text:
        The complete file content, exactly as read from disk (or submitted by a tool call that
        never wrote it to disk).

    Returns
    -------
    SvgDocument
        The frontmatter, the title, the ``desc`` and the text set. The body is not part of the
        model.

    Raises
    ------
    SvgParseError
        The text is not in the accepted input form, violates the security profile, has no
        specmgr block (:class:`SvgNotAdoptedError`) or a block that is not accepted, or has
        no root ``title``. An ``AssertionError`` subclass.
    yaml.YAMLError
        The frontmatter in the block is not valid YAML.
    pydantic.ValidationError
        A frontmatter value fails validation.
    """
    assert isinstance(text, str), type(text)

    data = precheck(text)
    located = locate_bytes(data)
    raise_for_findings(security_findings(data))
    block = single_block(located)
    check_body_size(body_size(located, block))
    frontmatter = _parse_block_frontmatter(block)
    title = _require_title(located)
    desc = located.desc_text or None
    result = SvgDocument(frontmatter=frontmatter, title=title, desc=desc, text_set=compose_text_set(title, desc))
    return result


def _parse_block_frontmatter(block: _Element) -> SvgFrontmatter:
    """Parse the character data of the specmgr block into :class:`SvgFrontmatter`.

    The text must be the ``---`` delimited YAML frontmatter and nothing else. It is handed to
    the shared ``parse_frontmatter`` behind as many line breaks as there are file lines before
    it, so the line references of both frontmatter error channels are file lines.
    """
    frontmatter_text = block.text.strip()
    lines = frontmatter_text.split(_LINE_BREAK)
    is_delimited = (
        len(lines) >= _MIN_FRONTMATTER_LINES
        and _DELIMITER.match(lines[0]) is not None
        and _DELIMITER.match(lines[-1]) is not None
    )
    if not is_delimited:
        cause = "the specmgr block does not hold a `---` delimited YAML frontmatter (a first and a last line `---`)"
        fix = "import the file again with `adopt_svg` and the document's id, which writes a correct block"
        raise SvgBlockError(describe(cause, fix, line=block.text_line or block.line))

    first_line = block.text_line
    assert first_line is not None
    padded = _LINE_BREAK * (first_line - _FIRST_LINE) + frontmatter_text
    result, rest = parse_frontmatter(padded, SvgFrontmatter, domain=_DOMAIN, stringify_metadata=_stringify_metadata)
    if rest.strip():
        cause = "the specmgr block holds text after the closing `---` of the frontmatter"
        fix = "remove that text; the block holds the frontmatter only"
        raise SvgBlockError(describe(cause, fix, line=first_line))
    return result


def _require_title(located: Located) -> str:
    """Return the artifact title, or raise when the root ``title`` is missing or empty (REQ-008)."""
    title = located.title_text
    if title is None:
        cause = (
            "the root `svg` element has no `title` child element; the root `title` is the artifact title "
            "(a nested `title` is a tooltip, not the artifact title)"
        )
        fix = "add `<title>...</title>` as a child of the root `svg` element"
        raise SvgTitleError(describe(cause, fix))
    if not title:
        assert located.title is not None
        cause = "the root `title` element is empty; the root `title` is the artifact title"
        raise SvgTitleError(
            describe(
                cause,
                "write the title text into the root `title` element",
                line=located.title.line,
                index=located.title.start,
            )
        )
    result = title
    return result


def _stringify_metadata(metadata: dict[str, object]) -> dict[str, object]:
    """Coerce YAML-native scalar types back to ``str`` (or ``None``).

    Mirrors the same helper of every markdown parser (e.g. ``set/models/v1/parser.py``): an
    unquoted timestamp arrives as a ``datetime`` and is normalized to the ``T``-canonical form
    with three millisecond digits; every other non-``str`` value is stringified, so the
    frontmatter's own validators see and reject a wrong shape with an actionable message.
    """
    result: dict[str, object] = {}
    for key, value in metadata.items():
        if value is None or isinstance(value, str):
            result[key] = value
        elif isinstance(value, datetime):
            result[key] = normalize_yaml_datetime(value)
        else:
            result[key] = str(value)
    return result
