# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP prompt wrappers for Decisions (Task 4.1).

Each returns plain instructional text (auto-wrapped as a single
``UserMessage`` by the SDK) that guides an LLM through driving the
existing ``dec/tools/``/``dec/resources/`` surface in the right order --
one module per prompt, mirroring ``gol/prompts/``'s own one-module-per-
prompt split. Import this package to register all decision prompts at
once::

    from biz.dfch.specmgr.dec import prompts  # noqa: F401 (side-effects only)
"""

from .create_dec import create_dec
from .update_dec import update_dec

__all__ = [
    "create_dec",
    "update_dec",
]
