# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Resource: specmgr://vcr/example (Task 3.1).

Read-only, addressable counterpart of the ``get_vcr_example`` tool, mirroring
this repo's existing tool+resource pairs, for a host that wants to
fetch the example as context without an explicit tool call. Deliberately does not import from
``vcr.tools`` (nor vice versa): both this resource and the ``get_vcr_example``
tool import the shared, doc-type-agnostic ``general.tools._packaged_data``
helper directly, so neither sub-package depends on the other just for this
one file read. Mirrors ``dec.resources.dec_example`` file-for-file.

The resource's URI is deliberately unversioned (no ``/v1``), matching
``specmgr://vcr/template``'s own precedent.
"""

from __future__ import annotations

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.resource(
    "specmgr://vcr/example",
    name="vcr_example",
    title="Verification Case Record (VCR) Example",
    description=(
        "A complete, valid sample verification case record document as raw markdown -- "
        "frontmatter and body -- exercising every section, for use as a learning example."
    ),
    mime_type="text/markdown",
)
def vcr_example() -> str:
    """Return the packaged VCR example's full markdown text, verbatim.

    Same packaged-data source and no-cache, hard-failure-on-missing-file
    design as ``vcr.tools.get_vcr_example.get_vcr_example`` -- this is simply
    that same read exposed as an MCP resource instead of a ``@mcp.tool()``.

    Returns
    -------
    str
        The example document's raw markdown source, including its YAML
        frontmatter block.
    """
    return read_packaged_text("vcr", "example")
