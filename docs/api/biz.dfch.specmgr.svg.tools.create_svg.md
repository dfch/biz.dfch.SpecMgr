# `biz.dfch.specmgr.svg.tools.create_svg`

``@mcp.tool()`` wrapper: create_svg (feat-275-svg Phase 120, REQ-012).

``create_svg`` stores caller-supplied SVG text as a new ``svg`` document, like every
``create_<d>``: specmgr owns the frontmatter and writes a fresh specmgr block (status ``draft``,
``version`` the type's current schema version (the newest entry of its schema history)
``SvgFrontmatter.SCHEMA_VERSION``, ``created`` = ``updated`` =
now, no ``classification``). ``content`` is the body: one block inside it is removed without
being read (REQ-012), the root ``title`` comes from the content or from the ``title`` parameter,
and the composed text is validated in full before anything is written (REQ-005). A content
failure returns the non-raising ``ValidateResult`` and writes nothing (DEC
f14f125e-eaad-4f4f-a6fd-3c931bed726e); caller-usage errors raise ``ValueError`` before any file
access.

**Language variants (feat-197-i18n).** The markdown domains' rules, unchanged: with
``language`` omitted/``"en"`` a fresh id is assigned and ``id`` must be omitted; with another
language ``id`` is the shared id of the existing EN source, the variant is written under the EN
source's exact file name into ``docs/svg/{language}/<id[:2]>/``, and an existing variant is never
overwritten (``FileExistsError``; ``adopt_svg`` imports a file again for an existing variant).

The id and language are checked with the registry-aware ``validate_id``/``guard_language``
(``svg.tools._content``), with the markdown domains' messages.

## Functions

### `_write_variant(id_: 'str', language: 'str', text: 'str') -> 'None'`

Write the new ``language`` variant of the EN document ``id_`` (the markdown domains' variant branch).

Runs under the variant's own per-language lock, so the existence guard and the write are
atomic with respect to every other mutation of this variant.

Raises
------
SvgNotFoundError
    No EN source document with ``id_`` exists.
FileExistsError
    The variant already exists, in any shard of the language directory.


### `create_svg(content: 'str', title: 'str | None' = None, id: 'str | None' = None, language: 'str' = 'en') -> 'SvgFrontmatter | ValidateResult'`

Create and write a new ``svg`` document from SVG text.

Parameters
----------
content:
    The SVG text: the body of the new document. One specmgr block inside it is removed
    without being read.
title:
    The artifact title, inserted as the root ``title`` element when ``content`` has none;
    must be omitted when ``content`` has a root ``title``.
id:
    The shared id of the existing EN source document; required for a non-default
    ``language``, forbidden for the default language.
language:
    The language to create the document in (default ``"en"``).

Returns
-------
SvgFrontmatter | ValidateResult
    The new document's frontmatter only, or, on a content failure, the non-raising
    ``ValidateResult`` (``valid=False``, one message capped at 300 characters); nothing is
    written in that case.

Raises
------
ValueError
    A caller-usage error, before any file access (see the tool description).
SvgNotFoundError
    A non-default ``language`` was given and no EN source document with ``id`` exists.
FileExistsError
    The variant of ``id`` in this ``language`` already exists.

