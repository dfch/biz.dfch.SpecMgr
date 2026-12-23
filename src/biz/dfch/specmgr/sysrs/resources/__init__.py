# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""MCP resource registrations for System Requirements Specification (SYSRS) documents (Task 4.5).

``sysrs_example`` registers the packaged sample
SYSRS document resource (``specmgr://sysrs/example``). ``sysrs_template``
registers the packaged SYSRS template resource (``specmgr://sysrs/template``)
-- every section present, populated with short placeholder ("blind text")
content that still round-trips through ``parse_sysrs`` (the SOP/VCR
precedent). Import this package to register all SYSRS resources against the
shared ``mcp`` application instance::

    from biz.dfch.specmgr.sysrs import resources  # noqa: F401 (side-effects only)

Like SOP/DEC/VCR, SYSRS has exactly two resources and no by-id single-document
*resource* -- id-based reads go through the ``get_sysrs`` tool only
(``sysrs.tools.get_sysrs``), and no ``specmgr://sysrs/list`` resource either --
listing goes through the ``list_sysrs`` ``@mcp.tool()``
(``sysrs.tools.list_sysrs``) from the start, per DEC
ec9f5262-9912-49d0-903f-fcfb54f28c13, so that paging parameters
(``max_results``/``offset``) could be accepted.
The former schema resource (``sysrs_schema``, ``specmgr://sysrs/schema``) was
converted the same way into the ``get_sysrs_schema`` ``@mcp.tool()``
(``sysrs.tools.get_sysrs_schema``), so that the generated JSON Schema is
discoverable from the always-in-context tool surface instead of the
resource layer -- see DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3
(feat-189 Phase 105).

Unlike SOP (gained ``specmgr://rasci``) and VCR (gained ``specmgr://dtais``),
SYSRS introduces **no** new cross-cutting ``general`` resource of its own:
the nine canonical ISO/IEC 25010:2023 characteristic names its
``create_sysrs`` prompt needs come from the existing
``specmgr://iso25010`` resource (``general.resources.iso25010``).
"""

from . import sysrs_example, sysrs_template  # noqa: F401

__all__ = [
    "sysrs_example",
    "sysrs_template",
]
