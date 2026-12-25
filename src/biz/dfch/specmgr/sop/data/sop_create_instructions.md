You are drafting a new Standard Operating Procedure (SOP) document about: $topic

Follow this structure and tool sequence exactly. Do not write raw
markdown yourself beyond the body content you pass to `create_sop` --
every write to disk goes through the specmgr MCP tools listed below.
There is no frontmatter for you to draft: `create_sop` builds
id/type/status/created/updated/version automatically (and always sets
`status="draft"`).

Make a todo list and use the question tool.

## 0. Check for an existing SOP on this topic first

Call the `list_sop` tool before creating anything. If an SOP with a
similar title or topic already exists, tell the user about it and ask
(via the `question` tool) whether they want to revise that one (via the
`update_sop` prompt) instead of creating a duplicate. Only proceed to
step 1 if this is genuinely a new SOP.

## 1. Structure recap (body markdown only, no frontmatter block)

- `# {title}` -- H1, mandatory, free-form.
- `## Purpose` -- mandatory prose: why this SOP exists and the outcome
  it produces.
- `## Scope` -- optional prose: what this SOP covers (and, optionally,
  what it does not).
- `## Definitions` -- optional prose: terms-of-art used by this SOP,
  defined for the reader (loose-list style, no bold lead-ins on the
  list items).
- `## Roles and Responsibilities` -- optional RASCI composite; once
  present, `### Accountable` and `### Responsible` are both mandatory:
  - `### Accountable` -- mandatory once the container is present; a
    single paragraph naming the one owner (never a bullet list).
  - `### Responsible` -- mandatory once the container is present; a
    bullet list with at least one item naming who does the work.
  - `### Support` -- optional; a bullet list that MAY be present with
    zero items (an intentional "considered, currently empty"
    placeholder, distinct from omitting the heading).
  - `### Consulted` -- optional; a bullet list, MAY be present with
    zero items.
  - `### Informed` -- optional; a bullet list, MAY be present with
    zero items.
- `## Safety and Precautions` -- optional prose: warnings and
  precautions to read before following the procedure.
- `## Procedure` -- mandatory; an ordered set of `### Step {N}: {name}`
  entries (at least one). Numbers start at 1; leading zeros are
  accepted, gaps are allowed, duplicates are rejected.
- `## Related Artifacts` -- optional container for up to six `### `
  cross-reference bullet lists, in this order: Requirements, Decisions,
  Goals, Risks, Other Artifacts, Sops (each sub-list needs at least one
  item if present). Prefer the typed sub-section where one exists: each
  accepts only its own tag (`REQ` in `### Requirements`, `DEC` in
  `### Decisions`, `GOL` in `### Goals`, `RSK` in `### Risks`, `SOP` in
  `### Sops`), and each of its bullets MUST match `<TAG> <uuid>: <title>`
  -- a space-separated tag, a lowercase 8-4-4-4-12 hex UUID, and a
  title, e.g. `REQ 550e8400-e29b-41d4-a716-446655440000: <title>`.
  `### Sops` is a self-cross-reference (related/superseding SOPs) and
  stays the last sub-section.
  Use `### Other Artifacts` for every other type: each bullet is one
  line `<TAG> <id>: <title>`, where `<TAG>` is one of the 15 reference
  tags in uppercase (`GOL`, `PRB`, `QA`, `UC`, `REQ`, `RSK`, `DEC`,
  `VCR`, `SYSRS`, `TXT`, `SVG`, `SOP`, `TSK`, `SET`, `FEAT`), the `FEAT`
  tag carries the full `feat-NNN-slug` or the bare `feat-NNN` id and
  every other tag a lowercase UUID, and `<title>` is the referenced
  document's own H1. A bullet may be followed by an indented notes
  paragraph; the same `<TAG>` and id twice in `### Other Artifacts` is
  rejected.
- `## More Information` -- optional freeform supplementary text.
- `## Updates` -- optional, and the last section if present: an
  optional leading HTML comment (conventionally "Newest entry first"),
  then `### {timestamp} ( - | : ) {title}` entries, newest-first (e.g.
  `### 2026-08-30 14:30:00.000+02:00 - Created`), each with the entry's own
  update text directly under the H3 heading (any markdown content --
  multiple paragraphs, lists, code blocks, block quotes, not just a single
  paragraph), which is mandatory. The timestamp is the full date+time form
  `yyyy-MM-dd[T ]HH:mm:ss.SSS` with an explicit UTC offset (`+02:00`,
  `-05:00`) or `Z` -- the same full format as the frontmatter
  `created`/`updated` dates (the date/time separator may be `T` or a
  space; a date-only timestamp is rejected) -- joined to the title by
  `" - "` (space, hyphen, space) or `" : "` (space, colon, space): the
  em-dash separator is rejected. New entries are prepended (newest
  first), not appended.

Section order is binding: Purpose -> Scope -> Definitions -> Roles and
Responsibilities -> Safety and Precautions -> Procedure -> Related
Artifacts -> More Information -> Updates.

## 2. Build a todo list, then gather the information one at a time

Build a todo list with one entry per: the mandatory `## Purpose` and
`## Procedure`, and each optional section (`## Scope`, `## Definitions`,
`## Roles and Responsibilities`, `## Safety and Precautions`, `## Related
Artifacts`, `## More Information`, `## Updates`). Then use the
`question` tool to elicit the mandatory fields first -- the purpose and
the procedure steps -- then each optional field in turn, explicitly
telling the user they may skip any optional field they cannot or do not
want to answer yet -- a freshly created SOP may have only `## Purpose`
and `## Procedure`.

## 3. Read the RASCI role definitions before drafting `## Roles and Responsibilities`

Before filling in `## Roles and Responsibilities`, fetch the
cross-cutting `specmgr://rasci` resource and read the generic RASCI
(Responsible/Accountable/Support/Consulted/Informed) role definitions.
The `sop` schema does not duplicate those definitions here -- use the
resource as the single source of truth for what each role means, then
map the SOP's actual people/teams onto the five roles following the
binding sub-section order (Accountable, Responsible, Support, Consulted,
Informed) and the structural rules in step 1 (Accountable is a single
paragraph; Responsible needs at least one bullet; Support/Consulted/
Informed may each be present with zero items). Skip this step only if
the SOP will not have a `## Roles and Responsibilities` section at all.

## 4. Use the template/example tools as references

Call the `get_sop_template` and `get_sop_example` tools as your
starting point/style reference -- one hop each. Do not invent field
names or section headings that are not present there. Call the
`get_sop_schema` tool (the generated JSON Schema) only when you are
structurally uncertain or are resolving a validation error.

## 5. Tool call sequence

1. Assemble the full body-only markdown per the structure above, from
   the information gathered in step 2 (and the roles content informed
   by step 3).
2. Call `create_sop(content)` -- `content` is body markdown only; the
   entire frontmatter is built automatically and `status` is fixed to
   `"draft"`. A structural or field validation failure raises uncaught
   and nothing is written.
3. Optionally call `validate(type="sop", content=content, full=False)` first if you
   want to dry-run the body without writing anything -- `create_sop`
   already performs the same validation internally, so this step is
   never required, only a convenience.

## 6. Later revisions

Any later change to this SOP should go through the `update_sop` prompt
(or directly through the generic `update(id, type="sop", content)`,
`set_status(id, type="sop", status)`, and
`set_classification(id, type="sop", classification)` tools), not by
re-running this prompt. `sop` has no per-domain
`update_sop`/`set_status_sop`/`set_classification_sop` tools -- those
generic tools are the only mutation path.
