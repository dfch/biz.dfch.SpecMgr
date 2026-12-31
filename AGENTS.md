# AGENTS.md

Quick reference for OpenCode agents working on **biz.dfch.SpecMgr** — an artifact manager for system specifications.

## Status: domain packages implemented (the per-domain bullets below are the live enumeration)

Each package below follows the domain-first layout from DEC
ece4554b-725c-4f76-bc04-5d2b760363d2 ("Organize the codebase by
document-type domain: domain-first hierarchy for tools/prompts/resources,
shared versioned models") — one bullet per implemented package, document
type or cross-cutting:

- **`req/`** (Requirements) — `req/tools/` (`create_req`, `parse_req`,
  `list_req`, `get_req_schema`); whole-body and line-range
  updates go through the generic `update` tool in `general/tools/`
  (`type="req"`), status changes through the generic `set_status` tool
  (`type="req"`), classification changes through the generic
  `set_classification` tool (`type="req"`), deletions through the generic
  `delete` tool (`type="req"`), disk-free/id-free dry-run content
  validation through the generic `validate` tool (`type="req"`) — the
  former `validate_req` tool was removed in favor of it
  (feat-81-83-validation); `req/resources/` (`specmgr://req/example`,
  `specmgr://req/template`; the former `specmgr://req/schema` resource is the
   `get_req_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no `specmgr://req/{id}`
   — id-based reads are `get_req`-only, DEC
   ddfb1109-422d-4507-8dbc-dc5e4bec9614; no `specmgr://req/list` —
   listing is the `list_req` tool, DEC
   ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now also
  carries `error_count` and reports a failed-to-parse document inline
  (marker `title`/`status`, `error`, plus a resolved `path`) rather than silently dropping it,
  feat-81-83-validation Phase 3); `req/prompts/`
  (`create_req`/`update_req`). REQ's `## Level` is a mandatory
  single-line closed-value field carrying the ISO/IEC/IEEE 29148:2018
  requirement-specification kind (exactly one of `BRS`/`StRS`/`SyRS`/
  `SRS`, the standard's §3.2 abbreviations; the cross-cutting
  `specmgr://iso29148` resource documents the four kinds, and obligation
  is carried by the requirement statement's phrasing — EARS,
  `specmgr://ears`) (feat-173-req-iso29148-level-set, GitHub issue #173).
  REQ's optional `## Related Artifacts` holds the optional typed
  sub-sections `### Requirements`/`### Decisions`/`### Goals`/`### Risks`
  (each accepts only its own tag) and, last, the optional catch-all
  `### Other Artifacts` (a `<TAG> <id>: <title>` bullet list accepting any
  tag of the shared reference-tag vocabulary, `FEAT` with the full
  `feat-NNN-slug` or the bare `feat-NNN` id, a duplicate `(tag, id)` within
  the list rejected) — the concrete classes subclass the shared
  `RelatedArtifactsBase`/`OtherArtifactsBase` of
  `models/md/common_sections.py`, and `gol`/`dec`/`sop`/`rsk`/`prb`/`uc`/`vcr`
  carry the same section (feat-326-related-artifacts, GitHub issue #326).
  Its schema lives at `req/models/v1/`, inside
  the domain package itself, not under top-level `models/`.
- **`uc/`** (Use Cases) — same tools/resources/prompts shape as `req/` but
  for use cases (`create_uc`, `parse_uc`,
  `list_uc`, `get_uc`, `get_uc_example`, `get_uc_template`, `get_uc_schema`), plus the
  read-only diagram surface (feat-185-uc-diagrams Phase 120, thin over the
  Phase 110 `uc/models/v2/renderer.py` + the import-free `plantuml/`
  package): `get_uc_diagram` (per-UC usecase diagram by id) and
  `get_uc_sequence_skeleton` (the deterministic sequence skeleton by id;
  UNATTRIBUTED markers where the §2.9.3 attribution cannot pre-fill) —
  both `_path_safety`-guarded and cache-aware, an existing-but-broken UC
  returning the non-raising `ParseFailureResult` per the feat-150
  precedent; `get_use_case_package_diagram` (multi-UC package diagram;
  `ids=None` = every UC in `list_uc` order, delegated to the `list_uc`
  tool; an id missing on disk or existing-but-broken becomes a skipped
  slot whose references take the deterministic unresolvable-note path —
  the render never fails on an id; a wrong-format id is a `ValueError`
  before any file access); `validate_plantuml` (the strict validation
  chain over diagram text — structure pre-flight always, then the single
  first-set-wins source or the all-unset structure-only floor — non-raising
  `PlantumlValidationResult`); `get_uc_plantuml_template`/
  `get_uc_plantuml_example` (the packaged PlantUML-source template/example,
  verbatim); and `plantuml_encode` (the classic `SoWkI…`-form URL text
  encoding — the `{enc}` payload of `GET {base}/svg/{enc}`; the tool takes
  no base URL, so it returns the encoding itself; fully offline); whole-body and
  line-range updates go through the generic
  `update` tool in `general/tools/` (`type="uc"`), status changes through
  the generic `set_status` tool (`type="uc"`), classification changes
  through the generic `set_classification` tool (`type="uc"`), deletions
  through the generic `delete` tool (`type="uc"`), disk-free/id-free
  dry-run content validation through the generic `validate` tool
  (`type="uc"`) — the former `validate_uc` tool was removed in favor of it
  (feat-81-83-validation), and the `get_uc` tool takes
  `raw: bool = False` — `raw=True` returns the frontmatter-stripped body
   text as-is (the text `update`'s `offset`/`limit` index into), with
   optional read-style `offset`/`limit` windowing of that raw read
   (raw-only; out-of-range values clamp, never error); no
  `specmgr://uc/{id}` resource for the same reason as
  REQ, and no `specmgr://uc/list` resource either — listing is the
  `list_uc` tool (DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, whose
  `PagedResult` now also carries `error_count` and reports a
  failed-to-parse document inline (with a resolved `path`) rather than
   silently dropping it,
   feat-81-83-validation Phase 3); the former
    `specmgr://uc/schema` resource is the `get_uc_schema` tool (DEC
    112b6498-078b-4a59-88b8-8ffb7a5041b3), plus the static
   domain-knowledge resource `specmgr://uc/plantuml` — the frozen
   UC → PlantUML mapping and validation rulebook (raw markdown,
   `text/markdown`; feat-185-uc-diagrams Phase 100 — the normative spec
   for everything diagram-related in this domain) — and the packaged
   PlantUML-source pair `specmgr://uc/plantuml-template` /
   `specmgr://uc/plantuml-example` (the sequence-skeleton template and
   the complete, fully attributed "Buy Goods" sequence example; raw
   PlantUML source, `text/plain` — not markdown, not specmgr documents:
   no frontmatter, not `validate`-able; feat-185-uc-diagrams Phase 120);
  `uc/models/v2/renderer.py` — the three deterministic renderers the
  rulebook specifies (feat-185-uc-diagrams Phase 110): `render_uc_diagram`
  (the v1-port, rulebook §2.5–§2.6 — byte-for-byte the §2.6 reference
  rendering for the packaged example), `render_use_case_package` (multi-UC
  package diagram, §2.7–§2.8 — takes resolved `PackageDocument` facts, not
  directory handles), and `render_uc_sequence_skeleton` (§2.9 — the
  deterministic skeleton whose UNATTRIBUTED markers the Phase 120 prompt
  flow attributes); golden-pinned under `tests/fixtures/uc-diagrams/`
  (ACC-001); the skeleton imports the shared UNATTRIBUTED marker constant
  from the cross-cutting `plantuml/` package (see below) so renderer and
  structure checker cannot drift; the packaged
  `uc/data/uc_plantuml_template.md` / `uc_plantuml_example.md`
  single-diagram data files ship here too (their MCP tools/resources
  landed in Phase 120);
  `uc/prompts/` (`create_uc`/`update_uc`, plus
  `generate_uc_sequence_diagram` — the rulebook §3.8 agent flow for one
  use case's sequence diagram: read-first `specmgr://uc/plantuml`,
  `TodoWrite` plan, `get_uc` (a `ParseFailureResult` stops the flow), the
  §2.11 Subfunction judgment, `get_uc_sequence_skeleton`, attribution of
  every `UNATTRIBUTED` marker (the `question` tool MUST be used whenever
  not confident; pre-filled arrows are positional, not semantic, and may
  be corrected), the zero-marker rule, the `validate_plantuml` loop
  (green at the highest available layer before writing;
  `source_state != ok` with a source set ⇒ report + do not write; all
   unset ⇒ write with the `' validated: structure-only` header as the
   file's first line), the host-native write to
   `diagrams/uc/<id>.sequence.puml` (no specmgr tool writes `.puml`), and
   never commit), plus the OpenCode host surface (feat-185-uc-diagrams
   Phase 140 — the trio pattern of the `general` bullet's `repair` trio,
   minus a dedicated subagent: the flow is the prompt itself): the
   self-triggering `uc-diagram` skill
   (`.opencode/skill/uc-diagram/SKILL.md` — thin; points at the
   `generate_uc_sequence_diagram` prompt, the read-first
   `specmgr://uc/plantuml` rulebook, the deterministic-only CLI
   (`specmgr diagram uc` / `--check`, `plantuml-check`, `plantuml-encode`),
   and carries the plantuml-mcp watch note — prefer a host-configured
   plantuml MCP check/render tool if present, no dependency), and the
   `/uc-diagram <id>` command (`.opencode/command/uc-diagram.md` — runs the
   same prompt flow for the given UC id and reports per its step 10);
   pinned by `tests/opencode/test_skill_uc_diagram.py`. The Phase 140
   end-to-end walkthrough record (ACC-002: the question transcript, the
   validation verdict, the execution method) is committed as
   `tests/fixtures/uc-diagrams/buy-goods.sequence.walkthrough.md` alongside
   the pure, comment-free `buy-goods.sequence.walkthrough.puml` (the
   ACC-001 pinning test's source of truth). A v2 use case carries an
   optional `## Related Artifacts` after `## Open Issues` and before
   `## Related Information` (the shared section of `req`: typed
   `### Requirements`/`### Decisions`/`### Goals`/`### Risks` and the
   catch-all `### Other Artifacts`; `### Related Use Cases` is unchanged;
   the diagram renderers ignore the section, rulebook §2.12;
   feat-326-related-artifacts; v1 is untouched). Schema at
   `uc/models/v1/` (legacy) and `uc/models/v2/` (current),
   inside the domain package, not `models/uc/`.
- **`tsk/`** (Task Lists) — same shape again (`create_tsk`,
  `parse_tsk`, `list_tsk`, `get_tsk`, `get_tsk_example`,
  `get_tsk_template`, `get_tsk_schema`); whole-body and
  line-range updates go through the generic `update` tool in
  `general/tools/` (`type="tsk"`), status changes through the generic
  `set_status` tool (`type="tsk"`), classification changes through the
  generic `set_classification` tool (`type="tsk"`), deletions through the
  generic `delete` tool (`type="tsk"`), and the `get_tsk` tool takes
  `raw: bool = False` — `raw=True` returns the frontmatter-stripped body
   text as-is (the text `update`'s `offset`/`limit` index into), with
   optional read-style `offset`/`limit` windowing of that raw read
   (raw-only; out-of-range values clamp, never error); disk-free/id-free
   dry-run content validation through the generic `validate` tool
   (`type="tsk"`) — the former `validate_tsk` tool was removed in favor of
   it (feat-81-83-validation); plus a distinct
  `implement_task` prompt (reads a task list via `get_tsk`, builds a
  `TodoWrite` list from its items, and uses the `question` tool to resolve
  ambiguity). Its resources are the usual `specmgr://tsk/example`/
  `specmgr://tsk/template` only (the former `specmgr://tsk/schema` resource is the
  `get_tsk_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3) — no
  `specmgr://tsk/{id}` and no `specmgr://tsk/list` resource (listing is
  the `list_tsk` tool, DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, whose
  `PagedResult` now also carries `error_count` and reports a
  failed-to-parse document inline (with a resolved `path`) rather than
  silently dropping it,
  feat-81-83-validation Phase 3). Schema
  at `tsk/models/v1/`, inside the domain package.
- **`qa/`** (Question and Answer) — same tools/resources/prompts shape as
  `req/`/`tsk/` but for requirements-elicitation Q&A interviews (`create_qa`,
  `parse_qa`, `list_qa`, `get_qa`, `get_qa_example`,
  `get_qa_template`, `get_qa_schema`); whole-body and
  line-range updates go through the generic `update` tool in
  `general/tools/` (`type="qa"`), status changes through the generic
  `set_status` tool (`type="qa"`), classification changes through the
  generic `set_classification` tool (`type="qa"`), deletions through the
  generic `delete` tool (`type="qa"`), disk-free/id-free dry-run content
  validation through the generic `validate` tool (`type="qa"`) — the
  former `validate_qa` tool was removed in favor of it
  (feat-81-83-validation), and the `get_qa` tool takes
  `raw: bool = False` — `raw=True` returns the frontmatter-stripped body
   text as-is (the text `update`'s `offset`/`limit` index into), with
   optional read-style `offset`/`limit` windowing of that raw read
   (raw-only; out-of-range values clamp, never error); `qa/resources/`
  (`specmgr://qa/example`,
  `specmgr://qa/template`; the former `specmgr://qa/schema` resource is the
  `get_qa_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no `specmgr://qa/{id}`
  — id-based reads are
  `get_qa`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
   `specmgr://qa/list` — listing is the `list_qa` tool, DEC
   ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now also
  carries `error_count` and reports a failed-to-parse document inline
  (with a resolved `path`) rather than silently dropping it,
  feat-81-83-validation Phase 3);
  `qa/prompts/`
  (`create_qa`/`update_qa`, plus `refine`). Schema at `qa/models/v2/`,
  inside the domain package, not `models/qa/` — QA is a single-schema
  (v2-only) domain: every question/answer category holds zero or more
  adjacent, un-headed pairs (`<!-- optional comment -->` +
  `> **<d>.<NNNN>**: {question}` block quote + free-form answer prose)
  directly inside a category section, no heading of its own per pair —
  each question carries the mandatory bold question-number prefix
  `**<d>.<NNNN>**: ` (single category digit per Q&A-bearing section,
  4-digit zero-padded per-category sequence; enforced by
  `QaQuestionAnswer`'s own `field_validator` in `qa/models/v2/`,
  feat-156), and an unanswered question carries a `TODO: ` placeholder
  (e.g. `TODO: answer pending`) as its answer text — a pure authoring
  convention, not parsed or validated — which replaced the legacy
  `_(awaiting response)_` marker the `refine` prompt previously shipped
  (feat-156 REQ-007/009) — plus a `## Elicitation Context` section
  (structurally identical to, but not one of, the 9 ISO/IEC 25010:2023
  characteristic sections) between `## General` and
  `## Functional Suitability`. An earlier `qa/models/v1/` schema (one
  `### {heading}` H3 per question/answer pair) existed alongside v2 during
  feat-14 and was removed entirely once every QA MCP tool/resource/prompt
  was repointed at v2 (feat-14 Phase 8) — there is no version-gate or
  dual-schema read support: a document shaped for the removed v1 schema
  fails v2 parsing with a structural
  `AssertionError`/`pydantic.ValidationError`, not a migration-specific
  error.
- **`prb/`** (Problem Statement) — same tools/resources/prompts shape as
  `req/`/`tsk`/`qa` but for Six-Sigma-style problem statements
  (`create_prb`, `parse_prb`, `list_prb`,
  `get_prb`, `get_prb_example`, `get_prb_template`, `get_prb_schema`); whole-body and
  line-range updates go through the generic
  `update` tool in `general/tools/` (`type="prb"`), status changes through
  the generic `set_status` tool (`type="prb"`), classification changes
  through the generic `set_classification` tool (`type="prb"`), deletions
  through the generic `delete` tool (`type="prb"`), and the `get_prb` tool
  takes `raw: bool = False` — `raw=True` returns the frontmatter-stripped
  body text as-is (the text `update`'s `offset`/`limit` index into), with
  optional read-style `offset`/`limit` windowing of that raw read
  (raw-only; out-of-range values clamp, never error); disk-free/id-free
  dry-run content validation through the generic `validate` tool
  (`type="prb"`) — the former `validate_prb` tool was removed in favor
  of it (feat-81-83-validation); `prb/resources/`
  (`specmgr://prb/example`, `specmgr://prb/template`; the former
   `specmgr://prb/schema` resource is the `get_prb_schema` tool, DEC
   112b6498-078b-4a59-88b8-8ffb7a5041b3; no
   `specmgr://prb/{id}` — id-based reads are `get_prb`-only, DEC
   ddfb1109-422d-4507-8dbc-dc5e4bec9614; no `specmgr://prb/list` — listing
  is the `list_prb` tool, DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, whose
  `PagedResult` now also carries `error_count` and reports a
  failed-to-parse document inline (with a resolved `path`) rather than
  silently dropping it,
  feat-81-83-validation Phase 3);
  `prb/prompts/` (`create_prb`/`update_prb`, narrated `TodoWrite` +
  `question`-tool-driven 5W2H interview flows). `create_prb` accepts an
  optional `qa_id` parameter that carries over already-answered 5W2H
  questions from a linked QA document, scanning all 10 Q&A-holding
  categories (`## Elicitation Context` plus the nine ISO/IEC 25010:2023
  characteristics), not just `## Elicitation Context`, pre-filling only
  the sub-questions a QA pair actually answers and asking the rest via
  the `question` tool as before. Every PRB now also carries a mandatory
  `problem_statement` lead paragraph (no heading of its own, directly
  under the H1, before `## Current State`) holding one sentence following
  a fixed template, enforced by a code-level `field_validator` — an
  in-place, **BREAKING** `prb/models/v1` schema evolution (not a new
  `prb/models/v2`): a pre-existing PRB document without the lead
  paragraph fails `parse_prb`/`get_prb` until it is added, and
  `update_prb`'s prompt instructions guide that recovery (entered on an
  error of the field `version` too, which the frontmatter parse reports
  before the body defect, and any other parse failure goes to the `repair`
  prompt; feat-307; read the raw file with the host's file-read tool at the
  parse-failure result's `path`, derive/confirm the sentence, insert it
  under the H1 (or replace a non-template first paragraph with it) leaving
  the frontmatter byte-unchanged except the `version:` line (set to the
  expected value an error that carries `not a version in the schema history`
  gives, or added when the key is missing; an error that carries
  `written with a newer schema version` stops the flow at once, on entry or
  in the loop, where that `validate` call does not count toward the feat-306
  limit, and the user is asked with the `question` tool whether a newer
  SpecMgr wrote the document — upgrade SpecMgr and write nothing, set only
  the `version:` line after a hand edit, or write nothing when unsure; a
  body error about an unknown section is never fixed by deleting a reference
  section; feat-307, feat-326), dry-run the full raw text with
  `validate(type="prb", full=True)` until valid, write it back with the
  host's file-write tool, confirm with `get_prb(id)`, then proceed)
  (feat-132-prb-update, feat-248-249-stale-docs). An optional
  `## Related Artifacts` (the shared section of `req`: typed
  `### Requirements`/`### Decisions`/`### Goals`/`### Risks` and the
  catch-all `### Other Artifacts`) sits after the free-form
  `## References`, which is unchanged, and before `## More Information`
  (feat-326-related-artifacts). Schema at
  `prb/models/v1/`, inside the domain package, not top-level `models/`.
- **`gol/`** (Goal) — same tools/resources/prompts shape as
  `req/`/`prb/` but for high-level business goals (the strategic
  "what the organization wants to achieve" level that sits above
  individual requirements) (`create_gol`,
  `parse_gol`, `list_gol`, `get_gol`,
  `get_gol_example`, `get_gol_template`, `get_gol_schema`); whole-body and line-range
  updates go through the generic
  `update` tool in `general/tools/` (`type="gol"`), status changes through
  the generic `set_status` tool (`type="gol"`), classification changes
  through the generic `set_classification` tool (`type="gol"`), deletions
  through the generic `delete` tool (`type="gol"`), disk-free/id-free
  dry-run content validation through the generic `validate` tool
  (`type="gol"`) — the former `validate_gol` tool was removed in favor of
  it (feat-81-83-validation), and the `get_gol` tool
  takes `raw: bool = False` — `raw=True` returns the frontmatter-stripped
   body text as-is (the text `update`'s `offset`/`limit` index into), with
   optional read-style `offset`/`limit` windowing of that raw read
   (raw-only; out-of-range values clamp, never error); `gol/resources/`
   (`specmgr://gol/example`, `specmgr://gol/template`; the former
   `specmgr://gol/schema` resource is the `get_gol_schema` tool, DEC
   112b6498-078b-4a59-88b8-8ffb7a5041b3; no
   `specmgr://gol/{id}` — id-based reads are `get_gol`-only, DEC
   ddfb1109-422d-4507-8dbc-dc5e4bec9614; no `specmgr://gol/list` —
   `list_gol` ships as a paged tool from day one, DEC
   ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now also
  carries `error_count` and reports a failed-to-parse document inline
  (with a resolved `path`) rather than silently dropping it,
  feat-81-83-validation Phase 3);
  `gol/prompts/`
  (`create_gol`/`update_gol`, narrated `TodoWrite` +
  `question`-tool-driven interview flows; `create_gol` first checks
   `list_gol` for a near-duplicate goal). Its schema lives at
   `gol/models/v1/`, inside the domain package, not top-level
   `models/`. The body mirrors REQ minus the `## Characteristics`
  and `## Level` sections (see `.specmgr/feat/feat-18-goal/README.md`),
  including REQ's `## Related Artifacts` with its optional catch-all
  `### Other Artifacts` (feat-326).
- **`rsk/`** (Risk) — same tools/resources/prompts shape as
  `req/`/`prb/` but for risk-register entries (the scenario decomposed
  into `## Cause`/`## Trigger`/`## Consequence`, a 5x5 probability/impact
  assessment BEFORE mitigation (`## Initial Assessment`) and the same 5x5
  AFTER mitigation (`## Residual Assessment`) with the value in the H3
  heading itself (`### Probability {1..5}` / `### Impact {1..5}`, regex
  `@alias`-constrained, derived zone `level` always computed from the
  product), a TARA response strategy `## Strategy` (closed 4-value set
  `transfer`/`accept`/`reduce`/`avoid`), plus, after `## Residual
  Assessment`, the tail sections in body order: an optional `## Owner`
  (single-line value naming the responsible person/role), an optional
  `## Tags` (bullet list of free-form labels; `Tags.items` is now
  `list[MarkdownListItemWithNotes]`, so a loose-list continuation
  paragraph under a tag is captured in the item's `notes` instead of
  being silently dropped — structurally identical to `req`/`dec`/`gol`'s
  own `Tags`, `feat-102-133-rsk-tags-source`, GitHub issue #133), a
  mandatory `## Source` (single-line value naming the origin/authority of
  the risk, e.g. the QA document, discussion, or report it derives from —
  a thin `SourceBase` subclass in `rsk/models/v1/body.py`, each domain
  declaring and owning its own concrete leaf class per the domain-first
  convention, added by `feat-102-133-rsk-tags-source`, GitHub issue #102),
  an optional `## Related Artifacts` (the shared section of `req`: typed
  `### Requirements`/`### Decisions`/`### Goals`/`### Risks` and the
  catch-all `### Other Artifacts`; feat-326-related-artifacts),
  and an optional `## More Information` (free-form))
  (`parse_rsk`, `get_rsk`, `list_rsk`, `get_rsk_example`,
  `get_rsk_template`, `get_rsk_schema`, `create_rsk`); whole-body and line-range updates
  go through the generic `update` tool in `general/tools/`
  (`type="rsk"`), status changes through the generic `set_status` tool
  (`type="rsk"`), classification changes through the generic
  `set_classification` tool (`type="rsk"`), deletions through the generic
  `delete` tool (`type="rsk"`), and the `get_rsk` tool takes `raw: bool = False` —
   `raw=True` returns the frontmatter-stripped body text as-is (the text
   `update`'s `offset`/`limit` index into), with optional read-style
   `offset`/`limit` windowing of that raw read (raw-only; out-of-range
   values clamp, never error); disk-free/id-free dry-run content
   validation through the generic `validate` tool (`type="rsk"`) — the
   former `validate_rsk` tool was removed in favor of it
   (feat-81-83-validation); `rsk/resources/`
  (`specmgr://rsk/example`,
  `specmgr://rsk/template`; the former `specmgr://rsk/schema` resource is
  the `get_rsk_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3, plus two static
  domain-knowledge resources
  `specmgr://rsk/tara` — what TARA is and when/how to apply each of the
  four words — and `specmgr://rsk/risk-matrix` — the 5x5 scale anchors,
  zone table, and product thresholds; no `specmgr://rsk/{id}` — id-based
  reads are `get_rsk`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
  `specmgr://rsk/list` — `list_rsk` ships as a paged tool from day one,
  DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, and its `RskSummary` lines
  carry the residual-risk coordinates so a register-wide risk-matrix view
  can be built from the listing alone; its `PagedResult` now also carries
  `error_count` and reports a failed-to-parse document inline as a
  sentinel-derived failed row (`rsk.tools._sentinel`), with a resolved `path`
  like every other domain, rather than silently
  dropping it, feat-81-83-validation Phase 3); `rsk/prompts/`
   (`create_risk`/`update_risk` — the issue's literal wording, not the
   `rsk`-prefixed convention the tools/resources use). Its schema lives at
   `rsk/models/v1/`, inside the domain package, not top-level
   `models/`.
- **`dec/`** (Decision) — same tools/resources/prompts shape as
  `req/`/`prb/` but for decisions in general (not architecture-only)
  (`parse_dec`, `get_dec`, `list_dec`, `get_dec_example`,
  `get_dec_template`, `get_dec_schema`, `create_dec`); whole-body and line-range updates go through the
  generic `update` tool in `general/tools/` (`type="dec"`), status
  changes through the generic `set_status` tool (`type="dec"`),
  classification changes through the generic `set_classification` tool
  (`type="dec"`), deletions through the generic `delete` tool
  (`type="dec"`), and
   the `get_dec` tool takes `raw: bool = False` — `raw=True` returns
   the frontmatter-stripped body text as-is (the text `update`'s
   `offset`/`limit` index into), with optional read-style `offset`/`limit`
   windowing of that raw read (raw-only; out-of-range values clamp, never
   error); disk-free/id-free dry-run content
   validation through the generic `validate` tool (`type="dec"`) — the
   former `validate_dec` tool was removed in favor of it
   (feat-81-83-validation); `dec/resources/`
  (`specmgr://dec/example`,
  `specmgr://dec/template`; the former `specmgr://dec/schema` resource is the
  `get_dec_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no
  `specmgr://dec/{id}` — id-based reads
  are `get_dec`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
  `specmgr://dec/list` — `list_dec` ships as a paged tool from day
  one, DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now
  also carries `error_count` and reports a failed-to-parse document
  inline (with a resolved `path`) rather than silently dropping it,
  feat-81-83-validation Phase 3); `dec/prompts/`
  (`create_dec`/`update_dec`, narrated `TodoWrite` +
  `question`-tool-driven interview flows; `create_dec` first checks
  `list_dec` for a near-duplicate decision). Its schema lives at
  `dec/models/v1/`, inside the domain package, not top-level
   `models/`. A DEC has a MADR-style general structure (headings,
   `Options` collection) but is built on the generic
  `models/md` parser with the GOL/RSK/QA simple surface — no
  fine-grained mutation tools, no renderer: writes persist the
  caller's raw validated body byte-for-byte, except that line endings are
  always written as LF (feat-331). Since `feat-29-dec-source-roles`
  (GitHub issue #29), a `dec` document also carries three new body
  sections between `## Decision Outcome` and `## Related Artifacts`: a
  mandatory `## Roles and Responsibilities` (RASCI — `### Accountable`
  single mandatory paragraph and `### Responsible` mandatory bullet list
  (>=1 item) are always required, unlike SOP's own optional-as-a-whole
  equivalent, since a decision must always have a named accountable
  owner; `### Support`/`### Consulted`/`### Informed` stay independently
  optional), an optional `## Tags` (bullet list of free-form labels,
  structurally identical to `req`'s own, absorbing the DEC half of
  `feat-133-tags-dec-rsk`, issue #133), and a mandatory `## Source`
   (structurally identical to `req`'s own). This is what the original
   issue's "decision-record-style attributes such as `source`/`owner`"
   request resolved to — new **body** sections, not new `DecFrontmatter`
   fields;
  `DecFrontmatter` itself is unchanged. `Source` and the six RASCI
  classes (`Accountable`/`Responsible`/`Support`/`Consulted`/`Informed`/
  `RolesAndResponsibilities`) now live as shared base classes in the
  top-level `models/md/common_sections.py`, which `req`'s own `Source`
  and `sop`'s own six RASCI classes were refactored to subclass instead
  of duplicating the field/validator logic — `dec`'s new concrete
  classes subclass the same bases, each domain still declaring and
  owning its own concrete leaf class per the domain-first convention;
  see the "models location" note below for why this shared-base-class
  module, unlike a document type's own schema, is intentionally
  top-level rather than domain-local. See
  `.specmgr/feat/feat-29-dec-source-roles/README.md` for the full design.
  `## Related Artifacts` (as in `req`) gains the optional catch-all
  `### Other Artifacts` after the typed sub-sections
  (feat-326-related-artifacts).
- **`sop/`** (Standard Operating Procedure) — same tools/resources/prompts
  shape as `dec/` but for structured, step-by-step operational documents
  with a RASCI-style responsibility assignment and a closed
  approval/effectivity lifecycle (`create_sop`, `parse_sop`, `list_sop`,
  `get_sop`, `get_sop_example`, `get_sop_template`, `get_sop_schema`); `sop` is the **first
  domain built dispatch-only from day
  one** (DEC 36905d5b-8057-4294-8665-c7eed5534db0) — it has NO per-domain
  `update_sop`/`set_status_sop`/`set_classification_sop` tools at all, so
  whole-body
  and line-range updates go through the generic `update` tool in
  `general/tools/` (`type="sop"`), status changes through the generic
  `set_status` tool (`type="sop"`), classification changes through the
  generic `set_classification` tool (`type="sop"`), and deletions
  through the generic
  `delete` tool (`type="sop"`), and the `get_sop` tool takes
  `raw: bool = False` —
   `raw=True` returns the frontmatter-stripped body text as-is (the text
   `update`'s `offset`/`limit` index into), with optional read-style
   `offset`/`limit` windowing of that raw read (raw-only; out-of-range
   values clamp, never error); disk-free/id-free dry-run content
   validation through the generic `validate` tool (`type="sop"`) — the
   former `validate_sop` tool was removed in favor of it
   (feat-81-83-validation); `sop/resources/`
  (`specmgr://sop/example`,
  `specmgr://sop/template`; the former `specmgr://sop/schema` resource is the
  `get_sop_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no
  `specmgr://sop/{id}` — id-based reads
  are `get_sop`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
  `specmgr://sop/list` — `list_sop` ships as a paged tool from day
  one, DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now
  also carries `error_count` and reports a failed-to-parse document
  inline (with a resolved `path`) rather than silently dropping it,
  feat-81-83-validation Phase 3); `sop/prompts/`
  (`create_sop`/`update_sop`, narrated `TodoWrite` +
  `question`-tool-driven interview flows; `create_sop` first checks
  `list_sop` for a near-duplicate SOP; both prompts include an explicit
  `specmgr://rasci` read-first step before `## Roles and Responsibilities`,
  and `update_sop` names the GENERIC `update`/`set_status` tools with
  `type="sop"`). Its schema lives at `sop/models/v1/`, inside the domain
  package, not top-level `models/`. An SOP is built on the generic
  `models/md` parser with the GOL/RSK/QA/DEC simple surface — no
  fine-grained mutation tools, no renderer: writes persist the
  caller's raw validated body byte-for-byte, except that line endings are
  always written as LF (feat-331). `sop` relies on the
  cross-cutting `specmgr://rasci` resource (REQ-011, see `general/`
  below) for the generic RASCI role definitions used by its
  `## Roles and Responsibilities` section, not a domain-local one. Its
  `## Related Artifacts` (as in `req`, plus `### Sops`) gains the optional
  catch-all `### Other Artifacts` before `### Sops`, which stays last
  (feat-326-related-artifacts).
- **`feat/`** (Feature) — formalizes the ad hoc `.specmgr/feat/<id>/
  README.md` convention (DEC e369ee2e-3353-4f92-991c-6367d76d832e) into a
  real, schema-backed domain, and is the one domain in this codebase whose
  own addressing genuinely deviates from every other domain's precedent
  (DEC 8cf940c5-3100-485c-a12d-14b59b631712): `id` is a chosen
  `feat-NNN-slug` — the containing folder's own name, not a
  server-generated UUID — and documents live one-per-folder as
  `<base>/<id>/README.md` (a fixed filename), not one `.md` file per
  document like every other whole-body domain (sharded per language). This
  bespoke, folder-per-document addressing is hand-rolled in
  `feat/tools/_paths.py`, **not** built on the shared one-`.md`-per-document
  `general/tools/_doc_paths.py` every other whole-body domain uses;
  `SPECMGR_FEAT_DIR` overrides the base directory (mandatory-in-spirit
  test-isolation env var, same as every other domain's own equivalent).
   All 8 tools (`create_feat`, `set_feat_id`, `parse_feat`, `list_feat`,
   `get_feat`, `get_feat_example`, `get_feat_template`, `get_feat_schema`);
   `create_feat` accepts an optional, caller-chosen `id`
  (a full `feat-NNN-slug`, validated against that shape) and, when `id`
  is omitted, now defaults to `feat-0-<slug-from-title>` — not an
  auto-incrementing number — failing with `FileExistsError` before any
  write if the resulting id/folder already exists (whenever the content is valid); `set_feat_id(id,
  new_id)` is the one tool that renames an existing feature's id
  afterwards (e.g. once a GitHub issue number becomes known), atomically
  renaming `<base>/<id>/` to `<base>/<new_id>/` and rewriting the
  frontmatter `id`, leaving the body byte-identical, and returning the
  renamed document's frontmatter only (no body), consistent with the
  other write tools — a bespoke
  `feat`-only tool, distinct from the generic `update`/`set_status`
  dispatch tools below. Whole-body and line-range updates go through the
  generic `update` tool in `general/tools/` (`type="feat"`), status
  changes through the generic `set_status` tool (`type="feat"`),
  classification changes through the generic `set_classification` tool
  (`type="feat"`), and
  deletions through the generic `delete` tool (`type="feat"`) — no
  `update_feat`/`set_status_feat`/`set_classification_feat` of its own — and the
   `get_feat` tool takes `raw: bool = False` — `raw=True` returns the
   frontmatter-stripped
   body text as-is (the text `update`'s `offset`/`limit` index into),
   with optional read-style `offset`/`limit` windowing of that raw read
   (raw-only; out-of-range values clamp, never error);
  disk-free/id-free dry-run content validation through the generic
  `validate` tool (`type="feat"`) — the former `validate_feat` tool was
  removed in favor of it (feat-81-83-validation);
  `feat/resources/` (`specmgr://feat/example`,
  `specmgr://feat/template`; the former `specmgr://feat/schema` resource is the
  `get_feat_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no
  `specmgr://feat/{id}` — id-based reads
  are `get_feat`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
  `specmgr://feat/list` — `list_feat` ships as a paged tool from day
  one, DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now
  also carries `error_count` and reports a failed-to-parse folder inline, with a resolved `path`
  (feat-81-83-validation Phase 4 retrofitted `FeatSummary`'s own `path` to
  match) rather than silently dropping it, feat-81-83-validation Phase 3);
  `feat/prompts/`
  (`create_feat`/`update_feat`/`refine_feat`/`implement_feat`/
  `review_feat`, narrated instruction flows;
  `create_feat` first checks `list_feat` for a near-duplicate feature;
  `refine_feat` is the pre-implementation plan-readiness review --
  testable acceptance criteria, phase ordering and dependencies, scope
  clarity, unresolved decisions -- fully over the MCP-native
  `get_feat(id, raw=True)`/generic `update(type="feat")` line-range/
  `validate(type="feat", full=True)` path, host file tools only as the
  fallback (feat-167-mcp-lifecycle-commands-2 Phase 100, GitHub issue
  #167); `implement_feat` is the orchestrator-discipline narration with
  the optional-delegation pattern per DEC
  4481b1fd-26e5-46bc-8f1b-236b638385b2 ("your host's task-delegation
  tool, if one exists", never assumed present, the explicit
  single-session fallback, and the capped review-fix loop), and
  `review_feat` is the portable mirror of the `feat-reviewer` checklist
  and report format including the conditional "Proposed Fix Phase"
  section (feat-263-delegation-prompts Phase 110, GitHub issue #263)).
  The OpenCode host surface for it (same phase): the
  `feat-planner` subagent (`.opencode/agent/feat-planner.md` -- the same
  review with real file access, its plan-README-only edit scope
  mechanically enforced by its `edit`/`write` permission rules
  `{"*": deny, ".specmgr/feat/**/README.md": allow}`; distinct from the
  pre-existing read-only `feat-refiner` agent, which only reports and
  never edits) and the `/plan-feature <id>` command
  (`.opencode/command/plan-feature.md`, `agent: feat-planner` -- the
  D1-settled name, 2026-11-08: the pre-existing `/refine-feature`/
  `feat-refiner`/`refine-feature`-skill surface stays untouched). Its
  schema lives at `feat/models/v1/`, inside the domain package, not
  top-level `models/`. `FeatSummary`'s own separate `path` field was removed in
  feat-81-83-validation Phase 4 -- it now inherits the same, resolved
  `path: str` field every other whole-body domain's summary also carries
  via the shared `DocSummary` base (feat-81-83-validation Phase 3/4), no
  longer a `feat`-only divergence. Unlike every other domain, though,
   `feat`'s own workflow -- direct hand/agent editing of
   `.specmgr/feat/<id>/README.md` -- treats this shared `path` as a
   first-class, sanctioned read/edit entry point by original design, not
    merely an incidental convenience every other domain only gained
    later. That direct-file-editing workflow must keep the generic
    `update` tool's coordinate mismatch in mind: a raw on-disk `.md`
    file's line numbers are never `update`'s `offset`/`limit` body-line
    coordinates (the YAML frontmatter block is variable-length), so the
    only safe source of coordinates is `get_feat(id, raw=True)`
     (optionally `numbered=True`), never a raw file read minus an assumed
     constant (feat-153-off-by-n, GitHub issue #153, DEC
     19ff316b-cd11-41a7-a616-ffd84917da51). See
   `.specmgr/feat/feat-31-feature/README.md` for the full
   design. `list_feat` is the one `list_<d>` tool backed by a two-stage
   dirty/clean `DocCache` instead of the generic `build_summaries` sweep
   every other domain uses (feat-187-list-feat-timeout, GitHub issue #187,
   DEC 3982712a-a46b-4b2b-809f-9c6925a49b44): its request path resolves
   every folder from one file read plus the clean (full-parse) cache's
   own parse-free `peek_preloaded` lookup, falling back on a miss to a
   second, feat-local "dirty" `DocCache` instance (`feat/tools/_cache.py`)
   whose own `parse_fn` is frontmatter-plus-H1 only (never a full body
   parse) -- so the very first `list_feat` call against a cold server
   process already returns the complete directory (`total` correct from
   call one) well under any client request timeout, closing the tool's
   own cold-scan timeout (348.6 s measured over this repo's corpus at one
   point) at the root. Each row follows a three-tier failure-visibility
   contract: a clean-stage success or failure is today's exact row
   (byte-identical to `get_feat`'s `ParseFailureResult.error`, by
   construction); a dirty-stage success is a *transiently* healthy row
   (correct `id`/`title`/`status`, but a body-level defect this file may
   have is not yet visible); a dirty-stage failure is either a tier-1
   malformed-frontmatter row (byte-identical to `get_feat` by
   construction, since both stages run the identical `parse_frontmatter`
   call) or a tier-2 missing/wrong-shape-H1 row (a dirty-stage-specific
   `error` text that converges to byte-identical only once a full parse
   has passed that file). This time-qualifies the `list_<d>`/`get_<d>`
   error byte-identity property (DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c)
   for `feat` only -- `get_feat` remains the unconditional, full-fidelity
   authority throughout; every other domain's property is unchanged. A
   unified background daemon thread (`specmgr-startup-warmup`, spawned by
   `general.tools._startup_warmup.start_startup_warmup` from `server.py`'s
   lifespan hook) runs, in order, the `feat` frontmatter warmup phase, the
   `feat` full-parse warmup phase (both in `feat/tools/_warmup.py`'s
   `warmup_feat_caches()`, a plain, synchronously callable function the
   thread merely calls), and then the pre-existing, unchanged feat-134
   similarity warmup (`warmup_similarity_cache`) -- replacing the
   similarity-only `start_similarity_warmup` thread that previously ran
   alone, so at most one heavy, GIL-holding background phase runs at a
   time instead of two in parallel. A new presence flag,
   `SPECMGR_FEAT_WARMUP_DISABLED`, gates the two `feat` phases only (the
   pre-existing `SPECMGR_SIMILARITY_DISABLED` still gates the similarity
   phase only); when both flags are set, no thread starts at all (reported
   by `specmgr://config`'s own `feat_warmup_disabled` field, mirroring
   `SimilarityConfig.disabled`'s own precedent). `feat` is **permanently
   single-language (EN only)** (feat-197-i18n, REQ-002/ACC-002): its
   folder-per-document addressing does not fit the `docs/{type}/{language}/`
   convention, so no `feat` tool/resource/prompt has a `language`
   parameter, no language path is ever created or read under
   `SPECMGR_FEAT_DIR`, and `feat/tools/_paths.py`/`_cache.py` are unchanged
   (see the `feat-197-i18n` paragraph below; the generic `language`-aware
   tools reject `type="feat"` with the permanent wording).
- **`vcr/`** (Verification Case Record) — same tools/resources/prompts
  shape as `req/`/`prb/`/`dec/` but for how a single REQ/UC is verified: a
  `## Verifies` single-value cross-reference (exactly one mandatory
  `REQ|UC <uuid>: <title>` line plus a mandatory `notes` paraphrase, not a
  bullet list — a single-value field is structurally incapable of holding
  more than one reference), a `## Coverage` closed-vocabulary outcome
  signal (`full`/`partial`/`none`, mirroring RSK's `## Strategy` idiom),
  and a `## Acceptance Criteria` collection of `### AC-NNN (Method): ...`
  entries (3-digit zero-padded number, DEC-`Option`-style numbered H3, no
  per-AC mutation tools; `Method` is a closed **DTAIS** vocabulary —
  Demonstration, Test, Analysis, Inspection, Special — parsed from the
  heading itself via regex, RSK `Probability`/`Impact`-style; each entry
  optionally carries a free-form `description` paragraph and/or a
  `#### Test Steps` numbered procedure; a `model_validator` rejects
  duplicate `AC-NNN` numbers), plus an optional `## Related Artifacts`
  directly after `## Acceptance Criteria` (the shared section of `req`:
  typed `### Requirements`/`### Decisions`/`### Goals`/`### Risks` and the
  catch-all `### Other Artifacts`; feat-326-related-artifacts) and optional
  `## More Information`/
   `## Updates` (`create_vcr`, `parse_vcr`, `list_vcr`, `get_vcr`,
   `get_vcr_example`, `get_vcr_template`, `get_vcr_schema`); whole-body and line-range updates go through the
   generic `update` tool in `general/tools/` (`type="vcr"`), status
   changes through the generic `set_status` tool (`type="vcr"`),
   classification changes through the generic `set_classification` tool
   (`type="vcr"`), deletions through the generic `delete` tool
   (`type="vcr"`), and the
    `get_vcr` tool takes `raw: bool = False` — `raw=True` returns the
    frontmatter-stripped body text as-is (the text `update`'s
    `offset`/`limit` index into), with optional read-style `offset`/`limit`
    windowing of that raw read (raw-only; out-of-range values clamp, never
    error); disk-free/id-free dry-run content validation through the
    generic `validate` tool (`type="vcr"`) — the former `validate_vcr`
    tool was removed in favor of it (feat-81-83-validation);
    `vcr/resources/` (`specmgr://vcr/example`,
  `specmgr://vcr/template`; the former `specmgr://vcr/schema` resource is the
  `get_vcr_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no
   `specmgr://vcr/{id}` — id-based reads are `get_vcr`-only, DEC
   ddfb1109-422d-4507-8dbc-dc5e4bec9614; no `specmgr://vcr/list` —
   `list_vcr` ships as a paged tool from day one, DEC
   ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now also
  carries `error_count` and reports a failed-to-parse document inline
  (with a resolved `path`) rather than silently dropping it,
  feat-81-83-validation Phase 3);
  `vcr/prompts/`
  (`create_vcr`/`update_vcr`). Its schema lives at `vcr/models/v1/`,
  inside the domain package, not top-level `models/`. The closed DTAIS
  method vocabulary its `## Acceptance Criteria` depends on is documented
  by the cross-cutting `specmgr://dtais` resource, which lives in
  `general/resources/`, not `vcr/resources/`, since it is domain-knowledge
  other document types may also want to reference (mirroring RSK's
  `specmgr://rsk/tara` shape). See `.specmgr/feat/feat-33-vcr/README.md`
  for the full design.
- **`sysrs/`** (System Requirements Specification) — an aggregator document
   type that ties together already-existing specmgr artifacts (`gol`, `prb`,
   `qa`, `uc`, `req`, `rsk`, `dec`, `vcr`) into one coherent, navigable
  specification via per-section, type-tagged cross-reference lists (bullets
  shaped `<TYPE> <uuid>: <title>` plus an optional per-bullet notes
  paraphrase, mirroring VCR's `_VERIFIES_PATTERN` precedent) rather than
   duplicating their content — e.g. `### Goals` accepts only `GOL` bullets,
   `## Decisions` accepts `DEC`, and the nine `## Requirements` H3s
   plus the six `## Other Characteristics` H3s each accept only `REQ`.
    `sysrs` is, like `sop`/`vcr`, built dispatch-only from day one (DEC
    36905d5b-8057-4294-8665-c7eed5534db0) — no per-domain `update_sysrs`/
   `set_status_sysrs`/`validate_sysrs` tools of its own; whole-body and
   line-range updates go
   through the generic `update` tool in `general/tools/` (`type="sysrs"`),
   status changes through the generic `set_status` tool (`type="sysrs"`),
   classification changes through the generic `set_classification` tool
   (`type="sysrs"`), deletions through the generic `delete` tool
   (`type="sysrs"`), and disk-free/id-free dry-run content validation
   through the generic `validate` tool (`type="sysrs"`) — the former
   `validate_sysrs` tool was removed in favor of it
   (feat-81-83-validation). 7 tools (`create_sysrs`, `parse_sysrs`, `list_sysrs`,
   `get_sysrs`, `get_sysrs_example`, `get_sysrs_template`, `get_sysrs_schema`);
   the `get_sysrs` tool takes `raw: bool = False` — `raw=True` returns the
  frontmatter-stripped body text as-is (the text `update`'s `offset`/`limit`
  index into), with optional read-style `offset`/`limit` windowing of that
  raw read (raw-only; out-of-range values clamp, never error). 2 resources
  in `sysrs/resources/` (`specmgr://sysrs/example`,
  `specmgr://sysrs/template`; the former `specmgr://sysrs/schema` resource is
  the `get_sysrs_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no
  `specmgr://sysrs/{id}` — id-based reads are
  `get_sysrs`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
  `specmgr://sysrs/list` — `list_sysrs` ships as a paged tool from day one,
  DEC ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` now also
  carries `error_count` and reports a failed-to-parse document inline
  (with a resolved `path`) rather than silently dropping it,
  feat-81-83-validation Phase 3).
  2 prompts in `sysrs/prompts/`
  (`create_sysrs`/`update_sysrs` — `create_sysrs` first checks `list_sysrs`
  for a near-duplicate and reads the existing cross-cutting
  `specmgr://iso25010` resource for the nine canonical ISO/IEC 25010:2023
  characteristic names used to group `## Requirements` (no new `general`
  resource is introduced); `update_sysrs` names the generic
  `update`/`set_status` tools with `type="sysrs"`). Its schema lives at
  `sysrs/models/v1/`, inside the domain package, not top-level `models/`.
  See `.specmgr/feat/feat-32-sysrs/README.md` for the full design.
- **`txt/`** (Free-Form Text) — same tools/resources/prompts
  shape as `req/`/`prb/`/`dec/` but for generic, minimally structured
  catch-all unstructured markdown text that does not warrant a dedicated
  domain (ad hoc notes, meeting minutes, review/audit write-ups, scratch
  analysis): everything between the H1 and `## Updates` is opaque to the
  parser (any markdown, mandatory, may contain H2..H6 headings), and the
  body ends at the first top-level `## Updates` (mandatory, the last H2 —
  a second `## Updates` or any H2 after it is rejected by the engine's
  own trailing-completeness error), which holds at least one
  `### {timestamp} ( - | : ) {title}` entry, newest first, using the same
  entry heading regex, computed `timestamp`/`title` fields and shared
   `validate_newest_first` helper as `vcr`/`dec`/`sop`. `txt` is, like
   `sop`/`vcr`/`sysrs`, built dispatch-only from day one (DEC
   36905d5b-8057-4294-8665-c7eed5534db0) — no per-domain
  `update_txt`/`set_status_txt`/`set_classification_txt`/`delete_txt`/
  `validate_txt` tools at all: whole-body and line-range updates go
  through the generic `update` tool in `general/tools/` (`type="txt"`),
  surgical exact-match replacements through the generic `edit` tool
  (`type="txt"`), status changes through the generic `set_status` tool
  (`type="txt"` — the closed three-value vocabulary
  `draft`/`progress`/`done`), classification changes through the generic
  `set_classification` tool (`type="txt"`), deletions through the generic
  `delete` tool (`type="txt"`), disk-free/id-free dry-run content
  validation through the generic `validate` tool (`type="txt"`). 7 tools
  (`create_txt`, `parse_txt`, `list_txt`, `get_txt`, `get_txt_example`,
  `get_txt_template`, `get_txt_schema`); the `get_txt` tool takes
  `raw: bool = False` — `raw=True` returns the frontmatter-stripped body
  text as-is (the text `update`'s `offset`/`limit` index into), with
  optional read-style `offset`/`limit` windowing of that raw read
  (raw-only; out-of-range values clamp, never error) and a non-raising
  `ParseFailureResult` for a document that exists but fails to parse. 2
  resources in `txt/resources/` (`specmgr://txt/example`,
  `specmgr://txt/template`; the structure reference is the
  `get_txt_schema` tool, DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3; no
   `specmgr://txt/{id}` — id-based reads are `get_txt`-only, DEC
   ddfb1109-422d-4507-8dbc-dc5e4bec9614; no `specmgr://txt/list` —
   `list_txt` ships as a paged tool from day one, DEC
   ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` carries
  `error_count` and reports a failed-to-parse document inline (with a
  resolved `path`) rather than silently dropping it). 2 prompts in
  `txt/prompts/` (`create_txt`/`update_txt` — `create_txt` first checks
  `list_txt` for a near-duplicate; `update_txt` names the generic
  `update`/`edit`/`set_status`/`set_classification` tools with
  `type="txt"`). Its schema lives at `txt/models/v1/`, inside the domain
  package, not top-level `models/`. Documents live sharded under the shared
  docs root as `docs/txt/<lang>/<id[:2]>/<uuid>-<slug>.md` (`en` a normal
  language dir — feat-245-shard-docs; the shared
  `SPECMGR_DOCS_DIR`-rooted default like `req`/`vcr` — no
  `SPECMGR_TXT_DIR`). `txt` is one of the fourteen language-aware domains
  (feat-197-i18n, see its paragraph below): `get_txt`/`list_txt`/`create_txt`
  take `language` (`create_txt` also `id`), the five generic mutation tools
  carry a `txt` `_LANGUAGE_ADAPTERS` entry, and — unlike every other domain —
  the language variant's heading-mapping table is applied to the single
  `## Updates` heading only (`txt/models/v1/parser._normalize_updates_heading`),
  never to the opaque body's free headings, which are accepted and parsed
  verbatim (keep them identical to the EN source; the drift check maps a
  free heading through the table like any other heading, so one that equals
  a table key matches its canonical heading, and any other renamed free
  heading is reported as `missing` + `extra` drift). `TXT <uuid>` is both a
  reference source and a
   reference target (free-floating tokens in the body; the shared tag
   vocabulary is `GOL/PRB/QA/UC/REQ/RSK/DEC/VCR/SYSRS/TXT/SVG/SOP/TSK/SET/FEAT`,
   one tag per doc type, in `models/md/_reference_tags.py`, feat-326), and
   the reference-graph palette carries a `TXT` entry coloured `LightGrey`
   (the 13th entry, after `SYSRS`; the 14th `SET` entry, coloured `Wheat`,
   and the 15th `SVG` entry, coloured `Plum`, follow it before `UNRESOLVED`,
   the 16th — see the `set/` bullet below and the
  `general/` bullet). See `.specmgr/feat/feat-229-txt/README.md`
  for the full design.
- **`set/`** (Set) — same tools/resources/prompts shape as
  `req`/`prb`/`dec`/`txt` but for the convenience-bundle document type
  (feat-173-req-iso29148-level-set, GitHub issue #173, Phase 180): one
  set document bundles one or more already-existing specmgr artifacts of
   any (mixed) type via forward references only — nothing in an item ever
   points back to the set (the items remain the source of truth); since
   feat-326 (DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, reversing feat-173
   REQ-007) `SET` is a tag of the shared 15-tag reference vocabulary, so any
   document may name a set and a set may list another set or itself (no
   check). 7 tools
  (`create_set`, `parse_set`, `list_set`, `get_set`,
  `get_set_example`, `get_set_template`, `get_set_schema`); the `get_set`
  tool takes `raw: bool = False` — `raw=True` returns the
  frontmatter-stripped body text as-is (the text `update`'s
  `offset`/`limit` index into), with optional read-style
  `offset`/`limit` windowing of that raw read (raw-only; out-of-range
  values clamp, never error) and a non-raising `ParseFailureResult` for a
  document that exists but fails to parse. 2 resources in
   `set/resources/` (`specmgr://set/example`, `specmgr://set/template`; the
   structure reference is the `get_set_schema` tool, DEC
   112b6498-078b-4a59-88b8-8ffb7a5041b3; no `specmgr://set/{id}` — id-based
   reads are `get_set`-only, DEC
   ddfb1109-422d-4507-8dbc-dc5e4bec9614; no `specmgr://set/list` —
   `list_set` ships as a paged tool from day one, DEC
   ec9f5262-9912-49d0-903f-fcfb54f28c13, whose `PagedResult` carries
  `error_count` and reports a failed-to-parse document inline (with a
  resolved `path`) rather than silently dropping it). 2 prompts in
  `set/prompts/` (`create_set`/`update_set` — `create_set` first checks
  `list_set` for a near-duplicate; `update_set` names the generic
  `update`/`edit`/`set_status`/`set_classification` tools with
   `type="set"`). Dispatch-only from day one (DEC
   36905d5b-8057-4294-8665-c7eed5534db0) — no per-domain
  `update_set`/`set_status_set`/`validate_set`/`delete_set` tools:
  whole-body and line-range updates go through the generic `update` tool
  in `general/tools/` (`type="set"`), status changes through the generic
  `set_status` tool (`type="set"`, the SET-specific four-value closed set
  `draft`/`progress`/`done`/`review` carried by `SetFrontmatter.status`),
  classification changes through the generic `set_classification` tool
  (`type="set"`), deletions through the generic `delete` tool
  (`type="set"`), and disk-free/id-free dry-run content validation through
  the generic `validate` tool (`type="set"`). The body is strictly H1 ->
  `## Description` (mandatory, opaque free markdown — any blocks, nested
  H3–H6 included) -> `## Items` (mandatory flat bullet list, at least one
  `<TAG> <uuid>: <title>` bullet — the shared 15-tag reference vocabulary
  in any mix, `SOP`/`TSK`/`SET` included, `FEAT` carrying a `feat-NNN-slug` or bare `feat-NNN` id —
  with an optional per-bullet notes paragraph; a duplicate `(tag, id)`
  pair is rejected by a root `model_validator`, the VCR `AC-NNN`
  duplicate-guard precedent); no `## Owner`, no `## Source`, no `## Tags`,
  no other section (the engine's trailing-completeness error rejects any
  further H2). Its schema lives at `set/models/v1/`, inside the domain
  package, not top-level `models/`. Documents live sharded under the shared
  docs root as `docs/set/<lang>/<id[:2]>/<uuid>-<slug>.md` (`en` a normal
  language dir — feat-245-shard-docs; the shared
  `SPECMGR_DOCS_DIR`-rooted default like `req`/`vcr` — no
  `SPECMGR_SET_DIR`). `set` is one of the fourteen language-aware domains
  (feat-197-i18n, see its paragraph below): `get_set`/`list_set`/
  `create_set` take `language` (`create_set` also `id`), the five generic
  mutation tools carry a `set` `_LANGUAGE_ADAPTERS` entry, and the
  heading-mapping table is applied to both fixed-text schema headings
  (`## Description`/`## Items`) — free nested headings inside the opaque
  `## Description` follow the generic levels 2-6 lookup (a table hit is
  rewritten to canonical, a miss stays verbatim). The host surface is the
  self-triggering OpenCode skill `specmgr-set`
  (`.opencode/skill/specmgr-set/SKILL.md` + `tests/opencode/
  test_skill_set.py`; no dedicated `/set` command — the flow is the skill
  plus the prompts). The reference-graph palette carries a `SET` entry
  coloured `Wheat` (the 14th entry, after `TXT`, before the `SVG` entry
  coloured `Plum` and `UNRESOLVED`, feat-275-svg Phase 170; see
  the `general/` bullet below). See
  `.specmgr/feat/feat-173-req-iso29148-level-set/README.md` for the full
  design.
- **`svg/`** (SVG image) — the first non-markdown domain (DEC
  917cd16a-6509-4428-b196-a3f250b379ca, feat-275-svg, GitHub issue #275):
  an SVG image that carries the regular frontmatter inside the SVG, in one
  `<metadata id="specmgr">` element (the specmgr block, YAML as CDATA,
  read by its XML meaning, written canonically as the first child of the
  root); the body is the file without the block. specmgr never draws,
  converts or sanitizes images: it stores, validates (standard library
  only; a pre-check rejects a DOCTYPE/ENTITY, a body over 4 MiB, a block
  over 64 KiB, a non-UTF-8 encoding declaration, a prefixed or
  self-closing root; a closed security allowlist in
  `svg/data/svg_allowlist.json` — elements, attributes, `href`, CSS read
  the way a browser reads it (one CSS Syntax 3 tokenizer pass,
  `svg/models/v1/_css.py`: comments outside strings dropped, escapes
  decoded per token; the `import` at-keyword rejected, `url` tokens and
  the strings whose nearest function is `url()`/`image-set()`/`image()`/
  `src()` accepted only as `#fragment`, feat-275-svg Task 200.100; inside
  such a URL function, at any depth, only the functions of the allowlist's
  `css_functions_in_url_functions` list — the URL functions, `type()`, the
  gradients — so `var()`/`env()`/`if()`/`attr()`/`--name()` are rejected,
  Task 210.100), an SVG `style` element holding text only (rule
  `style-child`: no child element, Task 200.110), every network-path
  reference (`//`, `\\`, `/\`, `\/`), and processing instructions outside
  the block only with a listed target (`plantuml`/`plantuml-src`, never
  `xml-stylesheet`)) and maintains SVG files other tools produce. The
  profile holds for the file opened directly and for its text inlined into
  an HTML page (Task 210.110, owner decision 2026-12-01): an unprefixed
  element of a non-SVG namespace is rejected (rule `foreign-element`;
  prefixed editor data stays accepted), `xlink:`/`xml:` attributes are
  checked by prefix as well as by namespace, every element named `style`
  is checked as CSS, a comment starting with `>`/`->` (rule `comment`) and
  an accepted processing instruction holding `>` are rejected, an SVG
  `title`/`desc`/`foreignObject` holds character data only (rule
  `html-integration-point`, closed in Task 220.100: every element,
  comment, CDATA section and processing instruction inside one, at any
  depth, is rejected, since HTML reads its content as HTML and a nested
  `title` opens RCDATA that ends at a `</title>` inside an XML comment),
  and an `href` holds no whitespace outside the base64 payload of an
  accepted `data:image/...;base64,` URL (rule `href`, Task 220.110: expat
  normalizes a literal TAB/LF/CR to a space, which HTML keeps and the URL
  parser strips, so `java<TAB>script:` was a relative reference to the
  check), and, as the general consequence of that normalization, no
  attribute value holds a literal TAB, LF or CR (rule
  `attribute-line-break`, Task 230.100: every element, every namespace,
  `xmlns` declarations included, read from the raw start tag via
  `_block.tag_end`, since a line break ends a CSS string in an inlined
  page; an `href` rule (c) checks is left to rule `href`, whose base64
  `data:image` payload exception is the only one); a namespace
  declaration, which expat does not report as an attribute but HTML reads
  as an ordinary one that CSS `attr()` can read, is checked like an
  attribute (Task 240.100: its value by the CSS rule, its prefix by the
  attribute names — no `xmlns:on…`, no `xmlns:` with a URL-loading
  attribute name, no `xmlns:href`, `xmlns:xlink` only for the XLink
  namespace — read from expat's namespace-declaration handler); the
  places where the two readings differ, the fragment-URL self-request and
  the remaining risk are named in `specmgr://svg/rules` section 4. Line numbers count `CRLF`,
  `CR` and `LF` as one line break each, as expat does
  (`_lines.line_breaks`, Task 210.120). Every rejection names the line
  of the caller's text (the `svg/models/v1/_lines.LineMap` of the
  composition steps, applied through `_errors.reported_lines`, with the
  byte index of the cause, so a cause after a block removed from the
  middle of a line names the line the block ends on) and fits the
  300-character `ValidateResult` cap with its fix whole
  (`_errors.MAX_MESSAGE_CHARS`). Model and parser at `svg/models/v1/` (`parse_svg`,
  `SvgDocument` — frontmatter, root `title`/`desc`, text set, no body —
  the `SvgParseError(AssertionError)` hierarchy, so every failure rides the
  shared `AssertionError` channels). Status vocabulary `draft`/`review`/
  `final` with the state machine `draft -> review`, `review -> draft`,
  `review -> final`, `final -> draft` (no terminal state). 8 tools in
  `svg/tools/`: `create_svg(content, title, id, language)` (a block in the
  content is discarded unread; the root `title` from the content or the
  `title` parameter), `adopt_svg(path, title, id, language)` (`create_svg`
  for a file, the source file never changed or moved; with an existing
  `id` it imports the file again — a regenerated image or a stored file
  whose block another tool removed — keeping id/path/file name, a fresh
  block (status `draft`, no `classification`) whenever the stored file does
  not parse, whatever the defect, so note its `status`/`classification`
  first — except a stored block written with a newer schema version, for
  which it writes nothing and returns the non-raising `ValidateResult` with
  the `written with a newer schema version` error (recognised structurally
  by the `SchemaVersionNewerError` of the version validator,
  `models/md/_util.is_schema_version_newer`, never by text; feat-326); a new
  language variant does not carry the EN title over; returns
  `AdoptSvgResult`),
  `parse_svg`, `list_svg`, `get_svg` (`raw=True` returns the body, with
  `offset`/`limit`/`numbered`), and `get_svg_example`/`get_svg_template`/
  `get_svg_schema`; 3 resources (`specmgr://svg/example`,
  `specmgr://svg/template`, the rulebook `specmgr://svg/rules`); 2 prompts
  (`create_svg`/`update_svg`). Dispatch-only (DEC
  36905d5b-8057-4294-8665-c7eed5534db0): no per-domain mutation tool.
  Documents live at `docs/svg/<lang>/<id[:2]>/<uuid>-<slug>.svg` under the
  shared `SPECMGR_DOCS_DIR` (no `SPECMGR_SVG_DIR`). In the registry
  (`general/tools/_domains.py`) directly after `set`, with
  `suffix=".svg"`, so every generic tool accepts `type="svg"` (EN and
  language variants) with its unchanged contract: `validate`
  (`full=False` a body, a block in it removed unread; `full=True` a stored
  file, a missing block `valid=False` with the `adopt_svg` pointer; no
  shape `ValueError`); `set_status`/`set_classification` rewrite the block
  only (`svg/tools/_write.recompose_stored`), the body stays
  byte-identical, a `classification` with `]]>` or a character XML 1.0
  does not allow, or one that makes the specmgr block exceed 64 KiB, is a
  `ValueError` before any file access (the exact block is checked again
  before the rewrite, for `set_status` too — feat-275 Task 250.110);
  `update`/`edit` address the body only (the text `get_svg(raw=True)`
  returns; a block inside the submitted content removed unread; a
  line-range splice `svg/tools/_splice.splice_svg_body` keeps every line
  outside the range; the new body composed and validated in full through
  `svg/tools/_write.compose_body` before the atomic replace); `delete`
  removes the one `.svg` file. The `repair` prompt routes a missing or
  invalid block to `adopt_svg(path, id=...)` on the stored file, never a
  hand edit (a body defect, more than one block and `id="specmgr"` on
  another element — which `adopt_svg` rejects — go through the raw-file
  loop), with one exception: a `version`-only defect (an error that names
  the field `version`, `field 'version'` — with
  `not a version in the schema history` a wrong, blank or non-string value,
  or `Found no version key` for a missing key, following
  `specmgr://schema-history/svg`; with `written with a newer schema version`
  only after the user, asked with the `question` tool, confirms a hand edit
  of the version (a newer SpecMgr: upgrade SpecMgr, touch nothing; unsure:
  change nothing); a `'version'` only in pydantic's `input_value` echo of
  the whole frontmatter does not count) is fixed by hand in the block,
  setting or adding only the `version:` line, never with `adopt_svg`, so
  `status` and `classification` are kept (feat-307, feat-326);
  `specmgr lint` lints `svg` with the suffix `.svg` (see the lint
  paragraph below); `specmgr://config` lists its base directory. The
  cross-domain consumers cover it: `SVG` is a reference tag
  (`list_references` scans an `svg` source's text set only, the root
  `title` and root `desc`, through `_references.source_reference_text`;
  an `SVG <uuid>` reference resolves to the root `title` and path; `set`
  items accept `SVG`, the tag alternation derived from the shared
  vocabulary `models/md/_reference_tags.py` and pinned by
  `tests/set/models/v1/test_items_tag_vocabulary.py`), the similarity
  corpus embeds the root `title`, the non-bookkeeping frontmatter and the
  root `desc` (a file that fails to parse, or is not UTF-8, is a failed
  hit embedded from the marker only), and the reference graph orders
  `svg` after `set` and colours the `SVG` stereotype `Plum` (the 16-entry
  palette). `svg` is one of the fourteen language-aware domains: a
  variant is a translated image at the EN source's file name;
  `list_languages` lists it (`_language_variants` reads each domain's
  registry `suffix`), and `check_translation_drift(type="svg")` compares
  no heading skeleton — it reports staleness (the two frontmatters'
  `updated`, each read from the side's block) and the `unparseable`
  finding for a side that fails to parse, never `missing`/`extra`/
  `reordered`; the `translate_artifact` prompt and `specmgr://i18n`
  (section 5.3) say what to translate in an image (root `title`, root
  `desc`, visible text; never the block, `id` attributes or the
  structure). `svg` is excluded from `test_i18n_all_domains.py` by design;
  its i18n and read-surface (REQ-011, nothing written) behaviour is pinned
  by `tests/svg/tools/test_i18n_read_surfaces_svg.py`. The host surface is
  the self-triggering OpenCode skill `specmgr-svg`
  (`.opencode/skill/specmgr-svg/SKILL.md`, the adopt flow: absolute path,
  `adopt_svg(path, title)` for a new file with the `question` tool for an
  unknown title, `adopt_svg(path, id=...)` to import again, `language`
  plus the EN id for a variant, a `ValidateResult` relayed verbatim, no
  file changed without consent, never commit) and the thin
  `/svg-adopt <path>` command (`.opencode/command/svg-adopt.md`, no
  dedicated subagent), pinned by `tests/opencode/test_skill_svg.py`. See
  `.specmgr/feat/feat-275-svg/README.md` for the full design.
  - **`general/`** — cross-cutting, non-domain-specific package:
    `general/tools/` (`mdformat`, formats a markdown file in place while
    preserving YAML frontmatter blocks; `update`, the generic whole-body
    *and* line-range replace for the whole-body domains — `type` is
    one of req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg, read-style
    `offset`/`limit` body-line coordinates (`offset` = 1-based first line,
    `limit` = count; omitted `limit` = through end of body, `0` = pure
    insert, `offset` `N+1` = append; strict validation, never clamped),
    `offset`/`limit` address the frontmatter-stripped body, never the raw
    on-disk `.md` file (the YAML frontmatter block is variable-length, so
    a raw file read's line numbers are never the same as body-line
    coordinates — the only safe source of coordinates is a
    `get_<d>(id, raw=True)` read, never a raw file read minus an assumed
    constant), and a success return of `UpdateResult` — `frontmatter`
    (the updated frontmatter only, no body) plus `snippet`, `None` in
    whole-body mode and, in range mode, the before/after window of the
    touched range (dropped lines numbered pre-splice, inserted lines
    numbered post-splice, up to 2 unchanged context lines per side),
    bounded by the touched range rather than the document size (the
    whole-body-equivalent `offset=1` + omitted-`limit` range returns
     `snippet=None` too; feat-153-off-by-n, GitHub issue #153, DEC
     19ff316b-cd11-41a7-a616-ffd84917da51),
    splice-then-validate-whole — and now with two non-raising failure
     channels (feat-170-update-edit-parse-failure, GitHub issue #170, DEC
     b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, case 4 of the DEC 519d1206
    non-raising-structured-result chain): on a target id whose only
    matching on-disk file fails to parse it returns the non-raising
    `ParseFailureResult` (`error`/`path`/`id`, the same parse defect as
    the domain's `list_<d>` failed row for the same file) instead of
    raising the domain's not-found error (a truly-absent id still
    raises), and a content-validation failure on the submitted new
    content (or, in range mode, on the spliced result) returns the
    non-raising `ValidateResult` (`valid=False`, single
    `errors[].message` capped at 300 chars exactly as the generic
    `validate` tool caps it, feat-110) instead of raising
    `AssertionError`/`pydantic.ValidationError` — `edit` (below) gains
    the same two channels for the post-edit result, and
    `set_status`/`set_classification` (below) gain the
    `ParseFailureResult` channel too — while every caller-usage
    `ValueError` (invalid id shape, unknown `type`, range-coordinate
     misuse, `edit`'s pre-dispatch OC-parity guards and stage-1 match
     guards) still raise — `set_status`'s out-of-vocabulary
     `InvalidStatusResult` (case 2 of the same chain, DEC
     b399f1ce-ed42-4929-b01c-7a57d18e8014) still runs pre-lock/pre-load
    (first), and nothing is written in any failure case; a fifth extension
     of the same chain (feat-204-create-error, GitHub issue #204, DEC
     f14f125e-eaad-4f4f-a6fd-3c931bed726e) gives every `create_<d>` tool (the
    15 whole-body domains) the non-raising `ValidateResult` for a
    content-validation failure of the caller-submitted body (nothing
    written), and every `parse_<d>` tool the same for an existing-but-broken
    file — `parse_<d>`'s `OSError`-family file-access errors from
    `Path.read_text()` and every caller-usage `ValueError`/`FileExistsError`
    (incl. `create_feat`'s guards, whose execution order relative to content
    validation is unchanged: a compound failure returns `ValidateResult`
    first, "first-in-execution-order wins") still raise;
     `set_status`'s second, post-load error surface (a sixth extension of
     the same chain, feat-108-fsm, GitHub issue #108, DEC
     a79608e4-88cd-498f-8ca1-445df4d04f92) enforces each whole-body domain's
     own `_STATUS_TRANSITIONS` state machine (next to its `_ALLOWED_STATUSES`
     in its own frontmatter module; the central `general/tools/_status_fsm.py`
     aggregation keyed to the `general/tools/_domains` registry, full-coverage
     import-time assert) post-load/pre-write, immediately after the
     unchanged-status no-op comparison, and a disallowed transition returns
     the non-raising `InvalidStatusTransitionResult` (current-state-relative
     sorted `allowed_values`; `[]` plus the terminal message form for a
     terminal current state; nothing written, `updated` not bumped) instead of
     writing, with the case-2 out-of-vocabulary `InvalidStatusResult` above
     still running pre-lock/pre-load first (unchanged);
    `_CAUGHT_EXCEPTIONS`/`_MAX_VALIDATE_ERROR_CHARS` are defined in
    `general/models/validate_result.py` and re-exported by
    `general/tools/validate.py` (their one source of truth); `edit`, the
    generic surgical exact-match
    string replacement of an existing document's frontmatter-stripped body
     across the whole-body domains (`type` is one of
     req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg; an explicit
     pre-dispatch `ValueError` for an unknown `type`, following the generic
     `validate` tool's precedent): `old_str` must match the on-disk body
    byte-exactly (no line-ending normalization), must be unique unless
    `replace_all`, then the *edited* body must still validate as a whole
    document — written to disk only if both stages pass, nothing written on
    any failure (the file stays byte-unchanged; an empty `new_str` is a
    pure deletion, legal iff the edited body validates); returns the
    updated frontmatter only (`updated` bumped), with an invalid `id` a
    `ValueError` before any file access (feat-159-edit, GitHub issue #159);
     `set_status`, the generic status change for the
     whole-body domains; `set_classification`, the generic free-text
     `classification` frontmatter field change for the whole-body
     domains only — `type` is one of req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg,
     bumping `updated` and leaving
    the body and every other frontmatter field untouched, with a
    blank/whitespace-only value clearing `classification` back to
    `None`/absent; `delete`, the generic type-dispatched hard-delete
     for the whole-body domains — `type` is one of
     req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg, and every one of these
     domains implements a `delete` adapter in that one tool (a future domain
    adds its own adapter there, never a per-domain `delete_<d>` tool),
    resolving by `id`, taking the domain's own lock, and returning the
    deleted path (an emptied shard or language directory is left in place —
    expected and harmless: git does not track empty directories, every read
    path treats it as no files, and pruning would race a concurrent
    `create_<d>` of a different id in the same shard, the locks being per id,
    not per shard; feat-245 Phase 180); `validate`, the generic, disk-free/id-free dry-run
     content validator for the same whole-body domains (`type` is one of
     req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg) — replacing
     the former per-domain `validate_<d>` tools
    (feat-81-83-validation, DEC 078bf395-0a5f-4afd-84f6-b7a2191a00e6);
    it is the one generic tool here whose entire surface is non-raising
    structured results: it never raises for a
    content-validation failure, always returning
    `{valid: bool, errors: list[{message: str}]}`, only raising
    `ValueError` for a `full`/content-shape mismatch or an unsupported
    `type` (the four generic mutation tools' non-raising branches, above,
    cover content-validation and existing-document-parse-failure only —
    their caller-usage `ValueError`s still raise); the one exception is a
    packaging error of SpecMgr itself, a packaged schema history that
    cannot be loaded, which raises a plain `RuntimeError` on every read and
    write channel, e.g. `validate`, `parse_<d>`, `get_<d>`, `list_<d>`,
    `create_<d>`, `update`, `edit`, `set_status`, `set_classification`, the
    schema tool and resource and `specmgr lint`, and is never reported as a
    document error (feat-326 Phase 190/200/210); `find_related`, the generic cross-domain semantic-similarity
    search for the documents most related to an existing document, given
     its `type`/`id`, across every whole-body domain, ranked by cosine
     similarity of local sentence
     embeddings (the `similarity` extra, `fastembed`/`bge-small`),
    excluding the source document itself; `find_similar_text`, the same
    ranking for a free-form `query` text (the pre-creation
    dedup/discovery companion of `find_related`). Both return up to
    `top_k` (default 10, validated 1..100) ranked `{type, id, title,
    status, path, score}` hit rows (an unparseable candidate appears with
    `id = null` and the `<failed to parse>` marker title/status), and
    both return the structured, non-raising `{available: false, reason,
    message}` result whenever the embedding feature is unavailable
    (`SPECMGR_SIMILARITY_DISABLED` present, or the backend/model fails to
    load) — the tools always register; availability is decided at call
    time (feat-134-related-artifact-similarity, DEC
    750842b2-aca4-4649-ba0c-855ec8e1f505). `list_references`, the generic,
    cross-domain cross-reference listing tool (feat-144-ref-artifact,
    GitHub issue #144) — takes a *source* document's `type` (one of
    req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg) + `id`,
    regex-scans the source's frontmatter-stripped body for `<TYPE>
    <id>` references (the shared reference-tag vocabulary of
    `models/md/_reference_tags.py`, one tag per doc type,
    GOL/PRB/QA/UC/REQ/RSK/DEC/VCR/SYSRS/TXT/SVG/SOP/TSK/SET/FEAT; a registry
    domain that is not a tag must opt out with a reason in the same module,
    and the opt-out list is empty, feat-326; case-insensitive tag,
    space/tab/dash separator, anywhere in a line; the UUID tags
    carry a canonical uuid id, while FEAT carries the full
    `feat-NNN-slug` id or the bare `feat-NNN` number), dedupes repeated
    occurrences (first-occurrence order), resolves each unique
    reference in its target domain (cache-backed), and returns a paged
    `PagedResult[ReferenceRow]` — one
    row per unique reference carrying `type`/`id`/`title` (the
    referenced document's H1)/`path` (resolved absolute file path); a
    reference that cannot be resolved on disk is a row with null
    `title`/`path` and the target domain's not-found message in
    `error` — it never raises; `max_results`/`offset` paging with the
    same clamp-not-error contract as every `list_*` tool (default 25,
    cap 100). It applies the same `_path_safety` guards: an invalid
    source `type`/`id` (path-injection attempt or wrong-format id) is
    a `ValueError` before any filesystem access, and a missing source
    raises the source domain's not-found error, identical to `get_<d>`.
    The OpenCode-native counterparts are the `ref-finder` subagent
    (`.opencode/agent/ref-finder.md`), the `/refs <type> <id>` command
    (`.opencode/command/refs.md`, `agent: ref-finder`), and the
    self-triggering `specmgr-refs` OpenCode Skill
    (`.opencode/skill/specmgr-refs/SKILL.md`, feat-152, GitHub issue
    #152) that routes single-document requests to `list_references`
    and codifies the graph/batch/reverse workflows and, since
    feat-207-reference-graph (GitHub issue #207), the rendered-diagram
    workflow (the skill's fifth row — the diagram phrasings route to the
    two `get_reference_*` tools below or the `specmgr diagram refs` CLI,
    the bare "show me the reference graph[, N levels deep]" phrasing
    stays with the multi-hop text row, and the new `/ref-graph <type>
    <id> [depth] [--reverse] [--no-feat] | all` command
    (`.opencode/command/ref-graph.md`, no dedicated subagent — the flow
    is the deterministic CLI itself) is its host surface).
    `get_reference_diagram` (feat-207-reference-graph Phase 120, REQ-004) —
    the read-only, id-based reference-graph diagram tool: renders one
    source document's reference neighbourhood as the deterministic
    PlantUML component diagram of the frozen `specmgr://reference-graph`
    rulebook — one node per artifact (label = the document title,
    truncated to the `SPECMGR_DIAGRAM_MAX_TITLE` label limit, default 40;
    a CR or LF in a label or title is emitted as the two-character `\n`
    escape, as in the UC renderer, feat-331),
    a stereotype + colour per artifact type (the frozen 16-entry palette),
    nodes grouped into per-domain curly `component "TYPE" { … }` domain
    groups, one label-free edge per unique reference (`{src} --> {dst}`,
    the referenced item carries the incoming arrow), every edge on a cycle
    (a self-loop or both endpoints in the same strongly connected component
    of size ≥ 2) drawn with the red label-free `-[#red]->` arrow, and every
    reference whose target cannot be resolved on disk drawn as a top-level
    `<<UNRESOLVED>>` node.
    `type` is the `_domains.py` `WholeBodyType` alias (all 15 whole-body
    domains) + `id`, with the rulebook
    §7 guard order: `validate_id` AND the `depth` 1..5 check (a plain
    `int`, default 1) are BOTH a `ValueError` before any filesystem
    access (for `type="feat"` the full `feat-NNN-slug` only — a bare
    `feat-NNN` is rejected, `list_feat` discovers the exact id); a missing
    source raises the source domain's own `XNotFoundError` (identical to
    `get_<d>`/`list_references`); an existing-but-broken source returns
    the non-raising `ParseFailureResult` (`error`/`path`/`id`, the `error`
    byte-identical to the domain's `list_<d>` failed row (DEC 9080b37c) for
    the 15 whole-body domains — time-qualified by DEC 3982712a for `feat`
    (`get_feat` the unconditional full-fidelity authority), case 3 of the
    DEC 519d1206 chain);
    `reverse` is additive
    (the forward expansion to `depth` plus the direct incoming edges,
    direct-only on the incoming side), `include_feat=False` drops every
    FEAT node except the explicitly requested source (then every edge
    touching a dropped node), and `title` overrides the diagram title
    (sanitized but never truncated; default the source's H1). It returns
    the PlantUML source itself (not a specmgr document).
    `get_reference_diagram_all` (Phase 120, REQ-005) — the registry-wide
    counterpart: no id guards, broken documents skipped (the render never
    fails for content), the same FEAT switch minus the source exception,
    title default `Reference Graph`; it never raises for content. Both
    are thin over the Phase 110 pure library (`general/models/
    reference_graph.py`'s frozen model + byte-stable renderer + iterative
    Tarjan SCC cycle marking, `general/tools/_reference_graph.py`'s
    builders, `general/tools/_diagram_config.py`'s
    `SPECMGR_DIAGRAM_MAX_TITLE` helper), and their CLI half is `specmgr
    diagram refs <type> <id> [--depth N] [--reverse] [--no-feat] [--title
    T] [--out diagrams/refs] [--check]` → `<id>.refs.puml`, and `specmgr
    diagram refs all [...]` → `reference-graph.puml` (Phase 130,
    `commands/diagram.py`'s second member — thin over these two tools,
    lazy import, needs the `mcp` extra, missing ⇒ exit 1; exit codes **0**
    written / no diff, **1** a `--check` diff (a missing file counts as
    differing) / missing `mcp` extra, **2** a usage-or-resolution error
    (wrong-format `type`/`id`/`depth` before any file access, a missing
    source, an existing-but-broken source — the parse error is reported,
    `all` combined with a source, `refs <type>` without an id); written
    artifacts carry no structure-only header, checker-clean by
    construction, and `specmgr plantuml-check` / `plantuml-encode` work on
    them unchanged).
    On a successful write, `set_status`, `set_classification`, and every
    per-domain `create_<d>` tool return the domain's frontmatter object
    only (no body) — small and bounded regardless of document size, unlike
    an append-only document's ever-growing body (feat-69-update-context);
    `update` is the deliberate exception to that
    frontmatter-only precedent — since feat-153-off-by-n (GitHub issue
    #153, DEC 19ff316b-cd11-41a7-a616-ffd84917da51) it returns the
    `UpdateResult` wrapper instead: the same per-domain frontmatter object
    under `frontmatter`, plus `snippet`, which is `None` in whole-body mode
    and, in range mode, the before/after window of the touched range
    (bounded by the touched range rather than the document size), so the
    "small and bounded" property now holds for the snippet via that
    bounded-by-touched-range contract. `general/resources/`
    (`specmgr://version` — the package version plus the installed
    `fastembed` version (or `null` when the `similarity` extra is missing,
    feat-134 Phase 7), `specmgr://config` — every domain's resolved base
    directory plus whether its `SPECMGR_*_DIR` env var is set (the
    env-var names/defaults it reports are registered in the top-level
    `biz.dfch.specmgr._envregistry`, see the note after the `plantuml/`
    paragraph — not in `general/tools/`, for the import-chain reason
    given there), and since
    feat-134 Phase 7 a static `similarity` section
    (`extra_installed`/`disabled`/`model_name`/`cache_dir`), plus since
    feat-185-uc-diagrams Phase 120 a static `plantuml` section
    (`jar`/`bin`/`url` each presence-only `{set: bool}` + `selected` —
    the first-set-wins source per rulebook §3.2, `"none"` when all unset;
    never a value of the three `SPECMGR_PLANTUML_*` vars), plus since
    feat-207-reference-graph Phase 120 a static `diagram` section
    (`SPECMGR_DIAGRAM_MAX_TITLE`: `set`/`valid`/`default` 40/`resolved` —
    `resolved` is the effective int label limit the diagram tools/CLI
    render with (40 when unset or set-but-invalid), the
    `base_dir`/`cache_dir` resolved-value precedent; never the raw env
    value),
    `specmgr://ears` — the EARS requirement-phrasing templates (feat-92),
    `specmgr://iso25010` — the ISO/IEC 25010:2023
    quality model, `specmgr://iso29148` — the ISO/IEC/IEEE 29148:2018
    four requirement specifications (`BRS`/`StRS`/`SyRS`/`SRS` — the
    closed set `req`'s `## Level` carries), `specmgr://dtais` — the DTAIS
    verification-method vocabulary VCR's `## Acceptance Criteria` depends
    on, kept here rather
    than under `vcr/resources/` since it is domain-knowledge other document
    types may also want to reference, `specmgr://rasci` — the generic
    RASCI responsibility-assignment framework, REQ-011; motivated by `sop`
      but not scoped to it, `specmgr://reference-graph` — the frozen
      reference-graph → PlantUML rulebook (the emission layout + 16-entry
      palette, the alias/label/truncation rules, the title override +
      defaults, the FEAT-exclusion + cycle + construction semantics, the
      CLI file layout; raw markdown passthrough, the `specmgr://uc/plantuml`
      style; feat-207-reference-graph, GitHub issue #207),
      `specmgr://schema-history/{type}` — the resource template serving
      each whole-body type's packaged schema history
      (`<domain>/data/<d>_schema_history.md`, `text/markdown`, verbatim,
      resolved through the type's frontmatter class and its
      `SCHEMA_HISTORY_FILE` in `general/resources/schema_history.py`; an
      unknown type is an error; no tool — every history-signature version
      error names the URI; feat-326-related-artifacts, DEC
      e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2), and
      `specmgr://harness-bundle` — the packaged harness bundle
      (`application/json`; the flat `specmgr harness-bundle` CLI command's
      own generated package file served verbatim, a fail-fast `json.loads`
      on every call — no model, the bundle has no schema of its own): the
      complete agent-driven install protocol in the top-level
      `instructions` field plus every `.opencode/{agent,command,skill}/`
      markdown file as a `{path, sha256, content}` entry in `files` — the
      agent's sole discoverable entry point for installing the published
      harness files into a fresh harness setup (no install CLI, no MCP
      prompt — OpenCode exposes no prompt surface to the agent;
      feat-167-mcp-lifecycle-commands-2 Phase 130, GitHub issue #167)),
      and `general/prompts/` (`compact_history` — rotates
      older `Recent Updates` entries out of any feature folder's `README.md`
      into a sibling `history.md`; `repair` (feat-150-mcp-lifecycle-commands,
      GitHub issue #150, Phase 1) — cross-cutting, takes `type` (one of the
      whole-body domains) plus an
      optional `id`, and narrates the host-native repair loop for a document
      that fails to parse: discover it via `get_<d>(id)`'s non-raising
      `ParseFailureResult`-shaped result (with an `id` — the result carries
      `error`, the parse-failure message, byte-identical to
      `list_<d>()`'s failed-row `error` for the same file (identical field
      path and cause, including the trailing pydantic documentation line —
      feat-162-doc-cache-exception-footer, GitHub issue #162), plus `path`, the
      absolute on-disk file; a truly absent id still raises the domain's
      not-found error;
      DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) or `list_<d>()`'s `<failed
      to parse>` failed row (without one), read the raw file with the host's
      own file-read tool
      (no specmgr MCP tool can return the raw content of a document that fails
      to parse, and the generic `update` (or `edit`) tool is structurally unable to repair
      one — its per-domain adapters re-parse the existing document before it
      can write anything and, for a broken one, return the non-raising
      `ParseFailureResult` instead of writing or raising (a truly-absent id
      still raises the domain's not-found error)),
      fix only what the enriched error addresses while preserving the
      frontmatter `id`/`created`/`status`/`version` byte-for-byte and leaving
      `updated` untouched (a repair is not an edit) — with one exception:
      an error that names the field `version` (`field 'version'`; a
      `'version'` only in pydantic's `input_value` echo of the whole
      frontmatter does not count), branched on its signature, never on the
      field alone (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2):
      `written with a newer schema version` stops and asks the user with the
      `question` tool whether a newer SpecMgr wrote the document (a newer
      SpecMgr: upgrade SpecMgr, touch nothing; a hand edit of the version:
      set only the `version:` line to the value the error names; unsure:
      change nothing); `not a version in the schema history` follows
      `specmgr://schema-history/<type>`: setting the `version:` line to the
      expected value the error names, or adding `version: '<expected>'` when
      the key is missing (for a missing or empty frontmatter, a `---`
      delimited frontmatter block holding it), validating, and converting
      the body only if that fails (`version` is
      the schema version of the document type, not a revision; feat-307);
      a body error about a section the schema does not know may come from
      a newer SpecMgr, so the agent asks before removing a section and
      never deletes a reference section only to make `validate` pass —
      loop the generic
      `validate` tool with `full=True` over the full raw text until green,
      write the repaired text back to the same path via the host's own
      file-write tool — never via `update` (or `edit`) — and then confirm the repair
      against the file as it now exists on disk with one more real
      `get_<d>(id)`/`list_<d>()` call, degrading to diagnose-only (report the
      error and the proposed fix, touch nothing) on a host without file
      read/write tools; the OpenCode-native counterparts are the
      `doc-repairer` subagent (`.opencode/agent/doc-repairer.md`), the
      `/repair <type> [id]` command (`.opencode/command/repair.md`,
      `agent: doc-repairer`), and the self-triggering `repair` OpenCode Skill
      (`.opencode/skill/repair/SKILL.md`, REQ-012) that defers to
       `doc-repairer` via the `task` tool when available). Every `get_<d>` tool for the whole-body
     domains additionally
     takes a `raw: bool = False` parameter — `raw=True` returns the
     frontmatter-stripped body text as-is (the text `update`'s
     `offset`/`limit` index into), with optional read-style `offset`/`limit`
     windowing of that raw read (raw-only; out-of-range values clamp, never
     error) and an optional `numbered: bool = False` parameter
     (feat-153-off-by-n, GitHub issue #153, DEC
     19ff316b-cd11-41a7-a616-ffd84917da51; raw-only — combining `numbered`
     with `raw=False` raises `ValueError`, like `offset`/`limit`) — when
     `numbered=True`, every returned body line is prefixed with its 1-based
     absolute body-line number in the `"<n>: "` form (plain decimal, no
     padding); windowed reads number from the clamped offset and never
     restart at 1 within a window, so a number seen in the output can be fed
     straight back into `update`'s `offset`; `numbered=False` output stays
     byte-identical to the plain `raw=True` text; and, per feat-150's
     precedent below, a numbered read of a document that exists but fails to
     parse still returns the `ParseFailureResult`, never numbered text.
     `get_<d>` for the 15 whole-body domains
    (`req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`sop`/`feat`/`vcr`/`sysrs`/`txt`/`set`/`svg`)
    additionally returns a structured, non-raising
    `ParseFailureResult` (`general/models/parse_failure_result.py`;
    `error`/`path`/`id`) for a document that exists but fails to parse,
    instead of raising the domain's not-found error — its `error` text
    is byte-identical to that domain's `list_<d>` failed-row
    `error` for the same file (identical field path and cause, including the trailing
    pydantic documentation line —
    feat-162-doc-cache-exception-footer, GitHub issue #162), and `raw=True` on a broken document still
    returns the result (never a raw `str`); a healthy document's shape and every other outcome
    are unchanged (feat-150-mcp-lifecycle-commands Phase 1a, DEC
    9080b37c-82b3-4f63-81f1-79641d0bf14c — the third extension of the
    DEC 519d1206 client-side-`isError`-truncation workaround chain after
     `validate` and `set_status`'s invalid-status case). `get_<d>` (every
     domain), `update`, and
    `set_status` apply the same `general/tools/_path_safety` guards `delete`
    already had (feat-38-39-41-43-44 Phase 4, extending feat-36-delete, DEC
    1af6787b-eaab-4e8f-888f-531c1e76c19d): validate `id` for path-injection/
    wrong-format before any filesystem access, and confine the resolved path
    to the domain's own base directory after resolution.
   The `general/` package also owns the i18n machinery of the fourteen
   language-aware domains (feat-197-i18n, DEC 38efdb66; the full
   description is the `feat-197-i18n` paragraph below): the optional
   `language: str = "en"` parameter of `update`/`edit`/`set_status`/
   `set_classification`/`delete` (validated by `_path_safety.assert_language`
   and `_language_guard`, dispatched through each tool's
    `_LANGUAGE_ADAPTERS`; `feat` is permanently rejected with the
    "always English" wording), `list_languages` and
   `check_translation_drift` (read-only), the `translate_artifact` prompt,
   `specmgr://i18n` and `specmgr://i18n/headings/{language}`, and the
   `heading_table` loader over `general/data/headings/<language>.json`.

**Models location**:
the rule is domain-first — every document type keeps its schema inside
its own domain package (`<domain>/models/vN/`); building a new document
type requires no edit to this paragraph. Top-level `models/` therefore
holds only shared cross-domain modules —
`iso25010.py`, `md/` (markdown-section building blocks), and
`version_info.py` — don't assume any doc type's schema lives there.
A third, non-model top-level package also exists: **`plantuml/`**
(feat-185-uc-diagrams Phase 110, DEC
7a626b12-b189-4561-a51d-ffb2e9e193b4) — the cross-cutting, **import-free**
(no `biz.dfch.specmgr.*` imports anywhere in it; the dependency direction
is always specmgr-domain → `plantuml`, never the reverse — e.g.
`uc/models/v2/renderer.py` imports the shared UNATTRIBUTED marker constant
from `plantuml/structure.py`) and **stdlib-only** (no new dependency or
extra) PlantUML support library: `encode.py` (the classic URL text
encoder — the `SoWkI…` form, rulebook §5.1), `structure.py` (the two-mode structure checker + the shared
marker constant — its declaration grammar since the 2026-10-10 amendment
(feat-207-reference-graph Phase 100) also includes the `component`
keyword and a bracketed `as` alias `[<no whitespace, no brackets>]`,
recorded in the declared set UNBRACKETED, with `_strip_operand` unwrapping
a fully-bracketed token so declaration and edge operands compare
identically — the dated note lives in the UC rulebook §6.1; `-[#red]->`
and `skinparam` lines are outside the frozen line grammar and silently
accepted), `backends.py` (jar/bin local backends, incl. the crash
detection on the raw byte stream), `url.py` (the single-endpoint `/svg/`
matrix classifier — the frozen §5.2 rows incl. the recognised
200+crash-page INVALID row (the known 1.2026.8 self-message/note-left shape
bug; amended 2026-10-06)), and `chain.py` (the strict first-set-wins,
no-fall-through validation chain over exactly three env vars + the
non-raising result model). It is deliberately extractable but not a separate
 PyPI library, and nothing in it registers with the MCP server itself — the
 wrapping diagram tools/resources live in the `uc` domain (see the `uc/`
 bullet above, feat-185-uc-diagrams Phase 120) and the reference-graph
 ones in `general/` (feat-207-reference-graph Phases 120/130, see the
 `general/` bullet above).

A top-level **private module** also exists:
`biz.dfch.specmgr/_envregistry.py` (sibling of the top-level private
`_paths.py`; feat-208-env-var, GitHub issue #208) — the single source of
truth for every environment variable the package reads: name, default
(or presence-based, no default), description, owner, the `server.json`
manifest's `format`/`choices`, and the `empty_falls_back_to_default` flag.
Its `get`/`get_with_default` accessors read the process environment at
call time (presence-based vars via `get`, default-carrying vars via
`get_with_default`; the four flagged empty-fallback vars are the three
base-dir vars plus `FASTEMBED_CACHE_PATH`). It is stdlib-only and its
import graph is AST-pinned (mirroring `plantuml/`'s import-free pin)
because `cli.py`/`commands/mcp.py` import it at module level in a
`[cli]`-only install — the originally drafted `general/tools/` home is
rejected precisely because `general/tools/__init__.py` eagerly imports all
14 `@mcp.tool()` modules (→ `server` → third-party `mcp`), which would
crash every CLI command in a `[cli]`-only install; do not move it there.
Registration happens at import time of each owning module (the ten
modules; the plantuml trio via its uc-domain consumer
`uc/tools/validate_plantuml.py` since `plantuml/` is import-free;
`SPECMGR_TESTS_NO_DOTENV`'s name sourced from `cli.NO_DOTENV_SENTINEL`,
which stays the authority). Every read site in `src/` (except the
`plantuml/` carve-out and the three hosting-platform probes in
`commands/mcp.py`, both documented out of scope) goes through the
accessors; the three Typer MCP option defaults are sourced from the
registry records. The registry-anchored drift tests:
`tests/test_envregistry_completeness.py` (read-site ↔ registry
completeness), `tests/test_envregistry_coverage.py` (registry ↔ README
"Environment Variables" section + `server.json` fidelity, incl. the Typer
default check), the shared read-site scanner `tests/_env_scan.py` (feat-
126's drift test runs on it too, on the registry-aware discovery pattern),
and the `specmgr://config` golden at `tests/fixtures/config-golden/`
(byte-identity across the migration).

A second top-level **private module**, `biz.dfch.specmgr/_textio.py`
(feat-331-line-endings, GitHub issue #331), holds `write_text_lf(path,
text)`, the only way code in `src/` writes text: it turns every `\r\n` and
lone `\r` into `\n`, encodes the whole text as UTF-8 before the file is
opened and writes it with `Path.write_bytes`, so every written file has LF
line endings on every platform and an encoding failure (a lone surrogate,
which `validate` accepts) raises `UnicodeEncodeError` before the file is
opened: an existing file keeps its bytes and a create writes no document.
A writer must encode before it creates a directory whose leftover would
change a later call, as `feat`'s `write_feat_file` does for the
`<base>/<id>/` folder (a leftover empty folder would make a retry with the
same id fail with `FileExistsError`); a directory whose leftover is harmless
may be created first, such as the shard directory of a sharded domain's
create or the output directory of a CLI command. It is stdlib-only for the
same `[cli]`-only reason as
`_envregistry` (the CLI commands call it); `plantuml/` stays import-free and
writes binary only. Binary data is written with `write_bytes`; stderr output
uses `typer.echo(err=True)`, `print(file=sys.stderr)` or
`sys.stderr.write(...)`. The AST guard
`tests/test_text_write_guard.py` is a lint for the text-write forms a
contributor would plausibly type, not a proof that every text write goes
through the helper: a scan of names cannot decide which bytes reach the
disk, and `tests/test_textio.py` and `tests/test_line_endings_e2e.py` prove
the behaviour. Its module docstring is the authoritative statement of the
rules; this paragraph summarizes it. A form the rules do not name is outside
the guard's contract and is no defect of the guard: do not extend the guard
for a form that `src/` does not hold, and do not report such a form as a
review finding. The guard scans `src/` (imports resolved) and fails
on any `.write_text(...)` call, a text-mode `open`/`builtins.open`/`io.open`/
`codecs.open`/`os.fdopen` or `gzip.open`/`bz2.open`/`lzma.open` (mode
second), a text-mode `.open(...)` (mode first, the `Path.open` signature;
for a receiver an import binds whose first argument is a literal file name,
the second argument too; `os.open`, `tarfile.open`, `webbrowser.open`,
`shelve.open`, `dbm.open` and `wave.open` pass, since they give no text
handle of Python's `io` layer, but only when an import of that module binds
the receiver or name,
such as `import tarfile as t` or `from os import open`; a local variable of
the same name, `tarfile = Path("x")`, is read as `Path.open`; likewise every
dotted name of these rules, `gzip.open`, `io.TextIOWrapper` or
`tempfile.NamedTemporaryFile` included, matches only when an import binds its
root name, while the bare builtin `open` needs none), a text-mode `tempfile` file, `print(file=...)` other than
stdout/stderr, and any `io.TextIOWrapper` call. A mode that is not a literal
fails closed; a literal holding a character outside `rwxabt+U` is no mode:
for the `open`-style and `tempfile` callables an invalid mode raises
`ValueError` before anything is written, and in the first position of
`.open(...)` such a literal (`zipfile`'s `.open("data.txt")`) is read as a
file name or URL, so the call counts as a read. No module is exempt
(`_textio.py` passes because it writes bytes). Outside the contract, not
flagged (examples; the docstring lists more):
`path.write_bytes(text.encode("utf-8"))`, which writes no CRLF but skips the
helper, so a `\r` in the text reaches the disk; `os.open` without
`os.O_BINARY`, which on Windows gives a descriptor in the text mode of the C
runtime, so `os.write` to it translates every `\n` (the guard does not read
the flags; `tempfile.mkstemp(text=True)` is the same case); a function of
another package that takes a path and writes the text file itself, such as
`frontmatter.dump(post, path)`; `logging.FileHandler` (log files are not
specmgr documents) and rebinding or indirection (`o = open; o(p, "w")`,
`wt = Path.write_text; wt(p, t)`, `getattr(p, "write_text")(t)`,
`functools.partial(open, mode="w")(p)`, and a name bound by an import and
rebound later, `import os` then `os = Path("x")`, which still resolves
through the import; the import map is module-wide, so a rebinding inside a
function or class body is not seen either), and a file literally named like a read mode
(`fsspec.open("r", "w")`, read as a read). Flagged although harmless:
`gzip.open("x.gz", "w")` (a plain `"w"` is binary for `gzip`/`bz2`/`lzma`;
write `"wb"`). `tests/test_textio.py` pins the bytes
and the stdlib-only import graph, `tests/test_line_endings_e2e.py` the bytes
on disk after the tools and commands. The `svg` writer keeps its temporary
file plus `os.replace`; only the temporary file is written through the
helper. See `.specmgr/conventions.md` ("Writing Files").

`server.py`'s own module docstring is the single most authoritative,
currently-maintained list of every resource/tool/prompt this MCP server
registers — read it before consulting this file for specifics, and update
it whenever you add/remove/rename a resource, tool, or prompt.
`docs/MCP.md` is the auto-generated (via `specmgr mcp-docs`), user-facing
mirror of that same registration and must never be hand-edited.

Still genuinely missing / not yet done (don't assume otherwise):
- No `ac` (Acceptance Criteria) domain exists yet, despite `server.py`'s
  docstring already reserving a spot for it ("... and later `ac`") — the
   convention for adding it (or any future domain) is fixed by DEC
   36905d5b-8057-4294-8665-c7eed5534db0, refined by DEC
   c4efbde6-fd19-4aa8-8668-95316ed62dcc: first register the domain's name
  in `general/tools/_domains.py`'s `WHOLE_BODY_DOMAINS` once (in canonical
  position), then one dispatch entry to each of the two generic tools in
   `general/tools/` (`update`'s `type`, `set_status`'s `type`), one `delete`
   adapter in the generic `delete` tool, one `edit` adapter in the generic
   `edit` tool, one `_STATUS_TRANSITIONS` table of its own in its
   `models/<v>/frontmatter.py` (next to its `_ALLOWED_STATUSES`) and its
   registration into `general/tools/_status_fsm.py`'s
   `_STATUS_TRANSITIONS_BY_TYPE` aggregation — whose full-coverage
   import-time assert fails loudly if the table or its registration is
    missing (feat-108-fsm, GitHub issue #108, DEC
    a79608e4-88cd-498f-8ca1-445df4d04f92), plus a `raw` parameter on the new
  `get_<d>` tool — not new `update_<d>`/`set_status_<d>`/`delete_<d>` tools.

`feat-27-validation` (closed 2026-09-01, GitHub issue #27, subsuming feat-7's
Task 0.29) made every `parse_<d>`/`create_<d>`/`validate_<d>` tool's and the
generic `update`/`set_status` tools' `AssertionError`/`pydantic.ValidationError`/
`yaml.YAMLError` messages actionable: each now carries a document-relative
field path, a 1-based line reference into the mdformat-normalized body, and a
cause/fix hint (e.g. a bare `<word>` token parsed as raw HTML, or a `+`/`-`/`*`-
prefixed line starting a stray CommonMark list), with domain + tool + channel
context prepended by the shared `models/md/_errors.wrap_tool_errors` wrapper —
same exception types throughout, messages only (no new exception types).

`feat-307-per-type-schema-version` (GitHub issue #307, DEC
c9bd618f-8cf6-4edf-a759-fd81da4c4919, amending DEC
bc5e18ad-6bbf-4265-bae4-3e34984a2d29) made the frontmatter `version` the
**schema version of the document type**, never a revision of the document;
`feat-326-related-artifacts` (GitHub issue #326, DEC
e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC c9bd618f) replaced its
exact check with a rule over the schema history. Each of the 15
`<Type>Frontmatter` classes declares its current `SCHEMA_VERSION` explicitly
through `models/md/_util.checked_schema_version` (grammar
`<major>.<minor>.0`, no patch level; its major checked at import against the
type's `SCHEMA_COMMENT_VERSION`, `vN`) and names its packaged schema history
in `SCHEMA_HISTORY_FILE` (`<domain>/data/<d>_schema_history.md`, loaded
lazily and cached by `models/md/schema_history.py`, served by the
`specmgr://schema-history/{type}` resource template); it redeclares
`version` with `SCHEMA_VERSION` as default, and the JSON schema lists the
accepted versions as the `enum` of `version` (every generated schema also
lists `version` in `required`). On read (`parse_frontmatter` passes the read
context) the accepted versions are exactly the history entries of the
current major, `SCHEMA_VERSION` the newest of them. Every other value fails
validation on every channel with one of two frozen signatures (the exact
texts are in the DEC), always an error of the field `version`
(`field 'version'`): `written with a newer schema version` for a major or
minor higher than any accepted version (raised as
`models/md/_util.SchemaVersionNewerError`, a `ValueError` subclass that
`is_schema_version_newer` finds in the exception chain, so `specmgr lint`
and `adopt_svg` recognise the case structurally), and
`not a version in the schema history` (with the expected version and
`specmgr://schema-history/<type>`) for a missing key
(`Found no version key`; on read a `model_validator(mode="before")` puts a
private marker under it, so a missing key never masks the other field errors
and the marker never reaches a model), a missing or empty frontmatter
(`Found no frontmatter`), a blank, non-string or malformed value, an older
major or an unlisted version. Every place that gives version or repair
advice branches on the signature, never on `field 'version'` alone: the
newer one stops and asks the user with the `question` tool whether a newer
SpecMgr wrote the document (upgrade SpecMgr and touch nothing; a hand edit:
set only the `version:` line to the current version; unsure: change
nothing), the history one follows the schema history (set only the
`version:` line, `validate(full=True)`, convert the body only if that
fails); a body error about an unknown section may come from a newer SpecMgr,
so no route deletes a reference section only to make `validate` pass. The
svg repair route keys on `field 'version'`, never on a `'version'` in
pydantic's `input_value` echo of the whole frontmatter. Every SpecMgr write
writes `SCHEMA_VERSION` whatever the frontmatter object holds, so an older
accepted version moves to the current one on the next write, and the write
tools also return that version (`update`, `edit`, `set_status`,
`set_classification`, `set_feat_id`, `adopt_svg`), while `set_status` with
an unchanged status writes nothing and returns the stored one. There is no
migration tool: a broken `version` is fixed by hand (only that line), which
is the one frontmatter exception the `repair` workflow and the req/prb
recovery flows allow; never bump `version` by hand. The former
`CURRENT_SCHEMA_VERSION`/`SCHEMA_MAJOR_VERSION`/`validate_schema_version()`
and feat-307's `schema_version_from_token` are gone.

`feat-99-list-item` (GitHub issue #99) added
`MarkdownListItem.single_line_text(self, *, expected: str) -> str`
(`models/md/markdown_list_item.py`): a shared guard that rejects a
soft-wrapped (CommonMark lazy-continuation) list item with an actionable
`AssertionError` (field path, 1-based line, an explicit "soft-wrapped/
lazy-continuation list items are not supported" cause, and a "join onto
one physical line" fix hint), called before a domain's own marker/pattern
regex ever runs against `.text`. Wired into every structurally-checked
`MarkdownListItem` subclass found across every `models/md` whole-body
domain: `tsk.TaskItem.checked`/`.description`, `feat.RequirementItem.
description` (`feat.AcceptanceCriterionItem.criterion_description` and
`feat.FeatTaskItem.task_description` are covered transitively via
`TaskItem.description`, no direct wiring needed),
`rsk.ThresholdItem.low`/`.high`/`.zone`, and `rsk.StrategyItem.strategy`.
Free-form list items (e.g. `req`'s `## Tags`) and anything whose own regex
already uses `re.DOTALL` (e.g. `rsk.QuadrantItem`/`MitigationItem`/
`StatusItem`) are unaffected and must not call this guard — see
`.specmgr/conventions.md`'s "Markdown Authoring (List Items Must Not
Soft-Wrap)" section for the full authoring/implementation convention.

`feat-253-md-line-offset` (GitHub issue #253) added the shared hand-off
helper `consume_leading_lines(text, count) -> (rest, consumed)`
(`models/md/_markdown.py`), and any `models/md` site that slices consumed
lines off a text and hands the re-normalized rest on must use it and
advance its line offset by the returned `consumed` delta (which includes
the blank separator line the re-normalization removes) -- or, where a site
already measures the text before and after the hand-off (the list branch of
`MarkdownStr.from_text`, by decision), an equivalent before/after
line-count delta -- never by its own `count`/`get_extent`, or every later
line reference and child `_line` is off by one per hand-off. A list item
passes its content offset (marker plus one space) as the keyword-only
`dedent`, so the notes of an item numbered 10 or higher are not re-rendered
as an indented code block (feat-288, GitHub issue #288).

`feat-286-md-parse-perf` (GitHub issue #286, DEC
3c744957-494c-4afe-8490-f28c867357d7) memoizes the engine's `mdformat`
renders, all in `models/md/_markdown.py`: `format_text` answers from a
process-wide, lock-guarded LRU that maps an input to the render computed from
that exact input (`_render_cache`, bounded by total characters,
`_RENDER_CACHE_MAX_CHARS`, 4 million by measurement; an input whose
render equals it is stored as its own value, an entry larger than the bound
is not stored). Nothing else is ever
cached and nothing about `mdformat` output is assumed -- it is not idempotent
(`- ***` → `- ---` → `---`, entities such as `&#13;`/`&#x2028;`), and a suffix
of normalized text is not always normalized. Everything else is the engine of
bd30f430 unchanged (preconditions `text == format_text(text)`,
`consume_leading_lines` renders the rest with `format_text`), so every result
and every error text is byte-identical to it by construction, whatever the
cache holds -- except the two deliberate feat-288 corrections (notes under a
list item numbered 10 or higher, and a multi-line HTML comment in a list item,
which keeps only its own indentation; DEC 3c744957 Updates). Frozen corpus,
CPU: 79.7 s → 70.2 s in total (1.14×), the
largest feature README 20.5 s → 16.3 s; no document slower. An earlier render-free hand-off
(line operations instead of a render, plus a known-normalized set) reached
5.5× but was withdrawn in Phase 131 after three reviews found inputs where it
changed results and made validity depend on cache contents; do not
reintroduce anything that trusts unrendered text or a render's output as
normalized. The structural fix (normalize and tokenize once, linear) is
GitHub issue #289.

Keep every `mdformat` call behind `format_text`: `mdformat.text` is called only
by `_markdown._render`, anywhere in `src/`.
`clear_normalization_cache()` empties the cache, for benchmarks and tests.

Three guards protect it:

- `tests/models/md/test_render_cache.py` checks the cache (bound, eviction,
  oversized entries, eight-thread accounting, results equal to an uncached
  render), scans `src/` (AST) so only `_markdown._render` calls
  `mdformat.text`, checks that `consume_leading_lines` with `dedent=0` equals
  its pre-fix definition (a case table, a fixed-seed property test, every
  hand-off of the corpus up to 10,000 bytes; since feat-288 a list-item
  hand-off of the corpus is compared with the pre-fix render of its dedented
  rest, and with the undedented pre-fix result, which the dedent does not
  change for any corpus hand-off), checks `dedent` on its own case table and a
  model-level property test of notes under wide markers, and parses whole
  documents -- among them the three reviews' inputs -- identically with a
  cold cache, a warm cache, a one-character bound and eight threads.
- `tests/test_parse_perf_golden.py` pins the parse results of all 50
  `tests/fixtures/parse-perf/` documents: per-node `_path`/`_line`/`_value`,
  plus 9 error messages. Its goldens are re-recorded only by a recorded
  decision.
- `tests/test_parse_perf_corpus.py` pins the corpus bytes.

`feat-107-doc-cache` (GitHub issue #107) added a process-local,
per-domain, content-hash-validated in-memory read cache
(`general/tools/_doc_cache.py`'s `DocCache` class, one module-level
singleton per domain in each domain's own `tools/_cache.py`, mirroring the
existing per-domain `threading.Lock` registries in `_lock.py`) for every
generic whole-body domain (`req`, `uc`, `tsk`, `qa`, `prb`, `gol`, `rsk`,
`dec`, `sop`, `feat`, `vcr`, `sysrs`, `txt`, `set`, `svg`), eliminating the redundant
markdown-it/Pydantic re-parsing cost `get_*`/`list_*` previously paid on
every single call against an unchanged file — the real fix for the
CPU-bound, GIL-holding bottleneck behind issue #107's reported timeouts
(the MCP SDK already thread-pools every sync tool call via
`anyio.to_thread.run_sync`, so a second thread pool would not have
helped). Wired into each domain's `read_<domain>`, `find_<domain>_path`'s
scan (via `general.tools._doc_paths.find_doc_path_by_id`'s `read_fn`/
`reconcile_fn` parameters), `list_<domain>`'s reconcile-on-scan, write-path
cache warming (`create_<domain>`, and the generic `update`/`set_status`/
`set_classification` tools), and cache invalidation (the generic `delete`
tool) — plus `feat`'s own bespoke integration (`feat/tools/_cache.py`,
since its hand-rolled `_paths.py`/`set_feat_id` never route through
`general.tools._doc_paths`), including `set_feat_id`'s cache-entry move
from the old path to the new one, hooked in only after `write_feat_file`
succeeds. The former architecture-decision-record domain is explicitly,
permanently excluded from this cache mechanism, since it was expected to
be phased out later and did not justify its own
independently-implemented cache module — see DEC
bfd76370-b59b-4d65-b550-a969f6c93c9d for the full rationale. That DEC
refines, not replaces, DEC 33c5ab08-ff58-4c73-8c32-23abaf3838e3's
"filesystem is the sole source of truth" invariant: every cache access
re-validates the file's current content hash before deciding whether to
skip re-parsing, so a stale entry is structurally impossible — it can only
ever cost one extra parse, never an incorrect result.

`feat-187-list-feat-timeout` (GitHub issue #187) fixed `list_feat`'s
cold-scan timeout (DEC 3982712a-a46b-4b2b-809f-9c6925a49b44) by adding two
additive, generic `DocCache` primitives in `general/tools/_doc_cache.py`
— `peek_preloaded(path, text)` (a valid stored result, document or
cacheable failure, or `None`, never parses, materializing like `read`'s
own hit branch) and `read_preloaded(path, text, parse_fn)` (hit/miss
semantics identical to `read`, just handed already-read `text`) — with
`read` itself refactored onto `read_preloaded` (behavior-preserving; the
pre-existing `test__doc_cache.py` suite, including the feat-162 footer
tests, needed no changes). Both primitives exist so a caller holding two
`DocCache` instances for the same domain (`feat`'s clean/dirty pair, see
the `feat/` bullet above) can resolve one file read against both stages
without a second, independent re-read of the same file — the same
single-read, TOCTOU-safe discipline `read` itself already established
(feat-107-doc-cache Phase 6, REQ-007), extended rather than re-derived.
The pre-existing feat-134 similarity warmup's own startup thread/gate
(`general.tools._similarity_search.start_similarity_warmup`) was retired
in the same feature: `general.tools._startup_warmup.start_startup_warmup`
is the new, single entry point `server.py`'s `_lifespan` calls, spawning
one daemon thread (`specmgr-startup-warmup`) that runs the `feat`
frontmatter phase, the `feat` full-parse phase, and then the unchanged
`warmup_similarity_cache()` body, in that order — `warmup_similarity_cache`
itself (its own availability-probe-first/crash-containment/never-raising
body, and the demand path it shares the cache with) is otherwise
unchanged; only the startup orchestration moved.

`feat-197-i18n` (GitHub issue #197, DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772)
added first-class **multi-language variants of the same artifact** for the
**fourteen** i18n-eligible whole-body domains `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/
`rsk`/`dec`/`sop`/`vcr`/`sysrs`/`txt`/`set`/`svg` (`general/tools/_language_guard.
LANGUAGE_AWARE_DOMAINS`, derived from the shared domain registry). Every
language — English included — is a sharded `docs/{type}/{language}/<id[:2]>/`
directory (feat-245-shard-docs, refining this DEC's item 1: the flat-EN
special case is retired, the uniform layout holds for every language)
holding the variant under the EN source's **exact basename** in its own
shard dir (the slug always derives from the EN title, never a translated
one), with the **same `id`** and the identical frontmatter/body schema — the
language lives in the file's location only, there is no `language`
frontmatter field. **`feat` is permanently excluded**
(REQ-002, ACC-002): no `feat` tool, resource or prompt
has a `language` parameter, no `{language}` path convention reaches `feat`'s
folder-per-document addressing, and a `language` that
reaches a generic tool with `type="feat"` is rejected with the
permanent "`feat` documents are always English" wording
(`_language_guard.guard_language`/`assert_language_aware_type`). The surface:

- **`language: str = "en"`** — an optional last parameter of `get_<d>`/
  `list_<d>` (single language per call, deliberately no "all languages"
  mode; `list_<d>(language="de")` lists only the `de` variants), of
  `create_<d>` (which gains an `id` parameter too: a non-default language
  *requires* the EN source's shared `id` — the EN source must exist, the
  variant is never overwritten, it starts as a fresh `draft`/`open`
  document — and an `id` is *forbidden* for EN, so EN create is
  byte-identical), and of the five generic tools `update`/`edit`/
  `set_status`/`set_classification`/`delete` (the two-table dispatch keeps
  the EN path literally untouched: `_ADAPTERS` for the default language,
  `_LANGUAGE_ADAPTERS` for a variant, an import-time assert pinning it to
  `LANGUAGE_AWARE_DOMAINS`). Omitted or `"en"` is byte-identical to the
  pre-i18n behavior; `validate` and `parse_<d>` gained no parameter
  (`validate` stays canonical/EN-only, `parse_<d>` derives the language from
  the file's position under the base directory).
- **Path safety (REQ-008, ACC-013)** — `general/tools/_path_safety.
  assert_language` fullmatches `^[a-z]{2}$` before any filesystem access, in
  the same position as `id`; the set is open at the guard and closed by the
  heading tables (a shape-valid code without a table fails at parse/write
  time with an actionable error). `_doc_paths.doc_base_dir`/
  `ensure_doc_base_dir` take the language; `language_for_doc_path`,
  `iter_doc_paths_all_languages` and `iter_language_dirs` are the other
  language-aware path primitives, per-domain `<d>_lock_key(id, language)`
  gives each language its own lock, and `DocCache` needed no change (its
  entries are keyed by the resolved `Path`, so languages of one id never
  collide).
- **Heading-mapping table (REQ-004/005)** — one flat JSON object per language
  (`<translated heading> -> <canonical English heading>`) in
  `general/data/headings/<language>.json` (packaged data, `pyproject.toml`
  glob `data/headings/*.json`), loaded lazily by `general/models/
  heading_table.py` (`load_heading_table`, `resolve_heading_table`; rejects
  non-pairwise-distinct values and a missing file). A fence-aware
  `normalize_heading_lines` pre-pass at each domain's `parse_<d>` boundary
  rewrites translated headings to canonical English before the unchanged
  `models/md` engine runs, so the parsed model is the canonical document
  (ACC-011) while the file keeps its translation. The table's domain is
  closed and model-derived (fixed-text heading aliases only); data-carrying
  headings and every closed-vocabulary/schema-constant token (REQ-010:
  `status`/`classification`, RSK `Strategy`/`Probability`/`Impact`, VCR
  `Coverage`/`AC-NNN (Method)`, `Option N:`/`Step N:`/`Extension N.`, SOP
  lifecycle, `[ ]`/`[x]`, cross-reference tags, `sysrs`' H1 prefix) are never
  translated, and `prb`'s `problem_statement` is an explicit English
  exemption. **To add a language, add `general/data/headings/<language>.json`
  — no code or guard change** — covering exactly the model-derived heading
  set (identity entries such as `"Description": "Description"` are allowed);
  `tests/general/models/test_heading_table_drift.py` runs on every
  shipped table and names what is missing or surplus, and rejects a
  duplicate key in the raw file (naming the key and every canonical heading
  mapped to it), a non-NFC key, a key containing U+00A0, U+202F or
  U+2019 (feat-298), and a key that breaks its language's own key rule
  (`_LANGUAGE_FORBIDDEN_KEY_CHARACTERS`, checked by `language_key_failures`:
  a `de.json` key holds no U+00DF or U+1E9E; the German fixed-text
  headings the table maps use "ss", and a free heading in a `txt` body or
  a `set` `## Description` needs no table entry, so a free heading with
  `ß` is accepted (in a `set`, a free heading that equals a
  table key is read as its canonical heading); feat-349).
- **Tools** (`general/tools/`, read-only, deterministic, no LLM):
  `list_languages(type, id)` (REQ-012: the languages an artifact exists in,
  `en` first when the EN source exists, a broken variant listed with
  `parseable=False` rather than dropped) and `check_translation_drift(type,
  id, language, source_language="en")` (REQ-014: one non-raising
  `TranslationDriftResult` with structural drift — `missing`/`extra`/
  `reordered`/`unparseable` findings over a fence-aware heading skeleton of
  the raw bodies — *and* staleness — the source `updated` strictly newer than
  the variant's); both share `_language_variants.py`/the pure core
  `general/models/translation_drift.py` and reject `feat`.
- **Translation workflow (REQ-011)** — the MCP prompt `translate_artifact`
  (`general/prompts/`, args `type`/`id`/`language`/optional `source_language`;
  narration in `general/data/general_translate_artifact_instructions.md`), the
  static resource `specmgr://i18n` (layout, vocabulary, the per-domain
  never-translate list, `general/data/general_i18n.md`) and the resource
  template `specmgr://i18n/headings/{language}` (a language's table as JSON);
  no tool translates — translating is LLM judgment work around the
  deterministic tools above. OpenCode surfaces: the `translate-artifact` skill
  and `/translate <type> <id> <language> [source_language]`, the
  `translation-status` skill and `/translation-status <type> <id> [language]`
  (`.opencode/skill/`, `.opencode/command/`).
- **EN-only consumers (REQ-013, ACC-014)** — `find_related`/
  `find_similar_text`/`list_references`/`get_reference_diagram(_all)` gained
  nothing and never see a variant: under the uniform sharded layout
  (feat-245) `iter_doc_paths` is the per-language shard listing
  (`<lang-dir>/<2-hex>/*.md`), and the EN-only consumers call it rooted at
  the `en/` directory (the omitted-language base resolves to `en/`, never the
  domain root), so every hit and every resolved reference is the EN path by
  directory layout alone. Never root an EN-only scan at the domain directory
  or switch it to the all-languages union —
  `tests/general/tools/test_i18n_en_only_consumers.py` fails if you do.

The tests: `tests/general/tools/test_i18n_all_domains.py` (the thirteen markdown
language-aware domains; `svg` is covered by `tests/svg/tools/test_i18n_read_surfaces_svg.py`),
`tests/dec/tools/test_i18n_*.py` (the `dec` pilot, deep),
`test_i18n_feat_adr_exclusion.py` (the registered-surface regression for
ACC-002/ACC-015), `test_i18n_en_only_consumers.py`, `test_i18n_closed_
vocabulary.py`, `test_language_guard.py`, `test_list_languages.py`,
`test_check_translation_drift.py`, `test_i18n_fr_typography.py` (the `fr`
typography and key-spelling rules, feat-298), `test_i18n_de_spelling.py` (the `de`
spelling rule, feat-349), and the heading-table/drift tests under
`tests/general/models/`.

Don't assume any domain package exists beyond the
per-domain bullets in the Status section above (each with its respective
`tools`/`prompts`/`resources` sub-packages, per the exceptions noted
there), or anything in `general/resources/` beyond the `general/` package
bullet's own enumeration above — check first.

## Project Shape

- **Type**: Python library + optional CLI + optional MCP server, in one repo
- **Namespace**: `biz.dfch.specmgr` in `src/biz/dfch/specmgr/` — `biz`/`biz/dfch`
  are implicit namespace packages (no `__init__.py` in those two dirs; only the
  leaf `specmgr/` has one)
- **Package manager**: `uv` (not pip) — lockfile is committed, use `--frozen`
- **Python**: `requires-python = ">=3.11"` (3.11–3.14 tested in CI); local dev
  defaults to 3.14 via `.python-version` (minor only, `3.14`, so a host with
  another 3.14 patch release needs no managed-Python download), while every
  exact interpreter pin in CI and in the evals is `3.14.11` (feat-338) —
  separate settings, keep in sync intentionally, not by accident

## Development Artifacts (`.specmgr/`)

Per DEC e369ee2e-3353-4f92-991c-6367d76d832e ("Organize development
artifacts in `.specmgr` with feature-driven work units"), development
planning/progress artifacts live under `.specmgr/`, separate from published
documentation in `docs/`:

```
.specmgr/
└── feat/
    └── feat-NNN-slug/              # One folder per GitHub issue
        ├── README.md               # Feature plan + progress (mandatory)
        └── history.md              # Archived older "Recent Updates" entries (optional)
```

- **Naming convention**: `feat-NNN-slug`, where `NNN` is the GitHub issue
  number. Work started without an issue yet uses `feat-0-slug` (issue number
  `0`) until/unless an issue is later opened for it.
- **Single `README.md` per feature** combines the plan (requirements,
  acceptance criteria, scope, dependencies, design notes) and progress
  (current status, blockers, recent updates, decisions made) — there is no
  separate `progress.md`; status lives inline on each task line, edited in
  place rather than duplicated.
- **Template**: The canonical feature template/example is the packaged
  data behind the `get_feat_template` / `get_feat_example` MCP tools
  (`src/biz/dfch/specmgr/feat/data/`). There is no hand-copied
  `_template` file — copy the tools' output when starting a new
  feature folder. See feat-93 for the consolidation.
- **Frontmatter**: every feature `README.md` starts with a minimal YAML
  frontmatter block — `id` (the `feat-NNN-slug` folder name itself, not a
  generated UUID), `version` (the schema version of the `feat` document
  type, `1.0.0` — not a revision of the feature: never bumped by hand,
  written by SpecMgr, checked on read against the versions the `feat`
  schema history lists, `specmgr://schema-history/feat`; DEC
  c9bd618f-8cf6-4edf-a759-fd81da4c4919, amended by DEC
  e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2), `status`
  (`planning` | `progress` | `review` | `done`), and `created`/`updated`
  (full ISO 8601 date+time — `yyyy-MM-dd` + `T` or space + `HH:mm:ss.SSS` +
  `Z`/`±HH:mm`; the MCP writes the `T`-separated canonical form and both
  separators are accepted on read, DEC
  8c889262-152b-4b8e-ae2c-75371f7a9edf; `updated` bumped on every
  substantive edit). There is no
  separate `GitHub Issue` field/body-line: the issue number is the `NNN`
  infix already embedded in `id`/the folder name (`feat-NNN-slug`) — `0`
  means no issue yet — so it is never duplicated elsewhere in the file. See
  DEC e369ee2e-3353-4f92-991c-6367d76d832e's Option 1 for the full
  rationale.
- **`doc/` has been migrated** into this structure — development planning docs
   now live in `.specmgr/feat/` with their respective feature folders.
- **No table-of-contents generation for `.specmgr/` content** is wired into
  hooks or CI (the `specmgr lint` pre-commit hook, feat-218, does validate
  the feature `README.md` files by full parse — see the parseability
  paragraph ("The in-tree spec artifacts are checked for parseability")
  under "Developer Commands" below — but no TOC-equivalent generation step
  exists).
- **No live citations of feature-folder sibling files**: a feature folder may
  contain other local files beyond `README.md`/optional `history.md`
  (session transcripts, reference copies, templates, etc.), but nothing in
  `src/`, `tests/`, or `AGENTS.md` may cite them by path — anything needing
  a stable, live citation from code must be a proper specmgr artifact
  (normally its own DEC).
- **DEC vs. feature-level "Decisions Made" log**: a decision belongs in a
  full DEC (`docs/dec/`) if it's architecture/structure-level, affects more
  than one feature or the repo as a whole, or reverses/supersedes a previous
  DEC. It belongs in the feature's own "Decisions Made" log instead if it's
  scoped entirely to that feature's implementation details. When in doubt,
  write the DEC.
- Existing feature folders: do not enumerate them here — the list grows
  constantly and any copy kept in this file immediately drifts out of date.
  Use the `list_feat` MCP tool (or browse `.specmgr/feat/` directly) to see
  the current, authoritative set.

## Developer Commands

```bash
uv sync --all-extras                                                   # install deps
uv run --frozen --all-extras pre-commit install                        # one-time (from the main checkout): enable the pre-commit + pre-push + commit-msg hooks
scripts/check-commit-messages.sh origin/dev..HEAD                     # check commit messages of a range for a Co-authored-by Claude trailer (same check as CI, feat-297)
uv run --frozen --all-extras ruff format --check && uv run --frozen --all-extras ruff check  # lint (enforced)
uv run --frozen --all-extras pylint $(git ls-files '*.py')             # lint (advisory only; CI runs it with `|| true`)
uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60  # dead-code check (enforced)
uv run --frozen --all-extras reuse lint                                # license and copyright of every file, REUSE.toml (enforced, feat-318)
uv run --frozen --all-extras python scripts/check_notice.py            # NOTICE lists the direct runtime dependencies (enforced, feat-318)
uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=   # tests (parallel, pytest-xdist)
scripts/release.sh help                                            # staged release automation (SOP 98537416; README "Make a Release")
uv run --frozen python evals/agent-test/run.py --ref <commit> --oc-host <host>   # pre-release agent acceptance test in a container (repository-only, manual; evals/agent-test/README.md, feat-277; standard library only on the host, so no --all-extras)
# Post-merge feature bookkeeping on dev: SOP 1e6d965c (docs/sop/, active) -- verify the squash, record it in the plan, close out or defer
uv run --frozen --all-extras specmgr docs                              # regenerate docs/api/ + docs/GENERATED.md
uv run --frozen --all-extras specmgr harness-bundle                    # regenerate general/data/general_harness_bundle.json from .opencode/{agent,command,skill}/
uv run --frozen --all-extras specmgr unused-code                       # report unused code in src/ (same check as the vulture hook)
uv run --frozen --all-extras specmgr unused-code --test                # report symbols only referenced from tests/, never src/
uv run --frozen --all-extras specmgr version                           # run the CLI
```

### Using a different Python version

The project defaults to Python 3.14 (see `.python-version`). To use a different version (e.g., 3.12), add `--python X.Y` to **both** `uv sync` and `uv run` commands, and include `--all-extras` on the `uv run` call:

```bash
uv sync --all-extras --frozen --python 3.12
uv run --frozen --all-extras --python 3.12 specmgr docs
```

Without `--all-extras` on `uv run`, only base dependencies are installed, causing `ModuleNotFoundError` for CLI/MCP extras like `typer`.

`pylint` only sees files tracked by git (`git ls-files`) — new files must be
`git add`ed before it will lint them, both locally and in CI.

`pre-commit install` is one-time per clone (see `.pre-commit-config.yaml`) and
installs three hook types with no extra flag (`default_install_hook_types:
[pre-commit, pre-push, commit-msg]`, feat-240-full-corpus-lint and
feat-297-no-claude-co-author). At the pre-commit stage (every hook except the
first and the last one, via `default_stages: [pre-commit]`) it
runs `ruff format`/`ruff check`, `vulture`, a local `specmgr docs` hook
(scoped to `src/**/*.py` changes), a local `specmgr-docs-test-count` hook
(runs on every commit, since pre-commit never passes deleted files to a hook:
fails when the test-file count in `docs/GENERATED.md` is stale, via
`scripts/check_generated_test_count.py`), a local `specmgr harness-bundle` hook (scoped
to `.opencode/{agent,command,skill}/` markdown changes: regenerate the
packaged harness bundle
`src/biz/dfch/specmgr/general/data/general_harness_bundle.json` from the
repo-root `.opencode/` tree, then fail on diff), and the other doc/schema
drift checks, then the
full test suite (scoped to `src/**/*.py`/`tests/**/*.py` changes, run via
`pytest`/`pytest-xdist` in parallel, `-n auto`) and `specmgr coverage-badge`
last, before every commit, so a broken test or drift in
`docs/api/`/`docs/GENERATED.md`/
`src/biz/dfch/specmgr/general/data/general_harness_bundle.json` gets caught
locally
instead of failing later in CI. The local `specmgr lint` hook (feat-218)
lints the staged in-tree spec artifacts (the feature README.md files under
`.specmgr/feat/` and the documents under `docs/{type}/`, selected by the
anchored pattern `^(\.specmgr/feat/[^/]+/README\.md|docs/[^/]+/.+\.md|docs/svg/.+\.svg)$` —
an open-depth docs match so misplaced depths are selected for the placement
validator and non-domain dirs are selected and then skipped; the `.svg`
alternative is anchored to `docs/svg/` only, so a `.svg` asset in any other
folder is never selected, feat-275-svg) with the
`specmgr lint` full-parse gate, plus the sharded-layout placement check
(missing language dir, missing shard dir, non-hex shard, or deeper than one
shard level is a blocking layout violation — exit 2, naming the correct
path), and is placed ahead of the `pytest` hook. It is the config's first `pass_filenames: true` hook (every other
local hook takes no file list) and runs with `require_serial: true`, so the
staged files are linted by one process with one ordered summary (a staged
list longer than the OS argument-length limit is still split into sequential
invocations, each with its own summary). It parses the working-tree file
contents, not the git index: a partially staged file is checked as it exists
on disk (accepted and documented). A commit that stages only files the
pattern matches but the command skips (e.g. `docs/appendix/*.md`)
passes with a 0-linted summary.
The `pytest` hook is deliberately ordered
last (not right after `vulture`) so every faster check fails fast first;
running the suite in parallel also cut its own wall time from 9-11 minutes
(serial `coverage run -m unittest discover`) to roughly a minute measured on
the primary dev machine. `specmgr coverage-badge` must stay immediately
after it, since it reads the `.coverage` data `pytest-cov` just produced.
(DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: "Enforce doc generation/lint/tests
locally via pre-commit hook, not just CI") If a commit is blocked by a dangling
or stale `INSTALL_PYTHON` pointer in the shared `.git/hooks/pre-commit` (e.g. it
points at a deleted worktree venv and the hook aborts with `` `pre-commit` not
found ``), treat this as a true error and stop — do not attempt auto-repair from
within a worktree; ask the user to re-run
`uv run --frozen --all-extras pre-commit install` in the main repo
(`~/src/biz.dfch.SpecMgr`, the `dev` branch) to restore the canonical
pointer. The same holds for `.git/hooks/pre-push`, which carries the
same pointer: a stale one breaks every push, to any branch, until the reinstall
from the main checkout; `git push --no-verify` is the emergency bypass. The same
holds for `.git/hooks/commit-msg` (a stale pointer breaks every commit).

Four pre-commit-stage hooks directly after `no-claude-co-author` keep the
license information complete (feat-318-reuse, GitHub issue #318, DEC
c7fd27ef-9d7c-4416-a3b8-08718c507a3c): `reuse-lint-file` runs `reuse
lint-file` over the staged files (`pass_filenames: true`), so every staged
file needs license and copyright information, from its own SPDX header or
from an annotation in the hand-written `REUSE.toml`, and an untracked
scratch file never blocks a commit; `reuse-lint` runs the full `reuse lint`
when `REUSE.toml` or `LICENSES/` change, and it reads the working tree, so an
untracked file without license information fails it (remove or ignore that
file, or annotate it); `check-notice` runs `scripts/check_notice.py` (with
`--all-extras`) when `pyproject.toml`, `uv.lock`, `NOTICE` or the script
change: `NOTICE` must have exactly one entry per direct runtime dependency
(the package's own entry in `uv.lock`: the base dependencies plus the
`cli`/`mcp`/`similarity` extras, direct only) whose `License:` equals the
license the installed package declares (`License-Expression`, else a plain
SPDX `License`, else one mapped classifier); `license-headers` (feat-322,
next paragraph) runs `scripts/check_license_headers.py` over every staged
`.py` file. `reuse` is pinned in the `test`
extra. pre-commit never passes deleted files to a hook, so a commit that
only deletes a license text or `NOTICE` runs neither `reuse-lint` nor
`check-notice` (and `always_run` is no option for `reuse-lint`: untracked
files would then block every commit); CI's full checks are the authority
there. `REUSE.toml` annotates the project's own files with `precedence =
"override"` (many of them quote tags or copyright lines that are not theirs:
session transcripts, eval results, `NOTICE`, the ISO/IEC 25010 paraphrase),
the Python sources with `closest` (a file's own header decides, so the
`reuse spdx` listing has one license and one copyright entry per Python
file), and the third-party content last (the
Code of Conduct CC-BY-4.0, the adapted Structurizr text MIT, the harness
bundle `AGPL-3.0-only AND MIT`); a new top-level file or directory needs
an annotation. **Never run `reuse annotate` on `docs/` or `.specmgr/`**: it
writes a comment into the file, before the frontmatter or the H1, and the
specmgr document no longer parses.

The project license is **AGPL-3.0-only** (feat-322-license, GitHub issue
#322, DEC a19d1390-b71d-41f3-99a9-3dce605f81b1, amending DEC c7fd27ef), never
`-or-later`. Every tracked `.py` file starts (after a shebang line, if any)
with exactly these two lines, followed by a blank line whenever more
follows:

```python
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only
```

No further SPDX tag or copyright line may follow in the leading comment
block, and no GNU license notice text in the leading comments or the module
docstring. A new Python file, an empty `__init__.py` included, needs them; no
other file type gets a header (`REUSE.toml` covers them).
`LICENSES/AGPL-3.0-only.txt` is a byte copy of the root `LICENSE` (the FSF
text, not the reflowed text `reuse download` writes); change both together.
The one implementation of the header check is
`scripts/check_license_headers.py` (paths as arguments, one `path: problem`
line per problem, exit 1 on any; without a path it checks every tracked
`.py` file). The pre-commit-stage hook `license-headers` (directly after
`check-notice`, `pass_filenames: true`, `files: \.py$`) runs it over every
staged `.py` file, since `REUSE.toml`'s `**/*.py` annotation lets `reuse
lint-file` pass a Python file without a header and the `pytest` hook runs
only for `src/` and `tests/`. `tests/test_license_headers.py` imports the
same checker and pins the headers of every tracked `.py` file, the identity
of the two license files and the `pyproject.toml` license.

At the commit-msg stage exactly one hook runs, the first hook of the local
repo block, `no-claude-co-author` (feat-297-no-claude-co-author, GitHub issue
#297; `language: pygrep`, entry `^\s*co-authored-by:\s*claude`, `args:
[--ignore-case]`, `stages: [commit-msg]`): it rejects a commit message with a
`Co-authored-by: Claude ...` trailer line in any spelling or case (Git and
GitHub read trailer keys case-insensitively), and passes every other
co-author and every other mention of the word (`CLAUDE.md`, prose). Do not
add such a trailer to a commit message, and do not try to bypass the hook;
the per-user Claude Code setting `attribution.commit = ""` keeps the trailer
out in the first place. The same check runs server-side:
`scripts/check-commit-messages.sh <revision range>` runs the commit-msg hooks
of `.pre-commit-config.yaml` over the message of every commit in the range
(via `uv run --frozen --all-extras pre-commit`; prints `::error::` with short
SHA, subject and hook output per failing commit, then
`checked: N, failed: M`; exit 1 on any failure, an invalid range fails too),
and the workflow
`.github/workflows/commit-messages.yml` ("Commit messages") calls it on every
pull request (`base..head`) and on every push to `dev`/`main`
(`before..after`, or only the pushed commit for a new branch). The push check
covers the message of a squash-merge commit, which copies the branch commits'
messages and which the pull request check never sees. History that predates
a push is never in a checked range. The history was rewritten once, on
2026-12-26, to remove such trailers from three squash-merge commits that
predate the check (now `d4b561b3`, `a902bd72` and `063c1f6c`): every commit
from `d4b561b3` on, `main` and the tags `v0.39.0`/`v0.40.0` have new SHAs with
unchanged trees, and `scripts/check-commit-messages.sh` passes over the whole
history (TXT 7cd46dd3-3d30-4755-a60d-4f5945704d45 holds the decision and the
old -> new SHA map). A clone, worktree or branch from before that date is
reset or rebased onto the rewritten refs (`git fetch origin --tags --force`,
then `git reset --hard origin/dev` on `dev`), never merged or pushed as it
is. Existing clones get the commit-msg hook only by running
`uv run --frozen --all-extras pre-commit install` once again, from the main
checkout (`~/src/biz.dfch.SpecMgr`, `dev`), since `.git/hooks/` is shared by
every worktree.

The in-tree spec artifacts are checked for parseability at change scope and
at full-corpus scope (closing the former gap of no validate-equivalent check
over the repo's own documents via pre-commit or CI). At change scope, the
`specmgr lint` pre-commit hook (feat-218) lints every staged in-tree spec
artifact, and the CI pull-request step lints every artifact changed against
the base branch, both via the model-level full parse (never the `list_<d>`
listing path, whose `list_feat` dirty stage is precisely the masking that hid
the feat-214 defect). At full-corpus scope, the sweep `specmgr lint --all`
runs on every push to `dev` (feat-240-full-corpus-lint, GitHub issue #240):
in CI as the `lint-corpus` job of "Lint and Test" (also on a manual
`workflow_dispatch` run, on any branch; never for pull requests, other
branches or tags), and locally as the dev-only `specmgr-corpus-sweep`
pre-push hook (next paragraph). So a schema or parser change that breaks a
document nobody touched is caught on the push that brings it to `dev`, and
`scripts/release.sh` (which waits for the dev push run of "Lint and Test" on
its bump commit) cannot release it to `main`. Every run of "Lint and Test" on
`dev` has a concurrency group of its own (the run id in place of the ref), so
no run on `dev` is ever cancelled: GitHub keeps at most one running and one
pending run per group and cancels an older pending run when a newer one
arrives, whatever `cancel-in-progress` says. A scheduled run was rejected: it
would find a defect up to a day late and without the commit that caused it.
(DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: "Enforce doc generation/lint/tests
locally via pre-commit hook, not just CI")

At the pre-push stage exactly one hook runs, the last hook of the file,
`specmgr-corpus-sweep` (feat-240-full-corpus-lint, GitHub issue #240; display
name `specmgr full-corpus lint sweep (pre-push, dev only)`; `stages:
[pre-push]`, `always_run: true`, `pass_filenames: false`): its entry runs
`specmgr lint --all` (the full-corpus sweep, about 3 to 4 minutes on the
primary dev machine, measured 2026-12-12) through the generic guard `scripts/pre_push_dev_only.sh`, which
(1) exits 0 at once, with no output, when the pushed remote branch is not
`dev`; (2) refuses a push to `dev` of a commit other than the checked-out
`HEAD` (exit 1, the message names the fix: push `HEAD:dev`, or `git push
--no-verify`), since the sweep reads the working tree, not the pushed commit
(when pre-commit names no pushed commit, as for a push that carries the
remote's whole history, e.g. `dev` pushed to an empty remote, the guard takes
the pushed commit from `PRE_COMMIT_LOCAL_BRANCH`, the local side of the
refspec: if it resolves to a commit other than `HEAD`, the push is refused the
same way; if it resolves to `HEAD`, is unset or empty, or cannot be resolved,
there is nothing to compare, and the guard goes on to step 3 with the working
tree as it is);
(3) otherwise runs the command with `SPECMGR_DOCS_DIR=docs` and
`SPECMGR_FEAT_DIR=.specmgr/feat`, so neither the environment nor a local `.env`
can redirect the sweep away from the repository's own tree. Called without a
command it exits 2 with a usage message. The CI `lint-corpus` job of "Lint and
Test" runs the same sweep on every push to `dev` and is the authoritative gate;
`scripts/release.sh` pushes its bump commit with `SKIP=specmgr-corpus-sweep`
(CI sweeps that commit and `wait_for_dev_ci` waits for it), and every other
pre-push hook still runs. Because `.git/hooks/` is shared by every worktree,
the pre-push hook is installed for all of them; the branch test makes it a
no-op except for a push to `dev`. Existing clones get it only by running
`uv run --frozen --all-extras pre-commit install` once again, from the
main checkout.
Known limitations of the local hook (CI covers each of them):

- pre-commit checks one ref per push: in the order git passes the refs to
  the hook (not the command-line order), it skips deletions and refs with
  nothing new to check, and checks the first remaining ref only. In a push of
  several refs (`git push origin feat-x dev`, `--all`, `--mirror`) `dev` may
  therefore go unchecked — push `dev` on its own.
- A push that creates `dev` on a remote (no remote `dev` yet) at commits the
  remote already has under another branch runs no pre-push check at all
  (pre-commit sees nothing new to push), so it is not swept locally; CI still
  sweeps it. A fast-forward of an existing remote `dev`, even to a commit the
  remote already has, is checked as usual.
- The sweep reads the working tree: an untracked document under `docs/` or
  `.specmgr/feat/` is swept too, and so are staged but uncommitted changes
  (pre-commit stashes only unstaged changes to tracked files, and restores
  them after the push). A push that carries the remote's whole history is
  run with nothing stashed, so its unstaged changes are swept too.
- Every push, to any branch, fails while `.pre-commit-config.yaml` has
  unstaged changes or the index has unmerged paths (pre-commit's own rule,
  now also at the pre-push stage).
- A stale `INSTALL_PYTHON` pointer breaks `.git/hooks/pre-push` for pushes to
  any branch (see above: reinstall from the main checkout, `git push
  --no-verify` as the bypass).

## Extras split (base library has no CLI/MCP deps)

`dependencies` in `pyproject.toml` is only `pydantic` + `python-dotenv`, so the
library is usable standalone. `typer`/`rich` live in the `cli` extra, `mcp` in
the `mcp` extra, and `fastembed` (the local sentence-embedding backend behind
`general/tools/find_related`/`find_similar_text`) in the `similarity` extra —
opt-in on top of `mcp`, not bundled with it, so installing `mcp` alone never
pulls in the embedding model/backend. **Never** import `cli.py` or
`server.py` from `src/biz/dfch/specmgr/__init__.py` — that would force those
extras onto every consumer of the base library.

## CLI (`cli.py`)

- Typer app, entry point `specmgr` (`pyproject.toml` `[project.scripts]`);
  `python -m biz.dfch.specmgr` (`__main__.py`) runs the same Typer `app()`.
- **Gotcha**: with only one `@app.command()` registered, Typer collapses to a
  single top-level command and drops subcommand dispatch (`specmgr version`
  would fail with "unexpected extra argument"). An explicit `@app.callback()`
  (see `_callback` in `cli.py`) forces Typer to keep treating it as a command
  group — keep that callback even after a second command is added, don't
  assume it becomes dead code to remove.
- `specmgr diagram uc [ids|all] --out <dir> [--check]` (feat-185-uc-diagrams
  Phase 130, `commands/diagram.py` — the one Typer sub-command group,
  registered via `app.add_typer`): writes the deterministic per-UC usecase
  diagrams (`<id>.usecase.puml`) + the multi-UC `package.puml` over exactly
  the invoked UCs (default `--out` = CWD-relative `diagrams/uc/`, rulebook
  §2.10); `all` renders every UC in `list_uc` order (incl. `Subfunction`
  level — the §2.11 judgment is agent-path only) and skips existing-but-
  broken documents (their references take the package's deterministic note);
  `--check` regenerates in memory and byte-diffs usecase + package only
  (missing files count as differing, no writes). **Deterministic-only — it
  never creates, overwrites, reads, or diffs `<id>.sequence.puml`**
  (agent-owned), and written artifacts carry no structure-only header.
  Thin over the Phase 120 `get_use_case_package_diagram` resolution
  (lazy import — needs the `mcp` extra; missing extra ⇒ exit 1) + the pure
  Phase 110 renderers. Exit codes: **0** written / no diff, **1** diff found
  (`--check`) / missing `mcp` extra, **2** usage-or-render error (wrong-
  format id before any file access, an explicitly requested id missing on
  disk or existing-but-broken — the parse error is reported, a render
  failure, `all` combined with ids).
- `specmgr plantuml-check <path...>` (feat-185-uc-diagrams Phase 130,
  `commands/plantuml_check.py`): validates any `.puml` file(s) — agent-
  owned sequence files included, no specmgr document needed — through the
  strict chain (`plantuml.chain.validate_plantuml` over the file text); per
  file it prints the verdict (`checked_by`/`valid`/`rendered`/`source_
  state`) + every finding as `{path}:{line}: {message} (fix: {fix_hint})`.
  Exit codes (worst applicable wins, severity **2 > 3 > 1 > 0**): **0** all
  valid at the highest available layer (incl. the all-unset structure-only
  floor), **1** any structure-red or source-invalid, **2** selected source
  misconfigured/unavailable (chain hard failure) or a usage error (non-
  `.puml` / unreadable / missing path — all reported before any chain run),
  **3** inconclusive (persistent after the chain's one retry; also the URL
  matrix's undetermined request/encode-error rows — never INVALID).
- `specmgr plantuml-encode <path|->` (feat-185-uc-diagrams Phase 130,
  `commands/plantuml_encode.py`): prints the classic `SoWkI…`-form URL
  encoding (`plantuml.encode.encode_puml` — the `{enc}` payload of
  `GET {base}/svg/{enc}`; no base URL is taken, so the encoding itself is
  printed) of a file's or stdin's (`-`) diagram source; fully offline.
  Exit codes: **0** printed, **2** usage error (missing/unreadable file,
  empty input).
- `specmgr lint [paths]... [--type T [--dir D]] [--all]
  [--skip-unrecognized]` (feat-218, `commands/lint.py`): the in-tree spec
  artifact parseability gate — runs the document's own domain's model-level
  FULL parse over each document (never the `list_<d>`/`DocCache` listing
  path, whose `list_feat` dirty stage (frontmatter+H1 only, DEC 3982712a)
  is precisely the masking that hid the feat-214 defect) and reports every
  unparseable document (path + parse error), each followed by its per-type
  repair pointer (whole-body domains `/repair {type} {id}`, the id derived
  from the path — the folder name for feat, the file-name UUID for the
  others — falling back to `/repair {type}`; a document written with a newer
  schema version stays failed, exit 1, with an `upgrade SpecMgr` line
  before the pointer (`/repair` only for a version raised by hand),
  recognised structurally by the
  `SchemaVersionNewerError` of the version validator, feat-326), plus — for
  a misplaced docs-domain file (missing language dir, missing shard dir,
  non-hex shard, or deeper than one shard level) — a blocking layout
  violation
  (exit 2, naming the correct path, then the move instruction
  `move it: mkdir -p <target dir> && git mv <path> <correct path>`, every
  path shell-quoted, instead of a `/repair` pointer;
  both readings are named when a single directory is both a language code
  and the file's own uuid prefix, e.g. `docs/req/de/deadbeef-...-x.md`;
  the file is never parsed), plus — for a file at a valid shard position
  (docs-anchored, or the root-name-independent sharded shape without
  `--type`) whose suffix is not its domain's registered suffix, e.g.
  `docs/svg/en/ab/<uuid>-x.md` or `docs/req/en/ab/<uuid>-x.svg` — a
  blocking `wrong suffix` layout violation (exit 2, `layout violation:
  wrong suffix <found>; <type> documents end in <suffix>`, then `fix it:
  git mv <path> <path with the domain's suffix> if the file belongs to
  <type>, or move it to the directory of its own type`; never parsed, no
  `/repair` pointer — feat-275-svg Task 250.100, since no tool of the
  domain lists such a file), plus one
  summary (`linted`/`failed`/`skipped`/`layout`). `svg` (feat-275-svg) is
  linted like every other UUID domain with its registered suffix `.svg` in
  place of `.md` (the full `parse_svg` through the registry's `parse_text`,
  `/repair svg <id>`, every other position under `docs/svg/` a layout
  violation, the sweeps over the sharded `*.svg` files). Three scopes, so the cost
  scales with the size of a change and never with the size of the corpus:
  path mode (the type is inferred from the path layout alone, four rules in
  order — the docs-anchored sharded shape `docs/<type>/<lang>/<2-hex>/<file>.md`,
  the root-name-independent sharded shape `<type>/<lang>/<2-hex>/<file>.md`
  under a docs root of any name (`specdocs/req/en/ab/x.md`, the parse
  language derived from that same position, feat-245 Phase 180), the
  containing directory named after a type, or the `feat/{id}/README.md`
  shape — with the `--type` override and `--skip-unrecognized`. The `docs`
  anchor (final rule, feat-245 Phase 210) is a pure function of the resolved
  path, the resolved working directory, the path's repo roots (EVERY ancestor
  directory that holds a `.git` entry, not only the nearest) and the
  configured docs root. One precedence principle: the file's own nearest repo
  decides whether the file is under a docs directory; an outer repo's docs
  directory may only ADD placement gating for the UUID domains, never an
  unconditional non-domain skip. (1) Anchoring directories, in order: the
  configured docs root (`SPECMGR_DOCS_DIR`, whatever it is named, when it is
  not the default `docs`) when the path lies under it; then the `docs`
  directory of each root candidate -- the working directory, only when the
  path lies under it and it is inside one of those repo roots, or no repo
  exists, then every repo root, from the outermost inward -- when `docs` is
  the FIRST segment of the path relative to the candidate. (2) An anchoring
  directory is ROOTED unless a repo root lies at or inside it (the directory
  is itself a repo root, or a repo is cloned or vendored into it); the first
  rooted anchor wins, and an anchor that is not rooted is taken only when no
  later anchoring directory gives a rooted one. (3) When nothing anchors, the
  LAST `docs` segment anchors, un-rooted -- searched inside the outermost repo
  root, or over the whole path when no repo exists. A registered UUID domain
  under ANY anchor is placement-validated; a rooted anchor's non-domain skip
  is unconditional, an un-rooted anchor's applies only when no other rule
  matches, and no non-domain skip applies when `--type` is given.
  Consequences: a working directory above every repo and a `docs`-named
  directory above the outermost repo root never anchor; a `docs` tree that is
  itself a repo (a submodule, or a spec repo whose root directory is named
  `docs`) and a vendored repo's own `docs/` are placement-gated, and the
  feature READMEs of such a repo are linted; a misplaced document under a
  configured docs root of any name (`specdocs/req/x.md`) is a layout
  violation; a nested project (`mono/.git`, docs at `mono/proj/docs/`) is
  placement-gated from every working directory, but its non-domain
  `docs/<dir>/` files are skipped unconditionally only when lint runs from
  inside the project -- from `mono/`, `proj/docs/archive/sop/README.md` is
  linted as `sop` (its parent-name rule matches). Known limitations: (a) a
  symlinked `docs` directory is judged by its resolved location, so placement
  under the link is not gated by the `docs` rules (unreachable for the hook
  and CI: git does not track files through a symlinked directory); (b) a repo
  whose directory is named after a UUID domain inside an outer repo's `docs`
  tree (`super/docs/req/.git`) has its files placement-validated by the outer
  anchor -- run lint without the outer repo, or rename the directory; (c) with
  no repo at all, nothing marks where the project starts: a `docs`-named
  ancestor of the project can anchor, and from the directory directly above
  such an ancestor the anchor is rooted, so the non-domain files below it,
  feature READMEs included, are skipped; (d) a RELATIVE `SPECMGR_DOCS_DIR` is
  resolved against the working directory, so the configured-root anchor
  applies only when lint runs from the directory the relative value is meant
  for -- an absolute value has no such dependence. A file under a non-domain
  `docs/<dir>/` (e.g.
  `docs/archive/`, any depth) that is skipped is counted, exit 0. Path mode is
  used by the `specmgr-lint` pre-commit hook over
  the staged in-tree artifacts and by the CI pull-request step over the
  artifacts changed against the base branch), and the `--type T` sweep (from
  `--dir` if given, which must be an existing directory — for a sharded
  domain classified by the documents it holds: a directory that directly
  holds a shard directory with a document (`<dir>/<2-hex-shard>/<file>.md`)
  is swept as one language directory, in the language its name gives
  (canonical when the name is no language code), and that reading wins (a
  stray directory nested in a letters-only shard such as `en/de/ad/` never
  reclassifies it); a directory with no such document and at least one
  language directory that holds documents
  (`<dir>/<lang>/<2-hex-shard>/<file>.md`) is swept as a domain directory,
  in every such language — else the
  domain-wide union of every language directory —
  EN + every variant language dir — for the sharded domains, the registered
  base directory for `feat`) and the `--all` sweep (the same per-type
  enumeration) — no pre-commit-stage hook, no CI pull-request step and no
  test file invokes `specmgr lint` with a sweep flag at shell level (the
  change-scoped gates lint staged/changed paths only); the only two
  shell-level sweep invocations are the `--all` sweep of the dev-gated CI
  job `lint-corpus` and of the dev-only pre-push hook
  `specmgr-corpus-sweep` (feat-240-full-corpus-lint, which amends feat-218
  REQ-011; pinned by `TestLintNoSweepOnCommitPath`, which allows exactly
  those two places by their YAML position and rejects a sweep anywhere
  else in `.pre-commit-config.yaml`, any `.github/workflows/*.yml`,
  `scripts/` or `tests/`, comments included, and in the command a hook's
  `entry` plus `args` or a workflow step's parsed `run` value forms); the sweeps ARE covered in the test suite
  via in-process Typer-app invocations (`tests/commands/test_lint.py`, incl.
  the Phase 150 `TestLintSweepAllLanguages`). Exit codes: **0** every
  document parsed (incl. a run where every path was skipped), **1** at least
  one document failed to parse or the `mcp` extra is missing (required, like
  `specmgr diagram`; the decoupling is tracked as issue #238), **2**
  usage-or-resolution error (no paths and no sweep flag, an unreadable or
  missing path, an unrecognized layout without `--skip-unrecognized`,
  `--dir` without `--type` or combined with explicit paths, paths combined
  with `--all`, an unknown `--type`, `--all` discovering nothing at all — no
  document, a `--dir` that does not exist or is not a directory, a `--dir`
  that holds `.md` files but no document in the sharded layout or documents
  in both readings) or a docs-domain file violating the sharded layout (missing
  language dir, missing shard dir, non-hex shard, deeper than one shard
  level — reported as a layout violation naming the correct path; a foreign
  suffix at a shard position — the `wrong suffix` layout violation). The
  change-scoped gates alone would let a schema or parser change break
  untouched documents without failing; the full sweep on every push to
  `dev` (the CI `lint-corpus` job, authoritative, and the dev-only
  pre-push hook, feat-240-full-corpus-lint) finds them on the push that
  brings the change to `dev`. Layout violations are not in the `--all`
  sweep's reach (it enumerates only correctly placed documents); they stay
  guarded by the `specmgr-lint` pre-commit hook and the CI pull-request
  step, and the tracked repo tree's sharded shape itself is
  pinned continuously by `tests/test_repo_doc_layout.py` (feat-245 Phase 180).
- `specmgr harness-bundle` (feat-167-mcp-lifecycle-commands-2 Phase 130,
  `commands/harness_bundle.py`, `[cli]`-only — no `mcp` import, no server
  import): regenerates the single committed package-data bundle
  `src/biz/dfch/specmgr/general/data/general_harness_bundle.json` from the
  repo-root `.opencode/` tree read out of the current working directory —
  it enumerates every `*.md` recursively under exactly
  `.opencode/{agent,command,skill}/` (exact top-level directory-name
  match, singular names; sorted by `.opencode/`-relative `path`) and
  emits `{"instructions": <the module's own install-protocol constant>,
  "files": [{"path", "sha256", "content"}]}` — `content` the file's
  verbatim text, `sha256` of that text — via `json.dumps(indent=2,
  ensure_ascii=False)` + trailing newline, no timestamps, so two runs over
  an unchanged tree are byte-identical. A stray `*.md` at the `.opencode/`
  top level or under a non-scoped directory (`node_modules/`, a
  similarly-named directory such as the former `zZz-skill/`) warns on
  stderr (one warning per stray top-level entry) and is never bundled; a
  missing `.opencode/` directory is a usage error. Exit codes: **0**
  written, **2** usage error (missing `.opencode/`, a non-decodable scoped
  file, or an unwritable output path -- nothing written).
   Drift guards: the `specmgr-harness-bundle` pre-commit hook (the same
   regenerate + `git diff --exit-code` pair, scoped to
   `^\.opencode/(agent|command|skill)/.*\.md$`) and the Python 3.14.11-pinned
   CI parity step in
   `.github/workflows/ci.yml` (alongside the `specmgr docs`/`mcp-docs`
   steps). The generated file is served verbatim by the
  `specmgr://harness-bundle` MCP resource (`application/json`, a
  fail-fast `json.loads` on every call — no model, the bundle has no
  schema of its own), whose `instructions` field is the agent-driven
  install protocol for a fresh harness setup.

## MCP server (`server.py`)

- Builds the `SpecMgrServer` instance (`mcp` object) and the `_lifespan`
  (the unified startup warmup, DEC 3982712a),
   then imports every domain package (`dec`, `feat`, `general`,
   `gol`, `prb`, `qa`, `req`, `rsk`, `set`, `sop`, `svg`, `sysrs`, `tsk`, `txt`,
   `uc`, `vcr`) as its last line purely
  for the side effect of
  running their `@mcp.tool()`/`@mcp.resource()`/`@mcp.prompt()` decorators.
  When adding a new domain, add its import to that same last line —
  forgetting it means the new tools/resources/prompts silently never
  register.
  `SpecMgrServer` is a thin `MCPServer` subclass that exists only to
  preserve this repo's caller-visible tool error text: since `mcp` v2.1.0
  (upstream #3314) a tool handler's raised exception reaches the client
  wrapped as `UnexpectedToolError("Error executing tool <name>")` with the
  handler's own message swallowed, while this repo's documented tool
  contract is that the still-raising usage errors (the `_path_safety`
  invalid-id `ValueError`s, the whole-body domains' `XNotFoundError`s,
  `create_feat`'s `FileExistsError`, ...) surface to the caller as that
  message text — so the subclass overrides only the public `call_tool` to
  re-raise `UnexpectedToolError.__cause__` (the original exception, `from
  None`), which the SDK's own `_handle_call_tool` catch then stringifies
  into the `is_error=True` result: the v2.0.0 wire shape minus the
  `Error executing tool <name>: ` prefix, uniform for every registered
  tool, no per-domain logic (DEC 80305c52,
  feat-221-mcp-220-error-contract Phase 100; the behavioral guard for
  future 2.x bumps is `tests/test_mcp_error_contract.py`, not the locked
  version number).
- **`specmgr mcp`** (`commands/mcp.py`) *does* start the server —
  `mcp_server.run(transport="stdio")` by default, or
  `mcp_server.run(transport="sse", host=..., port=...)` via
  `--transport sse`/`-t sse`. `python -m biz.dfch.specmgr mcp` and
  `uvx --from "biz-dfch-specmgr[mcp]" specmgr mcp` both work identically
  (see `README.md`'s "Add to OpenCode" section) — don't assume the server
  has no working entry point.

## CI / Release

- Branches: `dev` (default, feature work) → `main` (stable) → tag.
- `.github/workflows/ci.yml`: ruff + pylint (`|| true`) + vulture + the tests
  run on matrix 3.11/3.12/3.13/3.14 via `uv sync --frozen --all-extras` (CI
  runs the tests with `pytest`/`pytest-xdist`, `-n auto`, not `unittest`),
  but the generated-documentation drift checks (`specmgr docs`, `specmgr
  mcp-docs`, `specmgr schema`, `specmgr harness-bundle`, `specmgr
  coverage-badge`) and the pull-request `specmgr lint` step run **only in the
  3.14 matrix entry, with the exact interpreter `--python 3.14.11`**; the
  `plantuml-parser` and `lint-corpus` jobs and `commit-messages.yml` pin
  3.14.11 too (feat-338). The pin is needed because the API docs list the
  standard-library members that project classes inherit (the
  `Exception.add_note`/`with_traceback` of every project exception, the `str`
  methods of a `StrEnum`), whose signatures and docstrings differ between
  Python versions and even between patch releases; with the feat-338
  generator filters (no PEP 649 `__annotate__`, no pydantic
  parametrized-generic `PagedResult[...]` copies) these inherited members are
  the only version-dependent content, and `docs/GENERATED.md`, `docs/MCP.md`,
  the schemas and the harness bundle are byte-identical. The 3.14 matrix
  entry itself runs on the 3.14 patch release setup-uv provides, so its step
  `Install Python 3.14.11 for the pinned drift checks` installs the pin with
  `uv python install 3.14.11` and must stay BEFORE `Install dependencies`:
  the sync puts the locked `uv` of the dev extra (0.13.4) into `.venv/bin`,
  which is first on PATH for every later step, and that `uv` cannot download
  newer patch releases such as 3.14.11 (pinned by
  `tests/test_ci_workflow_pins.py`, which also checks that every exact `X.Y.Z`
  pin in `.github/workflows/` is the same value; the agent-test Dockerfile and
  the c4-skills `PYTHON_VERSION_PIN` are tied to the docs pin by
  `tests/evals/agent_test/test_environment.py` and
  `tests/evals/test_pins_cache_report.py`). The `::error::` regenerate hints
  of these steps say `uv run --frozen --all-extras --python 3.14.11 ...`: run
  locally while the project `.venv` is on another interpreter (another 3.14
  patch release included), uv removes `.venv`, recreates it on 3.14.11 and
  syncs it, and later `uv run` calls without `--python` keep that `.venv`.
  The local pre-commit hooks (`specmgr docs` and the other drift hooks) run
  without `--python`, on whatever interpreter `.venv` has, so keep the
  checkout's `.venv` on 3.14.11 (`uv sync --frozen --all-extras --python
  3.14.11`, which later plain `uv sync`/`uv run` calls keep): on another 3.14
  patch release the inherited standard-library docstrings differ and the hook
  and CI can disagree. The one exception is the coverage-badge hint, which
  has no `--python`: CI's `.coverage` comes from the plain `uv run --frozen
  pytest` of the test step on the 3.14 patch release setup-uv provides, and
  a local run cannot reproduce it exactly (a local `.env` can enable tests CI
  skips), so the hint names the source-less run of the
  `specmgr-coverage-badge` pre-commit hook, then `specmgr coverage-badge`,
  which reads that run's `.coverage` data and does not depend on the
  interpreter. Also before the tests
  (feat-318): in the 3.14 matrix entry, on its own interpreter (no
  `--python` pin), the
  full `reuse lint` over the clean checkout and the
  `scripts/check_notice.py` check, and on Python 3.11 and 3.14 the `reuse
  spdx` command of `publish.yml` (whose release job runs 3.11) as a smoke
  step writing to a temporary file (keep the two commands identical).
  `reuse` needs the system `libmagic` (through `python-magic`), present on
  the Ubuntu runners.
- `.github/workflows/publish.yml` exists and has shipped `v0.1.0`, `v0.2.0`,
  `v0.2.1` to PyPI/the MCP Registry, triggered on `v*` tags.
- The `create-github-release` job of `publish.yml` generates the SPDX listing
  `dist/biz-dfch-specmgr-<version>.spdx` with `reuse spdx` after `uv build`, so
  the release upload attaches it next to the sdist and the wheel (never
  committed: `*.spdx` is in `.gitignore`). `scripts/release.sh` runs `reuse
  lint` and `scripts/check_notice.py` in `precheck` (SOP 98537416 Step 2
  (e1)/(e2); `reuse lint` reads the working tree, so an untracked file
  without license information stops `precheck` too, with the end of the
  `reuse` output shown), and `release-notes`/`status` require the `.spdx` asset.
  `NOTICE` ships in the wheel and the sdist (`license-files`).
- Version bumps: update `version` in `pyproject.toml` (single source) and
  move `CHANGELOG.md`'s `[Unreleased]` into a dated section, same commit.
- Don't block on `gh pr checks --watch` for CI results -- duration is
  variable across the 3.11/3.12/3.13/3.14 matrix and can exceed a single
  tool-call timeout. Poll instead: call `gh pr checks <pr-number>`
  (without `--watch`) repeatedly, optionally `sleep 30 &&` before each
  call, until every check reports a final state.

## Coding Standards

See `.specmgr/conventions.md` for detailed coding requirements and conventions:
- Python version and type notation
- Assert statement guidelines
- Variable naming (use `result` for return values)
- Comparison constants
- Mandatory type hints
- Documentation requirements for classes, attributes, and functions

- Formatter/linter: `ruff` (enforced, not black), line length 120.
- `pylint` is advisory fallback only (see pylint caveat above).

## Generated Documentation

See [`docs/GENERATED.md`](docs/GENERATED.md), auto-generated by `specmgr
docs` (implemented-domain list, per-module docstrings, and test-file count).
This pointer is permanent and hand-written — it is never regex-spliced or
otherwise auto-edited; only `docs/GENERATED.md` itself is regenerated.
