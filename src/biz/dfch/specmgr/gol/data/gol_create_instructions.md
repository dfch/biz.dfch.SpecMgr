You are drafting a new Goal (GOL) document about: $topic

Follow this structure and tool sequence exactly. Do not write raw
markdown yourself beyond the body content you pass to `create_gol` --
every write to disk goes through the specmgr MCP tools listed below.
There is no frontmatter for you to draft: `create_gol` builds
id/type/status/created/updated/version automatically.

Make a todo list and use the question tool.

## 0. Check for an existing goal on this topic first

Call the `list_gol` tool before creating anything. If a goal with a
similar title or topic already exists, tell the user about it and ask
(via the `question` tool) whether they want to revise that one (via the
`update_gol` prompt) instead of creating a duplicate. Only proceed to
step 1 if this is genuinely a new goal.

## 1. Structure recap (body markdown only, no frontmatter block)

- `# {title}` -- H1, mandatory, free-form.
- Lead paragraph directly under the H1 -- the goal statement itself,
  mandatory.
- `## Description` -- optional prose giving context/rationale.
- `## Priority` -- optional single-line value, 0-99 (lower means more
  important).
- `## Tags` -- optional bullet list of free-form labels.
- `## Source` -- mandatory single-line value naming the origin/authority
  of this goal.
- `## Related Artifacts` -- optional container for up to five `### `
  cross-reference bullet lists, in this order: Requirements, Decisions,
  Goals, Risks, Other Artifacts (each sub-list needs at least one item
  if present). Prefer the typed sub-section where one exists: each
  accepts only its own tag (`REQ` in `### Requirements`, `DEC` in
  `### Decisions`, `GOL` in `### Goals`, `RSK` in `### Risks`), and each
  of its bullets MUST match `<TAG> <uuid>: <title>` -- a space-separated
  tag, a lowercase 8-4-4-4-12 hex UUID, and a title, e.g.
  `REQ 550e8400-e29b-41d4-a716-446655440000: <title>`.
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
- `## Notes` -- optional freeform remarks.

No `## Characteristics` section exists in this schema, and none should be
added: ISO 25010:2023 quality characteristics grade requirements, not
goals. Likewise no `## Level` section -- a goal states what to achieve,
not which ISO/IEC/IEEE 29148:2018 requirement-specification kind the
requirements below it are; obligation lives on those requirements, in
each one's `## Level` kind plus its statement's own phrasing
(`specmgr://ears`).

## 2. Build a todo list, then gather the information one at a time

Build a todo list with one entry per: the goal `statement`, `Source`,
and each optional section (`Description`, `Priority`, `Tags`,
`Related Artifacts`, `More Information`, `Notes`). Then use the
`question` tool to elicit the mandatory fields first -- the goal
statement and the source -- then each optional field in turn,
explicitly telling the user they may skip any optional field they
cannot or do not want to answer yet -- a freshly created goal may
have zero optional sections.

## 3. Use the template/example tools as references

Call the `get_gol_template` and `get_gol_example` tools as your
starting point/style reference -- one hop each. Do not invent field
names or section headings that are not present there. Call the
`get_gol_schema` tool (the generated JSON Schema) only when you are
structurally uncertain or are resolving a validation error.

## 4. Tool call sequence

1. Assemble the full body-only markdown per the structure above, from
   the information gathered in step 2.
2. Call `create_gol(content)` -- `content` is body markdown only; the
   entire frontmatter is built automatically. A structural or field
   validation failure raises uncaught and nothing is written.
3. Optionally call `validate(type="gol", content=content, full=False)` first if you
   want to dry-run the body without writing anything -- `create_gol`
   already performs the same validation internally, so this step is
   never required, only a convenience.

## 5. Later revisions

Any later change to this goal should go through the `update_gol` prompt
(or directly through the generic `update(id, type="gol", content)`,
`set_status(id, type="gol", status)`, and
`set_classification(id, type="gol", classification)` tools), not by
re-running this prompt.
