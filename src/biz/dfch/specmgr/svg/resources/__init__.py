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

"""MCP resource registrations for ``svg`` documents (feat-275-svg Phase 120, REQ-014).

``svg_example`` registers ``specmgr://svg/example``, ``svg_template`` registers
``specmgr://svg/template`` (both raw SVG text, ``image/svg+xml``), and ``svg_rules`` registers
the rulebook ``specmgr://svg/rules`` (raw markdown). There is no ``specmgr://svg/{id}`` resource
(id-based reads are ``get_svg``-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614), no
``specmgr://svg/list`` resource (``list_svg`` is a paged tool, DEC
ec9f5262-9912-49d0-903f-fcfb54f28c13) and no ``specmgr://svg/schema`` resource (the schema is
the ``get_svg_schema`` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3). Import this package to
register all ``svg`` resources::

    from biz.dfch.specmgr.svg import resources  # noqa: F401 (side-effects only)
"""

from . import svg_example, svg_rules, svg_template  # noqa: F401

__all__ = [
    "svg_example",
    "svg_rules",
    "svg_template",
]
