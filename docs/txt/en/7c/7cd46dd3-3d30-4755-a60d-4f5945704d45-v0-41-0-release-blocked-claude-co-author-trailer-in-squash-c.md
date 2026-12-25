---
classification: null
created: '2026-12-25T07:52:59.242+01:00'
id: 7cd46dd3-3d30-4755-a60d-4f5945704d45
status: draft
type: txt
updated: '2026-12-25T07:52:59.242+01:00'
version: 1.0.0
---

# v0.41.0 release blocked: Claude co-author trailer in squash commit 286a8bae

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
mandatory on read (#307) (#308)`). Its message ends with this trailer
block:

```
Co-authored-by: Ronald Rink <8310360+dfch@users.noreply.github.com>
Co-authored-by: Claude <noreply@anthropic.com>
```

The commit-msg hook of `.pre-commit-config.yaml` (`no-claude-co-author`,
pattern `^\s*co-authored-by:\s*claude`, case-insensitive) rejects the
second line. An independent scan of all 25 commits in
`origin/main..dev` confirms `286a8bae` is the only offending commit.

All other checks of PR #330 are green: both build matrices
(3.11/3.12/3.13), `lint-corpus`, `plantuml-parser`, CodeQL, the Analyze
jobs, and the push-triggered commit-message run
(https://github.com/dfch/biz.dfch.SpecMgr/actions/runs/51696921067,
which covered only the two new commits of the release push).

`pr-create` had passed because the 41-second `pull_request` run was not
yet terminal when its polling window closed; it turned red afterwards.

## Cause

Timeline of why the trailer survived until this release:

1. `286a8bae` was created when PR #308 was squash-merged into `dev` —
   before the "Commit messages" workflow existed, so its push was never
   checked.
2. The workflow was introduced later by feat-297 (PR #311, commits
   `b9c7ecb6`/`5495a931`).
3. A PR's own `pull_request` check runs before that PR's squash commit
   exists — the SOP states: "The push check covers the message of a
   squash-merge commit, which the pull request check never sees." PR
   #308's own checks therefore could not have seen the trailer either.
4. PR #330 is the first check whose range (`base..head` =
   `origin/main..dev`) includes `286a8bae`, so it is the first failure.

The SOP's sentence "The existing history on `dev` ... is never in a
checked range" applies to history already on `main` (shipped releases).
`286a8bae` is dev-only: it is not on `main` (484d3938, v0.40.0) and
v0.41.0 is not released, so rewriting it touches no shipped history.

## Rewrite solution (proposed, not executed)

Goal: remove exactly one line — `Co-authored-by: Claude
<noreply@anthropic.com>` — from the message of `286a8bae`, keeping the
Ronald Rink co-author line and all other message text byte-identical;
rewrite `286a8bae` and its 17 descendants on `dev`; force-push; resume
the release at the merge gate.

Blast radius: 18 SHAs change (`286a8bae` plus its 17 descendants, which
include the normalization commit `c0d56057` and the release commit
`6ae1d85e` — contents unchanged). The 7 older commits in the window and
everything on `main` are untouched. No `v0.41.0` tag exists; nothing is
published.

Steps (manual reword, recommended):

0. This TXT document is currently uncommitted in the main checkout.
   Commit it to `dev` as its own clean commit first (e.g.
   `docs(txt): record the v0.41.0 release block and proposed reword`),
   so the tree stays clean and the release commit stays exactly three
   files. The commit message must not carry a Claude trailer (the
   commit-msg hook enforces this).
1. Verify preconditions on `dev`: clean tree, `dev == origin/dev`,
   `origin/main == 484d3938`, no `v0.41.0` tag.
2. `git rebase -i 286a8bae~1`; change the first (`pick 286a8bae`) line
   to `reword`; save.
3. In the message editor, delete only the line `Co-authored-by: Claude
   <noreply@anthropic.com>`; save.
4. The rebase replays the 17 remaining commits unchanged (a text-only
   reword of an ancestor; no conflict expected).
5. Verify: no message in `origin/main..dev` matches
   `^\s*co-authored-by:\s*claude` (case-insensitive);
   `git diff 6ae1d85e dev` is empty (tree content identical); exactly
   the expected 18 (+1 for step 0) SHAs differ.
6. `git push --force-with-lease origin dev` — the dev-only pre-push
   hook runs the full-corpus sweep (expected to pass: CI `lint-corpus`
   is green on the identical tree).
7. PR #330 tracks the `dev` branch: its head updates automatically and
   its checks re-run (build matrix ~18 min, `lint-corpus`, commit
   messages). Poll `gh pr checks 330` until green (no `--watch`; per
   AGENTS.md, CI duration can exceed one tool timeout).
8. Resume from the merge gate: after explicit maintainer go-ahead,
   `bash scripts/release.sh pr-merge 0.41.0`, then the remaining stages
   `tag-push`, `publish-wait`, `release-notes` as usual. Every stage is
   idempotent; `scripts/release.sh status 0.41.0` shows the position.

Alternative (scripted, no editor):

```
git filter-branch -f --msg-filter \
  "grep -viE '^[[:space:]]*co-authored-by:[[:space:]]*claude' || true" \
  origin/main..dev
```

then the same verification and push. `filter-branch` keeps a backup
under `refs/original`; prune it after success. The `|| true` guards
grep's exit 1 for messages without a matching line (all other commits).

Caveats:

- Every other local clone or worktree that has `dev` checked out needs
  `git fetch origin && git reset --hard origin/dev` afterwards. The
  worktrees the precheck found on other branches (feat-250, feat-267,
  feat-270, feat-326) are unaffected.
- If the rewrite is accepted, record the adjudication in the SOP's
  `Updates` (the SOP's "never rewritten" sentence is about shipped
  history; this covers the unshipped dev window).
- A reword changes the release commit's SHA; the `pr-merge` stage keys
  off the branch state and the invariant, not the old SHA, so it needs
  no adjustment.

## Alternatives considered (not executed)

1. A legacy-SHA allowlist in `scripts/check-commit-messages.sh` (plus
   tests) merged as a normal PR to `dev` — a script change that adds
   clean commits to the window; more machinery than a single reword.
2. Bypassing or skipping the red check — contrary to the SOP ("A red
   build on `dev` or on the release pull request is never force-merged
   or skipped") and to the release protocol ("never merge a red PR");
   not a default option.

## State at stop (2026-12-25 07:47 +01:00)

- Stages complete: `resolve` (0.41.0), `precheck` (all green; deleted 3
  stale `origin` branches: `feat-245`, `feat-248-249-stale-docs`,
  `feat-253-md-line-offset`), `bump`, `changelog`, `commit-push`.
- `dev == origin/dev == 6ae1d85e` (release commit touching
  `pyproject.toml`, `uv.lock`, `CHANGELOG.md`), preceded by `c0d56057`
  (`uv.lock` revision 3 -> 5 normalization, committed per maintainer
  direction after the first `bump` attempt failed on the revision
  rewrite beyond the version line).
- `origin/main == 484d3938` (v0.40.0). PR #330 open and red (one failed
  check). No `v0.41.0` tag. Nothing published (TestPyPI, PyPI and the
  MCP Registry are untouched). Working tree clean apart from this
  document (step 0 above).
- Not run: `pr-merge`, `tag-push`, `publish-wait`, `release-notes`.
- Resume point if the rewrite is accepted: step 8 above.

## Unrelated observations

- The push output reports one Dependabot vulnerability on the default
  branch: https://github.com/dfch/biz.dfch.SpecMgr/security/dependabot/124
  (1 moderate) — not part of this block.
- `gh run view 51699372506 --log-failed` prints no output in this
  `gh` build; the run annotations carry the finding (see Findings).

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-25 07:47:40.995+01:00 - Recorded the v0.41.0 release block; awaiting the decision on the reword

Created during the v0.41.0 release run at the merge gate: PR #330 is
red on the "No Co-authored-by trailer for Claude" check because of a
trailer in squash commit `286a8bae` (dev-only, predating the check).
The release is stopped before `pr-merge`; nothing is published. The
finding, the cause, and the proposed rewrite solution (with
alternatives) are recorded here for examination and decision.
