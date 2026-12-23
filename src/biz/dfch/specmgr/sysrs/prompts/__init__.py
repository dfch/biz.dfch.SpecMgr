# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP prompt wrappers for System Requirements Specification (SYSRS) documents (Task 5.1).

Each returns plain instructional text (auto-wrapped as a single
``UserMessage`` by the SDK) that guides an LLM through driving the
existing ``sysrs/tools/``/``sysrs/resources/`` surface in the right order --
one module per prompt, mirroring ``sop/prompts/``'s/``vcr/prompts/``'s own
one-module-per-prompt split. Import this package to register both SYSRS
prompts at once::

    from biz.dfch.specmgr.sysrs import prompts  # noqa: F401 (side-effects only)
"""

from .create_sysrs import create_sysrs
from .update_sysrs import update_sysrs

__all__ = [
    "create_sysrs",
    "update_sysrs",
]
