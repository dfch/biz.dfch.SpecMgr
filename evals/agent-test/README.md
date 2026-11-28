# agent-test harness (feat-277)

Pre-release agent acceptance test of specmgr: an agent (Claude Code, headless)
tests the specmgr surface of a not-yet-released commit in a hardened container.
The plan is `.specmgr/feat/feat-277-agent-test/README.md`.

Development-only and repository-only: not part of the wheel, not named in
`pyproject.toml`, never imported from `src/`. Standard library only (plus the
packages `uv sync --all-extras` installs).

**Status: container and runner (Phase 210).** The option parsing, the host
preflight, the run directory with the two clones, the image build, the Docker
environment (internal network, egress proxy, PlantUML sidecar, hardened Claude
Code container), the variable rules, the two network-transport servers, the
three MCP configs, the Claude Code driver and the teardown exist. The
discovery, the plans, the checks, the report and the OpenCode part are
placeholder stages, so a run started today ends `incomplete` or `fail` (exit
code 1), never `pass`. Until the plan loader exists, the seed call sends a
placeholder prompt: a run started today makes one real, small Claude call.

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
│   ├── pipeline.py     # the ordered, replaceable stages and the verdict
│   └── cli.py          # the options and the entry point
├── docker/Dockerfile   # the Claude Code image (Python 3.13, uv, Claude Code, the fastembed model)
├── plans/              # one TOML plan file per area, plus fixtures/ (Phases 220, 230)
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
```

Exit codes: `0` pass, `1` fail or incomplete, `2` usage error.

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
