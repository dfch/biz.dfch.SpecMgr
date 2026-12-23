# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""TaskList (TSK) models -- Pydantic schema and parser powered by the generic ``models/md`` engine.

Mirrors the ``req/models/v1`` layout: a free-function ``parse_tsk`` entry point,
document-level ``TskDocument(frontmatter, body)`` wrapper, frontmatter and body
subclasses under this same package. Body classes map directly to heading sections
in a ``tsk`` markdown file -- see ``body.py``/``task_item.py`` for the full hierarchy.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import RecentUpdates, Task, UpdateEntry
from .document import TskDocument
from .frontmatter import TskFrontmatter
from .parser import parse_tsk, parse_tsk_body
from .summary import TskSummary
from .task_item import TaskItem

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "RecentUpdates",
    "Task",
    "TaskItem",
    "TskDocument",
    "TskFrontmatter",
    "TskSummary",
    "UpdateEntry",
    "parse_tsk",
    "parse_tsk_body",
]
