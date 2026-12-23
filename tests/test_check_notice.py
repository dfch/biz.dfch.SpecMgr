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

"""`scripts/check_notice.py` tests (feat-318, issue #318, ACC-009)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from email.message import Message
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO_ROOT / "scripts" / "check_notice.py"

_SEP = "-" * 79

# REUSE-IgnoreStart -- a sample NOTICE copyright line, not this file's (feat-318)
#: The copyright line of the sample NOTICE entries.
_SAMPLE_COPYRIGHT = "Copyright (c) 2026 Someone"
# REUSE-IgnoreEnd

_LOCK = """
version = 1

[[package]]
name = "biz-dfch-specmgr"
version = "1.0.0"
source = { editable = "." }
dependencies = [
    { name = "pydantic" },
    { name = "python-dotenv" },
]

[package.optional-dependencies]
cli = [
    { name = "rich" },
]
mcp = [
    { name = "mcp" },
    { name = "rich" },
]
similarity = [
    { name = "fastembed" },
    { name = "mcp" },
]
test = [
    { name = "pytest" },
]

[[package]]
name = "pydantic"
version = "2.0.0"
"""


def _load_script():  # noqa: ANN202 -- a dynamically loaded module
    """Import the script as a module (it lives outside any package)."""
    spec = importlib.util.spec_from_file_location("check_notice", _SCRIPT)
    assert spec is not None and spec.loader is not None
    result = importlib.util.module_from_spec(spec)
    # Registered before running it: a dataclass looks its module up in sys.modules.
    sys.modules[spec.name] = result
    spec.loader.exec_module(result)
    return result


def _metadata(**fields: str | list[str]) -> Message:
    """Build core metadata: keyword names use `_` for `-`; a list adds one header per value."""
    result = Message()
    for key, value in fields.items():
        for item in value if isinstance(value, list) else [value]:
            result[key.replace("_", "-")] = item
    return result


def _notice(*entries: str, bundled: str = "") -> str:
    """Build a NOTICE text: a header block, then one block per entry, then the bundled section."""
    result = (
        "Project\n"
        + _SAMPLE_COPYRIGHT
        + "\n\n"
        + _SEP
        + "\nTHIRD-PARTY NOTICES\n"
        + _SEP
        + "\n\nThis project depends on the following libraries.\n"
    )
    for entry in entries:
        result += "\n" + _SEP + "\n" + entry + "\n"
    if bundled:
        result += "\n" + _SEP + "\nBUNDLED THIRD-PARTY CONTENT\n" + _SEP + "\n\n" + bundled + "\n"
    return result


def _entry(name: str, license_: str) -> str:
    """One NOTICE entry for `name` with the license line `license_`."""
    return f"{name}\n{_SAMPLE_COPYRIGHT}\nLicense: {license_}\nhttps://example.com\n\nLicense text.\n"


class TestScopeFromLock(unittest.TestCase):
    """`scope_from_lock` reads the direct runtime dependencies of the package."""

    def setUp(self) -> None:
        self.sut = _load_script()

    def test_base_and_runtime_extras_without_test_extra(self) -> None:
        result = self.sut.scope_from_lock(_LOCK)

        self.assertEqual(result, ["fastembed", "mcp", "pydantic", "python-dotenv", "rich"])

    def test_self_reference_is_excluded(self) -> None:
        lock = _LOCK.replace('{ name = "fastembed" },', '{ name = "fastembed" },\n    { name = "biz-dfch-specmgr" },')

        result = self.sut.scope_from_lock(lock)

        self.assertNotIn("biz-dfch-specmgr", result)


class TestParseNotice(unittest.TestCase):
    """`parse_notice` reads the dependency entries and stops at the bundled section."""

    def setUp(self) -> None:
        self.sut = _load_script()

    def test_entries_with_and_without_extra(self) -> None:
        text = _notice(_entry("pydantic", "MIT"), _entry('rich (optional "cli" extra)', "MIT"))

        entries, errors = self.sut.parse_notice(text)

        self.assertEqual(errors, [])
        self.assertEqual([(e.name, e.license) for e in entries], [("pydantic", "MIT"), ("rich", "MIT")])

    def test_bundled_section_is_not_read(self) -> None:
        text = _notice(_entry("pydantic", "MIT"), bundled=_SEP + "\n" + _entry("upstream-skill", "MIT"))

        entries, _ = self.sut.parse_notice(text)

        self.assertEqual([e.name for e in entries], ["pydantic"])

    def test_dash_line_inside_license_text_is_not_an_entry(self) -> None:
        """G3: a separator-like line inside a license text splits it, but the
        rest has no `License:` header line, so it is neither an entry nor an error."""
        entry = _entry("pydantic", "MIT") + "\n" + _SEP + "\nSome license text after a rule.\nMore text.\n"
        text = _notice(entry)

        entries, errors = self.sut.parse_notice(text)

        self.assertEqual(errors, [])
        self.assertEqual([e.name for e in entries], ["pydantic"])

    def test_license_line_in_license_body_is_ignored(self) -> None:
        """S1/G3: a `License:` line at column 0 below the header (inside the
        license text) is never read as the entry's license."""
        entry = "pydantic\n" + _SAMPLE_COPYRIGHT + "\nLicense: MIT\nhttps://example.com\n\nLicense: GPL-3.0-only\n"
        text = _notice(entry)

        entries, _ = self.sut.parse_notice(text)

        self.assertEqual([(e.name, e.license) for e in entries], [("pydantic", "MIT")])

    def test_three_copyright_lines_keep_the_license_line(self) -> None:
        """I1 (second review): the header ends at the first blank line, so
        any number of copyright lines keeps `License:` inside it."""
        entry = (
            "python-dotenv\n"
            + "\n".join([_SAMPLE_COPYRIGHT] * 3)
            + "\nLicense: BSD-3-Clause\nhttps://example.com\n\nLicense text.\n"
        )

        entries, errors = self.sut.parse_notice(_notice(entry))

        self.assertEqual(errors, [])
        self.assertEqual([(e.name, e.license) for e in entries], [("python-dotenv", "BSD-3-Clause")])

    def test_name_line_without_license_line_is_reported(self) -> None:
        """I1 (second review): an entry without a header `License:` line is
        reported, not silently skipped."""
        entry = "pydantic\n" + _SAMPLE_COPYRIGHT + "\nhttps://example.com\n\nLicense text.\n"

        entries, errors = self.sut.parse_notice(_notice(entry))

        self.assertEqual(entries, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("pydantic: the entry has no 'License: <SPDX expression>' line", errors[0])

    def test_project_header_block_is_never_an_entry(self) -> None:
        text = "biz.dfch.SpecMgr\n" + _SAMPLE_COPYRIGHT + "\n\n" + _SEP + "\n" + _entry("pydantic", "MIT")

        entries, errors = self.sut.parse_notice(text)

        self.assertEqual(errors, [])
        self.assertEqual([e.name for e in entries], ["pydantic"])

    def test_combined_entry_is_reported(self) -> None:
        text = _notice(_entry('mcp / mcp-types (optional "mcp" extra)', "MIT"))

        entries, errors = self.sut.parse_notice(text)

        self.assertEqual(entries, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("mcp / mcp-types", errors[0])


class TestDeclaredLicense(unittest.TestCase):
    """`declared_license` reads the three metadata sources in order."""

    def setUp(self) -> None:
        self.sut = _load_script()

    def test_license_expression_first(self) -> None:
        result = self.sut.declared_license(_metadata(License_Expression="Apache-2.0", License="MIT"))

        self.assertEqual(result, "Apache-2.0")

    def test_plain_license_field(self) -> None:
        result = self.sut.declared_license(_metadata(License="BSD-3-Clause"))

        self.assertEqual(result, "BSD-3-Clause")

    def test_classifier_when_license_field_is_free_text(self) -> None:
        meta = _metadata(
            License="Permission is hereby granted, free of charge, ...",
            Classifier=["License :: OSI Approved :: MIT License", "Programming Language :: Python"],
        )

        result = self.sut.declared_license(meta)

        self.assertEqual(result, "MIT")

    def test_unknown_license_field_falls_back_to_classifier(self) -> None:
        """E1: `UNKNOWN` (the old setuptools default) is no SPDX identifier."""
        meta = _metadata(License="UNKNOWN", Classifier=["License :: OSI Approved :: MIT License"])

        result = self.sut.declared_license(meta)

        self.assertEqual(result, "MIT")

    def test_unknown_license_field_alone_is_undetermined(self) -> None:
        result = self.sut.declared_license(_metadata(License="UNKNOWN"))

        self.assertIsNone(result)

    def test_bare_words_are_not_spdx_identifiers(self) -> None:
        for value in (
            "BSD",
            "GPL",
            "Apache",
            "mit",
            "UNKNOWN",
            "",
            "AND MIT",
            "MIT MIT",
            "MIT AND",
            "(MIT",
            "MIT)",
            "MIT WITH",
            "WITH MIT",
        ):
            with self.subTest(value=value):
                self.assertFalse(self.sut.is_known_spdx_expression(value))

    def test_known_spdx_expressions(self) -> None:
        for value in (
            "MIT",
            "Apache-2.0 OR MIT",
            "(MIT OR Apache-2.0) AND BSD-3-Clause",
            "Apache-2.0 WITH LLVM-exception",
        ):
            with self.subTest(value=value):
                self.assertTrue(self.sut.is_known_spdx_expression(value))

    def test_undetermined_without_any_source(self) -> None:
        result = self.sut.declared_license(_metadata(Classifier=["License :: OSI Approved :: BSD License"]))

        self.assertIsNone(result)


class TestFindProblems(unittest.TestCase):
    """`find_problems` reports every mismatch with the package named (ACC-009)."""

    def setUp(self) -> None:
        self.sut = _load_script()
        self.entry = self.sut.NoticeEntry

    def test_match_returns_nothing(self) -> None:
        result = self.sut.find_problems(["pydantic"], [self.entry("pydantic", "MIT")], {"pydantic": "MIT"})

        self.assertEqual(result, [])

    def test_dependency_without_entry(self) -> None:
        result = self.sut.find_problems(["fastembed"], [], {"fastembed": "Apache-2.0"})

        self.assertEqual(len(result), 1)
        self.assertIn("fastembed: a direct dependency without an entry", result[0])
        self.assertIn("License: Apache-2.0", result[0])

    def test_entry_without_dependency(self) -> None:
        result = self.sut.find_problems([], [self.entry("mcp-types", "MIT")], {})

        self.assertEqual(len(result), 1)
        self.assertIn("mcp-types: listed, but not a direct runtime dependency", result[0])

    def test_license_mismatch(self) -> None:
        result = self.sut.find_problems(["pydantic"], [self.entry("pydantic", "BSD-3-Clause")], {"pydantic": "MIT"})

        self.assertEqual(len(result), 1)
        self.assertIn("pydantic: the entry says 'License: BSD-3-Clause', the package declares 'MIT'", result[0])

    def test_undetermined_license(self) -> None:
        result = self.sut.find_problems(["oddpkg"], [self.entry("oddpkg", "MIT")], {"oddpkg": None})

        self.assertEqual(len(result), 1)
        self.assertIn("oddpkg: its declared license cannot be determined", result[0])

    def test_not_installed_package(self) -> None:
        """S2: a package in scope that is not installed is reported as such."""
        result = self.sut.find_problems(
            ["fastembed"], [self.entry("fastembed", "Apache-2.0")], {}, frozenset({"fastembed"})
        )

        self.assertEqual(len(result), 1)
        self.assertIn("fastembed: not installed", result[0])
        self.assertIn("--all-extras", result[0])

    def test_duplicate_entry(self) -> None:
        entries = [self.entry("pydantic", "MIT"), self.entry("pydantic", "MIT")]

        result = self.sut.find_problems(["pydantic"], entries, {"pydantic": "MIT"})

        self.assertEqual(len(result), 1)
        self.assertIn("pydantic: listed more than once", result[0])


class TestMain(unittest.TestCase):
    """G1: `main()` exits 1 and names the package on stderr, or exits 0 (ACC-009)."""

    _LOCK = """
version = 1

[[package]]
name = "biz-dfch-specmgr"
version = "1.0.0"
source = { editable = "." }
dependencies = [
    { name = "pydantic" },
]
"""

    def setUp(self) -> None:
        self.sut = _load_script()
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "uv.lock").write_text(self._LOCK, encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run(self) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.sut.main(self.root)
        return code, out.getvalue(), err.getvalue()

    def test_missing_entry_exits_one_and_names_the_package(self) -> None:
        (self.root / "NOTICE").write_text(_notice(), encoding="utf-8")

        code, _, err = self._run()

        self.assertEqual(code, 1)
        self.assertIn("pydantic: a direct dependency without an entry", err)

    def test_matching_notice_exits_zero(self) -> None:
        (self.root / "NOTICE").write_text(_notice(_entry("pydantic", "MIT")), encoding="utf-8")

        code, out, err = self._run()

        self.assertEqual(code, 0, err)
        self.assertIn("1 direct runtime dependencies", out)


class TestScriptOnRepository(unittest.TestCase):
    """The committed `NOTICE` matches the direct runtime dependencies in `uv.lock`."""

    def test_script_exits_zero_on_the_repository(self) -> None:
        proc = subprocess.run(  # noqa: S603 -- fixed interpreter and script path
            [sys.executable, str(_SCRIPT)], capture_output=True, text=True, timeout=120, check=False
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
