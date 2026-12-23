# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""General-purpose (cross-cutting, not domain-specific) tools, resources, and
prompts.

This package provides tools, resources, and prompts that apply to any markdown
file in the system, regardless of document type (use case, requirement, etc.), or that
are not specific to any single document domain at all (e.g. the server
version). It complements the domain-specific packages (``req``, ``uc``).

``tools`` (e.g. ``mdformat``, ``update``, ``set_status``) operate on raw
markdown files and are registered as ``@mcp.tool()`` functions. ``resources``
(e.g. ``version``, ``iso25010``, ``rasci``) are registered as
``@mcp.resource()`` functions. ``prompts`` (e.g. ``compact_history``)
return instructional text and are registered as ``@mcp.prompt()``
functions. Import this package to register all general tools, resources,
and prompts against the shared ``mcp`` application instance at once::

    from biz.dfch.specmgr import general  # noqa: F401 (side-effects only)
"""

from . import prompts, resources, tools  # noqa: F401

__all__ = [
    "prompts",
    "resources",
    "tools",
]
