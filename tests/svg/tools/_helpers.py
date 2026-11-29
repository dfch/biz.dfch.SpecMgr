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

"""Shared helpers of the ``svg`` tool tests (feat-275-svg Phase 120).

A temporary docs root per test (``SPECMGR_DOCS_DIR``), the ``svg`` read cache reset around every
test, and small builders for stored files. The SVG inputs are the committed fixtures under
``tests/fixtures/svg/`` and the builders of the model tests.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.svg.models.v1._block import split
from biz.dfch.specmgr.svg.tools._cache import reset_svg_cache

from ..models.v1._fixtures import CORPUS, PLAIN_BODY, SVG_OPEN, document, frontmatter_text, read_fixture

__all__ = [
    "CORPUS",
    "NO_TITLE_BODY",
    "PLAIN_BODY",
    "SVG_OPEN",
    "TempDocsTestCase",
    "document",
    "frontmatter_text",
    "read_fixture",
    "snapshot",
    "split",
]

#: A body without a root title (the normal case for a diagram export).
NO_TITLE_BODY = f'{SVG_OPEN}\n  <rect x="1" y="1" width="8" height="8"/>\n</svg>\n'


def snapshot(root: Path) -> dict[str, bytes]:
    """Return every file below ``root`` with its bytes, keyed by the relative path."""
    result = {str(path.relative_to(root)): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}
    return result


class TempDocsTestCase(unittest.TestCase):
    """A temporary docs root set as ``SPECMGR_DOCS_DIR``, and a fresh ``svg`` read cache."""

    def setUp(self) -> None:
        self.parent = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.docs_root = self.parent / "docs"
        self.docs_root.mkdir()
        self.enterContext(mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.docs_root)}))
        reset_svg_cache()
        self.addCleanup(reset_svg_cache)

    def svg_dir(self, language: str = "en") -> Path:
        """Return the ``svg`` directory of ``language`` under the temporary docs root."""
        result = self.docs_root / "svg" / language
        return result

    def stored_files(self, language: str = "en") -> list[Path]:
        """Return every file below the ``svg`` directory of ``language``, sorted."""
        base = self.svg_dir(language)
        result = sorted(path for path in base.rglob("*") if path.is_file()) if base.exists() else []
        return result

    def place(self, text: str, id_: str, slug: str = "placed", language: str = "en", shard: str | None = None) -> Path:
        """Write ``text`` as a stored file at its shard position (or in ``shard``) and return its path."""
        path = self.svg_dir(language) / (shard if shard is not None else id_[:2]) / f"{id_}-{slug}.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = path
        return result

    def source_file(self, text: str, name: str = "export.svg") -> Path:
        """Write ``text`` as a source file outside the docs root and return its path."""
        path = self.parent / "elsewhere" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = path
        return result
