# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""ACC-008: the workflow texts of REQ-008 name the ``version`` exception (feat-307, DEC c9bd618f).

feat-326 ACC-012 (REQ-014, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2): every one of these texts branches on the two
frozen signatures (``written with a newer schema version``: ask the user with the ``question`` tool, upgrade or hand
edit or change nothing; ``not a version in the schema history``: follow ``specmgr://schema-history/<type>``), never on
``field 'version'`` alone, and carries the unknown-section rule; the feat-307 wording is gone.

Every text that tells the agent to keep the frontmatter byte-for-byte names the one exception (set the ``version:``
line to the expected value, or add it when it is missing); every svg text that routes a block error to ``adopt_svg``
or forbids a hand edit of the block names the ``version`` hand fix (the missing-key case included, checked before the
``adopt_svg`` route); the update prompts without a recovery flow of their own send a ``ParseFailureResult`` to the
``repair`` prompt, and the req/prb recovery flows are entered on a ``field 'version'`` error too and send any other
``ParseFailureResult`` to it (feat-307 Phase 160). The harness bundle and ``docs/MCP.md`` carry the changed texts.
The two AGENTS.md sites of REQ-008 (the ``general/`` bullet's ``repair`` text and the svg bullet) are pinned too, and
AGENTS.md describes ``version`` as the schema version of the doc type (ACC-010).
"""

from __future__ import annotations

import asyncio
import importlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.commands.mcp_docs import generate_mcp_docs
from biz.dfch.specmgr.general.prompts.repair import repair
from biz.dfch.specmgr.general.models import ParseFailureResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.models.md._util import (
    SCHEMA_HISTORY_URI_PREFIX,
    VERSION_HISTORY_SIGNATURE,
    VERSION_NEWER_SIGNATURE,
    version_history_message,
    version_missing_message,
)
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

#: The svg hand fix names the missing-key error text (feat-326: the found value of the history signature).
_MISSING_KEY = "`Found no version key` for a missing key"

#: feat-326 ACC-012: the steps of the newer-signature branch and the unknown-section rule.
_ASK = "`question` tool"
_UPGRADE = "upgrade SpecMgr"
_UNSURE = "change nothing"
_REFERENCE_SECTION = "never delete a reference section only to make `validate` pass"

#: feat-326 ACC-012: the feat-307 wordings that set ``version`` on any ``field 'version'`` error without the branch.
_FEAT_307_WORDINGS = (
    "`version is mandatory`",
    "version is mandatory",
    "must be '<expected>'",
    "the error says the frontmatter is missing or empty",
    "sets or adds only the `version:` line for a `version` error",
)

#: feat-326 ACC-012: the phrases that tell an agent to set the ``version:`` line; the first one of a text must come
#: after the newer signature, so no agent reading in order sets a ``version`` before it meets the branch.
_SET_PHRASES = ("set the `version:` line", "set or add only the `version:` line", "set only the `version:` line")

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


def _prompt_description(name: str) -> str:
    """The registered description of the prompt ``name`` (what ``docs/MCP.md`` copies), whitespace-flattened."""
    prompts = [prompt for prompt in asyncio.run(mcp.list_prompts()) if prompt.name == name]
    assert len(prompts) == 1, prompts
    result = _flat(prompts[0].description or "")
    return result


def _repair_description() -> str:
    """The registered description of the ``repair`` prompt (what ``docs/MCP.md`` copies), whitespace-flattened."""
    result = _prompt_description("repair")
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


def _assert_signature_branch(case: unittest.TestCase, text: str, *, backticks: bool = True) -> None:
    """feat-326 ACC-012: ``text`` branches on both signatures, asks the user, and keeps the unknown-section rule."""
    plain = text if backticks else text.replace("`", "")
    for phrase in (VERSION_NEWER_SIGNATURE, VERSION_HISTORY_SIGNATURE, SCHEMA_HISTORY_URI_PREFIX, _UPGRADE):
        case.assertIn(phrase, plain)
    case.assertIn(_ASK if backticks else _ASK.replace("`", ""), plain)
    case.assertTrue(_UNSURE in plain or "write nothing" in plain, plain[:200])
    for wording in _FEAT_307_WORDINGS:
        case.assertNotIn(wording if backticks else wording.replace("`", ""), plain)
    first_set = min(
        (
            plain.index(p if backticks else p.replace("`", ""))
            for p in _SET_PHRASES
            if (p if backticks else p.replace("`", "")) in plain
        ),
        default=len(plain),
    )
    case.assertLess(plain.index(VERSION_NEWER_SIGNATURE), first_set)


def _assert_unknown_section_rule(case: unittest.TestCase, text: str, *, backticks: bool = True) -> None:
    """feat-326 ACC-012: a section the schema does not know may come from a newer SpecMgr; never delete a reference
    section only to make ``validate`` pass."""
    plain = text if backticks else text.replace("`", "")
    case.assertIn("newer SpecMgr", plain)
    case.assertIn(_REFERENCE_SECTION if backticks else _REFERENCE_SECTION.replace("`", ""), plain)


class TestGenericVersionException(unittest.TestCase):
    """The texts that keep the frontmatter byte-for-byte name the ``version`` exception."""

    def _assert_exception(self, text: str) -> None:
        self.assertIn("byte-for-byte", text)
        self.assertIn(_SET_LINE, text)
        self.assertIn(_ADD_LINE, text)
        self.assertIn("schema version of the document type", text)
        self.assertIn(_FIELD_SIGNATURE.removeprefix("names "), text)
        self.assertIn(_NO_BLOCK, text)
        _assert_signature_branch(self, text)
        _assert_unknown_section_rule(self, text)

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
            "Keep the frontmatter byte-for-byte, except the `version:` line, and branch on the signature of an error "
            "that names the field `version` (`field 'version'`), never on the field alone:",
            text,
        )
        self.assertIn(_NO_BLOCK, text)
        _assert_signature_branch(self, text)
        _assert_unknown_section_rule(self, text)

    def test_repair_prompt_description_and_docstring(self) -> None:
        description = _repair_description()
        self.assertIn(
            "except an error that names the field version (field 'version'), branched on its signature:", description
        )
        _assert_signature_branch(self, description, backticks=False)
        _assert_unknown_section_rule(self, description, backticks=False)
        docstring = _flat(_REPAIR_MODULE.__doc__ or "")
        self.assertIn(
            "an error that names the field ``version``, branched on its signature (feat-326, DEC "
            "e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2)",
            docstring,
        )
        _assert_signature_branch(self, docstring, backticks=False)
        _assert_unknown_section_rule(self, docstring, backticks=False)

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

    def test_version_error_comes_first_wording(self) -> None:
        """feat-326 Phase 190 (G1): ``version`` is validated first, so no text says a later error hides it."""
        texts = {
            "repair_instructions": read_packaged_text("general", "repair_instructions", "md"),
            "repair_svg_instructions": read_packaged_text("general", "repair_svg_instructions", "md"),
            "update_req": _prompt("req", "update_req", "update_req"),
            "update_prb": _prompt("prb", "update_prb", "update_prb"),
            "svg_rules": read_packaged_text("svg", "rules", "md"),
            "repair skill": _repo_text(".opencode/skill/repair/SKILL.md"),
            "doc-repairer": _repo_text(".opencode/agent/doc-repairer.md"),
            "repair command": _repo_text(".opencode/command/repair.md"),
            "specmgr-svg": _repo_text(".opencode/skill/specmgr-svg/SKILL.md"),
        }
        for name, raw in texts.items():
            with self.subTest(text=name):
                text = _flat(raw)
                self.assertIn("the `version` error comes first", text)
                self.assertNotIn("its expected value included", text)
                self.assertNotIn("comes before the `version` error", text)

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
                self.assertIn("the `version` error comes first and can hide them", text)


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
                # feat-326 ACC-012: the newer signature stops and asks; the history one goes to the schema history.
                _assert_signature_branch(self, step)
                self.assertIn(f"`specmgr://schema-history/{doc_type}`", step)
                self.assertIn("asks before it removes a section a newer SpecMgr may have added", step)


#: The req/prb recovery flows: ``(doc type, prompt module and function, bold lead-in, body-defect trigger)``.
_RECOVERY_FLOWS = (
    ("req", "update_req", "**Legacy `## Level` value recovery.**", "error names the `## Level` value"),
    ("prb", "update_prb", "**Old-shape recovery.**", "error names the `problem_statement` field"),
)


class TestReqPrbRecoveryRouting(unittest.TestCase):
    """E1/G1 (feat-307 Phase 160): the req/prb recovery flows are entered on a ``version`` error too.

    The frontmatter is parsed before the body, so a document with both a legacy body defect and a wrong or missing
    ``version`` reports only ``field 'version'``; the recovery step's trigger names it, and the step continues with
    the body defect ``validate`` reports after the ``version:`` fix. Any other ``ParseFailureResult`` goes to the
    ``repair`` prompt, like in the 12 sibling update prompts.
    """

    def _step_1(self, doc_type: str, module: str) -> str:
        """Step 1 of the prompt, up to the ``## 2.`` heading line (prb's block also names it inline), flattened."""
        text = getattr(importlib.import_module(f"biz.dfch.specmgr.{doc_type}.prompts.{module}"), module)(_ID)
        result = _flat(text[text.index("## 1. Read current state first") : text.index("\n## 2. If no change")])
        return result

    def test_trigger_names_the_version_error(self) -> None:
        for doc_type, module, lead_in, defect in _RECOVERY_FLOWS:
            with self.subTest(doc_type=doc_type):
                step = self._step_1(doc_type, module)
                trigger = step[step.index(lead_in) : step.index("1. ", step.index(lead_in))]
                self.assertIn(defect, trigger)
                self.assertIn("or names the field `version` (`field 'version'`)", trigger)
                self.assertIn("The frontmatter is parsed before the body", trigger)
                self.assertIn("reports only the `version` error first", trigger)

    def test_validate_loop_continues_with_the_hidden_body_defect(self) -> None:
        for doc_type, module, _, _ in _RECOVERY_FLOWS:
            with self.subTest(doc_type=doc_type):
                step = self._step_1(doc_type, module)
                self.assertIn("(the body defect the `version` error hid)", step)
                self.assertLess(
                    step.index(f'validate(type="{doc_type}", content=<the full raw file text>, full=True)'),
                    step.index("(the body defect the `version` error hid)"),
                )

    def test_any_other_parse_failure_goes_to_the_repair_prompt(self) -> None:
        for doc_type, module, lead_in, _ in _RECOVERY_FLOWS:
            with self.subTest(doc_type=doc_type):
                step = self._step_1(doc_type, module)
                other = f"If `get_{doc_type}(id)` returns any other `ParseFailureResult`"
                self.assertIn(other, step)
                self.assertIn(
                    f'repair the document first with the `repair` prompt (`type="{doc_type}"`, `id={_ID}`), then '
                    "start again with step 1",
                    step,
                )
                # The generic step follows the defect-specific recovery block.
                self.assertLess(step.index(lead_in), step.index(other))
                self.assertLess(
                    step.index(f"Confirm the repair with a real `get_{doc_type}(id)` call"), step.index(other)
                )


class TestReqPrbUpdatePromptDescriptions(unittest.TestCase):
    """G1 (feat-307 Phase 180): the registered ``update_req``/``update_prb`` descriptions name the ``version`` repair.

    Phase 170 added the wrong or missing frontmatter ``version`` next to the legacy ``## Level`` (req) and old-shape
    (prb) repair; the descriptions are read via ``mcp.list_prompts()``, like the ``repair`` prompt's, so a re-wrap
    without a change of meaning does not fail.
    """

    def test_update_req_description_names_the_version_repair(self) -> None:
        sut = _prompt_description("update_req")

        self.assertIn(
            "if needed, repairing a legacy `## Level` value or a wrong or missing frontmatter `version` (asking the "
            "user first when the error says `written with a newer schema version`) with the host's own "
            "file-read/file-write tools",
            sut,
        )

    def test_update_prb_description_names_the_version_repair(self) -> None:
        sut = _prompt_description("update_prb")

        self.assertIn(
            "if needed, repairing an old-shape document missing the mandatory lead sentence or a wrong or missing "
            "frontmatter `version` (asking the user first when the error says `written with a newer schema "
            "version`) with the host's own file-read/file-write tools",
            sut,
        )


def _registered_prompt(name: str) -> str:
    """The text of the registered prompt ``name`` for ``_ID`` (what an MCP client receives), whitespace-flattened."""
    rendered = asyncio.run(mcp.get_prompt(name, {"id": _ID}))
    result = _flat(rendered.messages[0].content.text)  # type: ignore[union-attr]
    return result


def _legacy_req() -> str:
    """The packaged req example with a legacy ``## Level`` value (not one of the four ISO 29148 kinds)."""
    text = read_packaged_text("req", "example", "md")
    assert "\n## Level\n\nSyRS\n" in text
    result = text.replace("\n## Level\n\nSyRS\n", "\n## Level\n\nMust\n")
    return result


def _old_shape_prb() -> str:
    """The packaged prb example without its ``problem_statement`` lead paragraph (an old-shape PRB)."""
    text = read_packaged_text("prb", "example", "md")
    start = text.index("The migration tool's lack")
    result = text[:start] + text[text.index("## Current State") :]
    return result


class TestReqPrbRecoveryOnRealErrors(unittest.TestCase):
    """E1 (feat-307 Phase 160): the first error of a document with a legacy body defect and a ``version`` defect.

    The frontmatter is parsed before the body, so ``validate(full=True)`` and ``get_<type>`` report ``field
    'version'``, not the body defect; once only the ``version:`` line is fixed, ``validate`` reports the body defect.
    The recovery flow's trigger in the registered prompt text names both errors.
    """

    #: ``(doc type, prompt, broken document, the token that identifies the body defect in the error and the trigger)``
    _CASES = (
        ("req", "update_req", _legacy_req, "Level"),
        ("prb", "update_prb", _old_shape_prb, "problem_statement"),
    )

    #: ``(case, replacement of the valid version line)``; an empty replacement removes the key.
    _VERSION_DEFECTS = (("wrong", "version: 1.0.1\n"), ("missing", ""))

    def _get_error(self, doc_type: str, text: str) -> str:
        """The ``ParseFailureResult.error`` of ``get_<type>(id)`` for ``text`` stored under a temporary docs root."""
        id_ = re.search(r"^id: (\S+)$", text, re.M).group(1)  # type: ignore[union-attr]
        module = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools.get_{doc_type}")
        cache = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools._cache")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / doc_type / "en" / id_[:2] / f"{id_}-recovery.md"
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")
            with mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: tmp}):
                getattr(cache, f"reset_{doc_type}_cache")()
                try:
                    result = getattr(module, f"get_{doc_type}")(id_)
                finally:
                    getattr(cache, f"reset_{doc_type}_cache")()
        self.assertIsInstance(result, ParseFailureResult)
        return result.error

    def test_version_error_comes_first_then_the_body_defect(self) -> None:
        for doc_type, prompt, broken, defect in self._CASES:
            trigger_text = _registered_prompt(prompt)
            text = broken()
            self.assertIn("version: 1.1.0\n", text)
            fixed = validate(type=doc_type, content=text, full=True)
            self.assertFalse(fixed.valid)
            self.assertIn(defect, fixed.errors[0].message)
            self.assertNotIn("field 'version'", fixed.errors[0].message)
            for case, line in self._VERSION_DEFECTS:
                with self.subTest(doc_type=doc_type, case=case):
                    broken_text = text.replace("version: 1.1.0\n", line, 1)
                    first = validate(type=doc_type, content=broken_text, full=True)
                    self.assertFalse(first.valid)
                    self.assertIn("field 'version'", first.errors[0].message)
                    self.assertNotIn(defect, first.errors[0].message)
                    seen = self._get_error(doc_type, broken_text)
                    self.assertIn("field 'version'", seen)
                    self.assertNotIn(defect, seen)
                    # The registered trigger covers the error the agent sees first and the one that follows.
                    self.assertIn("or names the field `version` (`field 'version'`)", trigger_text)
                    self.assertIn(f"error names the `{'## Level' if defect == 'Level' else defect}`", trigger_text)


class TestSvgVersionHandFix(unittest.TestCase):
    """Every svg text that routes a block error to ``adopt_svg`` names the ``version`` hand fix first."""

    def _assert_hand_fix_before(self, text: str, adopt_route: str) -> None:
        self.assertIn(_FIELD_SIGNATURE, text)
        self.assertIn(_ECHO, text)
        self.assertLess(text.index(_FIELD_SIGNATURE), text.index(adopt_route))
        self.assertIn("not call `adopt_svg`", text.replace("NOT", "not"))
        self.assertIn("`status` and `classification`", text)
        # feat-326: the branch comes before the adopt route, and adopt_svg refuses a newer-signature block.
        self.assertLess(text.index(VERSION_NEWER_SIGNATURE), text.index(adopt_route))
        self.assertIn("refuses", text)
        _assert_signature_branch(self, text)

    def test_svg_repair_route(self) -> None:
        text = _flat(read_packaged_text("general", "repair_svg_instructions", "md"))
        self._assert_hand_fix_before(text, "**A missing or invalid block**")
        self.assertIn(_MISSING_KEY, text)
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
        self.assertIn(_MISSING_KEY, text)
        self.assertIn("If `validate` then names another block defect, the recovery below applies to it", text)
        self.assertIn("never write or edit the block by hand (except the `version` case above)", text)

    def test_svg_update_instructions(self) -> None:
        text = _flat(read_packaged_text("svg", "update_instructions", "md"))
        self.assertIn("Check the `version` case first", text)
        self._assert_hand_fix_before(text, "Otherwise, when its `error` says the file has no specmgr block")
        self.assertIn(_MISSING_KEY, text)
        self.assertIn("this is the one case where the block is edited by hand", text)
        self.assertIn("If `validate` then names another block defect, the `adopt_svg` recovery below applies", text)

    def test_specmgr_svg_skill(self) -> None:
        text = _repo_text(".opencode/skill/specmgr-svg/SKILL.md")
        self.assertIn("The one exception is a `version`-only defect", text)
        self._assert_hand_fix_before(text, "another tool damaged the stored file's block")
        self.assertIn(_MISSING_KEY, text)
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
            "with one exception: an error that names the field `version` (`field 'version'`; a `'version'` only in "
            "pydantic's `input_value` echo of the whole frontmatter does not count), branched on its signature, "
            "never on the field alone (feat-326, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2): `written with a newer "
            "schema version` stops and asks the user with the `question` tool whether a newer SpecMgr wrote the "
            "document (a newer SpecMgr: upgrade SpecMgr, touch nothing; a hand edit of the version: set only the "
            "`version:` line to the value the error names; unsure: change nothing); `not a version in the schema "
            "history` follows `specmgr://schema-history/<type>`"
        )
        self.assertIn(exception, self.text)
        self.assertLess(self.text.index(keep), self.text.index(exception))
        self.assertLess(self.text.index(exception) - self.text.index(keep), 200)
        self.assertIn("never deletes a reference section only to make `validate` pass", self.text)

    def test_svg_bullet_names_the_version_hand_fix(self) -> None:
        route = "The `repair` prompt routes a missing or invalid block to `adopt_svg(path, id=...)` on the stored file"
        self.assertIn(route, self.text)
        hand_fix = (
            "with one exception: a `version`-only defect (an error that names the field `version`, `field 'version'` "
            "— with `not a version in the schema history` a wrong, blank or non-string value, or `Found no version "
            "key` for a missing key, following `specmgr://schema-history/svg`; with `written with a newer schema "
            "version` only after the user, asked with the `question` tool, confirms a hand edit of the version (a "
            "newer SpecMgr: upgrade SpecMgr, touch nothing; unsure: change nothing); a `'version'` only in pydantic's "
            "`input_value` echo of the whole frontmatter does not count) is fixed by hand in the block, setting or "
            "adding only the `version:` line, never with `adopt_svg`, so `status` and `classification` are kept "
            "(feat-307, feat-326)"
        )
        self.assertIn(hand_fix, self.text)
        self.assertLess(self.text.index(route), self.text.index(hand_fix))
        self.assertIn(
            "except a stored block written with a newer schema version, for which it writes nothing", self.text
        )

    def test_prb_bullet_and_feat_307_paragraph_and_frontmatter_bullet(self) -> None:
        """feat-326 ACC-012 / Task 120.120: the remaining AGENTS.md sites of REQ-014 describe the new rule."""
        for phrase in (
            "an error that carries `written with a newer schema version` stops the flow at once, on entry or in the "
            "loop, where that `validate` call does not count toward the feat-306 limit",
            "replaced its exact check with a rule over the schema history",
            "Every place that gives version or repair advice branches on the signature, never on `field 'version'` "
            "alone",
            "checked on read against the versions the `feat` schema history lists, `specmgr://schema-history/feat`",
            "`specmgr://schema-history/{type}` — the resource template serving each whole-body type's packaged "
            "schema history",
            "with an `upgrade SpecMgr` line before the pointer (`/repair` only for a version raised by hand)",
        ):
            with self.subTest(phrase=phrase[:40]):
                self.assertIn(phrase, self.text)
        for stale in ("schema_version_from_token` (`", "checked exactly on read", "`version is mandatory`"):
            with self.subTest(stale=stale):
                self.assertNotIn(stale, self.text)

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
            "wrong": (frontmatter_text(version="1.0.1"), version_history_message("1.0.0", "svg", "1.0.1")),
            "missing": (frontmatter_text(version=None), version_missing_message("1.0.0", "svg")),
        }
        for name, (frontmatter, text) in cases.items():
            with self.subTest(case=name):
                message = self._error(frontmatter)
                self.assertIsNotNone(_SIGNATURE_PATTERN.search(message), message)
                self.assertIn(text, message)


if __name__ == "__main__":
    unittest.main()
