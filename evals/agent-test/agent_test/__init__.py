# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Pre-release agent acceptance test harness for specmgr (feat-277).

Development-only and repository-only: never part of the wheel, never
imported from ``src/``, and not named in ``pyproject.toml``. Standard
library only (plus what ``uv sync --all-extras`` already installs). See
``evals/agent-test/README.md`` for the layout and how to run it.
"""

__all__ = ["__version__"]

__version__ = "0.1.0"
