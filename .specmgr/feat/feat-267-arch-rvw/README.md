---
classification: null
created: '2026-11-18T13:21:29.973+01:00'
id: feat-267-arch-rvw
status: planning
type: feat
updated: '2026-12-10T10:00:00.000+01:00'
version: 1.0.0
---

# Feature: Consolidate the architecture model (R+W viewpoints and perspectives, metamodel) and its C4/Structurizr mapping

## Plan

### Overview

GitHub issue #267. The architecture review checklist (TXT 23ded6d8-b184-4ef5-9fd9-9e484a1da7f9) uses the seven core viewpoints of Rozanski and Woods (R+W), 12 perspectives and a Structurizr mapping. Definitions are spread over the checklist, QA 25bd5b93-a228-4d6c-8b70-d143dfd39444 and ChatGPT sessions, and they drift from the book. This feature consolidates the architecture model so that it can be mapped to a C4 model in Structurizr. Phase 1 is design only and stops for validation.

### Requirements

- REQ-001: The viewpoint concern lists quote the R+W book verbatim. Every deviation is labelled "catalogue extension".
- REQ-002: Every extra topic of the earlier viewpoint definitions has a placement in a viewpoint, a perspective or a matrix cell.
- REQ-003: The perspective set is the 9 ISO/IEC 25010:2023 characteristics plus Regulation, Location and Resources (RS; the R+W Development Resource perspective, re-scoped to the full lifecycle). R+W perspective guidance is mapped to these 12 codes.
- REQ-004: The metamodel is given as PlantUML class diagrams that pass the specmgr validation.
- REQ-005: Each viewpoint and each perspective has a concrete Structurizr mapping with a coverage statement. Unverified facts are marked "to be confirmed".
- REQ-006: Principles, patterns and tactics have a defined home. Adopted principles and patterns are DECs.

### Acceptance Criteria

- [x] ACC-001: A new TXT "Architecture Model" exists and passes validation.
- [x] ACC-002: The checklist TXT refers to the new TXT for concern lists and states that the applicability derivation is our interpretation.
- [x] ACC-003: Both metamodel diagrams exist in the feature folder and pass validate_plantuml.
- [ ] ACC-004: Open items of QA 25bd5b93 are closed or narrowed, and missing sources are named.
- [x] ACC-005: The ChatGPT transcripts and the old review file are in the feature folder.

### Scope

#### Included

- New TXT "Architecture Model" with metamodel, viewpoints, perspectives, principles, patterns and tactics, and the Structurizr mapping.
- Corrections to the checklist TXT.
- Two PlantUML metamodel diagrams.
- QA update and housekeeping.

#### Explicitly Out Of Scope

- Re-running the Structurizr probe (after validation of the design).
- The c4-\* agents and skills (issue #250).
- A viewpoint resource.
- Creating principle DECs.
- The ARC artifact (issue #228).

### Dependencies

#### Depends On

- The R+W book, ISO/IEC/IEEE 42010, 29148 and Martin, Clean Architecture, as markdown in the sibling docs repository.

#### Blocks

- Issue #228 and issue #250, which build on the metamodel and the mapping.

### Design Notes

- A viewpoint is catalogue knowledge (resource and skill), not a specmgr artifact. Instances (workspaces, views) are the future ARC artifact.
- Adopted principles and patterns are DECs, one per item. Discovery uses a hub document (authoritative), the tags arch.principle and arch.pattern (convention), and a scope of general or view-specific.
- The metamodel diagrams are the single source. The TXT links to them by path.

### Related Decisions

- QA 25bd5b93-a228-4d6c-8b70-d143dfd39444: Architecture Review Checklist: Decisions and Open Items

### Task List

#### Phase 100: Set-up and housekeeping

- [x] Task 100.100: Create issue #267 and this feature.
- [x] Task 100.110: Move the ChatGPT transcripts and the old review file into this folder.
- [x] Task 100.120: Rename the checklist TXT file.

#### Phase 110: Design

- [x] Task 110.100: Metamodel diagram A (conceptual) and B (Structurizr realisation).
- [x] Task 110.110: New TXT "Architecture Model" (30983f27-f5aa-4d42-972e-5593f0c3ba09).
- [x] Task 110.120: Correct the checklist TXT (Draft 0.9).
- [x] Task 110.130: Update QA 25bd5b93.
- [x] Task 110.150: Close the metamodel gaps of the review: MatrixRow and CrossView, decision applies pattern and tactic, Element supertype in diagram B, C4 view as a presentation of 42010 views. Test multiple review results per element in Structurizr (QA 0.0680; Architecture Model Draft 0.5).
- [x] Task 110.140: Verify the principle tags PR09 to PR12 against Clean Architecture. Add the term rules (component, boundary, service, layer) and the decoupling-mode mapping to the Architecture Model TXT (Draft 0.2, checklist Draft 0.10, QA 0.0650 and 0.0660).

#### Phase 120: Validation (not started, needs the user)

- [x] Task 120.100: Validate the design against three contrasting architectures. Four runs in `validation/`: specmgr (extra class), AERIS-10, Apache OFBiz, OpenTelemetry Demo. Synthesis in `validation/synthesis.md`. QA 0.0340 and 0.0350 answered.
- [x] Task 120.105: Decide the 15 proposed changes of `validation/synthesis.md` section 3 (user), then apply them to the checklist TXT, the Architecture Model TXT and the matrix.
- [x] Task 120.110: Re-run the Structurizr probe from a committed location. Rebuilt in `probe/` (the original in `/tmp` was lost), run with the local Structurizr 2026.10.26 container, QA 0.0500 answered.

## Progress

### Current Status

**As of 2026-12-10**: Phases 100, 110 and 120 are done. Since 2026-12-06 the owner reviews the catalogue list by list, and each decision is recorded in QA 25bd5b93 (items 0.0710 to 0.0840) and applied to the checklist TXT (now Draft 0.21) and the Architecture Model TXT (now Draft 0.14). Done: (1) the viewpoints and the row SY System, (2) the perspectives, (3) the applicability matrix, now 37 P, 33 S and 26 X, with one planned check per secondary cell and the planned criteria per primary cell (checklist sections 5.4 and 5.5), (4) the assessment dimensions, ten in use. In progress: (5) the principle tags of checklist section 9. PR18 is deprecated. Five proposals wait for the owner: state the purpose of the tag (it links a criterion to the principle it tests, and an adopted DEC names the same entry); make PR14 the principle "Design for failure" with its five items as planned tactics; split PR13 into "Economy of mechanism" and a new PR19 "Complete mediation"; mark PR16 and PR17 "source to be named"; move section 9 into a new TXT "Architecture Catalogue" for principles, patterns and tactics. The content of the entries (statement, rationale, implications) is deferred by the owner. Not yet reviewed: (6) the criterion IDs and the record format (checklist sections 6.1 and 6.2), (7) the rating scale and the maturity levels (section 7), (8) the DEC tags `arch.principle` and `arch.pattern`, where the scope tag has no name yet, (9) the Structurizr mapping (Architecture Model sections 8.1 and 8.2), (10) the Structurizr property keys (sections 8.3 and 8.4). ACC-004 stays open. All documents are drafts; a review and approval of each document as a whole has not happened. The branch merged `dev` on 2026-12-10 (version 0.39.0), and all its documents parse with that version. The design discussion of the ARC artifact (issue 228) is recorded in QA 7d86dc6b-de6b-4e49-81bb-c90ca1723abc; ask the owner before changing that document. Earlier state, as of 2026-11-22: the open QA items 0.0200 and 0.0210 (42030, ATAM missing), 0.0230 (candidate practice areas) and 0.0660 (sources to convert), and the decoupling-mode mapping of Architecture Model section 8.5, which is our interpretation.

### Blockers

- Missing sources: ISO/IEC/IEEE 42030, ATAM report, ISO/IEC 25010:2023 original text. Cited by the principle and pattern tags, with no markdown copy: Saltzer and Schroeder, Release It!, Enterprise Integration Patterns, GoF, POSA (PDF files exist, QA 0.0660). Bass, Clements and Kazman, Software Architecture in Practice (the tactic source, QA 0.0750), no copy at all.
- To be checked against the R+W book, whose markdown copy is not on the machine `sys0`: the values of Table 4-1 for the cells changed on 2026-12-09 (checklist section 5.3, rows marked "to be checked"), and the line references for the rows added to Architecture Model section 4.3.
- To be checked against ISO/IEC/IEEE 29148: whether the nine independent assessment dimensions follow its characteristics of a requirement (checklist section 2).
- Not written yet: the criterion records for the planned checks and criteria of checklist sections 5.4 and 5.5. The perspectives FS, IC, FL and LO have no criterion at all. The entries of the principle, pattern and tactic library have a name only.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-10 09:00:00.000Z - Status rewritten, dev merged

The section Current Status and the Blockers now hold the state of the list-by-list review, the open proposals for the principle tags and the open checks. Merged `dev` (version 0.39.0); all documents of the branch parse with it.

#### 2026-12-09 11:00:00.000Z - PR18 deprecated

User decision, QA 25bd5b93 0.0840: the slot PR18 is deprecated. An organisation adds its own principles to its copy of the catalogue. Checklist Draft 0.21, Architecture Model Draft 0.14.

#### 2026-12-09 10:30:00.000Z - Assessment dimensions

User decision, recorded in QA 25bd5b93 0.0830. AD11, AD14 and AD15 are deprecated (the perspectives RG and RS carry them); ten dimensions stay. AD12 is narrowed, and twelve criteria are re-tagged. The tag has a stated purpose. Checklist Draft 0.20 (sections 6.3 and 6.4), Architecture Model Draft 0.13.

#### 2026-12-09 09:30:00.000Z - Primary cells of the matrix

User decisions, viewpoint by viewpoint, recorded in QA 25bd5b93 0.0810 and 0.0820. All primary cells were checked. S to P: VP04 x SA, VP05 x SE, VP07 x SE. P to S: VP05 x FL, VP07 x PE. Counts: 37 P, 33 S, 26 X. The checklist (Draft 0.19) has the planned criteria of all 37 primary cells in the new section 5.5. Lock-in moves from Replaceability to Adaptability (Architecture Model Draft 0.12). Open: the R+W Table 4-1 values of the changed cells, to be checked against the book.

#### 2026-12-09 08:30:00.000Z - Secondary cells of the matrix

User decisions, cell by cell, recorded in QA 25bd5b93 0.0790 and 0.0800. All 42 secondary cells were checked against the column and cell rule. 33 stay S, each with one planned check (checklist Draft 0.18, new section 5.4); nine change to X, and VP06 x RG changes from X to S (third parties that host or operate the deployment nodes). Counts: 36 P, 34 S, 26 X. Three planned checks for primary cells (VP04 x RE, VP05 x RS, VP07 x FL Installability). Two new catalogue extensions: VP05 x IC and VP05 x LO (Architecture Model Draft 0.11, section 7). Next: the pass over the primary cells, with four S cells as candidates for P.

#### 2026-12-06 09:30:00.000Z - Perspectives

User decisions, recorded in QA 25bd5b93 0.0740 to 0.0780. The perspectives are defined in the Architecture Model only (Draft 0.10); the checklist cites them (Draft 0.17). Tactics get IDs `TA-<code>-<NNN>`, patterns `PA01` and following (Architecture Model section 6.5). The nine ISO characteristics stay as perspectives, with a new column and cell rule (checklist section 5.2) and planned checks for FS. The name "perspective" stays, with a naming rule against the Structurizr perspective. Section 4.3 is now "Placement of topics", with privacy, energy use and sustainability, and cost.

#### 2026-12-06 08:15:52.000Z - Row System, home cell criteria

User decisions from the ARC design discussion (QA 7d86dc6b-de6b-4e49-81bb-c90ca1723abc), recorded in QA 25bd5b93 0.0710 to 0.0730. The matrix row XV CrossView is renamed to SY System, with its nine criteria (checklist Draft 0.16, Architecture Model Draft 0.9, metamodel diagram A re-rendered with `plantuml/plantuml` 1.2026.8, probe ID pattern). New criteria SY-SE-090 to -130 and SY-RS-090 to -130 for the two home cells without criteria (step 1 of QA 0.0330). SY x RE from S to X; its one check becomes SY-SA-150. Counts: 36 P, 42 S, 18 X. Validation records and history entries keep the old name.

#### 2026-11-22 22:30:00.000Z - Open QA items

User decisions: AD08 and AD10 deprecated, no criticality weight and no numeric mapping, criterion expansion order (home cells, then validation gaps), review storage and agent items deferred to issues 228 and 250. Research with TOGAF 9.1 (now in the docs repository): no Business/Capability viewpoint (TOGAF has view guidelines, not viewpoints), a precondition on requester, objectives and sign-off from the compliance review process, COBIT objectives per practice area. Checklist Draft 0.15, Architecture Model Draft 0.8.

#### 2026-11-22 21:30:00.000Z - Structurizr probe re-run

The probe of QA 0.0500 lived in `/tmp` and was lost. Rebuilt in `probe/` (workspace, four negative cases, overlay, MADR decisions and a DEC-shaped file, `query.py`, README) and run with `structurizr/structurizr:2026.10.26-noble` offline: validate OK, inspect 0 errors, all QA 0.0500 results confirmed. New: view properties work (viewpoint record), `workspace extends` overlay works, `!adrs` must sit in the software system, a positional instance count becomes a tag, and the specmgr structure check has a false positive on Structurizr PlantUML exports. Architecture Model Draft 0.7.

#### 2026-11-22 20:30:00.000Z - Tenancy, extensions, COBIT, diagrams

User decisions: tenant isolation and extension interfaces get a precondition flag each and criteria in existing cells (QA 0.0700); the maturity scale is ISACA COBIT 2019, ISO/IEC 33020 is dropped (QA 0.0220). Checklist Draft 0.14. Metamodel diagram A shows the ReviewScope with system class, subject, operating profile and the two flags; diagram B the proposed keys and the telemetry tag. Both validated and rendered with the local PlantUML server (`SPECMGR_PLANTUML_URL`, `checked_by=url valid=true`); the PNGs are regenerated.

#### 2026-11-22 19:30:00.000Z - Validation changes applied

The user accepted all 15 proposed changes of `validation/synthesis.md`. Checklist Draft 0.13: four matrix cells from S to P (36 P, 43 S, 17 X), preconditions system class, subject and operating profile with default tailoring (3.1), Safety gate, rating and evidence rules, VP06-RE-160, home-cell criteria XV-SA-090 to -140 and XV-RG-090 to -110, decision check over the decision store. Architecture Model Draft 0.6: section 8 updates and three proposed property keys. QA 0.0550, 0.0640 and 0.0690 answered. The rendered metamodel PNGs are committed.

#### 2026-11-22 18:30:00.000Z - Validation runs 2 to 4 and synthesis

Runs 2 to 4 done by three subagents in parallel, each with a Structurizr model (validate OK) and a record: AERIS-10 (A-01 to A-12, the safety run), Apache OFBiz (O-01 to O-14), OpenTelemetry Demo (C-01 to C-13). `validation/synthesis.md` folds the 49 findings into 16 cross-run results and 15 proposed changes. Strongest results: target criteria end Unassessable after a complete search (4 of 4 runs), the scope needs a system class, subject and operating profile (4 of 4), main controls land in S cells (3 of 4), in-process concurrency has no C4 construct (4 of 4). V-01 (MA duplicate) and the move of VP03 x FL (V-08) are contradicted. QA 0.0340 and 0.0350 answered.

#### 2026-11-22 16:30:00.000Z - Validation run 1: specmgr

C4 model of specmgr in `validation/specmgr/workspace.dsl` (Structurizr validate OK; inspect: no documentation and no decisions, expected, V-05). The validation record `validation/specmgr/validation-record.md` checks the C4 coverage of Architecture Model section 8.1, walks the 12 perspectives against the matrix, and applies five criteria of VP06 x RE. Ten findings V-01 to V-10. None is applied to the matrix or the texts before the other runs. specmgr is a fourth class (local tool), so it does not replace one of the three classes of QA 0.0340.

#### 2026-11-22 15:30:00.000Z - Metamodel gaps closed, Structurizr perspective test

Structurizr test (QA 0.0680): a perspective name is unique on an element, and a repeated property key is overwritten silently. Review results are now one perspective per criterion, named by the criterion ID. Diagram A: MatrixRow with Viewpoint and CrossView, CrossView spans the description, decision applies pattern and tactic. Diagram B: Element supertype, link to the 42010 View of diagram A. Both diagrams pass the structure-only check and render without errors with the `plantuml/plantuml` Docker image (run by the user, 2026-11-22). ACC-003 is checked.

#### 2026-11-22 14:27:37.000Z - Review corrections

Mechanical corrections after a review. REQ-003 uses the new name Resources (RS). ACC-001, ACC-002 and ACC-005 are checked. Checklist Draft 0.12: skill directory `.opencode/skill/`, ADR removed as an input type, RS wording aligned. Architecture Model Draft 0.4: RS wording aligned. QA 25bd5b93: 0.0540 marked as superseded in part by 0.0670, 0.0320 updated (`specmgr://iso29148` exists).

#### 2026-11-20 11:43:54.000Z - Perspective DR renamed to RS

DevelopmentResource (DR) is renamed to Resources (RS) and re-scoped to the full lifecycle (QA 0.0670, checklist Draft 0.11, Architecture Model Draft 0.3).

#### 2026-11-18 15:00:00.000Z - Clean Architecture added as a source

The book is now available as markdown. It was needed: the checklist listed it as "to be confirmed" for PR09 to PR12, and the Architecture Model did not use it. Checked PR09 to PR12 against the chapters. Corrected "ports and adapters" as an R+W example (it is not in R+W). Added the term rules for component, boundary, service and layer, the dependency-direction limit of C4 (section 3.4) and the decoupling-mode mapping (section 8.5, our interpretation). PR12 joins PR09 to PR11 in Development. The book is no source for viewpoints, perspectives or tactics. No viewpoint, perspective, matrix cell or criterion ID changed.

#### 2026-11-18 10:00:00.000Z - Created

Feature created from the consolidation plan. Issue #267 opened.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-06 08:15:52.000Z - Row code SY, not VP00

The row for the system as a whole is SY System. VP00 was rejected: VPnn stands for an R+W viewpoint, and the row has no model kind, so VP00 would be read as an eighth viewpoint. A cell without criteria or checks has no justification (QA 25bd5b93 0.0720, 0.0730).

#### 2026-11-18 15:00:00.000Z - Component means the C4 sense

Martin (ch. 12) uses "component" for a unit of deployment, and C4 (and Brown, ch. 34) for a grouping of functionality inside a container. The catalogue uses the C4 sense. Martin's sense is written "deployable unit". A criterion that uses PR10 or PR11 says which sense it means.

#### 2026-11-18 10:00:00.000Z - Viewpoint is not an artifact

A viewpoint is generic catalogue knowledge, so it becomes a resource plus skill. The models and views become the ARC artifact.

### Related PRs / Commits

- Issue #267. Downstream: #228, #250.
