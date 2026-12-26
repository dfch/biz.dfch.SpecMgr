# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared frontmatter+body composition/write helper for ``create_txt`` and
the generic ``update`` tool in ``general.tools`` (``type="txt"``).

Deliberately **not** part of ``txt.tools._io`` -- that module's own
docstring rules out a ``write_txt``/``render_txt`` counterpart to
``read_txt``, since neither ``create_txt`` nor the generic ``update`` tool
in ``general.tools`` ever render a body back out from a parsed
:class:`~biz.dfch.specmgr.txt.models.v1.TxtDocument` model. What
:func:`write_txt_file` does instead is a strictly narrower thing: combine an
already-constructed, already-validated
:class:`~biz.dfch.specmgr.txt.models.v1.TxtFrontmatter` with the caller's
own already-validated *raw* body text (never reformatted/re-rendered) into
one file. Factored out of ``create_txt.py`` into its own module so the
generic ``update`` and ``set_status`` tools in ``general.tools``
(``type="txt"``) do not have to duplicate it. Mirrors ``vcr.tools._write``
file-for-file.
"""

from __future__ import annotations

from pathlib import Path

import frontmatter

from ..._textio import write_text_lf
from ..models.v1 import TxtFrontmatter

__all__ = ["write_txt_file"]


def write_txt_file(path: Path, frontmatter_: TxtFrontmatter, content: str) -> None:
    """Compose a full free-form text file (frontmatter + body) and write it to ``path``.

    ``content`` is embedded verbatim -- it is never reformatted/re-rendered
    here. One caveat inherent to the underlying ``python-frontmatter``
    library, not specially handled here: its ``YAMLHandler`` strips trailing
    whitespace from ``content`` when serializing, so the written body may
    differ from ``content`` by trailing whitespace and line endings only, never in substance.

    The file is written through :func:`~biz.dfch.specmgr._textio.write_text_lf`,
    so it has LF line endings only: every ``\\r\\n`` and lone ``\\r`` becomes
    ``\\n`` (feat-331).

    Parameters
    ----------
    path:
        The destination file path.
    frontmatter_:
        The already-constructed, already-validated frontmatter to serialize
        as the file's YAML block.
    content:
        The raw body markdown, exactly as submitted by the caller.
    """
    # The type's schema version is always written, whatever the object holds (feat-307, DEC c9bd618f).
    post = frontmatter.Post(
        content=content, **(frontmatter_.model_dump() | {"version": type(frontmatter_).SCHEMA_VERSION})
    )
    text = frontmatter.dumps(post)
    if not text.endswith("\n"):
        text += "\n"
    write_text_lf(path, text)
