# agent-test harness (feat-277)

Pre-release agent acceptance test of specmgr. Claude Code, run headless in a
hardened container, works through a scripted test plan against a commit that
is not yet released: every MCP tool, resource, resource template and prompt,
every CLI command and the harness install. Deterministic checks of the
transcripts give the verdict, never the agent's own report. An optional second
part checks on an oc-farm host that OpenCode sees the same surface. The
feature plan is `.specmgr/feat/feat-277-agent-test/README.md`.

The harness is repository-only: it is not part of the wheel or the sdist, is
not named in `pyproject.toml` and is never imported from `src/`. It uses the
standard library and the packages of `uv sync --all-extras`.

## Prerequisites

- **Rootless Docker** on the dev host (the preflight checks the mode; rootful
  Docker and Podman are not tested targets).
- **The images.** The PlantUML sidecar must be present locally (the preflight
  does not pull it): `docker pull plantuml/plantuml-server:tomcat`. The Claude
  Code image `specmgr-agent-test:local` is built by the harness: give
  `--build-image` on the first run and after every change of
  `docker/Dockerfile` (the build needs the network; it downloads Claude Code
  and the fastembed model).
- **The Claude token.** A subscription token from `claude setup-token`, in a
  raw token file with mode 600 outside the repository (default
  `~/.config/specmgr-agent-test/claude-token`, else `--token-file`). Paste
  the token into the file, so that it does not go into the shell history:

  ```bash
  claude setup-token                       # prints a long-lived token
  mkdir -p -m 700 ~/.config/specmgr-agent-test
  (umask 077; cat > ~/.config/specmgr-agent-test/claude-token)   # paste, Enter, Ctrl-D
  ```

  The preflight checks the file with `stat` only. The token goes into the
  Claude Code container only (through a temporary env file), never into an
  argument, an image, a report or a run record.
- **For the OpenCode part only:** non-interactive ssh and scp access from the
  dev host to the oc-farm host (`--oc-host`, an ssh host name or alias, for
  example `oc-host`), with oc-farm (dfch/biz.dfch.LlmOps feat-11, merged; 0.2.0
  or later) installed there as a uv tool in `~/.local/bin`, and its golden
  directory exported as `OC_FARM_GOLDEN_DIR` in that host's `~/.bashrc` (or
  given with `--oc-golden-dir`). Without this, give `--skip-opencode`. The
  preflight checks the host with `ssh <host> true` and then runs `oc-farm list`
  there, so a missing or broken oc-farm fails the run before any agent call.

## Running a pre-release test

From the repository root:

```bash
# the full test: Claude Code part and OpenCode part
uv run --frozen python evals/agent-test/run.py --ref <commit> --oc-host <ssh-host>

# without the OpenCode part
uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode

# the first run, or after a change of docker/Dockerfile
uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode --build-image

# one area only (the seed area runs first); --area harness also runs the OpenCode part
uv run --frozen python evals/agent-test/run.py --ref <commit> --area dec --skip-opencode

# keep the run directory work/<run-id>/ (two checkouts and the data, about 1 GB) after a passing run too
uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode --keep-run-dir
```

- The run directory `work/<run-id>/` is removed after the report only when the
  run passes; a run that does not pass (`fail`, `incomplete`,
  `pass-with-review`) keeps it, so the raw evidence survives (`report.md`,
  "Run directory", and the summary's `run directory:` line say which, and for
  a passing run whether the removal succeeded). Remove it by hand once you are
  done with it.
  `--keep-run-dir` keeps it after a passing run too.

- `--ref` is a commit or branch of the local repository; it does not need to
  be pushed (the OpenCode part takes it to the oc-farm host as a git bundle).
  `--ref` selects the specmgr that is tested; the harness and its plans are
  always those of the working tree.
- `--area <name>` runs the seed area and that area, with the coverage check
  limited to the items the area owns. The run is NOT a full run: the summary,
  the report and the run record say so. The OpenCode part runs in a full run
  and under `--area harness` only.
- The terminal shows one line per stage and one line per agent event while
  the agent works. Ctrl-C stops the run; the teardown still removes every
  container and network of the run.
- Do not edit `docs/` or `.specmgr/` of the repository while a run is going
  on: the `host_repository` check fails the run for any change there.
- If `load_plans` fails with "no plan owns ...", the commit under test added
  a surface item: give it an owner and a step in a plan file (see "Plan
  files"). `--no-enforce-ownership` lets such a run go on, for a plan
  author's trial run only.

### Duration and cost

From the real full run of the current record (`results/2026-12-12-cb5ef3e3.json`:
Claude Code 2.1.326, model `claude-sonnet-5-5`, specmgr 0.40.0, 26 areas, 65 agent
calls, 896 steps): 3684 s, about 61 minutes, of which 3410 s in the agent calls and
about 2 minutes in the OpenCode part; earlier full runs took 50 to 80 minutes. The
run used about 57 million tokens (about 96 % of them cache reads) on the
subscription; the cost figure that Claude Code reports for the 65 calls added
up to about 16 USD. A `--area` run of one domain takes about 7 minutes (about
3.5 minutes of it in agent calls, the rest is the setup, the discovery and the
checks); `--area harness` with the OpenCode part about 9 minutes. There is no
time or cost limit.

## Reading the result

The run ends with a summary in the terminal and an exit code:

| Exit code | Verdict | Meaning |
| --- | --- | --- |
| `0` | `pass` | every stage and check passed, and the agent agreed on every step |
| `1` | `fail` (or `incomplete`) | at least one stage, check or step failed; "What failed" in `report.md` names it |
| `2` | - | a usage error (for example `--oc-host` missing for a full run or `--area harness` without `--skip-opencode`); nothing ran |
| `3` | `pass-with-review` | every check passed, but for at least one step the agent reported FAIL although the step's check held |

The results of a run are in `evals/agent-test/work/<run-id>.results/`:
`report.md` for a person, `report.json` with the same content, one
`stream-json` transcript per agent call in `transcripts/`, and one file per
check in `checks/` (see "Results of a run"). Read `report.md` from the top:

- the title with the verdict and the scope (full run or `--area`);
- "Disagreements to review": every step to review, with the agent's reason,
  the actual value from the transcript and the expected result;
- "What failed": the failed stages and checks; then every stage, every
  check and the skipped parts with their reasons;
- one row per area, the failed steps with expected and actual value, one row
  per prompt, every registered item with its result, every step, the
  `_envregistry` variables, and the OpenCode part.

What to do:

- **`pass`**: commit the run record (see below).
- **`pass-with-review`**: read each step under "Disagreements to review". If
  the agent is right (the result is wrong in a way the step's expressions do
  not see), treat it as a failure: fix the defect or open an issue, and make
  the step's check stricter. If the agent is wrong (it misread the result or
  judged its own procedure), the step passed. Record what you decided where
  the release is tracked, then commit the run record.
- **`fail`**: start with "What failed". A failed step shows the expected
  result and the actual value taken from the transcript; the transcript of
  the call is in `transcripts/<call>.ndjson`. A product defect is fixed in
  `src/`; a changed message or behaviour that is intended needs the plan
  step to be updated (the plans pin exact texts on purpose). Then run again.

### The run record

Each run also writes a small run record to `evals/agent-test/results/`
(`<yyyy-MM-dd>-<short sha>.json`; `-area-<area>` for a partial run): the
verdict, the scope, the commit, the versions, the image ids, the counts, the
result per area, wall time and tokens, without a transcript, agent text or
secret, and without a host path: every host directory, the oc-farm host name
and every path on the oc-farm host are replaced with placeholders (`<run>`,
`<repo>`, `~`, `<oc-host>`, `<oc-farm>`, `<oc-golden-dir>`, ...). Commit the
record of the full run that you accept for a release (`pass`, or a reviewed
`pass-with-review`), so that releases can be compared; `results/` keeps only
that one record of the current release (replace the previous one). Do not
commit the records of partial or failed runs to `results/`: move them out. A
feature folder (`.specmgr/feat/<id>/`) may keep the records of partial runs as
evidence of what the feature verified.

### Known issues

- Intermittent `ECONNRESET` through the `sse` entry (GitHub issue #284): now
  and then one step of the `transports` area through `specmgr-sse` fails
  with a reset connection, and so the run fails. The suspected cause is that
  the `sse` server runs its startup warmup again for every SSE session. When
  the only failure is this one, run again; the `server_logs` check keeps the
  server logs in `server-logs/` of the results directory.
- The servers log every raised usage error (an expected error of a step) at
  ERROR level with a traceback (GitHub issue #290); `server_logs` counts these
  lines in the logs of the network-transport servers but does not judge them.

## Reference

The sections below are for maintainers and plan authors: what the harness
does, what each check holds, and how the plan files are written.

## Layout

```
evals/agent-test/
├── run.py              # thin launcher: puts this directory on sys.path, calls agent_test.cli.main
├── README.md           # this file
├── agent_test/         # the importable package
│   ├── config.py       # locations, defaults (limits, image tags, allowlist, container paths), RunConfig
│   ├── host.py         # the Docker, git and ssh wrappers (replaced in the unit tests)
│   ├── preflight.py    # run-order step 1: Docker mode, images, token file mode, --ref, oc-farm host and `oc-farm list`, the harness tree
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
│   ├── checkbase.py    # the frame of the checks (context, outcome, scope, one result file per check)
│   ├── checks.py       # the checks of the transcripts and the data directory, the step verdicts, the proofs
│   ├── container_checks.py  # docker inspect, the egress probe, the host repository, the token scan
│   ├── opencode.py     # the OpenCode part on the oc-farm host (ssh, scp, docker exec, the API reads, the removal)
│   ├── opencode_facts.py    # ... and its pure comparisons (MCP entry, resources, prompts, harness names, inspect)
│   ├── report.py       # report.json, report.md, the run record, the terminal summary
│   ├── pipeline.py     # the ordered, replaceable stages and the verdict
│   └── cli.py          # the options and the entry point
├── docker/Dockerfile   # the Claude Code image (Python 3.14.11, uv, Claude Code, the fastembed model)
├── plans/              # index.toml (the area order), one TOML plan file per area, fixtures/
├── results/            # committed run records (small, no transcript, no secret)
└── work/               # gitignored: run directories and results directories
```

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
| `coverage.json` | `coverage` | per kind the covered items (with the call, the server entry and the step that exercised each) and the missing items, each with its owner and the other areas that exercised it (`exercised_only_by`) |
| `checks/<check>.json` | `checks`, `final_checks`, `report` | one file per check, written when the check is done: status, detail, where it ran, its area, the recorded facts |
| `step-verdicts.json` | `checks` (`steps`) | the verdict of every step (`pass`, `review` or `fail`) with its reason and, for a disagreement, its kind |
| `checks.json` | `checks` | the outcomes of the checks of the `checks` stage |
| `report.json`, `report.md` | `report` | the report (see "Report and run record") |

The run record goes to `results/` (see "Report and run record").

## Checks

The `checks` stage runs after the coverage and before the teardown, because
several checks need the running container; it also runs after a failed stage
(over what exists), so the steps of every call that ran are still judged. Each
check writes `checks/<name>.json` as soon as it is done; a check that raises is
a failed check, and the next one still runs.

| Check | Where | What must hold |
| --- | --- | --- |
| `steps` | transcripts | no step of the selected plans fails (see "Step verdicts"); a step to review does not fail the check, its detail names it |
| `mcp_connected` | transcripts | the `init` event of every call shows its server entry `connected` |
| `seed_set` | server, host | every seed document is listed once with its seed id and parses with `get_<d>`; the data directory holds the seed files and nothing else (outside the language directories); a file outside the sharded layout counts as an extra file |
| `leftover_fixtures` | host | no file under `<run>/data/` has the fixed id of a parse-failure fixture in its name or text |
| `lint` | container | `specmgr lint --all` in the server checkout exits 0, `failed=0`, `layout=0`, and lints as many documents as the data directory has English and language-variant files (the sweep lints every language directory with its own heading table, and the `svg` documents with their suffix `.svg`); a file outside the sharded layout (`<type>/<language>/<shard>/<file>`, `.svg` for `svg` and `.md` for every other type) fails the check by name; the message of the layout violations names only the layout-violation lines of the output, that of the failed documents only theirs |
| `language_variants` | server | every file under `data/docs/<type>/<xx>/` (`<xx>` not `en`) parses: `list_<d>(language=<xx>)` has `error_count` 0 and `total` equal to the number of files; with no variant left (the `i18n` area deletes its variants after its own steps read each one through the server) it confirms that |
| `checkouts` | host | `checkout/` and `cli-checkout/` are at the commit, `git status --porcelain --untracked-files=all` is empty (the CLI steps are documented to leave nothing), and the refs equal those taken right after the clone |
| `repositories` | host | the run directory holds exactly three repositories: the two checkouts and the scratch repository `agent-cwd/` (its commits and changes are recorded); with `checkouts` this proves that a prompt step changed no repository but the scratch one |
| `config` | server | every `base_dir` of `specmgr://config` is under `/run-dir/data/` |
| `data_location` | server, transcripts | every absolute `path` value in a tool result of the transcripts, and every row of every domain's listing, is under `/run-dir/data/` |
| `versions` | container | the Python of the server checkout's environment is 3.14; records the specmgr, fastembed and Claude Code versions |
| `server_logs` | container | copies the logs of the `sse` and `streamable-http` servers to `server-logs/` in the results directory (they are gone after the teardown) and counts their error lines; fails only when a log cannot be read |
| `proof_plantuml` (area `plantuml`) | server, transcripts | `specmgr://config` reports `plantuml.selected` other than `none`, and a `validate_plantuml` result has `checked_by` `url`, `jar` or `bin` with `source_state` `ok` |
| `proof_similarity` (area `similarity`) | transcripts | `find_related` and `find_similar_text` each returned at least one hit whose id is a seed id, and never the `{available: false}` result |
| `proof_sse`, `proof_http` (area `transports`) | transcripts | at least one step through `specmgr-sse` (`specmgr-http`) whose check held and whose result was not an error |
| `harness_install` (area `harness`) | server, host | for every entry of `specmgr://harness-bundle` (read by the runner's client) the file `<run>/harness-setup/<path>` exists with the entry's `sha256`; no other file is installed; the bundle's own `sha256` matches its `content` |
| `container_inspect` | container | `docker inspect` of the Claude Code container: `CLAUDE_CODE_OAUTH_TOKEN` with the token exactly once in `Config.Env` and the token nowhere else (command, entrypoint, arguments, labels, mounts), not in the image config, the image history or a sidecar; no `ANTHROPIC_API_KEY` (inspect, image, live `printenv` names); `CapDrop` `ALL`, no `CapAdd`, `no-new-privileges`, not privileged (also for the sidecars); the configured memory, CPU and pids limits; the run directory as the only mount at `/run-dir`; the internal network only |
| `egress` | container | a probe inside the container: `CONNECT` to the first allowlisted host through the proxy gives `200`; `CONNECT` to `example.com` gives no `200`; direct connections to `1.1.1.1:443` and `example.com:443` fail |
| `host_repository` (stage `final_checks`) | host | after the teardown, every file under the host repository's `docs/` and `.specmgr/` has the sha256 of the snapshot taken at the start of `prepare_run` (nothing added, removed or changed) |
| `token_scan` (stage `report`) | host | after the report and the run record are written: no file of the results directory and not the run record holds the token value |

The token is read from the token file only inside `container_inspect` and the
token scan; a result names fields, files and counts, never a value. Do not edit
`docs/` or `.specmgr/` of the host repository while a run is going on: the
`host_repository` check fails for any change.

Scope: under `--area <name>` the proofs and `harness_install` run only when
they belong to that area, else they are `skipped` with the reason; every other
check runs in every run. A check that needs the running environment is
`skipped` when the environment never came up (the run has then failed
already).

### Step verdicts

REQ-007: the actual value of a step comes from the transcript, never from the
agent's report. A plan-text step passes when its check passes (it matched a
call of its item and every expression held) and the agent reported `PASS` for
it. A failed check fails the step whatever the agent says. When the check
holds and the agent reports `FAIL`, the step is a disagreement to review: it
does not fail the step, the check or the run, and the run's verdict becomes
`pass-with-review` (owner decision 2026-11-30, "relaxed but visible"):

| Check | Agent | Verdict | Reason | Disagreement |
| --- | --- | --- | --- | --- |
| holds | `PASS` | pass | `ok` | no |
| holds | `FAIL` | review | `unconfirmed_agent_failure` | yes, to review |
| holds | no line, or another value | fail | `no_agent_report` | no |
| fails or step missing | `PASS` | fail | `agent_false_pass` | yes |
| fails | `FAIL` or none | fail | `check_failed` | no |
| step missing | `FAIL` or none | fail | `missing` | no |
| call never ran | - | fail | `not_run` | no |

A prompt step has no agent report by design (the call is the slash command,
not a plan text). Its check is its verdict: it passes when the call ended
without an error, its expressions hold on the final text (the `RESULT:`
line the step asks for), and every one of its `transcript` requirements holds
on the tool calls of that call (see "Prompt steps"), so a `RESULT:` line
without the tool calls behind it fails. The steps of a call that ran after another call failed
are judged like every other step; a step whose call never ran, or whose area
was never planned because an earlier stage failed, is `not_run`.

### The verdict

The run's verdict comes from the stages and the step verdicts: `fail` when a
stage failed (a failed check fails the `checks` stage; the host repository
fails `final_checks`; the token scan fails `report`), `incomplete` when a
placeholder stage ran (only a stage replaced by a test stub), else
`pass-with-review` when at least one step is to review, else `pass`. A step to
review never fails a stage, and it never hides a failure: a run with a step to
review and any failed check is `fail`. A failed OpenCode check fails
the `opencode_check` stage and so the run; a skipped OpenCode part leaves the
verdict to the Claude Code part. A `warning` (the run directory could not be
removed) does not change it.

## Report and run record

`report.md` (for a human) and `report.json` (the same content) in the results
directory: the verdict and the scope at the top (for `pass-with-review` a
quoted line under the title names every step to review); "Disagreements to
review" right after the top section (per step: the call, the item, the agent's
reason, the actual value from the transcript and the expected result; "None."
when there is none); the versions (specmgr, Claude
Code, the container's Python, fastembed), the image ids, the wall time and the
tokens; "What failed" (the failed stages and checks); every stage with its
status and detail; every check; the skipped parts with their reasons (skipped
stages, checks out of scope, areas not run); one row per area (result `pass`,
`pass-with-review` or `fail`; steps, passed, to review, failed, disagreements,
calls, turns, seconds, tokens); every disagreement with
what the agent said and what the transcript shows; every failed step with
expected and actual; one row per prompt (invoked, result, `RESULT:` line);
every registered item with its result (`pass`, `review`, `fail`, `exercised`, `missing`)
and the steps and areas that exercised it; one row per step with expected and
actual, per area; the `_envregistry` variables.

The run record `results/<yyyy-MM-dd>-<short sha>.json` is the small part that
is committed to compare releases: the verdict, the scope, the commit, the
harness tree the run was measured with (`harness_tree`: `commit`, the commit
checked out in the local repository of the harness and its plans, and
`uncommitted_changes`, true when `git status --porcelain` lists a change or an
untracked file below `evals/agent-test/`; both taken in the preflight, null
when git fails; `report.md` shows them in the "Harness tree" line), the
versions, the image ids, the limits, the allowlist, the variables (name, rule,
state), the surface counts, the coverage counts, the step counts (passed, to review,
failed) with the ids of the failed, the disagreeing and the to-review steps
(`review_steps`), the result per area, wall time and
tokens per call and in total, the stages, the checks, the token scan and the
skipped parts. It holds no transcript and no agent or tool text, and every
host directory is replaced by a placeholder (`<run>`, `<results>`, `<repo>`,
`~`, ...); `report.json` has the same `review_steps` with the full step
verdicts. A partial run is named `<date>-<sha>-area-<area>.json` and its
`scope` says `full_run: false`; a second run of the same name gets the run id
appended (`<date>-<sha>-<run id>.json`). A record that holds the token is
deleted by the token scan. The terminal summary repeats the verdict, the scope,
a `TO REVIEW:` line with every step to review (only when there is one), the
failed stages and checks, the step and coverage counts, the calls, the wall
time, the tokens, the skipped parts and the paths of the report and the record.

## The OpenCode part

The stage `opencode_check` runs after the teardown (REQ-009, ACC-007). It runs
in a full run and under `--area harness`; `--skip-opencode` skips it, and so
does `--area` of any other area (reason "not a full run": the part needs the
setup the `harness` area installs). An unreachable `--oc-host`, or one where
`oc-farm list` fails, without `--skip-opencode` fails the preflight; under
`--area` of any other area the host is neither required nor probed. An
`--area` that is not listed in `plans/index.toml` fails the preflight too,
before anything is cloned or started. It is an `always` stage: it runs
whenever the `harness_install` check verified the setup snapshot, also after a
failed step of the Claude Code part, and it is skipped after Ctrl-C or after
an earlier failed stage that left no verified snapshot.

Its inputs never come from `<run>/`: the `harness_install` check copies the
installed setup into `<results>/opencode-input/harness-setup/` and compares
that copy with the bundle, and keeps the bundle's `path`/`sha256` list as
`opencode-input/harness-bundle.json`; the stage makes a `git bundle` of the
commit under test from the local repository (through a throwaway bare
repository that borrows the local object store, so no ref is created in the
local repository) and a tar of the setup copy, and scans every file it will
copy for the token (`opencode_inputs`; a hit stops the part before any remote
command; a snapshot that differs from the bundle fails `opencode_inputs` but
the remote part still runs, so the report also shows what OpenCode lists for
it). On the oc-farm host, each step is one non-interactive ssh command
(recorded in `<results>/opencode/commands.json`): `oc-farm launch --repo
https://github.com/dfch/biz.dfch.SpecMgr.git --mcp-variant test` with
`OC_FARM_GOLDEN_DIR` set in the command (the value of `--oc-golden-dir`, else
the `export OC_FARM_GOLDEN_DIR=...` line of the oc-farm host's `~/.bashrc`,
read at run time and recorded in `opencode_golden_dir`; without either the
part fails and names the option); the instance id is the one of the
`launched instance <id>` line and its container and network are `oc-<id>`;
the part waits until the instance's OpenCode API answers (the instance clones
the repository before it starts its server, so the clone exists only then;
curl answers HTTP 000 for some seconds after the launch); scp of the bundle and
the tar into
`runs/<id>/agent-test-input/`; in the clone `runs/<id>/src/biz.dfch.SpecMgr`
`git fetch` of the bundle and `git checkout --detach <sha>`, then the clone's
`.opencode/agent`, `command` and `skill` are replaced by the installed setup
and every sha256 is compared (`opencode_checkout`); the `specmgr-test` entry
is disconnected and connected again and `GET /api/mcp` is polled until it is
`connected` (at most 420 s; `failed` ends the wait; `opencode_mcp`); then the
API is read inside the instance with `docker exec` and `curl` (the password is
read from the instance's secret file inside the container and given to curl on
its standard input, never in an argument vector), and the answers are kept in
`<results>/opencode/api/`. Every answer is an envelope whose payload is
`data`; an answer of another shape fails the part and names the route and the
shape (never an empty list in its place). `GET /api/mcp` is a list of
`{name, status: {status, error}}` (empty for 30 s to 60 s after a launch); a
`failed` entry ends the wait and its `error` goes into the detail. The
`disconnect` answer is only recorded; `connect` answers 204 (it may take 45 s
to 90 s on a first start, so its curl limit is 300 s).

The comparisons (`opencode_facts.py`): the resources and the resource
templates `specmgr-test` serves equal the discovered surface of this run
(`opencode_resources`); every discovered prompt is the command
`specmgr-test:<prompt>` and there is no other `specmgr-test:` command
(`opencode_prompts`); every command, agent and skill the installed bundle
defines (`command/<name>.md`, `agent/<name>.md`, `skill/<name>/SKILL.md`) is
listed: a command by its `name` in `GET /api/command`, an agent and a skill by
its `id` in `GET /api/agent` and `GET /api/skill`, never by their display
`name` (`opencode_harness`); `GET /api/session` is empty, the proof
that no model call was made (`opencode_sessions`); every `specmgr ... mcp`
process in the instance started after the checkout, so the entry serves the
commit under test and not the launch-time `dev` head
(`opencode_server_process`; only processes that run in the clone count — the
default `specmgr` entry runs a separately installed `specmgr`); every installed
skill OpenCode lists was loaded from the clone's `.opencode/skill/` (its
`path`); `docker inspect` of the instance is recorded
(image id, `CapDrop`, `no-new-privileges`, read-only root, limits, published
ports, the variable NAMES only) and a PyPI publishing variable (`PYPI_*`,
`TWINE_*`, `UV_PUBLISH_TOKEN`) fails `opencode_inspect`.

Finally `oc-farm rm --purge --force <id>` removes exactly the instance this
part launched, also after a failure in any earlier step, and `oc-farm list`,
`docker ps -a`, `docker network ls` and `runs/` must no longer show it, matched
by the full id and the full name `oc-<id>`, never by a prefix
(`opencode_cleanup`). Nothing is written into the container (its root file
system is read-only); the staging directory `runs/<id>/agent-test-input/` is a
sibling of `src/`, outside the clone's git tree. The
`--force` is needed: `rm --purge` refuses an instance whose clone holds work
that exists only there, and this part puts exactly such content there on
purpose (the commit from the bundle, on a local ref that is on no
remote-tracking ref, and the installed setup); both come from the dev host and
still exist there, so nothing is lost. In oc-farm 0.2.0 `--force` also
overrides the busy refusal (it would interrupt a running turn); the part makes
no model call, and the `oc-farm list` row (with its `BUSY` column) right
before the `rm` and the `rm` summary line (`forced=yes`) are recorded. `rm`
always writes a final archive first: `archive/<id>` (the OpenCode database,
not `src/`) and the `farm.db` rows stay on the oc-farm host by oc-farm's
design. Every result is `checks/opencode_<name>.json`; the report,
`report.md` ("OpenCode part"), the run record (`opencode`, without the
command list) and the terminal summary show the section, or the skipped
entry with its reason.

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

A top-level `contains`, `not_contains` or `regex` (without `path`) reads the
result text as it is. For a tool step that text is JSON, so a quotation mark
or a line break of the value is escaped in it (`\"`, `\n`). To check the text
that a tool returns as a string (a template, a raw body, a deleted path), use
the root path: `{ path = "", contains = '"$defs"' }`, `{ path = "", regex =
'^---\n' }`, `{ path = "", equals = "1: # Title\n2: \n" }`. A top-level
`contains` on a JSON result is useful for one case: a row of a listing whose
position is not known, `{ contains = '"title":"My title","status":"draft"' }`
(the result is compact JSON in the key order of the model). When the value of
one row field must be exact, list the positions:
`{ any_of = [{ path = "results.0.error", equals = "..." }, { path =
"results.1.error", equals = "..." }] }`.

**Large tool results.** Claude Code keeps a tool result of up to about 50 KB
in the transcript. A larger result is stored in a file in the container, and
the transcript has only `<persisted-output>`, a size line and the first 2 KB of
the result (seen for real with `get_sysrs_schema`, 56 KB). That text is not
JSON, so every `path` expression fails for it. For a step whose result can be
that large, write a top-level `regex` or `contains` that holds for the start of
the raw result text; it then holds for the whole result and for the preview
alike. The `schema` steps of the domain plans do this:
`{ regex = '\{"result":"\{\\n  \\"\$comment\\": \\"v\d+\\"' }` (in the raw text
the line break and the quotation marks of the returned string are escaped).
Keep every other step small: a listing with a few rows, a windowed raw read.

A step whose expected result is an error MUST have `{ is_error = true }` (or,
for a Bash step, a non-zero `exit_code`) as a top-level expression. The
renderer then adds a sentence to the step that tells the agent that the error
is the PASS result; without it the agent reports the expected error as FAIL.
A non-raising error result (`ValidateResult`, `InvalidStatusResult`,
`ParseFailureResult`) is NOT an error for `is_error`: check its fields
(`{ path = "valid", equals = false }`) and say in `expected` what it is.

### Placeholders

`{{name}}` in `instruction`, `expected`, `command`, `uri`, `arguments` and in
every string operand of `expect` and of a prompt step's `transcript` is
replaced before the call; `{{result.id}}` is the one exception (see "Prompt
steps"). In a `regex`
operand the value is inserted regex-escaped. An unknown placeholder is a load
error (so write `{{name}}` exactly, without spaces).

| Placeholder | Value |
| --- | --- |
| `{{server}}` | the MCP server entry of the call (`specmgr`, `specmgr-sse`, `specmgr-http`) |
| `{{run.dir}}` | `/run-dir` (the run directory in the container) |
| `{{run.checkout}}` | `/run-dir/checkout` (the server checkout; never change it) |
| `{{run.cli_checkout}}` | `/run-dir/cli-checkout` (the checkout the CLI commands run in) |
| `{{run.docs_dir}}`, `{{run.feat_dir}}` | `/run-dir/data/docs` (the docs root, `SPECMGR_DOCS_DIR`; each UUID domain's base directory is `<docs root>/<type>/en`), `/run-dir/data/feat` (the base directory of `feat`, `SPECMGR_FEAT_DIR`) |
| `{{run.fixtures}}` | `/run-dir/fixtures` (the copy of `plans/fixtures/`) |
| `{{run.agent_cwd}}` | `/run-dir/agent-cwd` (the agent's working directory, a scratch git repository) |
| `{{run.harness_setup}}`, `{{run.diagrams}}` | `/run-dir/harness-setup`, `/run-dir/diagrams` |
| `{{seed.<name>}}`, `{{seed.<name>.id}}` | the id of a seed document |
| `{{seed.<name>.path}}`, `{{seed.<name>.title}}` | its file path in the container, its title |
| `{{seed.<name>.shard}}` | the first two characters of its id: its shard directory in the sharded layout of feat-245 (`docs/<type>/<language>/<shard>/<id>-<slug>.md`, `.svg` for `svg`), e.g. the shard of its German variant; a `feat` seed has no shard, and `{{seed.<feat seed>.shard}}` fails at plan load |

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
`--no-enforce-ownership` is for a plan author's trial run only: the unowned items are then listed in `plans.json` and, when they were
not exercised, as `missing` with `"owner": null` in `coverage.json`, and they
fail neither stage. A missing item that HAS an owner always fails the coverage
check.

Ownership decides three things: who is responsible for an item (the report),
the scope of the coverage check under `--area <name>` (the items that area
owns), and where an item must be exercised: **coverage goes through the
owner**. An owned item counts as covered only when its owning area exercised
it; an item that only other areas exercised is `missing`, fails the coverage
check, and is named with those areas (`exercised_only_by` in `coverage.json`,
"exercised only outside the owning area" in the stage detail). So each area
must exercise every item it owns (pinned for the shipped plans by
`test_shipped_plans.py`); an unowned item (only with
`--no-enforce-ownership`) counts wherever it was exercised.

### MCP server entries

`servers` lists the MCP server entries the area runs against: `specmgr`
(stdio, the default), `specmgr-sse`, `specmgr-http`. The area runs once per
entry, each time with the config that has only that entry. With one entry the
agent call is named `<area>`; with several, `<area>.<entry>`. The `transports`
area is `servers = ["specmgr-sse", "specmgr-http"]`; every other area keeps
the default. A step is matched only to a call through the entry of its agent
call, and `coverage.json` records the entry of every exercising call. Through a
network entry Claude Code names the tools `mcp__specmgr-sse__<tool>` and
`mcp__specmgr-http__<tool>` and reads a resource with `server` set to the
entry (verified with real runs); the matcher strips that prefix like the
stdio one.

### Prompt steps

A plan with prompt steps has prompt steps only, and each step is its own
`claude -p` call, named after the step id. The prompt of that call is exactly

    /mcp__<server>__<item> <arguments>

(`arguments` after placeholder substitution; nothing else is added, no
preamble and no report instruction). The step's actual value is the call's
result event: `is_error` and the agent's final text. A prompt counts as
covered by the invocation the runner sent, when that call's result has
`is_error` false.

The final text alone is the agent's own report, so a prompt step also lists
the tool calls its flow must have made, in `transcript` (REQ-007; every
shipped prompt step has at least one, pinned by `test_shipped_plans.py`):

    transcript = [
      { tool = ['update', 'edit'], expect = [{ is_error = false }, { path = 'error', exists = false }, { path = 'frontmatter.id', equals = '{{result.id}}' }] },
      { tool = 'delete', expect = [{ is_error = false }, { contains = '{{result.id}}' }] },
    ]

A requirement holds when at least one MCP call of one of its `tool` names, on
the call's server and with a result, satisfies every expression (`exit_code`
is not allowed); the order of the calls does not matter. `{{result.id}}` is the
id of the last `RESULT: <id> ...` line of the final text, filled in when the
step is checked (regex-escaped in a `regex` operand); it is allowed only in
`transcript`, and a requirement that uses it fails when the final text has no
such line. So `RESULT: <id> created` passes only when a `create_<d>` call
returned that id. Each requirement is one more entry of the step's checks in
`steps.json` (`transcript: a call of ...`). The non-raising failure results
(`ParseFailureResult` with `error`, `ValidateResult` and the invalid-status
results with `valid`) are excluded by `exists = false` expressions, since
they are not tool errors.

How Claude Code maps `arguments` onto the prompt's declared arguments
(verified with real runs, Claude Code 2.1.326; `surface.json` lists
every prompt's arguments):

- the text is split at white space, and the words fill the declared
  arguments in order, one word each;
- quotation marks are NOT interpreted: `"a b" c` gives the first argument
  `"a` and the second `b"`, so a value with spaces cannot be passed;
- the words after the last declared argument are not passed to the server,
  but the model sees the whole text after the command as written (Claude Code
  gives it to the model together with the expanded prompt).

So a prompt step gives each argument value as a single word (an id, a type,
a language, a hyphenated word for a free-text argument such as `topic`), and
then, in plain text, the answers to the questions the prompt's flow asks: a
headless call has no person, and the `question` tool (`AskUserQuestion`) is
not among the tools of a `claude -p` call. A prompt whose `prompts/get` fails
on the server (for example a value of the wrong shape) is not run: Claude Code
writes a synthetic message with the error text ("ProtocolError: Internal
server error") and ends with a `result` event that says `is_error: false` and
0 turns. The driver reads the failed slash-command outcome of that message
(`local_command_outcome.kind` is `failed`) and makes the call an error.

### What the agent gets

For every other plan, the agent gets one text per call: a fixed preamble, the
steps, and the report instruction. The preamble names the area, the
`description` and the server entry, and gives the rules (work in order, one
call per step, no retry, no parallel calls, run a Bash command exactly as
written, an expected error is a PASS, the reported PASS or FAIL is about the
step's result only and never about the agent's own procedure, use nothing the
steps do not name). Each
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
to the check (`steps.json`), and the `steps` check weighs the two (see "Step
verdicts").

Parallel calls (checked on 2026-11-30 with the transcripts of the real runs):
Claude Code writes the `tool_use` blocks of one assistant message as separate
`assistant` events in the order the agent emitted them, and each result is
paired with its call by `tool_use_id`, so the matching of parallel calls is
deterministic (it follows the emission order, whatever order the results
come in). The transcript does not record the order in which parallel calls
ran, though, so a step that reads what the step before it changed could see
either state, and two calls of the same item in one message bind to their
steps by emission order only. The preamble therefore keeps the
one-call-at-a-time rule, and it tells the agent that a broken rule is never a
reason to report FAIL (`test_transcript.TestParallelCalls`).

### Coverage

After the area calls, every registered item must have been exercised: a tool
by a call with its bare name; a resource by a read of its URI; a resource
template by a read of a URI that matches it (and is not a registered resource
itself); a prompt by its invocation; a CLI command by a matched `cli` step
whose output has the `EXIT=<n>` line. What the runner reads itself never
counts. The exercise must come from the area that owns the item (see "Areas
and ownership"); every exercise, the other areas' included, is still listed in
`coverage.json`.

## The shipped plans

`plans/index.toml` lists the areas in run order: `seed`, one plan per
whole-body domain (`req`, `uc`, `tsk`, `qa`, `prb`, `gol`, `rsk`, `dec`, `sop`,
`feat`, `vcr`, `sysrs`, `txt`, `set`, `svg`), then the cross-cutting areas `i18n`,
`references-diagrams`, `general`, `similarity`, `plantuml`, `resources`,
`transports`, `cli`, `harness`, and `prompts` last. Together they own every
registered item exactly once (see "The cross-cutting areas").

### The seed set

`plans/seed.toml` creates two documents per whole-body domain, `<d>_main` and
`<d>_second` (30 documents; the two `svg` documents are SVG images whose root
`desc` holds the references), and then calls `list_references` once per domain
to prove that the references resolve. The header of the file shows the
reference graph. Three things are in the seed on purpose, for the areas that
read references and draw diagrams: a cycle (`feat_main` and `feat_second`
refer to each other), one reference that cannot be resolved (`txt_second`
cites the REQ id `00000000-0000-4000-8000-00000000dead`), and two documents
that refer to nothing (`gol_main`, `uc_main`).

Rules for every later area:

- never change or delete a seed document: create an own document for a step
  that writes;
- leave every listing as the seed left it. Each domain plan checks `total`
  against the seed counts (2 rows before and after its own steps), so a
  document that another area leaves behind fails the domain plan of that
  type in a full run. Delete what the area created, and remove a copied
  fixture with `rm`;
- a seed document is found by its title in the listing. For a `feat` the
  listing title is the heading without `Feature: `, so the `title` of a
  `[[document]]` of the type `feat` has no such prefix. The two seed features
  have the ids `feat-0-agent-test-partner-portal` and
  `feat-0-agent-test-key-rotation`.

A seed step that cites an earlier document has a token `<ID-OF seed.<name>>`
in its text, and its instruction tells the agent to replace the token with
the id that the named step returned. A document is created before the
documents that cite it.

### A domain plan

Each domain plan works on one document that it creates and deletes itself. Its
steps, in order (the step id is `<d>.<name>`):

| Steps | What they check |
| --- | --- |
| `template`, `example`, `schema` | the three read-only tools of the domain |
| `validate-invalid`, `create-invalid` | invalid content: the non-raising `ValidateResult` of `validate` and of `create_<d>`; the later listing proves that nothing was created |
| `create`, `get`, `get-raw-numbered`, `list`, `parse` | the new document: frontmatter, parsed body fields, the first three numbered body lines, the listing with three rows, `parse_<d>` on the file |
| `edit`, `update-range`, `get-raw-after-edit` | an exact-match replacement, a one-line range update with its exact snippet, and the changed line read back |
| `status-invalid`, `status-disallowed`, `status-allowed` | `InvalidStatusResult` with the whole vocabulary, `InvalidStatusTransitionResult` with the targets the state machine allows from the start status, and an allowed change |
| `classification`, `get-after` | `set_classification`, and the frontmatter after all changes |
| `get-wrong-format-id`, `get-absent-id` | the two raising usage errors with their message text |
| `delete`, `list-after-delete`, `get-deleted` | the deleted path, the listing with two rows again, and the not-found error |
| `resource-template`, `resource-example` | the resources of the domain (`rsk` also `specmgr://rsk/tara` and `specmgr://rsk/risk-matrix`) |
| `broken-cp` ... `broken-list-after` | the parse-failure steps, see below |

The `feat` plan also has `create-existing-id` (a raising error), `set-id`
(`set_feat_id`) and `get-old-id`. The `svg` plan (feat-275, the one
non-markdown domain) reads the root `title` and `desc` instead of a body, has a
second security-allowlist rejection (`validate-href`), reads the body after
the status changes (`get-raw-after-status`: `set_status` and
`set_classification` rewrite the specmgr block only), adopts the fixture
`adopt.svg` with `adopt_svg` and again with its id (`adopt`, `adopt-get`,
`adopt-again`, `adopt-delete`), and reads `specmgr://svg/rules`.

The generic tools (`update`, `edit`, `set_status`, `set_classification`,
`delete`, `validate`) belong to the `general` area; a domain plan uses them
with its type. The `uc` diagram and PlantUML tools and the
`specmgr://uc/plantuml*` resources belong to the `references-diagrams` and
`plantuml` areas.

How an instruction of these plans gives the arguments: one line per argument
(`- id: the `id` that step dec.create returned`, `- type: "dec"`,
`- offset: 5`). A text of several lines is given between the marker lines
`<<<BEGIN CONTENT` and `END CONTENT>>>`. The id of the plan's own document is
not known before the run, so a step names the earlier step whose result has
it; an expression cannot use that id, and checks the type, the status and the
title instead.

### The parse-failure steps and the fixtures

`plans/fixtures/parse-failure/<d>/` holds one broken document per domain with
a fixed id (`plans/fixtures/README.md` has the table; the `svg` fixture is an
`.svg` file with a valid specmgr block and a body that the security allowlist
rejects). The steps: `broken-cp`
creates the English shard directory `docs/<d>/en/ba/` (every fixed id starts
with `baddc0de`) and copies the file into it; `broken-get` and
`broken-get-raw` expect the `ParseFailureResult` of `get_<d>`; `broken-list`
expects three rows, `error_count` 1 and the failed row; `broken-update`,
`broken-edit`, `broken-set-status` and `broken-set-classification` expect the
same `ParseFailureResult`; `broken-unchanged` compares the copied file with the
fixture (`cmp`), so a refused change that wrote something is found;
`broken-rm` removes exactly that file (`feat`: also `broken-rmdir`);
`broken-list-after` expects two rows and `error_count` 0.

The `error` text is pinned to the exact text of the commit under test, with
`equals`, in every one of these steps and in the failed row of the listing. An
expression cannot compare the results of two steps, so this is how the plans
check the byte-identity of DEC 9080b37c: `get_<d>` and the `list_<d>` row must
both equal the same text. When a parser message changes, these steps fail and
the text in the plan must be updated.

The other fixtures are for the cross-cutting areas: `req-valid.md`,
`req-broken.md` (also the target of the `repair` prompt), `non-canonical.md`,
`broken.puml`, `valid.puml`, and for the `svg` area and the `create_svg` prompt
`adopt.svg` and `prompt-image.svg` (an image without a root `title`).

### The cross-cutting areas

Each plan's header comment says what it does and why. In short:

| Area | Owns | Steps |
| --- | --- | --- |
| `i18n` | `list_languages`, `check_translation_drift` | the German (`de`) variant of the seed document `<d>_main` for each of the 14 language-aware domains (`create_<d>` with `language` and the EN id, the whole German text in the step, fixed-text headings from the shipped `de` table; `svg` has no headings, only a German root `title`), `get_<d>` and `list_<d>` with `language`, the English listing unchanged, the language tools (a clean drift result, and drift after an `edit` with `language`), `update`, `set_status` and `set_classification` with `language`, the guard errors, `feat` always English, the 14 variants deleted again, then one French (`fr`) round trip for `gol` (`create_gol`, `get_gol` (the French headings read as the canonical sections) and `list_gol` with `language="fr"`, `delete` with `language="fr"`; headings from the shipped `fr` table), and a `find` that proves no `de` or `fr` variant is left (the empty language directories stay) |
| `references-diagrams` | `list_references`, `get_reference_diagram`, `get_reference_diagram_all`, the three uc diagram tools | the references, the unresolved REQ reference, paging, the diagrams (depth, the red cycle edges, the unresolved node, `reverse`, `include_feat`, `title`, the guards), the exact uc diagrams, and the `ParseFailureResult` of the diagram tools with the broken uc fixture |
| `general` | `update`, `edit`, `set_status`, `set_classification`, `delete`, `validate`, `mdformat` | the generic tools on an own text document (created and deleted): every mode and guard of `update` and `edit`, the no-op status change, the clearing classification, `validate` with `full`, and `mdformat` on copies of fixtures |
| `similarity` | `find_related`, `find_similar_text` | hits over the seed documents with a pinned top hit; every step checks that the result has no `available` key, so the `{available: false}` result fails it |
| `plantuml` | `validate_plantuml`, `plantuml_encode`, the uc PlantUML template and example tools, the `specmgr://uc/plantuml*` resources | the real backend (`checked_by` `url`, `source_state` `ok`), a diagram the backend rejects, the broken fixture, the pinned encoding |
| `resources` | the other cross-cutting resources and the templates `specmgr://i18n/headings/{language}` and `specmgr://schema-history/{type}` | `specmgr://config` (every base directory in the run directory, similarity on, the url PlantUML source), the knowledge resources, the headings template for `de` and `fr` (two or three mapped headings each) and its errors, the schema-history template for `req` and `uc` and the error for an unknown type |
| `transports` | nothing | a few read-only steps once through `specmgr-sse` and once through `specmgr-http` |
| `cli` | the 15 CLI commands | every command in `{{run.cli_checkout}}` with the expected result of the feature plan's Design Notes "CLI area"; each command ends with `2>&1`, so the output keeps its order and the `EXIT=` line stays last |
| `harness` | `specmgr://harness-bundle` | the agent installs the bundle into `{{run.harness_setup}}` by its own instructions, with the root given and no question left; the installed file list (the sha256 comparison is the `harness_install` check) |
| `prompts` | the 39 prompts | one call per prompt (see "Prompt steps"); a `create_<d>` prompt creates a document with a given title, the later prompts of that domain find it by the title, and the last one deletes it; the feature prompts work on the feature `feat-0-agent-prompt-greeting`, which `compact_history` deletes; `repair` copies a broken REQ in, repairs and deletes it; `translate_artifact` writes and deletes the German variant of a seed decision; every step expects the final line `RESULT: <id> ...` |

Items that no domain or tool group owns: `specmgr://reference-graph`,
`specmgr://i18n` and the heading-table template belong to `resources` (the
`i18n` area reads the template too); `specmgr://config` belongs to `resources`
(the `plantuml` area reads it for the ACC-014 proof).

Rules that the cross-cutting areas add to those of the seed set: an area that
creates a document deletes it, and an area that copies a file removes it with
`rm`. A document that the `prompts` area leaves behind after a failed call
breaks no listing check, because `prompts` runs last; the `seed_set` check
finds it (the data directory must hold the seed documents and nothing else).

The plantuml and similarity expectations need the run's environment (the
PlantUML sidecar, the fastembed model of the image); a local trial without them
shows `checked_by` `structure` and `{available: false}`.

## What a run starts

Every Docker object of a run is named `specmgr-agent-test-<run id>-...` and is
removed by the teardown stage, which also runs after a failure and after
Ctrl-C: the `--internal` network `-net`, the egress proxy `-proxy` (on
`bridge` and on the network; `CONNECT` to `api.anthropic.com`, `pypi.org` and
`files.pythonhosted.org` on port 443 only), the PlantUML sidecar `-plantuml`
and the Claude Code container `-claude` (`--user 0:0 --cap-drop ALL
--security-opt no-new-privileges`, memory, CPU and pids limits, the run
directory as its only mount at `/run-dir`).

The variables of the server under test: `agent_test/envrules.py` has one rule
per variable of the `_envregistry` of the checkout (REQ-008). SET are
`SPECMGR_DOCS_DIR` and `SPECMGR_FEAT_DIR` (the run's own data directories),
`SPECMGR_PLANTUML_URL` (the sidecar), `FASTEMBED_CACHE_PATH` (the model cache
of the image) and `SPECMGR_TESTS_NO_DOTENV=1` (the server under test never
loads a `.env` file); every other variable is UNSET. A registered variable
without a rule, or a variable whose state differs from its rule, fails the run
before the first agent call.

The token reaches only the Claude Code container: the harness writes it to a
temporary env file with mode 600 in `$XDG_RUNTIME_DIR` (else the system
temporary directory), gives the file to `docker run --env-file` and deletes it
when `docker run` returned. It is never an argument and never in the image.

## Unit tests

`tests/evals/agent_test/` (its `conftest.py` puts this directory on
`sys.path`). No test needs Docker, ssh, the network or a Claude token. `test_shipped_plans.py` loads the
shipped plans and fixtures with the real loader: the seed set, the ownership
of all plans against a recorded surface (every item owned exactly once, with
ownership enforced), the required steps of the domain plans and the required
step kinds of each cross-cutting area, the status steps against the state
machines of `src/`, the fixtures with their fixed ids, and the `seed`, `dec`
and `feat` plans against trimmed transcripts of a real run.
`test_driver.py` reads a trimmed real transcript of a failed MCP prompt
(`fixtures/real-prompt-failed.ndjson`).
