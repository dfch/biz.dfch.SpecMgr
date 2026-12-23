# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""SVG (``svg``) models v1 -- the frontmatter model, the document model and the parser.

The modules, in the order a parse runs through them:

- ``_errors``: the ``SvgParseError(AssertionError)`` hierarchy every failure is raised as.
- ``_precheck``: the raw-text pre-check that runs before any XML parsing.
- ``_block``: the specmgr block and the body (``locate``, ``split``, ``compose_edit``,
  ``insert_title_edit``, ``discard_block_edit``), located by byte span with ``xml.parsers.expat``.
- ``_security``: the closed security allowlist (``svg/data/svg_allowlist.json``).
- ``_text``: the text set used by the similarity search and the reference scan.
- ``frontmatter``: ``SvgFrontmatter`` and the status state machine.
- ``document`` / ``parser``: ``SvgDocument`` and ``parse_svg``.
- ``summary`` / ``adopt_result``: the ``list_svg`` row and the ``adopt_svg`` result
  (feat-275-svg Phase 120).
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
from .adopt_result import AdoptSvgResult
from ._util import SCHEMA_COMMENT_VERSION
from .document import SvgDocument
from .frontmatter import SvgFrontmatter
from .parser import parse_svg
from .summary import SvgSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "AdoptSvgResult",
    "SvgBlockError",
    "SvgDocument",
    "SvgFrontmatter",
    "SvgNotAdoptedError",
    "SvgParseError",
    "SvgPrecheckError",
    "SvgRootError",
    "SvgSecurityError",
    "SvgSummary",
    "SvgSyntaxError",
    "SvgTitleError",
    "parse_svg",
]
