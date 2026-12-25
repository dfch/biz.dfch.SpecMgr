# `biz.dfch.specmgr.svg.tools.adopt_svg`

``@mcp.tool()`` wrapper: adopt_svg (feat-275-svg Phase 120, REQ-013).

``adopt_svg`` is ``create_svg`` for a file: an agent cannot pass megabytes of SVG text as a tool
argument, so the tool reads the SVG file at ``path`` and stores its text under the rules of
``create_svg`` (REQ-012). The file at ``path`` is never changed or moved, unless it is the stored
file of the document itself. The source path is not confined, following ``parse_svg`` and every
other ``parse_<d>``, which read any path they are given.

With the ``id`` of an existing document the call imports the file again for that document
instead of creating one (a regenerated diagram, or a stored file that another tool damaged):

- the stored document parses: its frontmatter is kept (``updated`` bumped) and its body is
  replaced;
- the stored file does not parse (for example an optimizer removed the specmgr block): a fresh
  block with that ``id`` is written -- except when its block was written with a newer schema
  version (feat-326 REQ-014; a newer SpecMgr may have written it, so a fresh block would downgrade
  it): then nothing is written and the non-raising ``ValidateResult`` carries the version error
  (``written with a newer schema version``), recognised structurally (the
  ``SchemaVersionNewerError`` of the version validator), never by text;
- in both cases the document keeps its ``id``, its path and its file name, and ``path`` may be
  the stored file itself;
- when the incoming file has no root ``title`` and no ``title`` parameter is passed, the stored
  document's root ``title`` is inserted; only when the stored file gives no title either is the
  missing title a content failure that names the ``title`` parameter.

For EN an ``id`` that names no document is the domain's not-found error. For another language
the ``id`` names the EN source (a missing EN source is the feat-197 not-found error): the
variant is created when it does not exist yet (like ``create_svg``, so its title comes from the
file or the ``title`` parameter) and imported again when it does.

The tool needs no lock of its own: it takes the document lock of the target ``(id, language)``
like every write. A new EN document (no ``id``) gets a fresh id and takes no lock, like
``create_svg``.

The id and language are checked with the registry-aware ``validate_id``/``guard_language``
(``svg.tools._content``), before any file access. The source file's size is checked with
``stat()`` against the body and block limits together before the file is read into memory
(feat-275-svg Task 190.160): a larger file is the non-raising ``ValidateResult``, and nothing
is read.

## Functions

### `_adopt_for_id(content: 'str', title: 'str | None', id_: 'str', language: 'str') -> 'AdoptSvgResult | ValidateResult'`

Import ``content`` again for document ``id_`` of ``language``, or create the ``language`` variant.


### `_adopt_new(content: 'str', title: 'str | None') -> 'AdoptSvgResult | ValidateResult'`

Store ``content`` as a new EN document with a fresh id (the ``create_svg`` case).


### `_fresh_frontmatter(id_: 'str') -> 'SvgFrontmatter'`

Return a fresh frontmatter with ``id_``: status ``draft``, ``created`` = ``updated`` = now.


### `_invalid(error: 'Exception') -> 'ValidateResult'`

Return the non-raising content-failure result for ``error``.


### `_newer_version_error(path: 'Path') -> 'Exception | None'`

Return the parse error of a stored file whose block was written with a newer schema version, else ``None``.

feat-326 REQ-014: such a block may come from a newer SpecMgr, so ``adopt_svg`` must not replace it with a
fresh one (that would downgrade the document). The file is parsed again here, uncached (a failure
reconstructed by the read cache has no exception chain), and the newer case is recognised structurally by
``is_schema_version_newer`` (the ``SchemaVersionNewerError`` the version validator raises), never by text.
A file that cannot be read gives ``None`` (the caller's other failure paths handle it).


### `_readable_title(path: 'Path') -> 'str | None'`

Return the root ``title`` text a stored file that does not parse still gives, or ``None``.

The file gives a title when it is well-formed far enough to locate its root ``title``
element and that element is not empty (REQ-013). A file that is not valid UTF-8 gives no
title, like any other unreadable one, so the ``title`` parameter is needed (feat-275-svg Task
250.130, full review G7). The lookup before this call already raises the shared
``UnicodeDecodeError`` for a stored file that is not UTF-8 (the markdown domains' read path,
issue #279), so this case is reached when the file is replaced between the two reads.


### `_stored_state(base_dir: 'Path', id_: 'str', is_variant: 'bool') -> 'tuple[Path | None, SvgFrontmatter, str | None, Exception | None]'`

Return the stored file of ``id_``, the frontmatter to write, the fallback title and a newer-version error.

Returns
-------
tuple[Path | None, SvgFrontmatter, str | None, Exception | None]
    ``(path, frontmatter, title, newer)``: for a stored document that parses, its path, its
    frontmatter with ``updated`` bumped and ``version`` set to the schema version (the version the write
    writes), its title and ``None``; for a stored file that does
    not parse, its path, a fresh frontmatter with ``id_``, the title it still gives (or
    ``None``) and, when its block was written with a newer schema version, that parse error
    (else ``None``); for a variant that does not exist yet, ``None``, a fresh frontmatter,
    ``None`` and ``None``.

Raises
------
SvgNotFoundError
    For EN, no file of ``id_`` exists at all.


### `adopt_svg(path: 'str', title: 'str | None' = None, id: 'str | None' = None, language: 'str' = 'en') -> 'AdoptSvgResult | ValidateResult'`

Store the SVG file at ``path`` as a new ``svg`` document, or import it again for document ``id``.

Parameters
----------
path:
    The SVG file to read: any readable path with the suffix ``.svg``.
title:
    The artifact title, inserted as the root ``title`` element when the file has none.
id:
    The id of the existing document to import the file again for (for a non-default
    ``language``: the shared id of the EN source, required).
language:
    The language of the stored document (default ``"en"``).

Returns
-------
AdoptSvgResult | ValidateResult
    The stored document's frontmatter and absolute path, or, on a content failure or a stored
    block written with a newer schema version (``written with a newer schema version``), the
    non-raising ``ValidateResult``; nothing is changed in that case.

Raises
------
ValueError
    A caller-usage error, before any file access (see the tool description).
OSError
    ``path`` is missing (``FileNotFoundError``) or unreadable.
SvgNotFoundError
    For EN, ``id`` names no document; for another language, the EN source does not exist.

