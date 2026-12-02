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

"""Pydantic model for one line of ``svg`` listing output (``list_svg``, feat-275-svg Phase 120).

Mirrors :class:`~biz.dfch.specmgr.set.models.v1.summary.SetSummary` field for field: a
:class:`~biz.dfch.specmgr.general.models.summary.DocSummary` subclass with no extra fields. The
``title`` of a row is the artifact title, the whitespace-normalized text of the root ``title``
element (REQ-008).
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["SvgSummary"]


class SvgSummary(DocSummary):
    """One line of ``list_svg`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` for a file that failed to parse
        (for example a file at a shard position that has no specmgr block yet, REQ-016).
    title:
        The artifact title: the text of the root ``title`` element.
    status:
        The ``frontmatter.status`` value, verbatim (one of ``draft``/``review``/``final``).
    ref:
        The document's extensionless base name (``"<uuid>-<slug>"``), deliberately not a file
        name or a tool input: ``get_svg`` takes the document's ``id``.
    """
