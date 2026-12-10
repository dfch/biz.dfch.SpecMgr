---
classification: null
created: '2026-11-05T06:53:20.701+01:00'
id: 23ded6d8-b184-4ef5-9fd9-9e484a1da7f9
status: draft
type: txt
updated: '2026-12-09T12:00:00.000+01:00'
version: 1.0.0
---

# Architecture Review Checklist: Viewpoints x Perspectives

Reusable catalogue of review criteria for assessing a system architecture. It combines three lenses: architecture viewpoints (what is examined, in the sense of ISO/IEC/IEEE 42010, using the seven core viewpoints of Rozanski and Woods), perspectives (which property or constraint is judged: the nine ISO/IEC 25010:2023 product quality characteristics plus three perspectives from Rozanski and Woods), and assessment dimensions (what kind of architectural merit is judged; ten of the IDs AD01 to AD15 are in use). Criteria are authored against the ISO/IEC/IEEE 29148 characteristics of a good requirement.

This document is the template and catalogue. The criteria are general and indexed by viewpoint. A completed review is a separate document that copies the criteria it uses and records rating, evidence and findings for the views of one specific system. Status of this draft: structure, applicability matrix, one worked example (Reliability x Deployment) and a design proposal for a model generation agent (section 11). The remaining cells are to be expanded later.

## 1. Purpose, Scope and Use

- Purpose: give reviewers a consistent, evidence-based way to assess an architecture description and the architecture it describes.
- Scope: architectures of software-intensive systems. Reviews of code, of single requirements and of project management are out of scope.
- Use: tailor the matrix (section 5) to the review scope, answer the criteria (section 6), rate them (section 7), and record findings and evidence (section 8).
- Generality: a viewpoint is generic and reusable. A view is the viewpoint applied to one system. Criteria stay general. Answers, evidence, targets and findings are specific to the system and belong in the review.
- Reviewers: a reviewer can be a person or an LLM agent. An LLM's reading or judgement of an artefact is never evidence by itself (section 8.2). It finds and interprets evidence. An agent that cannot obtain the evidence records it as missing.
- Authoring state: every statement about an external standard in this draft is marked "to be confirmed" in section 2, unless section 2 states that it was checked against the source text.

## 2. Sources and Provenance

| Source | Used for | Status |
|--------|----------|--------|
| ISO/IEC/IEEE 42010:2011 | Viewpoint concept: concerns, stakeholders, model kinds, correspondences, rationale. Perspectives through shared models | Checked against the text (2026-11-18): the concepts viewpoint (clause 5.4), view (5.5), model (5.6), correspondence (5.7) and rationale (5.8), the term model kind (definitions), and clause 5.6 NOTE 1 on perspectives, which cites R+W. Annex B.3 cites the 1st edition of R+W (six viewpoints, no Context viewpoint) |
| Rozanski and Woods, Software Systems Architecture, 2nd edition, Addison-Wesley, 2012 (R+W) | The seven core viewpoints (ch. 3 and 15 to 22), the perspective concept (ch. 4), the perspective catalogue (ch. 24 to 29) and the per-view applicability tables of each perspective | Names, order and concern lists of the viewpoints, and the names of the ten perspectives, checked against the text of the book (2026-11-18). The per-view tables of the perspectives (Tables 25-1 to 28-1, 29-1 to 29-6) are prose and hold no ratings. The only rating grid is Table 4-1. The mapping decisions and the P, S, X values of this catalogue are our own interpretation |
| ISO/IEC 25010:2023 | Nine quality characteristics and their sub-characteristics. They are the first nine perspectives | Characteristic and sub-characteristic names checked against specmgr://iso25010. The original standard is not in the docs repository |
| ISO/IEC/IEEE 29148:2018 | Characteristics of a well-formed requirement and of a requirement set, applied to checklist criteria | The nine characteristics of an individual requirement (clause 5.2.5) and the five characteristics of a set (clause 5.2.6) checked against the text (2026-11-18). It is a requirements standard and is applied here by analogy |
| ISO/IEC/IEEE 42030 | Architecture evaluation framework, possible alignment | Missing. The standard is not in the docs repository. It is only cited in the texts of 12207 and 15288 |
| TOGAF 9.1 (The Open Group) | Business Architecture view and its artifacts (ch. 8, 35), architecture compliance reviews and compliance levels (ch. 48), the ACMM maturity model (ch. 51) | Checked against the markdown copy in the sibling docs repository (2026-11-22). Used for the Business/Capability note in section 4, the precondition on requester and sign-off in section 3, and the note in section 7.3 |
| ISACA COBIT 2019 (COBIT 2019 Framework: Introduction and Methodology, section 6.4) | Process capability levels 0 to 5 for practice criteria, focus area maturity levels 0 to 5 for the capability profile, and the achievement rating Fully, Largely, Partially, Not (section 7.2) | Checked against the markdown copy in the sibling docs repository (2026-11-22), Figures 6.2 and 6.3. COBIT states that its scheme largely aligns to and extends CMMI Development V2.0. The CMMI model text itself is not in the docs repository. ISO/IEC 33020 is no longer used |
| Assessment dimensions AD01 to AD12 | Tag on each criterion, plus an architecture-level pass | Draft list collected from several interviews. No single reference. Do not cite as ISO. The nine dimensions that are independent of the perspectives resemble the characteristics of a requirement in ISO/IEC/IEEE 29148 (necessary, appropriate, complete, consistent, feasible, verifiable, correct, comprehensible); to be checked against the text of the standard |
| Assessment dimensions AD13 to AD15 | Necessity, economic viability, organisational fit | Added in this catalogue to close gaps in AD01 to AD12. AD14 and AD15 are deprecated since 2026-12-09: the Resources perspective (RS) carries them |
| Viewpoint list VP01 to VP07 | The seven core viewpoints of R+W, in the order of the book | Names and order checked against R+W. The concern lists are the book's and are in the Architecture Model TXT, section 4.1. 42010 defines no viewpoint catalogue. The earlier list VP01 to VP13 (Draft 0.7 and before) was compiled from several practice sources and is mapped in section 4.1 |
| Perspective list FS to RS | The nine ISO/IEC 25010:2023 characteristics plus Regulation, Location and Resources from R+W | The three added perspectives are the ones that ISO/IEC 25010 cannot express. Other R+W perspectives are mapped in section 5 |
| Martin, Clean Architecture, Pearson, 2018 (Martin) | The principle tags PR09 to PR12: the Dependency Rule (ch. 22), the component principles and their metrics (ch. 14), policy and level (ch. 19 and 20), boundaries and details (ch. 17, 18 and 30 to 32). Also treated there: PR01 (ch. 7), PR02 (ch. 14 and 16), PR03 (ch. 8), PR05 (ch. 15 and 16) | Checked against the markdown copy in the sibling docs repository (2026-11-18). The chapter numbers are those of the book. The line references are in the Architecture Model TXT, sections 3.3, 3.4 and 6.1. Martin states the principles as his own approach. They are not part of an ISO standard. His metrics are indicators and not thresholds. The tags PR09 to PR12 are a library and not adopted principles (section 9) |
| POSA, Enterprise Integration Patterns, Release It! | Architecture-level patterns and stability patterns | Pattern source, to be confirmed |
| Gamma et al., Design Patterns (GoF) | Class-level patterns, used only where they shape a seam | Pattern source, limited use |
| Saltzer and Schroeder | Protection design principles | Principle source, to be confirmed |
| IEC 61508, ISO 26262-8, ISO 12100 | Hazard types and tool qualification in the Safety gate (section 5.2) | Missing, to be confirmed |

Note on the 42010 usage: 42010 expects viewpoints to be derived from stakeholder concerns. The viewpoint set in section 4 is therefore a starter set that each review must confirm or adjust. R+W say the same: not all viewpoints apply to every system, and a review can add others.

Note on perspectives: 42010 has no perspective concept. It handles cross-cutting concerns with models shared across views (42010 clause 5.6 NOTE 1, which cites R+W; R+W, ch. 4). This catalogue uses the R+W concept: a viewpoint guides the creation of a view, a perspective guides the design so that the system shows a quality property, and applying a perspective usually changes the views and creates no new ones.

## 3. Review Preconditions

A review cannot start meaningfully without these inputs. If one is missing, record it as a finding against AD01 Completeness and AD07 Verifiability.

- Scope and architecture baseline: name, version and date of what is reviewed. For a product with variants, the baseline also names the variant in scope (hardware or build configuration). A review of a product line names the variants in scope and models one deployment environment for each. If the system ships more than one deployment descriptor (for example Docker Compose and Helm), the scope names the one that is reviewed, or each one is a separate deployment environment.
- System class: local tool, enterprise application, distributed platform, cyber-physical system, or another class with a stated name. The class sets the default tailoring of section 3.1.
- Subject: product or installation. For a product, VP06 and VP07 assess the reference deployment and the deployment capabilities, and target criteria ask for the targets the product supports, not the targets of one operation.
- Intended operating profile: production, production-lite, demonstration or prototype. It does not change a rating. It is the context for the final evaluation (section 7.1).
- Multi-tenant: yes or no. Yes means that one installation serves several tenants whose data, users or capacity must stay separate. If yes, the tenancy criteria of section 10 apply (VP02-SE-090, VP03-SE-090, VP06-PE-090, VP06-RE-170).
- Extension interface: yes or no. Yes means that third-party code (plugins, extensions) runs inside the system's processes. If yes, the extension criteria of section 10 apply (VP02-SE-100, VP02-CO-090, VP05-MA-090).
- Review type: concept, pre-implementation, pre-release, or periodic health check. It decides which cells apply.
- Stakeholders and their concerns, as far as known.
- Constraints and assumptions: technical, organisational, financial, regulatory.
- Quality targets in measurable form, for example quality-attribute scenarios or a utility tree. Without a target, a perspective cannot be rated, so every home cell starts with a criterion that asks for the target (for Regulation and Resources: the obligation or constraint).
- Safety relevance declared: yes or no, each with a one-line justification (see section 5).
- Practice evidence for the capability profile (section 7.3), as far as available.
- Review team, reviewers' independence and review date.
- Requester and objectives of the review, and who accepts the result (sign-off). Following the architecture compliance review process of TOGAF 9.1 (ch. 48).

### 3.1 Default tailoring by system class

The defaults below come from the Phase 120 validation (issue 267). A review can change a default with a one-line justification in the review record. The defaults never remove the target criterion of a home cell.

| System class | Default tailoring |
|--------------|-------------------|
| Local tool | VP06 x RE and VP07 x RE: only the target, state recovery and external dependency criteria (VP06-RE-090, -130, -140). VP06-RE-110 is Inapplicable when the scope has exactly one failure domain by design. LO: inapplicable once, unless the scope includes remote services. Where the runtime calls are the source calls, VP05 holds the MA criteria and VP02 x MA cross-checks only (section 4) |
| Enterprise application | VP03 x MA in full (shared data model). RG applies (personal and financial data). VP06 and VP07 follow the subject: for a product, the reference deployment |
| Distributed platform | Every RE cell applies. VP06 x FL in full (scalability by instances). VP04 x RE in full (delivery guarantees, compensation). Every shipped deployment descriptor is a separate deployment environment |
| Cyber-physical system | Safety gate decided explicitly, usually "safety relevant". The deployment view is mandatory. VP04 x SA is assessed in full. IC includes operator signals on the hardware. LO includes field sites |

## 4. Viewpoints

The viewpoints VP01 to VP07 are the seven core viewpoints of Rozanski and Woods (R+W), in the order of the book. The names are the R+W names. The earlier list of Draft 0.7 and before had thirteen viewpoints (VP01 to VP13). Section 4.1 maps the old IDs to the new ones. The IDs were renumbered once, in Draft 0.8, while the catalogue contained only one worked example.

SY System is not a viewpoint. It is a row of the matrix for criteria on the system as a whole that no single view can hold, such as the security target and the threat model, the hazard analysis, the applicable regulations and the resource constraints. It is the home of the deep criteria of Security and Safety, which R+W treat as perspectives and not as viewpoints.

The concerns of each viewpoint are the concerns of the book. They are quoted in TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09 (Architecture Model), section 4.1, and are not repeated here. The earlier paraphrases in this section differed from the book in six of the seven viewpoints. The topics that they added are placed in section 4.3 of that document. The stakeholder and model kind columns below are working lists of this catalogue. They are not quotations of the book.

| ID | Viewpoint | Typical stakeholders | Typical model kinds |
|----|-----------|----------------------|---------------------|
| VP01 | Context | All stakeholders, especially acquirers, users and developers | Context model (context diagram, actor and interface list), interaction scenarios |
| VP02 | Functional | All stakeholders, architects, developers | Functional structure model (component and layer diagram, interface catalogue, sequence diagrams, contracts), capability map, use case model |
| VP03 | Information | Data architects, developers, compliance | Data model, data flow, ownership matrix |
| VP04 | Concurrency | Developers, testers, some administrators | Process model, state model, sequence models |
| VP05 | Development | Developers, testers, release engineers, production engineers | Module structure model, common design model, codeline model, build and pipeline description |
| VP06 | Deployment | System administrators, infrastructure engineers, operations | Runtime platform model, network model, technology dependency model, deployment diagram, environment overview |
| VP07 | Operational | System administrators, production engineers, support, service owners | Installation model, migration model, configuration management model, administration model, support model, runbooks, monitoring design |
| SY | System | Security officers, safety engineers, compliance, sponsors, architects | Security target, threat model, hazard analysis, safety concept, regulation register, resource and constraint overview |

Interfaces: both VP01 Context and VP02 Functional list interfaces among the book concerns. A criterion has one primary viewpoint. The catalogue rule is: a criterion about the external entity side (identity, responsibilities and nature of the interface to an entity outside the system boundary) belongs to VP01. A criterion about the connectors and the handling of interfaces between elements inside the system belongs to VP02. Both viewpoints keep "Interfaces" as a named concern group, so that interface criteria stay easy to find. How the deployment behaves when an external system is unavailable is assessed under VP06 x RE (see VP06-RE-140). The handling of input from outside the system boundary (authentication, authorisation, validation of input, protection against injection and forgery) is VP02 x SE, a primary cell. An extension interface for third-party code that runs inside the process is VP02, with SE as the deciding perspective.

Boundaries between the remaining viewpoints:

- Functional and Development: Functional describes runtime elements. Development describes source modules. VP02 x MA assesses the coupling of runtime elements: calls, events, dispatch by name, shared data. VP05 x MA assesses source dependencies. Where the runtime calls are the source calls (one process, direct function calls), VP05 holds the MA criteria and VP02 x MA only cross-checks. Where runtime coupling is not visible in the source (dispatch by name, events, shared data), both cells hold criteria. The dependency rule and the other source-level dependency principles (PR09 to PR12) are assessed in Development. This is our interpretation. Martin states the principles for source code and for deployable units, and gives no viewpoint. The assignment of PR12 follows the same reasoning, because Martin treats the separation of policy from detail as a direction of source dependencies (ch. 19 and 22). A C4 model alone is no evidence for PR09 and PR10 (Architecture Model TXT, section 3.4).
- Deployment and Operational: Deployment describes the environment. Operational describes how the system is run in it.
- Concurrency and performance: Concurrency holds the process and thread structure. Load behaviour is assessed under the Performance Efficiency perspective.

Each criterion carries exactly one primary viewpoint to avoid double counting.

Other viewpoints and topics are placed as follows:

- Evolution, Regulation, Privacy and Organisational concerns are perspectives (section 5), not viewpoints.
- Migration is part of VP07 Operational.
- Scenarios are a technique of R+W (ch. 10), used here to state quality targets. They are not a viewpoint.
- Business/Capability is not in the R+W set. VP01 Context holds the scope and responsibilities. A review can add a Business/Capability viewpoint if the concerns exist. TOGAF 9.1 gives a Business Architecture view guideline, not a full viewpoint (ch. 35). Its Phase B artifacts (ch. 8: catalogs, matrices and diagrams such as Functional Decomposition, Business Footprint and Business Service/Information) can serve as the model kinds of such an added viewpoint.

### 4.1 Mapping from the earlier viewpoint list

| Old ID | Old viewpoint | New |
|--------|---------------|-----|
| VP01 | Context | VP01 Context |
| VP02 | Functional | VP02 Functional |
| VP03 | Logical | VP02 Functional (runtime structure and layering), VP05 Development (source-level dependency rule) |
| VP04 | Information/Data | VP03 Information |
| VP05 | Application/Software | VP05 Development |
| VP06 | Integration/Interface | VP01 Context (external interfaces), VP02 Functional (internal interfaces and connectors), VP06 Deployment (behaviour when external systems fail) |
| VP07 | Technology/Infrastructure | VP06 Deployment |
| VP08 | Deployment | VP06 Deployment |
| VP09 | Security | Perspective SE. The deep criteria are in SY x SE |
| VP10 | Operational | VP07 Operational |
| VP11 | Development/Construction | VP05 Development. Team ownership and skills are in perspective RS |
| VP12 | Runtime/Process | VP04 Concurrency. Load behaviour is in perspective PE |
| VP13 | Safety | Perspective SA. The deep criteria are in SY x SA |

## 5. Applicability Matrix (Viewpoint x Perspective)

Status: provisional. The matrix is frozen after it has been validated against three contrasting architectures (see the linked QA).

The matrix separates three things. Perspectives describe which quality properties and constraints are assessed. Viewpoints describe where those properties become architecturally visible. Primary and secondary cells describe the assessment responsibility and depth.

Coordination principle: a perspective can be relevant across several viewpoints, but its assessment is coordinated to avoid duplicated criteria, inconsistent conclusions and gaps in coverage. Primary cells establish assessment responsibility. Secondary cells provide complementary evidence and cross-checks.

### 5.1 Perspectives

The twelve perspectives are defined in TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09 (Architecture Model), section 5: codes, basis, R+W counterparts, the concerns of the three added perspectives and the naming rules. This checklist does not repeat the definitions. Legend of the matrix columns, in code order: FS Functional Suitability, PE Performance Efficiency, CO Compatibility, IC Interaction Capability, RE Reliability, SE Security, MA Maintainability, FL Flexibility, SA Safety, RG Regulation, LO Location, RS Resources.

### 5.2 Matrix

Cell values:

- P: primary assessment responsibility. The cell holds the full set of criteria for the concerns of that viewpoint. It does not mean the whole perspective is assessed again in every primary cell.
- S: secondary assessment responsibility. The cell holds selected cross-check criteria that validate or complement the primary cells.
- X: no default criteria assigned. This is not a statement that the perspective is inapplicable to the system. A reviewer can activate the cell through tailoring.

| Viewpoint | FS | PE | CO | IC | RE | SE | MA | FL | SA | RG | LO | RS |
|-----------|----|----|----|----|----|----|----|----|----|----|----|----|
| VP01 Context | P | S | P | S | S | P | X | S | S | X | S | X |
| VP02 Functional | P | S | P | P | S | P | P | P | P | X | X | X |
| VP03 Information | S | S | P | S | P | P | P | S | S | P | S | X |
| VP04 Concurrency | S | P | X | X | P | X | S | S | P | X | S | X |
| VP05 Development | X | S | S | S | S | P | P | S | S | X | S | P |
| VP06 Deployment | X | P | P | X | P | P | S | P | P | S | P | X |
| VP07 Operational | X | S | S | S | P | P | P | P | S | S | S | P |
| SY System | X | X | X | X | X | P | X | X | P | P | X | P |

Counts: 37 primary cells, 33 secondary cells and 26 cells without default criteria, 96 cells in total (eight rows and twelve columns). Rule: every viewpoint and every perspective has at least one primary cell that is justified by its checks. A perspective column without such a cell is removed (column and cell rule, below).

Home cells are the primary cells of the row SY System: SY x SE (Security), SY x SA (Safety), SY x RG (Regulation) and SY x RS (Resources). Home cells hold the deep criteria for that topic. Other viewpoints hold short cross-checks, for example Security x Context. SY x RE has no default criteria: the only check found for it, the trade-off between reliability and the safe state, belongs to the Safety home cell (SY-SA-150), and the other candidates repeat VP06 x RE.

How the matrix was derived. The starting point was the matrix of Draft 0.7 (nine columns, thirteen rows), merged by the mapping of section 4.1. A mechanical merge, where the highest value wins, would have made VP02 Functional primary in seven of the nine ISO columns. It was not used. Each cell was decided again under the rule "one primary location for each concern". The derivation is our interpretation. The R+W per-view tables (R+W Tables 25-1, 26-1, 27-1, 28-1 and 29-1 to 29-6) hold prose and no ratings. Where R+W give such a table for a perspective, it was used as the guide: P where the viewpoint is the place where the concern is specified, S where it is a cross-check, X where R+W state little or no impact. FS, CO and SA have no R+W table. Their cells follow the earlier matrix. The cell by cell reasons are in the linked QA. After the validation against four systems (Phase 120, issue 267), four cells changed from S to P: VP02 x SE (the main input-handling controls landed in an S cell in three of four systems), VP03 x MA (the shared data model is the strongest coupling of an enterprise application), and VP02 x SA and VP06 x SA (the safety design of a cyber-physical system). VP03 x FL stays S: scalability by data volume or by instances depends on the system class (section 3.1). On 2026-12-09 every secondary and every primary cell was checked against the column and cell rule (sections 5.4 and 5.5). Three cells changed from S to P, because their checks are a full set of main controls: VP04 x SA, VP05 x SE and VP07 x SE. Two cells changed from P to S, because one check was left: VP05 x FL and VP07 x PE.

Column and cell rule: a column or a cell is justified only by checks that no other column or cell holds. A cell without such checks is X (for example SY x RE, Draft 0.16). A perspective column that still has no checks after its expansion (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0330, step 3) is removed, even if the nine ISO/IEC 25010 characteristics are then incomplete. Traceability to requirements does not depend on the columns, because every criterion carries its ISO sub-characteristic.

Columns without criteria today: FS, IC, FL and LO. They are expanded in step 3. Planned checks for FS, to be written as criteria then:

- VP01 x FS, scope: which functions belong to the system and which to external systems, and does that agree with the requirements?
- VP02 x FS, allocation: show for each functional requirement or use case the element that realises it (AD06 Traceability).
- VP02 x FS, necessity: which elements realise no requirement (AD13 Necessity)?

Rules for tailoring:

- Removing a primary cell needs a written one-line justification in the review record.
- Removing a secondary cell needs no justification, unless the review methodology requires that cross-check.
- Activating a X cell needs no justification. Record the reason if it adds assessment scope.
- Interaction Capability applies wherever the assessed product has user-facing, operator-facing, administrative or maintenance interfaces. If no relevant human interaction exists within the review scope, mark the perspective inapplicable once, with one scope-level justification.
- Location applies where elements or interacting systems are physically far from each other. If all of them are in one place, mark the perspective inapplicable once, with one scope-level justification. Check the disaster recovery site and the external systems first. Legal differences between countries are RG. LO keeps the physical and network differences.
- Regulation applies to any system that can be subject to law, regulation or organisational policy. If none applies within the review scope, mark the perspective inapplicable once, with one scope-level justification.
- Resources applies to every software project, because R+W state that all of them are constrained by time and cost. It covers build and operating constraints. Its depth depends on the review type, for example a periodic health check puts more weight on operating capacity than on build constraints.
- Safety gate: the Safety perspective is opt-in. The review scope must state "safety relevant" or "not safety relevant", each with a one-line justification.
  - If safety relevant: the SA column is included, with its home cell SY x SA. Primary and secondary cells are assessed as the matrix shows. Removing an individual primary cell needs a justification.
  - If not safety relevant: the SA column is excluded. The justification is recorded at review-scope level.
  - Safety relevance is not decided only by direct control of physical equipment. Software that influences decisions or actions with possible safety consequences can be safety relevant.
  - A system that emits or controls energy that can harm people is safety relevant: radio frequency, electrical, thermal or mechanical energy.
  - The justification names the protected party: people, equipment or the environment. Protection of equipment alone does not satisfy the SA column.
  - A development tool can be safety relevant through its output, when that output is used in a safety-relevant system (tool qualification, for example IEC 61508-3 and ISO 26262-8, to be confirmed).
  - If SA is included, a conflict between RE and SA (keep running against stop safely) is recorded as a trade-off point (section 8.1). SA wins, unless a recorded decision says otherwise.
  - A later change of the decision needs a new documented decision.
- The word inapplicable in this section describes a cell or perspective for a review scope. The applicability value Inapplicable (section 7.1) applies to a single criterion.
- The cell markings were validated against four systems (Phase 120, issue 267), and every secondary cell was checked against the column and cell rule (Draft 0.18, section 5.4). A marking changes when the rule requires it, for example when the criteria of a cell are written.

### 5.3 Comparison with R+W Table 4-1

The P, S and X values are our interpretation. R+W give no rating for every cell. Their per-view tables of the perspectives (Tables 25-1 to 28-1 and 29-1 to 29-6) hold prose, one paragraph for each view. The only rating grid in the book is Table 4-1 (High, Medium, Low, "typical" applicability). It covers four perspectives. The book offers it as an example for your own grid and not as a norm. The table below compares it with our matrix. A difference is not an error. It needs a reason or a change.

| Perspective | Viewpoint | R+W Table 4-1 | Our cell | Remark |
|-------------|-----------|---------------|----------|--------|
| SE | VP01 Context | Medium | P | Judgement call. P because of the one primary location rule (external connections), not because of the impact |
| SE | VP03 Information | Medium | P | Sensitive data. Same reason |
| SE | VP06 Deployment | High | P | Same |
| PE | VP05 Development | Low | S | Taken from the R+W text on performance guidelines for developers |
| PE | VP07 Operational | Low | S | S since 2026-12-09: the book concern Performance monitoring is one check, a cross-check of VP04 x PE and VP06 x PE |
| SE | VP04 Concurrency, VP05 Development, VP07 Operational | To be checked | X, P and P | Changed on 2026-12-09. The values of Table 4-1 for these cells are to be checked: the copy of the book was not available |
| MA and FL (Evolution) | VP05 Development | To be checked | P and S | FL is S since 2026-12-09. Same note |
| RE | VP01, VP02, VP05 | Low | S | Cross-checks from the R+W text (external availability, offline operation, start and stop for failover) |
| RE | VP03 Information | Low | P | Backup, recovery and consistency. Judgement call |
| MA and FL (Evolution) | VP03 Information | High | P and S | Decided after the validation (Phase 120): MA became P (shared data model). FL stays S, because scalability depends on the system class |
| FL (Evolution, Scalability) | VP06 Deployment | Low | P | Scalability and installability sit in FL. The book groups scalability with Performance |
| MA and FL (Evolution) | VP07 Operational | Low | P and P | Installation, upgrade and migration are Operational concerns in the book |
| MA | VP01 Context | Medium | X | Stays X (decided on 2026-12-09). A change of an external interface is judged under CO and FL of the same view; no check was found that only MA holds |

All other cells of the four perspectives agreed with the ordering of the book (High corresponds to P or S, Low to S or X) before the changes of 2026-12-09; the rows marked "to be checked" are open. The check is part of the validation of QA 25bd5b93, items 0.0340, 0.0350 and 0.0550.

### 5.4 Checks of the secondary cells

Every secondary cell was checked against the column and cell rule (section 5.2) on 2026-12-09. A cell stays S only with a check that no other cell holds. The checks below are planned checks. They become criteria when the cell is expanded (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0330).

| Cell | Planned check | Line to the nearest other cell |
|------|---------------|--------------------------------|
| VP01 x PE | Which load, volume and response time is agreed for each external interface, in both directions? | Input for the P cells VP04, VP06 and VP07 x PE |
| VP01 x IC | Show every user group at the system boundary, including operators and non-human users | VP02 x IC judges the interaction design |
| VP01 x RE | Which availability does each external system offer, and which does the system assume? | VP06-RE-140 asks how the system behaves when a dependency fails |
| VP01 x FL | Which external systems or interfaces are expected to change or to be replaced, and how is the system shielded from that? | SY-RS-120 asks for the commercial dependence |
| VP01 x SA | Which external systems and persons take part in a hazard or in a safety function, and what happens when one sends wrong data? | SY-SA-090 and SY-SA-120 hold the hazards and the allocation |
| VP01 x LO | Where are the external systems and the users, and which link characteristics apply between them and the system? | VP06 x LO holds the sites of the system itself |
| VP02 x PE | Which elements are on the critical path of each performance scenario, and which share of the time budget does each get? | VP04 x PE holds the concurrency design |
| VP02 x RE | Which functions continue in a degraded mode when an element fails? | VP06-RE-120 asks for failover or the safe state of nodes |
| VP03 x FS | Show for each information requirement the entity that holds it | VP02 x FS allocates functions |
| VP03 x PE | Which data volumes and growth are expected, and how do the access paths handle them at the expected volume? | VP03 x FL asks what happens beyond the expected volume |
| VP03 x IC | How are timeliness, accuracy and consistency of the information that users see ensured? | R+W Usability, information quality. VP03 x RE holds the consistency of the stored data |
| VP03 x FL | How does the data model scale beyond the expected volume? | VP03 x PE, VP03 x MA (change of the schema) |
| VP03 x SA | Which data is safety relevant (limits, calibration, configuration), and how is its integrity protected? | SY-SA-120 allocates safety functions to elements |
| VP03 x LO | Where is data stored and replicated, and which delay and consistency apply between sites? | Data residency by law is RG |
| VP04 x FS | Which functions must give the same result under concurrent execution (order, duplicates), and how is that ensured? | VP04 x RE holds the behaviour under faults |
| VP04 x MA | How are concurrency defects found: analysis, tests, tools? | VP05 x MA holds testability in general |
| VP04 x FL | Which shared state or locks limit scaling out? | VP04 x PE (contention), VP06 x FL (scaling by instances) |
| VP04 x LO | How do delay, clock differences and link loss between sites affect coordination? | VP01 x LO, VP03 x LO |
| VP05 x PE | Which performance rules and performance tests bind the developers? | VP07 x PE holds performance monitoring |
| VP05 x CO | How is compatibility of libraries, versions and interface standards kept in the build? | VP05 x MA (dependencies), VP06 x CO (runtime technology) |
| VP05 x IC | How long does a new developer need to build, run and test the system locally, and which tools and documents support that? | Catalogue extension: the developer as user of the tool chain. VP05 x MA judges the structure of the code. Where developers are the users of the product (SDK, API, platform), VP02 x IC applies |
| VP05 x FL | How are variants and target platforms handled in the codeline and the build? | S since 2026-12-09. VP02 x FL holds the design of variation points, VP05-MA-090 the independent release |
| VP05 x RE | Which common rules for error handling, timeouts and retries apply to all modules? | VP06 x RE holds the stability criteria |
| VP05 x SA | Which development standard and tool qualification apply to safety-relevant software? | SY-SA-140 verifies the safety functions |
| VP05 x LO | Where are the codeline, the build and the test environments, and which delay or access limits apply for each development site? | Catalogue extension: Location applied to the development environment. The fit of modules to teams at several sites is VP05 x RS |
| VP06 x MA | Can an environment be rebuilt and changed from its description? | VP07 x MA and VP07 x FL ask how installation and upgrade are carried out |
| VP06 x RG | Which third parties host or operate each deployment node (hosting provider, platform services, their sub-processors), in which jurisdiction, and which obligations cover each of them: processing agreement, certification, audit right? | Activated from X on 2026-12-09. SY-RG-100 starts from the obligation, SY-RS-120 asks for the commercial dependence. Suppliers of software and libraries are VP05 x SE and SY-RS-120 |
| VP07 x PE | Which performance measures are monitored against which targets, and how is the trend used for capacity planning? | S since 2026-12-09. A cross-check of VP04 x PE and VP06 x PE |
| VP07 x CO | How does the system fit the operations tooling of the organisation, and how do the old and the new system run in parallel during migration? | VP07 x MA and VP07 x FL hold migration itself |
| VP07 x IC | How usable are the operator and administration interfaces? | VP02 x IC holds the user interfaces |
| VP07 x SA | Which procedures cover maintenance, the bypass of a safety function and periodic proof tests? | SY-SA-140 asks how often a safety function is verified |
| VP07 x RG | Which operational obligations apply: retention, reporting duties, records? | SY-RG-100 allocates obligations to elements, not to procedures |
| VP07 x LO | How are operation and support organised across time zones and remote sites? | None |

Cells changed from S to X, because another cell holds the check:

| Cell | Held by |
|------|---------|
| VP01 x RG, VP02 x RG | SY-RG-100 and SY-RG-110 |
| VP01 x RS | SY-RS-120 |
| VP02 x RS | SY-RS-100 and SY-RS-130 |
| VP03 x RS, VP06 x RS | SY-RS-110 |
| VP04 x RS | No check found |
| VP04 x CO | VP06 x CO (co-existence on a platform) |
| VP04 x SE | VP02-SE-090 and VP03-SE-090 (isolation of sessions and tenants). The exhaustion of a shared resource by one caller goes to VP04 x RE |

The planned criteria of the primary cells are in section 5.5.

### 5.5 Planned criteria of the primary cells

Every primary cell was checked on 2026-12-09: a primary cell holds the full criteria for the concerns of its viewpoint under one perspective, and each concern has one primary home. The entries below are planned criteria. They are written as criterion records when the cell is expanded (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0330). Criteria that exist are named by their ID.

| Cell | Planned criteria | Line to the nearest other cell |
|------|------------------|--------------------------------|
| VP01 x FS | Scope: which functions belong to the system and which to external systems. Responsibilities between the system and each external entity. Impact of the system on its environment | VP02 x FS allocates functions to elements |
| VP01 x CO | Catalogue of the external interfaces (partner, direction, protocol, data, owner). Contract: who may change an interface, versioning. Meaning of the exchanged data | VP02 x CO holds connectors and the internal handling (Architecture Model TXT, section 4.3) |
| VP01 x SE | Trust in each external entity. Authentication, authorisation and protection of each external connection. Exposure of the interfaces. Classes of data that cross the boundary | SY x SE holds the model of the whole system. VP01 is rated once per connection |
| VP02 x FS | Allocation of each functional requirement or use case to an element. Elements that realise no requirement. Stated and non-overlapping responsibilities | VP01 x FS holds the scope |
| VP02 x CO | Each connector: style, protocol, data. Versioning of internal and extension interfaces (VP02-CO-090). Internal handling of external interfaces | VP01 x CO, VP06 x CO |
| VP02 x IC | Which elements offer a user interface, to which user group. Consistency across interfaces. Protection against user error and user assistance. Accessibility | The only primary cell of IC. Limited to what the architecture decides |
| VP02 x SE | Where access is decided and enforced. Input handling at each entry. Tenant resolution (VP02-SE-090), privilege of extension code (VP02-SE-100). Audit logging | SY-SE-110 says which element has a control. VP02 judges the design of the control |
| VP02 x MA | Coupling and cohesion of the runtime elements. Dependency cycles. Size and responsibilities of an element | VP05 x MA. Rated once where the runtime structure is the source structure |
| VP02 x FL | Expected changes and the extension or variation point that absorbs each. Elements that can be replaced, and elements that bind the system to one product. Change by configuration | VP02 x MA judges change by developers |
| VP02 x SA | The inner design of each safety function: sensing, decision, action. Diagnostics. Behaviour on its own failure | SY x SA holds the safety case: hazards, targets, allocation, verification |
| VP03 x CO | Shared data and its master system. Mapping of identifiers between systems. Exchange formats and their versions | VP01 x CO asks per interface |
| VP03 x RE | Consistency that each class of data needs, and how it is reached. Recovery point of each class | VP06-RE-130 (recovery on the platform), VP07 x RE (procedure and tests) |
| VP03 x SE | Classification of the information. Access rules per class. Protection of stored data. Separation of tenant data (VP03-SE-090) | SY-SE-090 names the assets |
| VP03 x MA | Ownership: which element writes each entity. Schema change and what it affects. Coupling through shared stored data | VP03 x RE holds consistency |
| VP03 x RG | Personal and regulated data. Retention period and deletion per class. Place of storage required by law | SY-RG-100 (allocation), VP07 x RG (procedure) |
| VP04 x PE | Task structure and the mapping of elements to tasks. Contention: shared resources, locks, pools, queue limits. Cost of communication between processes | VP06 x PE holds sizing |
| VP04 x RE | Task failure. Order of startup and shutdown. Synchronization, deadlock and starvation. Delivery guarantees, duplicates, compensation. Exhaustion of a shared resource by one caller | VP06 x RE is about nodes. ISO sub-characteristic Faultlessness |
| VP04 x SA | Reaction time of each safety function. Priority and scheduling of safety tasks. Watchdog. Separation of safety tasks from mission tasks at run time | P since 2026-12-09. SY-SA-130 holds independence at system level |
| VP05 x SE | Secure coding rules. Scanning of dependencies and the list of components. Secrets in code and pipeline. Integrity of the build pipeline. Security tests in the build | P since 2026-12-09. SY-SE-130 verifies the controls of the system |
| VP05 x MA | Module structure and dependency rules. Test strategy and testability. Common design rules and common processing. Instrumentation. VP05-MA-090 | VP02 x MA |
| VP05 x RS | Fit of modules to teams, including teams at several sites. Capacity and cost of the build and test environments. Make or buy per module | SY-RS-100 holds the constraints and the fit of the whole system |
| VP06 x PE | Sizing of hardware or hosting against the load. Network capacity. Limits and headroom. VP06-PE-090 | VP04 x PE |
| VP06 x CO | Compatibility of platform, third-party software and system by version. Co-existence with other software on the platform. Requirements of third-party software | VP05 x CO holds the build |
| VP06 x RE | VP06-RE-090 to VP06-RE-170 | VP04 x RE |
| VP06 x SE | Network zones, trust boundaries and crossings. Hardening of nodes and platform. Keys and secrets on the platform. Exposure of management interfaces | VP07 x SE (operation over time), VP01 x SE (external connections) |
| VP06 x FL | Scaling by instances: which elements, to which limit, automatic or by hand. Moving to another platform or hosting, and what binds the system to this one | VP07 x FL holds installation |
| VP06 x SA | Placement and physical separation of the elements of each safety function. State of the platform after loss of power or network. Physical and environmental limits | VP06-RE-120. Safety wins in a conflict (section 5.2) |
| VP06 x LO | Site or region of each node. Links between sites: delay, capacity, failure. Distance and independence of the disaster recovery site | The only primary cell of LO |
| VP07 x RE | Monitoring and alerting for failures. Backup and restore with restore tests. Incident handling and recovery analysis. Operational control | VP03 x RE, VP06-RE-130 |
| VP07 x SE | Privileged access of operators. Patch and vulnerability management. Rotation of keys and secrets. Security monitoring and incident response. Protection of backups | P since 2026-12-09. VP06 x SE (platform design), SY-SE-130 |
| VP07 x MA | Configuration management. Diagnosis in operation. Support model and escalation | VP05 x MA produces the instrumentation |
| VP07 x FL | Installation and upgrade: steps, manual steps, duration, rollback (ISO sub-characteristic Installability; depends on the check of VP06 x MA). Functional and data migration. Operation in third-party environments | VP06 x FL |
| VP07 x RS | Operating staff, skills and support hours. Who operates the system and under which agreement. Operating effort against what is funded | SY-RS-110 holds the total cost |
| SY x SE | SY-SE-090 to SY-SE-130 | VP01, VP02, VP03, VP05, VP06 and VP07 x SE |
| SY x SA | SY-SA-090 to SY-SA-150 | VP02, VP04 and VP06 x SA |
| SY x RG | SY-RG-090 to SY-RG-110 | VP03 x RG |
| SY x RS | SY-RS-090 to SY-RS-130 | VP05 x RS, VP07 x RS |

## 6. Criterion Record

### 6.1 Record format

Each criterion is one record with these fields, each on one physical line.

- ID: viewpoint ID (VP01 to VP07, or SY for the row System), perspective code and a three-digit number, for example VP06-RE-090. Numbers start at 090 and run in steps of 10 within each viewpoint and perspective pair. Numbers are permanent. They are never renumbered or reused. A retired criterion is marked deprecated. The viewpoint IDs themselves were renumbered once, in Draft 0.8 (section 4.1), and the row ID XV CrossView was renamed once to SY System, in Draft 0.16, with its criteria (SY-SA-090 became SY-SA-090, and so on). From then on they are permanent as well.
- Viewpoint and perspective: with the ISO/IEC 25010:2023 sub-characteristic where one applies. For RG, LO and RS the R+W concern takes its place.
- Type: design or practice. A design criterion asks about a property of the architecture or its description. A practice criterion asks how the organisation works, for example how often a failover is tested.
- Primary assessment dimension: one AD tag that is in use (section 6.3).
- Principle tags: zero or more PR tags from section 9.
- Question: phrased as "How", "Where" or "Show", not as a yes or no question.
- Expected evidence: the artefact types that answer the question.
- Applicability: Applicable or Inapplicable (section 7.1). Filled in during the review, not in the catalogue.
- Evidence: Sufficient, Insufficient or Missing (section 7.1). The minimum evidence level that makes evidence sufficient is not a field of the criterion. It comes from the policy table in section 8.2. Filled in during the review.
- Outcome: Satisfactory, Partially or Unsatisfactory (section 7.1). Filled in during the review.
- Rating: one word, derived from Applicability, Evidence and Outcome (section 7.1). Filled in during the review.
- Maturity: a capability level from section 7.2. Filled in during the review, for practice criteria only.
- Finding references: filled in during the review.

### 6.2 Authoring rules (ISO/IEC/IEEE 29148 characteristics applied to criteria)

A criterion enters the catalogue only if it passes all of these checks.

| Characteristic | Check for a criterion |
|----------------|-----------------------|
| Necessary | Removing it would leave a real architectural risk unexamined |
| Appropriate | Its level of detail fits the viewpoint and the review type |
| Unambiguous | Two reviewers read the question the same way. Terms such as "appropriate" or "manageable" are replaced by a stated target or a measurable proxy |
| Complete | It names its expected evidence and its pass condition |
| Singular | It asks one thing. Compound questions are split |
| Feasible | A reviewer can answer it with the available evidence and time |
| Verifiable | The answer can be checked against an artefact, a measurement or a test |
| Correct | It reflects a real stakeholder concern or constraint, not a reviewer preference |
| Conforming | It follows this record format and uses the shared tags |

Catalogue-level checks, from the 29148 characteristics of a requirement set, applied by analogy:

| Characteristic | Check for the catalogue |
|----------------|-------------------------|
| Complete | Every primary cell has criteria, and every home cell starts with a target criterion (for SA: the hazard analysis) |
| Consistent | No two criteria conflict or restate each other. Each criterion has one primary viewpoint and one primary AD |
| Feasible | The criteria selected for one review type can be worked within the available time |
| Comprehensible | IDs, tags and rating words are defined once, in this document |
| Able to be validated | Each criterion names an evidence type that exists in practice |

Additional authoring rules:

- Do not presuppose a solution. Ask "Which workload and growth targets are stated, and how does the design meet them?" instead of "Is the system horizontally scalable?".
- Place each criterion under the perspective it measures. Scalability is under Flexibility (as in ISO/IEC 25010, although R+W group it with Performance). Load behaviour is under Performance Efficiency. Single points of failure are under Reliability.
- The first criterion of every home cell asks for the measurable target of that perspective. For Regulation it asks which obligations apply. For Resources it asks which constraints are stated.
- Keep criteria general. A question that names a product or technology is system-specific and belongs in the review, or in a later technology-specific extension.

### 6.3 Assessment dimensions

A perspective says which quality of the system a criterion is about. An assessment dimension says what is judged about the answer of the architecture to it: is the answer complete, correct, verifiable, needed? The two are independent. The same cell can hold criteria of several dimensions, for example in VP06 x RE: where the availability target is stated (AD07), and which nodes have no redundant counterpart (AD12).

Purpose of the tag. Each criterion carries one primary AD tag. The tag tells the author which kind of question the criterion asks, and a review report gives the count of findings per dimension next to the count per perspective. No rating rule uses the tag.

The list is a draft collected from interviews. AD13 to AD15 were added in this catalogue. A deprecated ID is not used for new criteria and is never reused.

| ID | Dimension | About | Question |
|----|-----------|-------|----------|
| AD01 | Completeness | Solution and description | Does the architecture address all relevant stakeholder concerns and requirements? |
| AD02 | Consistency | Description | Are architectural elements, decisions and views consistent with each other? |
| AD03 | Correctness | Solution | Does the architecture correctly address the intended requirements and constraints? |
| AD04 | Feasibility | Solution | Can it be implemented and run within technical, organisational and financial constraints? |
| AD05 | Appropriateness | Solution | Is the solution appropriate for the system's context and complexity? |
| AD06 | Traceability | Description | Can decisions be traced to requirements, concerns and constraints? |
| AD07 | Verifiability | Description | Can architectural properties and claims be objectively verified? |
| AD08 | Modularity (deprecated) | | Deprecated on 2026-11-22. The Maintainability perspective (MA, sub-characteristic Modularity) carries it |
| AD09 | Understandability | Description | Is the architecture understandable to its intended stakeholders? |
| AD10 | Extensibility (deprecated) | | Deprecated on 2026-11-22. The Flexibility perspective (FL, sub-characteristic Adaptability) carries it |
| AD11 | Compliance (deprecated) | | Deprecated on 2026-12-09. The Regulation perspective (RG) carries it, including compliance with organisational policy and with adopted principles |
| AD12 | Risk management | Solution | Is this risk identified and treated? |
| AD13 | Necessity | Solution | Is every significant element and decision needed, with a stakeholder need or constraint behind it? |
| AD14 | Economic viability (deprecated) | | Deprecated on 2026-12-09. The Resources perspective (RS) carries it, with the criterion SY-RS-110 |
| AD15 | Organisational fit (deprecated) | | Deprecated on 2026-12-09. The Resources perspective (RS) carries it, with the criteria SY-RS-100 and SY-RS-130 |

Rule for AD12. Use AD12 only when the criterion asks whether a risk is identified and treated (for example a single point of failure, a hazard, a threat, a residual risk). A criterion that asks how a design property is reached carries AD03. Until 2026-12-09, AD12 was on 14 of 35 criteria and told nothing apart.

How the dimensions differ from each other:

- AD13 asks per element and decision whether it is needed. AD05 asks whether the solution as a whole is right-sized. AD06 is the mechanism: an element that traces to nothing is a candidate for removal.
- AD04 covers what AD14 and AD15 asked: whether the architecture can be built and run with the money, the people and the skills that exist. The capability profile (section 7.3) supplies evidence.

Resolved overlaps with the perspectives (QA 0.0250 and 0.0830):

- AD01, AD03 and AD05 share names with the Functional Suitability sub-characteristics. Read them here as properties of the architecture, not of the product functions.
- A dimension that names a topic and not a kind of merit repeats a perspective. Five were deprecated for that: AD08 Modularity (MA), AD10 Extensibility (FL), AD11 Compliance (RG), AD14 Economic viability and AD15 Organisational fit (RS). A criterion names the perspective instead.

### 6.4 Architecture-level pass

Run this short pass once per review, over the architecture description as a whole. A tag on a criterion cannot test these dimensions: they are about the quality of the description, which is not a perspective and has no column in the matrix. Cost and organisational fit for the whole system are the criteria SY-RS-100, SY-RS-110 and SY-RS-130.

| Dimension | Check |
|-----------|-------|
| AD01 Completeness | Are stakeholders, concerns and viewpoints identified, and is every concern covered by at least one view? |
| AD02 Consistency | Are correspondences between views recorded, and do names and elements agree across views? |
| AD06 Traceability | Does each significant decision link to a requirement, concern or constraint, and is the rationale recorded? |
| AD07 Verifiability | Does each quality claim name how it will be checked? |
| AD09 Understandability | Can a stakeholder from each audience find and read the views meant for them? |
| AD13 Necessity | Which elements and decisions have no stakeholder need or constraint behind them, and why do they remain? |

## 7. Rating Scale

### 7.1 Ratings

Each criterion is recorded with three fields. Every value is a single word. The rating is derived from the three fields. It is not recorded separately.

| Field | Value | Meaning |
|-------|-------|---------|
| Applicability | Applicable | The criterion applies to this scope |
| Applicability | Inapplicable | The criterion does not apply to this scope. A one-line justification is mandatory |
| Evidence | Sufficient | Evidence at or above the minimum level of the policy table in section 8.2 exists, and it is current against the review baseline |
| Evidence | Insufficient | An artefact exists, but it is below the minimum level, too old, or not about this baseline |
| Evidence | Missing | No artefact exists. A claim that is only asserted counts as missing |
| Outcome | Satisfactory | The evidence shows that the criterion is met |
| Outcome | Partially | The evidence shows that the criterion is met in part, or met with a gap that is not critical |
| Outcome | Unsatisfactory | The evidence shows that the criterion is not met, or a critical gap exists |

Outcome is recorded only when Applicability is Applicable and Evidence is Sufficient. In all other cases it stays empty.

The rating is one of five words:

| Applicability | Evidence | Outcome | Rating |
|---------------|----------|---------|--------|
| Inapplicable | not recorded | empty | Inapplicable |
| Applicable | Insufficient or Missing | empty | Unassessable |
| Applicable | Sufficient | Satisfactory | Satisfactory |
| Applicable | Sufficient | Partially | Partially |
| Applicable | Sufficient | Unsatisfactory | Unsatisfactory |

Rules:

- Apply the fields in this order: Applicability first, then Evidence, then Outcome.
- A criterion that asks where something is stated (a target, an obligation, a constraint) is answered by a search of the baseline. A complete search that finds nothing is Evidence Sufficient and Outcome Unsatisfactory, not Evidence Missing. The record names the places searched. Evidence Missing remains for a search that could not be completed.
- A criterion that uses the result of another criterion names it. Its Outcome is judged on the part that does not depend on the missing input, and its finding refers to the finding of the other criterion.
- Record evidence before the rating (section 8.2).
- A finding is mandatory for the ratings Partially, Unsatisfactory and Unassessable. An Unassessable finding is recorded against AD01 or AD07 and states whether the evidence is insufficient or missing. The severity of a finding does not define the rating.
- Do not average ratings. Ratings are ordinal. Report the count per rating.
- This catalogue does not define knock-out criteria. Which criteria are critical depends on the organisation and the architecture. The final evaluation of a review decides this for its specific environment.
- The catalogue defines no criticality weight and no numeric mapping of the rating words (QA 0.0290, 0.0300). A report gives the count per rating word. What is critical is decided in the final evaluation of the review.

### 7.2 Maturity of practices

The rating says whether a practice meets the criterion today. Maturity says how repeatably the organisation performs it. They are different axes, and both are recorded for practice criteria. Design criteria carry no maturity level.

The scale is the CMMI-based scheme of ISACA COBIT 2019 (COBIT 2019 Framework: Introduction and Methodology, section 6.4). A practice criterion records a process capability level. COBIT gives these levels no names, so they are written as numbers. The meaning is paraphrased from COBIT Figure 6.2.

| Capability level | Meaning |
|------------------|---------|
| 0 | No basic capability. The approach is incomplete and may or may not meet the intent of the practice |
| 1 | The practice more or less achieves its purpose with an incomplete set of activities, initial or intuitive, not very organised |
| 2 | The practice achieves its purpose with a basic but complete set of activities, which can be called performed |
| 3 | The practice achieves its purpose in a more organised way, with organisational assets. It is well defined |
| 4 | As 3, and its performance is measured, quantitatively |
| 5 | As 4, and continuous improvement is pursued |

How far a level is reached is rated with the COBIT achievement scale: Fully (more than 85 percent), Largely (50 to 85 percent), Partially (15 to 50 percent), Not (less than 15 percent). It is a judgement and is recorded with the level, for example "2, Largely". A level counts as reached when it is Fully or Largely achieved.

### 7.3 Capability profile

Each review records one capability profile. It is required. It rates the organisation's practice areas with the focus area maturity levels of COBIT 2019 (COBIT 2019 Framework: Introduction and Methodology, section 6.4, Figure 6.3). A practice area is a focus area in the COBIT sense. It reaches a maturity level when all its practice criteria reach that capability level (section 7.2). Each level is recorded with the evidence behind it.

| Maturity level | Name | Meaning (paraphrased from COBIT) |
|----------------|------|----------------------------------|
| 0 | Incomplete | Work may or may not be done towards the purpose of the practice area |
| 1 | Initial | Work is done, but the full goal and intent are not yet achieved |
| 2 | Managed | Planning and performance measurement take place, not yet in a standardised way |
| 3 | Defined | Organisation-wide standards guide the work |
| 4 | Quantitative | The organisation is data driven, with quantitative performance improvement |
| 5 | Optimizing | The organisation is focused on continuous improvement |
 Do not average the levels. Report the profile as a list. The profile is the main evidence for the organisational fit (SY-RS-100, and the Resources perspective in general).

A practice area is a COBIT focus area: a set of governance and management objectives (COBIT 2019 Framework: Introduction and Methodology, section 6.4.3). The objectives column makes the profile traceable to COBIT. The list of practice areas is still a proposal; candidate additions are in QA 0.0230. TOGAF 9.1 (ch. 51) names the ACMM as a related architecture maturity model. Its nine elements can cross-check the list, but its level names differ from COBIT and it averages the levels, so it is not used for rating.

| Practice area | Related viewpoint | COBIT 2019 objectives | Level (0 to 5) | Evidence |
|---------------|-------------------|-----------------------|----------------|----------|
| Architecture governance | SY | APO03 Managed Enterprise Architecture, EDM01 Ensured Governance Framework Setting and Maintenance | | |
| Decision management and decision records | SY | No direct counterpart. Nearest: EDM01.01 (decision-making model), BAI08 Managed Knowledge | | |
| Traceability from requirements to architecture | SY | BAI02 Managed Requirements Definition, BAI03.09 (changes to requirements) | | |
| Architecture evaluation and conformance checking | VP05 | APO03.05 (architecture services and compliance), MEA04 Managed Assurance | | |
| Security engineering practice | SY (SE) | APO13 Managed Security, DSS05 Managed Security Services | | |
| Operations and incident learning | VP07 | DSS02 Managed Service Requests and Incidents, DSS03 Managed Problems | | |
| Change, release and deployment | VP07 | BAI06 Managed IT Changes, BAI07 Managed IT Change Acceptance and Transitioning | | |
| Skills and ownership | SY (RS) | APO07 Managed Human Resources | | |

## 8. Findings and Evidence

### 8.1 Finding record

- ID: unique within the review.
- Type: strength, weakness, risk, recommendation, sensitivity point, trade-off point, assumption, open question, or non-risk.
- Severity: critical, major, minor or info.
- Link: criterion ID, with its viewpoint, perspective and AD tag.
- Description: one or two sentences.
- Risk fields, for type risk: likelihood and impact, linked to AD12. A risk finding can be recorded as a separate risk document.
- Recommendation and owner. A recommendation that is a decision can be recorded as a separate decision document.
- Status: open, accepted, mitigated or closed.

### 8.2 Evidence record

- Evidence level, ordered from weakest to strongest. Each level is one word:
  - Documented: an authored artefact states the fact, for example a diagram, a design document or an ADR.
  - Demonstrated: a result that someone else can reproduce by running the same check or exercise again, for example a prototype, a test of the claim, a failover exercise, or a scripted query over code or configuration.
  - Measured: a result produced by the running system or by automated checks, repeatedly, for example continuous measurements, load test results, or automated conformance tests.
- Asserted only, with nothing to inspect, is not an evidence level. Record it as Evidence Missing (section 7.1).
- A review, an opinion, or the reading of an artefact by a person or an LLM is not a level. A reviewer can use reading to find and interpret evidence. The level of the evidence is the level of the artefact or result that was read.
- Producer: who produced the evidence. Author (the authors of the architecture wrote it), Human (a person ran an exercise or test), Pipeline (an automated process runs it repeatedly), or Tool (a check was run during this review).
  - Documented evidence has the producer Author.
  - Demonstrated evidence has the producer Human or Tool.
  - Measured evidence has the producer Pipeline, or the producer Tool when the check repeats.
  - An LLM agent can reach Demonstrated or Measured only through the producer Tool, with a check that is recorded so that it can be run again, for example a model parse, a dependency graph and cycle check, or a query for nodes with one instance. Such a check supports structure claims only, not quality targets. For evidence from the producer Human or Pipeline, such as a load test, a failover test or a penetration test, the agent only reads the report and checks its provenance.
- Provenance: artefact name, version and date, relative to the review baseline. For the producer Tool, also the command or query and its result. Evidence from outside the reviewed repository carries its own repository and commit or date, and is checked against the code baseline before use.
- Object of the evidence: the artefact that was tested, measured or read. Evidence about a copy, a model or a simulation of an element is at most Documented for the element itself. A simulation result keeps its level for the simulation.
- Conflicting evidence: when two artefacts at the baseline contradict each other, the executable artefact (code, configuration) is the evidence, the other one is Insufficient, and the contradiction is a mandatory finding (type weakness, link AD07). In a safety-relevant scope its severity is at least major.
- Minimum evidence policy. The minimum level that makes Evidence Sufficient depends on the review type (section 3) and on the criterion type (section 6.1). The values are provisional, to be confirmed against real reviews.

| Review type | Design criterion | Practice criterion |
|-------------|------------------|--------------------|
| Concept | Documented | Documented |
| Pre-implementation | Documented | Documented |
| Pre-release | Documented | Demonstrated |
| Periodic health check | Demonstrated | Measured |

- Typical artefacts: architecture diagrams, design documents, ADRs, configuration information, threat models, service level objectives, capacity and load test results, disaster recovery and failover test results, runbooks, dependency graphs and software bills of materials, penetration test reports, architecture conformance tests or fitness functions, measurements.
- Record evidence before the rating. The rating Unassessable depends on it.

## 9. Principle Tags

Principles are tags on criteria, not a separate axis. The original list of twelve principles is merged here, because several overlap.

Status of this table: it is a generic tag vocabulary for criteria. It is a library of well-known principles from the sources named in the table. Nobody has decided that an organisation or a system applies them. A principle that is adopted for a system or an organisation is a DEC document, one for each principle. The DEC states the principle (Decision Outcome), the rationale (Context), the implications (Consequences) and how to test it (Confirmation). It carries the tag `arch.principle`. A review finds the adopted principles in the decision store, and it judges compliance with them under the perspective RG. An organisation writes a principle of its own as an entry with its own ID into its copy of the catalogue; the former slot PR18 is deprecated. The definitions and the way to find the adopted principles are in TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09, section 6. Patterns are handled in the same way, with the tag `arch.pattern`.

| Tag | Principle | Origin and note |
|-----|-----------|-----------------|
| PR01 | Separation of concerns, single responsibility, high cohesion | Merges three overlapping items from the original list |
| PR02 | Loose coupling, minimise dependencies | Merges two overlapping items |
| PR03 | Encapsulation, information hiding | Merges two nearly identical items |
| PR04 | Explicit interfaces | Original list |
| PR05 | Design for change | Original list. Counterweight: PR15 |
| PR06 | Defence in depth | Original list |
| PR07 | Fail-safe defaults | Original list, Saltzer and Schroeder |
| PR08 | Least privilege | Original list, Saltzer and Schroeder |
| PR09 | Dependency rule: source dependencies point inward, towards policy | Martin ch. 22, "The Dependency Rule". Checked. It is stated on source-code dependencies only |
| PR10 | Acyclic dependencies between components | Martin ch. 14, Acyclic Dependencies Principle. Checked. "Component" is Martin's deployable unit (Architecture Model TXT, section 3.3) |
| PR11 | Stable dependencies and stable abstractions | Martin ch. 14, Stable Dependencies Principle and Stable Abstractions Principle. Checked. The metrics I, A and D give measurable evidence. Martin calls them imperfect, so they are indicators and not thresholds |
| PR12 | Policy separated from detail, independence of frameworks, UI and database | Martin ch. 19 and 20 (policy, level, business rules), ch. 22 and ch. 30 to 32 (database, web and frameworks are details). Checked |
| PR13 | Economy of mechanism, complete mediation | Saltzer and Schroeder |
| PR14 | Stability patterns: timeouts, circuit breaker, bulkhead, idempotency, graceful degradation | Release It! |
| PR15 | Simplicity, no speculative generality | Counterweight to PR05. Tie the tension to AD05 Appropriateness and AD13 Necessity |
| PR16 | Observability | Operational concern |
| PR17 | Single source of truth, explicit data ownership | Data concern |
| PR18 | Project-specific principles (deprecated) | Deprecated on 2026-12-09. It was a slot without content. An organisation adds its own principles as entries with their own IDs to its copy of the catalogue (QA 7d86dc6b-de6b-4e49-81bb-c90ca1723abc, 0.0240). Not used for new criteria, never reused |

Pattern sources by viewpoint, for use as reference points and not as requirements:

- Functional and Development: POSA layers, pipes and filters, microkernel. GoF Adapter, Facade, Strategy, Mediator, Observer only where they shape a seam.
- Context and Functional, for interfaces: Enterprise Integration Patterns, ports and adapters, GoF Adapter and Proxy.
- Deployment and Concurrency: cloud design patterns, Release It! stability patterns.

Anti-pattern checks, used as prompts in the relevant cells: big ball of mud, distributed monolith, shared-database integration, god component, vendor lock-in, golden hammer, pattern overuse.

## 10. Criteria: Deployment x Reliability (worked example), System x Safety, System x Regulation, System x Security, System x Resources, Multi-Tenancy, Extension Interfaces

Cell type: primary. Sub-characteristics in focus: Availability, Fault Tolerance, Recoverability. This example replaces the single-point-of-failure question that was originally filed under Performance Efficiency. Criterion numbers start at 090 and run in steps of 10.

### VP06-RE-090 Availability and recovery targets

- Type: design.
- Sub-characteristic: Availability.
- Primary AD: AD07 Verifiability.
- Principle tags: none.
- Question: Where are the availability target and the recovery targets (recovery time and recovery point) stated, and for which operating hours?
- Expected evidence: quality-attribute scenarios, service level objectives, requirements.

### VP06-RE-100 Single points of failure

- Type: design.
- Sub-characteristic: Availability.
- Primary AD: AD12 Risk management.
- Principle tags: PR14.
- Question: Show which deployment nodes and shared services have no redundant counterpart.
- Expected evidence: deployment diagram, failure mode analysis, dependency list.
- Note: this criterion can be rated without a target. The effect on the target is VP06-RE-160.

### VP06-RE-110 Failure domains

- Type: design.
- Sub-characteristic: Fault Tolerance.
- Primary AD: AD03 Correctness.
- Principle tags: PR14.
- Question: How are redundant instances placed across independent failure domains such as host, zone and region, and which failure domains are shared?
- Expected evidence: deployment diagram, infrastructure configuration, placement rules.
- Applicability: Inapplicable only when the scope has exactly one failure domain by design. Missing redundancy on a system that can run on several nodes is Unsatisfactory, not Inapplicable.

### VP06-RE-120 Failure detection and failover or safe state

- Type: design.
- Sub-characteristic: Fault Tolerance.
- Primary AD: AD07 Verifiability.
- Principle tags: PR14, PR16.
- Question: How is a failed node detected, how long does the failover or the transition to the defined safe state take, and where is that behaviour defined?
- Expected evidence: health check configuration, failover design, monitoring design.

### VP06-RE-130 Recovery of state and data

- Type: design.
- Sub-characteristic: Recoverability.
- Primary AD: AD03 Correctness.
- Principle tags: PR17.
- Question: Where is state and data kept in the deployment, how is it backed up and restored, and how does the restore time compare with the stated recovery targets?
- Expected evidence: backup and restore design, restore test results, data placement map.

### VP06-RE-140 Dependencies outside the deployment

- Type: design.
- Sub-characteristic: Fault Tolerance.
- Primary AD: AD03 Correctness.
- Principle tags: PR14, PR02.
- Question: Which external systems must be available for the system to meet its target, and how does the deployment behave when each one is unavailable?
- Expected evidence: interface catalogue, timeout and retry configuration, degradation design.

### VP06-RE-150 Failure tests

- Type: practice.
- Sub-characteristic: Fault Tolerance and Recoverability.
- Primary AD: AD07 Verifiability.
- Principle tags: none.
- Question: Which failure and recovery scenarios have been tested in a production-like environment, how often, and with what result?
- Expected evidence: failover test report, disaster recovery exercise report, chaos test results. A fault injection capability is not a test result.

### VP06-RE-160 Effect of single points of failure on the target

- Type: design.
- Sub-characteristic: Availability.
- Primary AD: AD12 Risk management.
- Principle tags: PR14.
- Depends on: VP06-RE-090 (target), VP06-RE-100 (single points of failure).
- Question: For each node and shared service found in VP06-RE-100, what happens to the stated availability target if it fails?
- Expected evidence: failure mode analysis, availability calculation, the target of VP06-RE-090.

### Example rating records

Design criterion:

- Criterion: VP06-RE-100.
- Review type: pre-release. The minimum level for a design criterion is Documented.
- Evidence: deployment diagram version 1.4 (Documented, producer Author), no failure mode analysis.
- Applicability: Applicable.
- Evidence field: Sufficient. The diagram meets the minimum level and is current against the baseline.
- Outcome: Partially. The diagram shows two application nodes and one database node without a replica.
- Rating: Partially.
- Finding F-03: weakness, major. The database node is a single point of failure for the stated availability target. Recommendation: add a replica or lower the target and record the decision.
- Finding F-04: open question. No failure mode analysis exists for the shared message broker.

Practice criterion:

- Criterion: VP06-RE-150.
- Review type: pre-release. The minimum level for a practice criterion is Demonstrated.
- Evidence: one failover test report from the last release (Demonstrated, producer Human). No recurring schedule.
- Applicability: Applicable.
- Evidence field: Sufficient. In a periodic health check the minimum level is Measured, and the same evidence would be Insufficient. The rating would then be Unassessable.
- Outcome: Partially. A test was done once. The expected frequency is not met.
- Rating: Partially.
- Maturity: capability level 1, Fully. The practice more or less achieves its purpose, informally (section 7.2).
- Finding F-05: weakness, minor. Failover tests have no schedule and no owner.

### SY-SA-090 Hazard identification

- Type: design.
- Sub-characteristic: Risk Identification.
- Primary AD: AD12 Risk management.
- Principle tags: none.
- Question: Where is the hazard analysis, which hazards does it list, and which party does each hazard affect (people, equipment, environment)?
- Expected evidence: hazard analysis, hazard log.
- Note: the first criterion of the home cell. Without it no other SA criterion can be rated.

### SY-SA-100 Safety targets and integrity

- Type: design.
- Sub-characteristic: Operational Constraint.
- Primary AD: AD07 Verifiability.
- Principle tags: none.
- Depends on: SY-SA-090.
- Question: Which safety target or integrity level is stated for each hazard, and against which standard?
- Expected evidence: safety requirements, safety integrity assessment.

### SY-SA-110 Safety functions and safe states

- Type: design.
- Sub-characteristic: Fail Safe, Hazard Warning.
- Primary AD: AD03 Correctness.
- Principle tags: PR07.
- Depends on: SY-SA-090.
- Question: Which safety function reduces each hazard, what is its defined safe state, and how is the operator warned?
- Expected evidence: list of safety functions, safety concept.

### SY-SA-120 Allocation of safety functions

- Type: design.
- Sub-characteristic: Safe Integration.
- Primary AD: AD06 Traceability.
- Principle tags: none.
- Depends on: SY-SA-110.
- Question: Show for each safety function the hardware and software elements that implement it, end to end.
- Expected evidence: allocation table, architecture model with the `safety.function` property (Architecture Model TXT, section 8.3).

### SY-SA-130 Independence from the mission function

- Type: design.
- Sub-characteristic: Safe Integration.
- Primary AD: AD03 Correctness.
- Principle tags: PR06.
- Depends on: SY-SA-120.
- Question: How is each safety function kept independent of the mission function that it protects against, and which elements do both share?
- Expected evidence: allocation table, common cause analysis.

### SY-SA-140 Verification of safety functions

- Type: practice.
- Sub-characteristic: Fail Safe.
- Primary AD: AD07 Verifiability.
- Principle tags: none.
- Depends on: SY-SA-110.
- Question: How is each safety function verified on the real element, how often, and with what result?
- Expected evidence: safety function test reports, test code that calls the real element (section 8.2, object of the evidence).

### SY-SA-150 Trade-off between reliability and the safe state

- Type: design.
- Sub-characteristic: Fail Safe.
- Primary AD: AD06 Traceability.
- Principle tags: none.
- Depends on: SY-SA-110.
- Question: Where do reliability (keep running) and safety (stop in the safe state) conflict, and where is each conflict recorded as a trade-off point with its resolution?
- Expected evidence: trade-off points, decision records, safety concept.
- Note: moved here from the former secondary cell XV x RE (Draft 0.16). Safety wins, unless a recorded decision says otherwise (section 5.2, Safety gate).

### SY-RG-090 Applicable obligations

- Type: design.
- R+W concern: Regulation.
- Primary AD: AD01 Completeness.
- Principle tags: none.
- Question: Where is the register of the laws, regulations and policies that apply, and which obligations must the subject meet itself and which must it enable for its operator?
- Expected evidence: regulation register, legal assessment, conformity statements.
- Note: the first criterion of the home cell.

### SY-RG-100 Allocation of obligations

- Type: design.
- R+W concern: Regulation.
- Primary AD: AD06 Traceability.
- Principle tags: none.
- Depends on: SY-RG-090.
- Question: Show for each obligation the requirement, the architectural element and the evidence that meets it.
- Expected evidence: compliance matrix, requirements, architecture model.

### SY-RG-110 Differences between countries

- Type: design.
- R+W concern: Regulation.
- Primary AD: AD03 Correctness.
- Principle tags: none.
- Depends on: SY-RG-090.
- Question: In which countries is the system used or sold, and how does the architecture handle the legal differences between them (for example radio licences, data residency, export control)?
- Expected evidence: regulation register per country, deployment and configuration options.

### SY-SE-090 Security target

- Type: design.
- Sub-characteristic: Confidentiality, Integrity.
- Primary AD: AD01 Completeness.
- Principle tags: none.
- Question: Where is the security target: the assets, the security objectives for each asset, the protected parties, the assumptions and what is out of scope?
- Expected evidence: security target, protection needs analysis.
- Note: the first criterion of the home cell. Without it no other SE criterion of the row can be rated.

### SY-SE-100 Threat model

- Type: design.
- Sub-characteristic: Resistance.
- Primary AD: AD12 Risk management.
- Principle tags: PR06.
- Depends on: SY-SE-090.
- Question: Show the threat model of the whole system: trust boundaries, entry points, threat actors, threats and their rating.
- Expected evidence: threat model, risk register, architecture model with the `trust.boundary` property (Architecture Model TXT, section 8.3).

### SY-SE-110 Allocation of security controls

- Type: design.
- Sub-characteristic: Resistance.
- Primary AD: AD06 Traceability.
- Principle tags: PR06, PR08.
- Depends on: SY-SE-100.
- Question: Show for each threat the control that counters it, the element that implements the control and the evidence that it works.
- Expected evidence: control allocation table, requirements, architecture model.

### SY-SE-120 Acceptance of residual security risks

- Type: design.
- Sub-characteristic: Resistance.
- Primary AD: AD12 Risk management.
- Principle tags: none.
- Depends on: SY-SE-100.
- Question: Who accepted the residual security risks, on what basis, and where is the acceptance recorded?
- Expected evidence: risk register with residual assessment, decision records.

### SY-SE-130 Verification of security controls

- Type: practice.
- Sub-characteristic: Resistance.
- Primary AD: AD07 Verifiability.
- Principle tags: none.
- Depends on: SY-SE-110.
- Question: How and how often are the security controls verified (review, static analysis, penetration test), and with what result?
- Expected evidence: security test reports, review records, analysis reports.

### SY-RS-090 Constraint register

- Type: design.
- R+W concern: Resources.
- Primary AD: AD04 Feasibility.
- Principle tags: none.
- Question: Where are the binding constraints of time, budget, staff, skills and external dependencies, and who owns each of them?
- Expected evidence: constraint register, project plan, budget.
- Note: the first criterion of the home cell.

### SY-RS-100 Fit to the build constraints

- Type: design.
- R+W concern: Resources.
- Primary AD: AD04 Feasibility.
- Principle tags: PR15.
- Depends on: SY-RS-090.
- Question: Show how the architecture fits the size, the skills and the schedule of the team that builds it, for example the number of technologies compared with the skills available.
- Expected evidence: technology list, skills inventory, staffing plan.

### SY-RS-110 Cost over the lifetime

- Type: design.
- R+W concern: Resources.
- Primary AD: AD04 Feasibility.
- Principle tags: none.
- Depends on: SY-RS-090.
- Question: How large are the cost of operation and the cost of change over the lifetime, and who funds and staffs them?
- Expected evidence: cost model, operating budget, staffing plan.

### SY-RS-120 Critical suppliers and external components

- Type: design.
- R+W concern: Resources.
- Primary AD: AD12 Risk management.
- Principle tags: none.
- Depends on: SY-RS-090.
- Question: Which suppliers, licences and external components is the system bound to, and what is the plan if one of them is no longer available?
- Expected evidence: dependency and licence list, supplier assessment, exit plan.

### SY-RS-130 Ownership

- Type: design.
- R+W concern: Resources.
- Primary AD: AD01 Completeness.
- Principle tags: none.
- Question: Show the team that owns each container and each shared element, for build and for operation.
- Expected evidence: ownership list, architecture model with an ownership property (key to be confirmed, Architecture Model TXT, section 8.2).

### VP03-SE-090 Separation of tenant data

- Type: design.
- Sub-characteristic: Confidentiality, Integrity.
- Primary AD: AD03 Correctness.
- Principle tags: PR03, PR08.
- Applicability: only if the scope is multi-tenant (section 3).
- Question: How is the data of each tenant kept separate (separate store, schema or key, row-level rule), and which data, keys or caches do tenants share?
- Expected evidence: data model, tenant configuration, key management design.

### VP02-SE-090 Tenant resolution

- Type: design.
- Sub-characteristic: Authenticity, Integrity.
- Primary AD: AD03 Correctness.
- Principle tags: PR07, PR13.
- Applicability: only if the scope is multi-tenant (section 3).
- Question: How does the system decide which tenant a request belongs to, and how is it prevented that a user selects or switches to a tenant that is not theirs (for example by a host name or a request parameter)?
- Expected evidence: request handling design, authentication and authorisation design, security tests.

### VP06-PE-090 Capacity shared between tenants

- Type: design.
- Sub-characteristic: Capacity, Resource Utilization.
- Primary AD: AD03 Correctness.
- Principle tags: PR14.
- Applicability: only if the scope is multi-tenant (section 3).
- Question: Which runtime resources do tenants share, and how is the load of one tenant kept from reducing the performance of the others?
- Expected evidence: deployment diagram, quotas and limits configuration, load test results per tenant.

### VP06-RE-170 Fault isolation between tenants

- Type: design.
- Sub-characteristic: Fault Tolerance.
- Primary AD: AD12 Risk management.
- Principle tags: PR14.
- Applicability: only if the scope is multi-tenant (section 3).
- Question: Which failures of one tenant (data corruption, exhausted resources, failed migration) can affect the availability of other tenants, and how are they contained?
- Expected evidence: failure mode analysis, deployment diagram, tenant migration design.

### VP02-SE-100 Privilege of extension code

- Type: design.
- Sub-characteristic: Integrity, Confidentiality.
- Primary AD: AD03 Correctness.
- Principle tags: PR06, PR08.
- Applicability: only if the scope has an extension interface (section 3).
- Question: Which privileges does third-party extension code have inside the process, how is it isolated or reviewed, and how is its origin verified before it is loaded?
- Expected evidence: extension interface design, security policy for extensions, supply chain controls.

### VP02-CO-090 Versioning of the extension interface

- Type: design.
- Sub-characteristic: Interoperability.
- Primary AD: AD02 Consistency.
- Principle tags: PR04.
- Applicability: only if the scope has an extension interface (section 3).
- Question: Where is the extension interface defined, how is it versioned, and how are extensions told about a breaking change?
- Expected evidence: interface definition, versioning policy, compatibility tests of extensions.

### VP05-MA-090 Independent build and release of extensions

- Type: design.
- Sub-characteristic: Modularity, Modifiability.
- Primary AD: AD03 Correctness.
- Principle tags: PR02.
- Applicability: only if the scope has an extension interface (section 3).
- Question: How are extensions built, tested and released independently of the system, and which parts of the system must change when an extension changes?
- Expected evidence: build configuration, repository layout, release process of extensions.

## 11. Model Generation Agent (C4 and Structurizr)

This section describes an agent that creates architecture models in the Structurizr DSL (C4 model) from existing source code or from specmgr artifacts. The models are input evidence for a review. Status: design proposal, not implemented. Open items are tracked in the linked QA.

The criteria in sections 6 to 10 stay tool neutral and name no product. Product names appear only in this section.

### 11.1 Scope and Boundary

- The agent creates one or more Structurizr workspaces, a facts file for each, and a gaps report.
- The agent does not review. It records no rating, outcome, finding, maturity or capability profile. A modeler that judges its own model grades itself.
- A separate review agent reads the workspaces and applies sections 6 to 10. It is out of scope here.
- A C4 model is evidence for some viewpoints only. Section 8 of TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09 (Architecture Model) lists which. The gaps report lists the viewpoints that the model cannot show. For those viewpoints the review agent finds Evidence Missing, so the rating is Unassessable.

### 11.2 Inputs and Outputs

- Input, source code: one or more repository paths.
- Input, specmgr artifacts: one or more artifact IDs, for example a SYSRS and the REQ, UC, DEC, RSK and GOL documents it references.
- Input, intake answers: the preconditions of section 3 as far as they are known. At least the baseline, the review type, the safety relevance declaration and the stakeholders.
- Output, facts file: one structured file per system. It holds every element and relationship with origin and provenance (section 11.4).
- Output, workspace: one DSL file per workspace.
- Output, gaps report: unmodelled viewpoints, open questions, elements with the origin Inferred or Proposed, and the check results.
- Proposed location: `diagrams/c4/<system>/`. To be confirmed.

### 11.3 Design Principles

- Separate extraction from emission. Both inputs produce the same facts file. One writer turns the facts file into DSL. Two writers would drift apart.
- No element without provenance. No relationship without provenance, unless its origin is Inferred.
- Never fill a gap silently. A missing fact becomes an open question in the gaps report.
- Stay at container level and component level where the evidence allows it. Do not model code level.
- The origin of a model element and the evidence level of a quality claim (section 8.2) are different things. Do not mix them. The origin tells how the element got into the model. The evidence level tells how strongly a claim about the architecture is supported.

### 11.4 Origin and Provenance

Every element and relationship in the facts file carries one origin and one provenance.

| Origin | Meaning |
|--------|---------|
| Extracted | Found directly in a source file or in a specmgr artifact. The provenance names the file and line, or the artifact ID |
| Inferred | Derived by reasoning from several extracted facts. The provenance names those facts and states the reasoning. It needs confirmation |
| Proposed | Not found anywhere. Suggested by the agent to close a structural gap, or derived from a requirement or decision. It is a target, not a fact |

- Elements and relationships with the origin Inferred or Proposed carry a tag in the workspace. A style makes the tag visible in every view.
- A model built from specmgr artifacts consists mostly of Proposed elements, because requirements and decisions describe intent, not structure. The workspace documentation states that it is a target architecture proposal.
- The properties `origin` and `provenance` are set on every element and relationship. A model-level property holds the safety relevance declaration and its justification (Architecture Model, section 8.3).

### 11.5 Components

Agents, in `.opencode/agent/`:

| Agent | Task | Access |
|-------|------|--------|
| c4-modeler | Orchestrator. Runs the phases of section 11.7 and writes the workspace and the gaps report | Read and write |
| c4-source-extractor | Source code to facts file. Can run once per container, so a large repository fits in the context | Read only |
| c4-specmgr-extractor | specmgr artifacts to facts file | Read only |
| c4-model-checker | Validates the workspace, runs the inspections and compares a sample of facts with the source | Read only |

Skills, in `.opencode/skill/`, one subfolder each. A skill holds knowledge, not behaviour, and loads on demand:

| Skill | Content |
|-------|---------|
| c4-structurizr-dsl | DSL syntax and conventions: identifiers, views, styles, tags, properties, deployment, perspectives, the validation and export tools |
| c4-from-source | How to find containers, components, relationships and external systems in code. Containers come from compose files, Kubernetes manifests, Dockerfiles and build manifests. Relationships come from HTTP, queue and database clients. External systems come from environment variables and SDKs. Where to stop |
| c4-from-specmgr | The mapping from specmgr artifact types to C4 constructs. UC actors become persons. REQ items about interfaces and compatibility become external systems. DEC becomes documentation and properties. Everything is Proposed unless an artifact states a structure |
| c4-viewpoint-mapping | Reads the mapping and the property conventions of the Architecture Model TXT, section 8. It holds no copy |
| c4-model-quality | The checks of section 11.8 as modelling rules, including the severity setting per inspection |

Commands, in `.opencode/command/`:

| Command | Effect |
|---------|--------|
| `/c4 source <path...>` | Runs the flow of section 11.7 for source code |
| `/c4 specmgr <id...>` | Runs the flow of section 11.7 for specmgr artifacts |

### 11.6 Viewpoints and C4 Views

The mapping of viewpoints and perspectives to C4 views and Structurizr constructs, the coverage statements and the property conventions are defined in TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09 (Architecture Model), section 8. This section holds no copy, so that the agent and the definition cannot drift apart. The skill c4-viewpoint-mapping reads that section.

What the agent must keep in mind from it:

- C4 has no native construct for VP03 Information. The row SY System is not modelled. VP05 Development and VP07 Operational are covered in part only. VP04 Concurrency is covered only between processes, not inside a process.
- Quality targets, ratings, maturity levels and the capability profile are not modelled. The agent can reference such evidence through properties. It does not create it.
- Properties appear only in the JSON export. A query script over the JSON export is the authoritative reader.
- Structurizr does not check property values. The check script of section 11.8 reports values that occur once and conflicts between a parent and a child.
- The properties `origin` and `provenance` have the closed values of section 11.4.
- A C4 model alone is no evidence for the Dependency Rule (PR09) or for acyclic dependencies (PR10). C4 relationships show the direction of use, and Martin states these principles on source-code dependencies (Architecture Model TXT, section 3.4 and 8.5). The agent reports such a criterion as Evidence Missing unless a code dependency analysis exists.

### 11.7 Flow

| Phase | Actor | Result | Gate |
|-------|-------|--------|------|
| 1 Intake | c4-modeler | Intake answers, list of workspaces to create | Missing answers are recorded as open questions. They are never guessed |
| 2 Extract | c4-source-extractor or c4-specmgr-extractor | Facts file per system | Every item has origin and provenance |
| 3 Plan | c4-modeler | Workspaces, views, list of viewpoints that the model cannot show | The plan states the review type and the baseline |
| 4 Emit | c4-modeler | Workspace DSL per plan | Inferred and Proposed items are tagged and styled |
| 5 Check | c4-model-checker | Check results | Workspace parses, inspections are run, a sample of facts matches the source. Failures go back to phase 4. After a fixed number of attempts the run stops and reports |
| 6 Report | c4-modeler | Gaps report | Lists unmodelled viewpoints, open questions, Inferred and Proposed items |

Rules for the phases:

- Phase 1: the agent asks the user for the review type, the baseline (name, version, date), the safety relevance with a one-line justification, the stakeholders, and whether one or many workspaces are wanted.
- Phase 2: with source code, extract per container and merge the results. With specmgr artifacts, follow the references of the given IDs and read each artifact once.
- Phase 3: split workspaces by system and team boundary, not by viewpoint. Create one workspace per software system with one owning team. Create a landscape workspace only if there is more than one system. A review overlay is a separate workspace and needs `workspace extends`, which is not yet tested. Create one deployment environment for each shipped deployment descriptor and for each variant in scope (section 3).
- Phase 5: the checker never edits the workspace. It only reports.

### 11.8 Checks and Evidence

The checks of phase 5 support the architecture-level pass of section 6.4. They have the producer Tool (section 8.2). They are recorded with their command and result, so that someone else can run them again. They support structure claims only. They do not support quality targets.

| Check | Supports |
|-------|----------|
| Workspace parses without errors | Evidence for all views is Documented, from a valid model |
| Disconnected element | AD01, AD02 |
| Element in no view | AD13 |
| Decisions of the system, checked over the decision store with list_dec and list_references, not with the Structurizr inspection. The inspection "missing decisions" is set off, because Structurizr reads decisions only from files named `NNNN-*.md` and cannot tell a system with decisions in another format from a system without decisions | AD06 |
| Software system or container without documentation | AD09 |
| Container without technology, relationship without description | AD07 |
| Property check over the JSON export: shared failure domains, boundary crossings, unset values, values that occur once, parent and child conflicts, group name against `trust.boundary`, elements per `safety.function` (gaps in the chain) | VP06 failure domains, SY x SE trust boundaries, SY-SA-120, AD02 |
| Sample of facts compared with the source | Correctness of the extraction, not of the architecture |

- The default severity of the inspections is error. Set the severity per inspection before the run. Set the decision inspection off (see the table).
- A Proposed element has at least one Proposed relationship, so that the inspection does not report it as disconnected.
- A view from a valid model is Documented. A recorded inspection is Demonstrated. An inspection that a pipeline runs repeatedly is Measured.
- A deployment node with an instance count of one and no replica is visible in the model. This supports VP06-RE-100 and VP06-RE-120.

## 12. Related Documents

TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09: Architecture Model: Viewpoints, Perspectives and Structurizr Mapping

QA 25bd5b93-a228-4d6c-8b70-d143dfd39444: Architecture Review Checklist: Decisions and Open Items

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-09 11:00:00.000Z - Draft 0.21

Decision of the user (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0840). The principle tag PR18, a slot for project-specific principles, is deprecated: an organisation adds its own principles as entries to its copy of the catalogue. SY-RG-090 no longer carries it. Section 9 no longer routes the adopted principles through PR18. Issue 267.

### 2026-12-09 10:30:00.000Z - Draft 0.20

Decisions of the user (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0830). Section 6.3 rewritten: the difference between a perspective and an assessment dimension, the purpose of the tag (authoring aid and count of findings per dimension), a column "About" (solution or description). AD11 Compliance, AD14 Economic viability and AD15 Organisational fit are deprecated: the perspectives RG and RS carry them, as MA and FL carry AD08 and AD10. AD12 is narrowed to "is this risk identified and treated?". Twelve criteria re-tagged: VP06-RE-140, SY-SA-130, VP02-SE-090, VP06-PE-090, VP02-SE-100, VP05-MA-090 and SY-RG-110 to AD03; SY-SA-150 to AD06; SY-RG-090 and SY-RS-130 to AD01; SY-RS-100 and SY-RS-110 to AD04. Section 6.4: the rows AD14 and AD15 are removed (SY-RS-100, -110 and -130 hold them). Sources: the resemblance to the ISO/IEC/IEEE 29148 characteristics is noted, to be checked. Issue 267.

### 2026-12-09 09:30:00.000Z - Draft 0.19

Decisions of the user (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0810). Every primary cell was checked against the column and cell rule. S to P: VP04 x SA, VP05 x SE and VP07 x SE. P to S: VP05 x FL and VP07 x PE. Counts: 37 P, 33 S, 26 X. New section 5.5 with the planned criteria of all 37 primary cells and the line to the nearest other cell; section 5.4 updated for the five changed cells. Section 5.3: VP07 x PE is S, and the Table 4-1 values of the changed SE and FL cells are marked "to be checked". Issue 267.

### 2026-12-09 08:30:00.000Z - Draft 0.18

Decisions of the user (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0790 and 0.0800). Every secondary cell was checked against the column and cell rule. Nine cells change from S to X: VP01 x RG, VP01 x RS, VP02 x RG, VP02 x RS, VP03 x RS, VP04 x CO, VP04 x SE, VP04 x RS and VP06 x RS. 33 cells stay S, each with one planned check (new section 5.4). One cell changes from X to S: VP06 x RG, with a check on the third parties that host or operate the deployment nodes. Counts: 36 P, 34 S, 26 X. Planned checks for the primary cells VP04 x RE, VP05 x RS and VP07 x FL. Section 5.2: the sentence on at least one primary cell is now a rule, and the note on provisional markings is replaced. Section 5.3: MA x VP01 stays X. Issue 267.

### 2026-12-06 09:30:00.000Z - Draft 0.17

Decisions of the user (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0740 to 0.0780). Section 5.1 cites the perspective definitions in TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09, section 5, and keeps only the legend of the matrix columns; the CO note, the concerns of RG, LO and RS, the decisions on the other R+W perspectives, the code order and the naming rule moved there. Section 5.2: the column and cell rule, and the planned checks for FS. No criterion, cell or count changed. Issue 267.

### 2026-12-06 08:15:52.000Z - Draft 0.16

Decisions of the user (QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0710 to 0.0730). The row XV CrossView is renamed to SY System; its criteria are renamed with it (XV-SA-090 to -140 and XV-RG-090 to -110 become SY-SA-090 to -140 and SY-RG-090 to -110), a one-time change recorded in section 6.1. SY is a row code and not a viewpoint ID, so that the row is not read as an eighth viewpoint. New criteria for the home cells without criteria: SY-SE-090 to -130 (Security) and SY-RS-090 to -130 (Resources). The cell SY x RE changes from S to X, because no check was found that does not repeat VP06 x RE; its one check moves to SY-SA-150 (trade-off between reliability and the safe state). Counts: 36 P, 42 S, 18 X. Issue 267.

### 2026-11-22 22:30:00.000Z - Draft 0.15

Open items of QA 25bd5b93-a228-4d6c-8b70-d143dfd39444 decided by the user. AD08 and AD10 deprecated (0.0250); XV-SA-130 and VP05-MA-090 re-tagged to AD12, VP02-CO-090 to AD02. No criticality weight and no numeric mapping (0.0290, 0.0300). Capability profile: COBIT 2019 objectives per practice area, ACMM note (0.0230, partly). TOGAF 9.1 added to the sources: Business/Capability note in section 4 (0.0260), precondition requester, objectives and sign-off in section 3 (0.0210, partly). Issue 267.

### 2026-11-22 20:30:00.000Z - Draft 0.14

Maturity scale from ISACA COBIT 2019 (CMMI-based, checked against the markdown copy): section 7.2 uses the unnamed process capability levels 0 to 5 with the achievement scale Fully, Largely, Partially, Not; section 7.3 rates practice areas with the named focus area maturity levels Incomplete, Initial, Managed, Defined, Quantitative, Optimizing. ISO/IEC 33020 is no longer used (sources in section 2, example rating record in section 10). New preconditions multi-tenant and extension interface (section 3). New criteria in section 10: VP03-SE-090, VP02-SE-090, VP06-PE-090 and VP06-RE-170 for multi-tenancy; VP02-SE-100, VP02-CO-090 and VP05-MA-090 for extension interfaces. Issue 267. See QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0220 and 0.0700.

### 2026-11-22 19:30:00.000Z - Draft 0.13

Applied the 15 proposed changes of the Phase 120 validation (four systems: specmgr, AERIS-10, Apache OFBiz, OpenTelemetry Demo; synthesis in the feature folder, QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0690). Matrix: VP02 x SE, VP03 x MA, VP02 x SA and VP06 x SA from S to P (now 36 P, 43 S, 17 X); section 5.3 updated. Section 3: variant and deployment descriptor in the baseline, new preconditions system class, subject and intended operating profile, new section 3.1 default tailoring by system class. Section 4: the MA split between VP02 and VP05, input handling and extension interfaces in VP02 x SE. Section 5.2: Safety gate with hazard types, protected party, development tools and the RE against SA rule; LO against RG rule. Section 7.1: complete-search rule and dependent criteria. Section 8.2: external evidence, object of the evidence, conflicting evidence. Section 10: VP06-RE-100 split (new VP06-RE-160), RE-110 applicability, RE-120 safe state, RE-150 note; new criteria XV-SA-090 to -140 and XV-RG-090 to -110. Section 11: decision check over the decision store, safety function check, one environment per descriptor and variant. Issue 267.

### 2026-11-22 14:27:37.000Z - Draft 0.12

Mechanical corrections. Section 5.1: RS is re-scoped to the full lifecycle, as in the Architecture Model TXT. Section 11.5: the skill directory is `.opencode/skill/` (singular, one subfolder for each skill), the only skill directory that the harness bundle includes. Sections 11.2 and 11.5: ADR removed as an input artifact type, because the ADR artifact type was removed in favour of DEC (issue 46). Issue 267.

### 2026-11-20 11:43:54.000Z - Draft 0.11

Renamed the perspective DevelopmentResource (DR) to Resources (RS) and re-scoped it to the full lifecycle, build and operate; the R+W counterpart Development Resource is named in section 5.1 and in the sources. The matrix header, the perspective codes and all DR references change to RS. No criterion carried a DR code, so no criterion ID changed. Issue 267. See QA 25bd5b93-a228-4d6c-8b70-d143dfd39444, 0.0670.

### 2026-11-18 15:00:00.000Z - Draft 0.10

Clean Architecture (Martin) is checked against the markdown copy. Section 2: the status "to be confirmed" is replaced by the checked status and the chapters used. Section 4: PR12 joins PR09 to PR11 in Development, labelled as our interpretation. Section 9: the Origin column of PR09 to PR12 names the chapters. Section 11.6: a C4 model alone is no evidence for PR09 and PR10. No viewpoint, perspective, matrix cell or criterion ID changed. Issue 267.

### 2026-11-18 14:30:00.000Z - Draft 0.9

Consolidation for issue 267. The viewpoint definitions, the perspective definitions and the Structurizr mapping moved to the new TXT 30983f27-f5aa-4d42-972e-5593f0c3ba09 (Architecture Model). Section 4 no longer paraphrases the concern lists. The concern lists of the book are in the new TXT, and the topics that the earlier lists added are placed there. Section 2 now states what was checked against the book, and that the book's per-view tables are prose. Section 5.2 states that the P, S, X derivation is our interpretation. New section 5.3 compares the matrix with R+W Table 4-1. Section 9 is relabelled as a tag vocabulary, and adopted principles are DEC documents. Section 11.6 points to the new TXT for the mapping and the property conventions. The file name now ends in viewpoints-x-perspectives. No viewpoint, perspective, matrix cell or criterion ID changed.

### 2026-11-10 08:42:00.000Z - Draft 0.8

Aligned the catalogue with Rozanski and Woods (R+W), checked against the text of the book (2nd edition). Reduced the viewpoints from thirteen to the seven R+W core viewpoints, renumbered VP01 to VP07 with the R+W names: Context, Functional, Information, Concurrency, Development, Deployment, Operational. Security (old VP09) and Safety (old VP13) are no longer viewpoints. They are perspectives, as in R+W. Added the row XV CrossView for criteria that span all views, and made it the home of the deep criteria of Security, Safety, Regulation and DevelopmentResource. Section 4.1 maps the old IDs to the new ones. Renamed the axis "quality characteristic" to "perspective". The nine ISO/IEC 25010:2023 characteristics keep their ISO names and order. Added three R+W perspectives that ISO/IEC 25010 cannot express: Regulation (RG), Location (LO) and DevelopmentResource (DR). Usability and Accessibility are part of IC. Internationalization is covered by IC and FL. Scalability stays under FL. Rebuilt the matrix: 8 rows, 12 columns, 96 cells (32 P, 47 S, 17 X). Every cell was decided again, with the R+W per-view applicability tables as the guide. Home cells are now XV x SE, XV x SA, XV x RG and XV x DR. The Safety gate now switches the SA perspective. AD11, AD14 and AD15 are linked to the perspectives RG and DR. Added R+W to the sources (section 2). The worked example VP08 x RE is now VP06 x RE (criteria VP06-RE-090 to VP06-RE-150). Updated the capability profile, the pattern sources and the C4 mapping. The old viewpoint to new viewpoint table is in section 4.1. The cell by cell reasons are in the linked QA.

### 2026-11-06 07:40:00.000Z - Draft 0.7

Verified the property conventions of section 11.6 with Structurizr 2026.10.26. `trust.boundary` moves from groups to elements and deployment nodes, because a group cannot hold properties. Failure domains use one key per level. Added `trust.boundary.crossing` as a cross-check key and the rules for keys and values. Added the property check to section 11.8. The results are in the linked QA.

### 2026-11-06 07:15:22.000Z - Draft 0.6

Added section 11, a design proposal for a model generation agent that creates Structurizr C4 workspaces from source code or specmgr artifacts: scope and boundary, inputs and outputs, design principles, origin and provenance, agents, skills and commands, viewpoint to C4 view mapping, the six-phase flow, and the checks. Related Documents is now section 12. The version was removed from the title.

### 2026-11-06 07:13:32.411Z - Draft 0.6

Remove draft version from title.

### 2026-11-06 07:10:32.000Z - Draft 0.5

Title version aligned with the update log. Replaced the evidence codes E0 to E3 with the named levels Documented, Demonstrated and Measured. Dropped E0: asserted-only evidence is Evidence Missing. Demonstrated and Measured now require a result that someone else can reproduce. A reading by a person or an LLM is not a level. Added the Producer attribute (Author, Human, Pipeline, Tool) and a statement on what an LLM agent can reach. Removed the per-criterion field "Minimum evidence strength". Added a minimum evidence policy by review type and criterion type in section 8.2. Replaced the single Rating field by Applicability, Evidence and Outcome. The five rating words are derived from them. Removed the dependence of the rating on finding severity. Removed the knock-out rules from section 7.1. Updated the worked example.

### 2026-11-05 07:50:00.000Z - Draft 0.4

Replace "dash" with "X" in matrix and description.

### 2026-11-05 07:45:00.000Z - Draft 0.3

Applied the review of the applicability matrix. The X now means "no default criteria assigned". Redefined P and S. Added removal rules for secondary cells and activation rules for X cells. Replaced the Interaction Capability rule so that operators and administrators count as human interaction. Rewrote the Safety gate. Changed VP11 x SA from a X to S. Added the coordination principle and the provisional status. Added cell counts for secondary cells and X cells (30 P, 68 S, 19 X).

### 2026-11-05 07:12:00.000Z - Draft 0.2

Applied review feedback. Criterion IDs changed to viewpoint-first form (VP08-RE-090, numbers start at 090, step 10). Added AD13 Necessity, AD14 Economic viability and AD15 Organisational fit, and renamed the description-quality pass to the architecture-level pass. Rating words reduced to single words. Added criterion type (design or practice), maturity levels for practice criteria, and a per-review capability profile. Added catalogue-level checks. Moved the open items to the linked QA.

### 2026-11-05 05:53:20.701Z - Created

First draft: structure, viewpoint set, applicability matrix, criterion record format, rating scale, finding and evidence formats, principle tags, and one worked example (Reliability x Deployment).
