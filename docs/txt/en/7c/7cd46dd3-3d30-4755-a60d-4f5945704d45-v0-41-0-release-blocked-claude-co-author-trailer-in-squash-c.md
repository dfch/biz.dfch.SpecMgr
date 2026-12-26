---
classification: null
created: '2026-12-25T07:52:59.242+01:00'
id: 7cd46dd3-3d30-4755-a60d-4f5945704d45
status: draft
type: txt
updated: '2026-12-26T22:56:56.496+01:00'
version: 1.0.0
---

# v0.41.0 release blocked: Claude co-author trailer in squash commit 286a8bae

## Decision (2026-12-25, maintainer)

Every `Co-authored-by: Claude` trailer is removed from the repository
history: a **full rewrite** of all three offending commits, including the
two already shipped in v0.39.0 — not only the dev-only `286a8bae`.

- The rewrite is **deferred to a dedicated session**: another agent is
  still working on `dev` and on a feature branch, and the rewrite needs
  exclusive access to `dev`, `main`, the tags and every branch based on
  the rewritten range.
- Every document that cites a rewritten SHA or states the old "history
  is not rewritten" policy is amended in that session (AGENTS.md, the
  DEC, the feature READMEs, the test, the CHANGELOG, this TXT; see
  "Documents to amend").
- The v0.41.0 release stays stopped at the merge gate until the rewrite
  is done; it then resumes on the rewritten `dev` (see "State at stop").
- The full rewrite replaces the "Rewrite solution" proposed by the
  release agent (only `286a8bae`); that proposal also had errors, see
  "Corrections to the original proposal".

## Findings

During the v0.41.0 release run (SOP 98537416 `Perform a release of
biz.dfch.SpecMgr`, driven through `scripts/release.sh`, input `minor`),
the merge gate was reached with the release PR open; the PR is red.

- PR: https://github.com/dfch/biz.dfch.SpecMgr/pull/330 (`dev` -> `main`,
  fast-forward only)
- Red check: `No Co-authored-by trailer for Claude` — the "Commit
  messages" workflow, `pull_request` trigger, range `origin/main..dev`
- Failed run: https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/51699372506
  (job 159816802173)
- Run annotation, verbatim:
  `X commit 286a8bae5c57c62c8a9bb0a5acf15892e1ce0578: the commit message failed a commit-msg hook`

`286a8bae` is the squash commit of PR #308
(`feat(feat-307)!: per-type frontmatter schema version, exact and
mandatory on read (#307) (#308)`). The commit-msg hook of
`.pre-commit-config.yaml` (`no-claude-co-author`, pattern
`^\s*co-authored-by:\s*claude`, case-insensitive) rejects its message.
An independent scan of all commits in `origin/main..dev` confirms
`286a8bae` is the only offending commit in the release window.

All other checks of PR #330 are green: both build matrices
(3.11/3.12/3.13), `lint-corpus`, `plantuml-parser`, CodeQL, the Analyze
jobs, and the push-triggered commit-message run
(https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/51696921067,
which covered only the two new commits of the release push).

`pr-create` had passed because the 41-second `pull_request` run was not
yet terminal when its polling window closed; it turned red afterwards.

### Offending commits in the whole history (verified 2026-12-25)

A scan of all 689 commits of `dev` finds exactly three:

| Commit | Subject | Shipped in | Claude lines (message line numbers) |
|---|---|---|---|
| `9365f156` | docs(feat-63): design plan and elicitation QA ... (#268) | v0.39.0 | 2 (34, 39; `Claude Opus 5.5`) |
| `c93ac0ce` | perf(feat-286): skip redundant mdformat renders ... (#287) | v0.39.0 | 6 (98, 102, 106, 110, 114, 159) |
| `286a8bae` | feat(feat-307)!: per-type frontmatter schema version ... (#308) | not shipped | 2 (5, 100) |

Each squash message carries the lines twice over: once per squashed
sub-commit (`Co-Authored-By: Claude ...` followed by a blank line) and
once in the final trailer block (last line, no trailing newline).

## Cause

Timeline of why the trailer survived until this release:

1. `286a8bae` was created when PR #308 was squash-merged into `dev` —
   before the "Commit messages" workflow existed, so its push was never
   checked. `9365f156` and `c93ac0ce` predate the workflow too.
2. The workflow was introduced later by feat-297 (PR #311, commits
   `b9c7ecb6`/`5495a931`).
3. A PR's own `pull_request` check runs before that PR's squash commit
   exists — AGENTS.md states: "The push check covers the message of a
   squash-merge commit, which ... the pull request check never sees."
   PR #308's own checks therefore could not have seen the trailer either.
4. PR #330 is the first check whose range (`base..head` =
   `origin/main..dev`) includes `286a8bae`, so it is the first failure.
   `9365f156` and `c93ac0ce` are on `main` and never in a checked range.

## Corrections to the original proposal

The release agent's proposal (reword only `286a8bae`) had these errors,
found in a dry run on 2026-12-25:

1. `286a8bae` has **two** Claude lines (5 and 100), not one; removing only
   the final trailer line would still fail the check.
2. The `filter-branch --msg-filter "grep -viE ... || true"` alternative
   rewrites **every** commit in the range, not only the offending ones:
   GitHub squash messages have no trailing newline and `grep` adds one.
3. `git rebase -i` (step 2 of the proposal) is not available to the agent
   environment; the rewrite has to be non-interactive.
4. The "existing history ... is never in a checked range" sentence quoted
   as the SOP's is in AGENTS.md (line ~2028), and in REQ-006 of
   feat-297's README; CHANGELOG.md `[0.41.0]` says "Existing history is
   not re-checked or rewritten". It is not in SOP 98537416.
5. Step 0 (commit this TXT) is done: `c2ab8b81`, pushed to `origin/dev`,
   so the dev-only rewrite would have changed 19 SHAs, not 18.

## Full rewrite: dry-run result (2026-12-25)

Tool: `git filter-repo` (run via `uvx git-filter-repo`, version
`a40bce548d2c`; not a project dependency), on a scratch clone, never on
the main checkout. Command:

```
uvx git-filter-repo --force --refs 9365f156~1..dev --message-callback '
import re
message = re.sub(rb"(?im)^[ \t]*co-authored-by:[ \t]*claude[^\n]*\n\n", b"", message)
message = re.sub(rb"(?im)^[ \t]*co-authored-by:[ \t]*claude[^\n]*\n", b"", message)
message = re.sub(rb"(?i)\n[ \t]*co-authored-by:[ \t]*claude[^\n]*\Z", b"", message)
return message
'
```

Result on `dev` at `c2ab8b81`:

- Exactly **42** commits change (`9365f156` and every descendant); the
  647 older commits keep their SHAs. The tree of the new `dev` is
  identical to `c2ab8b81`'s; the commit count stays 689.
- No message in the whole history matches the hook pattern afterwards.
- Message changes: the three offending messages lose exactly their Claude
  lines (and the blank line after each per-sub-commit line); the Ronald
  Rink co-author line stays. `filter-repo` also rewrites abbreviated SHAs
  of rewritten commits **inside** messages: `c93ac0ce` (`491b051d`, 4x),
  `5902b581` (`a48d43c3`), `9d6a8d2d` (`27f48639`). No other message
  changes.
- `--refs <range>` is essential: without it `filter-repo` strips every
  commit signature (GitHub signs its squash commits) and rewrites all 689
  commits from the root. Inside the range the GitHub-signed squash
  commits lose their signature ("Verified" badge) unavoidably.
- With `--refs <range>` the tags are **not** moved: `v0.39.0` (`5bbac530`)
  and `v0.40.0` (`484d3938`, = `origin/main`) must be moved by hand to
  their mapped SHAs from `.git/filter-repo/commit-map` (in the dry run:
  `a542d79e` and `50de3d2b`; the real run yields new values if `dev` has
  moved). `main` moves to the mapped `484d3938`.

## Full rewrite: plan (dedicated session)

Preconditions:

1. No other agent or session works on `dev` or on any affected branch;
   every worktree is clean. Affected (base inside the rewritten range,
   re-checked 2026-12-26): `feat-267-arch-rvw` (local, worktree and on
   `origin`), `origin/feat-240-full-corpus-lint` and
   `origin/feat-326-related-artifacts` (merged as PR #329; its local
   branch and worktree are removed, so delete the remote branch rather
   than rebase it). Unaffected: `feat-250-c4-structurizr-skills`,
   `feat-270-cnl-business-rules`, `origin/feat-0-structurizr-spike`,
   `origin/feat-139-logging-telemetry`, `origin/feat-211-oc-err`.
2. `dev == origin/dev`, `main == origin/main == 484d3938`, no `v0.41.0`
   tag. PR #330 is closed and the release bump `6ae1d85e` is reverted on
   `dev` (`d3a98c8c`); the release starts again from the beginning after
   the rewrite (step 7).
3. Record the old `dev` tip and the `refs/tags` values; keep a mirror
   backup (`git clone --mirror`) until the rewrite is verified.

Steps:

1. Fresh clone, run the command above (re-check that the range start is
   still `9365f156~1` and no newer offender exists).
2. Verify: tree of the new `dev` equal to the old; changed commits =
   descendants of `9365f156`; `scripts/check-commit-messages.sh` over the
   whole history reports 0 failures; diff every changed message against
   the old one (only the expected lines).
3. Map `main`, `v0.39.0`, `v0.40.0` through the commit map; recreate the
   two lightweight tags at the new SHAs.
4. Push (admin; ruleset 30049580 "Commit messages required (dev, main)"
   lets the repository-admin role bypass always):
   `git push --force-with-lease origin dev main`, then
   `git push --force origin v0.39.0 v0.40.0`. Check that the GitHub
   Releases v0.39.0/v0.40.0 still resolve to their tags (the release
   assets, PyPI and MCP Registry artifacts are unchanged; they were built
   from the same trees, the version is not derived from git).
5. Rebase the affected branches onto their mapped bases
   (`git rebase --onto <new base> <old base> <branch>`), force-push the
   remote ones; every other clone and worktree on `dev`:
   `git fetch origin && git reset --hard origin/dev`.
6. Amend the documents (next section) in one follow-up commit on `dev`:
   run the SHA replacement script (feature records included), edit the
   policy text by hand, add the old -> new SHA map to this TXT, verify
   (no old SHA left outside this TXT, full test suite, `specmgr lint`).
7. Run the release from the beginning (maintainer go-ahead):
   `scripts/release.sh all minor` (resolves to 0.41.0; `precheck`
   includes the feat closeout gate, `changelog` moves `[Unreleased]` into
   the dated section, `pr-create` opens a new `dev` -> `main` PR).
   `scripts/release.sh status 0.41.0` shows the position. The superseded
   bump `6ae1d85e` and its revert `d3a98c8c` stay in the history.
8. Optional: ask GitHub Support to purge the unreachable old commits; the
   old SHAs stay reachable through the pull request refs of #268, #287
   and #308 otherwise, so the rewrite removes the trailers from every
   branch and tag but not from GitHub's object store.

## Documents to amend

Scan of the tracked files at `c2ab8b81` for abbreviated SHAs (7..40 hex)
of the 42 rewritten commits: **237 references to 31 SHAs in 36 files**,
plus the policy sentences. The rewrite does not change file contents, so
each one is amended in the follow-up commit:

- Policy text: AGENTS.md (the "existing history ... is not rewritten"
  sentence, `c93ac0ce`, `9365f156`; also `491b051d` in the feat-286
  paragraph), CHANGELOG.md `[0.41.0]` ("Existing history is not
  re-checked or rewritten"), feat-297 README (REQ-006 and its SHAs).
- DEC 3c744957 (memoize mdformat renders): `491b051d`.
- SOP 1e6d965c (post-merge bookkeeping): `222ca696`, `4b290d3d`.
- `tests/models/md/test_render_cache.py`: `491b051d`.
- Feature READMEs: feat-240, feat-248-249-stale-docs, feat-273, feat-275,
  feat-277, feat-286, feat-288, feat-297, feat-298, feat-306, feat-307,
  feat-318, feat-322, feat-325, feat-327, feat-63-refine.
- Feature records, **rewritten too** (maintainer decision 2026-12-25):
  the rewrite changes messages only, so each new commit has the
  identical tree and the new SHA names the same measured code — the
  substitution relabels, it does not falsify a measurement.
  - feat-286 `bin/128-10-01-verify-all-docs.py`,
    `bin/129-13-01-verify-mutations.py`,
    `bin/131-13-01-verify-sound-memoization.py`: `--old-ref` defaults to
    `491b051d` (a `git` ref); **required** update, since the old commit
    is unreachable after the rewrite and the scripts would fail without
    an explicit `--old-ref`.
  - feat-286 `results/` (10 files): `491b051d` as the recorded baseline.
  - feat-277 `2026-12-02-29f731a7-area-harness.json` (full SHA in
    `"ref"`, short SHA in two `detail` strings) and
    `2026-12-04-a48d43c3-area-harness.json` (short SHA in two `detail`
    strings): the SHA is also in the file name, so both are renamed
    (`git mv`) and the links in the feat-277 README follow. The other
    feat-277 records (`2189c0d3`, `e6f2afed`) are outside the range.
- This TXT is **excluded** from the substitution: it keeps the old SHAs
  as the historical record and gains the full old -> new SHA map
  (`.git/filter-repo/commit-map`, every changed row: 42 in the dry run,
  more once `dev` has moved, since every later commit — these TXT
  commits included — descends from `9365f156`) in the follow-up commit.

Most-cited SHAs: `491b051d` (52 refs, 20 files), `286a8bae` (22),
`29f731a7` (16), `c93ac0ce` (15), `a48d43c3` (13), `9365f156` (11),
`b34f373b` (11).

Re-scan at rewrite time (the list above is the state at `c2ab8b81`):
`dev` has moved since, and every later commit gets a new SHA too. Known
additions on 2026-12-26: the feat-307 and feat-326 READMEs (closeouts,
phase commits, the revert `d3a98c8c`, the squash `44a7b593`), the
feat-331 and feat-338 READMEs and the agent-test record of `36c0b3da`;
CHANGELOG.md's policy sentence is now under `[Unreleased]` (the
`[0.41.0]` section was reverted with the bump). The replacement script
scans every tracked file, so it finds them; the list only guides the
review of its diff.

### SHA replacement script

Run in the rewritten clone, at its repository root, after the rewrite
(step 6 of the plan); arguments: the commit map, then the paths to
exclude (this TXT). It replaces every SHA of a changed commit at the
length it is written (7..40 hex; a token preceded by `-` or followed by
`-<hex>` is skipped, so UUID segments are never touched), handles the
dated `YYYY-MM-DD-<sha>-area-*` record names (in file names and in the
text that links them) with a dedicated rule, and reports an ambiguous
prefix instead of guessing.

```python
"""Replace abbreviated/full SHAs of rewritten commits in tracked files; rename SHA-named records."""

import re, subprocess, sys
from pathlib import Path

commit_map, *excluded = sys.argv[1:]
pairs = [line.split() for line in Path(commit_map).read_text().splitlines()[1:]]
pairs = [(old, new) for old, new in pairs if old != new]
token = re.compile(r"(?<![0-9A-Za-z-])[0-9a-f]{7,40}(?![0-9A-Za-z]|-[0-9a-f])")
record_name = re.compile(r"(?<=\d{4}-\d{2}-\d{2}-)[0-9a-f]{7,40}(?=-area-)")
ambiguous = set()


def mapped(match: re.Match) -> str:
    text = match.group(0)
    hits = [new for old, new in pairs if old.startswith(text)]
    if len(hits) > 1:
        ambiguous.add(text)
    return hits[0][: len(text)] if len(hits) == 1 else text


files = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")
changed = 0
for name in filter(None, files):
    if name in excluded:
        continue
    path = Path(name)
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, FileNotFoundError):
        continue
    result = record_name.sub(mapped, token.sub(mapped, text))
    if result != text:
        path.write_bytes(result.encode("utf-8"))
        changed += 1
    new_name = record_name.sub(mapped, path.name)
    if new_name != path.name:
        subprocess.run(["git", "mv", name, str(path.with_name(new_name))], check=True)
        print(f"renamed {name} -> {new_name}")
print(f"files changed: {changed}; ambiguous tokens: {sorted(ambiguous)}")
```

Invocation (keep the script outside the clone; `-I` so nothing from the
clone is imported):
`python3 -I /path/to/replace_shas.py .git/filter-repo/commit-map docs/txt/en/7c/7cd46dd3-3d30-4755-a60d-4f5945704d45-v0-41-0-release-blocked-claude-co-author-trailer-in-squash-c.md`

Dry run on 2026-12-25 (dev at `16350a64`, rewrite as above): 35 files
changed (164 lines), 2 renames
(`29f731a7` -> `30b074e5`, `a48d43c3` -> `3b82eea4` in that dry run),
no ambiguous token. A `git grep -F` of the 7-character prefixes of all
42 old SHAs afterwards finds only one coincidental substring inside a
`render_sha256` value of feat-286 `results/mutation-verify-3.json`,
correctly left untouched (not a SHA token). The real run produces other
new SHAs if `dev` has moved; repeat this verification then, plus the
full test suite, `specmgr lint` on every changed document and the
policy-text edits (AGENTS.md, CHANGELOG.md, feat-297), which are prose
and done by hand.

## Alternatives considered (not executed)

1. Rewrite only the dev-only `286a8bae` (19 SHAs, 8 files to amend, no
   change to `main` or tags) — the release agent's proposal; rejected by
   the maintainer in favour of the full rewrite.
2. A legacy-SHA allowlist in `scripts/check-commit-messages.sh` (plus
   tests) merged as a normal PR to `dev` — keeps the trailers; rejected.
3. Bypassing or skipping the red check — contrary to the SOP ("A red
   build on `dev` or on the release pull request is never force-merged
   or skipped") and to the release protocol ("never merge a red PR");
   not an option.

## State before the rewrite (2026-12-26 22:56 +01:00)

- The release run of 2026-12-25 was stopped before `pr-merge`: PR #330
  is closed, the bump `6ae1d85e` reverted on `dev` (`d3a98c8c`), so
  feat-326 (PR #329, squash `44a7b593`, closed out in `6a3c96ac`) ships
  in v0.41.0 together with feat-307, whose exact version check it
  replaces. Since then `dev` also gained feat-331 (line endings, PR
  #336), feat-338 (Python 3.14, PR #341) and an agent-test record;
  `dev == origin/dev == d4304146`. None of these commits carries a
  Claude trailer; the three offenders are unchanged (`9365f156`,
  `c93ac0ce`, `286a8bae`).
- `origin/main == 484d3938` (v0.40.0), no `v0.41.0` tag, nothing
  published.
- No other agent session works in this repository (checked 2026-12-26:
  the open sessions work in other repositories); the four worktrees are
  clean.
- Next: the full rewrite plan above (steps 1-6), then step 7.

## State at stop (2026-12-25 09:48 +01:00)

- Stages complete: `resolve` (0.41.0), `precheck` (all green; deleted 3
  stale `origin` branches: `feat-245`, `feat-248-249-stale-docs`,
  `feat-253-md-line-offset`), `bump`, `changelog`, `commit-push`.
- `dev == origin/dev` at the commit of this TXT revision, preceded by
  `16350a64` and `c2ab8b81` (earlier revisions of this TXT), `6ae1d85e`
  (release commit touching `pyproject.toml`, `uv.lock`, `CHANGELOG.md`)
  and `c0d56057` (`uv.lock` revision 3 -> 5 normalization).
- `origin/main == 484d3938` (v0.40.0). PR #330 open and red (one failed
  check). No `v0.41.0` tag. Nothing published (TestPyPI, PyPI and the
  MCP Registry are untouched).
- Not run: `pr-merge`, `tag-push`, `publish-wait`, `release-notes`.
- Nothing rewritten, nothing force-pushed. Resume point: the full
  rewrite plan above, then its step 7.

## Unrelated observations

- The push output reports one Dependabot vulnerability on the default
  branch: https://github.com/dfch/biz.dfch.SpecMgr/security/dependabot/124
  (1 moderate) — not part of this block.
- `gh run view 51699372506 --log-failed` prints no output in this
  `gh` build; the run annotations carry the finding (see Findings).

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-26 22:56:56.496+01:00 - Plan updated to the state before the rewrite

The release bump was reverted and PR #330 closed so that feat-326 ships with feat-307; the rewrite now runs before a fresh release run (`scripts/release.sh all minor`). Updated the preconditions (affected refs re-checked, `origin/feat-326-related-artifacts` to be deleted), step 7, the document list (re-scan; new references since `c2ab8b81`) and added the state before the rewrite. Nothing rewritten or pushed by force.

### 2026-12-25 09:48:45.857+01:00 - Benchmark and test records are rewritten too; added the tested SHA replacement script

The maintainer decided that the feature records (feat-286 benchmark
scripts and results, feat-277 agent-test results) are rewritten like
every other document, not kept with stale SHAs. The rewrite changes
messages only, so every new commit has the identical tree: the new SHA
names the same measured code. Added the replacement script (driven by
`.git/filter-repo/commit-map`, every SHA length, the two record renames),
tested on a dry-run rewrite: 35 files changed, 2 renames, no ambiguous
token, no old SHA left outside this TXT.

### 2026-12-25 08:19:52.986+01:00 - Decided a full history rewrite of all Claude trailers, deferred to a dedicated session

The maintainer decided to remove every `Co-authored-by: Claude` trailer
from the history (three commits: `9365f156`, `c93ac0ce`, `286a8bae`),
not only the dev-only one, and to amend every affected document. The
rewrite is deferred because another agent is still working on `dev` and
a feature branch. Added the decision, the whole-history inventory, the
corrections to the original proposal, the verified `git filter-repo`
dry run (42 commits, identical tree, 0 offenders), the plan and the
documents to amend. Nothing was rewritten or pushed.

### 2026-12-25 07:47:40.995+01:00 - Recorded the v0.41.0 release block; awaiting the decision on the reword

Created during the v0.41.0 release run at the merge gate: PR #330 is
red on the "No Co-authored-by trailer for Claude" check because of a
trailer in squash commit `286a8bae` (dev-only, predating the check).
The release is stopped before `pr-merge`; nothing is published. The
finding, the cause, and the proposed rewrite solution (with
alternatives) are recorded here for examination and decision.
