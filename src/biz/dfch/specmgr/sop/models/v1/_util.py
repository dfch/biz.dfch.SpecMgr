# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared, private constants for the ``sop.models.v1`` subpackage."""

from __future__ import annotations

#: The generated-schema layout version for ``docs/sop_schema.json``. Matches
#: this package's own folder name (``sop/models/v1``) -- bump only when a
#: breaking change to the *generated schema's* structure warrants a new
#: ``vN`` sibling package, not on every minor field addition. Consumed by
#: ``commands.schema.generate_sop_schema()`` as the emitted JSON's
#: ``"$comment"`` value, so a caller that cached an earlier fetch can detect
#: the schema changed shape without diffing the whole document. Deliberately
#: a bare token (``"v1"``, no ``"sop "`` prefix) -- the doc type is already
#: unambiguous from context (file name / resource URI).
SCHEMA_COMMENT_VERSION = "v1"
