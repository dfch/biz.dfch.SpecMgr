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

"""The text set of an ``svg`` document (feat-275-svg Phase 100, REQ-017).

The text set is what ``find_related``/``find_similar_text`` embed and what ``list_references``
scans for an ``svg`` document: the text of the root ``title`` element and the text of the root
``desc`` element, and nothing else. Labels inside the drawing (``text`` elements) and nested
``title``/``desc`` elements (tooltips) are not part of it.
"""

from __future__ import annotations

__all__ = ["compose_text_set", "normalize_text"]

_WORD_SEPARATOR = " "
_PART_SEPARATOR = "\n"


def normalize_text(value: str) -> str:
    """Return ``value`` whitespace-normalized: runs of whitespace become one space, ends trimmed.

    Parameters
    ----------
    value:
        The character data of an element.

    Returns
    -------
    str
        The normalized text; an empty string when ``value`` holds only whitespace.
    """
    assert isinstance(value, str), type(value)

    result = _WORD_SEPARATOR.join(value.split())
    return result


def compose_text_set(title: str, desc: str | None) -> str:
    """Return the text set of a document: the root ``title`` text, then the root ``desc`` text.

    Parameters
    ----------
    title:
        The text of the root ``title`` element.
    desc:
        The text of the root ``desc`` element, or ``None`` when the document has none.

    Returns
    -------
    str
        Both parts whitespace-normalized, the title on the first line and the ``desc`` (when
        it is not empty) on the second.
    """
    assert isinstance(title, str), type(title)
    assert desc is None or isinstance(desc, str), type(desc)

    parts = [normalize_text(title)]
    if desc is not None and normalize_text(desc):
        parts.append(normalize_text(desc))
    result = _PART_SEPARATOR.join(parts)
    return result
