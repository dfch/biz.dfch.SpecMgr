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

"""feat-286 Task 100.110 -- build the frozen parse-performance benchmark corpus.

Writes renamed, id-neutralized copies of selected specmgr documents to
``tests/fixtures/parse-perf/`` as ``<type>-<size-class>-<n>.mdtxt`` and records
them in ``tests/fixtures/parse-perf/MANIFEST.json`` (see the plan's Design
Notes "Corpus rules" and "Node counts").

Selection, per whole-body type:

- types with repository documents (``docs/<type>/en/`` or, for ``feat``, the
  feature READMEs): the smallest (``s``), median (``m``), p90 (``p90``) and
  largest (``l``) document by byte size, duplicates dropped;
- types without repository documents (``uc``, ``prb``, ``rsk``, ``vcr``,
  ``set``): the packaged example (``example``) plus a synthetic series
  (``n0025``, ``n0050``, ...): the example grown by N units (``--synthetic-counts``)
  by a deterministic, type-specific generator that keeps the document valid.
  The series is sized by unit count, not bytes: parse time grows roughly
  quadratically with the number of list items, so a byte-sized synthetic of a
  realistic document size would take tens of minutes to parse.

Every fixture gets a sentinel frontmatter ``id`` and is fully parsed once with
the domain's own ``parse_<d>``; a fixture that does not parse aborts the build.

Fixtures are immutable: an existing manifest entry is never rebuilt, its file
is never overwritten, and new entries continue the sentinel counter. Use
``--dry-run`` to see the selection without writing.

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/100-11-01-build-corpus.py [--dry-run]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import frontmatter
from markdown_it import MarkdownIt
from pydantic import BaseModel

OUT_DIR = Path("tests/fixtures/parse-perf")
MANIFEST = OUT_DIR / "MANIFEST.json"
DOCS_DIR = Path("docs")
FEAT_DIR = Path(".specmgr/feat")
DATA_DIR = Path("src/biz/dfch/specmgr")

#: Sentinel UUID prefix: version nibble 4, variant 8, "286" for the issue number.
SENTINEL_UUID_PREFIX = "00000000-0000-4000-8286-"

#: Every whole-body type, in the canonical registry order.
TYPES = ("req", "uc", "tsk", "qa", "prb", "gol", "rsk", "dec", "sop", "feat", "vcr", "sysrs", "txt", "set")

#: Types without repository documents: measured via packaged example + synthetic variant.
EXAMPLE_TYPES = ("uc", "prb", "rsk", "vcr", "set")


@dataclass
class Candidate:
    """One fixture to build."""

    name: str
    doc_type: str
    size_class: str
    source_path: str
    text: str
    generator: str | None = None


def _parse_fn(doc_type: str) -> Callable[[str], BaseModel]:
    """Return the domain's own full-document parse function."""
    # Imported lazily: importing a domain package registers its MCP surface.
    from biz.dfch.specmgr.dec.models.v1 import parse_dec
    from biz.dfch.specmgr.feat.models.v1 import parse_feat
    from biz.dfch.specmgr.gol.models.v1 import parse_gol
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


def _repo_documents(doc_type: str) -> list[Path]:
    """Return the type's EN repository documents, smallest first."""
    if doc_type == "feat":
        paths = list(FEAT_DIR.glob("*/README.md"))
    else:
        paths = list((DOCS_DIR / doc_type / "en").glob("*/*.md"))
    result = sorted(paths, key=lambda p: (p.stat().st_size, str(p)))
    return result


def _size_samples(paths: list[Path]) -> list[tuple[str, Path]]:
    """Pick smallest/median/p90/largest; a document picked twice keeps the later (larger) label."""
    count = len(paths)
    picks = [("s", 0), ("m", count // 2), ("p90", int(count * 0.9)), ("l", count - 1)]
    labels: dict[Path, str] = {}
    for label, index in picks:
        labels[paths[index]] = label  # dict keeps first-insertion order, value is overwritten
    result = [(label, path) for path, label in labels.items()]
    return result


# --- synthetic generators: each appends `count` valid units to an example ---------------------


def _insert_after_heading(text: str, heading: str, block: str) -> str:
    """Insert ``block`` directly after ``heading``'s line and its blank separator line."""
    marker = f"\n{heading}\n\n"
    assert text.count(marker) == 1, f"heading {heading!r} not found exactly once"
    result = text.replace(marker, marker + block, 1)
    return result


def _grow_uc(text: str, count: int) -> str:
    """Prepend tight bullets to ``## Open Issues``."""
    block = "".join(
        f"- Synthetic open issue {i:04d}: what happens when condition {i:04d} occurs?\n" for i in range(count)
    )
    return _insert_after_heading(text, "## Open Issues", block)


def _grow_prb(text: str, count: int) -> str:
    """Prepend tight bullets to ``## References``."""
    block = "".join(
        f"- `synthetic_reference_{i:04d}.md`: synthetic reference document {i:04d}.\n" for i in range(count)
    )
    return _insert_after_heading(text, "## References", block)


def _grow_rsk(text: str, count: int) -> str:
    """Prepend loose bullets to ``## Tags`` (the section is a loose list)."""
    block = "".join(f"- synthetic tag {i:04d}\n\n" for i in range(count))
    return _insert_after_heading(text, "## Tags", block)


def _grow_vcr(text: str, count: int) -> str:
    """Append older ``## Updates`` entries (the section is last; newest-first order is kept)."""
    assert text.rstrip().splitlines()[-1].strip(), "unexpected trailing layout"
    newest = datetime(2026, 8, 31, 7, 0, 0)  # older than the example's own single entry
    entries = []
    for i in range(count):
        stamp = (newest - timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M:%S")
        entries.append(
            f"\n### {stamp}.000+02:00 - Synthetic update {i:04d}\n\n"
            f"Synthetic update entry {i:04d}, added to grow the document for the parse benchmark.\n"
        )
    result = text.rstrip("\n") + "\n" + "".join(entries)
    return result


def _grow_set(text: str, count: int) -> str:
    """Prepend loose ``## Items`` bullets with unique sentinel ids and a notes paragraph."""
    block = "".join(
        f"- REQ {SENTINEL_UUID_PREFIX}1{i:011x}: Synthetic Requirement {i:04d}\n\n"
        f"  Synthetic notes paragraph for item {i:04d}.\n\n"
        for i in range(count)
    )
    return _insert_after_heading(text, "## Items", block)


GROWERS: dict[str, tuple[Callable[[str, int], str], str]] = {
    "uc": (_grow_uc, "packaged example + N tight bullets prepended to '## Open Issues'"),
    "prb": (_grow_prb, "packaged example + N tight bullets prepended to '## References'"),
    "rsk": (_grow_rsk, "packaged example + N loose bullets prepended to '## Tags'"),
    "vcr": (_grow_vcr, "packaged example + N older '### <ts> - ...' entries appended to '## Updates'"),
    "set": (_grow_set, "packaged example + N loose REQ bullets with notes prepended to '## Items'"),
}


def _grow(doc_type: str, text: str, count: int) -> tuple[str, str]:
    """Grow ``text`` by ``count`` synthetic units and return it with the generator description."""
    grower, description = GROWERS[doc_type]
    result = grower(text, count)
    return result, f"{description}; N={count}"


# --- id neutralization, node counts ------------------------------------------------------------


def _sentinel(doc_type: str, size_class: str, counter: int) -> str:
    """Return the sentinel frontmatter id for a fixture."""
    if doc_type == "feat":
        return f"feat-0-perf-{size_class}-{counter}"
    return f"{SENTINEL_UUID_PREFIX}{counter:012x}"


def _replace_id(text: str, sentinel: str) -> str:
    """Replace the frontmatter ``id`` value (only inside the leading frontmatter block)."""
    match = re.match(r"\A---\n(.*?\n)---\n", text, flags=re.DOTALL)
    assert match, "document has no leading frontmatter block"
    block, count = re.subn(r"(?m)^id:.*$", f"id: {sentinel}", match.group(1), count=1)
    assert count == 1, "frontmatter has no id line"
    result = f"---\n{block}---\n" + text[match.end() :]
    return result


def _count_model_nodes(value: object) -> int:
    """Count pydantic model instances in a parsed document tree."""
    result = 0
    if isinstance(value, BaseModel):
        result += 1
        for name in type(value).model_fields:
            result += _count_model_nodes(getattr(value, name))
    elif isinstance(value, (list, tuple)):
        result += sum(_count_model_nodes(item) for item in value)
    elif isinstance(value, dict):
        result += sum(_count_model_nodes(item) for item in value.values())
    return result


def _count_md_block_tokens(text: str) -> int:
    """Count markdown-it block tokens (opening + self-contained) of the frontmatter-stripped body."""
    body = frontmatter.loads(text).content
    tokens = MarkdownIt("commonmark").parse(body)
    result = sum(1 for token in tokens if token.nesting >= 0)
    return result


# --- main ---------------------------------------------------------------------------------------


def _git(*args: str) -> str:
    """Run a git command and return its stripped stdout."""
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def _candidates(synthetic_counts: list[int]) -> list[Candidate]:
    """Return every fixture candidate, in type-registry order."""
    result = []
    for doc_type in TYPES:
        if doc_type in EXAMPLE_TYPES:
            source = DATA_DIR / doc_type / "data" / f"{doc_type}_example.md"
            text = source.read_text(encoding="utf-8")
            result.append(Candidate(f"{doc_type}-example-1", doc_type, "example", str(source), text))
            for count in synthetic_counts:
                grown, description = _grow(doc_type, text, count)
                label = f"n{count:04d}"
                result.append(Candidate(f"{doc_type}-{label}-1", doc_type, label, str(source), grown, description))
            continue
        paths = _repo_documents(doc_type)
        assert paths, f"no repository documents for {doc_type}"
        for label, path in _size_samples(paths):
            text = path.read_text(encoding="utf-8")
            result.append(Candidate(f"{doc_type}-{label}-1", doc_type, label, str(path), text))
    return result


def main() -> None:
    """Select, neutralize, parse and write the fixtures, then update the manifest."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--synthetic-counts",
        default="25,50,100,200",
        help="comma-separated synthetic unit counts, one fixture each (default: 25,50,100,200)",
    )
    parser.add_argument("--dry-run", action="store_true", help="print the selection, write nothing")
    args = parser.parse_args()

    assert Path(".git").exists() or Path("pyproject.toml").exists(), "run from the repository root"
    commit = _git("rev-parse", "HEAD")
    manifest: list[dict] = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else []
    known = {entry["name"] for entry in manifest}
    counter = max((entry["counter"] for entry in manifest), default=0)

    counts = [int(value) for value in args.synthetic_counts.split(",")]
    for candidate in _candidates(counts):
        if candidate.name in known:
            print(f"keep   {candidate.name} (already in manifest)")
            continue
        out_path = OUT_DIR / f"{candidate.name}.mdtxt"
        assert not out_path.exists(), f"{out_path} exists but is not in the manifest -- refusing to overwrite"
        dirty = _git("status", "--porcelain", "--", candidate.source_path)
        assert not dirty, f"source {candidate.source_path} has uncommitted changes -- commit it first"
        counter += 1
        sentinel = _sentinel(candidate.doc_type, candidate.size_class, counter)
        text = _replace_id(candidate.text, sentinel)
        if args.dry_run:
            print(f"select {candidate.name:<22} {len(text.encode()):>8} B  <- {candidate.source_path}")
            continue
        start = time.perf_counter()
        model = _parse_fn(candidate.doc_type)(text)
        elapsed = time.perf_counter() - start
        data = text.encode("utf-8")
        entry = {
            "name": candidate.name,
            "file": out_path.name,
            "type": candidate.doc_type,
            "size_class": candidate.size_class,
            "source_path": candidate.source_path,
            "source_commit": commit,
            "generator": candidate.generator,
            "counter": counter,
            "sentinel_id": sentinel,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "lines": text.count("\n"),
            "md_block_tokens": _count_md_block_tokens(text),
            "model_nodes": _count_model_nodes(model),
        }
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
        manifest.append(entry)
        MANIFEST.write_text(json.dumps(sorted(manifest, key=lambda e: e["name"]), indent=2) + "\n", encoding="utf-8")
        print(
            f"wrote  {candidate.name:<22} {entry['bytes']:>8} B {entry['md_block_tokens']:>6} tok "
            f"{entry['model_nodes']:>6} nodes  (parse {elapsed:7.1f} s)",
            flush=True,
        )


if __name__ == "__main__":
    sys.exit(main())
