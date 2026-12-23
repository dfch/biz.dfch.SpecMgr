# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for one line of SYSRS listing output (Phase 2, Task 2.4).

Mirrors :class:`~biz.dfch.specmgr.sop.models.v1.summary.SopSummary`
field-for-field, for the (Phase-3, not-yet-built) ``list_sysrs`` tool -- a
paged MCP tool from day one per DEC ec9f5262-9912-49d0-903f-fcfb54f28c13,
so SYSRS has no ``specmgr://sysrs/list`` resource. Subclasses
:class:`~biz.dfch.specmgr.general.models.summary.DocSummary` for its
``id``/``title``/``status``/``ref`` fields (feat-13 Task 1.3, REQ-003) --
plain, no extras, same as SOP's own summary.
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["SysrsSummary"]


class SysrsSummary(DocSummary):
    """One line of ``list_sysrs`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` if the file
        has not been assigned one yet (e.g. hand-authored without the
        ``id`` frontmatter key).
    title:
        The SYSRS document's ``# System Requirements Specification: {title}`` H1.
    status:
        The SYSRS document's ``frontmatter.status`` value, verbatim.
    ref:
        The document's extensionless base name (e.g.
        ``"<uuid>-a-title"``), deliberately *not* a filename or path --
        callers must not read this off disk themselves, and it is not a tool
        input: ``get_sysrs`` takes the document's ``id``. Named ``ref`` rather
        than ``filename`` precisely to avoid inviting direct filesystem
        access (mirrors
        :class:`~biz.dfch.specmgr.sop.models.v1.summary.SopSummary`).
    """
