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

"""`agent_test.expressions` tests: every operator, its failures and the parse errors."""

from __future__ import annotations

import json
import unittest

from agent_test import expressions
from agent_test.expressions import Actual, ExpressionError, evaluate, parse_expression

_LISTING = json.dumps(
    {"total": 1, "results": [{"id": "abc", "title": "T", "tags": []}], "error_count": 0, "classification": None}
)
_WRAPPED = json.dumps({"result": {"id": "abc", "status": "draft", "valid": False, "count": 1}})


def _holds(table: dict[str, object], actual: Actual) -> bool:
    return evaluate(parse_expression(table, "t"), actual).ok


class TestParseExpression(unittest.TestCase):
    def test_every_operator_parses(self) -> None:
        tables: list[dict[str, object]] = [
            {"is_error": True},
            {"exit_code": 0},
            {"contains": "a"},
            {"not_contains": "a"},
            {"regex": "a+"},
            {"path": "a", "contains": "x"},
            {"path": "a.b", "equals": [1, {"k": "v"}]},
            {"path": "a", "exists": False},
            {"path": "a", "is_null": True},
            {"path": "", "length": 0},
            {"path": "a", "min_length": 1},
            {"path": "a", "max_length": 2},
            {"any_of": [{"is_error": True}, {"contains": "x"}]},
        ]
        for table in tables:
            with self.subTest(table=table):
                result = parse_expression(table, "t")

                self.assertIn(result.operator, expressions.OPERATORS)

    def test_invalid_tables_are_rejected_with_the_place(self) -> None:
        cases: list[tuple[object, str]] = [
            ("contains x", "must be a table"),
            ({}, "exactly one operator, found 0"),
            ({"contains": "a", "regex": "b"}, "exactly one operator, found 2"),
            ({"containz": "a"}, "unknown key(s) containz"),
            ({"is_error": "yes"}, "is_error needs true or false"),
            ({"exit_code": True}, "exit_code needs an integer"),
            ({"exit_code": -1}, "exit_code needs an integer"),
            ({"contains": ""}, "contains needs a non-empty string"),
            ({"regex": "("}, "regex does not compile"),
            ({"equals": 1}, "equals needs a path"),
            ({"path": "a", "is_error": True}, "is_error takes no path"),
            ({"path": 3, "equals": 1}, "path must be a string"),
            ({"path": "a", "length": "1"}, "length needs an integer"),
            ({"path": "a", "exists": 1}, "exists needs true or false"),
            ({"any_of": [{"contains": "a"}]}, "two or more expressions"),
            ({"any_of": [{"contains": "a"}, {"nope": 1}]}, "t.any_of[1]: unknown key(s) nope"),
        ]
        for table, message in cases:
            with self.subTest(table=table):
                with self.assertRaises(ExpressionError) as caught:
                    parse_expression(table, "t")

                self.assertIn(message, str(caught.exception))
                self.assertTrue(str(caught.exception).startswith("t"))

    def test_a_toml_date_is_not_an_operand(self) -> None:
        import datetime  # noqa: PLC0415

        with self.assertRaises(ExpressionError):
            parse_expression({"path": "a", "equals": datetime.date(2026, 1, 1)}, "t")


class TestEvaluate(unittest.TestCase):
    def test_is_error(self) -> None:
        self.assertTrue(_holds({"is_error": True}, Actual(True, "boom")))
        self.assertTrue(_holds({"is_error": False}, Actual(False, "ok")))
        self.assertFalse(_holds({"is_error": True}, Actual(False, "ok")))
        self.assertFalse(_holds({"is_error": False}, Actual(None, "bash output", 0)))

    def test_exit_code(self) -> None:
        self.assertTrue(_holds({"exit_code": 1}, Actual(None, "x", 1)))
        self.assertFalse(_holds({"exit_code": 0}, Actual(None, "x", 1)))
        self.assertFalse(_holds({"exit_code": 0}, Actual(None, "x", None)))

    def test_text_operators_over_the_whole_text(self) -> None:
        actual = Actual(True, "id 'not-a-uuid' is not a canonical lowercase-hex UUID")

        self.assertTrue(_holds({"contains": "not a canonical"}, actual))
        self.assertFalse(_holds({"contains": "no decision found"}, actual))
        self.assertTrue(_holds({"not_contains": "no decision found"}, actual))
        self.assertFalse(_holds({"not_contains": "canonical"}, actual))
        self.assertTrue(_holds({"regex": r"id '[^']+' is not"}, actual))
        self.assertFalse(_holds({"regex": r"^canonical"}, actual))

    def test_text_operators_over_a_path(self) -> None:
        actual = Actual(False, _LISTING)

        self.assertTrue(_holds({"path": "results.0.title", "contains": "T"}, actual))
        self.assertTrue(_holds({"path": "results.0.id", "regex": "^a.c$"}, actual))
        self.assertFalse(_holds({"path": "total", "contains": "1"}, actual))
        self.assertFalse(_holds({"path": "results.0.nope", "contains": "T"}, actual))

    def test_equals_exists_is_null(self) -> None:
        actual = Actual(False, _LISTING)

        self.assertTrue(_holds({"path": "total", "equals": 1}, actual))
        self.assertTrue(_holds({"path": "results.0", "equals": {"id": "abc", "title": "T", "tags": []}}, actual))
        self.assertFalse(_holds({"path": "total", "equals": 2}, actual))
        self.assertFalse(_holds({"path": "total", "equals": True}, actual))
        self.assertFalse(_holds({"path": "total", "equals": "1"}, actual))
        self.assertTrue(_holds({"path": "results.0.id", "exists": True}, actual))
        self.assertTrue(_holds({"path": "results.1", "exists": False}, actual))
        self.assertFalse(_holds({"path": "results.1", "exists": True}, actual))
        self.assertFalse(_holds({"path": "total", "exists": False}, actual))
        self.assertTrue(_holds({"path": "classification", "is_null": True}, actual))
        self.assertTrue(_holds({"path": "total", "is_null": False}, actual))
        self.assertFalse(_holds({"path": "total", "is_null": True}, actual))
        self.assertFalse(_holds({"path": "missing", "is_null": True}, actual))

    def test_length_operators(self) -> None:
        actual = Actual(False, _LISTING)

        self.assertTrue(_holds({"path": "results", "length": 1}, actual))
        self.assertFalse(_holds({"path": "results", "length": 2}, actual))
        self.assertTrue(_holds({"path": "results", "min_length": 1}, actual))
        self.assertFalse(_holds({"path": "results", "min_length": 2}, actual))
        self.assertTrue(_holds({"path": "results.0.tags", "max_length": 0}, actual))
        self.assertFalse(_holds({"path": "results", "max_length": 0}, actual))
        self.assertTrue(_holds({"path": "", "length": 4}, actual))
        self.assertTrue(_holds({"path": "results.0.id", "length": 3}, actual))
        self.assertFalse(_holds({"path": "total", "length": 1}, actual))

    def test_the_result_wrapper_of_the_sdk_is_removed(self) -> None:
        actual = Actual(False, _WRAPPED)

        self.assertTrue(_holds({"path": "status", "equals": "draft"}, actual))
        self.assertTrue(_holds({"path": "valid", "equals": False}, actual))
        self.assertFalse(_holds({"path": "result.status", "exists": True}, actual))

    def test_a_wrapped_string_is_the_root(self) -> None:
        actual = Actual(False, json.dumps({"result": "1: # Title\n"}))

        self.assertTrue(_holds({"path": "", "contains": "# Title"}, actual))
        self.assertTrue(_holds({"path": "", "equals": "1: # Title\n"}, actual))

    def test_a_path_over_text_that_is_not_json_fails_with_a_detail(self) -> None:
        result = evaluate(parse_expression({"path": "id", "equals": "x"}, "t"), Actual(True, "no decision found"))

        self.assertFalse(result.ok)
        self.assertIn("not JSON", result.detail)
        self.assertTrue(_holds({"path": "id", "exists": False}, Actual(True, "no decision found")))

    def test_any_of(self) -> None:
        table: dict[str, object] = {
            "any_of": [{"path": "status", "equals": "proposed"}, {"path": "valid", "equals": False}]
        }

        self.assertTrue(_holds(table, Actual(False, _WRAPPED)))
        result = evaluate(parse_expression(table, "t"), Actual(False, json.dumps({"status": "draft"})))
        self.assertFalse(result.ok)
        self.assertIn("status: equals", result.detail)

    def test_a_failure_names_the_expected_and_the_found_value(self) -> None:
        result = evaluate(parse_expression({"path": "total", "equals": 2}, "t"), Actual(False, _LISTING))

        self.assertEqual(result.expected, "total: equals 2")
        self.assertEqual(result.detail, "value: 1")

    def test_a_passing_expression_has_no_detail(self) -> None:
        result = evaluate(parse_expression({"contains": "total"}, "t"), Actual(False, _LISTING))

        self.assertTrue(result.ok)
        self.assertEqual(result.detail, "")

    def test_a_long_actual_text_is_shortened_in_the_detail(self) -> None:
        result = evaluate(parse_expression({"contains": "zzz"}, "t"), Actual(False, "a" * 5000))

        self.assertLess(len(result.detail), 300)


class TestDescribeAndMap(unittest.TestCase):
    def test_describe(self) -> None:
        self.assertEqual(expressions.describe(parse_expression({"is_error": True}, "t")), "is_error true")
        self.assertEqual(expressions.describe(parse_expression({"path": "", "length": 1}, "t")), "<root>: length 1")
        self.assertEqual(
            expressions.describe(parse_expression({"any_of": [{"exit_code": 0}, {"contains": "x"}]}, "t")),
            'any of: exit_code 0 | contains "x"',
        )

    def test_map_strings_converts_every_string_operand_with_its_operator(self) -> None:
        sut = parse_expression(
            {"any_of": [{"path": "a", "equals": {"k": ["x", 1]}}, {"regex": "y"}, {"exit_code": 0}]}, "t"
        )

        result = expressions.map_strings(sut, lambda text, operator: f"{operator}:{text}")

        self.assertEqual(result.alternatives[0].value, {"k": ["equals:x", 1]})
        self.assertEqual(result.alternatives[1].value, "regex:y")
        self.assertEqual(result.alternatives[2].value, 0)
        self.assertEqual(sut.alternatives[1].value, "y")


if __name__ == "__main__":
    unittest.main()
