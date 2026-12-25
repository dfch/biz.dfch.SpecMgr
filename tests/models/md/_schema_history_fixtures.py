# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Test helpers that build schema histories in the format of ``models/md/schema_history.py`` (feat-326)."""

from __future__ import annotations

from biz.dfch.specmgr.models.md.schema_history import (
    CONVERSION_FIRST_STEP,
    ENTRY_SECTIONS,
    SchemaHistory,
    parse_schema_history,
)


def entry_text(version: str, conversion_first_step: str = CONVERSION_FIRST_STEP) -> str:
    """One well-formed ``## <version>`` entry."""
    parts = [f"## {version}", ""]
    for name in ENTRY_SECTIONS:
        body = conversion_first_step if name == "Conversion" else f"{name} of {version}."
        parts.extend([f"### {name}", "", body, ""])
    result = "\n".join(parts)
    return result


def history_text(*versions: str, title: str = "Test Schema History") -> str:
    """A well-formed history text with one entry per version, in the given order."""
    result = f"# {title}\n\nIntro.\n\n" + "\n".join(entry_text(version) for version in versions)
    return result


def injected_history(*versions: str) -> classmethod:
    """A ``schema_history`` classmethod that returns a history listing ``versions`` (newest first).

    Patch it onto a ``<Type>Frontmatter`` (``mock.patch.object(cls, "schema_history", injected_history(...))``) or
    assign it in a test-only subclass to inject a history without a packaged file.
    """
    history: SchemaHistory = parse_schema_history(history_text(*versions), source="injected")

    def schema_history(cls: type) -> SchemaHistory:  # noqa: ARG001 -- the classmethod signature
        return history

    result = classmethod(schema_history)
    return result
