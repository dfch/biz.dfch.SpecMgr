# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Free-Form Text (TXT) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``vcr/models/v1`` layout: a free-function ``parse_txt`` entry
point, document-level ``TxtDocument(frontmatter, body)`` wrapper,
frontmatter and body subclasses under this same package, and the
``TxtSummary`` listing model for the (Phase 110) ``list_txt`` tool. Body
classes map directly to the structure of a free-form text markdown file --
an opaque free-form ``body`` plus a mandatory newest-first ``## Updates``
log -- see ``body.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import Txt, TxtBody, UpdateEntry, Updates
from .document import TxtDocument
from .frontmatter import TxtFrontmatter
from .parser import parse_txt, parse_txt_body
from .summary import TxtSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Txt",
    "TxtBody",
    "TxtDocument",
    "TxtFrontmatter",
    "TxtSummary",
    "UpdateEntry",
    "Updates",
    "parse_txt",
    "parse_txt_body",
]
