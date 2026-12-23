# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for one line of TXT listing output (Phase 110, ``list_txt``).

Mirrors :class:`~biz.dfch.specmgr.vcr.models.v1.summary.VcrSummary`
field-for-field, for the (Phase-110, not-yet-built) ``list_txt`` tool -- a
paged MCP tool from day one per DEC ec9f5262-9912-49d0-903f-fcfb54f28c13,
so TXT has no ``specmgr://txt/list`` resource. Subclasses
:class:`~biz.dfch.specmgr.general.models.summary.DocSummary` for its
``id``/``title``/``status``/``ref`` fields, with no extra fields (the plan
does not call for exposing anything of the free-form body in the listing).
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["TxtSummary"]


class TxtSummary(DocSummary):
    """One line of ``list_txt`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` if the file
        has not been assigned one yet (e.g. hand-authored without the
        ``id`` frontmatter key).
    title:
        The free-form text document's ``# {title}`` H1.
    status:
        The free-form text document's ``frontmatter.status`` value, verbatim.
    ref:
        The document's extensionless base name (e.g.
        ``"<uuid>-a-title"``), deliberately *not* a filename or path --
        callers must not read this off disk themselves, and it is not a tool
        input: ``get_txt`` takes the document's ``id``. Named ``ref`` rather
        than ``filename`` precisely to avoid inviting direct filesystem
        access (mirrors
        :class:`~biz.dfch.specmgr.vcr.models.v1.summary.VcrSummary`).
    """
