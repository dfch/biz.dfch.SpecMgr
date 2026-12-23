#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 090.100 -- collect the newest result of every spike script into one summary
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run after the scripts of Phases 050 to 080.
# Effect:  Read-only on the results. Reads the newest bin/results/<task>-*.json of every spike task and writes
#          bin/results/090-100-summary-<UTC>.md: one section per spike question (Q1 to Q7) with the measured facts and
#          the tasks that have not run yet. It states facts only; the decisions are taken by the owner in Task 090.110.
#          Also writes bin/results/090-100-summary-<UTC>.log and .json.
# Usage:   bin/090-100-00-summary.py
"""Summarize the spike results per question."""

import svgspike as s

QUESTIONS = [
    ("Q1", "Does the embedding format survive a save by other tools?", ["060-130"]),
    ("Q2", "Can a reader that takes the XML meaning recover the frontmatter in every surviving form?", ["060-130"]),
    ("Q3", "Do split() and compose() round-trip, with a write changing nothing but the block?", ["070-110"]),
    ("Q4", "Do the generic-tool contracts hold on the body model without svg-only exceptions?", ["070-120"]),
    ("Q5", "Does a closed allowlist stop every known attack, and which real files does it refuse?", ["080-110"]),
    ("Q6", "Which input forms the prototype rejects occur in real files?", ["070-100", "060-100"]),
    ("Q7", "How often is a root title missing in real files?", ["070-100"]),
]


def facts(task: str, data: dict) -> list[str]:
    """Return the fact lines of one task result."""
    lines = [f"- Task {task.replace('-', '.')} ran {data['utc']}: `RESULT: {data['result']}`"]
    if task == "060-130":
        for tool, counts in sorted(data["table"].items()):
            lines.append(
                f"  - {tool}: " + "; ".join(f"{n} x {key}" for key, n in sorted(counts.items(), key=lambda kv: -kv[1]))
            )
        lines.append(f"  - frontmatter recoverable by meaning in every kept block: {data['recoverable_everywhere']}")
    if task == "070-110":
        lines += [f"  - {key}: {n}" for key, n in sorted(data["counts"].items())]
        lines += [f"  - {key}: {n}" for key, n in sorted(data["rejected"].items())]
        lines += [f"  - VIOLATION {line}" for line in data["failures"][:20]]
    if task == "070-120":
        lines += [f"  - {key}: {n}" for key, n in sorted(data["counts"].items())]
    if task == "080-110":
        lines.append(f"  - attacks: {data['attacks']}, accepted (must be none): {data['accepted_attacks'] or 'none'}")
        lines.append(f"  - benign files: {data['benign']}, rejected: {len(data['rejected_benign'])}")
        for name, found in sorted(data["rejected_benign"].items()):
            lines.append(f"    - {name}: {found[0]}")
    if task == "070-100":
        for corpus, counts in sorted(data["per_corpus"].items()):
            total = data["totals"][corpus]
            picked = {
                k: v
                for k, v in counts.items()
                if k.startswith(("REJECTED", "root-prefixed", "root-self", "title-", "bom", "crlf"))
            }
            lines.append(f"  - {corpus} ({total} files): " + "; ".join(f"{k} {v}" for k, v in sorted(picked.items())))
        if "corpus-generated" not in data["per_corpus"]:
            lines.append(
                "  - NO generated C4/PlantUML files yet (Task 050.125): the counts say little about real exports"
            )
    if task == "060-100":
        for name, why in sorted(data["rejected"].items()):
            lines.append(f"  - rejected {name}: {why}")
    return lines


def main() -> int:
    run = s.Run("090-100", "summary")
    out = [
        "# feat-275-svg spike summary",
        "",
        f"Generated {run.stamp} by `bin/090-100-00-summary.py` from the newest result of every task.",
        "",
    ]
    missing = set()
    for code, question, tasks in QUESTIONS:
        out += [f"## {code}: {question}", ""]
        for task in tasks:
            data = s.newest_result(task)
            if data is None:
                out.append(f"- Task {task.replace('-', '.')} has not run")
                missing.add(task)
            else:
                out += facts(task, data)
        out.append("")
    manual = sorted(p.name for p in s.CORPUS_USER_ROUNDTRIP.glob("*") if p.is_dir())
    user_files = len(list(s.CORPUS_USER.rglob("*.svg")))
    out += [
        "## Manual inputs",
        "",
        f"- Owner-supplied corpus files (runbook 050-130): {user_files}",
        f"- Editor round trips supplied (runbook 060-120): {', '.join(manual) or 'none'}",
        "",
    ]
    path = run.base.with_suffix(".md")
    s.RESULTS.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out), encoding="utf-8")
    run.log(f"wrote {s.rel(path)}")
    run.data.update(missing=sorted(missing), user_files=user_files, editor_roundtrips=manual)
    return run.finish("INFO summary written" + (f"; not run yet: {', '.join(sorted(missing))}" if missing else ""))


if __name__ == "__main__":
    s.main_guard(main)
