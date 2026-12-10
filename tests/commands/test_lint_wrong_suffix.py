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

"""Tests for the ``wrong suffix`` layout violation of ``specmgr lint`` (feat-275-svg Task 250.100).

Full review E1: a file at a registered domain's valid shard position whose
suffix is not the domain's registered suffix (``WholeBodyDomain.suffix``) was
parsed as that domain's type, failed and got a ``/repair`` pointer to a
document no tool of the domain lists. It is now a layout violation (exit 2,
never parsed), in both directions (an ``.md`` file under ``docs/svg/``, an
``.svg`` file under a markdown domain), for a hook-selected path and for the
root-name-independent sharded shape. A file with the domain's own suffix at
the same position is still parsed, and a misplaced foreign-suffix file keeps
its placement violation. These tests use the real registry (``req``,
``svg``), not a test-local domain.
"""

from __future__ import annotations

import contextlib
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from click.testing import Result
from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from tests.commands.test_lint import _REPO_ROOT, _hook_files_pattern

runner = CliRunner()

#: A canonical id (shard ``ab``).
_ID = "abcdef01-0000-0000-0000-000000000000"

#: The packaged, valid ``req`` and ``svg`` examples (each parses with its own domain's parser).
_SRC = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr"
_REQ_EXAMPLE = (_SRC / "req" / "data" / "req_example.md").read_text(encoding="utf-8")
_SVG_EXAMPLE = (_SRC / "svg" / "data" / "svg_example.svg").read_text(encoding="utf-8")


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def _write(self, rel_path: str, text: str) -> Path:
        path = self.tmp / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _invoke(self, *args: str) -> Result:
        self.enterContext(contextlib.chdir(self.tmp))
        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "docs")}):
            result = runner.invoke(app, ["lint", *args])
        return result


class TestWrongSuffixIsALayoutViolation(_Base):
    """A foreign suffix at a valid shard position is a layout violation, in both directions."""

    def _assert_wrong_suffix(self, result: Result, rel: str, doc_type: str, found: str, expected: str) -> None:
        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)
        self.assertIn(
            f"✗ {rel} ({doc_type}): layout violation: wrong suffix {found}; {doc_type} documents end in {expected}",
            result.stdout,
        )
        renamed = rel[: -len(found)] + expected
        self.assertIn(f"  fix it: git mv {rel} {renamed} if the file belongs to {doc_type}", result.stdout)
        # never parsed: no parse error and no /repair pointer to a document no tool lists
        self.assertNotIn("/repair", result.stdout)
        self.assertNotIn("not well-formed", result.stdout)

    def test_an_md_file_at_an_svg_shard_position(self):
        rel = f"docs/svg/en/ab/{_ID}-x.md"
        # even a perfectly valid req document is not an svg document
        self._write(rel, _REQ_EXAMPLE)

        result = self._invoke(rel)

        self._assert_wrong_suffix(result, rel, "svg", ".md", ".svg")

    def test_an_svg_file_at_a_markdown_shard_position(self):
        rel = f"docs/req/en/ab/{_ID}-x.svg"
        self._write(rel, _SVG_EXAMPLE)

        result = self._invoke(rel)

        self._assert_wrong_suffix(result, rel, "req", ".svg", ".md")

    def test_a_variant_language_position_is_checked_too(self):
        rel = f"docs/svg/de/ab/{_ID}-x.md"
        self._write(rel, "x")

        result = self._invoke(rel)

        self._assert_wrong_suffix(result, rel, "svg", ".md", ".svg")

    def test_the_hook_selected_md_file_under_docs_svg_with_skip_unrecognized(self):
        # the specmgr-lint hook selects every .md under docs/ and runs with --skip-unrecognized; the file
        # is still a layout violation, never skipped and never parsed
        rel = f"docs/svg/en/ab/{_ID}-x.md"
        pattern = _hook_files_pattern((_REPO_ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
        self.assertIsNotNone(pattern)
        assert pattern is not None
        self.assertIsNotNone(re.fullmatch(pattern, rel))
        self._write(rel, "not xml")

        result = self._invoke("--skip-unrecognized", rel)

        self._assert_wrong_suffix(result, rel, "svg", ".md", ".svg")

    def test_the_type_override_does_not_force_the_parse_at_a_docs_anchored_position(self):
        # like a placement violation, the docs-anchored wrong-suffix violation is independent of --type
        rel = f"docs/svg/en/ab/{_ID}-x.md"
        self._write(rel, _REQ_EXAMPLE)

        result = self._invoke("--type", "req", rel)

        self._assert_wrong_suffix(result, rel, "svg", ".md", ".svg")

    def test_a_root_name_independent_shard_position(self):
        rel = f"specdocs/svg/en/ab/{_ID}-x.md"
        self._write(rel, "x")

        result = self._invoke(rel)

        self._assert_wrong_suffix(result, rel, "svg", ".md", ".svg")

    def test_the_type_override_forces_the_parse_at_a_root_name_independent_position(self):
        # the root-name-independent shape is an inference rule; --type replaces it
        rel = f"specdocs/svg/en/ab/{_ID}-x.md"
        self._write(rel, _REQ_EXAMPLE)

        result = self._invoke("--type", "req", rel)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_a_violation_and_a_parse_failure_are_both_reported(self):
        wrong = f"docs/svg/en/ab/{_ID}-x.md"
        broken = f"docs/svg/en/ab/{_ID}-y.svg"
        self._write(wrong, "x")
        self._write(broken, "not xml")

        result = self._invoke(wrong, broken)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=1", result.stdout)
        self.assertIn(f"/repair svg {_ID}", result.stdout)


class TestOwnSuffixIsStillParsed(_Base):
    """A file with its domain's own suffix at a shard position is parsed, as before."""

    def test_an_md_file_at_a_markdown_shard_position_is_parsed(self):
        valid = f"docs/req/en/ab/{_ID}-x.md"
        broken = f"docs/req/en/ab/{_ID}-y.md"
        self._write(valid, _REQ_EXAMPLE)
        self._write(broken, "no frontmatter")

        result = self._invoke(valid, broken)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=2 failed=1 skipped=0 layout=0", result.stdout)
        self.assertIn(f"✗ {broken} (req): ", result.stdout)
        self.assertNotIn("wrong suffix", result.stdout)

    def test_an_svg_file_at_an_svg_shard_position_is_parsed(self):
        valid = f"docs/svg/en/ab/{_ID}-x.svg"
        broken = f"docs/svg/en/ab/{_ID}-y.svg"
        self._write(valid, _SVG_EXAMPLE)
        self._write(broken, "not xml")

        result = self._invoke(valid, broken)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=2 failed=1 skipped=0 layout=0", result.stdout)
        self.assertIn(f"✗ {broken} (svg): ", result.stdout)
        self.assertNotIn("wrong suffix", result.stdout)

    def test_a_root_name_independent_svg_file_is_parsed(self):
        valid = f"specdocs/svg/en/ab/{_ID}-x.svg"
        self._write(valid, _SVG_EXAMPLE)

        result = self._invoke(valid)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)


class TestMisplacedForeignSuffixKeepsThePlacementViolation(_Base):
    """A foreign-suffix file that also misses the sharded placement keeps the placement message, unchanged."""

    def test_a_misplaced_md_file_under_docs_svg(self):
        rel = "docs/svg/x.md"
        self._write(rel, "x")

        result = self._invoke(rel)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(
            f"✗ {rel} (svg): layout violation: missing language directory; correct path: docs/svg/en/<2-hex-shard>/x.md",
            result.stdout,
        )
        self.assertNotIn("wrong suffix", result.stdout)


if __name__ == "__main__":
    unittest.main()
