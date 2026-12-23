#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 070.100 -- census of the input forms in the corpus (what real files look like)
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run the 050-110 and 050-120 scripts first; add files to bin/corpus/user/ for a real answer.
# Effect:  Read-only. For every corpus file reports the forms the plan has to accept, handle or reject: DOCTYPE,
#          non-UTF-8, BOM, CRLF, XML declaration, prefixed root, self-closing root, root title present / empty / with
#          child markup, root desc, other metadata elements, foreignObject, size. Counts are given per corpus, so the
#          synthetic files (one per form, by construction) do not hide what the real files do. This answers spike
#          question Q6 (which unsupported forms occur in practice) and Q7 (how often a root title is missing).
#          Writes bin/results/070-100-census-<UTC>.log and .json.
# Usage:   bin/070-100-00-census.py
"""Count the input forms of the corpus."""

from collections import Counter, defaultdict

import svgspike as s


def facts(data: bytes) -> list[str]:
    """Return the form labels of one file."""
    out = []
    if data.startswith(b"\xef\xbb\xbf"):
        out.append("bom")
    if b"\r\n" in data:
        out.append("crlf")
    if data.lstrip(b"\xef\xbb\xbf").startswith(b"<?xml"):
        out.append("xml-declaration")
    reason = s.precheck(data)
    if reason:
        return [*out, f"REJECTED-PRECHECK: {reason}"]
    try:
        loc = s.locate(data)
    except s.Unsupported as exc:
        return [*out, f"REJECTED-PARSE: {str(exc)[:60]}"]
    out.append("root-prefixed" if loc.root_prefix else "root-unprefixed")
    if loc.root_self_closing:
        out.append("root-self-closing")
    if loc.title is None:
        out.append("title-missing")
    elif not s.title_text(loc):
        out.append("title-empty")
    else:
        out.append("title-present")
        if loc.title.child_elements or loc.title.comments:
            out.append("title-with-child-markup")
    if loc.desc is not None:
        out.append("desc-present")
    if loc.blocks:
        out.append("id-specmgr-already-used")
    text = data.decode("utf-8")
    for label, needle in (
        ("has-metadata", "<metadata"),
        ("has-foreignObject", "<foreignObject"),
        ("has-style-element", "<style"),
        ("has-script", "<script"),
        ("has-data-uri", "data:"),
    ):
        if needle in text:
            out.append(label)
    out.append("size<=64KiB" if len(data) <= 65536 else ("size<=1MiB" if len(data) <= 1048576 else "size>1MiB"))
    return out


def main() -> int:
    run = s.Run("070-100", "census")
    files = s.corpus_files()
    if not files:
        return run.finish("FAIL no corpus file; run the 050-110 and 050-120 scripts first")
    per_corpus: dict = defaultdict(Counter)
    totals: Counter = Counter()
    for path in files:
        corpus = path.relative_to(s.BIN).parts[1] if path.is_relative_to(s.WORK) else "corpus-user"
        totals[corpus] += 1
        for label in facts(path.read_bytes()):
            per_corpus[corpus][label] += 1
    for corpus in sorted(per_corpus):
        run.log(f"--- {corpus} ({totals[corpus]} files)")
        for label, n in sorted(per_corpus[corpus].items()):
            run.log(f"  {n:3d}  {label}")
    run.data.update(totals=dict(totals), per_corpus={k: dict(v) for k, v in per_corpus.items()})
    if "corpus-generated" not in per_corpus:
        run.log()
        run.log("NOTE: no generated file. Run bin/050-125-00-generate-c4-plantuml-corpus.sh: the counts above come")
        run.log("      from synthetic and repository files only and say little about real exports.")
    return run.finish("INFO see the counts per corpus")


if __name__ == "__main__":
    s.main_guard(main)
