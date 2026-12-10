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

"""French typography and English-heading-left tests (feat-298 Task 120.120, ACC-005, ACC-006).

Heading lookup is an exact match on the stripped heading text (REQ-003, no lookup change). ``fr.json`` uses a normal
space (U+0020) before ``?``, the ASCII apostrophe (U+0027) in an elision, and NFC accented letters, so:

- a PRB French variant whose question headings use a normal space before ``?`` parses (ACC-005);
- each of these spellings is not mapped, reaches the parser untranslated, and the variant fails to parse --
  ``get_<d>(language="fr")`` returns a ``ParseFailureResult`` (the error text is not pinned): U+00A0 or U+202F before
  ``?`` in a PRB question heading, U+2019 instead of U+0027 in an elision, and an accented heading written without its
  accent or in NFD (ACC-005 (a)-(d));
- every ``fr.json`` key is in sentence case and keeps the accent of an accented capital (REQ-003; feat-298 Task
  140.170);
- a French variant that keeps one heading in English parses to the same document as the same case does for ``de``,
  including an identity-entry heading (a ``fr.json`` key equal to its canonical heading) (ACC-006).

Every heading is selected from ``fr.json`` (by its canonical value, or by searching its keys for ``'``/an accented
letter), never from a hard-coded French string, so a corrected table term needs no test change. A negative case uses a
MANDATORY heading (the variant fails to parse without that section) for the elision and accent cases; the PRB question
sections are optional, so their precondition is that an unknown heading in their position fails while the canonical
English one parses. Either way an unmapped heading cannot pass for the wrong reason.
"""

from __future__ import annotations

import re
import unicodedata
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any

from biz.dfch.specmgr.general.models import ParseFailureResult, ValidateResult
from biz.dfch.specmgr.general.models.heading_table import load_heading_table

from .test_i18n_all_domains import SPECS, SPECS_BY_NAME, DomainSpec, _TempDocsMixin

_FR = "fr"
_NBSP = "\u00a0"
_NNBSP = "\u202f"
_ASCII_APOSTROPHE = "'"
_TYPOGRAPHIC_APOSTROPHE = "\u2019"
_HEADING = re.compile(r"^(#{1,6}) (.*)$")


def _fr_table() -> dict[str, str]:
    return load_heading_table(_FR)


def _parse_body(spec: DomainSpec) -> Callable[..., Any]:
    return getattr(spec.models(), f"parse_{spec.d}_body")


def _heading_lines(body: str, text: str) -> list[int]:
    """The indexes of the heading lines of ``body`` whose text is exactly ``text``."""
    result = []
    for index, line in enumerate(body.split("\n")):
        match = _HEADING.match(line)
        if match and match.group(2) == text:
            result.append(index)
    return result


def _rename_heading(body: str, old: str, new: str) -> str:
    """Rewrite every heading line of ``body`` whose text is ``old`` to the text ``new`` (same level)."""
    lines = body.split("\n")
    indexes = _heading_lines(body, old)
    assert indexes, f"heading {old!r} not in the body"
    for index in indexes:
        hashes = _HEADING.match(lines[index]).group(1)
        lines[index] = f"{hashes} {new}"
    result = "\n".join(lines)
    return result


def _drop_section(body: str, heading: str) -> str:
    """Remove every section headed ``heading``: the heading line through the line before the next heading of the same
    or a higher level."""
    lines = body.split("\n")
    out: list[str] = []
    skip_level: int | None = None
    for line in lines:
        match = _HEADING.match(line)
        if match:
            level = len(match.group(1))
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and match.group(2) == heading:
                skip_level = level
                continue
        if skip_level is None:
            out.append(line)
    result = "\n".join(out)
    return result


def _parses(spec: DomainSpec, body: str) -> bool:
    try:
        _parse_body(spec)(body, language=_FR)
    except (AssertionError, ValueError):
        return False
    return True


def _is_mandatory(spec: DomainSpec, key: str) -> bool:
    """True when the French variant of ``spec`` holds heading ``key`` and fails to parse without that section."""
    body = spec.variant_body(_FR)
    result = bool(_heading_lines(body, key)) and _parses(spec, body) and not _parses(spec, _drop_section(body, key))
    return result


def _first_mandatory(predicate: Callable[[str], bool]) -> tuple[DomainSpec, str]:
    """The first ``(domain, fr.json key)`` whose key satisfies ``predicate`` and heads a mandatory section."""
    for key in sorted(_fr_table()):
        if not predicate(key):
            continue
        for spec in SPECS:
            if _is_mandatory(spec, key):
                return spec, key
    raise AssertionError("no mandatory heading in fr.json satisfies the predicate")


def _strip_accents(text: str) -> str:
    result = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return result


def _has_accent(key: str) -> bool:
    return _strip_accents(key) != key


def _starts_with_accented_capital(key: str) -> bool:
    return key[0].isupper() and _has_accent(key[0])


def _prb_question_keys() -> list[str]:
    """The ``fr.json`` keys of the PRB 5W2H question headings: the canonical headings that end in ``?``."""
    result = sorted(key for key, canonical in _fr_table().items() if canonical.endswith("?"))
    return result


class _FrVariantMixin(_TempDocsMixin):
    """Seed EN + a valid French variant, then rewrite one heading of the French file on disk."""

    language = _FR

    def broken_variant(self, spec: DomainSpec, key: str, spelling: str) -> Any:
        """Seed EN + the French variant, write heading ``key`` as ``spelling`` and return ``get_<d>(language="fr")``."""
        spec.reset_cache()
        doc_id, _en_file, fr_file = self.seed(spec)
        self.assertNotIsInstance(spec.fn("get")(doc_id, language=_FR), ParseFailureResult)  # the control parses
        self.assertNotEqual(spelling, key)
        self.assertNotIn(spelling, _fr_table())  # the spelling is not mapped
        _rewrite_body(fr_file, lambda body: _rename_heading(body, key, spelling))
        spec.reset_cache()
        result = spec.fn("get")(doc_id, language=_FR)
        return result


def _rewrite_body(path: Path, transform: Callable[[str], str]) -> None:
    text = path.read_text(encoding="utf-8")
    _empty, frontmatter_block, body = text.split("---\n", 2)
    path.write_text(f"---\n{frontmatter_block}---\n{transform(body)}", encoding="utf-8")


class TestPrbQuestionMarkSpacing(_FrVariantMixin):
    """ACC-005: the normal space before ``?`` maps; U+00A0 and U+202F do not (a) (b)."""

    def setUp(self) -> None:
        super().setUp()
        self.spec = SPECS_BY_NAME["prb"]
        self.keys = _prb_question_keys()

    def test_the_table_writes_a_normal_space_before_every_question_mark(self):
        self.assertEqual(len(self.keys), 7)
        for key in self.keys:
            with self.subTest(key=key):
                self.assertTrue(key.endswith(" ?"), key)
                self.assertNotIn(_NBSP, key)
                self.assertNotIn(_NNBSP, key)

    def test_an_unknown_spelling_of_a_question_heading_breaks_the_parse(self):
        """The precondition of the negative cases. The PRB question sections are optional (a variant without one
        parses), but a heading that is not mapped is not ignored: the parser rejects an unknown heading in that
        position, while the canonical English heading there parses."""
        body = self.spec.variant_body(_FR)
        for key in self.keys:
            with self.subTest(key=key):
                self.assertTrue(_heading_lines(body, key), key)
                self.assertTrue(_parses(self.spec, _rename_heading(body, key, _fr_table()[key])))
                self.assertFalse(_parses(self.spec, _rename_heading(body, key, f"{key} (unknown)")))

    def test_a_variant_with_normal_spaces_before_question_marks_parses(self):
        self.spec.reset_cache()
        doc_id, _en_file, fr_file = self.seed(self.spec)
        text = fr_file.read_text(encoding="utf-8")
        for key in self.keys:
            self.assertIn(f"### {key}\n", text)

        document = self.spec.fn("get")(doc_id, language=_FR)

        self.assertNotIsInstance(document, ParseFailureResult)
        self.assertEqual(document.body, self.spec.fn("get")(doc_id).body)

    def test_a_no_break_space_before_the_question_mark_is_not_mapped(self):
        for space in (_NBSP, _NNBSP):
            for key in self.keys:
                with self.subTest(space=f"U+{ord(space):04X}", key=key):
                    spelling = key[: -len(" ?")] + space + "?"
                    self.assertIsInstance(self.broken_variant(self.spec, key, spelling), ParseFailureResult)


class TestElisionApostrophe(_FrVariantMixin):
    """ACC-005 (c): a mandatory heading whose ``fr.json`` key holds an elision, written with U+2019, is not mapped."""

    def test_the_typographic_apostrophe_is_not_mapped(self):
        spec, key = _first_mandatory(lambda key: _ASCII_APOSTROPHE in key)
        self.assertNotIn(_TYPOGRAPHIC_APOSTROPHE, key)

        result = self.broken_variant(spec, key, key.replace(_ASCII_APOSTROPHE, _TYPOGRAPHIC_APOSTROPHE))

        self.assertIsInstance(result, ParseFailureResult)


class TestAccents(_FrVariantMixin):
    """ACC-005 (d): a mandatory accented heading written without its accent, or in NFD, is not mapped."""

    def _select(self) -> tuple[DomainSpec, str]:
        """Prefer a heading that starts with an accented capital (``État``-like); else any accented heading."""
        try:
            result = _first_mandatory(_starts_with_accented_capital)
        except AssertionError:
            result = _first_mandatory(_has_accent)
        return result

    def test_the_heading_without_its_accent_is_not_mapped(self):
        spec, key = self._select()
        spelling = _strip_accents(key)
        self.assertNotIn(spelling, set(_fr_table().values()))  # not a canonical heading either

        self.assertIsInstance(self.broken_variant(spec, key, spelling), ParseFailureResult)

    def test_the_heading_in_nfd_is_not_mapped(self):
        spec, key = self._select()
        self.assertEqual(unicodedata.normalize("NFC", key), key)
        spelling = unicodedata.normalize("NFD", key)

        self.assertIsInstance(self.broken_variant(spec, key, spelling), ParseFailureResult)


class TestEnglishHeadingLeftInAVariant(_TempDocsMixin):
    """ACC-006: a heading left in English parses in a ``fr`` variant exactly as in a ``de`` variant."""

    @staticmethod
    def _keep_one_heading_in_english(spec: DomainSpec, language: str) -> tuple[str, str]:
        """The variant body with its first translated (non-identity) heading reverted to English; and that heading."""
        table = load_heading_table(language)
        body = spec.variant_body(language)
        for line in body.split("\n"):
            match = _HEADING.match(line)
            if match and match.group(2) in table and table[match.group(2)] != match.group(2):
                key = match.group(2)
                return _rename_heading(body, key, table[key]), table[key]
        raise AssertionError(f"{spec.d}: no translated heading in the {language} variant")

    def test_one_english_heading_parses_to_the_en_document_in_de_and_fr(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                expected = _parse_body(spec)(spec.en_body())
                for language in ("de", _FR):
                    body, canonical = self._keep_one_heading_in_english(spec, language)
                    self.assertTrue(_heading_lines(body, canonical), canonical)
                    self.assertEqual(_parse_body(spec)(body, language=language), expected)

    def test_a_variant_with_one_english_heading_is_created_and_read(self):
        for spec in SPECS:
            with self.subTest(domain=spec.d):
                spec.reset_cache()
                created = spec.fn("create")(spec.en_body())
                assert not isinstance(created, ValidateResult), created
                body, _canonical = self._keep_one_heading_in_english(spec, _FR)

                variant = spec.fn("create")(body, language=_FR, id=created.id)

                self.assertNotIsInstance(variant, ValidateResult, variant)
                self.assertEqual(spec.fn("get")(created.id, language=_FR).body, spec.fn("get")(created.id).body)

    def test_an_identity_entry_heading_maps_to_itself(self):
        identity = sorted(key for key, canonical in _fr_table().items() if key == canonical)
        self.assertTrue(identity, "fr.json has no identity entry")
        covered = []
        for spec in SPECS:
            body = spec.variant_body(_FR)
            for key in identity:
                if not _heading_lines(body, key):
                    continue
                with self.subTest(domain=spec.d, heading=key):
                    covered.append(key)
                    self.assertEqual(_parse_body(spec)(body, language=_FR), _parse_body(spec)(spec.en_body()))
                    # a mandatory identity heading: without it the variant fails, so the heading is mandatory
                    # (lookup and pass-through are indistinguishable for an identity entry)
                    if _is_mandatory(spec, key):
                        self.assertFalse(_parses(spec, _rename_heading(body, key, f"{key} x")))
        self.assertTrue(covered, "no domain template holds an identity-entry heading")


class TestFrKeyCapitalization(unittest.TestCase):
    """REQ-003: every ``fr.json`` key is in sentence case and an accented capital keeps its accent (Task 140.170)."""

    def test_every_key_starts_with_an_upper_case_letter(self):
        offenders = sorted(key for key in _fr_table() if not key[0].isupper())
        self.assertEqual(offenders, [])

    def test_no_word_after_the_first_is_capitalized_except_an_acronym(self):
        """Sentence case: a later word (split at spaces, hyphens and apostrophes) starts lower case, unless it is an
        all-capital acronym."""
        offenders = sorted(
            key
            for key in _fr_table()
            for word in re.split(r"[\s'-]+", key)[1:]
            if word[:1].isupper() and not word.isupper()
        )
        self.assertEqual(offenders, [])

    def test_no_two_first_words_differ_only_by_accents(self):
        """A first word is spelled one way: no key starts with the unaccented (or differently accented) spelling of
        another key's first word."""
        first_words = {key.split()[0] for key in _fr_table()}
        offenders = sorted(
            (word, other)
            for word in first_words
            for other in first_words
            if word < other and _strip_accents(word) == _strip_accents(other)
        )
        self.assertEqual(offenders, [])

    def test_no_key_starts_with_an_unaccented_capital(self):
        """An accented capital keeps its accent: a first word with a bare ``E``/``A`` is flagged when the same word
        with ``É``/``À`` occurs anywhere in the table's keys."""
        words = {word.casefold() for key in _fr_table() for word in re.split(r"[\s'-]+", key) if word}
        accented = {"E": "É", "A": "À"}
        offenders = sorted(
            key
            for key in _fr_table()
            if key[0] in accented and (accented[key[0]] + key.split()[0][1:]).casefold() in words
        )
        self.assertEqual(offenders, [])
