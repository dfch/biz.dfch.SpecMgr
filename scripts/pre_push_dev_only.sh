#!/usr/bin/env bash
# Pre-push guard: run the given command only for a push of HEAD to dev.
#
# Usage (as a pre-commit hook entry at the pre-push stage):
#   scripts/pre_push_dev_only.sh <command> [args...]
#
# pre-commit sets PRE_COMMIT_REMOTE_BRANCH and PRE_COMMIT_TO_REF for a
# pre-push hook from one ref of the push: the first ref, in the order git
# passes them, that is not a deletion and has something new to check.
# When the push carries the remote's whole history (for example dev
# pushed to an empty remote), pre-commit sets PRE_COMMIT_REMOTE_BRANCH
# but no PRE_COMMIT_TO_REF. This guard (feat-240-full-corpus-lint) is
# generic; the command it runs is named by the hook entry in
# .pre-commit-config.yaml, not here.
#
#   1. The pushed remote branch is not dev: exit 0, no output, the
#      command does not run (REQ-006).
#   2. The pushed commit is known and is not the checked-out HEAD: exit 1
#      with a message naming the fix (REQ-007). The command reads the
#      working tree, so it would report on content other than what is
#      pushed. When no pushed commit is known (the whole-history case
#      above), there is nothing to compare, and the command runs on the
#      working tree as it is (step 3).
#   3. Otherwise run the command with SPECMGR_DOCS_DIR and
#      SPECMGR_FEAT_DIR set to the repository's own tree (REQ-008).
#      python-dotenv never overrides a variable that is already set, so
#      neither the environment nor a local .env can redirect it. Hooks
#      run from the repository root, so the relative values resolve to
#      this repository's tree, the same tree CI checks by default.
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "pre_push_dev_only.sh: no command given (usage: scripts/pre_push_dev_only.sh <command> [args...])" >&2
  exit 2
fi

if [ "${PRE_COMMIT_REMOTE_BRANCH:-}" != "refs/heads/dev" ]; then
  exit 0
fi

to_ref="${PRE_COMMIT_TO_REF:-}"
if [ -z "$to_ref" ]; then
  echo "pre-push (dev only): the push carries the remote's whole history and names no pushed commit; checking the working tree." >&2
  exec env SPECMGR_DOCS_DIR=docs SPECMGR_FEAT_DIR=.specmgr/feat "$@"
fi

head_ref="$(git rev-parse HEAD)"
if [ "$to_ref" != "$head_ref" ]; then
  {
    echo "pre-push (dev only): refusing to push ${to_ref} to dev: it is not the checked-out HEAD (${head_ref})."
    echo "The check reads the working tree, not the pushed commit, so it cannot check this push."
    echo "Fix: check out the commit you push to dev and push it as HEAD (git push <remote> HEAD:dev),"
    echo "or bypass the local check with git push --no-verify (CI still checks every push to dev)."
  } >&2
  exit 1
fi

exec env SPECMGR_DOCS_DIR=docs SPECMGR_FEAT_DIR=.specmgr/feat "$@"
