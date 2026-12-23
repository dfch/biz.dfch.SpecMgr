# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP resource registrations for Requirement (REQ) documents (Tasks 3.5-3.7, 3.18).

``req_example`` registers the packaged sample
requirement document resource (``specmgr://req/example``). ``req_template``
registers the packaged requirement template resource (``specmgr://req/template``)
-- every field present, populated with short placeholder ("blind text")
content rather than a valid document instance. Import this package to
register all requirement resources against the shared ``mcp`` application
instance::

    from biz.dfch.specmgr.req import resources  # noqa: F401 (side-effects only)

REQ has no by-id single-document *resource* --
``specmgr://req/{id}`` (``req_get``, Task 3.17) was removed in favor of the
``get_req`` tool (``req.tools.get_req``); see DEC
ddfb1109-422d-4507-8dbc-dc5e4bec9614 ("Expose id-based REQ document reads as
a tool (get_req), not a resource"). The former listing resource
(``req_list``, ``specmgr://req/list``, Task 3.18) was replaced the same way
by the ``list_req`` ``@mcp.tool()`` (``req.tools.list_req``), so that paging
parameters (``max_results``/``offset``) could be accepted -- see
``.specmgr/feat/feat-13-list-paging/README.md``.
The former schema resource (``req_schema``, ``specmgr://req/schema``) was
converted the same way into the ``get_req_schema`` ``@mcp.tool()``
(``req.tools.get_req_schema``), so that the generated JSON Schema is
discoverable from the always-in-context tool surface instead of the
resource layer -- see DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3
(feat-189 Phase 105).
"""

from . import req_example, req_template  # noqa: F401

__all__ = [
    "req_example",
    "req_template",
]
