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

"""Per-type frontmatter schema version (feat-307, DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919): ACC-001 and ACC-006.

- ACC-001: ``schema_version_from_token`` derives ``N.0.0`` from a ``vN`` token and rejects every malformed token
  (tested directly, not by reloading a module); each of the 15 ``<Type>Frontmatter`` classes exposes the value
  derived from its own ``SCHEMA_COMMENT_VERSION`` as ``SCHEMA_VERSION`` (uc and qa ``2.0.0``, all others ``1.0.0``),
  and its ``version`` default equals it.
- ACC-006: no module in ``src/`` or ``tests/`` references the removed ``CURRENT_SCHEMA_VERSION``,
  ``SCHEMA_MAJOR_VERSION`` or ``validate_schema_version``, and no create tool, ``adopt_svg`` or
  ``svg/tools/_content.py`` passes a ``version`` keyword (AST checks). A plain ``git grep`` for the removed names
  also hits the prose of the frozen parse-perf corpus document ``tests/fixtures/parse-perf/feat-m-1.mdtxt``
  (pinned by DEC 3c744957-494c-4afe-8490-f28c867357d7); that is expected, since ACC-006 is about modules only.
- The generated frontmatter JSON Schema carries ``version`` as ``default`` and ``const`` and lists it in
  ``required`` without dropping an existing entry (svg keeps ``id``).
"""

from __future__ import annotations

import ast
import importlib
import unittest
from pathlib import Path

from pydantic import ValidationError

from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.models.md import MarkdownFrontmatter, schema_version_from_token

#: The repository root (this file lives at ``tests/models/md/test_schema_version.py``).
_REPO_ROOT = Path(__file__).resolve().parents[3]

#: The doc types whose model package is ``v2``; every other doc type is ``v1``.
_V2_TYPES = frozenset({"uc", "qa"})

#: The names removed by feat-307 (REQ-006).
_REMOVED_NAMES = frozenset({"CURRENT_SCHEMA_VERSION", "SCHEMA_MAJOR_VERSION", "validate_schema_version"})


def _models(doc_type: str):
    """Return the model package of ``doc_type`` (``<type>/models/v1`` or ``v2``)."""
    result = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.models.{'v2' if doc_type in _V2_TYPES else 'v1'}")
    return result


def _frontmatter_cls(doc_type: str) -> type[MarkdownFrontmatter]:
    """Return the ``<Type>Frontmatter`` class of ``doc_type``."""
    result = getattr(_models(doc_type), f"{doc_type.capitalize()}Frontmatter")
    return result


class TestSchemaVersionFromToken(unittest.TestCase):
    """ACC-001: the token helper, tested directly."""

    def test_valid_tokens_give_n_0_0(self) -> None:
        for token, expected in (("v1", "1.0.0"), ("v2", "2.0.0"), ("v10", "10.0.0")):
            with self.subTest(token=token):
                self.assertEqual(schema_version_from_token(token), expected)

    def test_malformed_tokens_raise_value_error(self) -> None:
        for token in ("", "1", "v", "v0", "v00", "v01", "v1.0", "V2", "v-1", " v1", "v1 ", "v١"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                schema_version_from_token(token)


class TestPerTypeSchemaVersion(unittest.TestCase):
    """ACC-001: every doc type's ``SCHEMA_VERSION`` and ``version`` default."""

    def test_the_fifteen_doc_types_are_covered(self) -> None:
        self.assertEqual(len(WHOLE_BODY_DOMAINS), 15)

    def test_schema_version_is_derived_from_the_schema_comment_version(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                token = _models(doc_type).SCHEMA_COMMENT_VERSION
                self.assertEqual(cls.SCHEMA_VERSION, schema_version_from_token(token))
                self.assertEqual(cls.SCHEMA_VERSION, "2.0.0" if doc_type in _V2_TYPES else "1.0.0")

    def test_version_default_equals_schema_version(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                self.assertEqual(cls.model_fields["version"].default, cls.SCHEMA_VERSION)
                kwargs = {"id": "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"} if doc_type == "svg" else {}
                self.assertEqual(cls(**kwargs).version, cls.SCHEMA_VERSION)

    def test_only_the_exact_schema_version_is_accepted(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            cls = _frontmatter_cls(doc_type)
            kwargs = {"id": "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"} if doc_type == "svg" else {}
            other_major = "1.0.0" if doc_type in _V2_TYPES else "2.0.0"
            for value in (other_major, "1.0.1", "2.0.1", "1.4.2", "", None, 2, " 1.0.0"):
                with self.subTest(doc_type=doc_type, value=value), self.assertRaises(ValidationError) as caught:
                    cls.model_validate({**kwargs, "version": value})
                self.assertIn(f"must be {cls.SCHEMA_VERSION!r}, the type's schema version", str(caught.exception))

    def test_schema_publishes_default_const_and_required(self) -> None:
        """ACC-007's model side: the frontmatter JSON Schema carries the value and keeps every required entry."""
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                schema = cls.model_json_schema()
                self.assertEqual(schema["properties"]["version"]["default"], cls.SCHEMA_VERSION)
                self.assertEqual(schema["properties"]["version"]["const"], cls.SCHEMA_VERSION)
                self.assertEqual(schema["required"], ["id", "version"] if doc_type == "svg" else ["version"])


class TestRemovedNamesAndExplicitVersion(unittest.TestCase):
    """ACC-006 (AST checks)."""

    @staticmethod
    def _python_files(*roots: str) -> list[Path]:
        result = sorted(path for root in roots for path in (_REPO_ROOT / root).rglob("*.py"))
        return result

    def test_no_module_references_the_removed_names(self) -> None:
        offenders: list[str] = []
        for path in self._python_files("src", "tests"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                names: list[str] = []
                if isinstance(node, ast.Name):
                    names.append(node.id)
                elif isinstance(node, ast.Attribute):
                    names.append(node.attr)
                elif isinstance(node, ast.alias):
                    names.append(node.name)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    names.append(node.name)
                offenders.extend(f"{path.relative_to(_REPO_ROOT)}:{name}" for name in names if name in _REMOVED_NAMES)
        self.assertEqual(offenders, [])

    def test_no_create_tool_adopt_svg_or_content_passes_a_version_keyword(self) -> None:
        src = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr"
        paths = sorted(src.glob("*/tools/create_*.py")) + [
            src / "svg" / "tools" / "adopt_svg.py",
            src / "svg" / "tools" / "_content.py",
        ]
        self.assertEqual(len(paths), 17)
        offenders: list[str] = []
        for path in paths:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and any(keyword.arg == "version" for keyword in node.keywords):
                    offenders.append(f"{path.relative_to(_REPO_ROOT)}:{node.lineno}")
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
