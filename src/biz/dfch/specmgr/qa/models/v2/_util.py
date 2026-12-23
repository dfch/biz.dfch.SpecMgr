# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared, private constants for the ``qa.models.v2`` subpackage."""

from __future__ import annotations

#: The generated-schema layout version for ``docs/qa_schema.json``. Matches
#: this package's own folder name (``qa/models/v2``) -- bump only when a
#: breaking change to the *generated schema's* structure warrants a new
#: ``vN`` sibling package, not on every minor field addition. Consumed by
#: ``commands.schema.generate_qa_schema()`` as the emitted JSON's
#: ``"$comment"`` value, so a caller that cached an earlier fetch can detect
#: the schema changed shape without diffing the whole document. Deliberately
#: a bare token (``"v2"``, no ``"qa "`` prefix) -- the doc type is already
#: unambiguous from context (file name / resource URI).
SCHEMA_COMMENT_VERSION = "v2"
