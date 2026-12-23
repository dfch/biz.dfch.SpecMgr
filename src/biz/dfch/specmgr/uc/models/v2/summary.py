# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for one line of UC listing output (Task 3.1.6).

Mirrors ``biz.dfch.specmgr.req.models.v1.summary.ReqSummary`` field-for-field.
Subclasses :class:`~biz.dfch.specmgr.general.models.summary.DocSummary` for
its ``id``/``title``/``status``/``ref`` fields (feat-13 Task 1.3, REQ-003).
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["UcSummary"]


class UcSummary(DocSummary):
    """One line of ``specmgr://uc/list`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` if the file
        has not been assigned one yet (e.g. hand-authored without the
        ``id`` frontmatter key).
    title:
        The use case's ``# {name}`` H1.
    status:
        The use case's ``frontmatter.status`` value, verbatim.
    ref:
        The document's extensionless base name (e.g.
        ``"<uuid>-a-title"``), deliberately *not* a filename or path --
        callers must not read this off disk themselves, and it is not a tool
        input: ``get_uc`` takes the document's ``id``. Named ``ref`` rather
        than ``filename`` precisely to avoid inviting direct filesystem
        access.
    """
