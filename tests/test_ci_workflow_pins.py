# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pins of the exact Python interpreter in the GitHub workflows (feat-338-python-3-14).

* **Install before sync** -- the ``build`` job's 3.14 matrix entry runs on the
  3.14.x that setup-uv provides, so the pinned interpreter of the drift checks
  is installed by an own step BEFORE ``Install dependencies``: the sync puts
  the locked, older ``uv`` of the dev extra into ``.venv/bin``, which is first
  on PATH, and that ``uv`` cannot download newer patch releases.
* **One exact pin** -- every exact ``X.Y.Z`` interpreter pin in
  ``.github/workflows/*.yml`` (a setup-uv ``python-version:`` with a patch
  level, every ``--python X.Y.Z`` and every ``uv python install X.Y.Z``) is
  the same value, so a later pin change cannot miss a site. ``publish.yml``
  pins the minor ``"3.11"`` only (no patch level) and is not matched.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKFLOWS = _REPO_ROOT / ".github" / "workflows"
_CI = _WORKFLOWS / "ci.yml"

_EXACT_PIN_PATTERNS = (
    re.compile(r"""python-version:\s*["']?(\d+\.\d+\.\d+)["']?"""),
    re.compile(r"""--python[ =]["']?(\d+\.\d+\.\d+)["']?"""),
    re.compile(r"""uv python install ["']?(\d+\.\d+\.\d+)["']?"""),
)


class TestCiWorkflowPins(unittest.TestCase):
    def test_ci_installs_the_314_pin_before_the_dependency_sync(self):
        """feat-338 Task 150.100: the pinned 3.14.11 is installed BEFORE ``Install dependencies``, which comes
        before the first step that runs ``--python 3.14.11``."""
        workflow = yaml.safe_load(_CI.read_text(encoding="utf-8"))
        steps = workflow["jobs"]["build"]["steps"]
        names = [step.get("name") for step in steps]
        install = names.index("Install Python 3.14.11 for the pinned drift checks")
        sync = names.index("Install dependencies")
        first_pinned = next(index for index, step in enumerate(steps) if "--python 3.14.11" in str(step.get("run", "")))

        self.assertEqual(steps[install]["if"], "matrix.python-version == '3.14'")
        self.assertEqual(steps[install]["run"], "uv python install 3.14.11")
        self.assertLess(install, sync)
        self.assertLess(sync, first_pinned)

    def test_every_exact_python_pin_in_the_workflows_is_the_same(self):
        """Every exact ``X.Y.Z`` pin across ``.github/workflows/*.yml`` holds one value (feat-338 review I3)."""
        pins: dict[str, list[str]] = {}
        for path in sorted(_WORKFLOWS.glob("*.yml")):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                for pattern in _EXACT_PIN_PATTERNS:
                    for match in pattern.finditer(line):
                        pins.setdefault(match.group(1), []).append(f"{path.name}:{number}")

        # The sites are many (ci.yml's drift steps, its two pinned jobs, commit-messages.yml);
        # a floor guards against a pattern that silently stops matching.
        self.assertGreaterEqual(sum(len(sites) for sites in pins.values()), 20, pins)
        self.assertEqual(len(pins), 1, pins)
        self.assertIn("ci.yml", " ".join(next(iter(pins.values()))))
        self.assertIn("commit-messages.yml", " ".join(next(iter(pins.values()))))


if __name__ == "__main__":
    unittest.main()
