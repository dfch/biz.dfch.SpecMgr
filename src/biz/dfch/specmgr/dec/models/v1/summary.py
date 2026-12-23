# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for one line of DEC listing output (Phase 2, Task 2.3).

Mirrors :class:`~biz.dfch.specmgr.gol.models.v1.summary.GolSummary`
field-for-field, for the (Phase-2, not-yet-built) ``list_dec`` tool -- a
paged MCP tool from day one per DEC ec9f5262-9912-49d0-903f-fcfb54f28c13,
so DEC has no ``specmgr://dec/list`` resource. Subclasses
:class:`~biz.dfch.specmgr.general.models.summary.DocSummary` for its
``id``/``title``/``status``/``ref`` fields (feat-13 Task 1.3, REQ-003).
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["DecSummary"]


class DecSummary(DocSummary):
    """One line of ``list_dec`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` if the file
        has not been assigned one yet (e.g. hand-authored without the
        ``id`` frontmatter key).
    title:
        The decision's ``# {title}`` H1.
    status:
        The decision's ``frontmatter.status`` value, verbatim.
    ref:
        The document's extensionless base name (e.g.
        ``"<uuid>-a-title"``), deliberately *not* a filename or path --
        callers must not read this off disk themselves, and it is not a tool
        input: ``get_dec`` takes the document's ``id``. Named ``ref`` rather
        than ``filename`` precisely to avoid inviting direct filesystem
        access (mirrors
        :class:`~biz.dfch.specmgr.gol.models.v1.summary.GolSummary`).
    """
