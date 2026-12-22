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

"""ACC-007: the stop rule of the req/prb recovery blocks reads the same in both prompts (feat-306, REQ-003).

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


def _stop_rule(text: str, domain: str, field: str) -> str:
    """The whitespace-normalized stop rule of ``text``, with the domain name and the recovered field as placeholders."""
    flat = " ".join(text.split())
    start = flat.index(_STOP_RULE_START)
    end = flat.index(_STOP_RULE_END, start) + len(_STOP_RULE_END)
    result = flat[start:end].replace(field, "<field>")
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
        substitution is the one the rule needs."""
        req_rule = _stop_rule(update_req("abc-123"), "req", "`## Level` value")
        prb_rule = _stop_rule(update_prb("abc-123"), "prb", "`problem_statement` field")
        self.assertIn('type="<domain>"', req_rule)
        self.assertEqual(req_rule, prb_rule)


if __name__ == "__main__":
    unittest.main()
