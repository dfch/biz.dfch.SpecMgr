# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""End-to-end line-ending tests over the bytes on disk (feat-331, GitHub issue #331, ACC-004/ACC-005).

Every test reads the stored file with ``read_bytes()``, never through a read surface: every read
surface reads with universal newlines and so returns LF whatever the bytes on disk hold. The tests
run the real MCP tool functions and CLI commands in a temporary ``SPECMGR_DOCS_DIR`` /
``SPECMGR_FEAT_DIR``, with the ``txt`` and ``svg`` read caches reset around every test.

- ACC-004 (a): ``create_txt``, ``update`` (whole-body and range mode, also of a document stored
  with CRLF) and ``edit`` with ``\\r\\n`` / lone ``\\r`` in the submitted text leave LF only, and the
  document still parses.
- ACC-004 (b): ``update`` with a body holding a lone surrogate fails and the stored file keeps its
  bytes (``Path.write_text`` truncated it first and then raised, so the document was emptied).
- ACC-004 (c) and ACC-005: ``create_svg`` / ``update`` of an ``svg`` with CRLF content leave LF only
  and no temporary file; a failed write of the temporary file leaves the old file and no temporary
  file.
- ACC-004 (d): the ``mdformat`` MCP tool and the ``specmgr mdformat`` command write a CRLF file that
  is not formatted yet with LF, and leave an already formatted CRLF file byte-unchanged.
- ACC-004 (e): ``specmgr schema`` writes LF only.
"""

from __future__ import annotations

import os
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.commands.schema import _GENERATORS
from biz.dfch.specmgr.feat.tools._paths import FEAT_DIR_ENV_VAR
from biz.dfch.specmgr.general.models import UpdateResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools.edit import edit
from biz.dfch.specmgr.general.tools.mdformat import mdformat as mdformat_tool
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.models.md._markdown import format_markdown_document
from biz.dfch.specmgr.svg.models.v1 import SvgFrontmatter, parse_svg
from biz.dfch.specmgr.svg.tools import _write as svg_write_module
from biz.dfch.specmgr.svg.tools._cache import reset_svg_cache
from biz.dfch.specmgr.svg.tools.create_svg import create_svg
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.txt.models.v1 import TxtDocument, TxtFrontmatter, parse_txt
from biz.dfch.specmgr.txt.tools._cache import reset_txt_cache
from biz.dfch.specmgr.txt.tools.create_txt import create_txt
from biz.dfch.specmgr.txt.tools.get_txt import get_txt

_CR = b"\r"

_TXT_BODY = textwrap.dedent(
    """\
    # Line ending notes

    First paragraph.

    Second paragraph.

    ## Updates

    ### 2026-12-25 00:00:00.000Z - Created

    Initial draft.
    """
)

_SVG_BODY = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">\n'
    "  <title>Order flow</title>\n"
    "  <desc>How an order moves through the shop.</desc>\n"
    '  <rect x="1" y="1" width="8" height="8"/>\n'
    "</svg>\n"
)

#: Not in canonical form: extra spacing and ``1)`` list markers.
_UNFORMATTED_MD = "# Title\n\nSome   text   with    extra  spacing.\n\n1) first item\n2) second item\n"

#: Already in canonical form once read with universal newlines.
_FORMATTED_MD = "# Title\n\nSome text.\n\n- one\n- two\n"


def _crlf(text: str) -> str:
    """Return ``text`` with every ``\\n`` replaced by ``\\r\\n``."""
    result = text.replace("\n", "\r\n")
    return result


class _TempDocsTestCase(unittest.TestCase):
    """A temporary docs root and feat dir, and fresh ``txt``/``svg`` read caches."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.docs_root = self.root / "docs"
        self.docs_root.mkdir()
        feat_dir = self.root / "feat"
        feat_dir.mkdir()
        self.enterContext(
            mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.docs_root), FEAT_DIR_ENV_VAR: str(feat_dir)})
        )
        for reset in (reset_txt_cache, reset_svg_cache):
            reset()
            self.addCleanup(reset)

    def stored(self, type_: str, suffix: str) -> Path:
        """Return the one stored document of ``type_`` (EN)."""
        paths = sorted((self.docs_root / type_ / "en").rglob(f"*{suffix}"))
        self.assertEqual(len(paths), 1, paths)
        result = paths[0]
        return result

    def files_in(self, directory: Path) -> list[str]:
        """Return the sorted names of every entry in ``directory``."""
        result = sorted(path.name for path in directory.iterdir())
        return result

    def assert_lf_only(self, data: bytes) -> None:
        """Fail if ``data`` holds a CR byte."""
        self.assertNotIn(_CR, data, data[:300])


class TestTxtLineEndings(_TempDocsTestCase):
    """ACC-004 (a) and (b) over the ``txt`` domain and the generic ``update``/``edit`` tools."""

    def create(self, body: str = _TXT_BODY) -> tuple[str, Path]:
        """Create a ``txt`` document and return its id and path."""
        result = create_txt(body)
        self.assertIsInstance(result, TxtFrontmatter, result)
        assert isinstance(result, TxtFrontmatter)
        return result.id, self.stored("txt", ".md")

    def assert_parses(self, id_: str, path: Path) -> None:
        """Fail if the stored document does not parse, read from disk and through ``get_txt``."""
        parse_txt(path.read_bytes().decode("utf-8"))
        self.assertIsInstance(get_txt(id_), TxtDocument)

    def test_create_txt_with_crlf_and_a_lone_cr_writes_lf_only(self) -> None:
        content = _crlf(_TXT_BODY).replace("First paragraph.", "First\rparagraph.")

        id_, path = self.create(content)

        data = path.read_bytes()
        self.assert_lf_only(data)
        self.assertTrue(data.endswith(_TXT_BODY.replace("First paragraph.", "First\nparagraph.").encode()))
        self.assert_parses(id_, path)

    def test_update_with_crlf_and_a_lone_cr_writes_lf_only(self) -> None:
        id_, path = self.create()
        content = _crlf(_TXT_BODY).replace("Second paragraph.", "Second\rparagraph.")

        result = update(id=id_, type="txt", content=content)

        self.assertIsInstance(result, UpdateResult, result)
        data = path.read_bytes()
        self.assert_lf_only(data)
        self.assertIn(b"Second\nparagraph.", data)
        self.assert_parses(id_, path)

    def test_range_update_with_crlf_writes_lf_only(self) -> None:
        id_, path = self.create()

        result = update(id=id_, type="txt", content="Replaced\r\nparagraph.\r", offset=3, limit=1)

        self.assertIsInstance(result, UpdateResult, result)
        data = path.read_bytes()
        self.assert_lf_only(data)
        self.assertIn(b"\nReplaced\nparagraph.\n", data)
        self.assert_parses(id_, path)

    def test_update_of_a_document_stored_with_crlf_writes_lf_only(self) -> None:
        for mode in ("whole-body", "range"):
            with self.subTest(mode=mode):
                id_, path = self.create()
                path.write_bytes(_crlf(path.read_bytes().decode("utf-8")).encode("utf-8"))
                self.assertIn(b"\r\n", path.read_bytes())

                if mode == "whole-body":
                    result = update(id=id_, type="txt", content=_TXT_BODY.replace("First", "Changed"))
                else:
                    result = update(id=id_, type="txt", content="Changed paragraph.", offset=3, limit=1)

                self.assertIsInstance(result, UpdateResult, result)
                data = path.read_bytes()
                self.assert_lf_only(data)
                self.assertIn(b"\nChanged paragraph.\n", data)
                self.assert_parses(id_, path)
                path.unlink()
                reset_txt_cache()

    def test_edit_with_crlf_in_new_str_writes_lf_only(self) -> None:
        id_, path = self.create()

        result = edit(id=id_, type="txt", old_str="Initial draft.", new_str="Initial draft.\r\n\r\nMore notes.")

        self.assertIsInstance(result, TxtFrontmatter, result)
        data = path.read_bytes()
        self.assert_lf_only(data)
        self.assertTrue(data.endswith(b"\nInitial draft.\n\nMore notes.\n"), data[-80:])
        self.assert_parses(id_, path)

    def test_update_with_a_lone_surrogate_fails_and_keeps_the_stored_bytes(self) -> None:
        """``validate`` accepts the body; the write raises ``UnicodeEncodeError`` before the file is opened."""
        id_, path = self.create()
        before = path.read_bytes()
        content = _TXT_BODY.replace("Second paragraph.", "Second \ud800 paragraph.")

        with self.assertRaises(UnicodeEncodeError):
            update(id=id_, type="txt", content=content)

        self.assertEqual(path.read_bytes(), before)
        self.assert_parses(id_, path)


class TestSvgLineEndings(_TempDocsTestCase):
    """ACC-004 (c) and ACC-005: the ``svg`` writer's temporary file goes through the helper."""

    def test_create_svg_with_crlf_writes_lf_only_and_no_temporary_file(self) -> None:
        result = create_svg(_crlf(_SVG_BODY))

        self.assertIsInstance(result, SvgFrontmatter, result)
        assert isinstance(result, SvgFrontmatter)
        path = self.stored("svg", ".svg")
        data = path.read_bytes()
        self.assert_lf_only(data)
        self.assertEqual(get_svg(result.id, raw=True), _SVG_BODY)
        self.assertEqual(parse_svg(data.decode("utf-8")).frontmatter, result)
        self.assertEqual(self.files_in(path.parent), [path.name])

    def test_update_svg_with_crlf_writes_lf_only_and_no_temporary_file(self) -> None:
        created = create_svg(_SVG_BODY)
        assert isinstance(created, SvgFrontmatter)
        path = self.stored("svg", ".svg")

        result = update(id=created.id, type="svg", content=_crlf(_SVG_BODY.replace("Order flow", "Order path")))

        self.assertIsInstance(result, UpdateResult, result)
        data = path.read_bytes()
        self.assert_lf_only(data)
        self.assertIn(b"<title>Order path</title>\n", data)
        self.assertEqual(get_svg(created.id, raw=True), _SVG_BODY.replace("Order flow", "Order path"))
        self.assertEqual(self.files_in(path.parent), [path.name])

    def test_a_failed_temporary_write_keeps_the_old_file_and_leaves_no_temporary_file(self) -> None:
        created = create_svg(_SVG_BODY)
        assert isinstance(created, SvgFrontmatter)
        path = self.stored("svg", ".svg")
        before = path.read_bytes()
        written: list[Path] = []

        def fail_after_a_partial_write(target: Path, text: str) -> None:
            """Leave a partial temporary file behind, then fail like a full disk."""
            written.append(target)
            target.write_bytes(text.encode("utf-8")[:10])
            raise OSError("disk full")

        with mock.patch.object(svg_write_module, "write_text_lf", side_effect=fail_after_a_partial_write):
            with self.assertRaises(OSError):
                update(id=created.id, type="svg", content=_crlf(_SVG_BODY.replace("Order flow", "Order path")))

        self.assertEqual(len(written), 1, written)
        self.assertNotEqual(written[0], path)
        self.assertEqual(written[0].parent, path.parent)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.files_in(path.parent), [path.name])


class TestMdformatLineEndings(unittest.TestCase):
    """ACC-004 (d): the ``mdformat`` MCP tool and the ``specmgr mdformat`` command."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.runner = CliRunner()

    def place(self, text: str) -> Path:
        """Write ``text`` with CRLF line endings into a fresh file and return its path."""
        result = self.root / f"doc-{len(list(self.root.iterdir()))}.md"
        result.write_bytes(_crlf(text).encode("utf-8"))
        return result

    def test_the_inputs_are_what_the_tests_assume(self) -> None:
        self.assertEqual(format_markdown_document(_FORMATTED_MD), (False, _FORMATTED_MD))
        self.assertTrue(format_markdown_document(_UNFORMATTED_MD)[0])

    def test_the_tool_writes_an_unformatted_crlf_file_with_lf(self) -> None:
        path = self.place(_UNFORMATTED_MD)

        self.assertTrue(mdformat_tool(str(path)))

        data = path.read_bytes()
        self.assertNotIn(_CR, data)
        self.assertEqual(data.decode("utf-8"), format_markdown_document(_UNFORMATTED_MD)[1])

    def test_the_tool_leaves_a_formatted_crlf_file_byte_unchanged(self) -> None:
        path = self.place(_FORMATTED_MD)
        before = path.read_bytes()

        self.assertFalse(mdformat_tool(str(path)))

        self.assertEqual(path.read_bytes(), before)
        self.assertIn(b"\r\n", before)

    def test_the_command_writes_an_unformatted_crlf_file_with_lf(self) -> None:
        path = self.place(_UNFORMATTED_MD)

        result = self.runner.invoke(app, ["mdformat", str(path)])

        self.assertEqual(result.exit_code, 1, result.output)
        data = path.read_bytes()
        self.assertNotIn(_CR, data)
        self.assertEqual(data.decode("utf-8"), format_markdown_document(_UNFORMATTED_MD)[1])

    def test_the_command_leaves_a_formatted_crlf_file_byte_unchanged(self) -> None:
        path = self.place(_FORMATTED_MD)
        before = path.read_bytes()

        result = self.runner.invoke(app, ["mdformat", str(path)])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(path.read_bytes(), before)


class TestCliGeneratorLineEndings(unittest.TestCase):
    """ACC-004 (e): ``specmgr schema`` into a temporary directory writes LF only."""

    def test_schema_writes_lf_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp)

            result = CliRunner().invoke(app, ["schema", "--output-dir", str(output_dir)])

            self.assertEqual(result.exit_code, 1, result.output)  # every file is new, so "changed"
            paths = sorted(output_dir.glob("*_schema.json"))
            self.assertEqual(len(paths), len(_GENERATORS), paths)  # one schema file per registered doc type
            for path in paths:
                with self.subTest(file=path.name):
                    data = path.read_bytes()
                    self.assertIn(b"\n", data)
                    self.assertNotIn(_CR, data)


if __name__ == "__main__":
    unittest.main()
