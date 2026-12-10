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

"""feat-286 Task 129.130 -- verify the new parser against the pre-fix parser on a mutation set.

The full-repository verification (``128-10-01-verify-all-docs.py``) is only as
wide as its inputs: the repository holds no adjacent lists, no headings nested
in list items, no foreign line separators. This script adds those inputs. The
documents are

- **mutations** of the packaged examples (``src/biz/dfch/specmgr/<type>/data/
  <type>_example.md``): the second review's set (adjacent bullet and ordered
  lists, headings nested in a list item's notes, ATX and setext, foreign line
  separators, fences and comments in notes, an ordered item numbered 10 or
  higher with notes, CRLF, trailing spaces) across ``req``, ``tsk``, ``set``,
  ``txt``, ``feat``, ``uc``, ``gol``, plus Phase 129's own finds (link reference
  definitions, a foreign separator in a block quote) and the plain example of
  every other markdown type;
- every fixture of the frozen corpus ``tests/fixtures/parse-perf/``.

Each document is parsed in three fresh processes through the domain registry's
``parse_text``: the pre-fix engine (``--old-ref``, default ``491b051d``, an
extract of ``src/`` first on ``PYTHONPATH``), the new engine, and the new engine
with ``_markdown.VERIFY_HAND_OFFS = True``. The record per document is the one of
``128-10-01`` (per-node ``[cls, _path, _line, len(_value), sha256(_value)]``,
``model_dump`` and rendered-body sha256) or the exception type and full message.
All three must be byte-identical. Results: ``results/<label>.{json,md}``.

Phase 131 removed the verify mode with the render-free hand-off: on that engine use
``131-13-01-verify-sound-memoization.py``, which reuses this script's mutation set and corpus.

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/129-13-01-verify-mutations.py \
        --label mutation-verify
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from pathlib import Path

DEFAULT_OUT_DIR = Path(".specmgr/feat/feat-286-md-parse-perf/results")
CORPUS_DIR = Path("tests/fixtures/parse-perf")
EXAMPLES = Path("src/biz/dfch/specmgr")
MARKDOWN_TYPES = ("req", "uc", "tsk", "qa", "prb", "gol", "rsk", "dec", "sop", "feat", "vcr", "sysrs", "txt", "set")


def _sha256(text: str) -> str:
    """The sha256 hex digest of ``text`` (UTF-8)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _example(doc_type: str) -> str:
    """The packaged example of ``doc_type``."""
    return (EXAMPLES / doc_type / "data" / f"{doc_type}_example.md").read_text(encoding="utf-8")


def _replace(text: str, old: str, new: str) -> str:
    """``text`` with the first ``old`` replaced by ``new``; ``old`` must occur."""
    assert old in text, (old, text[:200])
    return text.replace(old, new, 1)


def mutations() -> list[tuple[str, str, str]]:
    """``(name, type, text)`` for every mutated or plain packaged example."""
    req, tsk, set_, txt, feat, uc, gol = (_example(t) for t in ("req", "tsk", "set", "txt", "feat", "uc", "gol"))
    notes = "  off against power output.\n"
    req_item = "- REQ-001: The widget must render within 200ms.\n"
    txt_item = "- The 1-second budget was met with margin under nominal load.\n"
    result = [
        # adjacent lists (E1)
        (
            "req-adjacent-tags",
            "req",
            _replace(req, "- Vehicles\n", "- Vehicles\n\n* Adjacent tag\n* Second adjacent\n"),
        ),
        (
            "req-adjacent-then-stray",
            "req",
            _replace(req, "- Vehicles\n", "- Vehicles\n\n* Adjacent tag\n\nstray paragraph\n"),
        ),
        (
            "tsk-adjacent",
            "tsk",
            _replace(tsk, "\n## Recent Updates", "\n* [ ] Task 4: adjacent list\n\n## Recent Updates"),
        ),
        (
            "tsk-adjacent-loose",
            "tsk",
            _replace(
                tsk, "\n## Recent Updates", "\n* [ ] Task 4: adjacent\n\n* [ ] Task 5: adjacent\n\n## Recent Updates"
            ),
        ),
        ("tsk-ordered-adjacent", "tsk", _replace(tsk, "\n## Recent Updates", "\n1. a\n\n1) b\n\n## Recent Updates")),
        ("set-items-adjacent", "set", _replace(set_, "- FEAT feat-42", "* FEAT feat-42")),
        ("set-items-adjacent-2", "set", _replace(set_, "\n- UC 1c5da06e", "\n* UC 1c5da06e")),
        ("set-desc-adjacent", "set", _replace(set_, "## Items", "- a\n\n* b\n\n- c\n\n## Items")),
        (
            "set-notes-nested-adjacent",
            "set",
            _replace(set_, notes, notes + "\n  - sub\n\n    subnotes\n\n  * adjacent sub\n"),
        ),
        ("txt-findings-adjacent", "txt", _replace(txt, "\n### Root Cause", "\n* adjacent finding\n\n### Root Cause")),
        (
            "txt-ordered-adjacent",
            "txt",
            _replace(txt, "\n### Root Cause", "\n1. one\n2. two\n\n1) three\n\n### Root Cause"),
        ),
        (
            "feat-req-adjacent",
            "feat",
            _replace(feat, "\n### Acceptance Criteria", "\n* REQ-003: adjacent list item.\n\n### Acceptance Criteria"),
        ),
        (
            "feat-scope-adjacent",
            "feat",
            _replace(feat, "\n#### Explicitly Out Of Scope", "\n* adjacent scope item\n\n#### Explicitly Out Of Scope"),
        ),
        (
            "uc-pre-adjacent",
            "uc",
            _replace(uc, "\n### Success End Condition", "\n* Adjacent precondition\n\n### Success End Condition"),
        ),
        # headings nested in a list item's notes (E2)
        ("set-notes-nested-h2", "set", _replace(set_, notes, notes + "\n  ## Nested heading\n\n  nested text\n")),
        ("set-notes-nested-h3", "set", _replace(set_, notes, notes + "\n  ### Nested heading\n\n  nested text\n")),
        ("set-notes-setext", "set", _replace(set_, notes, notes + "\n  Setext\n  ======\n")),
        (
            "txt-findings-nested-h2",
            "txt",
            _replace(
                txt, txt_item, txt_item + "\n  ## Updates\n\n  ### 2026-10-25 00:00:00.000Z - Nested\n\n  nested\n"
            ),
        ),
        ("txt-findings-nested-h3", "txt", _replace(txt, txt_item, txt_item + "\n  ### Nested\n\n  nested\n")),
        ("req-tags-nested-h2", "req", _replace(req, "- Vehicles\n", "- Vehicles\n\n  ## Source\n\n  nested\n")),
        (
            "feat-req-nested-h3",
            "feat",
            _replace(feat, req_item, req_item + "\n  ### Acceptance Criteria\n\n  - [ ] ACC-009: nested.\n"),
        ),
        ("feat-req-nested-setext", "feat", _replace(feat, req_item, req_item + "\n  Nested\n  ------\n\n  text\n")),
        # foreign line separators (E1) and a block quote holding one (Phase 129)
        (
            "req-separators-desc",
            "req",
            _replace(req, "## Description\n\n", "## Description\n\nline  more and\x0cformfeed and \x85nel\n\n"),
        ),
        ("set-separator-notes", "set", _replace(set_, notes, notes + "\n  line  more\n")),
        ("txt-separator-quote", "txt", _replace(txt, "\n### Root Cause", "\n> quoted  after\n\n### Root Cause")),
        ("feat-separator-req", "feat", _replace(feat, req_item, req_item + "\n  notes \x1cmore\n")),
        # an ordered item numbered 10 or higher with notes (I2, pre-existing)
        (
            "txt-ordered-ten-notes",
            "txt",
            _replace(txt, "\n### Root Cause", "\n10. ten\n\n    notes of ten\n\n11. eleven\n\n### Root Cause"),
        ),
        ("set-notes-ordered-ten", "set", _replace(set_, notes, notes + "\n  10. ten\n\n      notes of ten\n")),
        # link reference definitions (Phase 129)
        (
            "txt-reference-definition",
            "txt",
            _replace(
                txt, "\n### Root Cause", "\nsee [the spec][s1]\n\n[s1]: https://example.com/spec\n\n### Root Cause"
            ),
        ),
        (
            "req-reference-definition",
            "req",
            _replace(req, "## Description\n\n", "## Description\n\nsee [x][r]\n\n[r]: https://e.x\n\n"),
        ),
        # fences and comments in notes, CRLF, trailing spaces (second review set)
        ("set-notes-fence-ws", "set", _replace(set_, notes, notes + "\n  ```\n  a\n     \n  b\n  ```\n")),
        ("set-notes-comment-ml", "set", _replace(set_, notes, notes + "\n  <!--\n  x\n     \n    y\n  -->\n")),
        ("set-notes-blockquote", "set", _replace(set_, notes, notes + "\n  > quote\n  > <!-- c -->\n")),
        ("set-notes-tab", "set", _replace(set_, notes, notes + "\n  ```\n  \tx\n  ```\n")),
        ("set-notes-autolink", "set", _replace(set_, notes, notes + "\n  <https://example.com> autolink\n")),
        ("set-notes-thematic", "set", _replace(set_, notes, notes + "\n  ***\n\n  after\n")),
        ("txt-fence-ws", "txt", _replace(txt, "\n### Root Cause", "\n```\na\n   \nb\n```\n\n### Root Cause")),
        ("feat-req-notes-fence", "feat", _replace(feat, req_item, req_item + "\n  ```\n  x\n     \n  ```\n")),
        (
            "feat-req-notes-comment",
            "feat",
            _replace(feat, req_item, req_item + "\n  <!--\n    keep\n  -->\n\n  notes\n"),
        ),
        ("req-crlf", "req", req.replace("\n", "\r\n")),
        ("req-trailing-ws", "req", req.replace("\n", "   \n")),
    ]
    tags = re.search(r"## Tags\n\n((?:- .*\n)+)", gol)
    assert tags, "gol example has no ## Tags list"
    result.append(("gol-tags-adjacent", "gol", gol.replace(tags.group(0), tags.group(0) + "\n* adjacent\n", 1)))
    result.append(("gol-tags-nested-h2", "gol", gol.replace(tags.group(0), tags.group(0) + "\n  ## Nested\n", 1)))
    for doc_type in MARKDOWN_TYPES:
        result.append((f"{doc_type}-plain", doc_type, _example(doc_type)))
    return result


def corpus() -> list[tuple[str, str, str]]:
    """``(name, type, text)`` for every frozen corpus fixture."""
    manifest = json.loads((CORPUS_DIR / "MANIFEST.json").read_text(encoding="utf-8"))
    return [(f"corpus/{e['name']}", e["type"], (CORPUS_DIR / e["file"]).read_text(encoding="utf-8")) for e in manifest]


# --- worker side: runs inside the engine under test --------------------------------------------------


def _walk(value: object, records: list[list], base_model: type, markdown_str: type) -> None:
    """Append one record per model node, depth-first in field declaration order (golden format)."""
    if isinstance(value, base_model):
        record: list = [f"{type(value).__module__}.{type(value).__qualname__}", None, None, None, None]
        if isinstance(value, markdown_str):
            record[1:] = [value._path, value._line, len(value._value), _sha256(value._value)]  # pylint: disable=protected-access
        records.append(record)
        for name in type(value).model_fields:
            _walk(getattr(value, name), records, base_model, markdown_str)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _walk(item, records, base_model, markdown_str)
    elif isinstance(value, dict):
        for item in value.values():
            _walk(item, records, base_model, markdown_str)


def worker(mode: str, in_path: str, out_path: str) -> None:
    """Parse every input document with the engine on ``sys.path`` and write one record per document."""
    from pydantic import BaseModel

    from biz.dfch.specmgr.general.tools._domains import _DOMAINS
    from biz.dfch.specmgr.models.md import _markdown
    from biz.dfch.specmgr.models.md.markdown_str import MarkdownStr

    if mode == "verify":
        assert hasattr(_markdown, "VERIFY_HAND_OFFS"), "no verify mode (Phase 131): use 131-13-01 instead"
        _markdown.VERIFY_HAND_OFFS = True
    clear = getattr(_markdown, "clear_normalization_cache", None)
    records = {}
    for name, doc_type, text in json.loads(Path(in_path).read_text(encoding="utf-8")):
        if clear is not None:
            clear()
        try:
            document = _DOMAINS[doc_type].parse_text(text)
        except Exception as error:  # pylint: disable=broad-exception-caught  # every failure is recorded and compared
            records[name] = {"ok": False, "error_type": type(error).__name__, "error": str(error)}
            continue
        nodes: list[list] = []
        _walk(document, nodes, BaseModel, MarkdownStr)
        records[name] = {
            "ok": True,
            "nodes": len(nodes),
            "nodes_sha256": _sha256(json.dumps(nodes, ensure_ascii=False, separators=(",", ":"))),
            "model_dump_sha256": _sha256(json.dumps(document.model_dump(mode="json"), sort_keys=True)),
            "render_sha256": _sha256(str(getattr(document, "body", document))),
        }
    Path(out_path).write_text(
        json.dumps({"mode": mode, "engine": _markdown.__file__, "documents": records}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


# --- driver side ---------------------------------------------------------------------------------------


def _run_worker(mode: str, src_dir: Path | None, in_path: Path, out_path: Path) -> dict:
    """Run :func:`worker` in a fresh process, with ``src_dir`` first on ``PYTHONPATH`` when given."""
    env = dict(os.environ)
    if src_dir is not None:
        env["PYTHONPATH"] = str(src_dir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    subprocess.run([sys.executable, __file__, "--worker", mode, str(in_path), str(out_path)], check=True, env=env)
    return json.loads(out_path.read_text(encoding="utf-8"))


def _extract_src(ref: str, target: Path) -> Path:
    """Extract ``src/`` of ``ref`` into ``target`` and return the extracted ``src`` directory."""
    archive = subprocess.run(["git", "archive", ref, "src"], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="data")
    return target / "src"


def main() -> None:
    """Run the old, new and verify sides over the mutation set and the corpus, compare, and write the report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--old-ref", default="491b051d", help="git ref of the pre-fix engine")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--label", default="mutation-verify")
    parser.add_argument("--worker", choices=("plain", "verify"), help=argparse.SUPPRESS)
    parser.add_argument("worker_args", nargs="*", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.worker, *args.worker_args)
        return

    json_path, md_path = args.out_dir / f"{args.label}.json", args.out_dir / f"{args.label}.md"
    assert not json_path.exists() and not md_path.exists(), f"results for {args.label!r} exist already"
    head = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    old_commit = subprocess.run(
        ["git", "rev-parse", args.old_ref], check=True, capture_output=True, text=True
    ).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src"], check=True, capture_output=True, text=True)
    assert not dirty.stdout.strip(), "src/ has uncommitted changes"

    documents = [("mutation", *case) for case in mutations()] + [("corpus", *case) for case in corpus()]
    with tempfile.TemporaryDirectory(prefix="feat286-mutations-") as tmp:
        tmp_path = Path(tmp)
        in_path = tmp_path / "documents.json"
        in_path.write_text(json.dumps([d[1:] for d in documents], ensure_ascii=False), encoding="utf-8")
        old_src = _extract_src(old_commit, tmp_path / "old")
        old = _run_worker("plain", old_src, in_path, tmp_path / "old.json")
        new = _run_worker("plain", None, in_path, tmp_path / "new.json")
        verify = _run_worker("verify", None, in_path, tmp_path / "verify.json")
    assert str(old_src) in old["engine"], f"old side did not load the extracted engine: {old['engine']}"
    assert "feat-286-md-parse-perf/src" in new["engine"], f"new side loaded {new['engine']}"

    counts: dict[str, Counter] = {"mutation": Counter(), "corpus": Counter()}
    differences = []
    for group, name, doc_type, _ in documents:
        o, n, v = old["documents"][name], new["documents"][name], verify["documents"][name]
        c = counts[group]
        c["documents"] += 1
        c["ok" if o["ok"] else "failing"] += 1
        c["identical" if o == n else "different"] += 1
        c["verify_identical" if n == v else "verify_different"] += 1
        if o != n or n != v:
            differences.append({"name": name, "type": doc_type, "old": o, "new": n, "verify": v})

    report = {
        "label": args.label,
        "old_engine": old_commit,
        "new_engine": head,
        "counts": {k: dict(v) for k, v in counts.items()},
        "differences": differences,
        "documents": {name: {"type": t, "group": g, "old": old["documents"][name]} for g, name, t, _ in documents},
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        f"# Mutation verification: {args.label}",
        "",
        f"- Old engine: `{old_commit}` (pre-fix); new engine: `{head}`; "
        "the new engine also with `VERIFY_HAND_OFFS` on.",
        "- Same entry point on all sides: the domain registry's `parse_text`; caches cleared before each document.",
        f"- Documents with any difference: {len(differences)}",
        "",
        "| Group | Documents | Parse OK | Failing (same error required) | Identical old vs. new | Different "
        "| Verify identical | Verify different |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for group, c in counts.items():
        lines.append(
            f"| {group} | {c['documents']} | {c['ok']} | {c['failing']} | {c['identical']} | {c['different']} | "
            f"{c['verify_identical']} | {c['verify_different']} |"
        )
    lines += ["", "## Documents", "", "| Name | Type | Old engine outcome |", "| --- | --- | --- |"]
    for group, name, doc_type, _ in documents:
        if group == "mutation":
            o = old["documents"][name]
            outcome = "parses" if o["ok"] else f"fails: {o['error_type']}"
            lines.append(f"| `{name}` | `{doc_type}` | {outcome} |")
    if differences:
        lines += ["", "## Differences", ""]
        lines += [
            f"- `{d['name']}`: {json.dumps({k: d[k] for k in ('old', 'new', 'verify')})[:600]}" for d in differences
        ]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]), flush=True)
    print(f"wrote {json_path} and {md_path}", flush=True)


if __name__ == "__main__":
    main()
