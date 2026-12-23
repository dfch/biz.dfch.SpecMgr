#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 060.100 -- embed the specmgr block into every corpus file (the files the editors must then keep)
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run the 050-110 and 050-120 scripts first.
# Effect:  For every SVG of the corpora (bin/work/corpus-synthetic/, bin/work/corpus-local/, bin/corpus/user/) writes
#          a copy with the canonical block and, where the file has no root title, an inserted root title, to
#          bin/work/embedded/<corpus>/<name>.svg (ignored by git). The source files are not changed. A file the
#          prototype rejects is listed with the reason and not written.
#          Writes bin/results/060-100-embed-block-<UTC>.log and .json.
# Usage:   bin/060-100-00-embed-block.py
"""Embed the specmgr block into every corpus file."""

import svgspike as s


def main() -> int:
    run = s.Run("060-100", "embed-block")
    files = s.corpus_files()
    if not files:
        return run.finish("FAIL no corpus file; run the 050-110 and 050-120 scripts first")
    written, rejected = [], {}
    for path in files:
        data = path.read_bytes()
        try:
            loc = s.locate(data)
            if loc.blocks:
                raise s.Unsupported('an element with id="specmgr" exists already')
            if loc.title is not None and not s.title_text(loc):
                raise s.Unsupported("empty root title (the prototype does not replace one)")
            body = data if s.title_text(loc) else s.insert_title(data, f"Spike title of {path.stem}")
            out_data = s.compose(body, s.SAMPLE_YAML)
            yaml_text, body_again = s.split(out_data)
            assert yaml_text == s.SAMPLE_YAML and body_again == body, "round trip broken"
        except s.Unsupported as exc:
            rejected[s.rel(path)] = str(exc)
            run.log(f"REJECTED {s.rel(path)}: {exc}")
            continue
        out = s.WORK / "embedded" / path.parent.name / path.name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(out_data)
        written.append(s.rel(out))
        run.log(f"embedded {s.rel(out)}")
    run.data.update(written=written, rejected=rejected)
    run.log(f"{len(written)} written, {len(rejected)} rejected")
    return run.finish(f"PASS {len(written)} written, {len(rejected)} rejected" if written else "FAIL nothing written")


if __name__ == "__main__":
    s.main_guard(main)
