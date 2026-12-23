#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 070.110 -- prove the round-trip property of split() and compose() over the whole corpus
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run the 050-110, 050-120, 060-100 and 060-110 scripts first.
# Effect:  Read-only on the SVG files. Checks three properties that would replace the byte-level splice rules of the
#          plan (REQ-003, REQ-004, REQ-010):
#            P1  for every body B without a block:  split(compose(B, Y)) == (Y, B)            (bytes, exact)
#            P2  for every file F with one block (also one a tool rewrote or moved):
#                (Y, B) = split(F);  F2 = compose(B, Y);  split(F2) == (Y, B)                 (one write normalizes)
#            P3  for every such F: the canonical XML of F and of F2, both without the block, are equal
#                (a write changes nothing but the block)
#          A file the prototype rejects is counted with its reason; a rejection is a result, not a failure. A property
#          that does not hold is a failure and is listed with the file. This answers spike question Q3.
#          Writes bin/results/070-110-roundtrip-property-<UTC>.log and .json.
# Usage:   bin/070-110-00-roundtrip-property.py
"""Check the split/compose round-trip properties over the corpus."""

import io
import xml.etree.ElementTree as ET
from collections import Counter

import svgspike as s


def canonical_without_block(data: bytes) -> str:
    """Return the canonical XML (C14N 2.0) of `data` with every id="specmgr" element removed."""
    root = ET.fromstring(data)
    for parent in root.iter():
        for child in list(parent):
            if child.get("id") == s.BLOCK_ID:
                tail = child.tail or ""
                index = list(parent).index(child)
                if index:
                    parent[index - 1].tail = (parent[index - 1].tail or "") + tail
                else:
                    parent.text = (parent.text or "") + tail
                parent.remove(child)
    out = io.StringIO()
    ET.canonicalize(ET.tostring(root, encoding="unicode"), out=out, strip_text=True)
    return out.getvalue()


def main() -> int:
    run = s.Run("070-110", "roundtrip-property")
    bodies = s.corpus_files()
    with_block = sorted((s.WORK / "embedded").rglob("*.svg")) + sorted((s.WORK / "rewritten").rglob("*.svg"))
    with_block += sorted(s.CORPUS_USER_ROUNDTRIP.rglob("*.svg"))
    if not bodies:
        return run.finish("FAIL no corpus file; run the 050-110 and 050-120 scripts first")
    counts: Counter = Counter()
    rejected: Counter = Counter()
    failures: list[str] = []

    for path in bodies:
        body = path.read_bytes()
        try:
            composed = s.compose(body, s.SAMPLE_YAML)
            counts["P1 ok" if s.split(composed) == (s.SAMPLE_YAML, body) else "P1 FAIL"] += 1
            if s.split(composed) != (s.SAMPLE_YAML, body):
                failures.append(f"P1 {s.rel(path)}")
        except s.Unsupported as exc:
            rejected[f"P1 rejected: {str(exc)[:70]}"] += 1

    for path in with_block:
        data = path.read_bytes()
        try:
            yaml_text, body = s.split(data)
            again = s.compose(body, yaml_text)
            ok2 = s.split(again) == (yaml_text, body)
            counts["P2 ok" if ok2 else "P2 FAIL"] += 1
            if not ok2:
                failures.append(f"P2 {s.rel(path)}")
            ok3 = canonical_without_block(data) == canonical_without_block(again)
            counts["P3 ok" if ok3 else "P3 FAIL"] += 1
            if not ok3:
                failures.append(f"P3 {s.rel(path)}")
            counts["P2 block already canonical" if again == data else "P2 block normalized by the write"] += 1
        except s.Unsupported as exc:
            rejected[f"P2/P3 rejected: {str(exc)[:70]}"] += 1

    run.log(f"P1 over {len(bodies)} bodies, P2/P3 over {len(with_block)} files with a block")
    for key, n in sorted(counts.items()):
        run.log(f"  {n:4d}  {key}")
    run.log("--- rejected inputs (a result, not a failure)")
    for key, n in rejected.most_common():
        run.log(f"  {n:4d}  {key}")
    for line in failures[:40]:
        run.log(f"FAILURE {line}")
    run.data.update(counts=dict(counts), rejected=dict(rejected), failures=failures)
    return run.finish(
        "PASS the properties hold for every accepted input" if not failures else f"FAIL {len(failures)} violation(s)"
    )


if __name__ == "__main__":
    s.main_guard(main)
