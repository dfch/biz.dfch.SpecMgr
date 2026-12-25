# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""ACC-007 and G2: the req/prb recovery blocks read the same, and their stop categories fit the real errors (feat-306).

The same-wording tests compare two domains' prompts, so they live next to the other cross-domain workflow-text test
(``test_schema_version_workflow_texts.py``) and not in one domain's prompt test. The real-error tests (Phase 130, in
the style of feat-307's ``TestReqPrbRecoveryOnRealErrors``) break copies of the packaged examples and check that the
conditions the prompts name match the errors ``get_<d>(id)`` and ``validate(full=True)`` really return; the Phase 150
tests check, for every shape that gives the "missing or empty" error, the path the prompts prescribe (add a block,
fill an empty block in place, or stop for a damaged block with the proposed fix that names its defect).
"""

from __future__ import annotations

import importlib
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biz.dfch.specmgr.general.models import ParseFailureResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools.validate import validate
from biz.dfch.specmgr.prb.prompts.update_prb import update_prb
from biz.dfch.specmgr.req.prompts.update_req import update_req

#: The first and the last words of the stop rule in sub-step 4 of both recovery blocks.
_STOP_RULE_START = "Stop the loop when `validate` reports"
_STOP_RULE_END = "then start again with step 1."

#: The first and the last words of the entry-time stop, before sub-step 1 of both recovery blocks (Phase 130), with
#: its summary of the hand-off (Phase 140).
_ENTRY_STOP_START = "error that enters this block also names"
_ENTRY_STOP_END = "then the `repair` prompt and step 1)."

#: The first and the last words of the sub-step 3 rule for the "missing or empty" error: add a block, fill an empty
#: block in place, or stop for a damaged block with a proposed fix that names what the raw text shows (Phase 150).
_DAMAGED_BLOCK_START = (
    "When the error ends with `Found no frontmatter` (the frontmatter is missing or empty), look at the lines above the "
    "H1."
)
_DAMAGED_BLOCK_END = "or a block that is not a YAML mapping."

#: feat-326 ACC-012: the first and the last words of the newer-signature stop at the entry of both recovery blocks,
#: of the newer-signature stop in the loop, and of the unknown-section rule.
_NEWER_ENTRY_START = "If that error carries `written with a newer schema version`"
_NEWER_ENTRY_END = "Unsure: write nothing."
_NEWER_LOOP_START = "If `validate` reports `written with a newer schema version`"
_NEWER_LOOP_END = "unless the answer is a hand edit of the version."
_UNKNOWN_SECTION_START = "A body error about a section the schema does not know"
_UNKNOWN_SECTION_END = "never delete a reference section only to make `validate` pass."

#: The first words of sub-step 4 and of sub-step 5 of both recovery blocks.
_SUB_STEP_4_START = "4. Dry-run the repaired text with"
_SUB_STEP_5_START = "5. Write the `validate`-green text back"

#: The first and the last words of the one sentence of sub-step 4 that differs by design: the body defect the
#: ``version`` error hid (``## Level``: choose the kind; ``problem_statement``: do sub-steps 2 and 3).
_BODY_DEFECT_START = "If `validate` then names the"
_BODY_DEFECT_END = "before you call `validate` again."

#: The signatures the prompts name, as they appear in the rendered prompts (Phase 130).
_OTHER_FIELD_SIGNATURE = "`frontmatter block, field '<name>'`"
_YAML_SIGNATURE = '`in "the frontmatter block"`'

#: The same signatures as patterns over a real error text: a frontmatter field other than ``version``, the field
#: ``version``, a YAML error, and the "missing or empty" ``version`` error.
_OTHER_FIELD = re.compile(r"frontmatter block, field '(?!version')\w+'")
_VERSION_FIELD = re.compile(r"frontmatter block, field 'version'")
_YAML_ERROR = 'in "the frontmatter block"'
#: feat-326 (DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2) froze the new ``version`` texts; the missing-or-empty one ends with this found value.
_MISSING_OR_EMPTY = "Found no frontmatter"

#: ``validate(full=True)`` raises a ``ValueError`` with this wording for a text without a usable frontmatter block
#: (Phase 140); ``_validate_message`` returns the raised text after this prefix.
_NO_BLOCK_FOUND = "no frontmatter block was found"
_RAISED = "ValueError: "

#: The three paths of the sub-step 3 rule for the "missing or empty" error the prompts name (Phase 150): add a block,
#: fill an empty block in place, or stop for a damaged block.
_GUARD_CONDITIONS = (
    "With no `---` line and no frontmatter key there, add a `---` delimited frontmatter block that holds it at the "
    "top.",
    "With an empty block -- a `---` line first (after any blank lines), then only blank lines, a comment, `null`, `~` "
    "or `{}`, then a second `---` line -- put the `version:` line between the two `---` lines, in place of a `null`, "
    "`~` or `{}` line.",
    "Otherwise the frontmatter block is damaged, not missing: stop at once, before any edit or `validate` call",
)

#: The proposed fix the damaged-block guard names for each damaged shape (Phase 150, E1).
_FIX_NO_CLOSING = "a missing closing `---` line"
_FIX_NO_OPENING = "a missing opening `---` line above keys such as `id:`, `created:` or `status:`"
_FIX_NOT_MAPPING = "a block that is not a YAML mapping"
_FIX_SENTENCE = "The proposed fix names what the raw text shows:"

#: The ``version:`` line the recovery block sets or adds for the packaged examples.
_VERSION_LINE = "version: '1.1.0'"

_PROMPTS = {"req": update_req, "prb": update_prb}


def _normalize(text: str, domain: str, field: str) -> str:
    """``text`` with the domain name and the recovered field as placeholders."""
    result = text.replace(field, "<field>")
    result = result.replace(f"get_{domain}", "get_<domain>").replace(f'type="{domain}"', 'type="<domain>"')
    return result


def _sentence(text: str, first: str, last: str, domain: str, field: str) -> str:
    """The whitespace-normalized text of ``text`` from ``first`` through ``last``, with placeholders."""
    flat = " ".join(text.split())
    start = flat.index(first)
    end = flat.index(last, start) + len(last)
    result = _normalize(flat[start:end], domain, field)
    return result


def _stop_rule(text: str, domain: str, field: str) -> str:
    """The whitespace-normalized stop rule of ``text``, with the domain name and the recovered field as placeholders."""
    result = _sentence(text, _STOP_RULE_START, _STOP_RULE_END, domain, field)
    return result


def _sub_step_4(text: str, domain: str, field: str) -> str:
    """The whitespace-normalized sub-step 4 of ``text`` with placeholders, the body-defect sentence normalized."""
    flat = " ".join(text.split())
    start = flat.index(_SUB_STEP_4_START)
    end = flat.index(_SUB_STEP_5_START, start)
    result = flat[start:end]
    defect_start = result.index(_BODY_DEFECT_START)
    defect_end = result.index(_BODY_DEFECT_END, defect_start) + len(_BODY_DEFECT_END)
    result = result[:defect_start] + "<body-defect sentence>" + result[defect_end:]
    result = _normalize(result, domain, field)
    return result


class TestUpdateRecoveryStopRule(unittest.TestCase):
    """The stop rule of the ``update_req`` and ``update_prb`` recovery blocks."""

    def test_stop_rule_reads_the_same_in_update_req_and_update_prb(self):
        """The stop-rule sentences of the two recovery blocks use the same
        wording, adapted only for the domain name and the recovered field:
        extracted from both rendered prompts, with those replaced by
        placeholders and whitespace normalized, they are equal
        (feat-306-update-recovery-exit, REQ-003, ACC-007). The rule names
        neither the recovered field nor `get_<domain>`, so those two
        substitutions only guard against future drift; the `type="<domain>"`
        substitution is the one the rule needs."""
        req_rule = _stop_rule(update_req("abc-123"), "req", "`## Level` value")
        prb_rule = _stop_rule(update_prb("abc-123"), "prb", "`problem_statement` field")
        self.assertIn('type="<domain>"', req_rule)
        self.assertEqual(req_rule, prb_rule)

    def test_entry_stop_and_damaged_block_guard_read_the_same(self):
        """The entry-time stop before sub-step 1 and the damaged-block guard
        in the sub-step 3 frontmatter rule, which both sit outside sub-step 4,
        read the same in both recovery blocks once the domain name is a
        placeholder (feat-306-update-recovery-exit, REQ-003, Phase 130)."""
        for first, last in ((_ENTRY_STOP_START, _ENTRY_STOP_END), (_DAMAGED_BLOCK_START, _DAMAGED_BLOCK_END)):
            with self.subTest(first=first):
                req_text = _sentence(update_req("abc-123"), first, last, "req", "`## Level` value")
                prb_text = _sentence(update_prb("abc-123"), first, last, "prb", "`problem_statement` field")
                self.assertEqual(req_text, prb_text)
        req_entry = _sentence(
            update_req("abc-123"),
            "If the `get_req(id)` " + _ENTRY_STOP_START,
            _ENTRY_STOP_END,
            "req",
            "`## Level` value",
        )
        self.assertIn("`get_<domain>(id)`", req_entry)

    def test_sub_step_4_reads_the_same_in_update_req_and_update_prb(self):
        """The whole of sub-step 4 -- the loop sentences, which name the stop
        rule and apply to a `version` error or a body error only, the guard
        against deleting or moving lines above the H1, and the stop rule --
        reads the same in both recovery blocks, once the domain name and the
        recovered field are placeholders and the one sentence that differs
        by design (what to do for the body defect the `version` error hid)
        is normalized (feat-306-update-recovery-exit, REQ-003, Phase 120 and
        Phase 130)."""
        req_step = _sub_step_4(update_req("abc-123"), "req", "`## Level` value")
        prb_step = _sub_step_4(update_prb("abc-123"), "prb", "`problem_statement` field")
        self.assertEqual(1, req_step.count("<body-defect sentence>"))
        self.assertIn("for a `version` error or a body error, apply the smallest fix", req_step)
        self.assertIn("Never fix a body error by deleting or moving lines above the H1.", req_step)
        self.assertEqual(req_step, prb_step)


class TestNewerSignatureInRecoveryBlocks(unittest.TestCase):
    """feat-326 ACC-012 (REQ-014): the newer signature stops both recovery blocks at once and asks the user.

    At the entry (before any edit or ``validate`` call) and in the loop (that ``validate`` call does not count toward
    the three-call limit of the feat-306 exit rule); the unknown-section rule sits in the loop. The sentences read the
    same in both prompts, and the newer-signature stop comes before every instruction that sets the ``version:``
    line.
    """

    _SENTENCES = (
        (_NEWER_ENTRY_START, _NEWER_ENTRY_END),
        (_NEWER_LOOP_START, _NEWER_LOOP_END),
        (_UNKNOWN_SECTION_START, _UNKNOWN_SECTION_END),
    )

    def test_sentences_read_the_same_in_both_prompts(self):
        for first, last in self._SENTENCES:
            with self.subTest(first=first):
                req_text = _sentence(update_req("abc-123"), first, last, "req", "`## Level` value")
                prb_text = _sentence(update_prb("abc-123"), first, last, "prb", "`problem_statement` field")
                self.assertEqual(req_text, prb_text)

    def test_entry_stop_asks_before_any_edit_and_the_loop_stop_does_not_count(self):
        for doc_type, prompt in _PROMPTS.items():
            with self.subTest(doc_type=doc_type):
                flat = " ".join(prompt("abc-123").split())
                entry = flat[flat.index(_NEWER_ENTRY_START) : flat.index(_NEWER_ENTRY_END)]
                self.assertIn("stop at once, before any edit or `validate` call", entry)
                self.assertIn("with the `question` tool whether a newer SpecMgr wrote it", entry)
                self.assertIn("tell the user to upgrade SpecMgr", entry)
                self.assertIn("set only the `version:` line to the value the error names", entry)
                loop = flat[flat.index(_NEWER_LOOP_START) : flat.index(_NEWER_LOOP_END)]
                self.assertIn("stop the loop at once (that call does not count toward the limit below)", loop)
                # Order: the entry stop precedes sub-step 1, the loop stop precedes the stop rule and its count.
                self.assertLess(flat.index(_NEWER_ENTRY_START), flat.index("set or add only the `version:` line"))
                self.assertLess(flat.index(_NEWER_LOOP_START), flat.index(_STOP_RULE_START))
                self.assertLess(flat.index(_UNKNOWN_SECTION_START), flat.index(_STOP_RULE_START))
                self.assertIn(f"`specmgr://schema-history/{doc_type}` holds the conversion steps", flat)

    def test_real_newer_error_carries_the_signature_the_blocks_name(self):
        for doc_type in _PROMPTS:
            for version in ("1.4.0", "2.0.0"):
                with self.subTest(doc_type=doc_type, version=version):
                    text = _example(doc_type).replace("\nversion: 1.1.0\n", f"\nversion: {version}\n", 1)
                    for message in (_get_error(doc_type, text), _validate_message(doc_type, text)):
                        self.assertRegex(message, _VERSION_FIELD)
                        self.assertIn("written with a newer schema version", message)
                        self.assertNotIn("not a version in the schema history", message)


def _example(doc_type: str) -> str:
    """The packaged example of ``doc_type``, a valid document."""
    result = read_packaged_text(doc_type, "example", "md")
    assert "\nversion: 1.1.0\n" in result
    return result


def _frontmatter_end(text: str) -> int:
    """The index just after the closing ``---`` line of the frontmatter block of ``text``."""
    result = text.index("\n---\n", 4) + len("\n---\n")
    return result


def _with_status(text: str, status: str) -> str:
    """``text`` with its frontmatter ``status`` value replaced by ``status`` (not quoted)."""
    result = re.sub(r"^status: .*$", f"status: {status}", text, count=1, flags=re.M)
    return result


def _get_error(doc_type: str, text: str) -> str:
    """The ``ParseFailureResult.error`` of ``get_<type>(id)`` for ``text`` stored under a temporary docs root."""
    id_ = re.search(r"^id: (\S+)$", _example(doc_type), re.M).group(1)  # type: ignore[union-attr]
    module = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools.get_{doc_type}")
    cache = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools._cache")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / doc_type / "en" / id_[:2] / f"{id_}-stop-rule.md"
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
        with mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: tmp}):
            getattr(cache, f"reset_{doc_type}_cache")()
            try:
                seen = getattr(module, f"get_{doc_type}")(id_)
            finally:
                getattr(cache, f"reset_{doc_type}_cache")()
    assert isinstance(seen, ParseFailureResult), seen
    result = seen.error
    return result


def _validate_message(doc_type: str, text: str) -> str:
    """The first, capped ``errors[].message`` of ``validate(type=<type>, content=text, full=True)``, or, when the call
    raises a ``ValueError`` (the tool error an MCP client sees), its text after the ``_RAISED`` prefix."""
    try:
        checked = validate(type=doc_type, content=text, full=True)
    except ValueError as ex:
        checked = None
        result = f"{_RAISED}{ex}"
    if checked is not None:
        assert not checked.valid
        result = checked.errors[0].message
    return result


def _body(text: str) -> str:
    """``text`` without its frontmatter block and the blank lines after it."""
    result = text[_frontmatter_end(text) :].lstrip("\n")
    return result


class TestStopCategoriesOnRealErrors(unittest.TestCase):
    """G2 (Phase 130): the conditions the recovery blocks name, checked against the errors the tools return.

    Every frontmatter field error reads ``<d> frontmatter block, field '<f>' ...``; a YAML error reads ``... in "the
    frontmatter block", line N`` and names no field; a missing or empty frontmatter, and one without its closing
    ``---``, give the ``Found no frontmatter`` history-signature error of the field ``version`` (feat-326)
    from ``get_<d>(id)``, while ``validate(full=True)`` raises ``no frontmatter block was found`` for them (Phase 140).
    """

    def test_prompts_name_the_real_signatures(self):
        for doc_type, prompt in _PROMPTS.items():
            with self.subTest(doc_type=doc_type):
                flat = " ".join(prompt("abc-123").split())
                self.assertIn(_OTHER_FIELD_SIGNATURE, flat)
                self.assertIn(_YAML_SIGNATURE, flat)
                self.assertIn(f'fails with "{_NO_BLOCK_FOUND}"', flat)
                self.assertIn("raises or returns a tool error, not `valid: false`", flat)
                self.assertIn("the `Found no frontmatter` one is handled at entry only", flat)
                # The "missing or empty" error never reaches the loop: `validate(full=True)` raises for it.
                self.assertNotIn('the "missing or empty" one included', flat)
                self.assertIn(
                    "since your edit left no usable frontmatter block (a `---` line removed or broken, or a block "
                    "that is not a YAML mapping)",
                    flat,
                )
                self.assertIn("by the sub-step 3 rule that adds or fills a block or stops for a damaged one", flat)
                for condition in _GUARD_CONDITIONS:
                    self.assertIn(condition, flat)
                fix = flat[flat.index(_FIX_SENTENCE) :]
                for name in (_FIX_NO_CLOSING, _FIX_NO_OPENING, _FIX_NOT_MAPPING):
                    self.assertIn(name, fix)

    def test_version_only_error_does_not_stop_the_loop(self):
        """A wrong ``version`` names only the field ``version``: no stop category applies."""
        for doc_type in _PROMPTS:
            with self.subTest(doc_type=doc_type):
                text = _example(doc_type).replace("\nversion: 1.1.0\n", "\nversion: 1.0.1\n", 1)
                for message in (_get_error(doc_type, text), _validate_message(doc_type, text)):
                    self.assertRegex(message, _VERSION_FIELD)
                    self.assertNotRegex(message, _OTHER_FIELD)
                    self.assertNotIn(_YAML_ERROR, message)

    def test_version_plus_other_field_stops_at_entry(self):
        """A wrong ``version`` and a wrong ``status``: the ``get_<d>(id)`` error names both fields, so it enters the
        block and the entry-time stop applies; the capped ``validate`` message shows ``version`` first (feat-326
        Phase 190, G1), and once the ``version`` line is fixed it names ``status``, so the sub-step 4 stop category
        applies too."""
        for doc_type in _PROMPTS:
            with self.subTest(doc_type=doc_type):
                text = _example(doc_type).replace("\nversion: 1.1.0\n", "\nversion: 1.0.1\n", 1)
                text = _with_status(text, "bogus")
                seen = _get_error(doc_type, text)
                self.assertRegex(seen, _VERSION_FIELD)
                self.assertRegex(seen, _OTHER_FIELD)
                checked = _validate_message(doc_type, text)
                version = _VERSION_FIELD.search(checked)
                self.assertIsNotNone(version, checked)
                match = _OTHER_FIELD.search(checked)
                self.assertTrue(match is None or version.start() < match.start(), checked)  # type: ignore[union-attr]
                fixed = _validate_message(doc_type, text.replace("\nversion: 1.0.1\n", "\nversion: 1.1.0\n", 1))
                self.assertRegex(fixed, _OTHER_FIELD)
                self.assertNotRegex(fixed, _VERSION_FIELD)

    def test_missing_closing_delimiter_meets_the_damaged_block_guard(self):
        """A frontmatter without its closing ``---`` gives the "missing or empty" ``version`` error, while the raw text
        starts with a ``---`` line and holds ``id:`` above the H1: the damaged-block guard applies. A new block added
        on top leaves the old one in the body, and the body error that follows names no frontmatter field (the guard
        against deleting or moving lines above the H1 in sub-step 4)."""
        for doc_type in _PROMPTS:
            with self.subTest(doc_type=doc_type):
                text = _example(doc_type)
                end = _frontmatter_end(text)
                broken = text[: end - len("---\n")] + text[end:]
                seen = _get_error(doc_type, broken)
                self.assertRegex(seen, _VERSION_FIELD)
                self.assertIn(_MISSING_OR_EMPTY, seen)
                self.assertNotRegex(seen, _OTHER_FIELD)
                above_h1 = broken[: broken.index("\n# ")]
                self.assertTrue(broken.startswith("---\n"))
                self.assertRegex(above_h1, re.compile(r"^id: ", re.M))
                stacked = _validate_message(doc_type, "---\nversion: '1.1.0'\n---\n" + broken)
                self.assertNotRegex(stacked, _OTHER_FIELD)
                self.assertNotRegex(stacked, _VERSION_FIELD)
                self.assertNotIn(_YAML_ERROR, stacked)

    def test_missing_frontmatter_continues_with_a_new_block(self):
        """A text without a frontmatter block gives the same "missing or empty" error, but neither starts with a
        ``---`` line nor holds frontmatter keys above the H1: the guard does not apply, and the added block is
        valid."""
        for doc_type in _PROMPTS:
            with self.subTest(doc_type=doc_type):
                text = _example(doc_type)
                body = _body(text)
                seen = _get_error(doc_type, body)
                self.assertIn(_MISSING_OR_EMPTY, seen)
                self.assertNotRegex(seen, _OTHER_FIELD)
                above_h1 = body[: body.index("# ")]
                self.assertFalse(body.startswith("---"))
                self.assertNotRegex(above_h1, re.compile(r"^(id|created|status): ", re.M))
                self.assertTrue(validate(type=doc_type, content="---\nversion: '1.1.0'\n---\n" + body, full=True).valid)

    def test_no_usable_block_raises_in_validate(self):
        """E1 (Phase 140): every text without a usable frontmatter block gives the "missing or empty" error from
        ``get_<d>(id)``, but ``validate(full=True)`` raises ``no frontmatter block was found`` for it, so that error
        never reaches the loop as ``valid: false``. An edit in the loop that removes or breaks a ``---`` line meets
        the same raised error, which the prompts name as a stop category."""
        for doc_type in _PROMPTS:
            text = _example(doc_type)
            end = _frontmatter_end(text)
            body = _body(text)
            shapes = {
                "no block": body,
                "empty block": "---\n---\n" + body,
                "no closing": text[: end - len("---\n")] + text[end:],
                "no opening": text[len("---\n") :],
                "comment only": "---\n# note\n---\n" + body,
                "null": "---\nnull\n---\n" + body,
                "tilde": "---\n~\n---\n" + body,
                "empty mapping": "---\n{}\n---\n" + body,
            }
            for name, shape in shapes.items():
                with self.subTest(doc_type=doc_type, shape=name):
                    self.assertIn(_MISSING_OR_EMPTY, _get_error(doc_type, shape))
                    message = _validate_message(doc_type, shape)
                    self.assertTrue(message.startswith(_RAISED), message)
                    self.assertIn(_NO_BLOCK_FOUND, message)

    def test_delimiter_breaking_edit_raises_and_the_prompts_name_it(self):
        """E1 (Phase 140): an edit of the ``version:`` line that also drops the closing ``---`` makes the
        ``validate(full=True)`` call raise ``no frontmatter block was found``, not return ``valid: false``; the
        prompts name that wording as a stop category of the loop."""
        for doc_type, prompt in _PROMPTS.items():
            with self.subTest(doc_type=doc_type):
                text = _example(doc_type)
                edited = text.replace("\nversion: 1.1.0\n---\n", "\nversion: '1.1.0'\n", 1)
                self.assertNotEqual(text, edited)
                message = _validate_message(doc_type, edited)
                self.assertTrue(message.startswith(_RAISED), message)
                self.assertIn(_NO_BLOCK_FOUND, message)
                flat = " ".join(prompt("abc-123").split())
                stop = flat.index("Stop the loop when `validate` reports")
                self.assertGreater(flat.index(f'fails with "{_NO_BLOCK_FOUND}"'), stop)

    def test_yaml_error_names_no_field(self):
        """A YAML error never names the field ``version``, so ``get_<d>(id)`` sends it to the route for other parse
        failures; one the agent makes in the ``version:`` line reaches ``validate`` during the loop, so the YAML
        stop category is needed."""
        for doc_type in _PROMPTS:
            with self.subTest(doc_type=doc_type):
                text = _with_status(_example(doc_type), "[unclosed")
                for message in (_get_error(doc_type, text), _validate_message(doc_type, text)):
                    self.assertIn(_YAML_ERROR, message)
                    self.assertNotRegex(message, _VERSION_FIELD)
                    self.assertNotRegex(message, _OTHER_FIELD)
                own_edit = _example(doc_type).replace("\nversion: 1.1.0\n", "\nversion: '1.1.0\n", 1)
                message = _validate_message(doc_type, own_edit)
                self.assertIn(_YAML_ERROR, message)
                self.assertNotRegex(message, _VERSION_FIELD)


#: A line an empty frontmatter block may hold between its two ``---`` lines (Phase 150): blank, a comment, or one of
#: the placeholders ``null``, ``~`` and ``{}``; the placeholders are replaced by the ``version:`` line.
_EMPTY_LINE = re.compile(r"^(\s*|#.*|null|~|\{\})\s*$")
_PLACEHOLDER = re.compile(r"^(null|~|\{\})\s*$")

#: A frontmatter key at the start of a line, such as ``id:``, ``created:`` or ``status:``.
_KEY = re.compile(r"^[A-Za-z_][\w-]*:")


def _h1_index(doc_type: str, text: str) -> int:
    """The index of the H1 line of the packaged example of ``doc_type`` in ``text``."""
    h1 = re.search(r"^# .*$", _body(_example(doc_type)), re.M).group(0)  # type: ignore[union-attr]
    result = 0 if text.startswith(h1) else text.index("\n" + h1) + 1
    return result


def _prescribed(doc_type: str, text: str) -> tuple[str, str]:
    """The path the sub-step 3 rule prescribes for a "missing or empty" error of ``text``, as ``(path, repaired)``.

    A test-side reading of the rule (Phase 150): with no ``---`` line and no frontmatter key above the H1, ``add`` a
    block at the top; with an empty block (a ``---`` line first after any blank lines, then only blank lines, a
    comment or a placeholder, then a second ``---`` line), ``fill`` it in place; otherwise stop, naming the proposed
    fix by what the raw text shows. ``repaired`` is the text after an add or a fill, else empty.
    """
    above = text[: _h1_index(doc_type, text)].splitlines()
    delimiters = [index for index, line in enumerate(above) if line.strip() == "---"]
    has_key = any(_KEY.match(line) for line in above)
    if not delimiters and not has_key:
        result = ("add", f"---\n{_VERSION_LINE}\n---\n" + text)
        return result
    first = next((index for index, line in enumerate(above) if line.strip()), None)
    opened = first is not None and above[first].strip() == "---"
    closing = next((index for index in delimiters if opened and index > first), None)  # type: ignore[operator]
    if opened and closing is not None and all(_EMPTY_LINE.match(line) for line in above[first + 1 : closing]):
        inner = [line for line in above[first + 1 : closing] if not _PLACEHOLDER.match(line)]
        lines = above[: first + 1] + [_VERSION_LINE] + inner + above[closing:]
        result = ("fill", "\n".join(lines) + "\n" + text[_h1_index(doc_type, text) :])
    elif opened and closing is None:
        result = (_FIX_NO_CLOSING, "")
    elif not opened and has_key:
        result = (_FIX_NO_OPENING, "")
    else:
        result = (_FIX_NOT_MAPPING, "")
    return result


class TestMissingOrEmptyPathsOnRealErrors(unittest.TestCase):
    """I1 (Phase 150): for every shape that gives the "missing or empty" error, the path the prompts prescribe.

    Every shape below gives that error of the field ``version`` from ``get_<d>(id)`` (so the recovery block is
    entered) and makes ``validate(full=True)`` raise ``no frontmatter block was found``. A text without a block takes
    the add path and an empty block is filled in place; both then validate. An unclosed block, keys without an
    opening ``---`` line and a block that is not a YAML mapping meet the damaged-block guard, whose proposed fix names
    that defect; the ``version:`` line put into such a block does not make it valid.
    """

    def _shapes(self, doc_type: str) -> dict[str, tuple[str, str]]:
        """``{name: (text, expected path)}`` over broken copies of the packaged example of ``doc_type``."""
        text = _example(doc_type)
        end = _frontmatter_end(text)
        body = _body(text)
        result = {
            "no block": (body, "add"),
            "empty": ("---\n---\n" + body, "fill"),
            "blank lines": ("---\n\n\n---\n" + body, "fill"),
            "comment": ("---\n# note\n---\n" + body, "fill"),
            "null": ("---\nnull\n---\n" + body, "fill"),
            "tilde": ("---\n~\n---\n" + body, "fill"),
            "empty mapping": ("---\n{}\n---\n" + body, "fill"),
            "blank first line, empty": ("\n---\n---\n" + body, "fill"),
            "blank first lines, null": ("\n\n---\nnull\n---\n" + body, "fill"),
            "no closing": (text[: end - len("---\n")] + text[end:], _FIX_NO_CLOSING),
            "no opening": (text[len("---\n") :], _FIX_NO_OPENING),
            "keys only": (text[len("---\n") : end - len("---\n")] + text[end:], _FIX_NO_OPENING),
            "list": ("---\n- a\n- b\n---\n" + body, _FIX_NOT_MAPPING),
            "scalar": ("---\nversion '1.1.0'\n---\n" + body, _FIX_NOT_MAPPING),
        }
        return result

    def test_every_shape_enters_the_block_and_raises_in_validate(self):
        for doc_type in _PROMPTS:
            for name, (text, _) in self._shapes(doc_type).items():
                with self.subTest(doc_type=doc_type, shape=name):
                    seen = _get_error(doc_type, text)
                    self.assertRegex(seen, _VERSION_FIELD)
                    self.assertIn(_MISSING_OR_EMPTY, seen)
                    self.assertNotRegex(seen, _OTHER_FIELD)
                    message = _validate_message(doc_type, text)
                    self.assertTrue(message.startswith(_RAISED), message)
                    self.assertIn(_NO_BLOCK_FOUND, message)

    def test_add_and_fill_paths_validate(self):
        """The add path and the fill path give a valid document; a fill adds only the ``version:`` line and drops
        only a ``null``/``~``/``{}`` placeholder line."""
        for doc_type in _PROMPTS:
            for name, (text, expected) in self._shapes(doc_type).items():
                if expected not in ("add", "fill"):
                    continue
                with self.subTest(doc_type=doc_type, shape=name):
                    path, repaired = _prescribed(doc_type, text)
                    self.assertEqual(expected, path)
                    self.assertTrue(validate(type=doc_type, content=repaired, full=True).valid, repaired[:80])
                    if path == "add":
                        self.assertEqual(f"---\n{_VERSION_LINE}\n---\n" + text, repaired)
                        continue
                    added = [line for line in repaired.splitlines() if line not in text.splitlines()]
                    self.assertEqual([_VERSION_LINE], added)
                    removed = [line for line in text.splitlines() if line not in repaired.splitlines()]
                    self.assertTrue(all(_PLACEHOLDER.match(line) for line in removed), removed)

    def test_damaged_shapes_meet_the_guard_with_the_named_fix(self):
        """An unclosed block, keys without an opening ``---`` line and a block that is not a YAML mapping meet the
        guard; the proposed fix the prompts name for each matches what the raw text shows. For the shapes that start
        with a ``---`` line, putting the ``version:`` line after it does not repair them, so filling is not safe; the
        keys without an opening ``---`` line need that line, which only the ``repair`` prompt may add."""
        for doc_type, prompt in _PROMPTS.items():
            flat = " ".join(prompt("abc-123").split())
            fix = flat[flat.index(_FIX_SENTENCE) : flat.index(_STOP_RULE_START)]
            for name, (text, expected) in self._shapes(doc_type).items():
                if expected in ("add", "fill"):
                    continue
                with self.subTest(doc_type=doc_type, shape=name):
                    path, _ = _prescribed(doc_type, text)
                    self.assertEqual(expected, path)
                    self.assertIn(expected, fix)
                    if not text.startswith("---"):
                        continue
                    filled = re.sub(r"\A(\s*---\n)?", lambda m: (m.group(0) or "---\n") + _VERSION_LINE + "\n", text)
                    try:
                        checked = validate(type=doc_type, content=filled, full=True).valid
                    except ValueError:
                        checked = False
                    self.assertFalse(checked, name)

    def test_prompts_name_the_three_paths_in_order(self):
        for doc_type, prompt in _PROMPTS.items():
            with self.subTest(doc_type=doc_type):
                flat = " ".join(prompt("abc-123").split())
                positions = [flat.index(condition) for condition in _GUARD_CONDITIONS]
                self.assertEqual(sorted(positions), positions)
                self.assertLess(positions[-1], flat.index(_FIX_SENTENCE))
                self.assertLess(flat.index(_FIX_SENTENCE), flat.index(_SUB_STEP_4_START))


if __name__ == "__main__":
    unittest.main()
