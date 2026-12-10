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

"""Shared helpers of the ``svg`` model tests: the fixture files, a sample frontmatter and document builders.

No helper reads anything from a feature folder: the corpus and the attack samples are the
committed copies under ``tests/fixtures/svg/``.
"""

from __future__ import annotations

from pathlib import Path

from biz.dfch.specmgr.svg.models.v1._block import compose_edit, insert_title_edit, locate

FIXTURES = Path(__file__).resolve().parents[3] / "fixtures" / "svg"
CORPUS = FIXTURES / "corpus"
ATTACKS = FIXTURES / "attacks"

SAMPLE_ID = "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"

#: A valid frontmatter text, in the key order the writers of the other domains produce.
SAMPLE_FRONTMATTER = (
    "---\n"
    "classification: null\n"
    "created: '2026-11-28T07:00:00.000+01:00'\n"
    f"id: {SAMPLE_ID}\n"
    "status: draft\n"
    "type: svg\n"
    "updated: '2026-11-28T07:00:00.000+01:00'\n"
    "version: 1.0.0\n"
    "---"
)

SVG_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'

#: A minimal body: a root title, a root desc and one shape.
PLAIN_BODY = (
    f"{SVG_OPEN}\n"
    "  <title>Order flow</title>\n"
    "  <desc>How an order moves through the shop.</desc>\n"
    '  <rect x="1" y="1" width="8" height="8"/>\n'
    "</svg>\n"
)


def read_fixture(path: Path) -> str:
    """Return the text of a fixture file, decoded from its bytes so line endings and a BOM are kept."""
    result = path.read_bytes().decode("utf-8")
    return result


def corpus_files() -> list[Path]:
    """Return every SVG file of the benign corpus, sorted."""
    result = sorted(CORPUS.rglob("*.svg"))
    return result


def attack_files() -> list[Path]:
    """Return every attack sample, sorted."""
    result = sorted(ATTACKS.glob("*.svg"))
    return result


def frontmatter_text(**changes: str | None) -> str:
    """Return :data:`SAMPLE_FRONTMATTER` with fields replaced (``None`` removes the field)."""
    lines = SAMPLE_FRONTMATTER.split("\n")
    for key, value in changes.items():
        lines = [line for line in lines if not line.startswith(f"{key}:")]
        if value is not None:
            lines.insert(len(lines) - 1, f"{key}: {value}")
    result = "\n".join(lines)
    return result


def with_title(body: str) -> str:
    """Return ``body`` with a root title, inserting one when the body has none."""
    result = body if locate(body).title is not None else insert_title_edit(body, "Inserted title")[0]
    return result


def document(body: str = PLAIN_BODY, frontmatter: str = SAMPLE_FRONTMATTER) -> str:
    """Return the text of a complete ``svg`` file: ``body`` with the canonical block composed in."""
    result = compose_edit(body, frontmatter)[0]
    return result


def raw_block(content: str) -> str:
    """Return a complete file whose specmgr block holds ``content`` verbatim (no CDATA is added)."""
    result = f'{SVG_OPEN}\n<metadata id="specmgr">{content}</metadata>\n  <title>Order flow</title>\n</svg>\n'
    return result
