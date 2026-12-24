# `biz.dfch.specmgr.general.resources.schema_history`

Resource template: specmgr://schema-history/{type} (feat-326-related-artifacts, Phase 110, REQ-015).

Serves the packaged schema history of one doc type, ``<domain>/data/<d>_schema_history.md``, verbatim as
raw markdown (``text/markdown``; the ``specmgr://reference-graph``/``specmgr://uc/plantuml`` passthrough
style): one ``## <version>`` entry per schema version, newest first, each with ``### What Changed``,
``### Sections Introduced``, ``### Existing Documents`` and ``### Conversion``. Every version error of the
frontmatter names this URI, so an agent reaches the history from the error; there is deliberately no tool
for it (owner decision 2026-12-23, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, which records why the resource
is enough although DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3 moved the schemas to tools).

The data stays domain-first; this one generic template in ``general/resources/`` serves every type (the
``specmgr://i18n/headings/{language}`` precedent), so an error message can name one URI shape for all of
them. The file is resolved through each type's frontmatter class (its ``SCHEMA_HISTORY_FILE``), never
through a table of file names: :data:`_FRONTMATTER_BY_TYPE` maps each type of the shared domain registry
(``general/tools/_domains.py``) to its current ``<Type>Frontmatter`` class, with an import-time
full-coverage check (the ``general/tools/_status_fsm.py`` precedent). Before the text is returned the
history is loaded through :meth:`~biz.dfch.specmgr.models.md.MarkdownFrontmatter.accepted_versions`, so a
broken file or a version constant that is not the newest entry of its major fails here too, never silently.

An unknown ``type`` is an actionable ``ValueError`` before any file access (the i18n headings template
precedent); the MCP SDK hands the client only its generic "Error creating resource from template" text
with the URI.

## Functions

### `frontmatter_class(doc_type: 'str') -> 'type[MarkdownFrontmatter]'`

Return the current frontmatter class of ``doc_type``, or raise ``ValueError`` for an unknown type.

Parameters
----------
doc_type:
    A doc type of the shared domain registry (``"req"``, ``"feat"``, ...).

Returns
-------
type[MarkdownFrontmatter]
    The type's ``<Type>Frontmatter`` class.

Raises
------
ValueError
    ``doc_type`` is not a registry type (checked before any file access).


### `schema_history(type: 'str') -> 'str'`

Return the packaged schema history of ``type``, verbatim.

Parameters
----------
type:
    The doc type: one of the 15 types of the shared domain registry.

Returns
-------
str
    The raw markdown of ``<domain>/data/<d>_schema_history.md``, exactly as packaged.

Raises
------
ValueError
    ``type`` is not a registry type (before any file access), or the packaged history is missing or breaks
    the format (the loader's error).
RuntimeError
    The type's ``SCHEMA_VERSION`` is not the newest history entry of its major.

