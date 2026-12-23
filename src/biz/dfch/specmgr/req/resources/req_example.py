# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Resource: specmgr://req/example (Task 3.6).

Read-only, addressable counterpart of the ``get_req_example`` tool, mirroring
this repo's existing tool+resource pairs, for a host that wants to
fetch the example as context without an explicit tool call. Deliberately does not import from
``req.tools`` (nor vice versa): both this resource and the ``get_req_example``
tool import the shared, doc-type-agnostic ``general.tools._packaged_data``
helper directly (Task 5.3), so neither sub-package depends on the other just
for this one file read.

The resource's URI is deliberately unversioned (no ``/v1``), matching
``specmgr://req/template``'s own precedent -- see
`.specmgr/feat/feat-6-requirement-artifact/README.md`'s Decisions Made.
"""

from __future__ import annotations

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.resource(
    "specmgr://req/example",
    name="req_example",
    title="Requirement (REQ) Example",
    description=(
        "A complete, valid sample requirement document as raw markdown -- frontmatter and "
        "body -- exercising every section, for use as a learning example."
    ),
    mime_type="text/markdown",
)
def req_example() -> str:
    """Return the packaged REQ example's full markdown text, verbatim.

    Same packaged-data source and no-cache, hard-failure-on-missing-file
    design as ``req.tools.get_req_example.get_req_example`` -- this is simply
    that same read exposed as an MCP resource instead of a ``@mcp.tool()``.

    Returns
    -------
    str
        The example document's raw markdown source, including its YAML
        frontmatter block.
    """
    return read_packaged_text("req", "example")
