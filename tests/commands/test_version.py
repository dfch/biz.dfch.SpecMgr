# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the ``version`` command."""

import io
import unittest
from contextlib import redirect_stdout
from importlib.metadata import version as installed_version

from biz.dfch.specmgr.commands.version import version


class TestVersionCommand(unittest.TestCase):
    """Tests for the ``version`` command function."""

    def test_prints_installed_version(self):
        """The command must print the installed package version."""
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            version()
        self.assertEqual(buffer.getvalue().strip(), installed_version("biz-dfch-specmgr"))


if __name__ == "__main__":
    unittest.main()
