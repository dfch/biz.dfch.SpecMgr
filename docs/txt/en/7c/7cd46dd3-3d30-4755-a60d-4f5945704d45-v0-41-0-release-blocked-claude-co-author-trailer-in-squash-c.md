---
classification: null
created: '2026-12-25T07:52:59.242+01:00'
id: 7cd46dd3-3d30-4755-a60d-4f5945704d45
status: draft
type: txt
updated: '2026-12-27T00:18:14.805+01:00'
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

## Rewrite executed (2026-12-26 23:53 +01:00)

Steps 1 to 6 of the plan are done. Step 7 (the release) is not started.

Rewrite and verification, on a fresh clone of `dev` at `e2531137` (the
plan revision on top of `d4304146`):

- Tool and command as in the dry run: `git filter-repo` `a40bce548d2c`,
  `--refs 9365f156~1..dev`, the same message callback. The range start
  was unchanged, and a scan of every branch and tag found only the three
  known offenders.
- 53 commits changed (`9365f156` and every descendant); the 647 older
  commits keep their SHAs; the count stays 700. The tip tree is identical
  (`4996aadf`). For every changed commit the tree, the author and the
  committer are identical and the parents are the mapped old parents.
  The only header lost is `gpgsig`, on the 21 squash commits signed by
  GitHub.
- 8 messages changed. The three offenders lose their Claude lines (2, 6
  and 2 lines); the Ronald Rink co-author line stays. `filter-repo`
  rewrote the abbreviated SHAs of rewritten commits in the messages of
  `c93ac0ce` (`491b051d`, 4x), `5902b581` (`a48d43c3`), `9d6a8d2d`
  (`27f48639`), `16350a64` (the three offender SHAs), `d3a98c8c`
  (`6ae1d85e`) and `d4304146` (`36c0b3da`, in the subject). No other
  message changed.
- `scripts/check-commit-messages.sh dev` on the rewritten history:
  `checked: 700, failed: 0`. Control: the old `286a8bae` still fails it
  on lines 5 and 100.

Pushes (2026-12-26 23:53 +01:00, each with an explicit lease on the old
value):

- `dev` `e2531137` -> `6231c0b3`; `main` and `v0.40.0` `484d3938` ->
  `50de3d2b`; `v0.39.0` `5bbac530` -> `a542d79e`.
- The "Commit messages" run of the forced push to `dev` passed:
  `checked: 53, failed: 0` (run 52021056013). A temporary tag
  `rewrite-tmp-old-dev` kept the old tip reachable for that run and was
  deleted after it: without such a ref the workflow cannot resolve its
  `before..after` range after a forced push, and the run fails.
- The workflow "Publish to PyPI" (`publish.yml`, trigger: push of a `v*`
  tag) was disabled for the push of the two tags and enabled again after
  it. No publish run started. The GitHub Releases v0.39.0 and v0.40.0
  resolve to their tags, with their assets unchanged.
- "Lint and Test" passed on both rewritten tips: `dev` `6231c0b3` (run
  52021055999, all six jobs, `lint-corpus` included) and `main`
  `50de3d2b` (run 52021056242). The push to `main` started no "Commit
  messages" run: the tree of v0.40.0 does not hold that workflow yet.
- `origin/feat-326-related-artifacts` is deleted; its commits stay under
  `refs/pull/329/head`.
- `feat-267-arch-rvw` and `origin/feat-240-full-corpus-lint` were not
  rebased. They were rewritten with the same filter
  (`--refs 9365f156~1..<branch>`), which maps the parents and keeps the
  trees, authors, dates and merge commits: `feat-267-arch-rvw` holds
  three merges of `dev`, which `git rebase --onto` drops. Results:
  `origin/feat-267-arch-rvw` `f6864b03` -> `afe59538` (10 of its 34 own
  commits change), local `feat-267-arch-rvw` `10304219` -> `6e9b25ae`
  (17 commits behind `origin`, as before),
  `origin/feat-240-full-corpus-lint` `ad977665` -> `877a6f9d` (all 12
  commits). The `dev` rows of that second run equal the first run's.
- A fresh clone of `origin` after the pushes holds none of the 75 old
  commits (53 of `dev`, 22 of the two branches), and no message on any
  branch or tag matches the hook pattern.

Follow-up commit (this revision):

- The SHA replacement script, run with the 53 `dev` rows of the map,
  changed 39 files (184 lines) and renamed the two feat-277 records; no
  ambiguous token. The only old 7-character prefix left outside this TXT
  is the coincidental substring in a `render_sha256` value of feat-286
  `results/mutation-verify-3.json`.
- By hand: the agent-test record
  `evals/agent-test/results/2026-12-26-36c0b3da.json` is renamed to
  `2026-12-26-73ec7f58.json` (its name form `<date>-<short sha>.json` is
  not covered by the `-area-` rule of the script, which changed only its
  content); the policy text in AGENTS.md, in CHANGELOG.md `[Unreleased]`
  and in the feat-297 README (REQ-006, the statements that the commits
  carry the trailers, a new Updates entry).
- The SHAs of commits that exist only on a feature branch or under a
  pull request ref are not replaced: the 22 branch rows below are not in
  the script's map.

Remaining effects:

- GitHub keeps the old merge commit SHA of the 23 pull requests merged
  in the range (#266 to #341). `scripts/release.sh` reads that SHA
  (`merge_commit_sha`) and finds it an ancestor of neither `HEAD` nor the
  previous tag. So the closeout gate reports a feature that is not `done`
  and was delivered by one of these pull requests as "outside the release
  window ... not gated", and the branch cleanup keeps a branch delivered
  by one of them ("fail-safe ... manual adjudication needed"):
  `origin/feat-240-full-corpus-lint` (PR #302) is never deleted
  automatically.
- The old commits stay in GitHub's object store through the pull request
  refs (step 8, not done) and in the one fork of the repository.
- The 21 squash commits that GitHub had signed are unsigned now.
- A mirror of `origin` from before the rewrite (all pull request refs
  included), a bundle of the local refs and both commit maps are kept
  outside the repository, on the maintainer's machine, until they are no
  longer needed.

## Old -> new SHA map

`dev`, `main` and the tags: every changed row of
`.git/filter-repo/commit-map` (53), oldest first, `old new`. `v0.39.0`
is the row of `5bbac530`, `main` and `v0.40.0` the row of `484d3938`.

```text
9365f15669966a0a9c39a0d6e5bf0fcfe57f6a41 d4b561b30f253e64761796f1428212ef0b69ed7d
b34f373bb9f820c2ebaf74aae381c46067e3bba3 41578ec99861b331d60a2af4b450c7a6d65ced40
703b2e9724dabf2b3fcaa770c5c25bd3e4c60397 fa1dd1860c1c43b194f9ef6fb751af3de339ae3c
62cf7439bab67cef697171558e7757ae6ff1ea0a a47702687e2f6da9b6abbd67c8baa3c346713f92
29f731a72cbef70cf0851c8afb28bd2ab130895d 30b074e523aa3a9adfeac834c43e7d186b6ce81b
491b051d2e2bda2cc087537a7b9dd5273a9eca8a bd30f4302d3d5d9d2eb24e2046984c2388aa7d45
c93ac0ceebf84241d2d45dce2dfdd2c411b0078a a902bd72b457bae95423306575f33365a8944a15
a48d43c36fa5c25c79d28ac1b603dacffd0d195d 3b82eea4b63cf2d8117458c25be58533db4ed9aa
6bbdd18d3553b3387d44f010aa9f81dcc3b60184 effab6d6c68d9f1c192341a102c3facc5c01476c
64f765823a4132305a915f9c40351e0aedf6c91c 079f01e121028e31c6ec1ce838f2835e911c61de
b59b01b7cae570eff26ea3260e22dd30f19c1c15 7441a87421ae9386d1944d98f343f8d24feb6b85
fa31a72bd5d4fdf46262ec180ab3444f490d5626 031f74b19bf5cf7bf620246a62baf3aa87741f2e
5bbac530b0c9da6dce5db66eda735b7f1b700ee8 a542d79efdee3c20dc248de49f38ac85db52215c
80873b0487d781e06bed5bafe155c10e495de212 33b636f61080c6628e266cb6e9803a66eb27e85c
7332b0cf0ffdb84ea0cc620b0297074d0103b9e8 e1b230b4a6d7cbe9c658bf012e78d21dee75039d
484d3938bfc5db05702a497df278e14e8c8087fb 50de3d2bb93085941958dd1b335dd911709f53aa
93d4995b38d6d34dafdaeb027507593e075efed8 2c51f0cb0a969559827feef0f90a6cf7aa4fb7f0
c556b18f13b974d4d837828127bfcd40e48f076c d73670c6c7b8c0bc258c3fb90707ab0b20a2d202
5902b581d7565ce8baca1e70dd76d081594861a7 15938f1a78d910277b5198f33d8e49a7550e39d8
2a4c7025f4a5826b9864ae5704b56e5c70b264f5 0649d70ad7d21f0113dd11af2071e5c4256cd636
4b290d3d35833a8c0745e602f85984eacabbdca4 bb66868eccdc2cdddeb0fdd6d9adb82f1f4e217e
222ca696a3536ac203bfcc434d461766163cdd8b e135e43192fa6a8db39ba39e70a9d8d709c81cad
fa743e07806820c0e47d8793dfadaf044cacd42d d315a17d116536eda44ab44197d69edd3eba7836
286a8bae5c57c62c8a9bb0a5acf15892e1ce0578 063c1f6ccc8b8a129a3529b23999a6b5e4893a2c
b9c7ecb6dc3613fcb541714211c551a3061c5a48 4f92fd1745a1ea9ca00325cd539664ee9b0ee787
5495a93152899de57dbe574089e421c706360ba0 128aeb9765066f4cc2225e4b99cbe6de566e2664
287bc5cf35b47778f05cc1fd75b007bf2e84799e 68b401c9c421be3ec5074954556a166e86218418
ac5d134b0a84acc581b347d88a0da2c2e6b6c6ba 9094568930006a278ab1c5c552657b59bc971272
b4f2482466a4da2c87cd12d2fd0b400b890f9c7c c7863930bc545eed2fbd35d40e7455b2271b748f
63aef3051681192406e543363c96a79a015e305e b3dac2e857a9c96701ee059d0bdf203d3ecc79b8
25bcdd0ce4d3325bba476074ffd412a72deca059 4b8149747e133fa34667799b8e6c16ec2421999e
4d960f7ff09e66109fac09b36fc348cad43ebb59 2504ccde3111843f625fbc85db441fb8b1b5fefc
3cbbd442f29e91f78edd090e8bda0f81162081aa 5c34e9c6789454f30b22551cc2185bc716c1ed9d
da6fe96aac9c031112fcb70bb00702d4403bf5f3 5e1fbd335583d5d9c4285b1a0bba988027ca1e43
27f486393c0ceb3a0aea59a1b35e3f68535b6ba2 025924deb2739c3d29d044ed121ff93c2a9838fc
9d6a8d2d027a7b57efde7e4976cda198565a2fc4 f68e14ad8dbebc3f46b8c68be9c23706a7afe8da
45d9651fff7af53f880df6d9e5b8935d19be050b 3c8655442f07a722b3e60d63ec61f078d8ca63ee
31fcd70650f6017ba40e817dc4d67c57b6cc3fe6 4fcd9a09e0f33b46ff7fc0dfbf98c73f14ce074b
56895abf91648dbb06ee8fc612838de7e8955315 2bd253eac9122248b77d44143a06b756fa12ee9a
c0d5605782825afc71e1112084c337707b175bdd 324ffb17dd979f9301e26e07d3f09c3a7c2f694c
6ae1d85e6cb23cc17af26e06d5427474368402d2 9e920836098bed768b7d3b66419ed1f14c22b536
c2ab8b81cf7fa7d76313ecd72fa42f13b8ce59ce b5c4797690c1a75db573a4f9049c4de97e20f68e
16350a64928b49a07530444541f0a84b5a61e860 ac202d746eaedd3a7166f5f4ff38e5b74aeb7cc6
5b8ef0f1682cb0281fa9225256de6201d58ffb9d 240da1bc233631884a6ddd81fbbec0d4d814b6dc
d3a98c8c57482acb1b645aca94149b3721b520a2 9c53d75aacf1a7b46473aba3d776a7990e8f9e8a
44a7b59314bc876165a1ba7a4716a413a8f64dc5 859e8345a1b30a8afa01718ad7613b18ce2ad839
6a3c96ac164d40228f74db4d5d33b1ebec13752b 25d42337d8bfa21800e3dda4e5cc482b9d483c70
4e23744c4b3c42dda4e22878f6fb6b5e02dbdaf7 79cae494432e7d86637be3cfa7d46d933552ba2f
30975777dbd53efc349fc0f1dd7ff67f4f8fee5e d1e8d0a712a39f8ed382b3e66012485cb92d6514
301ecb81c44257d268e1a06cb35e5088ff06ec99 2f56cb66da988bb6d95ee4c366de9836c9ae3ec8
36c0b3dabfb5f9da7496a523f39192a5cafe484d 73ec7f587e7b4cd9f5a1e933a0297bb881f45793
d43041462c2ba2396a83d905b75e389d50e28b9d cd9d69934aa8fc549ca38ef2fbb50029f2cb2746
e253113736defef749d7a4640c586d68875c4acb 6231c0b3032a8d04fd40e81aabcf370df4300fb4
```

`origin/feat-267-arch-rvw`: the 10 changed commits of the branch itself
(its other 24 own commits keep their SHAs), oldest first. The local
branch tip is the row of `10304219`.

```text
b0b28e459f3055f6632eafd99ac1a80620330db3 875f9c19b5021b304ce1cc4b56908cd366761c70
56d3db08aa3e940f803a20b40163c214e927a66e 6b2a5922ca5606a1969c9b96834bb004e59ae608
10304219421dac7fce77431a224def5cc40164ca 6e9b25ae13869e64c37e218991fff5fca508bc79
998a9e50752f34a3e1adbf9e393bb1d797a8d79b c537caddba8665041fc8f2ea33bdcf47af83f1ff
4a6e491aeb06806d002562b2555d070c00fae713 f51901c41574c59ae3e0f7dbaabe4af5ad0fde48
a201f4641ef9732d3fb77b9a896dd1bc2ba9ae0c 10e5644d5eb69ee4ca7a195d34fc8d0da36787cc
c32b76d953bd41e9e61cc1ac09305b6ff3e2daa9 248ab7d4c812f89d42e9463d14ccd50bd431dc73
1d383cf28aa450f2c640daeae4e0a1b5a57caa9b 3df7d867718db31221eef0fe87d681cf1e4099cf
d26119a8b68304ccc489db314ab7226dcc1b9988 4a439f5c4a4be7e9a4cda5820dad322e2e8f7fa9
f6864b0327288b5c035c0802ebc0f975c10f7b11 afe59538d682e643161aada165b5efd8c2c66c06
```

`origin/feat-240-full-corpus-lint`: its 12 own commits, oldest first.
The commits of PR #302 under `refs/pull/302/head` keep the old SHAs.

```text
e5b1b0fc4497a0da3f98a8c39ebe8505b4b794b6 977581fea5068507ace8a4b78bb254aa2cec8ff3
ea7fb2b527a6e496c9755c0b65dd4cfd36cf8dd8 0b6445d0f3849844ad3f47305e9d7ec3245308e2
0758c2a697e67acb9c5c1bf593d054a011fe227e dfec4a21a06bf63e37d297ce8b52b6c7fb6629d7
817717b52bef0a198d2567025495cd8ec8084900 08dd81863ea6a8be642fb2277975b056b09cfd24
4bdedff3108bfc88374eadf363f2d926cc7723a2 35e8073784723a594ee9403dcfe14193e7785898
66d338deafad7d4531213825a70a37bb19281105 b85cc402346497184b451036ac12bcc320665f1c
3fd2f089d3e6b5e1f9426b41e4d7e0f0fa8a8b88 9626089a3112439f2ea15dd966ee7803f1bfa59f
bea82552a322860876dcc8a6f03e5b2ebd3827c7 603cd0653e2aeb721c13ebe6c0e12f55fe9ecec1
4161cfbfe70d0398e35c382ce5f79dd7aa92370c 0792e0e2a8b043d0907c86f035ce8a52cfe24b2c
c7a147dccd5930a03366be994feb808785d27318 087edf03ada1a6f5415c614456dfc4c7a2ad0b74
8c1c8461c3f59fe6a802de50353fc570326b34b5 4afc4d4e09e0257e0f1f3422714306571112c12a
ad97766591e99e393a2654076b8590e437a31984 877a6f9d7c9175d17ae0675bd1b8d1add7ca7925
```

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

### 2026-12-27 00:18:14.805+01:00 - History rewritten and pushed; documents amended; SHA map added

Executed steps 1 to 6 of the plan. The history of `dev` from `9365f156`
on is rewritten (53 commits, identical trees, no Claude trailer left;
`scripts/check-commit-messages.sh` over all 700 commits: 0 failed) and
pushed with `main`, `v0.39.0` and `v0.40.0`. `origin/feat-326-related-artifacts`
is deleted; `feat-267-arch-rvw` and `origin/feat-240-full-corpus-lint`
are rewritten with mapped parents. The follow-up commit replaces the
SHAs in 39 files, renames three records and amends the policy text.
Added the execution record, the remaining effects and the old -> new SHA
maps. The release (step 7) is not started.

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
