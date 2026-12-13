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

"""The seed ids (run-order step 5, Task 220.110).

The seed plan declares the documents it creates (`[[document]]`: a
placeholder name, the document type and the exact title). After the seed
call, the runner reads `list_<type>` for every declared type through its
own MCP client and finds each document by its title: exactly one row of
the listing must have that title. The row gives the values of the
placeholders `{{seed.<name>}}` (the id), `{{seed.<name>.id}}`,
`{{seed.<name>.path}}` and `{{seed.<name>.title}}` of the later plans;
`{{seed.<name>.shard}}` is derived from the id (its first two characters,
the shard directory of the sharded layout of feat-245); a `feat` seed has
no shard (its id is its folder name), so it has no `shard` value.

The ids come from the server, never from the agent's report.
"""

from __future__ import annotations

from . import expressions
from .mcpclient import ContainerClient, ToolAnswer
from .plans import PLACEHOLDER_SEED_PREFIX, SEED_SHARD_ATTRIBUTE, SeedDocument, seed_attributes
from .workspace import SHARD_DIGITS

#: The page size of the listing calls (the cap of every `list_<d>` tool).
LIST_PAGE_SIZE: int = 100

#: The most pages read per type (a guard against a listing that never ends).
MAX_LIST_PAGES: int = 50


def _rows(answer: ToolAnswer, tool: str) -> tuple[list[dict[str, object]], int]:
    """Return the rows and the total of one listing answer."""
    is_json, document = expressions.json_root(answer.text)
    if answer.is_error or not is_json or not isinstance(document, dict):
        raise RuntimeError(f"{tool} did not return a listing: {' '.join(answer.text.split())[:300]}")
    rows = document.get("results")
    total = document.get("total")
    if not isinstance(rows, list) or not isinstance(total, int):
        raise RuntimeError(f"{tool} returned a listing without results and total")
    result = ([row for row in rows if isinstance(row, dict)], total)
    return result


def list_documents(client: ContainerClient, types: list[str]) -> dict[str, list[dict[str, object]]]:
    """Read the whole English listing of each document type.

    Args:
        client: The runner's MCP client.
        types: The document types.

    Returns:
        The listing rows per type.

    Raises:
        RuntimeError: A client run failed or a listing is malformed.
    """
    assert isinstance(types, list), type(types)
    result: dict[str, list[dict[str, object]]] = {kind: [] for kind in types}
    open_types = list(result)
    for _ in range(MAX_LIST_PAGES):
        if not open_types:
            return result
        calls: list[tuple[str, dict[str, object]]] = [
            (f"list_{kind}", {"max_results": LIST_PAGE_SIZE, "offset": len(result[kind])}) for kind in open_types
        ]
        answers = client.call_tools(calls)
        still_open: list[str] = []
        for kind, answer in zip(open_types, answers):
            rows, total = _rows(answer, f"list_{kind}")
            result[kind].extend(rows)
            if rows and len(result[kind]) < total:
                still_open.append(kind)
        open_types = still_open
    raise RuntimeError(f"the listings of {', '.join(open_types)} did not end after {MAX_LIST_PAGES} pages")


def resolve_seed_values(client: ContainerClient, documents: tuple[SeedDocument, ...]) -> dict[str, str]:
    """Resolve the placeholder values of the seed documents.

    Args:
        client: The runner's MCP client.
        documents: The documents the seed plan declares.

    Returns:
        The value per placeholder name (`seed.<name>`, `seed.<name>.id`,
        `seed.<name>.path`, `seed.<name>.title`, and `seed.<name>.shard`
        for every type but `feat`).

    Raises:
        RuntimeError: A listing failed, a document's title is in no row
            or in more than one row of its type's listing, or its row
            lacks a declared attribute (an empty `path` or `title`).
    """
    assert isinstance(documents, tuple), type(documents)
    result: dict[str, str] = {}
    if not documents:
        return result
    listings = list_documents(client, list(dict.fromkeys(document.type for document in documents)))
    problems: list[str] = []
    for document in documents:
        rows = [row for row in listings[document.type] if row.get("title") == document.title]
        if len(rows) != 1 or not isinstance(rows[0].get("id"), str) or not rows[0]["id"]:
            problems.append(
                f"{document.name}: {len(rows)} {document.type} document(s) with the title {document.title!r} "
                f"(exactly one with an id is needed)"
            )
            continue
        row = rows[0]
        base = f"{PLACEHOLDER_SEED_PREFIX}{document.name}"
        result[base] = str(row["id"])
        for attribute in seed_attributes(document.type):
            value = row["id"][:SHARD_DIGITS] if attribute == SEED_SHARD_ATTRIBUTE else row.get(attribute)
            if not isinstance(value, str) or not value:
                # An empty value would turn `contains "{{seed.X.attr}}"` into an always-true check.
                problems.append(f"{document.name}: the {document.type} row has no {attribute}")
                continue
            result[f"{base}.{attribute}"] = value
    if problems:
        raise RuntimeError("the seed documents could not be resolved: " + "; ".join(problems))
    return result
