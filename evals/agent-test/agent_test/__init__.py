# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pre-release agent acceptance test harness for specmgr (feat-277).

Development-only and repository-only: never part of the wheel, never
imported from ``src/``, and not named in ``pyproject.toml``. Standard
library only (plus what ``uv sync --all-extras`` already installs). See
``evals/agent-test/README.md`` for the layout and how to run it.
"""

__all__ = ["__version__"]

__version__ = "0.1.0"
