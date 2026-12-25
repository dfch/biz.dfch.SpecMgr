# `biz.dfch.specmgr.general.prompts.repair`

``@mcp.prompt()``: repair (feat-150-mcp-lifecycle-commands, Phase 1).

Returns instructional text -- not itself a tool call -- that guides an LLM
through repairing a whole-body specmgr document that currently fails to
parse: discovering it (with an ``id``: ``get_<d>(id)`` -- a document that
exists but fails to parse is returned, not raised: the result carries
``error`` (the parse-failure message, byte-identical to
``list_<d>``'s failed-row ``error`` for the same file -- identical field
path and cause, including the trailing pydantic documentation line) and
``path`` (the absolute on-disk
file), for every one of the whole-body domains per DEC
9080b37c-82b3-4f63-81f1-79641d0bf14c -- time-qualified for ``feat`` only
(feat-187-list-feat-timeout, DEC 3982712a-a46b-4b2b-809f-9c6925a49b44):
``get_feat`` always fully parses and remains the unconditional,
full-fidelity authority, but ``list_feat``'s own row may transiently carry
a different (healthy-looking or dirty-stage-specific) ``error``/title/
status until its background warmup (or an on-demand ``get_feat`` read) has
fully parsed that file, or permanently under
``SPECMGR_FEAT_WARMUP_DISABLED``; every other domain's property stays
unconditional; a truly absent id still raises the
domain's not-found error. Without one: ``list_<d>()``'s failed row, whose
``title``/``status`` carry the fixed ``"<failed to parse>"`` marker and
whose ``id`` is null while ``ref``/``path``/``error`` are populated),
reading the raw file via the host's own file-read tool (no specmgr MCP tool
can return the raw content of a document that fails to parse:
``get_<d>(raw=True)`` returns the non-raising parse-failure result for such
a document instead of its raw text, and the generic ``update`` (or
``edit``) tool re-parses the existing document before it can write
anything, returning the non-raising ``ParseFailureResult`` for a broken
one instead of writing or raising -- a truly-absent id still raises the
domain's not-found error -- and nothing is ever written), fixing only
what the error addresses while preserving the frontmatter
``id``/``created``/``status``/``version`` byte-for-byte (the one exception:
an error that names the field ``version``, branched on its signature
(feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2): ``written with a newer
schema version`` -- stop and ask the user with the ``question`` tool whether a
newer SpecMgr wrote the document (newer SpecMgr: upgrade SpecMgr, touch nothing; a
hand edit: set only the ``version:`` line to the value the error names;
unsure: change nothing); ``not a version in the schema history`` -- follow
``specmgr://schema-history/<type>``: set the ``version:`` line to the expected
value the error names, or add it when it is missing -- for a missing or empty
frontmatter, a ``---`` delimited frontmatter block holding
``version: '<expected>'`` --, validate, and convert the body only if that
fails; a ``'version'`` only in pydantic's ``input_value`` echo does not count;
``version`` is the schema version of the document type, feat-307; a body
error about an unknown section may come from a newer SpecMgr: ask before
removing a section, never delete a reference section only to make
``validate`` pass) and leaving
``updated`` untouched (a repair is not an edit), looping the generic
``validate(type, content, full=True)`` tool over the full raw text until
green, writing the repaired text back to the same path via the host's own
file-write tool -- explicitly NOT via the generic ``update`` tool, which is
structurally unable to repair a document that fails to parse -- and then
confirming the repair actually succeeded by calling ``get_<d>(id)`` again
(success: the parsed document, not an ``error``-carrying result; or,
without an ``id``, ``list_<d>()`` again, checking that the row's
``"<failed to parse>"`` marker and ``error`` are gone) against the file as
it now exists on disk. On a host without file read/write tools the
instructions degrade to diagnose-only (report the error and the proposed
fix, touch nothing).

``type`` is one of the whole-body domains (imported from
``general.tools._domains.WHOLE_BODY_DOMAINS``, the single source of truth
per feat-125-domain-lists).

This prompt is cross-cutting (it takes ``type`` + an optional ``id``, not
tied to one domain), so -- like ``compact_history`` -- it lives under
``general.prompts`` rather than any single domain package. ``repair`` is a
deliberate exception to the ``<verb>_<domain>`` prompt-naming convention,
following the short, bare-word precedent of the cross-cutting,
type-dispatched tools ``validate``/``delete``/``list_references``.

The actual instructional text lives in its own packaged data file,
``general/data/general_repair_instructions.md``, read fresh on every call
via ``general.tools._packaged_data.read_packaged_text`` -- following the
same packaging convention already used for prompt instructions in the
``qa``/``req``/``tsk`` domains (Task 0.19.1, Task 0.20).
Placeholders use ``string.Template`` (``$type``/``$id``), not
``str.format``, so the packaged file is free to use plain, unescaped
``{...}`` braces of its own.

## Functions

### `repair(type: 'str', id: 'str | None' = None) -> 'str'`

Return instructional text for repairing a whole-body document that fails to parse.

Parameters
----------
type:
    The document domain to repair: one of ``req``, ``uc``, ``tsk``,
    ``qa``, ``prb``, ``gol``, ``rsk``, ``dec``, ``sop``, ``feat``,
    ``vcr``, ``sysrs``, ``txt``, ``set``, ``svg`` (matched case-insensitively);
    any other value is rejected with an actionable error.
id:
    The failing document's id, when known. When absent, the returned
    instructions direct discovery via ``list_<type>()``'s failed row
    (the ``<failed to parse>`` marker, a null ``id``, populated
    ``ref``/``path``/``error``) instead of ``get_<type>(id)``.

Returns
-------
str
    Instructional text (auto-wrapped as a single ``UserMessage`` by
    the MCP SDK), not itself a tool call.

Raises
------
ValueError
    If ``type`` is an unknown domain, or if ``id`` is a
    blank/whitespace-only string (pass a real id, or omit the
    parameter entirely).

