# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for one line of PRB listing output (Phase 2, Task 2.3).

Mirrors :class:`~biz.dfch.specmgr.tsk.models.v1.summary.TskSummary`/
:class:`~biz.dfch.specmgr.qa.models.v2.summary.QaSummary` field-for-field,
for the (Phase-3, not-yet-built) ``list_prb`` tool. Subclasses
:class:`~biz.dfch.specmgr.general.models.summary.DocSummary` for its
``id``/``title``/``status``/``ref`` fields (feat-13 Task 1.3, REQ-003).
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["PrbSummary"]


class PrbSummary(DocSummary):
    """One line of ``list_prb`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` if the file
        has not been assigned one yet (e.g. hand-authored without the
        ``id`` frontmatter key).
    title:
        The problem statement's ``# {title}`` H1.
    status:
        The problem statement's ``frontmatter.status`` value, verbatim.
    ref:
        The document's extensionless base name (e.g.
        ``"<uuid>-a-title"``), deliberately *not* a filename or path --
        callers must not read this off disk themselves, and it is not a tool
        input: ``get_prb`` takes the document's ``id``. Named ``ref`` rather
        than ``filename`` precisely to avoid inviting direct filesystem
        access (mirrors
        :class:`~biz.dfch.specmgr.tsk.models.v1.summary.TskSummary`).
    """
