# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the ``get_feat_example`` ``@mcp.tool()`` wrapper (Task 2.3, real packaged data from Task 3.1)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.feat.tools.get_feat_example import get_feat_example
from biz.dfch.specmgr.general.tools import _packaged_data


class TestGetFeatExampleTool(unittest.TestCase):
    """Tests for the get_feat_example tool."""

    def test_returns_real_packaged_example(self) -> None:
        """Against the real, committed packaged data file, without any patching."""
        result = get_feat_example()

        self.assertIsInstance(result, str)
        self.assertTrue(result.startswith("---\n"))
        self.assertIn("type: feat", result)
        self.assertIn("# Feature: Example Widget", result)

    def test_delegates_to_shared_data_reader(self) -> None:
        """The tool must return whatever general.tools._packaged_data.read_packaged_text() returns."""
        with tempfile.TemporaryDirectory() as tmp:
            example_path = Path(tmp) / "feat_example.md"
            example_path.write_text("---\ntype: feat\n---\n\n# Feature: Title\n", encoding="utf-8")

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=example_path):
                result = get_feat_example()

            self.assertEqual(result, "---\ntype: feat\n---\n\n# Feature: Title\n")

    def test_raises_file_not_found_when_example_missing(self) -> None:
        """A missing packaged example file must propagate FileNotFoundError uncaught."""
        with tempfile.TemporaryDirectory() as tmp:
            missing_path = Path(tmp) / "does-not-exist.md"

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=missing_path):
                with self.assertRaises(FileNotFoundError):
                    get_feat_example()


if __name__ == "__main__":
    unittest.main()
