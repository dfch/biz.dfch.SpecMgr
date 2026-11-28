# agent-test harness (feat-277)

Pre-release agent acceptance test of specmgr: an agent (Claude Code, headless)
tests the specmgr surface of a not-yet-released commit in a hardened container.
The plan is `.specmgr/feat/feat-277-agent-test/README.md`.

Development-only and repository-only: not part of the wheel, not named in
`pyproject.toml`, never imported from `src/`. Standard library only (plus the
packages `uv sync --all-extras` installs).

**Status: discovery, plan format and coverage (Phase 220).** A run clones the
commit, starts the hardened environment, reads the registered surface (MCP and
CLI), loads the plan files, runs the seed call, reads the seed ids, runs one
agent call per area, matches every step to the transcript, checks it and
computes the coverage. The deterministic checks, the report and the OpenCode
part are still placeholder stages, so a run ends `incomplete` or `fail` (exit
code 1), never `pass`.

**Only two small plans exist yet** (`seed` with one DEC document, and a
handful of `dec` steps); the real plan content is Phase 230. The ownership
check is ON by default, so a run fails at `load_plans` for every registered
item that no plan owns (about 210 today). Until the plans are complete, give
`--no-enforce-ownership`: the unowned items are then only listed (in
`plans.json` and `coverage.json`).

## Layout

```
evals/agent-test/
├── run.py              # thin launcher: puts this directory on sys.path, calls agent_test.cli.main
├── README.md           # this file
├── agent_test/         # the importable package
│   ├── config.py       # locations, defaults (limits, image tags, allowlist, container paths), RunConfig
│   ├── host.py         # the Docker, git and ssh wrappers (replaced in the unit tests)
│   ├── preflight.py    # run-order step 1: Docker mode, images, token file mode, --ref, oc-farm host
│   ├── workspace.py    # the run directory: clones, data directories, fixtures, scratch repository
│   ├── environment.py  # image build, network, sidecars, container, token env file, MCP configs, teardown
│   ├── egress_proxy.py # the allowlisting CONNECT proxy (runs as a mounted file in the proxy sidecar)
│   ├── envrules.py     # one explicit rule per _envregistry variable (REQ-008)
│   ├── driver.py       # the agent driver interface, the stub driver, the Claude Code driver
│   ├── mcpclient.py    # the runner's own MCP client, host side (docker exec)
│   ├── container_client.py  # ... and the script it runs inside the container
│   ├── surface.py      # the discovery: the MCP surface and the CLI help walk
│   ├── plans.py        # the plan files: loader, validation, placeholders, ownership, rendering
│   ├── expressions.py  # the expected-result expressions
│   ├── seeds.py        # the seed ids (list_<type> through the runner's client)
│   ├── transcript.py   # the transcript reader, the step matcher, the agent's report
│   ├── coverage.py     # the coverage check
│   ├── pipeline.py     # the ordered, replaceable stages and the verdict
│   └── cli.py          # the options and the entry point
├── docker/Dockerfile   # the Claude Code image (Python 3.13, uv, Claude Code, the fastembed model)
├── plans/              # index.toml (the area order), one TOML plan file per area, fixtures/
├── results/            # committed run records (small, no transcript, no secret)
└── work/               # gitignored: run directories and results directories
```

## Prerequisites

- Rootless Docker on the dev host, and the image `plantuml/plantuml-server:tomcat`
  present locally (the preflight does not pull).
- The Claude Code image `specmgr-agent-test:local`: give `--build-image` on the
  first run and after a change of `docker/Dockerfile` (the build needs the
  network; it downloads Claude Code and the fastembed model).
- A Claude subscription token from `claude setup-token`, stored as a raw token
  file with mode 600 outside the repository (default
  `~/.config/specmgr-agent-test/claude-token`). The preflight checks the file
  with `stat` only.
- For the OpenCode part only: ssh access to the oc-farm host (`--oc-host`).
  Without it, give `--skip-opencode`.

## How to run

```bash
uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode --build-image
uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode
uv run --frozen python evals/agent-test/run.py --ref <commit> --oc-host <ssh-host>
uv run --frozen python evals/agent-test/run.py --ref <commit> --area dec --skip-opencode
uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode --no-enforce-ownership
```

Exit codes: `0` pass, `1` fail or incomplete, `2` usage error.

`--area <name>` runs the seed area and that one area, with the coverage check
limited to the items that area owns. `--no-enforce-ownership` switches off the
failure for registered items that no plan owns (see "Areas and ownership").
The harness itself is not part of the commit under test: `--ref` selects the
specmgr that is tested, and the plans are the ones of the working tree.

## Results of a run

Everything a run finds is written to `work/<run-id>.results/` (a sibling of
the run directory, never mounted into the container) as soon as it is known:

| File | Written by | Content |
| --- | --- | --- |
| `surface.json` | `discover_surface` | the registered tools, resources, resource templates, prompts (with arguments) and CLI commands, and the counts |
| `plans.json` | `load_plans` | the areas, the selected areas, the step ids, the owned items, and the ownership check (problems, unowned items) |
| `prompts/<call>.txt` | `load_plans`, `resolve_seed_ids` | the prompt of each agent call exactly as sent (the rendered plan text or the slash command) |
| `transcripts/<call>.ndjson` | the driver | the full `stream-json` transcript of each agent call |
| `seed-ids.json` | `resolve_seed_ids` | the value of every `{{seed.*}}` placeholder |
| `steps.json` | `coverage` | one entry per step: expected, actual (from the transcript), the outcome per expression, the agent's own report |
| `coverage.json` | `coverage` | per kind the covered items (with the call, the server entry and the step that exercised each) and the missing items, each with its owner |

## Plan files

The scripted test plan is `plans/index.toml` plus one TOML file per area,
`plans/<area>.toml`. The loader (`agent_test/plans.py`) validates everything
before the first agent call and names every problem in one error.

### The index

```toml
# plans/index.toml
areas = ["seed", "dec", "req", "general", "transports", "prompts"]
```

`areas` is the run order. Every listed area needs its file, and every
`*.toml` file in `plans/` must be listed. `seed` must be first; `prompts`, when
it exists, must be last. An area name matches `[a-z][a-z0-9-]*`; `index` is
reserved.

### A plan file

```toml
# plans/dec.toml
area = "dec"                       # required; must be the file name
description = "the decision (dec) domain, on the seed decision."   # required; one sentence, shown to the agent
servers = ["specmgr"]              # optional; default ["specmgr"]. See "MCP server entries".

[owns]                             # optional; the items this area owns. See "Areas and ownership".
tools = ["get_dec", "list_dec"]
resources = ["specmgr://dec/template"]
resource_templates = []            # e.g. "specmgr://i18n/headings/{language}"
prompts = []
cli = ["version"]                  # the path of a leaf command: "version", "diagram uc"

[[step]]                           # one table per step, in the order the agent must work
id = "dec.get"                     # required; "<area>.<name>", matches [a-z0-9][a-z0-9._-]*, unique in the plan
kind = "tool"                      # required; tool | resource | prompt | cli | shell
item = "get_dec"                   # the exercised item (not for kind = "shell")
instruction = 'Call the tool get_dec with id "{{seed.dec_main}}" and no other argument.'
expected = "the parsed document with the status draft."   # the expected result, for the agent to read
expect = [                         # required; the machine check: every expression must hold
  { is_error = false },
  { path = "frontmatter.id", equals = "{{seed.dec_main}}" },
]
```

Unknown keys are errors, at every level.

### Step kinds

| `kind` | Exercises | `item` | Other fields | Matched to (in the transcript) |
| --- | --- | --- | --- | --- |
| `tool` | an MCP tool | the bare tool name (`get_dec`) | `instruction`, `expected` (both required) | the next call of `mcp__<server>__<item>` |
| `resource` | an MCP resource or resource template | the registered URI, or the registered template | `instruction`, `expected` (required); `uri` (required for a template item, forbidden otherwise): the concrete URI to read | the next `ReadMcpResourceTool` read of that URI (`uri`, else `item`) |
| `cli` | a CLI command | the path of the leaf command (`version`, `diagram uc`) | `command` (required, one line, must contain `specmgr <item>`), `expected` (required), `instruction` (optional, shown before the command) | the next `Bash` call whose command runs `specmgr <item>` |
| `shell` | nothing (a `cp` or `rm` of a fixture, a `git status`) | not allowed | `command` (required, one line), `expected` (required), `instruction` (optional) | the next `Bash` call whose command contains `command` (white space normalised) |
| `prompt` | an MCP prompt | the prompt name (`create_dec`) | `arguments` (optional): the text after the slash command. No `instruction`, no `expected`. | its own agent call (see "Prompt steps") |

For a `cli` and a `shell` step, write the command WITHOUT the exit-code echo:
the renderer appends `; echo "EXIT=$?"`, and the reader takes the exit code
from the last output line `EXIT=<n>`. Because `$?` is the status of the last
command, write one command per step (a pipeline reports the status of its last
part). The CLI commands run in the second clone: use
`uv run --frozen --directory {{run.cli_checkout}} specmgr ...`.

A step may exercise an item that another area owns (the `dec` plan calls the
generic `update` that `general` owns). A step's item must be registered: a
step for an unknown tool fails `load_plans`.

### Expected results

`expect` is a non-empty list of expressions; the step's check passes when
every one holds for the step's actual value. An expression is one inline table
with exactly one operator and, for some operators, a `path`. Nothing is
evaluated as code.

| Expression | Holds when | Step kinds |
| --- | --- | --- |
| `{ is_error = true }` / `{ is_error = false }` | the tool result (or resource read, or the prompt call) ended with / without an error | tool, resource, prompt |
| `{ exit_code = 0 }` | the Bash command's exit code (the `EXIT=<n>` line) is that number | cli, shell |
| `{ contains = "text" }` | the text contains the string | all |
| `{ not_contains = "text" }` | the text does not contain the string | all |
| `{ regex = 'id .* is not' }` | `re.search` finds the pattern in the text | all |
| `{ path = "a.b", contains = "x" }` (also `not_contains`, `regex`) | the JSON value at the path is a string and the text operator holds for it | all |
| `{ path = "status", equals = "draft" }` | the JSON value at the path equals the value (string, number, boolean, array or table; `true` never equals `1`) | all |
| `{ path = "id", exists = true }` / `exists = false` | the path exists / does not exist (also true for `false` when the text is not JSON) | all |
| `{ path = "classification", is_null = true }` / `is_null = false` | the path exists and its value is / is not `null` | all |
| `{ path = "results", length = 1 }` | the array, object or string at the path has exactly that length | all |
| `{ path = "results", min_length = 1 }`, `{ path = "results", max_length = 0 }` | the length is at least / at most the number | all |
| `{ any_of = [{ ... }, { ... }] }` | at least one of the two or more expressions holds | all |

The actual value comes from the transcript, never from the agent's report:

- **the text** of a tool step is the text of the tool result; of a resource
  step the text of the read contents (not the `{"contents": [...]}` envelope);
  of a `cli` or `shell` step the command's output without the `EXIT=<n>` line;
  of a prompt step the agent's final text of that call. For a raising tool the
  text is the server's error message.
- **the JSON value** is the parsed text. When that is an object whose only key
  is `result` (the wrapper the MCP SDK puts around most tool return values),
  the value of `result` is the root. So `{ path = "id", ... }` works for
  `create_dec` (`{"result": {"id": ...}}`) and `{ path = "valid", ... }` for
  `validate` (`{"valid": ...}`) alike, and a tool that returns a string
  (`get_dec` with `raw=true`) has the string as its root.
- **a path** is dot-separated object keys and array indexes
  (`results.0.id`); the empty path `""` is the root. A key that contains a dot
  cannot be addressed.

A step whose expected result is an error MUST have `{ is_error = true }` (or,
for a Bash step, a non-zero `exit_code`) as a top-level expression. The
renderer then adds a sentence to the step that tells the agent that the error
is the PASS result; without it the agent reports the expected error as FAIL.
A non-raising error result (`ValidateResult`, `InvalidStatusResult`,
`ParseFailureResult`) is NOT an error for `is_error`: check its fields
(`{ path = "valid", equals = false }`) and say in `expected` what it is.

### Placeholders

`{{name}}` in `instruction`, `expected`, `command`, `uri`, `arguments` and in
every string operand of `expect` is replaced before the call. In a `regex`
operand the value is inserted regex-escaped. An unknown placeholder is a load
error (so write `{{name}}` exactly, without spaces).

| Placeholder | Value |
| --- | --- |
| `{{server}}` | the MCP server entry of the call (`specmgr`, `specmgr-sse`, `specmgr-http`) |
| `{{run.dir}}` | `/run-dir` (the run directory in the container) |
| `{{run.checkout}}` | `/run-dir/checkout` (the server checkout; never change it) |
| `{{run.cli_checkout}}` | `/run-dir/cli-checkout` (the checkout the CLI commands run in) |
| `{{run.docs_dir}}`, `{{run.feat_dir}}` | `/run-dir/data/docs`, `/run-dir/data/feat` (the base directories) |
| `{{run.fixtures}}` | `/run-dir/fixtures` (the copy of `plans/fixtures/`) |
| `{{run.agent_cwd}}` | `/run-dir/agent-cwd` (the agent's working directory, a scratch git repository) |
| `{{run.harness_setup}}`, `{{run.diagrams}}` | `/run-dir/harness-setup`, `/run-dir/diagrams` |
| `{{seed.<name>}}`, `{{seed.<name>.id}}` | the id of a seed document |
| `{{seed.<name>.path}}`, `{{seed.<name>.title}}` | its file path in the container, its title |

### The seed plan and the seed ids

The `seed` plan runs first, against the stdio entry only, and creates the
documents the later areas use. It declares each document it creates:

```toml
# plans/seed.toml
[[document]]
name = "dec_main"                  # the placeholder name: {{seed.dec_main}}; matches [a-z][a-z0-9_]*
type = "dec"                       # the document type; the runner reads list_<type>
title = "Use PostgreSQL as the agent-test database"   # the exact title (the H1) the seed step creates
```

A seed document is identified by its **type and title**. After the seed call,
the runner (not the agent) calls `list_<type>` for every declared type through
its own MCP client (all pages, English only) and looks for the row whose
`title` equals the declared title. Exactly one row must match, else the run
fails at `resolve_seed_ids` and names the document. That row gives the id, the
path and the title for the placeholders. So: give every seed document of one
type a different title, and make the seed step create the document with
exactly that title (put the whole document text into the `instruction`). The
seed plan itself cannot use a `{{seed.*}}` placeholder. For a `feat` document
the id is the folder name the plan chooses; declare it all the same, so that
later plans do not repeat the id.

### Areas and ownership

Every registered item (tool, resource, resource template, prompt, CLI command)
must be owned by exactly one area, through the `[owns]` table of that area's
plan. The check runs in `load_plans`, after the discovery and before the first
agent call:

- an item owned by two areas: always an error;
- an owned item, or a step's item, that is not registered: always an error
  (the plan is stale for this commit);
- a registered item that no plan owns: an error that names the item, unless
  the run has `--no-enforce-ownership`.

**The setting is ON by default** (`RunConfig.enforce_ownership`).
`--no-enforce-ownership` exists only for the time while the plans are being
written: the unowned items are then listed in `plans.json` and, when they were
not exercised, as `missing` with `"owner": null` in `coverage.json`, and they
fail neither stage. A missing item that HAS an owner always fails the coverage
check.

Ownership decides two things: who is responsible for an item (the report), and
the scope of the coverage check under `--area <name>` (the items that area
owns). An item counts as covered wherever the scripted pass exercised it, so
under `--area dec` an item that `dec` owns but only the `seed` call exercises
is covered. To keep `--area` runs green, let each area exercise what it owns.

### MCP server entries

`servers` lists the MCP server entries the area runs against: `specmgr`
(stdio, the default), `specmgr-sse`, `specmgr-http`. The area runs once per
entry, each time with the config that has only that entry. With one entry the
agent call is named `<area>`; with several, `<area>.<entry>`. The `transports`
area is `servers = ["specmgr-sse", "specmgr-http"]`; every other area keeps
the default. A step is matched only to a call through the entry of its agent
call, and `coverage.json` records the entry of every exercising call.

### Prompt steps

A plan with prompt steps has prompt steps only, and each step is its own
`claude -p` call, named after the step id. The prompt of that call is exactly

    /mcp__<server>__<item> <arguments>

(`arguments` after placeholder substitution; nothing else is added, no
preamble and no report instruction). The step's actual value is the call's
result event: `is_error` and the agent's final text. A prompt counts as
covered by the invocation the runner sent, when that call's result has
`is_error` false. How Claude Code splits `arguments` into the prompt's
declared arguments (quoting of a value with spaces) was not verified in Phase
220; `surface.json` lists every prompt's arguments and which are required.

### What the agent gets

For every other plan, the agent gets one text per call: a fixed preamble, the
steps, and the report instruction. The preamble names the area, the
`description` and the server entry, and gives the rules (work in order, one
call per step, no retry, no parallel calls, run a Bash command exactly as
written, an expected error is a PASS, use nothing the steps do not name). Each
step is rendered as

    Step dec.get -- tool get_dec
    <instruction>
    Expected: <expected> [the sentence about an expected error]

    Step dec.cli-version -- Bash
    [<instruction>]
    Run exactly this command with the Bash tool:
    <command>; echo "EXIT=$?"
    Expected: <expected>

and the text ends with: finish with exactly one JSON object per line, one per
step, `{"step": "<step id>", "result": "PASS" or "FAIL", "actual": "<short
actual value>"}`. The rendered text of every call of a run is in
`prompts/<call>.txt` of the results directory. Write an `instruction` as a
complete order with every value in it (the tool, each argument and its value);
the agent has no other source.

### How steps are matched

The matcher reads the transcript of the call and ignores every built-in tool
(`ToolSearch`, `Read`, ...). Steps are matched in order: step k is matched to
the next call of its item after the call that step k-1 was matched to. A step
without such a call is `missing` (and, if a call of its item exists only
earlier, the note says "out of order"). Two steps for the same item therefore
need two calls, in step order. The agent's own PASS or FAIL is recorded next
to the check (`steps.json`), and the checks of Phase 240 weigh the two.

### Coverage

After the area calls, every registered item must have been exercised: a tool
by a call with its bare name; a resource by a read of its URI; a resource
template by a read of a URI that matches it (and is not a registered resource
itself); a prompt by its invocation; a CLI command by a matched `cli` step
whose output has the `EXIT=<n>` line. What the runner reads itself never
counts.

## What a run starts

Every Docker object of a run is named `specmgr-agent-test-<run id>-...` and is
removed by the teardown stage, which also runs after a failure and after
Ctrl-C: the `--internal` network `-net`, the egress proxy `-proxy` (on
`bridge` and on the network; `CONNECT` to `api.anthropic.com`, `pypi.org` and
`files.pythonhosted.org` on port 443 only), the PlantUML sidecar `-plantuml`
and the Claude Code container `-claude` (`--user 0:0 --cap-drop ALL
--security-opt no-new-privileges`, memory, CPU and pids limits, the run
directory as its only mount at `/run-dir`).

The token reaches only the Claude Code container: the harness writes it to a
temporary env file with mode 600 in `$XDG_RUNTIME_DIR` (else the system
temporary directory), gives the file to `docker run --env-file` and deletes it
when `docker run` returned. It is never an argument and never in the image.

## Unit tests

`tests/evals/agent_test/` (its `conftest.py` puts this directory on
`sys.path`). No test needs Docker, ssh, the network or a Claude token.
