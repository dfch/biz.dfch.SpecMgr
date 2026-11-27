# History: SVG artifact type with embedded frontmatter (#275)

<!-- Older "Updates" entries moved out of README.md, newest first. -->

#### 2026-11-26 19:03:22.200+01:00 - Second refinement defaults confirmed

The user confirmed the second review's defaults, with one change: no draft pull request during implementation. Every phase ends with the full local gate (pre-commit, the test suite on 3.11/3.12/3.13, the 3.13 drift checks), and GitHub CI runs on the pull request opened after Phase 180. REQ-027, ACC-017 and the nine phase-end tasks updated; the proposed Task 100.050 removed before any work started.

#### 2026-11-26 18:53:18.481+01:00 - Second refinement findings applied

Applied every finding of the second `feat-refiner` review. Errors: the off-shard scan of `list_svg`/`specmgr lint` for not-adopted and misplaced files, which the sharded iterator never sees (REQ-016, ACC-010, Tasks 120.100/120.110/160.120, skill trigger) (E1); the single `_io` reader for every `svg` read surface and `DocCache.read_preloaded` instead of `DocCache.read`, with the new ACC-025 (REQ-010, Design Notes, Tasks 120.100/160.120/170.100/170.110/180.100) (E2); the `SvgParseError(AssertionError)` hierarchy, so expat and not-adopted failures reach the shared channels without a `_CAUGHT_EXCEPTIONS` change (Design Notes "Failure exceptions", Task 100.170, ACC-007) (E3). Gaps: the `pyproject.toml` package-data entry (Design Notes "Packaging", Task 120.120) (G1); the explicit heading-table check with the new ACC-026 (REQ-024, Tasks 120.110/130.125) (G2); the `adopt_svg` path base, basename rule, valid-block move, `id`/`language` rules for a valid block, and lock, move-then-write and cache handling, plus the `AdoptSvgResult` with `previous_path` (REQ-017, ACC-011) (G3); the reference-graph goldens and the hard-coded "15" (Task 170.120) (G4); the per-phase gate and ACC-017 reworded to the full local gate, GitHub CI on the final pull request (REQ-027) (G5); `edit` in ACC-005 (G6); the path-mode suffix skips in ACC-023 (G7); the read-side-effect ACC-027 over all twelve read surfaces (G8). Discrepancies: decoding moved to the `_io` reader (`surrogateescape`), the pre-check works on `str` (Task 100.120) (D1); one line-ending rule, incl. single-line files and block replaces (Design Notes "Block serialization and line endings", REQ-010, ACC-001) (D2); `set_svg_title` recorded as a dispatch-only exception (Overview, REQ-019, Task 100.100) (D3); `attributeName` resolved as a qualified name (REQ-013 (e), ACC-008, Task 100.140) (D4). Improvements: `xml:base` rejected as REQ-013 (f) (I1); the deliberate DOCTYPE/ENTITY false positive stated (REQ-011) (I2); the moved-file link warning in `specmgr://svg/rules` and the `svg-adopt` skill (I3); `svg` as reference-graph and similarity source in ACC-014 (I4); `update` with `offset=1` and no `limit` is a `ValueError` (REQ-020, ACC-012) (I5).

#### 2026-11-26 18:32:28.587+01:00 - Refinement defaults confirmed

The user confirmed the refinement defaults, with one change: `adopt_svg` gets an optional `language` parameter (default `en`) instead of deriving the language from the path. REQ-017, ACC-011, Task 120.110 and the `svg-adopt` skill notes updated.

#### 2026-11-26 17:27:48.230+01:00 - Refinement findings applied

Applied every finding of the `feat-refiner` review. Errors: network-path references (`//host`) count as external in REQ-013 (E1); `set` items need an explicit change to the hand-listed `set` tag pattern, new Task 170.105 (E2); the `svg` FSM table is registered together with the registry entry in Task 130.100, because `_status_fsm.py` asserts full coverage at import time (E3). Gaps: `list_languages`/`translate` added to the pending set with Tasks 180.105/180.110 (G1); Phase 120 uses the type-free `_path_safety` primitives, new Task 130.125 (G2); UTF-8, BOM, `encoding` declaration and `newline=""` rules (G3); the `.svg` lint pattern anchored to `docs/svg/` (G4); the `adopt_svg` location, language, id, collision and title rules (G5); the `get_svg` not-adopted channel limited to uuid-named files (G6); `update` without a block (G7); ACC-019 to ACC-024 and REQ-028 for the requirements without acceptance criteria (G8); the `commands/schema.py` entry (G9). Discrepancies: REQ-010 split by write origin (D1); ACC-005 (D2); ACC-004 distinct states (D3); palette count wording (D4); rebase instead of branch-after-merge (D5); the DEC 38efdb66-8025-45c5-bbe8-45b25fc7a772 layout supersession (D6). Improvements: `FEAT`/`DEC`-tagged cross-references with full uuids (I1); completed Depends On and Related Decisions (I2); namespace-exact matching and XHTML `meta http-equiv` (I3); file-relative frontmatter error lines (I4); the `create_svg` signature and the long-first-word cut (I5); a CHANGELOG line and recorded CI run per phase (I6); Current Status (I7).

#### 2026-11-26 15:16:48.788+01:00 - D1 settled

The user accepted the D1 `validate` `full` semantics; all four open decisions are now settled.

#### 2026-11-26 15:13:53.502+01:00 - Separate svg-adopt skill

The adopt flow moves into its own `svg-adopt` skill that the `/svg-adopt` command references, so agents can use it without the command. Task 180.130 rewritten, Tasks 180.133 and 180.136 added; the Scope and the Design Notes ("OpenCode host surface") updated.

#### 2026-11-26 15:11:03.631+01:00 - Decisions D2 to D4 settled, D1 proposed

D2 (4 MiB / 64 KiB), D3 (`Plum`) and D4 (`/svg-adopt`, no subagent) applied to REQ-011, REQ-023, ACC-006 and Tasks 120.150, 170.120, 180.130. D1 written out in the Design Notes as a proposal, with the new ACC-018 and an amended Task 130.120; it awaits the user's confirmation.

#### 2026-11-26 15:04:57.925+01:00 - Plan drafted

Plan written from the elicitation conversation with the user (2026-11-24 to 2026-11-26). Issue #275 holds a short summary; this plan holds all details. Open decisions D1 to D4 are listed in the Design Notes.
