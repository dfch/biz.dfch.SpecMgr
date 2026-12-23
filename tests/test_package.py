# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Smoke test: the base library imports without the ``cli``/``mcp`` extras."""

import unittest

from biz.dfch import specmgr


class TestPackage(unittest.TestCase):
    """Smoke tests for the base ``biz.dfch.specmgr`` package."""

    def test_import(self) -> None:
        """The base package exposes an empty ``__all__``."""
        self.assertEqual(specmgr.__all__, [])


if __name__ == "__main__":
    unittest.main()
