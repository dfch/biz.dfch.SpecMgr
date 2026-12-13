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

"""The harness configuration: fixed locations, defaults and the run config.

Every value that may need tuning is a named module-level default here
(the container limits, the image tags, the egress allowlist); `RunConfig`
carries the values of one run. Nothing in this module touches Docker,
ssh, git or the file system.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

#: The harness root (`evals/agent-test/`), resolved from this file.
HARNESS_ROOT: Path = Path(__file__).resolve().parents[1]

#: The local repository the harness lives in (the clone source of `--ref`).
REPO_ROOT: Path = HARNESS_ROOT.parents[1]

#: The gitignored root of the run directories and results directories.
DEFAULT_WORK_ROOT: Path = HARNESS_ROOT / "work"

#: The area that installs the setup the OpenCode part copies; the part
#: runs only in a full run or under `--area` with this area.
AREA_HARNESS: str = "harness"

#: The default directory of the committed run records (`--out` overrides it).
DEFAULT_OUT_DIR: Path = HARNESS_ROOT / "results"

#: The default raw token file (mode 600, outside the repository).
DEFAULT_TOKEN_FILE: Path = Path("~/.config/specmgr-agent-test/claude-token")

#: The tag of the Claude Code image (built by `--build-image`, Task 210.100).
DEFAULT_CLAUDE_IMAGE: str = "specmgr-agent-test:local"

#: The PlantUML sidecar image.
DEFAULT_PLANTUML_IMAGE: str = "plantuml/plantuml-server:tomcat"

#: The memory limit of the Claude Code container (`docker run --memory`).
DEFAULT_MEMORY_LIMIT: str = "8g"

#: The CPU limit of the Claude Code container (`docker run --cpus`).
DEFAULT_CPU_LIMIT: str = "4"

#: The pids limit of the Claude Code container (`docker run --pids-limit`).
DEFAULT_PIDS_LIMIT: int = 4096

#: The hosts the egress proxy allows.
DEFAULT_EGRESS_ALLOWLIST: tuple[str, ...] = ("api.anthropic.com", "pypi.org", "files.pythonhosted.org")

#: The only port the egress proxy allows.
DEFAULT_EGRESS_PORT: int = 443

#: The suffix of a run's results directory, a sibling of its run directory.
RESULTS_DIR_SUFFIX: str = ".results"

#: The Dockerfile of the Claude Code image; its directory is the build context.
DOCKERFILE: Path = HARNESS_ROOT / "docker" / "Dockerfile"

#: The plan files (`index.toml` and one TOML file per area).
PLANS_DIR: Path = HARNESS_ROOT / "plans"

#: The fixtures the run copies into `<run>/fixtures/`.
FIXTURES_SOURCE_DIR: Path = PLANS_DIR / "fixtures"

#: The egress proxy script, mounted read-only into the proxy sidecar.
EGRESS_PROXY_SCRIPT: Path = Path(__file__).resolve().parent / "egress_proxy.py"

#: The prefix of every Docker object (container, network) the harness creates.
RESOURCE_PREFIX: str = "specmgr-agent-test"

#: Where the run directory is mounted in the Claude Code container.
CONTAINER_RUN_DIR: str = "/run-dir"

#: The home directory of the Claude Code container (writable for its root).
CONTAINER_HOME: str = "/root"

#: The Claude Code config directory in the container.
CONTAINER_CLAUDE_CONFIG_DIR: str = "/root/.claude"

#: The fastembed model cache of the image (read-only at run time).
CONTAINER_FASTEMBED_CACHE: str = "/opt/fastembed-cache"

#: Where the egress proxy script is mounted in the proxy sidecar.
CONTAINER_PROXY_SCRIPT: str = "/opt/agent-test/egress_proxy.py"

#: The network alias and the listen port of the egress proxy sidecar.
PROXY_ALIAS: str = "proxy"
PROXY_PORT: int = 8888

#: The network alias and the port of the PlantUML sidecar.
PLANTUML_ALIAS: str = "plantuml"
PLANTUML_PORT: int = 8080

#: The loopback address and the ports of the two network-transport servers
#: started inside the Claude Code container.
MCP_LOOPBACK_HOST: str = "127.0.0.1"
MCP_SSE_PORT: int = 8765
MCP_HTTP_PORT: int = 8766

#: The Python version uv must use in the container (managed downloads are off).
CONTAINER_UV_PYTHON: str = "3.13"


@dataclass(frozen=True)
class RunConfig:
    """The values of one harness run (options plus defaults).

    Attributes:
        ref: The commit or branch under test, as given with `--ref`.
        token_file: The raw Claude token file (never read by the preflight).
        out_dir: The directory the run record is written to.
        area: The single area to run next to the seed area, or None for all.
        oc_host: The ssh host name or alias of the oc-farm host, or None.
        skip_opencode: True when the OpenCode part is skipped.
        oc_golden_dir: The `OC_FARM_GOLDEN_DIR` value for `oc-farm launch`, or
            None to read it from the oc-farm host's `~/.bashrc` at run time.
        build_image: True when the Claude Code image is built first.
        repo_root: The local repository `ref` is resolved and cloned from.
        work_root: The root of the run and results directories.
        claude_image: The tag of the Claude Code image.
        plantuml_image: The PlantUML sidecar image.
        memory_limit: The memory limit of the Claude Code container.
        cpu_limit: The CPU limit of the Claude Code container.
        pids_limit: The pids limit of the Claude Code container.
        egress_allowlist: The hosts the egress proxy allows.
        egress_port: The only port the egress proxy allows.
        fixtures_dir: The plan fixtures copied into the run directory.
        plans_dir: The directory of the plan files.
        enforce_ownership: True (the default) when a registered item that
            no plan owns fails the run before the first agent call, and a
            missing item without an owner fails the coverage check. False
            only lists such items (`--no-enforce-ownership`, for a run
            while the plans are still being written).
        secret_dir: The directory of the temporary token env file, or None
            for the default (`$XDG_RUNTIME_DIR`, else the system temporary
            directory); it must not be inside the run directory.
        keep_run_dir: True when the run directory (about 1 GB of checkouts)
            is kept after the report (`--keep-run-dir`, for debugging);
            by default it is removed and only the results directory stays.
    """

    ref: str
    token_file: Path
    out_dir: Path = DEFAULT_OUT_DIR
    area: str | None = None
    oc_host: str | None = None
    skip_opencode: bool = False
    oc_golden_dir: str | None = None
    build_image: bool = False
    repo_root: Path = REPO_ROOT
    work_root: Path = DEFAULT_WORK_ROOT
    claude_image: str = DEFAULT_CLAUDE_IMAGE
    plantuml_image: str = DEFAULT_PLANTUML_IMAGE
    memory_limit: str = DEFAULT_MEMORY_LIMIT
    cpu_limit: str = DEFAULT_CPU_LIMIT
    pids_limit: int = DEFAULT_PIDS_LIMIT
    egress_allowlist: tuple[str, ...] = DEFAULT_EGRESS_ALLOWLIST
    egress_port: int = DEFAULT_EGRESS_PORT
    fixtures_dir: Path = FIXTURES_SOURCE_DIR
    plans_dir: Path = PLANS_DIR
    enforce_ownership: bool = True
    secret_dir: Path | None = None
    keep_run_dir: bool = False

    def opencode_area_selected(self) -> bool:
        """Return True when the selected areas let the OpenCode part run.

        That is a full run or `--area harness`; `--skip-opencode` is not
        considered here.
        """
        result = self.area is None or self.area == AREA_HARNESS
        return result

    def run_dir(self, run_id: str) -> Path:
        """Return the run directory of one run (the container's only mount).

        Args:
            run_id: The run id.

        Returns:
            `<work_root>/<run_id>`.
        """
        assert isinstance(run_id, str), type(run_id)
        assert run_id.strip()
        result = self.work_root / run_id
        return result

    def results_dir(self, run_id: str) -> Path:
        """Return the results directory of one run (never mounted).

        Args:
            run_id: The run id.

        Returns:
            `<work_root>/<run_id>.results`, a sibling of the run directory.
        """
        assert isinstance(run_id, str), type(run_id)
        assert run_id.strip()
        result = self.work_root / f"{run_id}{RESULTS_DIR_SUFFIX}"
        return result
