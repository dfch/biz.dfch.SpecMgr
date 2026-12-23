# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP prompt wrappers for Features (Task 4.1).

Each returns plain instructional text (auto-wrapped as a single
``UserMessage`` by the SDK) that guides an LLM through driving the
existing ``feat/tools/``/``feat/resources/`` surface in the right order --
one module per prompt, mirroring ``dec/prompts/``'s own one-module-per-
prompt split. Import this package to register all feature prompts at
once::

    from biz.dfch.specmgr.feat import prompts  # noqa: F401 (side-effects only)
"""

from .create_feat import create_feat
from .implement_feat import implement_feat
from .refine_feat import refine_feat
from .review_feat import review_feat
from .update_feat import update_feat

__all__ = [
    "create_feat",
    "implement_feat",
    "refine_feat",
    "review_feat",
    "update_feat",
]
