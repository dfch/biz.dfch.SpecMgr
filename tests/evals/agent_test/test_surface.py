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

"""`agent_test.surface`, `mcpclient` and `seeds` tests: the discovery, the
runner's MCP client and the seed ids (Tasks 220.100, 220.110). No Docker:
the `FakeHost` answers the client script and the help walk."""

from __future__ import annotations

import ast
import json
import unittest
from pathlib import Path

from agent_test import mcpclient, seeds, surface
from agent_test.host import CommandResult
from agent_test.plans import SeedDocument

from .conftest import HARNESS_ROOT, SEED_ID, SEED_PATH, SEED_SHARD, SEED_TITLE, FakeHost, default_cli_help

_CONTAINER = "specmgr-agent-test-x-claude"

#: The real `specmgr --help` output (200 columns), shortened to four commands.
_REAL_HELP = """
 Usage: specmgr [OPTIONS] COMMAND [ARGS]...

 An artifact manager for system specifications.

╭─ Options ──────────────────────────────────────────────────────────────────────────────────────────────╮
│ --help          Show this message and exit.                                                            │
╰────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Commands ─────────────────────────────────────────────────────────────────────────────────────────────╮
│ version          Print the installed ``biz-dfch-specmgr`` version.                                     │
│ mcp-docs         Regenerate ``docs/MCP.md`` from the live MCP server registration.                     │
│ lint             Lint specmgr artifacts: the model-level full parse, every failure reported.           │
│ diagram          Generate (or --check) the deterministic PlantUML artifacts (UC diagrams, reference    │
│                  graphs).                                                                              │
╰────────────────────────────────────────────────────────────────────────────────────────────────────────╯
"""

_PLAIN_HELP = """Usage: specmgr [OPTIONS] COMMAND [ARGS]...

Options:
  --help  Show this message and exit.

Commands:
  version  Print the version.
  diagram  Generate the diagrams.
"""


class TestParseHelpCommands(unittest.TestCase):
    def test_the_commands_panel_of_the_rich_help(self) -> None:
        result = surface.parse_help_commands(_REAL_HELP)

        self.assertEqual(result, ["version", "mcp-docs", "lint", "diagram"])

    def test_the_commands_section_of_the_plain_help(self) -> None:
        result = surface.parse_help_commands(_PLAIN_HELP)

        self.assertEqual(result, ["version", "diagram"])

    def test_a_leaf_command_lists_no_command(self) -> None:
        result = surface.parse_help_commands(default_cli_help()[("version",)])

        self.assertEqual(result, [])


class TestDiscoverCli(unittest.TestCase):
    def test_the_walk_descends_into_a_group_and_returns_the_leaf_paths(self) -> None:
        host = FakeHost()

        result = surface.discover_cli(host, _CONTAINER)

        self.assertEqual(result, ("version", "diagram uc"))
        helps = [call for call in host.docker_calls("exec") if call[-1] == "--help"]
        self.assertEqual(len(helps), 4)
        self.assertEqual(helps[0][:4], ["exec", "--workdir", "/run-dir/checkout", _CONTAINER])
        self.assertEqual(
            helps[0][4:],
            ["env", "COLUMNS=200", "NO_COLOR=1", "TERM=dumb", "uv", "run", "--frozen", "specmgr", "--help"],
        )
        self.assertEqual(helps[3][-4:], ["specmgr", "diagram", "uc", "--help"])

    def test_a_failed_help_call_fails_the_discovery_and_names_the_command(self) -> None:
        host = FakeHost()
        del host.cli_help[("diagram", "uc")]

        with self.assertRaises(RuntimeError) as caught:
            surface.discover_cli(host, _CONTAINER)

        self.assertIn("`specmgr diagram uc --help` failed (exit code 2)", str(caught.exception))

    def test_a_top_level_help_without_commands_fails(self) -> None:
        host = FakeHost()
        host.cli_help[()] = default_cli_help()[("version",)]

        with self.assertRaises(RuntimeError) as caught:
            surface.discover_cli(host, _CONTAINER)

        self.assertIn("lists no command", str(caught.exception))

    def test_a_help_that_lists_itself_stops_at_the_depth_guard(self) -> None:
        host = FakeHost()
        host.override = lambda argv: CommandResult(0, _PLAIN_HELP) if argv[-1] == "--help" else None

        with self.assertRaises(RuntimeError) as caught:
            surface.discover_cli(host, _CONTAINER)

        self.assertIn("deeper than 4 levels", str(caught.exception))


class TestDiscoverSurface(unittest.TestCase):
    def test_the_surface_has_the_mcp_items_and_the_cli_commands(self) -> None:
        host = FakeHost()

        result = surface.discover_surface(host, _CONTAINER)

        self.assertEqual(result.tools, ("create_dec", "get_dec", "list_dec"))
        self.assertEqual(result.resources, ("specmgr://version",))
        self.assertEqual(result.resource_templates, ("specmgr://i18n/headings/{language}",))
        self.assertEqual(result.prompts, (surface.PromptInfo("create_dec", ("topic",), ("topic",)),))
        self.assertEqual(result.cli_commands, ("version", "diagram uc"))
        self.assertEqual(result.counts(), {"tool": 3, "resource": 1, "resource_template": 1, "prompt": 1, "cli": 2})
        self.assertEqual(result.to_json()["counts"], result.counts())
        self.assertEqual(result.items("prompt"), ("create_dec",))
        self.assertEqual(host.client_requests, [[{"op": "surface"}]])

    def test_a_server_without_tools_fails(self) -> None:
        host = FakeHost()
        host.surface_answer["tools"] = []

        with self.assertRaises(RuntimeError) as caught:
            surface.discover_surface(host, _CONTAINER)

        self.assertIn("registers no tool", str(caught.exception))

    def test_malformed_answers_fail(self) -> None:
        cases: list[tuple[str, object, str]] = [
            ("tools", "get_dec", "no valid list of tools"),
            ("tools", ["a", "a"], "lists tools twice: a"),
            ("resources", [1], "no valid list of resources"),
            ("prompts", None, "no valid list of prompts"),
            ("prompts", [{"arguments": []}], "a prompt without a name"),
        ]
        for key, value, message in cases:
            with self.subTest(message=message):
                host = FakeHost()
                host.surface_answer[key] = value

                with self.assertRaises(RuntimeError) as caught:
                    surface.discover_surface(host, _CONTAINER)

                self.assertIn(message, str(caught.exception))


class TestTemplates(unittest.TestCase):
    _SURFACE = surface.Surface(
        resources=("specmgr://i18n", "specmgr://i18n/headings/en"),
        resource_templates=("specmgr://i18n/headings/{language}",),
    )

    def test_a_read_uri_matches_its_template(self) -> None:
        self.assertEqual(
            surface.matching_template("specmgr://i18n/headings/de", self._SURFACE), "specmgr://i18n/headings/{language}"
        )

    def test_other_uris_match_no_template(self) -> None:
        for uri in ("specmgr://i18n/headings/", "specmgr://i18n/headings/de/x", "specmgr://i18n", "specmgr://other/de"):
            with self.subTest(uri=uri):
                self.assertIsNone(surface.matching_template(uri, self._SURFACE))

    def test_a_registered_resource_never_counts_for_a_template(self) -> None:
        self.assertIsNone(surface.matching_template("specmgr://i18n/headings/en", self._SURFACE))

    def test_the_pattern_escapes_the_fixed_text(self) -> None:
        self.assertIsNone(surface.template_pattern("a.b/{x}").fullmatch("aXb/1"))
        self.assertIsNotNone(surface.template_pattern("a.b/{x}/{y}").fullmatch("a.b/1/2"))


class TestContainerClient(unittest.TestCase):
    def test_the_command_runs_the_script_in_the_server_checkout_with_the_request(self) -> None:
        sut = mcpclient.ContainerClient(FakeHost(), _CONTAINER)

        result = sut.command([mcpclient.surface_request()])

        self.assertEqual(
            result[:9], ["exec", "--workdir", "/run-dir/checkout", _CONTAINER, "uv", "run", "--frozen", "python", "-c"]
        )
        self.assertEqual(result[9], mcpclient.CLIENT_SCRIPT)
        self.assertEqual(
            json.loads(result[10]),
            {
                "server": {
                    "command": "uv",
                    "args": ["run", "--frozen", "--directory", "/run-dir/checkout", "specmgr", "mcp"],
                },
                "requests": [{"op": "surface"}],
            },
        )

    def test_call_tools_returns_one_answer_per_call(self) -> None:
        host = FakeHost()
        sut = mcpclient.ContainerClient(host, _CONTAINER)

        result = sut.call_tools([("list_dec", {"offset": 0}), ("no_such_tool", {})])

        self.assertFalse(result[0].is_error)
        self.assertIn(SEED_ID, result[0].text)
        self.assertEqual(result[1], mcpclient.ToolAnswer(True, "Unknown tool: no_such_tool"))
        self.assertEqual(
            host.client_requests[0][0], {"op": "call_tool", "name": "list_dec", "arguments": {"offset": 0}}
        )

    def test_requests(self) -> None:
        self.assertEqual(
            mcpclient.read_resource_request("specmgr://version"), {"op": "read_resource", "uri": "specmgr://version"}
        )
        self.assertEqual(
            mcpclient.call_tool_request("list_dec"), {"op": "call_tool", "name": "list_dec", "arguments": {}}
        )

    def test_a_failed_run_or_a_missing_result_line_is_an_error(self) -> None:
        cases = [
            (
                CommandResult(1, "", "Traceback ... ModuleNotFoundError: mcp"),
                "exit code 1): Traceback ... ModuleNotFoundError: mcp",
            ),
            (CommandResult(0, "only a log line\n"), "the MCP client in the container failed"),
            (CommandResult(0, f"{mcpclient.RESULT_MARKER}not json\n"), "printed no valid result"),
            (CommandResult(0, f"{mcpclient.RESULT_MARKER}[]\n"), "no answer list of 1 entries"),
            (CommandResult(0, f'{mcpclient.RESULT_MARKER}["x"]\n'), "no answer list of 1 entries"),
        ]
        for proc, message in cases:
            with self.subTest(message=message):
                with self.assertRaises(RuntimeError) as caught:
                    mcpclient.parse_client_output(proc, 1)

                self.assertIn(message, str(caught.exception))

    def test_the_last_result_line_wins_and_other_lines_are_ignored(self) -> None:
        proc = CommandResult(
            0, f'log\n{mcpclient.RESULT_MARKER}[{{"a": 1}}]\nlog\n{mcpclient.RESULT_MARKER}[{{"a": 2}}]\n'
        )

        self.assertEqual(mcpclient.parse_client_output(proc, 1), [{"a": 2}])


class TestContainerClientScript(unittest.TestCase):
    """The script that runs in the container: static checks only (it needs `mcp`)."""

    _PATH = HARNESS_ROOT / "agent_test" / "container_client.py"

    def test_the_script_text_is_the_file_and_compiles(self) -> None:
        self.assertEqual(mcpclient.CLIENT_SCRIPT, self._PATH.read_text(encoding="utf-8"))
        compile(mcpclient.CLIENT_SCRIPT, str(self._PATH), "exec")

    def test_the_script_and_the_host_side_agree_on_the_protocol(self) -> None:
        tree = ast.parse(mcpclient.CLIENT_SCRIPT)
        constants = {
            node.target.id: ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None
        }

        self.assertEqual(constants["RESULT_MARKER"], mcpclient.RESULT_MARKER)
        self.assertEqual(constants["OP_SURFACE"], mcpclient.OP_SURFACE)
        self.assertEqual(constants["OP_CALL_TOOL"], mcpclient.OP_CALL_TOOL)
        self.assertEqual(constants["OP_READ_RESOURCE"], mcpclient.OP_READ_RESOURCE)

    def test_the_script_imports_nothing_of_the_harness_and_mcp_only_inside_functions(self) -> None:
        tree = ast.parse(mcpclient.CLIENT_SCRIPT)
        top_level = {
            (node.module if isinstance(node, ast.ImportFrom) else alias.name) or ""
            for node in tree.body
            if isinstance(node, ast.Import | ast.ImportFrom)
            for alias in node.names
        }

        self.assertEqual(top_level, {"__future__", "asyncio", "json", "os", "sys"})
        self.assertNotIn("agent_test", mcpclient.CLIENT_SCRIPT.replace("agent_test.cli", ""))

    def test_the_script_passes_the_full_environment_to_the_server(self) -> None:
        self.assertIn("env=dict(os.environ)", mcpclient.CLIENT_SCRIPT)


def _listing(rows: list[dict[str, object]], total: int | None = None) -> dict[str, object]:
    document = {"total": len(rows) if total is None else total, "results": rows, "error_count": 0}
    return {"is_error": False, "text": json.dumps(document)}


class TestSeedIds(unittest.TestCase):
    _DOCUMENT = SeedDocument("dec_main", "dec", SEED_TITLE)

    def _client(self, host: FakeHost) -> mcpclient.ContainerClient:
        return mcpclient.ContainerClient(host, _CONTAINER)

    def test_a_seed_document_is_found_by_its_title(self) -> None:
        host = FakeHost()

        result = seeds.resolve_seed_values(self._client(host), (self._DOCUMENT,))

        self.assertEqual(
            result,
            {
                "seed.dec_main": SEED_ID,
                "seed.dec_main.id": SEED_ID,
                "seed.dec_main.path": SEED_PATH,
                "seed.dec_main.title": SEED_TITLE,
                "seed.dec_main.shard": SEED_SHARD,
            },
        )
        self.assertEqual(
            host.client_requests,
            [[{"op": "call_tool", "name": "list_dec", "arguments": {"max_results": 100, "offset": 0}}]],
        )

    def test_the_shard_comes_from_the_id_never_from_the_row(self) -> None:
        host = FakeHost()
        row = {"id": "ab12cd34-0000-4000-8000-000000000001", "title": SEED_TITLE, "path": "/p", "shard": "zz"}
        host.tool_answers["list_dec"] = _listing([row])

        result = seeds.resolve_seed_values(self._client(host), (self._DOCUMENT,))

        self.assertEqual(result["seed.dec_main.shard"], "ab")

    def test_a_row_without_a_path_fails_instead_of_an_empty_value(self) -> None:
        # review finding S1: an empty value would make `contains "{{seed.X.path}}"` always true
        host = FakeHost()
        host.tool_answers["list_dec"] = _listing([{"id": SEED_ID, "title": SEED_TITLE}])

        with self.assertRaisesRegex(RuntimeError, "dec_main: the dec row has no path"):
            seeds.resolve_seed_values(self._client(host), (self._DOCUMENT,))

    def test_a_feat_seed_has_no_shard(self) -> None:
        # review finding S2: a feature's id is its folder name, not a sharded file name
        host = FakeHost()
        row = {"id": "feat-0-agent-test-a", "title": "A feature", "path": "/run-dir/data/feat/feat-0-agent-test-a"}
        host.tool_answers["list_feat"] = _listing([row])

        result = seeds.resolve_seed_values(self._client(host), (SeedDocument("feat_main", "feat", "A feature"),))

        self.assertEqual(result["seed.feat_main"], "feat-0-agent-test-a")
        self.assertNotIn("seed.feat_main.shard", result)

    def test_no_documents_means_no_client_run(self) -> None:
        host = FakeHost()

        self.assertEqual(seeds.resolve_seed_values(self._client(host), ()), {})
        self.assertEqual(host.client_requests, [])

    def test_several_types_are_listed_in_one_client_run(self) -> None:
        host = FakeHost()
        host.tool_answers["list_req"] = _listing([{"id": "r1", "title": "A requirement", "path": "/r"}])
        documents = (self._DOCUMENT, SeedDocument("req_a", "req", "A requirement"))

        result = seeds.resolve_seed_values(self._client(host), documents)

        self.assertEqual(result["seed.req_a"], "r1")
        self.assertEqual([request["name"] for request in host.client_requests[0]], ["list_dec", "list_req"])
        self.assertEqual(len(host.client_requests), 1)

    def test_a_missing_or_ambiguous_title_fails_and_names_the_document(self) -> None:
        row = {"id": SEED_ID, "title": SEED_TITLE, "path": SEED_PATH}
        cases: list[tuple[list[dict[str, object]], str]] = [
            ([], "dec_main: 0 dec document(s) with the title"),
            ([{"id": "x", "title": "Another title"}], "dec_main: 0 dec document(s)"),
            ([row, dict(row, id="other")], "dec_main: 2 dec document(s)"),
            ([{"id": None, "title": SEED_TITLE}], "exactly one with an id is needed"),
        ]
        for rows, message in cases:
            with self.subTest(message=message):
                host = FakeHost()
                host.tool_answers["list_dec"] = _listing(rows)

                with self.assertRaises(RuntimeError) as caught:
                    seeds.resolve_seed_values(self._client(host), (self._DOCUMENT,))

                self.assertIn(message, str(caught.exception))

    def test_a_listing_error_fails(self) -> None:
        cases = [
            ({"is_error": True, "text": "boom"}, "list_dec did not return a listing: boom"),
            ({"is_error": False, "text": "not json"}, "list_dec did not return a listing"),
            ({"is_error": False, "text": "{}"}, "a listing without results and total"),
        ]
        for answer, message in cases:
            with self.subTest(message=message):
                host = FakeHost()
                host.tool_answers["list_dec"] = answer

                with self.assertRaises(RuntimeError) as caught:
                    seeds.resolve_seed_values(self._client(host), (self._DOCUMENT,))

                self.assertIn(message, str(caught.exception))

    def test_a_long_listing_is_read_page_by_page(self) -> None:
        host = FakeHost()
        pages = [
            _listing([{"id": "a", "title": "A"}, {"id": "b", "title": "B"}], total=3),
            _listing([{"id": SEED_ID, "title": SEED_TITLE, "path": SEED_PATH}], total=3),
        ]

        def override(argv: list[str]) -> CommandResult | None:
            if mcpclient.CLIENT_SCRIPT in argv:
                host.tool_answers["list_dec"] = pages[len(host.client_requests)]
            return None

        host.override = override

        result = seeds.resolve_seed_values(self._client(host), (self._DOCUMENT,))

        self.assertEqual(result["seed.dec_main"], SEED_ID)
        self.assertEqual([requests[0]["arguments"]["offset"] for requests in host.client_requests], [0, 2])

    def test_the_wrapped_listing_of_the_sdk_is_read_too(self) -> None:
        host = FakeHost()
        inner = json.loads(str(host.tool_answers["list_dec"]["text"]))
        host.tool_answers["list_dec"] = {"is_error": False, "text": json.dumps({"result": inner})}

        result = seeds.resolve_seed_values(self._client(host), (self._DOCUMENT,))

        self.assertEqual(result["seed.dec_main"], SEED_ID)


class TestHarnessFilesExist(unittest.TestCase):
    def test_the_shipped_plan_files_exist(self) -> None:
        plans_dir = Path(HARNESS_ROOT) / "plans"

        self.assertTrue((plans_dir / "index.toml").is_file())
        self.assertTrue((plans_dir / "seed.toml").is_file())


if __name__ == "__main__":
    unittest.main()
