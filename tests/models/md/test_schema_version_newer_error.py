# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""feat-326 REQ-014: the newer-version case is recognised structurally, never by text.

The version validator raises ``SchemaVersionNewerError`` (a ``ValueError`` subclass, so the rendered text is the
frozen one of DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2); ``is_schema_version_newer`` finds it in the exception chain
of a parse, through the enrichment and the tool wrapping, which ``specmgr lint`` and ``adopt_svg`` rely on.
"""

from __future__ import annotations

import unittest

from pydantic import ValidationError

from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS, whole_body_domain
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.models.md._errors import wrap_tool_errors
from biz.dfch.specmgr.models.md._util import (
    VERSION_NEWER_SIGNATURE,
    SchemaVersionNewerError,
    is_schema_version_newer,
)
from biz.dfch.specmgr.req.models.v1 import ReqFrontmatter


def _parse_error(doc_type: str, version: str) -> Exception:
    """The exception the registry's ``parse_text`` raises for the packaged example at ``version``."""
    domain = whole_body_domain(doc_type)
    text = read_packaged_text(doc_type, "example", domain.suffix.removeprefix("."))
    current = domain.parse_text(text).frontmatter.version
    changed = text.replace(f"version: {current}", f"version: {version}", 1)
    assert changed != text, doc_type
    try:
        domain.parse_text(changed)
    except Exception as ex:  # pylint: disable=broad-exception-caught
        result = ex
        return result
    raise AssertionError(f"{doc_type} {version} parsed")


class TestSchemaVersionNewerError(unittest.TestCase):
    def test_is_a_value_error(self) -> None:
        self.assertTrue(issubclass(SchemaVersionNewerError, ValueError))

    def test_model_validate_keeps_the_type_in_the_error_context(self) -> None:
        with self.assertRaises(ValidationError) as caught:
            ReqFrontmatter.model_validate({"type": "req", "version": "9.0.0"})

        [detail] = caught.exception.errors()
        self.assertIsInstance(detail["ctx"]["error"], SchemaVersionNewerError)
        self.assertTrue(str(detail["ctx"]["error"]).startswith(VERSION_NEWER_SIGNATURE))
        self.assertTrue(is_schema_version_newer(caught.exception))

    def test_every_type_newer_minor_and_major_are_detected(self) -> None:
        for doc_type in WHOLE_BODY_DOMAINS:
            for kind in ("minor", "major"):
                with self.subTest(doc_type=doc_type, kind=kind):
                    major = int(
                        whole_body_domain(doc_type)
                        .parse_text(
                            read_packaged_text(
                                doc_type, "example", whole_body_domain(doc_type).suffix.removeprefix(".")
                            )
                        )
                        .frontmatter.version.split(".")[0]
                    )
                    version = f"{major}.9.0" if kind == "minor" else f"{major + 1}.0.0"
                    error = _parse_error(doc_type, version)
                    self.assertIn(VERSION_NEWER_SIGNATURE, str(error))
                    self.assertTrue(is_schema_version_newer(error))

    def test_history_signature_and_body_errors_are_not_detected(self) -> None:
        for doc_type in ("req", "svg"):
            with self.subTest(doc_type=doc_type):
                self.assertFalse(is_schema_version_newer(_parse_error(doc_type, "1.0.1")))
        self.assertFalse(is_schema_version_newer(ValueError(VERSION_NEWER_SIGNATURE)))
        self.assertFalse(is_schema_version_newer(AssertionError("body error")))

    def test_detected_through_the_tool_wrapping(self) -> None:
        domain = whole_body_domain("req")
        text = read_packaged_text("req", "example").replace("version: 1.1.0", "version: 1.4.0", 1)
        with self.assertRaises(ValidationError) as caught:
            with wrap_tool_errors(domain="req", tool="validate"):
                domain.parse_text(text)

        self.assertTrue(is_schema_version_newer(caught.exception))

    def test_a_cyclic_chain_terminates(self) -> None:
        first = RuntimeError("a")
        second = RuntimeError("b")
        first.__context__ = second
        second.__context__ = first

        self.assertFalse(is_schema_version_newer(first))


if __name__ == "__main__":
    unittest.main()
