# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The main library init file.

This module intentionally has no imports of its own: the ``cli`` and
``server`` submodules pull in the ``cli``/``mcp`` optional-dependency
extras respectively, and importing them here would force those extras
onto every consumer of the base library.
"""

__all__: list[str] = []
