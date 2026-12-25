# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The schema version bumps of feat-326 Phase 170 (REQ-009, REQ-016; DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2).

- ACC-014: the nine bumped types (``req``, ``gol``, ``dec``, ``sop``, ``rsk``, ``prb``, ``vcr``, ``set`` ``1.0.0`` ->
  ``1.1.0``, ``uc`` ``2.0.0`` -> ``2.1.0``) report the new version as ``SCHEMA_VERSION``, in both committed JSON-schema
  copies (``default`` the new version, ``enum`` the new and the older version), in the frontmatter of their packaged
  template and example (which parse at it), and write it (``create_<d>`` on a temporary docs root; the generic write
  tools are covered by ``tests/general/tools/test_schema_version_write.py``). A document at the older version still
  parses.
- ACC-007 (the part a test can keep): the six types without a schema change (``sysrs``, ``qa``, ``tsk``, ``txt``,
  ``svg``, ``feat``) keep their ``SCHEMA_VERSION`` and a one-entry history, both committed JSON-schema copies publish
  that one version as ``enum``, and none of their schemas holds a ``Related Artifacts`` or ``Other Artifacts``
  definition (REQ-009). The comparison of their schemas with the branch base (only the ``version`` property and the
  frontmatter description differ) was done once against ``git merge-base HEAD origin/dev`` and is recorded in the
  feature plan; a test cannot repeat it, since the base is not part of the checkout CI tests.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.resources.schema_history import frontmatter_class
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS, whole_body_domain
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text

from .general.tools.test_schema_version_read_check import _body, _reset_caches, _tool

_REPO_ROOT = Path(__file__).resolve().parents[1]

#: ``type -> (new version, older version)`` of the nine types bumped in Phase 170 (REQ-016).
_BUMPED: dict[str, tuple[str, str]] = {
    "req": ("1.1.0", "1.0.0"),
    "uc": ("2.1.0", "2.0.0"),
    "prb": ("1.1.0", "1.0.0"),
    "gol": ("1.1.0", "1.0.0"),
    "rsk": ("1.1.0", "1.0.0"),
    "dec": ("1.1.0", "1.0.0"),
    "sop": ("1.1.0", "1.0.0"),
    "vcr": ("1.1.0", "1.0.0"),
    "set": ("1.1.0", "1.0.0"),
}

#: ``type -> version`` of the six types without a schema change (REQ-009).
_UNCHANGED: dict[str, str] = {
    "tsk": "1.0.0",
    "qa": "2.0.0",
    "feat": "1.0.0",
    "sysrs": "1.0.0",
    "txt": "1.0.0",
    "svg": "1.0.0",
}


def _schema_copies(doc_type: str) -> list[Path]:
    """The two committed JSON-schema copies of ``doc_type``: ``docs/`` and the packaged one."""
    result = [
        _REPO_ROOT / "docs" / f"{doc_type}_schema.json",
        _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr" / doc_type / "data" / f"{doc_type}_schema.json",
    ]
    return result


def _version_property(path: Path, doc_type: str) -> dict[str, object]:
    """The ``version`` property of the frontmatter definition of the committed schema at ``path``."""
    schema = json.loads(path.read_text(encoding="utf-8"))
    result = schema["$defs"][frontmatter_class(doc_type).__name__]["properties"]["version"]
    return result


class TestBumpedTypes(unittest.TestCase):
    """ACC-014 for the nine bumped types."""

    def test_schema_version_and_history(self) -> None:
        for doc_type, (new, older) in _BUMPED.items():
            with self.subTest(doc_type=doc_type):
                cls = frontmatter_class(doc_type)
                self.assertEqual(cls.SCHEMA_VERSION, new)
                self.assertEqual(cls.accepted_versions(), (new, older))

    def test_both_committed_schema_copies_publish_the_new_version(self) -> None:
        for doc_type, (new, older) in _BUMPED.items():
            for path in _schema_copies(doc_type):
                with self.subTest(doc_type=doc_type, path=path.name, parent=path.parent.name):
                    prop = _version_property(path, doc_type)
                    self.assertEqual(prop["default"], new)
                    self.assertEqual(prop["enum"], [new, older])
                    self.assertNotIn("const", prop)

    def test_packaged_template_and_example_carry_and_parse_at_the_new_version(self) -> None:
        for doc_type, (new, _older) in _BUMPED.items():
            registered = whole_body_domain(doc_type)
            for kind in ("template", "example"):
                with self.subTest(doc_type=doc_type, kind=kind):
                    text = read_packaged_text(doc_type, kind)
                    self.assertIn(f"\nversion: {new}\n", text)
                    self.assertEqual(registered.parse_text(text).frontmatter.version, new)

    def test_a_document_at_the_older_version_still_parses(self) -> None:
        for doc_type, (new, older) in _BUMPED.items():
            with self.subTest(doc_type=doc_type):
                text = read_packaged_text(doc_type, "example").replace(
                    f"\nversion: {new}\n", f"\nversion: {older}\n", 1
                )
                self.assertIn(f"\nversion: {older}\n", text)
                self.assertEqual(whole_body_domain(doc_type).parse_text(text).frontmatter.version, older)

    def test_create_writes_the_new_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: tmp}):
            _reset_caches()
            self.addCleanup(_reset_caches)
            for doc_type, (new, _older) in _BUMPED.items():
                with self.subTest(doc_type=doc_type):
                    created = _tool(doc_type, "create")(_body(doc_type))
                    self.assertNotIsInstance(created, ValidateResult, created)
                    self.assertEqual(created.version, new)
                    (stored,) = [p for p in (Path(tmp) / doc_type / "en").rglob("*.md") if created.id in p.name]
                    self.assertIn(f"\nversion: {new}\n", stored.read_text(encoding="utf-8"))


class TestUnchangedTypes(unittest.TestCase):
    """ACC-007 (REQ-009): the six types without a schema change keep their version and get no section."""

    def test_schema_version_and_history_unchanged(self) -> None:
        for doc_type, version in _UNCHANGED.items():
            with self.subTest(doc_type=doc_type):
                cls = frontmatter_class(doc_type)
                self.assertEqual(cls.SCHEMA_VERSION, version)
                self.assertEqual(cls.accepted_versions(), (version,))
                self.assertEqual(cls.schema_history().versions, (version,))

    def test_both_committed_schema_copies_publish_one_version_and_no_reference_section(self) -> None:
        for doc_type, version in _UNCHANGED.items():
            for path in _schema_copies(doc_type):
                with self.subTest(doc_type=doc_type, path=path.name, parent=path.parent.name):
                    prop = _version_property(path, doc_type)
                    self.assertEqual(prop["default"], version)
                    self.assertEqual(prop["enum"], [version])
                    self.assertNotIn("const", prop)
                    definitions = json.loads(path.read_text(encoding="utf-8"))["$defs"]
                    self.assertFalse(
                        [name for name in definitions if name in ("RelatedArtifacts", "OtherArtifacts")], doc_type
                    )

    def test_the_two_tables_cover_the_registry(self) -> None:
        self.assertEqual(sorted({**_BUMPED, **_UNCHANGED}), sorted(WHOLE_BODY_DOMAINS))


if __name__ == "__main__":
    unittest.main()
