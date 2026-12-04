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

"""feat-286 Task 128.100 -- verify the new parser against the pre-fix parser on EVERY repository document.

Every specmgr document of this repository is parsed by both engines, in separate
processes, through the same entry point (the domain registry's ``parse_text``
adapter, ``general/tools/_domains.py``, identical at both commits):

- **old**: the pre-fix engine, an extract of ``src/`` at ``--old-ref``
  (default ``491b051d``, the merge-base with ``dev``) put first on
  ``PYTHONPATH``;
- **new**: the engine of the current worktree, run twice: once for timing
  (normalization cache cleared before every document, a cold parse) and once
  as the second ("verify") side: on the Phase 128/129 engine with
  ``_markdown.VERIFY_HAND_OFFS = True``, which renders every render-free
  hand-off and raises on any difference from a real ``mdformat`` render; on
  the Phase 131 engine, which has no render-free hand-off and no verify mode,
  with the render cache never cleared (warm across the whole repository), so
  the side checks that no result depends on the cache contents.

Documents: every ``.specmgr/feat/*/README.md`` and every sharded document
``docs/<type>/<lang>/<2-hex>/<file>`` (every language; the registry's suffix,
``.md`` or ``.svg``). ``svg`` is not parsed by ``models/md`` and serves as a
control: it must be identical by construction.

Per document and side: either the parse record -- the sha256 of the per-node
list ``[cls, _path, _line, len(_value), sha256(_value)]`` (the format of
``tests/test_parse_perf_golden.py``), the node count, the sha256 of the public
``model_dump`` and of the rendered body -- or the exception type and full
message for a document that fails to parse; plus the parse CPU time.

The two sides are compared byte for byte. Results: ``results/full-repo-verify.json``
and ``.md`` (``--out-dir``).

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/128-10-01-verify-all-docs.py [--old-ref 491b051d]
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_OUT_DIR = Path(".specmgr/feat/feat-286-md-parse-perf/results")
FEAT_DIR = Path(".specmgr/feat")
DOCS_DIR = Path("docs")


def _sha256(text: str) -> str:
    """The sha256 hex digest of ``text`` (UTF-8)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def _enumerate(registry: dict) -> list[dict]:
    """Every repository document: ``{type, language, path}``, sorted by path."""
    result = [{"type": "feat", "language": "en", "path": str(path)} for path in sorted(FEAT_DIR.glob("*/README.md"))]
    for name, domain in registry.items():
        if name == "feat":
            continue
        suffix = domain.suffix
        for lang_dir in sorted((DOCS_DIR / name).glob("*")):
            if not (lang_dir.is_dir() and len(lang_dir.name) == 2 and lang_dir.name.isalpha()):
                continue
            for path in sorted(lang_dir.glob(f"[0-9a-f][0-9a-f]/*{suffix}")):
                result.append({"type": name, "language": lang_dir.name, "path": str(path)})
    return sorted(result, key=lambda d: d["path"])


def worker(mode: str, out_path: str) -> None:
    """Parse every document with the engine on ``sys.path`` and write one record per document."""
    from pydantic import BaseModel

    from biz.dfch.specmgr.general.tools._domains import _DOMAINS
    from biz.dfch.specmgr.models.md import _markdown
    from biz.dfch.specmgr.models.md.markdown_str import MarkdownStr

    engine_file = _markdown.__file__
    clear = getattr(_markdown, "clear_normalization_cache", None)
    if mode == "verify" and hasattr(_markdown, "VERIFY_HAND_OFFS"):  # Phases 128/129 only (withdrawn in 131)
        _markdown.VERIFY_HAND_OFFS = True

    documents = _enumerate(_DOMAINS)
    records = []
    for doc in documents:
        text = Path(doc["path"]).read_text(encoding="utf-8")
        parse_text = _DOMAINS[doc["type"]].parse_text
        if clear is not None and mode == "time":
            clear()
        start = time.process_time()
        try:
            document = parse_text(text) if doc["language"] == "en" else parse_text(text, language=doc["language"])
        except Exception as error:  # pylint: disable=broad-exception-caught  # every failure is recorded and compared
            cpu = time.process_time() - start
            records.append({**doc, "ok": False, "error_type": type(error).__name__, "error": str(error), "cpu_s": cpu})
            continue
        cpu = time.process_time() - start
        nodes: list[list] = []
        _walk(document, nodes, BaseModel, MarkdownStr)
        body = getattr(document, "body", document)
        records.append(
            {
                **doc,
                "ok": True,
                "nodes": len(nodes),
                "nodes_sha256": _sha256(json.dumps(nodes, ensure_ascii=False, separators=(",", ":"))),
                "model_dump_sha256": _sha256(json.dumps(document.model_dump(mode="json"), sort_keys=True)),
                "render_sha256": _sha256(str(body)),
                "cpu_s": cpu,
            }
        )
    Path(out_path).write_text(
        json.dumps({"mode": mode, "engine": engine_file, "documents": records}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


# --- driver side ---------------------------------------------------------------------------------------


def _run_worker(mode: str, src_dir: Path | None, out_path: Path) -> dict:
    """Run :func:`worker` in a fresh process, with ``src_dir`` first on ``PYTHONPATH`` when given."""
    env = dict(os.environ)
    if src_dir is not None:
        env["PYTHONPATH"] = str(src_dir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    start = time.perf_counter()
    subprocess.run([sys.executable, __file__, "--worker", mode, "--worker-out", str(out_path)], check=True, env=env)
    print(f"  {mode:<7} side done in {time.perf_counter() - start:6.1f} s wall", flush=True)
    result = json.loads(out_path.read_text(encoding="utf-8"))
    return result


def _extract_src(ref: str, target: Path) -> Path:
    """Extract ``src/`` of ``ref`` into ``target`` and return the extracted ``src`` directory."""
    archive = subprocess.run(["git", "archive", ref, "src"], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="data")
    result = target / "src"
    return result


def _same(old: dict, new: dict) -> bool:
    """Whether two records of one document are byte-identical (ignoring the timing)."""
    keys = ("ok", "nodes", "nodes_sha256", "model_dump_sha256", "render_sha256", "error_type", "error")
    return all(old.get(key) == new.get(key) for key in keys)


def main() -> None:
    """Run the old, new and verify sides, compare, and write the report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--old-ref", default="491b051d", help="git ref of the pre-fix engine")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--label", default="full-repo-verify")
    parser.add_argument("--worker", choices=("time", "verify"), help=argparse.SUPPRESS)
    parser.add_argument("--worker-out", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.worker, args.worker_out)
        return

    json_path, md_path = args.out_dir / f"{args.label}.json", args.out_dir / f"{args.label}.md"
    assert not json_path.exists() and not md_path.exists(), f"results for {args.label!r} exist already"
    head = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    old_commit = subprocess.run(
        ["git", "rev-parse", args.old_ref], check=True, capture_output=True, text=True
    ).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src"], check=True, capture_output=True, text=True)
    assert not dirty.stdout.strip(), "src/ has uncommitted changes"

    with tempfile.TemporaryDirectory(prefix="feat286-verify-") as tmp:
        tmp_path = Path(tmp)
        old_src = _extract_src(old_commit, tmp_path / "old")
        print(f"old engine: {old_commit[:8]} ({old_src}); new engine: {head[:8]}", flush=True)
        old = _run_worker("time", old_src, tmp_path / "old.json")
        new = _run_worker("time", None, tmp_path / "new.json")
        verify = _run_worker("verify", None, tmp_path / "verify.json")
    assert str(old_src) in old["engine"], f"old side did not load the extracted engine: {old['engine']}"
    assert "feat-286-md-parse-perf/src" in new["engine"], f"new side loaded {new['engine']}"

    old_docs = {d["path"]: d for d in old["documents"]}
    new_docs = {d["path"]: d for d in new["documents"]}
    verify_docs = {d["path"]: d for d in verify["documents"]}
    assert old_docs.keys() == new_docs.keys() == verify_docs.keys(), "the sides enumerated different documents"

    per_type: dict[str, Counter] = defaultdict(Counter)
    cpu: dict[str, dict[str, float]] = defaultdict(lambda: {"old": 0.0, "new": 0.0})
    differences = []
    for path in sorted(old_docs):
        o, n, v = old_docs[path], new_docs[path], verify_docs[path]
        kind = o["type"] + ("" if o["language"] == "en" else f"/{o['language']}")
        counts = per_type[kind]
        counts["documents"] += 1
        counts["ok" if o["ok"] else "failing"] += 1
        same = _same(o, n)
        counts["identical" if same else "different"] += 1
        verify_same = _same(n, v)
        counts["verify_ok" if verify_same else "verify_failed"] += 1
        cpu[kind]["old"] += o["cpu_s"]
        cpu[kind]["new"] += n["cpu_s"]
        if not same or not verify_same:
            differences.append(
                {
                    "path": path,
                    "old_vs_new_identical": same,
                    "verify_identical": verify_same,
                    "old": {k: o.get(k) for k in ("ok", "nodes", "error_type", "error")},
                    "new": {k: n.get(k) for k in ("ok", "nodes", "error_type", "error")},
                    "verify": {k: v.get(k) for k in ("ok", "error_type", "error")},
                }
            )

    total_old = sum(c["old"] for c in cpu.values())
    total_new = sum(c["new"] for c in cpu.values())
    report = {
        "label": args.label,
        "old_engine": old_commit,
        "new_engine": head,
        "per_type": {k: dict(v) for k, v in sorted(per_type.items())},
        "cpu_s": {k: v for k, v in sorted(cpu.items())},
        "total_cpu_s": {"old": total_old, "new": total_new},
        "differences": differences,
        "documents": {"old": old["documents"], "new": new["documents"]},
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        f"# Full-repository verification: {args.label}",
        "",
        f"- Old engine: `{old_commit}` (pre-fix); new engine: `{head}`",
        "- Same entry point on both sides: the domain registry's `parse_text`.",
        "- The new side runs twice: cold (cache cleared per document, timed) and as the verify side "
        "(`VERIFY_HAND_OFFS` on in Phases 128/129; a warm cache never cleared in Phase 131).",
        f"- Total parse CPU time: old {total_old:.2f} s, new {total_new:.2f} s (x{total_old / total_new:.2f})",
        f"- Documents with any difference: {len(differences)}",
        "",
        "| Type | Documents | Parse OK | Failing | Identical old vs. new | Different | Verify OK | Verify failed "
        "| CPU old (s) | CPU new (s) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for kind, counts in sorted(per_type.items()):
        lines.append(
            f"| `{kind}` | {counts['documents']} | {counts['ok']} | {counts['failing']} | {counts['identical']} | "
            f"{counts['different']} | {counts['verify_ok']} | {counts['verify_failed']} | {cpu[kind]['old']:.2f} | "
            f"{cpu[kind]['new']:.2f} |"
        )
    total = Counter()
    for counts in per_type.values():
        total.update(counts)
    lines.append(
        f"| **all** | {total['documents']} | {total['ok']} | {total['failing']} | {total['identical']} | "
        f"{total['different']} | {total['verify_ok']} | {total['verify_failed']} | {total_old:.2f} | {total_new:.2f} |"
    )
    if differences:
        lines += ["", "## Differences", ""]
        lines += [
            f"- `{d['path']}`: {json.dumps({k: d[k] for k in ('old', 'new', 'verify')})[:400]}" for d in differences
        ]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:6]), flush=True)
    print(f"wrote {json_path} and {md_path}", flush=True)


if __name__ == "__main__":
    main()
