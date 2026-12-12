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
"""The host side of run-order step 1: the run directory (Task 210.120).

`prepare_workspace` creates the two sibling directories of a run and
fills the run directory, which is the only mount of the Claude Code
container:

    <run>/checkout/       the commit under test (the server runs from it)
    <run>/cli-checkout/   a second clone of the same commit (the CLI area)
    <run>/data/docs/      the empty document base directory
    <run>/data/feat/      the empty feature base directory
    <run>/fixtures/       a copy of `plans/fixtures/`
    <run>/agent-cwd/      a scratch git repository, the agent's working directory
    <run>/harness-setup/  the target of the harness-install step
    <run>/diagrams/       the target of the diagram commands

    <run>.results/transcripts/   never mounted

Both clones are `git clone --no-local` from the local repository,
detached at the resolved commit; nothing is fetched from a network and
the harness never changes a file of a checkout.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from .config import RunConfig
from .host import Host

#: The names inside the run directory.
CHECKOUT_NAME: str = "checkout"
CLI_CHECKOUT_NAME: str = "cli-checkout"
DATA_DOCS_PATH: tuple[str, str] = ("data", "docs")
DATA_FEAT_PATH: tuple[str, str] = ("data", "feat")

#: The number of leading id characters that name a document's shard
#: directory in the sharded layout of feat-245
#: (`docs/<type>/<language>/<shard>/<id>-<slug>.<suffix>`). The one
#: definition of the shard width: the placement rule of the data-directory
#: checks and the `{{seed.<name>.shard}}` placeholder both use it.
SHARD_DIGITS: int = 2
FIXTURES_NAME: str = "fixtures"
AGENT_CWD_NAME: str = "agent-cwd"
HARNESS_SETUP_NAME: str = "harness-setup"
DIAGRAMS_NAME: str = "diagrams"

#: The directory of the transcripts inside the results directory.
TRANSCRIPTS_DIR_NAME: str = "transcripts"

#: The placeholder file that keeps an empty directory in git.
GITKEEP_NAME: str = ".gitkeep"

#: The timeout of one clone in seconds.
CLONE_TIMEOUT_S: float = 600.0


def clone_commit(host: Host, repo_root: Path, commit_sha: str, target: Path) -> None:
    """Clone the local repository and detach the clone at one commit.

    Args:
        host: The host tools.
        repo_root: The local repository.
        commit_sha: The full commit SHA (resolved by the preflight).
        target: The clone directory (must not exist).

    Raises:
        RuntimeError: The clone or the checkout failed, or the clone's
            HEAD is not the commit.
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(repo_root, Path), type(repo_root)
    assert isinstance(commit_sha, str), type(commit_sha)
    assert commit_sha.strip() and not commit_sha.startswith("-"), commit_sha
    assert isinstance(target, Path), type(target)
    proc = host.git(
        ["clone", "--no-local", "--quiet", "--no-checkout", str(repo_root), str(target)],
        cwd=repo_root,
        timeout=CLONE_TIMEOUT_S,
    )
    if not proc.ok:
        raise RuntimeError(f"git clone --no-local into {target} failed: {proc.stderr.strip()}")
    proc = host.git(["checkout", "--quiet", "--detach", commit_sha], cwd=target, timeout=CLONE_TIMEOUT_S)
    if not proc.ok:
        raise RuntimeError(
            f"git checkout of {commit_sha} in {target} failed "
            f"(a commit must be reachable from a branch or a tag): {proc.stderr.strip()}"
        )
    proc = host.git(["rev-parse", "HEAD"], cwd=target)
    head = proc.stdout.strip()
    if not proc.ok or head != commit_sha:
        raise RuntimeError(f"the clone {target} is at {head or 'an unknown commit'}, expected {commit_sha}")


def copy_fixtures(source: Path, target: Path) -> int:
    """Copy the plan fixtures into the run directory.

    Args:
        source: The fixtures directory of the harness.
        target: The fixtures directory of the run (must not exist).

    Returns:
        The number of copied files.
    """
    assert isinstance(source, Path), type(source)
    assert isinstance(target, Path), type(target)
    if source.is_dir():
        shutil.copytree(source, target, ignore=shutil.ignore_patterns(GITKEEP_NAME))
    else:
        target.mkdir(parents=True)
    result = sum(1 for path in target.rglob("*") if path.is_file())
    return result


def prepare_workspace(host: Host, config: RunConfig, run_id: str, commit_sha: str) -> dict[str, object]:
    """Create the run directory and the results directory of one run.

    An existing run directory is an error (a run never reuses one).

    Args:
        host: The host tools.
        config: The run configuration.
        run_id: The run id.
        commit_sha: The full commit SHA under test.

    Returns:
        The recorded facts (paths, commit, the number of fixtures).

    Raises:
        OSError: A directory exists already or cannot be created.
        RuntimeError: A clone or the scratch repository failed.
    """
    assert isinstance(host, Host), type(host)
    assert isinstance(config, RunConfig), type(config)
    run_dir = config.run_dir(run_id)
    results_dir = config.results_dir(run_id)
    run_dir.mkdir(parents=True, exist_ok=False)
    results_dir.mkdir(parents=True, exist_ok=False)
    (results_dir / TRANSCRIPTS_DIR_NAME).mkdir()
    for parts in (DATA_DOCS_PATH, DATA_FEAT_PATH, (AGENT_CWD_NAME,), (HARNESS_SETUP_NAME,), (DIAGRAMS_NAME,)):
        run_dir.joinpath(*parts).mkdir(parents=True)

    clone_commit(host, config.repo_root, commit_sha, run_dir / CHECKOUT_NAME)
    clone_commit(host, config.repo_root, commit_sha, run_dir / CLI_CHECKOUT_NAME)
    fixtures = copy_fixtures(config.fixtures_dir, run_dir / FIXTURES_NAME)

    proc = host.git(["init", "--quiet"], cwd=run_dir / AGENT_CWD_NAME)
    if not proc.ok:
        raise RuntimeError(f"git init of the scratch repository failed: {proc.stderr.strip()}")

    result: dict[str, object] = {
        "run_dir": str(run_dir),
        "results_dir": str(results_dir),
        "commit_sha": commit_sha,
        "fixtures": fixtures,
    }
    return result
