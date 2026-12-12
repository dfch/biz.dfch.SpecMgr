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

"""``delete``, ``repair``, ``specmgr lint`` and ``specmgr://config`` for ``svg`` (feat-275-svg Phase 160).

- ``delete`` (Task 160.100, the ``delete`` part of ACC-018): the EN file is removed and its path returned,
  ``language="de"`` removes only the variant, both cache entries are invalidated, an unknown or unparseable
  id is the domain's not-found error, and an invalid id raises before any file access;
- ``repair`` (Task 160.110): the ``svg`` route (a block defect through ``adopt_svg``, a body defect through
  the raw-file loop with ``validate(type="svg", full=True)``), every other domain's text without it, and the
  three OpenCode repair files naming ``svg`` and ``adopt_svg``;
- ``specmgr lint`` (Task 160.120, ACC-016, the lint parts of ACC-005 and ACC-009): a valid sharded file
  passes, a failure carries ``/repair svg <id>``, the four misplaced positions are layout violations with
  exit 2 that are never parsed, the sweeps enumerate the sharded ``.svg`` files, the ``error`` text is
  byte-identical to the ``list_svg`` failed row and the ``get_svg`` ``ParseFailureResult``, and an
  invalid-UTF-8 file is reported like a markdown one;
- ``specmgr://config`` (Task 160.130) lists the ``svg`` base directory.
"""

from __future__ import annotations

import contextlib
import unittest
from pathlib import Path
from unittest import mock

from typer.testing import CliRunner, Result

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.general.models import ParseFailureResult
from biz.dfch.specmgr.general.prompts.repair import repair
from biz.dfch.specmgr.general.resources.config import config_info
from biz.dfch.specmgr.general.tools import _domains
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools.delete import delete
from biz.dfch.specmgr.set.tools._cache import reset_set_cache
from biz.dfch.specmgr.svg.models.v1._block import NOT_ADOPTED_MESSAGE
from biz.dfch.specmgr.svg.tools import _cache as svg_cache_module
from biz.dfch.specmgr.svg.tools._paths import SvgNotFoundError
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.svg.tools.list_svg import list_svg

from ._helpers import PLAIN_BODY, TempDocsTestCase, document, frontmatter_text
from .test_get_list_svg import _rejected_files

_DELETE_MODULE = __import__("biz.dfch.specmgr.general.tools.delete", fromlist=["delete"])

_SVG = "svg"
_ID = "0f3a9c1e-5b7d-4e2a-9c41-7d1e2f3a4b5c"
_OTHER_ID = "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d"
_REPO_ROOT = Path(__file__).resolve().parents[3]

runner = CliRunner()


class TestDeleteSvg(TempDocsTestCase):
    """``delete(type="svg")`` (Task 160.100, ACC-018)."""

    def test_delete_removes_the_en_file_and_returns_its_path(self) -> None:
        path = self.place(document(PLAIN_BODY), _ID, slug="order-flow")
        other = self.place(document(PLAIN_BODY, frontmatter_text(id=_OTHER_ID)), _OTHER_ID)
        variant = self.place(document(PLAIN_BODY), _ID, slug="order-flow", language="de")

        result = delete(id=_ID, type=_SVG)

        self.assertEqual(result, str(path))
        self.assertFalse(path.exists())
        self.assertTrue(other.exists())
        self.assertTrue(variant.exists())
        with self.assertRaises(SvgNotFoundError):
            get_svg(_ID)
        self.assertEqual([row.id for row in list_svg().results], [_OTHER_ID])

    def test_delete_with_a_language_removes_only_the_variant(self) -> None:
        en = self.place(document(PLAIN_BODY), _ID, slug="order-flow")
        en_bytes = en.read_bytes()
        languages = ("de", "fr")  # fr: feat-298 Task 120.135, ACC-002

        for language in languages:
            with self.subTest(language=language):
                # fresh variants per subtest: the other language's variant exists before the delete
                variants = {
                    variant_language: self.place(
                        document(PLAIN_BODY), _ID, slug="order-flow", language=variant_language
                    )
                    for variant_language in languages
                }
                variant = variants[language]
                other_language = next(code for code in languages if code != language)
                other_path = variants[other_language]
                other_bytes = other_path.read_bytes()

                result = delete(id=_ID, type=_SVG, language=language)

                self.assertEqual(result, str(variant))
                self.assertFalse(variant.exists())
                self.assertTrue(other_path.exists())
                self.assertEqual(other_path.read_bytes(), other_bytes)
                self.assertEqual(get_svg(_ID, language=other_language).frontmatter.id, _ID)
                self.assertEqual(en.read_bytes(), en_bytes)
                with self.assertRaises(SvgNotFoundError):
                    delete(id=_ID, type=_SVG, language=language)

    def test_delete_invalidates_the_document_and_the_embedding_cache_entry(self) -> None:
        path = self.place(document(PLAIN_BODY), _ID)
        get_svg(_ID)  # warm the document cache
        self.assertIn(path.resolve(), svg_cache_module._cache._entries)  # pylint: disable=protected-access

        with (
            mock.patch.object(
                _DELETE_MODULE, "invalidate_svg_cache", wraps=_DELETE_MODULE.invalidate_svg_cache
            ) as document_spy,
            mock.patch.object(
                _DELETE_MODULE, "invalidate_embedding_cache", wraps=_DELETE_MODULE.invalidate_embedding_cache
            ) as embedding_spy,
        ):
            delete(id=_ID, type=_SVG)

        document_spy.assert_called_once_with(path)
        embedding_spy.assert_called_once_with(_SVG, path)
        self.assertNotIn(path.resolve(), svg_cache_module._cache._entries)  # pylint: disable=protected-access

    def test_an_unknown_id_and_a_block_less_file_are_not_found(self) -> None:
        with self.assertRaises(SvgNotFoundError):
            delete(id=_ID, type=_SVG)
        # Like a markdown document that fails to parse: the content-based lookup does not find it, and
        # the file stays; the recovery is ``adopt_svg`` (REQ-016).
        broken = self.place(PLAIN_BODY, _ID)
        with self.assertRaises(SvgNotFoundError):
            delete(id=_ID, type=_SVG)
        self.assertTrue(broken.exists())

    def test_invalid_ids_and_languages_raise_before_any_file_access(self) -> None:
        for kwargs in (
            {"id": "../etc"},
            {"id": "not-a-uuid"},
            {"id": "svg-" + _ID},
            {"id": _ID, "language": "zz"},
            {"id": _ID, "language": "D"},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    delete(type=_SVG, **kwargs)  # type: ignore[arg-type]
        self.assertEqual(list(self.docs_root.iterdir()), [])


class TestRepairSvg(unittest.TestCase):
    """The ``repair`` prompt and the OpenCode repair surface for ``svg`` (Task 160.110)."""

    def test_the_svg_instructions_route_a_block_defect_to_adopt_svg(self) -> None:
        text = repair(_SVG, _ID)

        self.assertIn("`svg` only: a block defect is repaired with `adopt_svg`", text)
        self.assertIn("NEVER write or edit the block by hand", text)
        self.assertIn("`adopt_svg(path=<the document's absolute path>, id=<the document's id>)`", text)
        self.assertIn('validate(type="svg", content=<full raw text>, full=True)', text)
        self.assertIn("leave the specmgr block byte-for-byte as it is", text)
        self.assertIn("req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set/svg", text)
        # The route sits between step 1 and step 2.
        self.assertLess(text.index("## 1. Discover"), text.index("## 1a. `svg` only"))
        self.assertLess(text.index("## 1a. `svg` only"), text.index("## 2. Read the raw file"))
        self.assertNotIn("$", text.replace("$type", ""))

    def test_two_blocks_and_a_foreign_id_go_to_the_raw_file_repair(self) -> None:
        # feat-275-svg Task 190.150 (review G1): `adopt_svg` rejects exactly these two cases
        text = " ".join(repair(_SVG, _ID).split())

        self.assertIn(
            '**More than one block, or `id="specmgr"` on another element** -- the `error` says the file has more '
            "than one specmgr block",
            text,
        )
        self.assertIn("`adopt_svg` rejects exactly these two cases (like `create_svg`), so do NOT call it", text)
        self.assertIn("remove the extra block (keep the one block that holds this document's frontmatter", text)
        self.assertIn("or give the other element another `id`", text)
        route = text[text.index("## 1a.") : text.index("## 2. Read the raw file")]
        invalid_block = route[route.index("**A missing or invalid block**") : route.index("**A defect in the body**")]
        self.assertNotIn("more than one block", invalid_block)
        self.assertNotIn('`id="specmgr"` on another element', invalid_block)

    def test_restoring_final_takes_two_steps(self) -> None:
        # feat-275-svg Task 190.150 (review G4): the svg state machine has no `draft -> final`
        text = " ".join(repair(_SVG, _ID).split())

        self.assertIn("The `svg` status machine has no `draft -> final`", text)
        self.assertIn("call `set_status` twice, first with `review`, then with `final`", text)

    def test_every_other_domain_has_no_svg_route(self) -> None:
        for domain in WHOLE_BODY_DOMAINS:
            if domain == _SVG:
                continue
            with self.subTest(domain=domain):
                text = repair(domain)
                self.assertNotIn("1a.", text)
                self.assertNotIn("adopt_svg", text)
                self.assertIn("`$type`".replace("$type", domain), text)
                self.assertIn("\n\n## 2. Read the raw file", text)
                self.assertNotIn("\n\n\n", text)

    def test_the_opencode_repair_surface_names_svg_and_adopt_svg(self) -> None:
        for relative in (
            ".opencode/command/repair.md",
            ".opencode/skill/repair/SKILL.md",
            ".opencode/agent/doc-repairer.md",
        ):
            with self.subTest(file=relative):
                text = (_REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("/txt/set/svg)", text.replace("`", "").replace("\n", "").replace(" ", ""))
                self.assertIn("adopt_svg", text)
                self.assertIn("block by hand", " ".join(text.split()))


class _LintSvgBase(TempDocsTestCase):
    """Runs ``specmgr lint`` with the temporary docs root's parent as the working directory."""

    def invoke(self, *args: str) -> Result:
        self.enterContext(contextlib.chdir(self.parent))
        result = runner.invoke(app, ["lint", *args])
        return result

    def relative(self, path: Path) -> str:
        result = str(path.relative_to(self.parent))
        return result

    def put(self, relative: str, text: str) -> Path:
        path = self.parent / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = path
        return result


class TestLintSvg(_LintSvgBase):
    """``specmgr lint`` for ``svg`` (Task 160.120, ACC-016)."""

    def test_a_valid_sharded_svg_passes(self) -> None:
        path = self.place(document(PLAIN_BODY), _ID)

        result = self.invoke(self.relative(path))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.output)

    def test_an_invalid_block_fails_with_the_repair_pointer(self) -> None:
        text = document(PLAIN_BODY).replace("status: draft", "status: published")
        path = self.place(text, _ID)

        result = self.invoke(self.relative(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(f"{self.relative(path)} (svg): ", result.output)
        self.assertIn(f"  repair via: /repair svg {_ID}", result.output)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.output)

    def test_misplaced_files_are_layout_violations_and_never_parsed(self) -> None:
        for relative in (
            "docs/svg/x.svg",
            "docs/svg/de/x.svg",
            "docs/svg/en/zz/x.svg",
            "docs/svg/en/ab/cd/x.svg",
        ):
            with self.subTest(path=relative):
                path = self.put(relative, document(PLAIN_BODY))

                with mock.patch.object(_domains, "parse_svg", wraps=_domains.parse_svg) as parse_spy:
                    result = self.invoke(relative)

                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn(f"{relative} (svg): layout violation: ", result.output)
                self.assertIn("move it: mkdir -p ", result.output)
                self.assertNotIn("repair via", result.output)
                self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.output)
                parse_spy.assert_not_called()
                path.unlink()

    def test_a_shard_file_is_parsed_through_the_registry_s_parse_text(self) -> None:
        path = self.place(document(PLAIN_BODY), _ID)

        with mock.patch.object(_domains, "parse_svg", wraps=_domains.parse_svg) as parse_spy:
            result = self.invoke(self.relative(path))

        self.assertEqual(result.exit_code, 0, result.output)
        parse_spy.assert_called_once_with(document(PLAIN_BODY))

    def test_the_type_sweep_and_the_all_sweep_enumerate_the_sharded_svg_files(self) -> None:
        good = self.place(document(PLAIN_BODY), _ID)
        broken = self.place(PLAIN_BODY, _OTHER_ID, slug="broken")
        variant = self.place(document(PLAIN_BODY), _ID, language="de")
        self.put("docs/svg/en/x.svg", PLAIN_BODY)  # outside the shards: not a document of the sweep
        self.put("docs/svg/en/ab/cd/x.svg", PLAIN_BODY)

        for args in (("--type", _SVG), ("--all",)):
            with self.subTest(args=args):
                result = self.invoke(*args)

                self.assertEqual(result.exit_code, 1, result.output)
                self.assertIn("summary: linted=3 failed=1 skipped=0 layout=0", result.output)
                self.assertIn(f"{broken} (svg): {NOT_ADOPTED_MESSAGE}", result.output)
                self.assertIn(f"/repair svg {_OTHER_ID}", result.output)
                self.assertNotIn(str(good), result.output)
                self.assertNotIn(str(variant), result.output)

    def test_the_dir_sweep_classifies_an_svg_language_directory(self) -> None:
        self.place(document(PLAIN_BODY), _ID)
        self.place(document(PLAIN_BODY, frontmatter_text(id=_OTHER_ID)), _OTHER_ID)

        result = self.invoke("--type", _SVG, "--dir", str(self.svg_dir()))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=2 failed=0 skipped=0 layout=0", result.output)


class TestLintGivesTheSameErrorAsListAndGet(_LintSvgBase):
    """ACC-009 and ACC-005 (the lint parts): the same verdict and ``error`` on ``list_svg``, ``get_svg`` and lint."""

    def assert_same_error_on_three_surfaces(self, text: str) -> str:
        path = self.place(text, _ID, slug="order-flow")

        row = list_svg().results[0]
        result = get_svg(_ID)
        linted = self.invoke(self.relative(path))

        self.assertIsInstance(result, ParseFailureResult)
        assert isinstance(result, ParseFailureResult) and row.error is not None
        self.assertEqual(row.error, result.error)
        self.assertEqual(linted.exit_code, 1, linted.output)
        self.assertIn(f"✗ {self.relative(path)} (svg): {result.error}\n", linted.output)
        self.assertEqual(row.path, str(path.resolve()))
        self.assertEqual(result.path, str(path.resolve()))
        self.assertIn(f"/repair svg {_ID}", linted.output)
        path.unlink()
        svg_cache_module.reset_svg_cache()
        error = result.error
        return error

    def test_a_block_less_file_has_the_not_adopted_error_on_all_three_surfaces(self) -> None:
        error = self.assert_same_error_on_three_surfaces(PLAIN_BODY)

        self.assertEqual(error, NOT_ADOPTED_MESSAGE)
        self.assertIn("adopt_svg", error)
        self.assertNotIn(_ID, error)

    def test_every_rejected_input_has_the_same_error_on_all_three_surfaces(self) -> None:
        for name, text in _rejected_files().items():
            with self.subTest(case=name):
                self.assert_same_error_on_three_surfaces(text)

    def test_a_block_rewritten_as_escaped_text_is_healthy_for_lint(self) -> None:
        path = self.place(document(PLAIN_BODY).replace("<![CDATA[", "").replace("]]>", ""), _ID)

        result = self.invoke(self.relative(path))

        self.assertEqual(result.exit_code, 0, result.output)

    def test_a_block_truly_written_as_escaped_text_is_healthy_on_all_three_surfaces(self) -> None:
        # Task 250.130 (G4, ACC-009): the YAML holds `<` and `&`, so the escaped block holds `&lt;` and
        # `&amp;`; list_svg, get_svg and lint read the same healthy document with the decoded value.
        value = "a < b & c"
        canonical = document(PLAIN_BODY, frontmatter_text(classification=f"'{value}'"))
        start = canonical.index("<![CDATA[")
        end = canonical.index("]]>") + len("]]>")
        cdata = canonical[start + len("<![CDATA[") : end - len("]]>")]
        escaped_text = cdata.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.assertIn("&lt;", escaped_text)
        self.assertIn("&amp;", escaped_text)
        path = self.place(canonical[:start] + escaped_text + canonical[end:], _ID, slug="order-flow")

        row = list_svg().results[0]
        result = get_svg(_ID)
        linted = self.invoke(self.relative(path))

        self.assertIsNone(row.error)
        self.assertEqual(row.id, _ID)
        self.assertNotIsInstance(result, ParseFailureResult)
        self.assertEqual(result.frontmatter.id, _ID)
        self.assertEqual(result.frontmatter.classification, value)
        self.assertEqual(row.title, result.title)
        self.assertEqual(linted.exit_code, 0, linted.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", linted.output)

    def test_invalid_utf8_is_reported_like_a_markdown_document(self) -> None:
        svg_path = self.place("", _ID)
        svg_path.write_bytes(b"\xff\xfe<svg/>")
        set_path = self.docs_root / "set" / "en" / _ID[:2] / f"{_ID}-placed.md"
        set_path.parent.mkdir(parents=True)
        set_path.write_bytes(b"\xff\xfe<svg/>")
        reset_set_cache()
        self.addCleanup(reset_set_cache)

        svg_result = self.invoke(self.relative(svg_path))
        set_result = self.invoke(self.relative(set_path))

        self.assertEqual(svg_result.exit_code, 1, svg_result.output)
        self.assertEqual(set_result.exit_code, 1, set_result.output)
        svg_error = svg_result.output.split(" (svg): ", 1)[1].split("\n", 1)[0]
        set_error = set_result.output.split(" (set): ", 1)[1].split("\n", 1)[0]
        self.assertTrue(svg_error.startswith("not valid utf-8: "), svg_error)
        self.assertEqual(svg_error, set_error)
        self.assertIn(f"/repair svg {_ID}", svg_result.output)


class TestConfigListsSvg(TempDocsTestCase):
    """``specmgr://config`` lists the ``svg`` base directory (Task 160.130)."""

    def test_the_svg_entry_is_the_shared_docs_root_s_en_directory(self) -> None:
        domains = config_info().domains

        self.assertEqual(list(domains)[-2:], ["set", _SVG])
        entry = domains[_SVG]
        self.assertEqual(entry.base_dir, str((self.docs_root / "svg" / "en").resolve()))
        self.assertEqual(entry.env_var, DOCS_DIR_ENV_VAR)
        self.assertTrue(entry.env_var_set)


if __name__ == "__main__":
    unittest.main()
