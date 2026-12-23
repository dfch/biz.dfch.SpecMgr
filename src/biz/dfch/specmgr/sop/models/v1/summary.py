# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for one line of SOP listing output (Phase 2, Task 2.2).

Mirrors :class:`~biz.dfch.specmgr.dec.models.v1.summary.DecSummary`
field-for-field, for the (Phase-2, not-yet-built) ``list_sop`` tool -- a
paged MCP tool from day one per DEC ec9f5262-9912-49d0-903f-fcfb54f28c13,
so SOP has no ``specmgr://sop/list`` resource. Subclasses
:class:`~biz.dfch.specmgr.general.models.summary.DocSummary` for its
``id``/``title``/``status``/``ref`` fields (feat-13 Task 1.3, REQ-003).
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["SopSummary"]


class SopSummary(DocSummary):
    """One line of ``list_sop`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` if the file
        has not been assigned one yet (e.g. hand-authored without the
        ``id`` frontmatter key).
    title:
        The SOP's ``# {title}`` H1.
    status:
        The SOP's ``frontmatter.status`` value, verbatim.
    ref:
        The document's extensionless base name (e.g.
        ``"<uuid>-a-title"``), deliberately *not* a filename or path --
        callers must not read this off disk themselves, and it is not a tool
        input: ``get_sop`` takes the document's ``id``. Named ``ref`` rather
        than ``filename`` precisely to avoid inviting direct filesystem
        access (mirrors
        :class:`~biz.dfch.specmgr.dec.models.v1.summary.DecSummary`).
    """
