# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Set (SET) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors ``txt/models``'s layout: a versioned sub-package (``v1``)
holding the frontmatter/body classes, the document wrapper and parser for
``set`` documents, and the one-line ``SetSummary`` for the paged
``list_set`` tool.
"""

from .v1 import (
    SCHEMA_COMMENT_VERSION,
    Description,
    Items,
    Set,
    SetDocument,
    SetFrontmatter,
    SetSummary,
    parse_set,
    parse_set_body,
)

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Description",
    "Items",
    "Set",
    "SetDocument",
    "SetFrontmatter",
    "SetSummary",
    "parse_set",
    "parse_set_body",
]
