---
classification: null
created: '2026-12-25T14:33:17.365Z'
id: feat-338-python-3-14
status: review
type: feat
updated: '2026-12-26T18:34:54.362Z'
version: 1.0.0
---

# Feature: Support Python 3.14 (align with GraphMgr 3.14.11)

## Plan

### Overview

SpecMgr supports Python 3.11 to 3.13 today. biz.dfch.GraphMgr uses Python 3.14.11 (`.python-version` `3.14.11`, `requires-python = ">=3.14,<3.15"`, ruff `target-version = "py314"`). This feature adds Python 3.14 as a supported and tested version and makes it the default: the local dev default becomes `3.14`, and every exact interpreter pin in CI and in the evals becomes `3.14.11`, the same interpreter as GraphMgr. GitHub issue #338.

### Requirements

- REQ-001: The package installs and runs on Python 3.14 with all extras (`cli`, `mcp`, `similarity`).
- REQ-002: The full test suite passes on Python 3.14 in CI.
- REQ-003: The package metadata declares Python 3.14 support.
- REQ-004: The Python 3.11 floor stays unchanged.
- REQ-005: The documentation names the supported versions, the local dev default and the pinned interpreter correctly.
- REQ-006: Python 3.14 is the default: `.python-version` is `3.14`, and every exact interpreter pin in `.github/workflows/`, in `evals/agent-test/` and in `evals/c4-skills/` is `3.14.11` (D1).
- REQ-007: The content of the generated API docs (`specmgr docs`) does not depend on the interpreter version: no PEP 649 `__annotate__` entries, and no pydantic parametrized-generic copies such as `PagedResult[UcSummary]` (D2).

### Acceptance Criteria

- [x] ACC-001: `uv sync --frozen --all-extras --python 3.14.11` succeeds and `specmgr version` and `specmgr mcp --help` run (REQ-001). Met: Task 100.110 and the Phase 120 entry in Updates (3.14.11 sync, `specmgr version`, `specmgr mcp --help`).
- [x] ACC-002: `pytest -n auto` is green on Python 3.14.11 and on 3.11 locally, and in every CI matrix entry (REQ-002). Met: local 3.14.11 and 3.11.15 runs (Phase 130 entry); CI pull-request run 51941661658, build 3.11/3.12/3.13/3.14 green; again on the final HEAD b9b10a70: pull-request run 51988448273 and `workflow_dispatch` run 51988479701, build 3.11/3.12/3.13/3.14 green.
- [x] ACC-003: `pyproject.toml` has the classifier `Programming Language :: Python :: 3.14`, and `requires-python` is still `">=3.11"` (REQ-003, REQ-004). Met: `pyproject.toml` lines 10 and 44 (checked 2026-12-26).
- [x] ACC-004: The CI matrix is `["3.11", "3.12", "3.13", "3.14"]`; every job of the pull request is green, and a manual `workflow_dispatch` run of "Lint and Test" on the feature branch is green, including the `lint-corpus` job, which never runs for a pull request (REQ-002, REQ-006). Met: `ci.yml:36`; on the final HEAD b9b10a70 (Task 180.160): pull-request run 51988448273 (build 3.11/3.12/3.13/3.14 and `plantuml-parser` green, `lint-corpus` skipped for a pull request), "Commit messages" run 51988448250 green, CodeQL green, and `workflow_dispatch` run 51988479701 green including `lint-corpus`. Earlier, on 29968eac: pull-request run 51941661658, "Commit messages" run 51941661547, `workflow_dispatch` run 51941656678.
- [x] ACC-005: `uv run --frozen --all-extras --python 3.14.11 pytest -m embedding_model` (local only; CI never runs the real backend) has no failure beyond those of the same command on 3.13.13. Baseline at refinement: 2 passed, 1 failed on both versions; the failure `test_similarity_real_backend.py::test_exact_self_match_survives_min_score_one` (`np.float32(1.0) not less than 1.0`) exists before this feature and is not in its scope (REQ-001). Met: Task 100.130 (2 passed, 1 failed, the same pre-existing failure, on 3.13.13 and 3.14.11).
- [x] ACC-006: `AGENTS.md`, `README.md` (badge included), `CONTRIBUTING.md`, `evals/agent-test/README.md`, `evals/c4-skills/README.md`, the SOP `SOP f772476e-16a3-498e-9002-6a93ade787f8` (add or change a harness file) and `CHANGELOG.md` name the supported versions, the dev default and the pinned interpreter as decided in D1 (REQ-005). Met: Phase 140 (commit fbccbb31) and the Phase 140 entry in Updates.
- [x] ACC-007: `.python-version` holds `3.14`, and two `git grep` checks give exactly the expected hits. (a) `git grep -nE '3\.13\.13|3\.13-pinned|python-version == .3\.13.' -- .github evals src tests scripts .pre-commit-config.yaml ':!evals/*/results/**' ':!tests/fixtures/parse-perf/**'`: only the allowed historical records `tests/evals/agent_test/test_report.py` (sample report data of a recorded run) and `src/biz/dfch/specmgr/general/data/general_reference_graph.md:571` (the dated §4.3 amendment of 2026-10-15; the new 3.14.11 amendment of Task 120.145 is not a hit). (b) `git grep -nE '"3\.13"|python:3\.13|3\.13 is enough' -- .github evals src tests ':!evals/*/results/**' ':!tests/fixtures/parse-perf/**'`: only the CI matrix line in `.github/workflows/ci.yml`, which keeps `"3.13"` next to `"3.14"`. The excluded paths are recorded eval results and the frozen parse-perf corpus (pinned by `tests/test_parse_perf_corpus.py`); none of them may be edited. Every docs/schema/MCP-docs/harness-bundle/coverage-badge drift step in CI is green on 3.14.11 (REQ-006). Met: checked 2026-12-26 after the Phase 150 rewording of `evals/c4-skills/README.md:111-112`: grep (a) gives only `general_reference_graph.md:571` and `tests/evals/agent_test/test_report.py:126`, grep (b) only `.github/workflows/ci.yml:36`; the drift steps of `build (3.14)` in run 51941661658 are green on 3.14.11, and again on b9b10a70 in pull-request run 51988448273 and `workflow_dispatch` run 51988479701.
- [x] ACC-008: `specmgr docs` on 3.13.13 and on 3.14.11 gives the same `docs/api/` content apart from the standard-library members that project classes inherit (`Exception.add_note`/`with_traceback`, `str` methods), whose signature and docstring differ by version (21 pages at refinement; recount in Task 110.130); no page lists `__annotate__`; `__getattr__`/`__dir__` of `biz.dfch.specmgr.general.models` stay listed; `biz.dfch.specmgr.general.models.paged_result.md` documents only the generic `PagedResult` (no `### PagedResult[...]` heading); version-independent synthetic unit tests in `tests/commands/test_docs.py` pin the filters (Task 110.110, Task 110.120) (REQ-007). Met: Task 110.130 result in Design Notes; checked again 2026-12-26: no page lists an `__annotate__` function (the only mention is the docstring text in `commands.docs.md`), `general.models.md` lists `__getattr__`/`__dir__`, `paged_result.md` has no `### PagedResult[` heading, `TestMemberFilters` in `tests/commands/test_docs.py`.

### Scope

#### Included

- `pyproject.toml` classifier (ruff `target-version` stays py311, derived from `requires-python`).
- `.python-version` to `3.14`.
- Every Python pin site in `.github/workflows/ci.yml` and `.github/workflows/commit-messages.yml` (the full list is in Task 120.110 and Task 120.120).
- The tests that pin the CI workflow text or the evals pins (Task 120.130).
- `evals/agent-test/` (container image and container Python) and `evals/c4-skills/` (harness Python pin).
- The docs generator (`commands/docs.py`): PEP 649 `__annotate__` and `PagedResult[...]` handling.
- Source docstrings, test docstrings and config comments that say "Python 3.13-pinned" or "3.13.13" (Task 120.140), and a dated amendment note in the reference-graph rulebook (Task 120.145).
- Test fixes for Python 3.14 behavior changes (PEP 649/749 annotations).
- Regeneration of `docs/api/`, `docs/GENERATED.md`, `docs/MCP.md`, the schemas, the harness bundle and `docs/coverage.svg` on 3.14.11.
- `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, the two evals READMEs, `CHANGELOG.md`.

#### Explicitly Out Of Scope

- A free-threaded (no-GIL) 3.14t runtime (see FEAT feat-187-list-feat-timeout).
- Dropping Python 3.11, 3.12 or 3.13.
- Editing recorded history: `evals/*/results/**`, the frozen corpus `tests/fixtures/parse-perf/**`, the sample report data in `tests/evals/agent_test/test_report.py`, and the existing dated amendments of the reference-graph rulebook.
- Moving the `publish.yml` release interpreter away from 3.11.
- A re-lock of `uv.lock`: `uv lock --check` passes and the `--frozen` sync works on 3.14.11 (verified at refinement).
- The pre-existing `embedding_model` test failure named in ACC-005.

### Dependencies

#### Depends On

- Python 3.14 wheels of the native dependencies, already in `uv.lock`: cp314 wheels for onnxruntime 1.30.0, pydantic-core, tokenizers (abi3), numpy 2.5.3, pillow 13.0.0, py-rust-stemmers 0.1.8 and mmh3. The 3.14 constraints come from the fastembed 0.9.1 metadata (`pillow>=12.0.0,<14.0`, `onnxruntime>=1.24.2`, `numpy>=2.3.0` for `python_full_version >= '3.14'`), and the lock meets all of them. The `pillow<14` cap is tracked separately in FEAT feat-232-dependabot-security-alerts.

### Design Notes

Earlier direction: FEAT feat-187-list-feat-timeout recorded "stay away from Py 3.14 for now" (maintainer, 2026-10-03). This feature supersedes that direction for the regular (GIL) interpreter only; the free-threaded runtime stays deferred.

Decision D1 (settled 2026-12-25 and refined 2026-12-26, see Decisions Made): Python 3.14 is the default. `.python-version` is `3.14`, not `3.14.11`: FEAT feat-277-agent-test changed it from `3.13.13` to `3.13` on purpose, so that a host or container with another patch release runs `uv run --frozen` without a managed-Python download. That reason still holds only in part: for a host or container with another 3.14 patch release, not for the oc-farm image (Python 3.13.5) feat-277 was made for; see the stated assumption below. Every exact pin (CI, the evals container, the c4-skills harness) is `3.14.11`, the same interpreter as GraphMgr. Option B (3.14 in the matrix and classifiers only) was rejected.

Stated assumption on the D1 reason (post-implementation review, Phase 160, G3): what still holds is the general half of the feat-277 reason: a host or container with another 3.14 patch release (not 3.14.11) runs `uv run --frozen` without a managed-Python download, because `.python-version` names the minor only. What changed is the concrete case feat-277 was made for: the oc-farm image ships Python 3.13.5, which was "another patch release" of `3.13` but does not match `3.14` at all, so the minor-only `.python-version` no longer helps it. oc-farm keeps working only if its `run.env` sets `UV_PYTHON=/usr/bin/python3` and `UV_PYTHON_DOWNLOADS=never`: `UV_PYTHON` takes precedence over `.python-version`, and 3.13.5 meets `requires-python = ">=3.11"`. Source: FEAT feat-277-agent-test, Updates entry "2026-11-28 13:07:18.000Z - Phase 100 spike, third part" (the oc-farm owner decision of 2026-11-28), which records the `run.env` change as made in the LlmOps worktree `feat-11` on the oc-farm host and "not committed" at that time; `evals/agent-test/README.md` (Prerequisites, the OpenCode part) only says that LlmOps feat-11 is merged (oc-farm 0.2.0 or later), not that this change is part of it. The agent-test Claude Code container is consistent by construction: image `python:3.14.11-slim`, `UV_PYTHON=3.14` (`CONTAINER_UV_PYTHON`) and `UV_PYTHON_DOWNLOADS=never`. `tests/evals/agent_test/test_environment.py` ties the image to the CI docs pin and `CONTAINER_UV_PYTHON` to the image; `tests/test_ci_workflow_pins.py` ties every exact pin in the workflows to one value, and `tests/evals/test_pins_cache_report.py` ties the c4-skills `PYTHON_VERSION_PIN` to the CI docs pin (Phase 170). Stated assumption, not verified: (1) the `run.env` change landed with the merged LlmOps feat-11 and is in the oc-farm installed on the host (the installed tool is a copy and has it only after a reinstall); (2) no agent-test run (and no build of the agent-test image, which downloads Claude Code and the fastembed model) was made on the 3.14.11 image, and the OpenCode part on oc-farm was not run against this branch. A full agent-test run before the next release (SOP 98537416) checks both.

Findings of the 3.14.11 refinement runs (2026-12-26, throwaway environment):

- 3 test failures, all in `tests/feat-5-md-model-parser/test_walk_attributes.py`: its helper (line 42) reads `vars(klass).get("__annotations__", {})`, which is empty on 3.14 (PEP 649/749 lazy annotations). The fix is `inspect.get_annotations(klass)` (available since 3.10, same result on 3.11 to 3.13). `tests/general/models/test_summary.py:104` uses the same pattern and probably passes vacuously on 3.14. No `DeprecationWarning` with `-W default`.
- `specmgr docs` on 3.14.11: 24 `docs/api/` pages differ. Most are inherited standard-library members, whose signature and docstring differ by version (exception `add_note`/`with_traceback`, e.g. `add_note(self, object, /)` on 3.13.13 and `add_note(self, note, /)` on 3.14.11, in the `_paths`/`_errors` pages; rewrapped `str` method docstrings in `alias_type`). With both Phase 110 filters applied, 21 pages differ (second review: the 15 `*.tools._paths` pages, `general.tools._doc_paths`, `general.tools.delete`, `models.md._util`, `models.md.alias_type`, `svg.models.v1._errors`, `uc.models.v1.parser`). Two are content defects: (a) the module-level PEP 649 `__annotate__(format, /)` appears as a "Function" in `biz.dfch.specmgr.md` and `biz.dfch.specmgr.commands.schema.md`, because the function filter at `src/biz/dfch/specmgr/commands/docs.py:275` only checks `__module__`; (b) `biz.dfch.specmgr.general.models.paged_result.md` loses all 16 `### PagedResult[XxxSummary]` sections (about 7150 lines), because pydantic 2.13.4 on 3.14 no longer puts parametrized generics into the module globals (16 on 3.13.13, 0 on 3.14.11).
- `docs/GENERATED.md`, `docs/MCP.md`, every `*_schema.json` and the harness bundle are byte-identical on 3.14.11. Apart from the docstring edits of Task 120.140, their regeneration must be a no-op; an unexpected diff there is a finding.

Decision D2 (settled 2026-12-26, option 1 "none"): the docs generator skips pydantic's parametrized-generic copies, so `paged_result.md` documents only the generic `PagedResult`, on every version. Rationale: each of the 16 `### PagedResult[XxxSummary]` sections is byte-identical to the generic `### PagedResult` section except for its heading (the type parameter is not even substituted), so about 7150 duplicate lines go and nothing is lost. Likely mechanism of the 3.13/3.14 difference (not traced in pydantic step by step): on 3.13 the `-> PagedResult[XxxSummary]` return annotations of the `list_<d>` tools are evaluated at import time at module level, and pydantic then stores the parametrized class in the namespace of `PagedResult`'s own module, where `_get_classes` finds it; on 3.14 (PEP 649) annotations are evaluated lazily inside a function, so nothing is stored. Rejected: option 2 (none plus a short list of the 16 parametrizations, a new generator feature) and option 3 (emit all on every version, keeps the duplication and the dependency on pydantic internals). The tool signatures in the per-tool pages and in `docs/MCP.md` are unaffected.

D2 implementation (second review): the filter tests the `inspect.getmembers` key for `[`. A Python identifier cannot contain `[`, so such a key is never a source-level binding, only an injected global. On pydantic 2.13.4 under 3.11.15, 3.13.13 and 3.14.11 it selects exactly the same classes as a `__pydantic_generic_metadata__["origin"]` test (16, 16 and 0), but it keeps an explicitly named alias such as `IntPage = PagedResult[int]`, which the origin test would drop, and it does not depend on pydantic internals.

PEP 649/749 survey (second review): on 3.14.11 module globals gain `__annotate__` (a function, only in the 2 modules without `from __future__ import annotations`: `biz.dfch.specmgr` and `commands.schema`) and `__conditional_annotations__` (a `set`, never an `isfunction` match). `__annotate_func__` and `__annotations_cache__` exist only on classes, where the class-member filter (`not name.startswith("_")`) already drops them. The complete function exclusion set is therefore `{"__annotate__"}`. Do not widen it to every dunder name: `biz.dfch.specmgr.general.models` defines the PEP 562 module functions `__getattr__` and `__dir__`, which the docs list on every version.

Task 110.130 result (2026-12-26, both Phase 110 filters applied): `specmgr docs --output <tmp>` on 3.13.13 and on 3.14.11 writes the same 614 files under `api/` and a byte-identical `GENERATED.md`; 21 `api/` pages differ, and every difference is an inherited standard-library member (signature and docstring), no project member, no heading. The 21 pages: the 15 `biz.dfch.specmgr.<d>.tools._paths` pages (`dec`, `feat`, `gol`, `prb`, `qa`, `req`, `rsk`, `set`, `sop`, `svg`, `sysrs`, `tsk`, `txt`, `uc`, `vcr`; the `*NotFoundError` classes), `biz.dfch.specmgr.general.tools._doc_paths` (`DocNotFoundError`), `biz.dfch.specmgr.general.tools.delete` (`DeleteError`), `biz.dfch.specmgr.models.md._util` (`SchemaVersionNewerError`), `biz.dfch.specmgr.svg.models.v1._errors` (the eight `Svg*Error` classes) and `biz.dfch.specmgr.uc.models.v1.parser` (`UcParseError`) differ only in `Exception.add_note`/`with_traceback` (e.g. `add_note(self, object, /)` on 3.13.13, `add_note(self, note, /)` on 3.14.11, with a reworded docstring); `biz.dfch.specmgr.models.md.alias_type` (`AliasType`, a `StrEnum`) differs only in the rewrapped docstrings of 24 inherited `str` methods (`capitalize`, `center`, `encode`, `isalnum`, `isalpha`, `isdecimal`, `isdigit`, `isidentifier`, `islower`, `isnumeric`, `isspace`, `isupper`, `join`, `ljust`, `partition`, `removeprefix`, `removesuffix`, `rjust`, `rpartition`, `rsplit`, `split`, `splitlines`, `title`, `translate`). No page lists `__annotate__` on either version (on 3.14.11 `inspect.getmembers` of `biz.dfch.specmgr` and `commands.schema` does return it, so the filter is active there); `biz.dfch.specmgr.general.models` lists `__getattr__` and `__dir__` on both; `paged_result.md` has no `### PagedResult[...]` heading on either. Hence the drift pin stays necessary after Phase 110, for standard-library docstrings only (input for Task 140.100).

Order constraint: the pin switch, the pin tests, the evals pins, the docstring edits and the regeneration (Phase 120) must land in one commit, because the docs-drift steps and the Dockerfile-pin test fail on any state in between. The generator fix (Phase 110) comes first, so the docs are generated once.

AGENTS.md:2500 says the drift checks are pinned because "different Python versions generate different docstring formatting". That is too narrow: even patch releases differ (`str` docstrings, see the comment at `evals/agent-test/docker/Dockerfile:15-17`), and 3.14 changed content too until the Phase 110 fix. Task 140.100 corrects the text with the result of Task 110.130.

### Related Decisions

- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73 (doc generation, lint and tests enforced locally via pre-commit and in CI; the docs-drift interpreter pin).
- FEAT feat-277-agent-test (the `.python-version` minor-only precedent; the agent-test container pin).
- FEAT feat-240-full-corpus-lint and FEAT feat-218-in-tree-spec-artifact-parseability-gate (the pinned `lint-corpus` job and PR lint step).
- FEAT feat-187-list-feat-timeout (the earlier "stay away from Py 3.14" direction; the deferred 3.14t runtime).

### Task List

#### Phase 100: Decide and verify feasibility

- [x] Task 100.100: Settle D1 (Option A or B) with the maintainer and record it in Decisions Made. Done: Option A, refined 2026-12-26 (`.python-version` `3.14`).
- [x] Task 100.110: `uv python install 3.14.11`; `uv sync --frozen --all-extras --python 3.14.11`; `specmgr version`; `specmgr mcp --help`; record the result (ACC-001). Expected from refinement: all succeed, no re-lock needed. Done 2026-12-26: all succeed, `uv lock --check` green, no re-lock.
- [x] Task 100.120: Run `pytest -n auto -W default` on 3.14.11 and record every failure and every new `DeprecationWarning`. Expected from refinement: 3 failures in `test_walk_attributes.py`, no warnings. Done 2026-12-26: as expected, 3 failures in `test_walk_attributes.py`, no `DeprecationWarning`.
- [x] Task 100.130: Run `pytest -m embedding_model` on 3.13.13 and on 3.14.11 and record both baselines (ACC-005). Done 2026-12-26: 2 passed, 1 failed on both versions (the pre-existing failure named in ACC-005).

#### Phase 110: Version-independent fixes (on 3.13 pins, no pin change)

- [x] Task 110.100: Replace `vars(klass).get("__annotations__", {})` with `inspect.get_annotations(klass)` in `tests/feat-5-md-model-parser/test_walk_attributes.py:42` and in `tests/general/models/test_summary.py:104` (the latter so it guards something on 3.14). Green on 3.11, 3.13.13 and 3.14.11. Done 2026-12-26: green on 3.11.15, 3.13.13 and 3.14.11.
- [x] Task 110.110: Docs generator: exclude exactly the name `__annotate__` (an explicit set `{"__annotate__"}`, never every dunder name; see the PEP 649/749 survey in Design Notes) from `_get_functions` in `src/biz/dfch/specmgr/commands/docs.py` (near line 275). Synthetic unit test in `tests/commands/test_docs.py` that holds on all four matrix versions: a `types.ModuleType` with a function named `__annotate__` (dropped) and a `__getattr__` (kept), both with a matching `__module__`. Done 2026-12-26: the module constant `_EXCLUDED_FUNCTION_NAMES = frozenset({"__annotate__"})`; test `TestMemberFilters.test_get_functions_drops_annotate_and_keeps_pep562_getattr`.
- [x] Task 110.120: Implement D2 (option 1, settled): `_get_classes` in `commands/docs.py` skips every member whose `inspect.getmembers` key contains `[` (rationale in Design Notes). Synthetic unit test in `tests/commands/test_docs.py`: a `types.ModuleType` with a locally defined pydantic generic model plus an injected `"Model[int]"` global whose `__module__` is that module; only the generic is returned. Do not parametrize the real `PagedResult` at module level in a test module (on 3.14 that writes copies into the real `paged_result` globals and changes other tests in the same pytest-xdist worker), and do not rely on a page-level test alone (whether the copies exist depends on import order). Regenerate `docs/api/` on the current 3.13.13 pin, so this commit only carries the generator changes (expected: `paged_result.md` 7610 → 458 lines, the `__annotate__` filter a no-op on 3.13). Done 2026-12-26: `paged_result.md` 7610 → 458 lines; the only other `docs/api/` change is the new docstrings in `biz.dfch.specmgr.commands.docs.md`; tests `test_get_classes_drops_parametrized_generic_global` and `test_get_classes_keeps_explicitly_named_alias`.
- [x] Task 110.130: Generate `docs/api/` on 3.13.13 and on 3.14.11 into temporary directories and diff them; confirm the only differences are inherited standard-library members (signature and docstring, ACC-008), recount the pages (21 expected), and record the list in Design Notes. Done 2026-12-26: 21 pages, all inherited standard-library members; list in Design Notes ("Task 110.130 result").
- [x] Task 110.140: Record in Progress that no re-lock is needed (`uv lock --check` green; `--frozen` sync on every matrix version). Done 2026-12-26: see the Phase 110 entry in Updates.

#### Phase 120: Switch the default to 3.14 (one commit)

- [x] Task 120.100: `pyproject.toml`: add the classifier `Programming Language :: Python :: 3.14`; `.python-version`: `3.14`. Done 2026-12-26.
- [x] Task 120.110: `.github/workflows/ci.yml`: matrix `["3.11", "3.12", "3.13", "3.14"]`; every `if: matrix.python-version == '3.13'` to `'3.14'` (reuse lint :78, check_notice :88, the drift steps from :119, coverage-badge :324, PR lint :373/:399); the reuse spdx smoke step (:100) to `'3.11' || '3.14'`; every `--python 3.13.13` to `3.14.11`; the `plantuml-parser` job (:433, :440) and the `lint-corpus` job (:513, :517, :520) `python-version:` and `uv sync --python` to `3.14.11`; the comments at :77 and :87 ("so 3.13 is enough"), :115-118 (which say `.python-version` "only says `3.13`"), :143, :345-346 and :409. Line numbers are those at refinement; check them again. Done 2026-12-26: line numbers unchanged; the comment at :115 also notes that patch releases differ (wrapped onto a new line, so every later line moved down by one).
- [x] Task 120.120: `.github/workflows/commit-messages.yml`: `python-version` (:37) and `uv sync --python` (:43) to `3.14.11` (this file has no matrix and no `if:`). Done 2026-12-26.
- [x] Task 120.130: Update the tests that pin the workflow text and the evals pins: `tests/commands/test_lint.py:185,1568,1846,1850`, `tests/commands/test_harness_bundle.py:34` (module docstring) and `:398-399`, `tests/evals/agent_test/test_environment.py:203,209-216` (the regex `--python (3\.13\.\d+) specmgr docs`) and `tests/evals/agent_test/test_checks.py:746-754`. Done 2026-12-26; also the test names `test_ci_step_is_the_314_pinned_regenerate_plus_diff_pair` and `test_versions_need_python_3_14`. Extra site: the c4-skills version-tuple golden in `tests/evals/test_pins_cache_report.py` (`PYTHON_VERSION_PIN` is part of the tuple), recomputed to `500df08a…4558`.
- [x] Task 120.140: Edit the "Python 3.13-pinned" / "3.13.13" / "3.11/3.12/3.13" text to the new values in `src/biz/dfch/specmgr/server.py:186`, `src/biz/dfch/specmgr/general/resources/harness_bundle.py:19`, `src/biz/dfch/specmgr/commands/harness_bundle.py:42`, the comment in `src/biz/dfch/specmgr/commands/docs.py:282-287` (line numbers before Phase 110, which edits the same file above it), its twin `tests/commands/test_docs.py:349` ("the CI matrix (3.11/3.12/3.13)"), `.pre-commit-config.yaml:195`, the module docstring of `tests/plantuml/test_reference_graph_subset.py:55`, and `evals/c4-skills/README.md:116` ("host Python 3.13.13" in its Pins section; in this commit, because ACC-007 runs at Task 120.180). Done 2026-12-26 (`commands/docs.py` and `test_docs.py` now say "3.11 to 3.14").
- [x] Task 120.145: Reference-graph rulebook `src/biz/dfch/specmgr/general/data/general_reference_graph.md` (frozen, served as `specmgr://reference-graph`): leave the dated §4.3 amendment of 2026-10-15 (line 571, "single pinned Python 3.13.13") unchanged and append a new dated note after it in the rulebook's convention, in bold: `**§4.3 amended YYYY-MM-DD (feat-338-python-3-14 Phase 120, REQ-006):**`, saying that the `plantuml-parser` job pins Python 3.14.11, mirroring the docs-drift pin. Check that `tests/general/resources/test_reference_graph.py` still passes (its pinned strings do not include the version). Done 2026-12-26: `**§4.3 amended 2026-12-26 (feat-338-python-3-14 Phase 120, REQ-006):**`; `test_reference_graph.py` green.
- [x] Task 120.150: `evals/agent-test/`: `docker/Dockerfile:18` to `FROM python:3.14.11-slim` (it must equal the CI docs pin) and its comment at :15-17; `agent_test/config.py:105` `CONTAINER_UV_PYTHON` to `"3.14"`; `agent_test/checks.py:26,1035`. Add a test to `tests/evals/agent_test/test_environment.py` that `CONTAINER_UV_PYTHON` equals the major.minor of the Dockerfile `FROM python:X.Y.Z-slim` version, so the two cannot drift apart. Done 2026-12-26: new test `test_container_uv_python_is_the_minor_version_of_the_image`.
- [x] Task 120.160: `evals/c4-skills/`: `c4_skills/pins.py:170` `PYTHON_VERSION_PIN` to `"3.14.11"`; check that `preflight.py:251` accepts the harness Python after the `.python-version` change, and run the c4-skills preflight once. Done 2026-12-26: the preflight records `python` `3.14.11` and reports no harness-python problem (its other problems are host-only: no vLLM, jq 1.8.1, missing images); its scratch `results/preflight.json` was removed.
- [x] Task 120.170: Regenerate on 3.14.11: `specmgr docs` (`docs/api/`, `docs/GENERATED.md`), `specmgr mcp-docs`, `specmgr schema` (all types), `specmgr harness-bundle`, and `docs/coverage.svg` (`specmgr coverage-badge` after `pytest`). Expect diffs only in `docs/api/` (standard-library docstring formatting and the Task 120.140 edits) and in `docs/coverage.svg`; explain any other diff before committing. Done 2026-12-26: 24 `docs/api/` pages differ, the 21 standard-library pages of Task 110.130 plus the 3 pages of the Task 120.140 docstrings (`server`, `commands.harness_bundle`, `general.resources.harness_bundle`); `GENERATED.md`, `MCP.md`, the schemas, the harness bundle and `coverage.svg` (99 %) unchanged.
- [x] Task 120.180: Check ACC-007 with both `git grep` commands and commit Tasks 120.100 to 120.170 together. Done 2026-12-26: both greps give exactly the allowed hits; the commit is made by the orchestrator.

#### Phase 130: Local environment and quality gate

- [x] Task 130.100: After the `.python-version` change, `uv sync --all-extras` rebuilds `.venv` on 3.14. The shared `.git/hooks` point at the main checkout's `.venv` (`INSTALL_PYTHON`); after the merge, rebuild that venv and run `uv run --frozen --all-extras pre-commit install` again from the main checkout if a hook fails (AGENTS.md, stale `INSTALL_PYTHON`). Record this in the pull request description. Done 2026-12-26: the worktree `.venv` stays on 3.14.11; the text for the pull request description is in the Phase 130 entry in Updates.
- [x] Task 130.110: Run every pre-commit hook and the full quality gate (ruff, vulture, reuse lint, check_notice, check_license_headers, pytest) on 3.14.11 and run pytest on 3.11 (ACC-002). Done 2026-12-26: all green, see the Phase 130 entry in Updates.

#### Phase 140: Documentation

- [x] Task 140.100: `AGENTS.md`: Project Shape (about 1883-1884, tested versions and dev default `3.14`), "Using a different Python version" (about 1983), the harness-bundle CI parity step (about 2446), CI / Release (about 2496-2504: matrix, the 3.14.11 drift pin, the reuse/notice/spdx conditions), the polling note (about 2522, "3.11/3.12/3.13 matrix"); correct the drift-pin reason at about 2500 with the result of Task 110.130. Line numbers are those at refinement. Done 2026-12-26: line numbers unchanged; the drift-pin reason now names the inherited standard-library members (21 pages between 3.13.13 and 3.14.11) and the feat-338 generator filters.
- [x] Task 140.110: `README.md` (the badge at line 6 and the supported versions), `CONTRIBUTING.md:45`, `evals/agent-test/README.md:212,259`, `evals/c4-skills/README.md:56`; the SOP `SOP f772476e-16a3-498e-9002-6a93ade787f8` (status `draft`; "Python 3.13-pinned" at about :140, "the 3.13-pinned CI" at about :162), edited through `update(type="sop")`. Done 2026-12-26: README also gains a supported-versions sentence under Installation and the dev default/pin under Development; the SOP was edited with the generic `edit` tool (`type="sop"`) and gained an `## Updates` entry; `evals/c4-skills/README.md` also notes that the pin change invalidates the result cache.
- [x] Task 140.120: `CHANGELOG.md` `[Unreleased]`: Python 3.14 support, 3.14 as the default, the docs generator fix (D2 outcome). Done 2026-12-26: a Changed entry (support, default, pins, evals cache, developer note) and a Fixed entry (generator filters); the unreleased feat-240 and feat-277 entries point at the new pins.

#### Phase 150: Pull request and CI

- [x] Task 150.100: Open the pull request against `dev` and confirm every job is green. Done 2026-12-26: PR #341; after the fix 29968eac, "Lint and Test" run 51941661658 (build 3.11/3.12/3.13/3.14 and `plantuml-parser` green, `lint-corpus` skipped for a pull request), "Commit messages" run 51941661547 and CodeQL green.
- [x] Task 150.110: Start a manual `workflow_dispatch` run of "Lint and Test" on the feature branch and confirm it is green, including `lint-corpus` (ACC-004). Done 2026-12-26: run 51941656678 on 29968eac, all four builds, `plantuml-parser` and `lint-corpus` green.

#### Phase 160: Post-implementation review fixes

- [x] Task 160.100: Update the SYSRS assumption "3.11 through 3.13 are CI-tested" to 3.11 through 3.14, with an `## Updates` entry (G1).
- [x] Task 160.110: Record the D1 `.python-version` reason as a stated assumption (what holds, what changed for oc-farm, no agent-test run on 3.14.11) in Design Notes and Decisions Made, and fix the CHANGELOG parenthetical of the feat-277 entry (G3).
- [x] Task 160.120: Reword the CHANGELOG pin list so the `reuse lint`/`NOTICE` checks are not called pinned to 3.14.11 (D1).
- [x] Task 160.130: Rewrite Current Status for the end of Phase 160 (D2).
- [x] Task 160.140: Restore real time stamps in the Updates entries and the frontmatter `updated`, and drop the ordering notes (D3).
- [x] Task 160.150: Unify the CI parity step wording on "Python 3.14.11-pinned" in `src/`, `.pre-commit-config.yaml` and `ci.yml`, and regenerate the generated files (D4).
- [x] Task 160.160: Fix the `TestMemberFilters` docstring "Both tests" to three tests (D5).
- [x] Task 160.170: Fix the "active SOP" wording of Task 140.110; SOP f772476e is `draft` (D6).
- [x] Task 160.180: Move `test_ci_installs_the_314_pin_before_the_dependency_sync` to `tests/test_ci_workflow_pins.py` (S1).
- [x] Task 160.190: Drop the measured page count from the `AGENTS.md` drift-pin reason (S2).
- [x] Task 160.200: Explain the `Install Python 3.14.11 for the pinned drift checks` step and its order in `AGENTS.md` CI / Release (I1).
- [x] Task 160.210: Make the Dockerfile pin test regex version-independent and drop the redundant `FROM python:3.14` assertion (I2).
- [x] Task 160.220: Add a test that every exact `X.Y.Z` Python pin in `.github/workflows/*.yml` is the same value (I3).
- [x] Task 160.230: Add `--python 3.14.11` to the `::error::` regenerate hints of the CI drift steps (I4).
- [x] Task 160.240: Move the CHANGELOG developer note to `### Upgrade notes` (I5).
- [ ] Task 160.250: Push the final HEAD and confirm every PR check is green (G2) — orchestrator. Superseded by Task 170.200.

#### Phase 170: Merge dev and second-review fixes

- [x] Task 170.100: Record the merge of `origin/dev` (feat-331 line endings, 4e23744c and 30975777) into the branch, merge commit ae741f0b. Why: PR #341 was CONFLICTING/DIRTY against `dev`, so no `pull_request` run started on 1582658f or 4c82354c. What: the conflicts in `CHANGELOG.md` (resolved keeping both sides) and `docs/GENERATED.md`; the auto-merged files that both sides touched (`AGENTS.md`, `src/biz/dfch/specmgr/commands/docs.py`, `src/biz/dfch/specmgr/commands/harness_bundle.py`, `src/biz/dfch/specmgr/general/data/general_reference_graph.md`) checked to keep both changes; `docs/` regenerated on 3.14.11 (596 test files); full `pytest -n auto` on 3.14.11: 8481 passed.
- [x] Task 170.110: Qualify the D1 sentence "that reason still holds" in Design Notes: it holds for another 3.14 patch release only, not for the oc-farm image; point to the stated assumption (D1).
- [x] Task 170.120: Correct the citation of oc-farm's `UV_PYTHON=/usr/bin/python3`/`UV_PYTHON_DOWNLOADS=never` to FEAT feat-277-agent-test's Updates entry of 2026-11-28 13:07:18 (recorded there as not committed in LlmOps feat-11), and make "that `run.env` change landed with the merged LlmOps feat-11" an explicit part of the stated assumption; keep the Decisions Made entries consistent (D2).
- [x] Task 170.130: Rewrite Current Status for the end of Phase 170 (D3).
- [x] Task 170.140: Say accurately which test pins what: the Dockerfile against the CI docs pin `tests/evals/agent_test/test_environment.py`; the workflow pins among themselves `tests/test_ci_workflow_pins.py`; the c4-skills pin `tests/evals/test_pins_cache_report.py` (D4).
- [x] Task 170.150: `ci.yml` PR-lint comment: "Pinned to Python 3.14.11" (S1).
- [x] Task 170.160: Note in the CI-fix Updates entry that its test moved to `tests/test_ci_workflow_pins.py` in Phase 160 (S2).
- [x] Task 170.170: Harden the one-pin test of `tests/test_ci_workflow_pins.py`: `*.yml` and `*.yaml`, flow-list `python-version:` pins, `UV_PYTHON` pins, YAML comments ignored, the floor at the real count, synthetic matcher tests (I1).
- [x] Task 170.180: Tie the c4-skills `PYTHON_VERSION_PIN` to the CI docs pin with a test (I2).
- [x] Task 170.190: `AGENTS.md` CI / Release: what the `--python 3.14.11` regenerate hints do locally, and the `pytest --cov` prerequisite of the coverage-badge hint, which the hint itself now names (I3).
- [ ] Task 170.200: Push the final HEAD and confirm every PR check, including a manual `workflow_dispatch` run, is green — orchestrator. Superseded by Task 180.160.

#### Phase 180: Third-review fixes

- [x] Task 180.100: Reword the coverage-badge `::error::` hint in `ci.yml` so it does not claim to reproduce CI's input: it names the source-less local run of the `specmgr-coverage-badge` pre-commit hook (no `--python`), then `specmgr coverage-badge` (no `--python`, it only reads `.coverage`), and says a local run only approximates the coverage of the CI test run; `AGENTS.md` CI / Release says the same; `_EXPECTED_PIN_SITES` lowered to the new real count 46 (D1).
- [x] Task 180.110: Say in the `_EXPECTED_PIN_SITES` comment of `tests/test_ci_workflow_pins.py` that the constant is a floor: raise it when you add sites; a lower count means a site or a pattern was lost (D2).
- [x] Task 180.120: `AGENTS.md` CI / Release and the CHANGELOG `### Upgrade notes` feat-338 note: keep the main checkout's `.venv` on 3.14.11 with `uv sync --frozen --all-extras --python 3.14.11`, since the local `specmgr docs` hook runs on the interpreter of `.venv` and another 3.14 patch release gives other inherited stdlib docstrings than CI; the hook entries stay unchanged (I2).
- [x] Task 180.130: `scripts/check_generated_test_count.py` hints say `uv run --frozen --all-extras --python 3.14.11 specmgr docs`; `tests/test_check_generated_test_count.py` asserts that text (I3).
- [x] Task 180.140: `_strip_comment` docstring: an apostrophe in a plain scalar or shell text, or a backslash-escaped quote, can keep a trailing comment unstripped, which only errs toward failing (S2).
- [x] Task 180.150: Restore the maintainer's original wording of the Decisions Made entry "2026-12-26 06:32:06.104Z - D1 refined: .python-version is 3.14" (qualified in place by Phase 160/170) and record the qualification in a new, implementation-attributed Decisions Made entry that points back to it (I4).
- [x] Task 180.160: Push the final HEAD and confirm every PR check, including a manual `workflow_dispatch` run, is green — orchestrator. Done 2026-12-26: b9b10a70 pushed to PR #341 (MERGEABLE, CLEAN); pull-request "Lint and Test" run 51988448273 green (`lint-corpus` skipped for a pull request), "Commit messages" run 51988448250 green, CodeQL green, `workflow_dispatch` run 51988479701 green including `lint-corpus`.

## Progress

### Current Status

**As of 2026-12-26**: Implementation (Phases 100 to 150), three review rounds and their fixes (Phase 160, commit 4c82354c; Phase 170, commit 292a1b58; Phase 180, commit b9b10a70) are done, status `review`. `origin/dev` (feat-331 line endings) is merged into the branch (merge commit ae741f0b), which resolved the earlier conflict. PR #341 is open against `dev`, MERGEABLE (merge state CLEAN), and every check is green on HEAD b9b10a70: pull-request "Lint and Test" run 51988448273, "Commit messages" run 51988448250, CodeQL, and the manual `workflow_dispatch` run 51988479701 including `lint-corpus` (Task 180.160). ACC-001 to ACC-008 are met. Next: maintainer review and merge. After the merge: rebuild the main checkout's `.venv` with `uv sync --frozen --all-extras --python 3.14.11` (and run `uv run --frozen --all-extras pre-commit install` again from the main checkout if a hook fails), then the post-merge bookkeeping of SOP 1e6d965c.

Earlier: Phase 180 done (commit b9b10a70): the third-review fixes (Tasks 180.100 to 180.150); Task 180.160 done (push and CI).

Earlier: Phase 170 done (commit 292a1b58): `origin/dev` merged (ae741f0b) and the second-review fixes (Tasks 170.100 to 170.190); Task 170.200 is superseded by Task 180.160.

Earlier: Phase 160 done (commit 4c82354c): the post-implementation review fixes (Tasks 160.100 to 160.240); Task 160.250 is superseded by Task 170.200.

Earlier: Phase 150 done (commit 1582658f): pull request #341, CI green after the fix 29968eac (pull-request run 51941661658, "Commit messages" run 51941661547, `workflow_dispatch` run 51941656678 including `lint-corpus`); the cache-invalidation note in `evals/c4-skills/README.md` no longer names 3.13.13 (ACC-007).

Earlier: Phase 140 done (commit fbccbb31): `AGENTS.md`, `README.md` (badge included), `CONTRIBUTING.md`, both evals READMEs, SOP f772476e-16a3-498e-9002-6a93ade787f8 and `CHANGELOG.md` name 3.11 to 3.14 as supported, 3.14 as the dev default and 3.14.11 as the pinned interpreter (ACC-006). Next: Phase 150.

Earlier: Phase 130 done (commit 53366b00). On 3.14.11 every pre-commit-stage hook, the full quality gate and the `specmgr lint --all` corpus sweep are green; `pytest -n auto` is green on 3.14.11 and on 3.11.15 (the local half of ACC-002). The post-merge instruction for the main checkout's hooks is ready for the pull request description (Phase 130 entry in Updates).

Earlier: Phase 120 done (commit 2357f99e): `.python-version` is `3.14`, every exact pin in CI and in the evals is `3.14.11`, the CI matrix has 3.14, the generated files are regenerated on 3.14.11, and both ACC-007 greps give exactly the allowed hits.

Earlier: Phase 110 done (commit 9c6a0942): the test helpers use `inspect.get_annotations`, the docs generator drops `__annotate__` and every member key containing `[` (D2), no re-lock is needed. Phase 100 done. Issue #338, worktree and branch `feat-338-python-3-14` exist. D1 is settled and refined (`.python-version` `3.14`, exact pins `3.14.11`, evals/c4-skills included). D2 is settled (option 1: no parametrized-generic sections). The feasibility runs on 3.14.11 confirm the refinement findings (no re-lock, 3 test failures in `test_walk_attributes.py`, no `DeprecationWarning`, the same `embedding_model` baseline as 3.13.13).

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-26T18:34:54.362Z - Final HEAD pushed, CI green

- Task 180.160: HEAD b9b10a70 ("fix(feat-338): Phase 180 - third-review fixes") is pushed to PR #341; the PR is MERGEABLE with merge state CLEAN (the `dev` merge ae741f0b resolved the earlier conflict).
- Pull-request "Lint and Test" run 51988448273: build 3.11/3.12/3.13/3.14 and `plantuml-parser` success, `lint-corpus` skipped (pull request). "Commit messages" run 51988448250: success. CodeQL: success.
- Manual `workflow_dispatch` "Lint and Test" run 51988479701 on b9b10a70: all four builds, `plantuml-parser` and `lint-corpus` success.
- ACC-002, ACC-004 and ACC-007 evidence updated to these runs; ACC-001 to ACC-008 stay met. Status stays `review`, awaiting maintainer review and merge.

#### 2026-12-26T18:05:33.193Z - Phase 180: third-review fixes

- D1 (Task 180.100): the coverage-badge `::error::` hint of `ci.yml` no longer names `--python 3.14.11`: it names the source-less local run of the `specmgr-coverage-badge` pre-commit hook, then `uv run --frozen --all-extras specmgr coverage-badge`, and says that a local run only approximates the coverage of the CI test run (CI's `.coverage` comes from the plain `uv run --frozen pytest` on the 3.14 patch release setup-uv provides; a local `.env` can enable tests CI skips). `specmgr coverage-badge` only reads `.coverage` through the `coverage` package and renders the SVG, so its interpreter does not matter; the CI step itself keeps `--python 3.14.11`. `AGENTS.md` CI / Release says the same. The pin count drops by 2: `_EXPECTED_PIN_SITES = 46` (`ci.yml` 44, 18 of them in the 18 `::error::` hints that name `--python`; `commit-messages.yml` 2), checked with `_exact_python_pins` over the workflows.
- D2, S2 (Tasks 180.110, 180.140): the `_EXPECTED_PIN_SITES` comment calls it a floor ("Raise it when you add sites; a lower count means a site or a pattern was lost"); the `_strip_comment` docstring names the apostrophe and escaped-quote limitation, which only errs toward failing. Task 170.170 already said "the floor at the real count", so it is unchanged.
- I2 (Task 180.120): `AGENTS.md` CI / Release and the CHANGELOG `### Upgrade notes` feat-338 note say to keep the main checkout's `.venv` on 3.14.11 with `uv sync --frozen --all-extras --python 3.14.11`, since the `specmgr docs` hook runs on the interpreter of `.venv`; the hook entries are unchanged. Verified in a throwaway project with uv 0.13.17 (`.python-version` `3.14`, `.venv` on the system 3.14.4): the pinned sync prints `Removed virtual environment at: .venv` / `Creating virtual environment at: .venv` and leaves `.venv` on 3.14.11; a later plain `uv sync --frozen --all-extras` and a plain `uv run` keep 3.14.11.
- I3 (Task 180.130): both hints of `scripts/check_generated_test_count.py` say `uv run --frozen --all-extras --python 3.14.11 specmgr docs`; `tests/test_check_generated_test_count.py` asserts that text for both messages.
- I4 (Task 180.150): the maintainer's Decisions Made entry of 2026-12-26 06:32:06.104Z (D1 refined) is restored byte-identical to 1582658f (checked with `diff` over every maintainer entry); the qualification is the new, implementation-attributed entry of 2026-12-26T18:05:33.193Z. No other maintainer-attributed entry was edited in Phase 160/170 (the 14:18:20.849Z entry is implementation-attributed and stays).
- Gate: `ruff format --check`, `ruff check`, `vulture src/ whitelist.py --min-confidence 60`, `check_license_headers.py` (1416 files), `reuse lint` (3669/3669), YAML parse of the three workflows, `check_generated_test_count.py` green; full `pytest -n auto` on 3.14.11: 8485 passed, 18 skipped; on 3.11.15 `tests/test_ci_workflow_pins.py tests/evals tests/commands tests/test_check_generated_test_count.py`: 1286 passed, 2 skipped; `specmgr docs`/`mcp-docs` with `--python 3.14.11`: no diff; both ACC-007 greps give only the allowed hits; `specmgr lint` on this plan green; `pre-commit run --files` over the changed files green.

#### 2026-12-26T17:17:23.358Z - Phase 170: dev merged, second-review fixes

- Task 170.100: `origin/dev` (feat-331 line endings) merged in ae741f0b, because PR #341 was CONFLICTING/DIRTY and no `pull_request` run started on 1582658f or 4c82354c; conflicts in `CHANGELOG.md` (both sides kept) and `docs/GENERATED.md`, the files both sides touched (`AGENTS.md`, `commands/docs.py`, `commands/harness_bundle.py`, the reference-graph rulebook) keep both changes; regenerated on 3.14.11 (596 test files); `pytest -n auto` on 3.14.11: 8481 passed.
- D1, D2, D4 (Tasks 170.110, 170.120, 170.140): Design Notes qualify "that reason still holds" (another 3.14 patch release only) and point to the stated assumption; oc-farm's `UV_PYTHON=/usr/bin/python3`/`UV_PYTHON_DOWNLOADS=never` is now cited from FEAT feat-277-agent-test's Updates entry "2026-11-28 13:07:18.000Z - Phase 100 spike, third part" (checked: it says the change was made in the LlmOps worktree `feat-11`, "not committed"; `evals/agent-test/README.md:41` only says feat-11 is merged), and "the change landed with the merged feat-11 and is installed on the host" is part (1) of the stated assumption; which test ties which pin is stated per file. The Decisions Made entries of 2026-12-26T14:18:20.849Z and 2026-12-26 06:32:06.104Z and the Phase 160 Updates entry carry the corrected citation or a pointer to the qualification.
- D3 (Task 170.130): Current Status rewritten (manual run 51966133536 on 4c82354c green, checked with `gh run view`; no PR runs because of the conflict).
- S1, S2 (Tasks 170.150, 170.160): `ci.yml` PR-lint comment says 3.14.11; the CI-fix entry notes the move of its test.
- I1 (Task 170.170): `tests/test_ci_workflow_pins.py` reads `*.yml` and `*.yaml` and matches through `_exact_python_pins(line)`: scalar and flow-list `python-version:` pins (`["3.14.11"]`, `[ '3.14.11', "3.14.10" ]`), `UV_PYTHON:`/`UV_PYTHON=` pins quoted or not, `--python`, `uv python install`; YAML comments (whole comment lines, trailing `` #`` outside quotes) are ignored, so the two comment mentions at `ci.yml:59` and `:357` no longer count; the matrix minor versions, `publish.yml`'s `"3.11"`, `UV_PYTHON: 3.14` and `UV_PYTHON_DOWNLOADS` do not match. New `TestExactPythonPinMatcher` (3 tests, synthetic lines). Floor `_EXPECTED_PIN_SITES = 48` (one per match: `ci.yml` 46, 20 of them in the 19 `::error::` hints, `commit-messages.yml` 2). Mutation checks, each restored: `commit-messages.yml` `python-version: ["3.14.10"]` fails the test; a new `.yaml` with `UV_PYTHON: 3.14.10` fails it; a comment edit to `3.13.13` at `ci.yml:59` does not. The sample lines use 3.12.x, so the ACC-007 greps stay clean.
- I2 (Task 170.180): `tests/evals/test_pins_cache_report.py` `test_python_version_pin_is_the_ci_docs_pin` (next to the other c4-skills pin tests, which import `c4_skills.pins` through `tests/evals/conftest.py`); `PYTHON_VERSION_PIN = "3.14.10"` makes it (and the golden) fail, restored.
- I3 (Task 170.190): `AGENTS.md` CI / Release names the evals pin tests, says what the `--python 3.14.11` hints do locally and that `specmgr coverage-badge` needs a prior `pytest --cov=src` run; the coverage-badge `::error::` hint itself now names that run first. Verified in a throwaway project with uv 0.13.17: with `.venv` on 3.14.4 and `.python-version` `3.14`, `uv run --python 3.14.11 ...` prints `Removed virtual environment at: .venv` / `Creating virtual environment at: .venv`, runs on 3.14.11, and a later plain `uv run` stays on 3.14.11.
- Gate: `ruff format --check`, `ruff check`, `vulture src/ whitelist.py --min-confidence 60`, `check_license_headers.py` (1416 files), `reuse lint` (3669/3669), YAML parse of both workflows green; `pytest -n auto` on 3.14.11: 8485 passed, 18 skipped; touched tests on 3.11.15 (`tests/test_ci_workflow_pins.py tests/evals tests/commands`): 1282 passed, 2 skipped; `specmgr docs`/`mcp-docs`/`schema` (all and the 15 package copies)/`harness-bundle` with `--python 3.14.11`: no diff; ACC-007 (a) only `general_reference_graph.md:571` and `tests/evals/agent_test/test_report.py:126`, (b) only `.github/workflows/ci.yml:36`; `specmgr lint` on this plan: `linted=1 failed=0`; `pre-commit run --files` over the five changed files: every applicable hook passed (ruff format/check, reuse lint-file, license headers, test-file count, specmgr lint, pytest, coverage-badge), working tree unchanged.

#### 2026-12-26T14:18:20.849Z - Phase 160: post-implementation review fixes

- G1 (Task 160.100): SYSRS 8d752304-b076-4bad-89af-f8032158dd21, Assumptions and Dependencies, now says 3.11 through 3.14 are CI-tested (the only `3.13` in the document), edited with `edit(type="sysrs")`, plus an `## Updates` entry; its `version` stays `1.0.0`, the current `sysrs` schema version.
- G3 (Task 160.110): stated assumption in Design Notes and a Decisions Made entry (implementation, not maintainer): the minor-only `.python-version` still spares another 3.14 patch release a download, but the oc-farm image (3.13.5) no longer matches `3.14` and works only through its `run.env` `UV_PYTHON=/usr/bin/python3` (FEAT feat-277-agent-test, Design Notes; citation corrected in Phase 170 to that feature's Updates entry of 2026-11-28 13:07:18). The CHANGELOG parenthetical of the feat-277 entry says so. No agent-test run and no image build was made: building the image downloads Claude Code and the fastembed model (not offline), and the run needs a token and the oc-farm host.
- D1 (Task 160.120): the CHANGELOG pin list no longer calls the `reuse lint`/`NOTICE` checks pinned to 3.14.11; they run in the 3.14 matrix entry on its own interpreter, as `AGENTS.md` says.
- D2/D3 (Tasks 160.130/160.140): Current Status rewritten; the Updates entries of Phases 120, 130, 140 and the CI fix carry real times (the author times of 2357f99e, 53366b00, fbccbb31 in UTC, and 11:09:47Z for the CI fix, the time the fix was made), the ordering notes are gone, newest-first order holds.
- D4 (Task 160.150): "Python 3.14.11-pinned" in `server.py`, `general/resources/harness_bundle.py`, `commands/harness_bundle.py`, `.pre-commit-config.yaml` and the `ci.yml` comment, as in `AGENTS.md` and SOP f772476e (which already said 3.14.11 and is unchanged). Regenerated on 3.14.11: 3 `docs/api/` pages (those docstrings) and `docs/GENERATED.md` (593 test files, the new test module); `docs/MCP.md`, the schemas and the harness bundle unchanged; a second run gives no further diff.
- D5, D6 (Tasks 160.160/160.170): `TestMemberFilters` docstring says three tests; Task 140.110 no longer calls the `draft` SOP active.
- S1, I3 (Tasks 160.180/160.220): new `tests/test_ci_workflow_pins.py` with the moved install-before-sync test and a test that every exact `X.Y.Z` pin in `.github/workflows/*.yml` (`python-version:`, `--python`, `uv python install`) is one value (48 sites today; `publish.yml`'s `"3.11"` has no patch level and is not matched); a mutation of `commit-messages.yml` to 3.14.10 makes it fail. `import yaml` removed from `test_harness_bundle.py`.
- S2, I1 (Tasks 160.190/160.200): `AGENTS.md` CI / Release drops the page count and explains the 3.14.11 install step and why it precedes the sync.
- I2 (Task 160.210): the Dockerfile pin test reads any `X.Y.Z` docs pin; the `FROM python:3.14` assertion is removed, since the image is tied to the docs pin, the docs pin to every other pin (I3) and the harness-bundle pin to 3.14.11 (`test_harness_bundle.py`).
- I4 (Task 160.230): the 19 `::error::` regenerate hints of the docs, MCP-docs, harness-bundle, schema and coverage-badge steps say `uv run --frozen --all-extras --python 3.14.11 specmgr ...`; the local pre-commit hooks are unchanged.
- I5 (Task 160.240): the developer note (`uv sync`, `pre-commit install` from the main checkout) is under `### Upgrade notes`, with a pointer left under Changed.
- Gate: `ruff format --check`, `ruff check`, `vulture`, `check_license_headers.py`, `reuse lint` (3662/3662), YAML parse of `ci.yml` green; `pytest -n auto` on 3.14.11: 8399 passed, 18 skipped; the touched test files on 3.11.15: 326 passed; both ACC-007 greps give exactly the allowed hits.

#### 2026-12-26T12:01:44.095Z - Phase 150: pull request and CI

- Task 150.100: PR #341 (`feat-338-python-3-14` into `dev`). The first runs on 144489bf (pull request 51937302125, `workflow_dispatch` 51937304091) failed in `build (3.14)` only (no 3.14.11 interpreter, the other builds were cancelled; fixed by 29968eac, see the "CI fix" entry). On 29968eac: "Lint and Test" pull-request run 51941661658, build 3.11/3.12/3.13/3.14 and `plantuml-parser` success, `lint-corpus` skipped (pull request); in `build (3.14)` every docs/MCP-docs/harness-bundle/schema/coverage-badge drift step and the PR lint step passed on 3.14.11; "Commit messages" run 51941661547 and CodeQL success.
- Task 150.110: `workflow_dispatch` run 51941656678 of "Lint and Test" on `feat-338-python-3-14` (29968eac): all four builds, `plantuml-parser` and `lint-corpus` success.
- Acceptance criteria walk: ACC-001 to ACC-008 are met and ticked. For ACC-007, grep (a) first gave one hit beyond the allowed list: `evals/c4-skills/README.md:112` ("example 3.13.13 to 3.14.11, feat-338"), added in Phase 140 (commit fbccbb31), after the Task 120.180 check. The note was reworded (coordinator direction; the allowed list stays unchanged) to "a pin change (such as the feat-338 move to 3.14.11) invalidates every cached result"; after that, grep (a) gives only `general_reference_graph.md:571` and `tests/evals/agent_test/test_report.py:126`, and grep (b) only `.github/workflows/ci.yml:36`.

#### 2026-12-26T11:09:47.000Z - CI fix: Python 3.14.11 for the build job's drift steps

- Task 150.100 (in progress): in the first CI run of pull request #341 (run 51937302125) the `build (3.14)` step "Make sure `docs/` is correct" failed with `error: No interpreter found for Python 3.14.11 in managed installations or search path` and the hint that uv may require an update. Cause: setup-uv (uv 0.14.0) created the job's `.venv` from the runner's Python 3.14.4 (the image now ships `python3.14`), so 3.14.11 was not installed; and `uv sync --all-extras` installs the locked `uv` package (0.13.4, a dev dependency) into `.venv/bin`, which setup-uv put first on PATH, so every later step runs uv 0.13.4, whose embedded download list does not contain 3.14.11. With 3.13 the same step worked because uv 0.13.4 knows 3.13.13 and downloaded it. Automatic downloads are not disabled (no `UV_PYTHON_DOWNLOADS` or other uv setting in the job or the repository). The `plantuml-parser` and `lint-corpus` jobs are not affected: setup-uv itself creates their `.venv` with 3.14.11, before the sync.
- Fix (`.github/workflows/ci.yml`): a new `build` step "Install Python 3.14.11 for the pinned drift checks", gated `if: matrix.python-version == '3.14'`, runs `uv python install 3.14.11` directly after "Verify tools 1" and BEFORE "Install dependencies", so the uv of setup-uv downloads it; the later `uv run --frozen --all-extras --python 3.14.11 ...` calls (docs, mcp-docs, harness-bundle, the schema steps, coverage-badge, the pull-request lint) find it as a managed installation and recreate `.venv` on it, as before with 3.13.13. The matrix stays `["3.11", "3.12", "3.13", "3.14"]` (ACC-004) and the 3.14 entry's tests still run on the 3.14 that setup-uv provides (the sync keeps the existing 3.14.4 `.venv`).
- Pin: `tests/commands/test_harness_bundle.py` `test_ci_installs_the_314_pin_before_the_dependency_sync` (step name, gate, command, position before "Install dependencies", which comes before the first `--python 3.14.11` step) (moved to `tests/test_ci_workflow_pins.py` in Phase 160).
- Verified locally with uv 0.14.0 in a clean clone (`.venv` on the system Python 3.14.4, `UV_PYTHON=3.14`, empty `UV_PYTHON_INSTALL_DIR`): without the step the failing command gives exactly the CI error; `uv python install 3.14.11` with the venv's uv 0.13.4 fails with `No download found`; with the step before the sync, `uv run --frozen python -V` gives 3.14.4 and `uv run --frozen --all-extras --python 3.14.11 specmgr version` runs on 3.14.11.

#### 2026-12-26T10:51:41.000Z - Phase 140: documentation

- Task 140.100: `AGENTS.md` Project Shape (3.11–3.14 tested, dev default 3.14, exact pins 3.14.11), "Using a different Python version", the harness-bundle parity step, CI / Release (matrix 3.11/3.12/3.13/3.14, the 3.14 matrix entry with `--python 3.14.11` for the drift checks, coverage badge and PR lint, the 3.14.11 `plantuml-parser`/`lint-corpus`/`commit-messages.yml` pins, reuse/notice on 3.14, reuse spdx on 3.11 and 3.14) and the polling note. The drift-pin reason now follows Task 110.130: inherited standard-library members (signature and docstring) differ by version and even by patch release; they are the only version-dependent content after the generator filters.
- Task 140.110: `README.md` badge `3.11 | 3.12 | 3.13 | 3.14`, a supported-versions sentence under Installation, and the dev default and drift pin under Development; `CONTRIBUTING.md` prerequisites; `evals/agent-test/README.md` (image Python 3.14.11, `versions` check 3.14); `evals/c4-skills/README.md` (Python 3.14, preflight pin 3.14.11, and a note that a pin change invalidates the result cache). The SOP was edited with `edit(type="sop")` at Step 7 and in More Information, plus an `## Updates` entry. The connected MCP server is an older SpecMgr build: it wrote `version: 1.0.0` (an accepted `sop` version) and not the current `1.1.0`.
- Task 140.120: `CHANGELOG.md` `[Unreleased]`: a Changed entry for Python 3.14 (support, default, pins, evals cache invalidation, developer note after the merge) and a Fixed entry for the generator filters (D2); the unreleased feat-240 (`lint-corpus` Python) and feat-277 (`.python-version`) entries point at the new values.

#### 2026-12-26T10:47:41.000Z - Phase 130: local environment and quality gate

- Task 130.100: `.python-version` is `3.14`; `uv sync --frozen --all-extras` in the worktree changes nothing (`Checked 117 packages`), and `uv run --frozen --all-extras python -V` and `.venv/bin/python -V` give `Python 3.14.11`. The shared hooks (`git rev-parse --git-common-dir` = the main checkout's `.git`) `pre-commit`, `pre-push` and `commit-msg` all set `INSTALL_PYTHON=/home/user/src/biz.dfch.SpecMgr/.venv/bin/python3`, which is Python 3.13.13 with `pre_commit` installed; the hooks work for this branch, because pre-commit runs the local hooks through `uv run`, which uses the worktree `.venv`. Nothing in the main checkout or in `.git/hooks` is changed.
- Text for the pull request description: "After the merge: `.python-version` is now `3.14`. In the main checkout (`~/src/biz.dfch.SpecMgr`, branch `dev`) run `git pull`, then `uv sync --frozen --all-extras` (this rebuilds `.venv` on Python 3.14.11). The shared `.git/hooks/pre-commit`, `pre-push` and `commit-msg` point at `~/src/biz.dfch.SpecMgr/.venv/bin/python3` (`INSTALL_PYTHON`). If a hook then fails (for example `` `pre-commit` not found ``), run `uv run --frozen --all-extras pre-commit install` again from the main checkout. Do not repair the hooks from a worktree."
- Task 130.110 on 3.14.11: `uv run --frozen --all-extras pre-commit run --all-files`: all 31 pre-commit-stage hooks passed (ruff format/check, reuse lint-file, reuse lint, NOTICE, license headers, both vulture hooks, specmgr docs and its test-file count, mcp-docs, harness-bundle, schema and the 15 package copies, specmgr lint, pytest, coverage-badge), exit 0, working tree unchanged. The individual gate commands: `ruff format --check` (2739 files already formatted), `ruff check` (all checks passed), `vulture src/ whitelist.py --min-confidence 60`, `reuse lint` (3661/3661 files compliant), `python scripts/check_notice.py` (10 direct runtime dependencies), `python scripts/check_license_headers.py` (1410 files, no problem), all exit 0.
- `uv run --frozen --all-extras pytest -n auto` on 3.14.11: 8397 passed, 18 skipped, 21955 subtests passed. `/tmp/feat338-venv311/bin/python -m pytest -n auto` on 3.11.15: 8397 passed, 18 skipped, 21955 subtests passed (ACC-002, local half).
- Pre-check of the `lint-corpus` job: `SPECMGR_DOCS_DIR=docs SPECMGR_FEAT_DIR=.specmgr/feat uv run --frozen --all-extras specmgr lint --all` on 3.14.11: `linted=212 failed=0 skipped=0 layout=0`, exit 0 (4m37s). The pre-push and commit-msg hook stages were not run locally (the sweep is CI's job; the commit-msg hook runs at commit time).

#### 2026-12-26T10:24:00.000Z - Phase 120: default switched to 3.14

The worktree `.venv` is rebuilt with `uv sync --frozen --all-extras --python 3.14.11` (`uv run --frozen --all-extras python -V`: `Python 3.14.11`); `uv lock --check` green, `uv.lock` unchanged.

- Tasks 120.100 to 120.160: the pin sites as listed; the line numbers of the plan were still correct. One site the plan did not list: `tests/evals/test_pins_cache_report.py` pins the hash of the c4-skills version tuple, which includes `PYTHON_VERSION_PIN`; the golden is recomputed (`500df08a8bf6904f98f2486adb364eccfe079c65770cf6b7b502e1b6ab604558`, the old value kept in the comment). The remaining `3.13` text in `src/`/`tests/` is historical (Python 3.13 moved `pathlib.Path`, the fastembed import note, "Task 3.13" labels) and stays. The c4-skills preflight run records `python` `3.14.11` with no harness-python problem.
- Task 120.170: regenerated on 3.14.11. Diffs: 24 `docs/api/` pages (the 21 standard-library pages of Task 110.130 and the 3 pages that carry the Task 120.140 docstrings); `GENERATED.md`, `MCP.md`, every schema, the harness bundle and `docs/coverage.svg` unchanged. A second regeneration gives no further diff.
- Task 120.180: ACC-007 (a) hits only `general_reference_graph.md:571` and `tests/evals/agent_test/test_report.py:126`; (b) hits only `.github/workflows/ci.yml:36`.
- Quality gate: `ruff format --check`, `ruff check`, both `vulture` runs, `reuse lint`, `check_notice.py`, `check_license_headers.py` green; `pytest -n auto` on 3.14.11: 8397 passed, 18 skipped; on 3.11.15 (`/tmp/feat338-venv311`): 8397 passed, 18 skipped.

#### 2026-12-26T09:31:38.978Z - Phase 110: version-independent fixes

All 3.11/3.14.11 runs used throwaway environments (`/tmp/feat338-venv311`, `/tmp/feat338-venv314`) and called their binaries directly; the worktree `.venv` stays on 3.13.13 and no pin changed. Caution for Phase 120 and later: `uv run` with `UV_PROJECT_ENVIRONMENT` but without `--python` silently rebuilds such an environment on the `.python-version` interpreter.

- Task 110.100: `inspect.get_annotations(klass)` in `test_walk_attributes.py` and `test_summary.py`; the three target test files (49 tests) are green on 3.11.15, 3.13.13 and 3.14.11.
- Task 110.110/110.120: `commands/docs.py` gains `_EXCLUDED_FUNCTION_NAMES = frozenset({"__annotate__"})` for `_get_functions` and the `"[" not in name` filter in `_get_classes`. `tests/commands/test_docs.py` gains `TestMemberFilters` with three synthetic `types.ModuleType` tests: `__annotate__` dropped and `__getattr__` kept; an injected `Model[int]` global dropped; an explicitly named alias (`IntModel = Model[int]`) kept (the third test pins the reason the key test was chosen over the pydantic origin test). The real `PagedResult` is never parametrized. `specmgr docs` on 3.13.13: `paged_result.md` 7610 → 458 lines, `commands.docs.md` +10 lines (the new docstrings), `GENERATED.md` unchanged.
- Task 110.130: see "Task 110.130 result" in Design Notes (21 pages, all inherited standard-library members, `GENERATED.md` byte-identical).
- Task 110.140: `uv lock --check` is green (127 packages); `uv sync --frozen --all-extras` succeeds on 3.11.15, 3.12.13, 3.13.13 and 3.14.11. No re-lock is needed.
- Quality gate on 3.13.13: `ruff format --check`, `ruff check`, `vulture`, `check_license_headers.py` and the full `pytest -n auto` green; `pre-commit run --files` over the changed files green except `specmgr docs`, which fails only because the regenerated `docs/api/` pages are not staged yet (the hook diffs the working tree against the index; its diff is exactly the two intended pages); `docs/coverage.svg` unchanged.

#### 2026-12-26T09:26:39.531Z - Phase 100: feasibility verified on 3.14.11

All runs used a throwaway environment (`UV_PROJECT_ENVIRONMENT=/tmp/feat338-venv314`); the worktree `.venv` stays on 3.13.13 and no file other than this plan changed.

- Task 100.110 (ACC-001): `uv python install 3.14.11` succeeds; `uv sync --frozen --all-extras --python 3.14.11` into a fresh environment succeeds (exit 0); `specmgr version` prints `0.40.0`; `specmgr mcp --help` exits 0; `uv lock --check` is green, so no re-lock is needed.
- Task 100.120: `pytest -n auto -W default` on 3.14.11: 3 failed, 8390 passed, 18 skipped, 21955 subtests passed (428.6 s). The 3 failures are all in `tests/feat-5-md-model-parser/test_walk_attributes.py` (`test_walk_keeps_redeclared_attribute_at_its_original_position`, `test_walk_preserves_inherited_attribute_order`, `test_walk_visits_every_attribute_in_declaration_order`), as found at refinement (Task 110.100 fixes them). No `DeprecationWarning`. The warnings summary lists 9 `ResourceWarning`s (unclosed files and sockets in `tests/evals/agent_test/test_host.py`, `tests/evals/test_forwarder.py`, `tests/evals/test_sidecar.py`) and 1 `PytestCollectionWarning` (`TestSteps` in `vcr/models/v1/body.py`); the same four test files with `-W default` give the identical 10 warnings on 3.13.13, so none is new on 3.14.
- Task 100.130 (ACC-005): `pytest -m embedding_model` gives 2 passed, 1 failed on 3.13.13 and on 3.14.11; the failure on both is the pre-existing `test_similarity_real_backend.py::TestRealBackendSimilarity::test_exact_self_match_survives_min_score_one` (`np.float32(1.0) not less than 1.0`). The baseline is unchanged from refinement.

#### 2026-12-26 08:01:12.743Z - Second refinement applied

A narrow second feat-refiner review (D2 and the generator filters, the Phase 120 commit, the testability of ACC-005/007/008) was applied in full on maintainer direction. The `__annotate__` filter is now an exact name (excluding every dunder would have dropped the documented PEP 562 `__getattr__`/`__dir__`); the D2 filter tests for `[` in the member key; the regression tests are synthetic and version-independent; ACC-007 has a second grep for bare `3.13` pins and names its allowed hits by line; ACC-008 names the inherited standard-library members (signature and docstring) as the allowed difference; the missing sites (`test_harness_bundle.py:34`, `evals/c4-skills/README.md:116`, `ci.yml:77/87`, `test_docs.py:349`, the harness-file SOP) are added; a test ties `CONTAINER_UV_PYTHON` to the Dockerfile; the rulebook amendment label follows the rulebook's convention.

#### 2026-12-26 07:08:42.894Z - ACC-007 made passable

A run of the ACC-007 `git grep` against the worktree showed that it could not pass as written: it hit recorded eval results (`evals/*/results/**`), the frozen parse-perf corpus and sample report data, which must not change, and two files the plan did not list (`tests/plantuml/test_reference_graph_subset.py:55` and the reference-graph rulebook). ACC-007 now excludes the records and names the allowed historical hits; Task 120.140 covers the test docstring, and the new Task 120.145 appends a dated amendment to the frozen rulebook instead of rewriting its 2026-10-15 record.

#### 2026-12-26 06:56:32.731Z - D2 settled

The maintainer chose option 1 for D2: the docs generator documents no pydantic parametrized-generic copies.

#### 2026-12-26 06:32:06.104Z - Refinement applied

The feat-refiner review (2 errors, 8 gaps, 4 discrepancies, 6 improvements) was applied in full on maintainer direction: the missing pin sites and pin tests, the evals packages, the docs generator defects found on 3.14.11 (PEP 649 `__annotate__`, the lost `PagedResult[...]` sections), REQ-006/REQ-007 with ACC-007/ACC-008, a concrete ACC-005 with its pre-existing baseline failure, the manual `workflow_dispatch` run for `lint-corpus`, the corrected dependency citation, and a new phase order (version-independent fixes first, then the switch in one commit).

#### 2026-12-25 15:15:04.486Z - D1 settled

The maintainer chose Option A for D1: Python 3.14.11 becomes the default.

#### 2026-12-25 14:33:17.365Z - Created

Feature created from GitHub issue #338: support Python 3.14 with 3.14.11 as the reference release, the same version as biz.dfch.GraphMgr.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-26T18:05:33.193Z - Qualification of the D1 refinement moved out of the maintainer entry

Implementation (Phase 180, third-review finding I4), not a maintainer decision: Phases 160 and 170 had qualified the maintainer's entry "2026-12-26 06:32:06.104Z - D1 refined: .python-version is 3.14" in place; its original wording is restored, and the qualification is recorded here. The reason of FEAT feat-277-agent-test that the entry names (no managed-Python download on a host or container with another patch release) holds for another 3.14 patch release only, not for the oc-farm image; see the entry of 2026-12-26T14:18:20.849Z below and the stated assumption in Design Notes.

#### 2026-12-26T14:18:20.849Z - D1 reason restated as a stated assumption

Implementation (Phase 160, post-implementation review finding G3), not a maintainer decision: D1 keeps `.python-version` minor-only. Its reason now holds only for another 3.14 patch release; the oc-farm image (Python 3.13.5), the case feat-277 named, no longer matches `3.14` and works only through its own `UV_PYTHON=/usr/bin/python3` (FEAT feat-277-agent-test, Updates entry of 2026-11-28 13:07:18, which records that `run.env` change as not yet committed in LlmOps feat-11). This is recorded as an unverified assumption (that change landed with the merged LlmOps feat-11 and is installed on the oc-farm host; no agent-test run on the 3.14.11 image); details in Design Notes. Phase 170 corrected the citation and made the first part of the assumption explicit. The CHANGELOG parenthetical of the feat-277 entry says the same.

#### 2026-12-26 06:56:32.731Z - D2: no PagedResult[...] sections in the API docs

Maintainer, 2026-12-26, option 1 ("none"): `specmgr docs` skips pydantic's parametrized-generic copies, so `paged_result.md` documents only the generic `PagedResult` on every Python version. The 16 parametrized sections were byte-identical copies of the generic section apart from their headings. Rationale and rejected options in Design Notes.

#### 2026-12-26 06:32:06.104Z - evals/c4-skills moves to 3.14.11

Maintainer, 2026-12-26: `evals/c4-skills` is in scope; its harness Python pin (`PYTHON_VERSION_PIN`) moves to 3.14.11 together with the other pins, since its preflight would fail once `.python-version` changes.

#### 2026-12-26 06:32:06.104Z - D1 refined: .python-version is 3.14

Maintainer, 2026-12-26: `.python-version` is `3.14` (minor only), not `3.14.11`, which keeps the reason of FEAT feat-277-agent-test (no managed-Python download on a host or container with another patch release). Every exact pin in CI and in the evals is `3.14.11`. This refines the entry of 2026-12-25 below.

#### 2026-12-25 15:15:04.486Z - D1: Python 3.14.11 is the default

Option A (maintainer, 2026-12-25): `.python-version` becomes `3.14.11`, and the pinned interpreter of the docs-drift steps of `ci.yml` and of `commit-messages.yml` moves from 3.13.13 to 3.14.11, the same interpreter as GraphMgr. The generated docs are regenerated in the same change.

#### 2026-12-25 14:33:17.365Z - Keep the Python 3.11 floor

Python 3.14 is added, not substituted: `requires-python` stays `">=3.11"` so no consumer breaks. GraphMgr's upper bound `<3.15` is not copied, since SpecMgr is a published library.

### Related PRs / Commits

- GitHub issue #338
- PR #341: https://github.com/dfch/biz.dfch.SpecMgr/pull/341
