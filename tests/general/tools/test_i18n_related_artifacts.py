# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""`### Other Artifacts` in a language variant (feat-326-related-artifacts Phase 160, ACC-008, REQ-010).

- the `de` and `fr` heading tables translate `Other Artifacts` as `Weitere Artefakte` and `Autres artefacts`;
- for each of the eight section types (`req`, `gol`, `dec`, `sop`, `rsk`, `prb`, `uc`, `vcr`), the packaged
  example with every fixed-text heading translated -- `### Weitere Artefakte` / `### Autres artefacts`
  included -- parses to the canonical model of the EN example, and a variant created through
  `create_<d>(language=..., id=...)` reads back (`get_<d>(id, language=...)`) as the EN document;
- closed vocabulary: a translated reference tag in `### Other Artifacts` of a variant is rejected by
  `create_<d>` and `update` (schema-enforced, nothing written), and a translated `FEAT` id too;
- the `specmgr://i18n` resource names the reference-tag lines of `## Related Artifacts` and of
  `### Other Artifacts` in the schema-enforced column of each of the eight rows, and the `translate_artifact`
  prompt names them in its never-translate list.
"""

from __future__ import annotations

import re
import unittest

from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.models.heading_table import load_heading_table
from biz.dfch.specmgr.general.prompts.translate_artifact import translate_artifact
from biz.dfch.specmgr.general.resources.i18n import i18n as i18n_resource
from biz.dfch.specmgr.general.tools.update import update

from .test_i18n_all_domains import SPECS_BY_NAME, VARIANT_LANGUAGES, _strip_frontmatter, _TempDocsMixin, translate

#: The eight section types (REQ-007, REQ-008).
_TYPES: tuple[str, ...] = ("req", "gol", "dec", "sop", "rsk", "prb", "uc", "vcr")

#: The four types that gained `## Related Artifacts` (REQ-008).
_SECTION_TYPES: tuple[str, ...] = ("rsk", "prb", "uc", "vcr")

#: REQ-010: the translated `Other Artifacts` heading per language.
_OTHER_ARTIFACTS: dict[str, str] = {"de": "Weitere Artefakte", "fr": "Autres artefacts"}


def _first_other_artifacts_item(body: str, language: str) -> tuple[int, str]:
    """The index and the line of the first item under the translated `### Other Artifacts` of ``body``."""
    start = body.index(f"\n### {_OTHER_ARTIFACTS[language]}\n")
    match = re.compile(r"^- \S+ .*$", re.MULTILINE).search(body, start)
    assert match is not None
    result = (match.start(), match.group(0))
    return result


class TestHeadingTables(unittest.TestCase):
    """REQ-010: the two shipped tables map the translated heading to `Other Artifacts`."""

    def test_de_and_fr_translate_other_artifacts(self) -> None:
        for language, translated in _OTHER_ARTIFACTS.items():
            with self.subTest(language=language):
                table = load_heading_table(language)
                self.assertEqual(table[translated], "Other Artifacts")
                self.assertEqual([key for key, value in table.items() if value == "Other Artifacts"], [translated])

    def test_every_shipped_variant_language_is_covered(self) -> None:
        self.assertEqual(set(VARIANT_LANGUAGES), set(_OTHER_ARTIFACTS))


class TestTranslatedVariantParsesToTheCanonicalModel(unittest.TestCase):
    """ACC-008: a `de` and an `fr` variant using the translated heading parse to the canonical model."""

    def test_the_translated_example_parses_to_the_en_model(self) -> None:
        for doc_type in _TYPES:
            spec = SPECS_BY_NAME[doc_type]
            en_text = spec.example_text()
            en_document = spec.parse()(en_text)
            for language, translated in _OTHER_ARTIFACTS.items():
                with self.subTest(doc_type=doc_type, language=language):
                    variant_text = translate(en_text, language)
                    self.assertIn(f"\n### {translated}\n", variant_text)
                    self.assertNotIn("\n### Other Artifacts\n", variant_text)

                    variant_document = spec.parse()(variant_text, language=language)

                    self.assertEqual(variant_document, en_document)
                    self.assertEqual(
                        variant_document.body.related_artifacts.other_artifacts.model_dump(mode="json"),
                        en_document.body.related_artifacts.other_artifacts.model_dump(mode="json"),
                    )

    def test_only_the_heading_of_other_artifacts_is_translated(self) -> None:
        """Without the table the translated heading is an ordinary structural error (the table is what maps it)."""
        for doc_type in _TYPES:
            spec = SPECS_BY_NAME[doc_type]
            for language, translated in _OTHER_ARTIFACTS.items():
                with self.subTest(doc_type=doc_type, language=language):
                    text = spec.example_text().replace("\n### Other Artifacts\n", f"\n### {translated}\n")
                    self.assertEqual(spec.parse()(text, language=language), spec.parse()(spec.example_text()))
                    with self.assertRaises((AssertionError, ValueError)):
                        spec.parse()(text)


class _VariantMixin(_TempDocsMixin):
    """Create the EN example and its variant in ``self.language`` through the tools."""

    def _seed_example(self, doc_type: str) -> tuple[str, str]:
        spec = SPECS_BY_NAME[doc_type]
        spec.reset_cache()
        en_body = _strip_frontmatter(spec.example_text())
        created = spec.fn("create")(en_body)
        assert not isinstance(created, ValidateResult), created
        result = (created.id, translate(en_body, self.language))
        return result


class TestVariantThroughTheTools(_VariantMixin):
    """ACC-008 through `create_<d>(language=...)` and `get_<d>(id, language=...)` (`de`)."""

    def test_the_variant_reads_back_as_the_en_document(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                spec = SPECS_BY_NAME[doc_type]
                doc_id, variant_body = self._seed_example(doc_type)

                variant = spec.fn("create")(variant_body, language=self.language, id=doc_id)

                self.assertNotIsInstance(variant, ValidateResult, variant)
                raw = spec.fn("get")(doc_id, raw=True, language=self.language)
                self.assertIn(f"\n### {_OTHER_ARTIFACTS[self.language]}\n", raw)
                self.assertEqual(
                    spec.fn("get")(doc_id, language=self.language).body, spec.fn("get")(doc_id).body, doc_type
                )

    def test_a_translated_tag_is_rejected_on_create_and_update(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                spec = SPECS_BY_NAME[doc_type]
                doc_id, good = self._seed_example(doc_type)
                index, line = _first_other_artifacts_item(good, self.language)
                tag = line.split()[1]
                bad = good[:index] + line.replace(f"- {tag} ", "- ARTEFAKT ", 1) + good[index + len(line) :]

                rejected = spec.fn("create")(bad, language=self.language, id=doc_id)

                self.assertIsInstance(rejected, ValidateResult)
                self.assertFalse(rejected.valid)
                self.assertIn("item 1 'ARTEFAKT ", rejected.errors[0].message)
                self.assertFalse(
                    spec.base_dir(self.language).exists() and list(spec.base_dir(self.language).rglob("*.md"))
                )

                accepted = spec.fn("create")(good, language=self.language, id=doc_id)
                self.assertNotIsInstance(accepted, ValidateResult, accepted)
                (variant_file,) = list(spec.base_dir(self.language).rglob("*.md"))
                before = variant_file.read_bytes()

                refused = update(type=doc_type, id=doc_id, content=bad, language=self.language)

                self.assertIsInstance(refused, ValidateResult)
                self.assertFalse(refused.valid)
                self.assertEqual(variant_file.read_bytes(), before)

    def test_a_lowercase_tag_is_rejected(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                spec = SPECS_BY_NAME[doc_type]
                doc_id, good = self._seed_example(doc_type)
                index, line = _first_other_artifacts_item(good, self.language)
                tag = line.split()[1]
                bad = good[:index] + line.replace(f"- {tag} ", f"- {tag.lower()} ", 1) + good[index + len(line) :]

                rejected = spec.fn("create")(bad, language=self.language, id=doc_id)

                self.assertIsInstance(rejected, ValidateResult)
                self.assertFalse(rejected.valid)


class TestVariantThroughTheToolsFr(TestVariantThroughTheTools):
    """The same in `fr`."""

    language = "fr"


class TestTheTranslationTextsNameTheLines(unittest.TestCase):
    """REQ-010: `specmgr://i18n` and the `translate_artifact` prompt name the reference-tag lines."""

    def test_the_i18n_rows_name_the_lines_in_the_schema_enforced_column(self) -> None:
        text = i18n_resource()
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                row = next(line for line in text.splitlines() if line.startswith(f"| `{doc_type}` |"))
                enforced = row.split(" | ")[1]
                self.assertIn("the reference-tag lines of `## Related Artifacts`", enforced)
                self.assertIn("the `<TAG> <id>: <title>` lines of `### Other Artifacts`", enforced)
                self.assertIn("any of the 15 reference tags", enforced)
                self.assertIn("`FEAT` with a `feat-NNN-slug` or `feat-NNN` id", enforced)

    def test_the_i18n_common_rule_names_the_eight_holders(self) -> None:
        flat = " ".join(i18n_resource().split())
        self.assertIn(
            "the `## Related Artifacts` of `req`, `gol`, `dec`, `sop`, `rsk`, `prb`, `uc`, and `vcr`, whose "
            "`### Other Artifacts` accepts any of the 15 reference tags in uppercase",
            flat,
        )
        self.assertIn("`## Related Artifacts` and its sub-section headings, `### Other Artifacts` included", flat)

    def test_the_translate_prompt_names_the_lines(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                flat = " ".join(translate_artifact(doc_type, "0e15c5de-4ac9-4279-aa75-53249a3e43e4", "de").split())
                self.assertIn(
                    "`req`, `gol`, `dec`, `sop`, `rsk`, `prb`, `uc`, `vcr`: the reference lines of "
                    "`## Related Artifacts`",
                    flat,
                )
                self.assertIn("`<TAG> <id>: <title>` lines of `### Other Artifacts`", flat)


if __name__ == "__main__":
    unittest.main()
