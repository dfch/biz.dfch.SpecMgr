#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

# ruff: noqa: E501
# feat-275-svg, Task 080.110 -- run the draft allowlist over the attack samples and over the real files
#
# Host:    the developer machine (nxt).
# Who:     agent or owner. Run the 050-110, 050-120 and 080-100 scripts first.
# Effect:  Read-only. Applies the closed allowlist of bin/data/allowlist.json (check_security() in bin/svgspike.py)
#          to (1) every attack sample of bin/work/attacks/ -- each one MUST be rejected, an accepted attack is a
#          failure -- and (2) every benign corpus file -- each rejection is listed by rule and by element, because it
#          is either a gap in the allowlist or a real file specmgr would refuse. The second list is the price of the
#          allowlist: it shows which editors' output needs a change of the list or an export option. This answers
#          spike question Q5 (is a closed allowlist workable for real files, and does it stop every known attack).
#          Writes bin/results/080-110-check-allowlist-<UTC>.log and .json.
# Usage:   bin/080-110-00-check-allowlist.py
"""Check the draft security allowlist against attacks and real files."""

from collections import Counter, defaultdict

import svgspike as s


def main() -> int:
    run = s.Run("080-110", "check-allowlist")
    allow = s.load_allowlist()
    attacks = sorted((s.WORK / "attacks").glob("*.svg"))
    benign = [p for p in s.corpus_files() if s.precheck(p.read_bytes()) is None]
    if not attacks or not benign:
        return run.finish("FAIL run the 050-110, 050-120 and 080-100 scripts first")

    accepted_attacks = []
    run.log(f"--- attacks ({len(attacks)} files; every one must be rejected)")
    for path in attacks:
        findings = s.check_security(path.read_bytes(), allow)
        if findings:
            run.log(f"  rejected  {path.stem}: {findings[0][0]}")
        else:
            run.log(f"  ACCEPTED  {path.stem}")
            accepted_attacks.append(path.stem)

    by_rule: dict = defaultdict(Counter)
    rejected_files: dict = {}
    for path in benign:
        findings = s.check_security(path.read_bytes(), allow)
        if findings:
            rejected_files[s.rel(path)] = sorted({f"{rule}: {detail}" for rule, detail in findings})[:8]
            for rule, detail in findings:
                by_rule[rule][detail.split(":")[0][:50]] += 1
    run.log(
        f"--- benign corpus ({len(benign)} files): {len(benign) - len(rejected_files)} accepted, {len(rejected_files)} rejected"
    )
    for rule in sorted(by_rule):
        run.log(f"  rule {rule}")
        for detail, n in by_rule[rule].most_common(12):
            run.log(f"    {n:4d}  {detail}")
    run.log("--- rejected benign files")
    for name, findings in sorted(rejected_files.items()):
        run.log(f"  {name}")
        for finding in findings[:4]:
            run.log(f"      {finding}")
    run.data.update(
        attacks=len(attacks),
        accepted_attacks=accepted_attacks,
        benign=len(benign),
        rejected_benign=rejected_files,
        by_rule={rule: dict(c) for rule, c in by_rule.items()},
    )
    if accepted_attacks:
        return run.finish(f"FAIL {len(accepted_attacks)} attack(s) accepted: {', '.join(accepted_attacks)}")
    return run.finish(
        f"PASS every attack rejected; {len(rejected_files)} of {len(benign)} benign files rejected (see the list)"
    )


if __name__ == "__main__":
    s.main_guard(main)
