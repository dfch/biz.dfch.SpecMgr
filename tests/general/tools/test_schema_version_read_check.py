# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The ``version`` read check on every channel (feat-307, DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919, amended by
DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, feat-326).

- feat-326 ACC-011: the two frozen signatures (REQ-013) on every channel: a newer minor and a newer major give the
  newer signature; a revision-style value (``1.0.1``), an older major, a malformed value (``1.1``), a blank, the
  YAML integer ``2`` and a missing key give the history signature. Signature and fix appear verbatim on
  ``get_<type>``/``list_<type>`` and, in the worst case (``sysrs``, a three-digit line number), within 300
  characters on ``validate(full=True)``/``parse_sysrs``. ``create_<type>`` builds the frontmatter itself and never
  reads a stored ``version``, so no version error reaches its capped channel.
- ACC-002 (feat-307): for each of the 15 doc types, on the EN path and on a language variant path (``de``; ``feat``
  is always English), a stored document whose frontmatter ``version`` is one of the cases above gives ``valid=False`` from ``validate(full=True)`` (EN), a ``ValidateResult`` from
  ``parse_<type>``, a ``ParseFailureResult`` from ``get_<type>`` and from ``update``/``edit``/``set_status``/
  ``set_classification`` (nothing written), exit 1 from ``specmgr lint``, a failed row counted in ``error_count``
  from ``list_<type>`` (byte-identical to the ``get_<type>`` error; for ``feat`` the tier-1 row of the dirty stage),
  ``parseable=False`` from ``list_languages`` and an ``unparseable`` finding from ``check_translation_drift``. The
  frontmatter returned by a write tool that passes no ``version`` keyword carries the type's ``SCHEMA_VERSION``.
  Each domain's ``_stringify_metadata`` turns the YAML integer ``2`` into the string ``'2'`` before validation, so
  on read it is a wrong string value; the validator's own non-string branch is pinned by the model tests
  (``tests/models/md/test_frontmatter.py``), not end to end here.
- ACC-003 (feat-307): the error message parts, the 300-character cap of ``validate(full=True)``/``parse_sysrs`` (the worst of
  the 15 types) for a 5-, 10- and 200-character found value and one with a line break, the uncapped message of
  ``get_sysrs``/``update``/``set_classification``, the complete missing-key message on every channel, and the path in
  every result that knows it (``ParseFailureResult.path``; ``ValidateResult`` has no path field, so the
  ``validate``/``parse_sysrs`` results carry none).
- feat-307 Phase 130: a missing ``version`` key is an error of the field ``version`` that does not mask the other
  frontmatter errors (G2); a document with no frontmatter block gets the message that tells the reader to add the
  whole block (G1).
"""

from __future__ import annotations

import importlib
import re
import shutil
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.feat.tools._paths import FEAT_DIR_ENV_VAR
from biz.dfch.specmgr.general.models import ParseFailureResult, ValidateResult
from biz.dfch.specmgr.general.resources.schema_history import frontmatter_class
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools._status_fsm import _STATUS_TRANSITIONS_BY_TYPE
from biz.dfch.specmgr.general.tools.check_translation_drift import check_translation_drift
from biz.dfch.specmgr.general.tools.edit import edit
from biz.dfch.specmgr.general.tools.list_languages import list_languages
from biz.dfch.specmgr.general.tools.set_classification import set_classification
from biz.dfch.specmgr.general.tools.set_status import set_status
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.models.md._util import (
    VERSION_HISTORY_SIGNATURE,
    VERSION_NEWER_SIGNATURE,
    version_history_message,
    version_missing_message,
    version_newer_message,
    version_no_frontmatter_message,
)
from biz.dfch.specmgr.req.tools.create_req import create_req
from biz.dfch.specmgr.req.tools.get_req import get_req
from biz.dfch.specmgr.sysrs.models.v1.frontmatter import SysrsFrontmatter
from biz.dfch.specmgr.sysrs.tools.create_sysrs import create_sysrs
from biz.dfch.specmgr.sysrs.tools.get_sysrs import get_sysrs
from biz.dfch.specmgr.sysrs.tools.parse_sysrs import parse_sysrs

from ...svg.models.v1._fixtures import PLAIN_BODY
from .test_i18n_all_domains import translate

#: The doc types whose model package is ``v2``; every other doc type is ``v1``.
_V2_TYPES = frozenset({"uc", "qa"})

#: The variant language of the matrix.
_VARIANT = "de"

#: The expected ``version`` of the ``sysrs`` documents of the ACC-003 and missing-frontmatter tests.
_SYSRS_EXPECTED = SysrsFrontmatter.SCHEMA_VERSION

#: The margin the missing-frontmatter text keeps to the 300-character cap of ``parse_sysrs`` (Phase 190, I1).
_NO_FRONTMATTER_MARGIN = 3

#: The text a history-signature value message carries up to (and including) ``Found ``.
_HISTORY_PREFIX = (
    "not a version in the schema history: expected {expected!r}, specmgr://schema-history/{doc_type}; "
    "set only this line, validate, convert if invalid. Found "
)

#: The text a newer-signature message carries up to (and including) ``Found ``.
_NEWER_PREFIX = (
    "written with a newer schema version: upgrade SpecMgr, edit nothing; if raised by hand, ask the user, "
    "then set this line to {expected!r}. Found "
)

#: The cases whose message carries the newer signature; every other case carries the history signature.
_NEWER_CASES = frozenset({"newer-minor", "newer-major"})

_VERSION_LINE = re.compile(r"^version:[^\n]*\n", re.M)


#: The ``SCHEMA_VERSION`` of every doc type (feat-326 Phase 170: ``req``, ``gol``, ``dec``, ``sop``, ``rsk``,
#: ``prb``, ``vcr``, ``set`` ``1.1.0``, ``uc`` ``2.1.0``; ``qa`` ``2.0.0``; every other type ``1.0.0``). Literal on
#: purpose, so a bump must touch this table; ``test_table_equals_the_classes`` keeps it equal to the classes.
_SCHEMA_VERSIONS: dict[str, str] = {
    "req": "1.1.0",
    "uc": "2.1.0",
    "tsk": "1.0.0",
    "qa": "2.0.0",
    "prb": "1.1.0",
    "gol": "1.1.0",
    "rsk": "1.1.0",
    "dec": "1.1.0",
    "sop": "1.1.0",
    "feat": "1.0.0",
    "vcr": "1.1.0",
    "sysrs": "1.0.0",
    "txt": "1.0.0",
    "set": "1.1.0",
    "svg": "1.0.0",
}


def _expected(doc_type: str) -> str:
    """The ``SCHEMA_VERSION`` of ``doc_type``."""
    result = _SCHEMA_VERSIONS[doc_type]
    return result


def _cases(doc_type: str) -> list[tuple[str, str | None]]:
    """``(case, replacement version line)``; ``None`` removes the line (the missing-key case)."""
    major, minor = (int(part) for part in _expected(doc_type).split(".")[:2])
    result = [
        ("wrong", "version: 1.0.1\n"),
        ("newer-minor", f"version: {major}.{minor + 1}.0\n"),
        ("newer-major", f"version: {major + 1}.0.0\n"),
        ("older-major", f"version: {major - 1}.0.0\n"),
        ("malformed", "version: 1.1\n"),
        ("blank", "version:\n"),
        ("non-string", "version: 2\n"),
        ("missing", None),
    ]
    return result


def _tool(doc_type: str, name: str) -> Callable[..., Any]:
    """The ``<name>_<type>`` tool function."""
    module = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools.{name}_{doc_type}")
    result = getattr(module, f"{name}_{doc_type}")
    return result


def _reset_caches() -> None:
    for doc_type in WHOLE_BODY_DOMAINS:
        module = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools._cache")
        getattr(module, f"reset_{doc_type}_cache")()
    importlib.import_module("biz.dfch.specmgr.feat.tools._cache").reset_feat_dirty_cache()


def _body(doc_type: str) -> str:
    """The EN body a document is created with: the packaged template's body (``svg``: a plain SVG body)."""
    if doc_type == "svg":
        return PLAIN_BODY
    text = read_packaged_text(doc_type, "template")
    result = text.split("\n---\n", 1)[1].lstrip("\n")
    return result


def _variant_body(doc_type: str) -> str:
    """The ``de`` variant body (``svg``: a translated title)."""
    if doc_type == "svg":
        return PLAIN_BODY.replace("Order flow", "Bestellablauf")
    result = translate(_body(doc_type), _VARIANT)
    return result


def _edit_old_str(doc_type: str, body: str) -> str:
    """A substring of ``body`` that ``edit`` would match (its first heading line; ``svg``: the root title)."""
    if doc_type == "svg":
        return "<title>"
    result = next(line for line in body.splitlines() if line.startswith("# "))
    return result


class TestSchemaVersionTable(unittest.TestCase):
    """The literal ``_SCHEMA_VERSIONS`` table equals the ``SCHEMA_VERSION`` of every registry type (feat-326)."""

    def test_table_equals_the_classes(self) -> None:
        self.assertEqual(tuple(_SCHEMA_VERSIONS), WHOLE_BODY_DOMAINS)
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                self.assertEqual(frontmatter_class(doc_type).SCHEMA_VERSION, _SCHEMA_VERSIONS[doc_type])


class _TempRootsTestCase(unittest.TestCase):
    """A temporary docs root and feature root per test, with every read cache reset around it."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.docs_root = root / "docs"
        self.feat_root = root / "feat"
        self.docs_root.mkdir()
        self.feat_root.mkdir()
        env = {DOCS_DIR_ENV_VAR: str(self.docs_root), FEAT_DIR_ENV_VAR: str(self.feat_root)}
        self.enterContext(mock.patch.dict("os.environ", env))
        _reset_caches()
        self.addCleanup(_reset_caches)

    def stored_path(self, doc_type: str, doc_id: str, language: str = "en") -> Path:
        """The stored file of ``doc_id`` in ``language``."""
        if doc_type == "feat":
            return self.feat_root / doc_id / "README.md"
        (result,) = [
            path for path in (self.docs_root / doc_type / language).rglob("*") if path.name.startswith(f"{doc_id}-")
        ]
        return result


class TestVersionReadCheckOnEveryChannel(_TempRootsTestCase):
    """ACC-002 over the 15 doc types (one generated test method per type)."""

    def _seed(self, doc_type: str) -> str:
        """Create the EN document (and, except for ``feat``, its ``de`` variant) through the tools; return the id."""
        create = _tool(doc_type, "create")
        created = create(_body(doc_type))
        self.assertNotIsInstance(created, ValidateResult, created)
        # A write tool builds the frontmatter without a `version` keyword: it carries the type's SCHEMA_VERSION.
        self.assertEqual(created.version, _expected(doc_type))
        if doc_type != "feat":
            variant = create(_variant_body(doc_type), id=created.id, language=_VARIANT)
            self.assertNotIsInstance(variant, ValidateResult, variant)
            self.assertEqual(variant.version, _expected(doc_type))
        return created.id

    def _corrupt(self, path: Path, line: str | None) -> None:
        text = path.read_text(encoding="utf-8")
        new_text, count = _VERSION_LINE.subn(lambda _match: line or "", text, count=1)
        self.assertEqual(count, 1)
        path.write_text(new_text, encoding="utf-8")

    def _assert_version_error(self, doc_type: str, case: str, message: str) -> None:
        if case == "missing":
            self.assertIn(version_missing_message(_expected(doc_type), doc_type), message)
        elif case in _NEWER_CASES:
            self.assertIn(_NEWER_PREFIX.format(expected=_expected(doc_type)), message)
            self.assertNotIn(VERSION_HISTORY_SIGNATURE, message)
        else:
            self.assertIn(_HISTORY_PREFIX.format(expected=_expected(doc_type), doc_type=doc_type), message)
            self.assertNotIn(VERSION_NEWER_SIGNATURE, message)

    def _check(self, doc_type: str, language: str, case: str, line: str | None) -> None:
        doc_id = self._seed(doc_type)
        path = self.stored_path(doc_type, doc_id, language)
        self._corrupt(path, line)
        before = path.read_bytes()
        lang = {} if doc_type == "feat" else {"language": language}
        body = _body(doc_type) if language == "en" else _variant_body(doc_type)

        # validate(full=True) -- the canonical (EN) document text
        if language == "en":
            result = validate(type=doc_type, content=before.decode("utf-8"), full=True)
            self.assertFalse(result.valid)
            self._assert_version_error(doc_type, case, result.errors[0].message)

        # parse_<type> -- capped ValidateResult
        result = _tool(doc_type, "parse")(str(path))
        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self._assert_version_error(doc_type, case, result.errors[0].message)

        # get_<type> -- uncapped ParseFailureResult with the path
        got = _tool(doc_type, "get")(doc_id, **lang)
        self.assertIsInstance(got, ParseFailureResult)
        self.assertEqual(got.path, str(path.resolve()))
        self.assertEqual(got.id, doc_id)
        self._assert_version_error(doc_type, case, got.error)

        # list_<type> -- a failed row counted in error_count, byte-identical to get_<type>
        listed = _tool(doc_type, "list")(**lang)
        self.assertEqual(listed.error_count, 1)
        (failed,) = [row for row in listed.results if row.error is not None]
        self.assertEqual(failed.error, got.error)
        self.assertEqual(failed.path, str(path.resolve()))

        # the four mutation tools -- ParseFailureResult, nothing written
        status = sorted(_STATUS_TRANSITIONS_BY_TYPE[doc_type]["planning" if doc_type == "feat" else _create(doc_type)])
        mutations: list[Callable[[], Any]] = [
            lambda: update(id=doc_id, type=doc_type, content=body, **lang),
            lambda: edit(id=doc_id, type=doc_type, old_str=_edit_old_str(doc_type, body), new_str="x", **lang),
            lambda: set_status(id=doc_id, type=doc_type, status=status[0], **lang),
            lambda: set_classification(id=doc_id, type=doc_type, classification="internal", **lang),
        ]
        for mutate in mutations:
            outcome = mutate()
            self.assertIsInstance(outcome, ParseFailureResult)
            self.assertEqual(outcome.error, got.error)
            self.assertEqual(outcome.path, str(path.resolve()))
            self.assertEqual(path.read_bytes(), before)

        # specmgr lint -- exit 1
        lint = CliRunner().invoke(app, ["lint", "--type", doc_type, str(path)])
        self.assertEqual(lint.exit_code, 1, lint.output)
        self.assertIn("version", lint.output)

        if doc_type == "feat":
            return
        # list_languages -- parseable=False for the broken language
        languages = list_languages(type=doc_type, id=doc_id)
        (entry,) = [entry for entry in languages.entries if entry.language == language]
        self.assertFalse(entry.parseable)
        # check_translation_drift -- an unparseable finding
        drift = check_translation_drift(type=doc_type, id=doc_id, language=_VARIANT)
        self.assertIn("unparseable", [finding.kind for finding in drift.structural])

    def _run(self, doc_type: str) -> None:
        languages = ("en",) if doc_type == "feat" else ("en", _VARIANT)
        for language in languages:
            for case, line in _cases(doc_type):
                with self.subTest(language=language, case=case):
                    self._reset_roots()
                    self._check(doc_type, language, case, line)

    def _reset_roots(self) -> None:
        """Start each sub-case from empty roots and cold caches."""
        for root in (self.docs_root, self.feat_root):
            for child in list(root.iterdir()):
                shutil.rmtree(child)
        _reset_caches()


def _create(doc_type: str) -> str:
    """The status ``create_<type>`` assigns."""
    result = {"rsk": "open", "feat": "planning"}.get(doc_type, "draft")
    return result


for _doc_type in WHOLE_BODY_DOMAINS:
    setattr(
        TestVersionReadCheckOnEveryChannel,
        f"test_{_doc_type}",
        lambda self, doc_type=_doc_type: self._run(doc_type),
    )


class TestVersionMessageUnderTheCap(_TempRootsTestCase):
    """ACC-003 on ``sysrs``, the type with the longest overhead in front of the validator text."""

    def _text(self, line: str | None, pad: bool = False) -> str:
        """The packaged example with ``line`` as its version line; ``pad`` puts the line at document line 100+."""
        example = read_packaged_text("sysrs", "example")
        result = _VERSION_LINE.sub(lambda _match: line or "", example, count=1)
        if pad:
            result = result.replace("---\n", "---\n" + "".join(f"# padding {index}\n" for index in range(100)), 1)
        return result

    def _capped_messages(self, line: str | None, pad: bool = False) -> list[str]:
        """The ``validate(full=True)`` and ``parse_sysrs`` messages for a stored text with ``line``."""
        text = self._text(line, pad)
        validated = validate(type="sysrs", content=text, full=True)
        path = self.docs_root / "x.md"
        path.write_text(text, encoding="utf-8")
        parsed = parse_sysrs(str(path))
        self.assertIsInstance(parsed, ValidateResult)
        result = [validated.errors[0].message, parsed.errors[0].message]
        for message in result:
            self.assertLessEqual(len(message), 300 + len("... (truncated)"))
            if line is not None:
                self.assertIn("frontmatter block, field 'version' (document line", message)
            else:
                self.assertIn(f"frontmatter block, field 'version': Value error, {VERSION_HISTORY_SIGNATURE}", message)
        return result

    def test_validate_result_has_no_path_field(self) -> None:
        """ACC-003's "path wherever the tool knows it": ``ValidateResult`` carries no path, so the capped
        ``validate``/``parse_sysrs`` results cannot name it; ``ParseFailureResult`` does (see below)."""
        self.assertEqual(set(ValidateResult.model_fields), {"valid", "errors"})

    def test_short_found_values_survive_the_cap_in_full(self) -> None:
        """REQ-013 worst case: ``sysrs`` with a three-digit line number keeps signature, fix and a short value."""
        for pad in (False, True):
            for found in ("1.0.1", "1.0.12345x", "1.1", "0.0.0"):
                with self.subTest(found=found, pad=pad):
                    for message in self._capped_messages(f"version: '{found}'\n", pad):
                        self.assertIn(version_history_message(_SYSRS_EXPECTED, "sysrs", found), message)
                        if pad:
                            self.assertIn("(document line 1", message)
            for found in ("1.1.0", "2.0.0", "10.20.0"):
                with self.subTest(found=found, pad=pad):
                    for message in self._capped_messages(f"version: '{found}'\n", pad):
                        self.assertIn(version_newer_message(_SYSRS_EXPECTED, found), message)

    def test_newer_signature_leads_a_combined_frontmatter_error(self) -> None:
        """feat-326 Phase 190 (G1): a hand-raised ``version`` plus a bad ``status`` (a field declared before
        ``version`` until G1) still shows the complete newer signature within the cap: ``version`` is validated, and
        reported, first."""
        for pad in (False, True):
            for found in ("1.4.0", "2.0.0"):
                with self.subTest(found=found, pad=pad):
                    text = self._text(f"version: '{found}'\n", pad)
                    text, count = re.subn(r"^status: .*$", "status: bogus", text, count=1, flags=re.M)
                    self.assertEqual(count, 1)
                    validated = validate(type="sysrs", content=text, full=True)
                    self.assertFalse(validated.valid)
                    message = validated.errors[0].message
                    self.assertIn("2 validation errors", message)
                    self.assertLessEqual(len(message), 300 + len("... (truncated)"))
                    self.assertIn(version_newer_message(_SYSRS_EXPECTED, found), message)
                    self.assertIn(VERSION_NEWER_SIGNATURE, message)
                    status_at = message.find("field 'status'")  # -1 when the cap cut it off
                    self.assertTrue(status_at == -1 or message.index("field 'version'") < status_at, message)

    def test_worst_case_wrapping_is_measured(self) -> None:
        """The wrapping in front of the validator text is at most 144 characters (``parse_sysrs``, three-digit
        line), so a 150-character text ends at 294 (DEC e8e4dfc1 budget)."""
        validated, parsed = self._capped_messages("version: '1.0.1'\n", pad=True)
        offsets = [message.index(VERSION_HISTORY_SIGNATURE) for message in (validated, parsed)]
        self.assertEqual(offsets, [141, 144])
        for message in (validated, parsed):
            end = message.index(VERSION_HISTORY_SIGNATURE) + len(
                version_history_message(_SYSRS_EXPECTED, "sysrs", "1.0.1")
            )
            self.assertLessEqual(end, 300)

    def test_long_and_multiline_found_values_keep_the_expected_value_and_fix(self) -> None:
        for line in (f"version: '{'x' * 200}'\n", 'version: "1.0\\n1"\n'):
            with self.subTest(line=line[:20]):
                for message in self._capped_messages(line):
                    self.assertIn(_HISTORY_PREFIX.format(expected=_SYSRS_EXPECTED, doc_type="sysrs"), message)
                    self.assertIn("sysrs", message)
                    if "1.0" in line:
                        # The found value stays on one line: the escaped ``!r`` form, a literal backslash-n.
                        self.assertIn("Found '1.0\\n1'", message)
                        self.assertNotIn("1.0\n1", message)

    def test_missing_key_message_is_complete_under_the_cap(self) -> None:
        for message in self._capped_messages(None):
            self.assertIn(
                "sysrs frontmatter block, field 'version': Value error, "
                f"{version_missing_message(_SYSRS_EXPECTED, 'sysrs')}",
                message,
            )

    def test_uncapped_channels_carry_the_full_message_and_the_path(self) -> None:
        cases = {
            "long": (f"version: '{'x' * 200}'\n", version_history_message(_SYSRS_EXPECTED, "sysrs", "x" * 200)),
            "line break": ('version: "1.0\\n1"\n', version_history_message(_SYSRS_EXPECTED, "sysrs", "1.0\n1")),
            "newer": ("version: '1.1.0'\n", version_newer_message(_SYSRS_EXPECTED, "1.1.0")),
            "missing": (None, version_missing_message(_SYSRS_EXPECTED, "sysrs")),
        }
        for name, (line, full) in cases.items():
            with self.subTest(case=name):
                created = create_sysrs(_body("sysrs"))
                path = self.stored_path("sysrs", created.id)
                text = _VERSION_LINE.sub(lambda _match: line or "", path.read_text(encoding="utf-8"), count=1)
                path.write_text(text, encoding="utf-8")
                results = [
                    get_sysrs(created.id),
                    update(id=created.id, type="sysrs", content=_body("sysrs")),
                    set_classification(id=created.id, type="sysrs", classification="internal"),
                ]
                for result in results:
                    self.assertIsInstance(result, ParseFailureResult)
                    self.assertIn(full, result.error)
                    self.assertEqual(result.path, str(path.resolve()))
                    if name == "long":
                        self.assertGreater(len(result.error), 300)
                    if line is not None:
                        self.assertIn("sysrs frontmatter block, field 'version' (document line", result.error)
                    else:
                        self.assertIn("sysrs frontmatter block, field 'version': Value error", result.error)
                    self.assertNotIn("\n1'", result.error)  # the found value stays on one line (`!r`)


class TestMissingVersionAndFrontmatter(_TempRootsTestCase):
    """G1 and G2 of the feat-307 review (Phase 130) through the tool channels."""

    def test_missing_version_does_not_mask_another_frontmatter_error(self) -> None:
        """G2: a ``req`` frontmatter without ``version`` and with a bad ``status`` reports both errors."""
        created = create_req(_body("req"))
        path = self.stored_path("req", created.id)
        text = _VERSION_LINE.sub("", path.read_text(encoding="utf-8"), count=1)
        text = text.replace("status: draft\n", "status: bogus\n", 1)
        path.write_text(text, encoding="utf-8")

        got = get_req(created.id)
        self.assertIsInstance(got, ParseFailureResult)
        self.assertIn("2 validation errors for ReqFrontmatter", got.error)
        self.assertIn(f"req frontmatter block, field 'version': Value error, {VERSION_HISTORY_SIGNATURE}", got.error)
        self.assertIn("req frontmatter block, field 'status' (document line", got.error)

        parsed = _tool("req", "parse")(str(path))
        self.assertIsInstance(parsed, ValidateResult)
        self.assertIn("2 validation errors for ReqFrontmatter", parsed.errors[0].message)

    def test_document_without_frontmatter_block_is_told_to_add_the_block(self) -> None:
        """G1: a stored document with no frontmatter block gets the add-the-block message, with no line."""
        created = create_sysrs(_body("sysrs"))
        path = self.stored_path("sysrs", created.id)
        text = path.read_text(encoding="utf-8")
        body_only = text.split("\n---\n", 1)[1].lstrip("\n")
        heading, rest = body_only.split("\n", 1)
        # A body line that starts with `version:` must not be reported as the line of the missing key. It sits on
        # document line 3, after the H1 and before any thematic break, where the scan before the G1 fix looked.
        path.write_text(f"{heading}\n\nversion: not the frontmatter\n{rest}", encoding="utf-8")
        expected = version_no_frontmatter_message(_SYSRS_EXPECTED, "sysrs")

        parsed = parse_sysrs(str(path))
        self.assertIsInstance(parsed, ValidateResult)
        self.assertIn(f"sysrs frontmatter block, field 'version': Value error, {expected}", parsed.errors[0].message)
        # Phase 190 (I1): the text ends three characters before the 300-character cap, not at it
        end = parsed.errors[0].message.index(expected) + len(expected)
        self.assertLessEqual(end, 300 - _NO_FRONTMATTER_MARGIN, parsed.errors[0].message)

        got = get_sysrs(created.id)
        self.assertIsInstance(got, ParseFailureResult)
        self.assertIn(f"sysrs frontmatter block, field 'version': Value error, {expected}", got.error)
        self.assertNotIn("document line", got.error)
        self.assertEqual(got.path, str(path.resolve()))

        lint = CliRunner().invoke(app, ["lint", "--type", "sysrs", str(path)])
        self.assertEqual(lint.exit_code, 1, lint.output)
        self.assertIn("Found no frontmatter", lint.output)


if __name__ == "__main__":
    unittest.main()
