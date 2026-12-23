# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Free-Form Text (TXT) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors ``vcr/models``'s layout: a versioned sub-package (``v1``, ...)
holding the frontmatter/body classes, the document wrapper and parser for
``txt`` documents, and the one-line ``TxtSummary`` for the paged
``list_txt`` tool.
"""

from .v1 import (
    SCHEMA_COMMENT_VERSION,
    Txt,
    TxtBody,
    TxtDocument,
    TxtFrontmatter,
    TxtSummary,
    UpdateEntry,
    Updates,
    parse_txt,
)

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
]
