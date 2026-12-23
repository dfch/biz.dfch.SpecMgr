# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Opt-in `MarkdownSection3` variant allowing a leading explanatory comment."""

from __future__ import annotations

from pydantic import Field

from .markdown_comment import MarkdownComment
from .markdown_section3 import MarkdownSection3


class MarkdownSection3WithComment(MarkdownSection3):
    """Adds an optional leading `<!-- ... -->` comment before another field.

    Must be paired with >=1 other declared field to hold the section's body
    content -- comment-only use raises (see `get_extent`/`from_text`).
    """

    comment: MarkdownComment | None = Field(
        default=None, description="Optional explanatory HTML comment (`<!-- ... -->`)."
    )

    @classmethod
    def get_extent(cls, text: str) -> int:
        """Enforce the >=1-other-field constraint, then defer to `MarkdownSection3.get_extent`."""
        assert len(cls._get_field_names()) > 1, (
            f"{cls.__name__}: 'comment' must be paired with at least one other declared field "
            "to absorb the section's body content"
        )
        return super().get_extent(text)

    @classmethod
    def from_text(cls, text: str, *, _path: str = "", _offset: int = 0) -> MarkdownSection3WithComment:
        """Enforce the >=1-other-field constraint, then defer to `MarkdownSection3.from_text`."""
        assert len(cls._get_field_names()) > 1, (
            f"{cls.__name__}: 'comment' must be paired with at least one other declared field "
            "to absorb the section's body content"
        )
        return super().from_text(text, _path=_path, _offset=_offset)
