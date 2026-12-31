# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Closed-set drift test of the packaged heading-mapping tables (feat-197-i18n Phase 150, DEC 38efdb66 item 4(c)).

The decision promised a drift test that derives the closed set of fixed-text headings from the i18n-eligible domains'
document models and asserts every language table covers *exactly* that set. ``test_heading_table.py`` derives the set
(``_derive_canonical_headings``) and pins the "no invented headings" direction; this module pins the whole
contract for **every** table file shipped under ``general/data/headings/`` (so a new ``<language>.json`` is covered
automatically, with no test change):

- the table's *values* equal the model-derived closed set exactly -- a heading added to (or removed from) a document
  model without the matching table edit fails here, naming the heading to add to (or drop from) the table;
- the values are pairwise distinct (also enforced by the loader at parse time), and the raw file has no duplicate key
  (``json.loads`` silently keeps the last of two duplicate keys, so one key used for two canonical headings would only
  surface as a MISSING heading; the raw check names the key and every canonical heading mapped to it);
- an identity entry (a translated heading spelled exactly like its canonical heading, e.g. ``"Description":
  "Description"``) is allowed -- it is a no-op at lookup -- but a key equal to a *different* canonical heading is not;
- every key is in Unicode NFC and contains none of U+00A0 (no-break space), U+202F (narrow no-break space) or U+2019
  (typographic apostrophe): lookup is an exact match, so the table spells headings with a normal space and the ASCII
  apostrophe (feat-298, REQ-003/REQ-007);
- a language may add key rules of its own (``_LANGUAGE_FORBIDDEN_KEY_CHARACTERS``, checked by
  ``language_key_failures``): a ``de.json`` key contains neither U+00DF (sharp s) nor U+1E9E (capital sharp s), since
  German headings are spelled with "ss" (feat-349, REQ-002);
- data-carrying heading patterns (``Option {N}:``, ``Step {N}:``, ``AC-{NNN} ({Method}):``, ``Extension {N}.``,
  ``Probability {1..5}``/``Impact {1..5}``, timestamp-led update entries, the ``sysrs`` H1 prefix) have no entry --
  neither as a key nor as a value (REQ-010) -- and no *translated* key may shadow a canonical heading.

Adding a language therefore means: add ``general/data/headings/<language>.json`` (flat ``<translated> -> <canonical>``
object covering exactly the set this test derives); the failure messages below say what is missing or surplus.
"""

from __future__ import annotations

import json
import re
import typing
import unicodedata
import unittest
from importlib import import_module, resources
from inspect import isclass

from biz.dfch.specmgr.general.models.heading_table import (
    heading_table_path,
    load_heading_table,
    reset_heading_table_cache,
)
from biz.dfch.specmgr.models.md.alias_type import AliasType
from biz.dfch.specmgr.models.md.markdown_section import MarkdownSection

from .test_heading_table import (
    _DOCUMENT_MODEL_PACKAGES,
    _classify_regex,
    _concrete_types,
    _derive_canonical_headings,
)

#: The regex alias of every free-form H1 (``.+``): matches any text, so it cannot constrain a table entry.
_MATCH_ANYTHING = ".+"

#: Characters a table key must not contain (feat-298 REQ-003/REQ-007): lookup is an exact match, so a key holding one
#: of them would never match the normal-space / ASCII-apostrophe spelling authors and translators type.
_FORBIDDEN_KEY_CHARACTERS = {
    "\u00a0": "U+00A0 NO-BREAK SPACE (use a normal space)",
    "\u202f": "U+202F NARROW NO-BREAK SPACE (use a normal space)",
    "\u2019": "U+2019 RIGHT SINGLE QUOTATION MARK (use the ASCII apostrophe ')",
}

#: Characters a key of one language's table must not contain (feat-349 REQ-002), next to the global rule above: the
#: German table spells headings with "ss", the orthography of the repositories that adopt SpecMgr (Swiss Standard
#: German has no sharp s), so a ``de.json`` key with a sharp s would force that one heading into a foreign spelling.
_LANGUAGE_FORBIDDEN_KEY_CHARACTERS: dict[str, dict[str, str]] = {
    "de": {
        "\u00df": 'U+00DF LATIN SMALL LETTER SHARP S (write "ss")',
        "\u1e9e": 'U+1E9E LATIN CAPITAL LETTER SHARP S (write "SS" or "ss")',
    },
}


def derive_heading_classes() -> tuple[set[str], dict[str, str]]:
    """Walk the thirteen document models once and classify every section heading alias.

    Returns:
        ``(fixed, data_carrying)``: ``fixed`` is the closed set of canonical fixed-text headings (LITERAL,
        SPACE_SEPARATED, or REGEX without a free-text group, escaping undone); ``data_carrying`` maps each REGEX alias
        that carries data (free text, a closed-vocabulary value, a number, a timestamp) to the class that declares it.
    """
    # pylint: disable=protected-access
    fixed: set[str] = set()
    data_carrying: dict[str, str] = {}
    seen: set[type] = set()

    def visit(cls: type) -> None:
        if cls in seen or not isclass(cls) or not issubclass(cls, MarkdownSection):
            return
        seen.add(cls)
        metadata = getattr(cls, "_alias_metadata", None)
        if metadata is None:
            from biz.dfch.specmgr.models.md.alias_match import space_separated_name

            fixed.add(space_separated_name(cls.__name__))
        elif metadata["type"] == AliasType.REGEX:
            canonical = _classify_regex(str(metadata["value"]))
            if canonical is None:
                data_carrying[str(metadata["value"])] = cls.__name__
            else:
                fixed.add(canonical)
        else:
            fixed.add(str(metadata["value"]))
        hints = typing.get_type_hints(cls)
        for field_name in cls.model_fields:
            for concrete in _concrete_types(hints[field_name]):
                visit(concrete)

    for package in _DOCUMENT_MODEL_PACKAGES.values():
        module = import_module(package)
        for name in dir(module):
            obj = getattr(module, name)
            fields = getattr(obj, "model_fields", None)
            if (
                isclass(obj)
                and name.endswith("Document")
                and fields is not None
                and "frontmatter" in fields
                and "body" in fields
            ):
                for concrete in _concrete_types(typing.get_type_hints(obj)["body"]):
                    visit(concrete)
    return fixed, data_carrying


def shipped_languages() -> list[str]:
    """The language codes that have a packaged heading table (every ``<language>.json`` file)."""
    directory = resources.files("biz.dfch.specmgr.general") / "data" / "headings"
    result = sorted(entry.name[: -len(".json")] for entry in directory.iterdir() if entry.name.endswith(".json"))
    return result


def raw_duplicate_key_failures(language: str, text: str) -> list[str]:
    """Report every key that occurs more than once in the raw JSON ``text`` of ``language``'s table.

    ``json.loads`` keeps only the last value of a duplicated key, so the loaded table cannot show the collision; this
    reads the raw key/value pairs through ``object_pairs_hook`` instead.

    Returns:
        One failure message per duplicated key, naming the key and every canonical heading mapped to it (in file
        order); empty when every key is unique.
    """
    pairs: list[tuple[str, str]] = []

    def collect(items: list[tuple[str, str]]) -> dict[str, str]:
        pairs.extend(items)
        return dict(items)

    json.loads(text, object_pairs_hook=collect)
    by_key: dict[str, list[str]] = {}
    for key, value in pairs:
        by_key.setdefault(key, []).append(value)
    result = [
        f"{language}.json uses the key {key!r} for {len(values)} canonical headings: {values}; "
        f"give each canonical heading its own, distinct translated key"
        for key, values in by_key.items()
        if len(values) > 1
    ]
    return result


def language_key_failures(language: str, table: dict[str, str]) -> list[str]:
    """Report every key of ``language``'s ``table`` that holds a character the language's own key rule forbids.

    The rule is ``_LANGUAGE_FORBIDDEN_KEY_CHARACTERS[language]``; a language without an entry has no rule of its own.

    Returns:
        One failure message per offending key, naming the key, the forbidden character and the fix; empty when every
        key passes (or the language has no rule).
    """
    forbidden = _LANGUAGE_FORBIDDEN_KEY_CHARACTERS.get(language, {})
    result = [
        f"{language}.json key {key!r} contains {description}"
        for key in sorted(table)
        for character, description in forbidden.items()
        if character in key
    ]
    return result


def sample_data_heading(pattern: str) -> str | None:
    """A concrete heading text a data-carrying ``pattern`` accepts, for the patterns this suite knows how to sample."""
    samples = {
        r"^AC-(\d{3}) \((Demonstration|Test|Analysis|Inspection|Special)\): .+$": "AC-001 (Test): sample",
        r"^Extension \d+[a-z]?\. .+$": "Extension 1a. sample",
        r"^Impact [1-5]$": "Impact 3",
        r"^Option \d+: .+$": "Option 1: sample",
        r"^Probability [1-5]$": "Probability 3",
        r"^Step \d+: .+$": "Step 1: sample",
        r"^System Requirements Specification: .+$": "System Requirements Specification: sample",
        r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\.\d{3}(?:Z|[+-]\d{2}:\d{2})(?: - | : ).+$": (
            "2026-10-30T15:07:15.000+01:00 - sample"
        ),
    }
    return samples.get(pattern)


class TestDerivation(unittest.TestCase):
    """The derivation itself: it agrees with the Phase 110 helper and finds the heading families the decision names."""

    def test_the_closed_set_equals_the_phase_110_derivation(self):
        fixed, _data = derive_heading_classes()

        self.assertEqual(fixed, _derive_canonical_headings())
        self.assertGreater(len(fixed), 100)

    def test_the_data_carrying_families_are_the_ones_the_adr_names(self):
        _fixed, data = derive_heading_classes()

        families = {pattern for pattern in data if pattern != _MATCH_ANYTHING}

        self.assertEqual(
            {sample_data_heading(pattern) is not None for pattern in families},
            {True},
            f"a new data-carrying heading pattern needs a sample in sample_data_heading(): {sorted(families)}",
        )
        for needle in ("Option", "Step", "AC-", "Extension", "Probability", "Impact", "\\d{4}-\\d{2}-\\d{2}"):
            self.assertTrue(any(needle in pattern for pattern in families), f"no data-carrying pattern with {needle!r}")

    def test_every_sample_matches_its_own_pattern(self):
        _fixed, data = derive_heading_classes()
        for pattern in data:
            sample = sample_data_heading(pattern)
            if sample is not None:
                with self.subTest(pattern=pattern):
                    self.assertRegex(sample, pattern)

    def test_at_least_one_table_ships(self):
        self.assertIn("de", shipped_languages())


class TestEveryShippedTableCoversTheClosedSetExactly(unittest.TestCase):
    """DEC 38efdb66 item 4(c): each ``general/data/headings/<language>.json`` covers exactly the model-derived set."""

    def setUp(self) -> None:
        reset_heading_table_cache()
        self.addCleanup(reset_heading_table_cache)
        self.fixed, self.data_carrying = derive_heading_classes()

    def test_the_values_equal_the_derived_closed_set_with_an_actionable_diff(self):
        for language in shipped_languages():
            with self.subTest(language=language):
                table = load_heading_table(language)
                values = set(table.values())

                missing = sorted(self.fixed - values)
                surplus = sorted(values - self.fixed)

                self.assertEqual(
                    (missing, surplus),
                    ([], []),
                    f"{language}.json drifted from the document models. "
                    f"Add an entry (<translated>: <canonical>) for each MISSING canonical heading: {missing}. "
                    f"Remove (or fix the canonical value of) each entry whose canonical heading no model declares "
                    f"any more: {surplus}.",
                )

    def test_every_canonical_heading_has_exactly_one_translation(self):
        """The values are pairwise distinct: a canonical heading has exactly one translated spelling in a table (an
        identity entry counts as that one spelling), and the table has one entry per canonical heading."""
        for language in shipped_languages():
            with self.subTest(language=language):
                table = load_heading_table(language)
                by_value: dict[str, list[str]] = {}
                for key, value in table.items():
                    by_value.setdefault(value, []).append(key)
                duplicated = {value: keys for value, keys in by_value.items() if len(keys) > 1}

                self.assertEqual(duplicated, {}, f"{language}.json maps several keys to one canonical heading")
                self.assertEqual(
                    len(table), len(self.fixed), f"{language}.json must hold exactly one entry per canonical heading"
                )

    def test_the_raw_file_has_no_duplicate_key(self):
        """One translated key used for two canonical headings: the loaded table keeps only the last one, so read raw."""
        for language in shipped_languages():
            with self.subTest(language=language):
                text = heading_table_path(language).read_text(encoding="utf-8")
                failures = raw_duplicate_key_failures(language, text)

                self.assertEqual(failures, [], "\n".join(failures))

    def test_a_raw_duplicate_key_fails_naming_the_key_and_both_canonical_headings(self):
        text = '{"S\u00e9curit\u00e9": "Safety", "Ursache": "Cause", "S\u00e9curit\u00e9": "Security"}'

        failures = raw_duplicate_key_failures("xx", text)

        self.assertEqual(len(failures), 1, failures)
        self.assertIn("xx.json", failures[0])
        self.assertIn("'S\u00e9curit\u00e9'", failures[0])
        self.assertIn("['Safety', 'Security']", failures[0])
        self.assertNotIn("Cause", failures[0])

    def test_a_raw_table_without_duplicate_keys_has_no_failure(self):
        self.assertEqual(raw_duplicate_key_failures("xx", '{"Ursache": "Cause", "Folge": "Consequence"}'), [])

    def test_every_key_is_nfc(self):
        """Keys are compared byte for byte at lookup; an NFD key would never match the NFC text editors produce."""
        for language in shipped_languages():
            with self.subTest(language=language):
                offenders = sorted(
                    key for key in load_heading_table(language) if unicodedata.normalize("NFC", key) != key
                )

                self.assertEqual(offenders, [], f"{language}.json keys not in Unicode NFC")

    def test_no_key_contains_a_no_break_space_or_a_typographic_apostrophe(self):
        for language in shipped_languages():
            with self.subTest(language=language):
                offenders = sorted(
                    f"{key!r}: {description}"
                    for key in load_heading_table(language)
                    for character, description in _FORBIDDEN_KEY_CHARACTERS.items()
                    if character in key
                )

                self.assertEqual(offenders, [], f"{language}.json keys with a forbidden character")

    def test_no_key_breaks_its_language_key_rule(self):
        """feat-349 REQ-002: a language's own key rule, e.g. no sharp s in a ``de.json`` key."""
        for language in shipped_languages():
            with self.subTest(language=language):
                failures = language_key_failures(language, load_heading_table(language))

                self.assertEqual(failures, [], "\n".join(failures))

    def test_a_german_key_with_a_sharp_s_fails_naming_the_key_and_the_ss_fix(self):
        table = {"Sicherheit und Vorsichtsma\u00dfnahmen": "Safety and Precautions", "Ursache": "Cause"}

        failures = language_key_failures("de", table)

        self.assertEqual(len(failures), 1, failures)
        self.assertIn("de.json", failures[0])
        self.assertIn("'Sicherheit und Vorsichtsma\u00dfnahmen'", failures[0])
        self.assertIn('write "ss"', failures[0])
        self.assertNotIn("Ursache", failures[0])

    def test_a_german_key_with_a_capital_sharp_s_fails(self):
        failures = language_key_failures("de", {"STRA\u1e9eE": "Cause"})

        self.assertEqual(len(failures), 1, failures)
        self.assertIn("'STRA\u1e9eE'", failures[0])
        self.assertIn('write "SS" or "ss"', failures[0])

    def test_the_german_key_rule_does_not_fire_for_french(self):
        self.assertEqual(language_key_failures("fr", {"Vorsichtsma\u00dfnahmen": "Safety and Precautions"}), [])

    def test_every_language_with_a_key_rule_is_a_shipped_table(self):
        """A mistyped language in the mapping would disable its rule silently."""
        unknown = sorted(set(_LANGUAGE_FORBIDDEN_KEY_CHARACTERS) - set(shipped_languages()))

        self.assertEqual(unknown, [], "_LANGUAGE_FORBIDDEN_KEY_CHARACTERS names languages without a table")

    def test_no_data_carrying_heading_has_an_entry(self):
        """REQ-010: neither a key nor a value of any table matches a data-carrying heading pattern."""
        for language in shipped_languages():
            with self.subTest(language=language):
                table = load_heading_table(language)
                texts = {*table.keys(), *table.values()}
                offenders = sorted(
                    f"{text!r} (pattern {pattern!r})"
                    for pattern in self.data_carrying
                    if pattern != _MATCH_ANYTHING
                    for text in texts
                    if re.fullmatch(pattern, text)
                )

                self.assertEqual(
                    offenders,
                    [],
                    f"{language}.json holds entries for data-carrying headings; their schema-constant tokens "
                    f"must never be translated (REQ-010)",
                )

    def test_a_sample_of_every_data_carrying_heading_passes_through_every_table_unchanged(self):
        """The same fact stated through the table's own lookup: ``table.get(text, text)`` is the identity."""
        for language in shipped_languages():
            table = load_heading_table(language)
            for pattern in self.data_carrying:
                sample = sample_data_heading(pattern)
                if sample is None:
                    continue
                with self.subTest(language=language, sample=sample):
                    self.assertEqual(table.get(sample, sample), sample)

    def test_no_translated_key_shadows_a_canonical_heading(self):
        """A key equal to a *different* canonical heading would silently rewrite canonical English text in a
        translated document (canonical English must stay valid in every language, DEC 38efdb66 item 5).

        An identity entry (key equal to its own canonical heading, e.g. ``"Description": "Description"``) is allowed:
        it is a no-op at lookup and lets a language whose word equals the English one list the heading (feat-298)."""
        for language in shipped_languages():
            with self.subTest(language=language):
                table = load_heading_table(language)
                shadowing = sorted(key for key, value in table.items() if key in self.fixed and key != value)

                self.assertEqual(
                    shadowing,
                    [],
                    f"{language}.json keys that are a different canonical heading (only an identity entry may use a "
                    f"canonical heading as its key)",
                )

    def test_keys_and_values_are_plain_heading_text(self):
        """Heading text only: no leading ``#`` markers, no surrounding whitespace, never empty (DEC 38efdb66 item 3)."""
        for language in shipped_languages():
            with self.subTest(language=language):
                for key, value in load_heading_table(language).items():
                    for text in (key, value):
                        self.assertEqual(text, text.strip())
                        self.assertTrue(text)
                        self.assertFalse(text.startswith("#"), text)


if __name__ == "__main__":
    unittest.main()
