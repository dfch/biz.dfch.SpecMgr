# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The shared reference-tag vocabulary: the single source of every ``<TAG> <id>`` tag list (feat-326, REQ-001).

A reference tag is the uppercase name of a doc type (``REQ``, ``SOP``, ``FEAT``, ...) followed by the id of
a document of that type. This module holds the vocabulary -- per tag the tag itself, its lowercase target
domain and the shape of its id (a canonical UUID for every tag except ``FEAT``, whose id is the full
``feat-NNN-slug`` folder name or the bare ``feat-NNN`` number) -- and the values derived from it:

- the reference scanner (``general.tools._references``) derives its ``_UUID_REFERENCE_TYPES``,
  ``REFERENCE_TYPES`` and both extraction patterns from it;
- ``set``'s ``## Items`` patterns (``set.models.v1.body``) are built from it;
- the ``list_references`` tool description names the tags through :func:`reference_tag_list`;
- the ``### Other Artifacts`` item pattern (``models.md.common_sections.OtherArtifactsBase``) is
  :func:`build_reference_item_pattern`.

It lives in the models layer (stdlib only, no ``general`` import), so a body model can import it without
pulling in the ``mcp`` extra. DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2 records the rule: every doc type of
the shared domain registry (``general.tools._domains``) is a reference tag unless it is in
:data:`REFERENCE_TAG_OPT_OUTS` with a reason; ``tests/models/md/test_reference_tags.py`` fails for a registry
domain that is in neither. The opt-out list is empty: every doc type is a tag.

Order: the tags keep the order the scanner has used since feat-144 (``GOL`` to ``SVG``), then the three
tags feat-326 added (``SOP``, ``TSK``, ``SET``), then ``FEAT`` last (the one non-UUID tag), so the scanner
pattern and the tool description keep their existing order and only gain the new tags. The reference
graph's own tables (``general.models.reference_graph``) are import-free by design and keep the registry
order; a test keeps them equal to this vocabulary as sets.

Like every other private (``_``-prefixed) shared helper in ``models/md``, this module is not re-exported
from ``models/md/__init__.py`` -- callers import it directly.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from ._cross_reference import FEAT_ID_PATTERN, UUID_PATTERN

__all__ = [
    "FEAT_ID_PREFIX",
    "FEAT_ID_SLUG",
    "FEAT_REFERENCE_ID_PATTERN",
    "REFERENCE_TAGS",
    "REFERENCE_TAG_OPT_OUTS",
    "ReferenceIdShape",
    "ReferenceTag",
    "build_reference_item_pattern",
    "reference_tag_alternation",
    "reference_tag_domains",
    "reference_tag_list",
]


class ReferenceIdShape(Enum):
    """The shape of the id that follows a reference tag."""

    UUID = "uuid"
    """A canonical lowercase 8-4-4-4-12 hex UUID (``models.md._cross_reference.UUID_PATTERN``)."""

    FEAT = "feat"
    """A full ``feat-NNN-slug`` folder name or a bare ``feat-NNN`` number (:data:`FEAT_REFERENCE_ID_PATTERN`)."""


@dataclass(frozen=True)
class ReferenceTag:
    """One entry of the reference-tag vocabulary.

    Parameters
    ----------
    tag:
        The uppercase tag as it is written in a document (``REQ``).
    domain:
        The lowercase target domain the tag names (``req``); always ``tag.lower()``.
    id_shape:
        The shape of the id that follows the tag.
    """

    tag: str
    domain: str
    id_shape: ReferenceIdShape

    def __post_init__(self) -> None:
        assert re.fullmatch(r"[A-Z]+", self.tag), f"a reference tag is uppercase letters only: {self.tag!r}"
        assert self.domain == self.tag.lower(), f"the domain of tag {self.tag!r} must be {self.tag.lower()!r}"


#: The reference-tag vocabulary, in the order every derived pattern, list and description uses (see the
#: module docstring for why this order). The tags are written once here; every other tag list in ``src/``
#: is derived from this tuple or asserted against it (REQ-001, pinned by ``tests/test_reference_tag_lists.py``).
REFERENCE_TAGS: tuple[ReferenceTag, ...] = (
    ReferenceTag("GOL", "gol", ReferenceIdShape.UUID),
    ReferenceTag("PRB", "prb", ReferenceIdShape.UUID),
    ReferenceTag("QA", "qa", ReferenceIdShape.UUID),
    ReferenceTag("UC", "uc", ReferenceIdShape.UUID),
    ReferenceTag("REQ", "req", ReferenceIdShape.UUID),
    ReferenceTag("RSK", "rsk", ReferenceIdShape.UUID),
    ReferenceTag("DEC", "dec", ReferenceIdShape.UUID),
    ReferenceTag("VCR", "vcr", ReferenceIdShape.UUID),
    ReferenceTag("SYSRS", "sysrs", ReferenceIdShape.UUID),
    ReferenceTag("TXT", "txt", ReferenceIdShape.UUID),
    ReferenceTag("SVG", "svg", ReferenceIdShape.UUID),
    ReferenceTag("SOP", "sop", ReferenceIdShape.UUID),
    ReferenceTag("TSK", "tsk", ReferenceIdShape.UUID),
    ReferenceTag("SET", "set", ReferenceIdShape.UUID),
    ReferenceTag("FEAT", "feat", ReferenceIdShape.FEAT),
)

assert len({entry.tag for entry in REFERENCE_TAGS}) == len(REFERENCE_TAGS), "a reference tag is listed twice"

#: The registry domains that are deliberately not reference tags: ``(domain, reason)`` pairs (REQ-003,
#: DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2). A domain of the shared domain registry must be either a
#: tag of :data:`REFERENCE_TAGS` or listed here with a non-empty reason; the test
#: ``tests/models/md/test_reference_tags.py`` fails otherwise. Empty: every doc type is a reference tag.
REFERENCE_TAG_OPT_OUTS: tuple[tuple[str, str], ...] = ()

_FEAT_FULL_ID_SHAPE = FEAT_ID_PATTERN.pattern.removeprefix("^").removesuffix("$")
_FEAT_ID_SPLIT = re.split(r"-(?=\[[^\]]*\]\+?$)", _FEAT_FULL_ID_SHAPE, maxsplit=1)
assert len(_FEAT_ID_SPLIT) == 2, (
    f"the shared full feat id shape {_FEAT_FULL_ID_SHAPE!r} must stay of the form "
    "'<number-part>-<slug-class><quantifier>' so it can be split into its number prefix and slug parts "
    "(feat-177-list-ref-feat, Task 100.100)"
)

#: The number prefix of the full feat id shape (``feat-[0-9]+``): the bare ``feat-NNN`` id.
FEAT_ID_PREFIX: str = _FEAT_ID_SPLIT[0]

#: The slug class of the full feat id shape, with its quantifier (``[a-z0-9-]+``).
FEAT_ID_SLUG: str = _FEAT_ID_SPLIT[1]

assert re.fullmatch(r"feat-\[[^\]]*\]\+", FEAT_ID_PREFIX), (
    f"the shared full feat id shape's number prefix {FEAT_ID_PREFIX!r} must be exactly 'feat-' plus "
    "ONE character class with a '+' quantifier (the bare/full id boundary) (feat-177-list-ref-feat, review round)"
)

#: The unanchored id pattern of a ``FEAT`` reference: the full ``feat-NNN-slug`` or the bare ``feat-NNN``.
FEAT_REFERENCE_ID_PATTERN: str = f"{FEAT_ID_PREFIX}(?:-{FEAT_ID_SLUG})?"


def _entries(id_shape: ReferenceIdShape | None) -> tuple[ReferenceTag, ...]:
    """The vocabulary entries with ``id_shape`` (all entries for ``None``), in vocabulary order."""
    result = tuple(entry for entry in REFERENCE_TAGS if id_shape is None or entry.id_shape is id_shape)
    return result


def reference_tag_domains(id_shape: ReferenceIdShape | None = None) -> tuple[str, ...]:
    """The lowercase target domains of the tags with ``id_shape`` (all tags for ``None``), in vocabulary order."""
    result = tuple(entry.domain for entry in _entries(id_shape))
    return result


def reference_tag_alternation(id_shape: ReferenceIdShape | None = None) -> str:
    """The regex alternation of the uppercase tags with ``id_shape`` (all tags for ``None``): ``GOL|PRB|...``."""
    result = "|".join(entry.tag for entry in _entries(id_shape))
    return result


def reference_tag_list(id_shape: ReferenceIdShape | None = None, separator: str = "/") -> str:
    """The uppercase tags with ``id_shape`` (all tags for ``None``) joined by ``separator``, for prose."""
    result = separator.join(entry.tag for entry in _entries(id_shape))
    return result


def build_reference_item_pattern() -> str:
    """The full-line pattern of a ``<TAG> <id>: <title>`` item with any tag of the vocabulary (feat-326, REQ-006).

    The combined UUID-or-FEAT counterpart of ``models.md._cross_reference.build_cross_reference_pattern``,
    which builds UUID tags only. It lives here, not next to that builder, because this module imports
    ``_cross_reference`` (an import back would be a cycle). The tag is uppercase; a UUID tag takes a
    canonical lowercase UUID (``UUID_PATTERN``), ``FEAT`` the full ``feat-NNN-slug`` or the bare ``feat-NNN``
    (:data:`FEAT_REFERENCE_ID_PATTERN`) -- the same id shapes as ``set``'s ``## Items``. Match it with
    ``re.fullmatch`` and ``re.DOTALL`` (a soft-wrapped title keeps its newline). The named groups
    ``uuid_tag``/``uuid_id`` or ``feat_tag``/``feat_id`` carry the ``(tag, id)`` pair of a match.

    Returns:
        The anchored pattern string.
    """
    uuid_branch = rf"(?P<uuid_tag>{reference_tag_alternation(ReferenceIdShape.UUID)}) (?P<uuid_id>{UUID_PATTERN})"
    feat_branch = (
        rf"(?P<feat_tag>{reference_tag_alternation(ReferenceIdShape.FEAT)}) (?P<feat_id>{FEAT_REFERENCE_ID_PATTERN})"
    )
    result = rf"^(?:{uuid_branch}|{feat_branch}): .+$"
    return result
