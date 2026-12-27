# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Pins of the two ``reuse spdx`` invocations in the GitHub workflows (feat-345-publish-spdx-all-extras).

The SPDX step of ``.github/workflows/publish.yml``'s ``create-github-release`` job ("Generate the
SPDX listing (feat-318)") and the smoke copy of ``.github/workflows/ci.yml`` ("Generate the SPDX
listing as publish.yml does (feat-318)") must stay identical up to their ``-o`` output-path
argument, and each must carry ``--all-extras``: ``reuse`` lives in the ``test`` extra, and the
v0.41.0 release failed with ``Failed to spawn: reuse`` when the release job's unpinned ``uv run``
recreated the 3.11 venv on ``.python-version``'s 3.14 with base and dev dependencies only
(GitHub issue #345). The smoke step alone cannot catch this drift class -- its ``UV_PYTHON`` pin
makes the venv always match -- so the pin is static.

The extraction anchors on the ``uv run`` lines of the two steps' ``run`` blocks, so ci.yml's
``::error::`` echo line -- which mentions ``reuse spdx`` but is not an invocation -- is not picked
up. The ``-o`` targets differ by design (the ``dist/`` path against ``"$out"``), so identity is
compared up to that argument only; a failure names the file and line it rejected.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKFLOWS = _REPO_ROOT / ".github" / "workflows"
_PUBLISH = _WORKFLOWS / "publish.yml"
_CI = _WORKFLOWS / "ci.yml"

#: A ``reuse spdx`` invocation line: ``uv run ... reuse spdx ...``. The ``uv run`` anchor skips
#: ci.yml's ``::error::`` echo line, which mentions the command but is not an invocation.
_INVOCATION_PATTERN = re.compile(r"^\s*uv run\b.*\breuse spdx\b")

#: The ``-o`` output-path argument in its workflow forms (a quoted or an unquoted target), so the
#: two invocations can be compared up to that argument only.
_OUTPUT_ARGUMENT_PATTERN = re.compile(r"""\s-o\s+(?:"[^"]*"|'[^']*'|\S+)""")


def _spdx_invocations(path: Path) -> list[tuple[int, str]]:
    """Return every ``reuse spdx`` invocation line of ``path`` as (1-based line number, stripped line)."""
    return [
        (number, line.strip())
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if _INVOCATION_PATTERN.match(line)
    ]


class TestSpdxWorkflowPins(unittest.TestCase):
    """The two ``reuse spdx`` invocations stay identical up to ``-o`` and keep ``--all-extras``."""

    def _single_invocation(self, path: Path) -> tuple[int, str]:
        """Return ``path``'s one ``reuse spdx`` invocation as (line number, stripped line)."""
        invocations = _spdx_invocations(path)
        self.assertEqual(
            len(invocations),
            1,
            f"{path.name}: expected exactly one 'uv run ... reuse spdx ...' invocation line, "
            f"found {len(invocations)}"
            + ("" if not invocations else f" at line(s) {', '.join(str(number) for number, _ in invocations)}"),
        )
        return invocations[0]

    def test_the_two_invocations_are_identical_up_to_their_output_argument(self):
        publish_number, publish_line = self._single_invocation(_PUBLISH)
        ci_number, ci_line = self._single_invocation(_CI)
        publish_prefix = _OUTPUT_ARGUMENT_PATTERN.sub("", publish_line).strip()
        ci_prefix = _OUTPUT_ARGUMENT_PATTERN.sub("", ci_line).strip()
        self.assertEqual(
            publish_prefix,
            ci_prefix,
            f"{_PUBLISH.name}:{publish_number} and {_CI.name}:{ci_number} differ up to the -o argument:\n"
            f"  {_PUBLISH.name}: {publish_prefix}\n"
            f"  {_CI.name}: {ci_prefix}",
        )

    def test_each_invocation_carries_all_extras(self):
        for path in (_PUBLISH, _CI):
            with self.subTest(workflow=path.name):
                number, line = self._single_invocation(path)
                self.assertIn("--all-extras", line, f"{path.name}:{number} lacks --all-extras: {line}")


if __name__ == "__main__":
    unittest.main()
