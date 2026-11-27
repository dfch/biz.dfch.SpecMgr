---
classification: null
created: '2026-11-26T18:48:28.901+01:00'
id: feat-277-agent-test
status: planning
type: feat
updated: '2026-11-27T13:19:28.000+01:00'
version: 1.0.0
---

# Feature: Pre-Release Agent Acceptance Test of specmgr in a Container

## Plan

### Overview

Today a new specmgr version is tested by hand only after it is published to TestPyPI (SOP 98537416-0e6e-4a02-925f-974a17bfa10a, "Perform a release of biz.dfch.specmgr"). At that point the version is already tagged and on an index, so defects are found late. This feature adds a pre-release agent acceptance test: an agent tests all specmgr functions in an isolated container against a not-yet-released commit, before anything is published. Addresses GitHub issue #277. The requirements come from the interview QA aed61f42-d131-4188-ac58-66de3cfcf9b8; the question numbers in brackets (e.g. [QA 1.0030]) point into it.

The test has two parts. The Claude Code part (`claude -p`) is the functional test of the whole surface. The OpenCode part (an oc-farm instance with the local vLLM model) only checks that the specmgr tools and resources and the harness files installed from the bundle are visible to an OpenCode agent.

### Requirements

- REQ-001: The test runs specmgr from a clean checkout of a given commit or branch, started with `uv run --directory <checkout>`; no wheel is built and nothing is uploaded to an index. The harness makes the checkout on the host with `git clone --no-local` from the local repository (a read-only source, so unpushed commits can be tested and nothing is ever pushed); the container gets only the run directory, never the host repository [QA 0.0020, 0.0030, 0.0040, 9.0010; clone source settled 2026-11-27, see Decisions Made].
- REQ-002: The functional test is driven by Claude Code, run headless with `claude -p` in its own container, authenticated with a token created by `claude setup-token` [QA 1.0010, 3.0030].
- REQ-003: The tested surface is read at run time from the server's registration (`list_tools`, `list_resources`, `list_resource_templates`, `list_prompts`) and from the CLI (`specmgr --help` recursively); a post-run coverage check fails the run if a registered item was never exercised. Coverage counts only the scripted pass and the deterministic MCP client step of REQ-019, never the exploratory pass; a tool call counts by its bare tool name, whichever MCP server entry (stdio or SSE) it went through [QA 1.0020, 1.0030].
- REQ-004: The test covers four areas: every MCP tool, every MCP resource, resource template and prompt, every CLI command, and the harness install (REQ-018); it includes the `similarity` extra (fastembed model), a real PlantUML backend (jar, binary or server, not only the structure-only floor) and the SSE transport in addition to stdio; each optional feature must be proven to have run for real, not in a fallback mode (ACC-014) [QA 1.0020, 1.0070].
- REQ-005: The scripted test plan exercises, per whole-body domain, the full lifecycle (create, get, list, update/edit, set_status through the FSM, set_classification, validate, delete), plus i18n variants, references and diagrams, and the main non-raising error results and raising usage errors (as defined by DEC 80305c52 and DEC 9080b37c, see Related Decisions). A seed area runs first in every run: it creates a fixed set of documents (at least two per whole-body domain, with cross-references between them) that stay until the run ends; the lifecycle steps create and delete their own documents, and the CLI, similarity, reference and diagram steps use the seed set [QA 1.0040].
- REQ-006: The run has two passes: a fixed, step-by-step scripted test plan committed in the repository (expected result per step), then an exploratory pass in which the agent designs its own tests from the registered surface; exploratory findings are advisory and never fail the run. The exploratory pass starts only after the deterministic checks of REQ-007 have run, and it works on its own copy of the data directory, so nothing it does can change a check result [QA 5.0010, 7.0020].
- REQ-007: The verdict combines the agent's per-function report from the scripted pass with deterministic checks (coverage, files on disk, `specmgr lint` over the created documents, expected step results, the Claude Code container checks of ACC-008); the checks run after the scripted pass and before the exploratory pass, and the run passes only if both agree [QA 1.0060].
- REQ-008: Every run starts from an empty, isolated data directory, and every variable of the `_envregistry` is set or unset deliberately. The harness reads the list inside the container from the registry of the checkout under test (after importing the server module, so every owning module has registered its variables), never from the host. The base-dir variables (today `SPECMGR_DOCS_DIR` and `SPECMGR_FEAT_DIR`) point into the run directory; `FASTEMBED_CACHE_PATH` points to the model cache in the image; `SPECMGR_TESTS_NO_DOTENV` is set, so no `.env` file is loaded; `SPECMGR_SIMILARITY_DISABLED` and `SPECMGR_FEAT_WARMUP_DISABLED` are unset; the `SPECMGR_PLANTUML_*` variables select the backend of the run; `SPECMGR_DIAGRAM_MAX_TITLE` is unset (default label limit); `SPECMGR_MCP_TRANSPORT`, `SPECMGR_MCP_HOST` and `SPECMGR_MCP_PORT` are unset for the stdio entry and set for the SSE server. A registry variable without a rule in the harness fails the run before the client step and is named. The repository's own `docs/` and `.specmgr/` are never read or changed [QA 5.0020].
- REQ-009: The OpenCode part runs in an oc-farm instance (dfch/biz.dfch.LlmOps feat-11, current branch state) on the oc-farm host `sys0`, which the harness reaches from the dev host with ssh; the instance is started with `launch --mcp-variant test` and the read-only `github-ro` profile, with the local vLLM model `qwen3.8-27b-bf16-896k`; it only checks that the specmgr tools and resources and the commands, agents and skills installed from the bundle (REQ-018) exist, and invokes nothing. Prompts are not part of this check, because OpenCode exposes no prompt surface to the agent; prompt registration is covered by the Claude part. If Task 100.120 finds that the instance can get the commit only from GitHub, a run on an unpushed commit skips the OpenCode part: the verdict then comes from the Claude Code part alone, and the report, the terminal summary and the run record show the OpenCode part as skipped with the reason [QA 1.0050, 1.0090, 3.0030, 3.0040].
- REQ-010: The Claude token is the only secret the harness passes into a container, and only into the Claude Code container; it is passed with `--env-file` from a `chmod 600` file on the host outside the repository, never as a command-line argument and never baked into an image. The harness passes no secret into the oc-farm instance. No GitHub push token and no PyPI/TestPyPI token is in any test container [QA 6.0010, 9.0010].
- REQ-011: Claude Code runs with `--dangerously-skip-permissions`; the Claude Code container is the isolation boundary, with an egress allowlist (the Anthropic API, PyPI as `pypi.org` and `files.pythonhosted.org`, and the PlantUML server if one is used; no fastembed model host, because the model is in the image; no GitHub, because the clone is made on the host; and no `sys0`, because only the OpenCode part uses it) and the hardening `--cap-drop ALL`, `--security-opt no-new-privileges` and memory/CPU/pids limits. The oc-farm instance keeps the egress and hardening of oc-farm itself (its REQ-023); the harness verifies and records them but does not impose them [QA 6.0020, 6.0030; per-container scope settled 2026-11-27, see Decisions Made].
- REQ-012: The run produces a terminal pass/fail summary with a non-zero exit code on failure, a `report.md` and a `report.json` per run directory, the full `stream-json` transcript (kept, not committed), and a run record that is committed to compare releases [QA 0.0050, 5.0030].
- REQ-013: The run compares the registered surface with the last PyPI release and lists removed or renamed tools, resources, prompts and CLI commands in the report; the last release is the newest non-yanked final version that the PyPI JSON API lists for `biz-dfch-specmgr`. A difference never fails the run, and neither does a failed lookup or install of the last release: the report then states that the diff is unavailable and why [QA 1.0080].
- REQ-014: The test is started by hand with a repository-only harness, `uv run python evals/agent-test/run.py`, that is not part of the wheel and is never imported from `src/` (the `evals/c4-skills/` pattern); it takes the commit or branch to test [QA 0.0010, 4.0010, 7.0010, 7.0030; revised 2026-11-27, see Decisions Made].
- REQ-015: The harness has an option to run a single area or domain, streams live progress to the terminal, has no fixed time or cost limit, and records wall time and token usage [QA 2.0010, 2.0020, 4.0020].
- REQ-016: The Claude Code part works under rootless Docker on the dev host, with Python 3.13 in the container; the Docker mode of the oc-farm host is oc-farm's own [QA 3.0010, 3.0020].
- REQ-017: The runner keeps the agent behind one interface, so another agent or model can replace Claude Code later without a redesign [QA 8.0010].
- REQ-018: The harness install is tested: in the Claude part, a scripted step installs every file of the server under test's `specmgr://harness-bundle` into a fresh, empty setup directory under the run directory, following the bundle's `instructions`; a deterministic check compares each installed file's `path` and `sha256` with the bundle. The OpenCode existence check reads this installed setup, by the mechanism Task 100.120 decides [QA 1.0020, 1.0050].
- REQ-019: MCP items that the headless agent cannot reach (decided in Task 100.100, e.g. prompts, which Claude Code exposes as interactive slash commands) are exercised by a deterministic MCP client step of the runner (`get_prompt` with sample arguments, `read_resource` per resource and per template with a sample URI); its results count toward coverage and are reported as exercised by the client, not by the agent. Every registered prompt is also carried out by the agent: if the headless agent cannot invoke a prompt itself, the client renders it and the runner sends the rendered text to the agent as a scripted step, with the expected result of that step defined in the plan (e.g. the document the prompt creates exists and lints clean). Questions that a prompt tells the agent to ask are answered in advance by the scripted step, so the flow runs without a person [QA 1.0020, 1.0030; prompt execution decided 2026-11-27, see Decisions Made].

### Acceptance Criteria

- [ ] ACC-001: `uv run python evals/agent-test/run.py --ref <commit>` on the dev host (rootless Docker) clones exactly that commit from the local repository into the run directory on the host, starts specmgr from it inside the Claude Code container with `uv run --directory`, and the report records the commit SHA, `specmgr://version` of the server under test and the container's Python version, which is 3.13 (REQ-001, REQ-016).
- [ ] ACC-002: The built wheel and sdist contain no `evals/agent-test/` file, `pyproject.toml` gains no `[project.optional-dependencies]` extra and no `[tool.setuptools]` entry for it (a `[dependency-groups]` group, if a dependency is needed, is allowed), nothing under `src/` imports it, and `specmgr --help` shows no new command (REQ-014).
- [ ] ACC-003: The report lists every registered tool, resource, resource template, prompt and CLI command with its result and with who exercised it (agent or client step); a tool called through both MCP server entries is listed once; if one item is removed from the scripted plan and the client step, the coverage check fails the run and names that item, also when the exploratory pass happened to exercise it (REQ-003, REQ-004, REQ-019).
- [ ] ACC-004: The scripted plan covers the lifecycle of all 14 whole-body domains, i18n for the 13 language-aware domains, references and diagrams, and the error results named in REQ-005; the report shows one result per step with expected and actual values (REQ-005, REQ-006).
- [ ] ACC-005: A run against a commit with a deliberately injected defect (e.g. a broken `set_status` transition) fails, and the report names the failing step, the agent's finding and the deterministic check that confirmed it (REQ-007).
- [ ] ACC-006: The deterministic checks after the scripted pass show that the server checkout is unchanged by the CLI commands (they run in their own copy), that every document the scripted pass created is in the run's own data directory, and that `specmgr://config` of the server under test reports every base-dir variable set and resolved inside the run directory; at the end of the run, the host repository's `docs/` and `.specmgr/` are byte-unchanged (REQ-008).
- [ ] ACC-007: The OpenCode part reports the presence of the specmgr tools and resources and of every command, agent and skill installed from the bundle in REQ-018, and records zero tool invocations of the model; the report states that prompts are not checked in this part. If the OpenCode part is skipped (REQ-009), the report, `report.json`, the terminal summary and the run record show it as skipped with the reason, and the exit code depends on the Claude Code part only (REQ-009, REQ-018).
- [ ] ACC-008: `docker inspect` of the Claude Code container shows no secret in the command line, the entrypoint or the image (config, environment and history), the Claude token as the only secret in the environment, `CapDrop: [ALL]`, `no-new-privileges` and the resource limits, and a request to a host outside the allowlist (including GitHub and `sys0`) fails from inside it; each of these is a recorded check result; `docker inspect` of the oc-farm instance shows no secret passed by the harness, and its hardening is recorded in the report as found (REQ-010, REQ-011).
- [ ] ACC-009: A run writes `report.md`, `report.json` and one transcript per pass, prints the summary, and exits 0 on pass and non-zero on fail; the committed run record contains the Claude Code version, the auth mode (subscription token, without the token), the container's Python version and the oc-farm image id (or the skip reason of the OpenCode part), and contains no transcript and no secret (REQ-002, REQ-012, REQ-016).
- [ ] ACC-010: The report contains the surface diff against the last PyPI release; a run where the diff is not empty still passes if every check passes; a stub run where the PyPI lookup fails still passes and the report states that the diff is unavailable (REQ-013).
- [ ] ACC-011: `--area <name>` (e.g. one domain, or `cli`) runs only the seed area and that area, with the coverage check limited to that area; progress lines appear in the terminal while the agent runs; the report records wall time and token usage (REQ-015).
- [ ] ACC-012: The agent driver is one module behind a documented interface; a stub driver used in the unit tests runs the full pipeline without Claude (REQ-017).
- [ ] ACC-013: A stub-driver run whose exploratory pass reports a failure exits 0 when every scripted step and every deterministic check passes, and the report lists the finding as advisory; the same holds for a stub run whose exploratory pass deletes or changes a document that the scripted pass created (REQ-006, REQ-007).
- [ ] ACC-014: Deterministic checks prove that the optional features ran for real; the run fails if one does not hold: `specmgr://config` reports `plantuml.selected` other than `none` and a `validate_plantuml` result reports a real backend in `checked_by` with `source_state` `ok`; `find_related` and `find_similar_text` return results that are not `{available: false}` with at least one hit over the seed documents; at least one scripted step succeeded through the SSE server entry of the MCP config, as the server-name prefix of the call in the transcript shows (REQ-004).
- [ ] ACC-015: After the harness-install step, every file of the bundle exists in the setup directory with a matching `sha256`; a stub-driver run with one installed file missing or changed fails the check and names the file (REQ-018).
- [ ] ACC-016: For every registered prompt, the report shows the client's render result and the result of the agent carrying out the rendered text (or the prompt itself, if the agent can invoke it), against the expected result of its step (REQ-019).

### Scope

#### Included

- The repository-only harness `evals/agent-test/` (launcher `run.py`, inner package `agent_test/`, plan files, committed `results/`).
- A small Claude Code container image (Python 3.13, uv, Claude Code, PlantUML backend, the fastembed model in its cache) and its egress allowlist.
- The scripted test plan files (per area), the exploratory pass prompt, the surface discovery, the coverage check, the release diff, the deterministic checks, and the report.
- The harness-install test from `specmgr://harness-bundle` and the OpenCode existence check through an oc-farm instance.
- Unit tests with a stub agent driver; one recorded end-to-end run against `dev` HEAD.

#### Explicitly Out Of Scope

- Integration into the release SOP (SOP 98537416) or CI [QA 0.0010, 8.0020].
- Testing the built wheel or sdist; packaging defects stay covered by the TestPyPI check [QA 0.0040].
- Python 3.11 and 3.12; CI covers them with the unit tests [QA 3.0010].
- Rootful Docker and Podman as tested targets (rootful is expected to work, but is not a criterion).
- Changes to oc-farm itself (dfch/biz.dfch.LlmOps feat-11).
- Functional testing through OpenCode; the OpenCode part is an existence check only.

### Dependencies

#### Depends On

- dfch/biz.dfch.LlmOps feat-11 (oc-farm): the image `oc-farm:2.2.5`, `launch --mcp-variant test`, the `github-ro` profile, as on its branch `feat-11` (commit `ff3deb6`); no wait for its merge or Phase 170. Each run record stores the image id (at planning time `sha256:01c36052675a…`), so a rebuilt image under the same tag is visible [QA 3.0040].
- The oc-farm host `sys0` for the OpenCode part: ssh access from the dev host, the `oc-farm` CLI (`~/.local/bin/oc-farm`), the image `oc-farm:2.2.5` and the local vLLM endpoint, all on `sys0` (the dev host is a different machine).
- A Claude subscription token from `claude setup-token`.

#### Blocks

- A later release-SOP or CI integration of this test (not planned).

### Design Notes

Requirements source: QA aed61f42-d131-4188-ac58-66de3cfcf9b8.

Patterns to reuse, not code to import: `evals/c4-skills/` (feat-250, feat-274) for preflight, container user flags under rootless Docker (`--user 0:0`), sequential trials, NDJSON event parsing and the `report.md`/`report.json` split; oc-farm REQ-010/REQ-012/REQ-023 for secrets, mounts and hardening.

Claude Code part, one run, in this order:

1. On the host, `git clone --no-local <local repository> <run>/checkout` and check out `--ref` (no network, no push; ACC-005's defect commit lives on a throwaway local branch that is never pushed); clone `<run>/cli-checkout` the same way; copy the CLI input fixtures from `evals/agent-test/plans/fixtures/` to `<run>/cli-inputs/`.
2. Start the container with the run directory as the only mount. The harness runs every later container step with `docker exec`, so the same container serves the whole run.
3. Inside, `uv sync --frozen --all-extras` in each of the two checkouts (each has its own environment); read the `_envregistry` of the server checkout and set every variable per REQ-008, with the base-dir variables pointing at the empty `<run>/data/`; start the SSE server in the background; write the scripted MCP config with one `specmgr` stdio entry (`uv run --frozen --directory <checkout> specmgr mcp`) plus one entry for the SSE server.
4. Run the deterministic MCP client step (REQ-019).
5. Scripted pass: `claude -p --output-format stream-json --dangerously-skip-permissions --mcp-config ...` with the scripted plan, seed area first (REQ-005).
6. Deterministic checks (REQ-007, Task 150.100). The checks that need specmgr (`specmgr lint --all` over `<run>/data/`, the `specmgr://config` read) run in the container with the server checkout's code; the file, `sha256`, `git status` and `docker inspect` checks run on the host over the run directory; the egress probe runs from inside the container.
7. Exploratory pass: copy `<run>/data/` to `<run>/data-exploratory/` and run a second `claude -p` call with the exploratory prompt and an MCP config with only a stdio entry whose base-dir variables point at that copy. Its findings, and any change it makes to the run directory, are advisory; no check reads the run directory again after this step, except the host-repository check of ACC-006, which the container cannot affect because the host repository is not mounted.
8. Run the release diff in the container, stop the SSE server and the container, run the OpenCode part on `sys0` (Phase 160), and write the report.

The host side tees the stream to the terminal (live progress) and to the transcript files (one per pass).

CLI execution context: the CLI commands run in the second copy of the checkout (`<run>/cli-checkout`, with its own environment from step 3), never in the server checkout, as scripted steps of the `cli` area that run after the seed area. The working directory is the CLI copy for every command; the base-dir variables point at `<run>/data/` (the seed documents); every output path (`--out`, `--output-dir`, written diagrams) is under `<run>/`. The expected result per command:

- `version`: exit 0, and the version equals the one `specmgr://version` reports.
- `docs`, `mcp-docs`, `schema`, `harness-bundle`: exit 0 and no change in `git status` of the copy on a clean commit (`harness-bundle` needs `.opencode/` in its working directory, which the copy has).
- `coverage-badge`: a fresh clone has no `.coverage`, so the first step expects the documented failure (non-zero exit, the "No .coverage file found" message, nothing written); a second step first runs `uv run --frozen coverage run -m biz.dfch.specmgr version` in the copy (the `.coverage` file it writes is gitignored) and then expects exit 0 with `docs/coverage.svg` as the only possible change in `git status`.
- `unused-code` and `unused-code --test`: the plan file states the expected exit code of each, set from a run on `dev` HEAD when the step is written (Task 140.100); `git status` stays unchanged.
- `req-parse`: on a valid REQ fixture in `<run>/cli-inputs/`, exit 0 and JSON output; on a broken fixture, exit 1 with the parse error.
- `mdformat`: on a non-canonical fixture in `<run>/cli-inputs/`, `--dry-run` exits 1 and leaves the file unchanged; without `--dry-run` it exits 1 and the file becomes canonical; a second run exits 0.
- `lint`: `--all` over the seed documents exits 0; a path-mode run on a broken fixture exits 1 and prints the repair pointer.
- `diagram uc all` and `diagram refs all` with `--out <run>/diagrams/`: exit 0; the same commands with `--check` then exit 0.
- `plantuml-check` on a diagram written by the previous step exits 0 with the real backend in `checked_by`; on a broken fixture it exits 1.
- `plantuml-encode` on the same diagram exits 0, and its output equals the `plantuml_encode` tool result for the same text.
- `mcp`: it blocks, so stdio is started with a timeout and an MCP `initialize` handshake, and SSE is started in the background on its own port, probed and stopped.

The "created documents" check of Task 150.100 reads only `<run>/data/`, so files the CLI writes in the copy or in `<run>/cli-inputs/` and `<run>/diagrams/` are never counted as created documents.

Harness install (REQ-018): a scripted step makes the agent read `specmgr://harness-bundle` and follow its `instructions` into `<run>/harness-setup/` (an empty directory); the deterministic check reads the bundle directly through the client step and compares every `path` and `sha256`. Task 100.120 decides how the OpenCode instance on `sys0` sees this setup without changing oc-farm (e.g. the harness copies `<run>/harness-setup/` to `sys0` with `scp` or `rsync` over ssh and into the instance's clone before OpenCode starts); if no such way exists, the fallback is the instance's own checkout of the same commit, whose `.opencode/` tree equals the bundle by the `specmgr-harness-bundle` drift hook, and the report states which source was used.

OpenCode host: oc-farm and its image are on `sys0`, not on the dev host. The harness runs every oc-farm step on `sys0` over ssh (host given by `--oc-host`, default `sys0`): `oc-farm launch`, the existence check, `docker inspect` of the instance, the image id read and `oc-farm rm`. Task 100.120 decides how the instance gets the commit under test without a push (e.g. a `git bundle` of the host clone copied over ssh); if only a clone from GitHub works, REQ-009's skip applies to unpushed commits. An unreachable `sys0`, a missing `oc-farm` CLI or a missing image is a preflight failure, not a skip.

Prompt execution (REQ-019): a prompt is rendered text, so the agent does not need a prompt surface of its own. The client renders each prompt with the arguments from the plan step, and the runner sends that text to the agent, together with the answers to any questions the flow asks and a note to use them instead of asking. The step's expected result is the outcome on disk or in the tool results, not the agent's wording. The OpenCode part does not do this, because carrying out a prompt calls tools, and that part is an existence check only (REQ-009).

Coverage source: coverage counts the tool calls of the scripted-pass transcript, the scripted step results and the client step results, never the exploratory transcript, so ACC-003 stays deterministic. Claude Code names an MCP tool `mcp__<server>__<tool>`, with the server name of the MCP config entry; the coverage check strips that prefix and matches the bare tool name, so a tool called through the stdio and the SSE entry counts once. The SSE proof of ACC-014 reads the prefix before it is stripped.

Security scope per container: the harness owns the Claude Code container (allowlist, hardening, the token as the only secret). It does not own the oc-farm instance: it passes no secret into it, does not change its configuration, and only records what `docker inspect` shows.

Surface discovery: a small MCP client step (stdlib plus the `mcp` package of the checkout) lists the registered surface before the agent runs; the CLI surface comes from `specmgr --help` per command group. The coverage check matches the transcript's tool calls and the plan's step results against that list.

Release diff: inside the container, read the newest non-yanked final version from `https://pypi.org/pypi/biz-dfch-specmgr/json`, then run the same discovery against it (`uvx --from biz-dfch-specmgr[mcp]==<last>`); names only, no result-shape comparison. Both use only `pypi.org` and `files.pythonhosted.org`. If the lookup or the install fails, the report states that the diff is unavailable and why, and the run verdict does not change (REQ-013).

Fastembed model: the model is downloaded when the image is built and is in the image's cache, so the container needs no model host at run time. Task 100.130 verifies that the model loads from that cache with no network; if the cache must be writable, the harness copies it into the run directory at the start and points `FASTEMBED_CACHE_PATH` at the copy.

Egress allowlist under rootless Docker: firewall rules inside the container need `NET_ADMIN`, which conflicts with `--cap-drop ALL`. The Phase 100 spike decides the mechanism (e.g. an HTTP(S) proxy sidecar on an internal network, with the test container on an `--internal` network).

Harness layout (Decisions Made 2026-11-27, which resolved the QA's open decisions D1 and D2): the `evals/c4-skills/` layout, reused as is.

```
evals/agent-test/
├── run.py          # thin launcher: puts the harness root on sys.path, calls agent_test.cli.main
├── README.md       # prerequisites (Docker, token file, oc-farm), how to run
├── agent_test/     # driver interface, runner, discovery, coverage, release diff, checks, report
├── plans/          # scripted test plan per area, exploratory prompt, fixtures/ (CLI inputs)
├── results/        # committed run records (small, no transcript, no secret)
└── work/           # gitignored: run directories, clones, transcripts
```

The launcher knows its own location, so the committed run records go to `evals/agent-test/results/` next to it, independent of the current directory (`--out` overrides it). Unit tests live in their own package `tests/evals/agent_test/` (with its own `__init__.py`, so the modules import as `tests.evals.agent_test.*` and a generic name such as `test_cli_main.py` cannot collide with the c4-skills tests in `tests/evals/`) and their own `conftest.py`, which puts `evals/agent-test/` on `sys.path`. The parent `tests/evals/conftest.py` still applies to the subdirectory: it puts `evals/c4-skills/` on `sys.path` too (harmless, the package names differ); its Docker gate is not needed, because the unit tests mock Docker and ssh (Task 170.100). The ACC-002 packaging test is one test function that builds the wheel and the sdist into a temporary directory and checks both, so the build runs once per pytest run, whichever xdist worker collects it; if that adds more than about 30 s to the pre-commit `pytest` hook, it goes behind a marker excluded by `addopts`, as `embedding_model` is, and Task 170.100 runs it explicitly. The harness uses the standard library plus the packages already in the environment of `uv sync --all-extras`; a new dependency, if one is needed, goes into a new PEP 735 `[dependency-groups]` group `agent-test` in `pyproject.toml`, never into an `[project.optional-dependencies]` extra (note that `dev` there is a published extra, not a group). `uv sync --all-extras` does not install that group, so the harness is then started with `uv run --group agent-test python evals/agent-test/run.py`, and `evals/agent-test/README.md` says so.

### Related Decisions

- DEC e369ee2e-3353-4f92-991c-6367d76d832e: feature folders under `.specmgr/feat/`.
- DEC 9c687bb1-8ee7-41c8-84ec-07606356bc73: local enforcement via pre-commit; this test is manual and not a hook.
- DEC 80305c52-102e-4833-a233-3468bef29e11: the caller-visible error text of raising tools (`SpecMgrServer.call_tool`); defines the expected results of the usage-error steps (REQ-005).
- DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c: the non-raising `ParseFailureResult` of `get_<d>` and its byte-identity with the `list_<d>` failed row; defines the expected results of the parse-failure steps (REQ-005).

### Task List

#### Phase 100: Spike (verify the open facts before building)

- [ ] Task 100.100: Verify `claude -p` headless in a container with the `claude setup-token` token from an env file (variable name, stream-json event shape, MCP config flag, `--dangerously-skip-permissions`, how the version and auth mode can be read without the secret), under rootless Docker; verify whether the headless agent can read MCP resources and resource templates and invoke MCP prompts, and record which items need the client step of REQ-019.
- [ ] Task 100.110: Verify the egress allowlist mechanism for the Claude Code container under rootless Docker together with `--cap-drop ALL` (proxy sidecar on an `--internal` network or an alternative); record the chosen mechanism.
- [ ] Task 100.120: Verify, without changing oc-farm and with every step run on `sys0` over ssh from the dev host (Design Notes "OpenCode host"), whether an instance with `launch --mcp-variant test` and the `github-ro` profile can run on a given specmgr commit (its own fresh clone, and the fixed path `/home/oc/src/biz.dfch.SpecMgr` of its `mcp-test.json`), and whether it can get an unpushed commit (e.g. a `git bundle` copied over ssh) or only a pushed one (then REQ-009's skip applies); how the installed setup of REQ-018 is copied to `sys0` and reaches the instance (or that the fallback of Design Notes applies); how the existence check can list tools, resources, commands, agents and skills without a model tool call; how the image id and the instance's hardening are read with `docker inspect` on `sys0`.
- [ ] Task 100.130: Verify the PlantUML backend in the container (jar, binary or server), that the fastembed model downloaded at image build loads from the image's cache with no network (or needs the writable copy of Design Notes "Fastembed model"), and the SSE transport reachable from Claude Code in the container.
- [x] Task 100.140: Decide D1 and D2 (the QA's open decisions) with the owner; record them in Decisions Made. (2026-11-27: both resolved by moving the harness to `evals/agent-test/`, see Decisions Made.)

#### Phase 110: Harness skeleton

- [ ] Task 110.100: Create `evals/agent-test/` (launcher `run.py`, inner package `agent_test/`, `README.md`, `plans/fixtures/`, `results/`, gitignored `work/`) and the test package `tests/evals/agent_test/` with its own `__init__.py` and its own `conftest.py` path insertion; add one test function that builds the wheel and the sdist once and checks that neither contains any of it and that nothing in `src/` imports it, and measure its cost in the pre-commit hook (ACC-002).
- [ ] Task 110.110: Implement the option parsing (`--ref`, `--area`, `--out`, `--token-file`, `--oc-host`) and the preflight (Docker mode, Claude Code image presence and id, token file mode `600`, `--ref` resolvable in the local repository; `--oc-host` reachable over ssh, the `oc-farm` CLI and the image `oc-farm:2.2.5` present there, and its image id), recorded in the run record; the `--area` selection itself is Task 140.120.
- [ ] Task 110.120: Define the agent driver interface and a stub driver for the unit tests (ACC-012).

#### Phase 120: Claude Code container and runner

- [ ] Task 120.100: Write the Claude Code image (Python 3.13, uv, Claude Code, PlantUML backend, the fastembed model downloaded at build time into its cache) and its build step.
- [ ] Task 120.110: Implement the run order of Design Notes: host-side `git clone --no-local` of `--ref` into the run directory (server checkout and CLI copy) and the CLI fixtures copy, the single run-directory mount, `uv sync` in both checkouts, the `_envregistry` read and the variable rules of REQ-008 (an unknown variable fails the run before the client step), the empty data directory, the background SSE server, the scripted MCP config (stdio and SSE) and the exploratory MCP config (stdio only, on the data copy), hardening flags and the egress mechanism from Task 100.110 for the Claude Code container (ACC-001, ACC-006, ACC-008).
- [ ] Task 120.120: Implement the Claude Code driver: `claude -p --output-format stream-json`, live progress to the terminal, one transcript file per pass, wall time and token usage, Claude Code version and auth mode (ACC-009, ACC-011).
- [ ] Task 120.130: Implement the deterministic MCP client step for the items Task 100.100 found unreachable for the agent (`get_prompt`, `read_resource`), the hand-over of each rendered prompt to the agent as a scripted step, and the direct `specmgr://harness-bundle` and `specmgr://config` reads the checks need (REQ-019, ACC-003, ACC-016).

#### Phase 130: Surface discovery, coverage and release diff

- [ ] Task 130.100: Implement the surface discovery of the server under test (tools, resources, resource templates, prompts) and the CLI (ACC-003).
- [ ] Task 130.110: Implement the coverage check over the scripted-pass transcript, the scripted step results and the client step results, never the exploratory transcript, with the server-name prefix stripped so each tool counts once; a missing item fails the run and is named (ACC-003).
- [ ] Task 130.120: Implement the advisory surface diff against the last PyPI release, with the version lookup from the PyPI JSON API and the "diff unavailable" result when the lookup or install fails (ACC-010).

#### Phase 140: Test plan and exploratory pass

- [ ] Task 140.100: Write the scripted test plan files per area (the seed area of REQ-005 first, then one per whole-body domain, i18n, references/diagrams, general tools, resources, prompts, CLI, similarity, PlantUML, SSE, harness install) with an expected result per step and a machine-readable step-result format, plus the CLI input fixtures in `plans/fixtures/` (a valid and a broken REQ, a non-canonical markdown file, a broken `.puml`); the similarity, reference, diagram and CLI areas use the seed documents; the prompts area has one step per registered prompt with its arguments, the answers to its questions and its expected outcome (ACC-004, ACC-014, ACC-015, ACC-016).
- [ ] Task 140.110: Write the exploratory pass prompt; its findings are reported as advisory (REQ-006).
- [ ] Task 140.120: Implement `--area` selection over the plan files (the seed area always runs first) and the coverage check limited to the selected area (ACC-011).
- [ ] Task 140.130: Implement the CLI execution context of Design Notes: the CLI copy with its own environment, the working directory and base-dir variables per command, the expected result of every CLI command in the list there (incl. the two `coverage-badge` steps), the timeout and handshake for `specmgr mcp` stdio, and the background start, probe and stop for SSE (ACC-003, ACC-006).

#### Phase 150: Verdict and report

- [ ] Task 150.100: Implement the deterministic checks, run between the scripted and the exploratory pass at the places Design Notes names (step results against expectations, files in `<run>/data/`, `specmgr lint --all` over `<run>/data/` in the container with the server checkout's code, the server checkout unchanged, `specmgr://config` base directories inside the run directory, the optional-feature proofs, the harness-install `sha256` comparison; the Claude Code container checks of ACC-008: `docker inspect` with no secret in the command line, entrypoint or image, the token as the only secret in the environment, `CapDrop`, `no-new-privileges` and the limits, and the egress probe to a host outside the allowlist, incl. GitHub and `sys0`, which must fail), the host-repository check of ACC-006 at the end of the run, and their combination with the agent's scripted-pass report, with exploratory findings as advisory only (ACC-005, ACC-006, ACC-008, ACC-013, ACC-014, ACC-015).
- [ ] Task 150.110: Write `report.md`, `report.json`, the terminal summary and the exit code, incl. a skipped OpenCode part; write the committed run record (commit SHA, versions, auth mode, Python version, oc-farm image id or the OpenCode skip reason, wall time, token usage) without transcript or secret (ACC-007, ACC-009).

#### Phase 160: OpenCode existence check

- [ ] Task 160.100: Implement the oc-farm part on `--oc-host` over ssh with the mechanism of Task 100.120: copy the commit and the installed setup of REQ-018 (or use the recorded fallback) to the host, launch an instance on the same commit, run the existence check, record the instance's hardening as found, collect the result into the report, remove the instance; skip the part with the reason when REQ-009's skip applies (ACC-007, ACC-008).

#### Phase 170: Quality gate, documentation and end-to-end run

- [ ] Task 170.100: Unit tests for every module with the stub driver and mocked Docker and ssh, including: the full pipeline with the stub driver (ACC-012); an item removed from the stub plan and the client step, which fails the coverage check and is named even though the stub exploratory transcript calls it, and a tool called through both server entries counted once (ACC-003); the advisory exploratory run and the exploratory run that deletes or changes a scripted document (ACC-013); the changed-install-file run (ACC-015); the failed PyPI lookup (ACC-010); the skipped OpenCode part (ACC-007); an unknown `_envregistry` variable failing the run before the client step (REQ-008); ruff, vulture and the full pytest suite green, the ACC-002 packaging test included if it is behind a marker; `specmgr docs` regenerated.
- [ ] Task 170.110: Document the harness (`evals/agent-test/README.md`, a pointer in AGENTS.md, CHANGELOG `[Unreleased]`), including the token setup, the ssh access to `sys0` and the oc-farm prerequisite, and the `uv run --group agent-test` start if Task 110.100 or a later task added that group.
- [ ] Task 170.120: Run end to end against `dev` HEAD and commit the run record (ACC-001, ACC-003, ACC-004, ACC-006, ACC-007, ACC-008, ACC-009, ACC-010, ACC-011, ACC-014, ACC-015, ACC-016).
- [ ] Task 170.130: Run against a commit with an injected defect on a throwaway local branch (never pushed, deleted afterwards) and confirm the run fails with the expected finding (ACC-005).

## Progress

### Current Status

**As of 2026-11-27**: Plan created from QA aed61f42-d131-4188-ac58-66de3cfcf9b8 and GitHub issue #277. Nothing is implemented. D1 and D2 are resolved (2026-11-27): the test is a repository-only harness under `evals/agent-test/`, not a `specmgr` CLI command. The findings of both refinement rounds of 2026-11-27 are applied to the plan (see Updates). Start with Phase 100 (spike), Tasks 100.100 to 100.130.

### Blockers

- None.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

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
