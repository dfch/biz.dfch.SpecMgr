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
"""The variable rules of REQ-008 over the `_envregistry` of the checkout.

Every environment variable the specmgr under test reads is registered in
its `_envregistry`. The harness has one explicit rule per variable: the
variable is either SET to a fixed value in the Claude Code container or
it is UNSET there. The rules are applied when the container is created
(`set_variables` feeds `docker run -e`); after `uv sync`, the registry of
the checkout is read inside the container (`REGISTRY_DUMP_SCRIPT`) and
`evaluate` compares it with the rules:

- a registered variable without a rule fails the run, before any agent
  call (the harness does not know what that variable would do to the test);
- a variable whose state in the container differs from its rule fails
  the run as well.

A rule for a variable the checkout does not register (an older commit) is
reported with the state `not registered` and fails nothing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from .config import (
    CONTAINER_FASTEMBED_CACHE,
    CONTAINER_RUN_DIR,
    PLANTUML_ALIAS,
    PLANTUML_PORT,
)

#: The two rule kinds.
RULE_SET: str = "set"
RULE_UNSET: str = "unset"

#: The recorded state of a variable in the container.
STATE_SET: str = "set"
STATE_UNSET: str = "unset"
STATE_NOT_REGISTERED: str = "not registered"

#: The base directories of the run's own, empty data directory (absolute
#: container paths).
CONTAINER_DOCS_DIR: str = f"{CONTAINER_RUN_DIR}/data/docs"
CONTAINER_FEAT_DIR: str = f"{CONTAINER_RUN_DIR}/data/feat"

#: The URL of the PlantUML sidecar as the server under test sees it.
PLANTUML_URL: str = f"http://{PLANTUML_ALIAS}:{PLANTUML_PORT}"

#: The script that prints the registry of the checkout as one JSON line. It
#: imports the server module and the CLI first, so every owning module has
#: registered its variables, and it reports for each variable whether the
#: process environment of the container has it.
REGISTRY_DUMP_SCRIPT: str = (
    "import json, os\n"
    "import biz.dfch.specmgr.server\n"
    "import biz.dfch.specmgr.cli\n"
    "from biz.dfch.specmgr import _envregistry\n"
    "print(json.dumps([{'name': v.name, 'default': v.default, 'owner': v.owner,"
    " 'is_set': v.name in os.environ, 'value': os.environ.get(v.name)}"
    " for v in _envregistry.all_vars()]))\n"
)


@dataclass(frozen=True)
class VariableRule:
    """The rule of one registry variable.

    Attributes:
        name: The variable name.
        kind: `RULE_SET` or `RULE_UNSET`.
        value: The value of a `RULE_SET` rule, else None.
        reason: Why the rule is what it is (for the run record).
    """

    name: str
    kind: str
    value: str | None
    reason: str


def _set(name: str, value: str, reason: str) -> VariableRule:
    result = VariableRule(name, RULE_SET, value, reason)
    return result


def _unset(name: str, reason: str) -> VariableRule:
    result = VariableRule(name, RULE_UNSET, None, reason)
    return result


#: The explicit rule of every known registry variable (REQ-008). None of
#: these values is a secret.
VARIABLE_RULES: tuple[VariableRule, ...] = (
    _set("SPECMGR_DOCS_DIR", CONTAINER_DOCS_DIR, "the run's own, empty document directory"),
    _set("SPECMGR_FEAT_DIR", CONTAINER_FEAT_DIR, "the run's own, empty feature directory"),
    _unset("SPECMGR_SIMILARITY_DISABLED", "the similarity feature must run for real"),
    _unset("SPECMGR_PLANTUML_JAR", "the PlantUML source is the URL of the sidecar"),
    _unset("SPECMGR_PLANTUML_BIN", "the PlantUML source is the URL of the sidecar"),
    _set("SPECMGR_PLANTUML_URL", PLANTUML_URL, "the PlantUML sidecar on the internal network"),
    _unset("SPECMGR_DIAGRAM_MAX_TITLE", "the default label limit is under test"),
    _unset("SPECMGR_FEAT_WARMUP_DISABLED", "the startup warmup must run as released"),
    _set("FASTEMBED_CACHE_PATH", CONTAINER_FASTEMBED_CACHE, "the model cache of the image, read-only, no download"),
    _unset("SPECMGR_MCP_TRANSPORT", "each server start names its transport as an option"),
    _unset("SPECMGR_MCP_HOST", "each server start names its host as an option"),
    _unset("SPECMGR_MCP_PORT", "each server start names its port as an option"),
    _set("SPECMGR_TESTS_NO_DOTENV", "1", "the server under test must never load a .env file"),
)


@dataclass(frozen=True)
class VariableState:
    """One variable's rule next to what the container really has.

    Attributes:
        name: The variable name.
        rule: The rule kind, or None for a registered variable without a rule.
        expected: The value the rule sets, or None.
        state: `STATE_SET`, `STATE_UNSET` or `STATE_NOT_REGISTERED`.
        value: The value found in the container, or None.
        problem: Why the variable fails the run, or None.
    """

    name: str
    rule: str | None
    expected: str | None
    state: str
    value: str | None
    problem: str | None = None

    def to_json(self) -> dict[str, object]:
        """Return the JSON payload of the run record."""
        result: dict[str, object] = {
            "name": self.name,
            "rule": self.rule,
            "expected": self.expected,
            "state": self.state,
            "value": self.value,
            "problem": self.problem,
        }
        return result


def set_variables(rules: tuple[VariableRule, ...] = VARIABLE_RULES) -> dict[str, str]:
    """Return the variables the container is created with.

    Args:
        rules: The variable rules.

    Returns:
        Name and value of every `RULE_SET` rule, in rule order.
    """
    result: dict[str, str] = {}
    for rule in rules:
        if rule.kind == RULE_SET:
            assert rule.value is not None, rule.name
            result[rule.name] = rule.value
    return result


def parse_registry_dump(text: str) -> list[dict[str, object]]:
    """Parse the output of `REGISTRY_DUMP_SCRIPT`.

    The last non-empty line is the JSON document (an import may print
    something before it).

    Args:
        text: The standard output of the script.

    Returns:
        One entry per registered variable.

    Raises:
        RuntimeError: The output is not the expected JSON list.
    """
    assert isinstance(text, str), type(text)
    lines = [line for line in text.splitlines() if line.strip()]
    try:
        parsed = json.loads(lines[-1]) if lines else None
    except json.JSONDecodeError:
        parsed = None
    if not isinstance(parsed, list) or not all(isinstance(entry, dict) and "name" in entry for entry in parsed):
        raise RuntimeError("the _envregistry read did not return a JSON list of variables")
    result: list[dict[str, object]] = parsed
    return result


def evaluate(
    registry: list[dict[str, object]], rules: tuple[VariableRule, ...] = VARIABLE_RULES
) -> list[VariableState]:
    """Compare the registry of the checkout with the rules.

    Args:
        registry: The parsed registry dump.
        rules: The variable rules.

    Returns:
        One state per registered variable (registry order), then one per
        rule whose variable the checkout does not register.
    """
    assert isinstance(registry, list), type(registry)
    by_name = {rule.name: rule for rule in rules}
    result: list[VariableState] = []
    seen: set[str] = set()
    for entry in registry:
        name = str(entry["name"])
        seen.add(name)
        is_set = entry.get("is_set") is True
        found = entry.get("value")
        value = found if isinstance(found, str) and is_set else None
        state = STATE_SET if is_set else STATE_UNSET
        rule = by_name.get(name)
        problem: str | None = None
        if rule is None:
            problem = f"{name} is registered by the checkout but has no rule in the harness"
        elif rule.kind == RULE_SET and (not is_set or value != rule.value):
            problem = f"{name} must be set to {rule.value!r} but is {state}" + (f" to {value!r}" if is_set else "")
        elif rule.kind == RULE_UNSET and is_set:
            problem = f"{name} must be unset but is set"
        result.append(
            VariableState(
                name=name,
                rule=rule.kind if rule else None,
                expected=rule.value if rule else None,
                state=state,
                value=value,
                problem=problem,
            )
        )
    for rule in rules:
        if rule.name not in seen:
            result.append(VariableState(rule.name, rule.kind, rule.value, STATE_NOT_REGISTERED, None))
    return result


def problems(states: list[VariableState]) -> list[str]:
    """Return the problems of the evaluated variables.

    Args:
        states: The evaluated variables.

    Returns:
        One line per variable that fails the run (empty when all hold).
    """
    assert isinstance(states, list), type(states)
    result = [state.problem for state in states if state.problem is not None]
    return result
