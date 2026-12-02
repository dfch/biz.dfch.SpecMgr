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

"""Tests for the per-domain file suffix in ``specmgr lint`` (feat-275, Tasks 110.110/110.120).

``commands/lint.py`` reads each domain's document file suffix from the
registry (``WholeBodyDomain.suffix``) for the root-name-independent sharded
shape (``_sharded_shape``, and through it ``_infer_type``), the ``--type``/
``--all`` sweeps and the ``--dir`` classification (``_dir_sweep_paths``: its
probe and its messages). No domain with a non-markdown suffix is registered
in Phase 110, so these tests add a test-local ``tst`` domain with the
``.svg`` suffix to a copy of the registry-backed bundle (``dataclasses.
replace``) and patch it in. A misplaced docs-anchored file is a placement
layout violation whatever its suffix; a file at a valid shard position whose
suffix is not its domain's is a ``wrong suffix`` layout violation (Task
250.100, reversing the suffix part of the plan's "Ninth refinement points
settled", G4). The markdown domains' behavior is pinned unchanged otherwise,
messages included.
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import importlib
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from click.testing import Result
from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.general.tools._doc_paths import (
    DOCS_DIR_ENV_VAR,
    doc_base_dir,
    iter_doc_paths,
)
from biz.dfch.specmgr.general.tools._domains import WholeBodyDomain

lint = importlib.import_module("biz.dfch.specmgr.commands.lint")

runner = CliRunner()

#: The test-local domain name (not registered anywhere; added to a copy of the registry-backed bundle).
_TST = "tst"

#: The test-local domain's document file suffix.
_SVG = ".svg"

#: A canonical id (shard ``de``).
_ID = "deadbeef-0000-0000-0000-000000000000"

#: A second canonical id (shard ``ab``).
_OTHER_ID = "abcdef01-0000-0000-0000-000000000000"

#: The marker the test-local parser rejects.
_BROKEN = "BROKEN"


def _parse_tst(text: str, language: str | None = None) -> object:
    """The test-local ``parse_text`` adapter: any text parses, except one holding :data:`_BROKEN`."""
    assert isinstance(text, str), type(text)
    assert language is None or isinstance(language, str), type(language)
    if _BROKEN in text:
        raise AssertionError("tst: simulated parse failure")
    return text


def _tst_domain() -> WholeBodyDomain:
    result = WholeBodyDomain(
        name=_TST,
        base_dir=lambda: doc_base_dir(_TST),
        iter_paths=functools.partial(iter_doc_paths, suffix=_SVG),
        load_by_id=lambda base_dir, id_: (base_dir, id_),
        parse_text=_parse_tst,
        suffix=_SVG,
    )
    return result


def _registry_with_tst() -> Any:
    """The real registry-backed bundle plus the test-local ``tst`` domain (suffix ``.svg``)."""
    reg = lint._registry_backed()  # pylint: disable=protected-access
    tst = _tst_domain()
    real_lookup = reg.whole_body_domain

    def _lookup(name: str) -> WholeBodyDomain:
        if name == _TST:
            return tst
        return real_lookup(name)

    result = dataclasses.replace(
        reg,
        all_domains=(*reg.all_domains, _TST),
        uuid_domains=(*reg.uuid_domains, _TST),
        whole_body_domain=_lookup,
    )
    return result


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.reg = _registry_with_tst()

    def _write(self, rel_path: str, text: str = "ok") -> Path:
        path = self.tmp / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class TestShardedShapeSuffix(_Base):
    """``_sharded_shape`` (and ``_infer_type`` through it) take the domain's own suffix."""

    def test_the_tst_domain_matches_with_its_own_suffix_only(self):
        self.assertEqual(
            lint._sharded_shape(Path(f"specdocs/tst/en/de/{_ID}-x.svg"), self.reg),  # pylint: disable=protected-access
            (_TST, "en"),
        )
        self.assertIsNone(lint._sharded_shape(Path(f"specdocs/tst/en/de/{_ID}-x.md"), self.reg))  # pylint: disable=protected-access

    def test_a_markdown_domain_keeps_the_md_suffix(self):
        self.assertEqual(
            lint._sharded_shape(Path(f"specdocs/req/de/de/{_ID}-x.md"), self.reg),  # pylint: disable=protected-access
            ("req", "de"),
        )
        self.assertIsNone(lint._sharded_shape(Path(f"specdocs/req/en/de/{_ID}-x.svg"), self.reg))  # pylint: disable=protected-access

    def test_infer_type_follows_the_shape_suffix(self):
        svg = self._write(f"specdocs/tst/en/de/{_ID}-x.svg")
        md = self._write(f"specdocs/tst/en/de/{_ID}-x.md")
        req_svg = self._write(f"specdocs/req/en/de/{_ID}-x.svg")
        for path, expected in ((svg, _TST), (md, None), (req_svg, None)):
            with self.subTest(path=path):
                anchor = lint._docs_anchor(path, self.tmp, None)  # pylint: disable=protected-access
                self.assertIsNone(anchor.layout)
                self.assertEqual(lint._infer_type(path, anchor, self.reg), expected)  # pylint: disable=protected-access


class TestSweepSuffix(_Base):
    """The ``--type``/``--all`` default sweep enumerates the files of the domain's suffix."""

    def _seed(self) -> dict[str, Path]:
        paths = {
            "tst_en": self._write(f"docs/tst/en/de/{_ID}-a.svg"),
            "tst_fr": self._write(f"docs/tst/fr/ab/{_OTHER_ID}-b.svg"),
            "tst_md": self._write(f"docs/tst/en/de/{_ID}-a.md"),
            "req_md": self._write(f"docs/req/en/de/{_ID}-a.md"),
            "req_svg": self._write(f"docs/req/en/de/{_ID}-a.svg"),
        }
        return paths

    def test_all_languages_enumeration_uses_the_domain_suffix(self):
        paths = self._seed()
        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "docs")}):
            tst = list(lint._all_languages_paths_for(_TST, self.reg))  # pylint: disable=protected-access
            req = list(lint._all_languages_paths_for("req", self.reg))  # pylint: disable=protected-access

        self.assertEqual(tst, sorted([paths["tst_en"], paths["tst_fr"]]))
        self.assertEqual(req, [paths["req_md"]])

    def test_type_sweep_lints_the_svg_files_and_reports_the_repair_pointer(self):
        self._write(f"docs/tst/en/de/{_ID}-a.svg")
        broken = self._write(f"docs/tst/fr/ab/{_OTHER_ID}-b.svg", _BROKEN)
        self._write(f"docs/tst/en/ab/{_OTHER_ID}-ignored.md", _BROKEN)
        with (
            mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "docs")}),
            mock.patch.object(lint, "_registry_backed", return_value=self.reg),
        ):
            result = runner.invoke(app, ["lint", "--type", _TST])

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=2 failed=1 skipped=0 layout=0", result.stdout)
        self.assertIn(str(broken), result.stdout)
        self.assertIn(f"/repair {_TST} {_OTHER_ID}", result.stdout)


class TestDirSweepSuffix(_Base):
    """``_dir_sweep_paths``: the probe and the messages use the domain's suffix; ``.md`` messages unchanged."""

    def test_a_language_directory_of_svg_documents(self):
        doc = self._write(f"de/de/{_ID}-a.svg")
        self._write(f"de/de/{_ID}-a.md")

        result = lint._dir_sweep_paths(_TST, self.tmp / "de", self.reg)  # pylint: disable=protected-access

        self.assertIsNone(result.error)
        self.assertEqual(result.items, ((doc, "de"),))

    def test_a_domain_directory_of_svg_documents(self):
        en = self._write(f"tst/en/de/{_ID}-a.svg")
        fr = self._write(f"tst/fr/ab/{_OTHER_ID}-b.svg")

        result = lint._dir_sweep_paths(_TST, self.tmp / "tst", self.reg)  # pylint: disable=protected-access

        self.assertIsNone(result.error)
        self.assertEqual(result.items, ((en, "en"), (fr, "fr")))

    def test_stray_svg_files_are_a_usage_error_naming_the_svg_suffix(self):
        directory = self.tmp / "stray"
        self._write(f"stray/{_ID}-a.svg")

        result = lint._dir_sweep_paths(_TST, directory, self.reg)  # pylint: disable=protected-access

        self.assertEqual(
            result.error,
            f"--dir {directory}: the directory holds .svg files but no document in the sharded layout; expected a "
            f"domain directory ({directory}/<lang>/<2-hex-shard>/<file>.svg) or one language directory "
            f"({directory}/<2-hex-shard>/<file>.svg)",
        )
        self.assertEqual(result.items, ())

    def test_stray_md_files_are_not_svg_documents(self):
        self._write(f"stray/{_ID}-a.md")

        result = lint._dir_sweep_paths(_TST, self.tmp / "stray", self.reg)  # pylint: disable=protected-access

        self.assertIsNone(result.error)
        self.assertEqual(result.items, ())

    def test_the_md_message_of_a_markdown_domain_is_unchanged(self):
        directory = self.tmp / "stray"
        self._write(f"stray/{_ID}-a.md")

        result = lint._dir_sweep_paths("req", directory, self.reg)  # pylint: disable=protected-access

        self.assertEqual(
            result.error,
            f"--dir {directory}: the directory holds .md files but no document in the sharded layout; expected a "
            f"domain directory ({directory}/<lang>/<2-hex-shard>/<file>.md) or one language directory "
            f"({directory}/<2-hex-shard>/<file>.md)",
        )

    def test_the_both_readings_message_names_the_svg_suffix(self):
        directory = self.tmp / "tst"
        self._write(f"tst/de/{_ID}-a.svg")
        self._write(f"tst/en/de/{_ID}-b.svg")

        result = lint._dir_sweep_paths(_TST, directory, self.reg)  # pylint: disable=protected-access

        self.assertIsNotNone(result.error)
        self.assertIn("holds documents in both readings", result.error)
        self.assertIn(f"({directory}/<2-hex-shard>/<file>.svg)", result.error)


class TestPathModeSuffix(_Base):
    """Path mode: a root-name-independent ``.svg`` shard file is linted; a misplaced docs-anchored file is a
    layout violation whatever its suffix, and a file at a shard position with a foreign suffix is a ``wrong
    suffix`` layout violation (Task 250.100)."""

    def _invoke(self, *paths: Path) -> Result:
        self.enterContext(contextlib.chdir(self.tmp))
        with (
            mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "docs")}),
            mock.patch.object(lint, "_registry_backed", return_value=self.reg),
        ):
            result = runner.invoke(app, ["lint", *(str(path.relative_to(self.tmp)) for path in paths)])
        return result

    def test_a_broken_svg_shard_file_under_an_unnamed_root_fails_with_the_repair_pointer(self):
        path = self._write(f"specdocs/tst/en/de/{_ID}-x.svg", _BROKEN)

        result = self._invoke(path)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)
        self.assertIn(f"/repair {_TST} {_ID}", result.stdout)

    def test_a_valid_svg_shard_file_under_the_docs_root_passes(self):
        path = self._write(f"docs/tst/en/de/{_ID}-x.svg")

        result = self._invoke(path)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_a_docs_anchored_file_at_a_shard_position_with_a_foreign_suffix_is_a_layout_violation(self):
        # Task 250.100 reverses G4's "parsed whatever its suffix": the file is never parsed (no failure, no
        # /repair pointer), it is a wrong-suffix layout violation.
        path = self._write(f"docs/tst/en/de/{_ID}-x.md", _BROKEN)

        result = self._invoke(path)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)
        self.assertIn("layout violation: wrong suffix .md; tst documents end in .svg", result.stdout)
        self.assertNotIn("/repair", result.stdout)

    def test_misplaced_docs_anchored_files_are_layout_violations_whatever_their_suffix(self):
        for rel in (
            "docs/tst/x.svg",
            "docs/tst/de/x.svg",
            "docs/tst/en/zz/x.svg",
            "docs/tst/en/ab/cd/x.svg",
            "docs/tst/x.md",
        ):
            with self.subTest(path=rel):
                path = self._write(rel)

                result = self._invoke(path)

                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn("layout=1", result.stdout)
                path.unlink()


if __name__ == "__main__":
    unittest.main()
