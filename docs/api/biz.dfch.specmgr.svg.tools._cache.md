# `biz.dfch.specmgr.svg.tools._cache`

Per-domain content-hash-validated read cache singleton for ``svg`` documents (feat-275-svg Phase 120).

A port of ``set.tools._cache``'s shape (see that module for the circular-import rationale:
``_io.py`` and ``_paths.py`` both depend downward on this module, and this module on neither).
Exactly one :class:`DocCache` instance exists per process for the domain.

**The full parse on every read surface (Design Notes "Read performance").** :func:`read_svg`
calls ``DocCache.read(path, parse_svg)`` exactly like the markdown domains: the whole file is
read (the specmgr block may be at any position, and the cache validates every hit against a
hash of the full content) and a miss runs the full :func:`~biz.dfch.specmgr.svg.models.v1.parse_svg`.
Unlike the markdown parsers, ``parse_svg`` has no ``language`` parameter -- ``svg`` applies no
heading mapping -- so nothing is bound to it. Because ``list_svg``, ``get_svg`` (through
``find_parse_failure``) and the id lookup all read through this one function, a failed row's
``error`` and the ``ParseFailureResult``'s ``error`` are byte-identical for the same file (DEC
9080b37c-82b3-4f63-81f1-79641d0bf14c), unconditionally.

**Test isolation.** :func:`reset_svg_cache` clears every entry; it is for tests only.

## Functions

### `invalidate_svg_cache(path: 'Path') -> 'None'`

Drop ``path``'s cached entry, if present (the generic ``delete`` tool's ``svg`` adapter).

Parameters
----------
path:
    The filesystem path whose cache entry to drop.


### `read_svg(path: 'Path') -> 'SvgDocument'`

Read and parse the ``svg`` document at ``path``, through the cache.

A file is re-parsed only when its on-disk content hash no longer matches the hash recorded
at the last read of ``path`` (DEC bfd76370-b59b-4d65-b550-a969f6c93c9d); otherwise the
cached result (or the re-raised cached failure) is returned. The file is read with
``read_text(encoding="utf-8")``, like every markdown document, so a file with undecodable
bytes raises ``UnicodeDecodeError`` before ``parse_svg`` runs (REQ-009).

Parameters
----------
path:
    The filesystem path to the ``.svg`` file.

Returns
-------
SvgDocument
    The cached or freshly parsed, validated document.


### `read_svg_text(path: 'Path', text: 'str') -> 'SvgDocument'`

Parse ``text``, already read from ``path``, through the cache (feat-275-svg Task 190.170).

The same hit/miss semantics as :func:`read_svg` (``DocCache.read_preloaded``), for a caller
that needs the text itself as well: the body it splits from ``text`` is then the body of
exactly the content that was validated, and a failure is the cached failure whose message is
byte-identical to the ``list_svg`` failed row for the same content.

Parameters
----------
path:
    The filesystem path ``text`` was read from.
text:
    The complete file text.

Returns
-------
SvgDocument
    The cached or freshly parsed, validated document.


### `reconcile_svg_cache(live_paths: 'Iterable[Path]') -> 'None'`

Drop every cached entry whose path is not in ``live_paths``.

Parameters
----------
live_paths:
    The current, live set of on-disk paths of the ``svg`` domain.


### `reset_svg_cache() -> 'None'`

Clear every cached entry. Test-only: not for production use.

