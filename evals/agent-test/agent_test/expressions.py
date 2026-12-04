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

"""The expected-result expressions of a plan step (Task 220.110).

A step's `expect` is a list of expressions; the step's check passes when
every one holds for the step's actual value. An expression is one TOML
table with exactly one operator key and, for some operators, a `path`:

    {is_error = true}                      the call ended with an error
    {exit_code = 1}                        the Bash command's exit code
    {contains = "text"}                    the text contains the string
    {not_contains = "text"}                the text does not contain it
    {regex = "id '[^']+' is not"}          `re.search` finds the pattern
    {path = "status", equals = "draft"}    the JSON value equals the value
    {path = "id", exists = true}           the JSON path exists (or not)
    {path = "classification", is_null = true}
    {path = "results", length = 1}         also `min_length`, `max_length`
    {any_of = [{...}, {...}]}              at least one alternative holds

`contains`, `not_contains` and `regex` look at the whole text, or, with a
`path`, at the string value at that JSON path. Nothing here evaluates
code: an expression is data, and the operators are the fixed set above.

The actual value (`Actual`) is taken from the transcript, never from the
agent's report: the error flag and the text of a tool result, the text of
a resource read, the output and the exit code of a Bash command, or the
error flag and the final text of a prompt call.

The JSON value of a text is the parsed text; when that is an object
whose only key is `result` (the wrapper the MCP SDK puts around a tool's
return value), the value of `result` is the root, so a path is the same
for a wrapped and an unwrapped tool result. A path is dot-separated
object keys and array indexes (`results.0.id`); the empty path is the
root.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass

OP_IS_ERROR: str = "is_error"
OP_EXIT_CODE: str = "exit_code"
OP_CONTAINS: str = "contains"
OP_NOT_CONTAINS: str = "not_contains"
OP_REGEX: str = "regex"
OP_EQUALS: str = "equals"
OP_EXISTS: str = "exists"
OP_IS_NULL: str = "is_null"
OP_LENGTH: str = "length"
OP_MIN_LENGTH: str = "min_length"
OP_MAX_LENGTH: str = "max_length"
OP_ANY_OF: str = "any_of"

#: The key that gives the JSON path of an expression.
KEY_PATH: str = "path"

#: The operators over the text (the whole text, or a string at a path).
TEXT_OPERATORS: tuple[str, ...] = (OP_CONTAINS, OP_NOT_CONTAINS, OP_REGEX)

#: The operators that need a `path`.
PATH_OPERATORS: tuple[str, ...] = (OP_EQUALS, OP_EXISTS, OP_IS_NULL, OP_LENGTH, OP_MIN_LENGTH, OP_MAX_LENGTH)

#: The operators that take no `path`.
NO_PATH_OPERATORS: tuple[str, ...] = (OP_IS_ERROR, OP_EXIT_CODE, OP_ANY_OF)

#: Every operator.
OPERATORS: tuple[str, ...] = (OP_IS_ERROR, OP_EXIT_CODE, *TEXT_OPERATORS, *PATH_OPERATORS, OP_ANY_OF)

#: The key of the MCP SDK's wrapper around a tool's return value.
RESULT_WRAPPER_KEY: str = "result"

#: The separator of the segments of a JSON path.
PATH_SEPARATOR: str = "."

#: The longest actual text in a failure detail, in characters.
MAX_DETAIL_CHARS: int = 200


class ExpressionError(ValueError):
    """An expression table of a plan file is not valid."""


@dataclass(frozen=True)
class Actual:
    """The actual value of one step, taken from the transcript.

    Attributes:
        is_error: The error flag of the tool result or of the prompt
            call; None for a Bash command.
        text: The result text (for a Bash command: its output without
            the final `EXIT=<n>` line).
        exit_code: The exit code of a Bash command, else None.
    """

    is_error: bool | None
    text: str
    exit_code: int | None = None


@dataclass(frozen=True)
class Expression:
    """One parsed expression.

    Attributes:
        operator: One of `OPERATORS`.
        value: The operand (for `any_of`: unused, see `alternatives`).
        path: The JSON path, or None.
        alternatives: The alternatives of an `any_of` expression.
    """

    operator: str
    value: object = None
    path: str | None = None
    alternatives: tuple[Expression, ...] = ()


@dataclass(frozen=True)
class CheckResult:
    """The outcome of one expression for one actual value.

    Attributes:
        expected: The expression, as text.
        ok: True when the expression holds.
        detail: What was found (empty when there is nothing to add).
    """

    expected: str
    ok: bool
    detail: str = ""


def _is_plain(value: object) -> bool:
    """Return True for a value that JSON can hold (no TOML date or time)."""
    if isinstance(value, dict):
        result = all(isinstance(key, str) and _is_plain(item) for key, item in value.items())
        return result
    if isinstance(value, list):
        result = all(_is_plain(item) for item in value)
        return result
    result = isinstance(value, str | int | float | bool)
    return result


def _check_operand(operator: str, value: object, where: str) -> None:
    """Raise when the operand has the wrong type for the operator."""
    if operator in (OP_IS_ERROR, OP_EXISTS, OP_IS_NULL):
        if not isinstance(value, bool):
            raise ExpressionError(f"{where}: {operator} needs true or false")
    elif operator in (OP_EXIT_CODE, OP_LENGTH, OP_MIN_LENGTH, OP_MAX_LENGTH):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ExpressionError(f"{where}: {operator} needs an integer of 0 or more")
    elif operator in TEXT_OPERATORS:
        if not isinstance(value, str) or not value:
            raise ExpressionError(f"{where}: {operator} needs a non-empty string")
    elif operator == OP_EQUALS and not _is_plain(value):
        raise ExpressionError(f"{where}: {operator} needs a string, number, boolean, array or table")


def parse_expression(table: object, where: str) -> Expression:
    """Parse one expression table of a plan file.

    Args:
        table: The TOML table.
        where: The place in the plan file, for the error message.

    Returns:
        The expression.

    Raises:
        ExpressionError: The table is not a valid expression.
    """
    assert isinstance(where, str), type(where)
    if not isinstance(table, dict):
        raise ExpressionError(f"{where}: an expression must be a table")
    unknown = sorted(key for key in table if key != KEY_PATH and key not in OPERATORS)
    if unknown:
        raise ExpressionError(f"{where}: unknown key(s) {', '.join(unknown)} (operators: {', '.join(OPERATORS)})")
    operators = [key for key in table if key in OPERATORS]
    if len(operators) != 1:
        raise ExpressionError(f"{where}: an expression needs exactly one operator, found {len(operators)}")
    operator = operators[0]
    value = table[operator]
    path = table.get(KEY_PATH)
    if path is not None and not isinstance(path, str):
        raise ExpressionError(f"{where}: path must be a string")
    if operator in PATH_OPERATORS and path is None:
        raise ExpressionError(f"{where}: {operator} needs a path")
    if operator in NO_PATH_OPERATORS and path is not None:
        raise ExpressionError(f"{where}: {operator} takes no path")
    if operator == OP_ANY_OF:
        if not isinstance(value, list) or len(value) < 2:  # noqa: PLR2004 -- one alternative is not a choice
            raise ExpressionError(f"{where}: {operator} needs a list of two or more expressions")
        alternatives = tuple(parse_expression(item, f"{where}.{operator}[{index}]") for index, item in enumerate(value))
        result = Expression(operator=operator, alternatives=alternatives)
        return result
    _check_operand(operator, value, where)
    if operator == OP_REGEX:
        try:
            re.compile(value)
        except re.error as exc:
            raise ExpressionError(f"{where}: regex does not compile: {exc}") from exc
    result = Expression(operator=operator, value=value, path=path)
    return result


def describe(expression: Expression) -> str:
    """Return the expression as text (the `expected` column of a report)."""
    assert isinstance(expression, Expression), type(expression)
    if expression.operator == OP_ANY_OF:
        result = "any of: " + " | ".join(describe(item) for item in expression.alternatives)
        return result
    operand = json.dumps(expression.value, ensure_ascii=False, sort_keys=True)
    if expression.path is None:
        result = f"{expression.operator} {operand}"
        return result
    result = f"{expression.path or '<root>'}: {expression.operator} {operand}"
    return result


def map_strings(expression: Expression, convert: Callable[[str, str], str]) -> Expression:
    """Return the expression with every string operand converted.

    The placeholder substitution uses this: `convert(text, operator)`
    returns the new text of one string operand.

    Args:
        expression: The expression.
        convert: A function `(text, operator) -> text`.

    Returns:
        A new expression.
    """
    assert isinstance(expression, Expression), type(expression)
    assert callable(convert)

    def walk(value: object) -> object:
        if isinstance(value, str):
            converted: object = convert(value, expression.operator)
            return converted
        if isinstance(value, list):
            converted = [walk(item) for item in value]
            return converted
        if isinstance(value, dict):
            converted = {key: walk(item) for key, item in value.items()}
            return converted
        return value

    result = Expression(
        operator=expression.operator,
        value=walk(expression.value),
        path=expression.path,
        alternatives=tuple(map_strings(item, convert) for item in expression.alternatives),
    )
    return result


def json_root(text: str) -> tuple[bool, object]:
    """Return the JSON value of a result text.

    Args:
        text: The result text.

    Returns:
        `(True, value)` when the text is JSON, with the SDK's `result`
        wrapper removed; `(False, None)` when it is not JSON.
    """
    assert isinstance(text, str), type(text)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return False, None
    if isinstance(value, dict) and list(value) == [RESULT_WRAPPER_KEY]:
        value = value[RESULT_WRAPPER_KEY]
    return True, value


def resolve_path(root: object, path: str) -> tuple[bool, object]:
    """Follow a JSON path.

    Args:
        root: The JSON value.
        path: Dot-separated keys and array indexes; empty for the root.

    Returns:
        `(True, value)` when the path exists, else `(False, None)`.
    """
    assert isinstance(path, str), type(path)
    current = root
    for segment in path.split(PATH_SEPARATOR) if path else []:
        if isinstance(current, dict) and segment in current:
            current = current[segment]
        elif isinstance(current, list) and segment.isdigit() and int(segment) < len(current):
            current = current[int(segment)]
        else:
            return False, None
    return True, current


def _short(value: object) -> str:
    """Return a value as short text for a failure detail."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)
    text = " ".join(text.split())
    result = text if len(text) <= MAX_DETAIL_CHARS else text[:MAX_DETAIL_CHARS] + "..."
    return result


def _same(expected: object, found: object) -> bool:
    """Compare two JSON values; a boolean never equals a number."""
    if isinstance(expected, bool) != isinstance(found, bool):
        return False
    if isinstance(expected, list) and isinstance(found, list):
        result = len(expected) == len(found) and all(_same(left, right) for left, right in zip(expected, found))
        return result
    if isinstance(expected, dict) and isinstance(found, dict):
        result = expected.keys() == found.keys() and all(_same(expected[key], found[key]) for key in expected)
        return result
    result = expected == found
    return result


def _text_check(expression: Expression, text: str) -> tuple[bool, str]:
    """Apply a text operator to a text."""
    value = expression.value
    assert isinstance(value, str), type(value)
    if expression.operator == OP_CONTAINS:
        ok = value in text
    elif expression.operator == OP_NOT_CONTAINS:
        ok = value not in text
    else:
        ok = re.search(value, text) is not None
    result = (ok, "" if ok else f"text: {_short(text)}")
    return result


def _path_check(expression: Expression, actual: Actual) -> tuple[bool, str]:
    """Apply an expression that has a path."""
    operator = expression.operator
    assert expression.path is not None
    is_json, root = json_root(actual.text)
    found, value = resolve_path(root, expression.path) if is_json else (False, None)
    if operator == OP_EXISTS:
        ok = found is expression.value
        result = (ok, "" if ok else ("the path exists" if found else "the path does not exist"))
        return result
    if not is_json:
        result = (False, f"the result text is not JSON: {_short(actual.text)}")
        return result
    if not found:
        result = (False, "the path does not exist")
        return result
    if operator in TEXT_OPERATORS:
        if not isinstance(value, str):
            result = (False, f"the value is not a string: {_short(value)}")
            return result
        result = _text_check(expression, value)
        return result
    if operator == OP_EQUALS:
        ok = _same(expression.value, value)
    elif operator == OP_IS_NULL:
        ok = (value is None) is expression.value
    else:
        if not isinstance(value, list | dict | str):
            result = (False, f"the value has no length: {_short(value)}")
            return result
        limit = expression.value
        assert isinstance(limit, int), type(limit)
        size = len(value)
        ok = {OP_LENGTH: size == limit, OP_MIN_LENGTH: limit <= size, OP_MAX_LENGTH: size <= limit}[operator]
        result = (ok, "" if ok else f"length {size}")
        return result
    result = (ok, "" if ok else f"value: {_short(value)}")
    return result


def evaluate(expression: Expression, actual: Actual) -> CheckResult:
    """Evaluate one expression for one actual value.

    Args:
        expression: The expression.
        actual: The actual value.

    Returns:
        The outcome, with what was found when the expression fails.
    """
    assert isinstance(expression, Expression), type(expression)
    assert isinstance(actual, Actual), type(actual)
    operator = expression.operator
    if operator == OP_ANY_OF:
        outcomes = [evaluate(item, actual) for item in expression.alternatives]
        ok = any(item.ok for item in outcomes)
        detail = "" if ok else "; ".join(f"{item.expected}: {item.detail}" for item in outcomes)
    elif operator == OP_IS_ERROR:
        ok = actual.is_error is expression.value
        detail = "" if ok else f"is_error is {json.dumps(actual.is_error)}"
    elif operator == OP_EXIT_CODE:
        ok = actual.exit_code is not None and actual.exit_code == expression.value
        detail = "" if ok else f"exit code is {json.dumps(actual.exit_code)}"
    elif expression.path is not None:
        ok, detail = _path_check(expression, actual)
    else:
        ok, detail = _text_check(expression, actual.text)
    result = CheckResult(expected=describe(expression), ok=ok, detail=detail)
    return result
