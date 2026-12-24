# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Completeness of the schema histories (feat-326-related-artifacts Phase 110, Task 110.120, REQ-012/REQ-015, ACC-013).

Every type of the shared domain registry (``general/tools/_domains.WHOLE_BODY_DOMAINS``, never hand-listed here)
has a frontmatter class that names a packaged schema history; the history has an entry for the type's current
``SCHEMA_VERSION``, that version is the newest entry of its major, every conversion starts with the
set-version-and-validate step, and every packaged ``*_schema_history.md`` belongs to a type. The check itself
(:func:`completeness_problems`) is shown to fail for a type whose current version has no entry and for a type whose
explicit constant is not the newest entry of its major, each with a monkeypatched version or history.

The format of a history (H1, entry order, sub-headings) is pinned by ``tests/models/md/test_schema_history.py``
(Task 100.105); this file pins completeness against the registry and the version constants.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.resources.schema_history import frontmatter_class, schema_history
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.models.md import MarkdownFrontmatter
from biz.dfch.specmgr.models.md.schema_history import (
    CONVERSION_FIRST_STEP,
    parse_schema_version,
    schema_history_path,
)
from tests.models.md._schema_history_fixtures import injected_history

_SRC = Path(__file__).resolve().parents[1] / "src" / "biz" / "dfch" / "specmgr"


def completeness_problems(cls: type[MarkdownFrontmatter]) -> list[str]:
    """Return every completeness problem of the schema history of ``cls`` (empty when complete)."""
    result: list[str] = []
    if cls.SCHEMA_HISTORY_FILE is None:
        result.append(f"{cls.__name__} names no schema history")
        return result
    if not schema_history_path(*cls.SCHEMA_HISTORY_FILE).is_file():
        result.append(f"{cls.__name__}: no packaged file {cls.SCHEMA_HISTORY_FILE}")
        return result
    history = cls.schema_history()
    assert history is not None
    if cls.SCHEMA_VERSION not in history.versions:
        result.append(f"{cls.__name__}: the current version {cls.SCHEMA_VERSION!r} has no entry")
    major, _minor = parse_schema_version(cls.SCHEMA_VERSION)
    of_major = history.versions_of_major(major)
    if not of_major or of_major[0] != cls.SCHEMA_VERSION:
        result.append(
            f"{cls.__name__}: the constant {cls.SCHEMA_VERSION!r} is not the newest entry of its major {list(of_major)}"
        )
    for entry in history.entries:
        if not entry.sections["Conversion"].startswith(CONVERSION_FIRST_STEP):
            result.append(f"{cls.__name__}: the conversion of {entry.version!r} does not start with the first step")
    try:
        cls.accepted_versions()
    except RuntimeError as error:
        result.append(f"{cls.__name__}: accepted_versions: {error}")
    return result


class TestEveryRegistryTypeIsComplete(unittest.TestCase):
    def test_every_registry_type_has_a_complete_history(self) -> None:
        self.assertEqual(len(WHOLE_BODY_DOMAINS), 15)
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                self.assertEqual(completeness_problems(frontmatter_class(doc_type)), [])

    def test_every_packaged_history_file_belongs_to_a_registry_type(self) -> None:
        packaged = {
            (f"biz.dfch.specmgr.{path.parent.parent.name}", path.name)
            for path in _SRC.glob("*/data/*_schema_history.md")
        }
        named = {frontmatter_class(doc_type).SCHEMA_HISTORY_FILE for doc_type in WHOLE_BODY_DOMAINS}

        self.assertEqual(packaged, named)

    def test_the_uri_each_version_error_names_serves_that_types_history(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = frontmatter_class(doc_type)
                with self.assertRaises(ValueError) as caught:
                    cls._validate_version("0.1.0")
                uris = re.findall(r"specmgr://schema-history/([a-z]+)", str(caught.exception))
                self.assertEqual(uris, [doc_type])
                self.assertTrue(schema_history(uris[0]).startswith("# "))


class TestTheCheckFails(unittest.TestCase):
    """The completeness check fails for each broken case (ACC-013), on every registry type."""

    def test_a_current_version_without_an_entry_fails(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = frontmatter_class(doc_type)
                major, minor = parse_schema_version(cls.SCHEMA_VERSION)
                with mock.patch.object(cls, "SCHEMA_VERSION", f"{major}.{minor + 1}.0"):
                    problems = completeness_problems(cls)

                self.assertTrue(any("has no entry" in problem for problem in problems), problems)
                self.assertTrue(any("accepted_versions" in problem for problem in problems), problems)

    def test_a_constant_that_is_not_the_newest_entry_of_its_major_fails(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = frontmatter_class(doc_type)
                major, minor = parse_schema_version(cls.SCHEMA_VERSION)
                newer = f"{major}.{minor + 1}.0"
                with mock.patch.object(cls, "schema_history", injected_history(newer, cls.SCHEMA_VERSION)):
                    problems = completeness_problems(cls)

                self.assertFalse(any("has no entry" in problem for problem in problems), problems)
                self.assertTrue(
                    any("is not the newest entry of its major" in problem for problem in problems), problems
                )
                self.assertTrue(any("accepted_versions" in problem for problem in problems), problems)

    def test_a_newer_major_entry_does_not_hide_the_constant(self) -> None:
        cls = frontmatter_class("req")
        with mock.patch.object(cls, "schema_history", injected_history("2.0.0", cls.SCHEMA_VERSION)):
            self.assertEqual(completeness_problems(cls), [])

    def test_a_history_without_any_entry_of_the_current_major_fails(self) -> None:
        cls = frontmatter_class("uc")
        with mock.patch.object(cls, "schema_history", injected_history("1.0.0")):
            problems = completeness_problems(cls)

        self.assertTrue(any("has no entry" in problem for problem in problems), problems)
        self.assertTrue(any("is not the newest entry of its major []" in problem for problem in problems), problems)


if __name__ == "__main__":
    unittest.main()
