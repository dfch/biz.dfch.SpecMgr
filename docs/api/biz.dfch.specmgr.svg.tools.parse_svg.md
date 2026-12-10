# `biz.dfch.specmgr.svg.tools.parse_svg`

``@mcp.tool()`` wrapper: parse_svg (feat-275-svg Phase 120, REQ-014).

Reads an SVG file from disk and parses it into a structured :class:`SvgDocument`, mirroring
``set.tools.parse_set``: read the path, then parse with the domain's free function. Like every
``parse_<d>`` it reads any path it is given (the path is not confined to the docs directory) and
never compares the frontmatter ``id`` with the file name (REQ-006); like ``adopt_svg`` it
accepts only a path with the suffix ``.svg`` (REQ-013). It takes no ``language`` parameter:
``svg`` applies no heading mapping, so the file's position under the base directory changes
nothing.

A content-validation failure of an existing file is returned as the non-raising
``ValidateResult`` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e); the ``OSError``-family errors of
``Path.read_text()`` for a missing or unreadable path still raise, and a file with undecodable
bytes raises ``UnicodeDecodeError`` from the same read, exactly like a markdown document.

## Functions

### `parse_svg(path: 'str') -> 'SvgDocument | ValidateResult'`

Parse the ``svg`` file at ``path`` into a :class:`SvgDocument`.

Parameters
----------
path:
    The filesystem path of the ``.svg`` file (absolute, or relative to the server's working
    directory).

Returns
-------
SvgDocument | ValidateResult
    The parsed, validated document, or, for an existing file that fails to parse, the
    non-raising ``ValidateResult`` with the message capped at 300 characters.

Raises
------
ValueError
    ``path`` does not have the suffix ``.svg`` (before any file access).
FileNotFoundError / PermissionError / OSError
    A file-access failure reading ``path``.

