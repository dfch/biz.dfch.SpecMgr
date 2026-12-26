# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""feat-189 Phase 135 (Task 135.100): the missing wire-satisfiability pin.

Root cause this test pins (round-trip-rerun.md, feat-189): Phase 120 (C13)
emitted 11 string ``enum`` keys on OBJECT-typed generated-schema nodes (req
``Level.value``, rsk ``Strategy.value``, vcr ``Coverage.value``, vcr
``AcceptanceCriterion``, prb ``Question1``..``Question7``). The MCP SDK
derives every tool's ``outputSchema`` from its return annotation and its
client validates the tool's ``structuredContent`` against that schema with
``jsonschema`` (``mcp.client.session.Session.validate_tool_result``) -- an
object instance can never equal a string ``enum`` member, so the non-raw
``get_prb``/``get_vcr`` (and every other ``get_<d>`` whose document carries
such a node) ALWAYS failed with ``MCP error -32602`` / "Invalid structured
content". The 11 emissions were removed in Phase 135 (closed-set facts
retained in the field/class descriptions; regression-guarded against
re-emission by ``tests/test_schema_metadata_content.py``); this test is the
14-domain pin that the fix actually holds on the wire.

For every whole-body domain (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/
sysrs/txt/set/svg, the shared ``WHOLE_BODY_DOMAINS`` source; the packaged example of
``svg`` is its ``.svg`` file, read by the registry's ``suffix``):

1. parse the domain's packaged example through its own models-level
   ``parse_<d>(text)`` (the same parser every ``parse_<d>``/``get_<d>``
   tool runs) -- the prb example carries 5W2H answers and the vcr example
   carries AC entries, so the previously-breaking nodes are exercised;
2. derive the output schema exactly as the MCP SDK does -- confirmed from
   the installed SDK source
   (``mcp/server/mcpserver/utilities/func_metadata.py``): the return
   annotation is a PEP 604 union (``XDocument | str | ParseFailureResult``),
   so the SDK wraps it in a one-``result``-field model
   (``_create_wrapped_model``) and emits
   ``model.model_json_schema()`` as the tool's ``outputSchema``;
3. build the ``structuredContent`` exactly as the SDK's
   ``FuncMetadata.convert_result`` does for a wrapped return --
   ``{"result": doc}`` validated through that same output model and dumped
   with ``model_dump(mode="json", by_alias=True)``;
4. assert ``jsonschema.validate(structured, schema)`` passes -- the same
   validator class the client's ``validate_tool_result`` compiles
   (``validator_for`` over the schema; no ``$schema`` key, so
   Draft 2020-12).

feat-326 ACC-017 (DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2): the ``version`` schema of every frontmatter is the
``enum`` of the versions the type's schema history lists for the current major. With each type's history patched to
two minors (the current ``M.1.0`` and the older ``M.0.0``), the packaged example at the older ``M.0.0`` passes the
SDK output-schema validation of the non-raw ``get_<d>`` and of ``parse_<d>`` (both derived after the patch, as a
bumped type's registration would derive them); the ``enum`` holds both versions.

``jsonschema`` is already installed (a direct dependency of the ``mcp``
extra -- the same dependency the SDK's own client validation imports); no
new dependency is introduced.
"""

from __future__ import annotations

import importlib
import unittest
from collections.abc import Callable
from contextlib import ExitStack
from typing import Any
from unittest import mock

import jsonschema
from pydantic import BaseModel

from mcp.server.mcpserver.utilities.func_metadata import func_metadata

from biz.dfch.specmgr.dec.tools.get_dec import get_dec
from biz.dfch.specmgr.feat.tools.get_feat import get_feat
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS, whole_body_domain
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.gol.tools.get_gol import get_gol
from biz.dfch.specmgr.prb.tools.get_prb import get_prb
from biz.dfch.specmgr.qa.tools.get_qa import get_qa
from biz.dfch.specmgr.req.tools.get_req import get_req
from biz.dfch.specmgr.rsk.tools.get_rsk import get_rsk
from biz.dfch.specmgr.set.tools.get_set import get_set
from biz.dfch.specmgr.sop.tools.get_sop import get_sop
from biz.dfch.specmgr.svg.tools.get_svg import get_svg
from biz.dfch.specmgr.sysrs.tools.get_sysrs import get_sysrs
from biz.dfch.specmgr.tsk.tools.get_tsk import get_tsk
from biz.dfch.specmgr.txt.tools.get_txt import get_txt
from biz.dfch.specmgr.uc.tools.get_uc import get_uc
from biz.dfch.specmgr.vcr.tools.get_vcr import get_vcr

from .models.md._schema_history_fixtures import injected_history

#: The per-domain ``get_<d>`` tool functions (the raw decorated functions --
#: the ``@mcp.tool()`` decorator returns its argument unchanged), keyed by
#: domain name; the natural dispatch table for this central test, guarded
#: against the shared domain source exactly like every other dispatch table.
_GET_TOOLS: dict[str, Callable[..., Any]] = {
    "req": get_req,
    "uc": get_uc,
    "tsk": get_tsk,
    "qa": get_qa,
    "prb": get_prb,
    "gol": get_gol,
    "rsk": get_rsk,
    "dec": get_dec,
    "sop": get_sop,
    "feat": get_feat,
    "vcr": get_vcr,
    "sysrs": get_sysrs,
    "txt": get_txt,
    "set": get_set,
    "svg": get_svg,
}

assert set(_GET_TOOLS) == set(WHOLE_BODY_DOMAINS), (
    "_GET_TOOLS keys drifted from the shared general.tools._domains.WHOLE_BODY_DOMAINS source -- add or "
    "remove the domain in both places"
)


class TestMcpOutputSchemaSatisfiability(unittest.TestCase):
    """Every whole-body domain's SDK-derived ``outputSchema`` accepts the
    ``structuredContent`` the SDK itself would send for the domain's packaged
    example (the non-raw ``get_<d>`` wire path)."""

    def test_packaged_example_structured_content_validates_against_sdk_output_schema(self) -> None:
        for domain in WHOLE_BODY_DOMAINS:
            with self.subTest(domain=domain):
                meta = func_metadata(_GET_TOOLS[domain])
                assert meta.output_schema is not None, (
                    f"get_{domain} lost its SDK-derived output schema -- the annotation no longer "
                    "supports structured output, and this pin would pass vacuously"
                )
                assert meta.output_model is not None
                assert meta.wrap_output, (
                    f"get_{domain}'s SDK output wrapping changed -- the structuredContent shape this "
                    "test builds ({'result': doc}) would no longer mirror the wire"
                )
                registered = whole_body_domain(domain)
                example = read_packaged_text(domain, "example", registered.suffix.removeprefix("."))
                doc = registered.parse_text(example)
                assert isinstance(doc, BaseModel)
                # Mirror FuncMetadata.convert_result for the wrapped return:
                # {"result": <return value>} -> output_model.model_validate ->
                # model_dump(mode="json", by_alias=True) is the structuredContent.
                structured = meta.output_model.model_validate({"result": doc}).model_dump(mode="json", by_alias=True)
                # The client's Session.validate_tool_result compiles
                # validator_for(output_schema) and runs iter_errors over the
                # structuredContent -- jsonschema.validate is the same check.
                jsonschema.validate(structured, meta.output_schema)


def _wire_check(test: unittest.TestCase, tool: Callable[..., Any], doc: BaseModel) -> dict[str, Any]:
    """Validate ``doc`` as ``tool``'s wrapped ``structuredContent`` against its SDK output schema; return the schema."""
    meta = func_metadata(tool)
    test.assertIsNotNone(meta.output_schema)
    assert meta.output_model is not None and meta.output_schema is not None
    test.assertTrue(meta.wrap_output)
    structured = meta.output_model.model_validate({"result": doc}).model_dump(mode="json", by_alias=True)
    jsonschema.validate(structured, meta.output_schema)
    result: dict[str, Any] = meta.output_schema
    return result


class TestOlderAcceptedVersionSatisfiesTheOutputSchema(unittest.TestCase):
    """feat-326 ACC-017: a document at an older accepted version passes the SDK validation of get/parse."""

    def test_older_accepted_version_validates_against_get_and_parse_output_schemas(self) -> None:
        for domain in WHOLE_BODY_DOMAINS:
            with self.subTest(domain=domain):
                registered = whole_body_domain(domain)
                example = read_packaged_text(domain, "example", registered.suffix.removeprefix("."))
                current_doc = registered.parse_text(example)
                cls = type(current_doc.frontmatter)
                major = int(cls.SCHEMA_VERSION.split(".")[0])
                older, current = f"{major}.0.0", f"{major}.1.0"
                parse_tool = getattr(
                    importlib.import_module(f"biz.dfch.specmgr.{domain}.tools.parse_{domain}"), f"parse_{domain}"
                )
                with ExitStack() as stack:
                    if cls.SCHEMA_VERSION == current:
                        # Bumped in Phase 170 (REQ-016): the real class and history, the example moved back to older.
                        self.assertEqual(current_doc.frontmatter.version, current)
                        self.assertEqual(cls.accepted_versions(), (current, older))
                        example = example.replace(f"\nversion: {current}\n", f"\nversion: {older}\n", 1)
                    else:
                        self.assertEqual(current_doc.frontmatter.version, older)
                        stack.enter_context(mock.patch.object(cls, "SCHEMA_VERSION", current))
                        stack.enter_context(mock.patch.object(cls, "schema_history", injected_history(current, older)))
                    doc = registered.parse_text(example)
                    self.assertEqual(doc.frontmatter.version, older)
                    for tool in (_GET_TOOLS[domain], parse_tool):
                        schema = _wire_check(self, tool, doc)
                        frontmatter_def = schema["$defs"][cls.__name__]
                        self.assertEqual(frontmatter_def["properties"]["version"]["enum"], [current, older])


if __name__ == "__main__":
    unittest.main()
