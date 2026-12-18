# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Vulture whitelist: known false positives, grouped by why they're false positives.

Vulture (https://github.com/jendrikseipp/vulture) does pure static/AST analysis, so
it cannot see names that are only ever invoked through a framework's own decorator
or metaclass machinery (Pydantic validators, MCP resource/tool registration, Typer
callbacks) rather than a direct Python call. This file is fed to vulture alongside
``src/`` (see the ``vulture`` pre-commit hook and ``pyproject.toml``); any name
referenced here is treated as "used" everywhere it's defined in the scanned code,
by name, not by file/line -- so each name below is listed once even if several
unrelated classes each define their own method/field of that name.

Do not add a name here just to silence a finding: confirm first (grep for the
name/decorator) that it's a genuine framework false positive, not real dead code.
Genuine dead code found by vulture should be deleted instead.
"""

# --- Typer CLI callback pattern -------------------------------------------------
# Registered as `@app.callback()`, never called directly. Kept even with a single
# `@app.command()` -- see AGENTS.md's "CLI (cli.py)" section for why Typer needs it.
_callback

# --- PEP 562 module-level `__getattr__`/`__dir__` (lazy exports) ----------------
# Invoked by Python's own attribute-access machinery on the defining module,
# never called directly from this codebase's code.
# (Currently `general.models`'s lazy `UpdateResult`/`UpdateFrontmatter` export,
# feat-153-off-by-n Phase 2 -- see that module's `__getattr__` docstring for why
# the import must stay lazy.)
__getattr__
# Companion PEP 562 `__dir__` (feat-153-off-by-n round 2): invoked by `dir()`/
# `inspect.getmembers` on the defining module, never called directly; it exposes
# the lazy `UpdateResult`/`UpdateFrontmatter` names to `dir()`/IDEs/the docs
# generator without converting the export to an eager import.
__dir__

# --- Pydantic v2 `@field_validator`/`@model_validator` methods -------------------
# Invoked by Pydantic's validation machinery on model construction, not by any
# direct call in this codebase.
_._default_blank_status_to_draft
_._default_blank_status_to_open
_._default_blank_status_to_planning
_._optional_blank_to_none
_._validate_date_time_format
_._required_non_blank
_._validate_items_eagerly
_._validate_newest_first
_._validate_coverage_values
_._validate_when_to_apply_matches_methods
_._validate_status_values
_._validate_strategies
_._validate_quadrant_matches_strategies
_._validate_mitigation_matches_strategies
_._validate_thresholds
_._validate_roles
_._validate_patterns
_._validate_when_to_use_matches_patterns
_._validate_ac_numbers_unique
_._validate_option_numbers_unique
_._validate_step_numbers_unique
# set (feat-173-req-iso29148-level-set Phase 180): `Set`'s own
# `@model_validator(mode="after")` rejecting a duplicate `(tag, id)` pair
# across `## Items` (the VCR `AC-NNN`/DEC `Option N` duplicate-number guard
# precedent), invoked by Pydantic's validation machinery, never called
# directly.
_._validate_item_pairs_unique
_._validate_partial_title
_._validate_problem_statement
_._validate_status
_._validate_type_non_blank
_._validate_value
_._validate_version
# feat-307: `MarkdownFrontmatter`'s read-context `model_validator` that marks a frontmatter read
# without a `version` key (so `_validate_version` rejects it), invoked by Pydantic's validation
# machinery, never called directly.
_._mark_missing_version_on_read
_._validate_items
_._validate_at_least_one_present
# qa (feat-156 Phase 1): `QaQuestionAnswer`'s own `field_validator("question")`
# (the bold `**<d>.<NNNN>**: ` question-number prefix), invoked by Pydantic's
# validation machinery, never called directly.
_._validate_question
_.validate_actions_numbered_sequentially
_.validate_level
_.validate_status
_.validate_step_references_resolve_and_are_unique
_.validate_steps_numbered_contiguously
# `SvgFrontmatter`'s own validators (feat-275-svg Phase 100): the mandatory canonical-UUID `id`
# check and the `]]>` value check of the specmgr block.
_._validate_id
_._reject_cdata_end

# --- Pydantic `model_config = ConfigDict(...)` class attribute -------------------
# Read by Pydantic's metaclass, never accessed directly from our code.
model_config

# --- Pydantic model fields read only via (de)serialization/rendering -------------
# Round-tripped through `model_dump()`/parsing/markdown rendering rather than
# accessed as a plain Python attribute anywhere in `src/` today.
acceptance_criteria
assumptions
channels_to_primary_actor
channels_to_secondary_actors
characteristics
classification
comment
created
decisions
failed_end_condition
frequency
goal_in_context
goals
notes
open_issues
performance_target
preconditions
priority
ref
related_artifacts
related_information
related_use_cases
requirements
results
scope
source
specmgr
statement
sub_characteristics
success_end_condition
tags
trigger
truncated
precondition
intro
checked
recent_updates
updates
cause
consequence
initial_assessment
initial_level
residual_level
residual_probability
residual_impact
residual_product
strategy
mitigation
residual_assessment
owner
answer
compatibility
elicitation_context
flexibility
functional_suitability
general
interaction_capability
introduction
maintainability
performance_efficiency
question
questions
raw_requirements
reliability
requirement
safety
security
current_state
future_state
gap
impact
question_1
question_2
question_3
question_4
question_5
question_6
question_7
summary
# dec (feat-21 Phase 1): `Decision` fields read only via (de)serialization;
# nothing in `src/` accesses them as plain attributes yet.
context
drivers
considered
outcome
# dec (feat-247 Phase 110): `DecisionOutcome.further_blocks` -- the new
# optional field read only via (de)serialization (the `models.md` field
# loop) and the tests; no `src/` code accesses it as a plain attribute.
further_blocks
# sop (feat-30 Phase 1): `Sop`/`RolesAndResponsibilities`/`RelatedArtifacts`/
# `UpdateEntry` fields (and the `UpdateEntry.timestamp` `@computed_field`) read
# only via (de)serialization; nothing in `src/` accesses them as plain
# attributes yet (the `sop` tools come in Phase 2). `timestamp` is a
# `@computed_field` evaluated only on access/serialization, like `Option.number`.
accountable
responsible
support
sops
timestamp
purpose
definitions
roles_and_responsibilities
safety_and_precautions
# feat (feat-31 Phase 1): `Feature`/`Plan`/`Progress` fields read only via
# (de)serialization; nothing in `src/` accesses them as plain attributes yet.
plan
progress
overview
dependencies
design_notes
related_decisions
task_list
included
explicitly_out_of_scope
depends_on
phases
current_status
blockers
decisions_made
related_prs_commits
# vcr (feat-33 Phase 1): `Vcr`/`AcceptanceCriterion` fields read only via
# (de)serialization; nothing in `src/` accesses them as plain attributes yet.
verifies
test_steps
# sysrs (feat-32 Phase 2): `Sysrs`/`BusinessContextAndGoals`/`SystemOverview`/
# `OtherCharacteristics` fields read only via (de)serialization; nothing in
# `src/` accesses them as plain attributes yet (the `sysrs` tools come in
# Phase 3).
system_purpose
system_scope
business_context_and_goals
business_context
problem_statement
stakeholder_needs_and_elicitation
operational_concept_and_scenarios
risks
assumptions_and_dependencies
system_overview
system_context
system_functions
user_characteristics
system_integration
system_modes_and_states
other_characteristics
physical_characteristics
environmental_conditions
information_management
policy_and_regulation
system_life_cycle_sustainment
packaging_handling_shipping_and_transportation
verification
appendix
definitions_and_acronyms
# txt (feat-229 Phase 1): the `Txt` root's own `body`/`updates` fields and
# `UpdateEntry`'s computed `timestamp`/`title` are read only via
# (de)serialization; `src/` accesses the txt model's fields only through the
# parser/tool plumbing, not as plain attributes. `updates` and
# `timestamp` need no entry here -- they are already listed once above (this
# file lists each name once, not per domain); `body` and `title` are listed
# here -- they are incidentally marked used by unrelated src references today
# (the `body` local in every domain parser's own `parse_<d>`, the `title=`
# kwargs of the MCP tool decorators), but the entries pin the txt model
# fields themselves regardless of that incidental usage.
body
title

# feat-46 (Phase 140): Pydantic model fields (and the UC parser's
# `own_content_end` property) read only via (de)serialization. Removing the
# retired artifact type's code dropped the last `src/` attribute references
# that had been marking these names "used" for vulture's name-based analysis --
# they were previously masked by that domain's own same-named fields (e.g.
# `consequences`/`confirmation`/`more_information` on its body model,
# `consulted`/`informed` on its frontmatter/RASCI composite). Genuine fields,
# not dead code.
consequences
confirmation
consulted
informed
more_information
own_content_end

# config (feat-51-mcp-cwd Phase 1): `DomainConfig` fields read only via
# (de)serialization; nothing in `src/` accesses them as plain attributes yet.
# (Constructor keyword arguments don't count as name references for vulture's
# name-based "used" decision -- that is why these entries exist while
# `base_dir` needs none: a local variable of that name in
# `general.tools._similarity_corpus` already marks it used.)
env_var
env_var_set
# config (feat-134 Phase 7): `SimilarityConfig` fields read only via
# (de)serialization; nothing in `src/` accesses them as plain attributes
# (`cache_dir` needs no entry -- the local variable of that name in
# `general.resources.config._similarity_cache_dir` already marks it used).
extra_installed
disabled
model_name
# config (feat-185-uc-diagrams Phase 120): `PlantumlConfig`'s `jar`/`bin`
# fields read only via (de)serialization; nothing in `src/` accesses them as
# plain attributes (constructor keyword arguments don't count, same as the
# entries above). `url` needs no entry -- the `plantuml.chain` module's own
# `from . import ... url` marks the name used; `PlantumlSourceConfig.set`
# needs none either (the `set` builtin call in `general.resources.config`
# marks it), nor does `selected` (the local variable of that name in
# `config_info()`).
jar
bin

# config (feat-187-list-feat-timeout, Task 110.120): `ConfigInfo`'s own
# `feat_warmup_disabled` field is written in the resource's own constructor
# (`general.resources.config.config_info`) and read back only via
# (de)serialization when the resource is read; nothing in `src/` accesses
# it as a plain attribute.
feat_warmup_disabled

# config (feat-207-reference-graph Phase 120, REQ-010): `DiagramConfig`'s
# `resolved` field is written in the resource's own constructor
# (`general.resources.config.config_info`, from the shared
# `general.tools._diagram_config.diagram_max_title` helper's effective value)
# and read back only via (de)serialization when the resource is read; nothing
# in `src/` accesses it as a plain attribute (the `set`/`valid`/`default`
# siblings need no entries -- vulture's built-in whitelist already covers
# them, empirically confirmed by the Phase 120 gate run).
resolved

# similarity (feat-134-related-artifact-similarity):
# `SimilarityUnavailableResult`'s `available`/`reason` fields are written in
# the model's own constructor (in `_embedding._similarity_availability`) and
# read back only via (de)serialization when the tool returns them to the MCP
# client; nothing in `src/` accesses them as plain attributes. The Phase 1
# entries for `iter_paths` (now attribute-accessed by the registry consumers),
# `embed_query` and `_similarity_availability` (now called from the Phase 3
# `find_related`/`find_similar_text` tool bodies) are obsolete -- vulture sees
# those `src/` uses.
available
reason
# dtais (feat-92-resources Phase 2): `Dtais`/`CoverageRelationship` fields
# read only via (de)serialization; nothing in `src/` accesses them as plain
# attributes yet (the `general/resources/dtais.py` wiring comes later).
methods
when_to_apply
coverage
closing
# risk_matrix (feat-92-resources Phase 4): `RiskMatrix` fields read only via
# (de)serialization; the leaf sections they hold are deliberately never
# cross-checked by any `model_validator` (REQ-004's narrow scope), so
# nothing in `src/` accesses them as plain attributes.
scale_anchors
zone_table
product_thresholds
reading_together
# rasci (feat-92-resources Phase 5): `Rasci` fields read only via
# (de)serialization; nothing in `src/` accesses them as plain attributes
# yet.
roles
rasci_vs_raci
# ears (feat-92-resources Phase 6): `Ears.combining_patterns` is a leaf
# section deliberately never cross-checked by any `model_validator`
# (REQ-006's narrow scope), so nothing in `src/` accesses it as a plain
# attribute. `Ears.patterns`/`.when_to_use` ARE read by
# `_validate_when_to_use_matches_patterns`, so they need no entry here.
combining_patterns
# iso29148 (feat-173-req-iso29148-level-set Phase 130): `Iso29148`'s own
# `mapping`/`obligation` fields are leaf sections deliberately never
# cross-checked by any `model_validator` (their presence and position are
# pinned by the declaration order itself, the `combining_patterns`
# precedent), so nothing in `src/` accesses them as plain attributes.
# `Iso29148.intro`/`.specifications`/`.when_to_use`/`.characteristics` need
# no entries -- `intro`/`characteristics` are already listed above, and
# `specifications`/`when_to_use` ARE read by
# `_validate_when_to_use_matches_patterns`.
mapping
obligation

# --- MCP `@mcp.resource(...)`/`@mcp.tool()` entry points -------------------------
# Invoked by the MCP framework once registered, not called directly in `src/`.
version_info
config_info

# doc cache (feat-107-doc-cache Phase 2): `DocCache`'s public API surface,
# exercised only by its own unit tests so far; `invalidate`/`reconcile`/`move`
# are wired into per-domain `read_<domain>`/`create_<domain>`/generic
# `update`/`set_status`/`set_classification`/`delete`/`set_feat_id` call
# sites in Phase 3/4, and `reset` is a test-only hook by design (never called
# from `src/`).
invalidate
reconcile
move
reset

# feat-187-list-feat-timeout (Task 110.120): `FeatWarmupResult`'s own
# `frontmatter_phase`/`full_parse_phase` fields are constructed in
# `feat.tools._warmup.warmup_feat_caches` and read back only by Phase 120's
# own (later) test assertions -- constructor keyword arguments don't count
# as name references for vulture's name-based "used" decision, the same
# precedent the `config`/`SimilarityConfig` entries above already document.
frontmatter_phase
full_parse_phase

# --- similarity (feat-134-related-artifact-similarity) ------------------
# `documents` is the `_embedding._TextEmbeddingLike` structural-protocol
# stub's own method argument -- a declaration with a `...` body, never a real
# parameter that any `src/` code binds (the concrete `fastembed.TextEmbedding`
# satisfies the protocol structurally and is only ever reached through the
# lazy `get_default_provider` import). The `read_embedding`/
# `invalidate_embedding_cache`/`move_embedding_cache`/`reset_embedding_cache`
# cache wrappers, `reset_default_provider`, and the `SimilarityUnavailableResult`/
# `WholeBodyDomain`/`WholeBodyType`/`WholeBodyOrAdrType`/`whole_body_domain`
# registry names need no entries: vulture treats `__all__`-listed names as used.
documents

# --- plantuml (feat-185-uc-diagrams Phase 110) --------------------------
# `PlantumlValidationResult`'s `structure_ok`/`checked_by` fields are set in
# the result's own constructors (vulture's dataclass constructor-kwarg
# suppression does not count that as use) and read by tests, the CLI
# (Phase 130: `commands/plantuml_check.py` prints both per file), and the MCP
# serialization of the §3.6 result (Phase 120): `uc.tools.validate_plantuml`
# returns the dataclass verbatim and the mcp SDK's pydantic serializer reads
# its fields dynamically, which vulture's static scan cannot see. The
# remaining fields (`valid`/`rendered`/`errors`/`warnings`/`source_state`/
# `available`/`reason`/`fix_hint`) need no entry: `chain.validate_plantuml`
# reads the backend verdicts' same-named attributes, marking the names used.
structure_ok
checked_by
# `UNATTRIBUTED_MARKER_FORMS` is the documentation/test pin of the three
# frozen marker grammar forms (rulebook §2.9.4); the live shared constant is
# `UNATTRIBUTED_MARKER_PREFIX` (used by both the renderer and the checker),
# so the forms tuple itself is read only by the rulebook pin in tests.
UNATTRIBUTED_MARKER_FORMS

# --- feat-197-i18n (Phase 110) -------------------------------------------
# `scan_paths` is `dec.tools._paths._reconcile_dec_scan`'s own parameter, the
# `reconcile_fn` argument `general.tools._doc_paths.find_doc_path_by_id`
# always supplies with the scanned directory's materialized path listing.
# With the `{language}` subfolder layout (DEC 38efdb66 item 9), that single
# directory no longer covers the whole domain, so the wrapper deliberately
# ignores the argument and reconciles against the recomputed domain-wide
# live listing (a superset of it) instead -- the parameter is part of the
# shared `reconcile_fn` call contract, not dead code.
scan_paths

# --- feat-197-i18n (Phase 140) -------------------------------------------
# Pydantic result-model fields of the read-only `list_languages` /
# `check_translation_drift` tools (`general/models/language_list_result.py`,
# `general/models/translation_drift.py`). The fields are populated by keyword in the
# tools' own constructors (vulture's constructor-kwarg suppression does not count
# that as use) and read by tests and, dynamically, by the mcp SDK's pydantic
# serializer when the result is returned over the wire -- which vulture's static
# scan cannot see (the `structure_ok`/`checked_by` precedent above). The remaining
# fields of the two models are read by name in the tools or the pure comparison
# code and need no entry.
languages
source_position
variant_position
variant_path
in_sync
staleness_error

# --- feat-108-fsm (Phase 100) ---------------------------------------------
# `InvalidStatusTransitionResult`'s own `from_status`/`to_status` fields
# (`general/models/invalid_status_transition_result.py`), populated by keyword
# in `general.tools._status_fsm.decide_transition` (vulture's constructor-kwarg
# suppression does not count that as use) and read by tests and, dynamically,
# by the mcp SDK's pydantic serializer when the result is returned over the
# wire -- the same precedent as the entries above. The model's remaining fields
# (`valid`/`type`/`allowed_values`/`message`) are shared names vulture already
# sees used in `src/` and need no entry.
from_status
to_status

# --- feat-275-svg (Phase 100) ---------------------------------------------
# `xml.parsers.expat` handler attributes: `svg/models/v1/_block.py` and
# `_security.py` assign their callbacks to the parser object, and expat's C
# code calls them during `Parse` -- vulture sees an attribute that is written
# and never read. Genuine framework false positives, not temporary.
_.StartElementHandler
_.EndElementHandler
_.CharacterDataHandler
_.CommentHandler
_.ProcessingInstructionHandler
# feat-275-svg Task 210.110: `_security.py` sets the expat `namespace_prefixes` switch (read by expat's C
# code, which then reports the prefix of every name) and the CDATA start handler.
_.StartCdataSectionHandler
_.namespace_prefixes
# feat-275-svg Task 240.100: `_security.py` sets the expat namespace-declaration handler (called by expat's C
# code for every `xmlns`/`xmlns:x` declaration, which it does not report as an attribute).
_.StartNamespaceDeclHandler

# --- feat-286-md-parse-perf (Phases 127, 131) ------------------------------
# `models.md._markdown.clear_normalization_cache()`: empties the parser's
# render cache so a benchmark or test starts from a cold state. Only tests and
# the feature's benchmark scripts call it -- results never depend on the
# cache, so `src/` itself never needs to. Kept public-in-module so those
# callers stop reaching into the private cache structure.
clear_normalization_cache
