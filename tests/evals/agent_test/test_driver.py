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

"""`agent_test.driver` tests: the result-event parser, the stub driver, the Claude Code driver.

The Claude Code driver runs against the `FakeHost`, which plays a canned
`stream-json` stream; no test starts Docker or Claude.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agent_test.driver import (
    AgentCall,
    ClaudeCodeDriver,
    StubDriver,
    parse_result_event,
    progress_line,
    to_container_path,
)
from agent_test.host import CommandResult

from .conftest import FIXTURES_DIR, FakeHost

_PASS = FIXTURES_DIR / "stub-pass.ndjson"
_ERROR = FIXTURES_DIR / "stub-error.ndjson"
_NO_RESULT = FIXTURES_DIR / "stub-no-result.ndjson"
# A real (trimmed) transcript of an MCP prompt whose `prompts/get` failed on the
# server: the result event says `is_error: false` with 0 turns.
_PROMPT_FAILED = FIXTURES_DIR / "real-prompt-failed.ndjson"


class TestParseResultEvent(unittest.TestCase):
    def test_passing_transcript_gives_the_result_fields(self) -> None:
        result = parse_result_event(_PASS)

        self.assertFalse(result.is_error)
        self.assertEqual(result.subtype, "success")
        self.assertEqual(result.num_turns, 2)
        self.assertEqual(result.duration_ms, 1234)
        self.assertEqual(result.usage, {"input_tokens": 10, "output_tokens": 5})
        self.assertIn('"step": "seed.1"', result.result_text)
        self.assertEqual(result.raw["type"], "result")

    def test_is_error_wins_over_subtype_success(self) -> None:
        result = parse_result_event(_ERROR)

        self.assertTrue(result.is_error)
        self.assertEqual(result.subtype, "success")

    def test_transcript_without_result_event_raises(self) -> None:
        with self.assertRaises(RuntimeError):
            parse_result_event(_NO_RESULT)

    def test_result_event_without_is_error_counts_as_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "t.ndjson"
            transcript.write_text('{"type": "result", "subtype": "success"}\n', encoding="utf-8")

            result = parse_result_event(transcript)

        self.assertTrue(result.is_error)

    def test_failed_slash_command_is_an_error_although_the_result_says_no_error(self) -> None:
        result = parse_result_event(_PROMPT_FAILED)

        self.assertTrue(result.is_error)
        self.assertEqual(result.num_turns, 0)
        self.assertEqual(result.result_text, "ProtocolError: Internal server error")
        self.assertIs(result.raw["is_error"], False)

    def test_successful_slash_command_outcome_is_no_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "t.ndjson"
            transcript.write_text(
                '{"type": "assistant", "local_command_outcome": {"kind": "success"}}\n'
                '{"type": "result", "is_error": false, "num_turns": 3}\n',
                encoding="utf-8",
            )

            result = parse_result_event(transcript)

        self.assertFalse(result.is_error)

    def test_last_result_event_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "t.ndjson"
            transcript.write_text(
                '{"type": "result", "is_error": true}\n\n{"type": "result", "is_error": false, "num_turns": 7}\n',
                encoding="utf-8",
            )

            result = parse_result_event(transcript)

        self.assertFalse(result.is_error)
        self.assertEqual(result.num_turns, 7)


class TestStubDriver(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-driver-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _call(self, name: str) -> AgentCall:
        return AgentCall(
            prompt="plan text",
            cwd=self.tmp / "agent-cwd",
            mcp_config=self.tmp / "mcp.json",
            transcript_path=self.tmp / "transcripts" / name,
        )

    def test_run_writes_the_canned_transcript_and_returns_its_result(self) -> None:
        sut = StubDriver(_PASS)
        call = self._call("seed.ndjson")

        result = sut.run(call)

        self.assertFalse(result.is_error)
        self.assertEqual(call.transcript_path.read_text(encoding="utf-8"), _PASS.read_text(encoding="utf-8"))
        self.assertEqual(sut.calls, [call])

    def test_run_selects_the_canned_transcript_by_transcript_name(self) -> None:
        sut = StubDriver(_PASS, {"dec.ndjson": _ERROR})

        seed = sut.run(self._call("seed.ndjson"))
        dec = sut.run(self._call("dec.ndjson"))

        self.assertFalse(seed.is_error)
        self.assertTrue(dec.is_error)

    def test_run_raises_for_a_transcript_without_result_event(self) -> None:
        sut = StubDriver(_NO_RESULT)

        with self.assertRaises(RuntimeError):
            sut.run(self._call("seed.ndjson"))


_CONTAINER = "specmgr-agent-test-20260101T000000Z-claude"

_INIT_EVENT = {
    "type": "system",
    "subtype": "init",
    "claude_code_version": "2.1.326",
    "mcp_servers": [{"name": "specmgr", "status": "connected"}],
    "tools": ["Bash", "mcp__specmgr__get_dec"],
}
_TOOL_EVENT = {
    "type": "assistant",
    "message": {
        "content": [
            {"type": "text", "text": "I will read\nthe decision."},
            {"type": "tool_use", "name": "mcp__specmgr__get_dec", "input": {"id": "secret-looking-input"}},
        ]
    },
}
_TOOL_RESULT_EVENT = {
    "type": "user",
    "message": {"content": [{"type": "tool_result", "content": "a long tool output", "is_error": False}]},
}
_RESULT_EVENT = {
    "type": "result",
    "subtype": "success",
    "is_error": False,
    "num_turns": 3,
    "duration_ms": 2500,
    "usage": {"input_tokens": 11, "output_tokens": 7},
    "result": '{"step": "seed.1", "result": "pass", "actual": "ok"}',
}


def _stream(*events: dict[str, object]) -> list[str]:
    return [json.dumps(event) for event in events]


class TestParseInitEvent(unittest.TestCase):
    def test_version_and_mcp_status_come_from_the_init_event(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "t.ndjson"
            transcript.write_text("\n".join(_stream(_INIT_EVENT, _RESULT_EVENT)) + "\n", encoding="utf-8")

            result = parse_result_event(transcript)

        self.assertEqual(result.agent_version, "2.1.326")
        self.assertEqual(result.mcp_servers, {"specmgr": "connected"})

    def test_transcript_without_init_event_has_empty_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "t.ndjson"
            transcript.write_text("\n".join(_stream(_RESULT_EVENT)) + "\n", encoding="utf-8")

            result = parse_result_event(transcript)

        self.assertEqual(result.agent_version, "")
        self.assertEqual(result.mcp_servers, {})
        self.assertEqual(result.wall_time_s, 0.0)


class TestToContainerPath(unittest.TestCase):
    def test_path_inside_the_run_directory_maps_to_the_mount(self) -> None:
        run_dir = Path("/work/run")

        self.assertEqual(to_container_path(run_dir / "agent-cwd", run_dir), "/run-dir/agent-cwd")
        self.assertEqual(to_container_path(run_dir / "a" / "b.json", run_dir), "/run-dir/a/b.json")
        self.assertEqual(to_container_path(run_dir, run_dir), "/run-dir")

    def test_path_outside_the_run_directory_is_refused(self) -> None:
        for path in (Path("/work/run.results/x"), Path("/work/run/../other"), Path("/etc/passwd")):
            with self.subTest(path), self.assertRaises(RuntimeError):
                to_container_path(path, Path("/work/run"))


class TestProgressLine(unittest.TestCase):
    def test_init_shows_the_version_and_the_mcp_status(self) -> None:
        self.assertEqual(progress_line(_INIT_EVENT), "init: version 2.1.326, mcp specmgr=connected")

    def test_assistant_shows_text_on_one_line_and_tool_names_without_input(self) -> None:
        result = progress_line(_TOOL_EVENT)

        self.assertEqual(result, "text I will read the decision.; tool mcp__specmgr__get_dec")

    def test_long_text_is_cut(self) -> None:
        event = {"type": "assistant", "message": {"content": [{"type": "text", "text": "x" * 1000}]}}

        result = progress_line(event)

        self.assertEqual(result, "text " + "x" * 160)

    def test_tool_results_give_no_line(self) -> None:
        self.assertIsNone(progress_line(_TOOL_RESULT_EVENT))
        self.assertIsNone(progress_line({"type": "assistant", "message": {"content": []}}))

    def test_result_shows_is_error(self) -> None:
        result = progress_line(_RESULT_EVENT)

        self.assertEqual(result, "result: is_error=False, subtype=success, turns=3, duration_ms=2500")


class TestClaudeCodeDriver(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="agent-test-claude-driver-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.run_dir = self.tmp / "work" / "run"
        self.results_dir = self.tmp / "work" / "run.results"
        (self.run_dir / "agent-cwd").mkdir(parents=True)
        self.host = FakeHost()
        self.lines: list[str] = []
        self.sut = ClaudeCodeDriver(self.host, _CONTAINER, self.run_dir, progress=self.lines.append)

    def _call(self, prompt: str = "the seed plan", name: str = "seed") -> AgentCall:
        return AgentCall(
            prompt=prompt,
            cwd=self.run_dir / "agent-cwd",
            mcp_config=self.run_dir / "mcp-specmgr.json",
            transcript_path=self.results_dir / "transcripts" / f"{name}.ndjson",
        )

    def test_command_is_a_docker_exec_of_claude_p_in_the_container(self) -> None:
        result = self.sut.command(self._call())

        self.assertEqual(
            result,
            [
                "exec",
                "--workdir",
                "/run-dir/agent-cwd",
                _CONTAINER,
                "claude",
                "-p",
                "--output-format",
                "stream-json",
                "--verbose",
                "--dangerously-skip-permissions",
                "--strict-mcp-config",
                "--mcp-config",
                "/run-dir/mcp-specmgr.json",
                "--",
                "the seed plan",
            ],
        )

    def test_prompt_follows_the_separator_so_it_is_never_read_as_a_config_or_an_option(self) -> None:
        for prompt in ("/mcp__specmgr__create_dec a title", "--help", "-p"):
            with self.subTest(prompt):
                result = self.sut.command(self._call(prompt))

                self.assertEqual(result[-2:], ["--", prompt])

    def test_command_has_no_environment_option(self) -> None:
        result = self.sut.command(self._call())

        self.assertEqual([arg for arg in result if arg.startswith(("-e", "--env"))], [])

    def test_mcp_config_outside_the_run_directory_is_refused(self) -> None:
        call = AgentCall("p", self.run_dir / "agent-cwd", self.tmp / "mcp.json", self.results_dir / "t.ndjson")

        with self.assertRaises(RuntimeError):
            self.sut.command(call)

    def test_run_streams_through_the_host_and_tees_every_line_to_the_transcript(self) -> None:
        self.host.stream_lines = [
            *_stream(_INIT_EVENT, _TOOL_EVENT, _TOOL_RESULT_EVENT),
            "not json",
            *_stream(_RESULT_EVENT),
        ]
        call = self._call()

        self.sut.run(call)

        self.assertEqual(self.host.calls, [["docker", *self.sut.command(call)]])
        self.assertEqual(call.transcript_path.read_text(encoding="utf-8").splitlines(), self.host.stream_lines)
        self.assertNotIn(self.run_dir, call.transcript_path.parents)

    def test_run_writes_one_progress_line_per_shown_event(self) -> None:
        self.host.stream_lines = [
            *_stream(_INIT_EVENT, _TOOL_EVENT, _TOOL_RESULT_EVENT),
            "not json",
            *_stream(_RESULT_EVENT),
        ]

        self.sut.run(self._call(name="dec"))

        self.assertEqual(
            self.lines,
            [
                "[dec] init: version 2.1.326, mcp specmgr=connected",
                "[dec] text I will read the decision.; tool mcp__specmgr__get_dec",
                "[dec] result: is_error=False, subtype=success, turns=3, duration_ms=2500",
            ],
        )
        self.assertNotIn("secret-looking-input", "".join(self.lines))
        self.assertNotIn("a long tool output", "".join(self.lines))

    def test_run_returns_the_parsed_result_with_version_usage_and_wall_time(self) -> None:
        self.host.stream_lines = _stream(_INIT_EVENT, _RESULT_EVENT)

        result = self.sut.run(self._call())

        self.assertFalse(result.is_error)
        self.assertEqual(result.num_turns, 3)
        self.assertEqual(result.duration_ms, 2500)
        self.assertEqual(result.usage, {"input_tokens": 11, "output_tokens": 7})
        self.assertEqual(result.agent_version, "2.1.326")
        self.assertEqual(result.mcp_servers, {"specmgr": "connected"})
        self.assertGreater(result.wall_time_s, 0.0)
        self.assertIn('"step": "seed.1"', result.result_text)

    def test_run_reads_is_error_not_subtype_and_not_the_exit_code(self) -> None:
        failed = dict(_RESULT_EVENT, is_error=True)
        self.host.stream_lines = _stream(_INIT_EVENT, failed)

        result = self.sut.run(self._call())

        self.assertTrue(result.is_error)
        self.assertEqual(result.subtype, "success")

    def test_run_without_result_event_raises_with_the_exit_code_and_the_error_output(self) -> None:
        self.host.stream_lines = _stream(_INIT_EVENT)
        self.host.stream_result = CommandResult(1, stderr="Error: Invalid MCP configuration\n")
        call = self._call()

        with self.assertRaisesRegex(
            RuntimeError, r"no result event .*claude exit code 1; Error: Invalid MCP configuration"
        ):
            self.sut.run(call)

        self.assertTrue(call.transcript_path.is_file())

    def test_container_name_that_would_parse_as_an_option_is_refused(self) -> None:
        with self.assertRaises(AssertionError):
            ClaudeCodeDriver(self.host, "--privileged", self.run_dir)


if __name__ == "__main__":
    unittest.main()
