# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic models used by the ``biz-dfch-specmgr`` MCP server."""

from .config_info import (
    ConfigInfo,
    DiagramConfig,
    DomainConfig,
    PlantumlConfig,
    PlantumlSourceConfig,
    SimilarityConfig,
)
from .iso25010 import Characteristic, Iso25010, SubCharacteristic, parse_iso25010
from .version_info import VersionInfo

__all__ = [
    "Characteristic",
    "ConfigInfo",
    "DiagramConfig",
    "DomainConfig",
    "Iso25010",
    "PlantumlConfig",
    "PlantumlSourceConfig",
    "SimilarityConfig",
    "SubCharacteristic",
    "VersionInfo",
    "parse_iso25010",
]
