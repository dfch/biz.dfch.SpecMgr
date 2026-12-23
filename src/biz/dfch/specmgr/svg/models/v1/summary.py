# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pydantic model for one line of ``svg`` listing output (``list_svg``, feat-275-svg Phase 120).

Mirrors :class:`~biz.dfch.specmgr.set.models.v1.summary.SetSummary` field for field: a
:class:`~biz.dfch.specmgr.general.models.summary.DocSummary` subclass with no extra fields. The
``title`` of a row is the artifact title, the whitespace-normalized text of the root ``title``
element (REQ-008).
"""

from __future__ import annotations

from ....general.models.summary import DocSummary

__all__ = ["SvgSummary"]


class SvgSummary(DocSummary):
    """One line of ``list_svg`` output.

    Parameters
    ----------
    id:
        The document's specmgr-assigned identifier, or ``None`` for a file that failed to parse
        (for example a file at a shard position that has no specmgr block yet, REQ-016).
    title:
        The artifact title: the text of the root ``title`` element.
    status:
        The ``frontmatter.status`` value, verbatim (one of ``draft``/``review``/``final``).
    ref:
        The document's extensionless base name (``"<uuid>-<slug>"``), deliberately not a file
        name or a tool input: ``get_svg`` takes the document's ``id``.
    """
