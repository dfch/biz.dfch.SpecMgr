---
classification: null
created: '2026-11-26T18:48:28.901+01:00'
id: feat-277-agent-test
status: progress
type: feat
updated: '2026-11-28T16:24:12.000+01:00'
version: 1.0.0
---

# Feature: Pre-Release Agent Acceptance Test of specmgr in a Container

## Plan

### Overview

Today a new specmgr version is tested by hand only after it is published to TestPyPI (SOP 98537416-0e6e-4a02-925f-974a17bfa10a, "Perform a release of biz.dfch.specmgr"). At that point the version is already tagged and on an index, so defects are found late. This feature adds a pre-release agent acceptance test: an agent tests all specmgr functions in an isolated container against a not-yet-released commit, before anything is published. Addresses GitHub issue #277. The requirements come from the interview QA aed61f42-d131-4188-ac58-66de3cfcf9b8; the question numbers in brackets (e.g. [QA 1.0030]) point into it.

The test has two parts. The Claude Code part (`claude -p` in a hardened container on the dev host) is the functional test of the whole surface. The OpenCode part (an oc-farm instance on `sys0`) only checks that the surface of the same commit is visible to OpenCode; it is the last phase and can be skipped. The plan was rewritten on 2026-11-28 from the results of the Phase 100 spike (see Updates and Decisions Made); the exploratory pass, the release diff and the outcome checks of the code-oriented prompts moved to follow-up features (Phase 400).

### Requirements

- REQ-001: The test runs specmgr from a clean checkout of a given commit or branch, cloned on the host with `git clone --no-local` from the local repository and started with `uv run --frozen --directory <checkout>`; no wheel is built, nothing is uploaded, and the container gets only the run directory [QA 0.0020, 0.0030, 0.0040, 9.0010].
- REQ-002: The functional test is driven by Claude Code, run headless with `claude -p` in its own container, authenticated with a subscription token from `claude setup-token` [QA 1.0010, 3.0030].
- REQ-003: The tested surface is read at run time from the server's registration and from the CLI help, and a coverage check fails the run if a registered tool, resource, resource template, prompt or CLI command was never exercised by the scripted pass [QA 1.0020, 1.0030].
- REQ-004: The test covers every MCP tool, every MCP resource, resource template and prompt, every CLI command and the harness install, and it proves that the optional features ran for real: the `similarity` extra, a real PlantUML backend, and the network transports `sse` and `streamable-http` in addition to stdio [QA 1.0020, 1.0070].
- REQ-005: The scripted test plan exercises, per whole-body domain, the full lifecycle, plus i18n variants, references and diagrams, and the error results that the DECs under Related Decisions define; a seed area runs first and creates the documents that the later areas use [QA 1.0040].
- REQ-006: Every result that the verdict uses is written to a results directory outside the mounted run directory as soon as it is known, so that nothing the agent does later can change it [QA 5.0010, 7.0020].
- REQ-007: The verdict comes from deterministic checks; the actual value of each step is taken from the transcript or from the runner's own captures, never from the agent's report, and a step passes only if its check passes and the agent reports a pass [QA 1.0060].
- REQ-008: Every run starts from an empty, isolated data directory, and every variable of the `_envregistry` of the checkout under test is set or unset by an explicit rule; a variable without a rule fails the run before the scripted pass [QA 5.0020].
- REQ-009: The OpenCode part launches one oc-farm instance on the commit under test and checks, without a model call, that the test MCP entry is connected and serves the commit's resources and prompts and that the installed commands, agents and skills are listed; it can be skipped with `--skip-opencode` [QA 1.0050, 1.0090, 3.0030, 3.0040].
- REQ-010: The Claude token is the only secret the harness passes into a container, and only into the Claude Code container; it is never a command-line argument, never in an image and never in a report or transcript, and a run fails if `ANTHROPIC_API_KEY` is set in the container [QA 6.0010, 9.0010].
- REQ-011: Claude Code runs with `--dangerously-skip-permissions`; the Claude Code container is the isolation boundary, with an egress allowlist and the hardening `--cap-drop ALL`, `--security-opt no-new-privileges` and memory, CPU and pids limits [QA 6.0020, 6.0030].
- REQ-012: The run produces a terminal pass/fail summary with a non-zero exit code on failure, a `report.md` and a `report.json`, the full `stream-json` transcripts, and a small run record that is committed to compare releases [QA 0.0050, 5.0030].
- REQ-013: Moved to a follow-up feature (Task 400.110): the surface diff against the last PyPI release [QA 1.0080].
- REQ-014: The test is started by hand with a repository-only harness, `uv run --frozen python evals/agent-test/run.py`, that is not part of the wheel and is never imported from `src/` [QA 0.0010, 4.0010, 7.0010, 7.0030].
- REQ-015: The harness can run a single area, streams live progress to the terminal, has no fixed time or cost limit, and records wall time and token usage [QA 2.0010, 2.0020, 4.0020].
- REQ-016: The Claude Code part works under rootless Docker on the dev host, with Python 3.13 in the container [QA 3.0010, 3.0020].
- REQ-017: The runner keeps the agent behind one interface, so another agent or model can replace Claude Code later without a redesign [QA 8.0010].
- REQ-018: The harness install is tested: the agent installs every file of the `specmgr://harness-bundle` of the server under test into an empty directory, and a deterministic check compares each file's `path` and `sha256` with the bundle [QA 1.0020, 1.0050].
- REQ-019: Every registered prompt is invoked by the agent itself, as the slash command `/mcp__<server>__<prompt>`, with arguments and pre-given answers from the plan; the expected outcome of a document prompt is checked, and the outcome checks of the code-oriented prompts are a follow-up (Task 400.120) [QA 1.0020, 1.0030].

### Acceptance Criteria

- [ ] ACC-001: The start command of REQ-014 with `--ref <commit>` clones exactly that commit into the run directory, starts specmgr from it inside the Claude Code container, and the report records the commit SHA, `specmgr://version` of the server under test and the container's Python version, which is 3.13 (REQ-001, REQ-016).
- [ ] ACC-002: `pyproject.toml` has no entry that names `evals/agent-test/`, nothing under `src/` imports the harness, `specmgr --help` shows no new command, and a wheel and an sdist built once by hand in Task 260.120 contain no `evals/agent-test/` file (REQ-014).
- [ ] ACC-003: The report lists every registered tool, resource, resource template, prompt and CLI command with its result; if one item is removed from the scripted plan, the coverage check fails the run and names that item (REQ-003, REQ-004).
- [ ] ACC-004: The scripted plan covers the lifecycle of all 14 whole-body domains, i18n for the 13 language-aware domains, references, diagrams and the error results of REQ-005; the report shows one result per step with expected and actual values; at the end of the scripted pass the seed set still exists and parses, no parse-failure fixture is left in the data directory, `specmgr lint --all` passes over the English documents, and every language variant parses through the server (REQ-005, REQ-007).
- [ ] ACC-005: A run against a commit with a deliberately injected defect fails and the report names the failing step with the actual value from the transcript; a stub run whose agent reports a pass for a step whose transcript value does not match fails that step, and a stub run whose agent reports a failure that the check does not confirm fails it with a disagreement entry (REQ-007).
- [ ] ACC-006: The checks show that the server checkout is unchanged, that every document the scripted pass created is in the run's own data directory, that `specmgr://config` reports every base directory inside the run directory, and that the host repository's `docs/` and `.specmgr/` are byte-unchanged; the run record lists every `_envregistry` variable with its set or unset state (REQ-008).
- [ ] ACC-007: The OpenCode part reports the test MCP entry as connected, its resource and prompt counts equal to the discovered surface of the commit, the installed commands, agents and skills present, and zero sessions; if it is skipped, the report and the run record say so with the reason and the exit code depends on the Claude Code part only (REQ-009).
- [ ] ACC-008: `docker inspect` of the Claude Code container shows the token in the environment only, no `ANTHROPIC_API_KEY`, `CapDrop: [ALL]`, `no-new-privileges` and the configured limits, and a request from inside it to a host outside the allowlist fails; a stub run with a mocked inspect that shows the token in the command line, a missing `CapDrop` or an API key fails and names the check (REQ-010, REQ-011).
- [ ] ACC-009: A run writes `report.md`, `report.json` and one transcript per agent call into the results directory, prints the summary, and exits 0 on pass and non-zero on fail; the run record contains the verdict, the result per area, the versions, the image ids, wall time and token usage, and no transcript; a check scans every file in the results directory and the run record for the token value and fails the run if it is found (REQ-002, REQ-010, REQ-012).
- [ ] ACC-010: Moved to a follow-up feature with REQ-013 (Task 400.110).
- [ ] ACC-011: `--area <name>` runs only the seed area and that area, with the coverage check limited to the items that area owns and the proof of ACC-014 that belongs to that area; the parts that did not run are shown as skipped; progress lines appear in the terminal while the agent runs (REQ-015).
- [ ] ACC-012: The agent driver is one module behind a documented interface; a stub driver used in the unit tests runs the full pipeline without Claude and without Docker (REQ-017).
- [ ] ACC-013: Moved to a follow-up feature with the exploratory pass (Task 400.100).
- [ ] ACC-014: Deterministic checks prove that the optional features ran for real, and the run fails if one does not hold: `specmgr://config` reports `plantuml.selected` other than `none` and a `validate_plantuml` result has a real backend in `checked_by` with `source_state` `ok`; `find_related` and `find_similar_text` return at least one hit over the seed documents; at least one scripted step succeeded through the `sse` entry and one through the `streamable-http` entry (REQ-004).
- [ ] ACC-015: After the harness-install step every file of the bundle exists in the setup directory with a matching `sha256`; a stub run with one installed file missing or changed fails the check and names the file (REQ-018).
- [ ] ACC-016: For every registered prompt the report shows that the agent invoked it and the result of its step; for a document prompt the result is the checked outcome, for a code-oriented prompt it is that the call ended without an error (REQ-019).

### Scope

#### Included

- The repository-only harness `evals/agent-test/` (launcher `run.py`, inner package `agent_test/`, plan files, fixtures, the Claude Code image, committed `results/`).
- The scripted test plan per area, the surface discovery, the coverage check, the deterministic checks, the report and the run record.
- The harness-install test from `specmgr://harness-bundle`.
- The OpenCode existence check through an oc-farm instance (Phase 250, after the merge of oc-farm's pull request).
- Unit tests with a stub agent driver; one recorded end-to-end run against `dev` HEAD and one run against an injected defect.

#### Explicitly Out Of Scope

- The exploratory pass, the surface diff against the last release, and the outcome checks of the code-oriented prompts (`implement_feat`, `implement_task`, `review_feat`, `refine_feat`): follow-up features, Phase 400.
- Integration into the release SOP (SOP 98537416) or CI [QA 0.0010, 8.0020].
- Testing the built wheel or sdist; packaging defects stay covered by the TestPyPI check [QA 0.0040].
- Python 3.11 and 3.12 in the container; CI covers them with the unit tests [QA 3.0010].
- Rootful Docker and Podman as tested targets on the dev host.
- Functional testing through OpenCode; the OpenCode part is an existence check only.

### Dependencies

#### Depends On

- A Claude subscription token from `claude setup-token`, stored as a raw token file with mode 600 outside the repository (default `~/.config/specmgr-agent-test/claude-token`).
- Rootless Docker on the dev host and the image `plantuml/plantuml-server` (the PlantUML sidecar).
- For Phase 250 only: dfch/biz.dfch.LlmOps feat-11 (oc-farm) merged, with its Phase 190 fix (the test MCP entry starts on its own), and ssh access from the dev host to the oc-farm host.

#### Blocks

- The follow-up features of Phase 400.
- A later release-SOP or CI integration of this test (not planned).

### Design Notes

Requirements source: QA aed61f42-d131-4188-ac58-66de3cfcf9b8. Every fact below marked "(spike)" was verified in Phase 100 on 2026-11-28; the Updates entries of that day hold the evidence.

Patterns to reuse, not code to import: `evals/c4-skills/` (FEAT feat-250-c4-structurizr-skills, FEAT feat-274-evals-rootless-docker) for the thin launcher, the preflight, sequential runs, NDJSON event parsing and the `report.md`/`report.json` split.

Harness layout:

```
evals/agent-test/
├── run.py          # thin launcher: puts the harness root on sys.path, calls agent_test.cli.main
├── README.md       # prerequisites (Docker, token file, oc-farm), how to run
├── agent_test/     # driver interface, runner, discovery, coverage, checks, report, the egress proxy
├── docker/         # Dockerfile of the Claude Code image
├── plans/          # one TOML plan file per area, plus fixtures/
├── results/        # committed run records (small, no transcript, no secret)
└── work/           # gitignored: run directories and results directories
```

Under `work/`, a run has two sibling directories: `work/<run-id>/` (`<run>`, the only mount of the Claude Code container: `checkout/`, `cli-checkout/`, `data/docs/`, `data/feat/`, `fixtures/`, `agent-cwd/`, `harness-setup/`, `diagrams/`) and `work/<run-id>.results/` (`<run-results>`, never mounted: check results, transcripts, `report.md`, `report.json`). The committed run record is `results/<date>-<short-sha>.json`. The harness uses the standard library plus the packages of `uv sync --all-extras` (the `mcp` client for the discovery); it adds no dependency. Unit tests live in their own package `tests/evals/agent_test/` with its own `__init__.py` and `conftest.py` (which puts `evals/agent-test/` on `sys.path`), and they run on Python 3.11 to 3.13 like every other test, with Docker, ssh and the agent mocked.

Claude Code container (spike): one image with Python 3.13, uv, Claude Code installed readable for all users, and the fastembed model `BAAI/bge-small-en-v1.5` downloaded at build time into a cache directory that is read-only at run time. The container runs as `--user 0:0` (under rootless Docker that is the host user, so the mount is writable) with `--cap-drop ALL`, `--security-opt no-new-privileges` and the limits; root without capabilities cannot read another user's files, which is why Claude Code must be readable for all. Its environment: `IS_SANDBOX=1` (Claude Code refuses `--dangerously-skip-permissions` for root without it), `CLAUDE_CONFIG_DIR` at a writable directory, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, `DISABLE_AUTOUPDATER=1`, `UV_PYTHON_DOWNLOADS=never`, the proxy variables, and `CLAUDE_CODE_OAUTH_TOKEN` from a temporary mode-600 env file that the harness writes outside the run directory, passes with `--env-file` and deletes once the container has started. The container is started once and every later step is a `docker exec`.

Egress (spike): the Claude Code container is on an `--internal` Docker network. A proxy sidecar (a small stdlib HTTP `CONNECT` proxy in `agent_test/`, run from the same image, on the internal network and on `bridge`) allows port 443 to an allowlist: `api.anthropic.com`, `pypi.org`, `files.pythonhosted.org`. The PlantUML server (`plantuml/plantuml-server`) is a second sidecar on the internal network only, reached as `SPECMGR_PLANTUML_URL` with its name in `NO_PROXY`. No GitHub, no model host and no oc-farm host is reachable from the container.

Run order of the Claude Code part:

1. Host: preflight (Docker mode, images, token file mode, `--ref` resolvable); `git clone --no-local` of `--ref` into `<run>/checkout` and `<run>/cli-checkout`; copy `plans/fixtures/` to `<run>/fixtures/`; `git init` the scratch repository `<run>/agent-cwd/` (the agent's working directory, never a checkout); create the network, the two sidecars and the container.
2. Container: `uv sync --frozen --all-extras` in both checkouts; read the `_envregistry` of the server checkout after importing the server module and `biz.dfch.specmgr.cli` (so every owning module has registered) and apply the variable rules of REQ-008, with the base directories at `<run>/data/docs/` and `<run>/data/feat/` (absolute paths); start one `sse` and one `streamable-http` server in the background; write three MCP configs with one server entry each (`specmgr`, `specmgr-sse`, `specmgr-http`).
3. Discovery: the runner's MCP client lists tools, resources, resource templates and prompts over stdio, and the CLI surface is read from `specmgr --help` per command group. The MCP SDK's stdio client passes only a reduced environment, so the runner passes the environment explicitly (spike).
4. Seed call: one `claude -p --output-format stream-json --verbose --dangerously-skip-permissions --strict-mcp-config --mcp-config <config>` call with the seed area plan, working directory `<run>/agent-cwd/`.
5. The runner reads the seed ids with its client and fills them into the placeholders of the later plan steps.
6. Area calls: one `claude -p` call per area in plan order, `prompts` last. The `transports` area runs once with the `sse` config and once with the `streamable-http` config; every other area uses the stdio config.
7. Deterministic checks (see "Checks"); every result is written to `<run-results>/` when it is known.
8. Stop the servers, the container, the sidecars and the network; run the OpenCode part unless skipped (Phase 250); write the report and the run record.

Agent calls (spike): the `system`/`init` event carries `claude_code_version`, the MCP server status and the tool names `mcp__<server>__<tool>`. A tool call is an `assistant` event with a `tool_use` block; its result is a `user` event with a `tool_result` block, with `is_error: true` and the server's message text for a raising tool. MCP tools are deferred, so the agent calls the built-in `ToolSearch` before a tool; the checks ignore built-in tools. A resource read is the built-in `ReadMcpResourceTool` with `{"server", "uri"}`. A prompt is invoked by sending `/mcp__<server>__<prompt> <arguments>` as the prompt of a `claude -p` call, so each prompt step of the `prompts` area is its own call. A CLI command is a Bash call that ends with `echo "EXIT=$?"`, because the exit code is not otherwise in the result. The final `result` event carries `is_error`, `subtype`, `num_turns`, `duration_ms` and `usage`; the driver reads `is_error`, because an unauthenticated call ends with `subtype: success`. An 18-step lifecycle of one domain took 26 s and a peak request context of about 54 000 tokens, so one call per area is far from auto-compaction.

Plan files: one TOML file per area with an ordered list of steps. A step has an id, the instruction text for the agent, the item it exercises (tool, resource URI, prompt or CLI command), and an expected result as a machine-checkable expression over the actual value (for example: is an error and the text contains a string; a JSON field equals a value; an exit code). A step whose expected result is an error says so in its instruction text, because the agent otherwise reports the expected error as a failure (spike). The agent ends each call with one JSON object per line, `{"step", "result", "actual"}`. The check matches steps to transcript calls in order: step k is the next call of its declared item after the match of step k-1.

Areas and ownership: `seed` first; then one area per whole-body domain (its own tools and `specmgr://<d>/...` resources, the lifecycle through the generic tools, and its parse-failure steps); `i18n` (`list_languages`, `check_translation_drift`, variants for the 13 language-aware domains); `references-diagrams` (`list_references`, the two reference-diagram tools, the `uc` diagram tools); `general` (the generic tools `update`, `edit`, `set_status`, `set_classification`, `delete`, `validate`, plus `mdformat` and the remaining cross-cutting tools); `similarity`; `plantuml` (`validate_plantuml`, `plantuml_encode`, the `uc` PlantUML template and example tools); `resources` (the cross-cutting resources and the resource template); `cli`; `transports`; `harness`; `prompts` last (every registered prompt). Every registered item is owned by exactly one area, assigned in the plan files; an item that no plan file owns fails the discovery step and is named. Under `--area`, the seed area and that area run, with the coverage check over that area's items and the ACC-014 proof that belongs to it.

Parse-failure steps: `plans/fixtures/` holds one broken document per whole-body domain, each with a fixed id. The step copies the fixture into the domain's base directory with the agent's shell, calls `get_<d>`, `list_<d>` and the generic mutation tools, and removes exactly that file with `rm` (the `delete` tool cannot resolve a broken document). For `feat` the step calls `get_feat` before `list_feat` (DEC 3982712a). A fixture that is left behind fails the leftover check, which looks for the fixed ids.

CLI area: the commands run in `<run>/cli-checkout`, never in the server checkout, with the base directories at the seed data. The plan gives an expected result per command: `version` (exit 0, equal to `specmgr://version`); `docs`, `mcp-docs`, `schema`, `harness-bundle` (exit 0 and an unchanged `git status`); `coverage-badge` (the documented failure without a `.coverage` file); `unused-code` and `unused-code --strict`; `req-parse` on a valid and a broken fixture; `mdformat` with and without `--dry-run` on a non-canonical fixture; `lint --all` over the seed data and `lint --type <d> <fixture>` on a broken fixture (exit 1 and the repair pointer); `diagram uc all` and `diagram refs all` with `--out` and then `--check`; `plantuml-check` and `plantuml-encode` on a written diagram; `mcp` (a stdio start with an `initialize` handshake and a timeout; the network transports are already proven by the `transports` area).

Checks, after the area calls: the step results against the transcripts with the disagreement rule of REQ-007; coverage (tools by bare name with the server prefix stripped, resources by the URI of the read, prompts by the invocation the runner sent whose call ended without an error, CLI commands by their step results; the runner's own reads never count); the seed set still exists and parses; no leftover fixture; `specmgr lint --all` over the English documents, run in the container; every language variant parses, read through the server with `list_<d>(language=...)` and `error_count` 0, because `specmgr lint` parses a variant as English and would fail a correct one; the server checkout and the scratch repository states; `specmgr://config`; the optional-feature proofs of ACC-014; the harness-install comparison; the container checks of ACC-008 and the egress probe; the host repository unchanged; the token scan of ACC-009.

OpenCode part (spike, Phase 250): on the oc-farm host over ssh (`--oc-host`, an ssh host name or alias), with `OC_FARM_GOLDEN_DIR` set explicitly: `oc-farm launch --repo <public repository URL> --mcp-variant test`; copy a `git bundle` of the commit under test and the installed `harness-setup/` into the instance's clone directory `runs/<uuid>/src/<repo-name>` on that host, `git fetch` and `git checkout --detach` there; then poll the OpenCode server API inside the instance (`docker exec` plus `curl` with the instance password): `GET /api/mcp` until the list is populated (it is empty for 30 s to 60 s after a launch) and the test entry is `connected`, `GET /api/mcp/resource`, `GET /api/command` (commands, and each MCP prompt as `<server>:<prompt>`), `GET /api/agent`, `GET /api/skill`, and `GET /api/session` for the zero-sessions proof. OpenCode has no route that lists tools, so tool existence is shown by the connected entry and its served resources and prompts. `docker inspect` of the instance is recorded (image id, hardening, variable names without values). The instance is removed with `oc-farm rm --purge`. An unreachable host with `--skip-opencode` not given is a preflight failure.

### Related Decisions

- DEC e369ee2e-3353-4f92-991c-6367d76d832e: feature folders under `.specmgr/feat/`.
- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: local enforcement via pre-commit; this test is manual and not a hook.
- DEC 80305c52-102e-4833-a233-3468bef29e11: the caller-visible error text of raising tools; defines the expected results of the usage-error steps (REQ-005).
- DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c: the non-raising `ParseFailureResult` of `get_<d>` and its byte-identity with the `list_<d>` failed row (REQ-005).
- DEC 3982712a-a46b-4b2b-809f-9c6925a49b44: the two-stage `list_feat` cache; the `feat` parse-failure step calls `get_feat` first (REQ-005).
- DEC 519d1206-4d2a-4500-9046-6db635209996: `validate` as a non-raising `ValidateResult` (REQ-005).
- DEC b399f1ce-ed42-4929-b01c-7a57d18e8014: the non-raising `InvalidStatusResult` of `set_status` (REQ-005).
- DEC a79608e4-88cd-498f-8ca1-445df4d04f92: the per-domain status state machines and the `InvalidStatusTransitionResult` (REQ-005).
- DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f: the `ParseFailureResult` and `ValidateResult` of `update`/`edit` (REQ-005).
- DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e: the `ValidateResult` of `create_<d>` and `parse_<d>` (REQ-005).

### Task List

#### Phase 100: Spike (verify the open facts before building)

- [x] Task 100.100: Verify `claude -p` headless in a container with the `claude setup-token` token (variable name, event shapes, MCP config, resource and prompt access, hosts, context use). Done 2026-11-28, see Updates.
- [x] Task 100.110: Verify the egress allowlist mechanism under rootless Docker together with `--cap-drop ALL`. Done 2026-11-28: internal network plus proxy sidecar.
- [x] Task 100.120: Verify the oc-farm path on `sys0` (commit under test, installed setup, existence check without a model call, inspect). Done 2026-11-28, see Updates.
- [x] Task 100.130: Verify the PlantUML backend, the fastembed model from a read-only cache and the SSE transport in the container. Done 2026-11-28.
- [x] Task 100.140: Decide D1 and D2 (the QA's open decisions) with the owner. Done 2026-11-27: the harness is `evals/agent-test/`.
- [x] Task 100.150: Close the spike: rewrite the plan from the results, write the revised answers back into QA aed61f42 and set it to `done`. Done 2026-11-28.

#### Phase 200: Harness skeleton

- [x] Task 200.100: Create `evals/agent-test/` per Design Notes "Harness layout" (launcher `run.py`, package `agent_test/`, `README.md`, `plans/fixtures/`, `results/`, and `work/` with an `evals/agent-test/work/` entry in `.gitignore`) and the test package `tests/evals/agent_test/` with its own `__init__.py` and `conftest.py`; add the static tests of ACC-002 (no `pyproject.toml` entry names the harness, nothing under `src/` imports it, `specmgr --help` has no new command).
- [x] Task 200.110: Implement the option parsing (`--ref`, `--area`, `--out`, `--token-file`, `--oc-host`, `--skip-opencode`, `--build-image`), the config values with defaults (limits, image tags, allowlist) and the preflight of run-order step 1, with Docker and ssh behind small wrappers that the unit tests replace (ACC-001).
- [x] Task 200.120: Define the agent driver interface (one call: plan text or slash command, working directory, MCP config, transcript path; returns the parsed result event) and a stub driver that replays a canned transcript, and a pipeline skeleton that the stub can run end to end with every later stage as a replaceable step (ACC-012).

#### Phase 210: Claude Code container and runner

- [ ] Task 210.100: Write the Claude Code image (`docker/Dockerfile`, Design Notes "Claude Code container") and `--build-image`; record the image id.
- [ ] Task 210.110: Implement the egress proxy module and the network and sidecar setup and teardown of Design Notes "Egress", with a teardown that also runs after a failure.
- [ ] Task 210.120: Implement run-order steps 1 and 2: the run and results directories, the clones, the fixtures copy, the scratch repository, the temporary token env file, the container start with the hardening flags, `uv sync` in both checkouts, the `_envregistry` read and the variable rules of REQ-008 (an unknown variable fails the run), the two network-transport servers and the three MCP configs (ACC-001, ACC-006, ACC-008).
- [ ] Task 210.130: Implement the Claude Code driver behind the interface of Task 200.120: the `claude -p` call through `docker exec`, the stream teed to the terminal and to one transcript file per call, the parsed `result` event with `is_error`, wall time and token usage, and the Claude Code version from the `init` event (ACC-009, ACC-011).

#### Phase 220: Discovery, plan format and coverage

- [ ] Task 220.100: Implement the surface discovery of run-order step 3 (the MCP client with an explicit environment, and the CLI help walk) (ACC-003).
- [ ] Task 220.110: Implement the plan file format of Design Notes "Plan files": the TOML loader with validation, the expected-result expressions, the seed-id placeholders and their substitution (run-order step 5), the area order and the item-to-area ownership with the failure for an unowned item (ACC-003, ACC-011).
- [ ] Task 220.120: Implement the transcript reader and the step matcher (steps to calls in order, built-in tools ignored, the server prefix stripped, resource reads by URI, Bash results with the `EXIT=` line) and the coverage check, incl. the `--area` limit (ACC-003, ACC-011).

#### Phase 230: Test plan content

- [ ] Task 230.100: Write the `seed` plan (at least two documents per whole-body domain with cross-references between them) and the fixtures in `plans/fixtures/` (a valid and a broken REQ, a non-canonical markdown file, a broken `.puml`, and one broken document per whole-body domain with a fixed id) (ACC-004).
- [ ] Task 230.110: Write the plan of each of the 14 whole-body domains: its own tools and resources, the lifecycle through the generic tools, the status steps incl. an out-of-vocabulary status and a disallowed transition, the invalid-content steps, the usage errors, and the parse-failure steps (ACC-004).
- [ ] Task 230.120: Write the `i18n`, `references-diagrams`, `general`, `similarity`, `plantuml`, `resources` and `transports` plans (ACC-004, ACC-014).
- [ ] Task 230.130: Write the `cli` plan with the expected result per command of Design Notes "CLI area" (ACC-003).
- [ ] Task 230.140: Write the `harness` plan (the bundle install into `<run>/harness-setup/`, with the setup root given in the step) and the `prompts` plan (one step per registered prompt with its arguments, the answers to the questions the prompt asks, and the expected outcome of a document prompt) (ACC-015, ACC-016).

#### Phase 240: Checks, verdict and report

- [ ] Task 240.100: Implement the checks of Design Notes "Checks" that read the transcripts and the data directory: step results with the disagreement rule, the seed set, the leftover fixtures, `specmgr lint --all`, the language variants through the server, the checkout states, `specmgr://config`, the optional-feature proofs and the harness-install comparison; each result is written to the results directory when it is known (ACC-004, ACC-005, ACC-006, ACC-014, ACC-015).
- [ ] Task 240.110: Implement the container checks of ACC-008 (inspect, `ANTHROPIC_API_KEY` absent, the egress probe), the host-repository check of ACC-006 and the token scan of ACC-009.
- [ ] Task 240.120: Write `report.md`, `report.json`, the terminal summary, the exit code and the committed run record (verdict, result per area, skipped parts with reasons, commit SHA, versions, image ids, limits, the `_envregistry` states, wall time, token usage) (ACC-003, ACC-009, ACC-011, ACC-016).

#### Phase 250: OpenCode existence check (starts after oc-farm's pull request is merged)

- [ ] Task 250.100: Implement the OpenCode part of Design Notes over ssh, with `--skip-opencode` and the skipped entry in the report and the run record (ACC-007).
- [ ] Task 250.110: Unit tests with mocked ssh: the polled empty list, a failed test entry, counts that differ from the discovered surface, a session that is not zero, the skipped part (ACC-007).

#### Phase 260: Quality gate, documentation and end-to-end runs

- [ ] Task 260.100: Complete the unit tests with the stub driver: the full pipeline (ACC-012); an item removed from a stub plan (ACC-003); the agent's false pass and the unconfirmed agent failure (ACC-005); a leftover fixture and a broken language variant (ACC-004); the three failing optional-feature proofs (ACC-014); the mocked inspect cases (ACC-008); a token value in a results file (ACC-009); an unknown `_envregistry` variable (REQ-008); a changed installed file (ACC-015); an `--area` run and an unowned item (ACC-011). Gate: ruff, vulture and the full pytest suite green; `specmgr docs` regenerated.
- [ ] Task 260.110: Document the harness: `evals/agent-test/README.md` (token setup, images, how to run, the oc-farm prerequisite), a pointer in `AGENTS.md`, `CHANGELOG.md`.
- [ ] Task 260.120: Run end to end against `dev` HEAD, commit the run record, and build a wheel and an sdist once to confirm that neither contains the harness (ACC-001, ACC-002, ACC-003, ACC-004, ACC-006, ACC-008, ACC-009, ACC-014, ACC-015, ACC-016).
- [ ] Task 260.130: Run `--area` for one domain and for `transports` (ACC-011), and run against a commit with an injected defect on a throwaway local branch that is never pushed (ACC-005).

#### Phase 400: Follow-ups, tracked but not blocking this feature

- [ ] Task 400.100: The exploratory pass (the agent designs its own tests from the registered surface; findings are advisory; it works on a copy of the data directory) as its own feature [QA 5.0010].
- [ ] Task 400.110: The surface diff against the last PyPI release as its own feature; the oc-farm instance already runs the released server next to the test entry, which is a possible source [QA 1.0080].
- [ ] Task 400.120: Outcome checks for the code-oriented prompts (`implement_feat`, `implement_task`, `review_feat`, `refine_feat`) on bounded seed targets, as its own feature.
- [ ] Task 400.130: Language support in `specmgr lint` (it parses a language variant as English today), as its own issue.

## Progress

### Current Status

**As of 2026-11-28**: Phase 200 (harness skeleton) is done: `evals/agent-test/` has the launcher, the option parsing, the host preflight, the agent driver interface with a stub driver, and the pipeline of replaceable stages, with unit tests in `tests/evals/agent_test/`. Every stage of Phases 210 to 250 is a named placeholder, so a run ends `incomplete` or `fail`, never `pass`. Next is Phase 210 (Claude Code container and runner). Phase 250 (OpenCode check) waits for the merge of oc-farm's pull request.

### Blockers

- Phase 250 only: oc-farm's pull request (dfch/biz.dfch.LlmOps #41) is not merged yet.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-11-28 15:24:12.000Z - Phase 200 done: harness skeleton (Tasks 200.100 to 200.120)

Task 200.100: `evals/agent-test/` exists with the launcher `run.py`, the package `agent_test/`, a short `README.md`, `plans/fixtures/` and `results/` (each with a `.gitkeep`), and the `.gitignore` entry `evals/agent-test/work/`; the `work/` directory itself is created by a run. The test package `tests/evals/agent_test/` has its own `__init__.py` and `conftest.py`. The static ACC-002 tests are in `test_static_acc002.py`: no harness name in `pyproject.toml`, no import of `agent_test` and no `evals/agent-test` path under `src/` (an AST scan), no command with `agent` in its name on the Typer app, and no harness name in `specmgr --help`.

Task 200.110: `agent_test/cli.py` parses `--ref`, `--area`, `--out`, `--token-file`, `--oc-host`, `--skip-opencode` and `--build-image`; `agent_test/config.py` holds the defaults (limits, image tags, allowlist) and the `RunConfig`; `agent_test/host.py` is the one boundary to Docker, git and ssh (a `Host` class with `run`, `docker`, `git`, `ssh`; argument vectors only, no shell), which the tests replace with a `FakeHost`; `agent_test/preflight.py` checks the Docker mode, the images, the token file, `--ref` and, unless `--skip-opencode` is given, the oc-farm host over ssh. The token file is checked with `stat` only (exists, regular file, mode exactly 600, not empty); a test proves that its content is never read. A ref or host name that starts with `-` is refused before git or ssh is called. All checks run, so one preflight names every problem.

Task 200.120: `agent_test/driver.py` defines the interface `AgentDriver.run(AgentCall) -> AgentResult` (`AgentCall`: `prompt`, `cwd`, `mcp_config`, `transcript_path`; `AgentResult`: `is_error`, `subtype`, `num_turns`, `duration_ms`, `usage`, `result_text`, `raw`), the shared `parse_result_event`, the `StubDriver` that replays a canned transcript, and the `UnavailableDriver` that the command line uses until Task 210.130 and that fails every call. `agent_test/pipeline.py` runs an ordered list of `Stage(name, run, always)` entries: `preflight`, `prepare_run`, `build_image`, `start_environment`, `discover_surface`, `load_plans`, `seed_call`, `resolve_seed_ids`, `area_calls`, `checks`, `teardown`, `opencode_check`, `report`. Real today: `preflight`, `prepare_run` (the two directories only), `seed_call` and `area_calls` (they drive the context's driver). The others are placeholders that name the task that fills them in; `replace_stage` swaps one.

Gate: `ruff format --check`, `ruff check` and `vulture` green; `pytest -n auto tests/evals` 334 passed; the full suite green; `specmgr docs` regenerated (test files 508 to 514); `specmgr lint` of this plan green. Not done here, by scope: no Docker, ssh or Claude call was made by the harness; a real run was not started.

#### 2026-11-28 15:15:58.000Z - Plan rewritten from the spike results (Task 100.150)

The Plan section was rewritten, not patched: each requirement is one statement, each mechanism is described once in Design Notes, and every "if Task 100.x finds" branch is replaced by the verified fact. The fifth refinement's three confirmed findings are in: the language variants are checked through the server, not with `specmgr lint` (which parses a variant as English); the packaging check does not build inside the test suite (`setuptools` is not in the locked environment); the start command has `--frozen`. From the spike: the agent invokes prompts and reads resources itself, so the runner's client only discovers the surface and serves the checks; `streamable-http` is tested next to `sse`; a step that expects an error says so; the checks ignore `ToolSearch`. Phases 110 to 170 were never started; their numbers are retired, and the work is in Phases 200 to 260. QA aed61f42: the answers 1.0050, 1.0080, 4.0010, 5.0010, 6.0010, 6.0020 and 9.0010 carry a dated revision note, and the QA is `done`.

#### 2026-11-28 13:07:18.000Z - Phase 100 spike, third part: authenticated Claude Code, Python pin, oc-farm fix

Task 100.100 (done), in the hardened container of the first part (`--user 0:0`, `--cap-drop ALL`, `no-new-privileges`, internal network with the proxy sidecar), Claude Code 2.1.326, default model `claude-sonnet-5-5`.

(1) Token: the variable is `CLAUDE_CODE_OAUTH_TOKEN`. A `chmod 600` env file written from the raw token file, passed with `--env-file` and deleted after the container started, worked; `docker inspect` shows the token in the environment only, not in the command line or entrypoint. A name-based secret check must not flag `GPG_KEY`, which the Python base image sets. (2) Hosts: with `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` the only host contacted was `api.anthropic.com`. (3) `CLAUDE_CONFIG_DIR` must point at a directory that root without capabilities can write (`/root/.claude`). (4) Resources: the headless agent reads an MCP resource with the built-in tool `ReadMcpResourceTool` and the input `{"server": ..., "uri": ...}`. (5) Prompts: `claude -p "/mcp__<server>__<prompt> <arguments>"` invokes an MCP prompt and the agent carries it out. So no item is unreachable for the headless agent, and the client step of REQ-019 is not needed to exercise resources or prompts; the rendered prompt text is not in the transcript, so a prompt counts by the invocation the runner sent. (6) MCP tools are deferred: the agent first calls the built-in `ToolSearch` and then the tool, so 120 registered tools do not fill the context, and the coverage check must ignore `ToolSearch`. (7) Transcript shapes: a tool call is an `assistant` event with a `tool_use` block (`name` `mcp__<server>__<tool>`, `input`); its result is a `user` event with a `tool_result` block (`content`, and `is_error: true` for a raising tool, with the server's message text as content) plus a structured `tool_use_result`. A Bash result is plain text; the exit code is visible only through an explicit `echo "EXIT=$?"`. (8) The `result` event carries `is_error`, `subtype`, `num_turns`, `duration_ms`, `total_cost_usd` and `usage`; `--max-turns` exhaustion gives `subtype: error_max_turns` and process exit code 1. `apiKeySource` is `none` with the subscription token, so it does not show the auth mode. (9) Context and cost: an 18-step scripted lifecycle of the `dec` domain (template, example, schema, create, get, raw numbered get, list, edit, line-range update, invalid status, valid status, classification, invalid validate, invalid create, two usage errors, delete, list) ran in 26 s with 19 tool calls, a peak request context of about 54 000 tokens and a cost figure of 0.23 USD; every step passed and the agent returned one JSON line per step as told. One call per area is far from auto-compaction. (10) A step whose expected result is an error must say so: without that, the agent reported the expected error of a usage-error step as FAIL.

Python pin (owner decision 2026-11-28): `.python-version` now says `3.13` instead of `3.13.13`; the CI drift checks keep their explicit `--python 3.13.13`. Known cost: the local `specmgr docs` pre-commit hook now uses whatever 3.13 patch release uv finds, and the pin was introduced because docstring formatting differed between 3.13 patch releases.

oc-farm (owner decision 2026-11-28: fix it there too), changed in the LlmOps worktree `feat-11` on `sys0`, not committed: `run.env` now sets `UV_PYTHON=/usr/bin/python3` and `UV_PYTHON_DOWNLOADS=never`; the `specmgr-test` entry of `mcp-test.json` runs with `--all-extras` and a `timeout` of 300000 ms (the first start installs the dependencies, 45 s to 90 s, longer than OpenCode's default connect timeout). oc-farm's own gate is green (576 tests, ruff). Verified with the patched CLI run from the worktree: a fresh instance on the public `dev` branch, which still pins `3.13.13`, had `specmgr-test` connected after about 90 s with no manual step. The installed `oc-farm` tool on `sys0` is a copy and does not have the change until it is reinstalled.

The spike tasks 100.100 to 100.130 are done. Next is Task 100.150: rewrite the plan from these results.

#### 2026-11-28 12:47:03.000Z - Phase 100 spike, second part: oc-farm on sys0

Task 100.120 (done), run from the dev host with `ssh jsys0` (the ssh alias of `sys0`; the bare name `sys0` did not route), one instance launched, probed and removed. oc-farm state found: CLI 0.1.0 from the LlmOps branch `feat-11` at `d123812` (the plan names `ff3deb6`), image `oc-farm:2.2.5` with id `sha256:ce55f53d3805…` (rebuilt on 2026-11-28; the plan names `01c36052675a…`), rootful Docker 29.1.3.

What works without a change to oc-farm: (1) `oc-farm launch --repo https://github.com/dfch/biz.dfch.SpecMgr.git --branch dev --mcp-variant test` starts an instance in about 1 s; the repository is public, so no profile is needed. (2) An unpushed commit reaches the instance: the clone is the host directory `runs/<uuid>/src/biz.dfch.SpecMgr`, so a `git bundle` copied with `scp`, then `git fetch <bundle>` and `git checkout --detach <sha>` in that directory on `sys0`, puts the commit under test into the instance. REQ-009's skip for unpushed commits is not needed. (3) The same host directory takes the installed harness setup of REQ-018 (a repo-local `.opencode/` wins over the instance's global config). (4) The existence check needs no model call: the OpenCode server API inside the instance (`docker exec` plus `curl` with the instance password, as oc-farm's own `ocapi.py` does) lists `GET /api/mcp` (status per MCP entry), `GET /api/mcp/resource` (resources and templates per server), `GET /api/command`, `GET /api/agent` and `GET /api/skill`; `GET /api/session` stayed empty, which is the proof of zero model turns. (5) `docker inspect` gives the image id, `CapDrop [ALL]`, `no-new-privileges`, a read-only root file system, the limits (16 GB, 8 CPUs, 4096 pids), no published port, the mounts (all under `runs/<uuid>/`) and the environment variable names.

What does not work as the plan assumes: (1) The `specmgr-test` entry does not start on its own. First, `.python-version` pins `3.13.13`, the image has Python 3.13.5, and uv then tries a managed download into a read-only file system. Second, the entry runs `uv run --frozen --directory <clone> specmgr mcp` with no extras, so `typer` is missing. With `.python-version` set to `3.13` in the clone, `uv sync --frozen --all-extras` run in the clone with `docker exec`, and `POST /api/experimental/mcp/specmgr-test/connect`, the entry connected and showed the surface of the commit under test (43 resources, 4 templates over all servers, 37 prompts). The first point changes a file of the checkout under test, so it needs a decision (see Blockers). (2) The OpenCode API has no route that lists tools. Tool existence can be shown only indirectly (entry `connected`, and its resources and prompts listed), by an MCP client run inside the instance, or by a model call, which REQ-009 excludes. (3) MCP prompts are visible in OpenCode: each one is a command `<server>:<prompt>` in `GET /api/command`. REQ-009 and ACC-007 say that OpenCode has no prompt surface; prompts can be part of the existence check. (4) No `github-ro` profile exists in `~/src/oc-farm/profiles/` (only the `.env.example` in the feature folder). Without a profile the instance has an empty `GIT_TOKEN` and cannot push to the public repository, so the profile is not needed. (5) `launch` needs `OC_FARM_GOLDEN_DIR`; it is set in `~/.bashrc` on `sys0`, which a non-interactive ssh command does not read, so the harness must set it. (6) `oc-farm rm` keeps the run directory as an orphan and writes an archive set and `farm.db` rows; `--purge` or `oc-farm gc --yes` removes the run directory.

Left on `sys0` by this spike: the orphan run directory `runs/66d8cb5b-836b-4e4e-8498-99300d8d5fbd`, its archive set and its `farm.db` rows.

#### 2026-11-28 12:35:05.000Z - Phase 100 spike, first part: results on the dev host

The fifth refinement (feat-refiner, 2026-11-28) was not applied; the owner chose to run the spike first and to rewrite the plan from its results. Run on the dev host (rootless Docker 29.10.1) against `dev` at `04896142`, with the local image `cc-openai:local` (Python 3.13.18, uv 0.13.10, Claude Code 2.1.326) as a stand-in for the Claude Code image. No token was available, so every `claude -p` result below is from an unauthenticated call. Still open: the authenticated part of Task 100.100 and all of Task 100.120 (see Blockers).

Task 100.110 (done): an `--internal` Docker network plus a proxy sidecar on that network and on `bridge` works together with `--cap-drop ALL` and `--security-opt no-new-privileges`. The sidecar was a 40-line stdlib HTTP `CONNECT` proxy with a host allowlist, port 443 only. From the test container, `pypi.org`, `files.pythonhosted.org` and `api.anthropic.com` were reachable through it; `github.com` through the proxy, and `github.com`, `1.1.1.1` and `192.168.1.89:22` (`sys0`) directly, all failed. `uv sync --frozen --all-extras` ran through the proxy from a cold cache in 18 s.

Task 100.130 (done): (1) PlantUML: the `plantuml/plantuml-server:tomcat` image as a second sidecar on the internal network only, with `SPECMGR_PLANTUML_URL=http://plantuml:8080` and `plantuml` in `NO_PROXY`; `specmgr://config` reported `selected: url`, and `validate_plantuml` returned `checked_by: url`, `rendered: true`, `source_state: ok`. No Java is needed in the Claude Code image and no allowlist entry. (2) Fastembed: the model (`BAAI/bge-small-en-v1.5`, 65 MB) loaded from a read-only cache directory with no network, and the proxy saw no request to a model host; no writable copy is needed. (3) SSE: `specmgr mcp --transport sse` was up in 2 s and gave the same surface as stdio (120 tools, 43 resources, 1 resource template, 37 prompts) to an MCP client and to Claude Code.

Task 100.100, the part that needs no token: (1) `--user 0:0` (the c4-skills pattern) conflicts with `--dangerously-skip-permissions`, which Claude Code refuses for root; `IS_SANDBOX=1` lifts the refusal. (2) Root with `--cap-drop ALL` cannot read files of another user, so Claude Code must be installed readable for all (the stand-in image has it under a `700` home). (3) `UV_PYTHON=3.13` is required, not optional: `.python-version` pins `3.13.13` exactly, and with managed downloads off uv otherwise finds no interpreter. (4) `--mcp-config <file> --strict-mcp-config` works for a stdio entry and for an `{"type": "sse", "url": ...}` entry; Claude Code passes its own environment to the stdio server. The MCP SDK's own `stdio_client` does not (it passes a reduced default environment), so the runner's client step must pass the environment explicitly. (5) The `system`/`init` event of `stream-json` (needs `--verbose`) carries `claude_code_version`, `apiKeySource`, `permissionMode`, `mcp_servers` with a `status` per entry, and the tool names as `mcp__<server>__<tool>`. (6) The headless agent has the built-in tools `ListMcpResourcesTool` and `ReadMcpResourceTool`, and all 37 prompts are listed in `slash_commands` as `mcp__<server>__<prompt>`; whether a `-p` call can invoke them is part of the open, authenticated part. (7) An unauthenticated call ends with a `result` event with `is_error: true` but `subtype: success`, so the driver must read `is_error`. (8) Hosts seen without a login: `api.anthropic.com` and `mobile.events.data.microsoft.com` (denied, no effect).

Facts for the rewrite that the plan does not have: every one of the 37 prompts has at least one required argument; the server also has a `streamable-http` transport, which its own help calls the replacement of the deprecated `sse` transport, and the plan tests only `sse`.

#### 2026-11-27 17:10:12.000Z - Fourth refinement findings applied

Applied the fourth plan refinement (feat-refiner, 2026-11-27). Errors: the scripted pass is a seed call, then the client step with the seed ids, then one `claude -p` call per area with `prompts` last, so prompts render with real ids (E1, with I1; REQ-003, REQ-005, REQ-019, ACC-009, Design Notes run order and "Prompt execution", Tasks 100.100, 120.120, 120.130, 140.100); the OpenCode inputs are snapshotted into `<run-results>/` before the exploratory pass (E2; REQ-006, Design Notes steps 7 and 9, Tasks 120.110, 160.100, 170.100). Gaps: scratch-repository working directories `<run>/agent-cwd/` and `<run>/agent-cwd-exploratory/` (G1; Design Notes, ACC-006, Tasks 120.110, 150.100); bounded seed targets for the code-oriented prompts (G2; REQ-019, Task 140.100); `specmgr lint --type --dir` over every i18n variant directory (G3; REQ-007, ACC-004, Design Notes step 7, Task 150.100); new Task 100.150 closes the spike, records its results and sets the QA to `done` (G4, G5); `--build-image` and the Claude Code image id in the run record (G6; ACC-009, Tasks 110.110, 120.100, 150.110); `work/<run-id>/` and `work/<run-id>.results/` (G7; REQ-012, Design Notes "Harness layout"); the last release's own environment and one `[cli,mcp]` install (G8; REQ-013, REQ-008, Design Notes "Release diff", Task 130.120). Discrepancies: one explicit item-to-area assignment (D1; Design Notes "Area scope", Task 140.100); runner reads never count toward coverage (D2; REQ-003, REQ-019, Design Notes "Coverage source", Tasks 120.130, 130.110); the `repair` step's own fixture and fixtures identified by fixed id (D3; REQ-005, ACC-004, Design Notes); "resolved outgoing reference" (D4; ACC-004); `--token-file` is a raw token file turned into a temporary env file (D5; REQ-010, Task 120.110); "never read or changed by the server under test or the agent" (D6; REQ-008). Improvements: one server entry per MCP config (I2; Design Notes step 3); `unused-code` checks output plus a `--strict` step (I3); absolute paths and `data/docs/`, `data/feat/` (I4; REQ-008); `uv.lock` (I5; ACC-002, Task 170.110); the checks that still run under `--area` (I6; ACC-011, Design Notes, Task 140.120); the duplicate "(I7)" label of the third entry corrected (I7); the SOP path added to More Information (I8).

#### 2026-11-27 16:26:23.000Z - Third refinement findings applied

Applied the third plan refinement (feat-refiner, 2026-11-27) with the owner's decisions (see Decisions Made). Errors: the registry is read after importing `cli` as well as the server module (E1; REQ-008, ACC-006, Tasks 120.110, 170.100); parse-failure fixtures are placed by the agent and removed with `rm` before the lint check (E2; REQ-005, ACC-004, Design Notes, Tasks 140.100, 150.100); actual step values come from the transcript, with a disagreement rule (E3; REQ-007, ACC-005, Tasks 140.100, 150.100, 170.100). Gaps: the agent runs the CLI commands with Bash (G1; REQ-003, Design Notes, Tasks 100.100, 140.130); resource reads count by URI (G2; REQ-003, Tasks 100.100, 130.110); item-to-area ownership and the skipped parts under `--area` (G3; ACC-011, Design Notes "Area scope", Task 140.120); results held outside the mounted tree and the release diff moved before the exploratory pass (G4; REQ-006, Design Notes steps 6-8); negative stub cases for ACC-008 and ACC-014 (G5; ACC-008, ACC-014, Task 170.100); the token scan of the reports (G6; ACC-009, Task 150.110). Discrepancies: REQ-010 for the oc-farm instance (D1; REQ-010, ACC-008, Design Notes, Task 160.100); DEC 3982712a and the `get_feat`-first rule (D2); the error results listed and their DECs added (D3; REQ-005, ACC-004, Related Decisions); both start commands (D4; REQ-014, ACC-001). Improvements: Claude Code hosts and uv's Python fixed (I1; REQ-011, Tasks 100.100, 120.100); resource limits as config values (I2; REQ-011, ACC-008, Tasks 110.110, 150.110); rename wording (I3; REQ-013); `uv build --no-build-isolation` (I4); the seed-set check and the variable states (I5; ACC-004, ACC-006); layout "adapted", `.gitignore` entry, FEAT tags for feat-250 and feat-274 (I7). QA aed61f42: status `active`, Functional Suitability back in number order (I8). Not changed in the plan (I6): the MCP server used for the refinement also could not resolve DEC 80305c52 and DEC 9080b37c, besides DEC e369ee2e, and still lists the removed `adr` type; restart it before using reference-graph results.

#### 2026-11-27 12:19:28.000Z - Second refinement findings applied

Applied the second plan refinement (feat-refiner, 2026-11-27). Errors: the checks run before the exploratory pass, which uses its own data copy (E1; REQ-006, REQ-007, ACC-006, ACC-013, Design Notes run order, Task 150.100); the dependency group is a PEP 735 group `agent-test`, not the `dev` extra (E2; ACC-002, Design Notes, Decisions Made D2 clarified, Task 170.110); `coverage-badge` has two defined steps (E3). Gaps: the OpenCode part runs on `sys0` over ssh (G1; REQ-009, REQ-016, Dependencies, Design Notes "OpenCode host", Tasks 100.120, 110.110, 160.100); the OpenCode skip has a verdict and report fields (G2; REQ-009, ACC-007, ACC-009, Task 150.110); the ACC-008 container checks are tasks (G3; ACC-008, Task 150.100); the negative stub cases are unit tests (G4; Task 170.100); the last release lookup and its failure (G5; REQ-013, ACC-010, Task 130.120); the CLI copy's environment and an expected result for every CLI command (G6; Design Notes, Tasks 140.100, 140.130); the server-name prefix rule for coverage (G7; REQ-003, ACC-003, ACC-014, Task 130.110). Discrepancies: no fastembed model host (D1; REQ-011, Scope, Design Notes, Tasks 100.130, 120.100); every `_envregistry` variable has a rule (D2; REQ-008); "the only secret" in ACC-008 (D3); QA aed61f42 6.0020, 7.0030, 9.0010 and More Information (D4). Improvements: one packaging test function (I1); `tests/evals/agent_test/__init__.py` and the parent conftest (I2); where each check runs (I3); the PyPI hosts (I4); DEC 80305c52 and DEC 9080b37c under Related Decisions (I5); the seed area for similarity and other steps that need existing documents (I6; REQ-005, ACC-011, ACC-014, Tasks 140.100, 140.120).

#### 2026-11-27 11:40:00.000Z - Owner decisions on the refinement, prompt execution, QA updated

The owner confirmed the host-side clone, the per-container security scope, the harness-install test, the coverage source, the CLI copy, and the test location and packaging-test approach (see Decisions Made). Added prompt execution: every prompt is rendered by the client and carried out by the agent (REQ-019, new ACC-016, Design Notes, Tasks 120.130, 140.100, 170.120). QA aed61f42 updated: 6.0020 and 1.0050 revised, the round count corrected.

#### 2026-11-27 11:10:31.000Z - Refinement findings applied

Applied the plan refinement (feat-refiner, 2026-11-27): harness install added as the fourth area (REQ-004, new REQ-018, ACC-015); prompts dropped from the OpenCode check (REQ-009, ACC-007); client step for items the headless agent cannot reach (new REQ-019, Task 100.100, new Task 120.130); host-side clone from the local repository (REQ-001, ACC-001, Design Notes, Tasks 120.110, 170.130); security scope per container (REQ-010, REQ-011, ACC-008, Task 160.100); coverage counts the scripted pass and client step only (REQ-003, ACC-003, Task 130.110); new ACC-013 (advisory exploratory) and ACC-014 (optional features proven); REQ-002 and REQ-016 asserted in ACC-001 and ACC-009; CLI execution context (Design Notes, new Task 140.130); `_envregistry` as source of the base-dir variables (REQ-008, ACC-006); Task 160.100 reworded to "the same commit"; REQ-015 wording; oc-farm image id recorded; tests in `tests/evals/agent_test/`; session-scoped packaging test; `--area` split between Tasks 110.110 and 140.120. Not changed in the plan: the stale MCP server that cannot resolve DEC e369ee2e (restart it before using reference-graph results). QA follow-ups: made in the next entry.

#### 2026-11-27 10:38:45.000Z - Harness instead of CLI command

REQ-014, ACC-001, ACC-002, Scope, Design Notes and Tasks 110.100, 110.110, 170.110 changed from a `specmgr agent-test` command behind a dev extra to the repository-only harness `evals/agent-test/`. Open decisions D1 and D2 removed; Task 100.140 closed.

#### 2026-11-26 17:50:00.000Z - Created

Plan created from the requirements interview QA aed61f42-d131-4188-ac58-66de3cfcf9b8 (eight rounds, 2026-11-26) and GitHub issue #277.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-11-28 15:24:12.000Z - Phase 200 defaults the plan left open (owner to confirm)

Made while implementing Phase 200, as defaults the owner has not confirmed: (1) `--ref` is required; the harness has no default ref. (2) `--oc-host` missing without `--skip-opencode` is a usage error (exit code 2), not a preflight failure; an unreachable host is a preflight failure. (3) The limits default to memory `8g`, 4 CPUs and 4096 pids; the plan names limits as config values but gives no numbers. (4) The image tags default to `specmgr-agent-test:local` (the Claude Code image, built in Task 210.100) and `plantuml/plantuml-server:tomcat` (the tag of the spike). (5) The preflight requires both images to be present locally and does not pull; with `--build-image` the Claude Code image need not exist. (6) The oc-farm host check is ssh reachability only (`ssh -o BatchMode=yes <host> -- true`); checks of oc-farm itself belong to Phase 250. (7) The run id is a UTC stamp (`yyyyMMddTHHmmssZ`); an existing run directory fails the run. (8) The verdict has a third value, `incomplete`, for a run in which a placeholder stage ran; the exit code is then 1, so the skeleton can never report a pass. This value goes away when the last placeholder is replaced. (9) The stub driver selects a canned transcript by the file name of the call's transcript path (`<call name>.ndjson`), so the driver call keeps exactly the four values the plan names. Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-28 15:15:58.000Z - Scope after the spike: core plus OpenCode check; three follow-ups

The owner decided on 2026-11-28: (1) the Claude Code scripted run is the core of this feature; (2) the OpenCode existence check stays in this feature as its last phase (Phase 250) and starts only after oc-farm's pull request (dfch/biz.dfch.LlmOps #41, with its Phase 190 fix) is merged; it has a skip option; (3) the exploratory pass, the surface diff against the last release and the outcome checks of the code-oriented prompts become follow-up features (Phase 400), because the first two are advisory and never fail a run, and the third needs a judgment of what "passed" means; (4) `.python-version` is loosened to `3.13` in specmgr and the interpreter is fixed in oc-farm as well; the harness never changes a file of the checkout under test. Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-27 17:10:12.000Z - Fourth refinement: per-area agent calls, OpenCode snapshots, code-prompt targets (owner to confirm)

Made while applying the fourth refinement at the owner's request, as defaults the owner has not yet confirmed one by one: (1) the scripted pass is one `claude -p` call per area (seed first, `prompts` last) instead of one call, with the client step between the seed call and the rest, so prompts render with real seed ids and each call's context stays bounded; Task 100.100 measures the context use. (2) The OpenCode part reads snapshots in `<run-results>/` taken before the exploratory pass (rather than running the OpenCode part first). (3) The code-oriented prompts work on a seed FEAT and a seed TSK with one trivial file-creating task each, in a scratch git repository that is the agent's working directory. (4) Each item has one explicit owning area by the assignment in Design Notes "Area scope"; every prompt belongs to `prompts`. (5) `--token-file` is a raw token file; the harness writes and deletes a temporary env file. (6) Each scripted MCP config has one server entry, so no area call reaches both server processes. Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-27 16:26:23.000Z - Third refinement: parse-failure fixtures, oc-farm token rule, QA status

The owner decided, one at a time: (1) parse-failure fixtures are copied into the data directory by the agent and removed with `rm` in the same step, so one server and one data directory serve the run, the broken-among-healthy case is tested, and a leftover fails the lint check (not a separate broken-documents directory with a second server entry). (2) REQ-010 is narrowed for the oc-farm instance to "the harness passes no secret"; the harness records the instance's variable names (never values) and fails only on PyPI publishing variables (`PYPI_*`, `TWINE_*`, `UV_PUBLISH_TOKEN`), because a GitHub token's read-only or push scope cannot be told from its name without using its value. (3) QA aed61f42 becomes `active`, not `done`, because the Phase 100 spike may still revise answers; it moves to `done` when Phase 100 closes. Defaults applied without objection: the CLI commands are run by the agent with Bash; the generic tools belong to a `general` area; the check results are held outside the mounted run directory; the resource limits are config values. Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-27 12:19:28.000Z - Second refinement: check order, oc-farm host, seed area, dependency group

Made while applying the second refinement at the owner's request. Check order: the deterministic checks run between the scripted and the exploratory pass, and the exploratory pass works on a copy of the data directory, so it cannot fail the run (REQ-006, REQ-007). oc-farm host: oc-farm and its image are on `sys0`, a different machine from the dev host, and the harness runs every oc-farm step there over ssh; an unreachable host is a preflight failure, while REQ-009's skip (decision (1) of 11:40) gives a skipped OpenCode part with the verdict from the Claude Code part alone. Seed area: a fixed set of documents created first and kept until the end, which the CLI, similarity, reference and diagram steps use. Dependency group: a needed dependency goes into a PEP 735 `[dependency-groups]` group `agent-test`, because `dev` in `pyproject.toml` is a published extra. Fastembed: the model is in the image, so the allowlist has no model host. Release diff: the last release comes from the PyPI JSON API, and a failed lookup leaves the verdict unchanged. Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-27 11:40:00.000Z - Owner decisions on the refinement findings

The owner confirmed the proposals for the refinement findings: (1) the host-side clone from the local repository (if oc-farm can only clone from GitHub, the OpenCode part needs a pushed commit and a run on an unpushed commit skips it with a note in the report; Task 100.120 decides); (2) the security scope per container; (3) the harness install by the agent from the bundle's `instructions`, verified by `sha256`; (5) coverage from the scripted pass and the client step only; (6) the CLI commands in their own copy of the checkout; (7) the tests in `tests/evals/agent_test/` and the session-scoped packaging test, put behind a marker only if a build takes more than about 30 s in the pre-commit hook. (4) Prompts: the owner noted that a prompt is only text that can be given to the agent directly. Accepted: the client renders each prompt and the agent carries out the text (REQ-019, ACC-016). The OpenCode part stays an existence check, because carrying out a prompt calls tools. Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-27 11:10:31.000Z - Host-side clone from the local repository, security scope per container, coverage source

Clone: the harness clones `--ref` on the host with `git clone --no-local` from the local repository into the run directory. This tests unpushed commits, keeps ACC-005's defect commit on a local throwaway branch that is never pushed, and satisfies QA 9.0010's read-only clone source; the container therefore needs no GitHub access, which supersedes "GitHub (clone)" in QA 6.0020. Security scope: the harness hardens and restricts only the Claude Code container, which is the only one that gets a secret; the oc-farm instance keeps oc-farm's own hardening, which the harness records but does not change (out of scope). Coverage: only the scripted pass and the deterministic client step count, so the exploratory pass cannot hide a missing item. Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-27 10:38:45.000Z - Repository-only harness under evals/agent-test/, not a CLI command (D1, D2)

The owner decided that the test is not a `specmgr agent-test` command. The test needs Docker, a token file, oc-farm, the `sys0` vLLM endpoint, a checkout to clone and a committed results folder, so it has no use in an installed package. As a command it would ship in every wheel, need a gated registration in `cli.py` (an extra cannot remove a module from a wheel, D2) and a current-directory guard to find the repository for the run record (D1). The `evals/c4-skills/` harness (feat-250, feat-274) already solves this: a standard-library launcher run under uv, outside the wheel, with committed results next to it. D1: the run record goes to `evals/agent-test/results/`, resolved from the launcher's own location; `--out` overrides it. D2: no dev extra; a needed dependency goes into a dependency group (clarified 2026-11-27 12:19: a PEP 735 group `agent-test`, not the published `dev` extra; see that entry). The QA answers 4.0010, 7.0010 and 7.0030 are revised accordingly (each keeps its first answer as a dated note). Feature-scoped, so recorded here and not as a DEC.

#### 2026-11-26 17:50:00.000Z - Feature id feat-277-agent-test

The owner chose the short name `agent-test`; the issue number 277 is the `NNN` infix.

### Related PRs / Commits

- None yet.

### More Information

Interview: `docs/qa/qa-aed61f42-d131-4188-ac58-66de3cfcf9b8-pre-release-agent-acceptance-test-of-specmgr-in-a-container.md`.

Release SOP: `docs/sop/sop-98537416-0e6e-4a02-925f-974a17bfa10a-perform-a-release-of-biz-dfch-specmgr.md`.
