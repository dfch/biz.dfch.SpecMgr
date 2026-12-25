# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The schema history format, loader and packaged files (feat-326 REQ-015, Task 100.105; DEC
e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2).

- Every packaged ``<domain>/data/<d>_schema_history.md`` of the 15 doc types parses, lists its entries newest first,
  has an entry for the type's current ``SCHEMA_VERSION`` (the newest entry of its major) and starts every
  ``### Conversion`` with the set-version-and-validate step; ``uc``/``qa`` describe their v1 -> v2 conversion; the
  nine types bumped in Phase 170 carry the new minor entry (ACC-014).
- The parser rejects every broken format: no H1, no entry, a version that breaks the grammar, entries not newest
  first or duplicated, a missing, extra, reordered or empty sub-heading, text before the first sub-heading, a
  conversion that does not start with the first step; headings inside a fenced code block are text.
- The loader reads through ``importlib.resources``, caches per ``(package, file name)`` and never caches a failure.
"""

from __future__ import annotations

import importlib
import unittest
from unittest import mock

from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.models.md import MarkdownFrontmatter
from biz.dfch.specmgr.models.md import schema_history as module
from biz.dfch.specmgr.models.md.schema_history import (
    CONVERSION_FIRST_STEP,
    ENTRY_SECTIONS,
    LITERAL_VERSION_TO_SET,
    load_schema_history,
    parse_schema_history,
    parse_schema_version,
    reset_schema_history_cache,
    schema_history_path,
)

from ._schema_history_fixtures import entry_text, history_text

_V2_TYPES = frozenset({"uc", "qa"})

#: The doc types bumped by one minor in feat-326 Phase 170 (REQ-016) and the text that names what the new entry
#: introduced.
_BUMPED_TYPES: dict[str, str] = {
    "req": "`### Other Artifacts`",
    "uc": "`## Related Artifacts`",
    "prb": "`## Related Artifacts`",
    "gol": "`### Other Artifacts`",
    "rsk": "`## Related Artifacts`",
    "dec": "`### Other Artifacts`",
    "sop": "`### Other Artifacts`",
    "vcr": "`## Related Artifacts`",
    "set": "`SOP`, `TSK` and `SET`",
}


def _frontmatter_cls(doc_type: str) -> type[MarkdownFrontmatter]:
    package = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.models.{'v2' if doc_type in _V2_TYPES else 'v1'}")
    result = getattr(package, f"{doc_type.capitalize()}Frontmatter")
    return result


class TestPackagedHistories(unittest.TestCase):
    """The 15 packaged history files."""

    def test_every_type_has_a_well_formed_history_with_its_current_version(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                package, file_name = cls.SCHEMA_HISTORY_FILE
                self.assertTrue(schema_history_path(package, file_name).is_file())
                history = load_schema_history(package, file_name)
                self.assertIn(cls.SCHEMA_VERSION, history.versions)
                major, _minor = parse_schema_version(cls.SCHEMA_VERSION)
                self.assertEqual(history.versions_of_major(major)[0], cls.SCHEMA_VERSION)
                keys = [parse_schema_version(version) for version in history.versions]
                self.assertEqual(keys, sorted(keys, reverse=True))
                for entry in history.entries:
                    self.assertEqual(list(entry.sections), list(ENTRY_SECTIONS))
                    self.assertTrue(entry.sections["Conversion"].startswith(CONVERSION_FIRST_STEP))

    def test_histories_list_the_expected_versions(self) -> None:
        """Phase 100 gave every type one entry; Phase 170 (REQ-016) added one minor to nine types."""
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = _frontmatter_cls(doc_type)
                base = "2.0.0" if doc_type in _V2_TYPES else "1.0.0"
                bumped = "2.1.0" if doc_type in _V2_TYPES else "1.1.0"
                expected = (bumped, base) if doc_type in _BUMPED_TYPES else (base,)
                self.assertEqual(cls.schema_history().versions, expected)
                self.assertEqual(cls.SCHEMA_VERSION, expected[0])

    def test_phase_170_entries_describe_the_minor_bump(self) -> None:
        """ACC-014: the new entry of each bumped type names its section, needs no change and converts by the version
        line alone; the older entry tells the reader to set the newest version, not its own."""
        for doc_type, introduced in _BUMPED_TYPES.items():
            with self.subTest(doc_type=doc_type):
                history = _frontmatter_cls(doc_type).schema_history()
                newest, older = history.entries
                self.assertIn("feat-326", newest.sections["What Changed"])
                self.assertIn(introduced, newest.sections["What Changed"])
                self.assertIn(introduced, newest.sections["Sections Introduced"])
                self.assertTrue(
                    newest.sections["Existing Documents"].startswith(
                        "No change needed; the version is updated on the next write."
                    )
                )
                self.assertIn(
                    "the value to set is the version of the newest entry of this history; the line to change is the "
                    "frontmatter `version:` line",
                    newest.sections["Conversion"],
                )
                self.assertNotIn(f"`{newest.version}`", newest.sections["Conversion"])
                self.assertIn(
                    "The value to set is the version of the newest entry of this history", older.sections["Conversion"]
                )
                self.assertNotIn(f"The value to set is `{older.version}`", older.sections["Conversion"])

    def test_no_conversion_names_a_literal_version_to_set(self) -> None:
        """Phase 190 (D3): every entry of every packaged history names the newest entry, never a literal value."""
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                for entry in _frontmatter_cls(doc_type).schema_history().entries:
                    conversion = entry.sections["Conversion"]
                    self.assertIsNone(LITERAL_VERSION_TO_SET.search(conversion), (entry.version, conversion))
                    self.assertIn("the version of the newest entry of this history", conversion)

    def test_uc_and_qa_describe_the_v1_to_v2_conversion(self) -> None:
        for doc_type, marker in (("uc", "3a1."), ("qa", "> **<d>.<NNNN>**: <question>")):
            with self.subTest(doc_type=doc_type):
                (entry,) = [e for e in _frontmatter_cls(doc_type).schema_history().entries if e.version == "2.0.0"]
                conversion = entry.sections["Conversion"]
                self.assertIn("convert the v1 body", conversion)
                self.assertIn(marker, conversion)
                self.assertIn("1.0.0", entry.sections["Existing Documents"])


class TestParseSchemaHistory(unittest.TestCase):
    """The format rules of ``parse_schema_history``."""

    def test_well_formed_history_parses(self) -> None:
        history = parse_schema_history(history_text("2.1.0", "2.0.0", "1.0.0", title="X History"))
        self.assertEqual(history.title, "X History")
        self.assertEqual(history.versions, ("2.1.0", "2.0.0", "1.0.0"))
        self.assertEqual(history.versions_of_major(2), ("2.1.0", "2.0.0"))
        self.assertEqual(history.versions_of_major(3), ())

    def test_minor_ordering_is_numeric(self) -> None:
        self.assertEqual(parse_schema_history(history_text("1.10.0", "1.9.0")).versions, ("1.10.0", "1.9.0"))
        with self.assertRaises(ValueError):
            parse_schema_history(history_text("1.9.0", "1.10.0"))

    def test_broken_formats_are_rejected(self) -> None:
        good = entry_text("1.0.0")
        cases = {
            "no h1": "Intro.\n\n" + good,
            "h2 first": good,
            "empty title": "# \n\n" + good,
            "no entry": "# T\n\nIntro only.\n",
            "bad version": "# T\n\n" + entry_text("1.0.1"),
            "bad version text": "# T\n\n" + entry_text("1.0.0").replace("## 1.0.0", "## Version 1.0.0"),
            "not newest first": "# T\n\n" + entry_text("1.0.0") + "\n" + entry_text("1.1.0"),
            "duplicate": "# T\n\n" + entry_text("1.0.0") + "\n" + entry_text("1.0.0"),
            "missing section": "# T\n\n"
            + good.replace("### Sections Introduced\n\nSections Introduced of 1.0.0.\n", ""),
            "reordered": "# T\n\n"
            + good.replace("### What Changed", "### TMP")
            .replace("### Existing Documents", "### What Changed")
            .replace("### TMP", "### Existing Documents"),
            "extra section": "# T\n\n" + good + "\n### Notes\n\nx\n",
            "duplicate section": "# T\n\n" + good + "\n### Conversion\n\n" + CONVERSION_FIRST_STEP + "\n",
            "empty section": "# T\n\n" + good.replace("What Changed of 1.0.0.", ""),
            "text before sub-heading": "# T\n\n" + good.replace("## 1.0.0\n", "## 1.0.0\n\nstray\n"),
            "conversion without first step": "# T\n\n" + entry_text("1.0.0", conversion_first_step="1. Do it."),
            # Phase 190 (D3): a literal version to set
            "literal value to set": "# T\n\n"
            + good.replace(CONVERSION_FIRST_STEP, CONVERSION_FIRST_STEP + "\n2. The value to set is `1.0.0`."),
            "literal set to": "# T\n\n"
            + good.replace(CONVERSION_FIRST_STEP, CONVERSION_FIRST_STEP + "\n2. Set the version line to 1.0.0."),
            "h1 inside": "# T\n\n" + good + "\n# Another\n",
        }
        for name, text in cases.items():
            with self.subTest(case=name), self.assertRaises(ValueError):
                parse_schema_history(text, source="case.md")

    def test_a_source_version_is_no_literal_to_set(self) -> None:
        """Phase 190 (D3): naming the version a document comes from (``From `1.0.0`, setting the version ...``) is
        allowed; only a literal value to set is rejected."""
        text = history_text("1.0.0").replace(
            CONVERSION_FIRST_STEP,
            CONVERSION_FIRST_STEP + "\n2. From `1.0.0`, setting the version is the whole conversion: the value to set "
            "is the version of the newest entry of this history.",
        )
        self.assertEqual(parse_schema_history(text).versions, ("1.0.0",))
        with self.assertRaises(ValueError) as caught:
            parse_schema_history(text.replace("the version of the newest entry of this history", "`1.0.0`"), "x.md")
        self.assertIn("names a literal version to set", str(caught.exception))

    def test_entry_sections_are_read_only(self) -> None:
        """Phase 190 (S2): the parsed history is cached and shared process-wide, so its sections cannot change."""
        entry = load_schema_history("biz.dfch.specmgr.req", "req_schema_history.md").entries[0]
        with self.assertRaises(TypeError):
            entry.sections["Conversion"] = "changed"  # type: ignore[index]
        with self.assertRaises(TypeError):
            del entry.sections["Conversion"]  # type: ignore[attr-defined]
        self.assertTrue(entry.sections["Conversion"].startswith(CONVERSION_FIRST_STEP))

    def test_the_error_names_the_source(self) -> None:
        with self.assertRaises(ValueError) as caught:
            parse_schema_history("no h1\n", source="req_schema_history.md")
        self.assertIn("req_schema_history.md", str(caught.exception))

    def test_headings_inside_a_fence_are_text(self) -> None:
        fenced = "```markdown\n## 9.0.0\n### Notes\n```\n"
        text = history_text("1.0.0").replace("What Changed of 1.0.0.", "What changed:\n\n" + fenced)
        history = parse_schema_history(text)
        self.assertEqual(history.versions, ("1.0.0",))
        self.assertIn("## 9.0.0", history.entries[0].sections["What Changed"])

    def test_level_four_headings_belong_to_the_section(self) -> None:
        text = history_text("1.0.0").replace("What Changed of 1.0.0.", "Intro.\n\n#### Detail\n\nMore.")
        self.assertIn("#### Detail", parse_schema_history(text).entries[0].sections["What Changed"])


class TestLoader(unittest.TestCase):
    """Lazy loading through ``importlib.resources`` and the per-file cache."""

    def setUp(self) -> None:
        reset_schema_history_cache()
        self.addCleanup(reset_schema_history_cache)

    def test_second_load_is_served_from_the_cache(self) -> None:
        first = load_schema_history("biz.dfch.specmgr.req", "req_schema_history.md")
        with mock.patch.object(module, "schema_history_path", side_effect=AssertionError("re-read")):
            second = load_schema_history("biz.dfch.specmgr.req", "req_schema_history.md")
        self.assertIs(first, second)

    def test_missing_file_is_a_value_error_and_not_cached(self) -> None:
        with self.assertRaises(ValueError) as caught:
            load_schema_history("biz.dfch.specmgr.req", "nope_schema_history.md")
        self.assertIn("no packaged schema history", str(caught.exception))
        self.assertNotIn(("biz.dfch.specmgr.req", "nope_schema_history.md"), module._loaded)


if __name__ == "__main__":
    unittest.main()
