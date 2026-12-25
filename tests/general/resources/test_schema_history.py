# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""The resource template ``specmgr://schema-history/{type}`` (feat-326-related-artifacts Phase 110, REQ-015, ACC-013).

- It is registered once, as a ``text/markdown`` template with the parameter ``type``, and listed in ``server.py``'s
  module docstring.
- For each of the 15 registry types it returns the packaged ``<domain>/data/<d>_schema_history.md`` verbatim,
  resolved through the type's frontmatter class (``SCHEMA_HISTORY_FILE``), and every conversion of what it returns
  starts with the set-version-and-validate step.
- An unknown type is a ``ValueError`` before any file access; the MCP read of an unknown type is an error that
  names the URI.
- A broken history (a current version without an entry, a constant that is not the newest entry of its major) is
  an error of the resource too, never a silently served file.
- The URI a version error names is the URI this template serves.
"""

from __future__ import annotations

import asyncio
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr import server as server_module
from biz.dfch.specmgr.general.resources import schema_history as module
from biz.dfch.specmgr.general.resources.schema_history import frontmatter_class, schema_history
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.models.md._util import SCHEMA_HISTORY_URI_PREFIX
from biz.dfch.specmgr.models.md.schema_history import CONVERSION_FIRST_STEP, parse_schema_history
from biz.dfch.specmgr.server import mcp
from tests.models.md._schema_history_fixtures import injected_history

_URI_TEMPLATE = "specmgr://schema-history/{type}"
_SRC = Path(__file__).resolve().parents[3] / "src" / "biz" / "dfch" / "specmgr"


def _registered_template():
    result = [t for t in mcp._resource_manager.list_templates() if t.uri_template == _URI_TEMPLATE]
    assert len(result) == 1, f"expected exactly one registration for {_URI_TEMPLATE}, got {len(result)}"
    return result[0]


class TestRegistration(unittest.TestCase):
    def test_is_registered_as_a_markdown_template_with_the_type_parameter(self) -> None:
        template = _registered_template()

        self.assertEqual(template.name, "schema_history")
        self.assertEqual(template.mime_type, "text/markdown")
        self.assertEqual(list(template.parameters["properties"]), ["type"])

    def test_is_exposed_in_the_resources_package(self) -> None:
        import biz.dfch.specmgr.general.resources as general_resources

        self.assertIs(general_resources.schema_history, module)
        self.assertIn("schema_history", general_resources.__all__)

    def test_server_docstring_lists_the_template(self) -> None:
        self.assertIn(_URI_TEMPLATE, server_module.__doc__)

    def test_the_uri_prefix_of_the_version_errors_is_the_template_prefix(self) -> None:
        self.assertEqual(_URI_TEMPLATE, SCHEMA_HISTORY_URI_PREFIX + "{type}")


class TestContent(unittest.TestCase):
    def test_every_registry_type_returns_its_packaged_file_verbatim(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                packaged = _SRC / doc_type / "data" / f"{doc_type}_schema_history.md"

                result = schema_history(doc_type)

                self.assertEqual(result, packaged.read_text(encoding="utf-8"))

    def test_the_file_comes_from_the_frontmatter_class(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                cls = frontmatter_class(doc_type)

                self.assertEqual(cls.model_fields["type"].default, doc_type)
                self.assertEqual(
                    cls.SCHEMA_HISTORY_FILE, (f"biz.dfch.specmgr.{doc_type}", f"{doc_type}_schema_history.md")
                )

    def test_the_returned_history_lists_the_current_version_first_and_every_conversion_starts_with_the_first_step(
        self,
    ) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(doc_type=doc_type):
                history = parse_schema_history(schema_history(doc_type), source=doc_type)

                self.assertEqual(history.versions[0], frontmatter_class(doc_type).SCHEMA_VERSION)
                for entry in history.entries:
                    self.assertTrue(entry.sections["Conversion"].startswith(CONVERSION_FIRST_STEP))

    def test_reads_through_the_mcp_server(self) -> None:
        contents = asyncio.run(mcp.read_resource("specmgr://schema-history/uc"))

        self.assertEqual(len(contents), 1)
        self.assertEqual(contents[0].mime_type, "text/markdown")
        self.assertEqual(contents[0].content, schema_history("uc"))


class TestUnknownType(unittest.TestCase):
    def test_an_unknown_type_is_a_value_error_before_any_file_access(self) -> None:
        for bad in ("zz", "REQ", "adr", "", "../req", "req/x", "feat-1"):
            with self.subTest(doc_type=bad):
                with mock.patch.object(
                    module, "schema_history_path", side_effect=AssertionError("no file access for an unknown type")
                ):
                    with self.assertRaises(ValueError) as caught:
                        schema_history(bad)
                self.assertIn("unknown document type", str(caught.exception))
                self.assertIn(", ".join(WHOLE_BODY_DOMAINS), str(caught.exception))

    def test_an_mcp_read_of_an_unknown_type_is_an_error_naming_the_uri(self) -> None:
        with self.assertRaises(Exception) as caught:
            asyncio.run(mcp.read_resource("specmgr://schema-history/zz"))

        self.assertIn("specmgr://schema-history/zz", str(caught.exception))


class TestBrokenHistoryIsAnError(unittest.TestCase):
    """The resource checks the history before it serves the file (ACC-013, with a monkeypatched version or history)."""

    def test_a_current_version_without_an_entry_is_an_error(self) -> None:
        cls = frontmatter_class("req")
        with mock.patch.object(cls, "SCHEMA_VERSION", "1.2.0"):
            with self.assertRaises(RuntimeError) as caught:
                schema_history("req")

        self.assertIn("is not the newest schema history entry", str(caught.exception))

    def test_a_constant_that_is_not_the_newest_entry_of_its_major_is_an_error(self) -> None:
        cls = frontmatter_class("dec")
        with mock.patch.object(cls, "schema_history", injected_history("1.2.0", "1.1.0", "1.0.0")):
            with self.assertRaises(RuntimeError) as caught:
                schema_history("dec")

        self.assertIn("'1.1.0' is not the newest schema history entry", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
