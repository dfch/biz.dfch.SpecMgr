# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Resource: specmgr://set/example (feat-173-req-iso29148-level-set Phase 180).

Read-only, addressable counterpart of the ``get_set_example`` tool, mirroring
this repo's existing tool+resource pairs, for a host that wants to
fetch the example as context without an explicit tool call. Deliberately does not import from
``set.tools`` (nor vice versa): both this resource and the
``get_set_example`` tool import the shared, doc-type-agnostic
``general.tools._packaged_data`` helper directly, so neither sub-package
depends on the other just for this one file read. Mirrors
``vcr.resources.vcr_example``/``sysrs.resources.sysrs_example``
file-for-file.

The resource's URI is deliberately unversioned (no ``/v1``), matching
``specmgr://set/template``'s own precedent.
"""

from __future__ import annotations

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.resource(
    "specmgr://set/example",
    name="set_example",
    title="Set (set) Example",
    description=(
        "A complete, valid sample set document as raw markdown -- "
        "frontmatter and body -- exercising the opaque `## Description` (prose, a list, a "
        "fenced code block, a nested H3 heading) and the mandatory `## Items` list with "
        "mixed reference tags (any of the shared 12-tag vocabulary), for use as a learning "
        "example."
    ),
    mime_type="text/markdown",
)
def set_example() -> str:
    """Return the packaged set example's full markdown text, verbatim.

    Same packaged-data source and no-cache, hard-failure-on-missing-file
    design as ``set.tools.get_set_example.get_set_example`` -- this is
    simply that same read exposed as an MCP resource instead of a
    ``@mcp.tool()``.

    Returns
    -------
    str
        The example document's raw markdown source, including its YAML
        frontmatter block.
    """
    return read_packaged_text("set", "example")
