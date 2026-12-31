# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Upgrade notes

This note covers feat-349-de-ss (GitHub issue #349).

- **Upgrade every SpecMgr install that reads or writes German `sop`
  documents together**, MCP servers included. A German `sop` variant with
  the new heading `## Sicherheit und Vorsichtsmassnahmen` fails to parse in
  SpecMgr 0.41.1 and older with the mirror of the error under `### Changed`
  below, the same text naming `## Sicherheit und Vorsichtsmassnahmen`.
- While versions are mixed, use the canonical English heading
  `## Safety and Precautions`, which every version accepts in a variant.
- Do not repair such a document with SpecMgr 0.41.1 or older: the error is
  about a section that version does not know, and its repair flow may
  delete the section. Upgrade instead.

### Changed

- **BREAKING**: the German heading table spells the `sop` heading
  `Safety and Precautions` with "ss": `Sicherheit und Vorsichtsmassnahmen`,
  no longer `Sicherheit und Vorsichtsmaßnahmen` (feat-349-de-ss, GitHub
  issue #349). Repositories that adopt SpecMgr write German with "ss"
  (Swiss Standard German orthography has no `ß`). A table maps one spelling
  per heading and the lookup is an exact match, so a German `sop` variant
  that still has the `ß` heading fails to parse with:

  ```text
  Sop > Procedure: expected Procedure (heading 'Procedure'), found no match; ... begins with:
  ## Sicherheit und Vorsichtsmaßnahmen
  ```

  Fix it by renaming the heading to `## Sicherheit und Vorsichtsmassnahmen`
  or by writing the canonical `## Safety and Precautions`; do not delete the
  section. No `de.json` key contains `ß` or `ẞ` any more; the heading-table
  drift test enforces it with a per-language key rule, and `specmgr://i18n`
  section 3.2 states the German spelling rule.

### Fixed

- **The release script's PR-checks wait covers a full CI matrix run and its timeout names the
  pending checks** (v0.41.1 finding). The `pr-merge` stage's PR-checks wait timed out after a
  20-minute budget while the `pull_request`-triggered second run of the same "Lint and Test"
  matrix was still in flight — nothing was red (`build (3.11)` alone ran 23 m 47 s). The budget
  is now `PR_CHECKS_TIMEOUT_MIN=40`, matching the dev-CI wait, and the timeout error names the
  still-pending checks with their job URLs. The `bump` stage's `uv.lock` assertion no longer
  leaks a `grep` warning.

## [0.41.1] - 2026-12-27

### Fixed

- **The SPDX listing steps run `reuse` with `--all-extras`** (feat-345, GitHub issue #345). The
  "Generate the SPDX listing (feat-318)" step of the `create-github-release` job in
  `.github/workflows/publish.yml` and its smoke copy in `.github/workflows/ci.yml` invoked
  `uv run --frozen reuse spdx ...` without `--all-extras`, while `reuse` lives in the `test`
  extra. On the v0.41.0 release uv therefore recreated the job's venv with base dependencies
  only, and the step failed with `error: Failed to spawn: reuse` — the release had to be
  completed manually under the SOP. Both commands now carry `--all-extras`, pinned by a guard
  test (`tests/test_spdx_workflow_pins.py`).

## [0.41.0] - 2026-12-27

### Upgrade notes

These notes cover feat-307 and feat-326 (DEC
e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2), which ship together.

- **Upgrade every SpecMgr install together**, MCP servers included: every
  CLI, every `specmgr mcp` server and every agent harness that reads or
  writes the same documents.
- A document that uses the new sections (`### Other Artifacts`, or
  `## Related Artifacts` in `rsk`, `prb`, `uc` or `vcr`), or a `set` whose
  `## Items` uses `SOP`, `TSK` or `SET`, fails in SpecMgr 0.40.0 and older
  with a body-structure error, and a `uc` document at `2.1.0` fails there
  with a version error, as `2.0.0` already does. Do not repair such a
  document with SpecMgr 0.40.0 or older: its repair flow may delete the
  section or set the version back. Upgrade instead.
- Documents whose `version` was raised by hand under SpecMgr 0.40.0 or
  older (which accepted any `1.x.y`, for example `1.4.0`) are now reported
  as `written with a newer schema version`. Nothing in the document tells
  a hand edit from a newer SpecMgr, so the repair routes ask first; once
  the user confirms the hand edit, set only the `version:` line to the
  current version the error names.
- The new reference tags `SOP`, `TSK` and `SET` also match path-like tokens
  such as `tsk-<uuid>` or `sop-<uuid>` (the scanner is case-insensitive and
  accepts a dash), as `dec-<uuid>` already does; a token that points at a
  deleted document shows as an unresolved reference. Check the reference
  graph of your documents after the upgrade for new edges and new
  `UNRESOLVED` nodes.

The next note covers feat-338-python-3-14 (GitHub issue #338).

- **Developers: rebuild `.venv` on Python 3.14.11** after pulling:
  `.python-version` is now `3.14`, so run
  `uv sync --frozen --all-extras --python 3.14.11` (it rebuilds `.venv` on
  Python 3.14.11, and later plain `uv sync`/`uv run` calls keep it), and run
  `uv run --frozen --all-extras pre-commit install` again from the main
  checkout if a hook then fails (the shared `.git/hooks` point at the main
  checkout's `.venv`). Keep the main checkout's `.venv` on 3.14.11: the
  `specmgr docs` pre-commit hook runs on the interpreter of `.venv`, and on
  another 3.14 patch release the inherited standard-library docstrings in
  `docs/api/` differ from CI's 3.14.11 output, so the hook and CI can
  disagree.

These notes cover feat-331 (GitHub issue #331, see "Fixed").

- A document stored with CRLF line endings is written with LF the next
  time SpecMgr writes it (any write tool; `mdformat` only when it
  reformats). If such a document was committed with CRLF (a Windows
  checkout without `core.autocrlf` or a `.gitattributes` rule), git shows
  every line of it as changed, once. SpecMgr has no command that converts
  all stored documents at once.
- Text submitted with `\r\n` or a lone `\r` is stored with `\n`, so the
  stored bytes of such `content` differ from the submitted bytes. Every
  read already returned `\n` only.
- A usecase or package diagram committed from a use case with a
  soft-wrapped actor paragraph or `Related Use Cases` bullet changes:
  `specmgr diagram uc --check` reports a diff until you regenerate it
  with `specmgr diagram uc`.

### Added

- **Related Artifacts for more document types, every type a reference
  tag, and minor schema versions with a schema history**
  (feat-326-related-artifacts, GitHub issue #326; DEC
  e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC
  c9bd618f-8cf6-4edf-a759-fd81da4c4919). Additive: no section is replaced
  and every existing document still parses. Read the upgrade notes above.
  - `### Other Artifacts`: a new optional, last sub-section of
    `## Related Artifacts` in `req`, `gol`, `dec` and `sop` (in `sop`
    before `### Sops`, which stays last). It is a bullet list of
    `<TAG> <id>: <title>` items with optional notes that accepts any
    reference tag (also the tags that have their own sub-section; the
    prompts prefer the typed sub-section), `FEAT` with the full
    `feat-NNN-slug` or the bare `feat-NNN` id; a duplicate `(tag, id)`
    within the list is rejected, and an error names the item by its
    position and its first 40 characters, then the accepted tags. The
    shared base classes `RelatedArtifactsBase` and `OtherArtifactsBase`
    live in `models/md/common_sections.py`.
  - `## Related Artifacts`: a new optional section, with the optional
    sub-sections `### Requirements`, `### Decisions`, `### Goals`,
    `### Risks` and `### Other Artifacts`, in `rsk` (after `## Source`),
    `prb` (after `## References`, which stays free-form), `uc` v2 (after
    `## Open Issues`; `### Related Use Cases` is unchanged, and the UC
    rulebook `specmgr://uc/plantuml` §2.12 lists the section as ignored
    content, so the diagrams do not change) and `vcr` (after
    `## Acceptance Criteria`). `sysrs`, `qa`, `tsk`, `txt`, `set`, `svg`
    and `feat` get no section.
  - Every document type is a reference tag: `SOP`, `TSK` and `SET` join the
    vocabulary (15 tags, one per type), so `list_references` resolves them,
    the reference graph draws their edges (palette unchanged; dated note in
    `specmgr://reference-graph`) and a `set`'s `## Items` accepts them; a
    set may list another set or itself. This reverses feat-173 REQ-007 for
    `SET`. The vocabulary has one source, `models/md/_reference_tags.py`,
    from which the reference scanner, the `set` item pattern, the
    `### Other Artifacts` pattern and the `list_references` description are
    derived; a test fails for a registry type that is neither a tag nor in
    the opt-out list (empty) with a reason.
  - Schema versions: the exact feat-307 check becomes the history-based
    read rule (see the amended feat-307 entry): `req`, `gol`, `dec`, `sop`,
    `rsk`, `prb`, `vcr` and `set` move to `1.1.0` and `uc` to `2.1.0`
    (minor bumps; `1.0.0`/`2.0.0` documents stay valid and move to the new
    version on their next write; the version does not gate content), the
    packaged templates and examples carry the new versions, and `sysrs`,
    `qa`, `tsk`, `txt`, `svg` and `feat` keep theirs.
  - The resource template `specmgr://schema-history/{type}`
    (`text/markdown`, all 15 types) serves each type's schema history: per
    version what changed, the sections it introduced, whether existing
    documents must change, and the conversion, which always starts with
    "set only `version`, then `validate(full=True)`". Every history-signature
    error names this URI.
  - Version errors carry the two frozen signatures
    `written with a newer schema version` and
    `not a version in the schema history`; every place that gives version
    or repair advice (the `repair` prompt, skill, agent and `/repair`
    command, the `update_req`/`update_prb` recovery flows, every
    `update_<type>` prompt, the `svg` rules and skill) branches on them:
    the newer one stops and asks the user with the `question` tool
    (upgrade SpecMgr and touch nothing; after a hand edit set only the
    `version:` line; unsure: change nothing), the history one follows the
    schema history; a body error about an unknown section may come from a
    newer SpecMgr, so no route deletes a reference section only to make
    `validate` pass.
  - `specmgr lint` reports a document with the newer signature as failed
    (exit 1) with the line `upgrade SpecMgr: written with a newer schema
    version; /repair only if the version was raised by hand` before the
    `/repair` pointer, and `adopt_svg` with an `id` whose stored block fails with the
    newer signature writes nothing and returns `ValidateResult(valid=False)`
    with the signature message (both detected structurally, through
    `SchemaVersionNewerError`).
  - A packaged schema history that cannot be loaded (a packaging error of
    SpecMgr, not of a document) raises a plain `RuntimeError` on every
    read and write channel, e.g. `validate`, `parse_<type>`, `get_<type>`,
    `list_<type>`, `create_<type>`, `update`, `edit`, `set_status`,
    `set_classification`, the schema tool and resource and `specmgr lint`,
    and is never reported as a `version` error of the document.
  - The write tools `update`, `edit`, `set_status`, `set_classification`,
    `set_feat_id` and `adopt_svg` return the frontmatter with the version
    they wrote, so a document stored at an older accepted version returns
    the current version, as in the file (`set_status` with an unchanged
    status writes nothing and returns the stored version).
  - Templates, examples and the `create_<type>`/`update_<type>` prompts of
    the eight section types show and explain the section; the `de`/`fr`
    heading tables map `Weitere Artefakte`/`Autres artefacts`, and
    `specmgr://i18n` names the reference-tag lines as never translated.
- **REUSE compliance, an SPDX listing on every release, and a checked
  `NOTICE`** (feat-318-reuse, GitHub issue #318; DEC
  c7fd27ef-9d7c-4416-a3b8-08718c507a3c).
  - `REUSE.toml` declares the license and copyright of every file without
    a header of its own; no header is written into any document. `LICENSES/`
    holds the AGPL-3.0-only, MIT and CC-BY-4.0 texts; the Code of Conduct
    (CC-BY-4.0), the adapted Structurizr skill text (MIT) and the harness
    bundle that contains it (AGPL-3.0-only AND MIT) carry their own
    annotations. `reuse` 6.3.0 is in the `test` extra.
  - Local: the pre-commit hooks `reuse-lint-file` (staged files),
    `reuse-lint` (the full check when `REUSE.toml` or `LICENSES/` change)
    and `check-notice`. CI ("Lint and Test"): the full `reuse lint`, the
    `NOTICE` check, and the release's `reuse spdx` command as a smoke step.
  - Release: the publication workflow attaches
    `biz-dfch-specmgr-<version>.spdx` to the GitHub release;
    `scripts/release.sh` runs `reuse lint` and `scripts/check_notice.py` in
    `precheck`, and `release-notes`/`status` require the `.spdx` asset.
  - `NOTICE` lists every direct runtime dependency, now including
    `fastembed` (Apache-2.0, with its NOTICE text), and the third-party text
    bundled in the package; it ships in the wheel and the sdist
    (`license-files`). `scripts/check_notice.py` fails on a missing,
    left-over or license-mismatched entry.
- **Commit messages must not carry a `Co-authored-by: Claude` trailer**
  (feat-297-no-claude-co-author, GitHub issue #297).
  - Local: a `commit-msg` pre-commit hook, `no-claude-co-author`, rejects
    a commit message with a line matching `^\s*co-authored-by:\s*claude`
    (case-insensitive); other co-authors and other mentions of the word
    (`CLAUDE.md`, prose) pass. `.pre-commit-config.yaml` now declares
    `default_install_hook_types: [pre-commit, pre-push, commit-msg]`;
    existing clones re-run `uv run --frozen --all-extras pre-commit install`
    once (from the main checkout, since worktrees share `.git/hooks/`).
  - `scripts/check-commit-messages.sh <revision range>` runs the
    commit-msg hooks over the message of every commit in a range, names
    each failing commit, prints a `checked: N, failed: M` summary and
    exits 1 on any failure.
  - CI: the new workflow "Commit messages"
    (`.github/workflows/commit-messages.yml`) runs the script on every pull
    request and on every push to `dev` and `main`, so the message of a
    squash-merge commit is checked too. Existing history is not re-checked.
    The three older squash-merge commits that carried such a trailer lost
    it in a one-time history rewrite on 2026-12-26: every commit from the
    squash commit of PR #268 on has a new SHA, and so have `main` and the
    tags `v0.39.0` and `v0.40.0`. The file contents of every commit and
    the published packages are unchanged. A clone made before that date
    is fetched again and reset (`git fetch origin --tags --force`, then
    `git reset --hard origin/dev` on `dev`), never merged.
- **Full-corpus `specmgr lint` on every push to `dev`**
  (feat-240-full-corpus-lint, GitHub issue #240): a schema or parser
  change that breaks a document nobody touched is now caught on the push
  that brings it to `dev`, instead of passing every change-scoped gate.
  - CI: the "Lint and Test" workflow gains the `lint-corpus` job, which
    runs `specmgr lint --all` (Python 3.14.11 since feat-338-python-3-14,
    `timeout-minutes: 20`) on
    every push to `dev` and on a manual run on any branch; it never runs
    for pull requests, other branches or tags (the job shows as skipped
    there). It runs in parallel with the `build` jobs. Because
    `scripts/release.sh` waits for the dev push run of this workflow on
    its bump commit, a document that fails to parse cannot reach `main`.
  - CI: the workflow gains a `workflow_dispatch` trigger, so it can be
    started by hand on any branch.
  - Local: a dev-only pre-push hook, `specmgr-corpus-sweep` (the only
    hook at the pre-push stage; every other hook stays at the pre-commit
    stage via `default_stages`), runs the same sweep through the new guard
    `scripts/pre_push_dev_only.sh`: a push to any other branch exits at
    once, a push to `dev` of a commit other than the checked-out `HEAD`
    is refused (the sweep reads the working tree), a push that carries
    the remote's whole history (e.g. `dev` pushed to an empty remote)
    is checked against the local side of the refspec instead (refused
    when it resolves to a commit other than `HEAD`, otherwise swept as
    the working tree is), and the
    sweep always reads the repository's own `docs/` and `.specmgr/feat/`
    whatever the environment or a local `.env` says.
    `.pre-commit-config.yaml` now declares
    `minimum_pre_commit_version: '3.2.0'` and
    `default_install_hook_types: [pre-commit, pre-push]`.
    Limitations of the local hook (CI covers each): pre-commit checks one
    ref per push, the first one (in the order git passes them, not the
    command-line order) that is not a deletion and has something new to
    check, so push `dev` on its own; a push that creates `dev` on a remote
    at commits the remote already has runs no pre-push check at all (a
    fast-forward of an existing `dev` is checked); untracked documents and
    staged but uncommitted changes in the working tree are swept too
    (pre-commit stashes only unstaged changes); every push fails while
    `.pre-commit-config.yaml` has unstaged changes or the index has
    unmerged paths; a stale `INSTALL_PYTHON` pointer in the shared hooks
    now also breaks `.git/hooks/pre-push`. `git push --no-verify`
    bypasses the hook.
  - **Action required for existing clones:** run
    `uv run --frozen --all-extras pre-commit install` once again, from
    the main checkout (not a worktree), to install the pre-push hook.

- The repository-only pre-release agent acceptance test `evals/agent-test/`
  (feat-277-agent-test, GitHub issue #277), started by hand with
  `uv run --frozen python evals/agent-test/run.py --ref <commit>` plus
  `--oc-host <host>` (the oc-farm host of the OpenCode part) or
  `--skip-opencode`: Claude
  Code, run headless in a hardened rootless-Docker container (egress
  allowlist, no capabilities, resource limits, the subscription token as its
  only secret), works through a scripted plan of 26 areas against a commit
  that is not yet released (every MCP tool, resource, resource template and
  prompt, every CLI command, the harness install, the `similarity` extra, a
  real PlantUML backend and the `sse`/`streamable-http` transports). The
  verdict comes from deterministic checks of the transcripts and the data
  directory, never from the agent's report (`pass` exit 0, `fail` exit 1,
  `pass-with-review` exit 3 for a step the agent reported as failed although
  its check held); a coverage check fails the run for any registered item the
  plan did not exercise. An optional OpenCode part checks on an oc-farm host,
  without a model call, that OpenCode serves the same surface and lists the
  installed commands, agents and skills (`--skip-opencode` skips it). The run
  writes `report.md`/`report.json`, the transcripts and the check results to
  `evals/agent-test/work/<run-id>.results/`, and a small run record, the one
  file meant to be committed, to `evals/agent-test/results/`. Not part of the wheel or the sdist, never
  imported from `src/`, no new dependency; unit tests in
  `tests/evals/agent_test/` with a stub driver. See
  `evals/agent-test/README.md`.

### Changed

- **The project is licensed under AGPL-3.0-only** (feat-322-license, GitHub
  issue #322; DEC a19d1390-b71d-41f3-99a9-3dce605f81b1). Earlier releases
  declared AGPL-3.0-or-later. `pyproject.toml`, `REUSE.toml`, `NOTICE` and
  the documentation declare AGPL-3.0-only; `LICENSES/` holds
  `AGPL-3.0-only.txt`, a byte copy of the root `LICENSE`. Every Python file
  starts with two SPDX lines (`SPDX-FileCopyrightText`,
  `SPDX-License-Identifier`) instead of the 16-line GNU notice;
  `scripts/check_license_headers.py` checks them, from a test and from the
  new pre-commit hook `license-headers` over every staged Python file.

- **BREAKING**: the frontmatter `version` is now the schema version of
  the document type, not a revision of the document, and is checked on
  read against the type's schema history (feat-307-per-type-schema-version,
  GitHub issue #307, DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919, amending DEC
  bc5e18ad-6bbf-4265-bae4-3e34984a2d29; the read rule amended before any
  release by feat-326-related-artifacts, GitHub issue #326, DEC
  e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2). Each of the 15 document types
  declares its current `SCHEMA_VERSION` explicitly (`uc` `2.1.0`, `qa`
  `2.0.0`, `sysrs`/`tsk`/`txt`/`svg`/`feat` `1.0.0`, every other type
  `1.1.0`, see the feat-326 entry above) and names its packaged schema
  history (`<domain>/data/<d>_schema_history.md`, served as
  `specmgr://schema-history/<type>`). A schema version is `MAJOR.MINOR.0`
  (no patch level); the versions accepted on read are exactly the entries
  of the history for the current major (for example `1.1.0` and `1.0.0`),
  and the current version is the newest of them. A document (EN or a
  language variant) whose `version` is not an accepted version, or that
  has no `version` key, fails on every read channel (`get_<type>`,
  `list_<type>` failed row, `parse_<type>`, `validate(full=True)`, the
  generic mutation tools, `specmgr lint`, `list_languages`,
  `check_translation_drift`) with an error of the field `version`
  (`field 'version'`) that starts with one of two fixed signatures (the
  exact texts are frozen in DEC e8e4dfc1):
  - `written with a newer schema version` for a major or minor higher than
    any accepted version (a newer SpecMgr wrote the document, or the
    version was raised by hand): upgrade SpecMgr and edit nothing, or, if
    the user confirms a hand edit, set the line to the current version;
  - `not a version in the schema history` (with the expected version and
    `specmgr://schema-history/<type>`) for a missing key, a missing or
    empty frontmatter, a blank, non-string or malformed value (`1.1`,
    `1.01.0`, `v1.1.0`, `1.0.1`, a YAML number such as `version: 2`, which
    is read as the string `'2'`), an older major or a version the history
    does not list: set only the `version:` line to the expected value (or
    add it), validate, and convert the body by the schema history only if
    that fails.

  A missing key is reported together with every other frontmatter error,
  and a document with no (or an empty) frontmatter block is told to add a
  `---` delimited block holding `version`. Before, any `1.x.y` was accepted
  and a missing key defaulted. Four kinds of existing documents now fail
  until repaired:
  - `uc` and `qa` documents that carry `version: 1.0.0` (an older major;
    expected `2.1.0` and `2.0.0`);
  - documents with a hand-changed patch level such as `1.0.1` (history
    signature);
  - documents with a hand-raised version above the current one, such as
    `1.4.0` (newer signature; see the upgrade notes);
  - documents without a `version` key, including documents with no
    frontmatter block at all.

  There is no migration tool: fix only the `version:` line by hand,
  change nothing else; the `repair` prompt, skill, agent and `/repair`
  command, and the `update_req`/`update_prb` recovery flows allow exactly
  this one frontmatter change and branch on the two signatures (the newer
  one stops and asks the user with the `question` tool; it does not count
  as a repair attempt of the feat-306 exit rule), every other update
  prompt sends a `ParseFailureResult` to the `repair` prompt, and for
  `svg` a `version`-only defect is fixed by hand in the block (not with
  `adopt_svg`, so `status` and `classification` are kept). Every SpecMgr
  write writes the type's `SCHEMA_VERSION`, so a document at an older
  accepted version moves to the current version on its next write (a
  `set_status` with an unchanged status writes nothing); the create
  tools, `adopt_svg` and the `svg` composition no longer pass `version`.
  The generated JSON schemas (`docs/<type>_schema.json` and the
  `get_<type>_schema` copies) now carry `version` with `default` equal to
  the type's current schema version and an `enum` of the accepted
  versions, and list it in `required` (`svg`: `["id", "version"]`);
  `$comment` is unchanged. Removed from `biz.dfch.specmgr.models.md`:
  `CURRENT_SCHEMA_VERSION`, `SCHEMA_MAJOR_VERSION` and
  `validate_schema_version()`; added `checked_schema_version()` (checks an
  explicit version against the type's `SCHEMA_COMMENT_VERSION` major at
  import), which replaces the `schema_version_from_token()` of earlier
  feat-307 builds. This repository's packaged `uc`/`qa` templates and
  examples, its `qa` documents and its test fixtures are repaired; the
  parse-perf corpus is re-pinned under the same DEC.

- `.python-version` now says `3.13` instead of the exact `3.13.13`
  (feat-277-agent-test, GitHub issue #277): a container or host that
  ships another 3.13 patch release (the oc-farm image has 3.13.5) can
  run a checkout with `uv run --frozen` without a managed-Python
  download. The CI drift checks keep their explicit `--python 3.13.13`.
  (feat-338-python-3-14 moves both on to `3.14` and `3.14.11`, see below;
  `.python-version` stays minor-only, so a host with another 3.14 patch
  release still needs no download, but a 3.13 image such as oc-farm's no
  longer matches it and relies on its own `UV_PYTHON` setting.)

- **Python 3.14 is supported and is the default** (feat-338-python-3-14,
  GitHub issue #338). `pyproject.toml` declares the classifier
  `Programming Language :: Python :: 3.14`; `requires-python` stays
  `">=3.11"`, and no dependency changed (`uv.lock` is unchanged).
  - The CI test matrix is 3.11, 3.12, 3.13 and 3.14.
  - `.python-version` says `3.14` (minor only, as before), so the local
    development default is Python 3.14.
  - Every exact interpreter pin is `3.14.11` (the interpreter of
    biz.dfch.GraphMgr) instead of `3.13.13`: the generated-documentation
    drift checks, the coverage badge and the pull-request `specmgr lint`
    step of "Lint and Test" (all in the 3.14 matrix entry, with
    `--python 3.14.11`), its `plantuml-parser` and `lint-corpus` jobs, the
    "Commit messages" workflow, the agent-test container image
    (`python:3.14.11-slim`, the container Python `3.14`) and the c4-skills
    harness Python. The
    `publish.yml` release jobs stay on 3.11. The `reuse lint`/`NOTICE`
    checks run in the 3.14 matrix entry on its own interpreter (no exact
    pin), and the `reuse spdx` smoke step on 3.11 and 3.14.
  - `docs/api/` is regenerated on 3.14.11; the only differences from 3.13.13
    are the inherited standard-library members (the
    `add_note`/`with_traceback` of the project exceptions, the `str` methods
    of `AliasType`), whose signatures and docstrings differ by version.
  - evals: the host Python pin is part of the c4-skills version tuple, so
    its hash changes and every cached c4-skills `none`/`upstream` result is
    invalidated (a new baseline run is needed); recorded results are
    unchanged.
  - Developers: see the Python 3.14 note under Upgrade notes.

- **CI concurrency of "Lint and Test"** (feat-240-full-corpus-lint): the
  concurrency group now includes the event, so a manual run and a push run
  never cancel each other, and every run on `dev` has a group of its own
  (the run id in place of the ref), so no run on `dev` is ever cancelled:
  GitHub keeps at most one running and one pending run per group and
  cancels an older pending run when a newer one arrives, whatever
  `cancel-in-progress` says. Every push to `dev` gets a complete run;
  pull-request and other branch runs still cancel their older runs.
- **`scripts/release.sh`** (feat-240-full-corpus-lint) pushes its bump
  commit with `SKIP=specmgr-corpus-sweep`, so a release runs the sweep
  once, in CI; every other pre-push hook still runs.

### Fixed

- `specmgr docs` generates the same API pages on every Python version
  apart from inherited standard-library members (feat-338-python-3-14):
  it no longer lists the PEP 649 module function `__annotate__` that
  Python 3.14 adds (the PEP 562 `__getattr__`/`__dir__` stay listed), and
  it skips pydantic's parametrized-generic copies such as
  `PagedResult[UcSummary]`, which Python 3.13 exposed as module globals and
  3.14 does not. `biz.dfch.specmgr.general.models.paged_result.md`
  therefore documents only the generic `PagedResult` (7610 to 458 lines);
  the 16 removed sections were copies of it apart from their headings.
  The test helpers that read class annotations use
  `inspect.get_annotations`, since `vars(cls)["__annotations__"]` is empty
  on 3.14 (PEP 649/749).

- **Every file specmgr writes has LF line endings, on every platform**
  (feat-331-line-endings, GitHub issue #331). On Windows the writers stored
  CRLF, since `Path.write_text` without `newline=` translates every `\n` to
  `os.linesep`; text submitted with `\r\n` or a lone `\r` (the `content` of
  `create_<d>`, `update` and `create_svg`, `edit`'s `new_str`) was stored
  byte for byte on every platform. Every text write (the 15 domain writers,
  the `mdformat` MCP tool and the CLI generators) now goes through the new
  private helper `biz.dfch.specmgr._textio.write_text_lf`, which turns
  `\r\n` and a lone `\r` into `\n`, encodes the text as UTF-8 and writes
  bytes. A file stored with CRLF becomes LF the next time specmgr writes it;
  `mdformat` (tool and command) still writes only when the formatting
  changes, so an already formatted CRLF file stays as it is. The `svg`
  writer keeps its temporary file and `os.replace`. An AST test
  (`tests/test_text_write_guard.py`) fails on the common text-write forms
  in `src/` (`write_text`, a text-mode `open`); it is a lint, not a proof.
  - An `update` (or any write) with text holding a lone surrogate, which
    `validate` accepts, no longer empties the stored document: the text is
    encoded before the file is opened, so the write fails with
    `UnicodeEncodeError`, an existing file keeps its bytes, and a create
    leaves no new document. `create_feat` encodes before it creates the
    feature folder, so it leaves no empty `<id>/` folder and a corrected
    retry with the same id succeeds; a sharded domain's create may leave an
    empty shard directory, which is harmless.
  - The PlantUML renderers (reference graph and UC diagrams) escape a CR in
    a single-line emission (a title, a label, a note) as the two-character
    `\n`, like an LF, so a CR in the diagram title override (`specmgr
    diagram refs --title`, `get_reference_diagram(title=...)`) no longer
    breaks the `@startuml` line or makes `--check` report a permanent diff.
    Both rulebooks (`specmgr://uc/plantuml` §2.4, `specmgr://reference-graph`
    §5.1) record the rule as a dated amendment note.
  - The UC renderers now apply the frozen §2.4 single-line escape to every
    single-line context: the actor, participant and usecase declarations,
    the edge labels, the unresolvable-reference note, the `@startuml` titles
    and the `alt` conditions. A soft-wrapped primary or secondary actor
    paragraph or `Related Use Cases` bullet used to emit a raw newline that
    broke the PlantUML line; it is now the two-character `\n`. So a usecase,
    package or sequence-skeleton diagram committed from such a UC changes,
    and `specmgr diagram uc --check` reports it until it is regenerated.

- The local pre-commit hooks, the `reuse lint` step of `scripts/release.sh
  precheck` (and its manual fallback in the release SOP), and the developer
  commands in `README.md`/`AGENTS.md`/`CONTRIBUTING.md` that run a tool from
  an extra use `uv run --frozen --all-extras`, so uv installs a tool that was
  added to an extra by itself. Before, a checkout synced before such a change
  failed with "Failed to spawn: reuse" after feat-318 (`uv run` without
  `--all-extras` does not install extras). `CONTRIBUTING.md` now runs the
  tests with `pytest`, like CI. `tests/test_pre_commit_all_extras.py` checks
  every uv call of a local hook against the rule.

- The remaining repository commands that run a tool from an extra use
  `uv run --frozen --all-extras` too (feat-327-all-extras-followups, GitHub
  issue #327): the `pre-commit install` instructions in `README.md`,
  `AGENTS.md` and `.pre-commit-config.yaml`, the pre-commit call of
  `scripts/check-commit-messages.sh`, the steps of SOP 1e6d965c and SOP
  f772476e, the comment in `REUSE.toml`, the harness agents
  `phase-implementer` and `phase-orchestrator` (which now run the tests with
  `pytest`), the hints of `specmgr coverage-badge`, which now names the
  `pytest` command of the hook, and the vulture command quoted in the source
  docstrings. The CI paragraph of `AGENTS.md` says CI runs the tests with
  `pytest`, not `unittest`, and `CONTRIBUTING.md` no longer lists `unittest`
  as a prerequisite. `tests/test_pre_commit_all_extras.py` now checks every
  command hook (every `language` except `pygrep` and `fail`), `bash -c`
  scripts included, and reads every `uv`/`uvx` shell word as a call, wherever
  it stands (also behind a script, after `;` or after `python -m`), except
  the value of a uv option; it reads the uv options from a closed allowlist
  (uv 0.13.4, pinned in `uv.lock`), rejects an option that is not on it as
  unknown and skips the rest of that call, rejects a hook that undoes the
  install (`--no-sync`, `--no-extra`, `--only-dev`, `--only-group`,
  `--no-group`, `--no-project`, or the text `UV_NO_SYNC` or `UV_NO_PROJECT`),
  rejects `--script` and `--gui-script`, which run outside the project, and
  rejects the text `UV_ISOLATED`, which runs uv in an isolated environment,
  outside the project's environment.

- The YAML frontmatter of `.opencode/agent/doc-repairer.md` (mixed
  indentation in the folded `description`) and of the `specmgr-set` and
  `uc-diagram` skills (an unquoted `description` containing `: `) is valid
  YAML again; OpenCode 2.2.5 silently skipped the `doc-repairer` agent. Found
  by the pre-release agent acceptance test (feat-277-agent-test, GitHub issue
  #277); `tests/opencode/test_frontmatter_yaml.py` now parses every harness
  file's frontmatter with a real YAML parser. The harness bundle is
  regenerated over the three files.

- The `update_req` prompt's preamble names the "Legacy `## Level` value
  recovery" block as its one exception, and the block mirrors the
  `update_prb` recovery: frontmatter left unchanged, a
  `validate(type="req", full=True)` dry run before the host file-write,
  then a confirming `get_req(id)` (feat-273-req-update-prompt-preamble,
  GitHub issue #273).

- The recovery blocks of the `update_req` and `update_prb` prompts have an
  exit from their `validate(full=True)` dry-run loop. The agent stops at
  once, before any edit, when the error that enters the block also names a
  frontmatter field other than `version`, or when a "missing or empty"
  frontmatter error comes with a damaged frontmatter block (no closing or
  no opening `---` line, or a block that is not a YAML mapping); an empty
  block gets the `version:` line in place, and a text without a block gets
  a new one. In the loop it stops when `validate` reports an error
  that names a frontmatter field other than `version`, a YAML error, or a
  body error whose fix would delete or move lines above the H1, when the
  `validate` call itself fails with "no frontmatter block was found", or
  when three `validate` calls in one pass through the block have returned
  `valid: false`. On a stop it writes nothing, reports the last error and
  its proposed fix, and repairs the document first with the `repair`
  prompt, then starts again with step 1 (feat-306-update-recovery-exit,
  GitHub issue #306).

### Security

- `docutils` 0.23 → 0.23.2 in `uv.lock` (transitive via `readme-renderer`
  and `twine`, publishing tooling in the `dev` extra only — no runtime
  dependency, no manifest or code change): resolves two Dependabot alerts
  — the TeX injection in the LaTeX writer through image URIs
  (GHSA-c3cf-rq9c-2hg9, CVE-2026-144963) and the cross-site scripting in
  the HTML writers through unescaped image alt text (GHSA-v94f-35v7-v735,
  CVE-2026-144966); both are fixed upstream since 0.23.1.

## [0.40.0] - 2026-12-12

### Added

- **French (`fr`) language variants** (feat-298-fr-headings, GitHub issue
  #298): the package ships the heading-mapping table
  `general/data/headings/fr.json`, so every language-aware domain can
  create, read, list, update, edit, change the status or classification of,
  delete, check drift of and lint French variants, the same as German ones.
  The only code change is a wording fix: the heading-table loader's error
  for two translated headings that map to the same canonical heading now
  says so and names both headings (it described the opposite case); the
  loader's behaviour is unchanged. The table uses a normal space before `?`
  and the ASCII apostrophe; heading lookup stays an exact match, so a
  no-break space (U+00A0, U+202F), a typographic apostrophe (U+2019), an
  unaccented capital or a decomposed (NFD) accent is not mapped.
  `specmgr://i18n` documents these typography rules and the
  one-spelling-per-heading limit, the `translate_artifact` instructions tell
  the translator to copy each heading character for character from
  `specmgr://i18n/headings/<language>`, and the OpenCode translate and
  translation-status surfaces name `fr` next to `de`. The heading-table
  drift test now allows identity entries (`"Description": "Description"`)
  and rejects a duplicate raw JSON key, a non-NFC key and a key with U+00A0,
  U+202F or U+2019. Tests that used `fr` as the example of a language
  without a table now use `zz`.

## [0.39.0] - 2026-12-09

### Added

- **The `svg` document type** (feat-275-svg, GitHub issue #275, DEC
  917cd16a-6509-4428-b196-a3f250b379ca): an SVG image produced by another
  tool (Structurizr, PlantUML, ...) is stored as a specmgr document whose
  frontmatter lives inside the image, in one `<metadata id="specmgr">`
  element (the specmgr block, YAML in a CDATA section, read by its XML
  meaning and written in one canonical form as the first child of the
  root); the body is the file without the block. Documents live at
  `docs/svg/<language>/<id[:2]>/<uuid>-<slug>.svg`; the status vocabulary
  is `draft`/`review`/`final` (`draft -> review`, `review -> draft`,
  `review -> final`, `final -> draft`).
  - **Tools, resources, prompts**: `create_svg`, `adopt_svg` (store an SVG
    file by path, or import it again for an existing document, keeping its
    id, path, file name and, when it still parses, its frontmatter; the
    source file's size is checked before it is read), `parse_svg`,
    `list_svg`, `get_svg` (`raw=True` returns the body), `get_svg_example`,
    `get_svg_template`, `get_svg_schema`; resources `specmgr://svg/example`,
    `specmgr://svg/template` and the rulebook `specmgr://svg/rules`;
    prompts `create_svg`/`update_svg`; the packaged `svg/data/` files and
    `docs/svg_schema.json`.
  - **Input form and security profile** (standard library only,
    `xml.parsers.expat`): UTF-8, no `<!DOCTYPE`/`<!ENTITY`, at most 4 MiB
    for the body and 64 KiB for the block, an unprefixed `svg` root with
    content; a closed allowlist in `svg/data/svg_allowlist.json` -- no
    `script`, `foreignObject` or animation element, no XHTML, no event
    handler, `xml:base` or URL-loading attribute, `href` and CSS `url()`
    only as a `#fragment` (plus links on `a` and raster `data:` images on
    `image`), no `@import`, CSS read the way a browser reads it (one CSS
    Syntax 3 tokenizer pass: comments dropped, backslash escapes decoded per
    token, the strings of `url()`/`image-set()`/`image()`/`src()` checked
    as URLs, and inside those functions only `type()`, the gradient functions
    and the URL functions themselves, so `var()`, `env()`, `if()`, `attr()`
    and custom functions are rejected), an SVG `style` element with text
    only (no child element), every network-path reference (`//`, `\\`,
    `/\`, `\/`) rejected, and a processing instruction outside the block
    accepted only with a listed target (`plantuml`/`plantuml-src`;
    `xml-stylesheet` is rejected). The profile also holds when the file is
    inlined into an HTML page: an unprefixed element of a non-SVG namespace,
    a rebound `xlink:` prefix, a CSS-carrying `style` element of another
    namespace, a comment starting with `>` or `->`, a processing instruction
    holding `>`, any element, comment, CDATA section or processing
    instruction inside an SVG `title`/`desc` (they hold text only, so a
    nested `title` cannot open an HTML RCDATA element), and whitespace in
    an `href` (a literal tab or line break, which an XML parser reads as a
    space and the URL parser removes; only the base64 data of an embedded
    image may be split over lines), and, as the general consequence of that
    XML attribute-value normalization, a literal tab, line feed or carriage
    return in any attribute value (an HTML parser keeps it, and a line break
    ends a CSS string, so a `style` value could hide a `url()` from the
    check) are rejected; a namespace declaration, which an HTML parser
    reads as an ordinary attribute that CSS `attr()` can read, is checked
    like one (its value by the CSS rule; no `xmlns:on...` or `xmlns:src`
    prefix, no `xmlns:href`, `xmlns:xlink` only for the XLink namespace);
    the places where the two readings differ, the fragment-URL
    self-request and the remaining risk are named in
    `specmgr://svg/rules`.
    specmgr rejects, it never sanitizes. Every failure is an `SvgParseError`
    (an `AssertionError`), a `pydantic.ValidationError` or a
    `yaml.YAMLError` whose message names the cause, the line of the text the
    caller submitted, and the fix, within the 300-character `ValidateResult`
    cap.
  - **Generic tools**: `svg` is in the domain registry
    (`general/tools/_domains.py`, after `set`) with a per-domain document
    file suffix (`WholeBodyDomain.suffix`, `.svg`; every markdown domain
    keeps `.md`, and the shared sharded-layout helpers take a keyword-only
    `suffix`). `validate` (`full=False` a body, one block in it removed
    unread; `full=True` a stored file, a missing block `valid=False`
    pointing at `adopt_svg`), `set_status`/`set_classification` (the block
    only, the body byte-identical; a frontmatter whose block would exceed
    64 KiB is a `ValueError`, nothing written), `update`/`edit` (the body only, never
    the block; a line-range replace keeps every other line and the final
    line break), `delete`, `list_languages` and `check_translation_drift`
    (staleness and `unparseable` only, no heading findings) accept
    `type="svg"`, EN and language variants, with their unchanged contracts.
  - **Cross-domain consumers**: `SVG` is the 12th reference tag
    (`list_references` scans an image's root `title` and root `desc` only;
    `set` items accept `SVG`), `find_related`/`find_similar_text` embed the
    root `title`, the non-bookkeeping frontmatter and the root `desc`, and
    the reference-graph tools and `specmgr diagram refs` draw `SVG` in
    `Plum` (the palette's 15th entry, before `UNRESOLVED`, the 16th).
    `specmgr lint` lints `docs/svg/<lang>/<2-hex>/<file>.svg` with the full
    parse (other positions are layout violations; a file at a shard
    position whose suffix is not its domain's, such as
    `docs/svg/en/ab/<uuid>-x.md` or `docs/req/en/ab/<uuid>-x.svg`, is a
    `wrong suffix` layout violation, never parsed), `specmgr://config` lists the base
    directory, and the `repair` and `translate_artifact` prompts accept
    `svg` (a missing or unreadable block is imported again with
    `adopt_svg`; more than one block, `id="specmgr"` on another element and
    a body defect are repaired in the raw file).
  - **OpenCode**: the `specmgr-svg` skill and the `/svg-adopt <path>`
    command, in the harness bundle; the `repair`, `specmgr-refs`,
    `translate-artifact` and `translation-status` surfaces name `svg`.

- The new `refine_feat` MCP prompt (`feat/prompts/refine_feat.py` + the
  packaged `feat/data/feat_refine_instructions.md`): narrates a
  pre-implementation plan-readiness review of a `feat-NNN-slug` feature
  plan (testable acceptance criteria, phase ordering and dependencies,
  scope clarity, unresolved decisions) fully over the MCP-native path —
  read via `get_feat(id, raw=True)` (the edit coordinates only from
  `get_feat(id, raw=True, numbered=True)`, never from a raw file read),
  the findings triaged with the user via the `question` tool, the
  approved fixes applied with the generic `update` tool with
  `type="feat"` (line-range replace preferred, so unchanged regions stay
  byte-identical), and the re-check via the generic `validate` tool with
  `type="feat"`, `full=True` — host file tools only as a fallback for
  hosts without those specmgr tools. The OpenCode host surface for it:
  the new `feat-planner` subagent (`.opencode/agent/feat-planner.md` —
  the same review with real file access, its plan-README-only edit scope
  mechanically enforced by its `edit`/`write` permission rules
  `{"*": deny, ".specmgr/feat/**/README.md": allow}`, distinct from the
  pre-existing read-only `feat-refiner` agent) and the new
  `/plan-feature <id>` command (`.opencode/command/plan-feature.md`,
  `agent: feat-planner` — the name settled by the D1 decision, 2026-11-08:
  the pre-existing `/refine-feature`/`feat-refiner`/`refine-feature`-skill
  surface stays untouched; Phase 100 is purely additive). The harness
  bundle grows from 30 to 32 files (the two new `.opencode/` files) and
  is regenerated accordingly, with the count-pin test updated (feat-167-
  mcp-lifecycle-commands-2 Phase 100, GitHub issue #167).

- The new flat `specmgr harness-bundle` CLI command (`[cli]`-only, no
  `mcp` import, `commands/harness_bundle.py`): reads the repo-root layout
  from the current working directory, enumerates every `*.md` file
  recursively under exactly `.opencode/{agent,command,skill}/` (exact
  top-level directory-name match, singular names, sorted by
  `.opencode/`-relative path; a stray markdown file outside that scope
  warns on stderr and is never bundled; a missing `.opencode/` directory
  is a usage error, exit 2, nothing written), and regenerates the single
  package-data file
  `src/biz/dfch/specmgr/general/data/general_harness_bundle.json` of shape
  `{"instructions": <install protocol>, "files": [{"path", "sha256",
  "content"}]}` — serialized via `json.dumps(indent=2, ensure_ascii=False)`
  plus a trailing newline, no timestamps, so two runs over an unchanged
  tree are byte-identical. The new `specmgr://harness-bundle` MCP resource
  (`application/json`, the `rasci.py` pattern: packaged read + fail-fast
  `json.loads` on every call, the raw text returned unchanged — no model,
  the bundle has no schema of its own) serves that file verbatim from an
  editable checkout or a real, non-editable install: its top-level
  `instructions` field carries the complete agent-driven install protocol
  (harness config root via the harness's own configuration skill,
  OpenCode: `customize-opencode`; byte-exact writes; the sha256
  skip/ask/verify loop; the per-file installed/skipped/updated/failed
  report; never touching `opencode.json`), making the resource the
  agent's sole discoverable entry point for installing the published
  harness files (every `.opencode/agent/*.md` subagent,
  `.opencode/command/*.md` slash command, and `.opencode/skill/*/SKILL.md`
  skill) into a fresh harness setup — no install CLI, no `--force`, no
  sibling-directory detection, no MCP prompt (OpenCode exposes MCP tools
  but not prompts to the agent). Drift guards: the `specmgr-harness-bundle`
  pre-commit hook (the regenerate + `git diff --exit-code` pair, scoped to
  `^\.opencode/(agent|command|skill)/.*\.md$`) and a Python 3.13-pinned
  CI parity check in the `build` job alongside the existing `specmgr docs`/`mcp-docs` steps;
  the README gains a new "Installing the specmgr Harness Files" section
  (agent-driven install + what gets installed + the manual Claude Code
  path with its permission-model gap) (feat-167-mcp-lifecycle-commands-2
   Phase 130, GitHub issue #167).

- The cross-cutting `specmgr://iso29148` resource: the four
  ISO/IEC/IEEE 29148:2018 requirement specifications (`BRS`, `StRS`,
  `SyRS`, `SRS` — the standard's own §3.2 abbreviations), with the §5.4
  mapping sentence, the §6.2-6.4 processes, the §8.2-8.5 example
  outlines, the §9.3-9.6 content clauses, the mapping to specmgr
  document types, and the §5.2.6 "Characteristics of a set of
  requirements" list — the closed set `req`'s `## Level` carries.
  Served as raw markdown with a model-backed drift guard (a structural
  edit of the packaged markdown fails its parse model) — the
  `specmgr://ears` shape (DEC 356d8781-e446-4c26-917a-eda85648ce9d;
  feat-173-req-iso29148-level-set, GitHub issue #173).

- The new `set` artifact domain (issue #173's second work package): a
  convenience bundle of one or more already-existing specmgr artifacts
   of any (mixed) type via forward references only — `SET` is not a tag
   of the shared reference-tag vocabulary and nothing in an item ever
  points back to the set (the items remain the source of truth). The
  body is strictly H1 → `## Description` (mandatory, opaque free
  markdown) → `## Items` (mandatory flat bullet list, at least one
   `<TAG> <uuid>: <title>` bullet from the shared reference-tag vocabulary in
  any mix — `FEAT` carrying a `feat-NNN-slug` or bare `feat-NNN` id —
  optional per-bullet notes, a duplicate `(tag, id)` pair rejected); no
  other sections. `SetFrontmatter.status` is the SET-specific
  four-value closed set `draft`/`progress`/`done`/`review`. Full
  dispatch-only surface per DEC 36905d5b (7 tools: `create_set`,
  `parse_set`, `list_set`, `get_set` with `raw`/`offset`/`limit`/
  `numbered`/`language` + the non-raising `ParseFailureResult` channel,
  `get_set_example`, `get_set_template`, `get_set_schema`; 2 resources:
  `specmgr://set/example`/`specmgr://set/template`; 2 prompts:
  `create_set`/`update_set`; schema at `set/models/v1/`; documents in
  the uniform sharded layout `docs/set/<lang>/<id[:2]>/<uuid>-<slug>.md`
  of the BREAKING entry under Changed), the `set` entries in every generic
  tool's dispatch table (forced by their import-time asserts), and the
  self-triggering OpenCode skill `specmgr-set` as the host surface (no
  dedicated `/set` command). `set` is the 13th language-aware domain
  (the `## Description`/`## Items` headings join the packaged heading
  tables, e.g. `de.json`'s `Beschreibung`/`Elemente`, plus the
  never-translate line in `specmgr://i18n` and the
   `translate_artifact` instructions), and the reference graph carries
   a `SET` palette entry (coloured `Wheat`, after `TXT`, before `SVG`
   and `UNRESOLVED`) with its dated rulebook §2.5/§3.2/§3.3 amendment note
   (feat-173-req-iso29148-level-set, GitHub issue #173, Phase 180).

- The new `implement_feat` and `review_feat` MCP prompts
  (`feat/prompts/implement_feat.py`/`feat/prompts/review_feat.py` + the
  packaged `feat/data/feat_implement_instructions.md`/
  `feat/data/feat_review_instructions.md`): `implement_feat` narrates
  the orchestrator discipline for driving a `feat-NNN-slug` plan to
  completion phase by phase (read the plan in full, a phase-by-phase
  `TodoWrite` list, each phase delegated to a fresh subagent via "your
  host's task-delegation tool, if one exists" — the optional-delegation
  pattern of DEC 4481b1fd-26e5-46bc-8f1b-236b638385b2, never assumed
  present — with the explicit fallback to direct single-session
  implementation when no delegation tool exists, and independent
  verification of every subagent's result before advancing), then the
  capped review-fix loop after the final verification phase (the feature
  at `review`, not yet `done`; `[NEEDS DECISION]` items resolved with
  the user via the `question` tool; the implementer appends the
  reviewer's ready-to-paste fix phase to the plan's Task List; up to 3
  review-fix cycles, `done` only after a clean loop exit); `review_feat`
  is the portable mirror of the `feat-reviewer` checklist and report
  format (the nine ISO/IEC 25010:2023 product-quality characteristics
  plus the feature-plan convention layer and the optional local layer,
  the five report sections as TSK-compatible checklist items each with
  a file:line citation, report-only — never edits, writes, or commits),
  including the conditional "Proposed Fix Phase" section (the
  ready-to-paste `### Task List` block with the NEXT UNUSED phase
  number, tasks derived from the report's own
  Errors/Gaps/Discrepancies only, and the `[NEEDS DECISION]` flagging
  rule). The OpenCode host surface stays in sync:
  `.opencode/agent/feat-reviewer.md` gains the conditional "Proposed
  Fix Phase" section, `.opencode/agent/phase-orchestrator.md`'s
  Workflow gains the capped (3-cycle) review-fix loop with the
  verify-at-`review` -> loop -> `done`-only-after-clean-exit ordering,
  `.opencode/command/implement-feature.md` names the FSM-aligned
  `progress` -> `review` status hop (precondition: the `planning` ->
  `progress` start hop at the first implementation action), the
  automatic review-fix step, and fixes its "a a" typo, and
  `.opencode/command/review-feature.md`'s report-section enumeration
  gains the new conditional section. The harness bundle is regenerated
  over the four edited `.opencode/` files (their sha256/content entries
   change; the file count stays 32, the count pin unchanged)
   (feat-263-delegation-prompts Phase 110, GitHub issue #263).

- The new self-triggering OpenCode skill
  `structurizr-validate-loop` (`.opencode/skill/structurizr-validate-loop/`,
  in the regenerated harness bundle with its
  `references/dsl-gotchas.md` and `references/validate-vs-inspect.md`):
  for checking or validating a Structurizr DSL model with the Structurizr
  MCP server, it narrates the mandatory loop over that server's `parse`,
  `validate` and `inspect` tools — parse until clean, then validate and
  fix until `validate` answers `OK` (the only green light; a parsed-only
  or reported-only result is not a pass, the same rule as the repo's own
  PlantUML validation chain, DEC
  7a626b12-b189-4561-a51d-ffb2e9e193b4), then inspect and triage every
  finding into exactly one of `fix`, `expected under the MCP limits`
  (only the missing-`!docs`/`!adrs` findings) or `reported in the final
  answer`, and return the exact text that last got `OK` — plus the
  server's hard limits (single-file DSL text only; `!include`/`!docs`/
  `!adrs` refused; the export tools emit diagram source only, never
  images) and the Code Mode calling rules that keep the loop verifiable
  (one MCP call per block, the raw answer, the final `validate` inlining
  the file's exact text; when the server is absent on the host, the
  result is unvalidated and is said so) (feat-250-c4-structurizr-skills,
  GitHub issue #250).

### Changed

- Parsing a markdown document of any type (every whole-body type except
  `svg`) is now faster, with results and error messages byte-identical by
  construction (GitHub issue #286, feat-286-md-parse-perf, DEC
  3c744957-494c-4afe-8490-f28c867357d7). This affects every tool that
  reads a whole document: `get_<d>`, `list_<d>`, `validate`, `update`,
  `edit`, `create_<d>` and `specmgr lint`. The shared `models/md` engine
  renders the remaining text with `mdformat` again for every model node,
  often the same input several times; `format_text` now memoizes those
  renders in a bounded cache (input → render of that exact input, at
  most 4 million characters -- the bound counts characters, not bytes; about
  8 MB on the frozen corpus), and nothing else changed.
  Frozen benchmark corpus (50 documents of every markdown whole-body
  type, CPU time): 79.7 s → 70.2 s in total (1.14×); the largest
  feature README (279 KB) 20.5 s → 16.3 s; every document faster (1.02×
  to 1.5×); all repository documents 310.8 s → 235.6 s. Parse time
  still grows with nodes × document length; the structural fix (normalize
  and tokenize once) is GitHub issue #289.
- **BREAKING**: the thirteen UUID whole-body domains (`req`, `uc`, `tsk`,
  `qa`, `prb`, `gol`, `rsk`, `dec`, `sop`, `vcr`, `sysrs`, `txt`, `set`)
  now store every document in a uniform sharded layout for every
  language, English included:
  `docs/<type>/<language>/<id[:2]>/<id>-<slug>.md` (the shard named by
  the first two hex digits of the id, 256 shards per language).
  Pre-existing flat trees are invisible to every MCP read path until
  moved under `<lang>/<shard>/` (no dual-layout compatibility, no
  migration CLI); file names lose the `<type>-` prefix (DEC's
  prefix-less `<uuid>-<slug>.md` convention extended to the other
  twelve domains); `ref` values change from `<type>-<uuid>-<slug>` to
  `<uuid>-<slug>` (`ref` stays opaque and is never an input to
  `get_<d>`); and English moves from `docs/<type>/` into
  `docs/<type>/en/`, retiring DEC
  38efdb66-8025-45c5-bbe8-45b25fc7a772 item 1's flat-EN special case;
  accordingly `specmgr://config` now reports each of the thirteen
  sharded domains' `base_dir` ending in `/en` (the omitted-language
  directory). Only a shard directory named by exactly two lowercase hex
  digits is read: a file in any other directory (e.g. `en/zz/`) is as
  invisible as a flat one.
  The `specmgr lint` gate recognizes the sharded layout and fails with
  exit 2 (naming the correct path, then the `mkdir -p <target dir> &&
  git mv <path> <correct path>` command that moves the file there, every
  path shell-quoted; when a single directory is both a language code and
  the file's own uuid prefix, e.g. `docs/req/de/deadbeef-...-x.md`, both
  readings are named) on a file that misses the language
  dir, misses the shard dir, carries a non-hex shard, or sits deeper
  than one shard level; `specmgr lint --type T --dir D` classifies `D`
  by the documents it holds (a directory that directly holds a shard
  directory with a document, `D/<shard>/<file>.md`, is swept as one
  language directory in the language its name gives, and that reading
  wins; a directory with no such document and at least one language
  directory that holds documents, `D/<lang>/<shard>/<file>.md`, is swept
  as a domain directory in every such language) and exits 2 when `D`
  does not exist or is not a directory, holds `.md` files but no document
  in that layout, or holds documents in both readings; path mode also recognizes the sharded shape under
  a docs root of any name (`specdocs/req/en/ab/x.md`, the parse language
  taken from that position). The `docs` anchor (final rule, feat-245 Phase
  210) is a pure function of the resolved path, the resolved working
  directory, the path's repo roots (EVERY ancestor directory that holds a
  `.git` entry, not only the nearest) and the configured docs root. One
  precedence principle: the file's own nearest repo decides whether the
  file is under a docs directory; an outer repo's docs directory may only
  ADD placement gating for the UUID domains, never an unconditional
  non-domain skip. (1) Anchoring directories, in order: the configured
  docs root (`SPECMGR_DOCS_DIR`, whatever it is named, when it is not the
  default `docs`) when the path lies under it; then the `docs` directory
  of each root candidate -- the working directory, only when the path lies
  under it and it is inside one of those repo roots, or no repo exists,
  then every repo root, from the outermost inward -- when `docs` is the
  FIRST segment of the path relative to the candidate. (2) An anchoring
  directory is ROOTED unless a repo root lies at or inside it (the
  directory is itself a repo root, or a repo is cloned or vendored into
  it); the first rooted anchor wins, and an anchor that is not rooted is
  taken only when no later anchoring directory gives a rooted one. (3)
  When nothing anchors, the LAST `docs` segment anchors, un-rooted --
  searched inside the outermost repo root, or over the whole path when no
  repo exists. A registered UUID domain under ANY anchor is
  placement-validated; a rooted anchor's non-domain skip is unconditional,
  an un-rooted anchor's applies only when no other rule matches, and no
  non-domain skip applies when `--type` is given. Consequences: a working
  directory above every repo and a `docs`-named directory above the
  outermost repo root never anchor; a `docs` tree that is itself a repo (a
  submodule, or a spec repo whose root directory is named `docs`) and a
  vendored repo's own `docs/` are placement-gated, and the feature READMEs
  of such a repo are linted; a misplaced document under a configured docs
  root of any name (`specdocs/req/x.md`) is a layout violation; a nested
  project (`mono/.git`, docs at `mono/proj/docs/`) is placement-gated from
  every working directory, but its non-domain `docs/<dir>/` files are
  skipped unconditionally only when lint runs from inside the project --
  from `mono/`, `proj/docs/archive/sop/README.md` is linted as `sop` (its
  parent-name rule matches). Known limitations: (a) a symlinked `docs`
  directory is judged by its resolved location, so placement under the
  link is not gated by the `docs` rules (unreachable for the hook and CI:
  git does not track files through a symlinked directory); (b) a repo
  whose directory is named after a UUID domain inside an outer repo's
  `docs` tree (`super/docs/req/.git`) has its files placement-validated by
  the outer anchor -- run lint without the outer repo, or rename the
  directory; (c) with no repo at all, nothing marks where the project
  starts: a `docs`-named ancestor of the project can anchor, and from the
  directory directly above such an ancestor the anchor is rooted, so the
  non-domain files below it, feature READMEs included, are skipped; (d) a
  RELATIVE `SPECMGR_DOCS_DIR` is resolved against the working directory,
  so the configured-root anchor applies only when lint runs from the
  directory the relative value is meant for -- an absolute value has no
  such dependence. A `create_<d>` call for a language variant that already
  exists is rejected before any directory is created, and when the
  existing variant fails to parse the error points to the repair flow
  instead of the `update`/`edit` tools. Id
  resolution is shard-narrowed with a
  per-language full-listing fallback, and the 76 in-repo documents
  migrated in the same change (feat-245-shard-docs, GitHub issue #245).

- The `specmgr harness-bundle` generator and its install protocol, refined
  by the feat-167-mcp-lifecycle-commands-2 Phase 170 fix phase (review
  cycle 3, GitHub issue #167): the feat-numbering skill
  (`.opencode/skill/feat-numbering/SKILL.md`) no longer references the
  deleted TSK `tsk-2687d267` (the feat-150 plan-document numbering
  migration is deferred without a live tracker; the successor
  `tsk-1b36c754` is named as the TSK whose repair scope a future migration
  would need its own tracker or an explicit scope extension of); the
  bundle's `instructions` install protocol gains the both-spellings
  collision case in step 2 (a root containing both a singular and a plural
  directory for the same first path segment -- do not guess, ask the user
  which one to install into, and report the other as needing manual
  cleanup); the `specmgr harness-bundle` exit-2 usage-error contract now
  also covers a scoped `.md` file that is not decodable as UTF-8 and an
  unwritable/uncreatable output path (a deterministic stderr message
  naming the problem + "nothing was written", no traceback, no partial
  bundle); and `generate_bundle_text` returns the bundle text together
  with the bundled-file count, so the command enumerates the scoped
  `.opencode/` tree exactly once.
- The `dec` `## Decision Outcome` lead is relaxed so that, after the
  mandatory lead paragraph (the `statement` field, position and meaning
  unchanged), zero or more further blocks — additional paragraphs,
  bullet lists, ordered lists, and fenced code blocks — may follow
  before the first `###` sub-section, carried by the new optional
  `further_blocks` field (the `dec`-local `OutcomeBlocks` leaf) declared
  between `statement` and `consequences` in `dec/models/v1` — an
  additive, non-breaking schema evolution: a section whose first block
  is not a paragraph (a bare list, a `###` heading, nothing) is still
  rejected, `### Consequences`/`### Confirmation` keep their position,
  optionality and meaning, and every previously valid document parses to
  the same result with a byte-exact round-trip. The rejected kinds stay
  rejected per distinct token kind (block quotes, HTML comments,
  horizontal rules, H4+/H5/H6 headings, raw HTML); pipe-table content is
  a plain paragraph to the shared commonmark tokenizer (which has no
  table token) and is therefore accepted, consistent with the lead
  paragraph's existing behavior. This unblocks the UUID-preserving ADR to
  DEC conversion (GitHub issue #46), whose ~20 of 46 blocked ADRs (e.g.
  `750842b2`, `92cc4ce8`, `356d8781`) carry multi-block outcomes
   (feat-247-dec-outcome-blocks, GitHub issue #247).

- **BREAKING**: `req`'s `## Level` is a mandatory single-line
  closed-value field carrying the ISO/IEC/IEEE 29148:2018
  requirement-specification kind — exactly one of `BRS`, `StRS`, `SyRS`,
  `SRS` (the standard's §3.2 abbreviations) — enforced in
  `req/models/v1` by its own `_LEVEL_PATTERN`. This is an in-place
  `req/models/v1` schema evolution (the feat-132-prb-update precedent:
  no v2, no dual-schema read support), so an existing `req` document
  with any other `## Level` value fails to parse until its value is one
  of the four kinds; the `update_req` prompt carries a present-tense
  recovery directive for that case (host-read the file at the
  parse-failure `path`, replace the value, confirming read). The RFC
  2119 obligation keywords (`MUST`/`SHOULD`/`MUST NOT`/`SHOULD NOT`/
  `MAY`) are gone from the `req` schema — obligation is carried by the
  requirement statement's phrasing (EARS, `specmgr://ears`), as
  documented by the resource's `## Requirement obligation` section. All
  14 in-repo `docs/req/` documents carry `SRS` (they specify the
  specmgr tool itself); the packaged `req` template/example carry the
  kind (`SyRS`); the `create_req` prompt reads `specmgr://iso29148`
  first and elicits the kind; the i18n never-translate `## Level`
  vocabulary is the four kinds; and the GOL model module docstring and
  the `create_gol` prompt carry the current fact (a goal has no
   `## Level` section; obligation lives on the requirements below it, in
   each one's ISO 29148 kind plus its statement's own phrasing)
    (feat-173-req-iso29148-level-set, GitHub issue #173).

- The generic `set_status` tool now enforces each whole-body domain's
  own `_STATUS_TRANSITIONS` state machine post-load/pre-write: a
  `set_status` call is honoured only when the transition from the
  document's current (loaded from disk) status to the requested target
  is allowed by that domain's machine. The 14 whole-body domains
  (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt/set) each own
  their table next to their `_ALLOWED_STATUSES` in their own
  `models/<v>/frontmatter.py`; the central `_STATUS_TRANSITIONS_BY_TYPE`
  aggregation in `general/tools/_status_fsm.py` is keyed to the shared
  `general/tools/_domains` registry, with a full-coverage import-time
  assert. A disallowed transition is rejected before any write
  (nothing is persisted, `updated` not bumped) with the new non-raising
  `InvalidStatusTransitionResult` (`general/models/`, a sibling to
  `InvalidStatusResult`): `valid: false`, `type`, `from_status`
  (current), `to_status` (requested), `allowed_values` (sorted,
  current-state-relative — NOT the domain's full vocabulary), plus the
  exact message forms (normal: the allowed targets joined; terminal
  current state: empty `allowed_values` plus the "Status '...' is
  terminal (no outgoing transitions)" form). The channel order is
  undisturbed: the pre-existing pre-load out-of-vocabulary
  `InvalidStatusResult` (the domain's full flat vocabulary) still runs
  first, and the unchanged-status no-op (issue #109) still runs before
  the transition check. This is the sixth extension of the DEC
  519d1206 client-side-`isError`-truncation non-raising
  structured-result workaround chain, taking the case-6 slot for the
  `set_status` transition surface (f14f125e's "delete as the later
  candidate (case 6)" prediction is overtaken — `delete` remains the
  later candidate; no accepted DEC is edited)
   (feat-108-fsm, GitHub issue #108, DEC
   a79608e4-88cd-498f-8ca1-445df4d04f92).

### Removed

- **BREAKING**: the ADR (Architecture Decision Record) artifact type is
  removed (GitHub issue #46, feat-46-remove-adr): the `adr/` domain
  package and its `models/adr/` schema package are deleted with their
  tests, the 11 ADR MCP tools (`get_adr`, `list_adr`, `create_adr`,
  `update_frontmatter`, `update_section`, the five `option_*` tools, and
  `validate_adr`), the `specmgr://adr/{id}` resource, the ADR prompts,
  the `specmgr adr-toc` CLI command, the `SPECMGR_ADR_DIR` environment
  variable, and the `specmgr-adr-toc` pre-commit hook and CI step. The
  47 ADR documents are converted to DECs at `docs/dec/<uuid>-<slug>.md`
  reusing each ADR's UUID and file name (per the "Convert an ADR to a
  DEC" SOP), every citation of a migrated id is retargeted
  `ADR <uuid>` -> `DEC <uuid>`, and the original ADR sources are
  archived, not deleted, under `docs/archive/adr/` (the preserved
  generated TOC as `adr-toc.md`; the conversion SOP at
  `docs/archive/sop/`). `set_status` loses its ADR-only `superseded_by`
  parameter with the adr branch, `sysrs`'s `## Decisions` section
  accepts `DEC` bullets only, and the `ADR` tag is out of the shared
  reference-tag vocabulary (11 tags) and the reference-graph palette
  (15 entries). No new ADRs are created — new decisions are DEC
  documents (the removal freeze, announced in AGENTS.md before the
  rollout, held for the whole migration).

### Fixed

- The shared `models/md` engine's actionable error messages and the
  `_line` of every parsed child now report the correct 1-based line in
  the mdformat-normalized body. Before, they under-reported by one line
  per consumed scalar field and per heading/paragraph/list-item
  hand-off, because the separator line that the re-normalization removes
  was not counted. Every hand-off now advances the offset by the
  consumed line delta from the new shared helper
  `consume_leading_lines` (`models/md/_markdown.py`). Acceptance,
  exception types, field paths, and cause/fix hints are unchanged, and
  every domain-level `self._line` message (e.g. `rsk` TARA quadrants)
  inherits the fix (feat-253-md-line-offset, GitHub issue #253).
- The `update_prb` prompt's "Old-shape recovery" directive
  (`prb/data/prb_update_instructions.md`) uses the host-file-tool repair
  mechanism: the raw file is read with the host's own file-read tool at the
  `path` the `get_prb(id)` parse-failure result carries, the confirmed lead
  sentence is inserted under the H1 (or replaces a non-template first
  paragraph) with the frontmatter (`updated` included) left byte-unchanged,
  the full raw text is dry-run with `validate(type="prb", full=True)` until
  valid, the file is written back with the host's own file-write tool, and a
  confirming `get_prb(id)` call must parse before the requested change
  proceeds. The former directive pointed at `get_prb(id, raw=True)` and the
  generic `update` tool, both of which return the non-raising
  `ParseFailureResult` for exactly the documents the directive exists for. The
  instructions' preamble names the recovery block as the one exception to both
  "Do not write raw markdown yourself beyond the body content you pass to
  `update`" and "every change to the document goes through the specmgr MCP
  tools". The `update_prb` module docstring (and its `docs/api/` page), the
  prompt's MCP `description` (and `docs/MCP.md`), and `AGENTS.md`'s `prb/`
  bullet are corrected likewise, and `tests/prb/prompts/test_update_prb.py`
  pins the corrected wording on the recovery-block slice
  (feat-248-249-stale-docs, GitHub issue #248).
- `req/models/` and `gol/models/` are regular packages (docstring-only
  `__init__.py`, no import), so `specmgr docs` emits the 16 previously missing
  `docs/api/` pages for `biz.dfch.specmgr.{req,gol}.models`, `.models.v1`, and
  `.models.v1.{_util,body,document,frontmatter,parser,summary}`. The new
  `tests/test_no_namespace_packages.py` guard fails if any directory between
  `src/biz/dfch/specmgr/` and a git-tracked `.py` file under it lacks an
  `__init__.py` (feat-248-249-stale-docs, GitHub issue #249).
- The `specmgr://i18n` resource's §5.1 11-tag reference-vocabulary
  correction in the packaged data file `general/data/general_i18n.md`:
  the stale `SOP` tag (not a reference tag) is replaced by `TXT`
  (which is), matching the code authority in
  `general/tools/_references.py` — the resource serves the packaged
  file verbatim, so the fix ships to every consumer, and the
  coordinated content pin in `tests/general/resources/test_i18n.py`
  now asserts `TXT` (feat-255-i18n-typo, GitHub issue #255).
- The last model→tools import edge (owed by feat-197-i18n) is
  removed: `DEFAULT_LANGUAGE` now has its canonical model-side home in
  `general/models/heading_table.py`, and `general/tools/_path_safety.py`
  aliases it from there (the name stays in its `__all__`, so every
  existing tools-layer consumer is untouched) — importing the model
  module no longer pulls the `mcp` extra into the model import graph
  (feat-255-i18n-typo, GitHub issue #255).
- A commit that only adds or deletes a test file no longer passes the
  local pre-commit hooks with a stale test-file count in
  `docs/GENERATED.md` (previously caught only by the CI `docs/` drift
  check): the new `specmgr-docs-test-count` hook runs on every commit
  (pre-commit never passes deleted files to a hook, so no `files:`
  pattern can catch a deletion) and compares the count with the one
  `specmgr docs` would write, via `scripts/check_generated_test_count.py`.
  The `specmgr-docs` hook itself stays scoped to `src/**/*.py`. The
  development-only evals harness also no longer fails under rootless
  Docker: its containers run as `--user 0:0` there (the host user) instead
  of `--user uid:gid`, which made the mounted work dirs unreadable
  (feat-274-evals-rootless-docker, GitHub issue #274).
- The shared `models/md` engine no longer rejects a valid document whose
  ordered list item numbered 10 or higher (`10.`, `100.`) has notes, and
  no longer names a line 2 too low in the error: the item's content is
  indented by four or more spaces, so the notes were re-rendered as an
  indented code block and fenced. `MarkdownListItem.from_text` now passes
  its content offset (the marker plus one space) to the private
  `consume_leading_lines` through a new keyword-only `dedent` parameter,
  so such notes parse exactly like notes under `1.`, with exact child and
  error lines; a composite item with a `MarkdownCodeBlock` field is no
  longer parsed silently wrong (doubled fence). In the same hand-off, a
  multi-line HTML comment in a list item now keeps only its own relative
  indentation instead of the item's, and round-trips byte-identically
  instead of widening on every round trip. Every other parse result is
  unchanged (the feat-286 goldens are byte-identical); DEC
  3c744957-494c-4afe-8490-f28c867357d7 records both corrections
  (feat-288-md-wide-marker-notes, GitHub issue #288).

## [0.38.0] - 2026-10-31

### Added

- The new `specmgr lint` command (the in-tree spec artifact parseability
  gate): runs the model-level FULL parse of each document's own domain
  over the repo's own in-tree spec artifacts (the feature README.md files
  under `.specmgr/feat/` and the documents under `docs/{type}/`) and
  reports every unparseable document (file path + parse error), not just
  the first — full parses only, never the `list_<d>`/`DocCache` listing
  path, whose `list_feat` dirty stage (frontmatter+H1 only, DEC 3982712a)
  is precisely the masking that hid the feat-214 defect for three
  consecutive commits. Three scopes, so the cost scales with the size of
  a change and never with the size of the corpus: explicit paths with the
  type inferred from the path layout alone (`--type` overrides inference,
  `--skip-unrecognized` skips unknown layouts) — the `specmgr-lint`
  pre-commit hook lints every staged in-tree artifact and the new
  pull_request-only CI step lints every artifact changed against the base
  branch (pinned to Python 3.13 like the docs drift steps, a clean skip
  on an empty filtered list, the identical anchored file pattern in both)
  — and the `--type T` / `--all` full-corpus sweeps, CLI-only (never on
  the commit path or in the test suite), usable on demand or in a later
  nightly job. The generated `docs/adr/README.md` table of contents is
  unconditionally excluded (resolved type `adr` + base name `README.md`,
  in whichever directory; `feat/{id}/README.md` is never excluded); each
  failure report ends with a per-type repair pointer (`/repair {type}
  {id}` for the whole-body domains, the id derived from the path, falling
  back to `/repair {type}`; ADR — which the repair flow does not cover —
  a fix-manually line); exit codes follow the plantuml-check family:
  **0** every document parsed (incl. a run where every path was skipped
  or excluded), **1** at least one document failed to parse or the `mcp`
  extra is missing (required, like `specmgr diagram`; the decoupling is
  tracked as issue #238), **2** a usage-or-resolution error. Accepted
  limitation (the gate is change-scoped by design): a schema or parser
  change can break untouched documents without failing the change-scoped
  gate — the full sweep, manual or the follow-up nightly workflow, finds
  them (feat-218-in-tree-spec-artifact-parseability-gate, GitHub issue
  #218).
- **Thirteenth domain feature (TXT/Free-Form Text tooling)**: new
  document-type domain, `txt` — a generic, minimally structured catch-all
  for unstructured markdown text that does not warrant a dedicated domain
  (ad hoc notes, meeting minutes, review/audit write-ups, scratch
  analysis): everything between the H1 and `## Updates` is opaque to the
  parser (any markdown — paragraphs, lists, code blocks, H2..H6 headings —
  accepted verbatim, mandatory), and the body ends at the first top-level
  `## Updates` (mandatory, the last H2; a second `## Updates` or any H2
  after it is rejected by the engine's own trailing-completeness error),
  which holds at least one `### {timestamp} ( - | : ) {title}` entry,
  newest first (the same entry heading regex, computed
  `timestamp`/`title` fields and shared `validate_newest_first` helper as
  `vcr`/`dec`/`sop`). Deliberately not a report and not a formal notes
  type, and — unlike every other domain — no per-domain mutation tools of
  any kind: `txt` is built dispatch-only from day one (ADR
  36905d5b-8057-4294-8665-c7eed5534db0, like `sop`/`vcr`/`sysrs`), so
  whole-body and line-range updates go through the generic `update` tool
  (`type="txt"`), surgical exact-match replacements through the generic
  `edit` tool (`type="txt"`), status changes through the generic
  `set_status` tool (`type="txt"` — the closed three-value vocabulary
  `draft`/`progress`/`done`), classification changes through the generic
  `set_classification` tool (`type="txt"`), deletions through the generic
  `delete` tool (`type="txt"`), and disk-free/id-free dry-run content
  validation through the generic `validate` tool (`type="txt"`); the
  similarity tools (`find_related`/`find_similar_text`) and
  `list_references` serve it by registration only:
  - `txt/models/v1/`: Pydantic schema (`TxtFrontmatter` with the closed
    three-value status set, the opaque `TxtBody` with the one boundary
    `get_extent` override, the `Updates`/`UpdateEntry` leaf classes copied
    from `vcr`, `TxtDocument`, `TxtSummary`), parser (`parse_txt`), and
    JSON schema generation, inside the domain package itself.
  - `txt/tools/`: `@mcp.tool()` wrappers for the TXT lifecycle
    (`create_txt`, `parse_txt`, `list_txt` paged with `error_count` and
    inline failed rows, `get_txt` with `raw`/`offset`/`limit`/`numbered`
    and the non-raising `ParseFailureResult` channel, `get_txt_example`,
    `get_txt_template`, `get_txt_schema`).
  - `txt/resources/` (`specmgr://txt/example`, `specmgr://txt/template` —
    no `specmgr://txt/{id}`, no `specmgr://txt/list`) and `txt/prompts/`
    (`create_txt`/`update_txt` narrated instruction flows; `create_txt`
    first checks `list_txt` for a near-duplicate).
  - The `TXT <uuid>` reference tag (both a reference source and a
    reference target, free-floating tokens in the body) with its
    `_load_txt` resolver, and the frozen reference-graph palette's 15th
    entry `TXT` coloured `LightGrey` (after `SYSRS`, before
    `UNRESOLVED`).
  - Documents live flat under the shared docs root as
    `docs/txt/txt-{uuid}-{slug}.md` (the shared `SPECMGR_DOCS_DIR`-rooted
    default like `req`/`vcr` — no `SPECMGR_TXT_DIR`).
  - `server.py` updated to import the new `txt` domain package;
    `.pre-commit-config.yaml` (the widened shared `files:` regex plus a
    new `specmgr-schema-txt-package` hook), `AGENTS.md`, the root
    `README.md`, the agent/skill text, and the generated docs all updated
    for the thirteenth domain (feat-229-txt, GitHub issue #229).
- Multi-language variants of the same artifact (feat-197-i18n, GitHub issue
  #197, DEC 38efdb66): for the twelve domains `req`/`uc`/`tsk`/`qa`/`prb`/
  `gol`/`rsk`/`dec`/`sop`/`vcr`/`sysrs`/`txt`, an artifact can exist in several
  languages. English keeps `docs/<type>/`; every other language is a
  `docs/<type>/<language>/` subfolder (`<language>` a lowercase two-letter
  code) holding the variant under the English source's exact file name, with
  the same `id` and the identical frontmatter and body schema (the language
  lives in the file location only). `get_<d>`/`list_<d>`/`create_<d>` and the
  generic `update`/`edit`/`set_status`/`set_classification`/`delete` tools
  take an optional `language` (default `"en"`; omitting it is byte-identical
  to the behavior before); `create_<d>` also takes the English source's
  shared `id` for a non-default language. A caller-supplied `language` is
  validated (`^[a-z]{2}$`) before any filesystem access. A per-language
  heading-mapping table (`general/data/headings/<language>.json`, `de`
  shipped) maps translated headings back to the canonical English headings at
  the parse boundary, so a variant validates against the exact same schema;
  closed-vocabulary values and schema-constant tokens are never translated,
  and `prb`'s `problem_statement` stays English. A new language is added by
  adding one JSON file, checked by a drift test against the document models.
  `feat` and `adr` are permanently English-only (no `language` parameter on
  any of their tools, resources or prompts).
- The read-only tools `list_languages(type, id)` and
  `check_translation_drift(type, id, language, source_language="en")`
  (structural drift: missing/extra/reordered sections; staleness: the source
  is newer than the translation), the `translate_artifact` prompt, the
  `specmgr://i18n` resource and the `specmgr://i18n/headings/{language}`
  resource template, plus the OpenCode `translate-artifact` and
  `translation-status` skills and the `/translate` and `/translation-status`
  commands.
- `find_related`, `find_similar_text`, `list_references` and
  `get_reference_diagram(_all)` stay English-only: a language variant is never
  indexed, listed or resolved, and every hit or resolved reference is the
  English document's path (pinned by regression tests, including a
  non-recursive-scan guard).

### Changed

- `scripts/release.sh precheck` (SOP 98537416, step 2) now ends with the
  feat closeout gate (sub-item (g), after the six standing checks
  (a)–(f)): every `.specmgr/feat/feat-*/` folder shipped in the current
  release window (`vPrev..HEAD`, `vPrev` the latest tag reachable from
  `dev`; with no prior tag the window is `HEAD`) must be closed out to
  `status: done` in its README frontmatter. "Merged" is the newest merged
  PR under the folder id (its exact head ref, extended by the folder's
  `feat-<NNN>-` issue-number prefix for work merged from a renamed branch
  — the fallback is a single `per_page=100` page of the most recently
  closed PRs, fetched once per run, so a renamed-branch delivery merged
  beyond that page is outside the fallback's reach). A violation fails
  the precheck with one actionable line per offending feat (feat id,
  current status, PR number, delivery sha) plus the remediation pointer
  (close out to `done` on `dev`, commit, re-run `precheck`); a missing or
  unparseable `status:` line is a violation in its own right — the gate
  blocks, never skips — and feats with no merged PR (plan-only or
  in-flight) and deliveries inside `vPrev` are never gated
  (feat-233-update-release, GitHub issue #233).
- `scripts/release.sh precheck` (SOP 98537416, step 2) now ends with the
  previous-release branch cleanup (sub-item (h), after the closeout
  gate): the stale local and `origin` `feat-*`/`fix/*` branches whose
  delivery commit (the newest merged PR's `merge_commit_sha` for the
  branch's head ref) is an ancestor of `vPrev` are deleted on every side
  that exists, each side independently (the local ref via `git branch -d`
  with the `-D` fallback justified by the merged-PR proof, the `origin`
  ref via `git push origin --delete`), guarded by the four hazard checks
  (worktree-checked-out, no merged PR, in-window delivery, local≠origin
  tips — the first guard to fire wins, emitting exactly one report
  line). `--dry-run` makes the cleanup report-only (the
  would-delete/would-keep table, no ref is deleted), and with no prior
  tag nothing is deleted; the gate runs before the cleanup, so a gate
  failure stops the precheck with zero ref mutations, and both sub-items
  are idempotent — a re-run after the gate's remediation passes and after
  a successful cleanup reports nothing to delete. The synced doc surfaces
  (the SOP's step 2 sub-items (g)/(h), its new *delivery commit* / *stale
  branch* / *issue-number prefix* definitions, the Safety-and-Precautions
  entry recording the cleanup as the only mutating precheck sub-item, its
  dated Updates entry, the script's header/usage comment, the `/release`
  command's step 3, and the README "Make a Release" note) and
  `tests/test_release_sh.py`'s new full-`precheck` gate and cleanup
  coverage close the gap the 2026-10-23 manual cleanup surfaced — feats
  shipping with their plans still at `status: review` and ~30 stale
   feature branches accumulating per release (feat-233-update-release,
   GitHub issue #233).
- `scripts/release.sh release-notes` is notes-only again: it no longer
  composes or PATCHes a `vX.Y.Z - <text>` release name — the name is
  whatever the publish workflow's "Make GitHub Release" job sets (the bare
  version string), and the procedure never modifies it (the stage's
  idempotency check compares the stored body alone). This reverts the
  name-text behavior introduced in v0.17.0; every release actually cut
  (v0.16.0–v0.37.0) already carried the bare version name, so no shipped
  release changes — the SOP's step 9, the `/release` command, and the
  `GH_SHIM` test pins follow.

### Security

- `uv.lock` transitive entries bumped to resolve 20 Dependabot security
  alerts (lock-only change — no manifest or code change): `certifi`
  2026.7.22 → 2026.10.23 (alert 29, GHSA-6q48-6c7w-9gw2, critical),
  `virtualenv` 21.7.13 → 21.14.13 (15 alerts, high/medium/low), `filelock`
  3.32.2 → 4.2.4 (3 alerts, 1 high / 2 low), `opentelemetry-api` 1.44.0 →
  1.45.1 (1 alert, medium); the resolver forced `packaging` 26.2 → 26.3
  (a new `virtualenv → packaging` edge, no added exposure). The 41 pillow
  alerts (locked 12.3.0, blocked on the upstream fastembed `pillow<13.0`
  cap) remain risk-accepted until the carved-out work of GitHub issue #235
  lands (feat-232-dependabot-security-alerts, GitHub issue #232).

## [0.37.0] - 2026-10-22

### Added

- The 12 `get_<d>_schema` MCP tools (one per whole-body domain: req/uc/tsk/
  qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs), replacing the former 12
  `specmgr://<domain>/schema` resources: each returns the domain's generated
  JSON schema with a usage-oriented description (the parsed-JSON view,
  pointing at the one-hop `get_<d>_template`/`get_<d>_example` tools), so an
  agent no longer has to know to read a resource to discover a domain's
  structure; the deliberate absence of a `specmgr://adr/schema` counterpart
  is documented in the `create_adr` tool description (the tool's own typed
  input parameters are the ADR structure reference) (DEC 112b6498,
  feat-189-reduce-agent-round-trips, GitHub issue #189).
- An env-gated golden parser sweep (every reference-graph golden through
  `chain.validate_plantuml`, asserting `valid=True` + `rendered=True` + a
  node-title render proof) and a new `plantuml-parser` CI job (pinned Python
  3.13.13) that downloads the pinned PlantUML 1.2026.8 release jar (pinned
  URL + SHA-256, hash-verified before use) and runs the full suite with
  `pytest -n auto -rs` — the env-gated real-parser tests (incl. the
  reference-graph subset gate and the golden sweep) now execute and pass on
  the commit path instead of skipping (feat-214-rel-invalid-diag, GitHub
  issue #214).
- The `specmgr-refs` skill's diagram workflow now requests `reverse` for
  every SCOPED diagram (MCP `reverse=True` / CLI `--reverse`) and states the
  O(registry-size) 13-domain scan cost; the builder/tool/CLI API defaults
  stay `reverse=False` (feat-214-rel-invalid-diag, GitHub issue #214).

### Changed

- The markdown artifacts a create agent fetches in one hop now carry the
  closed-form guidance the agents previously failed on: the prb template and
  example both state the mandatory lead-sentence bracketed frame verbatim,
  the tsk template no longer induces task-text rewrites, and the req/rsk/qa
  templates name their closed sets in template comments as does the vcr
  coverage set; all 12 create and 12 update instruction files now reference
  the one-hop `get_<d>_template`/`get_<d>_example` tools and make the schema
  fetch conditional (on whole-body or structural changes for updates), and
  the agent-facing metadata (the 12 `create_<d>` tool descriptions, the
  generic `update` and `validate` tool descriptions, and the 24 create/
  update prompt descriptions) names the structure reference without
  prescribing a fetch -- a fresh-agent re-run of the feat-128 methodology
  met all three round-trip targets (T1 create-without-prompt first-try
  success at <=5 calls, T2 create-with-prompt <=7 calls with no timeouts,
  T3 update at or below the baseline call count) with zero schema fetches
  (feat-189-reduce-agent-round-trips, GitHub issue #189).
- The 12 generated domain schemas now carry the closed sets as
  machine-readable `json_schema_extra` metadata (enum/pattern) with zero
  change to parse/validation behavior; the metadata is wire-inert by
  construction -- no `enum` on object-typed schema nodes, because the MCP
  SDK validates every tool's `structuredContent` against the generated
  schema and an object instance can never satisfy a string `enum` -- and the
  11 object-node enums an earlier phase emitted were removed with the
  closed-set facts retained in the field/class descriptions, pinned by the
  new 12-domain output-schema satisfiability test
  (feat-189-reduce-agent-round-trips, GitHub issue #189).
- Removed the inert (fully commented-out, no-op)
  `validate_heading_structure`/`validate_headings` Pydantic
  `model_validator`s from `models/md`'s `MarkdownSection`/
  `MarkdownSection1`..`MarkdownSection6` classes, together with the
  never-populated `_tokens: list[Token]` `PrivateAttr` they would have
  depended on, and `markdown_str.py`'s own fully commented-out dead
  validator block. There is no behavioral change: the removed checks
  were already no-ops, and the real structural invariant ("no
  same-or-higher-level nested heading") remains enforced by
  `MarkdownSection.get_extent`'s stop condition plus
  `MarkdownStr.from_text`'s trailing-completeness check
  (feat-129-remove-inert-heading-validators, GitHub issue #129).
- The MCP server singleton (`server.py`) is now a thin
  `SpecMgrServer(MCPServer)` subclass overriding only the public
  `call_tool`, which re-raises `UnexpectedToolError.__cause__` (the
  original handler exception, `from None`): since `mcp` v2.1.0 (upstream
  #3314) a tool handler's raised exception reached the client wrapped as
  `UnexpectedToolError("Error executing tool <name>")` with the handler's
  own message swallowed, while this repo's documented tool contract is
  that the still-raising usage errors (the `_path_safety` invalid-id
  `ValueError`s, the whole-body domains' `XNotFoundError`s,
  `create_feat`'s `FileExistsError`, ...) surface to the caller as that
  message text. The SDK's own `_handle_call_tool` catch then stringifies
  the re-raised original into the `is_error=True` result -- the v2.0.0
  wire shape minus the `Error executing tool <name>: ` prefix, uniform
  for every registered tool, no per-domain logic. The behavioral guard
  for future 2.x bumps is the new in-process wire-level regression
  `tests/test_mcp_error_contract.py` (4 tests over anyio memory streams:
  malformed id -> original `ValueError` text, well-formed-but-absent id
  -> the domain's not-found text, healthy call -> unchanged success
  shape), not the locked version number (DEC 80305c52,
  feat-221-mcp-220-error-contract, GitHub issue #221).
- The `specmgr docs` generator now ruff-formats the embedded code blocks
  of its own generated markdown (the per-module `api/*.md` pages, the
  `api/README.md` index, and `GENERATED.md`; prose stays byte-identical)
  as one in-place `ruff format` pass over all the written files, after
  the writes -- closing the pre-commit `ruff-format` vs `specmgr-docs`
  byte-identity loop for any module docstring that embeds ruff-not-clean
  code. When ruff is unavailable (the `test` extra is not in published
  `[cli]`/`[mcp]`-only installs) one warning goes to stderr and the pass
  is skipped (the files stay as written), so the command never fails
  (the `similarity` extra's availability-decided-at-call-time precedent);
  a non-zero ruff exit likewise degrades to one warning (naming ruff and
  the exit code) with the command still succeeding and the files left as
  ruff left them; pinned by `TestDocsRuffFormat` in `tests/commands/
  test_docs.py` (feat-221-mcp-220-error-contract, GitHub issue #221).

### Removed

- The 12 `specmgr://<domain>/schema` MCP resources (req/uc/tsk/qa/prb/
  gol/rsk/dec/sop/feat/vcr/sysrs), superseded by the `get_<d>_schema`
  tools (see Added) (DEC 112b6498, feat-189-reduce-agent-round-trips,
  GitHub issue #189).

### Fixed

- `scripts/release.sh`: the v0.36.0 release (PR #212) showed
  `close_pr_if_open`'s single post-merge PR-state read landing in the
  window before GitHub's async merge detection flipped the PR to
  `MERGED` -- the read came back empty/stale, `gh pr close` was issued
  against the already-merged PR, failed, and killed the stage after the
  merge + push had succeeded (issue #213); the helper now retries the
  state read with a bounded backoff (`PR_STATE_RETRY_ATTEMPTS=5`,
  `PR_STATE_RETRY_INTERVAL=3` s, each attempt info-logged, early return
  once the state reads `merged`/`closed`), still attempts `gh pr close`
  after the budget (a genuinely open PR must close), and re-verifies the
  state with a bounded budget of reads after a failed close
  (`PR_STATE_REVERIFY_ATTEMPTS=3`, `PR_STATE_RETRY_INTERVAL` s between,
  never after the last, each info-logged) -- treating the failure as the
  known race (info note, success) as soon as the state reads
  `merged`/`closed`, dying with an actionable message otherwise
  (re-verify keys on the state, not on `gh`'s error text), while the
  three retry variables are guard-checked with an actionable error when
  empty or non-numeric; `pr-merge` now ends with
  `pr-merge: done (...)` in the already-merged-by-GitHub case. Covered
  by new fake-`gh`-shim test cases in `tests/test_release_sh.py`
  (feat-213-release, GitHub issue #213).

- The reference-graph diagram emission layout is now real-parser-valid: the
  per-domain grouping changed from the braceless `package "TYPE" … end
  package` block (a syntax error in PlantUML 1.2026.8 — component
  declarations inside such a block are rejected) to curly `component "TYPE"
  { … }` domain groups, and the never-approved uniform `: refers to` edge
  label is gone — edges render label-free (`{src} --> {dst}` off-cycle,
  `{src} -[#red]-> {dst}` on-cycle). All 22 byte-stable goldens, the
  rulebook §2.9 worked example, and every doc surface were regenerated/
  updated to match (feat-214-rel-invalid-diag, GitHub issue #214).
- A structure-checker false-negative class: a `package` fragment collecting
  component declarations now must close with a `}` line — a named `end
  package` close (braceless- or curly-open) is an error in both modes, and
  an unclosed such fragment at a block boundary (or a bare `@end` close of
  it) is a lenient finding (warning in preflight, promoted error in
  standalone), with the fix hint split by the close kind (the firing
  site), each variant naming the curly-brace group form; `package`
  fragments holding sequence content (the UC subset) are unaffected
  (feat-214-rel-invalid-diag, GitHub issue #214).

### Security

- The `mcp` extra moved `mcp>=2.0.0` -> `mcp>=2.2.0`; the lock resolves
  `mcp` 2.3.0 and lockstep `mcp-types` 2.3.0 with no interpreter-marker
  restriction, so the resolution applies to the full CI-matrix floor
  including Python 3.11. This resolves Dependabot alert #27 (GHSA-
  84m7-p3x7-pcfv, CVE-2026-59951, medium, CVSS 7.5 -- unbounded session
  accumulation in StreamableHTTP stateful mode; this repo is effectively
  not exposed: `stdio`/`sse` only, and the one `streamable-http` path
  already passes `stateless_http=True`) (feat-221-mcp-220-error-contract,
  GitHub issue #221).

## [0.36.0] - 2026-10-13

### Added

- A central, stdlib-only environment-variable registry
  (`biz.dfch.specmgr._envregistry`, a top-level private module, sibling of
  the top-level `_paths.py` -- deliberately NOT under `general/tools/`,
  whose eager `@mcp.tool()` imports would pull the `server`/third-party-
  `mcp` import chain into `cli.py`/`commands/mcp.py`'s module level and
  break `[cli]`-only installs; its stdlib-only import graph is pinned by an
  AST test, mirroring `plantuml/`'s import-free pin): every environment
  variable the package reads is registered at import time of its owning
  module with its name, default (or a presence-based marker carrying no
  default), description, owner, the `server.json` manifest's
  `format`/`choices`, and the `empty_falls_back_to_default` flag -- the 12
  `SPECMGR_*` vars plus the third-party `FASTEMBED_CACHE_PATH` (the
  plantuml trio `SPECMGR_PLANTUML_JAR`/`SPECMGR_PLANTUML_BIN`/
  `SPECMGR_PLANTUML_URL` is registered by its uc-domain consumer
  `uc/tools/validate_plantuml.py` since the `plantuml/` package is
  import-free, and `SPECMGR_TESTS_NO_DOTENV`'s name is sourced from
  `cli.NO_DOTENV_SENTINEL`, which stays the authority)
  (feat-208-env-var, GitHub issue #208).
- Registry-anchored drift tests pinning the registry as the single source
  of truth: `tests/test_envregistry_completeness.py` (every env var read in
  `src/` is registered and every registered var is read in `src/`, both
  directions failing with the specific drifted var named; read-site
  discovery is the `SPECMGR_` prefix net unioned with the quoted form of
  every registered name -- so the third-party var is visible to the scan --
  minus the documented hosting-probe exclusion set, which is pinned) and
  `tests/test_envregistry_coverage.py` (every registered var documented in
  the root `README.md`'s "Environment Variables" section and in
  `server.json`'s `environmentVariables` with faithful `default`/`choices`/
  `format` -- the one machine-dependent default normalized through a pinned
  `<tempdir>` placeholder -- plus the three `specmgr mcp` Typer options'
  `default=` values pinned to be registry-record references that evaluate
  to the registry defaults), both on the shared read-site scanner
  `tests/_env_scan.py` extracted from feat-126's drift test, whose own
  `setUp` now runs on the registry-aware discovery pattern so the
  manifest's third-party var is visible to it as well (assertions
  unchanged) (feat-208-env-var, GitHub issue #208).
- The pre-migration `specmgr://config` golden fixture
  (`tests/fixtures/config-golden/specmgr-config.pre-migration.json`,
  captured under a documented controlled environment: a temp-dir CWD, none
  of the 13 registered vars set, the standard all-extras install so the
  `fastembed` spec lookup is stable) and its byte-comparison test
  (`tests/general/resources/test_config.py::TestConfigGoldenIdentity`,
  temp-dir prefixes normalized), pinning that the read-site migration
  changed no observable behaviour (feat-208-env-var, GitHub issue #208).
- The previously-undocumented environment variables, now in the root
  `README.md`'s "Environment Variables" section: `SPECMGR_MCP_TRANSPORT` /
  `SPECMGR_MCP_HOST` / `SPECMGR_MCP_PORT` (the three `specmgr mcp` option
  env vars, previously documented only in the CLI options table),
  `SPECMGR_TESTS_NO_DOTENV` (the presence-based test/CI dotenv sentinel,
  previously undocumented anywhere), and `FASTEMBED_CACHE_PATH`
  (previously mentioned only in the "Semantic Similarity Search" section)
  -- and in `server.json`'s `environmentVariables`: `FASTEMBED_CACHE_PATH`
  (whose machine-dependent default is documented with the `<tempdir>`
  placeholder) (feat-208-env-var, GitHub issue #208).
- The deterministic reference-graph → PlantUML diagram pipeline
  (feat-207-reference-graph, GitHub issue #207): the frozen rulebook
  shipped as the `specmgr://reference-graph` resource (raw markdown) —
  the 14-entry palette, the bracketed alias/label/truncation rules, the
  title override + defaults, the FEAT-exclusion rule, the bare-`feat-NNN`
  source-id rejection (use `list_feat` to discover the exact id), the
  SCC cycle rule + red `-[#red]->` arrow, the construction semantics,
  and the CLI file layout, with the validation chain reused as-is from
  the UC rulebook §3–§6; the structure-checker amendment in the
  import-free `plantuml/` package (the declaration grammar gains the
  `component` keyword and a bracketed `as` alias, recorded unbracketed,
  with the `_strip_operand` bracket unwrap — the dated note lives in the
  UC rulebook §6.1; the existing UC goldens stay byte-identical); the
  pure, stdlib-only library (`general/models/reference_graph.py`'s
  frozen model + byte-stable renderer + iterative Tarjan SCC cycle
  marking, `general/tools/_reference_graph.py`'s builders,
  `general/tools/_diagram_config.py`'s env helper); the
  `get_reference_diagram`/`get_reference_diagram_all` MCP tools (the
  13-domain `WholeBodyOrAdrType` surface — `adr` included; the guard
  order: `ValueError` for a wrong-format `type`/`id`/`depth` before any
  filesystem access, the source domain's `XNotFoundError` for a missing
  source, the non-raising `ParseFailureResult` for an existing-but-
  broken scoped source; the registry-wide tool never raises for
  content); the `specmgr://config` static `diagram` section
  (`SPECMGR_DIAGRAM_MAX_TITLE`'s set/valid/default 40/resolved — the
  raw env value never disclosed); the `SPECMGR_DIAGRAM_MAX_TITLE` env
  var (an int, default 40 — the resolved-node H1 label limit,
  word-boundary cut + `…`; the diagram title is sanitized but never
  truncated; a set-but-invalid value falls back to 40), documented in
  `server.json`, the root `README.md`, the rulebook, and the tool/CLI
  docstrings; the `specmgr diagram refs <type> <id> [...]` / `specmgr
  diagram refs all` CLI (exit codes 0/1/2, the lazy `mcp`-extra import,
  `<id>.refs.puml` / `reference-graph.puml` under `diagrams/refs/`,
  written artifacts checker-clean by construction); and the host surface
  (the `specmgr-refs` skill's fifth diagram workflow row — the
  rendered/diagram/PlantUML/`.puml` phrasings; the bare "show me the
  reference graph[, N levels deep]" phrasing stays with the multi-hop
  text row — plus the new `/ref-graph` command).
- A bidirectional drift regression test (`tests/test_server_json.py`) guarding
  `server.json`'s `environmentVariables` against the `SPECMGR_*` environment
  variables the code actually reads in `src/`: the test scans the source for the
  four read-site shapes (string-literal assignment, `getenv`, `environ` access,
  and Typer `envvar=` option), asserts set equality in both directions (a failure
  names the specific entries missing from the manifest or extra in it), and pins
  the manifest's structural invariants (unique `name`s, non-empty `description`s,
  and `default` present iff the code reads the variable with a default); the
  false-positive guards (docstring-prose/comment mentions, and the
  `_SPECMGR_ROOT` identifier that merely contains the prefix) are pinned by
  negative fixture cases (feat-126-server-json-env-drift, GitHub issue #126).
- `server.json` (the MCP Registry publisher manifest) now lists the six
  `SPECMGR_*` environment variables the code reads that were previously
  undocumented: the two presence-based feature gates `SPECMGR_SIMILARITY_DISABLED`
  (opt-out for the semantic-similarity search feature and its server-startup
  warmup phase) and `SPECMGR_FEAT_WARMUP_DISABLED` (opt-out for the `feat`
  domain's two server-startup cache-warming phases); the three PlantUML
  validation-source selectors `SPECMGR_PLANTUML_JAR` /
  `SPECMGR_PLANTUML_BIN` / `SPECMGR_PLANTUML_URL`, of which the first one
  set (in that order) is the only source used, with no fall-through, no
  PATH discovery, and no public default (all three unset is the offline
  structure-only floor, and diagram content is only sent to a PlantUML
  server if the URL is set); and `SPECMGR_TESTS_NO_DOTENV`, the
  presence-based test/CI sentinel that skips the CLI's module-level
  default `.env` load entirely when set. All six entries carry a `name`
  and a presence-based `description` only -- no `default`, mirroring the
  gating the code performs (set to any value to enable; unset by default)
  and what `specmgr://config` reports (the `similarity.disabled`,
  `feat_warmup_disabled`, and `plantuml` fields)
  (feat-126-server-json-env-drift, GitHub issue #126).
- An optional, case-insensitive `glob` id-filter parameter (third
  position, after `max_results`/`offset`) on the twelve paged `list_<d>`
  MCP tools -- `list_feat` plus `list_req`/`list_uc`/`list_tsk`/
  `list_qa`/`list_prb`/`list_gol`/`list_rsk`/`list_dec`/`list_sop`/
  `list_vcr`/`list_sysrs`: a row is kept iff its full id matches the
  pattern (the `feat-NNN-slug` folder name for `feat`, the UUID for the
  other eleven), evaluated by one shared `general/tools/_listing.py`
  helper (`filter_summaries_by_glob`) so the matching rule cannot drift
  between domains; `total`, `offset`/`max_results` paging, `truncated`,
  and `error_count` are all computed on the filtered row list
  (failed-to-parse rows carry `id=None` and never match, so a
  glob-given result has `error_count = 0` by construction),
  `glob=None` (the default) leaves every outcome byte-identical to the
  pre-glob behaviour, and an empty string is a pattern that matches
  nothing. `list_adr` is deliberately excluded (ADR is being phased
  out, issue #46). Covered by twelve new fixture test modules, one per
  tool (feat-200-list, GitHub issue #200).

### Changed

- Every env-var read site in `src/` -- except the import-free `plantuml/`
  package (which keeps its own direct `os.environ` reads behind its
  injectable `env` mapping, the trio registered by its uc-domain consumer)
  and `commands/mcp.py`'s three out-of-scope hosting-platform probes
  (`KUBERNETES_SERVICE_HOST`, `RAILWAY_PROJECT_ID`, `RENDER`) -- now reads
  through the registry's `get`/`get_with_default` accessors, with today's
  exact per-site semantics preserved: set-but-empty stays present for the
  `is not None` gates and the `specmgr://config` presence reports, falls
  back to the registered default for the four flagged vars
  (`SPECMGR_ADR_DIR`/`SPECMGR_DOCS_DIR`/`SPECMGR_FEAT_DIR`/
  `FASTEMBED_CACHE_PATH`), and stays absent for the truthiness-read
  `SPECMGR_TESTS_NO_DOTENV` sentinel; the three base-dir modules'
  `DEFAULT_*` constants and the three Typer MCP option defaults are now
  derived from the registry records (values unchanged: `docs/adr` /
  `docs` / `.specmgr/feat` and `stdio` / `localhost` / `8000`);
  `specmgr://config`'s JSON output is byte-identical to the pre-migration
  golden (pinned by test), and no env var name, default, or observable
  behaviour changed -- the existing suite stays green throughout (4428 ->
  4479 passed, all new) (feat-208-env-var, GitHub issue #208).
- The 12 `create_<d>` and 12 `parse_<d>` MCP tools now return the
  non-raising `ValidateResult` (`valid=False`, a single capped
  `errors[].message` -- 300 chars, exactly as the generic `validate`
  tool caps it, feat-110) on a content-validation failure (the
  caller-submitted body for `create_<d>`; an existing-but-broken file
  for `parse_<d>`) instead of raising
  `AssertionError`/`pydantic.ValidationError`; `parse_<d>`'s
  `OSError`-family file-access errors from `Path.read_text()`
  (a truly-absent or unreadable path) and `create_feat`'s `ValueError`
  (malformed id) / `FileExistsError` (already-existing id/folder)
  caller-usage errors still raise -- compound-failure precedence:
  content validation runs before `create_feat`'s id guards, so a
  compound failure (invalid content + a malformed or already-existing
  id) returns the `ValidateResult` first and the guard never runs in
  that call; the success return shapes are unchanged (the
  frontmatter-only write-tool shape, feat-69). Case 5 of the ADR
  519d1206-4d2a-4500-9046-6db635209996 non-raising structured-result
  chain (feat-204-create-error, GitHub issue #204, ADR
  f14f125e-eaad-4f4f-a6fd-3c931bed726e).
- Agents repeatedly emitted the literal `fff` in timestamps because the
  packaged instruction files, domain docstrings, and the runtime
  validation error described the millisecond field with the placeholder
  notation `yyyy-MM-dd[T ]HH:mm:ss.fff[Z|±HH:MM]`; this replaces that
  placeholder with `SSS` (the established repeated-letter millisecond
  pattern, marking the field as exactly three digits) across the 12
  packaged instruction files, the domain docstrings, the runtime error
  message wording in `models/md/frontmatter.py`, the generated JSON
  schemas (the `docs/` and packaged `data/` copies), the generated
  `docs/api` pages, and `AGENTS.md`; the accepted timestamp formats,
  separators, and validation regexes are unchanged, and the historical
  ADRs 23a14195 and 8c889262 are deliberately untouched (feat-183-ts-fff,
  GitHub issue #183).
- `server.json`'s three stale `SPECMGR_MCP_*` entries were corrected to
  match the code (`commands/mcp.py`): `SPECMGR_MCP_TRANSPORT`'s `choices`
  now list all three supported transports (`stdio`/`sse`/
  `streamable-http`, previously `stdio`/`sse` only), and
  `SPECMGR_MCP_HOST`/`SPECMGR_MCP_PORT`'s descriptions now read
  "SSE/streamable-http mode only" (previously "SSE transport only"). The
  root `README.md`'s "Background warmup at server startup" paragraph now
  documents the unified server-startup warmup thread's three ordered
  phases (the `feat` frontmatter and full-parse warmup, then the
  similarity warmup) and the previously missing
  `SPECMGR_FEAT_WARMUP_DISABLED` gate, so the "Environment Variables"
  section is accurate for all eight `SPECMGR_*` variables the code read
  at that point (the three plantuml selectors and the test/CI dotenv
  sentinel added by the merged feat-185 content are covered by the Added
  entry above)
  (feat-126-server-json-env-drift, GitHub issue #126).

### Fixed

- `scripts/release.sh`: three defects surfaced by the v0.35.0 release are
  fixed -- the dev CI gate (`latest_dev_run_tsv`) now also filters by
  workflow name ("Lint and Test") and `event == "push"`, since a green
  dependabot "Graph Update" run on the same head SHA could previously
  satisfy the gate while the real CI run was still in flight; `pr-create`'s
  `wait_for_pr_checks` now treats this environment's `gh` 2.4.0 exit code 1
  for PENDING checks (not just failing ones) as "keep polling" rather than
  a fatal error, only dying on a genuine terminal failure state; and
  `pr-merge`'s PR close is now `close_pr_if_open`, which reads the PR's
  state via the REST API and skips the close when GitHub has already
  marked it merged/closed after the local fast-forward merge + push (the
  previous unconditional `gh pr close` failed with a GraphQL error in that
  case). `status`'s `pr` line also now reports `merged (tag vX.Y.Z on
  origin/main)` for the normal post-release state, and `help`'s usage
  output is no longer truncated. Covered by a new `tests/test_release_sh.py`
  fake-`gh`-shim unittest suite.

## [0.35.0] - 2026-10-06

### Added

- The formalised UC → PlantUML diagram pipeline (feat-185-uc-diagrams,
  GitHub issue #185, DEC 7a626b12-b189-4561-a51d-ffb2e9e193b4): the
  import-free, stdlib-only `plantuml/` package — the classic `SoWkI…`-form
  URL text encoder, the two-mode structure checker, the jar/bin/url
  validation backends, and the strict first-set-wins, no-fall-through
  validation chain over exactly three `SPECMGR_PLANTUML_*` env vars (a
  set-but-unavailable source is a hard failure; only the all-unset state
  degrades to the structure-only floor); the three deterministic v2
  renderers (`render_uc_diagram`, `render_use_case_package`,
  `render_uc_sequence_skeleton` — sequence participants/trigger/notes/`alt`
  fragments deterministic, unattributable messages as `UNATTRIBUTED`
  markers for the agent; unanchored sequence notes emitted as
  `note left of {primary-actor-alias}` — amended 2026-10-05 from bare
  `note`, then anchored 2026-10-06 after the verified PlantUML 1.2026.8
  self-message/note-left crash bug); the frozen rulebook resource
  `specmgr://uc/plantuml` (the normative UC → PlantUML mapping + validation
  spec, incl. the URL classification matrix with its recognised
  200+crash-page INVALID row) plus the packaged PlantUML-source
  template/example pair (`specmgr://uc/plantuml-template` /
  `specmgr://uc/plantuml-example`); seven new MCP tools (`get_uc_diagram`,
  `get_use_case_package_diagram`, `get_uc_sequence_skeleton`,
  `validate_plantuml`, `get_uc_plantuml_template`,
  `get_uc_plantuml_example`, `plantuml_encode`); the
  `generate_uc_sequence_diagram` prompt (the rulebook §3.8 agent flow:
  attribute every `UNATTRIBUTED` marker — `question` tool whenever not
  confident — green at the highest available layer before the host-native
  write); the `specmgr://config` plantuml section (presence-only
  `jar`/`bin`/`url` + `selected`); three CLI commands (`specmgr diagram uc`
  — the deterministic per-UC + package diagrams with `--check` byte-diff,
  never touching agent-owned sequence files; `specmgr plantuml-check` —
  any `.puml` through the chain, exit codes 0/1/2/3;
  `specmgr plantuml-encode` — offline classic encodings); and the OpenCode
  host surface (the self-triggering `uc-diagram` skill + the
  `/uc-diagram <id>` command). Real-parser tests are env-gated: they run
  where a `SPECMGR_PLANTUML_*` source is configured and skip cleanly (with
  a reason) on unconfigured checkouts.
- A `refine-feature`/`review-feature` OpenCode command+skill+agent trio
  (`.opencode/command/refine-feature.md`, `.opencode/skills/refine-feature/
  SKILL.md`, `.opencode/agent/feat-refiner.md`; `.opencode/command/
  review-feature.md`, `.opencode/skills/review-feature/SKILL.md`,
  `.opencode/agent/feat-reviewer.md`, Refs #190): `feat-refiner`
  sanity-checks a **planned** `.specmgr/feat/<id>/README.md` plan --
  traceability, Phase/Task numbering, a transitive cycle-safe
  `Depends On`/`Blocks`/`Related Decisions` reference-graph walk, scope and
  status consistency -- while `feat-reviewer` reviews a **finished**
  implementation's code diff against that same plan using a Google
  code-review-derived checklist layered with the nine ISO/IEC 25010:2023
  product-quality characteristics; both report Errors/Gaps/Discrepancies/
  Improvements/Positives as TSK-compatible `- [ ] <ID>: <description>`
  checklist lines. Each agent's checklist is layered so the two
  `.opencode/agent/*.md` files stay copy-paste-portable to any other
  specmgr-based repo: a Generic layer (portable as-is) plus an optional,
  purely-local third layer read from a new `.specmgr/conventions/
  feat-reviewer.md` / `.specmgr/conventions/feat-refiner.md` file, applied
  only if that file exists in the target repo.
- A `numbered: bool = False` parameter on every `get_<d>` tool for the
  12 whole-body domains (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs;
  `get_adr` unchanged) (feat-153-off-by-n, GitHub issue #153, ADR
  19ff316b-cd11-41a7-a616-ffd84917da51): meaningful only combined with
  `raw=True`, it prefixes every returned body line with its 1-based
  absolute body-line number in the `"<n>: "` form (plain decimal, no
  padding), so a number seen can be fed straight back into the generic
  `update` tool's `offset` without manual counting -- windowed reads
  number from the clamped offset `max(1, k)` and never restart at 1
  within a window, keeping numbered output in `update`'s own coordinate
  space. `numbered=True` combined with `raw=False` raises `ValueError`
  before any file access (mirroring the existing `offset`/`limit`-with-
  `raw=False` guard, now factored into the shared `validate_read_args`
  helper in `general/tools/_splice.py`), and a numbered read of a
  document that exists but fails to parse returns the non-raising
  `ParseFailureResult` (feat-150, DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c),
  never numbered text. The default (`numbered=False`) output remains
  byte-identical to the existing `raw=True` text, and the `numbered`
  prefix is one format family with the new `update` `snippet` (each
  snippet line is a 2-character marker prefix plus exactly the line a
  numbered read prints for that number).
- A new `### Risks` cross-reference sub-list (to `rsk`) in `req`/`gol`/
  `dec`/`sop`'s `## Related Artifacts` section, added in the slot the
  removed `### Acceptance Criteria` sub-list occupied (GitHub issue #135).
- A project-local `specmgr-refs` OpenCode skill
  (`.opencode/skills/specmgr-refs/SKILL.md`), the agent-initiated surface
  of the feat-144 cross-reference retrieval stack: it loads itself when a
  task matches reference-retrieval phrasings, routes single-document
  retrieval to the `list_references` MCP tool, the `ref-finder` subagent,
  or the `/refs` command (a pointer, never a re-implementation), and
  codifies the compositions the command and subagent do not cover -- the
  multi-hop reference-graph traversal (per-level `list_references` calls,
  seen-set dedup, pagination while `truncated`), the batch resolution
  validation across the 12 whole-body domains (req/uc/tsk/qa/prb/gol/
  rsk/dec/sop/feat/vcr/sysrs -- the `list_references` source enum
  additionally accepts `adr`, deliberately excluded here), and the reverse
  lookup (which documents reference a given `<type> <id>`), all preserving
  `ref-finder`'s read-only posture and shared **NOT FOUND** reporting
  conventions (feat-152-ref-skill, GitHub issue #152).
- A `SPECMGR_FEAT_WARMUP_DISABLED` environment variable
  (feat-187-list-feat-timeout, GitHub issue #187): when present, it opts
  the `feat` domain's two background cache-warming phases (frontmatter and
  full-parse) out of the unified `specmgr-startup-warmup` thread, mirroring
  the pre-existing `SPECMGR_SIMILARITY_DISABLED`'s own gate for the
  similarity-cache phase. Its resolved state is reported by a new
  `specmgr://config` resource field, `feat_warmup_disabled`.

### Changed

- **BREAKING**: the generic `update` tool's success return changes,
  across all 12 whole-body domains (req/uc/tsk/qa/prb/gol/rsk/dec/sop/
  feat/vcr/sysrs; `adr` excluded), from the per-domain frontmatter object
  only (feature feat-69-update-context's "frontmatter-only" precedent) to
  a new `UpdateResult` wrapper exposing `frontmatter` (the same
  per-domain frontmatter object) plus `snippet: str | None`
  (feat-153-off-by-n, GitHub issue #153, ADR
  19ff316b-cd11-41a7-a616-ffd84917da51): in range mode (`offset` given,
  except the whole-body-equivalent `offset=1` + omitted-`limit` range),
  `snippet` is the before/after window of the touched range -- up to 2
  unchanged context lines above, the dropped lines (numbered pre-splice),
  the inserted lines (numbered post-splice), and up to 2 unchanged
  context lines below, each line rendered `<marker> <n>: <line text>`
  (`-`/`+`/space marker) -- bounded by the touched range, not the document
  size (no hard cap); in whole-body mode and for that whole-body-
  equivalent range, `snippet` is `None`, so the return shape is uniform
  across both modes and every domain. Callers and tests that read
  frontmatter fields directly off the result move to
  `result.frontmatter`. `set_status`, `set_classification`, every
  `create_<d>` tool, and the already-merged generic `edit` tool keep
  their existing frontmatter-only (respectively path-string) returns
  unchanged. `update`'s description now also warns that `offset`/`limit`
  address the frontmatter-stripped body, never the raw on-disk file (the
  YAML frontmatter block is variable-length), and that a
  `numbered=True` read's output must never be fed back verbatim into
  `content` without stripping the `"<n>: "` prefix.
- **BREAKING**: every cross-reference sub-list under `req`/`gol`/`dec`/
  `sop`'s `## Related Artifacts` (`Requirements`, `Decisions`, `Goals`,
  `Risks`, plus `sop`'s own `Sops` self-reference) now enforces a common
  bullet format: `"<TAG> <uuid>: <title>"` (space-separated, lowercase
  8-4-4-4-12 hex UUID, full-line match). A previously-valid but
  unvalidated bullet -- e.g. the old dash form `REQ-9687: <title>` or a
  malformed UUID -- is now rejected with `pydantic.ValidationError`. Each
  item also now supports an optional trailing notes paragraph
  (`MarkdownListItemWithNotes`), matching `sysrs`'s existing shape. The
  shared format validator/pattern was extracted into a new
  `models/md/_cross_reference.py` helper, reused by `sysrs` and `vcr`
  instead of their own independent, duplicated implementations, and the
  four domains' recurring `Requirements`/`Decisions`/`Goals`/`Risks`
  classes are now thin subclasses of new shared `RequirementsBase`/
  `DecisionsBase`/`GoalsBase`/`RisksBase` classes in
  `models/md/common_sections.py` (mirroring the `SourceBase`/RASCI
  precedent from feat-29-dec-source-roles). `Decisions` in these four
  domains now accepts only the `DEC` tag (rejects `ADR`), since `adr` is
  slated for eventual removal (issue #46) -- `sysrs`'s own, structurally
  separate `## Decisions` section still accepts `DEC|ADR`, a deliberate,
  documented asymmetry. The 14 real, on-disk `docs/req/*.md` documents
  were migrated ahead of time from the unvalidated `GOL-<uuid>` (dash)
  form to the newly-enforced `GOL <uuid>` (space) form so they keep
  parsing under the tightened schema. Packaged examples, templates, and
  create/update instructions for `req`/`gol`/`dec`/`sop` were updated to
  match (GitHub issue #135).
- The four generic mutation tools (`update`, `edit`, `set_status`,
  `set_classification`) now return the non-raising structured
  `ParseFailureResult` (`error`/`path`/`id`) -- instead of raising the
  domain's not-found error -- when the target id's only matching on-disk
  file fails to parse (GitHub issue #170, feat-170-update-edit-
  parse-failure, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, the fourth
  extension of the DEC 519d1206 client-side-`isError`-truncation
  non-raising structured-result workaround chain, after `validate`'s
  `{valid, errors}` result, `set_status`'s `InvalidStatusResult`, and
  `get_<d>`'s `ParseFailureResult`): the per-domain adapters catch the
  `load_by_id` failure, probe the domain's existing parse-failure lookup
  (the same helper every `get_<d>` tool uses, with the same
  `read_fn`/`assert_within` mirroring), and return the result, so the
  `error` text is byte-identical to the domain's `list_<d>()` failed
  row's `error` for the same file (identical field path and cause,
  including the trailing pydantic documentation line -- fixed by
  feat-162-doc-cache-exception-footer, GitHub issue #162). A truly-absent
  id still raises the domain's own not-found error, every caller-usage
  `ValueError` is unchanged (invalid id shape, unknown `type`,
  range-coordinate misuse, `edit`'s OC-parity guards -- pre-dispatch
  identical-input/empty-`old_str` and stage-1 match guards, `set_status`'s
  `superseded_by` misuse), and nothing is written to disk in any failure
  case.
- `update`/`edit` additionally return the non-raising
  `ValidateResult(valid=False, errors=[{message}])` -- instead of raising
  `AssertionError`/`pydantic.ValidationError` -- for a content-validation
  failure on the submitted new content (or, for `edit`, on the post-edit
  result): the single `errors[].message` is capped at 300 characters
  exactly as the generic `validate` tool caps it (feat-110), mirroring
  `validate` including its own caught-exception set (GitHub issue #170,
  DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f).
- `vcr`/`feat`/`dec`/`sop`/`sysrs`/`tsk`: the timestamped entries'
  `content` field now accepts any markdown content -- multiple
  paragraphs, lists, code blocks, block quotes -- not just a single
  CommonMark paragraph: `UpdateEntry.content` (in `## Updates` for
  `vcr`/`dec`/`sop`/`sysrs`, in `## Recent Updates` for `tsk`, and in
  `### Updates` for `feat`) and `feat`'s own `DecisionEntry.content`
  (in `### Decisions Made`) are retyped from `MarkdownParagraph` to a
  per-domain, opaque markdown leaf (`UpdateEntryContent`, plus `feat`'s
  `DecisionEntryContent`), following the `qa` `### Introduction`
  precedent (GitHub issue #114). The change is backward-compatible (a
  strict superset): every previously valid single-paragraph entry parses
  and round-trips unchanged, `content` remains mandatory, and a
  blank/whitespace-only entry body still fails (GitHub issue #180).
- The `list_references` tag vocabulary gains `FEAT` -- a `FEAT` tag now
  references a feature's full `feat-NNN-slug` id or bare `feat-NNN`
  number (instead of a uuid), resolved to the feature's title (its H1
  with the `Feature: ` prefix stripped) and on-disk path, like every
  other reference tag; the existing UUID tags are byte-unchanged
  (`FEAT <uuid>`-shaped text matches nothing) (feat-177-list-ref-feat,
  GitHub issue #177).

### Removed

- **BREAKING**: the `### Acceptance Criteria` cross-reference sub-list
  (`AcceptanceCriteria`/`acceptance_criteria`) is removed entirely from
  `req`/`gol`/`dec`/`sop`'s `## Related Artifacts` section -- it referenced
  an artifact type that was never implemented as a standalone domain;
  acceptance criteria only ever existed as `AC-NNN` entries inside a `vcr`
  document, which already owns the correct backward link (`## Verifies`).
  Any existing document populating `### Acceptance Criteria` now fails to
  parse via `get_<d>`/`parse_<d>`/`update`/`create_<d>` round-trips until
  it is migrated to the new `### Risks` sub-list (see "Added"/"Changed"
  above) (GitHub issue #135).

### Fixed

- `general.tools._doc_cache.DocCache`'s `_fresh_exception` reconstruction
  of a cached `pydantic.ValidationError` now preserves the trailing
  `https://errors.pydantic.dev/...` documentation-link footer for a
  genuine body-field failure (a recognized, pydantic-core-builtin error
  kind), instead of unconditionally dropping it via a blanket
  `PydanticCustomError` wrap. As a result, `get_<d>`'s non-raising
  `ParseFailureResult.error` and `list_<d>`'s failed-row `error` for the
  same broken file are now byte-identical in both read orders (list-first
  and get-first), not merely the same defect modulo that trailing line
  (GitHub issue #162).
- `list_feat`'s cold-scan timeout (feat-187-list-feat-timeout, GitHub
  issue #187, DEC 3982712a-a46b-4b2b-809f-9c6925a49b44): the tool's very
  first call against a cold server process now returns the complete
  directory (`total` correct from call one) well under any client request
  timeout, regardless of corpus size, instead of potentially timing out
  on a large `.specmgr/feat` corpus (348.6 s measured over this repo's own
  corpus at one point) -- `list_feat` now resolves every folder from one
  file read plus a parse-free cache lookup (falling back to a
  frontmatter-plus-H1-only "dirty" parse on a cache miss) rather than a
  full-body parse of every file on every call. One trade-off: `list_feat`'s
  own failure-visibility for `feat` documents is now time-qualified -- a
  body-level parse defect in a given file may transiently appear healthy
  in `list_feat`'s row until the background warmup, or an on-demand
  `get_feat` call, has fully parsed that file; `get_feat` itself is
  unaffected and remains the full-fidelity authority throughout.

## [0.34.0] - 2026-09-29

### Added

- Two new generic MCP tools for cross-domain semantic similarity
  (GitHub issue #134): `find_related` finds the documents most related to
  an existing document, given its `type`/`id`, and `find_similar_text`
  finds the documents most similar to a free-form `query` (for
  pre-creation dedup/discovery checks). Both rank by cosine similarity of
  local sentence embeddings across every whole-body domain (req, uc, tsk,
  qa, prb, gol, rsk, dec, sop, feat, vcr, sysrs; `adr` is excluded
  structurally), returning up to `top_k` (default 10, validated 1..100)
  `{type, id, title, status, path, score}` rows sorted by score
  descending; an unparseable candidate still appears, embedded from its
  full raw text, with the `<failed to parse>` marker title/status and
  `id = null`.
- A new optional `similarity` dependency extra holding the embedding
  backend (`fastembed` + `BAAI/bge-small-en-v1.5`, CPU-only via ONNX
  Runtime) (GitHub issue #134) -- install with
  `pip install 'biz-dfch-specmgr[similarity]'`; the model is downloaded
  once on first use, after which inference is fully local.
- The presence-based `SPECMGR_SIMILARITY_DISABLED` environment variable
  (any value) to opt out of the similarity feature at runtime (GitHub
  issue #134).
- A structured, non-raising `{available: false, reason, message}`
  result that both similarity tools return instead of raising whenever
  the embedding backend is unavailable (the `similarity` extra not
  installed, the model failing to load, or the opt-out flag present) --
  the tools always register and stay in the tool list (GitHub issue
  #134).
- A static `similarity` section on the `specmgr://config` resource for
  the semantic-similarity feature (GitHub issue #134, feat-134 Phase
  7): whether the `similarity` extra (`fastembed`) is installed (an
  `importlib.util.find_spec` spec lookup, never an import), whether the
  presence-based `SPECMGR_SIMILARITY_DISABLED` opt-out flag is set, the
  fixed model name (`BAAI/bge-small-en-v1.5`), and the resolved model
  cache directory (`FASTEMBED_CACHE_PATH` if set, else
  `<tempdir>/fastembed_cache`) -- reported, never created: reading the
  resource stays side-effect-free (no model load, no directory
  creation). It reports static configuration only; the tools' own
  dynamic runtime availability remains their structured
  `{available: false, reason, message}` result (no `loaded` field).
- The installed `fastembed` package version on the `specmgr://version`
  resource (GitHub issue #134, feat-134 Phase 7), or `null` when the
  `similarity` extra is not installed -- read via `importlib.metadata`,
  never by importing `fastembed` itself.
- A consolidated `### Semantic Similarity Search` subsection in the
  README's `## MCP Server` section (GitHub issue #134, feat-134 Phase
  7): what `find_related`/`find_similar_text` do (and that both always
  register regardless of install/runtime state), the install commands
  (cross-referenced with the `## Installation` section), the
  backend/model identity (`fastembed` + `BAAI/bge-small-en-v1.5`,
  CPU-only ONNX Runtime), the non-blocking background warmup thread at
  server startup (correcting the prior "on first use" wording), the
  model cache location/override (`FASTEMBED_CACHE_PATH`), the
  `SPECMGR_SIMILARITY_DISABLED` opt-out, and pointers to the extended
  `specmgr://config`/`specmgr://version` resources for runtime
  introspection.

- `repair`, a new cross-cutting MCP prompt in `general/prompts/`
  (feat-150-mcp-lifecycle-commands, GitHub issue #150, Phase 1):
  `repair(type, id=None)` narrates repairing a whole-body document
  (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs; ADR is explicitly out
  of scope) that currently fails to parse -- discover it via
  `get_<d>(id)`'s non-raising `ParseFailureResult`-shaped result (with an
  `id` -- the result carries `error`, the parse-failure message,
  byte-identical to `list_<d>()`'s failed-row `error` for the same file
  (identical field path and cause, including the trailing pydantic
  documentation line -- feat-162-doc-cache-exception-footer, GitHub issue #162),
  plus `path`, the absolute on-disk file; a truly absent id still raises
  the domain's not-found error; DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c)
  or `list_<d>()`'s `<failed to parse>` failed row (without one, whose
  `title`/`status` carry the marker and whose `id` is null while
  `ref`/`path`/`error` are populated), read the raw file with the host's
  own file-read tool, fix only what the enriched error addresses while
  preserving the frontmatter `id`/`created`/`status`/`version`
  byte-for-byte and leaving `updated` untouched (a repair is not an edit),
  loop the generic `validate(type, content, full=True)` tool over the full
  raw text until green, write the repaired text back to the same path via
  the host's own file-write tool -- never via the generic `update` (or
  `edit`) tool, which re-parses the existing document first and is
  structurally unable to repair a document that fails to parse -- and then
  confirm the repair against the file as it now exists on disk with one
  more real `get_<d>(id)`/`list_<d>()` call; on a host without file
  read/write tools it degrades to diagnose-only (report the error and the
  proposed fix, touch nothing). `type` is validated against
  `general.tools._domains.WHOLE_BODY_DOMAINS` (single source of truth) and
  fails fast with an actionable `ValueError` for `adr` and unknown domains.
- The `doc-repairer` subagent (`.opencode/agent/doc-repairer.md`) and the
  `/repair <type> [id]` opencode command
  (`.opencode/command/repair.md`, `$1`/`$2` positionals,
  `agent: doc-repairer`) implementing the same repair loop with real file
  access: workspace-wide `edit`/`write` permissions (the broken document
  may live under any domain base directory), explicit
  `read`/`glob`/`grep`/`list`/`question`/`todowrite` allows, and
  `task`/`bash`/`external_directory` denies (feat-150-mcp-lifecycle-
  commands, GitHub issue #150, Phase 1).
- The self-triggering `repair` OpenCode Skill
  (`.opencode/skill/repair/SKILL.md`, `name: repair`), which activates when
  an agent organically encounters a failed-to-parse specmgr document
  mid-task (not only via an explicit `/repair` invocation) and defers to
  the `doc-repairer` subagent via the `task` tool when available, else
  narrates the same condensed host-native loop (feat-150-mcp-lifecycle-
  commands, GitHub issue #150, Phase 1, REQ-012).
- `ParseFailureResult`, a new shared, non-raising Pydantic model in
  `general/models/` (feat-150-mcp-lifecycle-commands, GitHub issue #150,
  Phase 1a, DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c) -- the third member of
  the DEC 519d1206 client-side-`isError`-truncation workaround chain (after
  `validate`'s `{valid, errors}` and `set_status`'s `InvalidStatusResult`):
  fields `error` (the parse-failure message), `path` (absolute on-disk file
  path), and `id` (the requested id, echoed). Backed by a new shared helper
  `general.tools._doc_paths.find_parse_failure(base_dir, id_, read_fn)` for
  the 11 flat-file domains (scans for the single file whose stem encodes
  `id_` as a hyphen-bounded token -- the flat-file naming is
  `<type>-<id>-<slug>.md` -- and reports a parse-failing file's
  `(path, str(exc))`) and a bespoke `feat.tools._paths.find_feat_parse_failure
  (base_dir, id_)` for `feat` (the folder name IS the id, so no scan).
- A fixed, permanent numbering scheme for phases and tasks inside `feat`
  (Feature) documents' `### Task List` (`feat/models/v1`), modeled on the
  QA question numbering of feat-156 (GitHub issue #156): `Phase` headings
  now carry 3-digit zero-padded numbers starting at 100, step 10
  (`#### Phase 100: X`, `#### Phase 110: ...`, alias `^Phase \d{3}: .+$`),
  and every Task List checklist item now carries a `Task NNN.MMM: ` number
  prefix (3-digit phase component, dot, 3-digit task component, the task
  component also starting at 100, step 10, within its phase) --
  `- [ ] Task 100.100: Y` (or `- [x] ...` once done) -- enforced by a new
  feat-local `FeatTaskItem` in `feat/models/v1/body.py` that subclasses
  `tsk`'s own `TaskItem` and re-matches the prefix against the inherited,
  checkbox-stripped `description` (the same layering
  `AcceptanceCriterionItem` uses for `ACC-NNN: `), evaluated eagerly at
  parse time with actionable errors (document-relative field path, 1-based
  line, expected shape). Only the number SHAPES are enforced: the step-10
  increment, uniqueness, and the match between a task's phase component and
  the enclosing phase number stay authoring conventions, so gaps and
  in-between numbers (e.g. `Phase 105`, `Task 100.105`) always parse and a
  number is permanent once assigned (removals leave gaps). The packaged
  template and example and both JSON schema artifacts use the new scheme
  and round-trip through `parse_feat` (feat-163-feat-numbering, GitHub
  issue #163).
- The `feat-numbering` project OpenCode Skill
  (`.opencode/skills/feat-numbering/SKILL.md`, `name: feat-numbering`):
  teaches the FEAT Task List numbering scheme (3-digit zero-padded phase
  numbers starting at 100, step 10; `Task NNN.MMM: ` task lines;
  shape-only enforcement; in-between insertion without renumbering;
  permanent numbers) by mirroring the prompts' canonical scheme paragraph,
  directs agents to the authoritative `specmgr://feat/template`/
  `specmgr://feat/example`/`specmgr://feat/schema` resources rather than
  memory, and carries the required `name` plus a third-person
  `description` front-loading the trigger keywords FEAT, Task List, Phase,
  and specmgr (feat-163-feat-numbering, GitHub issue #163, REQ-009).

### Changed

- **BREAKING (dependency contract)**: the `similarity` optional
  dependency extra now depends on `biz-dfch-specmgr[mcp]` (feat-134
  follow-up, GitHub issue #134): `pip install "biz-dfch-specmgr[similarity]"`
  now also pulls in the `mcp`/`cli` extras' dependencies. This corrects
  `pyproject.toml`'s metadata to match a reality that already existed in
  the code: every domain package's `__init__.py` (including
  `general/__init__.py`, which the embedding provider seam lives under)
  unconditionally imports `prompts`/`resources`/`tools`, and those
  transitively import `server.py`'s `from mcp.server import MCPServer`,
  so `general.tools._embedding` could never actually be imported without
  `mcp` installed regardless of whether `fastembed` was present. ADR
  750842b2-aca4-4649-ba0c-855ec8e1f505 is unaffected -- it only requires
  the reverse direction (the `mcp`/`cli` extras must stay free of the
  ML/`fastembed` dependency), never that `similarity` be usable standalone
  without `mcp`.
- Every `get_<d>` tool for the 12 whole-body domains
  (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs; `get_adr` unchanged)
  now returns the non-raising `ParseFailureResult` (`error`/`path`/`id`) for
  a document that exists but fails to parse, instead of raising the domain's
  not-found error (feat-150-mcp-lifecycle-commands, GitHub issue #150,
  Phase 1a, DEC 9080b37c-82b3-4f63-81f1-79641d0bf14c). The `error` text
  is byte-identical to the domain's `list_<d>` tool's failed-row `error`
  for the same file (identical field path and cause, including the trailing
  pydantic documentation line -- feat-162-doc-cache-exception-footer,
  GitHub issue #162), and `raw=True` on a broken document still returns the
  result (never a raw `str`); a healthy document's return shape, a truly
  absent id (still raises the domain's not-found error), and an invalid id
  shape (still a `ValueError` before any file access) are all unchanged.
  This unblocks Phase 1's `repair` prompt with-id branch, which narrates
  reading the non-raising `ParseFailureResult`-shaped result from
  `get_<d>(id)`.
- **BREAKING**: `feat` (Feature) documents now require the 3-digit
  zero-padded `Phase` heading shape (`#### Phase NNN: {title}`, alias
  `^Phase \d{3}: .+$`) and the `Task NNN.MMM: ` prefix on every Task List
  checklist item (see "Added" above): legacy documents written with
  unpadded `Phase N` headings or `Task N.M` items -- ~26 of the
  62 existing `.specmgr/feat/<id>/README.md` documents, which parsed
  before -- now fail `parse_feat`/`list_feat`/`validate(type="feat")`
  with an actionable error (field path, 1-based line, expected shape),
  and a `list_feat` of `.specmgr/feat/` reports each as an inline failed
  entry (`<failed to parse>` marker, counted in `error_count`) rather than
  dropping it. This is the confirmed strict, no-migration policy: the
  follow-up migration renumbers them to the new scheme and is tracked by
  the existing TSK document `tsk-2687d267` ("Fix Remaining feat-* README.md
  Documents to Validate Against the Current FEAT Schema")
  (feat-163-feat-numbering, GitHub issue #163).
- The `create_feat`/`update_feat` prompt instruction files
  (`feat/data/feat_create_instructions.md`/`feat_update_instructions.md`)
  now carry the canonical Task List numbering-scheme description (3-digit
  zero-padded phase numbers starting at 100, step 10; `Task NNN.MMM: `
  task lines; shape-only enforcement; in-between insertion; permanence)
  and the two wording-level alignments the REQ-008 optionality audit
  recommended -- the audit compared every section's mandatory/optional
  claim in both prompts against `feat/models/v1/body.py` and confirmed
  zero optionality discrepancies: the create prompt's `Related Decisions`
  bullet now reads 'optional free-form cross-reference list; entries may
  reference an ADR id, a dec id, or any other decision record' and its
  `Blockers` bullet 'optional free-form list of open blockers', both
  matching the model's docstrings. A new regression test
  (`tests/feat/prompts/test_prompt_schema_optionality.py`) pins both
  prompts' mandatory/optional section sets against the model's own
  required/optional field sets and fails loudly on any drift
  (feat-163-feat-numbering, GitHub issue #163, REQ-007/REQ-008).
- The TSK document `tsk-2687d267` ("Fix Remaining feat-* README.md
  Documents to Validate Against the Current FEAT Schema")'s normative
  "required FEAT document shape" entry now mandates the new scheme
  (`#### Phase NNN: {title}` with 3-digit zero-padded phase numbers,
  first phase 100, step 10 by authoring convention, shape-only
  enforcement, in-between insertion allowed, and `- [ ] Task NNN.MMM:
  {text}` / `- [x] Task NNN.MMM: {text}` checklist items) instead of the
  legacy `Phase N`/`Task N.M` shapes (feat-163-feat-numbering, GitHub
  issue #163, REQ-011).

### Fixed

- The `_similarity_availability` unavailable-backend message's install
  instruction now names both extras together --
  `pip install 'biz-dfch-specmgr[mcp,similarity]'` -- instead of
  `[similarity]` alone (feat-134 follow-up, GitHub issue #134): in
  practice `mcp` is always a prerequisite to even reach `find_related`/
  `find_similar_text`, since every domain package's `__init__.py`
  (including `general/__init__.py`, which `general/tools/_embedding.py`
  lives under) unconditionally imports `prompts`/`resources`/`tools`,
  and those transitively import `server.py`'s
  `from mcp.server import MCPServer` -- so `[similarity]` alone was
  never actually sufficient. Pinned by a new regression test
  (`tests/general/tools/test__embedding.py::TestSimilarityAvailability::
  test_backend_unavailable_message_wording_pinned`).
- The similarity engine's title scan (`first_h1` in
  `general/tools/_similarity_text.py`) now accepts both level-1 heading
  syntaxes markdown-it emits as an `h1` token -- ATX (`# Title`) and
  setext (`Title` over a `===` underline, with fenced-code-block tracking
  and CommonMark's 0-3 leading-space indent tolerance) (GitHub issue
  #134): a single parseable document with a setext H1 previously made the
  engine's "parsed documents carry their own mandatory H1" invariant
  fire, crashing every `find_related`/`find_similar_text` call and
  aborting the startup warmup mid-corpus.
- The similarity engine's remaining second-review findings (GitHub issue
  #134): the availability-before-validation ordering (a
  disabled/backend-missing environment returns the structured
  unavailable result even for invalid arguments) is now pinned by
  committed tests instead of an ad hoc smoke script; the embedding cache
  stores each candidate's result-row metadata (`id`/`title`/`status`)
  alongside its vector, so a warm candidate is one file read and no
  parse (a cold one, one of each) instead of the prior two reads and up
  to two parses; the `find_similar_text` query is now embedded before the
  corpus walk (a query-embedding failure surfaces immediately, bad
  arguments still read and embed nothing); and the `min_score` filter
  applies a float32 accumulation epsilon (`1e-6`), so an exact
  self-match scoring `0.9999999...` is no longer dropped by
  `min_score=1.0`.

## [0.33.0] - 2026-09-27

### Added

- A fixed, permanent numbering scheme for question/answer pairs inside
  `qa` (Question and Answer) documents (`qa/models/v2`): every question
  carries its number `<category-digit>.<sequence>` as a bold prefix in
  the question text itself (`` > **<d>.<NNNN>**: {question} ``) -- a
  single category digit (0=`Elicitation Context`, then the nine ISO/IEC
  25010:2023 quality characteristics in document order) and a 4-digit
  zero-padded per-category sequence starting at `0010` -- enforced by
  `QaQuestionAnswer`'s own `field_validator` in `qa/models/v2/` (no
  shared `models/md/` parser change); once assigned, a number is
  permanent (never reused, never renumbered -- removals leave gaps) and
  the increment-by-10 step is a human authoring guideline only, so
  in-between numbers (e.g. `0.0015`) always parse. An unanswered
  question is additionally marked by a `TODO: ` placeholder (e.g.
  `TODO: answer pending`) as its answer text -- a pure authoring
  convention demonstrated in the packaged template/example, explicitly
  not parsed or validated -- and the `refine` prompt's instructions are
  updated so each appended question is written with its target
  category's next number (that category's existing max sequence + 10, or
  `0010` when the category holds no numbered question yet) and the
  `TODO: answer pending` placeholder, retiring the legacy
  `_(awaiting response)_` marker it previously shipped (REQ-009)
  (feat-156-qa-numbering, GitHub issue #156).

- `edit`, a new generic, cross-domain MCP tool in `general/tools/`
  (feat-159-edit, GitHub issue #159): a surgical, exact-match string
  replacement of an existing document's frontmatter-stripped body,
  dispatched on an explicit `type` parameter across all twelve
  whole-body domains (req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs).
  `adr` is deliberately not a `type` here: the public `edit` raises an
  explicit pre-dispatch `ValueError` for it (the generic `validate`
  tool's precedent, unlike `update`'s inherited `KeyError`), since
  ADR's section-level MADR mutation contract has no whole-body replace
  by design. Matching is byte-exact over the text `get_<d>(id,
  raw=True)` returns: no line-ending normalization (an `old_str`
  containing `\n` will not match a CRLF body), no BOM handling, no
  fuzzy/regex fallback; `old_str` must be unique unless `replace_all`
  rewrites every exact occurrence, and an empty `new_str` is a pure
  deletion. The 2-fold contract: the document is written to disk only
  if the match succeeds **and** the edited body still validates as a
  whole document (via the domain's own model under the shared error
  wrapper); on any failure nothing is written and the file stays
  byte-unchanged. On success the existing frontmatter is carried over
  with only `updated` bumped and the updated frontmatter only is
  returned (no body). The domain lock is held across the entire read,
  match, validate, and write sequence, so the match runs against
  on-disk content with no TOCTOU race (the deliberate improvement over
  `update`'s whole-body mode). The same `_path_safety` guards apply:
  an invalid `id` (path-injection attempt or wrong format) is a
  `ValueError` before any filesystem access, and a missing document
  raises the domain's own not-found error.

### Changed

- **BREAKING**: a `qa` question lacking the new `**<d>.<NNNN>**: ` bold
  number prefix now fails `parse_qa`/`get_qa`/`update`/`create_qa`
  validation with an actionable error, and a `list_qa` of a directory
  holding such a document reports it as an inline failed entry (the
  `<failed to parse>` marker, counted in `error_count`) rather than
  dropping it silently (feat-156-qa-numbering, GitHub issue #156). No
  repo-internal migration is needed: no `qa` documents exist under
  `docs/qa/` on this branch.

## [0.32.0] - 2026-09-25

### Changed

- **BREAKING**: Every whole-body document type's timestamps now use one
  uniform full ISO 8601 date+time form (`yyyy-MM-dd` + `T` or space +
  `HH:mm:ss.fff` + `Z`/`±HH:mm`) (DEC 8c889262-152b-4b8e-ae2c-75371f7a9edf,
  GitHub issue #146, feat-146-date-time):
  - Frontmatter `created`/`updated` of all twelve whole-body domains (ADR
    excluded) are now written in the `T`-separated canonical form by the
    MCP (the sole writer of frontmatter), and both `T`- and
    space-separated values are accepted on read; date-only, six-digit
    fraction, and timezone-less values remain rejected, as before, and
    pre-existing space-separated values stay valid.
  - The dated entry headings of `tsk`/`dec`/`vcr`/`sysrs` (`## Recent
    Updates`/`## Updates`) are tightened from date-or-full-date+time to
    full date+time only: a document with date-only entry headings (e.g.
    `### 2026-08-19 - Created`) now fails to parse with an actionable
    error. The repo-owned inventory (packaged templates/examples/
    instructions and `docs/`) was migrated to space-form midnight UTC
    (`### 2026-08-19 00:00:00.000Z - Created`) in the same change; the
    `feat`/`sop` entry headings additionally accept the `T` separator now.
  - The newest-first ordering checks compare full timestamps as aware
    datetimes: the mixed date-only/date+time day-granularity rule is gone
    (same-day `T`- vs space-separated pairs order by their time component,
    equal timestamps remain allowed).

## [0.31.0] - 2026-09-23

### Added

- `list_references`, a new generic, cross-domain MCP tool in
  `general/tools/` (feat-144-ref-artifact, GitHub issue #144): it takes a
  source document's `type` (one of
  adr/req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs) and `id`, scans
  the source's frontmatter-stripped body for `<TYPE> <uuid>` references
  (a shared 10-tag reference vocabulary:
  GOL/PRB/QA/UC/REQ/RSK/DEC/ADR/VCR/SYSRS; case-insensitive tag), dedupes
  them (first-occurrence order), and resolves each unique reference in its
  target domain (cache-backed; ADR excluded from the doc cache), returning
  one paged row per reference carrying `type`/`id`/`title` (the referenced
  document's H1)/`path` (its resolved absolute file path). A reference that
  cannot be resolved on disk is a row with null `title`/`path` and the
  target domain's not-found message in `error` -- the tool never raises for
  an unresolvable reference; `max_results`/`offset` follow the shared
  `list_*` paging contract (default page size 25, capped at 100). The same
  path-safety guards apply to the source: an invalid `type`/`id` (path
  injection attempt or wrong format) is a `ValueError` before any
  filesystem access, and a missing source document raises the source
  domain's not-found error, identical to `get_<d>`. Per-domain batched
  resolution for large reference lists is tracked separately as GitHub
  issue #145.
- The `/refs <type> <id>` opencode slash command
  (`.opencode/command/refs.md`) and the read-only `ref-finder` subagent
  (`.opencode/agent/ref-finder.md`), issue #144's secondary request: the
  command delegates to the subagent, which calls `list_references` and
  reports the rows, flagging any **NOT FOUND** references.
- A new shared `general/tools/_domains.py` module (GitHub issue #125): the
  single source of truth for the document-type domain names, so a new
  domain registers its name there once and every other site picks it up by
  construction.

### Changed

- The ~23 independently hand-maintained domain-list sites across `src/`
  and `tests/` are consolidated onto the shared `general/tools/_domains.py`
  source (GitHub issue #125): the generic tools'
  (`update`/`set_status`/`set_classification`/`delete`/`validate`) `type`
  enums, descriptions, and runtime error messages are derived from it,
  guarded at import time by set-equality asserts that fail loudly with an
  actionable message, so the MCP-registered `type` enums can no longer
  drift from the dispatch tables. **Note**: `set_status`'s registered
  `type` enum now lists `adr` first (ordering-only, non-normative). New
  DEC c4efbde6-fd19-4aa8-8668-95316ed62dcc refines the future-domain
  convention: a new domain now also registers its name in
  `general/tools/_domains.py`'s `WHOLE_BODY_DOMAINS` in addition to the
  existing dispatch entries.

### Fixed

- `tests/general/tools/test__path_safety.py`'s UUID-domain coverage now
  includes `sysrs` (GitHub issue #125) -- the prior hand-listed domain set
  was missing it, so the `assert_uuid` loop silently never exercised the
  `sysrs` domain; the gap is closed by construction via the shared
  `UUID_DOMAINS` import.

## [0.30.0] - 2026-09-21

### Added

- **BREAKING**: Every `rsk` (Risk) document now carries a **mandatory**
  `## Source` section (single-line value naming the origin/authority of
  the risk, e.g. the QA document, discussion, or report it derives
  from), declared between `## Tags` and `## More Information`,
  implemented as a thin `SourceBase` subclass in `rsk/models/v1` (GitHub
  issue #102). Any `rsk` document created before this change now fails
  to parse via `get_rsk`/`parse_rsk`/`update`/`create_rsk` round-trips
  unless it is updated to add the section (`list_rsk` is unaffected --
  it reports such a document as a failed entry inline rather than
  raising). Add `## Source` to any pre-existing `rsk` document, e.g.:

  ```diff
   ## Residual Assessment

   ### Probability 2

   ### Impact 3
  +
  +## Source
  +
  +The QA interview on 2026-09-17.

   ## More Information
  ```

### Changed

- `rsk`'s `## Tags` item type is aligned from plain `MarkdownListItem`
  to `MarkdownListItemWithNotes`, matching `req`/`dec`/`gol` (GitHub
  issue #133) -- non-breaking: plain single-line tags parse unchanged;
  a loose-list continuation paragraph under a tag is now captured in the
  item's `notes` instead of being silently dropped.

## [0.29.0] - 2026-09-19

### Added

- Every `prb` (Problem Statement) document now carries a mandatory
  `problem_statement` lead paragraph directly under its H1 title, holding
  one sentence that follows a fixed template, enforced by a code-level
  template-skeleton validator (GitHub issue #132).
- `create_prb`'s prompt now accepts an optional `qa_id` parameter that
  carries over already-answered 5W2H questions from a linked QA document
  instead of re-asking them (GitHub issue #132).
- `update_prb`'s prompt now guides recovery of a pre-existing PRB document
  that lacks the new mandatory lead paragraph (GitHub issue #132).
- `dec` documents gain three new body sections between `## Decision
  Outcome` and `## Related Artifacts`: a mandatory `## Roles and
  Responsibilities` (RASCI: `### Accountable` + `### Responsible`
  required, `### Support`/`### Consulted`/`### Informed` optional), an
  optional `## Tags`, and a mandatory `## Source`. `Source`/RASCI field
  logic is now shared with `req`/`sop` via a new
  `models/md/common_sections.py` module (GitHub issue #29).

### Changed

- **BREAKING**: a pre-existing `prb` document without the new mandatory
  `problem_statement` lead paragraph will fail `parse_prb`/`get_prb` until
  the paragraph is added; use the `update_prb` prompt's guided recovery
  flow (GitHub issue #132).
- **BREAKING**: any `dec` document created before this release now
  fails to parse via `get_dec`/`parse_dec`/`update`/`create_dec`
  round-trips unless it is updated to add the two new mandatory
  sections, `## Roles and Responsibilities` and `## Source`
  (`list_dec` is unaffected -- it reports such a document as a failed
  entry inline rather than raising). Add both sections to any
  pre-existing `dec` document, e.g.:

  ```diff
   ## Decision Outcome

   We chose the shared office days arrangement.
  +
  +## Roles and Responsibilities
  +
  +### Accountable
  +
  +The VP of Engineering.
  +
  +### Responsible
  +
  +- Engineering managers.
  +
  +## Source
  +
  +The engineering leadership offsite on 2025-02-20.

   ## Related Artifacts
  ```

## [0.28.0] - 2026-09-14

### Changed

- `set_status` is now a no-op when the requested target status already
  equals the document's current on-disk status (all 12 whole-body domains
  plus ADR's `superseded_by` composition) -- no write, no `updated` bump,
  no cache re-warm (GitHub issue #109).

### Fixed

- `dec`: the example and template documents now also show the
  full-timestamp form of an `## Updates` heading
  (`yyyy-MM-dd HH:mm:ss.fff(Z|±HH:mm)`), which was already accepted by
  the parser but never demonstrated (GitHub issue #104).

## [0.27.0] - 2026-09-12

### Added

- A process-local, per-domain, content-hash-validated in-memory read cache
  for all twelve generic whole-body domains (`req`, `uc`, `tsk`, `qa`,
  `prb`, `gol`, `rsk`, `dec`, `sop`, `feat`, `vcr`, `sysrs`), eliminating
  redundant markdown/Pydantic re-parsing on repeated reads of an unchanged
  document. A cache entry is only ever skipped when the file's content
  hash still matches, so a stale read is structurally impossible -- the
  filesystem remains the sole source of truth (GitHub issue #107).

### Removed

- **BREAKING**: removed the `confluence_fetch` and `confluence_update` MCP
  tools (and their `general/prompts/` prompts of the same names), added by
  feat-50-confluence. Also removed the `SPECMGR_CONFLUENCE_BASE_URL`/
  `SPECMGR_CONFLUENCE_BEARER` environment variables and the now-unused
  `httpx` dependency from the `mcp` extra. MCP tools in this server should
  stay focused on system-specification artifact management, not
  Confluence wiki/CMS synchronization (GitHub issue #120). See ADR
  92cc4ce8-2cdd-45a7-9ae4-85de5abaf94c, which supersedes
  a156fdf9-052c-4f43-93a2-eeec04a91eac.

### Fixed

- `server.json`'s `environmentVariables` list was missing
  `SPECMGR_DOCS_DIR` (shared base directory for the `req`/`uc`/`tsk`/`qa`/
  `prb`/`gol`/`rsk`/`dec`/`sop`/`vcr`/`sysrs` domains) and
  `SPECMGR_FEAT_DIR` (feature folders) -- only `SPECMGR_ADR_DIR` was
  documented. Both are now listed (GitHub issue #126).

## [0.26.0] - 2026-09-09

### Security

- Bumped transitive `httpx`/`httpcore` dependencies (`httpx` 2.10.0 ->
  2.12.0, `httpcore` 2.10.0 -> 2.12.0, pulled in via `mcp`), resolving
  three GitHub Security Advisories: multipart header injection
  (GHSA-h4x7-gw46-3wm6), conflicting Content-Length/Transfer-Encoding
  request smuggling (GHSA-pf96-p4fj-6566), and unbounded decompression
  amplification (GHSA-8xx6-hgc6-gc2m, high severity).

## [0.25.0] - 2026-09-09

### Changed

- `qa`: the `### Introduction` body now accepts any markdown content (a
  bullet list, code block, block quote, etc.), not just plain paragraphs
  -- the field is retyped from a paragraph list to an opaque markdown
  leaf. The optional leading comment and the section's optionality are
  unchanged (GitHub issue #114).

### Fixed

- `models/md`: a soft-wrapped (CommonMark lazy-continuation) list item
  now fails with an actionable error -- field path, 1-based line, and an
  explicit "soft-wrapped/lazy-continuation list items are not supported"
  cause/fix hint -- instead of an opaque parsing failure, across every
  structurally-checked list item in all twelve whole-body domains
  (`tsk`, `feat`, `rsk`) (GitHub issue #99).

## [0.24.0] - 2026-09-08

### Fixed

- `validate`: `ValidationErrorEntry.message` is now capped at 300
  characters (`_MAX_VALIDATE_ERROR_CHARS`, plus a trailing
  `"... (truncated)"` suffix when truncation occurs) instead of reusing
  the caught exception's `str()` verbatim without limit -- a structurally
  malformed document (e.g. an unexpected/duplicate heading) could
  otherwise produce a message several hundred characters long once
  `wrap_tool_errors`'s domain/tool/channel label was prepended. Also fixed
  `models/md/_markdown.py::not_in_mdformat_message()`'s global-mismatch
  (`line_no == 0`) branch, which embedded the full raw `text`/`formatted`
  via `repr()` with no bound -- it now routes both through the existing
  `snippet()` helper, matching every sibling message-builder in that
  module (GitHub issue #110).

## [0.23.0] - 2026-09-07

### Fixed

- `set_status`: an out-of-vocabulary `status` value for a given `type` (all
  13 domains, including `adr`) no longer raises a `pydantic.ValidationError`
  -- it returns a new, non-raising `InvalidStatusResult`
  (`valid`/`type`/`status`/`allowed_values`/`message`) instead, so the
  allowed-values detail survives MCP clients that truncate `isError: true`
  results. Every other `set_status` failure mode (unknown `id`,
  path-injection/wrong-shape `id`, `superseded_by` misuse on a non-`adr`
  type) still raises unchanged. New ADR
  b399f1ce-ed42-4929-b01c-7a57d18e8014 extends ADR
  519d1206's non-raising, structured-result workaround (previously scoped
  to `validate`) to this case (GitHub issue #103).

## [0.22.0] - 2026-09-04

### Added

- Generic `validate(type, content, full)` MCP tool in `general/tools/`:
  the disk-free, id-free dry-run content validator for the twelve
  whole-body domains (`type` is one of
  `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`sop`/`feat`/`vcr`/`sysrs`;
  `adr` is not supported -- `validate_adr` remains its own standalone,
  unchanged tool). Unlike every other generic tool in `general/tools/`, it
  never raises for a content-validation failure: it always returns a
  structured `{valid: bool, errors: list[{message: str}]}` result,
  reusing feat-27-validation's already-enriched exception messages
  verbatim as each error's `message` -- only a `full`/content-shape
  mismatch (`full=True` with body-only content, or `full=False` with a
  complete document) or an unsupported `type` still raises `ValueError`,
  since that is a caller-usage error, not a content-validation failure.
  This is the sole validate entry point for these twelve domains: every
  current and future domain implements a `validate` adapter in the
  generic tool, never a per-domain `validate_<d>` tool. New ADR
  (078bf395-0a5f-4afd-84f6-b7a2191a00e6) extends ADR
  36905d5b-8057-4294-8665-c7eed5534db0's dispatch-only convention
  (previously covering only mutation-adjacent tools) to this read-only/
  dry-run tool category (GitHub issues #81/#83).
- Dedicated Pydantic models with drift-guard unittests for
  `specmgr://dtais`, `specmgr://rsk/tara`, `specmgr://rsk/risk-matrix`,
  and `specmgr://rasci`; all four are now also parsed on every resource
  call to fail fast on structural drift, discarding the parsed result,
  matching `specmgr://iso25010`'s existing pattern. New
  `specmgr://ears` resource documenting the EARS (Easy Approach to
  Requirements Syntax) five requirement-phrasing templates, likewise
  backed by a model and drift-guard tests -- content aligned with the
  source paper's (Mavin et al., "Easy Approach to Requirements Syntax
  (EARS)", RE'09) exact pattern names, order, and sentence templates,
  and now includes the paper's own worked example for each pattern. New
  ADR (356d8781-e446-4c26-917a-eda85648ce9d) documenting the resulting
  repo-wide convention for reference resources (GitHub issue #92).
- Generated JSON Schema for the twelve whole-body domains now documents
  the `created`/`updated` frontmatter fields' `yyyy-MM-dd HH:mm:ss.fff` +
  `Z`/`±HH:mm` timestamp format as a `pattern` constraint, without
  changing the existing runtime validation behavior (`adr`'s schema is
  unaffected) (GitHub issue #94).

### Changed

- **BREAKING** (0.x): `list_<d>` (all twelve whole-body domains --
  `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`sop`/`feat`/`vcr`/`sysrs`;
  `list_adr` is unaffected, out of scope) no longer silently skips a
  document that fails to parse: it now appears inline in `results` as its
  own failed entry (`id=None`, `title`/`status` both the fixed marker
  `"<failed to parse>"`, `ref`/`path` populated the same way as a
  successful entry, and a new `error: str | None` field carrying the
  caught exception's message), and `total` now includes failed entries
  alongside successes -- a deliberate semantics change from the previous
  "parseable documents only" `total`. `PagedResult` gains a new
  `error_count: int = 0` field, counting failed entries across the whole
  base directory, independent of `offset`/`max_results` paging (mirroring
  `total`'s own already-documented across-all-pages semantics). Every
  domain's summary type (`DocSummary` subclass) also gains a `path: str`
  field -- an absolute, resolved filesystem path -- for the eleven
  non-`feat` whole-body domains. Callers relying on a malformed document
  being silently absent from `results`/uncounted in `total` must instead
  check each entry's `error` field (GitHub issue #83).
- `feat/FeatSummary`'s own, previously `feat`-only `path` field is removed
  in favor of the same, now-shared `DocSummary.path` field every other
  whole-body domain's summary carries (see above), and is retrofitted in
  the same pass to the same absolute, resolved form the other eleven
  domains use -- `FeatSummary.path` was previously left in its pre-existing
  unresolved `str(path)` form. This completes `list_<d>`'s `path`-field
  parity across all twelve whole-body domains (GitHub issue #81).
- `specmgr://iso25010` now returns raw markdown (`text/markdown`)
  instead of a structured `Iso25010` JSON object, still parsed via
  `parse_iso25010()` on every read to fail fast on structural drift
  (GitHub issue #92).
- Local `pytest` pre-commit hook and CI's "Run unit tests with coverage"
  step now run the (unchanged, still plain `unittest.TestCase`-based) test
  suite via `pytest` with `pytest-xdist` (`-n auto`) instead of serial
  `coverage run -m unittest discover`, cutting the local pre-commit gate's
  test step from 9-11 minutes to roughly a minute. `pytest-cov` produces
  the same `.coverage` file format, so `specmgr coverage-badge` is
  unaffected.
- `set_feat_id` now returns the domain's `FeatFrontmatter` object only (no
  `body`) on a successful rename, matching the frontmatter-only return
  shape `create_feat`/`update`/`set_status`/`set_classification` already
  use -- it was a bespoke `feat`-only tool that predated, and was missed
  by, that conversion. Callers needing the full document should call
  `get_feat` afterward (GitHub issue #80).

### Removed

- **BREAKING** (0.x): the twelve per-domain `validate_<d>` MCP tools are
  deleted outright (no deprecated wrappers): `validate_req`, `validate_uc`,
  `validate_tsk`, `validate_qa`, `validate_prb`, `validate_gol`,
  `validate_rsk`, `validate_dec`, `validate_sop`, `validate_feat`,
  `validate_vcr`, `validate_sysrs` -- each raised on a content-validation
  failure instead of returning a structured result. The twelve
  per-domain `validate_<d>.py` modules, their `__init__.py`
  registrations, and their dedicated tests are gone with them. Callers
  must switch from `tools/call --tool-name validate_<d>` to
  `tools/call --tool-name validate` with the explicit `type` parameter
  (see "Added" above) -- and, since `validate` never raises for a
  content-validation failure, callers checking `{valid: bool}` on the
  returned result instead of catching an exception. `validate_adr` is
  unaffected and remains unchanged.

## [0.21.0] - 2026-09-03

### Changed

- README now flags the Architecture Decision Record (ADR) artifact type
  as deprecated in favor of Decision (DEC).

### Fixed

- Replaced round, all-zero-time-of-day placeholder timestamps (frontmatter
  `created`/`updated`, and `feat`'s body-level `#### {timestamp}` headings)
  across all 24 affected domain template/example files with realistic,
  non-round values, so they no longer invite copy-paste-without-substitution
  (GitHub issue #67).

## [0.20.0] - 2026-09-03

### Added

- `confluence_update` now sets the Confluence page's title from the source
  markdown's first H1 heading, falling back to the existing (GET-fetched)
  title unchanged when no H1 is present (GitHub issue #76).

### Fixed

- `specmgr://config` now reports the `sysrs` domain (it was missing from
  the resource's `domains` dict even though `sysrs` was already fully
  wired into every dispatch tool), matching every other domain's entry
  (GitHub issue #74).
- Corrected stale/incorrect copyright holders in `NOTICE` for `pydantic`,
  `python-dotenv`, `typer`, `rich`, and `mcp`; added missing attributions
  for `mdformat`, `mdformat-simple-breaks`, and `httpx` (GitHub issue #73).

## [0.19.0] - 2026-09-03

### Changed

- On a successful write, the generic `update`, `set_status` (its twelve
  non-`adr` adapters), and `set_classification` tools, and every
  per-domain `create_<d>` tool (`req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/
  `dec`/`sop`/`feat`/`vcr`/`sysrs`), now return the domain's frontmatter
  object only, instead of the full document with its (potentially large,
  ever-growing) body. The `adr` dispatch branch of `set_status` and every
  ADR-specific tool (`create_adr`, `update_frontmatter`, `update_section`,
  the `option_*` tools) are unchanged and still return the full document
  (GitHub issue #69).

## [0.18.0] - 2026-09-02

### Added

- New `sysrs` (System Requirements Specification) domain: an aggregator
  document type that ties together existing `gol`/`prb`/`qa`/`uc`/`req`/
  `rsk`/`dec`/`adr`/`vcr` artifacts into one coherent, navigable
  specification via per-section, type-tagged cross-reference lists (e.g.
  `### Goals` accepts only `GOL` bullets, `## Decisions` accepts `DEC` or
  `ADR`, and the nine `## Requirements` H3s plus six `## Other
  Characteristics` H3s each accept only `REQ`) rather than duplicating
  their content. Dispatch-only from day one, with no `update_sysrs`/
  `set_status_sysrs` tools of its own — whole-body/line-range updates,
  status changes, classification changes, and deletions all go through
  the existing generic `update`/`set_status`/`set_classification`/
  `delete` tools (`type="sysrs"`). Ships 7 tools (`create_sysrs`,
  `parse_sysrs`, `list_sysrs`, `get_sysrs`, `get_sysrs_example`,
  `get_sysrs_template`, `validate_sysrs`), 3 resources
  (`specmgr://sysrs/schema`, `specmgr://sysrs/example`,
  `specmgr://sysrs/template`), and 2 prompts (`create_sysrs`,
  `update_sysrs`) (GitHub issue #32).

- New `specmgr://config` resource: reports, for all twelve document
  domains, the resolved absolute base directory and whether the domain's
  `SPECMGR_*_DIR` environment variable is explicitly set, so a client can
  self-diagnose a working-directory-relative base-directory
  misconfiguration. Only the twelve known env var names are ever read
  (never `os.environ` wholesale), so no unrelated secret is ever
  disclosed. The "Add to OpenCode" README example now shows two
  alternatives for pinning the resolved base directory — `uv`/`uvx`'s
  `--directory` flag, or explicit `SPECMGR_*_DIR` environment variables in
  the MCP client config — and documents the previously-missing
  `SPECMGR_FEAT_DIR` variable (GitHub issue #51).

- `create_uc`/`update_uc` MCP prompts for the `uc` (Use Case) domain,
  mirroring the `req` domain's prompt pattern and including
  `set_classification` guidance (GitHub issue #57).

### Fixed

- `format_text()`/`format_markdown_document()` (`models/md/_markdown.py`),
  and transitively every domain's `parse_<d>`/`create_<d>`/`validate_<d>`/
  `update` path plus the `mdformat` CLI command and MCP tool, now render a
  thematic break (`---`, `***`, `___`, or any other CommonMark-valid
  variant) as a literal `---` instead of `mdformat`'s hardcoded 70-character
  underscore line (`"_" * 70`, not otherwise configurable upstream — see
  executablebooks/mdformat#69). Fixed by wiring the third-party
  `mdformat-simple-breaks` plugin (pinned exactly, `==0.1.0`) into the
  shared `mdformat.text(...)` call via its `mdformat.parser_extension`
  entry point (GitHub issue #47).

## [0.17.0] - 2026-09-02

### Added

- `create_feat` (feat domain) now accepts an optional, caller-chosen
  `id: str | None = None` parameter — a full, well-formed `feat-NNN-slug`
  value, validated via `assert_feat_id` (`general/tools/_path_safety.py`)
  before any lock/filesystem access. When `id` is omitted, the default is
  now `feat-0-<slug-from-title>` — the previous `feat-{max existing NNN +
  1}-{slug}` auto-increment fallback is gone entirely, since `NNN` is
  meant to be the GitHub issue number a feature tracks, and `feat-0-...`
  now signals "no issue yet" rather than a scan-derived guess. Either way
  (caller-supplied or defaulted), `create_feat` raises `FileExistsError`
  before any write if the resulting id/folder already exists, and raises
  `ValueError` before any write if a caller-supplied `id` doesn't match the
  `feat-NNN-slug` shape. A new `set_feat_id(id, new_id)` `@mcp.tool()`
  (feat domain, `feat/tools/set_feat_id.py`) complements this by letting an
  existing feature's id be renamed afterwards (e.g. once its GitHub issue
  number becomes known): it validates `new_id`'s shape, refuses via
  `FileExistsError` if the target folder already exists, renames
  `<base>/<id>/` to `<base>/<new_id>/`, rewrites the frontmatter `id` and
  bumps `updated`, leaves the body byte-identical, and raises
  `FeatNotFoundError` if `id` does not resolve. It runs under
  `feat_create_lock()` (outermost) then `feat_lock(id)` (nested) to avoid
  races with `create_feat`/`update`/`set_status`/`delete` on the same id.
  `feat` remains dispatch-only for whole-body updates/status changes — no
  `update_feat`/`set_status_feat` tool of its own; `set_feat_id` is a
  distinct, bespoke tool for id changes specifically (GitHub issue #48).

- Windowed raw reads on the eleven `get_<d>` MCP tools
  (`req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`sop`/`feat`/`vcr`):
  each now accepts optional read-style `offset`/`limit` coordinates for a
  windowed raw read — valid with `raw=True` only (coordinates with
  `raw=False` raise `ValueError`), `offset` 1-based with default 1
  (floored, never errors), `limit` a line count defaulting to through end
  of body (capped at the remaining lines), and `offset > N` returning the
  empty string; out-of-range values clamp, consistent with the `list_<d>`
  paging convention. The window is served by a new no-I/O
  `window_body(text, offset, limit)` helper in `general/tools/_splice.py`,
  beside `body_text`/`splice_body`, so the raw/splice invariant (the line
  numbers a client sees in any `get_<d>(raw=True)` read, windowed or not,
  index byte-for-byte into the same text the generic `update` tool splices
  against) is defined once and shared by all eleven tools (GitHub issue
  #28; DEC 4ec08dcb-fcb7-4961-abaf-ff7803e2f21d).

- `confluence_update` MCP tool (`general/tools/`): writes a local Markdown
  file's rendered content into an existing Confluence page's body via the
  REST API, resolving a bare page id, a browsable page URL, or a REST
  content URL to a numeric page id, `GET`-ing the page's current
  `version`/`title`, rendering the Markdown via `markdown-it-py` to an
  HTML fragment, and `PUT`-ing the incremented version. Local images
  referenced by the Markdown file are uploaded as Confluence attachments
  on a best-effort basis (`POST .../child/attachment`, falling back to
  `.../child/attachment/{id}/data` if the filename already exists --
  duplicate-filename detection is confirmed against a real Confluence
  server's actual 400 response, "Cannot add a new attachment with same
  file name as an existing attachment: `<filename>`. Log referral number
  is `<uuid>`") and their `<img>` tags are rewritten into Confluence's
  `<ac:image>`/`<ri:attachment>` storage-format macro. Also sanitizes any
  raw `--` sequence inside rendered `<!-- -->` HTML comments (valid
  CommonMark but rejected outright by Confluence's strict XHTML
  storage-format parser, confirmed against a real instance: `"Error
  parsing xhtml: String '--' not allowed in comment"`) and converts a
  leading YAML frontmatter block into a fenced code block before
  rendering, instead of letting CommonMark's thematic-break/Setext-heading
  rules mangle it into a stray `<h2>` heading (also confirmed against a
  real instance). Closes GitHub issue #50, per ADR
  a156fdf9-052c-4f43-93a2-eeec04a91eac.
- `confluence_update`/`confluence_fetch` MCP prompts (`general/prompts/`):
  thin, single-tool-call prompts sharing their respective tools' exact
  names (a separate MCP registry from tools). Each returns instructional
  text telling the LLM to call the matching `confluence_update`/
  `confluence_fetch` tool with the given parameters -- neither prompt ever
  calls its tool itself. `confluence_update` also tells the LLM to report
  back the tool's returned `version`/`failed_images`; `confluence_fetch`
  documents that `destination_path` is only required for binary/non-text
  content. Part of feat-50-confluence Phase 8, REQ-012/REQ-013.

- Optional, free-text `classification` frontmatter field on the shared
  `MarkdownFrontmatter` base, inherited by all eleven whole-body domains
  (`req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`sop`/`feat`/`vcr`; ADR
  excluded, since it has its own separate frontmatter model). A new
  generic `set_classification(id, type, classification)` MCP tool
  (`general/tools/`) mirrors `set_status`'s dispatch pattern to change it
  after creation, bumping `updated` and leaving the body and every other
  frontmatter field untouched; a blank/whitespace-only value clears
  `classification` back to `None`/absent, same as every other optional
  frontmatter field's blank-to-`None` normalization. Existing documents
  without a `classification` key keep parsing unchanged. The ten
  whole-body domains' packaged create/update prompt instruction files
  (`uc`, which has no prompts sub-package yet, is untouched) now mention
  `set_classification` alongside the existing `set_status` mentions
  (GitHub issue #56).

### Changed

- **BREAKING** (0.x): the generic `update` MCP tool's 1-based inclusive
  `begin`/`end` body-line range (with the `N+1` end-of-body sentinel) is
  replaced by read-style `offset`/`limit` coordinates in a hard rename (no
  compatibility alias): `offset` is the 1-based first line to replace
  (allowed `1..N+1`, where `N+1` is the virtual end-of-body append
  position), `limit` is the number of lines (`offset..offset+limit-1`);
  omitted `limit` replaces through the last body line, `limit=0` is a pure
  insert. Out-of-range coordinates raise `ValueError` (strict, never
  clamped, nothing written) and `limit` without `offset` raises
  `ValueError` before any file access; splice-then-validate-whole, verbatim
  persistence, and frontmatter carry-over are unchanged. Every LLM-facing
  surface (the packaged prompt instruction files, tool descriptions,
  docstrings, `AGENTS.md`) moved to the new vocabulary in this same
  release. The revised contract is recorded in ADR
  4ec08dcb-fcb7-4961-abaf-ff7803e2f21d (referencing, not superseding, ADR
  36905d5b-8057-4294-8665-c7eed5534db0) (GitHub issue #28).

- Eliminated all 42 pylint W0622 (redefined-builtin) findings via 39
  explicit, per-file `# pylint: disable=redefined-builtin` comments (with
  a one-line rationale) on the files whose public API intentionally uses
  `id`/`type` as parameter names — the twelve `get_<d>` tools, the
  per-domain update/implement prompts, the ADR tools/resources/prompts,
  the generic `update`/`set_status`/`delete` public functions, and
  `models/md/markdown.py`/`alias.py`. Not breaking — no behavior change,
  purely an internal lint-suppression change. No global `pyproject.toml`
  pylint configuration change: a future file that shadows a builtin
  without adding its own disable comment still warns (GitHub issue #41,
  Phase 5 of feat-38-39-41-43-44).

- The twelve `get_<d>` tools (including `get_adr`), the generic `update`
  tool, and the generic `set_status` tool now validate `id` for
  path-injection/wrong-format before any filesystem access, and confine
  the resolved path to the domain's own base directory after resolution —
  the same `general.tools._path_safety` guards the generic `delete` tool
  already had (feat-36-delete). `_path_safety.validate_id` now also
  accepts `"adr"` as a UUID-shaped domain. This is purely additive
  validation: a previously well-formed id for its domain is unaffected; a
  path-injection attempt or a malformed id — which would already have
  failed downstream (e.g. via a `FileNotFoundError`/`XNotFoundError`) —
  now fails earlier and more explicitly with a `ValueError`. `delete`
  itself is unchanged (GitHub issue #43, Phase 4 of
  feat-38-39-41-43-44).

- **BREAKING**: renamed the `webfetch` MCP tool to `confluence_fetch` (and
  its environment variables `SPECMGR_WEBFETCH_BASE_URL`/
  `SPECMGR_WEBFETCH_BEARER` to `SPECMGR_CONFLUENCE_BASE_URL`/
  `SPECMGR_CONFLUENCE_BEARER`); part of feat-50-confluence. Beyond the
  rename, `confluence_fetch` now auto-converts browsable Confluence page
  URLs (Cloud-style `/pages/<id>/<title>` and Server-style
  `?pageId=<id>`) into the equivalent
  `{base}/rest/api/content/{id}?expand=body.storage` REST API URL before
  fetching, rejects the `/x/<tinyid>` tiny-link URL shape with a clear
  error (unresolvable to a page id without an authenticated browser
  session), detects when a request is redirected off the configured base
  URL's host (e.g. to an SSO login page) and raises instead of returning
  that content, and supports binary/image download via a
  `destination_path` parameter (content-type based). GitHub issue #50,
  DEC a156fdf9-052c-4f43-93a2-eeec04a91eac.

- **BREAKING**: frontmatter `created`/`updated` now strictly require the
  date+time variant `yyyy-MM-dd HH:mm:ss.fff` followed by `Z` (UTC) or a
  signed `±HH:mm` offset — date-only, `T`-separated, six-digit-microsecond,
  and timezone-less values are all rejected at parse time
  (`pydantic.ValidationError`), eagerly, on the shared
  `MarkdownFrontmatter` base every one of the eleven whole-body domains'
  frontmatter subclasses inherits from. Every tool-written `created`/
  `updated` value — across all 11 whole-body `create_<d>` tools, the 22
  generic `update` adapter sites, and the 11 generic `set_status` adapter
  sites — is now produced by one shared helper
  (`general.tools._timestamps.now_timestamp()`) that guarantees this exact
  shape (local time via `datetime.now().astimezone()`, `Z` when the UTC
  offset is exactly zero, milliseconds truncated to exactly three digits).
  ADR frontmatter is unaffected (it has no `created`/`updated` fields).
  Existing documents with a non-conforming frontmatter timestamp must be
  migrated to the new shape before they will parse again — the repo's own
  artifacts (the release SOP, the two `docs/tsk` documents, every
  `.specmgr/feat/*/README.md`'s frontmatter, and every packaged
  template/example) were migrated as part of this change (GitHub issue
  #44, Phase 3 of feat-38-39-41-43-44).

- **BREAKING**: SOP `## Updates`, DEC `## Updates`, VCR `## Updates`, and
  TSK `## Recent Updates` now enforce newest-first ordering at parse
  time — an entry whose timestamp precedes (is older than) the entry
  above it fails to parse (`AssertionError`/`ValidationError`), eagerly,
  at construction time. Consecutive entries are compared with an aware
  `datetime` comparison; when either side is a bare date (no time
  component) the comparison happens at day granularity, so a date-only
  entry and a same-day date+time entry are treated as equal, and equal
  timestamps are always allowed (non-strict "newest-first"). DEC/VCR/TSK
  update-entry headings, previously free-form, are now themselves
  timestamp-led: `### {yyyy-MM-dd or yyyy-MM-dd HH:mm:ss.fff±HH:mm/Z}
  ( - | : ) {title}`, mirroring SOP/FEAT's existing shape — a heading
  that does not start with a valid date fails to parse. The SOP/DEC/TSK
  update containers gained leading-HTML-comment support (promoted from
  `MarkdownSection2` to `MarkdownSection2WithComment`; VCR already had
  it), so all four now carry a `<!-- Newest entry first -- prepend new
  entries directly below this comment. -->` ordering hint in their
  packaged templates, and the create/update instructions of all four
  domains now direct prepending new entries instead of appending them.
  Existing out-of-order or non-timestamp-led SOP/DEC/VCR/TSK documents
  must be migrated to the newest-first, timestamp-led shape before they
  will parse again (GitHub issue #39, Phase 2 of
  feat-38-39-41-43-44).

- **BREAKING**: update-entry headings no longer accept an em-dash (`—`)
  separator between the timestamp and the title. SOP `## Updates`
  (`### {timestamp} - {title}`/`### {timestamp} : {title}`) and FEAT
  `## Updates`/`### Decisions Made` (`#### {timestamp} - {title}`/
  `#### {timestamp} : {title}`) now only accept `" - "` (space, hyphen,
  space) or `" : "` (space, colon, space) as the separator; an em-dash
  entry fails to parse (`AssertionError`/alias mismatch), eagerly, at
  construction time. Existing SOP/FEAT documents using the em-dash
  separator must be migrated to `" - "` or `" : "` (GitHub issue #38,
  Phase 1 of feat-38-39-41-43-44). DEC/VCR update-entry convention text
  (docstrings, packaged templates/examples/create-instructions) was
  updated to the same separators for consistency, though those two
  domains' `## Updates` headings remain free-form and unenforced until
  Phase 2.

### Fixed

- `specmgr docs`: stale per-module API pages are now pruned.
  `_generate_api_docs` only ever *wrote* pages, so a module removed from
  `src/` left its `docs/api/*.md` page behind forever — an orphaned file
  no longer linked by the regenerated `api/README.md` index. It now
  deletes every flat `*.md` file in the output `api/` directory that is
  neither the `README.md` index nor a page written by the same run —
  never touching `README.md`, non-`.md` files, or nested directories.
  Pruning is skipped entirely rather than deleting the existing tree on
  any untrustworthy run (zero pages written, any module import failure,
  or truncated module collection), so a partial-import environment can
  never wipe the tree. `docs()` echoes `✓ Pruned {n} stale page(s) from
  {api_dir}` only when n > 0 (unchanged-tree output stays unchanged) plus
  a one-line `⚠` warning when pruning was skipped due to import
  problems. The first run with pruning enabled deleted the five real
  stale pages left by feat-13-list-paging's resource→tool conversion
  (`biz.dfch.specmgr.{adr,qa,req,tsk,uc}.resources.*_list.md`) (GitHub
  issue #40).
- Every validation error surfaced by the `parse_<d>`/`create_<d>`/
  `validate_<d>` MCP tools (all twelve document types) and the generic
  `update`/`set_status` tools is now actionable instead of a bare,
  uninformative message. Structural `AssertionError`s now carry a
  document-relative field path (e.g. `Task > RecentUpdates > UpdateEntry
  > content`), a 1-based line reference into the mdformat-normalized body
  plus a snippet of the offending text, and what was expected. For the
  two triggers that motivated this fix specifically: a bare `<word>`-style
  token is rejected as raw HTML with a fix hint ("wrap it in a code span,
  or write it as an HTML comment"), and a `+`/`-`/`*`-prefixed
  continuation line gets a cause + fix hint ("this begins a new
  CommonMark list; remove the marker or indent the line so it belongs to
  the preceding block instead"). Malformed frontmatter YAML
  (`yaml.YAMLError`) now names "the frontmatter block" instead of
  PyYAML's opaque `"<unicode string>"`, with document-relative (not
  block-relative) line numbers. Every touched tool additionally prepends
  its own domain + tool context (e.g. `"tsk create_tsk (body): ..."`). No
  new exception types and no channel changes throughout — the documented
  two-channel contract (`AssertionError` structural / `pydantic.
  ValidationError` value) is preserved exactly; only message content
  changes (GitHub issue #27; subsumes feat-7's not-started Task 0.29).

## [0.16.0] - 2026-09-01

### Added

- Generic `delete(id, type)` MCP tool in `general/tools/`: the
  type-dispatched hard-delete for the eleven whole-body domains (`type` is
  one of `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`sop`/`feat`/`vcr`;
  `adr` is not supported). Resolves the document by `id` under the
  domain's own per-id lock and removes it — the single `*.md` file for the
  ten flat domains, or the entire `<base>/<id>/` folder for `feat` —
  returning the deleted path as a string. An invalid `id` (path-injection
  attempt or wrong format) is a `ValueError` raised before any file access;
  a missing document is the domain's own `XNotFoundError`; an I/O failure
  during the delete is a `DeleteError` (an `OSError` subclass). This is
  the sole delete entry point: every current and future domain implements
  a `delete` adapter in the generic tool, never a per-domain `delete_<d>`
  tool.
- A reusable, doc-type-agnostic path-safety module
  `general/tools/_path_safety.py`: `assert_no_traversal`, `assert_uuid`,
  `assert_feat_id`, `validate_id`, and `assert_within` — pure, no-I/O
  guards preventing path-injection through `type`/`id` inputs and confining
  resolved paths to their base directory. Wired into the new `delete` tool
  now; designed so the `get_<d>`, `update`, and `set_status` tools can
  adopt it later with zero rework (they are not modified in this change).

### Changed

- The release SOP (now `active` — its status was `draft` until the first
  release executed under it succeeded end to end, v0.15.0) was clarified:
  tool prerequisites and the stage-to-step execution map up front in
  Scope, the fast-forward-only merge mechanism the script actually uses
  (pre- and post-merge SHA assertions around the plain merge method,
  replacing the description of a nonexistent `gh pr merge --ff-only`),
  the publication workflow's name ("Publish to PyPI") vs. file
  (`.github/workflows/publish.yml`) distinction, and a dedicated
  precaution about the old `gh` 2.4.0 the script targets.

### Removed

- **BREAKING** (0.x): the eleven per-domain `delete_<d>` stub MCP tools are
  deleted outright (no deprecated wrappers): `delete_req`, `delete_uc`,
  `delete_tsk`, `delete_qa`, `delete_prb`, `delete_gol`, `delete_rsk`,
  `delete_dec`, `delete_sop`, `delete_feat`, `delete_vcr` — each was a
  registered stub that always raised `NotImplementedError`. The eleven
  per-domain `delete_<d>.py` modules, their `__init__.py` registrations,
  and their stub tests are gone with them. Callers must switch from
  `tools/call --tool-name delete_<d>` to `tools/call --tool-name delete`
  with the explicit `type` parameter (see "Added" above).

### Fixed

- `scripts/release.sh`: the `pr-merge`, `publish-wait`, `status`, and
  `release-notes` stages no longer rely on `gh` CLI features that do not
  exist in this environment's `gh` 2.4.0 — a nonexistent `--ff-only`
  merge flag, `gh run list --commit`, `gh run view --json jobs`, and
  `gh release view --json`/`gh release edit`. Fast-forward-only merging
  is now enforced by pre-merge and post-merge SHA assertions around the
  plain merge method; the publication run is located by workflow name
  ("Publish to PyPI") plus the tag's commit SHA (filtered with `jq`);
  the GitHub Release is read and its notes set through `gh api`.

## [0.15.0] - 2026-08-31

### Added

- **Tenth domain feature (SOP/Standard Operating Procedure tooling)**: new
  document-type domain, `sop`, for structured, step-by-step operational
  documents with a RASCI-style responsibility assignment and a closed
  five-value approval/effectivity lifecycle (`draft` → `review` → `approved`
  → `active` → `retired` — status changes only via a manual `set_status`
  call, never automatic). Built on the generic `models.md` parser with the
  GOL/RSK/QA/DEC simple surface (no fine-grained mutation tools, no
  renderer — writes persist the caller's raw validated body byte-for-byte)
  and the first domain built dispatch-only from day one (ADR
  36905d5b-8057-4294-8665-c7eed5534db0) — no per-domain
  `update_sop`/`set_status_sop` tools: whole-body and line-range updates go
  through the generic `update` tool (`type="sop"`), status changes through
  the generic `set_status` tool (`type="sop"`, asserting `superseded_by` is
  `None` for SOPs):
  - `sop/models/v1/`: Pydantic schema (`SopFrontmatter` narrowing `type`
    to `Literal["sop"]` and `status` to the five-value lifecycle, default
    `draft`; `Sop` body with mandatory `## Purpose` and `## Procedure` — the
    latter carrying at least one `### Step {N}: {name}` entry,
    regex-`@alias`-constrained with number/name computed from the heading
    and duplicate step numbers rejected — plus optional `## Scope`,
    `## Definitions`, `## Safety and Precautions`, a RASCI
    `## Roles and Responsibilities` composite (mandatory `### Accountable`
    single paragraph + `### Responsible` list once present, optional
    `### Support`/`### Consulted`/`### Informed` that MAY be present with
    zero items), `## Related Artifacts` with five all-optional
    cross-reference lists (requirements/decisions/goals/acceptance
    criteria/sops), and `## More Information`/`## Updates`
    (ISO8601-timestamped `###` entries, last section if present)), parser,
    `SopSummary`, and JSON schema generation, inside the domain package
    itself.
  - `sop/tools/`: `@mcp.tool()` wrappers for the SOP lifecycle
    (`create_sop` — fixes `status: draft`, writes `sop-{id}-{slug}.md`,
    `parse_sop`, `list_sop` (paged, default 25/cap 100), `get_sop` with
    `raw`, `get_sop_example`, `get_sop_template`, `validate_sop`), plus a
    `delete_sop` stub.
  - `sop/resources/` (`specmgr://sop/schema`, `specmgr://sop/example`,
    `specmgr://sop/template` — no `specmgr://sop/{id}`, no
    `specmgr://sop/list`) and `sop/prompts/` (`create_sop`/`update_sop`,
    each with an explicit `specmgr://rasci` read-first step before
    `## Roles and Responsibilities`; `create_sop` first checks `list_sop`
    for a near-duplicate SOP).
  - A cross-cutting `specmgr://rasci` resource (`general/resources/`,
    REQ-011) — the generic RASCI role definitions used by the SOP's
    `## Roles and Responsibilities` section, kept in `general/` rather than
    under `sop/resources/` since it is domain-knowledge other document
    types may also want to reference (mirroring RSK's
    `specmgr://rsk/tara` shape).
  - A new shared `PagedResult` model (`general/models/paged_result.py`)
    backing paged list summaries, plus `specmgr schema --type sop`
    generating `docs/sop_schema.json` and the packaged copy;
    `.pre-commit-config.yaml` and the CI schema-drift hooks extended for
    the new domain.
  - `server.py` updated to import the new `sop` domain package;
    `.pre-commit-config.yaml`, `AGENTS.md`, and root `README.md` updated
    for the tenth domain.
- **Staged release automation, the `/release` command, and the release
  SOP**: new `scripts/release.sh` — a deterministic, idempotent stage
  projection of the new normative SOP "Perform a release of
  biz.dfch.SpecMgr" (draft, `docs/sop/`): `resolve`, `precheck`, `bump`,
  `changelog`, `commit-push`, `pr-create`, `pr-merge`, `tag-push`,
  `publish-wait`, `release-notes`, plus read-only `status` and interactive
  `all`. It enforces the fast-forward-only `dev`→`main` merge invariant,
  the exactly-three-file release commit (`pyproject.toml`, `uv.lock`,
  `CHANGELOG.md`), and green-CI gates before every irreversible step (the
  tag push starts TestPyPI → PyPI → GitHub Release → MCP Registry
  publication), leaving the maintainer merge gate to a human. Alongside it,
  the new `/release` OpenCode command (`.opencode/command/release.md`) that
  drives the stages and performs the agent-judgment steps (version
  confirmation, changelog curation, merge gate, failure triage); the README
  "Make a Release" section is rewritten around the SOP-based flow.
- **Twelfth domain feature (VCR/Verification Case Record tooling)**: new
  document-type domain, `vcr`, capturing how a single REQ/UC is verified --
  a coverage assessment plus a list of DTAIS-classified acceptance
  criteria. Fills a gap identified during `feat-32-sysrs` planning (no
  existing domain modeled ISO/IEC/IEEE 29148's/MITRE SE Guide's
  "Verification / Test and Evaluation" concept). Follows the domain-first
  hierarchy (DEC ece4554b-725c-4f76-bc04-5d2b760363d2) and lands on the
  "simple surface" from day one (DEC 36905d5b-8057-4294-8665-c7eed5534db0
  -- no per-domain mutation tools, including no per-AC create/read/update/
  delete tools):
  - `vcr/models/v1/`: Pydantic schema (`VcrFrontmatter` with a closed
    4-value status set `draft`/`progress`/`complete`/`approved`, `Vcr` body
    with a mandatory `## Verifies` single-value cross-reference (exactly
    one `REQ|UC <uuid>: <title>` line plus a mandatory `notes` paraphrase --
    not a bullet list), a mandatory `## Coverage` closed-vocabulary outcome
    signal (`full`/`partial`/`none`), a mandatory `## Acceptance Criteria`
    collection of `### AC-NNN (Method): ...` entries (3-digit zero-padded
    number, closed **DTAIS** method vocabulary parsed from the heading via
    regex, optional `description` paragraph and/or `#### Test Steps`
    numbered procedure, duplicate-number rejection via `model_validator`),
    and optional `## More Information`/`## Updates`), parser (`parse_vcr`),
    `VcrSummary`, and JSON schema generation, inside the domain package
    itself.
  - `vcr/tools/`: `@mcp.tool()` wrappers for the VCR lifecycle (`create_vcr`,
    `parse_vcr`, `list_vcr`, `get_vcr` with `raw`, `get_vcr_example`,
    `get_vcr_template`, `validate_vcr`), plus a stub for `delete_vcr`.
    Generic `update(type="vcr", ...)`/`set_status(type="vcr", ...)` dispatch
    adapters in `general/tools/update.py`/`set_status.py`.
  - `vcr/resources/` (`specmgr://vcr/schema`, `specmgr://vcr/example`,
    `specmgr://vcr/template` -- no `specmgr://vcr/{id}`, no
    `specmgr://vcr/list`) and `vcr/prompts/` (`create_vcr`/`update_vcr`
    narrated instruction flows; `create_vcr` first checks `list_vcr` for a
    near-duplicate verification case record).
  - A cross-cutting `specmgr://dtais` resource (`general/resources/dtais.py`
    + `general/data/general_dtais.md`), explaining the DTAIS
    verification-method vocabulary (Demonstration, Test, Analysis,
    Inspection, Special) that VCR's `## Acceptance Criteria` depends on --
    kept in `general/` rather than `vcr/`, since it is domain-knowledge
    other document types may also want to reference, mirroring RSK's
    `specmgr://rsk/tara`/`specmgr://rsk/risk-matrix` resources.
  - `server.py` updated to import the new `vcr` domain package;
    `.pre-commit-config.yaml`, `AGENTS.md`, and root `README.md` all
    updated for the twelfth domain. `specmgr schema --type vcr` generates
    `docs/vcr_schema.json` and the packaged copy.
  - Comprehensive test coverage across `tests/vcr/models/`,
    `tests/vcr/tools/`, `tests/vcr/resources/`, `tests/vcr/prompts/`, and
    `tests/general/resources/test_dtais.py`.

## [0.14.0] - 2026-08-30

### Added

- **Eleventh domain feature (FEAT/Feature tooling)**: formalized the ad hoc
  `.specmgr/feat/<id>/README.md` convention (DEC e369ee2e-3353-4f92-991c-6367d76d832e)
  into a real, schema-backed `feat` document-type domain, with full MCP tool surface,
  resources, prompts, and cross-cutting registration. Deliberately special among domains:
  uses non-UUID `feat-NNN-slug` ids (chosen by user, derived from H1 title) and
  folder-per-document addressing (`.specmgr/feat/<id>/README.md`), deviating from ADR
  8cf940c5's flat-file UUID precedent. Mirrors GOL/RSK/DEC's simple surface (no
  fine-grained mutation tools, no renderer — writes persist raw validated body
  byte-for-byte) and uses the post-feat-22 generic `update`/`set_status` dispatch
  from day one:
  - `feat/models/v1/`: Pydantic schema (`FeatFrontmatter` with a closed 4-value
    status set `planning`/`progress`/`review`/`done`, `Feature` body with mandatory
    `## Plan`/`## Progress` composites containing structured `### Requirements`
    (regex-validated list), `### Acceptance Criteria` (checked list), `### Scope`
    (mandatory `#### Included`/`#### Explicitly Out Of Scope`), optional `### Dependencies`
    (`#### Depends On`/`#### Blocks`), `### Task List` (`#### Phase N` entries each with
    `- [ ] ...` checklist), `### Updates`/`### Decisions Made` (ISO8601-enforced
    `#### {timestamp} — {title}` entries, newest-first ordered), and optional leaves),
    parser (`parse_feat`), `FeatSummary` (adds `path: str` field — the only document
    type where direct hand/agent markdown editing remains the sanctioned workflow),
    and JSON schema generation, inside the domain package itself.
  - `feat/tools/`: `@mcp.tool()` wrappers for the FEAT lifecycle (`create_feat`,
    `parse_feat`, `list_feat`, `get_feat`, `get_feat_example`, `get_feat_template`,
    `validate_feat`), plus a stub for `delete_feat`. Bespoke `_paths.py` (hand-rolled
    like ADR's own, not the shared flat-file pattern): `feat_base_dir()`/
    `find_feat_path_by_id()` (no-scan shortcut + folder-name-mismatch rejection at
    tool layer), global `feat_create_lock()` (since id doesn't exist until scanning
    completes). `list_feat` ships as a paged tool from day one.
  - Generic `update(type="feat", ...)`/`set_status(type="feat", ...)` dispatch
    adapters in `general/tools/update.py`/`set_status.py`, using `feat.tools._paths`
    bespoke addressing (only remaining divergence from other domains).
  - `feat/resources/`: `specmgr://feat/schema`, `specmgr://feat/example`,
    `specmgr://feat/template` (no `specmgr://feat/{id}` — id-based reads are
    `get_feat`-only; no `specmgr://feat/list` — listing is the `list_feat` tool).
  - `feat/prompts/`: `create_feat(topic)`/`update_feat(id, instructions?)`
    prompts reading packaged instruction data, following the post-feat-22 generic
    dispatch pattern.
  - `server.py` updated to import the new `feat` domain package; `pyproject.toml`,
    `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `AGENTS.md`, and root
    `README.md` all updated for the eleventh domain. `specmgr schema --type feat`
    generates `docs/feat_schema.json` and the packaged copy.
  - Comprehensive test coverage across `tests/feat/models/`, `tests/feat/tools/`,
    `tests/feat/resources/`, and `tests/feat/prompts/` (221 new tests total,
    including live lifecycle and concurrent-create collision tests).
  - **Phase 6 follow-up (part of v0.14.0)**: reversed an earlier deliberate
    divergence — `feat` frontmatter's `created`/`updated` fields now use the same
    microsecond ISO timestamp format (`datetime.now().isoformat(timespec="microseconds")`)
    as every other whole-body domain, for cross-domain consistency. The 17 pre-existing
    hand-authored feature files remain untouched and out of scope — this only affects
    documents created/updated via the `feat` MCP tools going forward.

## [0.13.0] - 2026-08-27

### Removed

- **BREAKING**: the 16 per-domain mutation MCP tools are deleted outright
  (no deprecated wrappers): `update_req`, `update_uc`, `update_tsk`,
  `update_qa`, `update_prb`, `update_gol`, `update_rsk`, `update_dec`,
  `set_status_req`, `set_status_uc`, `set_status_tsk`, `set_status_qa`,
  `set_status_prb`, `set_status_gol`, `set_status_rsk`, `set_status_dec`
  (the two `dec` tools were shipped in v0.12.0). Whole-body and line-range
  updates now go through the generic `update` tool and status changes
  through the generic `set_status` tool in `general/tools/` (see "Added"
  below).
- **BREAKING**: ADR's own `set_status` tool is removed; the surviving
  `set_status` tool is the generic one, whose signature changes from
  `(id, status, superseded_by)` to `(id, type, status, superseded_by)` —
  `type="adr"` is now required (and the tool is accepted for all nine
  domains).

### Added

- Generic `update(id, type, content, begin=None, end=None)` MCP tool in
  `general/tools/`: whole-body and line-range replace of an existing
  document across the eight whole-body domains (`type` is one of
  `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`). With no `begin`/`end`,
  `content` is the full replacement body; with both, it replaces the
  1-based, inclusive body-line range `begin`..`end` of the current on-disk
  body (`N+1` = end-of-body sentinel: append after the last line, or
  replace through end of body). The spliced result is validated as a whole
  document before anything is written; unchanged regions stay
  byte-identical.
- Generic `set_status(id, type, status, superseded_by=None)` MCP tool in
  `general/tools/`: the status change for all nine domains (`type` is one
  of `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/`dec`/`adr`), enforcing each
  domain's closed status vocabulary. `superseded_by` is accepted only for
  `type="adr"` (composing the status as `"superseded by {superseded_by}"`)
  and raises `ValueError` with any other `type`.
- Optional `raw: bool = False` parameter on the eight `get_<d>` tools
  (`get_req`, `get_uc`, `get_tsk`, `get_qa`, `get_prb`, `get_gol`,
  `get_rsk`, `get_dec`): `raw=True` returns the frontmatter-stripped body
  text verbatim — the text `update`'s `begin`/`end` index into;
  `raw=False` (the default) behaves exactly as before.
- The consolidation above is recorded in ADR
  36905d5b-8057-4294-8665-c7eed5534db0 ("Consolidate whole-body update and
  status-change tools into generic type-dispatched tools"), whose
  convention for new domains (one dispatch entry per generic tool plus a
  `raw` getter parameter) was applied to the DEC domain when it was
  integrated from dev.

## [0.12.0] - 2026-08-27

### Added

- **Tenth domain feature (DEC/Decision tooling)**: implemented tooling for
  decisions in general (not architecture-only), keeping the ADR's general
  structure (MADR-style headings, an `Options` collection) but built on the
  generic `models/md` engine with the simple surface used by GOL/RSK/QA —
  no fine-grained ADR mutation tools, no `specmgr://dec/{id}` resource, no
  renderer (writes persist the caller's raw validated body byte-for-byte):
  - `dec/models/v1/`: Pydantic schema (`DecFrontmatter` with a closed
    6-value status set `draft`/`proposed`/`accepted`/`rejected`/
    `deprecated`/`superseded`, `Decision` body with `## Context and Problem
    Statement`/`## Decision Outcome` mandatory, optional `## Decision
    Drivers`/`## Considered Options`/`## Related Artifacts`/`## Pros and
    Cons`/`## More Information`/`## Updates`, `### Consequences`/
    `### Confirmation` under Decision Outcome, and `### Option N: {name}`
    entries with computed `number`/`name` fields and a duplicate-number
    guard), parser (`parse_dec`), `DecSummary`, and JSON schema generation,
    inside the domain package itself (not top-level `models/`).
  - `dec/tools/`: `@mcp.tool()` wrappers for the DEC lifecycle
    (`create_dec`, `update_dec`, `set_status_dec`, `parse_dec`, `list_dec`,
    `get_dec`, `get_dec_example`, `get_dec_template`, `validate_dec`),
    plus a stub for `delete_dec`. `list_dec` ships as a paged tool from day
    one (DEC ec9f5262-9912-49d0-903f-fcfb54f28c13).
  - `dec/resources/`: `specmgr://dec/schema`, `specmgr://dec/example`,
    `specmgr://dec/template` (no `specmgr://dec/{id}` — id-based reads are
    `get_dec`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
    `specmgr://dec/list` — listing is the `list_dec` tool, ADR
    ec9f5262-9912-49d0-903f-fcfb54f28c13).
  - `dec/prompts/`: `create_dec(topic)`/`update_dec(id, instructions?)`
    prompts reading packaged instruction data.
  - `server.py` updated to import the new `dec` domain package; `AGENTS.md`
    updated for ten domain/cross-cutting packages; root `README.md`
    updated with the new `Decision (DEC)` artifact type.
  - Comprehensive test coverage across `tests/dec/models/`,
    `tests/dec/tools/`, `tests/dec/resources/`, and `tests/dec/prompts/`,
    including a live lifecycle integration test.

## [0.11.0] - 2026-08-26

### Added

- **Eighth domain feature (GOL/Goal tooling)**: implemented high-level
  business-goal document tools and infrastructure (the strategic
  "what the organization wants to achieve" level that sits above
  individual requirements):
  - `gol/models/v1/`: Pydantic schema (`GolFrontmatter` with REQ's exact
    7-value status set, `Goal` body mirroring `Requirement` with exactly
    two deliberate omissions — no `## Characteristics`, no `## Level`, so
    the only mandatory body fields are statement + Source, plus optional
    Description/Priority/Tags/Related Artifacts/More Information/Notes),
    parser (`parse_gol`), `GolSummary`, and JSON schema generation, inside
    the domain package itself (not top-level `models/`).
  - `gol/tools/`: `@mcp.tool()` wrappers for the GOL lifecycle
    (`create_gol`, `update_gol`, `set_status_gol`, `parse_gol`, `list_gol`,
    `get_gol`, `get_gol_example`, `get_gol_template`, `validate_gol`),
    plus a stub for `delete_gol`. `list_gol` ships as a paged tool from day
    one (DEC ec9f5262-9912-49d0-903f-fcfb54f28c13).
  - `gol/resources/`: `specmgr://gol/schema`, `specmgr://gol/example`,
    `specmgr://gol/template` (no `specmgr://gol/{id}` — id-based reads are
    `get_gol`-only, DEC ddfb1109-422d-4507-8dbc-dc5e4bec9614; no
    `specmgr://gol/list` — listing is the `list_gol` tool, ADR
    ec9f5262-9912-49d0-903f-fcfb54f28c13).
  - `gol/prompts/`: narrated `create_gol`/`update_gol` prompts driving a
    `TodoWrite` + `question`-tool interview flow; `create_gol` first checks
    `list_gol` for a near-duplicate goal.
  - `server.py` updated to import the new `gol` domain package; `AGENTS.md`
    updated for eight domain/cross-cutting packages.
  - Comprehensive test coverage across `tests/gol/models/`,
    `tests/gol/tools/`, `tests/gol/resources/`, and `tests/gol/prompts/`,
    including a live lifecycle integration test.

- **Ninth domain feature (RSK/Risk tooling)**: implemented risk-register
  entry document tools and infrastructure (the scenario decomposed into
  `## Cause`/`## Trigger`/`## Consequence`, a 5x5 probability/impact
  assessment before mitigation (`## Initial Assessment`) and the same 5x5
  after mitigation (`## Residual Assessment`) with the value in the H3
  heading itself, and a TARA response strategy `## Strategy` — closed
  4-value set `transfer`/`accept`/`reduce`/`avoid`):
  - `rsk/models/v1/`: Pydantic schema (`RskFrontmatter` with 6-value status
    set `open`/`mitigating`/`accepted`/`occurred`/`closed`/`dropped`,
    `Risk` body with computed probability/impact values and a derived risk
    `level` always computed from the 5x5 product), parser (`parse_rsk`),
    `RskSummary`, and JSON schema generation, inside the domain package
    itself (not top-level `models/`).
  - `rsk/tools/`: `@mcp.tool()` wrappers for the RSK lifecycle
    (`create_rsk`, `update_rsk`, `set_status_rsk`, `parse_rsk`, `list_rsk`,
    `get_rsk`, `get_rsk_example`, `get_rsk_template`, `validate_rsk`),
    plus a stub for `delete_rsk`. `list_rsk` ships as a paged tool from day
    one (DEC ec9f5262-9912-49d0-903f-fcfb54f28c13), and its `RskSummary`
    lines carry the residual-risk coordinates so a register-wide
    risk-matrix view can be built from the listing alone.
  - `rsk/resources/`: `specmgr://rsk/schema`, `specmgr://rsk/example`,
    `specmgr://rsk/template`, plus two static domain-knowledge resources
    `specmgr://rsk/tara` (what TARA is and when/how to apply each of the
    four words) and `specmgr://rsk/risk-matrix` (the 5x5 scale anchors,
    zone table, and product thresholds) (no `specmgr://rsk/{id}` —
    id-based reads are `get_rsk`-only, ADR
    ddfb1109-422d-4507-8dbc-dc5e4bec9614; no `specmgr://rsk/list` — listing
    is the `list_rsk` tool, DEC ec9f5262-9912-49d0-903f-fcfb54f28c13).
  - `rsk/prompts/`: `create_risk`/`update_risk` prompts (the issue's
    literal wording, not the `rsk`-prefixed convention the tools/resources
    use) driving a narrated `TodoWrite` + `question`-tool interview flow.
  - `server.py` updated to import the new `rsk` domain package; `AGENTS.md`
    updated for nine domain/cross-cutting packages.
  - Comprehensive test coverage across `tests/rsk/models/`,
    `tests/rsk/tools/`, `tests/rsk/resources/`, and `tests/rsk/prompts/`,
    including guards that keep the packaged TARA/risk-matrix domain
    knowledge consistent with the model's derived-level zone mapping.

## [0.10.0] - 2026-08-25

### Added

- **Seventh domain feature (PRB/Problem Statement tooling)**: implemented
  Six-Sigma-style problem-statement document tools and infrastructure:
  - `prb/models/v1/`: Pydantic schema (`PrbFrontmatter`, `PrbBody`,
    `PrbDocument`), parser (`parse_prb`), `PrbSummary`, and JSON schema
    generation, inside the domain package itself (not top-level `models/`).
  - `prb/tools/`: `@mcp.tool()` wrappers for the PRB lifecycle
    (`create_prb`, `update_prb`, `set_status_prb`, `parse_prb`, `list_prb`,
    `get_prb`, `get_prb_example`, `get_prb_template`, `validate_prb`),
    plus a stub for `delete_prb`.
  - `prb/resources/`: `specmgr://prb/schema`, `specmgr://prb/example`,
    `specmgr://prb/template` (no `specmgr://prb/{id}` or
    `specmgr://prb/list`, consistent with REQ/UC/TSK/QA).
  - `prb/prompts/`: narrated `create_prb`/`update_prb` prompts driving a
    `TodoWrite` + `question`-tool 5W2H interview flow.
  - `server.py` updated to import the new `prb` domain package; `AGENTS.md`
    updated for seven domain/cross-cutting packages; README.md documents
    the new Problem Statement (PRB) artifact type.
  - Comprehensive test coverage across `tests/prb/models/`, `tests/prb/tools/`,
    `tests/prb/resources/`, and `tests/prb/prompts/`, including a live
    lifecycle integration test.

## [0.9.0] - 2026-08-23

### Changed

- **BREAKING**: QA (Question and Answer) documents now use a new v2 body
  schema (`qa/models/v2/`); every QA MCP tool/resource/prompt (`create_qa`,
  `update_qa`, `set_status_qa`, `parse_qa`, `list_qa`, `get_qa`,
  `get_qa_example`, `get_qa_template`, `delete_qa` stub, `validate_qa`,
  `specmgr://qa/schema`/`/example`/`/template`, `create_qa`/`update_qa`/
  `refine` prompts) is repointed at it. v2 replaces v1's one
  `### {heading}` H3 sub-section per question/answer pair with many
  adjacent, un-headed pairs (`<!-- optional comment -->` + `> {question}`
  block quote + free-form answer prose) directly inside a category
  section, and adds a new `## Elicitation Context` section (a 10th
  `_QaCategory`-shaped section, not one of the 9 ISO/IEC 25010:2023
  characteristics) between `## General` and `## Functional Suitability`.
  This is a hard cutover with no version gate and no dual v1/v2 read
  support: a document shaped for the former v1 schema fails v2 parsing
  with a structural `AssertionError`/`pydantic.ValidationError`, not a
  migration-specific error. `qa/models/v1/` has since been removed from
  disk entirely (`QaFrontmatter`/`QaSummary` moved into `qa/models/v2/`);
  QA is once again a single-schema (v2-only) domain.

## [0.8.0] - 2026-08-19

### Changed

- **BREAKING**: Removed the five `specmgr://<domain>/list` MCP resources
  (`adr`, `req`, `uc`, `tsk`, `qa`); replaced by paged `list_<domain>`
  `@mcp.tool()`s (`list_adr`, `list_req`, `list_uc`, `list_tsk`, `list_qa`)
  accepting `max_results`/`offset` and returning a shared `PagedResult`
  wrapper (`total`, `offset`, `max_results`, `truncated`, `results`).
  Resources cannot accept parameters, so pagination required the
  resource→tool conversion (see ADR
  ec9f5262-9912-49d0-903f-fcfb54f28c13). Callers must switch from
  `resources/read --uri specmgr://<domain>/list` to `tools/call
  --tool-name list_<domain>`.

### Added

- Shared `general/models/PagedResult[T]` and `general/tools/_paging`
  (`normalize_paging`/`paginate`) infrastructure, and a shared
  `general/models/DocSummary` base for four of the five domains' summary
  models (`ReqSummary`/`UcSummary`/`TskSummary`/`QaSummary`); `AdrSummary`
  stays a deliberate, documented outlier (field-identical, not a
  subclass, since `models/adr` must stay free of the `mcp` extra).

## [0.7.0] - 2026-08-18

### Added

- **`compact_history` MCP prompt** (`general/prompts/`): New prompt for compacting
  verbose history entries, with packaged instruction data file
  (`general/data/general_compact_history_instructions.md`) and full test coverage
  (12 tests). Establishes prompts support under the `general/` domain package.
- **External prompt instruction files**: Migrated inline instruction strings from
  Python code to external markdown files in `*/data/` directories across all
  domains (adr, qa, req, tsk). Enables easier maintenance and better separation
  of concerns.
- **`refine` prompt for QA module**: New prompt to elicit additional Q&A pairs
  by quality category.

### Changed

- Prompt instruction text storage: replaced inline `str.format()` calls with
  external markdown data files and `string.Template` for placeholder substitution,
  allowing unescaped braces in markdown content. Instructions are read fresh on
  every call (no caching) via the `read_packaged_text()` helper.

## [0.6.0] - 2026-08-18

### Added

- **Fifth domain feature (QA/Q&A tooling)**: implemented question-and-answer document
  tools and infrastructure:
  - `qa/models/v1/`: Pydantic schema (`QaFrontmatter`, `QaBody`, `QaItem`, `QaDocument`),
    parser (`parse_qa`), renderer (`render_qa`), re-exported via `qa/models/__init__.py`
    and `models/__init__.py`.
  - `qa/tools/`: `@mcp.tool()` wrappers for Q&A lifecycle (`create_qa`, `update_qa`,
    `parse_qa`, `set_status_qa`), plus stub for `delete_qa`.
  - `qa/resources/`: MCP resources for Q&A read operations (`specmgr://qa/list`,
    `specmgr://qa/{id}`).
  - `qa/prompts/`: `create_qa` and `update_qa` prompts for Q&A drafting and revision
    workflows.
  - Comprehensive test coverage with 80+ passing tests across `tests/models/qa/`,
    `tests/qa/tools/`, `tests/qa/resources/`, and `tests/qa/prompts/`.
- **Markdown infrastructure improvements**: generalized `@markdown` decorator with
  enhanced merge semantics and `end_marker` support for more flexible section
  composition across document types.

### Changed

- MCP server registration in `server.py` updated to import all six domains
  (`adr`, `general`, `qa`, `req`, `tsk`, `uc`) to register their respective
  tools, resources, and prompts.

## [0.5.1] - 2026-08-18

### Fixed

- **`md` models**: `MarkdownListItem.get_extent()` now correctly handles
  continuation paragraphs in loose numbered lists (e.g., "1. Safety\n\n  Details...").
  Previously, mdformat rendered numbered lists differently from bullet lists,
  causing `get_extent()` to only capture the first paragraph and leave
  continuation paragraphs unparsed. The model's `Characteristics.Items` also
  changed from `MarkdownListItemWithNotes` back to plain `MarkdownListItem`
  per domain decision.

## [0.5.0] - 2026-08-16

### Added

- **`specmgr webfetch` MCP tool**: bearer-token-authenticated HTTP GET utility
  for fetching URL content with configurable base-URL filtering (case-insensitive
  matching via `SPECMGR_WEBFETCH_BASE_URL` and `SPECMGR_WEBFETCH_BEARER` environment
  variables). Includes custom exceptions (`WebfetchNotConfiguredError`,
  `WebfetchUrlNotAllowedError`) and comprehensive test coverage (45+ tests).
  Documented in README.md; registered in `general/tools/` with full API
  documentation auto-generated.

### Changed

- Error messages for not-found exceptions (`AdrNotFoundError`, `ReqNotFoundError`,
  `UcNotFoundError`, `TskNotFoundError`, `DocNotFoundError`) standardized across
  all domains for consistent UX when a document cannot be located. Updated all
  related tool modules (`adr/tools/_paths.py`, `req/tools/_paths.py`, etc.) and
  extended test coverage in each domain's `test_paths.py` and `test_get_<type>.py`
  to assert on message content.

## [0.4.0] - 2026-08-16

### Added

- **Third domain feature (TSK/TaskList tooling)**: implemented task-list document
  tools and infrastructure:
  - `models/tsk/v1/`: Pydantic schema (`TskFrontmatter`, `TskBody`, `TaskListItem`,
    `TskDocument`), parser (`parse_tsk`), renderer (`render_tsk`), re-exported via
    `models/tsk/__init__.py` and `models/__init__.py`.
  - `tsk/tools/`: `@mcp.tool()` wrappers for task-list lifecycle (`create_tsk`,
    `update_tsk`, `parse_tsk`, `set_status_tsk`), plus stub for `delete_tsk`.
  - `tsk/resources/`: MCP resources for task-list read operations (`specmgr://tsk/list`,
    `specmgr://tsk/{id}`).
  - `tsk/prompts/`: `create_tsk` and `update_tsk` prompts for task-list drafting
    and revision workflows.
  - Comprehensive test coverage with 70+ passing tests under `tests/models/tsk/`,
    `tests/tsk/tools/`, `tests/tsk/resources/`, `tests/tsk/prompts/`.
- **Fourth domain feature (UC/UseCase tooling)**: implemented use-case document
  tools and infrastructure:
  - `models/uc/v1/`: Pydantic schema (`UcFrontmatter`, `UcBody`, `UseCase`),
    parser (`parse_uc`), renderer (`render_uc`), re-exported via `models/uc/__init__.py`
    and `models/__init__.py`.
  - `uc/tools/`: `@mcp.tool()` wrappers for use-case lifecycle (`create_uc`,
    `update_uc`, `parse_uc`, `set_status_uc`), plus stub for `delete_uc`.
  - `uc/resources/`: MCP resources for use-case read operations (`specmgr://uc/list`,
    `specmgr://uc/{id}`).
  - `uc/prompts/`: `create_uc` and `update_uc` prompts for use-case drafting
    and revision workflows.
  - Comprehensive test coverage with 75+ passing tests under `tests/models/uc/`,
    `tests/uc/tools/`, `tests/uc/resources/`, `tests/uc/prompts/`.
- **ISO/IEC 25010:2023 quality model resource** (`iso25010`): a cross-cutting
  shared resource providing the ISO/IEC 25010:2023 software product quality
  characteristics and sub-characteristics, accessible via `specmgr://iso25010/model`.

### Changed

- Moved the top-level `resources/` package (the `specmgr://version` MCP
  resource) into `general/resources/`, since it is itself a cross-cutting,
  not domain-specific, concern — consistent with `general/tools/`. Updated
  `server.py`'s registration import accordingly (`general` now pulls in its
  own `resources`/`tools` sub-packages).

### Fixed

- Task-list (TSK) examples and error messages clarified for better UX.

## [0.3.1] - 2026-08-15

### Added

- **`general/tools/_packaged_data.py`**: Generic, doc-type-agnostic utility
  module providing `packaged_data_path()` and `read_packaged_text()` functions
  for accessing packaged data files (example/template/schema documents) across
  all artifact types. Eliminates per-doc-type boilerplate and reduces
  duplication.

### Changed

- REQ's packaged data files (example, template, schema) relocated from
  `req/resources/data/` to `req/data/` for consistency with future artifact
  types.
- REQ tools updated to use `general.tools._packaged_data` instead of the
  retired `req._data` module, centralizing packaged-data access.
- `pyproject.toml` package-data key updated to reflect new `req/data/` path.
- Pre-commit hook and CI step updated to reference new packaged-data location.

### Removed

- `req/_data.py`: REQ-specific packaged-data module superseded by
  `general/tools/_packaged_data.py`.

## [0.3.0] - 2026-08-15

### Added

- **`specmgr coverage-badge`**: a CLI command that reads the `.coverage`
  data file (generated by `coverage run`), extracts the total test coverage
  percentage, and renders a flat-style SVG badge with color based on
  coverage threshold (≥90% green, ≥75% yellowgreen, ≥50% yellow, else red).
  Badge written to `docs/coverage.svg` by default, with `--output`/`-o` to
  override. Wired into CI and pre-commit to enforce badge freshness on every
  change to source/test files. Coverage measurement now runs by default as
  part of the existing test suite (no separate test run); the badge itself
  is only regenerated/verified on Python 3.13 to match `docs`/`adr-toc`
  behavior.
- `vulture` dead-code detector: added to the `test` extra, wired into a new
  local `vulture` pre-commit hook (`uv run --frozen vulture src/
  whitelist.py --min-confidence 60`) and into CI's lint step across the
  full 3.11/3.12/3.13 matrix. Known framework false positives (Pydantic
  `@field_validator`/`@model_validator` methods and `model_config`, and MCP
  `@mcp.resource()`/`@mcp.tool()` entry points) are suppressed via a new
  root-level `whitelist.py`, grouped and commented by the reason each is a
  false positive rather than real dead code.
- **`specmgr unused-code`**: a CLI command wrapping `vulture`. By default,
  reports every unreferenced symbol in `--src` (plus `--whitelist`, if it
  exists) -- the same check the pre-commit hook/CI step enforce, without
  having to remember the raw `vulture` invocation. With `--test`/`-t`,
  instead reports symbols `vulture` only considers "used" because the
  test suite references them, never production code itself: compares a
  scan of `--src` alone against a scan of `--src` together with `--tests`,
  and reports the symbol names that disappear from the findings once
  tests are included -- a lead worth a manual look, since it may indicate
  an orphaned public surface. Supports `--min-confidence` and an opt-in
  `--strict` flag (exit 1 if any findings are reported, for future CI
  wiring). Requires the `test` extra, since `vulture` is only declared
  there.
- **`specmgr adr-toc`**: a CLI command that generates a table of contents
  (`docs/adr/README.md`) listing all ADRs with their titles, frontmatter
  (id, status, date, decision-makers, consulted, informed), and links to
  the actual ADR files. Scans the configurable ADR base directory (default
  `docs/adr`, via `SPECMGR_ADR_DIR` environment variable). Supports
  `--output`/`-o` to write to an alternate location. Run after adding new
  ADRs and commit the result.
- **`specmgr docs`**: a single CLI command that writes `api/*.md`
  (per-module Markdown API reference, plus a `README.md` index) and
  `GENERATED.md` (implemented-domain list, per-module docstrings, and a
  static test-file count) under an `--output`/`-o` base directory,
  defaulting to the repo's `docs/` (committed, so it browses directly on
  GitHub). Replaces the previous `generate-docs`, `markdown-docs`, and
  `pydoc` commands (see "Removed" below). The `api/README.md` index now
  includes the first-line docstring for each module, improving discoverability.
- `pre-commit` adoption: `.pre-commit-config.yaml` runs `ruff format`/`ruff
  check`, the full `unittest` suite (scoped to `src/**/*.py`/`tests/**/*.py`
  changes), and a local `specmgr docs` hook (scoped to `src/**/*.py`
  changes) before every commit; `pre-commit` added to the `dev` extras.
  One-time setup: `uv run --frozen pre-commit install`.
- CI backstop: `.github/workflows/ci.yml` now regenerates `docs/` and
  fails the build on drift, catching anyone who bypassed or never
  installed the pre-commit hook. The `specmgr docs` drift check is pinned
  to Python 3.13 (the project's default dev version) since Python's
  `inspect` module formats docstrings differently across versions, causing
  false drift reports on Python 3.12 (see AGENTS.md for details).
- `docs/api/` committed-to-repo policy: the Markdown API reference is
  version-controlled, not generated on demand, so it renders on GitHub
  without a build step.
- **Developer experience**: documented Python version handling in AGENTS.md.
  When using a non-default Python version (e.g., 3.12 instead of 3.13),
  both `uv sync` and `uv run` require `--python X.Y` and `--all-extras` flags
  to ensure CLI/MCP dependencies are installed correctly.
- **Second domain feature (REQ tooling)**: implemented requirement/specification
  document tools and infrastructure:
  - `models/req/v1/`: Pydantic schema (`ReqFrontmatter`, `ReqBody`, `Requirement`),
    parser (`parse_req`), renderer (`render_req`), re-exported via `models/req/__init__.py`
    and `models/__init__.py`.
  - `req/tools/`: 5 `@mcp.tool()` wrappers for requirement lifecycle (`create_req`,
    `update_req`, `delete_req` stub, `set_status_req`, `parse_req`).
  - `req/resources/`: MCP resources for requirement read operations (`specmgr://req/list`,
    `specmgr://req/{id}`).
  - `req/prompts/`: `create_req` and `update_req` prompts for requirement drafting
    and revision workflows.
  - Comprehensive test coverage with 120+ passing tests under `tests/models/req/`,
    `tests/req/tools/`, `tests/req/resources/`, `tests/req/prompts/`.
- **Markdown infrastructure improvements**:
  - `models/md/`: New markdown section models (`MarkdownSection1`, `MarkdownSection2`,
    ..., `MarkdownSection6`) and optional comment mixins
    (`MarkdownSection1WithComment`, etc.) for modular document building.
  - `MarkdownComment` model for structured comment blocks within document sections.
  - Full test coverage for markdown models (25+ tests).
- **Shared cross-domain utilities**:
  - `general/tools/`: Expanded with `mdformat` tool (format markdown in place,
    preserving YAML frontmatter).
  - `general/lookup/`: New shared document path and id lookup module for consistent
    id→file-path resolution across all document types (adr, req, uc, etc.).

### Removed

- The `generate-docs`, `markdown-docs`, and `pydoc` CLI commands (and
  `docs/pydoc/` HTML output) — superseded by `specmgr docs` above. HTML
  pydoc output didn't render usefully in GitHub's file browser and
  duplicated the Markdown output.
- 6 fabricated ADRs and a stray duplicate file that had been written into
  `docs/adr/`/`doc/` by mistake.

### Fixed

- `AGENTS.md`'s auto-generated internals replaced with a short, permanent,
  hand-written pointer to `docs/GENERATED.md` — eliminates the fragile
  regex-splice logic that had produced a duplicate section.
- Corrected a stale "no `publish.yml` yet" note in `AGENTS.md`'s "CI /
  Release" section; `publish.yml` exists and has shipped `v0.1.0`,
  `v0.2.0`, `v0.2.1`.

### Changed

- **Breaking (internal-API only):** repackaged the ADR domain's interface
  layer to be domain-first (`doc/refactor-domain.md`): `tools/adr/`,
  `prompts/adr/`, and `resources/adr_get.py`/`adr_list.py` all moved under a
  new top-level `adr/` package, becoming `adr/tools/`, `adr/prompts/`, and
  `adr/resources/adr_get.py`/`adr_list.py` respectively. The now-empty
  top-level `tools/` and `prompts/` packages were removed entirely.
  `biz.dfch.specmgr.models.adr` is unchanged. No MCP-facing names change:
  tool names (`get_adr`, `create_adr`, ...), resource URIs
  (`specmgr://adr/{id}`, `specmgr://adr/list`), and prompt names
  (`create_adr`, `update_adr`, ...) are all identical -- only the Python
  import paths move. Test modules moved correspondingly:
  `tests/tools/adr/` → `tests/adr/tools/`, `tests/prompts/adr/` →
  `tests/adr/prompts/`, `tests/resources/test_adr.py` →
  `tests/adr/resources/test_adr.py`.

## [0.2.1] - 2026-08-04

### Changed

- `server.json`: corrected the MCP Registry server `name` from
  `io.github.dfch/biz.dfch.specmgr` to `io.github.dfch/biz-dfch-specmgr`,
  matching the `mcp-name` HTML comment convention (package identifier with
  hyphens, not the repo/namespace name with dots).
- `README.md`: updated the MCP Registry badge and registry search links to
  match the corrected `io.github.dfch/biz-dfch-specmgr` server name.

## [0.2.0] - 2026-08-04

### Added

- `prompts/adr/` MCP prompts module with two main workflows and two experimental variants:
  - `create_adr.py`: Prompt-driven workflow for drafting new Architecture Decision Records,
    sequencing tool calls in the correct order (context → decision drivers → options → outcome).
  - `update_adr.py`: Prompt-driven workflow for revising existing ADRs by id, supporting
    frontmatter updates, section edits, and option management.
  - `create_adr_test.py` and `update_adr_test.py`: Experimental step-gated variants with
    explicit gates (`GATE 0`…`GATE N`), exit conditions, and stricter phrasing to test
    compliance under more rigorous constraints (side-by-side A/B comparison, not yet
    recommended for production).
- `tools/adr/_lock.py`: File-locking mechanism for safe concurrent access to ADR files
  during tool operations, preventing race conditions when multiple clients modify the
  same ADR simultaneously.
- Comprehensive test coverage for all new prompts and the lock mechanism with 175 passing
  tests across `tests/prompts/adr/`, `tests/tools/adr/`, `tests/resources/`, and
  `tests/models/adr/`.
- Updated `AGENTS.md` to document the new prompt surface, experimental test variants,
  and finalized ADR tooling status (§11 in `doc/adr-tool-plan.md`).
- Updated `doc/adr-tool-plan.md` (§8 and §11) to finalize prompt design, document
  experimental variants, and mark the implementation as complete.

### Fixed

- `models/adr/v1/parser.py`: rewrote the ADR body parser to build a proper
  heading *outline tree* (`_Node`/`_build_outline`, standard table-of-contents
  nesting rules) instead of a flat H1/H2/H3 token list. Headings nested inside
  a "leaf" section (e.g. `### Postgres` under `## Considered Options`, `####
  Good`/`#### Bad` under `### Consequences`, or any heading under `## More
  Information`) are now correctly preserved as opaque section content instead
  of being misparsed or rejected with a spurious "heading level is not part
  of the ADR schema" error. Added regression tests in
  `tests/models/adr/v1/test_parser.py` covering nested headings under
  Considered Options, Consequences, Confirmation, More Information, and a
  full-document round trip.

## [0.1.0] - 2026-08-03

### Added

- Initial project scaffolding: namespace package layout
  (`src/biz/dfch/specmgr/`), `setuptools` build backend, `cli`/`mcp`/`test`/`dev`
  extras, placeholder CLI (`specmgr version`) and MCP server skeleton, CI
  workflow (`.github/workflows/ci.yml`), and governance documents
  (`CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `NOTICE`).
- `specmgr mcp` CLI command to start the MCP server, with `--transport`/
  `--host`/`--port` options (and matching `SPECMGR_MCP_TRANSPORT`/
  `SPECMGR_MCP_HOST`/`SPECMGR_MCP_PORT` env vars), mirroring
  `biz-dfch-asdste100mcp`'s dual-transport entry point.
- `specmgr://version` MCP resource returning the installed
  `biz-dfch-specmgr` package version, plus the backing `VersionInfo` model.
- ADR (Architecture Decision Record) schema, version 1, under
  `src/biz/dfch/specmgr/models/adr/v1/` (see `doc/adr-tool-plan.md` for the
  full design): Pydantic models `AdrFrontmatter`, `AdrBody`, `AdrOption`,
  and `Adr`, covering the MADR 4.0.0-derived frontmatter block and body
  sections, including the dynamic `### Option N: {title}` collection
  backing the derived `## Pros and Cons of the Options` section.
- `parse_adr`/`AdrParseError` (`models/adr/v1/parser.py`): parses an
  on-disk ADR `.md` file's frontmatter and body into an `Adr`, using
  `python-frontmatter` for the YAML block and a `markdown-it-py` token
  walk to map fixed headings onto model fields.
- `render_adr` (`models/adr/v1/renderer.py`): renders an `Adr` back into
  the canonical MADR-derived markdown text, completing the
  parse → validate → render pipeline — always regenerating the full file
  deterministically, omitting optional sections whose field is unset, and
  emitting the derived `## Pros and Cons of the Options` container iff at
  least one option exists.
- `models/adr/v1/mutations.py`: pure, in-memory edit operations on an `Adr`
  (`update_section`, `set_status`, `option_list`, `option_create`,
  `option_read`, `option_update`, `option_delete`), implementing the §4/§5/§8
  update semantics — deletion-sentinel handling (blank or `"REMOVE"`) with
  mandatory-section rejection (`AdrSectionError`), and option lookup-by-title
  with not-found reporting (`AdrOptionNotFoundError`) — ahead of the
  file-I/O-backed MCP tool wrappers.
- Server-assigned `id` field on `AdrFrontmatter` (`models/adr/v1/frontmatter.py`,
  rendered by `renderer.py` immediately before `version`) and the new
  `AdrSummary` model (`models/adr/v1/summary.py`: id/title/status/filename),
  re-exported through `models/adr/__init__.py` and `models/__init__.py`
  (plan §9a).
- `tools/adr/` MCP tool wrappers (plan §8, §9a), each doing a
  re-read/re-parse/mutate/re-render/re-write cycle against the on-disk `.md`
  file (no in-memory cache): `get_adr`, `create_adr`, `update_frontmatter`,
  `update_section`, `set_status`, `option_list`, `option_create`,
  `option_read`, `option_update`, `option_delete`, and `validate_adr`.
  Backed by `tools/adr/_paths.py` (`SPECMGR_ADR_DIR` env var, default
  `docs/adr`; id → file-path resolution via directory scan, `slugify`,
  `AdrNotFoundError`) and `tools/adr/_io.py` (`read_adr`/`write_adr`/
  `load_by_id`).
- `specmgr://adr/list` and `specmgr://adr/{id}` MCP resources
  (`resources/adr_list.py`, `resources/adr_get.py`) — read-only,
  no-tool-round-trip counterparts of the ADR listing/`get_adr` tool,
  matching the existing `specmgr://version` resource convention. A file
  that fails to parse is skipped by `adr_list` rather than failing the
  whole listing.
- `server.json` (repo root): the MCP Registry publisher manifest, modeling
  the `biz-dfch-specmgr` `pypi` package and its `uvx --from
  biz-dfch-specmgr[mcp] python -m biz.dfch.specmgr mcp` invocation (see
  `README.md`'s "Add to OpenCode" section). Not yet publishable to the
  official registry — that requires a first PyPI release (see "Make a
  Release" in `README.md`).
- `.github/workflows/publish.yml`: release automation triggered on `v*`
  tags — builds and publishes the `sdist`/wheel to TestPyPI then PyPI via
  Trusted Publishing (OIDC, no stored token), creates the matching GitHub
  Release with the built artifacts attached, and publishes `server.json`
  to the MCP Registry via `mcp-publisher`/GitHub OIDC.
- `README.md` badges: `mcp-name` HTML comment
  (`io.github.dfch/biz.dfch.specmgr`, matching `server.json`) plus
  TestPyPI/PyPI version, PyPI downloads, and MCP Registry badges.

### Changed

- Moved each CLI command into its own module under
  `src/biz/dfch/specmgr/commands/` (`version.py`, `mcp.py`), registered
  on the Typer `app` in `cli.py` via `app.command()(fn)`, mirroring the
  `commands/` package layout used by sibling projects (e.g.
  `biz-dfch-asdste100vocab`).
- Split `tools/adr/tools.py`'s 11 `@mcp.tool()` wrappers into one module
  per tool (`get_adr.py`, `create_adr.py`, `update_frontmatter.py`,
  `update_section.py`, `set_status.py`, `option_create.py`,
  `option_update.py`, `option_read.py`, `option_delete.py`,
  `option_list.py`, `validate_adr.py`), re-exported unchanged through
  `tools/adr/__init__.py`.
