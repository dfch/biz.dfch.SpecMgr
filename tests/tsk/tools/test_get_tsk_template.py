# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the ``get_tsk_template`` ``@mcp.tool()`` wrapper (Task 3.9)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.tools import _packaged_data
from biz.dfch.specmgr.tsk.tools.get_tsk_template import get_tsk_template


class TestGetTskTemplateTool(unittest.TestCase):
    """Tests for the get_tsk_template tool."""

    def test_returns_real_packaged_template(self) -> None:
        """Against the real, committed packaged data file, without any patching."""
        result = get_tsk_template()

        self.assertIsInstance(result, str)
        self.assertTrue(result.startswith("---\n"))
        self.assertIn("type: tsk", result)
        self.assertIn("# Level 1 Heading is the Title of the Task List", result)

    def test_delegates_to_shared_data_reader(self) -> None:
        """The tool must return whatever general.tools._packaged_data.read_packaged_text() returns."""
        with tempfile.TemporaryDirectory() as tmp:
            template_path = Path(tmp) / "tsk_template.md"
            template_path.write_text("---\ntype: tsk\n---\n\n# Title\n", encoding="utf-8")

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=template_path):
                result = get_tsk_template()

            self.assertEqual(result, "---\ntype: tsk\n---\n\n# Title\n")

    def test_raises_file_not_found_when_template_missing(self) -> None:
        """A missing packaged template file must propagate FileNotFoundError uncaught."""
        with tempfile.TemporaryDirectory() as tmp:
            missing_path = Path(tmp) / "does-not-exist.md"

            with mock.patch.object(_packaged_data, "packaged_data_path", return_value=missing_path):
                with self.assertRaises(FileNotFoundError):
                    get_tsk_template()


if __name__ == "__main__":
    unittest.main()
