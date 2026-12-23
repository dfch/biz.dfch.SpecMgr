#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 060.130 -- classify what every rewriter and every editor did to the specmgr block
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run the 060-110 script (and, for editors, the 060-120 runbook) first.
# Effect:  Read-only on the SVG files. Reads bin/work/rewritten/<tool>/ and bin/corpus/user-roundtrip/<tool>/ and
#          reports per tool: how many files still parse, whether the block survived, in which form (CDATA, escaped
#          text, mixed), whether its YAML text is unchanged, whether it is still the first child of the root, and
#          whether the root title survived. This answers spike question Q1 (does the embedding format survive a save)
#          and Q2 (can a reader that takes the XML meaning recover the frontmatter in every surviving form).
#          Writes bin/results/060-130-classify-survival-<UTC>.log and .json.
# Usage:   bin/060-130-00-classify-survival.py
"""Classify the survival of the specmgr block per rewriting tool."""

from collections import Counter

import svgspike as s


def classify(data: bytes) -> dict:
    """Return the survival facts of one rewritten file."""
    try:
        loc = s.locate(data)
    except s.Unsupported as exc:
        return {"state": "unparseable", "why": str(exc)}
    if not loc.blocks:
        return {"state": "block-dropped", "title": bool(s.title_text(loc))}
    if len(loc.blocks) > 1:
        return {"state": "block-duplicated"}
    block = loc.blocks[0]
    yaml_text = s.block_yaml(block)
    same = yaml_text == s.SAMPLE_YAML
    loose = " ".join(yaml_text.split()) == " ".join(s.SAMPLE_YAML.split())
    first = block.depth == 1 and not data[loc.root_start_tag_end : block.start].strip()
    return {
        "state": "block-kept",
        "form": s.block_form(block),
        "yaml": "identical" if same else ("whitespace-changed" if loose else "CHANGED"),
        "position": "first-child" if first else f"moved(depth {block.depth})",
        "element": block.local if block.uri == s.SVG_NS else f"{{{block.uri}}}{block.local}",
        "title": bool(s.title_text(loc)),
    }


def main() -> int:
    run = s.Run("060-130", "classify-survival")
    roots = [p for p in sorted((s.WORK / "rewritten").glob("*")) if p.is_dir()]
    roots += [p for p in sorted(s.CORPUS_USER_ROUNDTRIP.glob("*")) if p.is_dir()]
    if not roots:
        return run.finish("FAIL nothing to classify; run the 060-110 script first")
    table: dict = {}
    recoverable_everywhere = True
    for root in roots:
        files = sorted(root.rglob("*.svg"))
        counts: Counter = Counter()
        for path in files:
            facts = classify(path.read_bytes())
            if facts["state"] == "block-kept":
                key = f"kept form={facts['form']} yaml={facts['yaml']} {facts['position']}"
                if not facts["title"]:
                    key += " TITLE-LOST"
                if facts["yaml"] == "CHANGED" or facts["form"] == "mixed":
                    recoverable_everywhere = False
            else:
                key = facts["state"] + (f" ({facts['why'][:50]})" if "why" in facts else "")
            counts[key] += 1
        table[root.name] = dict(counts)
        run.log(f"--- {root.name} ({len(files)} files)")
        for key, n in counts.most_common():
            run.log(f"  {n:3d}  {key}")
    run.data.update(table=table, recoverable_everywhere=recoverable_everywhere)
    run.log()
    run.log("Reading: 'kept form=cdata' = the canonical form survived; 'kept form=escaped' = the tool replaced the")
    run.log("CDATA by escaped text (a reader that requires CDATA would fail, one that reads the XML meaning succeeds);")
    run.log("'block-dropped' = the tool removed the metadata element (the file is back in the not-adopted state).")
    return run.finish("INFO see the table per tool")


if __name__ == "__main__":
    s.main_guard(main)
