---
classification: null
created: '2026-12-23T11:56:52.876+01:00'
id: feat-327-all-extras-followups
status: review
type: feat
updated: '2026-12-24T18:56:39.276+01:00'
version: 1.0.0
---

# Feature: Follow-ups to the --all-extras hook rule

## Plan

### Overview

FEAT feat-325-hooks-all-extras (PR #325) made every local pre-commit hook run `uv run --frozen --all-extras`, so uv installs a tool that was added to an extra by itself, and pinned the rule with `tests/test_pre_commit_all_extras.py`. Its third review left findings that were already there before PR #325 or that harden the new test; they were collected in GitHub issue #327. This feature works through them: the remaining repository commands that run a tool from an extra without the flag (the `pre-commit` commands, two SOPs, `REUSE.toml`, the harness agents, outdated hints in the source), the remaining mentions of the old `unittest` runner, and the loopholes and convention items of the rule test.

The first item matters for the next release: the `[Unreleased]` CHANGELOG entry of PR #325 says the developer commands that run a tool from an extra use `--all-extras`, but `uv run --frozen pre-commit install` does not, and two other `[Unreleased]` entries (feat-297, feat-240) tell existing clones to run that command. `pre-commit` is in the `dev` extra, which already includes every other extra (`biz-dfch-specmgr[cli,mcp,test,similarity]`), so the flag costs nothing there.

### Requirements

- REQ-001: Every current instruction to run `pre-commit` through uv (the install and re-install instructions in `README.md`, `AGENTS.md`, `.pre-commit-config.yaml` and the two `[Unreleased]` CHANGELOG entries of feat-297 and feat-240, the call in `scripts/check-commit-messages.sh`, and the comment in `.github/workflows/commit-messages.yml` that names it) must use `uv run --frozen --all-extras`, so the `[Unreleased]` CHANGELOG entry of PR #325 is exact and the next release notes are consistent.
- REQ-002: The procedure steps of SOP 1e6d965c and SOP f772476e that run a tool from an extra, and the comment in `REUSE.toml`, must use `uv run --frozen --all-extras`; each SOP edit is recorded in its Updates section, and the `active` SOP 1e6d965c stays `active` (a correction of a command, not a change of the procedure).
- REQ-003: The harness agents `phase-implementer` and `phase-orchestrator` in the repository must name the phase-end commands with `uv run --frozen --all-extras` and run the tests with `pytest`, as the pre-commit hooks and CI do; the packaged harness bundle is regenerated.
- REQ-004: `commands/coverage_badge.py` must name the `pytest` command the pre-commit hook runs wherever it says how to produce the `.coverage` file (the module docstring, the command docstring and the missing-file hint), and the source docstrings that quote the vulture hook command must quote it as the pre-commit hook runs it.
- REQ-005: The rule test must reject a hook that undoes the install the rule relies on, and must not miss a uv call:
  - It parses every hook whose `language` takes a command: every language except `pygrep` and `fail`; a hook without a `language` key counts as a command hook.
  - In a command hook, any occurrence of the text `UV_NO_SYNC`, `UV_NO_PROJECT` or `UV_ISOLATED` in `entry` or `args` is rejected.
  - The options `--no-sync`, `--no-extra`, `--only-dev`, `--only-group`, `--no-group`, `--no-project`, `-s`/`--script` and `--gui-script` are rejected as forbidden.
  - The shell words that are `uv`/`uvx` (by their last path segment, in any position, in the outer split and in every `-c` script) and the raw `uv`/`uvx` words of the text are compared in both directions, so a uv word in a spelling that `shlex` resolves but the raw scan does not see (for example `u""v`) is rejected even when its call is correct, and a raw `uv` word that is no shell word of its own (for example glued as `true&&uv`) is rejected too.
  - Spellings that neither resolves (command substitution such as `$(printf u)v`, a script that calls uv internally) are a known limit, named in the test's module docstring.
- REQ-006: The rule test reads the options of a uv call from a closed allowlist (uv 0.13.4, the version `uv.lock` pins), and rejects the first option word that is not on it as an unknown uv option, so no option is skipped unread:
  - Before `run`, only uv's global options are allowed; after `run`, the global options, the required flags and the `uv run` options on the list (among them the flag `-m`/`--module`).
  - An option that takes a value consumes the next word; the `--opt=value` form consumes none. A `--` word ends uv's options, and the next word is the command. After an unknown option, the rest of that call up to the next shell operator word is skipped: its `uv`/`uvx` words are counted but start no call, so only the unknown-option message is given.
  - Every shell word whose last path segment is `uv`/`uvx` starts a call, wherever it stands (in the outer split and in every `-c` script), except a word consumed as the value of a uv option inside a call's option region (`--with uv`); so a call behind a script (`scripts/guard.sh uv run ...`), a call after a glued `;` (`true; uv run ...`) and a call after `python -m` (`python -m uv run ...`) are checked.
  - Shell options of `bash`/`sh` are the words that start with `-` or `+`, up to the first other word or `--`. The value options `-o`/`+o`, `-O`/`+O`, `--rcfile`, `--init-file`, and a short-option group ending in `o` or `O` (`-euo`) consume the next word. A `-c` script exists when a short-option word (one `-` or `+`, not `--`) contains `c`; the script is then the first non-option word after the options. `--norc` and `--rcfile` are long options and never mean `-c`.
  - Every rejection names the actual problem, and only that problem.
- REQ-007: `tests/test_pre_commit_all_extras.py` must follow `.specmgr/conventions.md`: every helper asserts its inputs (`entry` a `str`, `args` a `list` when present, so `args: null` or a string `args` fails with a clear assertion, not a `TypeError` or a per-character scan; a missing `language` key is allowed), has one `result` and Args/Returns in its docstring, and every test uses `sut` with an arrange-act-assert structure; the known-hooks test acts on a shared helper that returns the parsed uv calls of a hook from `entry` plus `args`, and asserts at least one call per known hook.
- REQ-008: The repository's documentation must not say the tests run with `unittest`: `CONTRIBUTING.md` lists no `unittest` prerequisite, and the CI/Release paragraph of `AGENTS.md` says CI runs the tests with `pytest`.

### Acceptance Criteria

- [ ] ACC-001: `grep` finds no `uv run --frozen pre-commit` without `--all-extras` in `README.md`, `AGENTS.md`, `.pre-commit-config.yaml`, `scripts/` or the `[Unreleased]` section of `CHANGELOG.md`; the released CHANGELOG sections, the DEC records and other feature plans are unchanged.
- [ ] ACC-002: `scripts/check-commit-messages.sh` runs `uv run --frozen --all-extras pre-commit run --hook-stage commit-msg`; in `tests/test_check_commit_messages.py` the fake `uv` compares the four words `run --frozen --all-extras pre-commit` and drops four, and the static assertion names the new command; the comment in `.github/workflows/commit-messages.yml` says the script runs pre-commit with `uv run --frozen --all-extras`; the whole test file passes.
- [ ] ACC-003: SOP 1e6d965c (the step at line 76) and SOP f772476e (the steps at lines 103, 118, 125 and both calls at line 131) name `uv run --frozen --all-extras`; each SOP has a new Updates entry, SOP 1e6d965c is still `active`, and both pass `specmgr lint`; the frozen corpus copies `tests/fixtures/parse-perf/sop-s-1.mdtxt` and `sop-m-1.mdtxt` are unchanged and `tests/test_parse_perf_corpus.py` passes; `REUSE.toml` line 6 names the flag and `reuse lint` passes.
- [ ] ACC-004: `.opencode/agent/phase-implementer.md` and `.opencode/agent/phase-orchestrator.md` name `uv run --frozen --all-extras` for ruff and vulture and `pytest` for the tests; `specmgr harness-bundle` regenerates `general_harness_bundle.json`, the `specmgr-harness-bundle` hook passes, and `tests/opencode/`, `tests/commands/test_harness_bundle.py` and `tests/general/resources/test_harness_bundle.py` pass.
- [ ] ACC-005: `commands/coverage_badge.py` names no `unittest` runner and no `coverage run` (module docstring, command docstring, hint), and its hint names `uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=`; the docstring in `commands/unused_code.py` quotes `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` as the pre-commit hook's command, and the docstring in `feat/tools/list_feat.py` names the same command with only the flag added (its wording, a record of a past check, is unchanged); `specmgr docs` regenerates `docs/api/` and the drift hook passes.
- [ ] ACC-006: The rule test rejects each of these hooks, with a message that names the cause: `uv run --frozen --all-extras --no-extra test pytest`, `uv run --frozen --all-extras --only-dev pytest`, `uv run --frozen --all-extras --only-group lint pytest`, `uv run --frozen --all-extras --no-project pytest`, `uv run --frozen --all-extras --script x.py`, `uv run --frozen --all-extras --color always --no-project pytest`, `uv run --frozen --all-extras --unknown-option pytest` (unknown option), `env UV_NO_SYNC=1 uv run --frozen --all-extras pytest`, `bash -c 'export UV_NO_SYNC=1; uv run --frozen --all-extras pytest'`, `bash -c 'UV_NO_SYNC=1; uv run --frozen --all-extras pytest'`, `A=1 UV_NO_PROJECT=1 uv run --frozen --all-extras pytest`, `u""v run --frozen --all-extras pytest` (rejected only by the count comparison), a `language: system` hook that hides `uv` from the raw scan, `bash -c 'true; uv run --frozen pytest'` and `scripts/guard.sh uv run --frozen pytest` (both for the missing `--all-extras`), `python -m uv run --frozen pytest` (missing `--all-extras`), `bash -c 'python3 -m uv run --no-sync pytest'` (missing `--frozen` and `--all-extras`, forbidden `--no-sync`), `env UV_ISOLATED=1 uv run --frozen --all-extras pytest` (the `UV_ISOLATED` text), `uv run --unknown --with uv pytest` with the single message `'uv run --unknown --with uv pytest': unknown uv option --unknown`, and `python -m uv --version` (rejected like `uv --version`: `--version` is on no list, so the message is `'uv --version': unknown uv option --version`; the orchestrator accepted this message as correct under the closed allowlist, and `--version`/`-V`/`-h`/`--help` are not added to it).
- [ ] ACC-007: The rule test accepts each of these hooks: `bash -e -c '<correct call>'`, `bash --norc -c '<correct call>'`, `bash -o pipefail -c '<correct call>'`, `bash -euo pipefail -c '<correct call>'`, `bash +e -c '<correct call>'`, `bash -c -e '<correct call>'`, `bash -c '.venv/bin/uv run --frozen --all-extras pytest'` (one call), `uv run --frozen --all-extras -- pytest`, `uv run --frozen --all-extras --with uv pytest` (one call), `bash -c 'true && uv run --frozen --all-extras pytest'`, `uv run -p 3.12 --frozen --all-extras pytest`, `uv run --python 3.12 --frozen --all-extras pytest`, `uv run --frozen --all-extras --with x pytest`, `uv run --frozen --all-extras --python=3.12 pytest`, `uv --directory . run --frozen --all-extras pytest`, `uv --color always run --frozen --all-extras pytest`, the real `specmgr-coverage-badge` hook (with `env -u NAME` and `SPECMGR_TESTS_NO_DOTENV=1`), a `language: pygrep` hook whose regex contains `uv` and `UV_NO_SYNC`, a `language: fail` hook whose message contains `uv`, and `uv run --frozen --all-extras -m pytest`. It rejects the same uv and shell spellings without `--all-extras`, each with a message that names `--all-extras` as missing and no other problem.
- [ ] ACC-008: Every existing accepted and rejected sample of the rule test keeps its result; the test passes on the repository's config, and a subtest that removes `--all-extras` from the second call of the real `specmgr-coverage-badge` hook's `entry` (a `bash -c` script with two calls) in memory finds a violation.
- [ ] ACC-009: `tests/test_pre_commit_all_extras.py` follows REQ-007: a hook with `args: null` and one with a string `args` fail with an assertion that names `args`; a hook without `language` is parsed; every helper has one `result` and Args/Returns; every test has `sut` and arrange-act-assert; the known-hooks test asserts at least one parsed call for each known hook, among them a `bash -c` hook (`specmgr-coverage-badge`) and the script-wrapped `specmgr-corpus-sweep`; the module docstring names the known limits of Task 140.140.
- [ ] ACC-010: `CONTRIBUTING.md` lists no `unittest` prerequisite, and the CI/Release paragraph of `AGENTS.md` says CI runs the tests with `pytest`.
- [ ] ACC-011: All pre-commit hooks, including the full test suite, pass on every commit; every check of the PR is final and passing on Python 3.11, 3.12 and 3.13 (polled with `gh pr checks`); the `[Unreleased]` CHANGELOG entry of PR #325 is exact, and the entry of this feature matches what landed.

### Scope

#### Included

- The `pre-commit` commands in `README.md` (lines 832, 855), `AGENTS.md` (lines 1854, 1938, 2019, 2029, 2084), `.pre-commit-config.yaml` (lines 4, 578) and the `[Unreleased]` section of `CHANGELOG.md` (lines 41, 93: the feat-297 and feat-240 entries).
- `scripts/check-commit-messages.sh` (line 40), `tests/test_check_commit_messages.py` (the fake `uv` at lines 52-59 and the static assertion at line 181), and the comment in `.github/workflows/commit-messages.yml` (lines 40-41).
- SOP 1e6d965c and SOP f772476e (edited with the specmgr `edit` tool), and the comment in `REUSE.toml`.
- The repository's harness agents `.opencode/agent/phase-implementer.md` and `phase-orchestrator.md`, and the regenerated harness bundle.
- `commands/coverage_badge.py` (lines 6, 11, 35, 143), the docstrings in `commands/unused_code.py` (line 10) and `feat/tools/list_feat.py` (line 101), with the regenerated `docs/api/`.
- `CONTRIBUTING.md` line 48 and the CI/Release paragraph of `AGENTS.md` (lines 2378-2380).
- `tests/test_pre_commit_all_extras.py`: the loopholes, the option allowlist, the rejection messages and the convention items.
- The `CHANGELOG.md` `[Unreleased]` entry of this feature.

#### Explicitly Out Of Scope

- Historical records that quote the plain command: released `CHANGELOG.md` sections, DEC records (`docs/dec/`, `docs/archive/`), the QA record `docs/qa/en/ae/aed61f42-*`, the TSK record `docs/tsk/en/1b/1b36c754-*`, other feature plans and session transcripts under `.specmgr/feat/`, the committed walkthrough record `tests/fixtures/uc-diagrams/buy-goods.sequence.walkthrough.md` (line 12), and the wall-time comparison in `AGENTS.md` line 1930 ("serial `coverage run -m unittest discover`"), which describes the past.
- Open records of other work, revised when that work is picked up: the `draft` TSK records `docs/tsk/en/60/602740af-*` (line 28) and `docs/tsk/en/69/699432f5-*` (line 20, "the full `unittest` suite").
- Mentions of the `unittest` framework, not the runner: the tests are `unittest.TestCase` classes run by `pytest`, so `.specmgr/conventions.md` (lines 354-356, "All tests must use the `unittest` framework, not `pytest`"), `tests/conftest.py` (line 95, a plain `python -m unittest` run) and SOP 98537416 (line 584, the "fake-`gh`-shim unittest suite") stay true and unchanged. REQ-008 is about the runner only.
- Frozen test data that must not change: the parse-perf corpus copies under `tests/fixtures/parse-perf/` (among them both SOPs, `sop-s-1.mdtxt` lines 103, 118, 125, 131 and `sop-m-1.mdtxt` line 76, and `dec-l-1`, `feat-l-1`, `tsk-m-1`), pinned byte for byte by `tests/test_parse_perf_corpus.py`; the eval fixtures `tests/evals/agent_test/fixtures/plan-dec.ndjson` and `real-mixed-calls.ndjson`; and the synthetic command strings in `tests/commands/test_lint.py` (lines 1673, 1689-1690).
- Commands that run only standard-library code: the eval runner (`evals/agent-test/run.py`, its README, and the docstrings of `agent_test/cli.py` line 6 and `agent_test/container_client.py` line 9; decided in feat-325), `evals/c4-skills/README.md` (lines 61-78; `evals/c4-skills/` imports only the standard library), and the usage line of `scripts/check_license_headers.py` (line 16); the hook runs that script with the flag for uniformity only.
- Commands that run after a full sync: the CI workflows (`uv sync --frozen --all-extras` first), the quote of CI's `plantuml-parser` command in the packaged `general/data/general_reference_graph.md` (line 556, accurate to `ci.yml` line 473), and the agent-test plan steps that run in the container after `uv sync --frozen --all-extras` (`agent_test/environment.py` line 690): `evals/agent-test/plans/cli.toml`, the quote in `evals/agent-test/README.md` line 523, and the tests that pin them (`tests/evals/agent_test/conftest.py` lines 227, 243, `test_plans.py` lines 493, 560, `test_shipped_plans.py` line 964).
- Usage examples for people who install the package, where the extras are chosen at install time (`biz-dfch-specmgr[cli]`): `cli.py` line 9 and `commands/mcp.py` line 14 (`uv run specmgr ...`).
- The docstring in `commands/docs.py` line 53, which states that the hook and `uv run --frozen ruff` use the same binary; it stays true.
- Copies of the `phase-implementer` and `phase-orchestrator` agents outside the repository (`~/.claude/agents/`, `~/docker/opencode/.config/opencode/agents/`): the owner's own host configuration.
- Removing stale local `models/adr/` cache folders in other checkouts: every agent finds and handles that itself.

### Dependencies

#### Depends On

- FEAT feat-325-hooks-all-extras: the rule, the rule test and the CHANGELOG entry this feature completes.

### Design Notes

`pre-commit install` with `--all-extras` writes the same `INSTALL_PYTHON` pointer (the checkout's `.venv` interpreter), so the hooks behave as before; in an unsynced checkout it installs every extra first. The "Commit messages" workflow syncs `--extra dev` before it runs `scripts/check-commit-messages.sh`, and `dev` already includes every other extra, so `--all-extras` installs nothing more there; the script uses `--all-extras` like every other command (decision recorded below).

The rule test (Phase 140) is built around one helper that returns the parsed uv calls of a hook from `entry` plus `args`; the checks and the known-hooks test both use it.

- Which hooks: every hook whose `language` is not `pygrep` or `fail` is parsed, whatever its raw text holds; a hook without `language` is parsed. A new command language is checked by default. `pygrep` and `fail` hooks hold a regex or a message, not a command, so none of the rules below applies to them.
- Counting: the shell words that are `uv`/`uvx` (last path segment, any position) and the raw `uv`/`uvx` words of the text must be equal in number. More raw words than shell words means a spelling the split does not understand (`true&&uv`, `uv` inside a quoted argument); more shell words than raw words means a spelling that hides `uv` from the raw scan (`u""v`). Both are rejected. The calls are a separate question (next bullet): a `uv` shell word in an argument position counts here but is no call, so `--with uv pytest` has two words on both sides and one call. The script word of a `bash -c`/`sh -c` call is consumed by the shell handling and split on its own; it is never scanned again as an outer word, so `bash -c '.venv/bin/uv ...'` counts one word.
- Undoing the install: any occurrence of `UV_NO_SYNC`, `UV_NO_PROJECT` or `UV_ISOLATED` in a command hook's `entry` or `args` is rejected, wherever it stands (assignment, `env`, `export`, glued to `;`). No hook needs these variables, so a plain text search is simpler and safer than detecting assignments; it also rejects `env -u UV_NO_SYNC uv run ...`, which would protect the install, and that false reject is accepted (no hook needs it either). Other assignments such as `SPECMGR_TESTS_NO_DOTENV=1` and `env -u NAME` play no role: detection of a uv call starts at the `uv` word.
- Where a call starts (owner decisions, 2026-12-23 and 2026-12-24): every `uv`/`uvx` shell word starts a call, in any position of the outer split and of every `-c` script (REQ-006), except a word consumed as the value of a uv option inside a call's option region (`--with uv`: the option takes it, so it is no new call). So a call behind a script (`scripts/pre_push_dev_only.sh uv run ...`), after a glued `;` (`true; uv run ...`), after `python -m` (`python -m uv run ...`, which runs the uv module installed in the venv), after a shell keyword or after `time`/`exec` is checked. A `uv` word used as another kind of argument (`echo uv`, `pip install uv`) is read as a call, with an imprecise message; that is a known limit. Since no position is special, the options of `env` play no role.
- uv options, a closed allowlist (uv 0.13.4, pinned in `uv.lock`; the `uv` on PATH may be newer):
  - Global options, before and after `run`: the flags `-q`/`--quiet`, `-v`/`--verbose`, `--no-progress`, `--offline`, `--no-config`, and the value options `--color`, `--directory`, `--project`, `--config-file`, `--cache-dir`.
  - Required flags after `run`: `--frozen`, `--all-extras`.
  - `uv run` flags after `run`: `-m`/`--module`.
  - `uv run` value options after `run`: `-p`/`--python`, `-w`/`--with`, `--with-editable`, `--with-requirements`, `--extra`, `--group`, `--package`, `--env-file`, `--index`, `-i`/`--index-url`, `--extra-index-url`, `-f`/`--find-links`.
  - Forbidden, named as forbidden: `--no-sync`, `--no-extra` (value), `--only-dev`, `--only-group` (value), `--no-group` (value), `--no-project`, `-s`/`--script`, `--gui-script`.
  - Reading stops at the first option word that is not on the allowlist, and only `unknown uv option <word>` is reported for that call, nothing about the flags after it; the rest of the call, up to the next shell operator word, is skipped (its `uv`/`uvx` words are counted for the count rule but start no call), so `uv run --unknown --with uv pytest` gives the unknown-option message only. A value option consumes the next word; the `--opt=value` form consumes none (`-p=3.12` is no supported form and is reported as unknown). A flag name in `=` form (`--frozen=x`) is reported as unknown and does not count as the required flag; a forbidden name in `=` form (`--no-extra=test`) is reported as forbidden. A forbidden option before `run` (`uv --no-sync run`) is named as forbidden, not as unknown. A `--` word ends the option region, and the next word is the command. Otherwise the option region ends at the first non-option word (the command). So no option is ever skipped unread, and `uv run --frozen --all-extras --color always --no-project pytest` is rejected for `--no-project`. Known false rejects: repeated short flags (`-qq`, `-vv`) and attached short values (`-p3.12`) are reported as unknown.
  - Accepted risk: `--directory` and `--project` accept any value, and the environment variable `UV_PROJECT` is not rejected, although a value that points to another project skips this project's extras. No hook uses them today; the risk is named in the module docstring.
- Shell options: after `bash`/`sh`, the shell options are the words that start with `-` or `+`, up to the first other word or a `--` word. The value options `-o`/`+o`, `-O`/`+O`, `--rcfile` and `--init-file`, and a short-option group ending in `o` or `O` (`-euo`, `-co`), consume the next word. A `-c` script exists when a short-option word (one `-` or `+`, never `--`) contains `c`; the script is then the first non-option word after the options (bash's own rule), so `bash -c -e 'cmd'`, `bash -o pipefail -c 'cmd'` and `bash -euo pipefail -c 'cmd'` all read `cmd`, and `--norc`/`--rcfile` never mean `-c`. After a `--` word, bash reads the next word as a script file, even `-c`; the test still treats a `-c` before `--` as a script and does not special-case `bash -- -c`, which never runs a command string (harmless over-checking, named in the module docstring). Without `-c`, the first non-option word is a script file name, and nothing is split.
- Messages: a rejection names exactly what is wrong, only the parts that apply: `missing [...]`, `forbidden [...]`, `unknown uv option ...`, `UV_NO_SYNC/UV_NO_PROJECT/UV_ISOLATED ...`, or the count mismatch. A call missing only `--all-extras` reads `missing ['--all-extras']`.

### Related Decisions

- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: enforce doc generation, lint and tests locally via pre-commit hooks, not just CI.
- DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c: REUSE compliance (feat-318), behind `REUSE.toml` and `reuse lint` (Task 110.120).

### Task List

#### Phase 100: pre-commit commands, CI text and the CHANGELOG

- [x] Task 100.100: Add `--all-extras` to the `pre-commit` commands in `README.md` (832, 855), `AGENTS.md` (1854, 1938, 2019, 2029, 2084), `.pre-commit-config.yaml` (4, 578) and the `[Unreleased]` CHANGELOG entries of feat-297 and feat-240 (lines 41, 93); keep the column alignment of the AGENTS.md command block.
- [x] Task 100.120: Update `scripts/check-commit-messages.sh` line 40; in `tests/test_check_commit_messages.py` the fake `uv` (line 55: compare the four words `run --frozen --all-extras pre-commit`; line 59: `shift 4`; the comment at lines 52-54) and the static assertion at line 181; and the comment in `.github/workflows/commit-messages.yml` (lines 40-41).
- [x] Task 100.130: Check the `[Unreleased]` entry of PR #325 against the result and add a short entry for this feature.
- [x] Task 100.140: `AGENTS.md` CI/Release paragraph (lines 2378-2380): say CI runs the tests with `pytest`, not `unittest`.

#### Phase 110: SOPs, REUSE.toml and CONTRIBUTING.md

- [x] Task 110.100: SOP 1e6d965c (`active`): add `--all-extras` to the `specmgr lint` step (line 76) with the specmgr `edit` tool; add an Updates entry that calls it a correction of the command, with the status left `active`, and that names the PR in which the accountable owner approves it (filled in at Task 150.130).
- [x] Task 110.110: SOP f772476e (`draft`): add `--all-extras` to the steps at lines 103, 118 and 125 and to both calls at line 131 with the specmgr `edit` tool (lines 103 and 118 hold the same text: use `replace_all=True` or a larger `old_str`); add an Updates entry.
- [x] Task 110.120: `REUSE.toml` line 6: "Check with `uv run --frozen --all-extras reuse lint`"; run `reuse lint`.
- [x] Task 110.130: `CONTRIBUTING.md` line 48: remove the `unittest` prerequisite.
- [x] Task 110.140: Run `specmgr lint` on both SOPs and `tests/test_parse_perf_corpus.py` (the frozen SOP copies are unchanged).

#### Phase 120: Harness agents

- [x] Task 120.100: `.opencode/agent/phase-implementer.md` lines 53-56: ruff and vulture with `uv run --frozen --all-extras`, the tests with `uv run --frozen --all-extras pytest -n auto`.
- [x] Task 120.110: `.opencode/agent/phase-orchestrator.md` lines 91-92: the same commands, and `pytest` in place of "the `unittest` suite".
- [x] Task 120.120: Follow SOP f772476e (add or change a harness file): regenerate the harness bundle with `uv run --frozen --all-extras specmgr harness-bundle`, then its gates; run `tests/opencode/`, `tests/commands/test_harness_bundle.py` and `tests/general/resources/test_harness_bundle.py`.

#### Phase 130: Source hints

- [x] Task 130.100: `commands/coverage_badge.py`: the module docstring (lines 6, 11), the command docstring (line 143) and the hint (line 35) name the hook's `pytest` command (`uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=`) instead of `coverage run -m unittest discover`.
- [x] Task 130.110: The docstring in `commands/unused_code.py` (line 10) quotes `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` as "the enforced pre-commit hook", not "hook/CI step" (CI runs vulture after a full sync, without the flag); in `feat/tools/list_feat.py` (line 101) only add the flag to the quoted command, since the sentence records a past check.
- [x] Task 130.120: Regenerate `docs/api/` and `docs/GENERATED.md` with `uv run --frozen --all-extras specmgr docs`.

#### Phase 140: Rule test hardening

- [x] Task 140.100: Add the shared helper that returns the parsed uv calls of a hook from `entry` plus `args`; parse every hook except `language: pygrep`/`fail` (a missing `language` is parsed); consume the `-c` script word; compare parsed calls and raw `uv`/`uvx` words in both directions (REQ-005).
- [x] Task 140.110: Reject the forbidden options and any `UV_NO_SYNC`/`UV_NO_PROJECT` text in command hooks; add the rejected samples of ACC-006 that need no allowlist (all except `--color always --no-project` and `--unknown-option`).
- [x] Task 140.120: Implement the closed option allowlist (global options before and after `run`, required flags, `uv run` value options, `--` as the end of the options, stop at the first unknown option, `--opt=value`), calls only in command position, and the shell option handling (`+` words, value options and groups ending in `o`/`O`, the script as the first non-option word after the options); name only the actual problem in each message; add the accepted and rejected samples of ACC-007 and the two ACC-006 samples `--color always --no-project` and `--unknown-option`.
- [x] Task 140.130: Conventions (REQ-007): input asserts on `entry` and `args`, one `result` per helper, Args/Returns docstrings, `sut` and arrange-act-assert in every test; the known-hooks test acts on the shared helper and asserts at least one call per known hook, with `specmgr-coverage-badge` (`bash -c`) and `specmgr-corpus-sweep` (behind a script) added to the known hooks (ACC-009).
- [x] Task 140.140: Name the known limits in the module docstring: spellings neither the split nor the raw scan resolves; a `uv` word inside a quoted argument (rejected by the count); the false reject of `env -u UV_NO_SYNC`; `-qq`, `-vv`, `-p3.12` and `-p=3.12` reported as unknown; `bash -- -c` over-checked; `--directory`/`--project` with another project accepted (risk); the allowlist checked against uv 0.13.4 (`uv.lock`), and options added to uv later rejected as unknown until the allowlist names them (ACC-009).
- [x] Task 140.150: Confirm every existing sample keeps its result, and add the subtest that removes `--all-extras` from one real hook's `entry` in memory and finds a violation (ACC-008).

#### Phase 150: Review and merge

- [x] Task 150.100: Run the full gate: ruff, vulture, `reuse lint`, `check_notice.py`, `check_license_headers.py`, `specmgr lint` on the changed documents, the full test suite, `uv run --frozen --all-extras pre-commit run --all-files`.
- [x] Task 150.110: Review with `/review-feature`; fix the findings in a new phase or record why not.
- [x] Task 150.120: Check the CHANGELOG entry of this feature against what landed.
- [x] Task 150.130: Merge `dev` into the branch if it moved; regenerate `docs/GENERATED.md` if the test count changed; open the PR against `dev`, with `Closes #327`.
- [ ] Task 150.135: Poll `gh pr checks <number>` (not `--watch`) until every check is final; fix a failure in a new phase (ACC-011).
- [ ] Task 150.140: After the merge, close out this plan to `done` (SOP 1e6d965c).

#### Phase 160: Review findings

- [x] Task 160.100: (G1) Drop the `-m` exception: every `uv`/`uvx` shell word starts a call except a uv option value, so `python -m uv run --frozen pytest` is checked like `uv run ...` (it was accepted, even with `--no-sync`, because `uv` is installed as a module in the venv). `python -m uv --version` is then rejected as not a `uv run` call, like `uv --version` (the test gives `unknown uv option --version`, as for `uv --version`, since `--version` is on no list; the orchestrator accepted this message as correct under the closed allowlist: the brief's expectation of "not a `uv run` call" was wrong).
- [x] Task 160.110: (D1) After an unknown uv option, skip the rest of that call up to the next shell operator word, so `uv run --unknown --with uv pytest` gives only the unknown-option message.
- [x] Task 160.120: (I1, I2) Allow `-m`/`--module` as a `uv run` flag; reject the text `UV_ISOLATED` like `UV_NO_SYNC`/`UV_NO_PROJECT`; name `UV_PROJECT` beside the `--directory`/`--project` risk in the known limits.
- [x] Task 160.130: (S1-S4) build `_without_all_extras` from the `_ALL_EXTRAS`/required-options constant (no duplicate constant, no hard-coded regex); move `_OptionRegion` to the other NamedTuples; add docstrings to the undocumented constants (`_CONFIG_PATH`, `_UV`, `_UVX`, `_END_OF_OPTIONS`, `_OPTION_PREFIX`, `_LONG_OPTION_PREFIX`, `_INLINE_VALUE_SEPARATOR`, `_SHELL_OPTION_PREFIXES`, `_SCRIPT_LETTER`, `_ALL_EXTRAS`, `_COUNT_HINT`, and any other); clean arrange-act-assert in the known-hooks test (no assert before the act step).
- [x] Task 160.140: (D2, D3) CHANGELOG feat-327 entry: name `--script`/`--gui-script` as running outside the project (not "undo the install"); limit the `unittest` sentence to the CI paragraph of `AGENTS.md`; reflect 160.100-160.120.
- [x] Task 160.150: Re-run the Phase 150 gate and record it.

## Progress

### Current Status

**As of 2026-12-24**: Phases 100 to 140 are committed (5936a960, 42be28ff, 1f61104a, 03474327, 22172739), and Phase 150's gate, CHANGELOG check and PR are done: PR #328 is open against `dev` (Closes #327), and CI was green on a7ad2c8d. Task 150.110 is done: the `/review-feature` review of 9d6a8d2d..a7ad2c8d recommended "merge after fixes", and its findings are fixed in Phase 160. Phase 160 (review findings) is complete, not yet committed. Open: Task 150.135 (poll the PR checks on the new head) and Task 150.140 (close-out after the merge). `dev` has not moved since the branch point 9d6a8d2d. The worktree `~/src/biz.dfch.SpecMgr.tree/feat-327-all-extras-followups` holds the branch `feat-327-all-extras-followups`.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-24 18:55:35.953+01:00 - Phase 160 complete

Addresses the findings of the `/review-feature` review of 9d6a8d2d..a7ad2c8d (G1, D1, D2, D3, I1, I2, S1-S4); the owner decided to fix all of them, and for G1 to drop the `-m` exception (Decisions Made).

- Task 160.100 (G1): the `-m` exception (`_MODULE_FLAG` and its skip in `_parse_words`) is removed; every `uv`/`uvx` shell word starts a call except a uv option value. New rejected samples: `python -m uv run --frozen pytest` gives `'uv run --frozen pytest': missing ['--all-extras']`; `bash -c 'python3 -m uv run --no-sync pytest'` gives `'uv run --no-sync pytest': missing ['--frozen', '--all-extras'], forbidden ['--no-sync']`. The former accepted sample `python -m uv --version` moved to the rejected samples. Deviation from the task text: it is rejected with `'uv --version': unknown uv option --version`, not with "not a `uv run` call": `uv --version` gives the same message, because `--version` is on no list of the allowlist, so it is read as an unknown option before the `run` check. The orchestrator accepted this message as correct under the closed allowlist (the brief's expectation of "not a `uv run` call" was wrong); `--version`, `-V`, `-h` and `--help` are not added to the allowlist.
- Task 160.110 (D1): after an unknown uv option (before or after `run`), `_read_uv_call` skips the rest of the call up to the next shell operator word; the `uv`/`uvx` words of the skipped words are counted (through `_parse_words`, so a `-c` script in it is counted too) but start no call. `uv run --unknown --with uv pytest` gives the single message `'uv run --unknown --with uv pytest': unknown uv option --unknown` (1 call, 2 uv shell words, 2 raw words).
- Task 160.120 (I1, I2): `_RUN_FLAGS` (`-m`, `--module`) is allowed after `run`; `uv run --frozen --all-extras -m pytest` is accepted, and without `--all-extras` it gives only `missing ['--all-extras']`. `UV_ISOLATED` is added to `_FORBIDDEN_TEXTS`: `env UV_ISOLATED=1 uv run --frozen --all-extras pytest` gives `UV_ISOLATED in the command: it skips the install the rule relies on; remove it`. The module docstring names `UV_PROJECT` beside the `--directory`/`--project` risk, drops the `-m` wording, describes the skip after an unknown option, and keeps the limit that a `uv` argument such as `echo uv`/`pip install uv` is read as a call with an imprecise message.
- Task 160.130 (S1-S4): `_ALL_EXTRAS` is defined once, before `_REQUIRED_OPTIONS = ("--frozen", _ALL_EXTRAS)`; `_without_all_extras` removes `f" {_ALL_EXTRAS}"` (no regex), and the expected message part is the constant `_MISSING_ALL_EXTRAS = f"missing {[_ALL_EXTRAS]}"`. `_OptionRegion` stands with the other NamedTuples. Every module constant has a docstring (`_CONFIG_PATH`, `_UV`, `_UVX`, `_END_OF_OPTIONS`, `_OPTION_PREFIX`, `_LONG_OPTION_PREFIX`, `_INLINE_VALUE_SEPARATOR`, `_ALL_EXTRAS`, `_RUN_FLAGS`, `_SHELL_OPTION_PREFIXES`, `_SCRIPT_LETTER`, `_COUNT_HINT`, `_MISSING_ALL_EXTRAS`); the docstrings of `_FORBIDDEN_FLAGS`, `_FORBIDDEN_TEXTS`, `_SHELL_OPERATORS` and `_UvOption.forbidden` say what they now cover. The known-hooks test acts once (a mapping of hook id to its number of parsed calls, `None` for a hook missing from the config) and asserts per hook in subtests afterwards.
- Task 160.140 (D2, D3): the feat-327 `### Fixed` entry of `CHANGELOG.md` names `--script`/`--gui-script` as running outside the project, says the CI paragraph of `AGENTS.md` names `pytest` and `CONTRIBUTING.md` no longer lists `unittest` (no longer "`AGENTS.md` ... no longer say"), and reflects Tasks 160.100-160.120 (calls after `python -m`, the skip after an unknown option, `UV_ISOLATED`).
- Task 160.150, every command with `uv run --frozen --all-extras`: `ruff format --check` (2700 files already formatted) and `ruff check` (All checks passed); `vulture src/ whitelist.py --min-confidence 60`: exit 0; `pytest -q tests/test_pre_commit_all_extras.py`: 12 passed, 129 subtests passed (every earlier sample keeps its result except `python -m uv --version`; the ACC-008 mutation test and every real hook pass); `pytest -q -n auto tests/commands/test_lint.py tests/test_license_headers.py tests/test_check_generated_test_count.py tests/test_check_commit_messages.py`: 195 passed, 413 subtests passed (`TestLintNoSweepOnCommitPath` green); full suite `pytest -n auto -q`: 8204 passed, 18 skipped, 20464 subtests passed; `specmgr lint` on this plan: `linted=1 failed=0 skipped=0 layout=0`, exit 0 (the first run failed: the task lines had the finding ids before the colon, `Task 160.100 (G1):`, which the `Task NNN.MMM: <description>` shape rejects; the ids now follow the colon); `git diff --stat`: only the test file, `CHANGELOG.md` and this plan; `git diff --stat .pre-commit-config.yaml`: empty. No test file added.

#### 2026-12-23 21:00:00.539+01:00 - PR #328 opened

- Task 150.130: PR #328 is opened against `dev`, with `Closes #327`. `dev` had not moved since the branch point 9d6a8d2d, so no merge and no regeneration of `docs/GENERATED.md` was needed. SOP 1e6d965c: the newest Updates entry ("Corrected the lint command") now names the approval "by the accountable owner in PR #328 (GitHub issue #327)", changed with the specmgr `edit` tool; status stays `active`.

#### 2026-12-23 20:57:08.939+01:00 - Phase 150 gate and CHANGELOG check

- Task 150.100, every command with `uv run --frozen --all-extras`: `ruff format --check` (2700 files already formatted) and `ruff check` (All checks passed); `vulture src/ whitelist.py --min-confidence 60`: exit 0; `reuse lint`: 3622 / 3622 files with copyright and license information, compliant; `python scripts/check_notice.py`: 10 direct runtime dependencies, all listed with their declared license; `python scripts/check_license_headers.py`: 1393 files checked, no problem; `specmgr lint` over `git diff --name-only 9d6a8d2d..HEAD -- docs .specmgr` (the two SOPs, this plan, and three `docs/api/` pages, which are skipped as non-domain files): `linted=3 failed=0 skipped=3 layout=0`, exit 0; `pytest -n auto --cov=src --cov-report= -q`: 8204 passed, 18 skipped, 20458 subtests passed, exit 0; `pre-commit run --all-files`: all 31 hooks Passed (among them `specmgr docs`, `specmgr harness-bundle`, every `specmgr schema` hook, `specmgr lint`, `pytest` and `specmgr coverage-badge`), exit 0, no file modified by a hook. ACC-001 grep (`uv run --frozen pre-commit` over `README.md`, `AGENTS.md`, `.pre-commit-config.yaml`, `scripts/`, `.github/workflows/commit-messages.yml` and the `[Unreleased]` section of `CHANGELOG.md`): no hit. `specmgr docs` (610 module files) followed by `git status --short`: no drift (only the `CHANGELOG.md` change of Task 150.120).
- Task 150.120: the feat-327 `### Fixed` entry of `[Unreleased]` was written as planned in Phase 100 and is corrected to what landed: it now also names the vulture command quoted in the source docstrings, and describes the rule test as landed: every command hook (every `language` except `pygrep` and `fail`), every `uv`/`uvx` shell word read as a call wherever it stands (also behind a script or after `;`), except an option value and the word after `-m` (the Phase 140 owner decision, not command position), the closed allowlist of uv 0.13.4 (`uv.lock`) with an unknown option rejected, and the full forbidden set (`--no-sync`, `--no-extra`, `--only-dev`, `--only-group`, `--no-group`, `--no-project`, `--script`, `--gui-script`, and the text `UV_NO_SYNC`/`UV_NO_PROJECT`) in place of "and similar". Style and wrapping kept. The PR #325 entry is exact: `README.md`, `AGENTS.md` and `CONTRIBUTING.md` hold no `uv run --frozen <tool>` without `--all-extras` except the standard-library eval runner (`evals/agent-test/run.py`, out of scope by decision, its AGENTS.md line says so).

#### 2026-12-23 20:38:33.265+01:00 - Phase 140 complete

- Owner decision first: the command-position rule (REQ-006, Design Notes, Decisions Made) missed the real `specmgr-corpus-sweep` hook (its call stands behind a script, so ACC-009 could not hold) and calls after a glued `;`; the owner reversed it: every `uv`/`uvx` shell word starts a call, except an option value and the word after `-m`. REQ-006, the Design Notes, ACC-006 and ACC-007 are updated, and two decisions are recorded below.
- Task 140.100: `tests/test_pre_commit_all_extras.py` has one shared helper, `_hook_uv_calls(hook)` (on `_parse_hook`), that returns the parsed uv calls from `entry` plus `args`. Every hook except `language: pygrep`/`fail` is parsed, also a hook without `language` (the raw-count shortcut of feat-325 is gone). A `-c` script word is split on its own and not read again as an outer word. The raw `uv`/`uvx` words and the `uv`/`uvx` shell words (any position, option values and `-m` words included) are compared in both directions.
- Task 140.110: the forbidden options (`--no-sync`, `--no-extra`, `--only-dev`, `--only-group`, `--no-group`, `--no-project`, `-s`/`--script`, `--gui-script`) are named as forbidden, before or after `run`; any `UV_NO_SYNC`/`UV_NO_PROJECT` text in a command hook is rejected. The ACC-006 samples are in `_HOOKS_REJECTED_WITH_MESSAGES`, each with its exact message list.
- Task 140.120: the closed allowlist of uv 0.13.4 (`uv.lock`), read in two regions (before `run`: global options only; after `run`: also the required flags and the `uv run` value options), with `--` as the end of the options, `--opt=value`, and a stop at the first unknown option (only `unknown uv option <word>` is reported). Shell options: `-`/`+` words up to the first other word or `--`; `-o`/`+o`/`-O`/`+O`, `--rcfile`, `--init-file` and groups ending in `o`/`O` take the next word; a short word with `c` makes the first non-option word the script. Messages name only what applies (`missing [...]`, `forbidden [...]`, `unknown uv option ...`, the `UV_NO_*` text, the count). The accepted samples of ACC-007 and the rejected `--color always --no-project` and `--unknown-option` are added, plus the owner's samples (`bash -c 'true; uv run --frozen pytest'`, `scripts/guard.sh uv run --frozen pytest`, `python -m uv --version`) and the Q3 samples (`--frozen=x`, `--no-extra=test`, `uv --no-sync run`, an unknown option followed by a forbidden one). Every accepted sample with `--all-extras` is checked again with the flag removed: each call gives exactly `'<call>': missing ['--all-extras']` and nothing else.
- Task 140.130: `_hook_text` asserts `entry` a `str` and `args` a `list` of `str` (an `args: null` and a string `args` fail with an assertion that names `args`); every helper has one `result` and Args/Returns; every test has `sut` and arrange-act-assert. The known-hooks test acts on `_hook_uv_calls` and asserts at least one call for `reuse-lint-file`, `reuse-lint`, `vulture`, `pytest`, `specmgr-coverage-badge` (2 calls, `bash -c`) and `specmgr-corpus-sweep` (1 call, behind a script; referenced by id only, its command is read from the config).
- Task 140.140: the module docstring describes the reading rules and names the known limits: spellings neither the split nor the raw scan resolves; a `uv` word inside a quoted argument (count); the false reject of `env -u UV_NO_SYNC`; `-qq`, `-vv`, `-p3.12`, `-p=3.12` as unknown; `bash -- -c` over-checked; a `uv` argument other than an option value or after `-m` read as a call; `--directory`/`--project` (risk); the allowlist against uv 0.13.4 and later options rejected until listed.
- Task 140.150: every feat-325 sample keeps its result (9 accepted, 13 rejected; the dictionaries keep their names). The new test removes the second `--all-extras` from the real `specmgr-coverage-badge` hook's `entry` in a deep copy and gets exactly `["'uv run --frozen specmgr coverage-badge': missing ['--all-extras']"]`.
- Gate: `ruff format --check` (2700 files already formatted) and `ruff check` (All checks passed); `pytest -q tests/test_pre_commit_all_extras.py`: 12 passed, 123 subtests passed; `git diff --stat .pre-commit-config.yaml`: empty; `pytest -q -n auto tests/commands/test_lint.py tests/test_license_headers.py tests/test_check_generated_test_count.py`: 182 passed, 411 subtests passed (`TestLintNoSweepOnCommitPath` green); `pylint tests/test_pre_commit_all_extras.py` (advisory): 9.67/10, only `missing-function-docstring` on the test methods (the conventions forbid them). No test file added (the count stays 580).

#### 2026-12-23 20:04:29.254+01:00 - Phase 130 complete

- Task 130.100: `commands/coverage_badge.py`: the module docstring says the `.coverage` file is the one pytest-cov writes during the test run and says to run `uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=` (the command the pre-commit hook runs); the command docstring names the same command; the missing-file hint (a runtime string) names `uv run --frozen --all-extras pytest -n auto --cov=src --cov-report=` in place of the `coverage run -m unittest discover ...` line. No test asserts the hint text (`grep -rn "No .coverage file\|Run tests first\|coverage run" tests/`: no hit). The code that reads `.coverage` is unchanged.
- Task 130.110: `commands/unused_code.py` quotes `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` as "the enforced pre-commit hook" ("/CI step" removed; the line is rewrapped); `feat/tools/list_feat.py` line 101 only gains `--all-extras` in the quoted command, the sentence is unchanged.
- Task 130.120: `uv run --frozen --all-extras specmgr docs` (610 module files) run twice, the second run changes nothing; only the three pages of the touched modules change (`docs/api/biz.dfch.specmgr.commands.coverage_badge.md`, `...commands.unused_code.md`, `...feat.tools.list_feat.md`); `docs/GENERATED.md` is unchanged (no module list or test-file count changed).
- Gate: `ruff format --check` (2700 files already formatted) and `ruff check` (All checks passed); `vulture src/ whitelist.py --min-confidence 60`: exit 0; `grep -n "unittest\|coverage run"` over `coverage_badge.py`: no hit; `pytest -q -n auto tests/commands/ tests/feat/`: 755 passed, 2 skipped, 779 subtests passed; `git diff --stat`: only the three source files, their three `docs/api/` pages and this plan.

#### 2026-12-23 20:02:27.256+01:00 - Phase 120 complete

- Task 120.100: `.opencode/agent/phase-implementer.md` lines 53-56: `uv run --frozen --all-extras ruff format --check`, `uv run --frozen --all-extras ruff check`, `uv run --frozen --all-extras vulture src/ whitelist.py --min-confidence 60` and `uv run --frozen --all-extras pytest -n auto` (in place of `python -m unittest discover ...`); list style and indentation kept.
- Task 120.110: `.opencode/agent/phase-orchestrator.md` lines 91-94 (was 91-92): the same three commands with `--all-extras`, and `uv run --frozen --all-extras pytest -n auto` in place of "the `unittest` suite"; the parenthesis is rewrapped to one command per line so no inline code span breaks. The rest of both files holds no other `uv run --frozen ` command and no other `unittest` mention (the orchestrator's `"uv run*": allow` permission and its "`uv run` commands are allowed" prose name no command and are unchanged).
- Task 120.120: SOP f772476e followed: `uv run --frozen --all-extras specmgr harness-bundle` wrote 34 harness files (149514 bytes), exit 0; a second run changes nothing (`git diff --stat` identical: the two agent files and `general_harness_bundle.json`, 8 lines). No harness file is added or removed, so the count pin (`test_current_tree_enumerates_exactly_34_files`) stays unchanged. Gate 2: `pytest -q -n auto tests/opencode/ tests/commands/test_harness_bundle.py tests/general/resources/test_harness_bundle.py`: 169 passed, 293 subtests passed. Gate 3: `ruff format --check` (2700 files already formatted) and `ruff check` (All checks passed). The copies of the agents outside the repository are not touched.

#### 2026-12-23 19:59:39.504+01:00 - Phase 110 complete

- Task 110.100: SOP 1e6d965c (`active`), Step 5 (Validate the plan): the command is `uv run --frozen --all-extras specmgr lint .specmgr/feat/<id>/README.md`, changed with the specmgr `edit` tool; an Updates entry `2026-12-23 19:58:55.139+01:00 - Corrected the lint command` calls it a correction of the command, leaves the status `active` and names the approval "by the accountable owner in the pull request for GitHub issue #327" (the PR number is added at Task 150.130). `status` unchanged; `updated` bumped by the tool.
- Task 110.110: SOP f772476e (`draft`): `--all-extras` added to Step 2 and Step 4 (`specmgr harness-bundle`, one `edit` with `replace_all=True`), Step 5 (`pytest`) and both calls of Step 6 (`ruff format --check`, `ruff check`), with the specmgr `edit` tool; an Updates entry `2026-12-23T19:58:55.139+01:00 - Commands run with --all-extras` (the `T` form of the existing entry) is added. `status` stays `draft`.
- Task 110.120: `REUSE.toml` line 6 says "Check with `uv run --frozen --all-extras reuse lint`".
- Task 110.130: the line `Recommended:` with `unittest` is removed from the prerequisites list of `CONTRIBUTING.md` (section 3.1); the list stays valid.
- Task 110.140 and gate: `specmgr lint` on both SOPs: `linted=2 failed=0 skipped=0 layout=0`, exit 0; `pytest -q tests/test_parse_perf_corpus.py tests/test_repo_doc_layout.py`: 9 passed, 338 subtests passed (the frozen SOP copies under `tests/fixtures/parse-perf/` are unchanged); `reuse lint`: 3622 / 3622 files with copyright and license information, compliant; the grep for `uv run --frozen ` over both SOPs and `REUSE.toml` shows `--all-extras` on every targeted line (the one other hit is the new Updates entry of SOP 1e6d965c, which quotes the corrected command); `grep -n unittest CONTRIBUTING.md`: no hit; `git diff --stat`: only the four intended files plus this plan, `tests/fixtures/` untouched.

#### 2026-12-23 19:52:54.100+01:00 - Phase 100 complete

- Task 100.100: `--all-extras` added to the `pre-commit install` commands in `README.md` (the install block and the re-install paragraph), `AGENTS.md` (the Developer Commands block, column alignment kept; the `INSTALL_PYTHON` paragraph; the `check-commit-messages.sh` paragraph, both places; the pre-push paragraph), the `.pre-commit-config.yaml` header and the `specmgr-corpus-sweep` comment (comments only, no `entry` changed), and the two `[Unreleased]` CHANGELOG entries of feat-297 and feat-240; edited prose rewrapped, no inline code span broken. The released section (line 3453) is unchanged.
- Task 100.120: `scripts/check-commit-messages.sh` runs `uv run --frozen --all-extras pre-commit run --hook-stage commit-msg`; the fake `uv` in `tests/test_check_commit_messages.py` compares the four words `run --frozen --all-extras pre-commit` and drops four (comment updated), and the static assertion names the new command; the comment in `.github/workflows/commit-messages.yml` says the script runs pre-commit with `uv run --frozen --all-extras` and that `dev` already includes every other extra.
- Task 100.130: the PR #325 entry under `[Unreleased]` → `### Fixed` is now exact (README.md, AGENTS.md and CONTRIBUTING.md hold no `uv run --frozen <tool from an extra>` without the flag); a `### Fixed` entry for this feature (feat-327, issue #327) is added directly after it, describing the whole feature as planned (re-checked in Task 150.120).
- Task 100.140: the CI/Release paragraph of `AGENTS.md` says CI runs the tests with `pytest`/`pytest-xdist`, `-n auto`, not `unittest`.
- Gate: `ruff format --check` (2700 files already formatted) and `ruff check` (All checks passed); `pytest -q -n auto tests/test_check_commit_messages.py tests/test_pre_commit_all_extras.py tests/test_commit_msg_hook.py tests/commands/test_lint.py`: 183 passed, 479 subtests passed (the end-to-end tests of `test_check_commit_messages.py` ran, none skipped); ACC-001 grep over `README.md`, `AGENTS.md`, `.pre-commit-config.yaml`, `scripts/`, `.github/workflows/commit-messages.yml` and the `[Unreleased]` section: no hit; `git diff --stat`: only the seven intended files.

#### 2026-12-23 13:36:03.590+01:00 - Plan refined a third time

The third `/refine-feature` review found one error, three gaps, five discrepancies and nine improvements; all are applied. None changes the design; they correct text and state its edge cases.

- E1: the allowlist was labelled uv 0.12.1, a version this repository no longer uses; it is checked against uv 0.13.4, the version `uv.lock` pins (the options are the same).
- The counting rule now compares raw `uv` words with the shell words that are `uv`, in any position, and a call starts only in command position, so `--with uv pytest` is one call and no false reject.
- The shell rule is stated once, the same way in REQ-006 and the Design Notes: `+` words, `--`, groups ending in `o`/`O` (`bash -euo pipefail -c`), and `-c` only in a short-option word.
- Reading stops at the first unknown uv option; `--` ends uv's options; the remaining false rejects and the `--directory`/`--project` risk are known limits, checked by ACC-009.
- The out-of-scope list names the `unittest` framework mentions (`.specmgr/conventions.md`, `tests/conftest.py`, SOP 98537416), the open TSK records, the walkthrough record, all frozen corpus copies and line 125 of `sop-s-1.mdtxt`.
- Two ACC-006 samples moved from Task 140.110 to Task 140.120, which builds the allowlist they need.

#### 2026-12-23 13:16:16.972+01:00 - Plan refined a second time

The second `/refine-feature` review found two errors, six gaps, five discrepancies and eight improvements; all are applied.

- E1: Task 100.120 also changes the static assertion at line 181 of `tests/test_check_commit_messages.py`.
- E2: the option handling is now a closed allowlist; an unknown option is rejected, so a forbidden option after it is never skipped.
- D1: the task numbers of the first version are restored. Task 100.110 (measure the CI cost) was removed in the first refinement and its number stays a gap; the first refinement had wrongly renumbered 100.120 and 100.130 to 100.110 and 100.120.
- D5: the two `[Unreleased]` CHANGELOG lines of feat-297 and feat-240 are in scope, since they go into the same release notes.
- New: forbidden `-s`/`--script`, `--gui-script` and `--no-group`; Task 100.140 (AGENTS.md CI text); Task 150.135 (poll the PR checks); the SOP status rule; the out-of-scope places the review found, each with its reason.

#### 2026-12-23 13:00:51.145+01:00 - Plan refined

The first `/refine-feature` review found two errors (E1: the fake `uv` of `tests/test_check_commit_messages.py` compares three words at lines 55 and 59, not line 53; E2: the `dev` extra already includes every extra, so there was no CI cost to measure), seven gaps, six discrepancies and six improvements; all were applied. Task 100.110 (measure the CI cost) became a recorded decision. The four places the review listed for scope or out of scope (`cli.py`, `commands/mcp.py`, the usage line of `check_license_headers.py`, the quote in `general_reference_graph.md`) were checked: none needs the flag, so all are out of scope with their reasons. Issue #327 cites line numbers from before feat-322's header change (`coverage_badge.py:49`, `unused_code.py:24`, `list_feat.py:115`); this plan uses the current ones (35, 10, 101) and adds `AGENTS.md:2019`.

#### 2026-12-23 11:56:52.876+01:00 - Created

The plan was written from the checklist of GitHub issue #327, with every location checked against `dev` at 9d6a8d2d. The CHANGELOG item of the issue is part of Phase 100, not a separate fix.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-24 18:55:35.953+01:00 - Drop the -m exception (owner decision after review)

The `/review-feature` review of 9d6a8d2d..a7ad2c8d (finding G1) showed that the exception for the word after `-m` let a real call through: `python -m uv run --frozen pytest` runs the uv module installed in the venv, and was accepted even with `--no-sync`. The owner dropped the exception: every `uv`/`uvx` shell word starts a call, except the value of a uv option inside a call's option region (`--with uv`). `python -m uv --version` is now rejected like `uv --version` (`unknown uv option --version`). This supersedes the `-m` part of the entry of 2026-12-23 20:38 below; its option-value part stays.

#### 2026-12-23 20:38:33.265+01:00 - Every uv word starts a call, except option values and after -m (owner decision) (partly superseded)

Every shell word whose last path segment is `uv`/`uvx` starts a call, wherever it stands, in the outer split and in every `-c` script, except a word consumed as the value of a uv option inside a call's option region (`--with uv`) and the word directly after `-m` (`python -m uv`). This replaces the command-position rule, which missed the real `specmgr-corpus-sweep` hook and calls after a glued `;`. The count rule is unchanged. A misleading message for an exotic argument use of `uv` (`echo uv`) is accepted and named as a known limit. The `-m` part is superseded on 2026-12-24 by "Drop the -m exception (owner decision after review)".

#### 2026-12-23 20:38:33.265+01:00 - Minor parsing rules (owner decision)

(1) The `env` options `-u`/`--unset` and `-C`/`--chdir` take the next word, `--opt=value` none, other `-x` words are flags. Under the decision above no position is special, so the test needs no `env` handling, and none is implemented. (2) A flag name in `=` form (`--frozen=x`) is reported as an unknown uv option and does not count as the required flag; a forbidden name in `=` form (`--no-extra=test`) is reported as forbidden. (3) A forbidden option before `run` (`uv --no-sync run`) is named as forbidden, not as unknown.

#### 2026-12-23 13:36:03.590+01:00 - A uv call starts only in command position (superseded)

A `uv` word in an argument position (`--with uv`, `python -m uv`) is no call, so it is not checked as one and gives no misleading message. The count of `uv` words still covers every position, so a spelling the split does not understand is rejected. Superseded on 2026-12-23 20:38 by "Every uv word starts a call, except option values and after -m": the rule missed the `specmgr-corpus-sweep` hook behind a script and calls after a glued `;`, a shell keyword or `time`/`exec`.

#### 2026-12-23 13:36:03.590+01:00 - Reading stops at the first unknown uv option

For a call with an option not on the allowlist, only `unknown uv option <word>` is reported, nothing about the options after it, so a rejection names only the actual problem.

#### 2026-12-23 13:16:16.972+01:00 - Closed allowlist for uv options

The rule test accepts only the uv options on its closed allowlist and rejects every other option as unknown, instead of skipping options it does not know. This replaces the closed list of value options of the first refinement, under which a value option outside the list hid every option after it (a forbidden one included). A uv option added after 0.13.4 (the version `uv.lock` pins) is rejected until the allowlist names it.

#### 2026-12-23 13:16:16.972+01:00 - SOP 1e6d965c stays active

Adding `--all-extras` to one command of the `active` SOP 1e6d965c is a correction, not a change of the procedure, so the SOP stays `active`; its Updates entry says so.

#### 2026-12-23 13:16:16.972+01:00 - Unreleased CHANGELOG lines of other features are updated

The `[Unreleased]` entries of feat-297 and feat-240 tell existing clones to run `uv run --frozen pre-commit install`. They go into the same release notes as this feature, so they get the flag too; released sections stay unchanged.

#### 2026-12-23 13:00:51.145+01:00 - check-commit-messages.sh uses --all-extras

The "Commit messages" workflow syncs `--extra dev`, which already includes every other extra, so `--all-extras` costs nothing there. The script uses `--all-extras` like every other command, not `--extra dev`.

#### 2026-12-23 13:00:51.145+01:00 - UV_NO_SYNC and UV_NO_PROJECT rejected as text

The rule test rejects any occurrence of `UV_NO_SYNC` or `UV_NO_PROJECT` in a command hook, instead of detecting assignments. No hook needs them, and a text search also covers `export`, `env` and a word glued to `;`.

#### 2026-12-23 13:00:51.145+01:00 - Closed list of uv value options (superseded)

The rule test was to read uv options with a value from a closed list, and an option outside it was to fail safe. Superseded on 2026-12-23 13:16 by the closed allowlist for every uv option: an unknown value option read as a flag ended the option list, and a forbidden option after it went unseen.

#### 2026-12-23 11:56:52.876+01:00 - The CHANGELOG item goes with this feature

The `pre-commit install` overclaim in the `[Unreleased]` entry of PR #325 is fixed in Phase 100 of this feature, not as a separate change on `dev`. It has to land before the next release.

### Related PRs / Commits

- PR #325: the --all-extras hook rule (FEAT feat-325-hooks-all-extras).
- Issue #327: the checklist this plan implements.
