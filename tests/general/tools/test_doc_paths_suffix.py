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

"""Tests for the per-domain document file suffix of the shared path helpers (feat-275, Tasks 110.100/110.120).

``general.tools._doc_paths`` gained a keyword-only ``suffix`` parameter
(default ``DEFAULT_DOC_SUFFIX``, ``.md``) on ``sharded_doc_path``,
``sharded_variant_path``, ``new_variant_path``, ``assert_variant_absent``,
``iter_doc_paths``, ``iter_doc_paths_all_languages``, ``find_doc_path_by_id``
and ``find_parse_failure``; ``general.tools._domains.WholeBodyDomain`` gained
a ``suffix`` field (default ``.md``). These tests exercise the ``.svg``
suffix directly (no ``svg`` domain is registered in Phase 110) and pin that
the default keeps the ``.md`` behavior unchanged: a ``.md`` listing never
yields an ``.svg`` file, and the other way round.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from biz.dfch.specmgr.general.tools._doc_paths import (
    DEFAULT_DOC_SUFFIX,
    DocNotFoundError,
    assert_variant_absent,
    find_doc_path_by_id,
    find_parse_failure,
    iter_doc_paths,
    iter_doc_paths_all_languages,
    new_variant_path,
    sharded_doc_path,
    sharded_variant_path,
)
from biz.dfch.specmgr.general.tools._domains import (
    WHOLE_BODY_DOMAINS,
    WholeBodyDomain,
    whole_body_domain,
)

#: The non-default suffix the tests exercise.
_SVG = ".svg"

#: The default (markdown) suffix.
_MD = ".md"

#: The domain name Task 130.100 registers with the ``.svg`` suffix (the only
#: entry allowed to differ from ``.md`` once it exists).
_SVG_DOMAIN = "svg"

#: A fixed canonical id (shard ``de``).
_TARGET_ID = "deadbeef-0000-0000-0000-000000000000"

#: A second canonical id (shard ``ab``).
_OTHER_ID = "abcdef01-0000-0000-0000-000000000000"

#: Suffix values the shape assert rejects.
_INVALID_SUFFIXES = ("svg", "", ".", "./svg", ".a/b", ".a\\b", ".*", ".s?g", ".tar.gz", "..svg", " .svg")


class _FakeDoc:
    """Minimal stand-in for a parsed document, holding just an id."""

    def __init__(self, id_: str | None) -> None:
        self.id = id_


def _read_fake(path: Path) -> _FakeDoc:
    """``read_fn``: the file's stripped text is the id; ``BROKEN`` is a structural parse failure."""
    stripped = path.read_text(encoding="utf-8").strip()
    if stripped == "BROKEN":
        raise AssertionError("simulated structural parse failure")
    return _FakeDoc(id_=stripped or None)


def _get_id(doc: _FakeDoc) -> str | None:
    return doc.id


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class TestDefaultSuffix(unittest.TestCase):
    """The default is ``.md`` and the suffix shape is asserted on every helper."""

    def test_the_default_suffix_is_md(self):
        self.assertEqual(DEFAULT_DOC_SUFFIX, _MD)

    def test_invalid_suffixes_are_rejected_by_every_helper(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = _write(base / "en" / "de" / f"{_TARGET_ID}-x.md", _TARGET_ID)
            calls = {
                "sharded_doc_path": lambda s: sharded_doc_path(base / "en", _TARGET_ID, "x", suffix=s),
                "sharded_variant_path": lambda s: sharded_variant_path(base / "de", source, _TARGET_ID, suffix=s),
                "new_variant_path": lambda s: new_variant_path(
                    base / "de", source, _TARGET_ID, "de", "req", "req", _never_found, _read_fake, suffix=s
                ),
                "assert_variant_absent": lambda s: assert_variant_absent(
                    base / "de", _TARGET_ID, "de", "req", "req", base / "x", _never_found, _read_fake, suffix=s
                ),
                "iter_doc_paths": lambda s: iter_doc_paths(base / "en", suffix=s),
                "iter_doc_paths_all_languages": lambda s: iter_doc_paths_all_languages(base, suffix=s),
                "find_doc_path_by_id": lambda s: find_doc_path_by_id(
                    base / "en", _TARGET_ID, _read_fake, _get_id, suffix=s
                ),
                "find_parse_failure": lambda s: find_parse_failure(base / "en", _TARGET_ID, _read_fake, suffix=s),
            }
            for name, call in calls.items():
                for suffix in _INVALID_SUFFIXES:
                    with self.subTest(helper=name, suffix=suffix), self.assertRaises(AssertionError):
                        call(suffix)
                with self.subTest(helper=name, suffix=1), self.assertRaises(AssertionError):
                    call(1)

    def test_the_suffix_is_keyword_only(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(TypeError):
            iter_doc_paths(Path(tmp), _SVG)  # type: ignore[misc]  # pylint: disable=too-many-function-args


def _never_found(base_dir: Path, id_: str) -> Path:
    raise DocNotFoundError(f"no document {id_!r} under {base_dir}")


class TestShardedDocPathSuffix(unittest.TestCase):
    """``sharded_doc_path`` builds ``<base>/<shard>/<id>-<slug><suffix>``."""

    def test_svg_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"

            result = sharded_doc_path(base, _TARGET_ID, "my-diagram", suffix=_SVG)

            self.assertEqual(result, base / "de" / f"{_TARGET_ID}-my-diagram.svg")
            self.assertTrue(result.parent.is_dir())
            self.assertFalse(result.exists())

    def test_default_is_unchanged_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"

            self.assertEqual(sharded_doc_path(base, _TARGET_ID, "x"), base / "de" / f"{_TARGET_ID}-x.md")
            self.assertEqual(sharded_doc_path(base, _TARGET_ID, "x", suffix=_MD), base / "de" / f"{_TARGET_ID}-x.md")


class TestShardedVariantPathSuffix(unittest.TestCase):
    """``sharded_variant_path`` reuses the EN basename and asserts it carries the suffix."""

    def test_svg_source_with_svg_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.svg"
            variant_base = Path(tmp) / "fr"

            result = sharded_variant_path(variant_base, source, _TARGET_ID, suffix=_SVG)

            self.assertEqual(result, variant_base / "de" / source.name)
            self.assertTrue(result.parent.is_dir())

    def test_suffix_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            svg_source = Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.svg"
            md_source = Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.md"
            variant_base = Path(tmp) / "fr"
            with self.assertRaises(AssertionError):
                sharded_variant_path(variant_base, svg_source, _TARGET_ID)
            with self.assertRaises(AssertionError):
                sharded_variant_path(variant_base, md_source, _TARGET_ID, suffix=_SVG)
            self.assertFalse(variant_base.exists())

    def test_default_md_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.md"
            variant_base = Path(tmp) / "fr"

            self.assertEqual(sharded_variant_path(variant_base, source, _TARGET_ID), variant_base / "de" / source.name)


class TestNewVariantPathSuffix(unittest.TestCase):
    """``new_variant_path`` (and its guard ``assert_variant_absent``) with the ``.svg`` suffix."""

    def _find_svg(self, base_dir: Path, id_: str) -> Path:
        result = find_doc_path_by_id(base_dir, id_, _read_fake, _get_id, suffix=_SVG)
        return result

    def test_absent_variant_returns_the_target_and_creates_its_shard(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = _write(Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.svg", _TARGET_ID)
            variant_base = Path(tmp) / "fr"

            result = new_variant_path(
                variant_base, source, _TARGET_ID, "fr", "tst", "tst", self._find_svg, _read_fake, suffix=_SVG
            )

            self.assertEqual(result, variant_base / "de" / source.name)
            self.assertTrue(result.parent.is_dir())
            self.assertFalse(result.exists())

    def test_existing_svg_variant_in_another_shard_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = _write(Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.svg", _TARGET_ID)
            variant_base = Path(tmp) / "fr"
            existing = _write(variant_base / "ab" / f"{_TARGET_ID}-x.svg", _TARGET_ID)

            with self.assertRaises(FileExistsError) as ctx:
                new_variant_path(
                    variant_base, source, _TARGET_ID, "fr", "tst", "tst", self._find_svg, _read_fake, suffix=_SVG
                )

            self.assertIn(str(existing), str(ctx.exception))
            self.assertFalse((variant_base / "de").exists())

    def test_broken_svg_variant_in_another_shard_is_found_by_the_parse_failure_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = _write(Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.svg", _TARGET_ID)
            variant_base = Path(tmp) / "fr"
            broken = _write(variant_base / "ab" / f"{_TARGET_ID}-x.svg", "BROKEN")

            with self.assertRaises(FileExistsError) as ctx:
                new_variant_path(
                    variant_base, source, _TARGET_ID, "fr", "tst", "tst", self._find_svg, _read_fake, suffix=_SVG
                )

            self.assertIn(str(broken), str(ctx.exception))
            self.assertIn("fails to parse", str(ctx.exception))
            self.assertIn(f"/repair tst {_TARGET_ID}", str(ctx.exception))

    def test_the_md_default_probe_does_not_see_a_broken_svg_variant(self):
        """The guard's parse-failure probe lists the domain's own suffix only: with the ``.md`` default a broken
        ``.svg`` file is invisible to it (the pin that the suffix reaches ``find_parse_failure``)."""
        with tempfile.TemporaryDirectory() as tmp:
            variant_base = Path(tmp) / "fr"
            _write(variant_base / "ab" / f"{_TARGET_ID}-x.svg", "BROKEN")
            target = variant_base / "de" / f"{_TARGET_ID}-x.md"

            assert_variant_absent(variant_base, _TARGET_ID, "fr", "tst", "tst", target, _never_found, _read_fake)

            with self.assertRaises(FileExistsError):
                assert_variant_absent(
                    variant_base, _TARGET_ID, "fr", "tst", "tst", target, _never_found, _read_fake, suffix=_SVG
                )

    def test_source_suffix_mismatch_is_rejected_before_any_directory_is_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = _write(Path(tmp) / "en" / "de" / f"{_TARGET_ID}-x.svg", _TARGET_ID)
            variant_base = Path(tmp) / "fr"

            with self.assertRaises(AssertionError):
                new_variant_path(variant_base, source, _TARGET_ID, "fr", "tst", "tst", _never_found, _read_fake)

            self.assertFalse(variant_base.exists())


class TestIterDocPathsSuffix(unittest.TestCase):
    """``iter_doc_paths``/``iter_doc_paths_all_languages`` list exactly the files of the given suffix."""

    def _seed(self, base: Path) -> dict[str, Path]:
        paths = {
            "en_svg": _write(base / "en" / "de" / f"{_TARGET_ID}-a.svg", _TARGET_ID),
            "en_svg_other": _write(base / "en" / "ab" / f"{_OTHER_ID}-b.svg", _OTHER_ID),
            "en_md": _write(base / "en" / "de" / f"{_TARGET_ID}-a.md", _TARGET_ID),
            "fr_svg": _write(base / "fr" / "de" / f"{_TARGET_ID}-a.svg", _TARGET_ID),
            "fr_md": _write(base / "fr" / "ab" / f"{_OTHER_ID}-b.md", _OTHER_ID),
            # never listed, whatever the suffix: flat, non-hex shard, too deep, no language dir
            "flat_svg": _write(base / "en" / f"{_TARGET_ID}-flat.svg", _TARGET_ID),
            "nonhex_svg": _write(base / "en" / "zz" / f"{_TARGET_ID}-zz.svg", _TARGET_ID),
            "deep_svg": _write(base / "en" / "ab" / "cd" / f"{_TARGET_ID}-deep.svg", _TARGET_ID),
            "root_svg": _write(base / f"{_TARGET_ID}-root.svg", _TARGET_ID),
            "svg_like": _write(base / "en" / "ab" / f"{_OTHER_ID}-c.svgz", _OTHER_ID),
        }
        return paths

    def test_svg_listing_of_one_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            paths = self._seed(base)

            result = list(iter_doc_paths(base / "en", suffix=_SVG))

            self.assertEqual(result, [paths["en_svg_other"], paths["en_svg"]])

    def test_default_listing_is_md_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            paths = self._seed(base)

            self.assertEqual(list(iter_doc_paths(base / "en")), [paths["en_md"]])
            self.assertEqual(list(iter_doc_paths(base / "en", suffix=_MD)), [paths["en_md"]])

    def test_svg_listing_of_every_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            paths = self._seed(base)

            result = list(iter_doc_paths_all_languages(base, suffix=_SVG))

            self.assertEqual(result, sorted([paths["en_svg"], paths["en_svg_other"], paths["fr_svg"]]))

    def test_default_all_languages_listing_is_md_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            paths = self._seed(base)

            self.assertEqual(list(iter_doc_paths_all_languages(base)), sorted([paths["en_md"], paths["fr_md"]]))

    def test_missing_directory_yields_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(list(iter_doc_paths(Path(tmp) / "missing", suffix=_SVG)), [])
            self.assertEqual(list(iter_doc_paths_all_languages(Path(tmp) / "missing", suffix=_SVG)), [])


class TestFindDocPathByIdSuffix(unittest.TestCase):
    """``find_doc_path_by_id`` resolves an id over the listing of the given suffix only."""

    def test_svg_document_is_found_with_the_svg_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            path = _write(base / "de" / f"{_TARGET_ID}-x.svg", _TARGET_ID)

            self.assertEqual(find_doc_path_by_id(base, _TARGET_ID, _read_fake, _get_id, suffix=_SVG), path)

    def test_misplaced_svg_document_is_found_by_the_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            path = _write(base / "ab" / f"{_TARGET_ID}-x.svg", _TARGET_ID)

            self.assertEqual(find_doc_path_by_id(base, _TARGET_ID, _read_fake, _get_id, suffix=_SVG), path)

    def test_reconcile_gets_the_svg_listing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            svg = _write(base / "de" / f"{_TARGET_ID}-x.svg", _TARGET_ID)
            _write(base / "de" / f"{_TARGET_ID}-x.md", _TARGET_ID)
            seen: list[list[Path]] = []

            find_doc_path_by_id(
                base, _TARGET_ID, _read_fake, _get_id, lambda paths: seen.append(list(paths)), suffix=_SVG
            )

            self.assertEqual(seen, [[svg]])

    def test_default_md_lookup_never_resolves_an_svg_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            _write(base / "de" / f"{_TARGET_ID}-x.svg", _TARGET_ID)

            with self.assertRaises(DocNotFoundError):
                find_doc_path_by_id(base, _TARGET_ID, _read_fake, _get_id)

    def test_svg_lookup_never_resolves_an_md_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            md = _write(base / "de" / f"{_TARGET_ID}-x.md", _TARGET_ID)

            with self.assertRaises(DocNotFoundError):
                find_doc_path_by_id(base, _TARGET_ID, _read_fake, _get_id, suffix=_SVG)
            self.assertEqual(find_doc_path_by_id(base, _TARGET_ID, _read_fake, _get_id), md)


class TestFindParseFailureSuffix(unittest.TestCase):
    """``find_parse_failure`` probes the listing of the given suffix only."""

    def test_broken_svg_document_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            path = _write(base / "de" / f"{_TARGET_ID}-x.svg", "BROKEN")

            result = find_parse_failure(base, _TARGET_ID, _read_fake, suffix=_SVG)

            self.assertEqual(result, (path, "simulated structural parse failure"))

    def test_default_md_probe_ignores_a_broken_svg_document(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            _write(base / "de" / f"{_TARGET_ID}-x.svg", "BROKEN")

            self.assertIsNone(find_parse_failure(base, _TARGET_ID, _read_fake))

    def test_an_md_name_match_does_not_make_the_svg_probe_ambiguous(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "en"
            path = _write(base / "de" / f"{_TARGET_ID}-x.svg", "BROKEN")
            md = _write(base / "de" / f"{_TARGET_ID}-x.md", "BROKEN")

            self.assertEqual(find_parse_failure(base, _TARGET_ID, _read_fake, suffix=_SVG)[0], path)
            self.assertEqual(find_parse_failure(base, _TARGET_ID, _read_fake)[0], md)


class TestWholeBodyDomainSuffix(unittest.TestCase):
    """``WholeBodyDomain.suffix``: ``.md`` by default, shape-asserted, ``.md`` for every markdown domain."""

    def _domain(self, **kwargs: object) -> WholeBodyDomain:
        return WholeBodyDomain(
            name="tst",
            base_dir=Path,
            iter_paths=iter_doc_paths,
            load_by_id=lambda base_dir, id_: (base_dir, id_),
            parse_text=str,
            **kwargs,  # type: ignore[arg-type]
        )

    def test_the_field_defaults_to_md(self):
        self.assertEqual(self._domain().suffix, DEFAULT_DOC_SUFFIX)

    def test_a_non_default_suffix_is_kept(self):
        self.assertEqual(self._domain(suffix=_SVG).suffix, _SVG)

    def test_an_invalid_suffix_is_rejected(self):
        # feat-275-svg Task 190.170: the shared `_doc_paths._assert_suffix` check (a second dot, a glob character)
        for suffix in ("svg", ".", ".a/b", ".a\\b", ".s.vg", ".svg*", ".s?g"):
            with self.subTest(suffix=suffix), self.assertRaises(AssertionError):
                self._domain(suffix=suffix)

    def test_every_registered_markdown_domain_has_the_md_suffix(self):
        """Behavior-preserving pin: every domain registered today is a markdown domain with the ``.md`` suffix
        (``svg``, registered by Task 130.100 with ``.svg``, is the only name allowed to differ)."""
        for name in WHOLE_BODY_DOMAINS:
            if name == _SVG_DOMAIN:
                continue
            with self.subTest(domain=name):
                self.assertEqual(whole_body_domain(name).suffix, _MD)


if __name__ == "__main__":
    unittest.main()
