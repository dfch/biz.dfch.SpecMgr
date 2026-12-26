# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared frontmatter+body composition/write helper for ``create_feat`` and
the generic ``update`` tool in ``general.tools`` (``type="feat"``).

Mirrors ``dec.tools._write.write_dec_file``'s shape and "content embedded
verbatim, never reformatted/re-rendered" contract, with one feat-only
addition: :func:`write_feat_file` also creates the document's own
``<base>/<id>/`` parent folder if it does not exist yet, since ``feat`` is
folder-per-document (unlike the sharded single-file domains'
``docs/<type>/<lang>/<id[:2]>/<uuid>-<slug>.md``) --
``create_feat`` writes into a brand new folder on every call, and the
generic ``update``/``set_status`` tools (``type="feat"``) always target an
already-existing folder, so this is a no-op for them (``exist_ok=True``).
"""

from __future__ import annotations

from pathlib import Path

import frontmatter

from ..._textio import ENCODING, write_text_lf
from ..models.v1 import FeatFrontmatter

__all__ = ["write_feat_file"]


def write_feat_file(path: Path, frontmatter_: FeatFrontmatter, content: str) -> None:
    """Compose a full feature file (frontmatter + body) and write it to ``path``.

    ``content`` is embedded verbatim -- it is never reformatted/re-rendered
    here. One caveat inherent to the underlying ``python-frontmatter``
    library, not specially handled here: its ``YAMLHandler`` strips trailing
    whitespace from ``content`` when serializing, so the written body may
    differ from ``content`` by trailing whitespace and line endings only, never in substance.

    The file is written through :func:`~biz.dfch.specmgr._textio.write_text_lf`,
    so it has LF line endings only: every ``\\r\\n`` and lone ``\\r`` becomes
    ``\\n`` (feat-331).

    The composed text is encoded before the parent folder is created, so a
    text that cannot be encoded as UTF-8 (a lone surrogate) raises
    ``UnicodeEncodeError`` before anything is created or written: no new
    folder is left behind, and an existing file keeps its bytes (feat-331).

    Parameters
    ----------
    path:
        The destination file path, e.g. ``<base>/<id>/README.md``. Its
        parent folder is created (with any missing intermediate
        directories) if it does not exist yet, once the text is known to
        encode.
    frontmatter_:
        The already-constructed, already-validated frontmatter to serialize
        as the file's YAML block.
    content:
        The raw body markdown, exactly as submitted by the caller.
    """
    assert isinstance(path, Path), type(path)

    # The type's schema version is always written, whatever the object holds (feat-307, DEC c9bd618f).
    post = frontmatter.Post(
        content=content, **(frontmatter_.model_dump() | {"version": type(frontmatter_).SCHEMA_VERSION})
    )
    text = frontmatter.dumps(post)
    if not text.endswith("\n"):
        text += "\n"

    # Encode before the folder is created: text that cannot be encoded (a lone surrogate) raises
    # UnicodeEncodeError here, so create_feat leaves no empty <base>/<id>/ folder behind and a corrected
    # retry with the same id succeeds (feat-331). write_text_lf encodes again and stays the only writer.
    text.encode(ENCODING)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text_lf(path, text)
