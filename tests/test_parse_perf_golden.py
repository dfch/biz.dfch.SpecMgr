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

"""Parse-result goldens of the frozen parse-performance corpus (feat-286, GitHub issue #286, Task 110.120).

A performance fix of the ``models/md`` engine must not change what a parse produces (REQ-006,
ACC-005). This module pins, for every fixture of ``tests/fixtures/parse-perf/``:

- the **model golden** (``tests/fixtures/parse-perf-golden/models/<name>.json``): one record per
  node of the parsed tree in depth-first field order -- the node's class, and for every
  ``models/md`` node (:class:`MarkdownStr`) its private ``_path``, its private ``_line`` (the
  feat-253 line reference) and the sha256 and length of its private ``_value``; plus the sha256
  of the public ``model_dump`` and of the rendered body. ``model_dump_json()`` alone is not enough:
  it leaves out exactly the private attributes a fix is most likely to break;
- the **error golden** (``tests/fixtures/parse-perf-golden/errors.json``): the full message of
  the parse error raised by a set of deterministic mutations of fixtures (:data:`MUTATIONS`) --
  messages carry document-relative line references and field paths, so a fix that shifts a line
  offset fails here. The model-level ``parse_<d>`` is used, not the ``validate`` tool, whose
  message is capped at 300 characters.

Each fixture is its own test method, so ``pytest -n auto`` spreads the parses across workers.

The goldens are written by :func:`record_goldens` (called by the feature's recorder script) and
are only ever re-recorded deliberately, before a change, never to make a failing test pass.
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from collections.abc import Callable
from pathlib import Path

import pydantic
from pydantic import BaseModel

from biz.dfch.specmgr.dec.models.v1 import parse_dec
from biz.dfch.specmgr.feat.models.v1 import parse_feat
from biz.dfch.specmgr.gol.models.v1 import parse_gol
from biz.dfch.specmgr.models.md.markdown_str import MarkdownStr
from biz.dfch.specmgr.prb.models.v1 import parse_prb
from biz.dfch.specmgr.qa.models.v2 import parse_qa
from biz.dfch.specmgr.req.models.v1 import parse_req
from biz.dfch.specmgr.rsk.models.v1 import parse_rsk
from biz.dfch.specmgr.set.models.v1 import parse_set
from biz.dfch.specmgr.sop.models.v1 import parse_sop
from biz.dfch.specmgr.sysrs.models.v1 import parse_sysrs
from biz.dfch.specmgr.tsk.models.v1 import parse_tsk
from biz.dfch.specmgr.txt.models.v1 import parse_txt
from biz.dfch.specmgr.uc.models.v2 import parse_uc
from biz.dfch.specmgr.vcr.models.v1 import parse_vcr

#: The repository root (this file lives at ``tests/test_parse_perf_golden.py``).
_REPO_ROOT = Path(__file__).resolve().parents[1]

_CORPUS_DIR = _REPO_ROOT / "tests" / "fixtures" / "parse-perf"
_GOLDEN_DIR = _REPO_ROOT / "tests" / "fixtures" / "parse-perf-golden"
_MODELS_DIR = _GOLDEN_DIR / "models"
_ERRORS_FILE = _GOLDEN_DIR / "errors.json"


def _parse_fn(doc_type: str) -> Callable[[str], BaseModel]:
    """Return the model-level full-document parse function of a whole-body domain."""
    table = {
        "req": parse_req,
        "uc": parse_uc,
        "tsk": parse_tsk,
        "qa": parse_qa,
        "prb": parse_prb,
        "gol": parse_gol,
        "rsk": parse_rsk,
        "dec": parse_dec,
        "sop": parse_sop,
        "feat": parse_feat,
        "vcr": parse_vcr,
        "sysrs": parse_sysrs,
        "txt": parse_txt,
        "set": parse_set,
    }
    result = table[doc_type]
    return result


def _manifest() -> list[dict]:
    """The corpus manifest entries, in manifest (name) order."""
    result = json.loads((_CORPUS_DIR / "MANIFEST.json").read_text(encoding="utf-8"))
    return result


def _fixture_text(entry: dict) -> str:
    """A fixture's text."""
    result = (_CORPUS_DIR / entry["file"]).read_text(encoding="utf-8")
    return result


def _sha256(text: str) -> str:
    """The sha256 hex digest of ``text`` (UTF-8)."""
    result = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return result


#: The fields of one node record, in order: a node is stored as one compact JSON array.
NODE_FIELDS = ("cls", "path", "line", "value_len", "value_sha256")


def _walk(value: object, records: list[list]) -> None:
    """Append one record per model node of ``value``, depth-first in field declaration order.

    A record is ``[cls, path, line, value_len, value_sha256]`` (:data:`NODE_FIELDS`); the last
    four are ``None`` for a node that is not a ``models/md`` :class:`MarkdownStr`.
    """
    if isinstance(value, BaseModel):
        record: list = [f"{type(value).__module__}.{type(value).__qualname__}", None, None, None, None]
        if isinstance(value, MarkdownStr):
            # The golden exists to pin these private attributes (feat-253 line references).
            record[1:] = [value._path, value._line, len(value._value), _sha256(value._value)]  # pylint: disable=protected-access
        records.append(record)
        for name in type(value).model_fields:
            _walk(getattr(value, name), records)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _walk(item, records)
    elif isinstance(value, dict):
        for item in value.values():
            _walk(item, records)


def model_golden(entry: dict) -> dict:
    """Parse one fixture and return its model golden (see the module docstring)."""
    document = _parse_fn(entry["type"])(_fixture_text(entry))
    records: list[list] = []
    _walk(document, records)
    body = getattr(document, "body", document)
    result = {
        "name": entry["name"],
        "fixture_sha256": entry["sha256"],
        "model_dump_sha256": _sha256(json.dumps(document.model_dump(mode="json"), sort_keys=True)),
        "render_sha256": _sha256(str(body)),
        "nodes": records,
    }
    return result


# --- error goldens: deterministic mutations of frozen fixtures -----------------------------------


def _replace_once(text: str, old: str, new: str) -> str:
    """Replace ``old`` with ``new`` exactly once (the mutation must apply to the frozen fixture)."""
    assert text.count(old) == 1, f"mutation anchor {old!r} found {text.count(old)} times"
    result = text.replace(old, new, 1)
    return result


def _soft_wrap_first_requirement(text: str) -> str:
    """Split the first ``- REQ-NNN:`` list item onto a lazy-continuation second line."""
    match = re.search(r"(?m)^(- REQ-\d{3}: \S+ \S+ \S+) ", text)
    assert match, "no REQ item"
    result = text[: match.end(1)] + "\n" + text[match.end(1) + 1 :]
    return result


def _duplicate_first_set_item(text: str) -> str:
    """Repeat the first synthetic ``## Items`` bullet (duplicate ``(tag, id)`` pair)."""
    item = "- REQ 00000000-0000-4000-8286-100000000000: Synthetic Requirement 0000\n\n"
    return _replace_once(text, item, item + item)


def _make_update_older_than_next(text: str) -> str:
    """Date one ``## Updates`` entry before the entry that follows it (no longer newest first)."""
    result = _replace_once(
        text,
        "### 2026-08-31 07:00:00.000+02:00 - Synthetic update 0000",
        "### 2026-08-31 06:58:00.000+02:00 - Synthetic update 0000",
    )
    return result


#: ``name -> (fixture, mutation)``; every mutation must make the fixture fail to parse.
MUTATIONS: dict[str, tuple[str, Callable[[str], str]]] = {
    "feat-late-h2-renamed": ("feat-s-1", lambda t: _replace_once(t, "\n## Progress\n", "\n## Progres\n")),
    "feat-soft-wrapped-requirement": ("feat-s-1", _soft_wrap_first_requirement),
    "rsk-raw-html-before-source": (
        "rsk-n0050-1",
        lambda t: _replace_once(t, "\n## Source\n", "\n<div>raw html</div>\n\n## Source\n"),
    ),
    "rsk-tags-heading-level": ("rsk-n0050-1", lambda t: _replace_once(t, "\n## Tags\n", "\n### Tags\n")),
    "set-duplicate-item": ("set-n0025-1", _duplicate_first_set_item),
    "vcr-updates-not-newest-first": ("vcr-n0025-1", _make_update_older_than_next),
    "qa-question-number-broken": (
        "qa-m-1",
        lambda t: _replace_once(t, "> **1.0020**: Should", "> **1.20**: Should"),
    ),
    "set-code-block-in-item-notes": (
        "set-example-1",
        lambda t: _replace_once(
            t,
            "  off against power output.\n",
            "  off against power output.\n\n  ```\n  stray code block in the notes\n  ```\n",
        ),
    ),
    "uc-extensions-heading-renamed": (
        "uc-n0050-1",
        lambda t: _replace_once(t, "\n## Extensions\n", "\n## Extension\n"),
    ),
}


def error_message(mutation: str) -> str:
    """Apply one mutation and return the full message of the resulting parse error."""
    fixture, mutate = MUTATIONS[mutation]
    entry = next(e for e in _manifest() if e["name"] == fixture)
    text = mutate(_fixture_text(entry))
    try:
        _parse_fn(entry["type"])(text)
    except (AssertionError, pydantic.ValidationError) as error:
        result = str(error)
        return result
    raise AssertionError(f"mutation {mutation!r} did not make {fixture} fail to parse")


def _dump_model_golden(golden: dict) -> str:
    """Serialize a model golden with one compact node array per line (small, and diffable)."""
    header = {key: value for key, value in golden.items() if key != "nodes"}
    lines = [
        json.dumps(header, indent=1)[:-2] + ",",
        ' "node_fields": ' + json.dumps(list(NODE_FIELDS)) + ",",
        ' "nodes": [',
    ]
    nodes = [json.dumps(node, ensure_ascii=False, separators=(",", ":")) for node in golden["nodes"]]
    lines += [f"  {node}," for node in nodes[:-1]] + [f"  {nodes[-1]}", " ]", "}", ""]
    result = "\n".join(lines)
    return result


def record_goldens(names: list[str] | None = None, *, errors: bool = True) -> None:
    """(Re-)write the model goldens of ``names`` (default: every fixture) and, optionally, the error golden."""
    _MODELS_DIR.mkdir(parents=True, exist_ok=True)
    for entry in _manifest():
        if names is None or entry["name"] in names:
            golden = model_golden(entry)
            path = _MODELS_DIR / f"{entry['name']}.json"
            path.write_text(_dump_model_golden(golden), encoding="utf-8")
    if errors:
        messages = {mutation: error_message(mutation) for mutation in sorted(MUTATIONS)}
        _ERRORS_FILE.write_text(json.dumps(messages, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# --- tests ---------------------------------------------------------------------------------------


class TestParsePerfModelGolden(unittest.TestCase):
    """Every fixture parses to exactly its recorded model golden (one generated test per fixture)."""

    def _check(self, name: str) -> None:
        """Compare a fresh model golden with the recorded one, naming the first differing node."""
        entry = next(e for e in _manifest() if e["name"] == name)
        expected = json.loads((_MODELS_DIR / f"{name}.json").read_text(encoding="utf-8"))
        actual = model_golden(entry)
        self.assertEqual(expected["fixture_sha256"], actual["fixture_sha256"], "fixture changed")
        self.assertEqual(list(NODE_FIELDS), expected["node_fields"], "golden node layout differs")
        for index, (want, got) in enumerate(zip(expected["nodes"], actual["nodes"])):
            self.assertEqual(want, got, f"node {index} {dict(zip(NODE_FIELDS, want))} differs")
        self.assertEqual(len(expected["nodes"]), len(actual["nodes"]), "node count differs")
        self.assertEqual(expected["model_dump_sha256"], actual["model_dump_sha256"], "public model_dump differs")
        self.assertEqual(expected["render_sha256"], actual["render_sha256"], "rendered body differs")

    def test_every_fixture_has_a_model_golden(self) -> None:
        """The golden directory holds exactly one model golden per manifest fixture."""
        expected = {f"{entry['name']}.json" for entry in _manifest()}
        actual = {path.name for path in _MODELS_DIR.iterdir()}
        self.assertEqual(expected, actual)


def _make_model_test(name: str) -> Callable[[TestParsePerfModelGolden], None]:
    """Build the test method of one fixture."""

    def test(self: TestParsePerfModelGolden) -> None:
        self._check(name)  # pylint: disable=protected-access  # generated method of the same class

    test.__doc__ = f"Fixture {name} parses to its recorded model golden."
    return test


for _entry in _manifest():
    setattr(
        TestParsePerfModelGolden,
        f"test_model_golden__{_entry['name'].replace('-', '_')}",
        _make_model_test(_entry["name"]),
    )


class TestParsePerfErrorGolden(unittest.TestCase):
    """Every mutation fails to parse with exactly its recorded error message."""

    def test_golden_covers_exactly_the_mutations(self) -> None:
        """The error golden has one message per mutation."""
        golden = json.loads(_ERRORS_FILE.read_text(encoding="utf-8"))
        self.assertEqual(set(MUTATIONS), set(golden))

    def test_error_messages_are_unchanged(self) -> None:
        """Each mutation's parse error message is byte-identical to the golden."""
        golden = json.loads(_ERRORS_FILE.read_text(encoding="utf-8"))
        for mutation in sorted(MUTATIONS):
            with self.subTest(mutation=mutation):
                self.assertEqual(golden[mutation], error_message(mutation))


if __name__ == "__main__":
    unittest.main()
