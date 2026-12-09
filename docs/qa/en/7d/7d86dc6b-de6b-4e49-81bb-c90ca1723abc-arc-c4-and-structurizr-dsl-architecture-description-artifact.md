---
classification: null
created: '2026-12-06T06:41:48.527+01:00'
id: 7d86dc6b-de6b-4e49-81bb-c90ca1723abc
status: draft
type: qa
updated: '2026-12-09T10:08:25.013+01:00'
version: 1.0.0
---

# ARC: C4 and Structurizr DSL Architecture Description Artifact — Design Discussion

## General

### Introduction

This Q&A records the design discussion (2026-12-06) between the repository
owner (`@dfch`) and an agent about a new specmgr artifact type `arc`, which
holds C4 models in Structurizr DSL. It persists the discussion across
sessions, ahead of rewriting GitHub issue #228 and drafting the feature plan
`feat-228-arc`.

The questions in Elicitation Context hold the decisions and their reasons.
The questions in the quality characteristic sections hold the technical
points that are still open. An answer that starts with `TODO:` is not decided.
A recommendation in an answer is the agent's proposal, not a decision, unless
the answer says "Decided".

### Raw Requirements

The owner's request, verbatim: "I want to create a new specmgr artifact type
`arc`. This type contains C4 / structurizr DSL. We have feat-250 and feat-267
that explore C4/struct\*. Maybe there is gh issue and feat for this already."

The owner's first statements on the four design questions, verbatim:

1. "I lean towards one view per doc (spread the complete architecture across
   multiple files). Maybe: workspace one doc, that includes model and views
   as separate docs. Easier to create, change, test?"
1. "format: dsl with frontmatter embedded"
1. "at this time, struct\* MCP does not have enough capabilities. So, we use
   CLI. `!include` is permitted. If in the future, there is a more capable
   MCP, we may rely on that only, but not at this time."
1. "review results: separate doc (maybe TXT?). principle hub: ? explain.
   relation: feat-267 and feat-250 and #294/importer and this feat belong
   together"

## Elicitation Context

<!-- Inventory made by the agent on 2026-12-06 from GitHub and the repository branches. -->

> **0.0010**: Which issues, features and documents already exist for an ARC artifact?

GitHub issue #228 "Specify a C4-model-based Architecture Description (ARC)
artifact" (open, child of #172) is the ARC issue. It has no feature folder
and no branch. Its design is out of date: a markdown document with element
and relationship catalogues, embedded C4-PlantUML checked by
`validate_plantuml`, and an Architecture Rationale section built on ADRs and
the ADR `option_*` tools (the ADR domain was removed in feat-46). It cites a
QA `6dfe1a2f-6102-4460-8d28-efe1053e9a4e` that is not in the repository.

Related work:

- feat-250-c4-structurizr-skills (issue #250, status progress, only on its
  branch): five C4 and Structurizr skills with eval campaigns. ARC is out of
  scope there.
- feat-267-arch-rvw (issue #267, status planning, only on its branch): the
  Architecture Model TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09 and the
  checklist TXT 23ded6d8-b184-4ef5-9fd9-9e484a1da7f9. Its decision "Viewpoint
  is not an artifact" says that the models and views become the ARC
  artifact. QA 25bd5b93-a228-4d6c-8b70-d143dfd39444 item 0.0310 defers the
  storage of review results to issue #228.
- Issue #294: a Java Structurizr decision importer for DEC documents (CLI
  only; the Structurizr MCP has no file system).
- TXT 4a09922d-bc32-4c03-86ba-d30ebc34e0b8 (spike findings, on dev): the
  pipeline DSL, C4-PlantUML, a real PlantUML parser, SVG; the structure-only
  PlantUML check is not a pass; open questions on document size and metadata.
- feat-275-svg (DEC 917cd16a-6509-4428-b196-a3f250b379ca): the first
  non-markdown domain, with the frontmatter embedded in the file. It is the
  pattern for `arc`.

> **0.0020**: What does one `arc` document hold: a whole workspace, or one view?

Direction agreed: the owner leans to one view per document, with a workspace
document that includes the model and the views as separate documents.

The agent recommends option B with a closed `kind` field: `workspace` (the
root: `!identifiers`, configuration, styles, the `!include` lines, the general
DEC references), `model` (one or more fragments, for example one per software
system plus one for the relationships that cross systems), `view` (exactly
one view). An included fragment is not a valid workspace on its own, so a
fragment is always validated through its root. Rejected: one document per
whole workspace (large files, colliding edits, views cannot be referenced),
and one `workspace extends model` document per view (each view validates
alone, but no single workspace holds all views, so export and the static site
work per view only).

TODO: confirm the `kind` set and the model split.

> **0.0030**: Which file format does an `arc` document use?

Decided: a `.dsl` file with the specmgr frontmatter embedded in the file, like
the `svg` domain. The agent proposes a comment block `/* specmgr` ... `*/` as
the first lines, so the Structurizr CLI reads it as a comment and nothing must
be stripped before a CLI run. A value that holds `*/` is rejected. The body is
the file without the block.

> **0.0040**: Which tool validates the DSL: the Structurizr MCP or the CLI?

Decided: the Structurizr CLI. The Structurizr MCP does not have enough
capabilities at this time (no `!include`, no `!docs`, no file system).
`!include` is permitted. If a more capable MCP exists in the future, specmgr
may rely on it only, so the CLI is one replaceable backend.

> **0.0050**: Where are architecture review results stored?

Decided: not in a TXT. Review results become `arc` documents of `kind: review`:
a `workspace extends` overlay that attaches one perspective per criterion to
the elements (name = criterion ID, value = rating word, description = evidence
and finding; verified in the feat-267 probe). The review kind is implemented
in a later feature, not in ARC v1. ARC v1 must not block it: the rule "the
root includes every fragment that names it" applies to `model` and `view`
only, because an overlay is never included. Until then, review records stay
in the feature folders.

> **0.0060**: In which direction do ARC and DEC documents reference each other?

Decided: from ARC to DEC only, like VCR to REQ/UC. The workspace document
references the principle and pattern DECs that apply to the whole
architecture, and a view document references the DECs that apply to that
view only (the scope of Architecture Model TXT section 6.4). A DEC never names
an ARC document. "Which systems or views apply this DEC" is a reverse lookup
(for example `get_reference_diagram` with `reverse=True`). Consequences:
`list_references` must scan `arc` bodies, and `ARC` becomes a reference tag.
The references are comment lines `DEC <uuid>: <title>` in the DSL, because a
Structurizr property cannot hold a list and a repeated key is overwritten
without a warning.

> **0.0070**: Before a workspace exists, how is it known which DECs apply?

Answered: the hub does not decide, it records. The selection is the adoption
itself: an adopted principle or pattern is a DEC tagged `arch.principle` or
`arch.pattern` (Architecture Model TXT section 6.3). When the workspace or a
view is created, the `create_arc` flow finds the accepted DECs with these
tags, proposes a list, and the user confirms it with the `question` tool.

> **0.0080**: How are the principle and pattern DECs found?

Decided: by tag, and a full scan of all DECs is accepted. The tags live in the
`## Tags` body section, not in the frontmatter, so `list_dec` rows do not
carry them. The agent proposes that the `create_arc` prompt names the method:
search the DEC folder for the tags with the host's search tool, then call
`get_dec` on the matches only. A `list_dec` tag filter stays a follow-up.

> **0.0090**: Is an adopted principle one DEC, or a DEC that adopts another DEC?

Answered: one DEC. The generic definition of a principle (for example PR09,
the Dependency Rule) is catalogue knowledge, not a DEC. The decision to adopt
it is one DEC tagged `arch.principle`: statement = Decision Outcome,
rationale = Context, implications = Consequences, test = Confirmation, and
`## Source` names where the definition comes from. The ARC document
references that DEC. A second DEC that adopts the first one would only
duplicate the decision.

> **0.0100**: What is the catalogue: the books, or a separate document from which principles are adopted?

Answered from Architecture Model TXT section 6.2 (three levels, three homes):
the books (Rozanski and Woods, Martin's Clean Architecture, and others) are
the sources. The catalogue is the specmgr layer between the books and the DECs:
the definitions in the Architecture Model TXT (sections 3 and 6) and the
generic tag library PR01 to PR18 in the checklist TXT (section 9), which
"nobody decided". A DEC adopts an entry of that library, and its `## Source`
names the library tag and the book passage. feat-267 plans to turn the
catalogue into a specmgr resource and a skill later.

TODO: decide whether the adopting DEC's `## Source` names the library tag
(for example `PR09`), the book passage, the TXT, or all of them.

> **0.0110**: How do feat-267, feat-250, issue #294 and this feature relate?

Decided by the owner: they belong together. The agent recommends separate
features under one umbrella, in this order: finish and merge feat-267 (the
conventions that ARC encodes); finish feat-250 Phase 190 and merge it as is;
then feat-228-arc, with a phase that moves the skills to the `arc` tools (no
re-run of the feat-250 evals); then the #294 importer, which could import only
the DECs that the workspace references, instead of a whole folder.

TODO: decide the umbrella (a SET document, a GitHub milestone, or both).

> **0.0120**: Is issue #228 rewritten, or closed and replaced by a new issue?

TODO: decision pending. The agent recommends a rewrite: post the original
description as a comment "Original description (2026-10-21), superseded by the
issue body", then rewrite the body with a link to that comment. The scope is
the same, both answers to #172 still hold, many documents cite "issue 228",
and the name `feat-228-arc` stays correct.

> **0.0130**: Is a SET document needed as an interim principle hub?

TODO: decision pending. The agent recommends no: a SET would be a second list
to keep in sync with the workspace. It is useful only if the list of
principles must exist before any workspace, for example in a repository with
several systems.

> **0.0140**: Where does the title of an `arc` document come from?

TODO: decision pending. The agent proposes a `title` field in the frontmatter
for every kind, because a model fragment has no natural title and Python then
does not parse the DSL for it. Other domains take the title from the H1.

> **0.0150**: Are `arc` documents translated?

TODO: decision pending. The agent proposes English only in v1: relative
`!include` paths work in a language variant only if every fragment has a
variant.

> **0.0160**: Does the ARC design need a DEC?

TODO: decision pending. The agent recommends yes: a second non-markdown
domain, an external CLI dependency, and the replacement of the markdown design
of #228 are architecture-level decisions.

> **0.0170**: Why is the catalogue spread over two TXT documents?

Answered: for historical reasons. The checklist TXT
23ded6d8-b184-4ef5-9fd9-9e484a1da7f9 came first; its principle tags PR01 to
PR18 (section 9) were born as tags on review criteria. feat-267 then created
the Architecture Model TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09 for the
definitions (what a principle, pattern and tactic are), and the library
stayed in the checklist. The agent recommends a separate catalogue TXT that
holds the adoptable library only (principles and patterns), because an
organisation that writes its own catalogue (0.0190) must be able to replace
that document without touching the metamodel, the Structurizr mapping or the
review checklist.

TODO: decide where the library lives.

> **0.0180**: Are the feat-267 documents already approved?

Answered: no. The Architecture Model TXT, the checklist TXT and QA
25bd5b93-a228-4d6c-8b70-d143dfd39444 all have status `draft`; feat-267 has
status `planning`, is only on its branch, and its ACC-004 is open. The owner
decided many single items (for example the 15 changes of the validation
synthesis), but no document was reviewed and approved as a whole. The TXT
status set is `draft`, `progress`, `done`; there is no `approved` state.

TODO: decide the review and approval of the feat-267 documents before ARC
builds on them.

> **0.0190**: After these features, does specmgr provide a generic architecture catalogue from which an organisation or project adopts, or writes its own catalogue and adopts from that, as DECs?

The owner's understanding, confirmed by the agent with three points. (1) The
library is today a merged list from interviews and named sources, not yet a
reviewed "current best practice". (2) feat-267 decided that catalogue
knowledge becomes a packaged specmgr resource plus a skill; a packaged
resource has no TXT id in the adopting repository, so it cannot be the target
of a `TXT <uuid>` reference (see 0.0220). (3) Copyright: feat-267 REQ-001
quotes the R+W concern lists verbatim; shipping verbatim book text in a public
package is a licensing problem, so a shipped catalogue must paraphrase and
cite.

The form is decided in 0.0240 (a packaged resource that the agent installs
as a TXT in the repository). TODO: the copyright rule, deferred by the owner
to a later point.

> **0.0200**: Where are principles defined?

Answered: on three levels. The concept "principle" is defined in the
Architecture Model TXT (section 3.1 and 6.1, after R+W ch. 8). The generic
principles are the tags PR01 to PR18 in the checklist TXT section 9, but only
as a name and an origin, without statement, rationale, implications or test;
PR18 is a slot for project-specific principles, not a principle. An adopted
principle is one DEC. Gap: a catalogue entry should carry the R+W principle
fields (statement, rationale, implications), so that an adopting DEC has
something concrete to adopt. Update 2026-12-06 (QA 25bd5b93 item 0.0750):
patterns get IDs `PA01` and following, tactics get IDs `TA-<code>-<NNN>`;
no entry is written yet. Until then patterns have only a list of
sources by viewpoint.

> **0.0210**: Which tags and codes are already defined, and for what?

Answered, from the feat-267 documents:

- DEC `## Tags`: `arch.principle` and `arch.pattern` mark an adopted principle
  or pattern; a scope tag (general or view-specific) is named, but no tag name
  is defined.
- VP01 to VP07: the seven R+W viewpoints; SY: the matrix row System (named
  XV CrossView until 2026-12-06, QA 25bd5b93 item 0.0710).
- FS, PE, CO, IC, RE, SE, MA, FL, SA, RG, LO, RS: the 12 perspectives (the
  nine ISO/IEC 25010:2023 characteristics plus Regulation, Location,
  Resources).
- AD01 to AD15: assessment dimensions, the kind of merit a criterion judges
  (AD08 and AD10 deprecated, never reused).
- PR01 to PR18: principle tags on criteria (PR18 is the project-specific slot,
  linked through AD11 Compliance).
- Criterion IDs `VPnn-XX-NNN` and `XV-XX-NNN`: viewpoint or CrossView,
  perspective code, number.
- Structurizr property keys (Architecture Model TXT section 8.3): verified
  `failure.domain.host`, `.zone`, `.region`, `trust.boundary`,
  `trust.boundary.crossing`, `review.safety.relevant`,
  `review.safety.justification`, `origin`, `provenance`; to be confirmed
  `trust.level`, `safety.function`, `failure.domain.placement`,
  `principle.dec`, the view property `viewpoint`, and a tag for telemetry
  relationships.

> **0.0220**: Does an adopting DEC name a book, and is the chain DEC, PR tag, TXT always resolvable?

The owner: an adopting DEC does not name a book; it names the PR tag or the
TXT. The agent: the chain is not always resolvable today. `TXT <uuid>` is a
specmgr reference and `list_references` resolves it; a PR code is plain text,
and it is ambiguous as soon as an organisation has its own catalogue with its
own numbers. It breaks for an organisation's own principle (PR18 is a slot,
not an entry; with 0.0240 the organisation adds its own entries to its copy,
so the slot is not needed), for patterns (no IDs yet; `PA01` and following
are decided, QA 25bd5b93 item 0.0750), for merged entries (PR01 holds three
principles), when a catalogue renumbers, when the catalogue is a packaged
resource, and when the catalogue lives in another repository. The agent
proposes these rules: the DEC `## Source` names both, `TXT <uuid>` and the
entry ID (for example `TXT <uuid> PR09`); entry IDs are permanent and never
reused; every adoptable entry has an ID, patterns and tactics included; the catalogue the
DEC cites is a TXT in the same repository; a lint check verifies that every
`arch.principle` or `arch.pattern` DEC names a TXT and an ID that exists in it.

TODO: confirm the rules.

> **0.0230**: A catalogue entry needs statement, rationale and implications, like a DEC. Should every catalogue entry be a "template" DEC, and every adoption another DEC that references it?

TODO: decision pending. Options the agent compared:

- A. One template DEC per catalogue entry, one adopting DEC per adoption
  (`DEC <uuid>` to `DEC <uuid>`). For: the fields fit, every entry is a
  resolvable reference, the reverse reference diagram shows every adoption of
  an entry, no new tooling. Against: a catalogue entry is not a decision
  ("nobody decided these tags"); DEC forces filler (Considered Options, a named
  Accountable); the status `accepted` on a template reads as adopted, so the
  tag scan of 0.0080 and the #294 importer must tell templates from
  adoptions by a further tag; `list_dec` mixes 18 or more non-decisions with
  real decisions; a generic catalogue ships as many DEC files copied into
  every repository.
- B. One catalogue TXT with a fixed entry format (one H3 per entry: ID, name,
  statement, rationale, implications, a test, the source), adopting DEC
  `## Source` = `TXT <uuid> PR09`. For: light, one replaceable document, a DEC
  stays a decision. Against: the TXT body is not validated, so the entry format
  and the ID need a lint check; the reverse lookup of one entry is a text
  search, not a reference.
- C. A new domain for catalogue entries (principles and patterns, maybe
  tactics). For: correct meaning, validated fields, each entry referenceable.
  Against: the cost of a full domain. Unlike a viewpoint (QA 25bd5b93 item
  0.0600), an entry passes the tests for an artifact type (own lifecycle,
  own validation, own traceability).

The agent recommends B now and C later, if the reverse lookup per entry
becomes necessary. A is rejected because it puts non-decisions into the
decision record.

> **0.0240**: How is the standard catalogue shipped, installed, updated and extended?

Decided:

- specmgr ships the standard catalogue (principles with PR IDs) as a packaged
  resource that holds a complete, valid TXT body, byte for byte. The resource
  carries instructions, and a short prompt or skill tells the agent how to
  install it (the `specmgr://harness-bundle` pattern, no install CLI).
- Install: the agent reads the resource, checks the text with
  `validate(type="txt")`, and creates it with `create_txt`. The repository
  then has its own catalogue TXT. Adopting DECs cite `TXT <uuid> PR09`.
- Provenance: the uuid of the copy does not matter and may differ between
  repositories. The body names the resource and its version.
- Updates: a later specmgr release may change the standard catalogue. The
  agent compares the version line with the resource and merges the changes.
  Entry IDs are permanent and never reused.
- Local entries: the copy belongs to the organisation, which extends and
  changes it as it likes, by a simple edit (the generic `edit`/`update`
  tools with `type="txt"`, or a file edit, then `validate`). No reserved slot
  or ID range is needed. An update merge detects an ID that both the
  organisation and the new standard version added, reports it, and the user
  decides.
- Organisation-wide use: an organisation that wants one catalogue for several
  repositories distributes the TXT with its own CI. References resolve within
  each repository.
- Content questions (paraphrase instead of verbatim book text, IDs for
  patterns) are deferred to a later point (see 0.0190).

## Functional Suitability

> **1.0010**: Which rules apply to model fragments: how are they split, and in which order are they included?

TODO: answer pending. As far as the agent knows, the DSL needs an element to
be defined before a relationship refers to it, so the include order matters
and the relationships that cross systems go in the last model fragment. To be
verified in the probe.

> **1.0020**: How does a fragment name its workspace, and how is the include graph checked?

TODO: answer pending. Proposal: a frontmatter field `workspace: <uuid>` on every
`model` and `view` document; the offline check enforces that the root includes
exactly the fragments that name it (no orphan, no foreign include); in v1 a
fragment belongs to one workspace; only explicit file includes, no directory
or URL includes.

> **1.0030**: Which validation result counts as a pass?

TODO: answer pending. Proposal from the spike (TXT 4a09922d, Finding 2): an
offline Python check always runs (block, kind, include graph, allowlist,
references), the CLI `validate` and `inspect` run when configured, and a
result checked by the offline layer only is reported as not validated, never
as a pass.

## Performance Efficiency

> **2.0010**: How is the CLI latency handled?

TODO: answer pending. One CLI run is a JVM start of a few seconds. Proposal:
acceptable for a write or `validate`; `list_arc` and `get_arc` never call the
CLI. A write to a fragment validates a temporary copy of the workspace with the
candidate fragment.

## Compatibility

> **3.0010**: How is the Structurizr CLI provided and configured?

TODO: answer pending. Proposal: the pinned image
`structurizr/structurizr:2026.10.26-noble` behind a new `SPECMGR_STRUCTURIZR_*`
environment variable in `_envregistry`; mind the rootless Docker problem of
issue #274; tests that need Docker are skipped when it is missing; CI needs
Docker.

> **3.0020**: Do writes require the CLI?

TODO: answer pending. The agent recommends no: writes need the offline check
only, the CLI runs when configured, and `specmgr lint` and CI run the CLI.
Otherwise the MCP tools are unusable on a machine without Docker.

> **3.0030**: Which Structurizr facts must the first probe verify?

TODO: answer pending. Multi-line comment rules (the frontmatter block); the
include order of elements and relationships; `!include` of a single view
inside `views`; `workspace extends` of a root that itself uses `!include`.

## Interaction Capability

## Reliability

## Security

> **6.0010**: Which DSL directives are allowed?

TODO: answer pending. Running the CLI on a document runs code: `!script`
executes Groovy, Kotlin, Ruby or JavaScript, and `!plugin` loads Java.
Proposal: an offline allowlist that passes before any CLI run; reject
`!script`, `!plugin`, and URLs in `!include` and `workspace extends`; the only
exception is `!decisions <path> <the class of the #294 importer>`; run the
container with `--network none`.

## Maintainability

## Flexibility

## Safety

## More Information

Sources: GitHub issues #172, #228, #250, #267, #294; the feature plans of
feat-250-c4-structurizr-skills and feat-267-arch-rvw (on their branches);
TXT 4a09922d-bc32-4c03-86ba-d30ebc34e0b8; TXT
30983f27-f5aa-4d42-972e-5593f0c3ba09; QA 25bd5b93-a228-4d6c-8b70-d143dfd39444;
DEC 917cd16a-6509-4428-b196-a3f250b379ca.
