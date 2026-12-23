# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP prompt registrations for Question and Answer (QA) documents (feat-12-qa-artifact Phase 4, Task 4.3).

``create_qa`` guides drafting a brand-new QA document. ``update_qa`` guides
revising an existing one by id. ``refine`` guides appending a fresh batch of
unanswered interview questions (one or more ISO/IEC 25010:2023
characteristics at a time) to an existing one. All three return
instructional text, not tool calls themselves -- mirroring ``req.prompts``'s
own shape. Import this package to register all QA prompts against the
shared ``mcp`` application instance::

    from biz.dfch.specmgr.qa import prompts  # noqa: F401 (side-effects only)
"""

from .create_qa import create_qa
from .refine import refine
from .update_qa import update_qa

__all__ = [
    "create_qa",
    "refine",
    "update_qa",
]
