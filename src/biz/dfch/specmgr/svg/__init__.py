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

"""SVG (``svg``) domain -- an SVG image that carries the specmgr frontmatter inside the SVG itself.

This is a domain-first package (per DEC ece4554b-725c-4f76-bc04-5d2b760363d2) and the first
non-markdown document type (DEC 917cd16a-6509-4428-b196-a3f250b379ca). An ``svg`` document is
one SVG file with two parts: the specmgr block (the one ``metadata`` element in the SVG
namespace whose ``id`` attribute is ``specmgr``; its character data is the YAML frontmatter) and
the body (the text of the file with the block removed). specmgr never draws the image; it
stores, validates and maintains SVG files that other tools produce.

The package holds the versioned model and parser (``svg.models.v1``, feat-275-svg Phase 100:
the frontmatter model, the raw-text pre-check, the block operations, the security profile, the
text set and the parser), the packaged data (``svg/data/``: the allowlist, the example, the
template, the rulebook, the schema and the prompt instructions) and, since Phase 120, its MCP
surface:

- ``tools``: ``create_svg``, ``adopt_svg``, ``parse_svg``, ``list_svg``, ``get_svg``
  (``raw``/``offset``/``limit``/``numbered``/``language``), ``get_svg_example``,
  ``get_svg_template``, ``get_svg_schema``;
- ``resources``: ``specmgr://svg/example``, ``specmgr://svg/template``, and the rulebook
  ``specmgr://svg/rules``;
- ``prompts``: ``create_svg``, ``update_svg``.

There is no per-domain mutation tool (dispatch-only, DEC 36905d5b-8057-4294-8665-c7eed5534db0).
The domain is in the shared domain registry since Phase 130 of feat-275-svg, with the generic
``validate`` tool, since Phase 140 with ``set_status`` and ``set_classification``, since Phase 150
with ``update`` and ``edit``, and since Phase 160 with ``delete``, the ``repair`` prompt,
``specmgr lint`` and ``specmgr://config``, since Phase 170 with the cross-domain consumers
(``list_references``, the similarity tools, the reference graph), and since Phase 180 with
``list_languages``, ``check_translation_drift`` and the ``translate_artifact`` prompt: every generic
tool and consumer supports ``svg``.

Import this package to register all ``svg`` tools, resources and prompts against the shared
``mcp`` application instance at once::

    from biz.dfch.specmgr import svg  # noqa: F401 (side-effects only)
"""

from . import prompts, resources, tools  # noqa: F401

__all__ = [
    "prompts",
    "resources",
    "tools",
]
