# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""``@mcp.tool()`` wrapper: mdformat.

Formats a markdown file in place, preserving YAML frontmatter blocks (if
present) and formatting only the body markdown. Returns a boolean indicating
whether the file's content changed.
"""

from __future__ import annotations

from pathlib import Path

from ..._textio import write_text_lf
from ...models.md._markdown import format_markdown_document
from ...server import mcp


@mcp.tool(
    name="mdformat",
    title="Format markdown document",
    description=(
        "Format a markdown file in place, preserving any YAML frontmatter. "
        "Returns True if the file was changed, False if already formatted."
    ),
)
def mdformat(path: str) -> bool:
    """Format the markdown file at ``path`` in place.

    Reads the file, detects any leading YAML frontmatter block (e.g. in UC/REQ
    files), and normalizes only the body markdown using ``mdformat``. The
    frontmatter itself is re-serialized to preserve valid YAML (key order may
    change, value types and quoting may normalize), but never modified in
    content. Files without frontmatter are formatted as-is.

    The file is only written to disk if the formatted content differs from the
    original; if no changes are needed, the file is left untouched (mtime
    unchanged). A write goes through
    :func:`~biz.dfch.specmgr._textio.write_text_lf`, so a written file has LF
    line endings only; an already formatted file with CRLF line endings (read
    with universal newlines) is not written and keeps them (feat-331).

    The returned boolean indicates whether the file's content changed and was
    written back to disk:
    - ``True``: file was reformatted and written.
    - ``False``: file was already in canonical form; no write occurred.

    Parameters
    ----------
    path:
        The filesystem path to the ``.md`` file to format (absolute or
        relative to the current working directory).

    Returns
    -------
    bool
        ``True`` if the file was modified and written; ``False`` if it was
        already in canonical form and left untouched.

    Raises
    ------
    FileNotFoundError
        The file at ``path`` does not exist.
    PermissionError
        The file cannot be read or written (permission denied).
    OSError
        Any other file I/O error.
    """
    file_path = Path(path)
    original_text = file_path.read_text(encoding="utf-8")

    changed, formatted_text = format_markdown_document(original_text)

    # Only write if content changed.
    if changed:
        write_text_lf(file_path, formatted_text)

    return changed
