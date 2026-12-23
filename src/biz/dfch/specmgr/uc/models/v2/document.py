# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for a full use-case document (frontmatter + body).

`UcDocument` holds no file/id/path information itself -- that lives on `frontmatter.id`.

Frontmatter *stripping* is deliberately not this module's responsibility
(feat-5-md-model-parser's REQ-003/`MarkdownFrontmatter`'s own convention):
a caller splits a raw `.md` file's `---...---` block from its body via
`python-frontmatter` (`frontmatter.loads(text)`), validates `.metadata` as
`UcFrontmatter` and `.content` as `UseCase.from_text(...)` separately, then
constructs a `UcDocument` from the two already-parsed pieces -- there is no
`UcDocument.from_text`/parser function here (a separate, not-yet-ported
concern; see `.specmgr/feat/feat-4-use-cases/README.md`).
"""

from __future__ import annotations

from pydantic import BaseModel

from .frontmatter import UcFrontmatter
from .use_case import UseCase

__all__ = ["UcDocument"]


class UcDocument(BaseModel):
    """A full use-case document: YAML frontmatter and body.

    Parameters
    ----------
    frontmatter:
        The YAML frontmatter block. See :class:`UcFrontmatter`.
    body:
        The parsed use-case sections. See :class:`UseCase`.
    """

    frontmatter: UcFrontmatter
    body: UseCase
