# `biz.dfch.specmgr.models.md._reference_tags`

The shared reference-tag vocabulary: the single source of every ``<TAG> <id>`` tag list (feat-326, REQ-001).

A reference tag is the uppercase name of a doc type (``REQ``, ``SOP``, ``FEAT``, ...) followed by the id of
a document of that type. This module holds the vocabulary -- per tag the tag itself, its lowercase target
domain and the shape of its id (a canonical UUID for every tag except ``FEAT``, whose id is the full
``feat-NNN-slug`` folder name or the bare ``feat-NNN`` number) -- and the values derived from it:

- the reference scanner (``general.tools._references``) derives its ``_UUID_REFERENCE_TYPES``,
  ``REFERENCE_TYPES`` and both extraction patterns from it;
- ``set``'s ``## Items`` patterns (``set.models.v1.body``) are built from it;
- the ``list_references`` tool description names the tags through :func:`reference_tag_list`.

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

## Classes

### `ReferenceIdShape`

The shape of the id that follows a reference tag.


### `ReferenceTag`

One entry of the reference-tag vocabulary.

Parameters
----------
tag:
    The uppercase tag as it is written in a document (``REQ``).
domain:
    The lowercase target domain the tag names (``req``); always ``tag.lower()``.
id_shape:
    The shape of the id that follows the tag.


## Functions

### `_entries(id_shape: 'ReferenceIdShape | None') -> 'tuple[ReferenceTag, ...]'`

The vocabulary entries with ``id_shape`` (all entries for ``None``), in vocabulary order.


### `reference_tag_alternation(id_shape: 'ReferenceIdShape | None' = None) -> 'str'`

The regex alternation of the uppercase tags with ``id_shape`` (all tags for ``None``): ``GOL|PRB|...``.


### `reference_tag_domains(id_shape: 'ReferenceIdShape | None' = None) -> 'tuple[str, ...]'`

The lowercase target domains of the tags with ``id_shape`` (all tags for ``None``), in vocabulary order.


### `reference_tag_list(id_shape: 'ReferenceIdShape | None' = None, separator: 'str' = '/') -> 'str'`

The uppercase tags with ``id_shape`` (all tags for ``None``) joined by ``separator``, for prose.

