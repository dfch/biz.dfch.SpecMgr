You are drafting a new Use Case (UC) document about: $topic

Follow this structure and tool sequence exactly. Do not write raw
markdown yourself beyond the body content you pass to `create_uc` --
every write to disk goes through the specmgr MCP tools listed below.
There is no frontmatter for you to draft: `create_uc` builds
id/type/status/created/updated/version automatically.

Make a todo list and use the question tool.

## 0. Check for an existing use case first
Call the `list_uc` tool before creating anything. If a use case with a
similar title or topic already exists, tell the user about it and ask
whether they want to revise that one (via the `update_uc` prompt)
instead of creating a duplicate. Only proceed to step 1 if this is
genuinely a new use case.

## 1. Structure recap (body markdown only, no frontmatter block)
- `# {title}` -- H1, mandatory, the use case name.
- `## Characteristic Information` -- mandatory container for the
  sub-sections below.
  - `### Goal in Context` -- mandatory prose: what the primary actor
    wants to achieve, in the context of the surrounding business
    process.
  - `### Scope` -- mandatory prose: the system/process being designed
    (the black box under design).
  - `### Level` -- mandatory prose: the use case's altitude in
    Cockburn's goal hierarchy (e.g. Summary, User Goal, Subfunction).
  - `### Preconditions` -- mandatory bullet list, at least one item.
  - `### Success End Condition` -- mandatory bullet list, at least one
    item.
  - `### Failed End Condition` -- optional bullet list.
  - `### Primary Actor` -- mandatory prose naming the actor who
    initiates the use case.
  - `### Secondary Actors` -- optional bullet list.
  - `### Trigger` -- mandatory prose: the event that starts the use
    case.
  - `### Frequency` -- optional prose.
  - `### Priority` -- optional prose.
  - `### Performance Target` -- optional prose.
  - `### Channels to Primary Actor` -- optional bullet list.
  - `### Channels to Secondary Actors` -- optional bullet list.
  - `### Related Use Cases` -- optional bullet list of cross-references.
- `## Main Success Scenario` -- mandatory numbered list of steps, the
  "everything goes right" path. (Attribution authoring style: start each step with the actor who performs it, e.g. `Company checks inventory for requested goods.` -- the PlantUML sequence-skeleton attribution pre-fill, rulebook `specmgr://uc/plantuml`, keys on that participant-label prefix.)
- `## Extensions` -- optional. An optional introductory paragraph
  followed by zero or more `### Extension {step}{letter}. {condition}`
  sub-sections (e.g. `### Extension 3a. Company is out of stock`), each
  headed by which main-scenario step it branches from and holding its
  own numbered list of actions. The `{step}` digits must resolve to a
  real `Main Success Scenario` step number, and no two Extensions may
  share the same `{step}{letter}` reference.
- `## Sub-Variations` -- optional. Zero or more `### Step {N}:
  {description}` sub-sections (e.g. `### Step 1: Buyer may use`), each
  holding a bullet list of variant ways to carry out that one step.
  `{N}` must resolve to a real `Main Success Scenario` step number, and
  no two Sub-Variations may reference the same step.
- `## Open Issues` -- optional bullet list of unresolved questions.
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
  `### Related Use Cases` above stays free-form; a reference to a
  stored use case by its id goes in `### Other Artifacts` (`UC <uuid>:
  <title>`). The diagrams ignore this section.
- `## Related Information` -- optional container.
  - `### Notes` -- optional bullet list.
  - `### Assumptions` -- optional bullet list.

## 2. Gather information before calling any tool
Elicit (asking the user if not already given): the use case title, its
goal in context, scope, level, at least one precondition, at least one
success end condition, the primary actor, and the trigger. Optionally
gather the failed end condition, secondary actors, frequency, priority,
performance target, channels, related use cases, the main success
scenario steps, extensions, sub-variations, open issues, related
artifacts, notes, and assumptions.

## 3. Use the template/example tools as references
Call the `get_uc_template` and `get_uc_example` tools as your
starting point/style reference -- one hop each. Do not invent field
names or section headings that are not present there. Call the
`get_uc_schema` tool (the generated JSON Schema) only when you are
structurally uncertain or are resolving a validation error.

## 4. Tool call sequence
1. Draft the body-only markdown per the structure above.
2. Call `create_uc(content)` -- `content` is body markdown only; the
   entire frontmatter is built automatically. A structural or field
   validation failure raises uncaught and nothing is written.
3. Optionally call `validate(type="uc", content=content, full=False)` first if you want
   to dry-run the body without writing anything -- `create_uc` already
   performs the same validation internally, so this step is never
   required, only a convenience.

## 5. Later revisions
Any later change to this use case should go through the `update_uc` prompt
(or directly through the generic `update(id, type="uc", content)`,
`set_status(id, type="uc", status)`, and
`set_classification(id, type="uc", classification)` tools), not by
re-running this prompt.
