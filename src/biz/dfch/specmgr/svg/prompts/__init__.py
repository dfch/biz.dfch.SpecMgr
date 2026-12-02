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

"""MCP prompt wrappers for ``svg`` documents (feat-275-svg Phase 120, REQ-014).

Each returns plain instructional text that guides an LLM through the ``svg`` tool surface in
the right order -- one module per prompt, like every markdown domain. Import this package to
register both prompts::

    from biz.dfch.specmgr.svg import prompts  # noqa: F401 (side-effects only)
"""

from .create_svg import create_svg
from .update_svg import update_svg

__all__ = [
    "create_svg",
    "update_svg",
]
