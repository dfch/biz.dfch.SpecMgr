# `biz.dfch.specmgr.req.prompts.update_req`

``@mcp.prompt()``: update_req (Task 3.19).

Returns instructional text -- not itself a tool call -- that guides an LLM
through revising an existing Requirement (REQ) document by id, using the
existing ``req/tools/`` surface (``get_req``, generic ``validate`` tool) plus the
generic ``update``/``set_status`` tools in ``general/tools/`` (called with
``type="req"``). There is no ``specmgr://req/{id}`` resource to point at
-- id-based reads always go through the ``get_req`` tool only
(feat-7-various-improvements Task 0.9, DEC
ddfb1109-422d-4507-8dbc-dc5e4bec9614); ``get_req``'s ``raw=True``
parameter serves the line-range flow's line numbers (with
``numbered=True`` additionally printing each line's 1-based body-line
number, ready to feed into ``update``'s ``offset``).

**Legacy ``## Level`` value recovery (feat-273-req-update-prompt-preamble,
GitHub issue #273).** A REQ whose ``## Level`` value is not one of the four
ISO/IEC/IEEE 29148 kinds fails to parse: ``get_req(id)`` returns the
non-raising ``ParseFailureResult`` for it (DEC
9080b37c-82b3-4f63-81f1-79641d0bf14c). This prompt instructs the LLM to
recognize that parse failure, choose the kind from ``specmgr://iso29148``,
read the raw file with the host's own file-read tool at the ``path`` the
parse-failure result carries (no specmgr read returns the body of a
document that fails to parse), replace the ``## Level`` value with the
frontmatter left byte-unchanged, dry-run the full raw text with the generic
``validate`` tool (``full=True``), fixing the reported errors, and stop --
write nothing, report the last error with its proposed fix, and hand the
document to the ``repair`` prompt -- when ``validate`` reports a frontmatter
defect other than one that names the field ``version`` or when three
``validate`` calls have returned ``valid: false``
(feat-306-update-recovery-exit, GitHub issue #306); once it is valid, write
the file back with the host's own file-write tool (the generic
``update``/``edit`` tools cannot repair a document that fails to parse), confirm with
``get_req(id)``, and only then proceed with the originally requested
change. The instructions' preamble names this recovery block as the one
exception to both of its clauses: no raw markdown beyond the body content
passed to ``update``, and every change through the specmgr MCP tools.

There are no fine-grained frontmatter/section mutation tools for
this domain: REQ's lifecycle surface (Task 3.9's design) is
deliberately small -- a whole-body or line-range replace (the generic
``update`` tool with ``type="req"``) plus a single, dedicated
status-change path (the generic ``set_status`` tool with ``type="req"``)
-- so the tool-mapping section below is correspondingly shorter.

The actual instructional text lives in its own packaged data file,
``req/data/req_update_instructions.md``, read fresh on every call via
``general.tools._packaged_data.read_packaged_text``, rather than as an
inline Python string constant. Placeholders use ``string.Template``
(``$id``/``$instructions``), not ``str.format``, precisely so the
instructions file itself is free to use plain, unescaped ``{...}`` braces
for markdown headings it narrates to the LLM without those colliding with
this module's own substitution.

## Functions

### `update_req(id: 'str', instructions: 'str | None' = None) -> 'str'`

Return instructional text for revising the requirement identified by ``id``.

Parameters
----------
id:
    The existing document's specmgr-assigned identifier.
instructions:
    Free-text description of the requested change. When absent, the
    returned instructions tell the LLM to ask the user first rather
    than guessing.

Returns
-------
str
    Instructional text (auto-wrapped as a single ``UserMessage`` by
    the MCP SDK), not itself a tool call.

