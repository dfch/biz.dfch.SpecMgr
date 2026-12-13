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

"""The harness command line (REQ-014, Task 200.110).

    uv run --frozen python evals/agent-test/run.py --ref <commit> [options]

Options:

- ``--ref`` -- the commit or branch under test (required; it must resolve
  in the local repository).
- ``--area`` -- run only the seed area and this one area.
- ``--out`` -- the directory of the run record (default:
  ``evals/agent-test/results/``).
- ``--token-file`` -- the raw Claude token file, mode 600 (default:
  ``~/.config/specmgr-agent-test/claude-token``).
- ``--oc-host`` -- the ssh host name or alias of the oc-farm host; required
  for a full run and for ``--area harness`` unless ``--skip-opencode`` is
  given (there is no default host); with ``--area`` of any other area the
  OpenCode part never runs, so the host is neither needed nor probed.
- ``--oc-golden-dir`` -- the ``OC_FARM_GOLDEN_DIR`` value for
  ``oc-farm launch`` (an absolute path on the oc-farm host); by default it
  is read from the ``export OC_FARM_GOLDEN_DIR=...`` line of that host's
  ``~/.bashrc`` at run time.
- ``--skip-opencode`` -- skip the OpenCode part.
- ``--build-image`` -- build the Claude Code image before the run
  (``docker/Dockerfile``, tag ``specmgr-agent-test:local``).
- ``--keep-run-dir`` -- keep the run directory ``work/<run-id>/`` (about
  1 GB of checkouts and the data directory) after the report, for
  debugging; by default it is removed once the report and the run record
  of a passing run are written, and only ``work/<run-id>.results/`` stays.
  A run that does not pass (``fail``, ``incomplete``, ``pass-with-review``)
  always keeps it, so the raw evidence survives.
- ``--no-enforce-ownership`` -- do not fail the run for a registered item
  that no plan file owns (the ownership check and the coverage check then
  only list such items). The enforcement is ON by default; this option is
  for a run while the plan files are still being written.

Exit codes:

- ``0`` -- the run passed (for a run with ``--area``: the scoped run
  passed; the summary and the run record say that it is not a full run).
- ``1`` -- the run failed, or it is incomplete (a stage reported the
  status ``placeholder``, so nothing was proven; no shipped stage does).
- ``2`` -- a usage error (argparse, or ``--oc-host`` missing for a full run
  or ``--area harness`` without ``--skip-opencode``).
- ``3`` -- ``pass-with-review``: every check passed, but at least one step
  is a disagreement to review (the check held, the agent reported FAIL);
  the summary and ``report.md`` name each such step.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
import time
from pathlib import Path

from . import environment, pipeline
from .config import AREA_HARNESS, DEFAULT_OUT_DIR, DEFAULT_TOKEN_FILE, RunConfig
from .driver import AgentDriver, ClaudeCodeDriver
from .host import Host

#: The run id format (a UTC stamp).
RUN_ID_FORMAT: str = "%Y%m%dT%H%M%SZ"

EXIT_PASS: int = 0
EXIT_FAIL: int = 1
EXIT_PASS_WITH_REVIEW: int = 3

#: The exit code of each verdict; any other verdict exits `EXIT_FAIL`.
_EXIT_CODES: dict[str, int] = {
    pipeline.VERDICT_PASS: EXIT_PASS,
    pipeline.VERDICT_PASS_WITH_REVIEW: EXIT_PASS_WITH_REVIEW,
}


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser.

    Returns:
        The parser of the harness options.
    """
    result = argparse.ArgumentParser(
        prog="agent-test", description="Pre-release agent acceptance test of specmgr in a container (feat-277)."
    )
    result.add_argument("--ref", required=True, help="the commit or branch under test")
    result.add_argument("--area", default=None, help="run only the seed area and this area")
    result.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="the directory of the run record")
    result.add_argument("--token-file", default=str(DEFAULT_TOKEN_FILE), help="the raw Claude token file (mode 600)")
    result.add_argument("--oc-host", default=None, help="the ssh host name or alias of the oc-farm host")
    result.add_argument(
        "--oc-golden-dir",
        default=None,
        help="OC_FARM_GOLDEN_DIR on the oc-farm host (default: read from its ~/.bashrc at run time)",
    )
    result.add_argument("--skip-opencode", action="store_true", help="skip the OpenCode part")
    result.add_argument("--build-image", action="store_true", help="build the Claude Code image before the run")
    result.add_argument(
        "--keep-run-dir",
        action="store_true",
        help="keep the run directory (checkouts, data) after a passing run too (a failed run keeps it anyway)",
    )
    result.add_argument(
        "--no-enforce-ownership",
        action="store_true",
        help="only list the registered items that no plan file owns, instead of failing the run for them",
    )
    return result


def build_config(argv: list[str] | None = None) -> RunConfig:
    """Parse the options into the run configuration.

    Args:
        argv: The argument list (defaults to `sys.argv[1:]`).

    Returns:
        The run configuration, with every default filled in.

    Raises:
        SystemExit: A usage error (exit code 2).
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.skip_opencode and not args.oc_host and (args.area is None or args.area == AREA_HARNESS):
        parser.error(
            f"--oc-host <ssh-host> is required for a full run or --area {AREA_HARNESS}, unless --skip-opencode is given"
        )
    if args.area is not None and not args.area.strip():
        parser.error("--area needs a non-empty area name")
    result = RunConfig(
        ref=args.ref,
        token_file=Path(args.token_file).expanduser(),
        out_dir=Path(args.out).expanduser(),
        area=args.area,
        oc_host=None if args.skip_opencode else args.oc_host,
        skip_opencode=args.skip_opencode,
        oc_golden_dir=args.oc_golden_dir,
        build_image=args.build_image,
        enforce_ownership=not args.no_enforce_ownership,
        keep_run_dir=args.keep_run_dir,
    )
    return result


def new_run_id() -> str:
    """Return a fresh run id (a UTC stamp)."""
    result = time.strftime(RUN_ID_FORMAT, time.gmtime())
    return result


def main(
    argv: list[str] | None = None,
    *,
    host: Host | None = None,
    driver: AgentDriver | None = None,
    stages: list[pipeline.Stage] | None = None,
    work_root: Path | None = None,
    plans_dir: Path | None = None,
) -> int:
    """The CLI entry point.

    Args:
        argv: The argument list (defaults to `sys.argv[1:]`).
        host: The host tools (default: the real ones).
        driver: The agent driver (default: Claude Code in the run's
            container).
        stages: The pipeline stages (default: `pipeline.default_stages()`).
        work_root: The root of the run and results directories (default:
            `evals/agent-test/work/`).
        plans_dir: The directory of the plan files (default:
            `evals/agent-test/plans/`).

    Returns:
        The process exit code (see the module docstring).
    """
    config = build_config(argv)
    if work_root is not None:
        config = dataclasses.replace(config, work_root=work_root)
    if plans_dir is not None:
        config = dataclasses.replace(config, plans_dir=plans_dir)
    run_id = new_run_id()
    host = host if host is not None else Host()
    if driver is None:
        driver = ClaudeCodeDriver(host, environment.resource_names(run_id).claude, config.run_dir(run_id))
    context = pipeline.RunContext(config=config, host=host, driver=driver, run_id=run_id)
    outcome = pipeline.run_pipeline(context, stages if stages is not None else pipeline.default_stages())
    summary = context.state.get(pipeline.STATE_SUMMARY)
    for line in summary if isinstance(summary, list) else []:
        print(line)
    scope = "full run" if config.area is None else f"--area {config.area}, NOT a full run"
    print(f"verdict: {outcome.verdict} (run {context.run_id}, ref {config.ref}, {scope})")
    if outcome.verdict == pipeline.VERDICT_INCOMPLETE:
        print("the run is incomplete: at least one stage is a placeholder, so nothing was proven")
    if outcome.verdict == pipeline.VERDICT_PASS_WITH_REVIEW:
        print(
            "every check passed, but the agent reported FAIL for steps whose checks held: "
            "review them (see 'Disagreements to review' in report.md); exit code 3"
        )
    result = _EXIT_CODES.get(outcome.verdict, EXIT_FAIL)
    return result


if __name__ == "__main__":
    sys.exit(main())
