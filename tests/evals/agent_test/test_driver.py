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

"""`agent_test.driver` tests: the result-event parser and the stub driver."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent_test.driver import AgentCall, StubDriver, UnavailableDriver, parse_result_event

from .conftest import FIXTURES_DIR

_PASS = FIXTURES_DIR / "stub-pass.ndjson"
_ERROR = FIXTURES_DIR / "stub-error.ndjson"
_NO_RESULT = FIXTURES_DIR / "stub-no-result.ndjson"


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


class TestUnavailableDriver(unittest.TestCase):
    def test_run_always_fails(self) -> None:
        sut = UnavailableDriver()
        call = AgentCall(prompt="p", cwd=Path("/c"), mcp_config=Path("/m"), transcript_path=Path("/t"))

        with self.assertRaises(RuntimeError):
            sut.run(call)


if __name__ == "__main__":
    unittest.main()
