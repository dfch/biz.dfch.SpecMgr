# agent-test harness (feat-277)

Pre-release agent acceptance test of specmgr: an agent (Claude Code, headless)
tests the specmgr surface of a not-yet-released commit in a hardened container.
The plan is `.specmgr/feat/feat-277-agent-test/README.md`.

Development-only and repository-only: not part of the wheel, not named in
`pyproject.toml`, never imported from `src/`. Standard library only (plus the
packages `uv sync --all-extras` installs).

**Status: skeleton (Phase 200).** The option parsing, the host preflight, the
agent driver interface with a stub driver and the pipeline of replaceable
stages exist. The container, the discovery, the plans, the checks, the report
and the OpenCode part are placeholder stages, so a run started today ends
`incomplete` or `fail` (exit code 1), never `pass`.

## Layout

```
evals/agent-test/
├── run.py              # thin launcher: puts this directory on sys.path, calls agent_test.cli.main
├── README.md           # this file
├── agent_test/         # the importable package
│   ├── config.py       # locations, defaults (limits, image tags, allowlist), RunConfig
│   ├── host.py         # the Docker, git and ssh wrappers (replaced in the unit tests)
│   ├── preflight.py    # run-order step 1: Docker mode, images, token file mode, --ref, oc-farm host
│   ├── driver.py       # the agent driver interface, the stub driver
│   ├── pipeline.py     # the ordered, replaceable stages and the verdict
│   └── cli.py          # the options and the entry point
├── plans/              # one TOML plan file per area, plus fixtures/ (Phases 220, 230)
├── results/            # committed run records (small, no transcript, no secret)
└── work/               # gitignored: run directories and results directories
```

## Prerequisites

- Rootless Docker on the dev host.
- A Claude subscription token from `claude setup-token`, stored as a raw token
  file with mode 600 outside the repository (default
  `~/.config/specmgr-agent-test/claude-token`). The preflight checks the file
  with `stat` only.
- For the OpenCode part only: ssh access to the oc-farm host (`--oc-host`).
  Without it, give `--skip-opencode`.

## How to run

```bash
uv run --frozen python evals/agent-test/run.py --ref <commit> --skip-opencode
uv run --frozen python evals/agent-test/run.py --ref <commit> --oc-host <ssh-host>
uv run --frozen python evals/agent-test/run.py --ref <commit> --area dec --skip-opencode
```

Exit codes: `0` pass, `1` fail or incomplete, `2` usage error.

## Unit tests

`tests/evals/agent_test/` (its `conftest.py` puts this directory on
`sys.path`). No test needs Docker, ssh, the network or a Claude token.
