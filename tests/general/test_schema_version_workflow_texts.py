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

"""ACC-008: the workflow texts of REQ-008 name the ``version`` exception (feat-307, DEC c9bd618f).

Every text that tells the agent to keep the frontmatter byte-for-byte names the one exception (set the ``version:``
line to the expected value, or add it when it is missing); every svg text that routes a block error to ``adopt_svg``
or forbids a hand edit of the block names the ``version`` hand fix (the missing-key case included, checked before the
``adopt_svg`` route); the update prompts without a recovery flow of their own send a ``ParseFailureResult`` to the
``repair`` prompt. The harness bundle and ``docs/MCP.md`` carry the changed texts. The two AGENTS.md sites of REQ-008
(the ``general/`` bullet's ``repair`` text and the svg bullet) are pinned too, and AGENTS.md describes ``version`` as
the schema version of the doc type (ACC-010).
"""

from __future__ import annotations

import asyncio
import importlib
import json
import re
import unittest
from pathlib import Path

from biz.dfch.specmgr.commands.mcp_docs import generate_mcp_docs
from biz.dfch.specmgr.general.prompts.repair import repair
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.server import mcp

from ..svg.models.v1._fixtures import PLAIN_BODY, document, frontmatter_text

_REPO_ROOT = Path(__file__).resolve().parents[2]

#: The source of the ``repair`` prompt module (its ``_TYPE_ROUTES`` comment, which only the source holds).
_REPAIR_SOURCE = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr" / "general" / "prompts" / "repair.py"

#: The ``repair`` prompt module; the name ``repair`` in ``general.prompts`` resolves to the function.
_REPAIR_MODULE = importlib.import_module("biz.dfch.specmgr.general.prompts.repair")

#: The generic exception: set the ``version:`` line to the expected value, or add it when the key is missing.
_SET_LINE = "set the `version:` line to the expected value the error names"
_ADD_LINE = "add `version: '<expected>'`"

#: The svg hand fix names the missing-key error text.
_MISSING_KEY = "`version is mandatory` for a missing key"

#: The documented trigger of the ``version`` exception: an error of the field ``version`` (feat-307 E1).
_FIELD_SIGNATURE = "names the field `version` (`field 'version'`"

#: The svg texts say that a ``'version'`` in pydantic's ``input_value`` echo of the whole frontmatter does not count.
_ECHO = "`input_value` echo of the whole frontmatter"

#: The generic texts name the case of a missing or empty frontmatter block (feat-307 G1).
_NO_BLOCK = "add a `---` delimited frontmatter block"

#: The validate loop under the cap: fix the first reported error and never guess a cut-off expected value (feat-307 I4).
_FIRST_ERROR = "fix the first reported error, call `validate` again, and repeat until it passes"
_NO_GUESS = "never guess an expected value from a cut-off message"

#: The documented signature as a pattern over an error text: ``field 'version'`` in the enrichment prefix.
_SIGNATURE_PATTERN = re.compile(r"frontmatter block, field 'version'")

#: The 12 update prompts that gained the ``repair`` step, by doc type: ``(module, function)``.
_REPAIR_STEP_PROMPTS = {
    "dec": ("update_dec", "update_dec"),
    "feat": ("update_feat", "update_feat"),
    "gol": ("update_gol", "update_gol"),
    "qa": ("update_qa", "update_qa"),
    "rsk": ("update_risk", "update_risk"),
    "set": ("update_set", "update_set"),
    "sop": ("update_sop", "update_sop"),
    "sysrs": ("update_sysrs", "update_sysrs"),
    "tsk": ("update_task", "update_task"),
    "txt": ("update_txt", "update_txt"),
    "uc": ("update_uc", "update_uc"),
    "vcr": ("update_vcr", "update_vcr"),
}

_ID = "0123abcd-0000-4000-8000-000000000000"


def _flat(text: str) -> str:
    """``text`` with every whitespace run collapsed to one space (the texts are hard-wrapped)."""
    result = " ".join(text.split())
    return result


def _repo_text(relative: str) -> str:
    result = _flat((_REPO_ROOT / relative).read_text(encoding="utf-8"))
    return result


def _repair_description() -> str:
    """The registered description of the ``repair`` prompt (what ``docs/MCP.md`` copies), whitespace-flattened."""
    prompts = [prompt for prompt in asyncio.run(mcp.list_prompts()) if prompt.name == "repair"]
    assert len(prompts) == 1, prompts
    result = _flat(prompts[0].description or "")
    return result


def _repair_comments() -> str:
    """The ``#:`` comments of ``repair.py`` without their markers, whitespace-flattened (re-wrap independent)."""
    lines = _REPAIR_SOURCE.read_text(encoding="utf-8").splitlines()
    result = _flat(" ".join(line.strip().removeprefix("#:") for line in lines if line.strip().startswith("#:")))
    return result


def _prompt(doc_type: str, module: str, function: str) -> str:
    prompt = getattr(importlib.import_module(f"biz.dfch.specmgr.{doc_type}.prompts.{module}"), function)
    result = _flat(prompt(_ID))
    return result


class TestGenericVersionException(unittest.TestCase):
    """The texts that keep the frontmatter byte-for-byte name the ``version`` exception."""

    def _assert_exception(self, text: str) -> None:
        self.assertIn("byte-for-byte", text)
        self.assertIn(_SET_LINE, text)
        self.assertIn(_ADD_LINE, text)
        self.assertIn("schema version of the document type", text)
        self.assertIn(_FIELD_SIGNATURE.removeprefix("names "), text)
        self.assertIn(_NO_BLOCK, text)

    def test_repair_prompt_every_type(self) -> None:
        for doc_type in ("req", "uc", "feat", "svg"):
            with self.subTest(doc_type=doc_type):
                text = _flat(repair(doc_type, _ID))
                self._assert_exception(text)
                self.assertIn("never bump `version` yourself", text)

    def test_repair_skill_and_doc_repairer_agent(self) -> None:
        for relative in (".opencode/skill/repair/SKILL.md", ".opencode/agent/doc-repairer.md"):
            with self.subTest(relative=relative):
                self._assert_exception(_repo_text(relative))

    def test_repair_command(self) -> None:
        text = _repo_text(".opencode/command/repair.md")
        self.assertIn(
            "Keep the frontmatter byte-for-byte, except the `version:` line: when the error names the field `version` "
            "(`field 'version'`), set it to the expected value the error names, or add it when it is missing (when "
            "the error says the frontmatter is missing or empty, add a `---` delimited frontmatter block that holds "
            "`version: '<expected>'`). A `'version'` only in pydantic's `input_value` echo of the whole frontmatter "
            "does not count.",
            text,
        )

    def test_repair_prompt_description_and_docstring(self) -> None:
        self.assertIn(
            "except setting the version: line to the expected value an error that names the field version "
            "(field 'version') gives, or adding it when it is missing, for a missing or empty frontmatter a '---' "
            "delimited frontmatter block holding version: '<expected>'; a 'version' only in pydantic's input_value "
            "echo does not count;",
            _repair_description(),
        )
        self.assertIn(
            "setting the ``version:`` line to the expected value an error that names the field ``version`` gives, or "
            "adding it when it is missing -- for a missing or empty frontmatter, a ``---`` delimited frontmatter block "
            "holding ``version: '<expected>'``; a ``'version'`` only in pydantic's ``input_value`` echo does not count;",
            _flat(_REPAIR_MODULE.__doc__ or ""),
        )

    def test_req_and_prb_recovery_flows(self) -> None:
        for doc_type, module in (("req", "update_req"), ("prb", "update_prb")):
            with self.subTest(doc_type=doc_type):
                text = _prompt(doc_type, module, module)
                self._assert_exception(text)
                self.assertIn("leaves its frontmatter block byte-for-byte unchanged, except its `version:` line", text)
                # The exception sits in the recovery block, before the step that maps the requested change.
                self.assertLess(text.index(_SET_LINE), text.index("## 2. If no change was specified"))


class TestCappedValidateLoop(unittest.TestCase):
    """I4: the repair texts say that the capped ``validate`` message can cut off later frontmatter errors."""

    def _assert_loop(self, text: str) -> None:
        self.assertIn("cut off", text)
        self.assertIn(_FIRST_ERROR, text)
        self.assertIn(_NO_GUESS, text)

    def test_repair_prompt_and_svg_route(self) -> None:
        for doc_type in ("req", "svg"):
            with self.subTest(doc_type=doc_type):
                self._assert_loop(_flat(repair(doc_type, _ID)))
        self._assert_loop(_flat(read_packaged_text("general", "repair_svg_instructions", "md")))
        text = _flat(read_packaged_text("general", "repair_instructions", "md"))
        self._assert_loop(text[text.index("## 4. Loop the generic `validate` tool") : text.index("## 5. ")])

    def test_host_files(self) -> None:
        for relative in (
            ".opencode/skill/repair/SKILL.md",
            ".opencode/agent/doc-repairer.md",
            ".opencode/command/repair.md",
        ):
            with self.subTest(relative=relative):
                self._assert_loop(_repo_text(relative))

    def test_req_and_prb_recovery_flows(self) -> None:
        for doc_type, module in (("req", "update_req"), ("prb", "update_prb")):
            with self.subTest(doc_type=doc_type):
                self._assert_loop(_prompt(doc_type, module, module))

    def test_svg_version_hand_fix_loops(self) -> None:
        """G3: the svg texts that run their own ``validate(type="svg", full=True)`` loop for the hand fix."""
        texts = {
            "svg_rules.md": _flat(read_packaged_text("svg", "rules", "md")),
            "specmgr-svg": _repo_text(".opencode/skill/specmgr-svg/SKILL.md"),
        }
        for name, text in texts.items():
            with self.subTest(text=name):
                self._assert_loop(text)
                self.assertIn("an `id` error comes before the `version` error", text)


class TestRepairStepInUpdatePrompts(unittest.TestCase):
    """The 12 update prompts without a recovery flow of their own send a ``ParseFailureResult`` to ``repair``."""

    def test_every_update_prompt_has_the_repair_step_in_step_1(self) -> None:
        for doc_type, (module, function) in _REPAIR_STEP_PROMPTS.items():
            with self.subTest(doc_type=doc_type):
                text = _prompt(doc_type, module, function)
                step = text[text.index("## 1. Read current state first") : text.index("## 2. ")]
                self.assertIn(f"If `get_{doc_type}(id)` returns a `ParseFailureResult`", step)
                self.assertIn("a wrong, blank or missing `version`", step)
                self.assertIn(
                    f'repair the document first with the `repair` prompt (`type="{doc_type}"`, `id={_ID}`)', step
                )
                self.assertIn("then start again with step 1", step)


class TestSvgVersionHandFix(unittest.TestCase):
    """Every svg text that routes a block error to ``adopt_svg`` names the ``version`` hand fix first."""

    def _assert_hand_fix_before(self, text: str, adopt_route: str) -> None:
        self.assertIn(_MISSING_KEY, text)
        self.assertIn(_FIELD_SIGNATURE, text)
        self.assertIn(_ECHO, text)
        self.assertLess(text.index(_FIELD_SIGNATURE), text.index(adopt_route))
        self.assertIn("not call `adopt_svg`", text.replace("NOT", "not"))
        self.assertIn("`status` and `classification`", text)
        self.assertLess(text.index(_MISSING_KEY), text.index(adopt_route))

    def test_svg_repair_route(self) -> None:
        text = _flat(read_packaged_text("general", "repair_svg_instructions", "md"))
        self._assert_hand_fix_before(text, "**A missing or invalid block**")
        self.assertIn("This is the one case where the block is edited by hand", text)
        self.assertIn("(the `version` case above is the one exception)", text)
        self.assertNotIn("`type`/`id`/`version`/`status`", text)
        self.assertIn(_flat(read_packaged_text("general", "repair_svg_instructions", "md")), _flat(repair("svg")))

    def test_repair_skill_and_doc_repairer_agent_svg_routes(self) -> None:
        routes = {
            ".opencode/skill/repair/SKILL.md": "do not write or edit the block by hand: call",
            ".opencode/agent/doc-repairer.md": "NEVER write or edit the block by hand: call",
        }
        for relative, adopt_route in routes.items():
            with self.subTest(relative=relative):
                text = _repo_text(relative)
                self._assert_hand_fix_before(text, adopt_route)
                self.assertIn("the one case where the block is edited by hand", text)

    def test_repair_command_and_prompt_description(self) -> None:
        phrase = (
            "except a `version`-only defect (an error that names the field `version`, `field 'version'`, a missing "
            "key included)"
        )
        self.assertIn(phrase, _repo_text(".opencode/command/repair.md"))
        self.assertIn(phrase.replace("`", ""), _repair_description())
        self.assertIn(
            "names the field ``version`` (``field 'version'``, a missing key included), whose ``version:`` line "
            "is set or added",
            _repair_comments(),
        )

    def test_svg_rules(self) -> None:
        text = _flat(read_packaged_text("svg", "rules", "md"))
        self._assert_hand_fix_before(text, "For every other block defect, the recovery is to import the file again")
        self.assertIn("If `validate` then names another block defect, the recovery below applies to it", text)
        self.assertIn("never write or edit the block by hand (except the `version` case above)", text)

    def test_svg_update_instructions(self) -> None:
        text = _flat(read_packaged_text("svg", "update_instructions", "md"))
        self.assertIn("Check the `version` case first", text)
        self._assert_hand_fix_before(text, "Otherwise, when its `error` says the file has no specmgr block")
        self.assertIn("this is the one case where the block is edited by hand", text)
        self.assertIn("If `validate` then names another block defect, the `adopt_svg` recovery below applies", text)

    def test_specmgr_svg_skill(self) -> None:
        text = _repo_text(".opencode/skill/specmgr-svg/SKILL.md")
        self.assertIn("The one exception is a `version`-only defect", text)
        self._assert_hand_fix_before(text, "another tool damaged the stored file's block")
        self.assertIn("except a `version`-only defect, which is the hand fix of the `version:` line", text)


class TestAgentsMdSites(unittest.TestCase):
    """The AGENTS.md sites of REQ-008 name the ``version`` exception; AGENTS.md calls ``version`` the schema version."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = _repo_text("AGENTS.md")

    def test_general_bullet_repair_text_names_the_exception(self) -> None:
        keep = "preserving the frontmatter `id`/`created`/`status`/`version` byte-for-byte"
        self.assertIn(keep, self.text)
        exception = (
            "with one exception: when the error names the field `version` (`field 'version'`; a `'version'` only in "
            "pydantic's `input_value` echo of the whole frontmatter does not count), setting the `version:` line to "
            "the expected value the error names, or adding `version: '<expected>'` when the key is missing (for a "
            "missing or empty frontmatter, a `---` delimited frontmatter block holding it) (`version` is the schema "
            "version of the document type, not a revision; feat-307)"
        )
        self.assertIn(exception, self.text)
        self.assertLess(self.text.index(keep), self.text.index(exception))
        self.assertLess(self.text.index(exception) - self.text.index(keep), 200)

    def test_svg_bullet_names_the_version_hand_fix(self) -> None:
        route = "The `repair` prompt routes a missing or invalid block to `adopt_svg(path, id=...)` on the stored file"
        self.assertIn(route, self.text)
        hand_fix = (
            "with one exception: a `version`-only defect (an error that names the field `version`, `field 'version'` "
            "— a wrong, blank or non-string value, or `version is mandatory` for a missing key; a `'version'` only "
            "in pydantic's `input_value` echo of the whole frontmatter does not count) is fixed by hand in the block, "
            "setting or adding only the `version:` line, never with `adopt_svg`, so `status` and `classification` "
            "are kept (feat-307)"
        )
        self.assertIn(hand_fix, self.text)
        self.assertLess(self.text.index(route), self.text.index(hand_fix))

    def test_version_is_described_as_the_schema_version(self) -> None:
        self.assertNotIn("`version` (semver, starts at `1.0.0`)", self.text)
        self.assertIn("`version` (the schema version of the `feat` document type, `1.0.0`", self.text)
        self.assertIn("made the frontmatter `version` the **schema version of the document type**", self.text)


class TestGeneratedCopiesInSync(unittest.TestCase):
    """The harness bundle and ``docs/MCP.md`` carry the changed texts."""

    def test_harness_bundle_carries_the_changed_files(self) -> None:
        bundle = json.loads(read_packaged_text("general", "harness_bundle", "json"))
        files = {entry["path"]: entry["content"] for entry in bundle["files"]}
        for relative in (
            "skill/repair/SKILL.md",
            "agent/doc-repairer.md",
            "command/repair.md",
            "skill/specmgr-svg/SKILL.md",
        ):
            with self.subTest(relative=relative):
                on_disk = (_REPO_ROOT / ".opencode" / relative).read_text(encoding="utf-8")
                self.assertEqual(files[relative], on_disk)
                self.assertIn("version", files[relative])

    def test_mcp_docs_carry_the_repair_prompt_description(self) -> None:
        committed = (_REPO_ROOT / "docs" / "MCP.md").read_text(encoding="utf-8").splitlines()
        generated = generate_mcp_docs().splitlines()
        rows = [[line for line in lines if line.startswith("| [`repair`]")] for lines in (committed, generated)]
        self.assertEqual(rows[0], rows[1])
        self.assertEqual(len(rows[0]), 1)
        self.assertIn(
            "except a version-only defect (an error that names the field version, field 'version', a missing key "
            "included)",
            rows[0][0],
        )


class TestSvgVersionSignatureOnRealErrors(unittest.TestCase):
    """E1: the documented trigger (``field 'version'``) matches a ``version`` error and nothing else.

    An svg block without ``id`` gives a dict-level error whose ``input_value`` echo holds the whole frontmatter,
    ``'version': '1.0.0'`` included; it must not look like a ``version`` error.
    """

    def _error(self, frontmatter: str) -> str:
        result = validate(type="svg", content=document(PLAIN_BODY, frontmatter), full=True)
        self.assertFalse(result.valid)
        return result.errors[0].message

    def test_missing_id_does_not_match_the_version_signature(self) -> None:
        message = self._error(frontmatter_text(id=None))
        self.assertIn("field 'id'", message)
        self.assertIn("'version': '1.0.0'", message)  # the echo that misled the former "names `version`" rule
        self.assertIsNone(_SIGNATURE_PATTERN.search(message), message)

    def test_wrong_and_missing_version_match_the_version_signature(self) -> None:
        cases = {
            "wrong": (frontmatter_text(version="1.0.1"), "must be '1.0.0', the type's schema version"),
            "missing": (frontmatter_text(version=None), "version is mandatory"),
        }
        for name, (frontmatter, text) in cases.items():
            with self.subTest(case=name):
                message = self._error(frontmatter)
                self.assertIsNotNone(_SIGNATURE_PATTERN.search(message), message)
                self.assertIn(text, message)


if __name__ == "__main__":
    unittest.main()
