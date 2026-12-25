# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# pylint: disable=redefined-builtin  # id/type intentionally shadow the builtins: public tool API, issue #41

"""``@mcp.prompt()``: update_prb (Task 3.15, feat-132-prb-update Phase 2).

Returns instructional text -- not itself a tool call -- that guides an LLM
through revising an existing Problem Statement (PRB) document by id, using
the existing ``prb/tools/`` surface (``get_prb``, generic ``validate`` tool) plus
the generic ``update``/``set_status`` tools in ``general/tools/`` (called
with ``type="prb"``; ``get_prb``'s ``raw=True`` parameter serves the
line-range flow's line numbers -- with ``numbered=True`` additionally
printing each line's 1-based body-line number, ready to feed into ``update``'s
``offset``). There is no ``specmgr://prb/{id}`` resource to point at --
id-based reads always go through the ``get_prb`` tool only.

There are no fine-grained frontmatter/section mutation tools for
this domain: PRB's lifecycle surface is deliberately small
-- a whole-body or line-range replace (the generic ``update`` tool with
``type="prb"``) plus a single, dedicated status-change path (the generic
``set_status`` tool with ``type="prb"``) -- mirroring
``tsk.prompts.update_task``/``qa.prompts.update_qa``.

**Old-shape recovery (feat-132-prb-update, REQ-008).** The
``problem_statement`` lead paragraph is a mandatory field, so a PRB drafted
before it became mandatory fails to parse: ``get_prb(id)`` returns the
non-raising ``ParseFailureResult`` for it (DEC
9080b37c-82b3-4f63-81f1-79641d0bf14c). This prompt instructs the LLM to
recognize that specific parse failure, read the raw file with the host's
own file-read tool at the ``path`` the parse-failure result carries (no
specmgr read returns the body of a document that fails to parse),
elicit/confirm or derive the lead sentence's 4 blanks from the document's
own What/Who/Why answers and any existing non-template first paragraph
(mirroring ``create_prb``'s own derive-then-confirm flow), and insert the
composed sentence directly under the H1 when the lead paragraph is missing
or replace the non-template first paragraph with it. The frontmatter stays
byte-unchanged except the ``version:`` line, which is set to the expected
value or added when an error carries ``not a version in the schema
history`` (feat-307-per-type-schema-version, feat-326; the
``specmgr://schema-history/prb`` resource holds the conversion steps). An
error that carries ``written with a newer schema version`` stops at once, on
entry or in the loop (that ``validate`` call does not count toward the limit
below): the LLM asks the user with the ``question`` tool whether a newer
SpecMgr wrote the document (newer SpecMgr: upgrade SpecMgr, write nothing; a hand
edit: set only the ``version:`` line; unsure: write nothing). A body error
about an unknown section may come from a newer SpecMgr: the LLM asks before
it removes a section and never deletes a reference section only to make
``validate`` pass. The LLM dry-runs the full raw text with
the generic ``validate`` tool (``full=True``), fixing a ``version`` error
or a body error. For a missing or empty frontmatter it adds a block that
holds the ``version:`` line, or puts that line into an empty block. It
stops at once, before any edit, when the ``get_prb(id)`` error that enters
the block also names a frontmatter field other than ``version``, or when
an error ends with ``Found no frontmatter`` but the raw text holds a
damaged frontmatter block (no closing or no opening ``---`` line, or a
block that is not a YAML mapping). In the loop it stops when ``validate``
reports an error that names a frontmatter field other than ``version``
(with or without ``version``), a YAML error or a body error whose fix
would delete or move lines above the H1, when the ``validate`` call itself
fails with "no frontmatter block was found" (an edit left no usable
frontmatter block: a ``---`` line removed or broken, or a block that is
not a YAML mapping), or when three ``validate`` calls in total have
returned ``valid: false`` in one pass (one entry into the block
from step 1). On a stop it writes nothing, reports the last error with its
proposed fix, hands the document to the ``repair`` prompt, and then starts
again with step 1 (feat-306-update-recovery-exit, GitHub issue #306). Once
the text is valid, it writes the file back with the host's own file-write tool
(the generic ``update``/``edit`` tools cannot repair a document that
fails to parse), confirms with ``get_prb(id)``, and only then
proceeds with whatever change was originally requested.

This prompt only ever *narrates* a 9-step revision flow (reading current
state via `get_prb` -- with a nested recovery sub-flow for an old-shape
document that fails to parse, repairing it with the host's own file
tools -- showing which of the 7 questions are already answered,
eliciting revisions via the `question` tool, re-synthesizing `Summary` and
`Gap`, optionally revising `Impact`/`Future State`/`References`/`Related Artifacts`/
`More Information`, then calling the generic `update` tool with
`type="prb"`, with the generic `set_status` tool with `type="prb"`
mentioned as a separate, optional follow-up) -- it never calls
``get_prb``/``question``/``update``/``set_status`` itself, exactly like
every other prompt in this codebase.

The actual instructional text lives in its own packaged data file,
``prb/data/prb_update_instructions.md``, read fresh on every call via
``general.tools._packaged_data.read_packaged_text``, rather than as an
inline Python string constant. Placeholders use ``string.Template``
(``$id``/``$instructions``), not ``str.format``, precisely so the
instructions file itself is free to use plain, unescaped ``{...}`` braces
for the PRB markdown it narrates to the LLM without those colliding with
this module's own substitution.
"""

from __future__ import annotations

from string import Template

from ...general.tools._packaged_data import read_packaged_text
from ...server import mcp


@mcp.prompt(
    name="update_prb",
    title="Update a problem statement",
    description=(
        "Guides the LLM through revising an existing problem statement by "
        "id: reading current state (if needed, repairing an old-shape "
        "document missing the mandatory lead sentence or a wrong or missing "
        "frontmatter `version` (asking the user first when the error says "
        "`written with a newer schema version`) with the host's own "
        "file-read/file-write tools), showing which of the 7 5W2H questions "
        "are answered, eliciting revisions, re-synthesizing Summary/Gap, "
        "applying the change with the right tool, and validating. The "
        "structure reference is the `get_prb_schema` tool (the generated "
        "JSON Schema); the `get_prb_template`/`get_prb_example` tools "
        "return the authoring template and a complete sample."
    ),
)
def update_prb(id: str, instructions: str | None = None) -> str:
    """Return instructional text for revising the problem statement identified by ``id``.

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
        the MCP SDK), not itself a tool call. This function never calls
        ``get_prb``, ``question``, ``update``, or ``set_status`` itself
        -- it only narrates that sequence for the LLM to carry out.
    """
    template = Template(read_packaged_text("prb", "update_instructions", "md"))
    return template.substitute(
        id=id,
        instructions=instructions or "(not given -- ask the user before making any change)",
    )
