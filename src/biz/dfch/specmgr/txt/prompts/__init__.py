# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP prompt wrappers for free-form text (TXT) documents (feat-229-txt Phase 120).

Each returns plain instructional text (auto-wrapped as a single
``UserMessage`` by the SDK) that guides an LLM through driving the
existing ``txt/tools/``/``txt/resources/`` surface in the right order --
one module per prompt, mirroring ``vcr/prompts/``'s own one-module-per-
prompt split. Import this package to register all free-form text
prompts at once::

    from biz.dfch.specmgr.txt import prompts  # noqa: F401 (side-effects only)
"""

from .create_txt import create_txt
from .update_txt import update_txt

__all__ = [
    "create_txt",
    "update_txt",
]
