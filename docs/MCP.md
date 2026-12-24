# MCP Server Reference

Auto-generated from the live `biz.dfch.specmgr.server:mcp` registration --
do not edit by hand, run `specmgr mcp-docs` instead (see `AGENTS.md`).

46 resource(s), 2 resource template(s), 128 tool(s), 39 prompt(s).

## Table of Contents

- [Resources](#resources)
- [Resource Templates](#resource-templates)
- [Tools](#tools)
- [Prompts](#prompts)

## Resources

| Name | Description |
| --- | --- |
| [`specmgr://config`](#resource-config) | For every document domain (req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), the resolved absolute base directory and whether the domain's SPECMGR_*_DIR environment variable is explicitly set, plus a static `similarity` section for the semantic-similarity feature (feat-134): whether the `similarity` extra (fastembed) is installed (a spec lookup, never an import), whether the presence-based SPECMGR_SIMILARITY_DISABLED opt-out flag is set, the fixed model name, and the resolved model cache directory (FASTEMBED_CACHE_PATH if set, else <tempdir>/fastembed_cache, reported but never created), plus whether the presence-based SPECMGR_FEAT_WARMUP_DISABLED opt-out flag is set (the unified startup warmup's feat frontmatter/full-parse phases, feat-187-list-feat-timeout), and a static `plantuml` section for the PlantUML validation source (feat-185-uc-diagrams Phase 120): the presence-only state of the exactly-three source env vars (SPECMGR_PLANTUML_JAR/SPECMGR_PLANTUML_BIN/SPECMGR_PLANTUML_URL, each {set: bool}, never a value) plus `selected` -- the first-set-wins selection over them ("jar"/"bin"/"url"/"none"), and a static `diagram` section for the reference-graph label limit (feat-207-reference-graph Phase 120, REQ-010): the presence-only state of SPECMGR_DIAGRAM_MAX_TITLE ({set: bool}, never a value), the helper's validity flag ({valid: bool}), the frozen default (40), and `resolved` -- a derived value, the effective label limit the get_reference_diagram/get_reference_diagram_all tools render with (40 when unset or set-but-invalid, the set int otherwise). Static configuration only -- the tools' own dynamic runtime availability is their structured {available, reason, message} result, not part of this resource. Never discloses the value of any environment variable except the resolved cache path, only whether the relevant directory-path/opt-out env vars are present. |
| [`specmgr://dec/example`](#resource-dec_example) | A complete, valid sample decision document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://dec/template`](#resource-dec_template) | A DEC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new decision. |
| [`specmgr://dtais`](#resource-dtais) | What DTAIS is (Demonstration, Test, Analysis, Inspection, Special), the five valid `### AC-NNN (Method): ...` method words, and when and how to apply each, as raw markdown domain-knowledge guidance. |
| [`specmgr://ears`](#resource-ears) | The EARS (Easy Approach to Requirements Syntax) five requirement-phrasing templates (Ubiquitous requirements, Event-driven requirements, Unwanted behaviours, State-driven requirements, Optional features) and when to use each, as raw markdown domain-knowledge guidance. |
| [`specmgr://feat/example`](#resource-feat_example) | A complete, valid sample feature document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://feat/template`](#resource-feat_template) | A FEAT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new feature. |
| [`specmgr://gol/example`](#resource-gol_example) | A complete, valid sample goal document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://gol/template`](#resource-gol_template) | A GOL document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new goal. |
| [`specmgr://harness-bundle`](#resource-harness_bundle) | The packaged specmgr harness bundle as application/json: the complete agent-driven install protocol in the top-level `instructions` field plus every .opencode/{agent,command,skill}/ markdown file as a {path, sha256, content} entry in `files` (path relative to .opencode/, content verbatim). The active harness's own agent reads this resource and installs the files into its harness config root per the protocol -- byte-exact writes, sha256 skip/ask/verify, per-file report, never touching opencode.json. |
| [`specmgr://i18n`](#resource-i18n) | How language variants of the same artifact are stored and translated: the uniform sharded docs/{type}/{language}/<id[:2]>/ layout (English included) and the EN-slug basename rule, the language vocabulary and per-language heading tables, the tool surface honoring `language`, the exact never-translate list per domain (closed-vocabulary/schema-constant tokens, the prb problem_statement exemption), how to translate headings, the create-versus-update decision, and the guard/error semantics (feat is always English) -- raw markdown domain-knowledge guidance. |
| [`specmgr://iso25010`](#resource-iso25010) | The nine main characteristics (and their sub-characteristics) of the ISO/IEC 25010:2023 system/software product quality model, each with a description. |
| [`specmgr://iso29148`](#resource-iso29148) | The four requirement specifications of ISO/IEC/IEEE 29148:2018 (BRS, StRS, SyRS, SRS) -- the §3.2 abbreviations, the §5.4 mapping (verbatim), the §6.2-6.4 processes, the §8.2-8.5 example outlines, the §9.3-9.6 content clauses, the mapping to specmgr document types, and the §5.2.6 characteristics of a set of requirements -- as raw markdown domain-knowledge guidance. |
| [`specmgr://prb/example`](#resource-prb_example) | A complete, valid sample problem statement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://prb/template`](#resource-prb_template) | A PRB document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new problem statement. |
| [`specmgr://qa/example`](#resource-qa_example) | A complete, valid sample QA document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://qa/template`](#resource-qa_template) | A QA document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new QA document. |
| [`specmgr://rasci`](#resource-rasci) | What RASCI is (Responsible, Accountable, Support, Consulted, Informed), the five roles' standard definitions, and how RASCI differs from plain RACI, as raw markdown guidance. |
| [`specmgr://reference-graph`](#resource-reference_graph) | The frozen reference-graph rulebook: the deterministic PlantUML component-diagram emission layout (the 16-entry palette, the bracketed alias/label/truncation rules, the title override + defaults, the FEAT-exclusion rule, the bare-`feat-NNN` source-id rejection with the `list_feat` discovery pointer, the SCC cycle rule + red-arrow syntax, the construction semantics, the CLI file layout) plus the pointer at the UC rulebook §3–§6 for the validation chain reused as-is — raw markdown domain-knowledge guidance. |
| [`specmgr://req/example`](#resource-req_example) | A complete, valid sample requirement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://req/template`](#resource-req_template) | A REQ document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new requirement. |
| [`specmgr://rsk/example`](#resource-rsk_example) | A complete, valid sample risk document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://rsk/risk-matrix`](#resource-rsk_risk_matrix) | The 5x5 risk matrix: probability/impact scale anchors, the zone table, and the product thresholds (what 'high risk' and 'low risk' mean), as raw markdown domain-knowledge guidance. |
| [`specmgr://rsk/tara`](#resource-rsk_tara) | What TARA is (Transfer, Accept, Reduce, Avoid), the four valid `## Strategy` words, and when and how to apply each, as raw markdown domain-knowledge guidance. |
| [`specmgr://rsk/template`](#resource-rsk_template) | A risk document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new risk. |
| [`specmgr://set/example`](#resource-set_example) | A complete, valid sample set document as raw markdown -- frontmatter and body -- exercising the opaque `## Description` (prose, a list, a fenced code block, a nested H3 heading) and the mandatory `## Items` list with mixed reference tags (any of the shared 15-tag vocabulary), for use as a learning example. |
| [`specmgr://set/template`](#resource-set_template) | A set document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new set document. |
| [`specmgr://sop/example`](#resource-sop_example) | A complete, valid sample Standard Operating Procedure document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://sop/template`](#resource-sop_template) | A SOP document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new Standard Operating Procedure. |
| [`specmgr://svg/example`](#resource-svg_example) | A complete, valid sample svg document as raw SVG text -- the specmgr frontmatter block, the root `title` and `desc`, and a small diagram drawn only with allowlisted elements. |
| [`specmgr://svg/rules`](#resource-svg_rules) | The svg rulebook, as raw markdown: the body model (the specmgr block and the body), the accepted input form and the fix for each rejection (a DOCTYPE, another encoding, a prefixed or self-closing root), the closed security allowlist and its limit (it lowers the risk but is not a sanitizer guarantee), the text set searched by the similarity and reference tools, the language variants, and the recovery of a file whose specmgr block another tool removed (`adopt_svg` with the document id). |
| [`specmgr://svg/template`](#resource-svg_template) | An svg document template as raw SVG text -- the specmgr frontmatter block, the root `title` and `desc`, and a placeholder drawing -- for use as a starting point. |
| [`specmgr://sysrs/example`](#resource-sysrs_example) | A complete, valid sample System Requirements Specification document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://sysrs/template`](#resource-sysrs_template) | A SYSRS document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new System Requirements Specification. |
| [`specmgr://tsk/example`](#resource-tsk_example) | A complete, valid sample task list document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://tsk/template`](#resource-tsk_template) | A TSK document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new task list. |
| [`specmgr://txt/example`](#resource-txt_example) | A complete, valid sample free-form text document as raw markdown -- frontmatter and body -- exercising the free-form body (free H2/H3 headings, a list, a free-floating reference line) and the mandatory `## Updates` log with two ordered entries, for use as a learning example. |
| [`specmgr://txt/template`](#resource-txt_template) | A TXT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new free-form text document. |
| [`specmgr://uc/example`](#resource-uc_example) | A complete, valid sample use case document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://uc/plantuml`](#resource-uc_plantuml) | The frozen UC → PlantUML mapping and validation rulebook (per-UC usecase and package diagram mapping, sequence-skeleton attribution and UNATTRIBUTED marker grammar, the strict 3-source validation chain, the jar/bin and URL invocation contracts, the two-mode structure checker, and user-owned platform-adapter snippets) as raw markdown domain-knowledge guidance. |
| [`specmgr://uc/plantuml-example`](#resource-uc_plantuml_example) | The complete, fully attributed PlantUML sequence diagram for the packaged 'Buy Goods' example UC (every UNATTRIBUTED marker of the deterministic skeleton resolved by reasoned attribution, rulebook §2.9) as raw PlantUML source: not markdown, not a specmgr document (no frontmatter, not validate-able) -- text/plain. The model for the generate_uc_sequence_diagram prompt flow. |
| [`specmgr://uc/plantuml-template`](#resource-uc_plantuml_template) | The packaged PlantUML sequence-skeleton template (placeholder participants and mapping comments -- the shape get_uc_sequence_skeleton emits, rulebook §2.9) as raw PlantUML source: not markdown, not a specmgr document (no frontmatter, not validate-able) -- text/plain. |
| [`specmgr://uc/template`](#resource-uc_template) | A UC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new use case. |
| [`specmgr://vcr/example`](#resource-vcr_example) | A complete, valid sample verification case record document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`specmgr://vcr/template`](#resource-vcr_template) | A VCR document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new verification case record. |
| [`specmgr://version`](#resource-version) | Installed version number of the biz-dfch-specmgr package that backs this MCP server, plus the installed fastembed package version (the similarity extra's embedding backend) or null when that extra is not installed (read via importlib.metadata, never an import of fastembed itself; feat-134 Phase 7). Lets a client check compatibility without a tool round-trip. |

### Resource: config

- **URI:** `specmgr://config`
- **MIME type:** `application/json`

For every document domain (req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), the resolved absolute base directory and whether the domain's SPECMGR_*_DIR environment variable is explicitly set, plus a static `similarity` section for the semantic-similarity feature (feat-134): whether the `similarity` extra (fastembed) is installed (a spec lookup, never an import), whether the presence-based SPECMGR_SIMILARITY_DISABLED opt-out flag is set, the fixed model name, and the resolved model cache directory (FASTEMBED_CACHE_PATH if set, else <tempdir>/fastembed_cache, reported but never created), plus whether the presence-based SPECMGR_FEAT_WARMUP_DISABLED opt-out flag is set (the unified startup warmup's feat frontmatter/full-parse phases, feat-187-list-feat-timeout), and a static `plantuml` section for the PlantUML validation source (feat-185-uc-diagrams Phase 120): the presence-only state of the exactly-three source env vars (SPECMGR_PLANTUML_JAR/SPECMGR_PLANTUML_BIN/SPECMGR_PLANTUML_URL, each {set: bool}, never a value) plus `selected` -- the first-set-wins selection over them ("jar"/"bin"/"url"/"none"), and a static `diagram` section for the reference-graph label limit (feat-207-reference-graph Phase 120, REQ-010): the presence-only state of SPECMGR_DIAGRAM_MAX_TITLE ({set: bool}, never a value), the helper's validity flag ({valid: bool}), the frozen default (40), and `resolved` -- a derived value, the effective label limit the get_reference_diagram/get_reference_diagram_all tools render with (40 when unset or set-but-invalid, the set int otherwise). Static configuration only -- the tools' own dynamic runtime availability is their structured {available, reason, message} result, not part of this resource. Never discloses the value of any environment variable except the resolved cache path, only whether the relevant directory-path/opt-out env vars are present.

### Resource: dec_example

- **URI:** `specmgr://dec/example`
- **MIME type:** `text/markdown`

A complete, valid sample decision document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: dec_template

- **URI:** `specmgr://dec/template`
- **MIME type:** `text/markdown`

A DEC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new decision.

### Resource: dtais

- **URI:** `specmgr://dtais`
- **MIME type:** `text/markdown`

What DTAIS is (Demonstration, Test, Analysis, Inspection, Special), the five valid `### AC-NNN (Method): ...` method words, and when and how to apply each, as raw markdown domain-knowledge guidance.

### Resource: ears

- **URI:** `specmgr://ears`
- **MIME type:** `text/markdown`

The EARS (Easy Approach to Requirements Syntax) five requirement-phrasing templates (Ubiquitous requirements, Event-driven requirements, Unwanted behaviours, State-driven requirements, Optional features) and when to use each, as raw markdown domain-knowledge guidance.

### Resource: feat_example

- **URI:** `specmgr://feat/example`
- **MIME type:** `text/markdown`

A complete, valid sample feature document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: feat_template

- **URI:** `specmgr://feat/template`
- **MIME type:** `text/markdown`

A FEAT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new feature.

### Resource: gol_example

- **URI:** `specmgr://gol/example`
- **MIME type:** `text/markdown`

A complete, valid sample goal document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: gol_template

- **URI:** `specmgr://gol/template`
- **MIME type:** `text/markdown`

A GOL document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new goal.

### Resource: harness_bundle

- **URI:** `specmgr://harness-bundle`
- **MIME type:** `application/json`

The packaged specmgr harness bundle as application/json: the complete agent-driven install protocol in the top-level `instructions` field plus every .opencode/{agent,command,skill}/ markdown file as a {path, sha256, content} entry in `files` (path relative to .opencode/, content verbatim). The active harness's own agent reads this resource and installs the files into its harness config root per the protocol -- byte-exact writes, sha256 skip/ask/verify, per-file report, never touching opencode.json.

### Resource: i18n

- **URI:** `specmgr://i18n`
- **MIME type:** `text/markdown`

How language variants of the same artifact are stored and translated: the uniform sharded docs/{type}/{language}/<id[:2]>/ layout (English included) and the EN-slug basename rule, the language vocabulary and per-language heading tables, the tool surface honoring `language`, the exact never-translate list per domain (closed-vocabulary/schema-constant tokens, the prb problem_statement exemption), how to translate headings, the create-versus-update decision, and the guard/error semantics (feat is always English) -- raw markdown domain-knowledge guidance.

### Resource: iso25010

- **URI:** `specmgr://iso25010`
- **MIME type:** `text/markdown`

The nine main characteristics (and their sub-characteristics) of the ISO/IEC 25010:2023 system/software product quality model, each with a description.

### Resource: iso29148

- **URI:** `specmgr://iso29148`
- **MIME type:** `text/markdown`

The four requirement specifications of ISO/IEC/IEEE 29148:2018 (BRS, StRS, SyRS, SRS) -- the §3.2 abbreviations, the §5.4 mapping (verbatim), the §6.2-6.4 processes, the §8.2-8.5 example outlines, the §9.3-9.6 content clauses, the mapping to specmgr document types, and the §5.2.6 characteristics of a set of requirements -- as raw markdown domain-knowledge guidance.

### Resource: prb_example

- **URI:** `specmgr://prb/example`
- **MIME type:** `text/markdown`

A complete, valid sample problem statement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: prb_template

- **URI:** `specmgr://prb/template`
- **MIME type:** `text/markdown`

A PRB document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new problem statement.

### Resource: qa_example

- **URI:** `specmgr://qa/example`
- **MIME type:** `text/markdown`

A complete, valid sample QA document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: qa_template

- **URI:** `specmgr://qa/template`
- **MIME type:** `text/markdown`

A QA document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new QA document.

### Resource: rasci

- **URI:** `specmgr://rasci`
- **MIME type:** `text/markdown`

What RASCI is (Responsible, Accountable, Support, Consulted, Informed), the five roles' standard definitions, and how RASCI differs from plain RACI, as raw markdown guidance.

### Resource: reference_graph

- **URI:** `specmgr://reference-graph`
- **MIME type:** `text/markdown`

The frozen reference-graph rulebook: the deterministic PlantUML component-diagram emission layout (the 16-entry palette, the bracketed alias/label/truncation rules, the title override + defaults, the FEAT-exclusion rule, the bare-`feat-NNN` source-id rejection with the `list_feat` discovery pointer, the SCC cycle rule + red-arrow syntax, the construction semantics, the CLI file layout) plus the pointer at the UC rulebook §3–§6 for the validation chain reused as-is — raw markdown domain-knowledge guidance.

### Resource: req_example

- **URI:** `specmgr://req/example`
- **MIME type:** `text/markdown`

A complete, valid sample requirement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: req_template

- **URI:** `specmgr://req/template`
- **MIME type:** `text/markdown`

A REQ document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new requirement.

### Resource: rsk_example

- **URI:** `specmgr://rsk/example`
- **MIME type:** `text/markdown`

A complete, valid sample risk document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: rsk_risk_matrix

- **URI:** `specmgr://rsk/risk-matrix`
- **MIME type:** `text/markdown`

The 5x5 risk matrix: probability/impact scale anchors, the zone table, and the product thresholds (what 'high risk' and 'low risk' mean), as raw markdown domain-knowledge guidance.

### Resource: rsk_tara

- **URI:** `specmgr://rsk/tara`
- **MIME type:** `text/markdown`

What TARA is (Transfer, Accept, Reduce, Avoid), the four valid `## Strategy` words, and when and how to apply each, as raw markdown domain-knowledge guidance.

### Resource: rsk_template

- **URI:** `specmgr://rsk/template`
- **MIME type:** `text/markdown`

A risk document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new risk.

### Resource: set_example

- **URI:** `specmgr://set/example`
- **MIME type:** `text/markdown`

A complete, valid sample set document as raw markdown -- frontmatter and body -- exercising the opaque `## Description` (prose, a list, a fenced code block, a nested H3 heading) and the mandatory `## Items` list with mixed reference tags (any of the shared 15-tag vocabulary), for use as a learning example.

### Resource: set_template

- **URI:** `specmgr://set/template`
- **MIME type:** `text/markdown`

A set document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new set document.

### Resource: sop_example

- **URI:** `specmgr://sop/example`
- **MIME type:** `text/markdown`

A complete, valid sample Standard Operating Procedure document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: sop_template

- **URI:** `specmgr://sop/template`
- **MIME type:** `text/markdown`

A SOP document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new Standard Operating Procedure.

### Resource: svg_example

- **URI:** `specmgr://svg/example`
- **MIME type:** `image/svg+xml`

A complete, valid sample svg document as raw SVG text -- the specmgr frontmatter block, the root `title` and `desc`, and a small diagram drawn only with allowlisted elements.

### Resource: svg_rules

- **URI:** `specmgr://svg/rules`
- **MIME type:** `text/markdown`

The svg rulebook, as raw markdown: the body model (the specmgr block and the body), the accepted input form and the fix for each rejection (a DOCTYPE, another encoding, a prefixed or self-closing root), the closed security allowlist and its limit (it lowers the risk but is not a sanitizer guarantee), the text set searched by the similarity and reference tools, the language variants, and the recovery of a file whose specmgr block another tool removed (`adopt_svg` with the document id).

### Resource: svg_template

- **URI:** `specmgr://svg/template`
- **MIME type:** `image/svg+xml`

An svg document template as raw SVG text -- the specmgr frontmatter block, the root `title` and `desc`, and a placeholder drawing -- for use as a starting point.

### Resource: sysrs_example

- **URI:** `specmgr://sysrs/example`
- **MIME type:** `text/markdown`

A complete, valid sample System Requirements Specification document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: sysrs_template

- **URI:** `specmgr://sysrs/template`
- **MIME type:** `text/markdown`

A SYSRS document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new System Requirements Specification.

### Resource: tsk_example

- **URI:** `specmgr://tsk/example`
- **MIME type:** `text/markdown`

A complete, valid sample task list document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: tsk_template

- **URI:** `specmgr://tsk/template`
- **MIME type:** `text/markdown`

A TSK document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new task list.

### Resource: txt_example

- **URI:** `specmgr://txt/example`
- **MIME type:** `text/markdown`

A complete, valid sample free-form text document as raw markdown -- frontmatter and body -- exercising the free-form body (free H2/H3 headings, a list, a free-floating reference line) and the mandatory `## Updates` log with two ordered entries, for use as a learning example.

### Resource: txt_template

- **URI:** `specmgr://txt/template`
- **MIME type:** `text/markdown`

A TXT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new free-form text document.

### Resource: uc_example

- **URI:** `specmgr://uc/example`
- **MIME type:** `text/markdown`

A complete, valid sample use case document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: uc_plantuml

- **URI:** `specmgr://uc/plantuml`
- **MIME type:** `text/markdown`

The frozen UC → PlantUML mapping and validation rulebook (per-UC usecase and package diagram mapping, sequence-skeleton attribution and UNATTRIBUTED marker grammar, the strict 3-source validation chain, the jar/bin and URL invocation contracts, the two-mode structure checker, and user-owned platform-adapter snippets) as raw markdown domain-knowledge guidance.

### Resource: uc_plantuml_example

- **URI:** `specmgr://uc/plantuml-example`
- **MIME type:** `text/plain`

The complete, fully attributed PlantUML sequence diagram for the packaged 'Buy Goods' example UC (every UNATTRIBUTED marker of the deterministic skeleton resolved by reasoned attribution, rulebook §2.9) as raw PlantUML source: not markdown, not a specmgr document (no frontmatter, not validate-able) -- text/plain. The model for the generate_uc_sequence_diagram prompt flow.

### Resource: uc_plantuml_template

- **URI:** `specmgr://uc/plantuml-template`
- **MIME type:** `text/plain`

The packaged PlantUML sequence-skeleton template (placeholder participants and mapping comments -- the shape get_uc_sequence_skeleton emits, rulebook §2.9) as raw PlantUML source: not markdown, not a specmgr document (no frontmatter, not validate-able) -- text/plain.

### Resource: uc_template

- **URI:** `specmgr://uc/template`
- **MIME type:** `text/markdown`

A UC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new use case.

### Resource: vcr_example

- **URI:** `specmgr://vcr/example`
- **MIME type:** `text/markdown`

A complete, valid sample verification case record document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Resource: vcr_template

- **URI:** `specmgr://vcr/template`
- **MIME type:** `text/markdown`

A VCR document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new verification case record.

### Resource: version

- **URI:** `specmgr://version`
- **MIME type:** `application/json`

Installed version number of the biz-dfch-specmgr package that backs this MCP server, plus the installed fastembed package version (the similarity extra's embedding backend) or null when that extra is not installed (read via importlib.metadata, never an import of fastembed itself; feat-134 Phase 7). Lets a client check compatibility without a tool round-trip.

## Resource Templates

| Name | Description |
| --- | --- |
| [`specmgr://i18n/headings/{language}`](#resource-template-i18n_headings) | The heading-mapping table of one language as JSON: a flat object mapping each translated heading text to its canonical English heading text (the table the parsers apply to a language variant and the translate_artifact flow translates headings with). Read-only; `en` is canonical and has no table, and a language without a packaged table is an error. |
| [`specmgr://schema-history/{type}`](#resource-template-schema_history) | The schema history of one document type as raw markdown: one entry per schema version, newest first, each with what changed, the sections it introduced, whether existing documents must change, and the conversion steps (always: set only `version` to the current value and validate(full=True) first). The versions a type accepts on read are the entries of its current major. Every version error names this URI. An unknown type is an error. |

### Resource Template: i18n_headings

- **URI template:** `specmgr://i18n/headings/{language}`
- **MIME type:** `application/json`

The heading-mapping table of one language as JSON: a flat object mapping each translated heading text to its canonical English heading text (the table the parsers apply to a language variant and the translate_artifact flow translates headings with). Read-only; `en` is canonical and has no table, and a language without a packaged table is an error.

### Resource Template: schema_history

- **URI template:** `specmgr://schema-history/{type}`
- **MIME type:** `text/markdown`

The schema history of one document type as raw markdown: one entry per schema version, newest first, each with what changed, the sections it introduced, whether existing documents must change, and the conversion steps (always: set only `version` to the current value and validate(full=True) first). The versions a type accepts on read are the entries of its current major. Every version error names this URI. An unknown type is an error.

## Tools

| Name | Description |
| --- | --- |
| [`adopt_svg`](#tool-adopt_svg) | Store the SVG file at `path` as an svg document: `create_svg` for a file, for images too large to pass as text (pass an absolute path; the server's working directory may differ from yours). The file is read and stored under the rules of `create_svg`: a fresh specmgr block, one block inside the file discarded unread, the root `title` from the file or from `title` (inserted when the file has none). The file at `path` is never changed or moved, unless it is the stored file of the document itself. With the `id` of an existing document the call imports the file again for that document instead (a regenerated diagram, or a stored file another tool damaged, for example one whose specmgr block an optimizer removed -- `path` may then be the stored file itself): when the stored document parses, its frontmatter is kept (`updated` bumped) and its body replaced; when it does not, a fresh block with that `id` is written, except when the stored block was written with a newer schema version: then nothing is written and a non-raising `ValidateResult` (`valid=False`) carries the error `written with a newer schema version` (upgrade SpecMgr, or ask the user whether the version was raised by hand); either way the document keeps its id, path and file name; when the file has no root `title` and no `title` is passed, the stored document's title is carried over. For EN an `id` that names no document raises `SvgNotFoundError`. With a non-default `language` (a lowercase two-letter code, e.g. 'de') `id` is required and names the EN source (a missing EN source raises `SvgNotFoundError`): the variant is created when it does not exist yet and imported again when it does. Returns `AdoptSvgResult`: the stored document's frontmatter and its absolute path. A content-validation failure returns a non-raising `ValidateResult` (`valid=False`, a single message capped at 300 chars) and changes nothing (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e). A `path` without the suffix `.svg`, a malformed `language` or one with no packaged heading-mapping table, a malformed `id`, a missing `id` for a non-default `language`, and a `title` that is blank or contains `]]>` or a character XML 1.0 does not allow are a `ValueError` raised before any file access; a missing or unreadable `path` raises the `OSError`-family error (`FileNotFoundError`, ...). The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample. The accepted input form and the security allowlist are in the `specmgr://svg/rules` resource. |
| [`check_translation_drift`](#tool-check_translation_drift) | Read-only. Compare a translated language variant with its source document (the 'en' source by default) and report both drift kinds in one structured, non-raising `TranslationDriftResult`. `type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg (feat documents are always English and are rejected with a ValueError); `id` the artifact's id (shared by both languages); `language` the translated variant (never 'en'); `source_language` (default 'en') the language compared against. STRUCTURAL drift: every section heading of both documents is mapped back to canonical English through the language's heading table (the free text of Option N:/Step N:/Extension N./AC-NNN (Method): headings is ignored, only the schema-constant token is compared; timestamp-led update entries are not compared) and `structural` lists each `missing` (a source section the variant lacks), `extra` (a variant section the source lacks) and `reordered` section with its canonical `heading`, `path`, `level` and positions; a document that fails to parse is an `unparseable` finding carrying the parse error (byte-identical to list_<d>'s failure text), never raised. For `svg` (an image) structure is not compared: the only structural finding is `unparseable`, never `missing`, `extra` or `reordered`, and the timestamps are read from the specmgr metadata block. STALENESS: `stale` is true iff the source's frontmatter `updated` is strictly newer than the variant's (compared as offset-aware datetimes; equal is not stale), with both timestamps, the signed `source_ahead_by_seconds`, and `staleness_error` when a timestamp is missing or unparseable. `in_sync` is true iff there is no structural finding, the variant is not stale and staleness could be determined. Wording, prose, frontmatter values and prb's English problem_statement are never compared. A source or variant that does not exist at all raises the domain's not-found error; invalid type/id/language (path-injection, wrong shape, a language without a heading table, language 'en', equal languages) is a ValueError raised before any file access. It writes, creates and invalidates nothing; to translate or update a variant use the translate_artifact prompt. |
| [`create_dec`](#tool-create_dec) | Create a new decision: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the decision base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_dec_schema` tool (the generated JSON Schema); the `get_dec_template`/`get_dec_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_dec` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/dec/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing decision instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `DecNotFoundError`), and the variant is written to docs/dec/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_feat`](#tool-create_feat) | Create a new feature: assigns a fresh id (caller-chosen via the optional 'id' parameter, or defaulted to feat-0-<slug-from-title> when omitted -- no max+1 auto-generation), derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the feature base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. Content validation runs BEFORE the id-shape `ValueError` and already-existing-id/folder `FileExistsError` guards, so a compound failure (invalid content + a malformed or already-existing id) returns the `ValidateResult` and the guard never runs in that call; each guard still raises whenever the content is valid. The structure reference is the `get_feat_schema` tool (the generated JSON Schema); the `get_feat_template`/`get_feat_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_feat` tool to fetch the full document afterward. |
| [`create_gol`](#tool-create_gol) | Create a new goal: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the goal base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_gol_schema` tool (the generated JSON Schema); the `get_gol_template`/`get_gol_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_gol` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/gol/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing goal instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `GolNotFoundError`), and the variant is written to docs/gol/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_prb`](#tool-create_prb) | Create a new Problem Statement: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the problem statement base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_prb_schema` tool (the generated JSON Schema); the `get_prb_template`/`get_prb_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_prb` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/prb/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing problem statement instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `PrbNotFoundError`), and the variant is written to docs/prb/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_qa`](#tool-create_qa) | Create a new Question and Answer (QA) document: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the QA base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_qa_schema` tool (the generated JSON Schema); the `get_qa_template`/`get_qa_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_qa` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/qa/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing QA document instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `QaNotFoundError`), and the variant is written to docs/qa/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_req`](#tool-create_req) | Create a new requirement: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the requirement base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_req_schema` tool (the generated JSON Schema); the `get_req_template`/`get_req_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_req` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/req/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing requirement instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `ReqNotFoundError`), and the variant is written to docs/req/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_rsk`](#tool-create_rsk) | Create a new risk: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the risk base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_rsk_schema` tool (the generated JSON Schema); the `get_rsk_template`/`get_rsk_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_rsk` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/rsk/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing risk instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `RskNotFoundError`), and the variant is written to docs/rsk/{language}/<id[:2]>/ under the EN source's exact file name with `status` open; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_set`](#tool-create_set) | Create a new set document: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the set base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_set_schema` tool (the generated JSON Schema); the `get_set_template`/`get_set_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_set` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/set/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing set document instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `SetNotFoundError`), and the variant is written to docs/set/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_sop`](#tool-create_sop) | Create a new Standard Operating Procedure: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the SOP base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_sop_schema` tool (the generated JSON Schema); the `get_sop_template`/`get_sop_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_sop` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/sop/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing Standard Operating Procedure instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `SopNotFoundError`), and the variant is written to docs/sop/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_svg`](#tool-create_svg) | Create a new svg document from SVG text: assigns a fresh id, writes a fresh specmgr frontmatter block (the `metadata` element with id="specmgr", status draft) as the first child of the root `svg` element, validates the complete file and writes it to docs/svg/en/<id[:2]>/<uuid>-<slug>.svg (the slug from the root `title`). `content` is the body (the SVG text); one specmgr block inside it is discarded unread, while two blocks, or id="specmgr" on another element, are a content failure. The root `title` element is the artifact title: when `content` has none, pass `title` and it is inserted (XML-escaped) as the first child of the root; `content` without a root `title` and without `title`, an empty root `title`, and a `title` for content that already has a root `title` are content failures. For a file on disk (for example a large diagram export) use `adopt_svg` with its path instead of passing its text. A content-validation failure returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it) instead of raising; nothing is written in that case (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e). The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample. The accepted input form and the security allowlist are in the `specmgr://svg/rules` resource. Returns the newly created document's frontmatter only; use `get_svg` to read it afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language: omitted/'en' = a new document with a fresh id (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing svg document: `id` -- the shared id of the existing EN source document -- is then required, the EN source must exist (else `SvgNotFoundError`), and the variant is written to docs/svg/{language}/<id[:2]>/ under the EN source's exact file name with status draft. An existing variant is never overwritten (`FileExistsError`; use `adopt_svg` with the id to import a file again). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, an `id` for the default language, a malformed `id`, and a `title` that is blank or contains `]]>` or a character XML 1.0 does not allow are a `ValueError` raised before any file access. |
| [`create_sysrs`](#tool-create_sysrs) | Create a new System Requirements Specification: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the System Requirements Specification base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_sysrs_schema` tool (the generated JSON Schema); the `get_sysrs_template`/`get_sysrs_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_sysrs` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/sysrs/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing System Requirements Specification instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `SysrsNotFoundError`), and the variant is written to docs/sysrs/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_tsk`](#tool-create_tsk) | Create a new task list: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the task list base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_tsk_schema` tool (the generated JSON Schema); the `get_tsk_template`/`get_tsk_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_tsk` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/tsk/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing task list instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `TskNotFoundError`), and the variant is written to docs/tsk/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_txt`](#tool-create_txt) | Create a new free-form text document: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the free-form text base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_txt_schema` tool (the generated JSON Schema); the `get_txt_template`/`get_txt_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_txt` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/txt/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing free-form text document instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `TxtNotFoundError`), and the variant is written to docs/txt/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_uc`](#tool-create_uc) | Create a new use case: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the use-case base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_uc_schema` tool (the generated JSON Schema); the `get_uc_template`/`get_uc_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_uc` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/uc/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing use case instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `UcNotFoundError`), and the variant is written to docs/uc/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`create_vcr`](#tool-create_vcr) | Create a new verification case record: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the verification case record base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_vcr_schema` tool (the generated JSON Schema); the `get_vcr_template`/`get_vcr_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_vcr` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/vcr/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing verification case record instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `VcrNotFoundError`), and the variant is written to docs/vcr/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access. |
| [`delete`](#tool-delete) | Permanently delete an existing document from disk across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg). Resolves the document by `id`, takes the domain lock, and removes it: the single `*.md` file (`*.svg` for `svg`) for every single-file domain (every whole-body domain except `feat`), or the entire `<base>/<id>/` folder for `feat`. Returns the deleted path as a string. An invalid `id` (path-injection attempt or wrong format) is a `ValueError` raised before any file access; a missing document is the domain's own `XNotFoundError`; an I/O failure is a `DeleteError`. This is the sole delete entry point -- the former per-domain `delete_<d>` tools are removed. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to delete: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), deleting that variant file ONLY -- the EN file stays untouched. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access. |
| [`edit`](#tool-edit) | Surgical, exact-match string replacement of an existing document's frontmatter-stripped body across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg). Read the current body via the corresponding `get_<d>(id, raw=True)` first -- the read-before-edit step is a client convention, not server-enforced. Use `edit` for a surgical string replacement within an existing body; use the generic `update` tool for a whole-body or line-range replacement instead. The YAML frontmatter is never addressable (body only). The edit is 2-fold: stage 1 requires `old_str` to match the on-disk body byte-exactly -- uniquely, unless `replace_all` is `true`, in which case every exact occurrence is rewritten -- and stage 2 validates the *edited* body as a whole document; the document is written to disk only if both stages pass, and nothing is written on any failure (the file stays byte-unchanged). An empty `new_str` is a pure deletion (legal iff stage 2 validates). Matching is pure byte-exact with no line-ending normalization (an `old_str` containing `\n` will not match a CRLF body), no BOM handling, and no fuzzy/regex fallback. For `svg` the body is the SVG text of the file without its specmgr metadata block (the text `get_svg(raw=True)` returns), so `old_str` never matches inside the block; one specmgr block the replacement brings in is removed unread, two blocks or `id="specmgr"` on another element are a content failure, and the edited result must keep a non-empty root `title`. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- and a truly-absent id still raises the domain's not-found error. A stage-2 content-validation failure on the post-edit result returns a non-raising `ValidateResult` (`valid=False`, `errors=[{message}]`) with the message capped at 300 chars as the generic `validate` tool caps it, instead of raising `AssertionError`/`pydantic.ValidationError` (DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). Stage-1's not-found/multiple-matches guards and every caller-usage `ValueError` (invalid `id` shape, unknown `type`, identical input, empty `old_str`) still raise. An invalid `id` (path-injection attempt or wrong format for `type`) is a `ValueError` raised before any file access. Returns the updated frontmatter only (no body; `updated` bumped) on success; use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to edit: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), matched against and written to that file ONLY -- the EN file's content and `updated` timestamp stay untouched -- with the stage-2 validation going through that language's heading-mapping table. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access. |
| [`find_related`](#tool-find_related) | Find the documents most semantically related to an existing document, given its `type`/`id`, ranked by cosine similarity of local sentence embeddings (`fastembed`/`bge-small`, the `similarity` extra). By default every whole-body domain is searched (req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg; an `svg` image is matched on its root `title` and root `desc` text only) -- restrict with `target_types`; the source document itself is excluded from the results. Returns up to `top_k` (default 10, validated 1..100) hits as `{type, id, title, status, path, score}` rows, sorted by `score` descending; `min_score` (default: no filter) is an inclusive cosine lower bound. An unparseable candidate still appears, embedded from its full raw text (an `svg` file from the marker only), with `id = null` and the `<failed to parse>` marker title/status. When the embedding feature is unavailable (`SPECMGR_SIMILARITY_DISABLED` present, or the backend/model fails to load), returns the structured `{available: false, reason, message}` result instead of raising. A bad `type`/`id`/`target_types`/`top_k` is a `ValueError` before any filesystem access; a missing source is the domain's own `XNotFoundError`. |
| [`find_similar_text`](#tool-find_similar_text) | Find the documents most semantically similar to a free-form `query` text (for pre-creation dedup/discovery checks), ranked by cosine similarity of local sentence embeddings (`fastembed`/`bge-small`, the `similarity` extra). By default every whole-body domain is searched (req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg; an `svg` image is matched on its root `title` and root `desc` text only) -- restrict with `target_types`. Returns up to `top_k` (default 10, validated 1..100) hits as `{type, id, title, status, path, score}` rows, sorted by `score` descending; `min_score` (default: no filter) is an inclusive cosine lower bound. An unparseable candidate still appears, embedded from its full raw text (an `svg` file from the marker only), with `id = null` and the `<failed to parse>` marker title/status. When the embedding feature is unavailable (`SPECMGR_SIMILARITY_DISABLED` present, or the backend/model fails to load), returns the structured `{available: false, reason, message}` result instead of raising. A bad `target_types`/`top_k` is a `ValueError` before any filesystem access. |
| [`get_dec`](#tool-get_dec) | Read, parse, and return a full decision document (frontmatter and body) by its id. The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/dec/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/dec/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- for a language variant, against list_dec(language=...) on the same file. An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_dec` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). |
| [`get_dec_example`](#tool-get_dec_example) | Return a complete, valid sample decision document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_dec_schema`](#tool-get_dec_schema) | Return the DEC domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_dec_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_dec_template`](#tool-get_dec_template) | Return a DEC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new decision. |
| [`get_feat`](#tool-get_feat) | Read, parse, and return a full feature document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; get_feat always fully parses, so its `error` text is the full-fidelity authority for this document -- byte-identical to list_feat's own failed-row `error` for the same file once list_feat's background warmup (or this very call) has fully parsed it; before that (or under SPECMGR_FEAT_WARMUP_DISABLED), list_feat's row may carry a transiently-healthy or dirty-stage-specific error instead (DEC 3982712a-a46b-4b2b-809f-9c6925a49b44, time-qualifying DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c for feat only; every other domain's list/get error byte-identity stays unconditional). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_feat` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). |
| [`get_feat_example`](#tool-get_feat_example) | Return a complete, valid sample feature document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_feat_schema`](#tool-get_feat_schema) | Return the FEAT domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_feat_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_feat_template`](#tool-get_feat_template) | Return a FEAT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new feature. |
| [`get_gol`](#tool-get_gol) | Read, parse, and return a full goal document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_gol` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/gol/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/gol/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_gol(language=...)'s failed row for the same file. |
| [`get_gol_example`](#tool-get_gol_example) | Return a complete, valid sample goal document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_gol_schema`](#tool-get_gol_schema) | Return the GOL domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_gol_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_gol_template`](#tool-get_gol_template) | Return a GOL document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new goal. |
| [`get_prb`](#tool-get_prb) | Read, parse, and return a full problem statement document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_prb` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/prb/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/prb/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_prb(language=...)'s failed row for the same file. |
| [`get_prb_example`](#tool-get_prb_example) | Return a complete, valid sample problem statement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_prb_schema`](#tool-get_prb_schema) | Return the PRB domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_prb_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_prb_template`](#tool-get_prb_template) | Return a PRB document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new problem statement. |
| [`get_qa`](#tool-get_qa) | Read, parse, and return a full QA document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_qa` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/qa/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/qa/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_qa(language=...)'s failed row for the same file. |
| [`get_qa_example`](#tool-get_qa_example) | Return a complete, valid sample QA document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_qa_schema`](#tool-get_qa_schema) | Return the QA domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_qa_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_qa_template`](#tool-get_qa_template) | Return a QA document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new QA document. |
| [`get_reference_diagram`](#tool-get_reference_diagram) | Render and return the deterministic PlantUML component diagram of one source document's reference neighbourhood (the frozen rulebook specmgr://reference-graph §2–§5): one node per artifact (label = the document title, truncated to SPECMGR_DIAGRAM_MAX_TITLE, default 40), a stereotype + colour per artifact type, nodes grouped into per-domain curly-brace component groups (one per non-empty domain, closed with `}` -- the 2026-10-15 corrected form), one label-free edge per unique reference (`{src} --> {dst}`, the referenced item carries the incoming arrow), every edge lying on a cycle (SCC-based) drawn with the red label-free `-[#red]->` arrow, and every reference whose target cannot be resolved on disk drawn as a top-level `<<UNRESOLVED>>` node. `type` is the source document's domain (one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg) and `id` the source's own identifier; `depth` (1..5, default 1) is the forward BFS depth; `reverse=True` is additive (the forward expansion to `depth` plus the direct incoming references to the source, direct-only on the incoming side); `include_feat=False` drops every FEAT node except the explicitly requested source (then every edge touching a dropped node); `title` overrides the diagram title (default: the source's H1; sanitized but never truncated). Guard order: `id` (path-injection attempt or wrong format -- for `type="feat"` the full feat-NNN-slug only; a bare feat-NNN is rejected, use list_feat to discover the exact id) and `depth` are both a `ValueError` raised before any filesystem access; a missing source raises the source domain's own `XNotFoundError`; an existing-but-broken source returns the non-raising `ParseFailureResult` (`error`/`path`/`id`, the `error` text byte-identical to the domain's `list_<d>` failed-row `error` for the same file (DEC 9080b37c) for the 15 whole-body domains -- time-qualified by DEC 3982712a for `feat`). Returns PlantUML source (not a specmgr document) -- run it through `specmgr plantuml-check` (CLI) or the `validate_plantuml` tool for a validation verdict. |
| [`get_reference_diagram_all`](#tool-get_reference_diagram_all) | Render and return the deterministic PlantUML component diagram of the whole reference registry (the frozen rulebook specmgr://reference-graph §2–§5, the registry-wide construction of §3.3): one node per parseable document across all 15 domains (broken documents are skipped -- the render never fails for content), one label-free edge per unique reference (`{src} --> {dst}`, the referenced item carries the incoming arrow), every edge lying on a cycle (SCC-based) drawn with the red label-free `-[#red]->` arrow, and every reference whose target cannot be resolved on disk drawn as a top-level `<<UNRESOLVED>>` node. Node labels are truncated to SPECMGR_DIAGRAM_MAX_TITLE (default 40). `include_feat=False` drops every FEAT node (then every edge touching a dropped node); `title` overrides the diagram title (default: `Reference Graph`; sanitized but never truncated). Returns PlantUML source (not a specmgr document) -- run it through `specmgr plantuml-check` (CLI) or the `validate_plantuml` tool for a validation verdict. |
| [`get_req`](#tool-get_req) | Read, parse, and return a full requirement document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_req` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/req/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/req/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_req(language=...)'s failed row for the same file. |
| [`get_req_example`](#tool-get_req_example) | Return a complete, valid sample requirement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_req_schema`](#tool-get_req_schema) | Return the REQ domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_req_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_req_template`](#tool-get_req_template) | Return a REQ document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new requirement. |
| [`get_rsk`](#tool-get_rsk) | Read, parse, and return a full risk document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_rsk` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/rsk/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/rsk/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_rsk(language=...)'s failed row for the same file. |
| [`get_rsk_example`](#tool-get_rsk_example) | Return a complete, valid sample risk document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_rsk_schema`](#tool-get_rsk_schema) | Return the RSK domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_rsk_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_rsk_template`](#tool-get_rsk_template) | Return a risk document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new risk. |
| [`get_set`](#tool-get_set) | Read, parse, and return a full set document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_set` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/set/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/set/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_set(language=...)'s failed row for the same file. |
| [`get_set_example`](#tool-get_set_example) | Return a complete, valid sample set document as raw markdown -- frontmatter and body -- exercising the opaque `## Description` (prose, a list, a fenced code block, a nested H3 heading) and the mandatory `## Items` list with mixed reference tags (any of the shared 15-tag vocabulary), for use as a learning example. |
| [`get_set_schema`](#tool-get_set_schema) | Return the set domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_set_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_set_template`](#tool-get_set_template) | Return a set document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new set document. |
| [`get_sop`](#tool-get_sop) | Read, parse, and return a full SOP document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_sop` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/sop/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/sop/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_sop(language=...)'s failed row for the same file. |
| [`get_sop_example`](#tool-get_sop_example) | Return a complete, valid sample Standard Operating Procedure document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_sop_schema`](#tool-get_sop_schema) | Return the SOP domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_sop_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_sop_template`](#tool-get_sop_template) | Return a SOP document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new Standard Operating Procedure. |
| [`get_svg`](#tool-get_svg) | Read and parse an svg document by its id and return its frontmatter, its title (the root `title` text), its `desc` (the root `desc` text) and its text set -- never the image body. Pass raw=True to return the body instead: the SVG text of the file with the specmgr frontmatter block removed, the text the generic `update`/`edit` tools address. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`; combining it with raw=False raises ValueError. Numbered output must never be fed back verbatim as content -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising, also for raw=True; its `error` text is byte-identical to the `list_svg` failed row for the same file (DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c); for a file without a specmgr block it names the fix (`adopt_svg` with the file's own path and the document's id). An invalid id (path-injection attempt or wrong format) is a ValueError, raised before any file access. The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/svg/en/ document; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/svg/{language}/<id[:2]>/. The language is shape-validated before any file access, and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`get_svg_example`](#tool-get_svg_example) | Return a complete, valid sample svg document as raw SVG text -- the specmgr frontmatter block (a `metadata` element with id="specmgr" holding the YAML frontmatter as CDATA) as the first child of the root `svg` element, the root `title` (the artifact title) and `desc`, and a small diagram drawn only with allowlisted elements -- for use as a learning example. |
| [`get_svg_schema`](#tool-get_svg_schema) | Return the svg domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of a document (the frontmatter, the root `title` and `desc` texts and the text set; the image body is not part of it), not the SVG view (call `get_svg_template` for the authoring starting point and `specmgr://svg/rules` for the accepted input form). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker. |
| [`get_svg_template`](#tool-get_svg_template) | Return an svg document template as raw SVG text -- the specmgr frontmatter block, the root `title` and `desc`, and a placeholder drawing, populated with short placeholder ('blind text') content -- for use as a starting point. specmgr never draws images: a real image comes from a tool such as Structurizr or PlantUML and is stored with `create_svg` or `adopt_svg`. |
| [`get_sysrs`](#tool-get_sysrs) | Read, parse, and return a full System Requirements Specification document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_sysrs` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/sysrs/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/sysrs/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_sysrs(language=...)'s failed row for the same file. |
| [`get_sysrs_example`](#tool-get_sysrs_example) | Return a complete, valid sample System Requirements Specification document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_sysrs_schema`](#tool-get_sysrs_schema) | Return the SYSRS domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_sysrs_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_sysrs_template`](#tool-get_sysrs_template) | Return a SYSRS document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new System Requirements Specification. |
| [`get_tsk`](#tool-get_tsk) | Read, parse, and return a full task list document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_tsk` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/tsk/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/tsk/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_tsk(language=...)'s failed row for the same file. |
| [`get_tsk_example`](#tool-get_tsk_example) | Return a complete, valid sample task list document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_tsk_schema`](#tool-get_tsk_schema) | Return the TSK domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_tsk_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_tsk_template`](#tool-get_tsk_template) | Return a TSK document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new task list. |
| [`get_txt`](#tool-get_txt) | Read, parse, and return a full free-form text document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_txt` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/txt/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/txt/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_txt(language=...)'s failed row for the same file. |
| [`get_txt_example`](#tool-get_txt_example) | Return a complete, valid sample free-form text document as raw markdown -- frontmatter and body -- exercising the free-form body (free H2/H3 headings, a list, a free-floating reference line) and the mandatory `## Updates` log with two ordered entries, for use as a learning example. |
| [`get_txt_schema`](#tool-get_txt_schema) | Return the TXT domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_txt_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_txt_template`](#tool-get_txt_template) | Return a TXT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new free-form text document. |
| [`get_uc`](#tool-get_uc) | Read, parse, and return a full use-case document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_uc` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/uc/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/uc/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_uc(language=...)'s failed row for the same file. |
| [`get_uc_diagram`](#tool-get_uc_diagram) | Render and return the deterministic PlantUML usecase diagram for one use case (the frozen rulebook specmgr://uc/plantuml §2.5): one `usecase` node (title + level stereotype), one `actor` node per distinct cleaned actor label, plain associations. Read-only: the id is path-safety-guarded (a wrong-format id is a ValueError before any file access) and the document is read cache-aware; a document that exists but fails to parse returns the non-raising ParseFailureResult (`error`/`path`/`id`, the feat-150 precedent), and a truly absent id raises the domain's not-found error. Returns PlantUML source (not a specmgr document) -- run it through the validate_plantuml tool for a validation verdict. |
| [`get_uc_example`](#tool-get_uc_example) | Return a complete, valid sample use case document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_uc_plantuml_example`](#tool-get_uc_plantuml_example) | Return the complete, fully attributed PlantUML sequence diagram for the packaged 'Buy Goods' example UC as raw PlantUML source, verbatim -- the model for the generate_uc_sequence_diagram prompt flow (rulebook §2.9 attribution, every UNATTRIBUTED marker resolved). The file is not markdown and not a specmgr document (no frontmatter, not validate-able). Reads the packaged data file fresh on every call. |
| [`get_uc_plantuml_template`](#tool-get_uc_plantuml_template) | Return the packaged PlantUML sequence-skeleton template (placeholder participants and mapping comments -- the shape get_uc_sequence_skeleton emits, rulebook §2.9) as raw PlantUML source, verbatim. The file is not markdown and not a specmgr document (no frontmatter, not validate-able). Reads the packaged data file fresh on every call. |
| [`get_uc_schema`](#tool-get_uc_schema) | Return the UC domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_uc_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_uc_sequence_skeleton`](#tool-get_uc_sequence_skeleton) | Render and return the deterministic PlantUML sequence-diagram skeleton for one use case (the frozen rulebook specmgr://uc/plantuml §2.9): participants, the preconditions note, the trigger (virtual step 0, receiver fixed to the system), the ordinal steps, the `alt` fragments, the final notes -- and every message the §2.9.3 attribution rule cannot pre-fill as one of the three frozen `UNATTRIBUTED` marker lines. Read-only: the id is path-safety-guarded (a wrong-format id is a ValueError before any file access) and the document is read cache-aware; a document that exists but fails to parse returns the non-raising ParseFailureResult (`error`/`path`/`id`, the feat-150 precedent), and a truly absent id raises the domain's not-found error. The skeleton is the starting point of the generate_uc_sequence_diagram prompt flow (the agent attributes the markers, validates via validate_plantuml, and writes the .puml file host-native; no specmgr tool writes .puml). |
| [`get_uc_template`](#tool-get_uc_template) | Return a UC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new use case. |
| [`get_use_case_package_diagram`](#tool-get_use_case_package_diagram) | Render and return the deterministic PlantUML package diagram for a set of use cases (the frozen rulebook specmgr://uc/plantuml §2.7): one `usecase` node per document in the given order, the deduplicated actor union, and the `<<include>>`/`<<extend>>`/superordinate edges from `Related Use Cases`. ids=None = every UC in list_uc order (list_uc failed rows -- existing-but-broken documents -- become skipped slots); an id missing on disk or existing-but-broken becomes the same skipped slot, and any reference that does not resolve to a parsed slot in the package (including legacy UC-NNN tokens) takes the deterministic 'Unresolved UC reference' note -- the render never fails on an id or a reference. Read-only: every given id is path-safety-guarded (a wrong-format id is a ValueError before any file access) and the documents are read cache-aware. Returns PlantUML source -- run it through the validate_plantuml tool for a validation verdict. |
| [`get_vcr`](#tool-get_vcr) | Read, parse, and return a full verification case record document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_vcr` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/vcr/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/vcr/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_vcr(language=...)'s failed row for the same file. |
| [`get_vcr_example`](#tool-get_vcr_example) | Return a complete, valid sample verification case record document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example. |
| [`get_vcr_schema`](#tool-get_vcr_schema) | Return the VCR domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_vcr_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document. |
| [`get_vcr_template`](#tool-get_vcr_template) | Return a VCR document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new verification case record. |
| [`list_dec`](#tool-list_dec) | Ids, titles, statuses, and refs of decisions in the configured decision base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_dec tool instead. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/dec/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/dec/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. An optional glob pattern (e.g. 'dead*') filters the listing to the decisions whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. |
| [`list_feat`](#tool-list_feat) | Ids, titles, statuses, and refs of features in the configured feature base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_feat tool instead. An optional glob pattern (e.g. 'feat-7*') filters the listing to the features whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The request path never fully parses a document's body (GitHub issue #187): a folder's row is resolved from its frontmatter+H1 alone until a background warmup (or an on-demand get_feat read) has fully parsed it, so a body-level parse failure may transiently appear healthy, and a missing/wrong-shape H1's error text may transiently differ from get_feat's -- both converge to get_feat's exact error once that file has been fully parsed. Set SPECMGR_FEAT_WARMUP_DISABLED to turn the background warmup off entirely (convergence then depends solely on on-demand reads). |
| [`list_gol`](#tool-list_gol) | Ids, titles, statuses, and refs of goals in the configured goal base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_gol tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the goals whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/gol/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/gol/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_languages`](#tool-list_languages) | Read-only. Report the language codes one artifact currently exists in. `type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg (feat documents are always English and are rejected with a ValueError) and `id` the artifact's id, shared by every language variant. Returns a `LanguageListResult`: `languages` -- 'en' first when the EN source exists (it is never invented: an id with variants but no EN source lists no 'en'), then every other language holding a variant, sorted by code -- and one `entries` row per language with `language`, `path` (the resolved absolute file path), `parseable`, and `error`; a variant that exists but fails to parse is listed with `parseable=false` and the parse error (byte-identical to the domain's list_<d>/get_<d> failure text for that file), never dropped and never raised. Only documents with the domain's own suffix (.md; .svg for svg) under docs/{type}/en/ (EN) and docs/{type}/{language}/ participate; siblings of another suffix and directory names that are not a two-letter lowercase language code are ignored. An id that exists in no language raises the domain's own not-found error; an unknown type or a path-injection/wrong-format id is a ValueError raised before any file access. It writes, creates and invalidates nothing. To translate use the translate_artifact prompt; to compare a variant with its source use check_translation_drift. |
| [`list_prb`](#tool-list_prb) | Ids, titles, statuses, and refs of problem statements in the configured problem statement base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_prb tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the problem statements whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/prb/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/prb/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_qa`](#tool-list_qa) | Ids, titles, statuses, and refs of QA documents in the configured QA base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_qa tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the QA documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/qa/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/qa/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_references`](#tool-list_references) | Cross-references of one source document, resolved and paged. `type` is the source document's domain (one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg) and `id` the source's own identifier. The tool scans the source's frontmatter-stripped body (for an `svg` source: its root `title` and root `desc` text only) for reference tags (the shared reference-tag vocabulary in models.md._reference_tags: the UUID tags GOL/PRB/QA/UC/REQ/RSK/DEC/VCR/SYSRS/TXT/SVG/SOP/TSK/SET, each carrying a canonical uuid id, plus FEAT, carrying the full feat-NNN-slug id or the bare feat-NNN number; case-insensitive tag, space/tab/dash separator, anywhere in a line), dedupes repeated occurrences (first-occurrence order preserved), and resolves each unique reference to the referenced document in its own target domain. Returns a `PagedResult` of one `ReferenceRow` per unique reference: `type`, `id`, `title` (the referenced document's H1; an `svg` document's root `title`), and `path` (the referenced document's resolved absolute file path). A reference that cannot be resolved on disk is a row with null `title`/`path` and the target domain's not-found message in `error` -- it never raises. `max_results`/`offset` control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. An invalid `id` (path-injection attempt or wrong format for `type`) is a `ValueError` raised before any file access; a missing source document is the source domain's own `XNotFoundError`. |
| [`list_req`](#tool-list_req) | Ids, titles, statuses, and refs of requirements in the configured requirement base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_req tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the requirements whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/req/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/req/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_rsk`](#tool-list_rsk) | Ids, titles, statuses, and refs of risks in the configured risk base directory, one page at a time, for context before addressing one by id. Each line also carries the initial/residual 5x5 zone levels, the TARA strategy word, the first `## Scope` entry, and the residual-risk coordinates (residual_probability/residual_impact/residual_product). 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_rsk tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the risks whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/rsk/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/rsk/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_set`](#tool-list_set) | Ids, titles, statuses, and refs of set documents in the configured set base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_set tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the set documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/set/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/set/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_sop`](#tool-list_sop) | Ids, titles, statuses, and refs of Standard Operating Procedures in the configured SOP base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_sop tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the Standard Operating Procedures whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/sop/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/sop/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_svg`](#tool-list_svg) | Ids, titles (the root `title` text), statuses, and refs of svg documents in the configured svg base directory, one page at a time, for context before addressing one by id. Only the `.svg` files at a shard position (docs/svg/<language>/<id[:2]>/) are listed. A file that fails to parse appears inline as a failed row (`id` null, `error` set, `path` its absolute path) and counts in `error_count`; a file without a specmgr block is such a row whose `error` names the fix (`adopt_svg` with the file's own path and, to keep the document's id, the id from its file name). 'ref' is an opaque, extensionless identifier -- not a filename to read from disk; use the get_svg tool with the id instead. An optional glob pattern (e.g. 'dead*') filters the listing to the svg documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/svg/en/ sharded directory; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/svg/{language}/ sharded directory (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_sysrs`](#tool-list_sysrs) | Ids, titles, statuses, and refs of System Requirements Specifications in the configured System Requirements Specification base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_sysrs tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the System Requirements Specifications whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/sysrs/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/sysrs/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_tsk`](#tool-list_tsk) | Ids, titles, statuses, and refs of task lists in the configured task list base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_tsk tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the task lists whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/tsk/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/tsk/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_txt`](#tool-list_txt) | Ids, titles, statuses, and refs of free-form text documents in the configured free-form text base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_txt tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the free-form text documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/txt/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/txt/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_uc`](#tool-list_uc) | Ids, titles, statuses, and refs of use cases in the configured use-case base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_uc tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the use cases whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/uc/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/uc/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`list_vcr`](#tool-list_vcr) | Ids, titles, statuses, and refs of verification case records in the configured verification case record base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_vcr tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the verification case records whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/vcr/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/vcr/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. |
| [`mdformat`](#tool-mdformat) | Format a markdown file in place, preserving any YAML frontmatter. Returns True if the file was changed, False if already formatted. |
| [`parse_dec`](#tool-parse_dec) | Parse a decision markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.dec.models.v1.DecDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the decision base directory: a file in the docs/dec/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/dec/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_feat`](#tool-parse_feat) | Parse a feature markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.feat.models.v1.FeatDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. |
| [`parse_gol`](#tool-parse_gol) | Parse a goal markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.gol.models.v1.GolDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the goal base directory: a file in the docs/gol/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/gol/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_prb`](#tool-parse_prb) | Parse a problem statement markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.prb.models.v1.PrbDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the problem statement base directory: a file in the docs/prb/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/prb/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_qa`](#tool-parse_qa) | Parse a QA document markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.qa.models.v2.QaDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the QA document base directory: a file in the docs/qa/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/qa/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_req`](#tool-parse_req) | Parse a requirement markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.req.models.v1.ReqDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the requirement base directory: a file in the docs/req/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/req/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_rsk`](#tool-parse_rsk) | Parse a risk markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.rsk.models.v1.RskDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the risk base directory: a file in the docs/rsk/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/rsk/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_set`](#tool-parse_set) | Parse a set markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.set.models.v1.SetDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the set base directory: a file in the docs/set/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/set/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_sop`](#tool-parse_sop) | Parse a Standard Operating Procedure markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.sop.models.v1.SopDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the Standard Operating Procedure base directory: a file in the docs/sop/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/sop/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_svg`](#tool-parse_svg) | Parse an svg file (an SVG image with the specmgr frontmatter block) from disk into a structured `SvgDocument`: the frontmatter, the artifact title (the root `title` text), the root `desc` text and the text set; never the image body. `path` is any readable path with the suffix `.svg` (else a `ValueError` before any file access). An existing file that fails to parse (not in the accepted input form, outside the security allowlist, no or an invalid specmgr block, no root `title`) returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it) instead of raising (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e); a missing or unreadable path still raises the `OSError`-family file-access error from `Path.read_text()`. An SVG file without a specmgr block is not a document yet: `adopt_svg` stores it as one. |
| [`parse_sysrs`](#tool-parse_sysrs) | Parse a System Requirements Specification markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.sysrs.models.v1.SysrsDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the System Requirements Specification base directory: a file in the docs/sysrs/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/sysrs/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_tsk`](#tool-parse_tsk) | Parse a task list markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.tsk.models.v1.TskDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the task list base directory: a file in the docs/tsk/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/tsk/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_txt`](#tool-parse_txt) | Parse a free-form text markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.txt.models.v1.TxtDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the free-form text base directory: a file in the docs/txt/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/txt/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_uc`](#tool-parse_uc) | Parse a use-case markdown file (YAML frontmatter + body) from disk into a structured document. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the use case base directory: a file in the docs/uc/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/uc/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`parse_vcr`](#tool-parse_vcr) | Parse a verification case record markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.vcr.models.v1.VcrDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the verification case record base directory: a file in the docs/vcr/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/vcr/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical. |
| [`plantuml_encode`](#tool-plantuml_encode) | Encode PlantUML (or any) text to the PlantUML classic URL encoding (custom-base64 0-9A-Za-z-_ over the raw-deflate stream of the text's UTF-8 bytes, no prefix -- the SoWkI... form, rulebook §5.1). Returns the encoding itself, i.e. the {enc} payload of GET {base}/svg/{enc} -- the tool takes no base URL, so prepend the configured server base (SPECMGR_PLANTUML_URL for the url source) to build the renderable URL. Fully offline: no source, subprocess, or network is involved. Decode it back with the library's decode_puml (round-trip lossless). |
| [`set_classification`](#tool-set_classification) | Replace the free-text `classification` frontmatter field of an existing document across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), also bumping `updated` and leaving the body and every other frontmatter field untouched (for `svg` only the specmgr metadata block is rewritten, in its canonical form, and the SVG body stays byte-identical). `classification` is fully free-text -- no closed vocabulary; a blank or whitespace-only value clears it back to `None`/absent. No `create_*` tool accepts a `classification` argument at all -- this is the sole classification-change entry point. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error (a truly-absent id still raises) -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c; DEC b8c9bfea-6dcf-4158-bfc5-4e17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). An invalid `id` (path-injection attempt or wrong format for `type`) or an unknown `type` is a `ValueError` raised before any file access, as is, for `svg`, a `classification` that cannot be written into an SVG file as XML (it contains `]]>` or a character XML 1.0 does not allow) or that would make the specmgr block larger than 64 KiB. Returns the updated frontmatter only (no body) on success; use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp stay untouched. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access. |
| [`set_feat_id`](#tool-set_feat_id) | Rename an existing feature's id: validates new_id's feat-NNN-slug shape, refuses if new_id's folder already exists, renames <base>/<id>/ to <base>/<new_id>/, rewrites the README frontmatter id to new_id, bumps updated, and leaves the body byte-identical. Does not update or search for references to the old id in any other document. Returns the renamed document's frontmatter only (no body); use the corresponding `get_feat` tool to fetch the full document afterward. |
| [`set_status`](#tool-set_status) | Replace the status of an existing document across every domain (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), also bumping `updated` (the whole-body domains) and leaving the body untouched (for `svg` only the specmgr metadata block is rewritten, in its canonical form, and the SVG body stays byte-identical). When `status` already equals the document's current status, this is a no-op -- no write, no `updated` bump -- and still returns the same value shape a changed-status call would (issue #109). The new `status` must be one of the domain's own closed vocabulary values (see the domain's `XFrontmatter.status` field); an out-of-vocabulary `status` does NOT raise -- it returns a structured, non-raising `InvalidStatusResult` ({valid: false, type, status, allowed_values, message}) instead, so the allowed-values detail survives MCP clients that truncate error content. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error (a truly-absent id still raises, and the out-of-vocabulary-status `InvalidStatusResult` check above still runs first, pre-lock/pre-load) -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c; DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). Neither `create_*` nor the generic `update` tool accepts a `status` argument at all -- this is the sole status-change entry point. An invalid `id` (path-injection attempt or wrong format for `type`) is a `ValueError` raised before any file access. Returns the updated frontmatter only (no body) on success; use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp stay untouched. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access. Per-domain status state machine (feat-108-fsm, GitHub issue #108, DEC a79608e4-88cd-498f-8ca1-445df4d04f92): each whole-body domain's own `_STATUS_TRANSITIONS` table (current status -> allowed target statuses, defined next to the domain's own `_ALLOWED_STATUSES` in its frontmatter module) is enforced post-load/pre-write, immediately after the unchanged-status no-op comparison and before any write: a transition the machine does not allow returns a non-raising `InvalidStatusTransitionResult` (`{valid: false, type, from_status, to_status, allowed_values, message}`) instead of writing -- `allowed_values` are the targets allowed FROM THE CURRENT STATE, sorted, never the domain's full flat vocabulary, and an empty `allowed_values` marks a terminal current state, whose message reads `... Status '{from_status}' is terminal (no outgoing transitions).` -- and nothing is persisted (the `updated` timestamp is not bumped). This is the tool's second, post-load error surface, distinct from the pre-dispatch/pre-load out-of-vocabulary `InvalidStatusResult` above (case 2 of the DEC 519d1206-4d2a-4500-9046-6db635209996 non-raising-structured-result chain, still running first, unchanged): the transition check is case 6 of the same chain, so the current-state-relative detail survives MCP clients that truncate error content. |
| [`update`](#tool-update) | Whole-body or line-range replace of an existing document's content across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), preserving its id/type/status/created/version; only `updated` changes. With no `offset`/`limit`, `content` is the full replacement body (body markdown only, no frontmatter block). With `offset`, `content` replaces the body line(s) starting at 1-based line `offset` of the current on-disk body: `limit` is the number of lines to replace (`offset`..`offset+limit-1`; `limit` omitted = through the last body line, `limit=0` = pure insert), and `offset=N+1` (one past the last body line) appends after it; the spliced result is validated as a whole document before anything is written. `offset`/`limit` address the frontmatter-stripped body, never the raw on-disk `.md` file: the YAML frontmatter block is variable-length, so a raw file read's line numbers are never the same as body-line coordinates -- the only safe source of coordinates is a `get_<d>(id, raw=True)` read, never a raw file read minus an assumed constant. For `svg` the body is the SVG text of the file without its specmgr metadata block (the text `get_svg(raw=True)` returns), so the block is never addressed: one specmgr block inside `content` (or the spliced result) is removed unread, two blocks or `id="specmgr"` on another element are a content failure, the result must keep a non-empty root `title`, and whole-body `content` is accepted exactly when `validate(type="svg", full=False)` accepts it; a line-range replace leaves every line outside the range, and the body's final line break or its absence, unchanged. A `get_<d>(raw=True, numbered=True)` read's numbered output must never be fed back verbatim into `content` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). `status` is never settable -- use the generic `set_status` tool. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- and a truly-absent id still raises the domain's not-found error. A content-validation failure on the submitted new content (or, in range mode, on the spliced result) returns a non-raising `ValidateResult` (`valid=False`, `errors=[{message}]`) with the message capped at 300 chars as the generic `validate` tool caps it, instead of raising `AssertionError`/`pydantic.ValidationError` (DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). An invalid `id` (path-injection attempt or wrong format for `type`) or misused range coordinates (`limit` without `offset`) is a `ValueError` raised before any file access. Each domain's structure reference is its own `get_<d>_schema` tool (the generated JSON Schema), with `get_<d>_template`/`get_<d>_example` as the authoring starting points. Returns an `UpdateResult`: `frontmatter`, the updated frontmatter (no body) of the dispatched domain, plus `snippet` -- in range mode, the before/after window of the touched range (dropped lines numbered pre-splice, inserted lines numbered post-splice, up to 2 unchanged context lines per side, each line `<marker> <n>: <line text>`); `snippet` is `None` in whole-body mode and for the whole-body-equivalent range (`offset=1` with `limit` omitted). Use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp stay untouched -- with the submitted content validated through that language's heading-mapping table (translated headings are accepted). Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access. |
| [`validate`](#tool-validate) | Disk-free, id-free dry run validating document content across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg). `full=False` (default) validates body-only content (no frontmatter); `full=True` validates a complete document (frontmatter + body). Never raises for a content-validation failure: always returns `{valid: bool, errors: list[{message: str}]}` -- `errors` is empty when `valid` is `True`, and each `message` is truncated to at most `_MAX_VALIDATE_ERROR_CHARS` (300) characters (plus an `"... (truncated)"` suffix when truncation occurred) rather than returned verbatim without limit. A `full`/content-shape mismatch, or an unsupported `type`, is a caller-usage error and still raises `ValueError` before any validation runs. For `svg` both shapes are complete SVG files, so there is no shape check: `full=False` validates a body (one specmgr block in it is removed first; the content `update` and `create_svg` without a `title` accept), `full=True` a complete stored file with exactly one valid specmgr block (a missing block is `valid=False`, pointing at `adopt_svg`). This is the sole validate entry point for these domains -- the former per-domain `validate_<d>` tools are removed. Each domain's structure reference is its own `get_<d>_schema` tool (the generated JSON Schema), with `get_<d>_template`/`get_<d>_example` as the authoring starting points. |
| [`validate_plantuml`](#tool-validate_plantuml) | Validate PlantUML diagram text through the strict validation chain (the frozen rulebook specmgr://uc/plantuml §3): the structure check always runs first (on a structure red the parser is never called -- no subprocess, no network), then the single configured source (the first set of SPECMGR_PLANTUML_JAR/SPECMGR_PLANTUML_BIN/SPECMGR_PLANTUML_URL; no fall-through -- a set-but-unavailable source is a hard failure with reason + fix hint), and the all-unset state degrades to the structure-only floor. A PlantUML server crash page (200 + the embedded Java-exception trace -- the recognised 1.2026.8 crash line of the rulebook §5.2 matrix, the known self-message/note-left shape bug) is a recognised INVALID row: valid=false with the line-0 crash finding carrying the exception class and a fix hint pointing at the rulebook §2.9 anchored notes. Content-based: pass the diagram text (a CLI reads the file and passes its text). Never raises for validation content -- returns the non-raising §3.6 result model: structure_ok, valid/rendered (None = not run, never run-and-failed), checked_by (jar/bin/url/structure), errors and warnings (1-based line + message + fix hint), source_state (ok/misconfigured/unavailable/inconclusive/none), available, reason, fix_hint. |

### Tool: adopt_svg

**Adopt svg**

Store the SVG file at `path` as an svg document: `create_svg` for a file, for images too large to pass as text (pass an absolute path; the server's working directory may differ from yours). The file is read and stored under the rules of `create_svg`: a fresh specmgr block, one block inside the file discarded unread, the root `title` from the file or from `title` (inserted when the file has none). The file at `path` is never changed or moved, unless it is the stored file of the document itself. With the `id` of an existing document the call imports the file again for that document instead (a regenerated diagram, or a stored file another tool damaged, for example one whose specmgr block an optimizer removed -- `path` may then be the stored file itself): when the stored document parses, its frontmatter is kept (`updated` bumped) and its body replaced; when it does not, a fresh block with that `id` is written, except when the stored block was written with a newer schema version: then nothing is written and a non-raising `ValidateResult` (`valid=False`) carries the error `written with a newer schema version` (upgrade SpecMgr, or ask the user whether the version was raised by hand); either way the document keeps its id, path and file name; when the file has no root `title` and no `title` is passed, the stored document's title is carried over. For EN an `id` that names no document raises `SvgNotFoundError`. With a non-default `language` (a lowercase two-letter code, e.g. 'de') `id` is required and names the EN source (a missing EN source raises `SvgNotFoundError`): the variant is created when it does not exist yet and imported again when it does. Returns `AdoptSvgResult`: the stored document's frontmatter and its absolute path. A content-validation failure returns a non-raising `ValidateResult` (`valid=False`, a single message capped at 300 chars) and changes nothing (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e). A `path` without the suffix `.svg`, a malformed `language` or one with no packaged heading-mapping table, a malformed `id`, a missing `id` for a non-default `language`, and a `title` that is blank or contains `]]>` or a character XML 1.0 does not allow are a `ValueError` raised before any file access; a missing or unreadable `path` raises the `OSError`-family error (`FileNotFoundError`, ...). The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample. The accepted input form and the security allowlist are in the `specmgr://svg/rules` resource.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |
| `title` | `string | None` | No |
| `id` | `string | None` | No |
| `language` | `string` | No |

### Tool: check_translation_drift

**Check a translation for structural drift and staleness**

Read-only. Compare a translated language variant with its source document (the 'en' source by default) and report both drift kinds in one structured, non-raising `TranslationDriftResult`. `type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg (feat documents are always English and are rejected with a ValueError); `id` the artifact's id (shared by both languages); `language` the translated variant (never 'en'); `source_language` (default 'en') the language compared against. STRUCTURAL drift: every section heading of both documents is mapped back to canonical English through the language's heading table (the free text of Option N:/Step N:/Extension N./AC-NNN (Method): headings is ignored, only the schema-constant token is compared; timestamp-led update entries are not compared) and `structural` lists each `missing` (a source section the variant lacks), `extra` (a variant section the source lacks) and `reordered` section with its canonical `heading`, `path`, `level` and positions; a document that fails to parse is an `unparseable` finding carrying the parse error (byte-identical to list_<d>'s failure text), never raised. For `svg` (an image) structure is not compared: the only structural finding is `unparseable`, never `missing`, `extra` or `reordered`, and the timestamps are read from the specmgr metadata block. STALENESS: `stale` is true iff the source's frontmatter `updated` is strictly newer than the variant's (compared as offset-aware datetimes; equal is not stale), with both timestamps, the signed `source_ahead_by_seconds`, and `staleness_error` when a timestamp is missing or unparseable. `in_sync` is true iff there is no structural finding, the variant is not stale and staleness could be determined. Wording, prose, frontmatter values and prb's English problem_statement are never compared. A source or variant that does not exist at all raises the domain's not-found error; invalid type/id/language (path-injection, wrong shape, a language without a heading table, language 'en', equal languages) is a ValueError raised before any file access. It writes, creates and invalidates nothing; to translate or update a variant use the translate_artifact prompt.

| Parameter | Type | Required |
| --- | --- | --- |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `id` | `string` | Yes |
| `language` | `string` | Yes |
| `source_language` | `string` | No |

### Tool: create_dec

**Create decision**

Create a new decision: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the decision base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_dec_schema` tool (the generated JSON Schema); the `get_dec_template`/`get_dec_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_dec` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/dec/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing decision instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `DecNotFoundError`), and the variant is written to docs/dec/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_feat

**Create feature**

Create a new feature: assigns a fresh id (caller-chosen via the optional 'id' parameter, or defaulted to feat-0-<slug-from-title> when omitted -- no max+1 auto-generation), derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the feature base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. Content validation runs BEFORE the id-shape `ValueError` and already-existing-id/folder `FileExistsError` guards, so a compound failure (invalid content + a malformed or already-existing id) returns the `ValidateResult` and the guard never runs in that call; each guard still raises whenever the content is valid. The structure reference is the `get_feat_schema` tool (the generated JSON Schema); the `get_feat_template`/`get_feat_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_feat` tool to fetch the full document afterward.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `id` | `string | None` | No |

### Tool: create_gol

**Create goal**

Create a new goal: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the goal base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_gol_schema` tool (the generated JSON Schema); the `get_gol_template`/`get_gol_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_gol` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/gol/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing goal instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `GolNotFoundError`), and the variant is written to docs/gol/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_prb

**Create problem statement**

Create a new Problem Statement: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the problem statement base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_prb_schema` tool (the generated JSON Schema); the `get_prb_template`/`get_prb_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_prb` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/prb/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing problem statement instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `PrbNotFoundError`), and the variant is written to docs/prb/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_qa

**Create QA document**

Create a new Question and Answer (QA) document: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the QA base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_qa_schema` tool (the generated JSON Schema); the `get_qa_template`/`get_qa_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_qa` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/qa/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing QA document instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `QaNotFoundError`), and the variant is written to docs/qa/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_req

**Create requirement**

Create a new requirement: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the requirement base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_req_schema` tool (the generated JSON Schema); the `get_req_template`/`get_req_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_req` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/req/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing requirement instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `ReqNotFoundError`), and the variant is written to docs/req/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_rsk

**Create risk**

Create a new risk: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the risk base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_rsk_schema` tool (the generated JSON Schema); the `get_rsk_template`/`get_rsk_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_rsk` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/rsk/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing risk instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `RskNotFoundError`), and the variant is written to docs/rsk/{language}/<id[:2]>/ under the EN source's exact file name with `status` open; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_set

**Create set**

Create a new set document: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the set base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_set_schema` tool (the generated JSON Schema); the `get_set_template`/`get_set_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_set` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/set/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing set document instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `SetNotFoundError`), and the variant is written to docs/set/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_sop

**Create Standard Operating Procedure**

Create a new Standard Operating Procedure: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the SOP base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_sop_schema` tool (the generated JSON Schema); the `get_sop_template`/`get_sop_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_sop` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/sop/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing Standard Operating Procedure instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `SopNotFoundError`), and the variant is written to docs/sop/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_svg

**Create svg**

Create a new svg document from SVG text: assigns a fresh id, writes a fresh specmgr frontmatter block (the `metadata` element with id="specmgr", status draft) as the first child of the root `svg` element, validates the complete file and writes it to docs/svg/en/<id[:2]>/<uuid>-<slug>.svg (the slug from the root `title`). `content` is the body (the SVG text); one specmgr block inside it is discarded unread, while two blocks, or id="specmgr" on another element, are a content failure. The root `title` element is the artifact title: when `content` has none, pass `title` and it is inserted (XML-escaped) as the first child of the root; `content` without a root `title` and without `title`, an empty root `title`, and a `title` for content that already has a root `title` are content failures. For a file on disk (for example a large diagram export) use `adopt_svg` with its path instead of passing its text. A content-validation failure returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it) instead of raising; nothing is written in that case (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e). The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample. The accepted input form and the security allowlist are in the `specmgr://svg/rules` resource. Returns the newly created document's frontmatter only; use `get_svg` to read it afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language: omitted/'en' = a new document with a fresh id (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing svg document: `id` -- the shared id of the existing EN source document -- is then required, the EN source must exist (else `SvgNotFoundError`), and the variant is written to docs/svg/{language}/<id[:2]>/ under the EN source's exact file name with status draft. An existing variant is never overwritten (`FileExistsError`; use `adopt_svg` with the id to import a file again). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, an `id` for the default language, a malformed `id`, and a `title` that is blank or contains `]]>` or a character XML 1.0 does not allow are a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `title` | `string | None` | No |
| `id` | `string | None` | No |
| `language` | `string` | No |

### Tool: create_sysrs

**Create System Requirements Specification**

Create a new System Requirements Specification: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the System Requirements Specification base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_sysrs_schema` tool (the generated JSON Schema); the `get_sysrs_template`/`get_sysrs_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_sysrs` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/sysrs/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing System Requirements Specification instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `SysrsNotFoundError`), and the variant is written to docs/sysrs/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_tsk

**Create task list**

Create a new task list: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the task list base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_tsk_schema` tool (the generated JSON Schema); the `get_tsk_template`/`get_tsk_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_tsk` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/tsk/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing task list instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `TskNotFoundError`), and the variant is written to docs/tsk/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_txt

**Create free-form text**

Create a new free-form text document: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the free-form text base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_txt_schema` tool (the generated JSON Schema); the `get_txt_template`/`get_txt_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_txt` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/txt/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing free-form text document instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `TxtNotFoundError`), and the variant is written to docs/txt/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_uc

**Create use case**

Create a new use case: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the use-case base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_uc_schema` tool (the generated JSON Schema); the `get_uc_template`/`get_uc_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_uc` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/uc/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing use case instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `UcNotFoundError`), and the variant is written to docs/uc/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: create_vcr

**Create verification case record**

Create a new verification case record: assigns a fresh id, derives a filename from the body's H1 title, validates the submitted body-only content, and writes the new document to the verification case record base directory. A content-validation failure of the submitted body returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); nothing is written in that case. The structure reference is the `get_vcr_schema` tool (the generated JSON Schema); the `get_vcr_template`/`get_vcr_example` tools return the authoring template and a complete sample. Returns the newly created document's frontmatter only (no body); use the corresponding `get_vcr` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language to create the document in: omitted/'en' = a new docs/vcr/en/<id[:2]>/<uuid>-<slug>.md document with a fresh id, the default language (`id` must then be omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION of an existing verification case record instead: `id` -- the shared id of the existing EN source document -- is then required (no fresh id is assigned; the variant carries the same id), the EN source must exist (else `VcrNotFoundError`), and the variant is written to docs/vcr/{language}/<id[:2]>/ under the EN source's exact file name with `status` draft; `content` is validated through that language's heading-mapping table (translated headings are accepted) and persisted verbatim. An existing variant of that id and language is never overwritten (`FileExistsError`). A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default language, or an `id` given for the default language is a `ValueError` raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `content` | `string` | Yes |
| `language` | `string` | No |
| `id` | `string | None` | No |

### Tool: delete

**Delete document**

Permanently delete an existing document from disk across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg). Resolves the document by `id`, takes the domain lock, and removes it: the single `*.md` file (`*.svg` for `svg`) for every single-file domain (every whole-body domain except `feat`), or the entire `<base>/<id>/` folder for `feat`. Returns the deleted path as a string. An invalid `id` (path-injection attempt or wrong format) is a `ValueError` raised before any file access; a missing document is the domain's own `XNotFoundError`; an I/O failure is a `DeleteError`. This is the sole delete entry point -- the former per-domain `delete_<d>` tools are removed. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to delete: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), deleting that variant file ONLY -- the EN file stays untouched. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `language` | `string` | No |

### Tool: edit

**Edit document**

Surgical, exact-match string replacement of an existing document's frontmatter-stripped body across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg). Read the current body via the corresponding `get_<d>(id, raw=True)` first -- the read-before-edit step is a client convention, not server-enforced. Use `edit` for a surgical string replacement within an existing body; use the generic `update` tool for a whole-body or line-range replacement instead. The YAML frontmatter is never addressable (body only). The edit is 2-fold: stage 1 requires `old_str` to match the on-disk body byte-exactly -- uniquely, unless `replace_all` is `true`, in which case every exact occurrence is rewritten -- and stage 2 validates the *edited* body as a whole document; the document is written to disk only if both stages pass, and nothing is written on any failure (the file stays byte-unchanged). An empty `new_str` is a pure deletion (legal iff stage 2 validates). Matching is pure byte-exact with no line-ending normalization (an `old_str` containing `\n` will not match a CRLF body), no BOM handling, and no fuzzy/regex fallback. For `svg` the body is the SVG text of the file without its specmgr metadata block (the text `get_svg(raw=True)` returns), so `old_str` never matches inside the block; one specmgr block the replacement brings in is removed unread, two blocks or `id="specmgr"` on another element are a content failure, and the edited result must keep a non-empty root `title`. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- and a truly-absent id still raises the domain's not-found error. A stage-2 content-validation failure on the post-edit result returns a non-raising `ValidateResult` (`valid=False`, `errors=[{message}]`) with the message capped at 300 chars as the generic `validate` tool caps it, instead of raising `AssertionError`/`pydantic.ValidationError` (DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). Stage-1's not-found/multiple-matches guards and every caller-usage `ValueError` (invalid `id` shape, unknown `type`, identical input, empty `old_str`) still raise. An invalid `id` (path-injection attempt or wrong format for `type`) is a `ValueError` raised before any file access. Returns the updated frontmatter only (no body; `updated` bumped) on success; use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to edit: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), matched against and written to that file ONLY -- the EN file's content and `updated` timestamp stay untouched -- with the stage-2 validation going through that language's heading-mapping table. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `old_str` | `string` | Yes |
| `new_str` | `string` | Yes |
| `replace_all` | `boolean` | No |
| `language` | `string` | No |

### Tool: find_related

**Find related documents**

Find the documents most semantically related to an existing document, given its `type`/`id`, ranked by cosine similarity of local sentence embeddings (`fastembed`/`bge-small`, the `similarity` extra). By default every whole-body domain is searched (req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg; an `svg` image is matched on its root `title` and root `desc` text only) -- restrict with `target_types`; the source document itself is excluded from the results. Returns up to `top_k` (default 10, validated 1..100) hits as `{type, id, title, status, path, score}` rows, sorted by `score` descending; `min_score` (default: no filter) is an inclusive cosine lower bound. An unparseable candidate still appears, embedded from its full raw text (an `svg` file from the marker only), with `id = null` and the `<failed to parse>` marker title/status. When the embedding feature is unavailable (`SPECMGR_SIMILARITY_DISABLED` present, or the backend/model fails to load), returns the structured `{available: false, reason, message}` result instead of raising. A bad `type`/`id`/`target_types`/`top_k` is a `ValueError` before any filesystem access; a missing source is the domain's own `XNotFoundError`.

| Parameter | Type | Required |
| --- | --- | --- |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `id` | `string` | Yes |
| `target_types` | `list[string] | None` | No |
| `top_k` | `integer` | No |
| `min_score` | `number | None` | No |

### Tool: find_similar_text

**Find documents similar to text**

Find the documents most semantically similar to a free-form `query` text (for pre-creation dedup/discovery checks), ranked by cosine similarity of local sentence embeddings (`fastembed`/`bge-small`, the `similarity` extra). By default every whole-body domain is searched (req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg; an `svg` image is matched on its root `title` and root `desc` text only) -- restrict with `target_types`. Returns up to `top_k` (default 10, validated 1..100) hits as `{type, id, title, status, path, score}` rows, sorted by `score` descending; `min_score` (default: no filter) is an inclusive cosine lower bound. An unparseable candidate still appears, embedded from its full raw text (an `svg` file from the marker only), with `id = null` and the `<failed to parse>` marker title/status. When the embedding feature is unavailable (`SPECMGR_SIMILARITY_DISABLED` present, or the backend/model fails to load), returns the structured `{available: false, reason, message}` result instead of raising. A bad `target_types`/`top_k` is a `ValueError` before any filesystem access.

| Parameter | Type | Required |
| --- | --- | --- |
| `query` | `string` | Yes |
| `target_types` | `list[string] | None` | No |
| `top_k` | `integer` | No |
| `min_score` | `number | None` | No |

### Tool: get_dec

**Get decision**

Read, parse, and return a full decision document (frontmatter and body) by its id. The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/dec/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/dec/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- for a language variant, against list_dec(language=...) on the same file. An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_dec` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`).

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_dec_example

**Get DEC example**

Return a complete, valid sample decision document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_dec_schema

**Get DEC schema**

Return the DEC domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_dec_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_dec_template

**Get DEC template**

Return a DEC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new decision.

### Tool: get_feat

**Get feature**

Read, parse, and return a full feature document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; get_feat always fully parses, so its `error` text is the full-fidelity authority for this document -- byte-identical to list_feat's own failed-row `error` for the same file once list_feat's background warmup (or this very call) has fully parsed it; before that (or under SPECMGR_FEAT_WARMUP_DISABLED), list_feat's row may carry a transiently-healthy or dirty-stage-specific error instead (DEC 3982712a-a46b-4b2b-809f-9c6925a49b44, time-qualifying DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c for feat only; every other domain's list/get error byte-identity stays unconditional). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_feat` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`).

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |

### Tool: get_feat_example

**Get FEAT example**

Return a complete, valid sample feature document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_feat_schema

**Get FEAT schema**

Return the FEAT domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_feat_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_feat_template

**Get FEAT template**

Return a FEAT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new feature.

### Tool: get_gol

**Get goal**

Read, parse, and return a full goal document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_gol` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/gol/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/gol/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_gol(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_gol_example

**Get GOL example**

Return a complete, valid sample goal document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_gol_schema

**Get GOL schema**

Return the GOL domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_gol_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_gol_template

**Get GOL template**

Return a GOL document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new goal.

### Tool: get_prb

**Get problem statement**

Read, parse, and return a full problem statement document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_prb` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/prb/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/prb/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_prb(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_prb_example

**Get PRB example**

Return a complete, valid sample problem statement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_prb_schema

**Get PRB schema**

Return the PRB domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_prb_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_prb_template

**Get PRB template**

Return a PRB document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new problem statement.

### Tool: get_qa

**Get QA document**

Read, parse, and return a full QA document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_qa` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/qa/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/qa/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_qa(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_qa_example

**Get QA example**

Return a complete, valid sample QA document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_qa_schema

**Get QA schema**

Return the QA domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_qa_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_qa_template

**Get QA template**

Return a QA document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new QA document.

### Tool: get_reference_diagram

**Get the reference diagram of one document**

Render and return the deterministic PlantUML component diagram of one source document's reference neighbourhood (the frozen rulebook specmgr://reference-graph §2–§5): one node per artifact (label = the document title, truncated to SPECMGR_DIAGRAM_MAX_TITLE, default 40), a stereotype + colour per artifact type, nodes grouped into per-domain curly-brace component groups (one per non-empty domain, closed with `}` -- the 2026-10-15 corrected form), one label-free edge per unique reference (`{src} --> {dst}`, the referenced item carries the incoming arrow), every edge lying on a cycle (SCC-based) drawn with the red label-free `-[#red]->` arrow, and every reference whose target cannot be resolved on disk drawn as a top-level `<<UNRESOLVED>>` node. `type` is the source document's domain (one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg) and `id` the source's own identifier; `depth` (1..5, default 1) is the forward BFS depth; `reverse=True` is additive (the forward expansion to `depth` plus the direct incoming references to the source, direct-only on the incoming side); `include_feat=False` drops every FEAT node except the explicitly requested source (then every edge touching a dropped node); `title` overrides the diagram title (default: the source's H1; sanitized but never truncated). Guard order: `id` (path-injection attempt or wrong format -- for `type="feat"` the full feat-NNN-slug only; a bare feat-NNN is rejected, use list_feat to discover the exact id) and `depth` are both a `ValueError` raised before any filesystem access; a missing source raises the source domain's own `XNotFoundError`; an existing-but-broken source returns the non-raising `ParseFailureResult` (`error`/`path`/`id`, the `error` text byte-identical to the domain's `list_<d>` failed-row `error` for the same file (DEC 9080b37c) for the 15 whole-body domains -- time-qualified by DEC 3982712a for `feat`). Returns PlantUML source (not a specmgr document) -- run it through `specmgr plantuml-check` (CLI) or the `validate_plantuml` tool for a validation verdict.

| Parameter | Type | Required |
| --- | --- | --- |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `id` | `string` | Yes |
| `depth` | `integer` | No |
| `reverse` | `boolean` | No |
| `include_feat` | `boolean` | No |
| `title` | `string | None` | No |

### Tool: get_reference_diagram_all

**Get the registry-wide reference diagram**

Render and return the deterministic PlantUML component diagram of the whole reference registry (the frozen rulebook specmgr://reference-graph §2–§5, the registry-wide construction of §3.3): one node per parseable document across all 15 domains (broken documents are skipped -- the render never fails for content), one label-free edge per unique reference (`{src} --> {dst}`, the referenced item carries the incoming arrow), every edge lying on a cycle (SCC-based) drawn with the red label-free `-[#red]->` arrow, and every reference whose target cannot be resolved on disk drawn as a top-level `<<UNRESOLVED>>` node. Node labels are truncated to SPECMGR_DIAGRAM_MAX_TITLE (default 40). `include_feat=False` drops every FEAT node (then every edge touching a dropped node); `title` overrides the diagram title (default: `Reference Graph`; sanitized but never truncated). Returns PlantUML source (not a specmgr document) -- run it through `specmgr plantuml-check` (CLI) or the `validate_plantuml` tool for a validation verdict.

| Parameter | Type | Required |
| --- | --- | --- |
| `include_feat` | `boolean` | No |
| `title` | `string | None` | No |

### Tool: get_req

**Get requirement**

Read, parse, and return a full requirement document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_req` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/req/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/req/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_req(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_req_example

**Get REQ example**

Return a complete, valid sample requirement document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_req_schema

**Get REQ schema**

Return the REQ domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_req_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_req_template

**Get REQ template**

Return a REQ document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new requirement.

### Tool: get_rsk

**Get risk**

Read, parse, and return a full risk document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_rsk` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/rsk/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/rsk/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_rsk(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_rsk_example

**Get RSK example**

Return a complete, valid sample risk document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_rsk_schema

**Get RSK schema**

Return the RSK domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_rsk_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_rsk_template

**Get RSK template**

Return a risk document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new risk.

### Tool: get_set

**Get set**

Read, parse, and return a full set document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_set` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/set/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/set/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_set(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_set_example

**Get set example**

Return a complete, valid sample set document as raw markdown -- frontmatter and body -- exercising the opaque `## Description` (prose, a list, a fenced code block, a nested H3 heading) and the mandatory `## Items` list with mixed reference tags (any of the shared 15-tag vocabulary), for use as a learning example.

### Tool: get_set_schema

**Get set schema**

Return the set domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_set_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_set_template

**Get set template**

Return a set document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new set document.

### Tool: get_sop

**Get Standard Operating Procedure**

Read, parse, and return a full SOP document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_sop` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/sop/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/sop/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_sop(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_sop_example

**Get SOP example**

Return a complete, valid sample Standard Operating Procedure document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_sop_schema

**Get SOP schema**

Return the SOP domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_sop_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_sop_template

**Get SOP template**

Return a SOP document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new Standard Operating Procedure.

### Tool: get_svg

**Get svg**

Read and parse an svg document by its id and return its frontmatter, its title (the root `title` text), its `desc` (the root `desc` text) and its text set -- never the image body. Pass raw=True to return the body instead: the SVG text of the file with the specmgr frontmatter block removed, the text the generic `update`/`edit` tools address. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`; combining it with raw=False raises ValueError. Numbered output must never be fed back verbatim as content -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising, also for raw=True; its `error` text is byte-identical to the `list_svg` failed row for the same file (DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c); for a file without a specmgr block it names the fix (`adopt_svg` with the file's own path and the document's id). An invalid id (path-injection attempt or wrong format) is a ValueError, raised before any file access. The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/svg/en/ document; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/svg/{language}/<id[:2]>/. The language is shape-validated before any file access, and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_svg_example

**Get svg example**

Return a complete, valid sample svg document as raw SVG text -- the specmgr frontmatter block (a `metadata` element with id="specmgr" holding the YAML frontmatter as CDATA) as the first child of the root `svg` element, the root `title` (the artifact title) and `desc`, and a small diagram drawn only with allowlisted elements -- for use as a learning example.

### Tool: get_svg_schema

**Get svg schema**

Return the svg domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of a document (the frontmatter, the root `title` and `desc` texts and the text set; the image body is not part of it), not the SVG view (call `get_svg_template` for the authoring starting point and `specmgr://svg/rules` for the accepted input form). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker.

### Tool: get_svg_template

**Get svg template**

Return an svg document template as raw SVG text -- the specmgr frontmatter block, the root `title` and `desc`, and a placeholder drawing, populated with short placeholder ('blind text') content -- for use as a starting point. specmgr never draws images: a real image comes from a tool such as Structurizr or PlantUML and is stored with `create_svg` or `adopt_svg`.

### Tool: get_sysrs

**Get System Requirements Specification**

Read, parse, and return a full System Requirements Specification document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_sysrs` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/sysrs/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/sysrs/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_sysrs(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_sysrs_example

**Get SYSRS example**

Return a complete, valid sample System Requirements Specification document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_sysrs_schema

**Get SYSRS schema**

Return the SYSRS domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_sysrs_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_sysrs_template

**Get SYSRS template**

Return a SYSRS document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new System Requirements Specification.

### Tool: get_tsk

**Get task list**

Read, parse, and return a full task list document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_tsk` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/tsk/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/tsk/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_tsk(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_tsk_example

**Get TSK example**

Return a complete, valid sample task list document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_tsk_schema

**Get TSK schema**

Return the TSK domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_tsk_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_tsk_template

**Get TSK template**

Return a TSK document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new task list.

### Tool: get_txt

**Get free-form text**

Read, parse, and return a full free-form text document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_txt` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/txt/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/txt/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_txt(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_txt_example

**Get TXT example**

Return a complete, valid sample free-form text document as raw markdown -- frontmatter and body -- exercising the free-form body (free H2/H3 headings, a list, a free-floating reference line) and the mandatory `## Updates` log with two ordered entries, for use as a learning example.

### Tool: get_txt_schema

**Get TXT schema**

Return the TXT domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_txt_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_txt_template

**Get TXT template**

Return a TXT document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new free-form text document.

### Tool: get_uc

**Get use case**

Read, parse, and return a full use-case document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_uc` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/uc/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/uc/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_uc(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_uc_diagram

**Get the per-UC usecase diagram**

Render and return the deterministic PlantUML usecase diagram for one use case (the frozen rulebook specmgr://uc/plantuml §2.5): one `usecase` node (title + level stereotype), one `actor` node per distinct cleaned actor label, plain associations. Read-only: the id is path-safety-guarded (a wrong-format id is a ValueError before any file access) and the document is read cache-aware; a document that exists but fails to parse returns the non-raising ParseFailureResult (`error`/`path`/`id`, the feat-150 precedent), and a truly absent id raises the domain's not-found error. Returns PlantUML source (not a specmgr document) -- run it through the validate_plantuml tool for a validation verdict.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |

### Tool: get_uc_example

**Get UC example**

Return a complete, valid sample use case document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_uc_plantuml_example

**Get the PlantUML sequence-diagram example**

Return the complete, fully attributed PlantUML sequence diagram for the packaged 'Buy Goods' example UC as raw PlantUML source, verbatim -- the model for the generate_uc_sequence_diagram prompt flow (rulebook §2.9 attribution, every UNATTRIBUTED marker resolved). The file is not markdown and not a specmgr document (no frontmatter, not validate-able). Reads the packaged data file fresh on every call.

### Tool: get_uc_plantuml_template

**Get the PlantUML sequence-skeleton template**

Return the packaged PlantUML sequence-skeleton template (placeholder participants and mapping comments -- the shape get_uc_sequence_skeleton emits, rulebook §2.9) as raw PlantUML source, verbatim. The file is not markdown and not a specmgr document (no frontmatter, not validate-able). Reads the packaged data file fresh on every call.

### Tool: get_uc_schema

**Get UC schema**

Return the UC domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_uc_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_uc_sequence_skeleton

**Get the sequence-diagram skeleton**

Render and return the deterministic PlantUML sequence-diagram skeleton for one use case (the frozen rulebook specmgr://uc/plantuml §2.9): participants, the preconditions note, the trigger (virtual step 0, receiver fixed to the system), the ordinal steps, the `alt` fragments, the final notes -- and every message the §2.9.3 attribution rule cannot pre-fill as one of the three frozen `UNATTRIBUTED` marker lines. Read-only: the id is path-safety-guarded (a wrong-format id is a ValueError before any file access) and the document is read cache-aware; a document that exists but fails to parse returns the non-raising ParseFailureResult (`error`/`path`/`id`, the feat-150 precedent), and a truly absent id raises the domain's not-found error. The skeleton is the starting point of the generate_uc_sequence_diagram prompt flow (the agent attributes the markers, validates via validate_plantuml, and writes the .puml file host-native; no specmgr tool writes .puml).

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |

### Tool: get_uc_template

**Get UC template**

Return a UC document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new use case.

### Tool: get_use_case_package_diagram

**Get the multi-UC package diagram**

Render and return the deterministic PlantUML package diagram for a set of use cases (the frozen rulebook specmgr://uc/plantuml §2.7): one `usecase` node per document in the given order, the deduplicated actor union, and the `<<include>>`/`<<extend>>`/superordinate edges from `Related Use Cases`. ids=None = every UC in list_uc order (list_uc failed rows -- existing-but-broken documents -- become skipped slots); an id missing on disk or existing-but-broken becomes the same skipped slot, and any reference that does not resolve to a parsed slot in the package (including legacy UC-NNN tokens) takes the deterministic 'Unresolved UC reference' note -- the render never fails on an id or a reference. Read-only: every given id is path-safety-guarded (a wrong-format id is a ValueError before any file access) and the documents are read cache-aware. Returns PlantUML source -- run it through the validate_plantuml tool for a validation verdict.

| Parameter | Type | Required |
| --- | --- | --- |
| `ids` | `list[string] | None` | No |

### Tool: get_vcr

**Get verification case record**

Read, parse, and return a full verification case record document (frontmatter and body) by its id. Pass raw=True to return the frontmatter-stripped body text verbatim instead. With raw=True, optional read-style `offset`/`limit` window the raw read: `offset` (1-based, default 1) is the first body line to return, `limit` (line count, default through end of body) how many; out-of-range values clamp (`offset > N` returns the empty string), and coordinates with raw=False raise ValueError. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising; its `error` text is byte-identical to the domain's own `list` tool's failed-row `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). An invalid id (path-injection attempt or wrong format) is also a ValueError, raised before any file access. With raw=True, an optional `numbered=True` prefixes every returned body line with its 1-based absolute body-line number in the `"<n>: "` form (plain decimal, no padding) -- under `offset`/`limit` windowing the numbers start at the clamped offset and never restart at 1, so a number seen in the output can be fed straight back into the generic `update` tool's `offset`. `numbered` is meaningful only with raw=True: combining it with raw=False raises ValueError (like `offset`/`limit`), and a numbered read of a document that fails to parse returns the `ParseFailureResult` described above, never numbered text. Numbered output must never be fed back verbatim into `content` for `update` or `create_vcr` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). The optional `language` parameter (default 'en') selects the language variant to read: omitted/'en' = the sharded docs/vcr/en/ document, exactly the default behavior; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant at docs/vcr/{language}/<id[:2]>/ (the EN source's exact basename). The language is shape-validated before any file access (a path-injection-shaped payload is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError, also before any file access. A raw=True read of a variant returns the variant's on-disk body verbatim (translation preserved); a raw=False read parses it through the variant's heading table, so the structured model holds canonical heading text. The `ParseFailureResult` `error` of a broken variant is byte-identical to list_vcr(language=...)'s failed row for the same file.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `raw` | `boolean` | No |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `numbered` | `boolean` | No |
| `language` | `string` | No |

### Tool: get_vcr_example

**Get VCR example**

Return a complete, valid sample verification case record document as raw markdown -- frontmatter and body -- exercising every section, for use as a learning example.

### Tool: get_vcr_schema

**Get VCR schema**

Return the VCR domain's generated JSON Schema (2020-12 dialect) as raw text -- the machine-readable, parsed-JSON view of the document structure, not the markdown view (call `get_vcr_template` for the authoring starting point). Fetch it for constraint discovery, structural questions, or an unresolved validation error -- never as a mandatory pre-authoring fetch. Generated by `specmgr schema` and kept current by a pre-commit hook/CI step; includes a `$comment` schema-layout version marker for detecting a shape change without diffing the whole document.

### Tool: get_vcr_template

**Get VCR template**

Return a VCR document template -- frontmatter and every body field present, populated with short placeholder ('blind text') content -- as raw markdown, for use as a starting point when drafting a new verification case record.

### Tool: list_dec

**List decisions**

Ids, titles, statuses, and refs of decisions in the configured decision base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_dec tool instead. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/dec/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/dec/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError. An optional glob pattern (e.g. 'dead*') filters the listing to the decisions whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_feat

**List features**

Ids, titles, statuses, and refs of features in the configured feature base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_feat tool instead. An optional glob pattern (e.g. 'feat-7*') filters the listing to the features whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The request path never fully parses a document's body (GitHub issue #187): a folder's row is resolved from its frontmatter+H1 alone until a background warmup (or an on-demand get_feat read) has fully parsed it, so a body-level parse failure may transiently appear healthy, and a missing/wrong-shape H1's error text may transiently differ from get_feat's -- both converge to get_feat's exact error once that file has been fully parsed. Set SPECMGR_FEAT_WARMUP_DISABLED to turn the background warmup off entirely (convergence then depends solely on on-demand reads).

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |

### Tool: list_gol

**List goals**

Ids, titles, statuses, and refs of goals in the configured goal base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_gol tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the goals whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/gol/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/gol/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_languages

**List the languages an artifact exists in**

Read-only. Report the language codes one artifact currently exists in. `type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg (feat documents are always English and are rejected with a ValueError) and `id` the artifact's id, shared by every language variant. Returns a `LanguageListResult`: `languages` -- 'en' first when the EN source exists (it is never invented: an id with variants but no EN source lists no 'en'), then every other language holding a variant, sorted by code -- and one `entries` row per language with `language`, `path` (the resolved absolute file path), `parseable`, and `error`; a variant that exists but fails to parse is listed with `parseable=false` and the parse error (byte-identical to the domain's list_<d>/get_<d> failure text for that file), never dropped and never raised. Only documents with the domain's own suffix (.md; .svg for svg) under docs/{type}/en/ (EN) and docs/{type}/{language}/ participate; siblings of another suffix and directory names that are not a two-letter lowercase language code are ignored. An id that exists in no language raises the domain's own not-found error; an unknown type or a path-injection/wrong-format id is a ValueError raised before any file access. It writes, creates and invalidates nothing. To translate use the translate_artifact prompt; to compare a variant with its source use check_translation_drift.

| Parameter | Type | Required |
| --- | --- | --- |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `id` | `string` | Yes |

### Tool: list_prb

**List problem statements**

Ids, titles, statuses, and refs of problem statements in the configured problem statement base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_prb tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the problem statements whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/prb/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/prb/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_qa

**List QA documents**

Ids, titles, statuses, and refs of QA documents in the configured QA base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_qa tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the QA documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/qa/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/qa/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_references

**List referenced artifacts**

Cross-references of one source document, resolved and paged. `type` is the source document's domain (one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg) and `id` the source's own identifier. The tool scans the source's frontmatter-stripped body (for an `svg` source: its root `title` and root `desc` text only) for reference tags (the shared reference-tag vocabulary in models.md._reference_tags: the UUID tags GOL/PRB/QA/UC/REQ/RSK/DEC/VCR/SYSRS/TXT/SVG/SOP/TSK/SET, each carrying a canonical uuid id, plus FEAT, carrying the full feat-NNN-slug id or the bare feat-NNN number; case-insensitive tag, space/tab/dash separator, anywhere in a line), dedupes repeated occurrences (first-occurrence order preserved), and resolves each unique reference to the referenced document in its own target domain. Returns a `PagedResult` of one `ReferenceRow` per unique reference: `type`, `id`, `title` (the referenced document's H1; an `svg` document's root `title`), and `path` (the referenced document's resolved absolute file path). A reference that cannot be resolved on disk is a row with null `title`/`path` and the target domain's not-found message in `error` -- it never raises. `max_results`/`offset` control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. An invalid `id` (path-injection attempt or wrong format for `type`) is a `ValueError` raised before any file access; a missing source document is the source domain's own `XNotFoundError`.

| Parameter | Type | Required |
| --- | --- | --- |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `id` | `string` | Yes |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |

### Tool: list_req

**List requirements**

Ids, titles, statuses, and refs of requirements in the configured requirement base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_req tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the requirements whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/req/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/req/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_rsk

**List risks**

Ids, titles, statuses, and refs of risks in the configured risk base directory, one page at a time, for context before addressing one by id. Each line also carries the initial/residual 5x5 zone levels, the TARA strategy word, the first `## Scope` entry, and the residual-risk coordinates (residual_probability/residual_impact/residual_product). 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_rsk tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the risks whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/rsk/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/rsk/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_set

**List set documents**

Ids, titles, statuses, and refs of set documents in the configured set base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_set tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the set documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/set/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/set/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_sop

**List Standard Operating Procedures**

Ids, titles, statuses, and refs of Standard Operating Procedures in the configured SOP base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_sop tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the Standard Operating Procedures whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/sop/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/sop/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_svg

**List svg documents**

Ids, titles (the root `title` text), statuses, and refs of svg documents in the configured svg base directory, one page at a time, for context before addressing one by id. Only the `.svg` files at a shard position (docs/svg/<language>/<id[:2]>/) are listed. A file that fails to parse appears inline as a failed row (`id` null, `error` set, `path` its absolute path) and counts in `error_count`; a file without a specmgr block is such a row whose `error` names the fix (`adopt_svg` with the file's own path and, to keep the document's id, the id from its file name). 'ref' is an opaque, extensionless identifier -- not a filename to read from disk; use the get_svg tool with the id instead. An optional glob pattern (e.g. 'dead*') filters the listing to the svg documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/svg/en/ sharded directory; any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/svg/{language}/ sharded directory (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_sysrs

**List System Requirements Specifications**

Ids, titles, statuses, and refs of System Requirements Specifications in the configured System Requirements Specification base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_sysrs tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the System Requirements Specifications whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/sysrs/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/sysrs/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_tsk

**List task lists**

Ids, titles, statuses, and refs of task lists in the configured task list base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_tsk tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the task lists whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/tsk/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/tsk/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_txt

**List free-form text documents**

Ids, titles, statuses, and refs of free-form text documents in the configured free-form text base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_txt tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the free-form text documents whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/txt/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/txt/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_uc

**List use cases**

Ids, titles, statuses, and refs of use cases in the configured use-case base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_uc tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the use cases whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/uc/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/uc/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: list_vcr

**List verification case records**

Ids, titles, statuses, and refs of verification case records in the configured verification case record base directory, one page at a time, for context before addressing one by id. 'ref' is an opaque, extensionless identifier -- not a filename to read from disk -- for documents that have no assigned id; use it with the get_vcr tool instead. An optional glob pattern (e.g. 'dead*') filters the listing to the verification case records whose id matches it, case-insensitively; glob=None (the default) lists everything, and an empty string matches nothing. max_results/offset control paging (default page size 25, capped at 100); out-of-range values are clamped, not errored. The optional `language` parameter (default 'en') selects the directory scanned: omitted/'en' = the docs/vcr/en/ sharded directory (the default language, en); any other ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = only that language's docs/vcr/{language}/ sharded directory, listing exactly the existing variants of that language (there is deliberately no 'all languages' mode). The language is shape-validated before any file access (an invalid-shaped value is a ValueError, like an invalid id), and a shape-valid language without a packaged heading-mapping table is rejected up front with an actionable ValueError.

| Parameter | Type | Required |
| --- | --- | --- |
| `max_results` | `integer | None` | No |
| `offset` | `integer | None` | No |
| `glob` | `string | None` | No |
| `language` | `string` | No |

### Tool: mdformat

**Format markdown document**

Format a markdown file in place, preserving any YAML frontmatter. Returns True if the file was changed, False if already formatted.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_dec

**Parse decision**

Parse a decision markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.dec.models.v1.DecDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the decision base directory: a file in the docs/dec/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/dec/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_feat

**Parse feature**

Parse a feature markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.feat.models.v1.FeatDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_gol

**Parse goal**

Parse a goal markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.gol.models.v1.GolDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the goal base directory: a file in the docs/gol/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/gol/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_prb

**Parse problem statement**

Parse a problem statement markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.prb.models.v1.PrbDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the problem statement base directory: a file in the docs/prb/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/prb/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_qa

**Parse QA document**

Parse a QA document markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.qa.models.v2.QaDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the QA document base directory: a file in the docs/qa/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/qa/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_req

**Parse requirement**

Parse a requirement markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.req.models.v1.ReqDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the requirement base directory: a file in the docs/req/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/req/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_rsk

**Parse risk**

Parse a risk markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.rsk.models.v1.RskDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the risk base directory: a file in the docs/rsk/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/rsk/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_set

**Parse set**

Parse a set markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.set.models.v1.SetDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the set base directory: a file in the docs/set/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/set/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_sop

**Parse Standard Operating Procedure**

Parse a Standard Operating Procedure markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.sop.models.v1.SopDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the Standard Operating Procedure base directory: a file in the docs/sop/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/sop/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_svg

**Parse svg**

Parse an svg file (an SVG image with the specmgr frontmatter block) from disk into a structured `SvgDocument`: the frontmatter, the artifact title (the root `title` text), the root `desc` text and the text set; never the image body. `path` is any readable path with the suffix `.svg` (else a `ValueError` before any file access). An existing file that fails to parse (not in the accepted input form, outside the security allowlist, no or an invalid specmgr block, no root `title`) returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it) instead of raising (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e); a missing or unreadable path still raises the `OSError`-family file-access error from `Path.read_text()`. An SVG file without a specmgr block is not a document yet: `adopt_svg` stores it as one.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_sysrs

**Parse System Requirements Specification**

Parse a System Requirements Specification markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.sysrs.models.v1.SysrsDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the System Requirements Specification base directory: a file in the docs/sysrs/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/sysrs/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_tsk

**Parse task list**

Parse a task list markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.tsk.models.v1.TskDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the task list base directory: a file in the docs/tsk/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/tsk/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_txt

**Parse free-form text**

Parse a free-form text markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.txt.models.v1.TxtDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the free-form text base directory: a file in the docs/txt/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/txt/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_uc

**Parse use case**

Parse a use-case markdown file (YAML frontmatter + body) from disk into a structured document. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the use case base directory: a file in the docs/uc/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/uc/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: parse_vcr

**Parse verification case record**

Parse a verification case record markdown file (YAML frontmatter + body) from disk into a structured :class:`~biz.dfch.specmgr.vcr.models.v1.VcrDocument`. An existing file that fails to parse returns a non-raising `ValidateResult` (`valid=False`, a single `errors[].message` capped at 300 chars as the generic `validate` tool caps it, feat-110) instead of raising `AssertionError`/`pydantic.ValidationError`/`yaml.YAMLError` (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e, GitHub issue #204 -- case 5 of the DEC 519d1206 non-raising-structured-result workaround chain); a truly-absent or unreadable path still raises the `OSError`-family file-access error (`FileNotFoundError`/`PermissionError`/`OSError`) from `Path.read_text()`. The file's language is derived from its path position relative to the verification case record base directory: a file in the docs/vcr/en/ language directory parses canonical (no heading-mapping table); a file in a direct two-letter docs/vcr/{language}/ language directory parses through that language's table (an actionable ValueError when no table exists for the language); any other location parses canonical.

| Parameter | Type | Required |
| --- | --- | --- |
| `path` | `string` | Yes |

### Tool: plantuml_encode

**Encode text to the PlantUML classic URL encoding**

Encode PlantUML (or any) text to the PlantUML classic URL encoding (custom-base64 0-9A-Za-z-_ over the raw-deflate stream of the text's UTF-8 bytes, no prefix -- the SoWkI... form, rulebook §5.1). Returns the encoding itself, i.e. the {enc} payload of GET {base}/svg/{enc} -- the tool takes no base URL, so prepend the configured server base (SPECMGR_PLANTUML_URL for the url source) to build the renderable URL. Fully offline: no source, subprocess, or network is involved. Decode it back with the library's decode_puml (round-trip lossless).

| Parameter | Type | Required |
| --- | --- | --- |
| `text` | `string` | Yes |

### Tool: set_classification

**Set document classification**

Replace the free-text `classification` frontmatter field of an existing document across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), also bumping `updated` and leaving the body and every other frontmatter field untouched (for `svg` only the specmgr metadata block is rewritten, in its canonical form, and the SVG body stays byte-identical). `classification` is fully free-text -- no closed vocabulary; a blank or whitespace-only value clears it back to `None`/absent. No `create_*` tool accepts a `classification` argument at all -- this is the sole classification-change entry point. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error (a truly-absent id still raises) -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c; DEC b8c9bfea-6dcf-4158-bfc5-4e17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). An invalid `id` (path-injection attempt or wrong format for `type`) or an unknown `type` is a `ValueError` raised before any file access, as is, for `svg`, a `classification` that cannot be written into an SVG file as XML (it contains `]]>` or a character XML 1.0 does not allow) or that would make the specmgr block larger than 64 KiB. Returns the updated frontmatter only (no body) on success; use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp stay untouched. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `classification` | `string` | Yes |
| `language` | `string` | No |

### Tool: set_feat_id

**Rename feature id**

Rename an existing feature's id: validates new_id's feat-NNN-slug shape, refuses if new_id's folder already exists, renames <base>/<id>/ to <base>/<new_id>/, rewrites the README frontmatter id to new_id, bumps updated, and leaves the body byte-identical. Does not update or search for references to the old id in any other document. Returns the renamed document's frontmatter only (no body); use the corresponding `get_feat` tool to fetch the full document afterward.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `new_id` | `string` | Yes |

### Tool: set_status

**Set document status**

Replace the status of an existing document across every domain (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), also bumping `updated` (the whole-body domains) and leaving the body untouched (for `svg` only the specmgr metadata block is rewritten, in its canonical form, and the SVG body stays byte-identical). When `status` already equals the document's current status, this is a no-op -- no write, no `updated` bump -- and still returns the same value shape a changed-status call would (issue #109). The new `status` must be one of the domain's own closed vocabulary values (see the domain's `XFrontmatter.status` field); an out-of-vocabulary `status` does NOT raise -- it returns a structured, non-raising `InvalidStatusResult` ({valid: false, type, status, allowed_values, message}) instead, so the allowed-values detail survives MCP clients that truncate error content. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error (a truly-absent id still raises, and the out-of-vocabulary-status `InvalidStatusResult` check above still runs first, pre-lock/pre-load) -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c; DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). Neither `create_*` nor the generic `update` tool accepts a `status` argument at all -- this is the sole status-change entry point. An invalid `id` (path-injection attempt or wrong format for `type`) is a `ValueError` raised before any file access. Returns the updated frontmatter only (no body) on success; use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp stay untouched. Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access. Per-domain status state machine (feat-108-fsm, GitHub issue #108, DEC a79608e4-88cd-498f-8ca1-445df4d04f92): each whole-body domain's own `_STATUS_TRANSITIONS` table (current status -> allowed target statuses, defined next to the domain's own `_ALLOWED_STATUSES` in its frontmatter module) is enforced post-load/pre-write, immediately after the unchanged-status no-op comparison and before any write: a transition the machine does not allow returns a non-raising `InvalidStatusTransitionResult` (`{valid: false, type, from_status, to_status, allowed_values, message}`) instead of writing -- `allowed_values` are the targets allowed FROM THE CURRENT STATE, sorted, never the domain's full flat vocabulary, and an empty `allowed_values` marks a terminal current state, whose message reads `... Status '{from_status}' is terminal (no outgoing transitions).` -- and nothing is persisted (the `updated` timestamp is not bumped). This is the tool's second, post-load error surface, distinct from the pre-dispatch/pre-load out-of-vocabulary `InvalidStatusResult` above (case 2 of the DEC 519d1206-4d2a-4500-9046-6db635209996 non-raising-structured-result chain, still running first, unchanged): the transition check is case 6 of the same chain, so the current-state-relative detail survives MCP clients that truncate error content.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `status` | `string` | Yes |
| `language` | `string` | No |

### Tool: update

**Update document**

Whole-body or line-range replace of an existing document's content across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg), preserving its id/type/status/created/version; only `updated` changes. With no `offset`/`limit`, `content` is the full replacement body (body markdown only, no frontmatter block). With `offset`, `content` replaces the body line(s) starting at 1-based line `offset` of the current on-disk body: `limit` is the number of lines to replace (`offset`..`offset+limit-1`; `limit` omitted = through the last body line, `limit=0` = pure insert), and `offset=N+1` (one past the last body line) appends after it; the spliced result is validated as a whole document before anything is written. `offset`/`limit` address the frontmatter-stripped body, never the raw on-disk `.md` file: the YAML frontmatter block is variable-length, so a raw file read's line numbers are never the same as body-line coordinates -- the only safe source of coordinates is a `get_<d>(id, raw=True)` read, never a raw file read minus an assumed constant. For `svg` the body is the SVG text of the file without its specmgr metadata block (the text `get_svg(raw=True)` returns), so the block is never addressed: one specmgr block inside `content` (or the spliced result) is removed unread, two blocks or `id="specmgr"` on another element are a content failure, the result must keep a non-empty root `title`, and whole-body `content` is accepted exactly when `validate(type="svg", full=False)` accepts it; a line-range replace leaves every line outside the range, and the body's final line break or its absence, unchanged. A `get_<d>(raw=True, numbered=True)` read's numbered output must never be fed back verbatim into `content` -- strip the `"<n>: "` prefix from each line first (it is likewise never a valid `edit` `old_str`). `status` is never settable -- use the generic `set_status` tool. A document that exists but fails to parse returns a `ParseFailureResult` (`error`/`path`/`id`) instead of raising the domain's not-found error -- its `error` text is byte-identical to the domain's `list_<d>` failed row's `error` for the same file (identical field path and cause, including the trailing pydantic documentation line; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- and a truly-absent id still raises the domain's not-found error. A content-validation failure on the submitted new content (or, in range mode, on the spliced result) returns a non-raising `ValidateResult` (`valid=False`, `errors=[{message}]`) with the message capped at 300 chars as the generic `validate` tool caps it, instead of raising `AssertionError`/`pydantic.ValidationError` (DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, GitHub issue #170 -- case 4 of the DEC 519d1206 non-raising-structured-result workaround chain). An invalid `id` (path-injection attempt or wrong format for `type`) or misused range coordinates (`limit` without `offset`) is a `ValueError` raised before any file access. Each domain's structure reference is its own `get_<d>_schema` tool (the generated JSON Schema), with `get_<d>_template`/`get_<d>_example` as the authoring starting points. Returns an `UpdateResult`: `frontmatter`, the updated frontmatter (no body) of the dispatched domain, plus `snippet` -- in range mode, the before/after window of the touched range (dropped lines numbered pre-splice, inserted lines numbered post-splice, up to 2 unchanged context lines per side, each line `<marker> <n>: <line text>`); `snippet` is `None` in whole-body mode and for the whole-body-equivalent range (`offset=1` with `limit` omitted). Use the corresponding `get_<d>` tool to fetch the full document afterward. The optional `language` parameter (default 'en', feat-197-i18n) selects the language variant to act on: omitted/'en' = the default-language document in the `en/` sharded directory, exactly the default behavior; a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') = that language's variant in its own docs/<type>/{language}/ sharded directory (found by id-scan of that directory), acting on that file ONLY -- the EN file's content and `updated` timestamp stay untouched -- with the submitted content validated through that language's heading-mapping table (translated headings are accepted). Every whole-body type except `feat` supports a non-default language; for `feat` (always English) a non-default `language` raises a `ValueError`, as does a malformed `language` or one with no packaged heading-mapping table -- all raised before any file access.

| Parameter | Type | Required |
| --- | --- | --- |
| `id` | `string` | Yes |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `content` | `string` | Yes |
| `offset` | `integer | None` | No |
| `limit` | `integer | None` | No |
| `language` | `string` | No |

### Tool: validate

**Validate document content**

Disk-free, id-free dry run validating document content across the whole-body domains (`type` is one of req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg). `full=False` (default) validates body-only content (no frontmatter); `full=True` validates a complete document (frontmatter + body). Never raises for a content-validation failure: always returns `{valid: bool, errors: list[{message: str}]}` -- `errors` is empty when `valid` is `True`, and each `message` is truncated to at most `_MAX_VALIDATE_ERROR_CHARS` (300) characters (plus an `"... (truncated)"` suffix when truncation occurred) rather than returned verbatim without limit. A `full`/content-shape mismatch, or an unsupported `type`, is a caller-usage error and still raises `ValueError` before any validation runs. For `svg` both shapes are complete SVG files, so there is no shape check: `full=False` validates a body (one specmgr block in it is removed first; the content `update` and `create_svg` without a `title` accept), `full=True` a complete stored file with exactly one valid specmgr block (a missing block is `valid=False`, pointing at `adopt_svg`). This is the sole validate entry point for these domains -- the former per-domain `validate_<d>` tools are removed. Each domain's structure reference is its own `get_<d>_schema` tool (the generated JSON Schema), with `get_<d>_template`/`get_<d>_example` as the authoring starting points.

| Parameter | Type | Required |
| --- | --- | --- |
| `type` | `string (enum: req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg)` | Yes |
| `content` | `string` | Yes |
| `full` | `boolean` | No |

### Tool: validate_plantuml

**Validate PlantUML diagram text**

Validate PlantUML diagram text through the strict validation chain (the frozen rulebook specmgr://uc/plantuml §3): the structure check always runs first (on a structure red the parser is never called -- no subprocess, no network), then the single configured source (the first set of SPECMGR_PLANTUML_JAR/SPECMGR_PLANTUML_BIN/SPECMGR_PLANTUML_URL; no fall-through -- a set-but-unavailable source is a hard failure with reason + fix hint), and the all-unset state degrades to the structure-only floor. A PlantUML server crash page (200 + the embedded Java-exception trace -- the recognised 1.2026.8 crash line of the rulebook §5.2 matrix, the known self-message/note-left shape bug) is a recognised INVALID row: valid=false with the line-0 crash finding carrying the exception class and a fix hint pointing at the rulebook §2.9 anchored notes. Content-based: pass the diagram text (a CLI reads the file and passes its text). Never raises for validation content -- returns the non-raising §3.6 result model: structure_ok, valid/rendered (None = not run, never run-and-failed), checked_by (jar/bin/url/structure), errors and warnings (1-based line + message + fix hint), source_state (ok/misconfigured/unavailable/inconclusive/none), available, reason, fix_hint.

| Parameter | Type | Required |
| --- | --- | --- |
| `text` | `string` | Yes |

## Prompts

| Name | Description |
| --- | --- |
| [`compact_history`](#prompt-compact_history) | Guides the LLM through rotating older 'Recent Updates' entries out of a .specmgr feature folder's README.md and into an optional sibling history.md, leaving a pointer line behind, per DEC e369ee2e-3353-4f92-991c-6367d76d832e. |
| [`create_dec`](#prompt-create_dec) | Guides the LLM through checking for an existing similar decision, gathering the required information, and driving create_dec/validate to author a new DEC document. The structure reference is the `get_dec_schema` tool (the generated JSON Schema); the `get_dec_template`/`get_dec_example` tools return the authoring template and a complete sample. |
| [`create_feat`](#prompt-create_feat) | Guides the LLM through checking for an existing similar feature, gathering the required information, and driving create_feat/validate to author a new FEAT document. The structure reference is the `get_feat_schema` tool (the generated JSON Schema); the `get_feat_template`/`get_feat_example` tools return the authoring template and a complete sample. |
| [`create_gol`](#prompt-create_gol) | Guides the LLM through checking for an existing similar goal, gathering the required information, and driving create_gol/validate to author a new GOL document. The structure reference is the `get_gol_schema` tool (the generated JSON Schema); the `get_gol_template`/`get_gol_example` tools return the authoring template and a complete sample. |
| [`create_prb`](#prompt-create_prb) | Guides the LLM through checking for an existing similar problem statement, optionally carrying over already-answered 5W2H questions from a linked QA document (qa_id), interviewing the user for whichever 5W2H current-state questions remain, synthesizing the Summary and Gap, composing the mandatory Problem Statement lead sentence, and driving create_prb/validate to author a new PRB document. The structure reference is the `get_prb_schema` tool (the generated JSON Schema); the `get_prb_template`/`get_prb_example` tools return the authoring template and a complete sample. |
| [`create_qa`](#prompt-create_qa) | Guides the LLM through checking for an existing similar QA document, gathering answers to ISO/IEC 25010:2023 characteristic-relevant questions, and driving create_qa/validate to author a new QA document. The structure reference is the `get_qa_schema` tool (the generated JSON Schema); the `get_qa_template`/`get_qa_example` tools return the authoring template and a complete sample. |
| [`create_req`](#prompt-create_req) | Guides the LLM through checking for an existing similar requirement, gathering the required information, and driving create_req/validate to author a new REQ document. The structure reference is the `get_req_schema` tool (the generated JSON Schema); the `get_req_template`/`get_req_example` tools return the authoring template and a complete sample. |
| [`create_risk`](#prompt-create_risk) | Guides the LLM through checking for an existing similar risk, gathering the required information, and driving create_rsk/validate to author a new RSK document. The structure reference is the `get_rsk_schema` tool (the generated JSON Schema); the `get_rsk_template`/`get_rsk_example` tools return the authoring template and a complete sample. |
| [`create_set`](#prompt-create_set) | Guides the LLM through checking for an existing similar set document, gathering the required information, and driving create_set/validate to author a new set document. The structure reference is the `get_set_schema` tool (the generated JSON Schema); the `get_set_template`/`get_set_example` tools return the authoring template and a complete sample. |
| [`create_sop`](#prompt-create_sop) | Guides the LLM through checking for an existing similar SOP, gathering the required information, and driving create_sop/validate to author a new SOP document. The structure reference is the `get_sop_schema` tool (the generated JSON Schema); the `get_sop_template`/`get_sop_example` tools return the authoring template and a complete sample. |
| [`create_svg`](#prompt-create_svg) | Guides the LLM through checking for an existing similar svg document, finding the SVG file another tool produced and its title, and driving adopt_svg/create_svg to store it as a new svg document. The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample. |
| [`create_sysrs`](#prompt-create_sysrs) | Guides the LLM through checking for an existing similar system requirements specification, gathering the required information, and driving create_sysrs/validate to author a new SYSRS document. The structure reference is the `get_sysrs_schema` tool (the generated JSON Schema); the `get_sysrs_template`/`get_sysrs_example` tools return the authoring template and a complete sample. |
| [`create_task`](#prompt-create_task) | Guides the LLM through checking for an existing similar task list, gathering the required information, and driving create_tsk/validate to author a new TSK document. The structure reference is the `get_tsk_schema` tool (the generated JSON Schema); the `get_tsk_template`/`get_tsk_example` tools return the authoring template and a complete sample. |
| [`create_txt`](#prompt-create_txt) | Guides the LLM through checking for an existing similar free-form text document, gathering the required information, and driving create_txt/validate to author a new TXT document. The structure reference is the `get_txt_schema` tool (the generated JSON Schema); the `get_txt_template`/`get_txt_example` tools return the authoring template and a complete sample. |
| [`create_uc`](#prompt-create_uc) | Guides the LLM through checking for an existing similar use case, gathering the required information, and driving create_uc/validate to author a new UC document. The structure reference is the `get_uc_schema` tool (the generated JSON Schema); the `get_uc_template`/`get_uc_example` tools return the authoring template and a complete sample. |
| [`create_vcr`](#prompt-create_vcr) | Guides the LLM through checking for an existing similar verification case record, gathering the required information, and driving create_vcr/validate to author a new VCR document. The structure reference is the `get_vcr_schema` tool (the generated JSON Schema); the `get_vcr_template`/`get_vcr_example` tools return the authoring template and a complete sample. |
| [`generate_uc_sequence_diagram`](#prompt-generate_uc_sequence_diagram) | Guides the LLM through the rulebook §3.8 agent flow for one use case: read the frozen rulebook (specmgr://uc/plantuml) first, build a TodoWrite plan, read the UC via get_uc (a ParseFailureResult stops the flow), apply the §2.11 Subfunction judgment, fetch the deterministic skeleton via get_uc_sequence_skeleton, attribute every UNATTRIBUTED marker by understanding the free text (pre-filled arrows are positional, not semantic, and may be corrected; the question tool MUST be used whenever not confident), enforce the zero-marker rule, loop validate_plantuml until green at the highest available layer (source_state != ok with a source set => report reason/fix_hint and do not write; all unset => write with the ' validated: structure-only header), write the .puml file host-native at diagrams/uc/<id>.sequence.puml (no specmgr tool writes .puml), and never commit. |
| [`implement_feat`](#prompt-implement_feat) | Guides the LLM through implementing an existing feature plan, phase by phase, under the orchestrator discipline: read the plan in full, build a phase-by-phase TodoWrite list, delegate each phase to a fresh subagent via your host's task-delegation tool, if one exists (the DEC 4481b1fd-26e5-46bc-8f1b-236b638385b2 optional-delegation pattern, never assumed present), independently verify each subagent's result before advancing (re-run the phase's quality gate, inspect the diff, confirm the phase's acceptance criteria), never write or edit code files yourself, and fall back to direct single-session implementation when no delegation tool exists -- then run the capped review-fix loop after the final verification phase (3 cycles; done only after a clean exit). |
| [`implement_task`](#prompt-implement_task) | Reads an existing task list by id, builds a TodoWrite list from its items, and uses the question tool to resolve ambiguity before proceeding. |
| [`refine`](#prompt-refine) | Guides the LLM through appending a batch of new, unanswered interview questions (each numbered with its target category's next `**<d>.<NNNN>**: ` prefix and carrying the `TODO: answer pending` placeholder in place of an answer) to an existing QA document, for `Elicitation Context` or one or more of the nine ISO/IEC 25010:2023 quality characteristics. |
| [`refine_feat`](#prompt-refine_feat) | Guides the LLM through a pre-implementation plan-readiness review of an existing feature (testable acceptance criteria, phase ordering and dependencies, scope clarity, unresolved decisions): reading the plan via get_feat with raw=True, asking the user which findings to apply via the question tool, applying the approved fixes with the generic update tool (type="feat", line-range replace preferred so unchanged regions stay byte-identical), and re-checking with the generic validate tool (type="feat", full=True) -- host file tools only as a fallback for hosts without those specmgr tools. |
| [`repair`](#prompt-repair) | Guides the LLM through repairing a whole-body specmgr document that currently fails to parse: discover it via get_<d>(id)'s non-raising parse-failure result (error/path/id -- the error text byte-identical to list_<d>()'s failed row for the same file; every whole-body domain, DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c -- time-qualified for feat only, DEC 3982712a-a46b-4b2b-809f-9c6925a49b44: list_feat's own row may transiently differ until its background warmup or an on-demand get_feat read has fully parsed that file) when an id is given, or list_<d>()'s '<failed to parse>' failed row without one; read the raw file with the host's own file-read tool, fix only what the error addresses while preserving the frontmatter id/created/status/version byte-for-byte (except an error that names the field version (field 'version'), branched on its signature: 'written with a newer schema version' -- stop and ask the user with the question tool whether a newer SpecMgr wrote it (newer SpecMgr: upgrade SpecMgr, touch nothing; a hand edit: set only the version: line to the value the error names; unsure: change nothing); 'not a version in the schema history' -- follow specmgr://schema-history/<type>: set the version: line to the expected value the error names, or add it when it is missing, for a missing or empty frontmatter a '---' delimited frontmatter block holding version: '<expected>', validate, and convert the body only if that fails; a 'version' only in pydantic's input_value echo does not count; version is the schema version of the document type) (a repair is not an edit); a body error about an unknown section may come from a newer SpecMgr: ask before removing a section, and never delete a reference section only to make validate pass; loop validate(type, content, full=True) until green, write the repaired text back to the same path with the host's own file-write tool (never via the generic update (or edit) tool, which is structurally unable to repair a document that fails to parse), then confirm the repair against the file as it now exists on disk with one more real get_<d>(id)/list_<d>() call (success: the parsed document, not an error-carrying result). Degrades to diagnose-only on a host without file read/write tools. For svg, a missing or invalid specmgr block is repaired with adopt_svg(path, id=...) on the stored file, never by writing a block by hand, except a version-only defect (an error that names the field version, field 'version', a missing key included): its version: line is set or added by hand after the same signature branch, which keeps status and classification (adopt_svg refuses a block written with a newer schema version); more than one block, id="specmgr" on another element (both rejected by adopt_svg) and a defect in the body go through the host-native raw-file repair with the validate(type="svg", full=True) loop. |
| [`review_feat`](#prompt-review_feat) | Guides the LLM through a portable post-implementation review of a finished feature: read the plan in full, resolve the code diff (the merge-base against dev), apply the feat-reviewer checklist (the nine ISO/IEC 25010:2023 product-quality characteristics plus the feature-plan convention layer and an optional local layer), and report Errors/Gaps/Discrepancies/Improvements/Positives as TSK-compatible checklist items, each with a file:line citation -- report-only, never edits, writes, or commits -- including the conditional, ready-to-paste Proposed Fix Phase block (next unused phase number, tasks derived from Errors/Gaps/Discrepancies only, [NEEDS DECISION] flagging) when any Errors/Gaps/Discrepancies remain. |
| [`translate_artifact`](#prompt-translate_artifact) | Guides the LLM through producing (or updating) a target-language variant of a whole-body specmgr document (req/uc/tsk/qa/prb/gol/rsk/dec/sop/vcr/sysrs/txt/set/svg; feat is always English and out of scope): read the specmgr://i18n resource first, read the source via get_<d>(id, raw=True, language=...) (a ParseFailureResult stops the flow), decide create (create_<d>(content, language, id)) versus update (the generic update/edit with language), translate only free-form prose and fixed-text heading text via the language's heading table -- never the closed-vocabulary/schema-constant tokens (RSK Strategy/Probability/Impact, VCR Coverage/AC method words, REQ Level/Priority, Option/Step/Extension tokens, cross-reference tags, timestamps, ...) nor PRB's problem_statement -- retry the write a bounded number of times on a non-raising ValidateResult (the validate tool cannot dry-run a translation), verify with get_<d>(id, language=...), and report. A language without a heading table stops the flow. Never commits, never writes English, never changes the frontmatter id/status. |
| [`update_dec`](#prompt-update_dec) | Guides the LLM through revising an existing decision by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_dec_schema` tool (the generated JSON Schema); the `get_dec_template`/`get_dec_example` tools return the authoring template and a complete sample. |
| [`update_feat`](#prompt-update_feat) | Guides the LLM through revising an existing feature by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_feat_schema` tool (the generated JSON Schema); the `get_feat_template`/`get_feat_example` tools return the authoring template and a complete sample. |
| [`update_gol`](#prompt-update_gol) | Guides the LLM through revising an existing goal by id: reading current state, showing which sections are present vs. empty, eliciting revisions, applying the change with the right tool, and validating. The structure reference is the `get_gol_schema` tool (the generated JSON Schema); the `get_gol_template`/`get_gol_example` tools return the authoring template and a complete sample. |
| [`update_prb`](#prompt-update_prb) | Guides the LLM through revising an existing problem statement by id: reading current state (if needed, repairing an old-shape document missing the mandatory lead sentence or a wrong or missing frontmatter `version` (asking the user first when the error says `written with a newer schema version`) with the host's own file-read/file-write tools), showing which of the 7 5W2H questions are answered, eliciting revisions, re-synthesizing Summary/Gap, applying the change with the right tool, and validating. The structure reference is the `get_prb_schema` tool (the generated JSON Schema); the `get_prb_template`/`get_prb_example` tools return the authoring template and a complete sample. |
| [`update_qa`](#prompt-update_qa) | Guides the LLM through revising an existing QA document by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_qa_schema` tool (the generated JSON Schema); the `get_qa_template`/`get_qa_example` tools return the authoring template and a complete sample. |
| [`update_req`](#prompt-update_req) | Guides the LLM through revising an existing requirement by id: reading current state (if needed, repairing a legacy `## Level` value or a wrong or missing frontmatter `version` (asking the user first when the error says `written with a newer schema version`) with the host's own file-read/file-write tools), applying the requested change with the right tool, and validating. The structure reference is the `get_req_schema` tool (the generated JSON Schema); the `get_req_template`/`get_req_example` tools return the authoring template and a complete sample. |
| [`update_risk`](#prompt-update_risk) | Guides the LLM through revising an existing risk by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_rsk_schema` tool (the generated JSON Schema); the `get_rsk_template`/`get_rsk_example` tools return the authoring template and a complete sample. |
| [`update_set`](#prompt-update_set) | Guides the LLM through revising an existing set document by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_set_schema` tool (the generated JSON Schema); the `get_set_template`/`get_set_example` tools return the authoring template and a complete sample. |
| [`update_sop`](#prompt-update_sop) | Guides the LLM through revising an existing SOP by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_sop_schema` tool (the generated JSON Schema); the `get_sop_template`/`get_sop_example` tools return the authoring template and a complete sample. |
| [`update_svg`](#prompt-update_svg) | Guides the LLM through revising an existing svg document by id: reading current state, importing a regenerated image again or applying the requested change with the right tool, and validating. The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample. |
| [`update_sysrs`](#prompt-update_sysrs) | Guides the LLM through revising an existing SYSRS by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_sysrs_schema` tool (the generated JSON Schema); the `get_sysrs_template`/`get_sysrs_example` tools return the authoring template and a complete sample. |
| [`update_task`](#prompt-update_task) | Guides the LLM through revising an existing task list by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_tsk_schema` tool (the generated JSON Schema); the `get_tsk_template`/`get_tsk_example` tools return the authoring template and a complete sample. |
| [`update_txt`](#prompt-update_txt) | Guides the LLM through revising an existing free-form text document by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_txt_schema` tool (the generated JSON Schema); the `get_txt_template`/`get_txt_example` tools return the authoring template and a complete sample. |
| [`update_uc`](#prompt-update_uc) | Guides the LLM through revising an existing use case by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_uc_schema` tool (the generated JSON Schema); the `get_uc_template`/`get_uc_example` tools return the authoring template and a complete sample. |
| [`update_vcr`](#prompt-update_vcr) | Guides the LLM through revising an existing verification case record by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_vcr_schema` tool (the generated JSON Schema); the `get_vcr_template`/`get_vcr_example` tools return the authoring template and a complete sample. |

### Prompt: compact_history

Guides the LLM through rotating older 'Recent Updates' entries out of a .specmgr feature folder's README.md and into an optional sibling history.md, leaving a pointer line behind, per DEC e369ee2e-3353-4f92-991c-6367d76d832e.

| Argument | Required | Description |
| --- | --- | --- |
| `feature_id` | Yes |  |
| `cutoff_hint` | No |  |

### Prompt: create_dec

Guides the LLM through checking for an existing similar decision, gathering the required information, and driving create_dec/validate to author a new DEC document. The structure reference is the `get_dec_schema` tool (the generated JSON Schema); the `get_dec_template`/`get_dec_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_feat

Guides the LLM through checking for an existing similar feature, gathering the required information, and driving create_feat/validate to author a new FEAT document. The structure reference is the `get_feat_schema` tool (the generated JSON Schema); the `get_feat_template`/`get_feat_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_gol

Guides the LLM through checking for an existing similar goal, gathering the required information, and driving create_gol/validate to author a new GOL document. The structure reference is the `get_gol_schema` tool (the generated JSON Schema); the `get_gol_template`/`get_gol_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_prb

Guides the LLM through checking for an existing similar problem statement, optionally carrying over already-answered 5W2H questions from a linked QA document (qa_id), interviewing the user for whichever 5W2H current-state questions remain, synthesizing the Summary and Gap, composing the mandatory Problem Statement lead sentence, and driving create_prb/validate to author a new PRB document. The structure reference is the `get_prb_schema` tool (the generated JSON Schema); the `get_prb_template`/`get_prb_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |
| `qa_id` | No |  |

### Prompt: create_qa

Guides the LLM through checking for an existing similar QA document, gathering answers to ISO/IEC 25010:2023 characteristic-relevant questions, and driving create_qa/validate to author a new QA document. The structure reference is the `get_qa_schema` tool (the generated JSON Schema); the `get_qa_template`/`get_qa_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_req

Guides the LLM through checking for an existing similar requirement, gathering the required information, and driving create_req/validate to author a new REQ document. The structure reference is the `get_req_schema` tool (the generated JSON Schema); the `get_req_template`/`get_req_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_risk

Guides the LLM through checking for an existing similar risk, gathering the required information, and driving create_rsk/validate to author a new RSK document. The structure reference is the `get_rsk_schema` tool (the generated JSON Schema); the `get_rsk_template`/`get_rsk_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_set

Guides the LLM through checking for an existing similar set document, gathering the required information, and driving create_set/validate to author a new set document. The structure reference is the `get_set_schema` tool (the generated JSON Schema); the `get_set_template`/`get_set_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_sop

Guides the LLM through checking for an existing similar SOP, gathering the required information, and driving create_sop/validate to author a new SOP document. The structure reference is the `get_sop_schema` tool (the generated JSON Schema); the `get_sop_template`/`get_sop_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_svg

Guides the LLM through checking for an existing similar svg document, finding the SVG file another tool produced and its title, and driving adopt_svg/create_svg to store it as a new svg document. The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_sysrs

Guides the LLM through checking for an existing similar system requirements specification, gathering the required information, and driving create_sysrs/validate to author a new SYSRS document. The structure reference is the `get_sysrs_schema` tool (the generated JSON Schema); the `get_sysrs_template`/`get_sysrs_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_task

Guides the LLM through checking for an existing similar task list, gathering the required information, and driving create_tsk/validate to author a new TSK document. The structure reference is the `get_tsk_schema` tool (the generated JSON Schema); the `get_tsk_template`/`get_tsk_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_txt

Guides the LLM through checking for an existing similar free-form text document, gathering the required information, and driving create_txt/validate to author a new TXT document. The structure reference is the `get_txt_schema` tool (the generated JSON Schema); the `get_txt_template`/`get_txt_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_uc

Guides the LLM through checking for an existing similar use case, gathering the required information, and driving create_uc/validate to author a new UC document. The structure reference is the `get_uc_schema` tool (the generated JSON Schema); the `get_uc_template`/`get_uc_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: create_vcr

Guides the LLM through checking for an existing similar verification case record, gathering the required information, and driving create_vcr/validate to author a new VCR document. The structure reference is the `get_vcr_schema` tool (the generated JSON Schema); the `get_vcr_template`/`get_vcr_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `topic` | Yes |  |

### Prompt: generate_uc_sequence_diagram

Guides the LLM through the rulebook §3.8 agent flow for one use case: read the frozen rulebook (specmgr://uc/plantuml) first, build a TodoWrite plan, read the UC via get_uc (a ParseFailureResult stops the flow), apply the §2.11 Subfunction judgment, fetch the deterministic skeleton via get_uc_sequence_skeleton, attribute every UNATTRIBUTED marker by understanding the free text (pre-filled arrows are positional, not semantic, and may be corrected; the question tool MUST be used whenever not confident), enforce the zero-marker rule, loop validate_plantuml until green at the highest available layer (source_state != ok with a source set => report reason/fix_hint and do not write; all unset => write with the ' validated: structure-only header), write the .puml file host-native at diagrams/uc/<id>.sequence.puml (no specmgr tool writes .puml), and never commit.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |

### Prompt: implement_feat

Guides the LLM through implementing an existing feature plan, phase by phase, under the orchestrator discipline: read the plan in full, build a phase-by-phase TodoWrite list, delegate each phase to a fresh subagent via your host's task-delegation tool, if one exists (the DEC 4481b1fd-26e5-46bc-8f1b-236b638385b2 optional-delegation pattern, never assumed present), independently verify each subagent's result before advancing (re-run the phase's quality gate, inspect the diff, confirm the phase's acceptance criteria), never write or edit code files yourself, and fall back to direct single-session implementation when no delegation tool exists -- then run the capped review-fix loop after the final verification phase (3 cycles; done only after a clean exit).

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |

### Prompt: implement_task

Reads an existing task list by id, builds a TodoWrite list from its items, and uses the question tool to resolve ambiguity before proceeding.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |

### Prompt: refine

Guides the LLM through appending a batch of new, unanswered interview questions (each numbered with its target category's next `**<d>.<NNNN>**: ` prefix and carrying the `TODO: answer pending` placeholder in place of an answer) to an existing QA document, for `Elicitation Context` or one or more of the nine ISO/IEC 25010:2023 quality characteristics.

| Argument | Required | Description |
| --- | --- | --- |
| `id_or_name` | Yes |  |
| `scope` | No |  |

### Prompt: refine_feat

Guides the LLM through a pre-implementation plan-readiness review of an existing feature (testable acceptance criteria, phase ordering and dependencies, scope clarity, unresolved decisions): reading the plan via get_feat with raw=True, asking the user which findings to apply via the question tool, applying the approved fixes with the generic update tool (type="feat", line-range replace preferred so unchanged regions stay byte-identical), and re-checking with the generic validate tool (type="feat", full=True) -- host file tools only as a fallback for hosts without those specmgr tools.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |

### Prompt: repair

Guides the LLM through repairing a whole-body specmgr document that currently fails to parse: discover it via get_<d>(id)'s non-raising parse-failure result (error/path/id -- the error text byte-identical to list_<d>()'s failed row for the same file; every whole-body domain, DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c -- time-qualified for feat only, DEC 3982712a-a46b-4b2b-809f-9c6925a49b44: list_feat's own row may transiently differ until its background warmup or an on-demand get_feat read has fully parsed that file) when an id is given, or list_<d>()'s '<failed to parse>' failed row without one; read the raw file with the host's own file-read tool, fix only what the error addresses while preserving the frontmatter id/created/status/version byte-for-byte (except an error that names the field version (field 'version'), branched on its signature: 'written with a newer schema version' -- stop and ask the user with the question tool whether a newer SpecMgr wrote it (newer SpecMgr: upgrade SpecMgr, touch nothing; a hand edit: set only the version: line to the value the error names; unsure: change nothing); 'not a version in the schema history' -- follow specmgr://schema-history/<type>: set the version: line to the expected value the error names, or add it when it is missing, for a missing or empty frontmatter a '---' delimited frontmatter block holding version: '<expected>', validate, and convert the body only if that fails; a 'version' only in pydantic's input_value echo does not count; version is the schema version of the document type) (a repair is not an edit); a body error about an unknown section may come from a newer SpecMgr: ask before removing a section, and never delete a reference section only to make validate pass; loop validate(type, content, full=True) until green, write the repaired text back to the same path with the host's own file-write tool (never via the generic update (or edit) tool, which is structurally unable to repair a document that fails to parse), then confirm the repair against the file as it now exists on disk with one more real get_<d>(id)/list_<d>() call (success: the parsed document, not an error-carrying result). Degrades to diagnose-only on a host without file read/write tools. For svg, a missing or invalid specmgr block is repaired with adopt_svg(path, id=...) on the stored file, never by writing a block by hand, except a version-only defect (an error that names the field version, field 'version', a missing key included): its version: line is set or added by hand after the same signature branch, which keeps status and classification (adopt_svg refuses a block written with a newer schema version); more than one block, id="specmgr" on another element (both rejected by adopt_svg) and a defect in the body go through the host-native raw-file repair with the validate(type="svg", full=True) loop.

| Argument | Required | Description |
| --- | --- | --- |
| `type` | Yes |  |
| `id` | No |  |

### Prompt: review_feat

Guides the LLM through a portable post-implementation review of a finished feature: read the plan in full, resolve the code diff (the merge-base against dev), apply the feat-reviewer checklist (the nine ISO/IEC 25010:2023 product-quality characteristics plus the feature-plan convention layer and an optional local layer), and report Errors/Gaps/Discrepancies/Improvements/Positives as TSK-compatible checklist items, each with a file:line citation -- report-only, never edits, writes, or commits -- including the conditional, ready-to-paste Proposed Fix Phase block (next unused phase number, tasks derived from Errors/Gaps/Discrepancies only, [NEEDS DECISION] flagging) when any Errors/Gaps/Discrepancies remain.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |

### Prompt: translate_artifact

Guides the LLM through producing (or updating) a target-language variant of a whole-body specmgr document (req/uc/tsk/qa/prb/gol/rsk/dec/sop/vcr/sysrs/txt/set/svg; feat is always English and out of scope): read the specmgr://i18n resource first, read the source via get_<d>(id, raw=True, language=...) (a ParseFailureResult stops the flow), decide create (create_<d>(content, language, id)) versus update (the generic update/edit with language), translate only free-form prose and fixed-text heading text via the language's heading table -- never the closed-vocabulary/schema-constant tokens (RSK Strategy/Probability/Impact, VCR Coverage/AC method words, REQ Level/Priority, Option/Step/Extension tokens, cross-reference tags, timestamps, ...) nor PRB's problem_statement -- retry the write a bounded number of times on a non-raising ValidateResult (the validate tool cannot dry-run a translation), verify with get_<d>(id, language=...), and report. A language without a heading table stops the flow. Never commits, never writes English, never changes the frontmatter id/status.

| Argument | Required | Description |
| --- | --- | --- |
| `type` | Yes |  |
| `id` | Yes |  |
| `language` | Yes |  |
| `source_language` | No |  |

### Prompt: update_dec

Guides the LLM through revising an existing decision by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_dec_schema` tool (the generated JSON Schema); the `get_dec_template`/`get_dec_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_feat

Guides the LLM through revising an existing feature by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_feat_schema` tool (the generated JSON Schema); the `get_feat_template`/`get_feat_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_gol

Guides the LLM through revising an existing goal by id: reading current state, showing which sections are present vs. empty, eliciting revisions, applying the change with the right tool, and validating. The structure reference is the `get_gol_schema` tool (the generated JSON Schema); the `get_gol_template`/`get_gol_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |

### Prompt: update_prb

Guides the LLM through revising an existing problem statement by id: reading current state (if needed, repairing an old-shape document missing the mandatory lead sentence or a wrong or missing frontmatter `version` (asking the user first when the error says `written with a newer schema version`) with the host's own file-read/file-write tools), showing which of the 7 5W2H questions are answered, eliciting revisions, re-synthesizing Summary/Gap, applying the change with the right tool, and validating. The structure reference is the `get_prb_schema` tool (the generated JSON Schema); the `get_prb_template`/`get_prb_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_qa

Guides the LLM through revising an existing QA document by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_qa_schema` tool (the generated JSON Schema); the `get_qa_template`/`get_qa_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_req

Guides the LLM through revising an existing requirement by id: reading current state (if needed, repairing a legacy `## Level` value or a wrong or missing frontmatter `version` (asking the user first when the error says `written with a newer schema version`) with the host's own file-read/file-write tools), applying the requested change with the right tool, and validating. The structure reference is the `get_req_schema` tool (the generated JSON Schema); the `get_req_template`/`get_req_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_risk

Guides the LLM through revising an existing risk by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_rsk_schema` tool (the generated JSON Schema); the `get_rsk_template`/`get_rsk_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_set

Guides the LLM through revising an existing set document by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_set_schema` tool (the generated JSON Schema); the `get_set_template`/`get_set_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_sop

Guides the LLM through revising an existing SOP by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_sop_schema` tool (the generated JSON Schema); the `get_sop_template`/`get_sop_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_svg

Guides the LLM through revising an existing svg document by id: reading current state, importing a regenerated image again or applying the requested change with the right tool, and validating. The structure reference is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_sysrs

Guides the LLM through revising an existing SYSRS by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_sysrs_schema` tool (the generated JSON Schema); the `get_sysrs_template`/`get_sysrs_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_task

Guides the LLM through revising an existing task list by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_tsk_schema` tool (the generated JSON Schema); the `get_tsk_template`/`get_tsk_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_txt

Guides the LLM through revising an existing free-form text document by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_txt_schema` tool (the generated JSON Schema); the `get_txt_template`/`get_txt_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_uc

Guides the LLM through revising an existing use case by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_uc_schema` tool (the generated JSON Schema); the `get_uc_template`/`get_uc_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |

### Prompt: update_vcr

Guides the LLM through revising an existing verification case record by id: reading current state, applying the requested change with the right tool, and validating. The structure reference is the `get_vcr_schema` tool (the generated JSON Schema); the `get_vcr_template`/`get_vcr_example` tools return the authoring template and a complete sample.

| Argument | Required | Description |
| --- | --- | --- |
| `id` | Yes |  |
| `instructions` | No |  |
