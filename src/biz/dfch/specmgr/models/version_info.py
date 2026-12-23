# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for the ``specmgr://version`` resource."""

from __future__ import annotations

from pydantic import BaseModel


class VersionInfo(BaseModel):
    """Installed version number of the MCP server package.

    Parameters
    ----------
    specmgr:
        Version of the ``biz-dfch-specmgr`` package.
    fastembed:
        Version of the installed ``fastembed`` package (the
        ``similarity`` extra's embedding backend), or ``None`` when the
        extra is not installed (``importlib.metadata.PackageNotFoundError``)
        -- read via ``importlib.metadata`` without importing
        ``fastembed`` itself (feat-134 Phase 7, REQ-014).
    """

    specmgr: str
    fastembed: str | None
