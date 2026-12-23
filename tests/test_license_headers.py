# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Permanent pin of the license declaration (feat-322-license, DEC a19d1390-b71d-41f3-99a9-3dce605f81b1).

Every tracked ``.py`` file starts (after a shebang line, if any) with the two SPDX lines of
:data:`HEADER` and a blank line, and holds no GNU license notice; ``LICENSES/AGPL-3.0-only.txt`` is a
byte copy of the root ``LICENSE``; ``pyproject.toml`` and ``REUSE.toml`` declare ``AGPL-3.0-only``.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import shutil
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

#: The repository root (this file lives at ``tests/test_license_headers.py``).
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCRIPT = _REPO_ROOT / "scripts" / "check_license_headers.py"


def _load_script():  # noqa: ANN202 -- a dynamically loaded module
    """Import the checker script as a module (it lives outside any package)."""
    spec = importlib.util.spec_from_file_location("check_license_headers", _SCRIPT)
    assert spec is not None and spec.loader is not None
    result = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = result
    spec.loader.exec_module(result)
    return result


_CHECKER = _load_script()
LICENSE_ID: str = _CHECKER.LICENSE_ID
HEADER: tuple[str, str] = _CHECKER.HEADER
header_problems = _CHECKER.header_problems


class TestHeaderProblems(unittest.TestCase):
    """The checker itself (ACC-004)."""

    def test_correct_header_passes(self):
        self.assertEqual(header_problems("\n".join(HEADER) + "\n\nimport os\n"), [])

    def test_header_only_file_passes(self):
        self.assertEqual(header_problems("\n".join(HEADER) + "\n"), [])

    def test_shebang_first_passes(self):
        self.assertEqual(header_problems("#!/usr/bin/env python3\n" + "\n".join(HEADER) + "\n\nx = 1\n"), [])

    def test_missing_header_fails(self):
        self.assertTrue(header_problems('"""Docstring."""\n'))

    def test_empty_file_fails(self):
        self.assertTrue(header_problems(""))

    def test_or_later_identifier_fails(self):
        # REUSE-IgnoreStart -- test data, not this file's license (feat-322)
        text = "# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch\n"
        text += "# SPDX-License-Identifier: AGPL-3.0-or-later\n"
        # REUSE-IgnoreEnd
        self.assertTrue(header_problems(text))

    def test_other_copyright_holder_fails(self):
        # REUSE-IgnoreStart -- test data, not this file's copyright (feat-322)
        text = "# SPDX-FileCopyrightText: 2026 Ronald Rink, http://d-fens.ch\n"
        text += f"# SPDX-License-Identifier: {LICENSE_ID}\n"
        # REUSE-IgnoreEnd
        self.assertTrue(header_problems(text))

    def test_kept_gnu_notice_fails(self):
        text = "\n".join(HEADER) + "\n\n# This program is free software: you can redistribute it\n"
        self.assertTrue(header_problems(text))

    def test_missing_blank_line_fails(self):
        self.assertTrue(header_problems("\n".join(HEADER) + "\nimport os\n"))

    def test_missing_blank_line_without_final_newline_fails(self):
        """G1: the third line is code and the file has no final newline."""
        self.assertTrue(header_problems("\n".join(HEADER) + "\nimport os"))

    def test_header_without_final_newline_passes(self):
        self.assertEqual(header_problems("\n".join(HEADER)), [])

    def test_further_spdx_tag_in_leading_comments_fails(self):
        """G2: a further SPDX tag line in the leading comment block."""
        # REUSE-IgnoreStart -- test data, not this file's license (feat-322)
        text = "\n".join(HEADER) + "\n# SPDX-License-Identifier: MIT\n\nimport os\n"
        # REUSE-IgnoreEnd
        self.assertTrue(header_problems(text))

    def test_further_copyright_line_in_leading_comments_fails(self):
        """G2: a further copyright line, in any case, in the leading comment block."""
        # REUSE-IgnoreStart -- test data, not this file's copyright (feat-322)
        lines = ("# Copyright 2026 Someone", "# COPYRIGHT someone", "# (c) copyright notice")
        # REUSE-IgnoreEnd
        for line in lines:
            with self.subTest(line=line):
                text = "\n".join(HEADER) + "\n\n" + line + "\n\nimport os\n"
                self.assertTrue(header_problems(text))

    def test_gnu_notice_in_module_docstring_fails(self):
        """G2: the former GNU notice text in the module docstring."""
        for phrase in ("This program is free software", "any later version"):
            with self.subTest(phrase=phrase):
                text = "\n".join(HEADER) + f'\n\n"""Module.\n\n{phrase}.\n"""\n\nimport os\n'
                self.assertTrue(header_problems(text))

    def test_texts_below_the_docstring_pass(self):
        """Code and strings below the module docstring may name SPDX tags, copyright and the GNU texts."""
        # REUSE-IgnoreStart -- test data, not this file's license or copyright (feat-322)
        body = 'X = "SPDX-License-Identifier and Copyright and This program is free software"\n'
        text = "\n".join(HEADER) + '\n\n"""Module."""\n\n# Copyright notes for later\n' + body
        # REUSE-IgnoreEnd
        self.assertEqual(header_problems(text), [])


class TestScript(unittest.TestCase):
    """The command line of the checker (the ``license-headers`` pre-commit hook)."""

    def test_headerless_file_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.py"
            path.write_text("import os\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                exit_code = _CHECKER.main([str(path)])
        self.assertEqual(exit_code, 1)
        self.assertIn(f"{path}: does not start with the two SPDX lines", output.getvalue())

    def test_correct_file_exits_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "good.py"
            path.write_text("\n".join(HEADER) + "\n\nimport os\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                exit_code = _CHECKER.main([str(path)])
        self.assertEqual(exit_code, 0)


@unittest.skipUnless(shutil.which("git") and (_REPO_ROOT / ".git").exists(), "needs a git checkout")
class TestRepoLicense(unittest.TestCase):
    """The license declaration of the real tracked tree (REQ-001 to REQ-003)."""

    def test_every_tracked_python_file_has_the_header(self):
        paths = _CHECKER.tracked_python_files(_REPO_ROOT)
        self.assertTrue(paths)
        failures = [line for path in paths for line in _CHECKER.file_problems(path)]
        self.assertEqual(failures, [], "\n".join(failures))

    def test_license_texts_are_identical(self):
        self.assertFalse((_REPO_ROOT / "LICENSES" / "AGPL-3.0-or-later.txt").exists())
        self.assertEqual(
            (_REPO_ROOT / "LICENSES" / f"{LICENSE_ID}.txt").read_bytes(),
            (_REPO_ROOT / "LICENSE").read_bytes(),
            "LICENSES/AGPL-3.0-only.txt must be a byte copy of LICENSE",
        )

    def test_pyproject_declares_the_license(self):
        project = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(project["license"], LICENSE_ID)

    def test_reuse_toml_declares_the_license(self):
        text = (_REPO_ROOT / "REUSE.toml").read_text(encoding="utf-8")
        self.assertNotIn("or-later", text)
        self.assertIn(f'SPDX-License-Identifier = "{LICENSE_ID}"', text)


if __name__ == "__main__":
    unittest.main()
