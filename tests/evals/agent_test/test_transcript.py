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

"""`agent_test.transcript` tests: the reader and the sequential step matcher
on fixtures derived from real transcripts (Task 220.120).

`real-*.ndjson` are trimmed copies of real `claude -p` transcripts (the
event and block shapes are the real ones; usage, ids of the session and
the long tool lists are removed). `plan-dec.ndjson` is the transcript of
the test plan set (`conftest.PLAN_FILES`), built from the same real events.
"""

from __future__ import annotations

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

from agent_test import expressions, plans, transcript
from agent_test.driver import parse_result_event, read_events
from agent_test.transcript import STATUS_MATCHED, STATUS_MISSING

from .conftest import FIXTURES_DIR, SEED_ID, SEED_VALUES, write_plans

_MIXED = FIXTURES_DIR / "real-mixed-calls.ndjson"
_LIFECYCLE = FIXTURES_DIR / "real-dec-lifecycle.ndjson"
_PLAN_DEC = FIXTURES_DIR / "plan-dec.ndjson"
_PLAN_PROMPT = FIXTURES_DIR / "plan-prompt.ndjson"
_PLAN_PROMPT_ERROR = FIXTURES_DIR / "plan-prompt-error.ndjson"
#: Two MCP calls the agent made in parallel (one assistant message, two
#: `assistant` events with the same message id, then the two results),
#: trimmed from the `gol` transcript of the real full run 20261130T103204Z.
_PARALLEL = FIXTURES_DIR / "real-parallel-calls.ndjson"


def _tool_use_name(event: dict[str, object]) -> str | None:
    """Return the tool name of an assistant event with one `tool_use` block."""
    if event.get("type") != "assistant":
        return None
    block = event["message"]["content"][0]  # type: ignore[index]
    return block.get("name") if block.get("type") == "tool_use" else None


class TestReadCalls(unittest.TestCase):
    def test_the_real_mixed_transcript_gives_four_classified_calls(self) -> None:
        result = transcript.read_calls(_MIXED)

        self.assertEqual([call.kind for call in result], ["builtin", "resource", "mcp", "bash"])
        self.assertEqual([call.index for call in result], [0, 1, 2, 3])
        self.assertEqual(result[0].name, "ToolSearch")
        self.assertTrue(all(call.has_result for call in result))

    def test_a_resource_read_has_the_server_the_uri_and_the_text_of_the_contents(self) -> None:
        result = transcript.read_calls(_MIXED)[1]

        self.assertEqual((result.server, result.uri), ("specmgr", "specmgr://version"))
        self.assertEqual(json.loads(result.text), {"specmgr": "0.38.0", "fastembed": "0.9.1"})
        self.assertFalse(result.is_error)

    def test_a_raising_mcp_tool_has_the_prefix_stripped_and_the_error_text(self) -> None:
        result = transcript.read_calls(_MIXED)[2]

        self.assertEqual((result.server, result.tool, result.name), ("specmgr", "get_dec", "mcp__specmgr__get_dec"))
        self.assertTrue(result.is_error)
        self.assertTrue(result.text.startswith("id 'not-a-uuid' is not a canonical lowercase-hex UUID"))
        self.assertEqual(result.actual().is_error, True)

    def test_a_bash_call_has_the_command_the_output_and_the_exit_code(self) -> None:
        result = transcript.read_calls(_MIXED)[3]

        self.assertIn("specmgr req-parse /nonexistent.md", result.command or "")
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(
            result.text, "Error parsing '/nonexistent.md': [Errno 2] No such file or directory: '/nonexistent.md'"
        )
        self.assertIsNone(result.actual().is_error)
        self.assertEqual(result.actual().exit_code, 1)

    def test_the_real_lifecycle_pairs_results_by_id_also_for_parallel_calls(self) -> None:
        result = transcript.read_calls(_LIFECYCLE)

        self.assertEqual(len(result), 19)
        self.assertEqual(result[0].kind, "builtin")
        self.assertEqual([call.tool for call in result[1:4]], ["get_dec_template", "get_dec_example", "get_dec_schema"])
        self.assertTrue(all(call.has_result and call.kind == "mcp" for call in result[1:]))
        invalid, absent = result[15], result[16]
        self.assertEqual((invalid.tool, absent.tool), ("get_dec", "get_dec"))
        self.assertIn("is not a canonical lowercase-hex UUID", invalid.text)
        self.assertIn("no decision found with id", absent.text)
        self.assertTrue(invalid.is_error and absent.is_error)
        self.assertEqual([call.is_error for call in result[1:15]], [False] * 14)

    def test_the_server_entry_of_a_network_transport_is_kept(self) -> None:
        events = read_events(_MIXED)
        text = (
            json.dumps(events)
            .replace("mcp__specmgr__get_dec", "mcp__specmgr-sse__get_dec")
            .replace('"server": "specmgr"', '"server": "specmgr-http"')
        )

        result = transcript.calls_from_events(json.loads(text))

        self.assertEqual((result[2].kind, result[2].server, result[2].tool), ("mcp", "specmgr-sse", "get_dec"))
        self.assertEqual((result[1].kind, result[1].server), ("resource", "specmgr-http"))

    def test_a_tool_of_another_mcp_server_is_a_built_in(self) -> None:
        events = json.loads(json.dumps(read_events(_MIXED)).replace("mcp__specmgr__get_dec", "mcp__other__get_dec"))

        result = transcript.calls_from_events(events)

        self.assertEqual(result[2].kind, "builtin")
        self.assertIsNone(result[2].tool)

    def test_a_call_without_a_result_is_kept_and_marked(self) -> None:
        events = [event for event in read_events(_MIXED) if event.get("type") != "user"]

        result = transcript.calls_from_events(events)

        self.assertEqual(len(result), 4)
        self.assertFalse(any(call.has_result for call in result))

    def test_split_exit(self) -> None:
        self.assertEqual(transcript.split_exit("0.38.0\nEXIT=0"), ("0.38.0", 0))
        self.assertEqual(transcript.split_exit("EXIT=2\n"), ("", 2))
        self.assertEqual(transcript.split_exit("a\nb\nEXIT=17\n\n"), ("a\nb", 17))
        self.assertEqual(transcript.split_exit("no exit line"), ("no exit line", None))

    def test_split_exit_ignores_the_cwd_reset_note_after_the_exit_line(self) -> None:
        # a real Bash result of `cd <dir> && find . -type f | sort; echo "EXIT=$?"` (Phase 230)
        text = "./agent/doc-repairer.md\n./skill/uc-diagram/SKILL.md\nEXIT=0\nShell cwd was reset to /run-dir/agent-cwd"

        self.assertEqual(transcript.split_exit(text), ("./agent/doc-repairer.md\n./skill/uc-diagram/SKILL.md", 0))
        self.assertEqual(transcript.split_exit("x\nShell cwd was reset to /a"), ("x\nShell cwd was reset to /a", None))
        self.assertEqual(transcript.split_exit("EXIT=0\nmore output"), ("EXIT=0\nmore output", None))
        self.assertEqual(transcript.split_exit(""), ("", None))

    def test_content_text_reads_a_string_and_text_blocks(self) -> None:
        self.assertEqual(transcript.content_text("abc"), "abc")
        self.assertEqual(
            transcript.content_text([{"type": "text", "text": "a"}, {"type": "image"}, {"type": "text", "text": "b"}]),
            "a\nb",
        )
        self.assertEqual(transcript.content_text([{"type": "tool_reference", "tool_name": "x"}]), "")
        self.assertEqual(transcript.content_text(None), "")


class TestAgentReport(unittest.TestCase):
    def test_the_real_json_lines_report_is_parsed(self) -> None:
        result = transcript.parse_agent_report(parse_result_event(_LIFECYCLE).result_text)

        self.assertEqual(list(result), [str(number) for number in range(1, 19)])
        self.assertEqual({entry.result for entry in result.values()}, {"PASS"})
        self.assertEqual(result["15"].actual, "error: id 'not-a-uuid' is not a canonical lowercase-hex UUID")

    def test_a_report_that_is_not_json_lines_gives_nothing(self) -> None:
        result = transcript.parse_agent_report(parse_result_event(_MIXED).result_text)

        self.assertEqual(result, {})

    def test_other_lines_are_ignored_and_the_result_is_upper_case(self) -> None:
        text = 'Here is the report:\n```\n{"step": "a.1", "result": "pass", "actual": 3}\n{broken\n{"no": "step"}\n[1]\n{"step": "a.2", "result": "FAIL", "actual": "x"}\n```'

        result = transcript.parse_agent_report(text)

        self.assertEqual(
            result, {"a.1": transcript.AgentStepReport("PASS", "3"), "a.2": transcript.AgentStepReport("FAIL", "x")}
        )


class _MatchCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-transcript-")
        self.addCleanup(self._tmp.cleanup)
        plan_set = plans.load_plan_set(write_plans(Path(self._tmp.name) / "plans"))
        self.steps = plans.build_calls(plan_set.plan("dec"), SEED_VALUES)[0].steps
        self.prompt_step = plans.build_calls(plan_set.plan("prompts"), SEED_VALUES)[0].steps[0]
        self.events = read_events(_PLAN_DEC)

    def _match(
        self, events: list[dict[str, object]] | None = None, server: str = "specmgr"
    ) -> dict[str, transcript.StepResult]:
        calls = transcript.calls_from_events(self.events if events is None else events)
        report = transcript.parse_agent_report(parse_result_event(_PLAN_DEC).result_text)
        return {step.step_id: step for step in transcript.match_steps("dec", self.steps, calls, server, report)}

    def _without(self, name: str, nth: int = 0) -> list[dict[str, object]]:
        """Return the events without the nth call of a tool and without its result."""
        uses = [event for event in self.events if _tool_use_name(event) == name]
        tool_use_id = uses[nth]["message"]["content"][0]["id"]  # type: ignore[index]
        return [event for event in self.events if tool_use_id not in json.dumps(event)]


class TestMatchSteps(_MatchCase):
    def test_every_step_is_matched_in_order_and_built_ins_are_ignored(self) -> None:
        result = self._match()

        self.assertEqual(list(result), [step.id for step in self.steps])
        self.assertEqual({step.status for step in result.values()}, {STATUS_MATCHED})
        self.assertEqual([step.call_index for step in result.values()], [1, 2, 3, 4, 5, 6, 7, 8])
        self.assertTrue(all(step.check_ok for step in result.values()))
        self.assertEqual({step.agent_result for step in result.values()}, {"PASS"})

    def test_the_actual_value_comes_from_the_transcript(self) -> None:
        result = self._match()

        self.assertIn(SEED_ID, result["dec.get"].actual.text)
        self.assertEqual(result["dec.get"].server, "specmgr")
        self.assertTrue(result["dec.get-invalid"].actual.is_error)
        self.assertEqual(json.loads(result["dec.version"].actual.text)["specmgr"], "0.38.0")
        self.assertEqual(
            result["dec.headings"].actual.text, '{"Kontext und Problemstellung": "Context and Problem Statement"}'
        )
        self.assertEqual(
            (result["dec.cli-version"].actual.text, result["dec.cli-version"].actual.exit_code), ("0.38.0", 0)
        )
        self.assertEqual(result["dec.copy"].actual.exit_code, 0)
        self.assertEqual(result["dec.cli-diagram"].actual.exit_code, 2)
        self.assertEqual(result["dec.get"].agent_actual, "as expected")

    def test_the_same_item_twice_is_matched_to_two_calls_in_order(self) -> None:
        result = self._match()

        self.assertEqual((result["dec.get"].call_index, result["dec.get-invalid"].call_index), (1, 3))
        self.assertFalse(result["dec.get"].actual.is_error)

    def test_a_missing_call_leaves_its_step_missing_and_the_others_matched(self) -> None:
        result = self._match(self._without("mcp__specmgr__list_dec"))

        self.assertEqual(result["dec.list"].status, STATUS_MISSING)
        self.assertFalse(result["dec.list"].check_ok)
        self.assertIsNone(result["dec.list"].actual)
        self.assertEqual(result["dec.list"].note, "no call of list_dec after the previous step's call")
        self.assertEqual([step.status for step in result.values()].count(STATUS_MATCHED), 7)

    def test_a_missing_first_call_of_an_item_shifts_the_match_and_fails_the_check(self) -> None:
        result = self._match(self._without("mcp__specmgr__get_dec", 0))

        self.assertEqual(result["dec.get"].status, STATUS_MATCHED)
        self.assertFalse(result["dec.get"].check_ok)
        self.assertEqual(result["dec.get"].checks[0].detail, "is_error is true")
        self.assertEqual(result["dec.list"].status, STATUS_MISSING)
        self.assertIn("an earlier call exists at position 1 (out of order)", result["dec.list"].note)
        self.assertEqual(result["dec.get-invalid"].status, STATUS_MISSING)
        self.assertEqual(result["dec.version"].status, STATUS_MATCHED)

    def test_a_call_out_of_order_is_not_matched(self) -> None:
        events = list(self.events)
        first = next(index for index, event in enumerate(events) if _tool_use_name(event) == "mcp__specmgr__get_dec")
        listing = next(index for index, event in enumerate(events) if _tool_use_name(event) == "mcp__specmgr__list_dec")
        events[first : first + 2], events[listing : listing + 2] = (
            events[listing : listing + 2],
            events[first : first + 2],
        )

        result = self._match(events)

        self.assertEqual(result["dec.get"].status, STATUS_MATCHED)
        self.assertEqual(result["dec.get"].call_index, 2)
        self.assertEqual(result["dec.list"].status, STATUS_MISSING)
        self.assertIn("an earlier call exists at position 1 (out of order)", result["dec.list"].note)

    def test_a_resource_is_matched_by_its_uri_and_a_template_by_the_read_uri(self) -> None:
        other = json.loads(json.dumps(self.events).replace("specmgr://i18n/headings/de", "specmgr://i18n/headings/fr"))

        result = self._match(other)

        self.assertEqual(result["dec.version"].status, STATUS_MATCHED)
        self.assertEqual(result["dec.headings"].status, STATUS_MISSING)
        self.assertEqual(
            result["dec.headings"].note, "no call of specmgr://i18n/headings/{language} after the previous step's call"
        )

    def test_a_bash_result_without_the_exit_line_is_matched_but_fails(self) -> None:
        events = json.loads(json.dumps(self.events).replace("0.38.0\\nEXIT=0", "0.38.0"))

        result = self._match(events)["dec.cli-version"]

        self.assertEqual(result.status, STATUS_MATCHED)
        self.assertFalse(result.check_ok)
        self.assertIn("does not end with an EXIT=<n> line", result.note)
        self.assertEqual([check.ok for check in result.checks], [False, True])

    def test_a_cli_step_needs_a_bash_call_of_its_command(self) -> None:
        events = json.loads(json.dumps(self.events).replace("specmgr version", "specmgr docs"))

        result = self._match(events)

        self.assertEqual(result["dec.cli-version"].status, STATUS_MISSING)
        self.assertEqual(result["dec.copy"].status, STATUS_MATCHED)

    def test_a_shell_step_needs_its_exact_command(self) -> None:
        events = json.loads(
            json.dumps(self.events).replace("cp /run-dir/fixtures/broken.md", "cp -v /run-dir/fixtures/broken.md")
        )

        result = self._match(events)

        self.assertEqual(result["dec.copy"].status, STATUS_MISSING)
        self.assertEqual(result["dec.copy"].note, "no call of the command after the previous step's call")

    def test_a_call_through_another_server_entry_does_not_match(self) -> None:
        result = self._match(server="specmgr-sse")

        self.assertEqual(result["dec.get"].status, STATUS_MISSING)
        self.assertEqual(result["dec.version"].status, STATUS_MISSING)
        self.assertEqual(result["dec.cli-version"].status, STATUS_MATCHED)

    def test_a_failed_check_names_expected_and_actual(self) -> None:
        events = json.loads(json.dumps(self.events))
        use = next(event for event in events if _tool_use_name(event) == "mcp__specmgr__list_dec")
        answer = events[events.index(use) + 1]["message"]["content"][0]
        answer["content"] = json.dumps({"total": 0, "results": [], "error_count": 0})

        result = self._match(events)["dec.list"]

        self.assertEqual(result.status, STATUS_MATCHED)
        self.assertFalse(result.check_ok)
        self.assertEqual(result.checks[0].expected, "results: length 1")
        self.assertEqual(result.checks[0].detail, "length 0")
        self.assertEqual(result.checks[1].detail, "the path does not exist")
        self.assertEqual(result.agent_result, "PASS")

    def test_a_call_without_a_result_is_matched_but_fails(self) -> None:
        events = [
            event for event in self.events if "toolu_stub_copy" not in json.dumps(event) or event["type"] == "assistant"
        ]

        result = self._match(events)["dec.copy"]

        self.assertEqual(result.status, STATUS_MATCHED)
        self.assertFalse(result.check_ok)
        self.assertEqual(result.note, "the call has no result in the transcript")

    def test_to_json_has_expected_and_actual_and_shortens_a_long_text(self) -> None:
        events = json.loads(json.dumps(self.events).replace("0.38.0\\nEXIT=0", "0.38.0" + "x" * 5000 + "\\nEXIT=0"))

        result = self._match(events)["dec.cli-version"].to_json()

        self.assertEqual(result["step"], "dec.cli-version")
        self.assertEqual(result["expected"], ["exit_code 0", 'regex "\\\\d+\\\\.\\\\d+"'])
        self.assertEqual(result["actual"]["exit_code"], 0)
        self.assertEqual(len(result["actual"]["text"]), transcript.MAX_ACTUAL_TEXT_CHARS)
        self.assertEqual(result["actual"]["text_chars"], 5006)
        json.dumps(result)

    def test_a_missing_step_as_json_has_no_actual(self) -> None:
        result = self._match(self._without("mcp__specmgr__list_dec"))["dec.list"].to_json()

        self.assertEqual((result["status"], result["actual"], result["checks"]), (STATUS_MISSING, None, []))


class TestCheckPromptStep(_MatchCase):
    def test_a_prompt_step_is_checked_against_the_result_event(self) -> None:
        result = transcript.check_prompt_step(
            "prompts.create_dec", self.prompt_step, "specmgr", parse_result_event(_PLAN_PROMPT)
        )

        self.assertEqual((result.status, result.check_ok, result.item), (STATUS_MATCHED, True, "create_dec"))
        self.assertEqual(result.actual.text, "The decision was created from the prompt.")
        self.assertIsNone(result.call_index)

    def test_a_prompt_call_that_ended_with_an_error_fails_the_check(self) -> None:
        result = transcript.check_prompt_step(
            "prompts.create_dec", self.prompt_step, "specmgr", parse_result_event(_PLAN_PROMPT_ERROR)
        )

        self.assertEqual((result.status, result.check_ok), (STATUS_MATCHED, False))
        self.assertEqual(result.checks[0].detail, "is_error is true")

    def test_a_prompt_call_without_a_result_event_is_missing(self) -> None:
        result = transcript.check_prompt_step("prompts.create_dec", self.prompt_step, "specmgr", None)

        self.assertEqual((result.status, result.check_ok), (STATUS_MISSING, False))


class TestPromptTranscriptRequirements(unittest.TestCase):
    """G2 of the feature review: a prompt step's outcome is the RESULT: line AND the transcript (REQ-007)."""

    _ID = "0123abcd-0000-4000-8000-000000000001"

    def setUp(self) -> None:
        self.requirement = plans.TranscriptRequirement(
            tools=("update", "edit"),
            expect=(
                _expression({"is_error": False}),
                _expression({"path": "error", "exists": False}),
                _expression({"path": "frontmatter.id", "equals": "{{result.id}}"}),
            ),
        )
        self.step = plans.Step(
            id="prompts.update_dec",
            kind=plans.STEP_PROMPT,
            item="update_dec",
            instruction="",
            expected="",
            expect=(_expression({"is_error": False}), _expression({"regex": "RESULT: \\S+ updated"})),
            arguments="by-title",
            transcript=(self.requirement,),
        )
        self.agent_result = dataclasses.replace(
            parse_result_event(_PLAN_PROMPT), is_error=False, result_text=f"Done.\nRESULT: {self._ID} updated"
        )

    def _call(self, index: int, tool: str, text: str, *, is_error: bool = False, server: str = "specmgr"):
        return transcript.ToolCall(
            index=index,
            tool_use_id=f"t{index}",
            name=f"mcp__{server}__{tool}",
            kind=transcript.CALL_MCP,
            server=server,
            tool=tool,
            has_result=True,
            is_error=is_error,
            text=text,
        )

    def _written(self, identifier: str) -> str:
        return json.dumps({"frontmatter": {"id": identifier}, "snippet": None})

    def test_a_matching_write_call_makes_the_step_pass(self) -> None:
        calls = [self._call(0, "list_dec", "[]"), self._call(1, "edit", self._written(self._ID))]

        result = transcript.check_prompt_step("prompts.update_dec", self.step, "specmgr", self.agent_result, calls)

        self.assertTrue(result.check_ok, [check.detail for check in result.checks])
        self.assertEqual(len(result.checks), 3)
        self.assertTrue(result.checks[2].expected.startswith("transcript: a call of update or edit: "))

    def test_a_result_line_without_the_tool_call_fails(self) -> None:
        # The agent claims the update but never wrote anything.
        result = transcript.check_prompt_step(
            "prompts.update_dec", self.step, "specmgr", self.agent_result, [self._call(0, "get_dec", "{}")]
        )

        self.assertFalse(result.check_ok)
        self.assertTrue(result.checks[0].ok and result.checks[1].ok)
        self.assertEqual(result.checks[2].detail, "no call of update or edit with a result")

    def test_a_write_of_another_document_fails(self) -> None:
        other = "0123abcd-0000-4000-8000-000000000002"

        result = transcript.check_prompt_step(
            "prompts.update_dec",
            self.step,
            "specmgr",
            self.agent_result,
            [self._call(3, "update", self._written(other))],
        )

        self.assertFalse(result.check_ok)
        self.assertIn("position 3", result.checks[2].detail)
        self.assertIn("frontmatter.id", result.checks[2].detail)

    def test_a_non_raising_failure_result_does_not_count(self) -> None:
        failure = json.dumps({"error": "parse failed", "path": "/p", "id": self._ID, "frontmatter": {"id": self._ID}})

        result = transcript.check_prompt_step(
            "prompts.update_dec", self.step, "specmgr", self.agent_result, [self._call(0, "update", failure)]
        )

        self.assertFalse(result.check_ok)

    def test_a_call_on_another_server_does_not_count(self) -> None:
        calls = [self._call(0, "update", self._written(self._ID), server="specmgr-sse")]

        result = transcript.check_prompt_step("prompts.update_dec", self.step, "specmgr", self.agent_result, calls)

        self.assertFalse(result.check_ok)

    def test_without_a_result_line_the_requirement_fails(self) -> None:
        agent_result = dataclasses.replace(self.agent_result, result_text="I updated it.")

        result = transcript.check_prompt_step(
            "prompts.update_dec", self.step, "specmgr", agent_result, [self._call(0, "update", self._written(self._ID))]
        )

        self.assertFalse(result.check_ok)
        self.assertEqual(result.checks[2].detail, "the final text has no RESULT: line with an id")

    def test_the_last_result_line_names_the_id(self) -> None:
        self.assertEqual(transcript.result_id("RESULT: a created\ntext\nRESULT: b updated\n"), "b")
        self.assertIsNone(transcript.result_id("no line here; RESULT: inline does not count"))

    def test_a_bare_result_line_has_no_id(self) -> None:
        # Task 300.110 (I3): the id never comes from the next line, as `report.py` shows the line itself
        self.assertIsNone(transcript.result_id("RESULT:\nnext-line\n"))
        self.assertIsNone(transcript.result_id("RESULT: \t\r\nnext-line\n"))
        self.assertIsNone(transcript.result_id("RESULT: a created\nRESULT:\n"))
        self.assertEqual(transcript.result_id("RESULT:\tb updated"), "b")

    def test_a_regex_operand_gets_the_reported_id_escaped(self) -> None:
        requirement = plans.TranscriptRequirement(
            tools=("delete",), expect=(_expression({"regex": "/{{result.id}}$"}),)
        )

        result = transcript.check_requirement(requirement, [self._call(0, "delete", "/data/a.b-c")], "specmgr", "a.b-c")
        near_miss = transcript.check_requirement(
            requirement, [self._call(0, "delete", "/data/aXb-c")], "specmgr", "a.b-c"
        )

        self.assertTrue(result.ok, result.detail)
        self.assertFalse(near_miss.ok)


class TestParallelCalls(unittest.TestCase):
    """Phase 250 (B): how the matcher treats two tool calls the agent made in parallel.

    Finding: Claude Code writes the `tool_use` blocks of one assistant message
    as separate `assistant` events in the order the agent emitted them, and
    the results follow; every result is paired by `tool_use_id`. So the
    matching is deterministic: it follows the emission order, whatever order
    the results come in. What the transcript does NOT record is the order in
    which the parallel calls ran, and two calls of the same item bind to their
    steps by emission order only; that is why the preamble keeps the
    one-call-at-a-time rule (see `plans._RULES`).
    """

    _GOL_ID = "3869c97d-5af5-4492-8bbd-b8a68b7f4624"

    def _steps(self) -> tuple[plans.Step, ...]:
        update = plans.Step(
            "gol.update-range",
            plans.STEP_TOOL,
            "update",
            "update",
            "a snippet",
            (_expression({"is_error": False}), _expression({"contains": "+ 11: 15"})),
        )
        read = plans.Step(
            "gol.get-raw-after-edit",
            plans.STEP_TOOL,
            "get_gol",
            "read line 7",
            "line 7",
            (_expression({"is_error": False}), _expression({"contains": "support team"})),
        )
        return (update, read)

    def _match(self, events: list[dict[str, object]], steps: tuple[plans.Step, ...] | None = None) -> list:
        calls = transcript.calls_from_events(events)
        return transcript.match_steps("gol", steps or self._steps(), calls, "specmgr")

    def test_the_real_parallel_calls_are_two_events_of_one_message_in_emission_order(self) -> None:
        events = read_events(_PARALLEL)

        result = transcript.calls_from_events(events)

        self.assertEqual(events[0]["message"]["id"], events[1]["message"]["id"])
        self.assertEqual([call.tool for call in result], ["update", "get_gol"])
        self.assertTrue(all(call.has_result and not call.is_error for call in result))

    def test_two_parallel_calls_of_different_items_match_their_steps_and_their_own_results(self) -> None:
        result = self._match(read_events(_PARALLEL))

        self.assertEqual([step.status for step in result], [STATUS_MATCHED, STATUS_MATCHED])
        self.assertEqual([step.call_index for step in result], [0, 1])
        self.assertTrue(all(step.check_ok for step in result))
        self.assertIn("+ 11: 15", result[0].actual.text)
        self.assertIn("support team", result[1].actual.text)

    def test_the_match_does_not_depend_on_the_order_of_the_results(self) -> None:
        events = read_events(_PARALLEL)
        swapped = [events[0], events[1], events[3], events[2]]
        one_message = [
            {
                "type": "assistant",
                "message": {
                    "role": "assistant",
                    "content": [*events[0]["message"]["content"], *events[1]["message"]["content"]],
                },
            },
            events[3],
            events[2],
        ]

        expected = [(step.step_id, step.call_index, step.actual.text) for step in self._match(events)]
        for name, variant in {"results swapped": swapped, "one event, results swapped": one_message}.items():
            with self.subTest(name):
                result = [(step.step_id, step.call_index, step.actual.text) for step in self._match(variant)]

                self.assertEqual(result, expected)

    def test_two_parallel_calls_of_the_same_item_bind_to_the_steps_by_emission_order(self) -> None:
        # why the one-call-at-a-time rule stays: emitted in the other order,
        # the first step gets the call that was meant for the second
        first = plans.Step(
            "gol.get-line-7",
            plans.STEP_TOOL,
            "get_gol",
            "line 7",
            "line 7",
            (_expression({"contains": "support team"}),),
        )
        second = plans.Step(
            "gol.get-line-11", plans.STEP_TOOL, "get_gol", "line 11", "line 11", (_expression({"contains": "15"}),)
        )
        read = read_events(_PARALLEL)[1]["message"]["content"][0]

        def use(tool_use_id: str, offset: int) -> dict[str, object]:
            block = {**read, "id": tool_use_id, "input": {**read["input"], "offset": offset}}
            return {"type": "assistant", "message": {"id": "msg_same", "role": "assistant", "content": [block]}}

        def answer(tool_use_id: str, text: str) -> dict[str, object]:
            block = {"type": "tool_result", "tool_use_id": tool_use_id, "content": json.dumps({"result": text})}
            return {"type": "user", "message": {"role": "user", "content": [block]}}

        in_step_order = [use("a", 7), use("b", 11), answer("a", "support team"), answer("b", "15")]
        reversed_emission = [use("b", 11), use("a", 7), answer("a", "support team"), answer("b", "15")]

        kept = self._match(in_step_order, (first, second))
        swapped = self._match(reversed_emission, (first, second))

        self.assertTrue(all(step.check_ok for step in kept))
        self.assertEqual([step.tool_use_id for step in swapped], ["b", "a"])
        self.assertEqual([step.check_ok for step in swapped], [False, False])


def _expression(table: dict[str, object]) -> expressions.Expression:
    return expressions.parse_expression(table, "test")


if __name__ == "__main__":
    unittest.main()
