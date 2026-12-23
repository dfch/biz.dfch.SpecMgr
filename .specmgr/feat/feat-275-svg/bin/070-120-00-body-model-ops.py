#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 070.120 -- play the generic tools on the body model (frontmatter block + body)
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run the 060-100 script first.
# Effect:  Read-only on the SVG files; every operation runs in memory. For every embedded file it simulates what the
#          generic tools would do if an svg document were "the block plus the body" (the body = the file without the
#          block), exactly as a markdown document is "frontmatter plus body":
#            get raw      body = split(F)[1]; the body holds no block and no "specmgr" id
#            set_status   F2 = compose(body, changed YAML); the body of F2 is byte-identical to the body of F
#            edit         one exact-match replacement inside the body (the root title text); the result composes,
#                         parses, and carries the new title; an edit can never touch the block, by construction
#            update       a different body composed with the on-disk YAML; the YAML is unchanged
#            line window  the body split in lines and re-joined is the body (offset/limit would be well defined)
#            re-adopt     every file a rewriter of Task 060.110 produced (block kept, escaped, moved or dropped) is
#                         imported again for the same document: any block in it is discarded and the stored
#                         frontmatter is written (owner decision 2026-11-28: a file an editor damaged is re-adopted)
#          This answers spike question Q4 (do the generic-tool contracts hold without svg-only exceptions).
#          Writes bin/results/070-120-body-model-ops-<UTC>.log and .json.
# Usage:   bin/070-120-00-body-model-ops.py
"""Simulate the generic tools on the body model."""

from collections import Counter

import svgspike as s

OTHER_BODY = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 4">\n<title>Replaced image</title>\n<circle r="2"/>\n</svg>\n'


def main() -> int:
    run = s.Run("070-120", "body-model-ops")
    files = sorted((s.WORK / "embedded").rglob("*.svg"))
    if not files:
        return run.finish("FAIL no embedded file; run the 060-100 script first")
    counts: Counter = Counter()
    failures: list[str] = []

    def check(name: str, ok: bool, path) -> None:
        counts[f"{name} {'ok' if ok else 'FAIL'}"] += 1
        if not ok:
            failures.append(f"{name} {s.rel(path)}")

    for path in files:
        data = path.read_bytes()
        yaml_text, body = s.split(data)
        check("get-raw: body has no block", not s.locate(body).blocks and b'id="specmgr"' not in body, path)

        changed = yaml_text.replace("status: draft", "status: review")
        after = s.compose(body, changed)
        check("set_status: body unchanged", s.split(after) == (changed, body), path)

        old_title = s.xml_escape(s.title_text(s.locate(body)))
        if body.count(old_title.encode("utf-8")) == 1:
            edited = body.replace(old_title.encode("utf-8"), b"Edited &amp; renamed")
            loc = s.locate(s.compose(edited, yaml_text))
            check("edit: new title readable", s.title_text(loc) == "Edited & renamed" and len(loc.blocks) == 1, path)
        else:
            counts["edit: skipped (title text not unique in the body, the edit tool would ask for more context)"] += 1

        updated = s.compose(OTHER_BODY, yaml_text)
        check("update: YAML kept, body replaced", s.split(updated) == (yaml_text, OTHER_BODY), path)

        lines = body.decode("utf-8").split("\n")
        check("line window: split and join is the body", "\n".join(lines).encode("utf-8") == body, path)

    # Re-adopt: whatever a tool did to the block (kept, escaped, moved, dropped), importing the file again for the
    # same document discards any block in it and writes the stored frontmatter; the result is a valid document.
    stored = s.SAMPLE_YAML.replace("status: draft", "status: final")
    for path in sorted((s.WORK / "rewritten").rglob("*.svg")):
        data = path.read_bytes()
        try:
            loc = s.locate(data)
            incoming = s.split(data)[1] if loc.blocks else data
            if not s.title_text(s.locate(incoming)):
                counts["re-adopt: refused, the tool removed the root title (the caller passes a title)"] += 1
                continue
            again = s.compose(incoming, stored)
            check("re-adopt: stored frontmatter restored", s.split(again) == (stored, incoming), path)
        except s.Unsupported as exc:
            counts[f"re-adopt: refused ({str(exc)[:60]})"] += 1

    for key, n in sorted(counts.items()):
        run.log(f"  {n:4d}  {key}")
    for line in failures[:40]:
        run.log(f"FAILURE {line}")
    run.data.update(counts=dict(counts), failures=failures, files=len(files))
    return run.finish(
        "PASS every operation holds on the body model" if not failures else f"FAIL {len(failures)} violation(s)"
    )


if __name__ == "__main__":
    s.main_guard(main)
