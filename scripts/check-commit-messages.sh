#!/usr/bin/env bash
# Check the messages of a range of commits with the commit-msg hooks of
# .pre-commit-config.yaml (feat-297): the same check as the local
# commit-msg hook `no-claude-co-author`, for the server side (CI, see
# .github/workflows/commit-messages.yml) and for commits made without the
# hook installed.
#
# Usage:
#   scripts/check-commit-messages.sh <revision range>
#
# Examples:
#   scripts/check-commit-messages.sh origin/dev..HEAD
#   scripts/check-commit-messages.sh "$BASE..$HEAD"
#   scripts/check-commit-messages.sh "$SHA^!"     # one commit only
#
# Run it from the repository root of a clean checkout: pre-commit uses the
# .pre-commit-config.yaml of the current checkout and refuses to run while
# that file has unstaged changes.
#
# Needs git and uv on the PATH. pre-commit itself comes from the locked
# dev dependencies (`uv sync --frozen --extra dev`) and runs through
# `uv run --frozen`.
set -euo pipefail

range="${1:?usage: $0 <revision range>}"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# Resolve the range first, so an invalid range fails the script instead
# of checking nothing.
git rev-list "$range" > "$tmp/commits"

checked=0
failed=0
while read -r sha; do
  [[ -z "$sha" ]] && continue
  git log -1 --format=%B "$sha" > "$tmp/message"
  checked=$((checked + 1))
  if ! uv run --frozen --all-extras pre-commit run --hook-stage commit-msg \
      --commit-msg-filename "$tmp/message" > "$tmp/output" 2>&1; then
    echo "::error::commit $sha: the commit message failed a commit-msg hook"
    git log -1 --format='  %h %s' "$sha"
    sed 's/^/  /' "$tmp/output"
    failed=$((failed + 1))
  fi
done < "$tmp/commits"

echo "checked: $checked, failed: $failed"
(( failed == 0 ))
