# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pins of the exact Python interpreter in the GitHub workflows (feat-338-python-3-14).

* **Install before sync** -- the ``build`` job's 3.14 matrix entry runs on the
  3.14.x that setup-uv provides, so the pinned interpreter of the drift checks
  is installed by an own step BEFORE ``Install dependencies``: the sync puts
  the locked, older ``uv`` of the dev extra into ``.venv/bin``, which is first
  on PATH, and that ``uv`` cannot download newer patch releases.
* **One exact pin** -- every exact ``X.Y.Z`` interpreter pin in
  ``.github/workflows/*.yml`` and ``*.yaml`` is the same value, so a later pin
  change cannot miss a site. A pin is a setup-uv ``python-version:`` with a
  patch level (a scalar or a flow list such as ``["3.14.11"]``), a
  ``UV_PYTHON:``/``UV_PYTHON=`` value with a patch level, every
  ``--python X.Y.Z`` and every ``uv python install X.Y.Z``. A version without
  a patch level is no pin: the minor versions of the build matrix and
  ``publish.yml``'s ``"3.11"`` are not matched. YAML comments
  (a whole comment line, or a trailing `` #`` comment outside quotes) are
  ignored, so a history note in a comment can neither trap nor satisfy the
  check; the ``::error::`` regenerate hints are inside ``run:`` strings, not
  comments, and count. A pin in a multi-line block list (``- "3.14.11"`` on
  its own line) is not matched; the workflows have none.

The c4-skills harness pin (``evals/c4-skills/c4_skills/pins.py``
``PYTHON_VERSION_PIN``) is tied to the CI docs pin in
``tests/evals/test_pins_cache_report.py``, next to the other c4-skills pin
tests, and the agent-test Dockerfile in
``tests/evals/agent_test/test_environment.py``.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKFLOWS = _REPO_ROOT / ".github" / "workflows"
_CI = _WORKFLOWS / "ci.yml"

_VERSION = r"""["']?(\d+\.\d+\.\d+)["']?"""
_EXACT_PIN_PATTERNS = (
    re.compile(r"python-version:\s*" + _VERSION),
    re.compile(r"--python[ =]" + _VERSION),
    re.compile(r"uv python install " + _VERSION),
    re.compile(r"\bUV_PYTHON[:=]\s*" + _VERSION),
)
_FLOW_LIST_PATTERN = re.compile(r"python-version:\s*\[([^\]]*)\]")
_FLOW_LIST_ITEM_PATTERN = re.compile(r"""(?:^|,)\s*["']?(\d+\.\d+\.\d+)["']?\s*(?=,|$)""")

#: A floor, not an exact count: the number of non-comment pins in the workflows today (one per match, not per
#: line): ci.yml 44, among them 18 in the 18 `::error::` hints that name `--python` (the coverage-badge hint names
#: none), and commit-messages.yml 2. Raise it when you add sites; a lower count means a site or a pattern was lost.
_EXPECTED_PIN_SITES = 46


def _strip_comment(line: str) -> str:
    """Return ``line`` without its YAML comment: a whole comment line, or a `` #`` outside quotes.

    An apostrophe in a plain scalar or shell text, or a backslash-escaped quote, can keep a trailing comment
    unstripped, which only errs toward failing (a pin in it counts); the workflows have none today.
    """
    result = line
    quote = ""
    for index, char in enumerate(line):
        if quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char == "#" and (index == 0 or line[index - 1] in " \t"):
            result = line[:index]
            break
    return result


def _exact_python_pins(line: str) -> list[str]:
    """Return every exact ``X.Y.Z`` Python pin in one workflow line, comments ignored."""
    text = _strip_comment(line)
    result = [match.group(1) for pattern in _EXACT_PIN_PATTERNS for match in pattern.finditer(text)]
    for flow_list in _FLOW_LIST_PATTERN.finditer(text):
        result.extend(item.group(1) for item in _FLOW_LIST_ITEM_PATTERN.finditer(flow_list.group(1)))
    return result


class TestExactPythonPinMatcher(unittest.TestCase):
    """Synthetic lines pin what the matcher finds (false negatives) and what it skips (false positives)."""

    def test_matches_every_pin_form(self):
        cases = {
            '        python-version: "3.14.11"': ["3.14.11"],
            "        python-version: 3.14.11": ["3.14.11"],
            '        python-version: ["3.14.11"]': ["3.14.11"],
            "        python-version: [ '3.14.11', \"3.14.10\" ]": ["3.14.11", "3.14.10"],
            '        python-version: ["3.12", "3.14.11"]': ["3.14.11"],
            "      UV_PYTHON: 3.14.11": ["3.14.11"],
            '      UV_PYTHON: "3.14.11"': ["3.14.11"],
            "      run: UV_PYTHON=3.14.11 uv sync --frozen": ["3.14.11"],
            "      run: uv sync --frozen --python 3.14.11 --all-extras": ["3.14.11"],
            '      run: uv sync --frozen --python="3.14.11"': ["3.14.11"],
            "      run: uv python install 3.14.11": ["3.14.11"],
            "  echo \"::error::run 'uv run --python 3.14.11 specmgr docs'\"": ["3.14.11"],
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.assertEqual(_exact_python_pins(line), expected)

    def test_skips_versions_without_a_patch_level_and_comments(self):
        cases = (
            '        python-version: ["3.11", "3.12", "3.14", "3.15"]',
            '        python-version: "3.11"',
            "        python-version: ${{ matrix.python-version }}",
            "      UV_PYTHON: 3.14",
            "      UV_PYTHON_DOWNLOADS: never",
            '      run: uv sync --frozen --all-extras --python "3.11" # NOSONAR',
            "      # the 2026-10-15 pin was --python 3.12.13",
            "# uv python install 3.12.13",
            "      run: uv sync --frozen  # was --python 3.12.13",
            "    - name: Install Python 3.14.11 for the pinned drift checks",
        )
        for line in cases:
            with self.subTest(line=line):
                self.assertEqual(_exact_python_pins(line), [])

    def test_a_hash_inside_quotes_is_no_comment(self):
        self.assertEqual(_exact_python_pins('      run: echo "see # notes" && uv sync --python 3.14.11'), ["3.14.11"])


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
        """Every exact ``X.Y.Z`` pin across ``.github/workflows/*.yml``/``*.yaml`` holds one value (feat-338
        review I3, hardened in Phase 170)."""
        paths = sorted([*_WORKFLOWS.glob("*.yml"), *_WORKFLOWS.glob("*.yaml")])
        pins: dict[str, list[str]] = {}
        for path in paths:
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                for pin in _exact_python_pins(line):
                    pins.setdefault(pin, []).append(f"{path.name}:{number}")

        self.assertEqual(len(pins), 1, pins)
        sites = next(iter(pins.values()))
        # The floor guards against a pattern that silently stops matching.
        self.assertGreaterEqual(len(sites), _EXPECTED_PIN_SITES, pins)
        self.assertIn("ci.yml", " ".join(sites))
        self.assertIn("commit-messages.yml", " ".join(sites))


if __name__ == "__main__":
    unittest.main()
