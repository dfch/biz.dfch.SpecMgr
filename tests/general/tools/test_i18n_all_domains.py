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

"""Parametrized i18n tests over all thirteen language-aware domains (feat-197-i18n Phase 125).

Phase 125 rolled the ``dec`` pilot's read/write ``language`` plumbing out to the remaining ten i18n-eligible
domains (``req``/``uc``/``tsk``/``qa``/``prb``/``gol``/``rsk``/``sop``/``vcr``/``sysrs``); ``txt`` (feat-229-txt) and ``set``
(feat-173) joined them, for thirteen in all. The ``dec`` pilot keeps its
own deep test modules (``tests/dec/tools/test_i18n_language.py``/``test_i18n_write.py``); this module drives *every*
language-aware domain, ``dec`` included, through the same behaviors, so a regression in any one domain's port is caught
here at a pragmatic depth:

- **ACC-001 x13** -- ``create_<d>(language=...)``/``get_<d>(language=...)`` resolve a non-EN variant to
  ``docs/{type}/{language}/<id[:2]>/<EN basename>`` while EN lives at ``docs/{type}/en/<id[:2]>/`` (the uniform
  sharded layout, feat-245);
- **ACC-003/REQ-003** -- the variant carries the shared id;
- **ACC-004/ACC-011 x13** -- a German-translated version of each domain's packaged *example* and *template* documents
  (derived from ``de.json`` by reverse-mapping the fixed-text headings) parses via ``parse_<d>(..., language="de")`` to
  a document structurally equal to the EN parse -- the evidence that ``de.json`` covers every domain's heading set;
- **ACC-012 unit pin** -- every data-carrying heading (the ``de.json``-less tokens) and every frontmatter value stays
  canonical in the translated text;
- **ACC-006 generalized** -- ``update``/``edit``/``set_status``/``set_classification``/``delete`` with ``language="de"``
  act on the DE variant only and leave the EN bytes untouched;
- **ACC-007** -- ``list_<d>(language=...)`` lists exactly one language's variants;
- **ACC-013** -- a path-injection-shaped (or table-less) ``language`` is rejected before any filesystem access, for
  ``get_<d>``/``list_<d>``/``create_<d>`` of every domain;
- the ``ParseFailureResult``/failed-list-row byte-identity for a broken DE variant;
- ``create_<d>`` variant-mode contract (id required/forbidden, EN source required, never overwrite, ``status``);
- the per-language lock key and the path-derived language of the ``parse_<d>`` tool;
- **Task 125.120 ``DocCache``** -- EN and DE of one id have independent cache entries, interleaved tool reads/writes
  never leak content, a write to one language leaves the other's cache entry object identical, deleting DE leaves EN
  intact (no ``DocCache`` code change was needed);
- **Task 125.120 regex-locked prose** -- ``prb``'s ``problem_statement`` is the one pattern-locked English field and is
  EXEMPT (stays canonical English in every language): a German variant with the canonical English sentence parses, a
  translated sentence is rejected by the *unchanged* validator.

feat-298 (Task 120.100, ACC-002; Task 140.190/140.210): the bullets above name ``de``, the first variant language;
every class that depends on the variant language runs in every language of ``VARIANT_LANGUAGES`` (``de`` and ``fr``):
each base class reads its variant language from the ``language`` class attribute (``de``), and a ``...Fr`` subclass at
the end of the module reruns it with ``language = "fr"``. ``TestVariantLanguagesAreCovered`` discovers these classes,
so a new one without its ``...Fr`` subclass fails; the language-independent classes (rejected and table-less languages)
are listed in ``_LANGUAGE_INDEPENDENT_CLASSES`` and run once. The variant bodies are built by reverse-mapping the
language's packaged table (``translate``), never from hard-coded translated headings.
"""

from __future__ import annotations

import importlib
import inspect
import re
import shutil
import tempfile
import unittest
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from biz.dfch.specmgr.general.models import ParseFailureResult, ValidateResult
from biz.dfch.specmgr.general.models.heading_table import load_heading_table
from biz.dfch.specmgr.general.tools._doc_paths import DEFAULT_DOC_SUFFIX, DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS, whole_body_domain
from biz.dfch.specmgr.general.tools._language_guard import LANGUAGE_AWARE_DOMAINS
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools._status_fsm import _STATUS_TRANSITIONS_BY_TYPE
from biz.dfch.specmgr.general.tools.delete import delete
from biz.dfch.specmgr.general.tools.edit import edit
from biz.dfch.specmgr.general.tools.list_languages import list_languages
from biz.dfch.specmgr.general.tools.set_classification import set_classification
from biz.dfch.specmgr.general.tools.set_status import set_status
from biz.dfch.specmgr.general.tools.update import update

_MISSING_UUID = "00000000-0000-0000-0000-000000000000"

#: The domains whose models live in a ``v2`` package; every other domain is ``v1``.
_V2_DOMAINS = frozenset({"uc", "qa"})

#: The status a fresh ``create_<d>`` assigns, per domain (``rsk`` is born ``open``, every other domain ``draft``).
_CREATE_STATUS = {d: ("open" if d == "rsk" else "draft") for d in LANGUAGE_AWARE_DOMAINS}


def _heading_re() -> re.Pattern[str]:
    return re.compile(r"^(#{1,6}) (.*)$")


def _strip_frontmatter(text: str) -> str:
    """Return the body of a packaged example/template (everything after the YAML frontmatter block)."""
    assert text.startswith("---\n")
    result = text.split("\n---\n", 1)[1].lstrip("\n")
    return result


def translate(text: str, language: str) -> str:
    """Translate every fixed-text heading of ``text`` into ``language`` via its packaged table (fence-aware).

    The translated heading is the table key whose value is the canonical heading (a reverse mapping of
    ``general/data/headings/<language>.json``), so a fixture never hard-codes a translated heading string and a
    corrected table term needs no test change (feat-298). Data-carrying headings (``### Option 1: ...``,
    ``### Step N: ...``, ``### AC-001 (Test): ...``, ``### Probability 4``, timestamp-led update entries ...) hold no
    table entry and stay byte-identical -- exactly the REQ-010 contract. Prose and frontmatter are never touched.
    """
    reverse = {canonical: translated for translated, canonical in load_heading_table(language).items()}
    pattern = _heading_re()
    out: list[str] = []
    in_fence = False
    for line in text.split("\n"):
        if re.match(r"^(```|~~~)", line):
            in_fence = not in_fence
        match = pattern.match(line)
        if match and not in_fence and match.group(2) in reverse:
            out.append(f"{match.group(1)} {reverse[match.group(2)]}")
        else:
            out.append(line)
    result = "\n".join(out)
    return result


def heading_for(language: str, canonical: str) -> str:
    """The ``language`` table's key for the ``canonical`` heading (reverse lookup; never a hard-coded translation)."""
    (result,) = [key for key, value in load_heading_table(language).items() if value == canonical]
    return result


def translate_to_de(text: str) -> str:
    """Translate every fixed-text heading of ``text`` into German via the packaged ``de.json`` (fence-aware)."""
    result = translate(text, "de")
    return result


#: The languages with a shipped heading table that the parametrized classes below run over (feat-298 added ``fr``).
VARIANT_LANGUAGES = ("de", "fr")


@dataclass(frozen=True)
class DomainSpec:
    """Everything the parametrized tests need to drive one language-aware domain generically."""

    d: str
    status: str

    def module(self, dotted: str) -> ModuleType:
        return importlib.import_module(f"biz.dfch.specmgr.{self.d}.{dotted}")

    def models(self) -> ModuleType:
        return self.module(f"models.{'v2' if self.d in _V2_DOMAINS else 'v1'}")

    def fn(self, tool: str) -> Callable[..., Any]:
        """The ``<tool>_<d>`` tool function (``get``/``list``/``create``/``parse``)."""
        return getattr(self.module(f"tools.{tool}_{self.d}"), f"{tool}_{self.d}")

    def parse(self) -> Callable[..., Any]:
        return getattr(self.models(), f"parse_{self.d}")

    def reset_cache(self) -> None:
        getattr(self.module("tools._cache"), f"reset_{self.d}_cache")()

    def read(self, path: Path) -> Any:
        return getattr(self.module("tools._cache"), f"read_{self.d}")(path)

    def base_dir(self, language: str | None = None) -> Path:
        return getattr(self.module("tools._paths"), f"{self.d}_base_dir")(language)

    def iter_paths(self, language: str | None = None) -> list[Path]:
        return list(getattr(self.module("tools._paths"), f"iter_{self.d}_paths")(language))

    def not_found_error(self) -> type[Exception]:
        for name in dir(self.module("tools._paths")):
            if name.endswith("NotFoundError") and name.lower().startswith(self.d):
                return getattr(self.module("tools._paths"), name)
        raise AssertionError(f"no NotFoundError class found for {self.d}")

    def lock_key(self, id_: str, language: str | None = None) -> str:
        return getattr(self.module("tools._lock"), f"{self.d}_lock_key")(id_, language)

    def example_text(self) -> str:
        return read_packaged_text(self.d, "example")

    def template_text(self) -> str:
        return read_packaged_text(self.d, "template")

    def en_body(self) -> str:
        """The EN body the tool-driven tests create: the packaged template's body (every section present, and much
        cheaper to parse than the full example -- the example is exercised by the ACC-004/ACC-011 parse tests)."""
        return _strip_frontmatter(self.template_text())

    def de_body(self) -> str:
        return translate_to_de(self.en_body())

    def variant_body(self, language: str) -> str:
        """The EN body with every fixed-text heading translated into ``language`` (reverse-mapped from its table)."""
        return translate(self.en_body(), language)


#: The markdown language-aware domains: every language-aware domain whose documents are ``.md``
#: files. This module is markdown-specific by construction (packaged ``.md`` templates and examples,
#: the ``de.json`` heading translation, the frontmatter-block body split, the markdown
#: ``create_<d>(content, language=..., id=...)`` signature), so ``svg`` (feat-275-svg, ``.svg`` files,
#: no heading mapping) is excluded here explicitly; its language-variant behavior (ACC-015) is
#: tested in ``tests/svg/`` and, for the generic tools, by the phases that add its adapters.
MARKDOWN_LANGUAGE_AWARE_DOMAINS = tuple(
    d for d in LANGUAGE_AWARE_DOMAINS if whole_body_domain(d).suffix == DEFAULT_DOC_SUFFIX
)

SPECS = tuple(DomainSpec(d, _CREATE_STATUS[d]) for d in MARKDOWN_LANGUAGE_AWARE_DOMAINS)


class _TempDocsMixin(unittest.TestCase):
    """Isolated docs root + cleared caches for every spec'd domain.

    ``language`` is the variant language a parametrized class runs in; the ``fr`` subclasses at the end of this
    module override it (feat-298). Every other user of this mixin keeps the ``de`` default.
    """

    language = "de"

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: str(self.docs_root)}))
        for spec in SPECS:
            spec.reset_cache()

    def variant_body(self, spec: DomainSpec) -> str:
        """The EN body of ``spec`` translated into this class's ``language``."""
        return spec.variant_body(self.language)

    def seed(self, spec: DomainSpec) -> tuple[str, Path, Path]:
        """Create the EN document and its variant in ``self.language`` through the tools; return (id, EN file,
        variant file).

        Both files are sharded (feat-245's uniform layout): the EN document at
        ``docs/{type}/en/{shard}/<uuid>-<slug>.md`` and the variant under the
        same shard directory and the EN source's exact basename at
        ``docs/{type}/{language}/{shard}/<uuid>-<slug>.md``.
        """
        created = spec.fn("create")(spec.en_body())
        assert not isinstance(created, ValidateResult), created
        assert created.id is not None
        variant = spec.fn("create")(self.variant_body(spec), language=self.language, id=created.id)
        assert not isinstance(variant, ValidateResult), variant
        # Select the EN file BY THE ID JUST CREATED, never "the first file the directory lists": a test
        # may seed the same domain more than once (and remove a variant in between), and the listing
        # order of a directory is filesystem-dependent -- next(rglob(...)) then picks another document.
        (en_file,) = [path for path in spec.base_dir().rglob("*.md") if path.name.startswith(f"{created.id}-")]
        variant_file = spec.base_dir(self.language) / en_file.relative_to(spec.base_dir())
        return created.id, en_file, variant_file


class TestEveryAwareDomainIsCovered(unittest.TestCase):
    """The parametrization table is exactly the thirteen markdown language-aware domains."""

    def test_specs_cover_exactly_the_language_aware_domains(self):
        self.assertEqual(tuple(s.d for s in SPECS), MARKDOWN_LANGUAGE_AWARE_DOMAINS)
        self.assertEqual(len(SPECS), 13)
        self.assertEqual(set(LANGUAGE_AWARE_DOMAINS), set(WHOLE_BODY_DOMAINS) - {"feat"})
        # feat-275-svg: ``svg`` is language-aware (REQ-019) and the one non-markdown domain.
        self.assertEqual(set(LANGUAGE_AWARE_DOMAINS) - set(MARKDOWN_LANGUAGE_AWARE_DOMAINS), {"svg"})


class TestAcc001PathResolutionAllDomains(_TempDocsMixin):
    """ACC-001/ACC-003: a variant lives at docs/{type}/{language}/{shard}/<EN basename> with the shared id; EN is
    unchanged."""

    def test_create_and_get_resolve_the_variant_under_the_language_subfolder(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                created = spec.fn("create")(spec.en_body())
                assert not isinstance(created, ValidateResult), created
                en_files = list((self.docs_root / spec.d).rglob("*.md"))
                self.assertEqual(len(en_files), 1)
                en_file = en_files[0]
                en_bytes_before = en_file.read_bytes()

                variant = spec.fn("create")(self.variant_body(spec), language=self.language, id=created.id)
                assert not isinstance(variant, ValidateResult), variant

                variant_file = self.docs_root / spec.d / self.language / en_file.parent.name / en_file.name
                self.assertTrue(variant_file.is_file(), variant_file)
                self.assertEqual(en_file.read_bytes(), en_bytes_before)
                # ACC-003: the shared id
                self.assertEqual(variant.id, created.id)
                self.assertIn(f"id: {created.id}", variant_file.read_text(encoding="utf-8").split("---\n")[1])
                # fresh frontmatter at the domain's own create status
                self.assertEqual(variant.status, spec.status)
                self.assertEqual(variant.type, spec.d)
                # the language is encoded by the location only: no `language` frontmatter field
                self.assertNotIn("language:", variant_file.read_text(encoding="utf-8").split("---\n")[1])
                # reads
                en_doc = spec.fn("get")(created.id)
                variant_doc = spec.fn("get")(created.id, language=self.language)
                self.assertEqual(en_doc.frontmatter.id, variant_doc.frontmatter.id)
                self.assertEqual(variant_doc.body, en_doc.body)  # same canonical model (table -> canonical keys)
                self.assertEqual(Path(spec.fn("list")(language=self.language).results[0].path), variant_file.resolve())
                self.assertEqual(Path(spec.fn("list")().results[0].path), en_file.resolve())

    def test_raw_read_of_a_variant_is_the_on_disk_translation_verbatim(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, variant_file = self.seed(spec)
                raw_variant = spec.fn("get")(doc_id, raw=True, language=self.language)
                self.assertEqual(
                    raw_variant.rstrip("\n"), self.variant_body(spec).rstrip("\n")
                )  # byte-for-byte what was written
                self.assertIn(raw_variant.rstrip("\n"), variant_file.read_text(encoding="utf-8"))
                self.assertNotEqual(raw_variant, spec.fn("get")(doc_id, raw=True))

    def test_omitted_and_explicit_en_language_are_the_same_en_document(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, _en_file, _variant_file = self.seed(spec)
                self.assertEqual(spec.fn("get")(doc_id), spec.fn("get")(doc_id, language="en"))
                self.assertEqual(spec.fn("list")(), spec.fn("list")(language="en"))


class TestVariantExistsGuardIsByIdAllDomains(_TempDocsMixin):
    """feat-245 Phase 210 (CR2): a variant in ANOTHER shard still exists -- `create_<d>` never writes a second one."""

    def _move_to_another_shard(self, variant_file: Path) -> Path:
        other = "00" if variant_file.parent.name != "00" else "01"
        result = variant_file.parent.parent / other / variant_file.name
        result.parent.mkdir(parents=True, exist_ok=True)
        variant_file.rename(result)
        return result

    def test_a_variant_moved_to_another_shard_blocks_a_second_create(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, variant_file = self.seed(spec)
                moved = self._move_to_another_shard(variant_file)
                original = moved.read_bytes()
                self.assertEqual(
                    spec.fn("get")(doc_id, language=self.language).frontmatter.id, doc_id
                )  # still resolved

                with self.assertRaises(FileExistsError) as ctx:
                    spec.fn("create")(self.variant_body(spec), language=self.language, id=doc_id)

                self.assertIn(f"already exists at {moved}", str(ctx.exception))
                self.assertIn(
                    f"use the generic `update`/`edit` tools with language={self.language!r} to change it",
                    str(ctx.exception),
                )
                self.assertEqual(list(spec.base_dir(self.language).rglob("*.md")), [moved])
                self.assertEqual(spec.fn("list")(language=self.language).total, 1)
                self.assertEqual(moved.read_bytes(), original)
                self.assertEqual(Path(spec.fn("list")(language=self.language).results[0].path), moved.resolve())
                self.assertEqual(spec.fn("get")(doc_id, language=self.language).frontmatter.id, doc_id)

    def test_an_unparseable_variant_in_another_shard_blocks_a_second_create(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, variant_file = self.seed(spec)
                moved = self._move_to_another_shard(variant_file)
                moved.write_text("not a document\n", encoding="utf-8")

                with self.assertRaises(FileExistsError) as ctx:
                    spec.fn("create")(self.variant_body(spec), language=self.language, id=doc_id)

                self.assertIn(f"already exists at {moved}", str(ctx.exception))
                self.assertEqual(list(spec.base_dir(self.language).rglob("*.md")), [moved])

    def test_an_unparseable_variant_gets_the_repair_pointer_not_the_update_advice(self):
        """feat-245 Phase 220 (CR15): `update`/`edit` only return a `ParseFailureResult` for such a variant."""
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, variant_file = self.seed(spec)
                moved = self._move_to_another_shard(variant_file)
                moved.write_text("not a document\n", encoding="utf-8")

                with self.assertRaises(FileExistsError) as ctx:
                    spec.fn("create")(self.variant_body(spec), language=self.language, id=doc_id)

                message = str(ctx.exception)
                self.assertIn(f"the {self.language!r} variant of ", message)
                self.assertIn(f" {doc_id!r} already exists at {moved} but fails to parse; ", message)
                self.assertIn(f"(`/repair {spec.d} {doc_id}`)", message)
                self.assertIn("a second create is not needed", message)
                self.assertNotIn("to change it", message)

    def test_a_rejected_variant_create_leaves_no_empty_shard_directory(self):
        """feat-245 Phase 220 (CR14): the guard runs before the shard directory is created."""
        for spec in SPECS:
            for unparseable in (False, True):
                with self.subTest(domain=spec.d, unparseable=unparseable):
                    # a clean language directory per subtest: the moved file of the previous subtest must not
                    # sit in the shard directory this subtest's (random) id maps to
                    shutil.rmtree(spec.base_dir(self.language), ignore_errors=True)
                    spec.reset_cache()
                    doc_id, _en_file, variant_file = self.seed(spec)
                    own_shard_dir = variant_file.parent
                    moved = self._move_to_another_shard(variant_file)
                    own_shard_dir.rmdir()  # empty after the move: the id's own shard directory does not exist
                    if unparseable:
                        moved.write_text("not a document\n", encoding="utf-8")

                    with self.assertRaises(FileExistsError):
                        spec.fn("create")(self.variant_body(spec), language=self.language, id=doc_id)

                    self.assertFalse(own_shard_dir.exists(), own_shard_dir)
                    self.assertEqual(
                        sorted(path.name for path in spec.base_dir(self.language).iterdir()), [moved.parent.name]
                    )

    def test_a_first_variant_create_still_creates_its_shard_directory(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, variant_file = self.seed(spec)
                self.assertEqual(variant_file.parent, spec.base_dir(self.language) / doc_id[:2])
                self.assertTrue(variant_file.is_file(), variant_file)

    def test_the_en_create_path_and_a_first_variant_create_are_unchanged(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, en_file, variant_file = self.seed(spec)
                self.assertTrue(variant_file.is_file(), variant_file)
                self.assertEqual(variant_file.parent.name, doc_id[:2])
                self.assertEqual(en_file.parent.name, doc_id[:2])
                second = spec.fn("create")(spec.en_body())  # EN create: a fresh id, never guarded by another document
                assert not isinstance(second, ValidateResult), second
                self.assertNotEqual(second.id, doc_id)
                self.assertEqual(spec.fn("list")().total, 2)


class TestAcc004Acc011HeadingTableCoversEveryDomain(unittest.TestCase):
    """ACC-004/ACC-011 evidence per domain: the translated example/template parse to the EN document."""

    language = "de"

    def test_translated_example_parses_to_the_en_document(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                en_text = spec.example_text()
                variant_text = translate(en_text, self.language)
                self.assertNotEqual(
                    variant_text, en_text, f"nothing was translated -- {self.language}.json covers no heading?"
                )
                self.assertEqual(spec.parse()(variant_text, language=self.language), spec.parse()(en_text))

    def test_translated_template_parses_to_the_en_document(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                en_text = spec.template_text()
                variant_text = translate(en_text, self.language)
                self.assertEqual(spec.parse()(variant_text, language=self.language), spec.parse()(en_text))

    def test_untranslated_headings_in_a_translated_document_still_fail_as_ordinary_alias_mismatches(self):
        """An EN-only text parsed in the variant language still works (EN headings are canonical, the table maps nothing
        for them), but a translated heading in an EN parse is an ordinary structural error (the table is opt-in)."""
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                en_text = spec.example_text()
                self.assertEqual(spec.parse()(en_text, language=self.language), spec.parse()(en_text))
                with self.assertRaises((AssertionError, ValueError)):
                    spec.parse()(translate(en_text, self.language))


class TestTitleEqualToTableKeyIsNeverMapped(unittest.TestCase):
    """Regression for review finding E1: a variant H1 equal to a key of the language's table is kept as written in
    every domain."""

    language = "de"

    #: ``sysrs`` requires its English H1 prefix (schema-enforced), the free title is the part after it.
    _SYSRS_PREFIX = "System Requirements Specification: "

    @staticmethod
    def _with_title(spec: DomainSpec, title: str, language: str) -> str:
        body = spec.variant_body(language)
        lines = body.split("\n")
        index = next(i for i, line in enumerate(lines) if re.match(r"^# \S", line))
        prefix = TestTitleEqualToTableKeyIsNeverMapped._SYSRS_PREFIX if spec.d == "sysrs" else ""
        lines[index] = f"# {prefix}{title}"
        return "\n".join(lines)

    def test_the_title_survives_the_variant_parse_in_every_domain(self):
        table = load_heading_table(self.language)
        for title in (heading_for(self.language, "Source"), heading_for(self.language, "More Information")):
            self.assertIn(title, table)  # the premise: the title IS a table key
            for spec in SPECS:
                with self.subTest(domain=spec.d, title=title):
                    body = self._with_title(spec, title, self.language)
                    parse_body = getattr(spec.models(), f"parse_{spec.d}_body")
                    result = parse_body(body, language=self.language)
                    if spec.d == "sysrs":
                        self.assertEqual(result.text, f"{self._SYSRS_PREFIX}{title}")
                    else:
                        self.assertEqual(result.text, title)


class TestAcc012ClosedVocabularyStaysCanonical(_TempDocsMixin):
    """ACC-012 unit pin: schema-constant tokens never translate."""

    def test_only_table_headings_change_and_every_other_line_is_byte_identical(self):
        table = load_heading_table(self.language)
        canonical_fixed = set(table.values())
        pattern = _heading_re()
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                en_lines = spec.en_body().split("\n")
                variant_lines = self.variant_body(spec).split("\n")
                self.assertEqual(len(en_lines), len(variant_lines))
                for en_line, variant_line in zip(en_lines, variant_lines):
                    match = pattern.match(en_line)
                    if match and match.group(2) in canonical_fixed:
                        continue  # a fixed-text heading: translated
                    self.assertEqual(
                        en_line, variant_line
                    )  # prose, frontmatter-free body, data-carrying headings: untouched

    def test_domain_specific_tokens_stay_in_the_file(self):
        rsk_variant = self.variant_body(SPECS_BY_NAME["rsk"])
        self.assertRegex(rsk_variant, r"(?m)^### Probability [1-5]$")
        self.assertRegex(rsk_variant, r"(?m)^### Impact [1-5]$")
        vcr_variant = self.variant_body(SPECS_BY_NAME["vcr"])
        self.assertRegex(vcr_variant, r"(?m)^### AC-\d{3} \((Demonstration|Test|Analysis|Inspection|Special)\): ")
        sop_variant = self.variant_body(SPECS_BY_NAME["sop"])
        self.assertRegex(sop_variant, r"(?m)^### Step \d+: ")
        dec_variant = self.variant_body(SPECS_BY_NAME["dec"])
        self.assertRegex(dec_variant, r"(?m)^### Option \d+: ")

    def test_variant_frontmatter_values_are_canonical_english(self):
        """status/type/version of a fresh variant are the canonical closed-vocabulary values (REQ-010)."""
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, variant_file = self.seed(spec)
                frontmatter_text = variant_file.read_text(encoding="utf-8").split("---\n")[1]
                self.assertIn(f"status: {spec.status}", frontmatter_text)
                self.assertIn(f"type: {spec.d}", frontmatter_text)
                expected_version = "2.0.0" if spec.d in ("uc", "qa") else "1.0.0"
                self.assertIn(f"version: {expected_version}", frontmatter_text)
                self.assertIsNotNone(doc_id)


class TestAcc007ListAllDomains(_TempDocsMixin):
    """ACC-007: list_<d>(language=...) lists exactly that language's variants; the shared id is never duplicated."""

    def test_each_language_lists_exactly_its_own_documents(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, en_file, variant_file = self.seed(spec)
                en_rows = spec.fn("list")().results
                variant_rows = spec.fn("list")(language=self.language).results
                self.assertEqual([r.id for r in en_rows], [doc_id])
                self.assertEqual([r.id for r in variant_rows], [doc_id])
                self.assertEqual(en_rows[0].ref, variant_rows[0].ref)  # same basename stem
                self.assertEqual(Path(en_rows[0].path), en_file.resolve())
                self.assertEqual(Path(variant_rows[0].path), variant_file.resolve())
                self.assertEqual(spec.fn("list")(language=self.language).total, 1)
                self.assertEqual(spec.fn("list")().total, 1)

    def test_missing_language_directory_lists_empty(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.fn("create")(spec.en_body())
                result = spec.fn("list")(language=self.language)
                self.assertEqual(result.total, 0)
                self.assertEqual(result.results, [])

    def test_the_en_scan_never_descends_into_language_subfolders(self):
        """ACC-014 unit pin per domain: iter_<d>_paths() is the sharded listing of its own language directory only
        (feat-245: the EN scan is re-rooted at ``docs/{type}/en/`` and never sees a variant file)."""
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                _doc_id, en_file, variant_file = self.seed(spec)
                self.assertEqual(spec.iter_paths(), [en_file])
                self.assertEqual(spec.iter_paths(self.language), [variant_file])


class TestAcc006WriteToolsAllDomains(_TempDocsMixin):
    """ACC-006 generalized: each of the five generic write tools acts on the variant only."""

    def _seed(self, spec: DomainSpec) -> tuple[str, Path, Path]:
        spec.reset_cache()
        return self.seed(spec)

    def test_update_edit_set_status_set_classification_leave_en_untouched(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, en_file, variant_file = self._seed(spec)
                en_bytes = en_file.read_bytes()
                variant_before = variant_file.read_bytes()
                title_line = self.variant_body(spec).split("\n", 1)[0]

                # update (whole body) -- retitles the variant
                new_body = self.variant_body(spec).replace(title_line, f"{title_line} (v2)", 1)
                result = update(id=doc_id, type=spec.d, content=new_body, language=self.language)
                self.assertFalse(isinstance(result, (ParseFailureResult, ValidateResult)), result)
                self.assertEqual(en_file.read_bytes(), en_bytes)
                self.assertIn("(v2)", variant_file.read_text(encoding="utf-8"))

                # edit -- surgical replacement in the variant
                result = edit(id=doc_id, type=spec.d, old_str="(v2)", new_str="(v3)", language=self.language)
                self.assertFalse(isinstance(result, (ParseFailureResult, ValidateResult)), result)
                self.assertEqual(en_file.read_bytes(), en_bytes)
                self.assertIn("(v3)", variant_file.read_text(encoding="utf-8"))
                self.assertNotIn("(v2)", variant_file.read_text(encoding="utf-8"))

                # set_status -- to another allowed value (the variant's own status is its create
                # status; feat-108-fsm Phase 110: a transition the domain's machine allows from it)
                target = _set_status_target(spec)
                result = set_status(id=doc_id, type=spec.d, status=target, language=self.language)
                self.assertEqual(result.status, target)
                self.assertEqual(en_file.read_bytes(), en_bytes)
                self.assertIn(f"status: {target}", variant_file.read_text(encoding="utf-8").split("---\n")[1])

                # set_classification
                result = set_classification(id=doc_id, type=spec.d, classification="internal", language=self.language)
                self.assertEqual(result.classification, "internal")
                self.assertEqual(en_file.read_bytes(), en_bytes)
                self.assertIn("classification: internal", variant_file.read_text(encoding="utf-8").split("---\n")[1])

                self.assertNotEqual(variant_file.read_bytes(), variant_before)

    def test_delete_removes_the_variant_only_and_en_stays_readable(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, en_file, variant_file = self._seed(spec)
                en_bytes = en_file.read_bytes()
                spec.fn("get")(doc_id, language=self.language)  # warm both cache entries
                spec.fn("get")(doc_id)

                deleted = delete(id=doc_id, type=spec.d, language=self.language)

                self.assertEqual(Path(deleted), variant_file.resolve())
                self.assertFalse(variant_file.exists())
                self.assertEqual(en_file.read_bytes(), en_bytes)
                self.assertEqual(spec.fn("get")(doc_id).frontmatter.id, doc_id)
                with self.assertRaises(spec.not_found_error()):
                    spec.fn("get")(doc_id, language=self.language)

    def test_default_language_tools_still_act_on_en_only(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, en_file, variant_file = self._seed(spec)
                variant_bytes = variant_file.read_bytes()
                set_classification(id=doc_id, type=spec.d, classification="public")
                self.assertIn("classification: public", en_file.read_text(encoding="utf-8").split("---\n")[1])
                self.assertEqual(variant_file.read_bytes(), variant_bytes)

    def test_write_to_an_absent_variant_raises_not_found_even_if_en_exists(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                created = spec.fn("create")(spec.en_body())
                with self.assertRaises(spec.not_found_error()):
                    set_classification(id=created.id, type=spec.d, classification="x", language=self.language)
                with self.assertRaises(spec.not_found_error()):
                    delete(id=created.id, type=spec.d, language=self.language)

    def test_translated_headings_are_accepted_by_update_but_not_en_validation(self):
        """The write side validates through the language's table: a variant body is valid for its own language only."""
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, _en_file, _variant_file = self._seed(spec)
                rejected = update(id=doc_id, type=spec.d, content=self.variant_body(spec))  # EN: translated headings
                self.assertIsInstance(rejected, ValidateResult)
                self.assertFalse(rejected.valid)


class TestAcc013GuardBeforeFilesystemAllDomains(_TempDocsMixin):
    """ACC-013 + guard-before-IO ordering: bad/unusable language is rejected before any filesystem access."""

    _BAD = ("", "d", "de3", "DE", "de x", "../../etc", "de/x", "/abs")

    def _trap(self, spec: DomainSpec) -> list[Any]:
        """Patchers that fail the test if any first-filesystem-access seam of get/list/create is reached."""
        boom = AssertionError("must not run: language guard comes before any filesystem access")
        targets = [
            f"biz.dfch.specmgr.{spec.d}.tools.get_{spec.d}.load_by_id",
            f"biz.dfch.specmgr.{spec.d}.tools.list_{spec.d}.iter_{spec.d}_paths",
            f"biz.dfch.specmgr.{spec.d}.tools.create_{spec.d}.find_{spec.d}_path",
            f"biz.dfch.specmgr.{spec.d}.tools.create_{spec.d}.ensure_{spec.d}_base_dir",
            f"biz.dfch.specmgr.{spec.d}.tools.create_{spec.d}.write_{spec.d}_file",
        ]
        return [mock.patch(t, side_effect=boom) for t in targets]

    def test_bad_language_is_rejected_by_get_list_create(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                with ExitStack() as stack:
                    for patcher in self._trap(spec):
                        stack.enter_context(patcher)
                    for value in self._BAD:
                        with self.subTest(domain=spec.d, value=value):
                            with self.assertRaises(ValueError) as ctx:
                                spec.fn("get")(_MISSING_UUID, language=value)
                            self.assertIn(repr(value), str(ctx.exception))
                            with self.assertRaises(ValueError) as ctx:
                                spec.fn("list")(language=value)
                            self.assertIn(repr(value), str(ctx.exception))
                            with self.assertRaises(ValueError) as ctx:
                                spec.fn("create")(spec.en_body(), language=value, id=_MISSING_UUID)
                            self.assertIn(repr(value), str(ctx.exception))
                self.assertFalse((self.docs_root / spec.d).exists(), "a rejected call must not create anything")

    def test_unusable_language_is_rejected_with_the_table_error(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                with ExitStack() as stack:
                    for patcher in self._trap(spec):
                        stack.enter_context(patcher)
                    for call in (
                        lambda: spec.fn("get")(_MISSING_UUID, language="zz"),
                        lambda: spec.fn("list")(language="zz"),
                        lambda: spec.fn("create")(spec.en_body(), language="zz", id=_MISSING_UUID),
                    ):
                        with self.assertRaises(ValueError) as ctx:
                            call()
                        self.assertIn("'zz'", str(ctx.exception))
                        self.assertIn("no heading-mapping table", str(ctx.exception))
                self.assertFalse((self.docs_root / spec.d).exists())

    def test_bad_language_wins_over_an_absent_id(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                with self.assertRaises(ValueError) as ctx:
                    spec.fn("get")(_MISSING_UUID, language="../../etc")
                self.assertIn("'../../etc'", str(ctx.exception))

    def test_generic_tools_reject_a_bad_language_for_every_aware_domain(self):
        for spec in SPECS:
            for name, call in (
                ("update", lambda s=spec: update(id=_MISSING_UUID, type=s.d, content="# T\n", language="../../etc")),
                ("edit", lambda s=spec: edit(id=_MISSING_UUID, type=s.d, old_str="a", new_str="b", language="de/x")),
                ("set_status", lambda s=spec: set_status(id=_MISSING_UUID, type=s.d, status="x", language="DE")),
                (
                    "set_classification",
                    lambda s=spec: set_classification(id=_MISSING_UUID, type=s.d, classification="x", language=""),
                ),
                ("delete", lambda s=spec: delete(id=_MISSING_UUID, type=s.d, language="d")),
            ):
                with self.subTest(domain=spec.d, tool=name):
                    with self.assertRaises(ValueError):
                        call()
            self.assertFalse((self.docs_root / spec.d).exists())


class TestParseFailureByteIdentityAllDomains(_TempDocsMixin):
    """get_<d>'s ParseFailureResult.error is byte-identical to list_<d>'s failed row for a broken variant."""

    def test_broken_variant(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, en_file, variant_file = self.seed(spec)
                variant_file.write_text(
                    variant_file.read_text(encoding="utf-8") + "\n## BROKEN-HEADING\n\ntext\n", encoding="utf-8"
                )
                spec.reset_cache()

                failure = spec.fn("get")(doc_id, language=self.language)
                rows = spec.fn("list")(language=self.language)
                row = rows.results[0]

                self.assertIsInstance(failure, ParseFailureResult)
                self.assertEqual(failure.error, row.error)
                self.assertEqual(failure.path, row.path)
                self.assertEqual(failure.id, doc_id)
                self.assertEqual(row.title, "<failed to parse>")
                self.assertEqual(rows.error_count, 1)
                # the raw=True channel also returns the result, never a broken document's text
                self.assertIsInstance(spec.fn("get")(doc_id, raw=True, language=self.language), ParseFailureResult)
                # EN is unaffected by the broken variant
                self.assertEqual(spec.fn("get")(doc_id).frontmatter.id, doc_id)
                self.assertEqual(spec.fn("list")().error_count, 0)


class TestCreateVariantContractAllDomains(_TempDocsMixin):
    """create_<d> variant mode: id required/forbidden, EN source required, never overwritten, per-language lock."""

    def test_id_is_required_for_a_variant_and_forbidden_for_en(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                with self.assertRaises(ValueError) as ctx:
                    spec.fn("create")(self.variant_body(spec), language=self.language)
                self.assertIn("id is required", str(ctx.exception))
                with self.assertRaises(ValueError) as ctx:
                    spec.fn("create")(spec.en_body(), id=_MISSING_UUID)
                self.assertIn("can only be given together with a non-default language", str(ctx.exception))
                with self.assertRaises(ValueError):
                    spec.fn("create")(self.variant_body(spec), language=self.language, id="../../etc")
                self.assertFalse((self.docs_root / spec.d).exists())

    def test_en_source_is_required(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                with self.assertRaises(spec.not_found_error()) as ctx:
                    spec.fn("create")(self.variant_body(spec), language=self.language, id=_MISSING_UUID)
                self.assertIn("requires its 'en' source", str(ctx.exception))
                self.assertFalse((self.docs_root / spec.d / self.language).exists())

    def test_existing_variant_is_never_overwritten(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, variant_file = self.seed(spec)
                before = variant_file.read_bytes()
                with self.assertRaises(FileExistsError):
                    spec.fn("create")(self.variant_body(spec), language=self.language, id=doc_id)
                self.assertEqual(variant_file.read_bytes(), before)

    def test_invalid_variant_content_is_a_non_raising_validate_result_and_writes_nothing(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                created = spec.fn("create")(spec.en_body())
                # EN headings are canonical, so the *translated* body is invalid for EN but a broken body is invalid
                # for the variant language too.
                result = spec.fn("create")("# only a title\n", language=self.language, id=created.id)
                self.assertIsInstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertFalse((self.docs_root / spec.d / self.language).exists())

    def test_en_create_is_unchanged_fresh_id_sharded_file(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                created = spec.fn("create")(spec.en_body())
                files = list((self.docs_root / spec.d).rglob("*.md"))
                self.assertEqual(len(files), 1)
                # REQ-002 (feat-245): the file name carries no type prefix, and the EN document is sharded.
                self.assertTrue(files[0].name.startswith(f"{created.id}-"))
                self.assertEqual(files[0].parent.name, created.id[:2])
                self.assertEqual(created.status, spec.status)
                self.assertFalse((self.docs_root / spec.d / self.language).exists())

    def test_variant_basename_is_the_en_basename_even_for_a_retitled_translation(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, en_file, variant_file = self.seed(spec)
                self.assertEqual(variant_file.name, en_file.name)
                self.assertTrue(variant_file.is_file())


class TestLockKeysArePerLanguageAllDomains(unittest.TestCase):
    """Each language of an id has its own lock key (language-independent: runs once, not per variant language)."""

    def test_lock_keys_are_per_language(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                self.assertEqual(spec.lock_key(_MISSING_UUID), _MISSING_UUID)
                self.assertEqual(spec.lock_key(_MISSING_UUID, "en"), _MISSING_UUID)
                self.assertEqual(spec.lock_key(_MISSING_UUID, None), _MISSING_UUID)
                self.assertEqual(spec.lock_key(_MISSING_UUID, "de"), f"{_MISSING_UUID}/de")
                self.assertNotEqual(spec.lock_key(_MISSING_UUID, "de"), spec.lock_key(_MISSING_UUID, "fr"))


class TestParseToolPathDerivedLanguageAllDomains(_TempDocsMixin):
    """parse_<d> derives the language from the file position (no language parameter)."""

    def test_variant_path_applies_the_table_and_flat_path_does_not(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                _doc_id, en_file, variant_file = self.seed(spec)
                self.assertNotIn("language", _params(spec.fn("parse")))
                en = spec.fn("parse")(str(en_file))
                variant = spec.fn("parse")(str(variant_file))
                self.assertEqual(en.body, variant.body)
                # a translated body outside any language directory is parsed canonical -> a structural failure
                stray = self.docs_root / f"stray-{spec.d}.md"
                stray.write_text(variant_file.read_text(encoding="utf-8"), encoding="utf-8")
                self.assertIsInstance(spec.fn("parse")(str(stray)), ValidateResult)


class TestParseToolTablelessLanguageAllDomains(_TempDocsMixin):
    """parse_<d> of a file under a language directory without a table raises the loader error (language-independent:
    runs once, not per variant language)."""

    def test_tableless_language_directory_raises_the_loader_error(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                zz_dir = self.docs_root / spec.d / "zz"
                zz_dir.mkdir(parents=True)
                (zz_dir / "x.md").write_text(spec.example_text(), encoding="utf-8")
                with self.assertRaises(ValueError) as ctx:
                    spec.fn("parse")(str(zz_dir / "x.md"))
                self.assertIn("no heading-mapping table", str(ctx.exception))


class TestDocCacheGeneralizationAllDomains(_TempDocsMixin):
    """Task 125.120: the DocCache path-keying analysis generalizes -- no per-domain collision, no cache code change.

    A cache *hit* is observable as "no ``parse_<d>`` call": the cache's ``parse_fn`` is only invoked on a miss, so
    counting the domain's own ``parse_<d>`` calls pins which reads were served from which path-keyed entry.
    """

    @staticmethod
    def _parse_counter(spec: DomainSpec) -> Any:
        real = getattr(spec.module("tools._cache"), f"parse_{spec.d}")
        return mock.patch(f"biz.dfch.specmgr.{spec.d}.tools._cache.parse_{spec.d}", wraps=real)

    def _seed_retitled(self, spec: DomainSpec) -> tuple[str, Path, Path, str, str]:
        """Seed EN + the variant and retitle the variant, so the two languages' cached documents visibly differ."""
        spec.reset_cache()
        doc_id, en_file, variant_file = self.seed(spec)
        variant_title = self.variant_body(spec).split("\n", 1)[0]
        result = update(
            id=doc_id,
            type=spec.d,
            content=self.variant_body(spec).replace(variant_title, f"{variant_title} (variant)", 1),
            language=self.language,
        )
        assert not isinstance(result, (ParseFailureResult, ValidateResult)), result
        en_text = spec.read(en_file).body.text
        return doc_id, en_file, variant_file, en_text, spec.read(variant_file).body.text

    def test_en_and_variant_are_independent_entries_and_never_leak(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, en_file, variant_file, en_text, variant_text = self._seed_retitled(spec)
                self.assertNotEqual(en_text, variant_text)
                self.assertTrue(variant_text.endswith("(variant)"))
                with self._parse_counter(spec) as parse_calls:
                    # interleaved reads, direct and through the tools: every one a cache hit on its own path's entry
                    for _ in range(2):
                        self.assertEqual(spec.read(en_file).body.text, en_text)
                        self.assertEqual(spec.read(variant_file).body.text, variant_text)
                        self.assertEqual(spec.fn("get")(doc_id).body.text, en_text)
                        self.assertEqual(spec.fn("get")(doc_id, language=self.language).body.text, variant_text)
                    self.assertEqual(parse_calls.call_count, 0)

    def test_writing_one_language_leaves_the_other_cache_entry_untouched(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, en_file, variant_file, en_text, variant_text = self._seed_retitled(spec)
                with self._parse_counter(spec) as parse_calls:
                    set_classification(id=doc_id, type=spec.d, classification="internal", language=self.language)
                    self.assertEqual(parse_calls.call_count, 1)  # the variant write's own cache warm, nothing else
                    parse_calls.reset_mock()
                    self.assertEqual(spec.read(en_file).body.text, en_text)  # EN entry intact: a hit, no re-parse
                    self.assertIsNone(spec.read(en_file).frontmatter.classification)
                    self.assertEqual(spec.read(variant_file).frontmatter.classification, "internal")
                    self.assertEqual(spec.read(variant_file).body.text, variant_text)
                    self.assertEqual(parse_calls.call_count, 0)

                    set_classification(id=doc_id, type=spec.d, classification="public")
                    self.assertEqual(parse_calls.call_count, 1)  # the EN write's own cache warm
                    parse_calls.reset_mock()
                    self.assertEqual(spec.read(variant_file).frontmatter.classification, "internal")  # and vice versa
                    self.assertEqual(spec.read(en_file).frontmatter.classification, "public")
                    self.assertEqual(parse_calls.call_count, 0)

    def test_listing_one_language_does_not_evict_the_others(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                _doc_id, en_file, variant_file, en_text, variant_text = self._seed_retitled(spec)
                with self._parse_counter(spec) as parse_calls:
                    spec.fn("list")(language=self.language)
                    self.assertEqual(spec.read(en_file).body.text, en_text)
                    spec.fn("list")()
                    self.assertEqual(spec.read(variant_file).body.text, variant_text)
                    self.assertEqual(parse_calls.call_count, 0)

    def test_delete_of_the_variant_leaves_en_cached_and_readable(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                doc_id, en_file, variant_file, en_text, _variant_text = self._seed_retitled(spec)
                delete(id=doc_id, type=spec.d, language=self.language)
                with self._parse_counter(spec) as parse_calls:
                    self.assertEqual(spec.read(en_file).body.text, en_text)
                    self.assertEqual(spec.fn("get")(doc_id).body.text, en_text)
                    self.assertEqual(parse_calls.call_count, 0)
                with self.assertRaises(FileNotFoundError):
                    spec.read(variant_file)


class TestPrbProblemStatementExemption(_TempDocsMixin):
    """Task 125.120 / Task 100.150 resolution (b): ``prb``'s ``problem_statement`` stays canonical English in every
    language -- the unchanged validator accepts the English template sentence in a variant and rejects a
    translated one (the exemption is enforced, not silently loosened)."""

    #: The problem statement translated into each variant language (a hand translation is fine here: it is prose, not
    #: a heading, and must be REJECTED).
    _TRANSLATED_STATEMENTS = {
        "de": (
            "Der fehlende Rollback-Schritt verursacht halb migrierte Widgets, "
            "für die Bereitschaftsingenieure, weil der Aufruf zur Abmeldung manchmal fehlschlägt."
        ),
        "fr": (
            "L'étape de retour arrière manquante provoque des widgets à moitié migrés, "
            "pour les ingénieurs d'astreinte, parce que l'appel de désinscription échoue parfois."
        ),
    }

    def setUp(self) -> None:
        super().setUp()
        self.spec = SPECS_BY_NAME["prb"]
        self.en_body = self.spec.en_body()
        self.statement = _lead_paragraph(self.en_body)
        self.translated_statement = self._TRANSLATED_STATEMENTS[self.language]

    def test_the_canonical_english_sentence_is_kept_in_a_variant_and_validates(self):
        variant_body = self.variant_body(self.spec)
        self.assertIn(self.statement, variant_body)  # the translator-equivalent step left it untouched
        document = self.spec.parse()(
            f"---\nid: {_MISSING_UUID}\ntype: prb\nstatus: draft\ncreated: '2026-01-01T00:00:00.000Z'\n"
            f"updated: '2026-01-01T00:00:00.000Z'\nversion: 1.0.0\n---\n{variant_body}",
            language=self.language,
        )
        self.assertEqual(document.body.problem_statement.text, " ".join(self.statement.split()))

    def test_a_variant_with_the_english_sentence_can_be_created(self):
        created = self.spec.fn("create")(self.en_body)
        variant = self.spec.fn("create")(self.variant_body(self.spec), language=self.language, id=created.id)
        self.assertNotIsInstance(variant, ValidateResult)
        self.assertEqual(variant.id, created.id)

    def test_a_translated_problem_statement_is_rejected_by_the_unchanged_validator(self):
        created = self.spec.fn("create")(self.en_body)
        translated = self.variant_body(self.spec).replace(self.statement, self.translated_statement, 1)
        self.assertIn(self.translated_statement, translated)

        result = self.spec.fn("create")(translated, language=self.language, id=created.id)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertIn("problem_statement must match the template", result.errors[0].message)
        self.assertFalse((self.docs_root / "prb" / self.language).exists())

    def test_the_same_translated_sentence_is_rejected_identically_in_en_and_via_update(self):
        created = self.spec.fn("create")(self.en_body)
        variant = self.spec.fn("create")(self.variant_body(self.spec), language=self.language, id=created.id)
        translated = self.variant_body(self.spec).replace(self.statement, self.translated_statement, 1)
        result = update(id=variant.id, type="prb", content=translated, language=self.language)
        self.assertIsInstance(result, ValidateResult)
        self.assertIn("problem_statement must match the template", result.errors[0].message)
        # the validator itself is language-agnostic: the very same text is rejected for an EN parse of EN headings
        en_translated = self.en_body.replace(self.statement, self.translated_statement, 1)
        en_result = update(id=created.id, type="prb", content=en_translated)
        self.assertIsInstance(en_result, ValidateResult)
        self.assertIn("problem_statement must match the template", en_result.errors[0].message)

    def test_no_other_domain_has_a_regex_locked_prose_field_that_a_translated_body_would_trip(self):
        """Every other domain's translated example validates unchanged (Task 100.150 inventory: 'none found')."""
        for spec in SPECS:
            if spec.d == "prb":
                continue
            with self.subTest(domain=spec.d):
                self.assertEqual(
                    spec.parse()(translate(spec.example_text(), self.language), language=self.language),
                    spec.parse()(spec.example_text()),
                )


class TestListLanguagesAllDomains(_TempDocsMixin):
    """REQ-012 per domain: ``list_languages`` reports EN first and the variant language, both parseable."""

    def test_list_languages_reports_en_and_the_variant(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, _variant_file = self.seed(spec)

                result = list_languages(type=spec.d, id=doc_id)

                self.assertEqual(result.languages, ["en", self.language])
                self.assertTrue(all(entry.parseable for entry in result.entries))

    def test_a_deleted_variant_is_no_longer_reported(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                doc_id, _en_file, _variant_file = self.seed(spec)
                delete(id=doc_id, type=spec.d, language=self.language)

                self.assertEqual(list_languages(type=spec.d, id=doc_id).languages, ["en"])


# --------------------------------------------------------------------------------------------------
# fr: the same classes in the second shipped language (feat-298 Task 120.100, ACC-002)
# --------------------------------------------------------------------------------------------------
#
# Each subclass reruns every test of its ``de`` base class with ``language = "fr"``: the French bodies are built by
# reverse-mapping ``fr.json`` (``translate``), never from hard-coded French headings.


class TestAcc001PathResolutionAllDomainsFr(TestAcc001PathResolutionAllDomains):
    language = "fr"


class TestAcc004Acc011HeadingTableCoversEveryDomainFr(TestAcc004Acc011HeadingTableCoversEveryDomain):
    language = "fr"


class TestAcc012ClosedVocabularyStaysCanonicalFr(TestAcc012ClosedVocabularyStaysCanonical):
    language = "fr"


class TestAcc007ListAllDomainsFr(TestAcc007ListAllDomains):
    language = "fr"


class TestAcc006WriteToolsAllDomainsFr(TestAcc006WriteToolsAllDomains):
    language = "fr"


class TestParseFailureByteIdentityAllDomainsFr(TestParseFailureByteIdentityAllDomains):
    language = "fr"


class TestCreateVariantContractAllDomainsFr(TestCreateVariantContractAllDomains):
    language = "fr"


class TestParseToolPathDerivedLanguageAllDomainsFr(TestParseToolPathDerivedLanguageAllDomains):
    language = "fr"


class TestListLanguagesAllDomainsFr(TestListLanguagesAllDomains):
    language = "fr"


class TestVariantExistsGuardIsByIdAllDomainsFr(TestVariantExistsGuardIsByIdAllDomains):
    language = "fr"


class TestTitleEqualToTableKeyIsNeverMappedFr(TestTitleEqualToTableKeyIsNeverMapped):
    language = "fr"


class TestDocCacheGeneralizationAllDomainsFr(TestDocCacheGeneralizationAllDomains):
    language = "fr"


class TestPrbProblemStatementExemptionFr(TestPrbProblemStatementExemption):
    language = "fr"


#: The classes of this module that carry the default ``language = "de"`` but are language-independent: they test
#: rejected or table-less languages, so they run once and have no ``...Fr`` subclass. Every other test class with a
#: ``language`` attribute must run in every language of ``VARIANT_LANGUAGES`` (``TestVariantLanguagesAreCovered``).
_LANGUAGE_INDEPENDENT_CLASSES = frozenset(
    {
        "TestAcc013GuardBeforeFilesystemAllDomains",
        "TestLockKeysArePerLanguageAllDomains",
        "TestParseToolTablelessLanguageAllDomains",
    }
)


class TestVariantLanguagesAreCovered(unittest.TestCase):
    """Every language of ``VARIANT_LANGUAGES`` has a shipped table and a run of every parametrized class.

    The parametrized classes are discovered, not listed: every ``TestCase`` class of this module whose ``language``
    is the default ``de`` (and that is not in ``_LANGUAGE_INDEPENDENT_CLASSES``) must have a subclass in this module
    for each other variant language, so a new parametrized class without its ``...Fr`` subclass fails here.
    """

    @staticmethod
    def _module_test_classes() -> list[type[unittest.TestCase]]:
        result = [
            value
            for value in globals().values()
            if isinstance(value, type)
            and issubclass(value, unittest.TestCase)
            and value.__module__ == __name__
            and not value.__name__.startswith("_")
        ]
        return result

    def test_every_parametrized_class_runs_in_every_variant_language(self):
        module_classes = self._module_test_classes()
        bases = [
            cls
            for cls in module_classes
            if getattr(cls, "language", None) == VARIANT_LANGUAGES[0]
            and cls.__name__ not in _LANGUAGE_INDEPENDENT_CLASSES
        ]
        self.assertGreaterEqual(len(bases), 13)  # the discovery found the parametrized classes at all
        for base in bases:
            with self.subTest(base=base.__name__):
                languages = sorted(cls.language for cls in module_classes if issubclass(cls, base))
                self.assertEqual(languages, sorted(VARIANT_LANGUAGES))
        for language in VARIANT_LANGUAGES:
            self.assertTrue(load_heading_table(language))

    def test_the_language_independent_classes_exist_and_have_no_variant_subclass(self):
        module_classes = {cls.__name__: cls for cls in self._module_test_classes()}
        for name in sorted(_LANGUAGE_INDEPENDENT_CLASSES):
            with self.subTest(cls=name):
                self.assertIn(name, module_classes)
                base = module_classes[name]
                self.assertEqual([cls for cls in module_classes.values() if issubclass(cls, base)], [base])


# --------------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------------

SPECS_BY_NAME = {s.d: s for s in SPECS}


def _lead_paragraph(body: str) -> str:
    """The prb ``problem_statement`` lead paragraph: the first non-comment paragraph after the H1."""
    blocks = [b for b in body.split("\n\n") if b.strip()]
    for block in blocks[1:]:
        if not block.startswith("<!--") and not block.startswith("#"):
            return block.rstrip("\n")
    raise AssertionError("no lead paragraph found")


def _set_status_target(spec: DomainSpec) -> str:
    """The alphabetically-first LEGAL transition from the variant's create status -- the ACC-006
    write row's target. Since feat-108-fsm Phase 120 every whole-body domain's own state machine
    is landed and enforced, the target is derived from the central aggregation's own table for
    the spec's domain: ``sorted(_STATUS_TRANSITIONS_BY_TYPE[spec.d][spec.status])[0]``
    (feat-197's ACC-006 row now targets a machine-legal transition for every domain -- this
    replaced the old full-vocabulary alphabetical pick and the ``req``-only override)."""
    result = sorted(_STATUS_TRANSITIONS_BY_TYPE[spec.d][spec.status])[0]
    return result


def _params(fn: Callable[..., Any]) -> set[str]:
    return set(inspect.signature(fn).parameters)


if __name__ == "__main__":
    unittest.main()
