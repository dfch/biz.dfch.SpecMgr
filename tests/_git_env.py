# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared git-environment sanitizer for tests that spawn `git`/`bash` in throwaway repositories.

Moved, unchanged, from `tests/test_release_sh.py` (feat-240-full-corpus-lint,
Phase 150 S1), so `tests/test_pre_push_dev_only_sh.py` no longer imports a
private helper of another test module. The consumers are
`tests/test_release_sh.py` and `tests/test_pre_push_dev_only_sh.py`.
"""

import os


def clean_git_env() -> dict[str, str]:
    """A copy of the current environment with every `GIT_*` variable removed.

    Every `git`/`bash` subprocess a test spawns for its own throwaway fixture
    repos must use this, never the ambient environment unmodified: when the
    suite itself runs as part of `git commit`'s own pre-commit hook (the exact
    way an agent hits this), git exports `GIT_DIR`/`GIT_INDEX_FILE`/
    `GIT_WORK_TREE`/`GIT_PREFIX`/`GIT_CONFIG_PARAMETERS` (and friends) into the
    hook's whole process tree -- pre-commit, then `pytest`, then every
    subprocess it spawns. Left unsanitized, those variables silently redirect a
    fixture's "fresh temp repo" git commands onto the *real* enclosing
    repository instead (e.g. `checkout -b dev` then hits the real repo's
    actual `dev` branch and fails with "fatal: A branch named 'dev' already
    exists.", or a fixture commit collides with the real commit-in-progress's
    staged-only index lock file) -- confusing failures with nothing to do with
    the fixture's own git history.
    """
    result = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return result
