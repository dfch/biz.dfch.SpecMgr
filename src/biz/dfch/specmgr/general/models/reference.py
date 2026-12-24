# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""One row of the generic ``list_references`` tool's ``PagedResult`` (feat-144-ref-artifact Phase 2).

The ``list_references`` tool (``general.tools.list_references``)
regex-extracts every ``<TYPE> <id>`` cross-reference from one source
document's frontmatter-stripped body (the UUID tags with a canonical
uuid id, plus the ``FEAT`` tag carrying the full ``feat-NNN-slug`` id or
the bare ``feat-NNN`` number), deduplicates repeated occurrences of the
same reference (first-occurrence order preserved), resolves each unique
reference to the referenced document in its own target domain, and returns
one :class:`ReferenceRow` per unique reference, paged
(``PagedResult[ReferenceRow]`` via the shared ``list_*`` mechanism, DEC
ec9f5262). A reference that cannot be resolved on disk still yields a row --
``title``/``path`` are ``None`` and ``error`` carries the target domain's
own not-found message (``list_*``-style inline failure) instead of the tool
raising.
"""

from __future__ import annotations

from pydantic import BaseModel

__all__ = ["ReferenceRow"]


class ReferenceRow(BaseModel):
    """One cross-reference extracted from a source document, plus its resolution outcome.

    Parameters
    ----------
    type:
        The referenced document's target domain name, lowercase -- one of
        ``general.tools._references.REFERENCE_TYPES``, derived from the
        shared reference-tag vocabulary ``models.md._reference_tags``
        (``gol``/``prb``/``qa``/``uc``/``req``/``rsk``/``dec``/``vcr``/
        ``sysrs``/``txt``/``svg``/``sop``/``tsk``/``set``/``feat``; the
        reference tag itself is the uppercase form of this value).
    id:
        The referenced document's own specmgr-assigned identifier, as it
        appeared in the source body (lowercased) -- a canonical
        lowercase-hex UUID for the UUID tags, or, for ``feat``, the
        full ``feat-NNN-slug`` id or the bare ``feat-NNN`` number.
    title:
        The referenced document's ``# {title}`` H1, re-derived from the
        resolved document on disk (``doc.body.text`` for the single-file target
        domains, the ``feat`` H1 with its ``Feature: `` prefix stripped
        via ``feature_title``) -- or
        ``None`` if the reference could not be resolved (``error`` is
        set).
    path:
        The referenced document's real, absolute (``.resolve()``d)
        on-disk file path, for a caller that wants to read it directly
        instead of going through the matching ``get_<domain>`` tool -- or
        ``None`` if the reference could not be resolved (``error`` is
        set).
    error:
        ``None`` for a successfully resolved reference. Otherwise, the
        ``str()`` of the target domain's ``XNotFoundError`` raised while
        resolving this reference, so a caller can see *why* it failed
        without a second round trip.
    """

    type: str
    id: str
    title: str | None = None
    path: str | None = None
    error: str | None = None
