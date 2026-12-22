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

"""ACC-007: the stop rule and sub-step 4 of the req/prb recovery blocks read the same in both prompts (feat-306, REQ-003).

The test compares two domains' prompts, so it lives next to the other cross-domain workflow-text test
(``test_schema_version_workflow_texts.py``) and not in one domain's prompt test.
"""

from __future__ import annotations

import unittest

from biz.dfch.specmgr.prb.prompts.update_prb import update_prb
from biz.dfch.specmgr.req.prompts.update_req import update_req

#: The first and the last words of the stop rule in sub-step 4 of both recovery blocks.
_STOP_RULE_START = "Stop the loop when `validate` reports"
_STOP_RULE_END = "then start again with step 1."

#: The first words of sub-step 4 and of sub-step 5 of both recovery blocks.
_SUB_STEP_4_START = "4. Dry-run the repaired text with"
_SUB_STEP_5_START = "5. Write the `validate`-green text back"

#: The first and the last words of the one sentence of sub-step 4 that differs by design: the body defect the
#: ``version`` error hid (``## Level``: choose the kind; ``problem_statement``: do sub-steps 2 and 3).
_BODY_DEFECT_START = "If `validate` then names the"
_BODY_DEFECT_END = "before you call `validate` again."


def _stop_rule(text: str, domain: str, field: str) -> str:
    """The whitespace-normalized stop rule of ``text``, with the domain name and the recovered field as placeholders."""
    flat = " ".join(text.split())
    start = flat.index(_STOP_RULE_START)
    end = flat.index(_STOP_RULE_END, start) + len(_STOP_RULE_END)
    result = flat[start:end].replace(field, "<field>")
    result = result.replace(f"get_{domain}", "get_<domain>").replace(f'type="{domain}"', 'type="<domain>"')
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
    result = result.replace(field, "<field>")
    result = result.replace(f"get_{domain}", "get_<domain>").replace(f'type="{domain}"', 'type="<domain>"')
    return result


class TestUpdateRecoveryStopRule(unittest.TestCase):
    """The stop rule of the ``update_req`` and ``update_prb`` recovery blocks."""

    def test_stop_rule_reads_the_same_in_update_req_and_update_prb(self):
        """The stop-rule sentences of the two recovery blocks use the same
        wording, adapted only for the domain name and the recovered field:
        extracted from both rendered prompts, with those replaced by
        placeholders and whitespace normalized, they are equal
        (feat-306-update-recovery-exit, REQ-003, ACC-007). The rule names
        neither the recovered field nor `get_<domain>` today, so those two
        substitutions only guard against future drift; the `type="<domain>"`
        and `get_<domain>` substitutions are the ones the rule needs (the
        rule names the entering `get_<domain>(id)` error, Phase 120)."""
        req_rule = _stop_rule(update_req("abc-123"), "req", "`## Level` value")
        prb_rule = _stop_rule(update_prb("abc-123"), "prb", "`problem_statement` field")
        self.assertIn('type="<domain>"', req_rule)
        self.assertIn("`get_<domain>(id)`", req_rule)
        self.assertEqual(req_rule, prb_rule)

    def test_sub_step_4_reads_the_same_in_update_req_and_update_prb(self):
        """The whole of sub-step 4 -- the loop sentences, which name the stop
        rule and apply to a `version` error or a body error only, and the
        stop rule -- reads the same in both recovery blocks, once the domain
        name and the recovered field are placeholders and the one sentence
        that differs by design (what to do for the body defect the `version`
        error hid) is normalized (feat-306-update-recovery-exit, REQ-003,
        Phase 120)."""
        req_step = _sub_step_4(update_req("abc-123"), "req", "`## Level` value")
        prb_step = _sub_step_4(update_prb("abc-123"), "prb", "`problem_statement` field")
        self.assertEqual(1, req_step.count("<body-defect sentence>"))
        self.assertIn("for a `version` error or a body error, apply the smallest fix", req_step)
        self.assertEqual(req_step, prb_step)


if __name__ == "__main__":
    unittest.main()
