# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The ``version`` a SpecMgr write tool puts on disk (feat-307, DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919).

- ACC-004: a document written by any SpecMgr write tool (``create_<type>``, ``update``, ``edit``, ``set_status``,
  ``set_classification``, ``adopt_svg``, ``set_feat_id``), on the EN path and on a variant path (``de``; ``feat`` is
  always English), has ``version`` equal to the ``SCHEMA_VERSION`` of its type; the frontmatter returned by
  ``create_<type>`` equals the one on disk (the type's current version). These tests check the bytes on disk; they do not
  depend on how the write path gets the value.
- The write override of Task 110.100 (defence in depth): ``write_<type>_file`` and svg's ``frontmatter_text`` write
  the type's ``SCHEMA_VERSION`` even for an object that holds another value (built without validation).
- ACC-005: ``mdformat`` on a document with a wrong ``version`` leaves the value unchanged.
- feat-326 ACC-010 (DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2): with each type's history patched to two minors of
  its major (the current ``M.1.0`` and the older ``M.0.0``), a stored document at the older version parses, every
  write tool (``update``, ``edit``, ``set_status`` with a status change, ``set_classification``; EN and a ``de``
  variant) writes the current version, and ``set_status`` with an unchanged status writes nothing, so the older
  version stays. Since Phase 170 the nine bumped types (``req``, ``gol``, ``dec``, ``sop``, ``rsk``, ``prb``,
  ``vcr``, ``set`` ``1.0.0`` -> ``1.1.0``, ``uc`` ``2.0.0`` -> ``2.1.0``) run these checks on their real classes and
  packaged histories, nothing patched (the real-document half of ACC-010); the other six are still patched.
- feat-326 Phase 200 (G1): the frontmatter each of those four write tools (and ``set_feat_id``) returns carries the
  version it wrote, not the stored older one; ``set_status`` with an unchanged status returns the stored version.
- feat-326 Phase 210: the same for ``adopt_svg`` imported again (G1) and for ``update`` in range mode (G2).
"""

from __future__ import annotations

import importlib
import re
import shutil
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest import mock

from biz.dfch.specmgr.feat.tools.set_feat_id import set_feat_id
from biz.dfch.specmgr.general.models import ParseFailureResult, ValidateResult
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools._status_fsm import _STATUS_TRANSITIONS_BY_TYPE
from biz.dfch.specmgr.general.tools.edit import edit
from biz.dfch.specmgr.general.tools.mdformat import mdformat
from biz.dfch.specmgr.general.tools.set_classification import set_classification
from biz.dfch.specmgr.general.tools.set_status import set_status
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter
from biz.dfch.specmgr.svg.tools._write import frontmatter_text
from biz.dfch.specmgr.svg.tools.adopt_svg import adopt_svg

from ...models.md._schema_history_fixtures import injected_history
from ...svg.models.v1._fixtures import PLAIN_BODY
from .test_schema_version_read_check import (
    _V2_TYPES,
    _VARIANT,
    _body,
    _create,
    _expected,
    _reset_caches,
    _TempRootsTestCase,
    _tool,
    _variant_body,
)

#: The ``version:`` line of a frontmatter (markdown) or of the specmgr block (svg); the value without quotes.
_VERSION_LINE = re.compile(r"^version: ?['\"]?(?P<value>[^'\"\n]*)['\"]?$", re.M)

#: The H1 line of a markdown body; the root ``title`` element of an svg body.
_H1 = re.compile(r"^# .+$", re.M)
_SVG_TITLE = re.compile(r"<title>[^<]+</title>")


def _version_on_disk(path: Path) -> str:
    """The value of the one ``version:`` line of the stored file at ``path``."""
    matches = _VERSION_LINE.findall(path.read_text(encoding="utf-8"))
    assert len(matches) == 1, matches
    (result,) = matches
    return result


def _edit_pair(doc_type: str, body: str) -> tuple[str, str]:
    """An ``(old_str, new_str)`` pair for ``edit`` that keeps ``body`` valid (the H1 or root title, extended)."""
    pattern = _SVG_TITLE if doc_type == "svg" else _H1
    old = pattern.search(body)
    assert old is not None, doc_type
    new = old.group(0).replace("</title>", " edited</title>") if doc_type == "svg" else f"{old.group(0)} edited"
    result = (old.group(0), new)
    return result


def _language_kwargs(doc_type: str, language: str) -> dict[str, Any]:
    result: dict[str, Any] = {} if doc_type == "feat" else {"language": language}
    return result


class TestEveryWriteToolWritesTheSchemaVersion(_TempRootsTestCase):
    """ACC-004 over the 15 doc types (one generated test method per type)."""

    def _assert_on_disk(self, doc_type: str, path: Path, step: str) -> None:
        with self.subTest(step=step):
            self.assertEqual(_version_on_disk(path), _expected(doc_type))

    def _create_and_compare(self, doc_type: str, language: str, doc_id: str | None) -> tuple[str, Path]:
        """Create the document; check its returned frontmatter against the stored one; return id and path."""
        create = _tool(doc_type, "create")
        if language == "en":
            created = create(_body(doc_type))
        else:
            created = create(_variant_body(doc_type), id=doc_id, language=language)
        self.assertNotIsInstance(created, ValidateResult, created)
        self.assertEqual(created.version, _expected(doc_type))
        path = self.stored_path(doc_type, created.id, language)
        self._assert_on_disk(doc_type, path, f"create_{doc_type}")
        parsed = _tool(doc_type, "parse")(str(path))
        self.assertNotIsInstance(parsed, ValidateResult, parsed)
        self.assertEqual(parsed.frontmatter, created)
        result = (created.id, path)
        return result

    def _mutate(self, doc_type: str, language: str, doc_id: str, path: Path) -> None:
        """Run the four generic write tools on the stored document and check the version after each."""
        lang = _language_kwargs(doc_type, language)
        body = _body(doc_type) if language == "en" else _variant_body(doc_type)
        old_str, new_str = _edit_pair(doc_type, body)
        status = sorted(_STATUS_TRANSITIONS_BY_TYPE[doc_type][_create(doc_type)])[0]
        steps = {
            "update": lambda: update(id=doc_id, type=doc_type, content=body, **lang),
            "edit": lambda: edit(id=doc_id, type=doc_type, old_str=old_str, new_str=new_str, **lang),
            "set_status": lambda: set_status(id=doc_id, type=doc_type, status=status, **lang),
            "set_classification": lambda: set_classification(
                id=doc_id, type=doc_type, classification="internal", **lang
            ),
        }
        for name, step in steps.items():
            outcome = step()
            self.assertNotIsInstance(outcome, (ValidateResult, ParseFailureResult), (name, outcome))
            self._assert_on_disk(doc_type, path, name)

    def _run(self, doc_type: str) -> None:
        doc_id, path = self._create_and_compare(doc_type, "en", None)
        self._mutate(doc_type, "en", doc_id, path)
        if doc_type == "feat":
            return
        _variant_id, variant_path = self._create_and_compare(doc_type, _VARIANT, doc_id)
        self._mutate(doc_type, _VARIANT, doc_id, variant_path)


for _doc_type in WHOLE_BODY_DOMAINS:
    setattr(
        TestEveryWriteToolWritesTheSchemaVersion,
        f"test_{_doc_type}",
        lambda self, doc_type=_doc_type: self._run(doc_type),
    )


class TestBespokeWriteTools(_TempRootsTestCase):
    """ACC-004 for ``adopt_svg`` (new, again, variant) and ``set_feat_id``."""

    def test_adopt_svg_writes_the_schema_version(self) -> None:
        source = self.docs_root.parent / "source.svg"
        source.write_text(PLAIN_BODY, encoding="utf-8")
        adopted = adopt_svg(str(source))
        self.assertNotIsInstance(adopted, ValidateResult, adopted)
        stored = Path(adopted.path)
        self.assertEqual(_version_on_disk(stored), "1.0.0")
        self.assertEqual(adopted.frontmatter.version, "1.0.0")

        again = adopt_svg(str(source), id=adopted.frontmatter.id)
        self.assertNotIsInstance(again, ValidateResult, again)
        self.assertEqual(_version_on_disk(stored), "1.0.0")

        variant_source = self.docs_root.parent / "variant.svg"
        variant_source.write_text(_variant_body("svg"), encoding="utf-8")
        variant = adopt_svg(str(variant_source), id=adopted.frontmatter.id, language=_VARIANT)
        self.assertNotIsInstance(variant, ValidateResult, variant)
        self.assertEqual(_version_on_disk(Path(variant.path)), "1.0.0")
        self.assertIn(f"{Path('svg', _VARIANT)}", variant.path)

    def test_set_feat_id_writes_the_schema_version(self) -> None:
        created = _tool("feat", "create")(_body("feat"))
        self.assertNotIsInstance(created, ValidateResult, created)
        renamed = set_feat_id(id=created.id, new_id="feat-999-renamed")
        self.assertEqual(renamed.version, "1.0.0")
        self.assertEqual(_version_on_disk(self.stored_path("feat", "feat-999-renamed")), "1.0.0")


class TestWriteOverride(_TempRootsTestCase):
    """Task 110.100: the write path writes ``SCHEMA_VERSION`` even for an object that holds another value."""

    def test_markdown_writers_override_the_version(self) -> None:
        for doc_type in (t for t in WHOLE_BODY_DOMAINS if t != "svg"):
            with self.subTest(doc_type=doc_type):
                created = _tool(doc_type, "create")(_body(doc_type))
                path = self.stored_path(doc_type, created.id)
                body = _body(doc_type)
                write = getattr(
                    importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools._write"), f"write_{doc_type}_file"
                )
                # model_construct skips validation: the object holds a value a validated object never holds.
                stale = type(created).model_construct(**(created.model_dump() | {"version": "9.9.9"}))
                write(path, stale, body)
                self.assertEqual(_version_on_disk(path), _expected(doc_type))
                self._clear()

    def test_svg_frontmatter_text_overrides_the_version(self) -> None:
        created = _tool("svg", "create")(PLAIN_BODY)
        self.assertIsInstance(created, SvgFrontmatter)
        stale = SvgFrontmatter.model_construct(**(created.model_dump() | {"version": "9.9.9"}))
        self.assertEqual(_VERSION_LINE.findall(frontmatter_text(stale)), ["1.0.0"])

    def _clear(self) -> None:
        for root in (self.docs_root, self.feat_root):
            for child in list(root.iterdir()):
                shutil.rmtree(child)
        _reset_caches()


class TestMdformatKeepsTheVersion(_TempRootsTestCase):
    """ACC-005: ``mdformat`` formats only; a wrong ``version`` stays as it is."""

    def test_wrong_version_is_kept(self) -> None:
        path = self.docs_root / "doc.md"
        path.write_text("---\nid: x\nversion: 1.0.1\n---\n\n# Title\n\nSome   text\n* item\n", encoding="utf-8")
        mdformat(str(path))
        text = path.read_text(encoding="utf-8")
        self.assertEqual(_VERSION_LINE.findall(text), ["1.0.1"])
        self.assertIn("- item", text)  # it did format the body


#: The doc types bumped by feat-326 Phase 170 (REQ-016): their packaged history lists the current ``M.1.0`` and the
#: older ``M.0.0``, so ACC-010's write checks run on the real classes, without patching.
_BUMPED_TYPES = frozenset({"req", "gol", "dec", "sop", "rsk", "prb", "vcr", "set", "uc"})


def _frontmatter_cls(doc_type: str) -> type:
    """The ``<Type>Frontmatter`` class of ``doc_type``."""
    package = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.models.{'v2' if doc_type in _V2_TYPES else 'v1'}")
    result = getattr(package, f"{doc_type.capitalize()}Frontmatter")
    return result


class TestOlderAcceptedVersionMovesToTheCurrentVersion(_TempRootsTestCase):
    """feat-326 ACC-010: an older accepted minor parses and every write moves it to the current version."""

    def _set_version_on_disk(self, path: Path, value: str) -> None:
        text = path.read_text(encoding="utf-8")
        new_text, count = _VERSION_LINE.subn(f"version: {value}", text, count=1)
        self.assertEqual(count, 1)
        path.write_text(new_text, encoding="utf-8")
        _reset_caches()

    def _run(self, doc_type: str) -> None:
        major = 2 if doc_type in _V2_TYPES else 1
        older, current = f"{major}.0.0", f"{major}.1.0"
        create = _tool(doc_type, "create")
        created = create(_body(doc_type))
        self.assertNotIsInstance(created, ValidateResult, created)
        targets = [("en", self.stored_path(doc_type, created.id))]
        if doc_type != "feat":
            variant = create(_variant_body(doc_type), id=created.id, language=_VARIANT)
            self.assertNotIsInstance(variant, ValidateResult, variant)
            targets.append((_VARIANT, self.stored_path(doc_type, created.id, _VARIANT)))
        cls = _frontmatter_cls(doc_type)
        with ExitStack() as stack:
            if doc_type in _BUMPED_TYPES:
                # Phase 170: the real class and its packaged history, nothing patched.
                self.assertEqual(cls.SCHEMA_VERSION, current)
            else:
                stack.enter_context(mock.patch.object(cls, "SCHEMA_VERSION", current))
                stack.enter_context(mock.patch.object(cls, "schema_history", injected_history(current, older)))
            self.assertEqual(cls.accepted_versions(), (current, older))
            for language, path in targets:
                self._check(doc_type, created.id, language, path, older, current)

    def _check(self, doc_type: str, doc_id: str, language: str, path: Path, older: str, current: str) -> None:
        lang = _language_kwargs(doc_type, language)
        self._set_version_on_disk(path, older)
        with self.subTest(language=language, step="read"):
            got = _tool(doc_type, "get")(doc_id, **lang)
            self.assertNotIsInstance(got, ParseFailureResult, got)
            self.assertEqual(got.frontmatter.version, older)
        with self.subTest(language=language, step="set_status unchanged"):
            unchanged = set_status(id=doc_id, type=doc_type, status=_create(doc_type), **lang)
            self.assertNotIsInstance(unchanged, (ValidateResult, ParseFailureResult), unchanged)
            self.assertEqual(_version_on_disk(path), older)
            # nothing written: the stored frontmatter, with the stored version, comes back
            self.assertEqual(unchanged.version, older)
        body = _body(doc_type) if language == "en" else _variant_body(doc_type)
        old_str, new_str = _edit_pair(doc_type, body)
        status = sorted(_STATUS_TRANSITIONS_BY_TYPE[doc_type][_create(doc_type)])[0]
        steps = {
            "update": lambda: update(id=doc_id, type=doc_type, content=body, **lang),
            "edit": lambda: edit(id=doc_id, type=doc_type, old_str=old_str, new_str=new_str, **lang),
            "set_status": lambda: set_status(id=doc_id, type=doc_type, status=status, **lang),
            "set_classification": lambda: set_classification(
                id=doc_id, type=doc_type, classification="internal", **lang
            ),
            # Phase 210, G2: a one-line range replace, so the range-mode write path runs on an older version too
            "update range": lambda: self._update_one_line(doc_type, doc_id, lang),
        }
        for name, step in steps.items():
            with self.subTest(language=language, step=name):
                self._set_version_on_disk(path, older)
                outcome = step()
                self.assertNotIsInstance(outcome, (ValidateResult, ParseFailureResult), (name, outcome))
                self.assertEqual(_version_on_disk(path), current)
                # Phase 200, G1: the returned frontmatter carries the version the write put on disk
                returned = outcome.frontmatter if name.startswith("update") else outcome
                self.assertEqual(returned.version, _version_on_disk(path))

    def _update_one_line(self, doc_type: str, doc_id: str, lang: dict[str, Any]) -> Any:
        """``update`` in range mode: the stored body line with the H1 (or root title) replaced by an extended one."""
        raw = _tool(doc_type, "get")(doc_id, raw=True, **lang)
        self.assertIsInstance(raw, str, raw)
        lines = raw.split("\n")
        pattern = _SVG_TITLE if doc_type == "svg" else _H1
        index = next(i for i, line in enumerate(lines) if pattern.search(line))
        match = pattern.search(lines[index])
        assert match is not None
        old_str, new_str = _edit_pair(doc_type, match.group(0))
        result = update(
            id=doc_id,
            type=doc_type,
            content=lines[index].replace(old_str, new_str),
            offset=index + 1,
            limit=1,
            **lang,
        )
        # range mode returns the before/after snippet (whole-body mode returns None)
        self.assertIsNotNone(getattr(result, "snippet", None), result)
        return result

    def test_adopt_svg_returns_the_written_version(self) -> None:
        """Phase 210, G1: ``adopt_svg`` again on a stored older accepted version returns the version it wrote."""
        source = self.docs_root.parent / "source.svg"
        source.write_text(PLAIN_BODY, encoding="utf-8")
        adopted = adopt_svg(str(source))
        self.assertNotIsInstance(adopted, ValidateResult, adopted)
        stored = Path(adopted.path)
        with (
            mock.patch.object(SvgFrontmatter, "SCHEMA_VERSION", "1.1.0"),
            mock.patch.object(SvgFrontmatter, "schema_history", injected_history("1.1.0", "1.0.0")),
        ):
            self._set_version_on_disk(stored, "1.0.0")
            again = adopt_svg(str(source), id=adopted.frontmatter.id)
            self.assertNotIsInstance(again, ValidateResult, again)
            self.assertEqual(Path(again.path), stored)
            self.assertEqual(_version_on_disk(stored), "1.1.0")
            self.assertEqual(again.frontmatter.version, _version_on_disk(stored))

    def test_set_feat_id_returns_the_written_version(self) -> None:
        """Phase 200, G1: ``set_feat_id`` on a stored older accepted version returns the version it wrote."""
        created = _tool("feat", "create")(_body("feat"))
        self.assertNotIsInstance(created, ValidateResult, created)
        cls = _frontmatter_cls("feat")
        with (
            mock.patch.object(cls, "SCHEMA_VERSION", "1.1.0"),
            mock.patch.object(cls, "schema_history", injected_history("1.1.0", "1.0.0")),
        ):
            self._set_version_on_disk(self.stored_path("feat", created.id), "1.0.0")
            renamed = set_feat_id(id=created.id, new_id="feat-999-renamed")
            self.assertEqual(_version_on_disk(self.stored_path("feat", "feat-999-renamed")), "1.1.0")
            self.assertEqual(renamed.version, "1.1.0")


for _doc_type in WHOLE_BODY_DOMAINS:
    setattr(
        TestOlderAcceptedVersionMovesToTheCurrentVersion,
        f"test_{_doc_type}",
        lambda self, doc_type=_doc_type: self._run(doc_type),
    )
