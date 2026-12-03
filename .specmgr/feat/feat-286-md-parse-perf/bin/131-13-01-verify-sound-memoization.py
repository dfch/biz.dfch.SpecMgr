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

"""feat-286 Task 131.130 -- verify the sound-memoization engine against the pre-fix engine.

Inputs (all parsed through the domain registry's ``parse_text``):

- the Phase 129 mutation set and the frozen corpus (reused from ``129-13-01-verify-mutations.py``);
- the third review's documents: E1, inputs on which ``mdformat`` is not idempotent (``- ***``,
  ``- * * *``, entities ``&#13;``, ``&#x2028;``, ``&#x2029;``, a trailing no-break space, a BOM)
  inserted into the ``txt``, ``set``, ``req`` and ``feat`` examples; E2, tight list items whose
  continuation holds two or more blocks (``req`` tags, a ``tsk`` item, a ``feat`` requirement);
  E3, loose lists of paragraph-less items; and its random mutations of every packaged example
  (a block from the third review's generator inserted at top level, as a loose or tight item
  continuation, or appended to an item line; seed 7, 30 per type, plus each plain example).

Sides, each in its own fresh process: ``old`` -- the pre-fix engine (``--old-ref``, default
``491b051d``, an extract of ``src/`` first on ``PYTHONPATH``), and four sides of the new engine:
``cold`` (cache cleared before every document), ``warm`` (never cleared; every document parsed
twice in a row, both parses recorded and required equal), ``tiny`` (cache bound one character:
nothing is ever stored) and ``threads`` (eight threads parse every document concurrently, each in
its own shuffled order, sharing one cache bounded to 200,000 characters so entries are evicted
under contention; all eight records required equal). Every new side must be byte-identical to
``old``: per-node ``[cls, _path, _line, len(_value), sha256(_value)]``, ``model_dump`` and
rendered-body sha256, or the exception type and the full message.

Results: ``results/<label>.{json,md}`` (refuses to overwrite).

Usage (from the repository root)::

    uv run --frozen python .specmgr/feat/feat-286-md-parse-perf/bin/131-13-01-verify-sound-memoization.py \\
        --label mutation-verify-3
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import zlib
from collections import Counter
from pathlib import Path

BIN_DIR = Path(__file__).resolve().parent
DEFAULT_OUT_DIR = Path(".specmgr/feat/feat-286-md-parse-perf/results")
NEW_SIDES = ("cold", "warm", "tiny", "threads")
THREADS = 8
THREADS_BOUND = 200_000


def _load_phase_129() -> object:
    """The Phase 129 mutation-verification module (mutation set, corpus, record walk, ``src/`` extract)."""
    spec = importlib.util.spec_from_file_location("verify129", BIN_DIR / "129-13-01-verify-mutations.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


V129 = _load_phase_129()


# --- the third review's documents ------------------------------------------------------------------


class Gen:
    """The third review's random markdown generator (copied from its scratch ``gen3.py``)."""

    WORDS = [
        "alpha",
        "beta",
        "Grüße",
        "naïve —",
        "x<y",
        "`code`",
        "*em*",
        "_em_",
        "\\*",
        "&amp;",
        "&#x2028;",
        "&nbsp;",
        "tab\there",
        "emoji 😀",
        "𝔸stral",
        "trail  ",
        "end\\",
        "[ref][r1]",
        "[used]",
        "<https://e.x>",
        "foot[^1]",
        "a | b",
        "1986. A year",
        "* * *",
        "+ plus",
        "- dash",
        "> gt",
        "# hash",
        "~~~",
        "```x",
        "<div>",
        "<span>x</span>",
        "<!-- inline -->",
        "1) one",
        "2. two",
        "=== ",
        "---",
    ]
    HTML = [
        "<script>\nx\n</script>",
        "<!-- c -->",
        "<!--\nx\n   \ny\n-->",
        "<?php x ?>",
        "<!DOCTYPE html>",
        "<![CDATA[\nx\n]]>",
        "<div>\n  inner\n</div>",
        "<custom-tag>\n\ntext",
        "<!--\n  indented\n-->",
    ]

    def __init__(self, seed: int) -> None:
        """Create a generator with its own fixed-seed random source."""
        self.r = random.Random(seed)

    def line(self) -> str:
        """One line of random inline pieces, sometimes with a hard break."""
        r = self.r
        s = " ".join(r.choice(self.WORDS) for _ in range(r.randint(1, 4)))
        if r.random() < 0.05:
            s += r.choice(["  ", "\\"])
        return s

    def para(self) -> str:
        """One to three lines, rarely with a foreign line separator."""
        r = self.r
        ls = [self.line() for _ in range(r.randint(1, 3))]
        if r.random() < 0.02:
            ls[0] += r.choice(["\u2028", "\r", "\x85", "\x0c"]) + "x"
        return "\n".join(ls)

    def items(self, depth: int, ordered: bool) -> str:
        """A tight or loose list with multi-block and paragraph-less items."""
        r = self.r
        if ordered:
            start = r.choice([0, 1, 1, 7, 9, 95, 98, 99, 100, 999])
            n = r.choice([1, 2, 3, 10, 11]) if depth == 0 else r.randint(1, 4)
            delim = r.choice(".)")
            pad = r.random() < 0.2
            markers = [(f"{start + i:02d}" if pad else str(start + i)) + delim for i in range(n)]
        else:
            markers = [r.choice("-*+")] * r.randint(1, 4)
        tight = r.random() < 0.5
        out = []
        for mk in markers:
            ind = " " * (len(mk) + 1)
            first = "" if r.random() < 0.05 else self.para()
            kids = [self.block(depth + 1) for _ in range(r.randint(0, 3))]
            if r.random() < 0.1:
                kids.append(r.choice(["## Nested", "Setext n\n======", "### Deep"]))
            sep = "\n" if (tight and r.random() < 0.7) else "\n\n"
            content = sep.join([first] + kids) if first else ("\n".join(kids) if kids else "")
            ls = content.split("\n")
            tab = r.random() < 0.05
            body = [ls[0]] + [((("\t" if tab else ind) + line) if line else "") for line in ls[1:]]
            if body[0]:
                out.append(f"{mk} " + "\n".join(body).rstrip(" "))
            else:
                out.append(mk + ("\n" + "\n".join(body[1:]) if len(body) > 1 else ""))
        return ("\n" if tight else "\n\n").join(out)

    def block(self, depth: int) -> str:
        """One random block."""
        r = self.r
        k = r.randint(0, 22 if depth < 2 else 14)
        if k <= 1:
            return self.para()
        if k == 2:
            body = r.choice(["a\n   \nb", "x\n\n\ny", "\tz\n  w", "<div>", "   lead", " ", "", "[x]: /u", "- a\n* b"])
            f = r.choice(["```", "~~~", "````"])
            return f"{f}{r.choice(['', 'python'])}\n{body}\n{f}"
        if k == 3:
            return r.choice(self.HTML)
        if k == 4:
            inner = r.choice([self.para(), "- a\n- b", "1. x\n2. y", "```\ncode\n```", "> nested\n> > deeper", "# qh"])
            return "\n".join("> " + line if line else ">" for line in inner.split("\n"))
        if k == 5:
            return r.choice(["---", "***", "___", "* * *", "- - -"])
        if k == 6:
            return f"Setext {self.line()}\n{r.choice(['===', '---'])}"
        if k == 7:
            return "| a | b |\n| - | - |\n| 1 | 2 |"
        if k == 8:
            return "#" * r.randint(1, 6) + " H " + r.choice(self.WORDS)
        if k == 9:
            return "    indented code\n      more"
        if k == 10:
            return r.choice(["[r1]: https://example.com/a", "[used]: /u 'title'", "[unused]: /v", "[r1]:\n  /multi"])
        if k == 11:
            return r.choice(["[^1]: footnote text", "1986\\. A year", "\\- not a list", "lazy\ncontinuation"])
        if k == 12:
            return "\n".join(f"{i}. it" for i in range(r.choice([95, 98, 99]), 102))
        if k == 13:
            return r.choice(["-", "1.", "*"])
        if k == 14:
            return "\ufeffBOM para" if r.random() < 0.3 else "&copy; &#169; entity"
        if k in (15, 16):
            return self.items(depth, r.random() < 0.5) + "\n\n" + self.items(depth, r.random() < 0.5)
        return self.items(depth, r.random() < 0.5)


def _indent(block: str, width: int) -> str:
    """``block`` with every non-empty line indented by ``width`` spaces."""
    return "\n".join((" " * width + line) if line else "" for line in block.split("\n"))


def _random_mutations(text: str, gen: Gen, r: random.Random, count: int) -> list[tuple[str, str]]:
    """The third review's random mutations of one example (its scratch ``cases_mut.py``)."""
    lines = text.split("\n")
    out = []
    h2 = [i for i, line in enumerate(lines) if line.startswith("## ")]
    items = [i for i, line in enumerate(lines) if re.match(r"^(- |\d+\. )", line)]
    for _ in range(count):
        block = gen.block(1)
        mode = r.choice(["top", "loose-note", "tight-note", "replace-item-line"])
        new = list(lines)
        if mode == "top" and len(h2) > 1:
            i = r.choice(h2[1:])
            new[i:i] = [block, ""]
        elif items:
            i = r.choice(items)
            width = len(re.match(r"^(- |\d+\. )", new[i]).group(1))
            if mode == "loose-note":
                new[i + 1 : i + 1] = ["", _indent(block, width), ""]
            elif mode == "tight-note":
                new[i + 1 : i + 1] = [_indent(block, width)]
            else:
                new[i] = new[i] + " " + gen.line()
        else:
            continue
        out.append((mode, "\n".join(new)))
    return out


def review3() -> list[tuple[str, str, str]]:
    """``(name, type, text)`` for the third review's E1, E2, E3 documents and its random mutations."""
    ex = V129._example
    txt, set_, req, feat, tsk = (ex(t) for t in ("txt", "set", "req", "feat", "tsk"))
    result = []
    non_idempotent = {
        "list-hr": "- ***\n",
        "list-hr2": "- * * *\n",
        "entity-cr": "Text with &#13; cr\n",
        "quote-ls": "> a &#x2028; b\n",
        "heading-ls-entity": "### H &#x2028;\n",
        "para-ls-entity": "para &#x2029; more\n",
        "nbsp": "text\u00a0\n",
        "bom": "\ufeffBOM para\n",
    }
    i = txt.index("\n## ", txt.index("\n# ") + 1)
    j = feat.index("\n### Design Notes")
    for key, value in non_idempotent.items():
        result.append((f"r3-e1-txt-{key}", "txt", txt[:i] + "\n\n" + value + txt[i:]))
        result.append(
            (
                f"r3-e1-set-desc-{key}",
                "set",
                V129._replace(set_, "### Why this grouping\n", value + "\n### Why this grouping\n"),
            )
        )
        result.append(
            (
                f"r3-e1-req-desc-{key}",
                "req",
                V129._replace(req, "## Description\n\n", "## Description\n\n" + value + "\n"),
            )
        )
        result.append((f"r3-e1-feat-design-{key}", "feat", feat[:j] + "\n\n" + value + feat[j:]))
    tight = {
        "list-fence": "  - sub\n  ```\n  x\n  ```\n",
        "fence-para": "  ```\n  x\n  ```\n  after\n",
        "heading-para": "  # H\n  after\n",
        "quote-list": "  > q\n  - b\n",
        "list-hr": "  - b\n  ---\n",
        "list-ordered": "  - b\n  1. c\n",
        "comment-para": "  <!-- c -->\n  after\n",
        "fence-fence": "  ```\n  x\n  ```\n  ```\n  y\n  ```\n",
    }
    k = tsk.index("- [ ] ")
    k = tsk.index("\n", k) + 1
    m = feat.index("- REQ-001")
    m = feat.index("\n", m) + 1
    for key, value in tight.items():
        result.append(
            (
                f"r3-e2-req-tags-{key}",
                "req",
                V129._replace(req, "- Combustion Engines\n", "- Combustion Engines\n" + value),
            )
        )
        result.append((f"r3-e2-tsk-item-{key}", "tsk", tsk[:k] + value + tsk[k:]))
        result.append((f"r3-e2-feat-req-{key}", "feat", feat[:m] + value + feat[m:]))
    finding = "- The 1-second budget was met with margin under nominal load.\n"
    result += [
        ("r3-e3-req-tags-headingitems", "req", V129._replace(req, "- Vehicles\n", "- Vehicles\n\n- # h\n- # g\n")),
        (
            "r3-e3-req-tags-fenceitems",
            "req",
            V129._replace(req, "- Vehicles\n", "- Vehicles\n\n- ```\n  x\n  ```\n- ```\n  y\n  ```\n"),
        ),
        ("r3-e3-txt-findings-headingitems", "txt", V129._replace(txt, finding, finding + "\n- # h\n- # g\n")),
        (
            "r3-e3-set-desc-headingitems",
            "set",
            V129._replace(set_, "### Why this grouping\n", "- a\n\n- # h\n- # g\n\n### Why this grouping\n"),
        ),
    ]
    r = random.Random(7)
    for doc_type in V129.MARKDOWN_TYPES:
        gen = Gen(zlib.crc32(doc_type.encode()) % 1000 + r.randint(0, 10**6))
        for n, (mode, text) in enumerate(_random_mutations(ex(doc_type), gen, r, 30)):
            result.append((f"r3-mut-{doc_type}-{n}-{mode}", doc_type, text))
    return result


# --- worker side: runs inside the engine under test --------------------------------------------------


def _record(parse_text, text: str) -> dict:
    """The comparable record of one parse (the ``129-13-01`` format)."""
    from pydantic import BaseModel

    from biz.dfch.specmgr.models.md.markdown_str import MarkdownStr

    try:
        document = parse_text(text)
    except Exception as error:  # pylint: disable=broad-exception-caught  # every failure is recorded and compared
        return {"ok": False, "error_type": type(error).__name__, "error": str(error)}
    nodes: list[list] = []
    V129._walk(document, nodes, BaseModel, MarkdownStr)
    return {
        "ok": True,
        "nodes": len(nodes),
        "nodes_sha256": V129._sha256(json.dumps(nodes, ensure_ascii=False, separators=(",", ":"))),
        "model_dump_sha256": V129._sha256(json.dumps(document.model_dump(mode="json"), sort_keys=True)),
        "render_sha256": V129._sha256(str(getattr(document, "body", document))),
    }


def worker(side: str, in_path: str, out_path: str) -> None:
    """Parse every input document on one side and write one record per document."""
    from biz.dfch.specmgr.general.tools._domains import _DOMAINS
    from biz.dfch.specmgr.models.md import _markdown

    documents = json.loads(Path(in_path).read_text(encoding="utf-8"))
    clear = getattr(_markdown, "clear_normalization_cache", None)
    records: dict = {}
    if side in ("old", "cold", "tiny"):
        if side == "tiny":
            _markdown._render_cache.max_chars = 1  # pylint: disable=protected-access
        for name, doc_type, text in documents:
            if clear is not None and side != "tiny":
                clear()
            records[name] = _record(_DOMAINS[doc_type].parse_text, text)
        if side == "tiny":
            assert _markdown._render_cache.chars == 0  # pylint: disable=protected-access
    elif side == "warm":
        for name, doc_type, text in documents:
            first = _record(_DOMAINS[doc_type].parse_text, text)
            second = _record(_DOMAINS[doc_type].parse_text, text)
            records[name] = first if first == second else {"ok": None, "warm_first": first, "warm_second": second}
    else:
        _markdown._render_cache.max_chars = THREADS_BOUND  # pylint: disable=protected-access
        per_thread: dict[int, dict] = {}

        def work(seed: int) -> None:
            order = list(documents)
            random.Random(seed).shuffle(order)
            per_thread[seed] = {name: _record(_DOMAINS[t].parse_text, text) for name, t, text in order}

        threads = [threading.Thread(target=work, args=(seed,)) for seed in range(THREADS)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert len(per_thread) == THREADS, "a thread failed"
        for name, _, _ in documents:
            values = [per_thread[seed][name] for seed in range(THREADS)]
            records[name] = values[0] if all(v == values[0] for v in values) else {"ok": None, "threads": values}
    Path(out_path).write_text(
        json.dumps({"side": side, "engine": _markdown.__file__, "documents": records}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


# --- driver side ---------------------------------------------------------------------------------------


def _run_worker(side: str, src_dir: Path | None, in_path: Path, out_path: Path) -> dict:
    """Run :func:`worker` in a fresh process, with ``src_dir`` first on ``PYTHONPATH`` when given."""
    env = dict(os.environ)
    if src_dir is not None:
        env["PYTHONPATH"] = str(src_dir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    subprocess.run([sys.executable, __file__, "--worker", side, str(in_path), str(out_path)], check=True, env=env)
    return json.loads(out_path.read_text(encoding="utf-8"))


def main() -> None:
    """Run the old side and the four new sides, compare, and write the report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--old-ref", default="491b051d", help="git ref of the pre-fix engine")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--label", default="mutation-verify-3")
    parser.add_argument("--worker", choices=("old", *NEW_SIDES), help=argparse.SUPPRESS)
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

    documents = (
        [("mutation", *case) for case in V129.mutations()]
        + [("review3", *case) for case in review3()]
        + [("corpus", *case) for case in V129.corpus()]
    )
    names = [d[1] for d in documents]
    assert len(names) == len(set(names)), "duplicate document names"
    with tempfile.TemporaryDirectory(prefix="feat286-verify3-") as tmp:
        tmp_path = Path(tmp)
        in_path = tmp_path / "documents.json"
        in_path.write_text(json.dumps([d[1:] for d in documents], ensure_ascii=False), encoding="utf-8")
        old_src = V129._extract_src(old_commit, tmp_path / "old")
        old = _run_worker("old", old_src, in_path, tmp_path / "old.json")
        new = {side: _run_worker(side, None, in_path, tmp_path / f"{side}.json") for side in NEW_SIDES}
    assert str(old_src) in old["engine"], f"old side did not load the extracted engine: {old['engine']}"
    for side in NEW_SIDES:
        assert "feat-286-md-parse-perf/src" in new[side]["engine"], f"{side} side loaded {new[side]['engine']}"

    counts: dict[str, Counter] = {"mutation": Counter(), "review3": Counter(), "corpus": Counter()}
    differences = []
    for group, name, doc_type, _ in documents:
        o = old["documents"][name]
        c = counts[group]
        c["documents"] += 1
        c["ok" if o["ok"] else "failing"] += 1
        differing = [side for side in NEW_SIDES if new[side]["documents"][name] != o]
        c["identical" if not differing else "different"] += 1
        for side in differing:
            c[f"different_{side}"] += 1
        if differing:
            differences.append(
                {"name": name, "type": doc_type, "sides": differing, "old": o}
                | {side: new[side]["documents"][name] for side in differing}
            )

    report = {
        "label": args.label,
        "old_engine": old_commit,
        "new_engine": head,
        "sides": ["old", *NEW_SIDES],
        "counts": {k: dict(v) for k, v in counts.items()},
        "differences": differences,
        "documents": {name: {"type": t, "group": g, "old": old["documents"][name]} for g, name, t, _ in documents},
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        f"# Sound-memoization verification: {args.label}",
        "",
        f"- Old engine: `{old_commit}` (pre-fix); new engine: `{head}`, four sides: cold (cache cleared per "
        f"document), warm (never cleared, every document parsed twice), tiny (bound of one character, nothing "
        f"stored), threads ({THREADS} threads, shared cache bounded to {THREADS_BOUND:,} characters).",
        "- Same entry point on all sides: the domain registry's `parse_text`.",
        f"- Documents with any difference on any side: {len(differences)}",
        "",
        "| Group | Documents | Parse OK | Failing (same error required) | Identical on all 4 sides | Different |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for group, c in counts.items():
        lines.append(
            f"| {group} | {c['documents']} | {c['ok']} | {c['failing']} | {c['identical']} | {c['different']} |"
        )
    total = sum(counts.values(), Counter())
    lines.append(
        f"| **all** | **{total['documents']}** | **{total['ok']}** | **{total['failing']}** | "
        f"**{total['identical']}** | **{total['different']}** |"
    )
    if differences:
        lines += ["", "## Differences", ""]
        lines += [f"- `{d['name']}` ({', '.join(d['sides'])}): {json.dumps(d)[:600]}" for d in differences]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), flush=True)
    print(f"wrote {json_path} and {md_path}", flush=True)


if __name__ == "__main__":
    main()
