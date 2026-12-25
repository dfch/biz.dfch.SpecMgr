# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Per-type frontmatter schema version (feat-307, DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919, amended by
DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, feat-326).

- feat-326 REQ-012: ``checked_schema_version`` (the replacement of feat-307's ``schema_version_from_token``) accepts
  an explicit ``<major>.<minor>.0`` version whose major is the major of the ``vN`` token and rejects every malformed
  token, malformed version and major mismatch (tested directly, and at class definition, where a mismatch fails at
  import); each of the 15 ``<Type>Frontmatter`` classes declares ``SCHEMA_VERSION`` (since feat-326 Phase 170:
  req, gol, dec, sop, rsk, prb, vcr and set ``1.1.0``, uc ``2.1.0``, qa ``2.0.0``, all others ``1.0.0``), names its
  schema history, and its ``version`` default equals it.
- ACC-010 (model side), with a test-only frontmatter class whose history lists two minors of one major: both
  versions parse; a constant that is not the newest entry of its major fails when the history is loaded; the
  schema ``enum`` equals the history versions of the current major (for uc/qa without ``1.0.0``).
- ACC-011 (model side): the REQ-013 order and signatures, the compound cases included.
- feat-307 ACC-006: no module in ``src/`` or ``tests/`` references the removed ``CURRENT_SCHEMA_VERSION``,
  ``SCHEMA_MAJOR_VERSION``, ``validate_schema_version`` or ``schema_version_from_token``, and no create tool,
  ``adopt_svg`` or ``svg/tools/_content.py`` passes a ``version`` keyword (AST checks). A plain ``git grep`` for the
  removed names also hits the prose of the frozen parse-perf corpus document
  ``tests/fixtures/parse-perf/feat-m-1.mdtxt`` (pinned by DEC 3c744957-494c-4afe-8490-f28c867357d7); that is
  expected, since ACC-006 is about modules only.
- The generated frontmatter JSON Schema carries ``version`` as ``default`` and ``enum`` (no ``const``) and lists it
  in ``required`` without dropping an existing entry (svg keeps ``id``).
"""

from __future__ import annotations

import ast
import importlib
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import ClassVar, Literal
from unittest import mock

from pydantic import Field, ValidationError

from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.models.md import MarkdownFrontmatter, checked_schema_version
from biz.dfch.specmgr.models.md import schema_history as schema_history_module
from biz.dfch.specmgr.models.md._util import (
    VERSION_HISTORY_SIGNATURE,
    VERSION_NEWER_SIGNATURE,
    version_history_message,
    version_missing_message,
    version_newer_message,
    version_no_frontmatter_message,
)
from biz.dfch.specmgr.models.md.schema_history import reset_schema_history_cache

from ._schema_history_fixtures import injected_history

#: The repository root (this file lives at ``tests/models/md/test_schema_version.py``).
_REPO_ROOT = Path(__file__).resolve().parents[3]

#: The doc types whose model package is ``v2``; every other doc type is ``v1``.
_V2_TYPES = frozenset({"uc", "qa"})

#: The accepted versions of every doc type, newest first (the history entries of the current major; the first is
#: ``SCHEMA_VERSION``). feat-326 Phase 170 (REQ-016) bumped nine types by one minor; the other six are unchanged.
_ACCEPTED_VERSIONS: dict[str, tuple[str, ...]] = {
    "req": ("1.1.0", "1.0.0"),
    "uc": ("2.1.0", "2.0.0"),
    "tsk": ("1.0.0",),
    "qa": ("2.0.0",),
    "prb": ("1.1.0", "1.0.0"),
    "gol": ("1.1.0", "1.0.0"),
    "rsk": ("1.1.0", "1.0.0"),
    "dec": ("1.1.0", "1.0.0"),
    "sop": ("1.1.0", "1.0.0"),
    "feat": ("1.0.0",),
    "vcr": ("1.1.0", "1.0.0"),
    "sysrs": ("1.0.0",),
    "txt": ("1.0.0",),
    "set": ("1.1.0", "1.0.0"),
    "svg": ("1.0.0",),
}

#: The names removed by feat-307 (REQ-006) and feat-326 (REQ-012).
_REMOVED_NAMES = frozenset(
    {"CURRENT_SCHEMA_VERSION", "SCHEMA_MAJOR_VERSION", "validate_schema_version", "schema_version_from_token"}
)

#: The read context ``parse_frontmatter`` passes.
_READ = {"read": True}


def _models(doc_type: str):
    """Return the model package of ``doc_type`` (``<type>/models/v1`` or ``v2``)."""
    result = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.models.{'v2' if doc_type in _V2_TYPES else 'v1'}")
    return result


def _frontmatter_cls(doc_type: str) -> type[MarkdownFrontmatter]:
    """Return the ``<Type>Frontmatter`` class of ``doc_type``."""
    result = getattr(_models(doc_type), f"{doc_type.capitalize()}Frontmatter")
    return result


class _TwoMinorFrontmatter(MarkdownFrontmatter):
    """A test-only frontmatter whose history lists two minors of major 3 (and an older major)."""

    type: Literal["tst"] = "tst"  # type: ignore[assignment]
    SCHEMA_VERSION: ClassVar[str] = checked_schema_version("3.2.0", "v3")
    SCHEMA_HISTORY_FILE: ClassVar[tuple[str, str] | None] = ("unused", "unused")
    version: str = Field(default=SCHEMA_VERSION)
    schema_history = injected_history("3.2.0", "3.0.0", "2.0.0")


class _DriftedFrontmatter(MarkdownFrontmatter):
    """A test-only frontmatter whose constant is not the newest history entry of its major."""

    type: Literal["tst"] = "tst"  # type: ignore[assignment]
    SCHEMA_VERSION: ClassVar[str] = checked_schema_version("3.0.0", "v3")
    SCHEMA_HISTORY_FILE: ClassVar[tuple[str, str] | None] = ("unused", "unused")
    version: str = Field(default=SCHEMA_VERSION)
    schema_history = injected_history("3.2.0", "3.0.0")


class TestCheckedSchemaVersion(unittest.TestCase):
    """REQ-012: the explicit constant and its import-time check against the token."""

    def test_valid_pairs_return_the_version(self) -> None:
        for version, token in (("1.0.0", "v1"), ("1.1.0", "v1"), ("2.0.0", "v2"), ("2.13.0", "v2"), ("10.0.0", "v10")):
            with self.subTest(version=version, token=token):
                self.assertEqual(checked_schema_version(version, token), version)

    def test_malformed_tokens_raise_value_error(self) -> None:
        for token in ("", "1", "v", "v0", "v00", "v01", "v1.0", "V2", "v-1", " v1", "v1 ", "v\u0661"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                checked_schema_version("1.0.0", token)

    def test_malformed_versions_raise_value_error(self) -> None:
        for version in ("1", "1.0", "1.0.1", "1.01.0", "01.0.0", "v1.0.0", " 1.0.0", "1.0.0 ", "1.0.0.0", ""):
            with self.subTest(version=version), self.assertRaises(ValueError):
                checked_schema_version(version, "v1")

    def test_major_mismatch_raises_value_error(self) -> None:
        for version, token in (("2.0.0", "v1"), ("1.1.0", "v2"), ("0.1.0", "v1")):
            with self.subTest(version=version, token=token), self.assertRaises(ValueError):
                checked_schema_version(version, token)

    def test_major_token_mismatch_fails_at_class_definition(self) -> None:
        """ACC-010: a major/token mismatch fails at import (class definition), not on the first read."""
        with self.assertRaises(ValueError):

            class _Mismatch(MarkdownFrontmatter):  # pylint: disable=unused-variable
                SCHEMA_VERSION: ClassVar[str] = checked_schema_version("2.1.0", "v1")


class TestPerTypeSchemaVersion(unittest.TestCase):
    """REQ-012: every doc type's ``SCHEMA_VERSION``, history file and ``version`` default."""

    def test_the_fifteen_doc_types_are_covered(self) -> None:
        self.assertEqual(len(WHOLE_BODY_DOMAINS), 15)

    def test_schema_version_has_the_major_of_the_schema_comment_version(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                token = _models(doc_type).SCHEMA_COMMENT_VERSION
                self.assertEqual(checked_schema_version(cls.SCHEMA_VERSION, token), cls.SCHEMA_VERSION)
                self.assertEqual(cls.SCHEMA_VERSION, _ACCEPTED_VERSIONS[doc_type][0])

    def test_every_type_names_its_packaged_history(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                self.assertEqual(
                    cls.SCHEMA_HISTORY_FILE, (f"biz.dfch.specmgr.{doc_type}", f"{doc_type}_schema_history.md")
                )
                self.assertEqual(cls.accepted_versions(), _ACCEPTED_VERSIONS[doc_type])

    def test_version_default_equals_schema_version(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                self.assertEqual(cls.model_fields["version"].default, cls.SCHEMA_VERSION)
                kwargs = {"id": "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"} if doc_type == "svg" else {}
                self.assertEqual(cls(**kwargs).version, cls.SCHEMA_VERSION)

    def test_only_the_listed_versions_are_accepted(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            cls = _frontmatter_cls(doc_type)
            kwargs = {"id": "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"} if doc_type == "svg" else {}
            self.assertEqual(cls.model_validate({**kwargs, "version": cls.SCHEMA_VERSION}).version, cls.SCHEMA_VERSION)
            for accepted in _ACCEPTED_VERSIONS[doc_type]:
                with self.subTest(doc_type=doc_type, accepted=accepted):
                    self.assertEqual(cls.model_validate({**kwargs, "version": accepted}).version, accepted)
            major, current_minor = (int(part) for part in cls.SCHEMA_VERSION.split(".")[:2])
            newer = f"{major + 1}.0.0"
            older = "1.0.0" if doc_type in _V2_TYPES else "0.1.0"
            minor = f"{major}.{current_minor + 1}.0"
            cases = {
                newer: VERSION_NEWER_SIGNATURE,
                minor: VERSION_NEWER_SIGNATURE,
                older: VERSION_HISTORY_SIGNATURE,
                "1.0.1": VERSION_HISTORY_SIGNATURE,
                "": VERSION_HISTORY_SIGNATURE,
                None: VERSION_HISTORY_SIGNATURE,
                2: VERSION_HISTORY_SIGNATURE,
                " 1.0.0": VERSION_HISTORY_SIGNATURE,
            }
            for value, signature in cases.items():
                with self.subTest(doc_type=doc_type, value=value), self.assertRaises(ValidationError) as caught:
                    cls.model_validate({**kwargs, "version": value})
                (error,) = caught.exception.errors()
                self.assertEqual(error["loc"], ("version",))
                self.assertTrue(error["msg"].startswith(f"Value error, {signature}"), error["msg"])

    def test_schema_publishes_default_enum_and_required(self) -> None:
        """The model side of the JSON schema: ``default``, the history ``enum`` (no ``const``), ``required``."""
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                schema = cls.model_json_schema()
                self.assertEqual(schema["properties"]["version"]["default"], cls.SCHEMA_VERSION)
                self.assertEqual(schema["properties"]["version"]["enum"], list(_ACCEPTED_VERSIONS[doc_type]))
                self.assertNotIn("const", schema["properties"]["version"])
                self.assertEqual(schema["required"], ["id", "version"] if doc_type == "svg" else ["version"])
                if doc_type in _V2_TYPES:
                    self.assertNotIn("1.0.0", schema["properties"]["version"]["enum"])


class TestTwoMinorHistory(unittest.TestCase):
    """ACC-010 (model side) and ACC-011 (REQ-013 order and signatures) with a test-only frontmatter class."""

    def _error(self, data: dict[str, object]) -> str:
        with self.assertRaises(ValidationError) as caught:
            _TwoMinorFrontmatter.model_validate(data, context=_READ)
        (error,) = [error for error in caught.exception.errors() if error["loc"] == ("version",)]
        result = error["msg"].removeprefix("Value error, ")
        return result

    def test_both_minors_parse(self) -> None:
        for version in ("3.2.0", "3.0.0"):
            with self.subTest(version=version):
                self.assertEqual(
                    _TwoMinorFrontmatter.model_validate({"version": version}, context=_READ).version, version
                )

    def test_accepted_versions_and_enum_are_the_history_versions_of_the_current_major(self) -> None:
        self.assertEqual(_TwoMinorFrontmatter.accepted_versions(), ("3.2.0", "3.0.0"))
        schema = _TwoMinorFrontmatter.model_json_schema()
        self.assertEqual(schema["properties"]["version"]["enum"], ["3.2.0", "3.0.0"])
        self.assertEqual(schema["properties"]["version"]["default"], "3.2.0")

    def test_newer_minor_and_newer_major_get_the_newer_signature(self) -> None:
        for value in ("3.3.0", "3.10.0", "4.0.0", "4.1.0", "10.0.0"):
            with self.subTest(value=value):
                self.assertEqual(self._error({"version": value}), version_newer_message("3.2.0", value))

    def test_grammar_older_major_and_unlisted_versions_get_the_history_signature(self) -> None:
        values: tuple[object, ...] = (
            "3.1.0",  # unlisted minor of the current major
            "2.0.0",  # older major (listed in the history, but not of the current major)
            "1.0.0",  # older major, not listed
            "0.9.0",
            "3.2.1",  # patch level
            "3.1.1",
            "4.0.1",  # a newer major that breaks the grammar: step (1) decides
            "3.2",
            "3.02.0",
            "v3.2.0",
            "3.2.0 ",
            3.2,  # a YAML float
            "",
            "   ",
            None,
            3,
        )
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(self._error({"version": value}), version_history_message("3.2.0", "tst", value))

    def test_missing_key_and_missing_frontmatter_get_the_history_signature(self) -> None:
        self.assertEqual(self._error({"status": "draft"}), version_missing_message("3.2.0", "tst"))
        self.assertEqual(self._error({}), version_no_frontmatter_message("3.2.0", "tst"))

    def test_every_message_starts_with_its_signature_and_names_the_uri(self) -> None:
        self.assertTrue(version_newer_message("3.2.0", "4.0.0").startswith(VERSION_NEWER_SIGNATURE))
        for message in (
            version_history_message("3.2.0", "tst", "x"),
            version_missing_message("3.2.0", "tst"),
            version_no_frontmatter_message("3.2.0", "tst"),
        ):
            self.assertTrue(message.startswith(VERSION_HISTORY_SIGNATURE), message)
            self.assertIn("specmgr://schema-history/tst", message)

    def test_a_constant_that_is_not_the_newest_entry_fails_when_the_history_is_loaded(self) -> None:
        with self.assertRaises(RuntimeError) as caught:
            _DriftedFrontmatter.model_validate({"version": "3.0.0"}, context=_READ)
        self.assertIn("not the newest schema history entry", str(caught.exception))
        with self.assertRaises(RuntimeError):
            _DriftedFrontmatter.model_json_schema()


class _MissingHistoryFrontmatter(MarkdownFrontmatter):
    """A test-only frontmatter whose packaged schema history file does not exist (Phase 190, S1)."""

    type: Literal["tst"] = "tst"  # type: ignore[assignment]
    SCHEMA_HISTORY_FILE: ClassVar[tuple[str, str] | None] = ("biz.dfch.specmgr.req", "nope_schema_history.md")


class TestBrokenPackagedHistory(unittest.TestCase):
    """feat-326 Phase 190 (S1): a missing or broken packaged history is a packaging error (``RuntimeError``), never
    reported as an error of the document's ``version`` field."""

    def setUp(self) -> None:
        reset_schema_history_cache()
        self.addCleanup(reset_schema_history_cache)

    def _assert_runtime_error(self, validate_call: Callable[[], object]) -> None:
        with self.assertRaises(RuntimeError) as caught:
            validate_call()
        self.assertNotIsInstance(caught.exception, ValidationError)
        self.assertIn("the packaged schema history cannot be loaded", str(caught.exception))
        self.assertIn("not an error of the document", str(caught.exception))
        self.assertNotIn(VERSION_HISTORY_SIGNATURE, str(caught.exception))

    def test_a_missing_history_file(self) -> None:
        self._assert_runtime_error(
            lambda: _MissingHistoryFrontmatter.model_validate({"type": "tst", "version": "1.0.0"}, context=_READ)
        )
        self._assert_runtime_error(_MissingHistoryFrontmatter.model_json_schema)

    def test_a_broken_packaged_history_of_a_real_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "req_schema_history.md"
            broken.write_text("no H1, no entry\n", encoding="utf-8")
            with mock.patch.object(schema_history_module, "schema_history_path", return_value=broken):
                cls = _frontmatter_cls("req")
                self._assert_runtime_error(lambda: cls.model_validate({"version": cls.SCHEMA_VERSION}, context=_READ))
                example = read_packaged_text("req", "example")
                # the generic `validate` reports document errors as `valid: false`; this one is not one of them
                self._assert_runtime_error(lambda: validate(type="req", content=example, full=True))
        # a failed load is never cached: with the packaged file back, the same text is valid
        self.assertTrue(validate(type="req", content=read_packaged_text("req", "example"), full=True).valid)


class TestFrozenTexts(unittest.TestCase):
    """The texts frozen by DEC e8e4dfc1 and the REQ-013 budget of 150 characters (signature, fix, short value)."""

    def test_frozen_texts(self) -> None:
        self.assertEqual(
            version_newer_message("1.0.0", "1.1.0"),
            "written with a newer schema version: upgrade SpecMgr, edit nothing; if raised by hand, ask the user, "
            "then set this line to '1.0.0'. Found '1.1.0'",
        )
        self.assertEqual(
            version_history_message("1.0.0", "sysrs", "1.0.1"),
            "not a version in the schema history: expected '1.0.0', specmgr://schema-history/sysrs; set only this "
            "line, validate, convert if invalid. Found '1.0.1'",
        )
        self.assertEqual(
            version_missing_message("1.0.0", "sysrs"),
            "not a version in the schema history: expected '1.0.0', specmgr://schema-history/sysrs; add only this "
            "line, validate, convert if invalid. Found no version key",
        )
        self.assertEqual(
            version_no_frontmatter_message("1.0.0", "sysrs"),
            "not a version in the schema history: expected '1.0.0', specmgr://schema-history/sysrs; add a top '---' "
            "block with version, validate, convert if invalid. Found no frontmatter",
        )

    def test_budget_of_a_short_value(self) -> None:
        self.assertEqual(len(version_newer_message("1.0.0", "1.1.0")), 145)
        self.assertEqual(len(version_history_message("1.0.0", "sysrs", "1.0.1")), 150)
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                self.assertLessEqual(len(version_history_message("2.0.0", doc_type, "1.0.1")), 150)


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
