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

"""Thin file read helpers over ``parse_svg`` (feat-275-svg Phase 120).

The markdown domains' module and signature (``set.tools._io``): :func:`load_by_id` resolves an
id under a language's base directory and reads the document through the cache. There is no
``svg``-own reader: every read goes through ``._cache.read_svg`` and therefore through
``read_text(encoding="utf-8")``, like every markdown document (REQ-009). ``read_svg`` is
re-exported here unchanged, as in every markdown domain.

The shared ``general.tools._language_variants`` module imports ``svg_base_dir``,
``load_by_id`` and ``read_svg`` by these names for every language-aware domain once ``svg`` is
in the registry (Design Notes "Generic-tool coupling"), so their signatures are the markdown
domains' ones.

The second, independent ``read_svg`` call of :func:`load_by_id` is guarded against a vanished
or changed file exactly like ``set.tools._io.load_by_id``: a parse failure or a
``FileNotFoundError`` between the scan and this read becomes :class:`._paths.SvgNotFoundError`.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from ..models.v1 import SvgDocument
from ._cache import read_svg
from ._paths import SvgNotFoundError, find_svg_path

__all__ = ["load_by_id", "read_svg"]


def load_by_id(base_dir: Path, id_: str) -> tuple[Path, SvgDocument]:
    """Resolve ``id_`` under ``base_dir`` and read the matching ``svg`` document.

    Parameters
    ----------
    base_dir:
        The language's own directory to scan for its sharded ``*.svg`` files.
    id_:
        The id to look up.

    Returns
    -------
    tuple[Path, SvgDocument]
        The resolved file path and the parsed document.

    Raises
    ------
    SvgNotFoundError
        No parseable file has this id, or the resolved file fails this function's own second
        read (a concurrent change or delete).
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(id_, str), type(id_)
    assert id_.strip()

    path = find_svg_path(base_dir, id_)
    try:
        doc = read_svg(path)
    except (AssertionError, ValidationError, yaml.YAMLError, FileNotFoundError) as ex:
        raise SvgNotFoundError(
            f"svg document {id_!r} exists at {path}, but its content could not be read as a "
            f"valid svg document on this second read ({type(ex).__name__}: {ex})."
        ) from ex
    result = (path, doc)
    return result
