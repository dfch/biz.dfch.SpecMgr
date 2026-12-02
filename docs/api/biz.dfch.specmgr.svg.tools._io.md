# `biz.dfch.specmgr.svg.tools._io`

Thin file read helpers over ``parse_svg`` (feat-275-svg Phase 120).

The markdown domains' module and signature (``set.tools._io``): :func:`load_by_id` resolves an
id under a language's base directory and reads the document through the cache. There is no
``svg``-own reader: every read goes through ``._cache.read_svg`` and therefore through
``read_text(encoding="utf-8")``, like every markdown document (REQ-009). ``read_svg`` is
re-exported here unchanged, as in every markdown domain.

The shared ``general.tools._language_variants`` module imports ``svg_base_dir``,
``load_by_id`` and ``read_svg`` by these names for every language-aware domain once ``svg`` is
in the registry (Design Notes "Generic-tool coupling"), so their signatures are the markdown
domains' ones.

The second, independent ``read_svg`` call of :func:`load_by_id` is guarded against a vanished
or changed file exactly like ``set.tools._io.load_by_id``: a parse failure or a
``FileNotFoundError`` between the scan and this read becomes :class:`._paths.SvgNotFoundError`.

## Functions

### `load_by_id(base_dir: 'Path', id_: 'str') -> 'tuple[Path, SvgDocument]'`

Resolve ``id_`` under ``base_dir`` and read the matching ``svg`` document.

Parameters
----------
base_dir:
    The language's own directory to scan for its sharded ``*.svg`` files.
id_:
    The id to look up.

Returns
-------
tuple[Path, SvgDocument]
    The resolved file path and the parsed document.

Raises
------
SvgNotFoundError
    No parseable file has this id, or the resolved file fails this function's own second
    read (a concurrent change or delete).

