# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP prompt wrappers for Requirements (Task 3.19).

Each returns plain instructional text (auto-wrapped as a single
``UserMessage`` by the SDK) that guides an LLM through driving the
existing ``req/tools/``/``req/resources/`` surface in the right order --
one module per prompt. Import this package to register all REQ prompts at once::

    from biz.dfch.specmgr.req import prompts  # noqa: F401 (side-effects only)
"""

from .create_req import create_req
from .update_req import update_req

__all__ = [
    "create_req",
    "update_req",
]
