You are drafting a new Verification Case Record (VCR) document about: $topic

Follow this structure and tool sequence exactly. Do not write raw
markdown yourself beyond the body content you pass to `create_vcr` --
every write to disk goes through the specmgr MCP tools listed below.
There is no frontmatter for you to draft: `create_vcr` builds
id/type/status/created/updated/version automatically.

Make a todo list and use the question tool.

## 0. Check for an existing verification case record on this topic first

Call the `list_vcr` tool before creating anything. If a verification
case record for the same REQ/UC (or a similar title/topic) already
exists, tell the user about it and ask (via the `question` tool)
whether they want to revise that one (via the `update_vcr` prompt)
instead of creating a duplicate. Only proceed to step 1 if this is
genuinely a new verification case record.

## 1. Structure recap (body markdown only, no frontmatter block)

- `# {title}` -- H1, mandatory, free-form.
- `## Verifies` -- mandatory: an optional leading HTML comment giving
  context, then a single-line value in the exact form
  `REQ|UC <uuid>: <title>` (a standard 8-4-4-4-12 hex UUID; `REQ` or
  `UC` is a literal type tag naming which domain the id belongs to),
  followed by a mandatory one-paragraph `notes` paraphrase of why this
  REQ/UC is verified here.
- `## Coverage` -- mandatory: a single-line closed-vocabulary value,
  exactly one of `full`, `partial`, or `none`. No other content is
  allowed in this section.
- `## Acceptance Criteria` -- mandatory, at least one
  `### AC-NNN (Method): <criterion text>` entry (a 3-digit
  zero-padded number starting at `001`; gaps are allowed, e.g. AC-001
  then AC-003, but no two entries may share the same number). `Method`
  is one of the closed DTAIS set, spelled exactly as shown and
  case-sensitive: `Demonstration`, `Test`, `Analysis`, `Inspection`,
  `Special` -- see `specmgr://dtais` for what each word means and when
  to use it. Each entry may optionally carry a free-form descriptive
  paragraph directly under the heading, and/or a `#### Test Steps`
  numbered procedure list -- both are independently optional (an entry
  may have neither, either, or both).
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
  The REQ or UC this record verifies stays in `## Verifies`.
- `## More Information` -- optional freeform supplementary text.
- `## Updates` -- optional, and the last section if present: an
  optional leading HTML comment (conventionally "Newest entry first"),
  then timestamp-led `### {timestamp} ( - | : ) {title}` entries,
  newest-first, where `{timestamp}` is the full date+time form
   `yyyy-MM-dd[T ]HH:mm:ss.SSS` + `Z` or `±HH:mm` (e.g.
   `### 2026-08-31 07:40:12.500+02:00 - Created`), each with the entry's own
   update text directly under the H3 heading (any markdown content --
   multiple paragraphs, lists, code blocks, block quotes, not just a single
   paragraph), which is mandatory.
  The date/time separator may be `T` or a space; a date-only timestamp
  is rejected. New entries are prepended (newest first), not appended.

Section order is binding: Verifies -> Coverage -> Acceptance Criteria
-> Related Artifacts -> More Information -> Updates.

## 2. Build a todo list, then gather the information one at a time

Build a todo list with one entry per: the mandatory `## Verifies`,
`## Coverage`, and `## Acceptance Criteria`, and each optional section
(`## Related Artifacts`, `## More Information`, `## Updates`). Then use
the `question` tool to elicit the mandatory fields first -- the REQ/UC
reference and paraphrase, the coverage assessment, and at least one
acceptance criterion with its DTAIS method -- then each optional section
in turn, explicitly telling the user they may skip any optional section
they cannot or do not want to answer yet -- a freshly created
verification case record may have zero optional sections.

## 3. Use the template/example tools as references

Call the `get_vcr_template` and `get_vcr_example` tools as your
starting point/style reference -- one hop each. Do not invent field
names, section headings, or method words that are not present there.
Call the `get_vcr_schema` tool (the generated JSON Schema) only when you
are structurally uncertain or are resolving a validation error. Fetch
`specmgr://dtais` if you or the user are unsure which DTAIS method
word applies to a given criterion.

## 4. Tool call sequence

1. Assemble the full body-only markdown per the structure above, from
   the information gathered in step 2.
2. Call `create_vcr(content)` -- `content` is body markdown only; the
   entire frontmatter is built automatically. A structural or field
   validation failure raises uncaught and nothing is written.
3. Optionally call `validate(type="vcr", content=content, full=False)` first if you
   want to dry-run the body without writing anything -- `create_vcr`
   already performs the same validation internally, so this step is
   never required, only a convenience.

## 5. Later revisions

Any later change to this verification case record should go through
the `update_vcr` prompt (or directly through the generic
`update(id, type="vcr", content)`, `set_status(id, type="vcr", status)`,
and `set_classification(id, type="vcr", classification)` tools), not by
re-running this prompt.
