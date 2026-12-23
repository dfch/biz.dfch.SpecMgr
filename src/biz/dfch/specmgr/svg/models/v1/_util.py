# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared, private constants for the ``svg.models.v1`` subpackage."""

from __future__ import annotations

#: The schema-layout version marker written into the ``$comment`` key of the generated JSON
#: Schema (``commands/schema.py``), the same marker every markdown domain carries. Also the
#: source of ``SvgFrontmatter.SCHEMA_VERSION`` (feat-307); it lives here, not in
#: ``document.py``, because ``document.py`` imports ``frontmatter.py``.
SCHEMA_COMMENT_VERSION = "v1"
