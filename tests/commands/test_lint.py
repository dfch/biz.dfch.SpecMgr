# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Tests for the ``lint`` command (feat-218, Phase 110).

The command is the in-tree spec artifact parseability gate (REQ-001
through REQ-008): the model-level FULL parse of each document's own
domain, every unparseable document reported (file + error + the
per-type repair pointer), one summary per invocation, and the pinned
exit codes 0/1/2. These tests pin its CLI contract against temporary
directories only (the in-tree corpus is never mutated) plus the
static and drift pins that keep the command import-safe and derived:

* Task 110.100 -- path-layout inference, the ``--type`` override,
  ``--skip-unrecognized`` (skipped and counted, ``feat/<id>/README.md``
  always linted), and the exit-2 usage errors.
* Task 110.110 -- the negative pins (the feat-214-shape dated-bullet
  fixture built from the packaged feat template and a broken ``req``
  document) and the healthy fixtures (every whole-body domain's
  packaged ``get_<d>_example`` data, each first verified to parse with
  its own model-level parser), with the per-type repair pointer (the
  derived id -- lowercased for the UUID-shaped types, the folder name
  for feat -- and the id-less fallback).
* Task 110.120 -- environment behaviour: path mode independent of
  ``SPECMGR_*_DIR``, sweep mode honoring them, ``--dir`` overriding,
  the all-sweep finding zero documents exiting 2, a
  registered-but-empty ``--type`` domain exiting 0 with a 0-document
  summary, and a path run in which every path is skipped exiting 0
  with a 0-linted summary.
* Task 110.130 -- the drift pins: the runtime ``--type`` acceptance
  set equals the registry's ``ALL_DOMAINS`` (never a hand-listed
  set), ``commands/lint.py``'s module level carries no import of the
  registry or any tools package (AST pin plus a real import with
  ``mcp`` blocked, loading the module from its own file to bypass the
  package's ``__init__`` per Task 100.100's finding), and the
  canonical anchored hook file pattern (the one the pre-commit hook
  and the CI step share verbatim) matches one representative path
  per ``ALL_DOMAINS`` type and no non-artifact location; when the
  hook or the CI step is present, its pattern must equal that
  constant (the identity assertions run conditionally on the
  hook/step being present, so this module is green from Phase 110
  and becomes a hard pin automatically once Phases 120/130 land).
* Task 110.140 -- REQ-003 (full parses, never the ``DocCache``/
  ``list_<d>`` path: the feat-214 defect the dirty stage reports
  healthy is reported failed, and a cache patched to explode on any
  read/peek use cannot affect the command) and REQ-011 (no sweep
  invocation of the command in the hook, the CI workflow, or the
  test suite).
 * feat-245 Phase 120 (Tasks 120.100-120.120) -- the sharded layout
   gate (REQ-006/ACC-005): the valid sharded shape lints clean (EN and
   a table-closed variant), the four misplaced depths are layout
   violations (exit 2, the correct path named -- concrete for a uuid-
   carrying file name, shape-level otherwise -- the summary's own
   ``layout`` counter, never parsed, the ``--type`` override does not
   rescue, the violation outranks a parse failure), the no-table
   language dir is placement-valid (the existing no-table content
   error, exit 1), the non-domain-dir skip at every depth (pinned
   against the repo's real ``docs/archive/`` tree), and the
   ``_derive_id``/repair-pointer pins on sharded paths; the anchored
   artifact pattern constant is the open-depth form (every misplaced
   depth and the non-domain dirs selected, the identity pins against
   the pre-commit hook and the CI step unchanged); the three
   flat-seeded sweep tests are re-seeded to the sharded layout.
 * feat-245 Phase 150 (Task 150.155, user decision I1=B) -- the
   type/all sweep's all-language coverage for the thirteen sharded
   domains: a healthy EN doc + a healthy table-closed ``de/`` variant
   both lint (count 2, exit 0), a broken ``de/`` variant is a sweep
   parse failure (exit 1 -- the sweep is not language-blind), a
   single EN doc is counted exactly once (the union's dedup
   semantics, the 6e90d3de double-count defect class), and a
   misplaced flat variant directly inside a language dir stays
   invisible to the sweep (shard-only; the placement gate remains
   path mode's job).
 * feat-245 Phase 200 (Task 200.130, review cycle 6) -- the docs-anchor
   rule as a pure function (_anchor_rule): the table test, one row
   per layout (no chdir, no real .git), plus the CLI-level
   regression pins for E1 (a repo nested in the docs tree, a vendored
   repo), G1 (no repo, the working directory above the project), G2 (a
   nested project from the repo root) and the E2 case under a
   superproject.
 * feat-240-full-corpus-lint Phase 120 (Tasks 120.100-120.130) -- the
   feat-218 REQ-011 pin amended to two layers (YAML structure finds the
   two allowed places, the dev-gated ``lint-corpus`` CI job and the
   ``specmgr-corpus-sweep`` pre-push hook; the text scan covers
   everything else), its in-memory negative fixtures, the structural
   pins of the job, the concurrency settings and the pre-commit
   configuration, and exact-id lookups of the ``specmgr-lint`` hook.
"""

from __future__ import annotations

import ast
import contextlib
import dataclasses
import importlib
import importlib.util
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from typing import Any
from unittest import mock

import yaml
from click.testing import Result
from typer.testing import CliRunner

from biz.dfch.specmgr.cli import app
from biz.dfch.specmgr.feat.tools._cache import read_feat_dirty
from biz.dfch.specmgr.feat.tools._paths import FEAT_DIR_ENV_VAR
from biz.dfch.specmgr.general.models import ParseFailureResult
from biz.dfch.specmgr.general.models.heading_table import load_heading_table
from biz.dfch.specmgr.general.tools._doc_cache import DocCache
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._domains import (
    ALL_DOMAINS,
    FEAT,
    UUID_DOMAINS,
    WHOLE_BODY_DOMAINS,
    whole_body_domain,
)
from biz.dfch.specmgr.general.tools._language_guard import LANGUAGE_AWARE_DOMAINS
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.req.tools._cache import reset_req_cache
from biz.dfch.specmgr.req.tools.get_req import get_req
from tests import conftest
from tests._shell_lines import logical_line_spans, logical_lines

runner = CliRunner()

#: The repository root (this file lives at ``tests/commands/test_lint.py``).
_REPO_ROOT = Path(__file__).resolve().parents[2]

#: The lint command's own source file (the subject of the AST and
#: import-safety pins).
_LINT_PY = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr" / "commands" / "lint.py"

#: The canonical anchored in-tree artifact file pattern the pre-commit hook
#:(feat-218) and the CI pull-request step (feat-218) both use verbatim (one
#: shared pattern, the lint command's own derived type list deciding which
#: matched files are artifacts). feat-245 Phase 120 (REQ-006): the docs part
#: is an OPEN-DEPTH match under ``docs/<dir>/`` (any ``.md`` one or more
#: levels below) so the sharded valid shape AND every misplaced depth are
#: selected for the lint command's placement validator, and non-domain dirs
#: (``docs/archive/adr/x.md`` at depth >= 3, ``docs/api/x/y.md``) are
#: selected and then skipped by the command (exit 0, counted).
_HOOK_FILE_PATTERN = r"^(\.specmgr/feat/[^/]+/README\.md|docs/[^/]+/.+\.md|docs/svg/.+\.svg)$"

#: The command name and the two sweep flags, each built from parts so this
#: file's own source never carries a contiguous command-name-plus-flag line
#: that the REQ-011 scan (:class:`TestLintNoSweepOnCommitPath`) would flag.
_LINT_CMD = "specmgr " + "lint"
_SWEEP_FLAGS = ("--" + "all", "--" + "type")

#: The full-corpus sweep invocation (the command plus its ``--all`` flag), built from the parts above.
_SWEEP_INVOCATION = _LINT_CMD + " " + _SWEEP_FLAGS[0]

#: The two files the REQ-011 scan reads structurally for the allowed places, besides every
#: other workflow, every file under ``scripts/`` and every file under ``tests/``.
_PRE_COMMIT_CONFIG = _REPO_ROOT / ".pre-commit-config.yaml"
_CI_WORKFLOW = _REPO_ROOT / ".github" / "workflows" / "ci.yml"

#: The exact id of the feat-218 change-scoped pre-commit hook.
_LINT_HOOK_ID = "specmgr-lint"

#: feat-240-full-corpus-lint: the one pre-push hook that may run the sweep, the only stage it
#: may run at, and its exact entry (the dev-only, HEAD-only guard followed by the sweep).
_CORPUS_SWEEP_HOOK_ID = "specmgr-corpus-sweep"
_CORPUS_SWEEP_HOOK_STAGES = ["pre-push"]
_CORPUS_SWEEP_HOOK_ENTRY = "scripts/pre_push_dev_only.sh uv run --frozen --all-extras " + _SWEEP_INVOCATION

#: feat-240-full-corpus-lint: the one CI job that may run the sweep, the exact ``if:`` that admits
#: only a push to dev and a manual run, its timeout, and its exact sweep step.
_CORPUS_SWEEP_JOB_ID = "lint-corpus"
_CORPUS_SWEEP_JOB_IF = (
    "(github.event_name == 'push' && github.ref == 'refs/heads/dev') || github.event_name == 'workflow_dispatch'"
)
_CORPUS_SWEEP_JOB_TIMEOUT_MINUTES = 20
_CORPUS_SWEEP_CI_RUN = "uv run --frozen --all-extras --python 3.14.11 " + _SWEEP_INVOCATION

#: feat-240-full-corpus-lint (REQ-011 of this feature): the CI concurrency settings. The group
#: carries ``github.event_name``, so a pull-request run and a push run of the same ref never share
#: a group. Every run on dev has a group of its own (``github.run_id`` in place of the ref, Phase
#: 150 E1): GitHub keeps at most one running and one pending run per group and cancels an older
#: pending run whatever ``cancel-in-progress`` says, so a run on dev alone in its group is never
#: cancelled by a newer one.
_CI_CONCURRENCY_GROUP = (
    "${{ github.workflow }}-${{ github.event_name }}-"
    "${{ github.ref == 'refs/heads/dev' && github.run_id || github.ref }}"
)
_CI_CANCEL_IN_PROGRESS = "${{ github.ref != 'refs/heads/dev' }}"


def _line_carries_sweep_flag(line: str) -> bool:
    """True when a sweep flag occurs on ``line`` as a STANDALONE flag token.

    Word-boundary match, not substring (Phase 130 fix): the CI step's
    mandated invocation line carries ``--all-extras`` (mandatory for the
    mcp extra) directly next to the command name, and a substring scan
    would flag it as a sweep invocation -- the false positive this pin
    exists for. A standalone ``--all`` or ``--type`` (not followed by
    ``-`` or a word character) still counts.
    """
    return any(re.search(flag + r"(?![\w-])", line) for flag in _SWEEP_FLAGS)


def _yaml_mapping_value(node: yaml.Node | None, key: str) -> yaml.Node | None:
    """The value node of ``key`` in the YAML mapping ``node``, or ``None`` (no mapping, no such key)."""
    if not isinstance(node, yaml.MappingNode):
        return None
    for key_node, value_node in node.value:
        if isinstance(key_node, yaml.ScalarNode) and key_node.value == key:
            return value_node
    return None


def _yaml_sequence_items(node: yaml.Node | None) -> list[yaml.Node]:
    """The item nodes of the YAML sequence ``node``, or ``[]`` when it is no sequence."""
    result: list[yaml.Node] = list(node.value) if isinstance(node, yaml.SequenceNode) else []
    return result


def _yaml_scalar(node: yaml.Node | None) -> str | None:
    """The text of the YAML scalar ``node``, or ``None`` when it is no scalar."""
    result = node.value if isinstance(node, yaml.ScalarNode) else None
    return result


def _allowed_hook_sweep_nodes(text: str) -> list[yaml.Node]:
    """The ``entry`` scalar of every hook in a ``.pre-commit-config.yaml`` text whose ``id`` is
    exactly ``specmgr-corpus-sweep`` and whose ``stages`` is exactly ``[pre-push]`` -- the one
    place of that file where the sweep may appear (feat-240-full-corpus-lint, layer 1 of the
    amended REQ-011 pin). A hook of that id at any other stage, or without ``stages`` (which
    ``default_stages`` turns into the pre-commit stage), contributes nothing."""
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    result: list[yaml.Node] = []
    for repo in _yaml_sequence_items(_yaml_mapping_value(root, "repos")):
        for hook in _yaml_sequence_items(_yaml_mapping_value(repo, "hooks")):
            if _yaml_scalar(_yaml_mapping_value(hook, "id")) != _CORPUS_SWEEP_HOOK_ID:
                continue
            stages = [_yaml_scalar(item) for item in _yaml_sequence_items(_yaml_mapping_value(hook, "stages"))]
            if stages != _CORPUS_SWEEP_HOOK_STAGES:
                continue
            entry = _yaml_mapping_value(hook, "entry")
            if entry is not None:
                result.append(entry)
    return result


def _allowed_ci_sweep_nodes(text: str) -> list[yaml.Node]:
    """The ``run`` scalar of every step of the ``lint-corpus`` job in a CI workflow text, when
    that job's ``if:`` is exactly the dev-push/manual-run condition -- the one place of that
    file where the sweep may appear (feat-240-full-corpus-lint, layer 1 of the amended REQ-011
    pin). The job under any other condition contributes nothing."""
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    job = _yaml_mapping_value(_yaml_mapping_value(root, "jobs"), _CORPUS_SWEEP_JOB_ID)
    result: list[yaml.Node] = []
    if _yaml_scalar(_yaml_mapping_value(job, "if")) != _CORPUS_SWEEP_JOB_IF:
        return result
    for step in _yaml_sequence_items(_yaml_mapping_value(job, "steps")):
        run = _yaml_mapping_value(step, "run")
        if run is not None:
            result.append(run)
    return result


def _inside_allowed_node(node: yaml.Node, first: int, last: int, lines: list[str]) -> bool:
    """True when the logical line spanning the 1-based physical lines ``first``..``last`` lies
    inside the YAML scalar ``node``, and the text of those lines outside the scalar (its key
    before it, a trailing comment after it) carries no lint command."""
    node_first = node.start_mark.line + 1
    # a block scalar ends at column 0 of the line after its content
    node_last = node.end_mark.line + (1 if node.end_mark.column > 0 else 0)
    if not (node_first <= first and last <= node_last):
        return False
    outside = ""
    if first == node_first:
        outside += lines[first - 1][: node.start_mark.column]
    if last == node.end_mark.line + 1:
        outside += lines[last - 1][node.end_mark.column :]
    result = _LINT_CMD not in outside
    return result


def _sweep_violations(label: str, text: str, allowed: list[yaml.Node]) -> list[str]:
    """Every logical line of ``text`` that carries a sweep invocation of the lint command
    outside the ``allowed`` YAML scalars, as ``{label}:{line}: {text}`` (layer 2 of the amended
    REQ-011 pin: the continuation-aware, word-boundary text scan over the raw text, comments
    included, so a comment that quotes the sweep command is a violation too)."""
    lines = text.splitlines()
    result: list[str] = []
    for first, last, logical in logical_line_spans(text):
        if _LINT_CMD not in logical or not _line_carries_sweep_flag(logical):
            continue
        if any(_inside_allowed_node(node, first, last, lines) for node in allowed):
            continue
        result.append(f"{label}:{first}: {logical.strip()}")
    return result


def _yaml_position(node: yaml.Node) -> tuple[int, int]:
    """The start of ``node`` in its text (0-based line and column): the identity of a node across
    two compositions of the same text (each ``yaml.compose`` builds new node objects)."""
    result = (node.start_mark.line, node.start_mark.column)
    return result


def _carries_sweep(text: str) -> bool:
    """True when one logical line of ``text`` (:func:`logical_line_spans`) carries the lint command
    and a standalone sweep flag."""
    result = any(
        _LINT_CMD in logical and _line_carries_sweep_flag(logical) for _, _, logical in logical_line_spans(text)
    )
    return result


def _hook_sweep_violations(label: str, text: str) -> list[str]:
    """Every hook of a ``.pre-commit-config.yaml`` text whose ``entry`` and ``args``, joined into
    the one command pre-commit runs, carry a sweep invocation, except the allowed corpus-sweep
    hook (:func:`_allowed_hook_sweep_nodes`) -- the YAML-level layer of the amended REQ-011 pin
    (feat-240-full-corpus-lint Phase 150 G2). It catches a sweep the text scan cannot see on one
    line: the command in ``entry`` and the flag in ``args`` (``args: [--all]``), or an ``entry``
    folded over several lines. Reported as ``{label}:{line}: hook {id}: {command}``."""
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    allowed = {_yaml_position(node) for node in _allowed_hook_sweep_nodes(text)}
    result: list[str] = []
    for repo in _yaml_sequence_items(_yaml_mapping_value(root, "repos")):
        for hook in _yaml_sequence_items(_yaml_mapping_value(repo, "hooks")):
            entry = _yaml_mapping_value(hook, "entry")
            if entry is not None and _yaml_position(entry) in allowed:
                continue
            args = [_yaml_scalar(item) or "" for item in _yaml_sequence_items(_yaml_mapping_value(hook, "args"))]
            command = " ".join([_yaml_scalar(entry) or "", *args]).replace("\n", " ")
            if _carries_sweep(command):
                hook_id = _yaml_scalar(_yaml_mapping_value(hook, "id"))
                result.append(f"{label}:{hook.start_mark.line + 1}: hook {hook_id}: {command.strip()}")
    return result


def _workflow_sweep_violations(label: str, text: str, allowed: list[yaml.Node]) -> list[str]:
    """Every step of a GitHub workflow text whose parsed ``run`` value carries a sweep invocation
    on one logical line, except the ``allowed`` YAML scalars -- the YAML-level layer of the
    amended REQ-011 pin (feat-240-full-corpus-lint Phase 150 G2). The parsed value is what the
    shell runs: a folded block scalar (``run: >``) arrives with its lines joined, so a command on
    one physical line and its flag on the next is caught; a literal block (``run: |``) keeps its
    lines, which are separate shell commands, and is folded only at backslash continuations.
    Reported as ``{label}:{line}: job {id}: {run}``."""
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    positions = {_yaml_position(node) for node in allowed}
    result: list[str] = []
    jobs = _yaml_mapping_value(root, "jobs")
    for job_key, job in jobs.value if isinstance(jobs, yaml.MappingNode) else []:
        for step in _yaml_sequence_items(_yaml_mapping_value(job, "steps")):
            run = _yaml_mapping_value(step, "run")
            if run is None or _yaml_position(run) in positions:
                continue
            if _carries_sweep(_yaml_scalar(run) or ""):
                result.append(
                    f"{label}:{run.start_mark.line + 1}: job {job_key.value}: {(_yaml_scalar(run) or '').strip()}"
                )
    return result


def _sweep_scan_targets() -> list[tuple[Path, str]]:
    """The files the amended REQ-011 pin scans as text, each with its kind: ``pre-commit`` (the
    hook config), ``workflow`` (every ``.github/workflows/*.yml``/``*.yaml``; only ``ci.yml`` has an
    allowed place), and ``plain`` (every file under ``scripts/`` and under ``tests/``, where
    nothing is allowed). The ``__pycache__`` bytecode caches are excluded (a binary "line" of a
    .pyc conflates unrelated source lines' constants, e.g. a docstring naming the command with a
    different line's flag tuple -- false positives, not invocations), and so is the frozen
    parse-performance corpus of feat-286 (verbatim, never-executed copies of specmgr documents
    whose prose may quote a sweep command, immutable by design, pinned by
    tests/test_parse_perf_corpus.py). Phase 150 G2 added the other workflows and ``scripts/``."""
    workflows = _REPO_ROOT / ".github" / "workflows"
    parse_perf_corpus = _REPO_ROOT / "tests" / "fixtures" / "parse-perf"
    result: list[tuple[Path, str]] = [(_PRE_COMMIT_CONFIG, "pre-commit")]
    result += [(path, "workflow") for path in sorted([*workflows.glob("*.yml"), *workflows.glob("*.yaml")])]
    for directory in (_REPO_ROOT / "scripts", _REPO_ROOT / "tests"):
        result += [
            (path, "plain")
            for path in sorted(directory.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts and not path.is_relative_to(parse_perf_corpus)
        ]
    return result


def _repo_sweep_violations() -> list[str]:
    """Both layers of the amended REQ-011 pin over :func:`_sweep_scan_targets`: the text scan
    (:func:`_sweep_violations`) over every file, and the YAML-level checks
    (:func:`_hook_sweep_violations`, :func:`_workflow_sweep_violations`) over the hook config and
    every workflow."""
    result: list[str] = []
    for path, kind in _sweep_scan_targets():
        label = str(path.relative_to(_REPO_ROOT))
        text = path.read_text(encoding="utf-8", errors="replace")
        if kind == "pre-commit":
            result += _sweep_violations(label, text, _allowed_hook_sweep_nodes(text))
            result += _hook_sweep_violations(label, text)
        elif kind == "workflow":
            allowed = _allowed_ci_sweep_nodes(text) if path == _CI_WORKFLOW else []
            result += _sweep_violations(label, text, allowed)
            result += _workflow_sweep_violations(label, text, allowed)
        else:
            result += _sweep_violations(label, text, [])
    return result


def _healthy_whole_body_text(doc_type: str) -> str:
    """One healthy document of the whole-body domain ``doc_type``.

    The packaged ``get_<d>_example`` data (the exact file the domain's own
    ``get_<d>_example`` tool reads), verified to parse with the domain's own
    model-level parser before it is handed to a test (the plan: "each first
    verified to parse").
    """
    domain = whole_body_domain(doc_type)
    text = read_packaged_text(doc_type, "example", domain.suffix.removeprefix("."))
    domain.parse_text(text)
    return text


def _feat214_shaped_text() -> str:
    """The feat-214 failure shape: the packaged feat template (itself valid)
    with its one ``Decisions Made`` H4 date entry authored as a dated BULLET
    line, which the schema's H4 date-entry form rejects (a body-level defect
    the dirty stage never sees)."""
    template = read_packaged_text(FEAT, "template")
    whole_body_domain(FEAT).parse_text(template)
    broken = template.replace(
        "#### 2025-06-14 19:22:53.667Z - Placeholder decision",
        "- 2025-06-14 19:22:53.667Z - Placeholder decision",
        1,
    )
    assert broken != template
    return broken


def _broken_req_text() -> str:
    """A ``req`` document broken at the body level: the packaged example with
    its mandatory ``## Characteristics`` heading renamed, which the
    model-level parser rejects."""
    text = read_packaged_text("req", "example")
    broken = text.replace("## Characteristics", "## Bogus", 1)
    assert broken != text
    return broken


def _variant_text(doc_type: str, language: str) -> str:
    """The table-closed ``language`` variant of the packaged healthy document: every fixed-text
    heading translated via the packaged ``<language>.json`` table's reverse direction
    (fence-aware -- the same helper shape ``tests/general/tools/test_i18n_all_domains.py``
    uses). Data-carrying headings hold no table entry and stay byte-identical; prose and
    frontmatter are never touched (REQ-010)."""
    reverse = {canonical: translated for translated, canonical in load_heading_table(language).items()}
    pattern = re.compile(r"^(#{1,6}) (.*)$")
    out: list[str] = []
    in_fence = False
    for line in _healthy_whole_body_text(doc_type).split("\n"):
        if re.match(r"^(```|~~~)", line):
            in_fence = not in_fence
        match = pattern.match(line)
        if match and not in_fence and match.group(2) in reverse:
            out.append(f"{match.group(1)} {reverse[match.group(2)]}")
        else:
            out.append(line)
    return "\n".join(out)


def _de_variant_text(doc_type: str) -> str:
    """The table-closed ``de`` variant of the packaged healthy document (see ``_variant_text``)."""
    return _variant_text(doc_type, "de")


def _lint_hooks(text: str) -> list[dict[str, Any]]:
    """Every hook of a ``.pre-commit-config.yaml`` text whose ``id`` is EXACTLY ``specmgr-lint``.

    feat-240-full-corpus-lint Task 120.130: an exact-id match over the loaded YAML (the
    ``tests/test_parse_perf_corpus.py`` precedent), never a line-prefix match, so a later hook
    whose id merely starts with ``specmgr-lint`` cannot be mistaken for it.
    """
    config = yaml.safe_load(text)
    result = [
        hook for repo in config.get("repos", []) for hook in repo.get("hooks", []) if hook.get("id") == _LINT_HOOK_ID
    ]
    return result


def _hook_files_pattern(text: str) -> str | None:
    """The spec ``files:`` pattern of the ``specmgr-lint`` hook in a
    ``.pre-commit-config.yaml`` text, or ``None`` when no such hook is present.

    An empty string means the hook IS present but carries no ``files:`` key
    (a defect the caller must fail on). The hook is found by its exact id
    (:func:`_lint_hooks`); more than one such hook is a defect too.
    """
    hooks = _lint_hooks(text)
    if not hooks:
        return None
    assert len(hooks) == 1, f"more than one {_LINT_HOOK_ID!r} hook: {hooks}"
    result = str(hooks[0].get("files", ""))
    return result


class _LintTestBase(unittest.TestCase):
    """Shared setup: one per-test temporary directory (the in-tree corpus is never mutated)."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def _write(self, rel_path: str, text: str) -> Path:
        path = self.tmp / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _invoke(self, *args: str) -> Result:
        result = runner.invoke(app, ["lint", *args])
        return result


class TestLintPathInference(_LintTestBase):
    """Task 110.100: the per-path type inference from the layout alone, the ``--type`` override
    (which also rescues a nonstandard layout), and ``--skip-unrecognized`` (skipped and counted,
    never changing the exit code of an otherwise healthy run)."""

    def test_containing_directory_named_after_a_type_is_inferred(self):
        path = self._write("req/healthy.md", _healthy_whole_body_text("req"))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0", result.stdout)

    def test_feat_folder_shape_is_inferred(self):
        text = _healthy_whole_body_text(FEAT)
        doc_id = whole_body_domain(FEAT).parse_text(text).frontmatter.id
        path = self._write(f"feat/{doc_id}/README.md", text)

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0", result.stdout)

    def test_type_option_overrides_inference(self):
        path = self._write("elsewhere/foo.md", _healthy_whole_body_text("req"))

        result = self._invoke(str(path), "--type", "req")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0", result.stdout)

    def test_unrecognized_layout_is_a_usage_error(self):
        path = self._write("elsewhere/foo.md", "anything")

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("unrecognized layout", result.output)

    def test_unrecognized_layout_is_skipped_and_counted_with_flag(self):
        path = self._write("elsewhere/foo.md", "anything")

        result = self._invoke(str(path), "--skip-unrecognized")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=0 failed=0 skipped=1", result.stdout)

    def test_skip_flag_does_not_change_exit_code_for_a_healthy_run(self):
        healthy = self._write("req/healthy.md", _healthy_whole_body_text("req"))
        unknown = self._write("elsewhere/foo.md", "anything")

        result = self._invoke(str(healthy), str(unknown), "--skip-unrecognized")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=1", result.stdout)


class TestLintUsageErrors(_LintTestBase):
    """Task 110.100 / REQ-008: the exit-2 usage and resolution errors (reported to stderr with
    the ``error: `` prefix, before any parsing)."""

    def test_no_paths_and_no_sweep_flag_exits_2(self):
        result = self._invoke()

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("error: ", result.output)

    def test_explicit_paths_combined_with_all_flag_exits_2(self):
        path = self._write("req/healthy.md", _healthy_whole_body_text("req"))

        result = self._invoke(str(path), "--all")

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("explicit paths cannot be combined with --all", result.output)

    def test_type_flag_combined_with_all_flag_exits_2(self):
        result = self._invoke("--type", "req", "--all")

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("cannot be combined", result.output)

    def test_dir_without_type_exits_2(self):
        result = self._invoke("--dir", str(self.tmp))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("--dir is only valid together with --type", result.output)

    def test_dir_combined_with_all_flag_exits_2(self):
        """Phase 160 (G3): ``--dir`` combined with ``--all`` is the same shape error as
        ``--dir`` alone (the guard is on ``dir is not None and type is None`` -- ``--all``
        is a sweep flag, not a type), so it exits 2 with the ``--dir is only valid
        together with --type`` message."""
        result = self._invoke("--dir", str(self.tmp), "--all")

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("--dir is only valid together with --type", result.output)

    def test_dir_combined_with_paths_and_type_exits_2(self):
        """Phase 170 (G1): ``--dir`` is valid in sweep mode only (``--type`` WITHOUT explicit
        paths); combined with explicit paths and ``--type`` it was silently ignored before --
        now a usage error, and no file is linted."""
        path = self._write("req/broken.md", _broken_req_text())

        result = self._invoke(str(path), "--type", "req", "--dir", str(self.tmp))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("--dir cannot be combined with explicit paths", result.output)
        self.assertNotIn("summary:", result.output)
        self.assertNotIn(str(path), result.stdout)

    def test_missing_path_exits_2(self):
        result = self._invoke(str(self.tmp / "req" / "nope.md"))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("no such file", result.output)

    def test_unreadable_path_is_a_usage_error(self):
        """A user-named path that exists but cannot be read is REQ-008's exit-2 ``unreadable or
        missing path`` case (in contrast to a sweep-enumerated unreadable file: that is a
        per-file parse failure, exit 1 -- pinned in :class:`TestLintReadFailures`)."""
        path = self._write("req/healthy.md", _healthy_whole_body_text("req"))
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, 0o644)

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("unreadable", result.output)


class TestLintFeat214Shape(_LintTestBase):
    """Task 110.110 / ACC-001: the feat-214 failure shape -- a Decisions Made entry authored as a
    dated bullet line -- fails the gate with the file named, a recognizable error fragment, the
    summary, and the feat repair pointer whose id is the folder name."""

    FEAT_ID = "feat-214-shape"

    def test_dated_bullet_decisions_entry_fails_with_file_error_and_pointer(self):
        path = self._write(f"feat/{self.FEAT_ID}/README.md", _feat214_shaped_text())

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(path), result.stdout)
        self.assertIn("DecisionsMade", result.stdout)
        self.assertIn("expected list[DecisionEntry]", result.stdout)
        self.assertIn(f"repair via: /repair {FEAT} {self.FEAT_ID}", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0", result.stdout)


class TestLintWholeBodyFailure(_LintTestBase):
    """Task 110.110 / ACC-002: one other whole-body domain (``req``) broken at the body level
    fails with the file named and a recognizable error fragment; the repair pointer pins the id
    derivation -- the file-name UUID printed lowercased (a mixed-case file name), and the
    ``/repair {type}`` fallback when no id can be derived from the path."""

    def test_broken_req_fails_with_lowercased_uuid_pointer(self):
        example_text = read_packaged_text("req", "example")
        doc_id = whole_body_domain("req").parse_text(example_text).frontmatter.id
        broken = example_text.replace("## Characteristics", "## Bogus", 1)
        assert broken != example_text
        path = self._write(f"req/{doc_id.upper()}.md", broken)

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(path), result.stdout)
        self.assertIn("Requirement > Characteristics", result.stdout)
        self.assertIn(f"repair via: /repair req {doc_id}", result.stdout)
        self.assertNotIn(f"repair via: /repair req {doc_id.upper()}", result.stdout)

    def test_broken_doc_without_uuid_in_name_gets_fallback_pointer(self):
        path = self._write("req/broken-no-uuid.md", _broken_req_text())

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(path), result.stdout)
        self.assertIn("\n  repair via: /repair req\n", result.stdout)


class TestLintNewerSchemaVersion(_LintTestBase):
    """feat-326 ACC-012 (REQ-014): a document written with a newer schema version stays a failed document (exit 1),
    and its ``/repair`` pointer follows the ``upgrade SpecMgr`` line (Phase 190, I3) -- detected structurally (the
    ``SchemaVersionNewerError`` of the version validator), so a version from the schema history (or a body error)
    keeps the ``/repair`` pointer."""

    _UPGRADE = (
        "\n  upgrade SpecMgr: written with a newer schema version; /repair only if the version was raised by hand\n"
    )

    def _versioned(self, doc_type: str, version: str) -> tuple[str, str]:
        text = _healthy_whole_body_text(doc_type)
        doc_id = whole_body_domain(doc_type).parse_text(text).frontmatter.id
        current = whole_body_domain(doc_type).parse_text(text).frontmatter.version
        broken = text.replace(f"version: {current}", f"version: {version}", 1)
        assert broken != text, doc_type
        return broken, doc_id

    def test_newer_minor_and_major_get_the_upgrade_line(self):
        for doc_type, version in (("req", "1.4.0"), ("req", "2.0.0"), ("uc", "2.7.0"), ("svg", "1.9.0")):
            with self.subTest(doc_type=doc_type, version=version):
                text, doc_id = self._versioned(doc_type, version)
                suffix = whole_body_domain(doc_type).suffix
                path = self._write(f"{doc_type}/{doc_id}-newer-{version}{suffix}", text)

                result = self._invoke(str(path))

                self.assertEqual(result.exit_code, 1, result.output)
                self.assertIn("written with a newer schema version", result.stdout)
                self._assert_upgrade_then_pointer(result.stdout, doc_type, doc_id)
                self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)

    def _assert_upgrade_then_pointer(self, stdout: str, doc_type: str, doc_id: str) -> None:
        """The ``upgrade SpecMgr`` line, directly followed by the ``/repair`` pointer (Phase 190, I3)."""
        # an id that is no canonical UUID (the packaged ``uc`` example's) gives the id-less pointer
        pointer = f"/repair {doc_type} {doc_id}" if re.fullmatch(r"[0-9a-f-]{36}", doc_id) else f"/repair {doc_type}"
        self.assertIn(f"{self._UPGRADE}  repair via: {pointer}\n", stdout)
        self.assertEqual(stdout.count("upgrade SpecMgr:"), 1, stdout)

    def test_warm_caches_keep_the_upgrade_line(self):
        """Phase 190 (G4): the newer case is still recognised with every cache warm -- the document's failure
        already in its domain's read cache (``get_req`` first), and a first lint run in the same process."""
        text, doc_id = self._versioned("req", "1.4.0")
        path = self._write(f"docs/req/en/{doc_id[:2]}/{doc_id}-newer.md", text)
        reset_req_cache()
        self.addCleanup(reset_req_cache)
        with mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: str(self.tmp / "docs")}):
            cached = get_req(doc_id)
            self.assertIsInstance(cached, ParseFailureResult)
            self.assertIsInstance(get_req(doc_id), ParseFailureResult)  # served from the cache
            for run in ("first", "warm"):
                with self.subTest(run=run):
                    result = self._invoke(str(path))

                    self.assertEqual(result.exit_code, 1, result.output)
                    self._assert_upgrade_then_pointer(result.stdout, "req", doc_id)
                    self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)

    def test_history_signature_keeps_the_repair_pointer(self):
        text, doc_id = self._versioned("req", "1.0.1")
        path = self._write(f"req/{doc_id}-unlisted.md", text)

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("not a version in the schema history", result.stdout)
        self.assertIn(f"repair via: /repair req {doc_id}", result.stdout)
        self.assertNotIn("upgrade SpecMgr:", result.stdout)

    def test_mixed_run_reports_each_failure_with_its_own_line(self):
        newer, newer_id = self._versioned("req", "1.4.0")
        newer_path = self._write(f"req/{newer_id}-newer.md", newer)
        broken_path = self._write("req/broken-no-uuid.md", _broken_req_text())

        result = self._invoke(str(newer_path), str(broken_path))

        self.assertEqual(result.exit_code, 1, result.output)
        self._assert_upgrade_then_pointer(result.stdout, "req", newer_id)
        self.assertIn("\n  repair via: /repair req\n", result.stdout)
        self.assertIn("summary: linted=2 failed=2 skipped=0 layout=0", result.stdout)


class TestLintMultiFailureReporting(_LintTestBase):
    """Phase 160 (G1) / REQ-001: EVERY unparseable document is reported, not just the first.
    One invocation over two broken fixtures (a feat-214-shape feature README and a
    body-level broken ``req``) names BOTH files with both their errors and both repair
    pointers, and the summary counts ``failed=2`` -- a regression that stopped reporting
    after the first failure would fail this pin while passing every single-failure test
    in the module (whose summaries all carry ``failed`` of 0 or 1)."""

    def test_two_broken_documents_in_one_run_are_both_reported(self):
        feat_path = self._write("feat/feat-multi-failure/README.md", _feat214_shaped_text())
        req_path = self._write("req/broken-req.md", _broken_req_text())

        result = self._invoke(str(feat_path), str(req_path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(feat_path), result.stdout)
        self.assertIn(str(req_path), result.stdout)
        self.assertIn("DecisionsMade", result.stdout)
        self.assertIn("Requirement > Characteristics", result.stdout)
        self.assertIn("repair via: /repair feat feat-multi-failure", result.stdout)
        self.assertIn("\n  repair via: /repair req\n", result.stdout)
        self.assertIn("summary: linted=2 failed=2 skipped=0", result.stdout)

    def test_report_order_is_decode_failures_first_then_parse_failures(self):
        """Phase 170 (I2, accepted): decode failures (path mode) print before parse failures in
        encounter order, regardless of the command-line argument order."""
        parse_path = self._write("req/broken-req.md", _broken_req_text())
        decode_path = self.tmp / "req" / "bad-encoding.md"
        decode_path.write_bytes(b"\xff\xfe this is not valid utf-8 \x00\x01")

        result = self._invoke(str(parse_path), str(decode_path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(parse_path), result.stdout)
        self.assertIn(str(decode_path), result.stdout)
        self.assertLess(result.stdout.index(str(decode_path)), result.stdout.index(str(parse_path)))
        self.assertIn("summary: linted=2 failed=2 skipped=0", result.stdout)


class TestLintHealthyFixtures(_LintTestBase):
    """Task 110.110 / ACC-002: the healthy fixtures -- every whole-body domain's packaged
    ``get_<d>_example`` data (each first verified to parse with its own model-level parser, and
    written under a layout the command infers from the path alone) -- each exits 0."""

    def test_every_whole_body_example_lints_clean(self):
        # feat-275-svg Phase 160: every registered domain, ``svg`` included (its ``.svg`` example).
        for doc_type in WHOLE_BODY_DOMAINS:
            with self.subTest(domain=doc_type):
                text = _healthy_whole_body_text(doc_type)
                doc_id = whole_body_domain(doc_type).parse_text(text).frontmatter.id
                if doc_type == FEAT:
                    path = self._write(f"feat/{doc_id}/README.md", text)
                else:
                    path = self._write(f"{doc_type}/{doc_id}{whole_body_domain(doc_type).suffix}", text)

                result = self._invoke(str(path))

                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("summary: linted=1 failed=0 skipped=0", result.stdout)


class TestLintReadFailures(_LintTestBase):
    """Task 110.110 (negative pins, REQ-008): a user-named path that exists but fails to decode
    is a per-file parse FAILURE (exit 1, counted in ``linted`` -- Phase 100's decision (3)), a
    sweep-enumerated file that fails to read is a per-file parse failure too (exit 1, in contrast
    to the user-named unreadable path's exit 2) -- with the two sweep read-failure channels
    split (Phase 160, I3): an ``OSError`` prints ``unreadable: ...`` and a
    ``UnicodeDecodeError`` prints ``not valid utf-8: ...``, the same text path mode uses, and a
    feat-typed document whose path is not the ``feat/<id>/README.md`` folder shape gets the
    id-less ``/repair feat`` fallback pointer."""

    def test_decode_failure_is_a_lint_failure_counted_as_linted(self):
        path = self.tmp / "req" / "bad-encoding.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\xff\xfe this is not valid utf-8 \x00\x01")

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(path), result.stdout)
        self.assertIn("not valid utf-8", result.stdout)
        self.assertIn("\n  repair via: /repair req\n", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0", result.stdout)

    def test_sweep_enumerated_unreadable_file_is_a_lint_failure(self):
        """feat-245 Phase 120: re-seeded to the sharded layout (the sweep's own
        ``iter_doc_paths`` yields ``<base>/*/*.md`` of the registered ``en/``
        base dir, so a flat ``docsroot/req/`` seed is invisible to it)."""
        docs_root = self.tmp / "docsroot"
        file_path = docs_root / "req" / "en" / "00" / "unreadable.md"
        file_path.parent.mkdir(parents=True)
        file_path.write_text(_broken_req_text(), encoding="utf-8")
        os.chmod(file_path, 0)
        self.addCleanup(os.chmod, file_path, 0o644)

        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(docs_root)}):
            result = self._invoke("--type", "req")

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(file_path), result.stdout)
        self.assertIn("unreadable:", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0", result.stdout)

    def test_sweep_enumerated_invalid_utf8_file_is_a_lint_failure(self):
        """Phase 160 (I3): the same decode failure in SWEEP mode prints the same
        ``not valid utf-8`` text path mode does (before the split, sweep printed
        ``unreadable: ...`` for a ``UnicodeDecodeError`` -- asymmetric).
        feat-245 Phase 120: re-seeded to the sharded layout (see the sibling
        unreadable test)."""
        docs_root = self.tmp / "docsroot"
        file_path = docs_root / "req" / "en" / "00" / "bad-encoding.md"
        file_path.parent.mkdir(parents=True)
        file_path.write_bytes(b"\xff\xfe this is not valid utf-8 \x00\x01")

        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(docs_root)}):
            result = self._invoke("--type", "req")

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(file_path), result.stdout)
        self.assertIn("not valid utf-8", result.stdout)
        self.assertNotIn("unreadable:", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0", result.stdout)

    def test_feat_typed_non_folder_shape_path_gets_fallback_pointer(self):
        path = self._write("elsewhere/not-a-folder-shape.md", _feat214_shaped_text())

        result = self._invoke(str(path), "--type", FEAT)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(path), result.stdout)
        self.assertIn("\n  repair via: /repair feat\n", result.stdout)


class TestLintEnvVars(_LintTestBase):
    """Task 110.120 / ACC-004, ACC-010, ACC-016: path mode is independent of every
    ``SPECMGR_*_DIR`` variable, sweep mode honors them, ``--dir`` overrides, the all-sweep
    finding zero documents in total exits 2 (a registered-but-empty ``--type`` domain exits 0
    with a 0-document summary), and a path run in which every path is skipped exits 0 with a
    0-linted summary."""

    def _empty_env(self) -> dict[str, str]:
        return {
            DOCS_DIR_ENV_VAR: str(self.tmp / "empty-docs"),
            FEAT_DIR_ENV_VAR: str(self.tmp / "empty-feat"),
        }

    def test_path_mode_is_unaffected_by_env_vars(self):
        path = self._write("req/healthy.md", _healthy_whole_body_text("req"))

        with mock.patch.dict(os.environ, self._empty_env()):
            result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0", result.stdout)

    def test_sweep_mode_honors_env_vars(self):
        for doc_type, env_var in ((FEAT, FEAT_DIR_ENV_VAR), ("req", DOCS_DIR_ENV_VAR)):
            with self.subTest(domain=doc_type):
                with mock.patch.dict(os.environ, {env_var: str(self.tmp / "empty")}):
                    result = self._invoke("--type", doc_type)

                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("summary: linted=0 failed=0 skipped=0", result.stdout)

    def test_dir_overrides_env_var(self):
        """feat-245 Phase 120: the ``--dir`` override seeds the sharded shape (one
        shard dir level below the swept base -- ``iter_doc_paths``' own
        ``<base>/*/*.md`` listing)."""
        example_text = read_packaged_text("req", "example")
        doc_id = whole_body_domain("req").parse_text(example_text).frontmatter.id
        sweep_dir = self.tmp / "sweep"
        (sweep_dir / doc_id[:2]).mkdir(parents=True)
        (sweep_dir / doc_id[:2] / f"{doc_id}.md").write_text(example_text, encoding="utf-8")

        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "empty-docs")}):
            result = self._invoke("--type", "req", "--dir", str(sweep_dir))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0", result.stdout)

    def test_all_with_zero_documents_exits_2(self):
        with mock.patch.dict(os.environ, self._empty_env()):
            result = self._invoke("--all")

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("zero documents", result.output)

    def test_type_uc_with_no_documents_exits_0(self):
        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "empty-docs")}):
            result = self._invoke("--type", "uc")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=0 failed=0 skipped=0", result.stdout)

    def test_every_path_skipped_exits_0_with_zero_linted(self):
        skipped = self._write("elsewhere/foo.md", "anything")

        result = self._invoke(str(skipped), "--skip-unrecognized")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=0 failed=0 skipped=1", result.stdout)


class TestLintShardedPlacement(_LintTestBase):
    """feat-245 Phase 120 (Task 120.100/120.120) / REQ-006 / ACC-005: the sharded layout
    recognition and the placement validator. The one valid file shape
    ``docs/<type>/<lang>/<2-hex>/<file>.md`` lints clean (a valid EN shard and a valid
    table-closed variant shard); every misplaced depth is a layout violation -- its own
    result class, never a usage error and never a content-parse failure: exit 2, the
    defect and the correct path named (concrete when the file name carries a canonical
    uuid, shape-level otherwise), the move instruction (``git mv``), the summary's own
    ``layout`` counter, never parsed; a no-table language dir stays placement-valid and
    takes the existing no-table content error (exit 1); the ``--type`` override never
    rescues a misplaced file; and a layout violation outranks a parse failure in the
    same run."""

    DOC_TYPE = "req"

    def _doc_id(self) -> str:
        return whole_body_domain(self.DOC_TYPE).parse_text(read_packaged_text(self.DOC_TYPE, "example")).frontmatter.id

    def _assert_violation(self, rel_path: str, kind: str, correct_path: str) -> None:
        path = self._write(rel_path, _healthy_whole_body_text(self.DOC_TYPE))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(f"layout violation: {kind}; correct path: {correct_path}", result.stdout)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)

    def test_valid_en_shard_lints_clean(self):
        doc_id = self._doc_id()
        path = self._write(
            f"docs/{self.DOC_TYPE}/en/{doc_id[:2]}/{doc_id}-sharded.md", _healthy_whole_body_text(self.DOC_TYPE)
        )

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_valid_variant_shard_lints_clean(self):
        """The table-closed ``de`` variant in its own sharded placement parses through the
        de heading table (the path-derived language) and lints clean."""
        doc_id = self._doc_id()
        path = self._write(f"docs/{self.DOC_TYPE}/de/{doc_id[:2]}/{doc_id}-sharded.md", _de_variant_text(self.DOC_TYPE))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_missing_language_dir_is_a_layout_violation(self):
        self._assert_violation(
            f"docs/{self.DOC_TYPE}/foo.md",
            "missing language directory",
            f"docs/{self.DOC_TYPE}/en/<2-hex-shard>/foo.md",
        )

    def test_missing_language_dir_with_uuid_names_the_concrete_correct_path(self):
        """ACC-005 + the correct-path contract: a file name carrying a canonical uuid gets the
        CONCRETE correct path (shard = the uuid's first two hex digits), and the violation's
        second line is the move instruction to that path in the form of the path as given, never a
        ``/repair`` pointer (feat-245 Phase 210, CR7)."""
        doc_id = self._doc_id()
        file_name = f"{doc_id}-sharded.md"
        path = self._write(f"docs/{self.DOC_TYPE}/{file_name}", _healthy_whole_body_text(self.DOC_TYPE))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(
            f"layout violation: missing language directory; correct path: docs/{self.DOC_TYPE}/en/{doc_id[:2]}/{file_name}",
            result.stdout,
        )
        self.assertIn(
            f"\n  move it: mkdir -p {path.parent}/en/{doc_id[:2]} && git mv {path} "
            f"{path.parent}/en/{doc_id[:2]}/{file_name}\n",
            result.stdout,
        )
        self.assertNotIn("repair via:", result.stdout)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)

    def test_invalid_language_dir_is_a_layout_violation(self):
        """One dir segment that is not a shape-valid two-letter language dir (``Notes``): the
        missing-(valid)-language-dir violation, correct path falling back to ``en``."""
        self._assert_violation(
            f"docs/{self.DOC_TYPE}/Notes/foo.md",
            "missing (valid) language directory",
            f"docs/{self.DOC_TYPE}/en/<2-hex-shard>/foo.md",
        )

    def test_missing_shard_dir_is_a_layout_violation(self):
        """A file directly in a shape-valid language dir: the missing-shard-dir violation."""
        self._assert_violation(
            f"docs/{self.DOC_TYPE}/en/foo.md",
            "missing shard directory",
            f"docs/{self.DOC_TYPE}/en/<2-hex-shard>/foo.md",
        )

    def test_missing_shard_dir_in_a_variant_language_keeps_that_language(self):
        """The correct path keeps the misplaced file's own shape-valid language dir (``de``),
        not the ``en`` fallback."""
        self._assert_violation(
            f"docs/{self.DOC_TYPE}/de/foo.md",
            "missing shard directory",
            f"docs/{self.DOC_TYPE}/de/<2-hex-shard>/foo.md",
        )

    def test_non_hex_shard_is_a_layout_violation(self):
        """ACC-005: the non-hex shard (``zz``) -- a shape-valid LANGUAGE that sits at the
        SHARD level: the placement, not the language, is defective."""
        self._assert_violation(
            f"docs/{self.DOC_TYPE}/en/zz/x.md", "non-hex shard", f"docs/{self.DOC_TYPE}/en/<2-hex-shard>/x.md"
        )

    def test_deeper_than_one_shard_level_is_a_layout_violation(self):
        self._assert_violation(
            f"docs/{self.DOC_TYPE}/en/10/20/x.md",
            "deeper than one shard level",
            f"docs/{self.DOC_TYPE}/en/<2-hex-shard>/x.md",
        )

    def test_no_table_language_dir_is_placement_valid_and_takes_the_no_table_content_error(self):
        """REQ-006: a shape-valid language dir WITHOUT a packaged heading table (``zz``) is
        placement-valid -- the file is PARSED (language-aware) and fails with the table
        loader's existing no-table content error (exit 1, ``failed=1``), never a layout
        violation (``layout=0``)."""
        path = self._write(f"docs/{self.DOC_TYPE}/zz/aa/foo.md", _healthy_whole_body_text(self.DOC_TYPE))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("no heading-mapping table for language 'zz'", result.stdout)
        self.assertNotIn("layout violation", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)
        self.assertIn(f"\n  repair via: /repair {self.DOC_TYPE}\n", result.stdout)

    def test_type_override_does_not_rescue_a_misplaced_file(self):
        """A misplaced ``docs/<type>/`` file is a layout violation even when ``--type`` names
        the parse explicitly: the placement defect stands (the gate's job is to catch the
        invisible document, REQ-006)."""
        path = self._write(f"docs/{self.DOC_TYPE}/foo.md", _healthy_whole_body_text(self.DOC_TYPE))

        result = self._invoke(str(path), "--type", self.DOC_TYPE)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("layout violation: missing language directory", result.stdout)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)

    def test_layout_violation_outranks_a_parse_failure_in_the_same_run(self):
        """Both findings are reported (REQ-001 ethos: every failure, not just the first),
        and the run exits 2 (the layout violation outranks the parse failure)."""
        doc_id = self._doc_id()
        misplaced = self._write(f"docs/{self.DOC_TYPE}/foo.md", _healthy_whole_body_text(self.DOC_TYPE))
        broken = self._write(f"docs/{self.DOC_TYPE}/en/{doc_id[:2]}/{doc_id}-sharded.md", _broken_req_text())

        result = self._invoke(str(misplaced), str(broken))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(str(misplaced), result.stdout)
        self.assertIn(str(broken), result.stdout)
        self.assertIn("layout violation: missing language directory", result.stdout)
        self.assertIn("Requirement > Characteristics", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=1", result.stdout)

    def test_repair_pointer_derives_the_uuid_on_a_valid_sharded_path(self):
        """ACC-005 + the ``_derive_id`` pin: on the valid sharded shape the repair pointer
        derives the canonical uuid from the file name (printed lowercased) -- unchanged by
        the shard dirs in between."""
        doc_id = self._doc_id()
        path = self._write(f"docs/{self.DOC_TYPE}/en/{doc_id[:2]}/{doc_id.upper()}-sharded.md", _broken_req_text())

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(f"repair via: /repair {self.DOC_TYPE} {doc_id}", result.stdout)
        self.assertNotIn(f"repair via: /repair {self.DOC_TYPE} {doc_id.upper()}", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)

    def test_repair_pointer_falls_back_when_the_sharded_name_carries_no_uuid(self):
        path = self._write(f"docs/{self.DOC_TYPE}/en/aa/foo.md", _broken_req_text())

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(f"\n  repair via: /repair {self.DOC_TYPE}\n", result.stdout)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)


class TestLintNonDomainDirSkip(unittest.TestCase):
    """feat-245 Phase 120 (Task 120.120) / REQ-006 / ACC-005: a file anchored under
    ``docs/<dir>/`` where ``<dir>`` is NOT a registered domain keeps the skip behavior at
    every depth -- exit 0, counted in ``skipped``, never parsed, never a layout violation.
    Pinned against the repo's real ``docs/archive/`` tree (real files, depth >= 3:
    ``docs/archive/adr/<uuid>-<slug>.md`` and ``docs/archive/sop/``) plus synthetic depths
    under a temporary docs root (the in-tree corpus is never mutated)."""

    def test_repo_archive_tree_files_skip_clean_at_their_real_depths(self):
        archive = _REPO_ROOT / "docs" / "archive"
        self.assertTrue(archive.is_dir(), "the repo's docs/archive tree must exist for this pin")
        files = sorted(path for path in archive.rglob("*.md") if path.is_file())
        self.assertGreater(len(files), 0, "the repo's docs/archive tree must carry real .md files")
        for path in files:
            with self.subTest(path=str(path.relative_to(_REPO_ROOT))):
                self.assertGreaterEqual(len(path.relative_to(_REPO_ROOT / "docs").parts), 3, "the pin needs depth >= 3")
                result = runner.invoke(app, ["lint", str(path)])
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("summary: linted=0 failed=0 skipped=1 layout=0", result.stdout)

    def test_synthetic_non_domain_dirs_skip_clean_at_every_depth(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for rel in (
            "docs/archive/x.md",
            "docs/archive/adr/x.md",
            "docs/archive/a/b/x.md",
            "docs/api/x/y.md",
        ):
            with self.subTest(path=rel):
                path = tmp / rel
                path.parent.mkdir(parents=True)
                path.write_text("anything", encoding="utf-8")

                result = runner.invoke(app, ["lint", str(path)])

                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("summary: linted=0 failed=0 skipped=1 layout=0", result.stdout)


class TestLintTypeAcceptanceRuntime(_LintTestBase):
    """Task 110.130 / ACC-008: the runtime ``--type`` acceptance set equals the registry's
    ``ALL_DOMAINS`` -- every member is accepted (sweeping an empty ``--dir`` exits 0 with a
    0-document summary) and any other value is a usage error (exit 2). The test iterates the
    registry, never a hand-listed set."""

    def test_every_all_domains_member_is_accepted(self):
        empty_dir = self.tmp / "empty"
        empty_dir.mkdir()  # feat-245 Phase 220 (CR11): an EMPTY --dir, as documented -- a missing one is exit 2
        # feat-275-svg Phase 160: every registered domain, ``svg`` included.
        for doc_type in ALL_DOMAINS:
            with self.subTest(domain=doc_type):
                result = self._invoke("--type", doc_type, "--dir", str(empty_dir))

                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("summary: linted=0 failed=0 skipped=0", result.stdout)

    def test_non_member_type_exits_2(self):
        result = self._invoke("--type", "no-such-domain", "--dir", str(self.tmp / "empty"))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("unknown --type", result.output)


class TestLintModuleImportSafety(unittest.TestCase):
    """Task 110.130 / ACC-008 / REQ-002: ``commands/lint.py`` stays import-safe in a
    ``[cli]``-only install -- no module-level import of the registry or any tools package (AST
    pin), no hand-listed collection of domain-name literals at module level, and a real import
    with the ``mcp`` extra blocked. The real import loads the module FROM ITS FILE (an
    ``importlib`` spec with the file's own dotted name) so the package's ``__init__`` is bypassed
    -- Task 100.100's finding: the CLI's sibling tangles already require the extra, so only the
    file's own module level can be verified in-process this way."""

    def _module_level_imports(self) -> list[str]:
        """The fully-qualified names of every module ``lint.py`` imports at module level."""
        tree = ast.parse(_LINT_PY.read_text(encoding="utf-8"))
        package_parts = "biz.dfch.specmgr.commands".split(".")
        result: list[str] = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                result.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0:
                    base: str | None = node.module
                else:
                    base = ".".join(package_parts[: len(package_parts) - (node.level - 1)])
                    if node.module:
                        base = f"{base}.{node.module}"
                result.append(base or "")
        return result

    def test_no_module_level_specmgr_import(self):
        for name in self._module_level_imports():
            if name.startswith("biz.dfch.specmgr"):
                self.fail(
                    f"module-level specmgr import {name!r} in lint.py: the registry and every "
                    "tools package require the mcp extra and must stay inside the lazily "
                    "imported command body",
                )
            else:
                root = name.split(".")[0]
                self.assertIn(
                    root,
                    set(sys.stdlib_module_names) | {"typer", "__future__"},
                    f"unexpected module-level import {name!r} in lint.py",
                )

    def test_no_module_level_collection_of_domain_name_literals(self):
        tree = ast.parse(_LINT_PY.read_text(encoding="utf-8"))
        domain_names = set(ALL_DOMAINS)
        for node in tree.body:
            if isinstance(node, ast.Assign):
                value: Any = node.value
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                value = node.value
            else:
                continue
            if not isinstance(value, (ast.Tuple, ast.List, ast.Set)):
                continue
            literals = {elt.value for elt in value.elts if isinstance(elt, ast.Constant) and isinstance(elt.value, str)}
            overlapping = sorted(literals & domain_names)
            self.assertLess(
                len(overlapping),
                2,
                f"module-level collection of {len(overlapping)} domain names {overlapping} in lint.py: the "
                "--type acceptance set must be derived from the registry at run time, never "
                "hand-listed (REQ-002)",
            )

    def test_lint_module_imports_with_mcp_blocked(self):
        with mock.patch.dict(sys.modules, {"mcp": None}):
            spec = importlib.util.spec_from_file_location("biz.dfch.specmgr.commands.lint_isolated", _LINT_PY)
            assert spec is not None, "spec_from_file_location failed for the lint command's own file"
            assert spec.loader is not None
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module  # the module-level dataclasses resolve PEP 563 annotations against it
            try:
                spec.loader.exec_module(module)
            finally:
                sys.modules.pop(spec.name, None)

        self.assertEqual(module.EXIT_OK, 0)
        self.assertEqual(module.EXIT_LINT_FAILURE, 1)
        self.assertEqual(module.EXIT_USAGE, 2)
        self.assertTrue(callable(module.lint))


class TestLintMissingMcpExtra(unittest.TestCase):
    """Task 110.130 / REQ-002: the missing-``mcp``-extra guard -- with the registry-backed chain
    genuinely unimportable, the command exits 1 with the clear install message instead of a
    raw traceback. This runs in a FRESH interpreter subprocess (in the test process every module
    is already in ``sys.modules``, so the lazily imported registry chain would import cleanly and
    the guard could never fire in-process); the subprocess blocks ``mcp`` and loads
    ``commands/lint.py`` from its own file, mirroring the in-process import test above."""

    def test_guard_exits_1_with_clear_message_when_registry_chain_unimportable(self):
        code = (
            "import importlib.util\n"
            "import sys\n"
            "sys.modules['mcp'] = None\n"
            f"spec = importlib.util.spec_from_file_location('biz.dfch.specmgr.commands.lint_sub', {str(_LINT_PY)!r})\n"
            "assert spec is not None and spec.loader is not None\n"
            "module = importlib.util.module_from_spec(spec)\n"
            "sys.modules[spec.name] = module\n"
            "spec.loader.exec_module(module)\n"
            "try:\n"
            "    module.lint(type='req')\n"
            "except BaseException as ex:\n"
            "    print('CAUGHT', type(ex).__name__, getattr(ex, 'exit_code', None))\n"
        )

        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=_REPO_ROOT,
        )

        self.assertIn("CAUGHT Exit 1", proc.stdout, f"stdout: {proc.stdout!r}\nstderr: {proc.stderr!r}")
        self.assertIn("You must install the `mcp` extra to use this command", proc.stderr, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)


class TestLintHookPattern(unittest.TestCase):
    """Task 110.130 / ACC-008 + feat-245 Phase 120 (Task 120.110) / REQ-006: the canonical
    anchored in-tree artifact file pattern (the one the pre-commit hook and the CI step share
    verbatim), pinned against this module's own constant :data:`_HOOK_FILE_PATTERN`. The
    constant matches one representative path per ``ALL_DOMAINS`` type (the sharded valid shape
    for the UUID domains, the folder shape for feat -- the registry is iterated, never a
    hand-listed set), every misplaced depth of every UUID domain (the open-depth docs part that
    selects them for the lint command's placement validator), the non-domain dirs at every
    depth (selected, then skipped by the command), and no non-artifact location. The identity
    assertions run conditionally on the hook / CI step being present: until then there is
    nothing to compare (green from Phase 110), and once a file carries a specmgr-lint
    hook/step, its pattern MUST equal the constant (the assertion never weakens to a no-op)."""

    def test_pattern_matches_one_representative_path_per_type(self):
        for doc_type in ALL_DOMAINS:
            with self.subTest(domain=doc_type):
                suffix = whole_body_domain(doc_type).suffix  # feat-275-svg: ``.svg`` for ``svg``
                path = ".specmgr/feat/feat-1-x/README.md" if doc_type == FEAT else f"docs/{doc_type}/en/00/x{suffix}"
                self.assertIsNotNone(re.fullmatch(_HOOK_FILE_PATTERN, path), path)

    def test_pattern_matches_every_misplaced_depth_for_every_uuid_domain(self):
        """feat-245 Phase 120 / REQ-006: the open-depth docs part selects every misplaced depth
        of a registered UUID domain -- the flat file (missing language dir), the file directly
        in the language dir (missing shard dir), the non-hex shard, and the deeper-than-one-
        shard-level file -- so the lint command's placement validator can fail them (exit 2)."""
        for doc_type in UUID_DOMAINS:
            with self.subTest(domain=doc_type):
                suffix = whole_body_domain(doc_type).suffix  # feat-275-svg: ``.svg`` for ``svg``
                for path in (
                    f"docs/{doc_type}/x{suffix}",
                    f"docs/{doc_type}/en/x{suffix}",
                    f"docs/{doc_type}/en/zz/x{suffix}",
                    f"docs/{doc_type}/en/10/20/x{suffix}",
                ):
                    self.assertIsNotNone(re.fullmatch(_HOOK_FILE_PATTERN, path), path)

    def test_pattern_matches_non_domain_dirs_at_every_depth(self):
        """feat-245 Phase 120 / REQ-006: non-domain dirs under ``docs/`` (``docs/archive/`` at
        depth >= 3, ``docs/api/``, ``docs/appendix/``) are selected by the pattern and then
        SKIPPED by the lint command (exit 0, counted) -- the pattern has no per-type list, the
        command's own derived type list decides which matched files are artifacts."""
        for path in (
            "docs/archive/adr/x.md",
            "docs/archive/a/b/x.md",
            "docs/api/x/y.md",
            "docs/appendix/x.md",
        ):
            with self.subTest(path=path):
                self.assertIsNotNone(re.fullmatch(_HOOK_FILE_PATTERN, path), path)

    def test_pattern_does_not_match_non_artifact_locations(self):
        for path in (
            ".specmgr/conventions/x.md",
            ".specmgr/feat/feat-1-x/evidence/some/docs/tsk/x.md",
            "other/docs/req/en/00/x.md",
            "src/biz/x.md",
            # feat-275-svg (REQ-020, ACC-016): the ``.svg`` alternative is anchored to ``docs/svg/``,
            # so an ``.svg`` asset anywhere else -- another docs folder included -- is never selected.
            "docs/req/en/00/x.svg",
            "docs/api/diagram.svg",
            "docs/x.svg",
            "docs/svg.svg",
            "assets/docs/svg/en/00/x.svg",
            "other/docs/svg/en/00/x.svg",
            "src/biz/dfch/specmgr/svg/data/svg_example.svg",
            "tests/fixtures/svg/corpus/x.svg",
        ):
            with self.subTest(path=path):
                self.assertIsNone(re.fullmatch(_HOOK_FILE_PATTERN, path), path)

    def test_hook_files_pattern_is_the_canonical_one(self):
        text = (_REPO_ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        # feat-275-svg Task 250.130 (G6): the hook exists since feat-218 Phase 120, so a missing hook is a
        # failure, never a silent pass of the pin.
        # feat-240-full-corpus-lint Task 120.130: found by its exact id, never by a prefix.
        self.assertEqual(len(_lint_hooks(text)), 1, "the specmgr-lint pre-commit hook is missing or duplicated")

        pattern = _hook_files_pattern(text)
        self.assertIsNotNone(pattern, "the specmgr-lint hook is present but carries no files: pattern")
        self.assertEqual(pattern, _HOOK_FILE_PATTERN)

    def test_ci_step_uses_the_identical_pattern(self):
        text = (_REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        # feat-275-svg Task 250.130 (G6): the CI step exists since feat-218 Phase 130, so a missing step is a
        # failure, never a silent pass of the pin.
        self.assertIn(_LINT_CMD, text, "the specmgr lint CI step is missing")

        self.assertIn(_HOOK_FILE_PATTERN, text)


class TestLintFullParseNotCache(_LintTestBase):
    """Task 110.140 / ACC-013 / REQ-003: the gate runs full parses with the document's own
    model-level parser, never the ``list_<d>``/``DocCache`` path -- the feat-214 defect the
    dirty stage (frontmatter+H1 only) reports healthy is reported failed by the command, and a
    ``DocCache`` patched to explode on any read/peek use cannot affect the command (a cache
    that raises on every use proves the command never touches it)."""

    def test_feat214_defect_dirty_stage_healthy_full_parse_and_lint_fail(self):
        path = self._write("feat/feat-214-shape/README.md", _feat214_shaped_text())
        text = path.read_text(encoding="utf-8")

        summary = read_feat_dirty(path)  # the dirty stage never sees the body defect: healthy
        self.assertEqual(summary.title, "Feature: Level 1 Heading is the Title of the Feature")
        with self.assertRaises(Exception):
            whole_body_domain(FEAT).parse_text(text)

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(path), result.stdout)
        self.assertIn("DecisionsMade", result.stdout)

    def test_lint_fails_with_doc_cache_exploding_on_any_use(self):
        path = self._write("feat/feat-214-shape/README.md", _feat214_shaped_text())
        boom = AssertionError("the lint command must never read or peek a DocCache")

        with mock.patch.object(DocCache, "read", side_effect=boom):
            with mock.patch.object(DocCache, "peek_preloaded", side_effect=boom):
                with mock.patch.object(DocCache, "read_preloaded", side_effect=boom):
                    result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(path), result.stdout)
        self.assertIn("repair via: /repair feat feat-214-shape", result.stdout)


class TestLintNoSweepOnCommitPath(unittest.TestCase):
    """Task 110.140 / ACC-014 / REQ-011 of feat-218, AMENDED by feat-240-full-corpus-lint
    (Task 120.100, its REQ-013/ACC-007): the full-corpus sweep stays off the commit path, the CI
    pull-request step and the test suite, and is allowed in exactly two places -- the dev-gated
    ``lint-corpus`` CI job and the dev-only ``specmgr-corpus-sweep`` pre-push hook. feat-218's
    plan stays unchanged (status ``done``); this docstring and DEC 9c687bb1's Updates entry point
    a later reader to ``.specmgr/feat/feat-240-full-corpus-lint/README.md``.

    Two layers. (1) Structure from YAML: ``.pre-commit-config.yaml`` and ``ci.yml`` are composed
    as YAML to find the allowed places -- the ``entry`` of the hook whose ``id`` is exactly
    ``specmgr-corpus-sweep`` and whose ``stages`` is exactly ``[pre-push]``
    (:func:`_allowed_hook_sweep_nodes`), and the ``run`` strings of the job ``lint-corpus`` whose
    ``if:`` is exactly the dev-push/manual-run condition (:func:`_allowed_ci_sweep_nodes`). (2)
    Text over everything: the raw text of the hook config, of every workflow, comments included,
    and of every file under ``scripts/`` and ``tests/`` is scanned (:func:`_sweep_violations`,
    :func:`_sweep_scan_targets`; the workflows and ``scripts/`` since Phase 150 G2), and a sweep
    invocation on a logical line is a violation unless every physical line of it lies inside one
    of the allowed YAML strings (with no lint command outside the string on those lines). (3)
    Commands from YAML (Phase 150 G2): every hook's ``entry`` joined with its ``args``
    (:func:`_hook_sweep_violations`) and every workflow step's parsed ``run`` value
    (:func:`_workflow_sweep_violations`) are checked with the same matcher, the two allowed places
    exempt, so a sweep split across ``entry`` and ``args`` or over the lines of a folded block
    scalar is caught too. A comment that quotes the sweep command, the same command added to the
    pull-request step or to a pre-commit-stage hook, the allowed hook moved to another stage, or
    the job's condition widened, is therefore a violation (pinned by
    :class:`TestLintNoSweepOnCommitPathNegatives`).

    A sweep flag counts only as a standalone flag token (:func:`_line_carries_sweep_flag`,
    word-boundary match), so the pull-request step's own mandated line (``--all-extras``
    adjacent to the command name, mandatory for the mcp extra) is no false positive (feat-218
    Phase 130). The scan is CONTINUATION-AWARE (feat-218 Phase 160, I4): physical lines are
    folded at trailing-backslash continuations (:func:`logical_line_spans`) before matching, so
    a continuation-split invocation cannot escape the check; a violation is reported at the
    logical line's FIRST physical line. The command name and the flags are built from parts (see
    :data:`_LINT_CMD`/:data:`_SWEEP_FLAGS`), so this file's own source cannot trip the scan it
    implements."""

    def test_no_sweep_invocation_in_hook_ci_or_tests(self):
        violations = _repo_sweep_violations()

        self.assertEqual(
            violations,
            [],
            "a sweep invocation of the lint command outside the dev-gated CI job and the pre-push hook "
            "(feat-218 REQ-011 as amended by feat-240-full-corpus-lint):\n" + "\n".join(violations),
        )

    def test_the_scan_covers_every_workflow_scripts_and_tests(self):
        """Phase 150 G2: REQ-013 says a sweep anywhere else fails, so the scan reads every workflow
        and every file under ``scripts/``, not only ``ci.yml`` and ``tests/``."""
        scanned = {str(path.relative_to(_REPO_ROOT)): kind for path, kind in _sweep_scan_targets()}

        self.assertEqual(scanned[".pre-commit-config.yaml"], "pre-commit")
        self.assertEqual(scanned[".github/workflows/ci.yml"], "workflow")
        self.assertEqual(scanned[".github/workflows/publish.yml"], "workflow")
        self.assertEqual(scanned["scripts/release.sh"], "plain")
        self.assertEqual(scanned["scripts/pre_push_dev_only.sh"], "plain")
        self.assertEqual(scanned["tests/commands/test_lint.py"], "plain")
        self.assertFalse(any("__pycache__" in name for name in scanned))

    def test_the_two_allowed_places_are_found_structurally(self):
        """Layer 1 finds exactly the hook entry and the job's sweep step, so the green scan above
        is not green because the allowed places silently vanished."""
        pre_commit_text = _PRE_COMMIT_CONFIG.read_text(encoding="utf-8")
        ci_text = _CI_WORKFLOW.read_text(encoding="utf-8")

        self.assertEqual(
            [node.value for node in _allowed_hook_sweep_nodes(pre_commit_text)], [_CORPUS_SWEEP_HOOK_ENTRY]
        )
        self.assertIn(_CORPUS_SWEEP_CI_RUN, [node.value for node in _allowed_ci_sweep_nodes(ci_text)])

    def test_sweep_flag_matcher_is_word_boundary_not_substring(self):
        """The Phase 130 regression pin for the word-boundary fix: the
        command name adjacent to ``--all-extras`` (the CI step's mandated
        line shape, the extra mandatory for the registry import chain) is
        NOT a sweep invocation, while a genuine standalone ``--all`` or
        ``--type`` on the command line still is."""
        self.assertFalse(
            _line_carries_sweep_flag(
                "uv run --frozen --all-extras --python 3.14.11 " + _LINT_CMD + " --skip-unrecognized"
            )
        )
        self.assertTrue(_line_carries_sweep_flag(_LINT_CMD + " --all"))
        self.assertTrue(_line_carries_sweep_flag(_LINT_CMD + " --type feat"))

    def test_logical_lines_fold_a_continuation_split_sweep_invocation(self):
        """The Phase 160 (I4) regression pin for the continuation fold: a
        continuation-split invocation (the command on one physical line
        ending in a backslash, a standalone sweep flag on the next) folds
        to ONE logical line the matcher flags, reported at the first
        physical line -- the shape that escaped the pre-fold scan; the
        mandated one-line invocation stays unflagged (the negative
        control)."""
        text = "run " + _LINT_CMD + " \\\n    --all\n" + _LINT_CMD + " --skip-unrecognized\n"
        folded = logical_lines(text)

        self.assertEqual([number for number, _ in folded], [1, 3])
        self.assertTrue(_line_carries_sweep_flag(folded[0][1]))
        self.assertFalse(_line_carries_sweep_flag(folded[1][1]))


class TestLintNoSweepOnCommitPathNegatives(unittest.TestCase):
    """feat-240-full-corpus-lint Task 120.110 / ACC-007: the amended REQ-011 scan bites. Each
    fixture is the real ``.pre-commit-config.yaml`` or ``ci.yml`` text changed IN MEMORY (never
    written to a tracked file), the added text built from :data:`_LINT_CMD`/:data:`_SWEEP_FLAGS`
    parts: a sweep added to the pull-request step, copied into another job, kept in a job whose
    condition admits pull requests, added to a pre-commit-stage hook, kept in the corpus-sweep
    hook moved to the pre-commit stage, quoted in a comment, or written into a test file -- each
    is a violation, while the unchanged files are not."""

    def _pre_commit(self) -> str:
        return _PRE_COMMIT_CONFIG.read_text(encoding="utf-8")

    def _ci(self) -> str:
        return _CI_WORKFLOW.read_text(encoding="utf-8")

    def _replace_once(self, text: str, old: str, new: str) -> str:
        self.assertEqual(text.count(old), 1, old)
        result = text.replace(old, new, 1)
        return result

    def _pre_commit_violations(self, text: str) -> list[str]:
        return _sweep_violations(".pre-commit-config.yaml", text, _allowed_hook_sweep_nodes(text))

    def _ci_violations(self, text: str) -> list[str]:
        return _sweep_violations("ci.yml", text, _allowed_ci_sweep_nodes(text))

    def test_the_unchanged_files_carry_no_violation(self):
        self.assertEqual(self._pre_commit_violations(self._pre_commit()), [])
        self.assertEqual(self._ci_violations(self._ci()), [])

    def test_a_sweep_added_to_the_pull_request_step_is_a_violation(self):
        changed = _LINT_CMD + " --skip-unrecognized"
        text = self._replace_once(self._ci(), changed, _SWEEP_INVOCATION + " --skip-unrecognized")

        violations = self._ci_violations(text)

        self.assertEqual(len(violations), 1, violations)
        self.assertIn("git diff --name-only", violations[0])  # the continuation-folded pipeline

    def test_the_allowed_run_line_copied_into_another_job_is_a_violation(self):
        text = self._replace_once(
            self._ci(),
            "\n  plantuml-parser:\n",
            "\n    - name: copied\n      run: " + _CORPUS_SWEEP_CI_RUN + "\n\n  plantuml-parser:\n",
        )

        violations = self._ci_violations(text)

        self.assertEqual(len(violations), 1, violations)
        self.assertNotIn(_CORPUS_SWEEP_JOB_ID, violations[0])

    def test_the_job_condition_widened_to_pull_requests_is_a_violation(self):
        widened = _CORPUS_SWEEP_JOB_IF + " || github.event_name == 'pull_request'"
        text = self._replace_once(self._ci(), "if: " + _CORPUS_SWEEP_JOB_IF + "\n", "if: " + widened + "\n")

        violations = self._ci_violations(text)

        self.assertEqual(len(violations), 1, violations)
        self.assertIn(_CORPUS_SWEEP_CI_RUN, violations[0])

    def test_a_comment_quoting_the_sweep_in_ci_is_a_violation(self):
        text = self._replace_once(
            self._ci(),
            "    if: " + _CORPUS_SWEEP_JOB_IF + "\n",
            "    # " + _CORPUS_SWEEP_CI_RUN + "\n    if: " + _CORPUS_SWEEP_JOB_IF + "\n",
        )

        violations = self._ci_violations(text)

        self.assertEqual(len(violations), 1, violations)
        self.assertIn("# ", violations[0])

    def test_a_trailing_comment_on_an_allowed_line_quoting_the_sweep_is_a_violation(self):
        allowed = "run: " + _CORPUS_SWEEP_CI_RUN + "\n"
        text = self._replace_once(
            self._ci(), allowed, "run: " + _CORPUS_SWEEP_CI_RUN + "  # " + _SWEEP_INVOCATION + "\n"
        )

        violations = self._ci_violations(text)

        self.assertEqual(len(violations), 1, violations)

    def test_a_sweep_added_to_a_pre_commit_stage_hook_is_a_violation(self):
        changed = "entry: uv run --frozen --all-extras " + _LINT_CMD + " --skip-unrecognized"
        text = self._replace_once(
            self._pre_commit(), changed, "entry: uv run --frozen --all-extras " + _SWEEP_INVOCATION
        )

        violations = self._pre_commit_violations(text)

        self.assertEqual(len(violations), 1, violations)
        self.assertNotIn("pre_push_dev_only", violations[0])

    def test_the_corpus_sweep_hook_moved_to_the_pre_commit_stage_is_a_violation(self):
        for stages in ("stages: [pre-commit]", "stages: [pre-commit, pre-push]", "stages: [pre-push, pre-commit]"):
            with self.subTest(stages=stages):
                text = self._replace_once(self._pre_commit(), "stages: [pre-push]", stages)

                violations = self._pre_commit_violations(text)

                self.assertEqual(len(violations), 1, violations)
                self.assertIn(_CORPUS_SWEEP_HOOK_ENTRY, violations[0])

    def test_the_corpus_sweep_hook_without_stages_is_a_violation(self):
        # without stages, default_stages puts the hook at the pre-commit stage
        text = self._replace_once(self._pre_commit(), "        stages: [pre-push]\n", "")

        violations = self._pre_commit_violations(text)

        self.assertEqual(len(violations), 1, violations)

    def test_a_comment_quoting_the_sweep_in_the_pre_commit_config_is_a_violation(self):
        text = self._replace_once(
            self._pre_commit(),
            "      - id: " + _CORPUS_SWEEP_HOOK_ID + "\n",
            "      # entry: " + _CORPUS_SWEEP_HOOK_ENTRY + "\n      - id: " + _CORPUS_SWEEP_HOOK_ID + "\n",
        )

        violations = self._pre_commit_violations(text)

        self.assertEqual(len(violations), 1, violations)
        self.assertIn("# entry:", violations[0])

    def test_a_sweep_in_a_test_file_is_a_violation(self):
        one_line = 'subprocess.run("uv run ' + _SWEEP_INVOCATION + '", shell=True)\n'
        split = 'command = "' + _LINT_CMD + " \\\n    " + _SWEEP_FLAGS[1] + ' feat"\n'
        for text in (one_line, "# " + _SWEEP_INVOCATION + "\n", split):
            with self.subTest(text=text):
                violations = _sweep_violations("tests/test_x.py", text, [])

                self.assertEqual(len(violations), 1, violations)
                self.assertTrue(violations[0].startswith("tests/test_x.py:1: "), violations)

    def test_a_sweep_split_across_hook_entry_and_args_is_a_violation(self):
        """Phase 150 G2: the command in ``entry`` and the sweep flag in ``args`` -- no single line
        carries both, so only the YAML-level check sees the command pre-commit runs."""
        hook_line = "      - id: " + _LINT_HOOK_ID + "\n"
        text = self._replace_once(
            self._pre_commit(), hook_line, hook_line + "        args: [" + _SWEEP_FLAGS[0] + "]\n"
        )

        self.assertEqual(self._pre_commit_violations(text), [])
        violations = _hook_sweep_violations(".pre-commit-config.yaml", text)

        self.assertEqual(len(violations), 1, violations)
        self.assertIn("hook " + _LINT_HOOK_ID + ":", violations[0])

    def test_the_unchanged_files_carry_no_yaml_level_violation(self):
        self.assertEqual(_hook_sweep_violations(".pre-commit-config.yaml", self._pre_commit()), [])
        ci_text = self._ci()
        self.assertEqual(_workflow_sweep_violations("ci.yml", ci_text, _allowed_ci_sweep_nodes(ci_text)), [])

    def test_the_allowed_hook_with_args_is_no_yaml_level_violation(self):
        hook_line = "      - id: " + _CORPUS_SWEEP_HOOK_ID + "\n"
        text = self._replace_once(self._pre_commit(), hook_line, hook_line + "        args: [--verbose]\n")

        self.assertEqual(_hook_sweep_violations(".pre-commit-config.yaml", text), [])

    def test_a_sweep_in_a_folded_block_run_scalar_is_a_violation(self):
        """Phase 150 G2: ``run: >-`` folds its lines into one command, so the command on one
        physical line and the flag on the next is a sweep the text scan cannot see."""
        for indicator in (">", ">-"):
            with self.subTest(indicator=indicator):
                text = self._replace_once(
                    self._ci(),
                    "\n  plantuml-parser:\n",
                    "\n    - name: folded\n      run: "
                    + indicator
                    + "\n        uv run --frozen "
                    + _LINT_CMD
                    + "\n        "
                    + _SWEEP_FLAGS[0]
                    + "\n\n  plantuml-parser:\n",
                )

                self.assertEqual(self._ci_violations(text), [])
                violations = _workflow_sweep_violations("ci.yml", text, _allowed_ci_sweep_nodes(text))

                self.assertEqual(len(violations), 1, violations)
                self.assertIn("job build:", violations[0])

    def test_a_literal_block_run_scalar_is_folded_at_continuations_only(self):
        """A literal block keeps its lines as separate shell commands: the command on one line and
        a flag of another command on the next is no sweep, a backslash continuation is."""
        separate = "uv run --frozen " + _LINT_CMD + " --skip-unrecognized\ngit ls-files " + _SWEEP_FLAGS[0]
        continued = "uv run --frozen " + _LINT_CMD + " \\\n  " + _SWEEP_FLAGS[0]
        for block, expected in ((separate, 0), (continued, 1)):
            with self.subTest(block=block):
                indented = "".join("        " + line + "\n" for line in block.splitlines())
                text = self._replace_once(
                    self._ci(),
                    "\n  plantuml-parser:\n",
                    "\n    - name: literal\n      run: |\n" + indented + "\n  plantuml-parser:\n",
                )

                violations = _workflow_sweep_violations("ci.yml", text, _allowed_ci_sweep_nodes(text))

                self.assertEqual(len(violations), expected, violations)

    def test_the_sweep_job_in_another_workflow_is_a_violation(self):
        """Only ``ci.yml`` has an allowed place: the same job in any other workflow (scanned since
        Phase 150 G2) gives no allowed node, so its sweep step is a violation on both layers."""
        text = self._ci()

        self.assertEqual(len(_sweep_violations(".github/workflows/other.yml", text, [])), 1)
        self.assertEqual(len(_workflow_sweep_violations(".github/workflows/other.yml", text, [])), 1)

    def test_a_sweep_in_a_script_is_a_violation(self):
        text = "#!/usr/bin/env bash\nuv run --frozen --all-extras " + _SWEEP_INVOCATION + "\n"

        violations = _sweep_violations("scripts/x.sh", text, [])

        self.assertEqual(len(violations), 1, violations)
        self.assertTrue(violations[0].startswith("scripts/x.sh:2: "), violations)


class TestCorpusSweepPlacementPins(unittest.TestCase):
    """feat-240-full-corpus-lint Task 120.120: the structural pins for ACC-001 (the ``lint-corpus``
    job: its ``if:``, ``timeout-minutes``, Python pin and sweep command), ACC-002 (the
    concurrency group carries the event and gives every dev run its own group,
    ``cancel-in-progress`` is false on dev only) and
    ACC-005 (``minimum_pre_commit_version``, ``default_install_hook_types``, ``default_stages``,
    and the ``specmgr-corpus-sweep`` hook: last hook of the file, ``stages: [pre-push]``,
    ``always_run``, ``pass_filenames: false``, its entry; no other hook declares ``stages``,
    REQ-009). Loaded with ``yaml.safe_load``; the sweep command is built from parts."""

    @staticmethod
    def _ci() -> dict[Any, Any]:
        result: dict[Any, Any] = yaml.safe_load(_CI_WORKFLOW.read_text(encoding="utf-8"))
        return result

    @staticmethod
    def _pre_commit() -> dict[str, Any]:
        result: dict[str, Any] = yaml.safe_load(_PRE_COMMIT_CONFIG.read_text(encoding="utf-8"))
        return result

    def _hooks(self) -> list[dict[str, Any]]:
        result = [hook for repo in self._pre_commit()["repos"] for hook in repo["hooks"]]
        return result

    def test_ci_triggers_include_the_manual_trigger(self):
        config = self._ci()
        # YAML 1.1 reads the bare key ``on`` as the boolean true
        triggers = config.get("on", config.get(True))

        self.assertIn("workflow_dispatch", triggers)
        self.assertIn("push", triggers)
        self.assertIn("pull_request", triggers)

    def test_lint_corpus_job_condition_timeout_and_command(self):
        job = self._ci()["jobs"][_CORPUS_SWEEP_JOB_ID]

        self.assertEqual(job["if"], _CORPUS_SWEEP_JOB_IF)
        self.assertEqual(job["timeout-minutes"], _CORPUS_SWEEP_JOB_TIMEOUT_MINUTES)
        self.assertEqual(job["permissions"], {"contents": "read"})
        runs = [step["run"] for step in job["steps"] if "run" in step]
        self.assertEqual(runs, ["uv sync --frozen --python 3.14.11 --all-extras", _CORPUS_SWEEP_CI_RUN])
        python_versions = [
            step["with"]["python-version"] for step in job["steps"] if "python-version" in step.get("with", {})
        ]
        self.assertEqual(python_versions, ["3.14.11"])

    def test_the_sweep_runs_in_the_lint_corpus_job_only(self):
        jobs = self._ci()["jobs"]
        carriers = sorted(
            job_id
            for job_id, job in jobs.items()
            for step in job.get("steps", [])
            if _SWEEP_INVOCATION in str(step.get("run", ""))
        )

        self.assertEqual(carriers, [_CORPUS_SWEEP_JOB_ID])

    def test_concurrency_group_carries_the_event_and_dev_is_never_cancelled(self):
        concurrency = self._ci()["concurrency"]

        # the exact value pins the event and the dev run id (see the comment on the constant)
        self.assertEqual(concurrency["group"], _CI_CONCURRENCY_GROUP)
        self.assertEqual(concurrency["cancel-in-progress"], _CI_CANCEL_IN_PROGRESS)

    def test_pre_commit_top_level_settings(self):
        config = self._pre_commit()

        self.assertEqual(config["minimum_pre_commit_version"], "3.2.0")
        self.assertEqual(config["default_install_hook_types"], ["pre-commit", "pre-push", "commit-msg"])
        self.assertEqual(config["default_stages"], ["pre-commit"])

    def test_corpus_sweep_hook_is_the_last_hook_with_its_shape(self):
        hook = self._hooks()[-1]

        self.assertEqual(hook["id"], _CORPUS_SWEEP_HOOK_ID)
        self.assertEqual(hook["entry"], _CORPUS_SWEEP_HOOK_ENTRY)
        self.assertEqual(hook["language"], "system")
        self.assertEqual(hook["stages"], _CORPUS_SWEEP_HOOK_STAGES)
        self.assertIs(hook["always_run"], True)
        self.assertIs(hook["pass_filenames"], False)
        self.assertTrue((_REPO_ROOT / "scripts" / "pre_push_dev_only.sh").is_file())

    def test_no_other_hook_declares_stages(self):
        """REQ-009: every other hook runs at the ``default_stages`` (pre-commit) only.

        The one other exception is feat-297's ``no-claude-co-author`` hook, which runs at
        the ``commit-msg`` stage (pinned in ``tests/test_commit_msg_hook.py``).
        """
        hooks = self._hooks()
        ids = [hook["id"] for hook in hooks]

        self.assertEqual(ids.count(_CORPUS_SWEEP_HOOK_ID), 1)
        self.assertEqual(
            [hook["id"] for hook in hooks if "stages" in hook],
            ["no-claude-co-author", _CORPUS_SWEEP_HOOK_ID],
        )


class TestLintSweepAllLanguages(_LintTestBase):
    """feat-245 Phase 150 (Task 150.155) / user decision I1=B: the type/all sweep covers
    every language directory for the thirteen sharded domains (the domain-wide union of
    the sharded listings, ``en/`` + every variant) -- a variant document is linted
    exactly like its EN file, and the sweep is not language-blind (a broken variant is
    a parse failure, exit 1). The sweep derives each item's parse language
    POSITION-RELATIVE to the configured domain base -- the root's NAME is irrelevant
    (feat-245 Phase 160, D9: the same healthy EN + ``de/`` variant seeds lint clean under a
    root NOT named ``docs``, the unnamed-root pin -- before the fix the variant was
    canonical-parsed and spurious failed the sweep, exit 1). A mis-PLACED (flat)
    variant file directly inside a language dir stays invisible to the sweep
    (shard-only listing -- the placement gate remains path mode's job), and the
    union's dedup semantics keep a single EN document counted exactly once (the
    6e90d3de double-count defect class)."""

    DOC_TYPE = "dec"

    def _doc_id(self) -> str:
        return whole_body_domain(self.DOC_TYPE).parse_text(read_packaged_text(self.DOC_TYPE, "example")).frontmatter.id

    def _docs_root(self) -> Path:
        # The SPECMGR_DOCS_DIR root (the directory that CONTAINS the domain
        # dirs -- the default is literally "docs"): "docs" is a root NAME,
        # not a dependency -- the D9 fix derives each sweep item's parse
        # language position-relative to this configured base, so the
        # unnamed-root sibling pin exercises any other name.
        return self.tmp / "docs"

    def _sweep(self, root: Path | None = None) -> Result:
        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(root or self._docs_root())}):
            return self._invoke("--type", self.DOC_TYPE)

    def _seed_sharded(self, language: str, text: str, root: Path | None = None) -> Path:
        doc_id = self._doc_id()
        path = (root or self._docs_root()) / self.DOC_TYPE / language / doc_id[:2] / f"{doc_id}-sweep.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_type_sweep_lints_a_variant_exactly_like_its_en_file(self):
        """(a) a healthy EN doc + a healthy ``de/`` variant: both linted (count 2),
        exit 0 -- the variant parses through its own heading table (the
        path-derived language) and passes."""
        self._seed_sharded("en", _healthy_whole_body_text(self.DOC_TYPE))
        self._seed_sharded("de", _de_variant_text(self.DOC_TYPE))

        result = self._sweep()

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=2 failed=0 skipped=0 layout=0", result.stdout)

    def test_type_sweep_reports_a_broken_variant_as_a_parse_failure(self):
        """(b) a BROKEN ``de/`` variant (corrupt frontmatter, correct placement):
        the sweep reports it as a parse failure, exit 1 -- the sweep is not
        language-blind."""
        self._seed_sharded("en", _healthy_whole_body_text(self.DOC_TYPE))
        broken_variant = self._seed_sharded(
            "de", _de_variant_text(self.DOC_TYPE).replace("status: accepted", "status: [broken", 1)
        )

        result = self._sweep()

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(broken_variant), result.stdout)
        self.assertIn(f"repair via: /repair {self.DOC_TYPE} {self._doc_id()}", result.stdout)
        self.assertIn("summary: linted=2 failed=1 skipped=0 layout=0", result.stdout)

    def test_type_sweep_counts_a_single_en_document_exactly_once(self):
        """(c) the EN-only regression pin: with only an EN doc, the sweep count
        is 1 -- the union's dedup semantics keep the ``en/`` directory counted
        exactly once (the 6e90d3de double-count defect class)."""
        self._seed_sharded("en", _healthy_whole_body_text(self.DOC_TYPE))

        result = self._sweep()

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_misplaced_flat_variant_is_invisible_to_the_type_sweep(self):
        """(d) a misplaced flat variant file directly under ``docs/<d>/de/``
        (missing the shard dir): still NOT swept (shard-only listing), exit 0
        with count 1 -- the placement gate remains path mode's job, not the
        sweep's."""
        self._seed_sharded("en", _healthy_whole_body_text(self.DOC_TYPE))
        doc_id = self._doc_id()
        misplaced = self.tmp / "docs" / self.DOC_TYPE / "de" / f"{doc_id}-sweep.md"
        misplaced.parent.mkdir(parents=True, exist_ok=True)
        misplaced.write_text(_de_variant_text(self.DOC_TYPE), encoding="utf-8")

        result = self._sweep()

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_type_sweep_lints_a_variant_under_an_unnamed_docs_root(self):
        """(e) feat-245 Phase 160, D9 (user decision Option A): the sweep's parse-language
        derivation is POSITION-RELATIVE to the configured domain base -- a
        ``SPECMGR_DOCS_DIR`` root NOT named ``docs`` (``specdocs``) still
        lints a healthy EN doc + a healthy table-closed ``de/`` variant
        clean (count 2, exit 0 -- the variant parses through its own
        heading table). Before the fix the variant was canonical-parsed
        under an unnamed root and spurious failed the sweep with the
        German-heading mismatch (exit 1) -- the pre-fix red is proven by
        stashing the src fix (the Phase 160 entry records it)."""
        root = self.tmp / "specdocs"
        self._seed_sharded("en", _healthy_whole_body_text(self.DOC_TYPE), root)
        self._seed_sharded("de", _de_variant_text(self.DOC_TYPE), root)

        result = self._sweep(root)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=2 failed=0 skipped=0 layout=0", result.stdout)


class TestLintFrenchVariants(_LintTestBase):
    """feat-298 Task 120.130 / ACC-004: documents under ``docs/<type>/fr/<xx>/`` lint like
    ``de`` ones -- a well-formed French variant (its headings reverse-mapped from ``fr.json``)
    of every markdown language-aware domain parses through the path-derived ``fr`` table and
    lints clean; a broken one is a parse failure (exit 1) with its repair pointer; and the
    ``--type`` sweep lints the ``fr`` directory next to ``en`` and ``de``."""

    MARKDOWN_TYPES = tuple(d for d in LANGUAGE_AWARE_DOMAINS if whole_body_domain(d).suffix == ".md")

    def _seed(self, doc_type: str, language: str, text: str) -> tuple[str, Path]:
        """Write ``text`` at its sharded position; the file name carries a fixed canonical uuid (the packaged ``uc``
        example's id is not one, and the path decides the placement and the repair pointer)."""
        doc_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"feat-298/{doc_type}"))
        path = self._write(f"docs/{doc_type}/{language}/{doc_id[:2]}/{doc_id}-variant.md", text)
        return doc_id, path

    def test_the_markdown_types_are_the_thirteen_language_aware_domains(self):
        self.assertEqual(len(self.MARKDOWN_TYPES), 13)
        self.assertNotIn("svg", self.MARKDOWN_TYPES)

    def test_well_formed_fr_variants_lint_clean_for_every_markdown_domain(self):
        paths = []
        for doc_type in self.MARKDOWN_TYPES:
            text = _variant_text(doc_type, "fr")
            self.assertNotEqual(text, _healthy_whole_body_text(doc_type), doc_type)  # something was translated
            paths.append(str(self._seed(doc_type, "fr", text)[1]))

        result = self._invoke(*paths)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn(f"summary: linted={len(paths)} failed=0 skipped=0 layout=0", result.stdout)

    def test_a_broken_fr_variant_is_a_parse_failure_for_every_markdown_domain(self):
        seeded = []
        for doc_type in self.MARKDOWN_TYPES:
            text = _variant_text(doc_type, "fr").rstrip("\n") + "\n\n## BROKEN-HEADING\n\ntext\n"
            seeded.append((doc_type, *self._seed(doc_type, "fr", text)))

        result = self._invoke(*(str(path) for _doc_type, _doc_id, path in seeded))

        self.assertEqual(result.exit_code, 1, result.output)
        for doc_type, doc_id, path in seeded:
            with self.subTest(doc_type=doc_type):
                self.assertIn(str(path), result.stdout)
                self.assertIn(f"repair via: /repair {doc_type} {doc_id}", result.stdout)
        self.assertIn(f"summary: linted={len(seeded)} failed={len(seeded)} skipped=0 layout=0", result.stdout)

    def test_a_german_body_in_the_fr_directory_is_a_parse_failure(self):
        """The language is the path's: a ``de`` body under ``fr/`` is parsed through ``fr.json`` and fails."""
        _doc_id, path = self._seed("dec", "fr", _de_variant_text("dec"))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)

    def test_type_sweep_lints_en_de_and_fr(self):
        self._seed("dec", "en", _healthy_whole_body_text("dec"))
        self._seed("dec", "de", _de_variant_text("dec"))
        self._seed("dec", "fr", _variant_text("dec", "fr"))

        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "docs")}):
            result = self._invoke("--type", "dec")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=3 failed=0 skipped=0 layout=0", result.stdout)

    def test_a_flat_fr_file_is_a_layout_violation_keeping_the_fr_directory(self):
        doc_type = "dec"
        path = self._write(f"docs/{doc_type}/fr/foo.md", _variant_text(doc_type, "fr"))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(f"correct path: docs/{doc_type}/fr/<2-hex-shard>/foo.md", result.stdout)


class TestLintDocsAnchorIsRooted(_LintTestBase):
    """feat-245 Phase 180 (Task 180.110, E2): path mode must not take an ANCESTOR directory that
    happens to be named ``docs`` for the repo's own ``docs/`` tree. Before the fix the LAST ``docs``
    segment of an absolute path anchored, so ``<tmp>/docs/repo/.specmgr/feat/feat-1-x/README.md``
    was anchored to the non-domain ``repo`` dir and a BROKEN feat README silently passed the gate
    (skipped, exit 0). Each case runs twice: ROOTED (the temp repo carries a ``.git`` marker, so the
    anchor is taken relative to the repo root) and UN-ROOTED (no marker, outside the working
    directory -- the last-``docs`` fallback, whose non-domain skip applies only when no other rule
    matches)."""

    def _repo(self, rooted: bool) -> Path:
        """A temp repo under a ``docs``-named ancestor: ``<tmp>/docs/repo-rooted`` (with a ``.git``
        marker) or ``<tmp>/docs/repo-unrooted`` (none; outside the working directory)."""
        repo = self.tmp / "docs" / ("repo-rooted" if rooted else "repo-unrooted")
        repo.mkdir(parents=True, exist_ok=True)
        if rooted:
            (repo / ".git").mkdir(exist_ok=True)
        return repo

    def _doc_id(self) -> str:
        return whole_body_domain("req").parse_text(read_packaged_text("req", "example")).frontmatter.id

    def test_a_broken_feat_readme_under_a_docs_named_ancestor_fails(self):
        """(a) the broken feat README is inferred as ``feat`` and fails (exit 1), never skipped."""
        for rooted in (True, False):
            with self.subTest(rooted=rooted):
                path = self._repo(rooted) / ".specmgr" / "feat" / "feat-1-x" / "README.md"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(_feat214_shaped_text(), encoding="utf-8")

                result = self._invoke(str(path.resolve()))

                self.assertEqual(result.exit_code, 1, result.output)
                self.assertIn("DecisionsMade", result.stdout)
                self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)

    def test_a_valid_sharded_doc_under_a_docs_named_ancestor_is_linted(self):
        """(b) a valid sharded doc (repo-``docs`` anchored, and root-name-independent outside any
        ``docs`` dir) is linted, exit 0."""
        doc_id = self._doc_id()
        for rooted in (True, False):
            for rel in (f"docs/req/en/{doc_id[:2]}/{doc_id}-x.md", f"specdocs/req/en/{doc_id[:2]}/{doc_id}-x.md"):
                with self.subTest(rooted=rooted, rel=rel):
                    path = self._repo(rooted) / rel
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(_healthy_whole_body_text("req"), encoding="utf-8")

                    result = self._invoke(str(path.resolve()))

                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_a_real_non_domain_archive_file_under_a_docs_named_ancestor_is_still_skipped(self):
        """(c) a real ``docs/archive/`` file (copied from the repo's own archive tree) stays skipped
        (exit 0). Rooted: every real archive file, ``docs/archive/sop/`` included (the rooted anchor is
        trustworthy, the skip unconditional); un-rooted: an ``adr`` archive file (no other inference
        rule matches it)."""
        archive = _REPO_ROOT / "docs" / "archive"
        real_files = sorted(path for path in archive.rglob("*.md") if path.is_file())
        adr_file = next(path for path in real_files if path.parent.name == "adr")
        for rooted, sources in ((True, real_files), (False, [adr_file])):
            repo = self._repo(rooted)
            for source in sources:
                rel = source.relative_to(_REPO_ROOT)
                with self.subTest(rooted=rooted, rel=str(rel)):
                    path = repo / rel
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(source.read_bytes())

                    result = self._invoke(str(path.resolve()))

                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertIn("summary: linted=0 failed=0 skipped=1 layout=0", result.stdout)

    def test_a_rooted_misplaced_file_is_still_a_layout_violation(self):
        """The rooted anchor still drives the placement validator: ``<repo>/docs/req/foo.md`` is the
        missing-language-dir violation (exit 2)."""
        repo = self._repo(True)
        path = repo / "docs" / "req" / "foo.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_healthy_whole_body_text("req"), encoding="utf-8")

        result = self._invoke(str(path.resolve()))

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("layout violation: missing language directory", result.stdout)


class TestLintDocsAnchorNestedProject(_LintTestBase):
    """feat-245 Phase 190 (Task 190.110, G2 of review cycle 5; E1): the docs anchor of a path is a ``docs``
    segment that is the FIRST segment relative to EITHER the working directory (when the path lies under it
    and the working directory is inside the repo) OR the repo root (the nearest ``.git``). Before the fix the
    repo root ALWAYS won over the working directory, so in a nested project (``mono/.git``, docs at
    ``mono/proj/docs/``, run from ``mono/proj``) ``docs/req/foo.md`` was not anchored, inferred by its parent
    name and linted (exit 0, ``linted=1``) instead of the Phase 120 layout violation (exit 2), and a real
    ``docs/archive/sop/README.md`` there was linted as ``sop`` instead of skipped."""

    def _nested(self) -> tuple[Path, Path]:
        """``<tmp>/mono`` (with a ``.git`` marker) and its nested project ``<tmp>/mono/proj``."""
        mono = self.tmp / "mono"
        (mono / ".git").mkdir(parents=True, exist_ok=True)
        proj = mono / "proj"
        proj.mkdir(parents=True, exist_ok=True)
        return mono, proj

    def _doc_id(self) -> str:
        return whole_body_domain("req").parse_text(read_packaged_text("req", "example")).frontmatter.id

    def test_a_misplaced_file_in_a_nested_project_is_a_layout_violation(self):
        """(a) ``docs/req/<file>.md`` run from the nested project is the missing-language-dir violation
        (exit 2), naming the correct ``docs/req/en/<shard>/<file>.md`` path."""
        _mono, proj = self._nested()
        doc_id = self._doc_id()
        self.enterContext(contextlib.chdir(proj))
        for name, correct in (
            ("foo.md", "docs/req/en/<2-hex-shard>/foo.md"),
            (f"{doc_id}-x.md", f"docs/req/en/{doc_id[:2]}/{doc_id}-x.md"),
        ):
            with self.subTest(name=name):
                path = proj / "docs" / "req" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(_healthy_whole_body_text("req"), encoding="utf-8")

                result = self._invoke(f"docs/req/{name}")

                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn("layout violation: missing language directory", result.stdout)
                self.assertIn(f"correct path: {correct}", result.stdout)
                self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)

    def test_a_valid_sharded_doc_in_a_nested_project_is_linted(self):
        """(b) a valid sharded doc under the nested project's ``docs/`` is linted (exit 0)."""
        _mono, proj = self._nested()
        doc_id = self._doc_id()
        rel = f"docs/req/en/{doc_id[:2]}/{doc_id}-x.md"
        path = proj / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_healthy_whole_body_text("req"), encoding="utf-8")
        self.enterContext(contextlib.chdir(proj))

        result = self._invoke(rel)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_a_real_non_domain_archive_file_in_a_nested_project_is_skipped(self):
        """(c) every real ``docs/archive/`` file (copied from the repo's own archive tree, the
        ``docs/archive/sop/`` files included) under the nested project is skipped (exit 0)."""
        _mono, proj = self._nested()
        archive = _REPO_ROOT / "docs" / "archive"
        real_files = sorted(path for path in archive.rglob("*.md") if path.is_file())
        self.assertTrue(any(path.parent.name == "sop" for path in real_files), real_files)
        self.enterContext(contextlib.chdir(proj))
        for source in real_files:
            rel = source.relative_to(_REPO_ROOT)
            with self.subTest(rel=str(rel)):
                path = proj / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read_bytes())

                result = self._invoke(str(rel))

                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("summary: linted=0 failed=0 skipped=1 layout=0", result.stdout)

    def test_docs_directly_under_the_repo_root_stay_anchored_from_a_subdirectory(self):
        """(d) the working directory is a subdirectory of the repo root and the docs sit directly under
        the repo root: the repo-root anchor still applies (absolute and ``../``-relative paths)."""
        mono, _proj = self._nested()
        sub = mono / "sub"
        sub.mkdir()
        path = mono / "docs" / "req" / "foo.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_healthy_whole_body_text("req"), encoding="utf-8")
        self.enterContext(contextlib.chdir(sub))
        for given in (str(path.resolve()), "../docs/req/foo.md"):
            with self.subTest(given=given):
                result = self._invoke(given)

                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn("layout violation: missing language directory", result.stdout)
                self.assertIn("correct path: docs/req/en/<2-hex-shard>/foo.md", result.stdout)

    def test_a_working_directory_above_the_repo_never_anchors_a_docs_named_ancestor(self):
        """(e) the working directory sits ABOVE the repo, at the parent of an ancestor named ``docs``
        (``<tmp>`` over ``<tmp>/docs/repo/.git``): the working directory is no root candidate (it is
        outside the repo), so ``docs/repo/.specmgr/feat/feat-1-x/README.md`` is not anchored to the
        non-domain ``repo`` dir -- the broken feat README is inferred as ``feat`` and fails (exit 1),
        the Phase 180 E2 case kept closed (Decisions Made 2026-11-27, Phase 190)."""
        repo = self.tmp / "docs" / "repo"
        (repo / ".git").mkdir(parents=True)
        path = repo / ".specmgr" / "feat" / "feat-1-x" / "README.md"
        path.parent.mkdir(parents=True)
        path.write_text(_feat214_shaped_text(), encoding="utf-8")
        self.enterContext(contextlib.chdir(self.tmp))

        result = self._invoke("docs/repo/.specmgr/feat/feat-1-x/README.md")

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)


class TestLintAnchorRuleTable(unittest.TestCase):
    """feat-245 Phase 200 (Task 200.130; E1, G1, G2, I1 of review cycle 6): the docs-anchor rule is a PURE
    function of ``(resolved path, resolved working directory, the path's ``.git``-bearing ancestors)`` --
    ``commands.lint._anchor_rule`` -- so every layout is one table row here: no ``chdir``, no real ``.git``,
    no filesystem access at all. A new edge is a new row, not a new review cycle. Each row is
    ``(label, path, cwd, repo roots, expected layout, expected rooted)``."""

    _FEAT = (".specmgr", "feat", "feat-1-x")

    _ROWS: tuple[tuple[str, str, str, tuple[str, ...], tuple[str, tuple[str, ...]] | None, bool], ...] = (
        # --- one repo
        ("repo root with docs, misplaced", "/w/repo/docs/req/foo.md", "/w/repo", ("/w/repo",), ("req", ()), True),
        (
            "repo root with docs, valid shard",
            "/w/repo/docs/req/en/ab/x.md",
            "/w/repo",
            ("/w/repo",),
            ("req", ("en", "ab")),
            True,
        ),
        ("a file directly under docs is not anchored", "/w/repo/docs/x.md", "/w/repo", ("/w/repo",), None, False),
        (
            "a feat README is not anchored",
            "/w/repo/.specmgr/feat/feat-1-x/README.md",
            "/w/repo",
            ("/w/repo",),
            None,
            False,
        ),
        (
            "cwd in a subdirectory, docs at repo root",
            "/w/mono/docs/req/foo.md",
            "/w/mono/sub",
            ("/w/mono",),
            ("req", ()),
            True,
        ),
        (
            "cwd outside the repo, docs at repo root",
            "/w/mono/docs/req/foo.md",
            "/elsewhere",
            ("/w/mono",),
            ("req", ()),
            True,
        ),
        # --- nested project inside one repo (G2: the documented cwd dependence is the rooted flag only)
        (
            "nested project, cwd at project",
            "/w/mono/proj/docs/req/foo.md",
            "/w/mono/proj",
            ("/w/mono",),
            ("req", ()),
            True,
        ),
        (
            "nested project, cwd at repo root (G2)",
            "/w/mono/proj/docs/req/foo.md",
            "/w/mono",
            ("/w/mono",),
            ("req", ()),
            False,
        ),
        (
            "nested project, cwd inside its docs",
            "/w/mono/proj/docs/req/foo.md",
            "/w/mono/proj/docs",
            ("/w/mono",),
            ("req", ()),
            False,
        ),
        ("nested project, cwd above the repo", "/w/mono/proj/docs/req/foo.md", "/w", ("/w/mono",), ("req", ()), False),
        (
            "nested project archive, cwd at project: rooted (unconditional skip)",
            "/w/mono/proj/docs/archive/sop/README.md",
            "/w/mono/proj",
            ("/w/mono",),
            ("archive", ("sop",)),
            True,
        ),
        (
            "nested project archive, cwd at repo root (G2): un-rooted (conditional skip)",
            "/w/mono/proj/docs/archive/sop/README.md",
            "/w/mono",
            ("/w/mono",),
            ("archive", ("sop",)),
            False,
        ),
        # --- the Phase 180 E2 protection: a docs-named directory above the repo never anchors
        (
            "cwd above the repo (E2 pin e)",
            "/w/docs/repo/.specmgr/feat/feat-1-x/README.md",
            "/w",
            ("/w/docs/repo",),
            None,
            False,
        ),
        (
            "a docs-named ancestor above the repo, feat README, cwd at the repo (E2)",
            "/home/u/docs/repo/.specmgr/feat/feat-1-x/README.md",
            "/home/u/docs/repo",
            ("/home/u/docs/repo",),
            None,
            False,
        ),
        (
            "a docs-named ancestor above a repo named after a domain (E2)",
            "/home/u/docs/req/.specmgr/feat/feat-1-x/README.md",
            "/home/u",
            ("/home/u/docs/req",),
            None,
            False,
        ),
        (
            "the repo's own docs under a docs-named ancestor",
            "/w/docs/repo/docs/req/foo.md",
            "/w",
            ("/w/docs/repo",),
            ("req", ()),
            True,
        ),
        # --- more than one repo root (E1)
        (
            "docs tree that is itself a repo (E1): gated by the outer anchor, un-rooted",
            "/w/super/docs/req/foo.md",
            "/w/super",
            ("/w/super", "/w/super/docs"),
            ("req", ()),
            False,
        ),
        (
            "docs tree that is itself a repo, cwd inside it (E1): un-rooted",
            "/w/super/docs/req/foo.md",
            "/w/super/docs",
            ("/w/super", "/w/super/docs"),
            ("req", ()),
            False,
        ),
        (
            "docs tree that is itself a repo, archive file: un-rooted (conditional skip)",
            "/w/super/docs/archive/sop/README.md",
            "/w/super",
            ("/w/super", "/w/super/docs"),
            ("archive", ("sop",)),
            False,
        ),
        (
            "vendored repo under a superproject, its own docs",
            "/w/super/vendor/lib/docs/req/foo.md",
            "/w/super",
            ("/w/super", "/w/super/vendor/lib"),
            ("req", ()),
            True,
        ),
        (
            "vendored repo inside the superproject's docs domain dir (E1)",
            "/w/super/docs/req/vend/x.md",
            "/w/super",
            ("/w/super", "/w/super/docs/req/vend"),
            ("req", ("vend",)),
            False,
        ),
        (
            "a repo inside a superproject's docs tree, feat README (E2 under a dotfiles repo)",
            "/home/u/docs/repo/.specmgr/feat/feat-1-x/README.md",
            "/home/u",
            ("/home/u", "/home/u/docs/repo"),
            ("repo", _FEAT),
            False,
        ),
        (
            "a repo inside a superproject's docs tree, its own docs: the inner rooted anchor wins",
            "/home/u/docs/repo/docs/req/foo.md",
            "/home/u",
            ("/home/u", "/home/u/docs/repo"),
            ("req", ()),
            True,
        ),
        # --- no repo at all (G1)
        ("no repo, cwd at project", "/w/proj/docs/req/foo.md", "/w/proj", (), ("req", ()), True),
        ("no repo, cwd above the project (G1)", "/w/proj/docs/req/foo.md", "/w", (), ("req", ()), False),
        ("no repo, absolute path with cwd / (G1)", "/w/proj/docs/req/foo.md", "/", (), ("req", ()), False),
        ("no repo, path outside the cwd", "/w/proj/docs/req/foo.md", "/elsewhere", (), ("req", ()), False),
        (
            "no repo, a docs-named ancestor with a feat README: un-rooted (conditional skip, E2)",
            "/w/docs/repo/.specmgr/feat/feat-1-x/README.md",
            "/elsewhere",
            (),
            ("repo", _FEAT),
            False,
        ),
        ("no repo, no docs segment", "/w/specdocs/req/en/ab/x.md", "/w", (), None, False),
    )

    def test_every_layout_row(self):
        lint = importlib.import_module("biz.dfch.specmgr.commands.lint")
        for label, path, cwd, roots, layout, rooted in self._ROWS:
            with self.subTest(label=label):
                anchor = lint._anchor_rule(  # pylint: disable=protected-access
                    Path(path), Path(cwd), frozenset(Path(root) for root in roots)
                )

                self.assertEqual((anchor.layout, anchor.rooted), (layout, rooted))

    def test_the_rule_reads_the_working_directory_once_per_invocation(self):
        """I1: the one ``Path.cwd()`` read sits in the ``lint`` command body (resolved once, passed down);
        the rule and its helpers carry none."""
        tree = ast.parse(_LINT_PY.read_text(encoding="utf-8"))
        owners = [
            node.name
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and any(isinstance(sub, ast.Attribute) and sub.attr == "cwd" for sub in ast.walk(node))
        ]

        self.assertEqual(owners, ["lint"])


class TestLintDocsAnchorReviewCycle6(_LintTestBase):
    """feat-245 Phase 200 (Task 200.130): the CLI-level regression pins of review cycle 6, in the style of
    :class:`TestLintDocsAnchorNestedProject` (real directories, a real ``.git`` marker, ``chdir``). Before
    the fix (8d3025e8) only the NEAREST ``.git`` ancestor was a root and a path with a root candidate never
    took the last-``docs`` fallback, so E1, G1 and G2 below all exited 0 with ``linted=1``."""

    def _misplaced(self, base: Path) -> Path:
        path = base / "docs" / "req" / "foo.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_healthy_whole_body_text("req"), encoding="utf-8")
        return path

    def _assert_violation(self, result: Result) -> None:
        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("layout violation: missing language directory", result.stdout)
        self.assertIn("correct path: docs/req/en/<2-hex-shard>/foo.md", result.stdout)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)

    def _superproject(self, marker_is_file: bool) -> Path:
        """``<tmp>/super`` (a ``.git`` dir) whose ``docs`` tree is itself a repo: a submodule's ``.git``
        FILE, or a nested clone's ``.git`` DIRECTORY."""
        root = self.tmp / "super"
        (root / ".git").mkdir(parents=True, exist_ok=True)
        docs = root / "docs"
        docs.mkdir(exist_ok=True)
        if marker_is_file:
            (docs / ".git").write_text("gitdir: ../.git/modules/docs\n", encoding="utf-8")
        else:
            (docs / ".git").mkdir()
        return root

    def test_e1_a_docs_tree_that_is_itself_a_repo_keeps_the_placement_gate(self):
        """E1: ``<super>/.git`` + ``<super>/docs/.git``, run from ``<super>``: ``docs/req/foo.md`` is the
        missing-language-dir violation (exit 2), for a ``.git`` file and a ``.git`` directory, relative
        and absolute."""
        for marker_is_file in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                self.tmp = Path(tmp)
                root = self._superproject(marker_is_file)
                path = self._misplaced(root)
                with contextlib.chdir(root):
                    for given in ("docs/req/foo.md", str(path.resolve())):
                        with self.subTest(marker_is_file=marker_is_file, given=given):
                            self._assert_violation(self._invoke(given))

    def test_e1_a_real_archive_file_in_a_docs_tree_that_is_itself_a_repo_takes_the_conditional_skip(self):
        """A ``docs`` directory that is itself a repo root is the inner repo's ROOT, not its docs tree: the
        superproject's anchor is un-rooted (feat-245 Phase 210, Task 210.150 -- an outer repo's ``docs``
        directory only adds placement gating), so a real ``docs/archive/`` file is skipped only when no
        other rule matches -- a file whose parent is named after a type (``archive/sop/``) is linted."""
        root = self._superproject(True)
        archive = _REPO_ROOT / "docs" / "archive"
        real_files = sorted(path for path in archive.rglob("*.md") if path.is_file())
        self.assertTrue(any(path.parent.name == "sop" for path in real_files), real_files)
        self.enterContext(contextlib.chdir(root))
        for source in real_files:
            rel = source.relative_to(_REPO_ROOT)
            with self.subTest(rel=str(rel)):
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read_bytes())

                result = self._invoke(str(rel))

                if path.parent.name in ALL_DOMAINS:
                    # linted as that type (the archived README is no SOP and fails the parse, exit 1)
                    self.assertIn("summary: linted=1 failed=", result.stdout)
                    self.assertIn(" skipped=0 layout=0", result.stdout)
                else:
                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertIn("summary: linted=0 failed=0 skipped=1 layout=0", result.stdout)

    def test_e1_a_vendored_repo_under_a_superproject_keeps_the_placement_gate(self):
        """E1: ``<super>/.git`` + ``<super>/vendor/lib/.git``, run from ``<super>``: the vendored repo's own
        ``docs/req/foo.md`` is the violation; so is a file of a repo vendored INTO the superproject's
        ``docs/req/`` (``missing (valid) language directory``)."""
        root = self.tmp / "super"
        (root / ".git").mkdir(parents=True)
        lib = root / "vendor" / "lib"
        (lib / ".git").mkdir(parents=True)
        self._misplaced(lib)
        vend = root / "docs" / "req" / "vend"
        (vend / ".git").mkdir(parents=True)
        (vend / "x.md").write_text(_healthy_whole_body_text("req"), encoding="utf-8")
        self.enterContext(contextlib.chdir(root))

        self._assert_violation(self._invoke("vendor/lib/docs/req/foo.md"))
        result = self._invoke("docs/req/vend/x.md")

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("layout violation: missing (valid) language directory", result.stdout)

    def test_g1_without_a_repo_the_gate_holds_from_above_the_project(self):
        """G1: no ``.git`` anywhere; the misplaced ``<proj>/docs/req/foo.md`` is the violation from the
        project, from its parent (relative path), and as an absolute path from ``/``."""
        proj = self.tmp / "norepo" / "proj"
        path = self._misplaced(proj)
        for cwd, given in (
            (proj, "docs/req/foo.md"),
            (proj.parent, "proj/docs/req/foo.md"),
            (Path(path.anchor), str(path.resolve())),
        ):
            with self.subTest(cwd=str(cwd), given=given), contextlib.chdir(cwd):
                self._assert_violation(self._invoke(given))

    def test_g2_a_nested_project_is_placement_gated_from_the_repo_root(self):
        """G2: ``<mono>/.git``, docs at ``<mono>/proj/docs/``: the misplaced file is the violation from
        ``<mono>`` too (the un-rooted last-``docs`` anchor inside the repo), not only from ``<mono>/proj``."""
        mono = self.tmp / "mono"
        (mono / ".git").mkdir(parents=True)
        path = self._misplaced(mono / "proj")
        for cwd, given in ((mono, "proj/docs/req/foo.md"), (mono / "proj", "docs/req/foo.md"), (self.tmp, str(path))):
            with self.subTest(cwd=str(cwd), given=given), contextlib.chdir(cwd):
                self._assert_violation(self._invoke(given))

    def test_e2_stays_closed_under_a_superproject(self):
        """The Phase 180 E2 case with a repo ABOVE the ``docs``-named ancestor (a dotfiles ``<home>/.git``
        over ``<home>/docs/repo/.git``), run from ``<home>``: the outer anchor holds a nested repo, so it is
        un-rooted -- the broken feat README is inferred as ``feat`` and fails (exit 1), never skipped -- and
        the inner repo's own misplaced ``docs/req/foo.md`` is the violation."""
        home = self.tmp / "home"
        (home / ".git").mkdir(parents=True)
        repo = home / "docs" / "repo"
        (repo / ".git").mkdir(parents=True)
        readme = repo / ".specmgr" / "feat" / "feat-1-x" / "README.md"
        readme.parent.mkdir(parents=True)
        readme.write_text(_feat214_shaped_text(), encoding="utf-8")
        self._misplaced(repo)
        self.enterContext(contextlib.chdir(home))

        result = self._invoke("docs/repo/.specmgr/feat/feat-1-x/README.md")

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)
        self._assert_violation(self._invoke("docs/repo/docs/req/foo.md"))


class TestLintAnchorRuleTableReviewCycle7(unittest.TestCase):
    """feat-245 Phase 210 (Tasks 210.140, 210.150, 210.160): the rows review cycle 7 adds to the pure rule's
    table -- the precedence principle (E1, I1, G1), the configured docs root as an anchor input (CR6), and
    the documented limitations G3 and D2, each asserted as the behavior is today. Each row is ``(label,
    path, cwd, repo roots, configured docs root, expected layout, expected rooted, expected root name)``."""

    _FEAT = (".specmgr", "feat", "feat-1-x")

    _ROWS: tuple[
        tuple[str, str, str, tuple[str, ...], str | None, tuple[str, tuple[str, ...]] | None, bool, str], ...
    ] = (
        # --- E1: a spec repo whose root directory is named docs, inside another repo
        (
            "feat README of a docs-named repo under a superproject, cwd inside it (E1)",
            "/w/super/docs/.specmgr/feat/feat-1-x/README.md",
            "/w/super/docs",
            ("/w/super", "/w/super/docs"),
            None,
            (".specmgr", ("feat", "feat-1-x")),
            False,
            "docs",
        ),
        (
            "feat README of a docs-named repo under a superproject, cwd at the superproject (E1)",
            "/w/super/docs/.specmgr/feat/feat-1-x/README.md",
            "/w/super",
            ("/w/super", "/w/super/docs"),
            None,
            (".specmgr", ("feat", "feat-1-x")),
            False,
            "docs",
        ),
        (
            "the docs-named repo's own docs tree: the inner rooted anchor wins",
            "/w/super/docs/docs/req/foo.md",
            "/w/super",
            ("/w/super", "/w/super/docs"),
            None,
            ("req", ()),
            True,
            "docs",
        ),
        # --- CR6: the configured docs root is an anchor of its own, whatever it is named
        (
            "configured root, missing language dir",
            "/w/proj/specdocs/req/x.md",
            "/w/proj",
            ("/w/proj",),
            "/w/proj/specdocs",
            ("req", ()),
            True,
            "specdocs",
        ),
        (
            "configured root, missing shard dir",
            "/w/proj/specdocs/req/en/x.md",
            "/w/proj",
            ("/w/proj",),
            "/w/proj/specdocs",
            ("req", ("en",)),
            True,
            "specdocs",
        ),
        (
            "configured root, valid shard",
            "/w/proj/specdocs/req/en/ab/x.md",
            "/w/proj",
            ("/w/proj",),
            "/w/proj/specdocs",
            ("req", ("en", "ab")),
            True,
            "specdocs",
        ),
        (
            "configured root, non-domain dir: rooted (unconditional skip)",
            "/w/proj/specdocs/archive/sop/x.md",
            "/w/proj",
            ("/w/proj",),
            "/w/proj/specdocs",
            ("archive", ("sop",)),
            True,
            "specdocs",
        ),
        (
            "configured root, no repo, cwd elsewhere",
            "/w/proj/specdocs/req/x.md",
            "/elsewhere",
            (),
            "/w/proj/specdocs",
            ("req", ()),
            True,
            "specdocs",
        ),
        (
            "a file directly under the configured root is not anchored",
            "/w/proj/specdocs/x.md",
            "/w/proj",
            ("/w/proj",),
            "/w/proj/specdocs",
            None,
            False,
            "docs",
        ),
        (
            "a path outside the configured root keeps the docs rules",
            "/w/proj/docs/req/foo.md",
            "/w/proj",
            ("/w/proj",),
            "/w/proj/specdocs",
            ("req", ()),
            True,
            "docs",
        ),
        (
            "a configured root that is itself a repo root: placement gating only (un-rooted)",
            "/w/specs/req/x.md",
            "/w/specs",
            ("/w/specs",),
            "/w/specs",
            ("req", ()),
            False,
            "specs",
        ),
        (
            "a configured root that is itself a repo root, feat README: un-rooted (conditional skip)",
            "/w/specs/.specmgr/feat/feat-1-x/README.md",
            "/w/specs",
            ("/w/specs",),
            "/w/specs",
            (".specmgr", ("feat", "feat-1-x")),
            False,
            "specs",
        ),
        (
            "no configured root: an unnamed root is no anchor (the rows of the Phase 200 table are unchanged)",
            "/w/proj/specdocs/req/x.md",
            "/w/proj",
            ("/w/proj",),
            None,
            None,
            False,
            "docs",
        ),
        # --- documented limitations, as the behavior is today
        (
            "G3: a repo named after a uuid domain inside an outer repo's docs tree is gated by the outer anchor",
            "/w/super/docs/req/.specmgr/feat/feat-1-x/README.md",
            "/w/super/docs/req",
            ("/w/super", "/w/super/docs/req"),
            None,
            ("req", _FEAT),
            False,
            "docs",
        ),
        (
            "D2: no repo, cwd directly above a docs-named ancestor: rooted (feat READMEs below are skipped)",
            "/w/docs/repo/.specmgr/feat/feat-1-x/README.md",
            "/w",
            (),
            None,
            ("repo", _FEAT),
            True,
            "docs",
        ),
    )

    def test_every_layout_row(self):
        lint = importlib.import_module("biz.dfch.specmgr.commands.lint")
        for label, path, cwd, roots, docs_root, layout, rooted, root_name in self._ROWS:
            with self.subTest(label=label):
                anchor = lint._anchor_rule(  # pylint: disable=protected-access
                    Path(path),
                    Path(cwd),
                    frozenset(Path(root) for root in roots),
                    None if docs_root is None else Path(docs_root),
                )

                self.assertEqual((anchor.layout, anchor.rooted, anchor.root_name), (layout, rooted, root_name))

    def test_the_rule_reads_no_environment_and_the_registry_is_read_once_in_the_command_body(self):
        """Task 210.140: ``_anchor_rule`` stays pure -- the configured root is an input; the one call of
        ``_configured_docs_root`` sits in the ``lint`` command body."""
        tree = ast.parse(_LINT_PY.read_text(encoding="utf-8"))
        callers = [
            node.name
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and any(
                isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id == "_configured_docs_root"
                for sub in ast.walk(node)
            )
        ]
        rule = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_anchor_rule")
        rule_names = {sub.id for sub in ast.walk(rule) if isinstance(sub, ast.Name)}

        self.assertEqual(callers, ["lint"])
        self.assertFalse({"os", "reg", "typer"} & rule_names, rule_names)


class TestLintReviewCycle7(_LintTestBase):
    """feat-245 Phase 210: the CLI-level regression pins of review cycle 7 and of the first code review
    (CR1, CR3-CR7, E1) plus the documented limitation G2, each a reproduction observed on a8a7c3c2."""

    _DEADBEEF = "deadbeef-0000-4000-8000-000000000000"

    def _repo(self, name: str = "repo") -> Path:
        repo = self.tmp / name
        (repo / ".git").mkdir(parents=True)
        return repo

    def _doc_id(self, doc_type: str) -> str:
        return whole_body_domain(doc_type).parse_text(read_packaged_text(doc_type, "example")).frontmatter.id

    def _put(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    # --- CR1 (Task 210.110)

    def test_cr1_an_explicit_type_lints_a_file_under_a_non_domain_docs_directory(self):
        repo = self._repo()
        rel = "docs/archive/sop/README.md"
        self._put(repo / rel, (_REPO_ROOT / rel).read_text(encoding="utf-8"))
        self.enterContext(contextlib.chdir(repo))

        forced = self._invoke("--type", "sop", rel)
        inferred = self._invoke(rel)

        self.assertIn("summary: linted=1 failed=", forced.stdout)
        self.assertIn("skipped=0 layout=0", forced.stdout)
        self.assertEqual(inferred.exit_code, 0, inferred.output)
        self.assertIn("summary: linted=0 failed=0 skipped=1 layout=0", inferred.stdout)

    def test_cr1_an_explicit_type_reports_a_broken_file_under_a_non_domain_docs_directory(self):
        repo = self._repo()
        self._put(repo / "docs" / "archive" / "req" / "x.md", _broken_req_text())
        self.enterContext(contextlib.chdir(repo))

        result = self._invoke("--type", "req", "docs/archive/req/x.md")

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)

    # --- CR3 + CR7 (Task 210.120)

    def test_cr3_a_language_shaped_directory_equal_to_the_uuid_prefix_reports_both_readings(self):
        repo = self._repo()
        name = f"{self._DEADBEEF}-x.md"
        self._put(repo / "docs" / "gol" / "de" / name, _healthy_whole_body_text("gol"))
        self.enterContext(contextlib.chdir(repo))

        result = self._invoke(f"docs/gol/de/{name}")

        self.assertEqual(result.exit_code, 2, result.output)
        lines = result.stdout.splitlines()
        self.assertEqual(
            lines[0],
            f"✗ docs/gol/de/{name} (gol): layout violation: missing language directory (an 'en' document), or "
            f"missing shard directory (a 'de' variant); correct path: docs/gol/en/de/{name} (the 'en' document), "
            f"or docs/gol/de/de/{name} (the 'de' variant)",
        )
        self.assertEqual(
            lines[1],
            f"  move it: mkdir -p docs/gol/en/de && git mv docs/gol/de/{name} docs/gol/en/de/{name} (the 'en' "
            f"document), or: mkdir -p docs/gol/de/de && git mv docs/gol/de/{name} docs/gol/de/de/{name} (the 'de' "
            "variant)",
        )
        self.assertNotIn("repair via:", result.stdout)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=1", result.stdout)

    def test_cr3_the_unambiguous_cases_keep_the_single_hint(self):
        repo = self._repo()
        self.enterContext(contextlib.chdir(repo))
        cases = (
            # a language directory that is NOT the uuid prefix: one reading (the variant's missing shard)
            (f"docs/gol/fr/{self._DEADBEEF}-x.md", "missing shard directory", f"docs/gol/fr/de/{self._DEADBEEF}-x.md"),
            # the uuid-prefix directory under a language directory that is present: no violation at all
            ("docs/gol/de/foo.md", "missing shard directory", "docs/gol/de/<2-hex-shard>/foo.md"),
            (f"docs/gol/{self._DEADBEEF}-x.md", "missing language directory", f"docs/gol/en/de/{self._DEADBEEF}-x.md"),
        )
        for rel, kind, correct in cases:
            with self.subTest(rel=rel):
                self._put(repo / rel, _healthy_whole_body_text("gol"))

                result = self._invoke(rel)

                self.assertEqual(result.exit_code, 2, result.output)
                lines = result.stdout.splitlines()
                self.assertEqual(lines[0], f"✗ {rel} (gol): layout violation: {kind}; correct path: {correct}")
                self.assertEqual(
                    lines[1],
                    f"  move it: mkdir -p {shlex.quote(str(Path(correct).parent))} && git mv {rel} "
                    f"{shlex.quote(correct)}",
                )
                self.assertNotIn("repair via:", result.stdout)

    def test_cr7_the_move_target_follows_the_form_of_the_given_path(self):
        mono = self._repo("mono")
        path = self._put(mono / "proj" / "docs" / "req" / "en" / "foo.md", _healthy_whole_body_text("req"))
        (mono / "sub").mkdir()
        cases = (
            (mono, "proj/docs/req/en/foo.md", "proj/docs/req/en/<2-hex-shard>/foo.md"),
            (mono, str(path), f"{path.parent}/<2-hex-shard>/foo.md"),
            (mono / "sub", "../proj/docs/req/en/foo.md", f"{path.parent.resolve()}/<2-hex-shard>/foo.md"),
            (path.parent, "foo.md", f"{path.parent.resolve()}/<2-hex-shard>/foo.md"),
        )
        for cwd, given, target in cases:
            with self.subTest(cwd=str(cwd), given=given), contextlib.chdir(cwd):
                result = self._invoke(given)

                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn(
                    "layout violation: missing shard directory; correct path: docs/req/en/<2-hex-shard>/foo.md",
                    result.stdout,
                )
                self.assertIn(
                    f"\n  move it: mkdir -p {shlex.quote(str(Path(target).parent))} && git mv {given} "
                    f"{shlex.quote(target)}\n",
                    result.stdout,
                )

    def test_cr7_a_parse_failure_keeps_the_repair_pointer(self):
        repo = self._repo()
        doc_id = self._doc_id("req")
        rel = f"docs/req/en/{doc_id[:2]}/{doc_id}-x.md"
        self._put(repo / rel, _broken_req_text())
        self.enterContext(contextlib.chdir(repo))

        result = self._invoke(rel)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(f"\n  repair via: /repair req {doc_id}\n", result.stdout)
        self.assertNotIn("move it:", result.stdout)

    # --- CR4 + CR5 (Task 210.130)

    def _seed_domain(self, domain_dir: Path, doc_type: str) -> None:
        doc_id = self._doc_id(doc_type)
        self._put(domain_dir / "en" / doc_id[:2] / f"{doc_id}-x.md", _healthy_whole_body_text(doc_type))
        self._put(domain_dir / "de" / doc_id[:2] / f"{doc_id}-x.md", _de_variant_text(doc_type))

    def _dir_sweep(self, doc_type: str, directory: Path) -> Result:
        # the configured docs root is elsewhere: --dir is classified by its own content
        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "elsewhere")}):
            return self._invoke("--type", doc_type, "--dir", str(directory))

    def test_cr4_dir_on_a_domain_directory_lints_every_language(self):
        domain_dir = self.tmp / "docs" / "req"
        self._seed_domain(domain_dir, "req")

        result = self._dir_sweep("req", domain_dir)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=2 failed=0 skipped=0 layout=0", result.stdout)

    def test_cr4_dir_on_a_domain_directory_reports_a_broken_variant(self):
        domain_dir = self.tmp / "docs" / "dec"
        self._seed_domain(domain_dir, "dec")
        doc_id = self._doc_id("dec")
        broken = domain_dir / "de" / doc_id[:2] / f"{doc_id}-x.md"
        broken.write_text(_de_variant_text("dec").replace("status: accepted", "status: [broken", 1), encoding="utf-8")

        result = self._dir_sweep("dec", domain_dir)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(str(broken), result.stdout)
        self.assertIn("summary: linted=2 failed=1 skipped=0 layout=0", result.stdout)

    def test_cr5_dir_on_a_variant_language_directory_outside_the_configured_root_parses_with_its_table(self):
        domain_dir = self.tmp / "other" / "specdocs" / "dec"
        self._seed_domain(domain_dir, "dec")

        result = self._dir_sweep("dec", domain_dir / "de")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_dir_on_the_en_language_directory_still_works(self):
        domain_dir = self.tmp / "docs" / "req"
        self._seed_domain(domain_dir, "req")

        result = self._dir_sweep("req", domain_dir / "en")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_dir_on_a_language_directory_with_a_name_that_is_no_language_code_parses_canonical(self):
        doc_id = self._doc_id("req")
        sweep_dir = self.tmp / "sweep"
        self._put(sweep_dir / doc_id[:2] / f"{doc_id}-x.md", _healthy_whole_body_text("req"))

        result = self._dir_sweep("req", sweep_dir)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_cr4_dir_with_only_flat_md_files_is_a_usage_error(self):
        for rel in ("x.md", "en/x.md", "en/zz/x.md", "notes/deep/er/x.md"):
            with self.subTest(rel=rel), tempfile.TemporaryDirectory() as tmp:
                flat = Path(tmp) / "req"
                self._put(flat / rel, _healthy_whole_body_text("req"))

                result = self._dir_sweep("req", flat)

                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn("holds .md files but no document in the sharded layout", result.output)
                self.assertIn("<lang>/<2-hex-shard>/<file>.md", result.output)
                self.assertNotIn("summary:", result.stdout)

    def test_dir_that_is_empty_keeps_the_zero_document_summary_and_a_missing_one_is_a_usage_error(self):
        """feat-245 Phase 220 (CR11): the missing-directory half of this Task 210.130 pin changed from the
        0-document summary (exit 0) to the usage error (exit 2); the empty-directory half is unchanged."""
        empty = self.tmp / "empty"
        empty.mkdir()

        result = self._dir_sweep("req", empty)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=0 failed=0 skipped=0 layout=0", result.stdout)

        missing = self.tmp / "missing"

        result = self._dir_sweep("req", missing)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(f"--dir {missing}: no such directory or not a directory", result.output)
        self.assertNotIn("summary:", result.stdout)

    # --- CR6 (Task 210.140)

    def test_cr6_a_misplaced_document_under_a_configured_root_of_any_name_is_a_layout_violation(self):
        repo = self._repo()
        doc_id = self._doc_id("req")
        name = f"{doc_id}-x.md"
        text = _healthy_whole_body_text("req")
        self._put(repo / "specdocs" / "req" / name, text)
        self._put(repo / "specdocs" / "req" / "en" / name, text)
        self._put(repo / "specdocs" / "req" / "en" / doc_id[:2] / name, text)
        self._put(repo / "specdocs" / "archive" / "sop" / "x.md", "anything")
        self.enterContext(contextlib.chdir(repo))
        for docs_dir in ("specdocs", str(repo / "specdocs")):
            with self.subTest(docs_dir=docs_dir), mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: docs_dir}):
                result = self._invoke("--skip-unrecognized", f"specdocs/req/{name}", f"specdocs/req/en/{name}")

                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn(
                    f"layout violation: missing language directory; correct path: specdocs/req/en/{doc_id[:2]}/{name}",
                    result.stdout,
                )
                self.assertIn(
                    f"layout violation: missing shard directory; correct path: specdocs/req/en/{doc_id[:2]}/{name}",
                    result.stdout,
                )
                self.assertIn(
                    f"\n  move it: mkdir -p specdocs/req/en/{doc_id[:2]} && git mv specdocs/req/{name} "
                    f"specdocs/req/en/{doc_id[:2]}/{name}\n",
                    result.stdout,
                )
                self.assertIn("summary: linted=0 failed=0 skipped=0 layout=2", result.stdout)

                valid = self._invoke(f"specdocs/req/en/{doc_id[:2]}/{name}")
                archive = self._invoke("specdocs/archive/sop/x.md")

                self.assertEqual(valid.exit_code, 0, valid.output)
                self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", valid.stdout)
                self.assertEqual(archive.exit_code, 0, archive.output)
                self.assertIn("summary: linted=0 failed=0 skipped=1 layout=0", archive.stdout)

    def test_cr6_without_a_configured_root_an_unnamed_root_keeps_the_parent_name_rule(self):
        repo = self._repo()
        doc_id = self._doc_id("req")
        self._put(repo / "specdocs" / "req" / f"{doc_id}-x.md", _healthy_whole_body_text("req"))
        self.enterContext(contextlib.chdir(repo))
        env = {key: value for key, value in os.environ.items() if key != DOCS_DIR_ENV_VAR}

        with mock.patch.dict(os.environ, env, clear=True):
            result = self._invoke(f"specdocs/req/{doc_id}-x.md")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_cr6_lint_keeps_working_when_the_configured_root_cannot_be_resolved(self):
        lint = importlib.import_module("biz.dfch.specmgr.commands.lint")
        reg = lint._registry_backed()  # pylint: disable=protected-access

        def _boom(_type_name: str) -> Path:
            raise RuntimeError("no docs root")

        broken = dataclasses.replace(reg, domain_base_dir=_boom)

        self.assertIsNone(lint._configured_docs_root(broken, self.tmp))  # pylint: disable=protected-access
        # the default root is no anchor of its own: the variable is cleared for this assertion, so the test
        # does not depend on the environment or a repo .env leaving it unset (feat-245 Phase 220, CR16)
        env = {key: value for key, value in os.environ.items() if key != DOCS_DIR_ENV_VAR}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertIsNone(lint._configured_docs_root(reg, self.tmp))  # pylint: disable=protected-access

    # --- E1 (Task 210.150)

    def test_e1_a_feat_readme_of_a_docs_named_repo_under_a_superproject_is_linted(self):
        superproject = self._repo("super")
        inner = superproject / "docs"
        (inner / ".git").mkdir(parents=True)
        broken = self._put(inner / ".specmgr" / "feat" / "feat-1-x" / "README.md", _feat214_shaped_text())
        healthy_text = _healthy_whole_body_text(FEAT)
        healthy_id = whole_body_domain(FEAT).parse_text(healthy_text).frontmatter.id
        healthy = self._put(inner / ".specmgr" / "feat" / healthy_id / "README.md", healthy_text)
        for cwd in (inner, superproject):
            with self.subTest(cwd=cwd.name), contextlib.chdir(cwd):
                broken_result = self._invoke(str(broken.relative_to(cwd)))
                healthy_result = self._invoke(str(healthy.relative_to(cwd)))

                self.assertEqual(broken_result.exit_code, 1, broken_result.output)
                self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", broken_result.stdout)
                self.assertIn("repair via: /repair feat feat-1-x", broken_result.stdout)
                self.assertEqual(healthy_result.exit_code, 0, healthy_result.output)
                self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", healthy_result.stdout)

    # --- G2, a documented limitation (Task 210.160)

    def test_g2_a_symlinked_docs_directory_is_judged_by_its_resolved_location(self):
        repo = self._repo()
        target = self.tmp / "elsewhere" / "specs"
        self._put(target / "req" / "foo.md", _healthy_whole_body_text("req"))
        (repo / "docs").symlink_to(target, target_is_directory=True)
        self.enterContext(contextlib.chdir(repo))
        env = {key: value for key, value in os.environ.items() if key != DOCS_DIR_ENV_VAR}

        with mock.patch.dict(os.environ, env, clear=True):
            result = self._invoke("docs/req/foo.md")

        # the limitation, as the behavior is today: no layout violation under the link
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)


def _git_free_env() -> dict[str, str]:
    """A copy of the environment without any ``GIT_*`` variable, plus a neutral git configuration.

    Every git (or shell) subprocess of this module must run with this environment and a ``cwd`` inside
    its own temporary repository. Inside a git hook (the pre-commit ``pytest`` hook of a real
    ``git commit``) git exports ``GIT_DIR``/``GIT_INDEX_FILE`` (and friends) to the whole process tree;
    with the inherited environment ``git init <tmp repo>`` and ``git -C <tmp repo> add .`` act on the
    REAL repository (observed: ``core.bare = true`` in the shared config, every tracked file staged as
    deleted). ``tests/conftest.py`` removes those variables session-wide as the second layer.
    """
    result = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    result["GIT_CONFIG_GLOBAL"] = os.devnull
    result["GIT_CONFIG_SYSTEM"] = os.devnull
    return result


def _run_isolated(command: list[str] | str, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run ``command`` (an argv list, or one shell command line) in ``cwd`` with :func:`_git_free_env`."""
    result = subprocess.run(
        command,
        shell=isinstance(command, str),
        cwd=cwd,
        env=_git_free_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    return result


def _git_isolated(cwd: Path, *args: str) -> str:
    """Run one git command in ``cwd`` through :func:`_run_isolated`; return its stdout (it must succeed)."""
    completed = _run_isolated(["git", *args], cwd)
    assert completed.returncode == 0, completed.stderr
    result = completed.stdout
    return result


class TestLintCodeReviewPhase220(_LintTestBase):
    """feat-245 Phase 220: the CLI-level regression pins of the code review of Phase 210 (CR10-CR13), each a
    reproduction observed on a829c8f9."""

    _DEADBEEF = "deadbeef-0000-4000-8000-000000000000"

    def _put(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _dir_sweep(self, doc_type: str, directory: Path) -> Result:
        # the configured docs root is elsewhere: --dir is classified by its own content
        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: str(self.tmp / "elsewhere")}):
            return self._invoke("--type", doc_type, "--dir", str(directory))

    def _language_dir_with_a_healthy_and_a_broken_document(self) -> tuple[Path, Path, Path]:
        language_dir = self.tmp / "docs" / "req" / "en"
        healthy = self._put(language_dir / "ab" / "healthy.md", _healthy_whole_body_text("req"))
        broken = self._put(language_dir / "ab" / "broken.md", _broken_req_text())
        return language_dir, healthy, broken

    # --- CR10 (Task 220.100)

    def test_cr10_a_stray_directory_nested_in_a_letters_only_shard_does_not_reclassify_the_language_directory(self):
        language_dir, _healthy, broken = self._language_dir_with_a_healthy_and_a_broken_document()
        stray = self._put(language_dir / "de" / "ad" / "stray.md", _healthy_whole_body_text("req"))

        result = self._dir_sweep("req", language_dir)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(f"✗ {broken} (req): ", result.stdout)
        self.assertNotIn(str(stray), result.stdout)  # too deep: not a document of the sweep
        self.assertIn("summary: linted=2 failed=1 skipped=0 layout=0", result.stdout)

    def test_cr10_an_empty_directory_nested_in_a_shard_does_not_hide_the_documents(self):
        language_dir, _healthy, broken = self._language_dir_with_a_healthy_and_a_broken_document()
        (language_dir / "ab" / "cd").mkdir()

        result = self._dir_sweep("req", language_dir)

        self.assertEqual(result.exit_code, 1, result.output)
        self.assertIn(f"✗ {broken} (req): ", result.stdout)
        self.assertIn("summary: linted=2 failed=1 skipped=0 layout=0", result.stdout)

    def test_cr10_a_language_directory_whose_shards_are_all_letters_only_is_one_language_directory(self):
        language_dir = self.tmp / "docs" / "req" / "en"
        for shard in ("de", "ab", "fa"):
            self._put(language_dir / shard / "x.md", _healthy_whole_body_text("req"))

        result = self._dir_sweep("req", language_dir)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=3 failed=0 skipped=0 layout=0", result.stdout)

    def test_cr10_a_variant_language_directory_with_letters_only_shards_parses_with_its_own_table(self):
        language_dir = self.tmp / "other" / "dec" / "de"
        for shard in ("de", "ab"):
            self._put(language_dir / shard / "x.md", _de_variant_text("dec"))
        self._put(language_dir / "de" / "ad" / "stray.md", "not a document")

        result = self._dir_sweep("dec", language_dir)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=2 failed=0 skipped=0 layout=0", result.stdout)

    def test_cr10_a_domain_directory_with_letters_only_language_and_shard_names_is_swept_in_every_language(self):
        domain_dir = self.tmp / "docs" / "dec"
        self._put(domain_dir / "en" / "de" / "x.md", _healthy_whole_body_text("dec"))
        self._put(domain_dir / "de" / "ab" / "x.md", _de_variant_text("dec"))
        (domain_dir / "de" / "ab" / "cd").mkdir()

        result = self._dir_sweep("dec", domain_dir)

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=2 failed=0 skipped=0 layout=0", result.stdout)

    def test_cr10_documents_in_both_readings_that_the_first_rule_cannot_settle_are_a_usage_error(self):
        # ``de/stray.md`` reads as a document of the shard ``de`` (one language directory), ``en/ab/x.md`` as a
        # document of the language ``en`` (a domain directory) -- and ``en`` is no shard name
        domain_dir = self.tmp / "docs" / "req"
        self._put(domain_dir / "en" / "ab" / "x.md", _healthy_whole_body_text("req"))
        stray = self._put(domain_dir / "de" / "stray.md", _broken_req_text())

        result = self._dir_sweep("req", domain_dir)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(f"--dir {domain_dir}: the directory holds documents in both readings", result.output)
        self.assertIn(f"({stray}: one language directory)", result.output)
        self.assertIn("(en: a domain directory)", result.output)
        self.assertIn(f"{domain_dir}/<lang>/<2-hex-shard>/<file>.md", result.output)
        self.assertIn(f"{domain_dir}/<2-hex-shard>/<file>.md", result.output)
        self.assertNotIn("summary:", result.stdout)

    # --- CR11 (Task 220.110)

    def test_cr11_a_dir_that_is_not_a_directory_is_a_usage_error(self):
        a_file = self._put(self.tmp / "docs" / "req" / "enn", "a file, not a directory")
        for doc_type in ("req", FEAT):
            for directory in (a_file, self.tmp / "docs" / "req" / "missing"):
                with self.subTest(doc_type=doc_type, directory=directory.name):
                    result = self._dir_sweep(doc_type, directory)

                    self.assertEqual(result.exit_code, 2, result.output)
                    self.assertIn(f"--dir {directory}: no such directory or not a directory", result.output)
                    self.assertNotIn("summary:", result.stdout)

    # --- CR12 (Task 220.120)

    def _assert_the_printed_move_command_works(self, repo: Path) -> str:
        """The CR12 flow in a fresh git repository ``repo``; returns the document's file name.

        Every git command -- and the printed shell command line -- runs through ``_run_isolated``.
        """
        repo.mkdir()
        _git_isolated(repo, "init", "--quiet", ".")
        name = f"{self._DEADBEEF}-a title.md"
        self._put(repo / "docs" / "req" / name, _healthy_whole_body_text("req"))
        _git_isolated(repo, "add", ".")
        self.enterContext(contextlib.chdir(repo))

        result = self._invoke(f"docs/req/{name}")

        self.assertEqual(result.exit_code, 2, result.output)
        lines = result.stdout.splitlines()
        self.assertEqual(
            lines[0],
            f"✗ docs/req/{name} (req): layout violation: missing language directory; correct path: "
            f"docs/req/en/de/{name}",
        )
        self.assertEqual(
            lines[1],
            f"  move it: mkdir -p docs/req/en/de && git mv 'docs/req/{name}' 'docs/req/en/de/{name}'",
        )
        self.assertFalse((repo / "docs" / "req" / "en").exists())  # the target directory is missing

        moved = _run_isolated(lines[1].removeprefix("  move it: "), repo)

        self.assertEqual(moved.returncode, 0, moved.stderr)
        self.assertTrue((repo / "docs" / "req" / "en" / "de" / name).is_file())
        self.assertFalse((repo / "docs" / "req" / name).exists())
        relinted = self._invoke(f"docs/req/en/de/{name}")
        self.assertEqual(relinted.exit_code, 0, relinted.output)
        return name

    def test_cr12_the_printed_move_command_creates_the_target_directory_and_quotes_its_paths(self):
        if shutil.which("git") is None:
            self.skipTest("git is not installed")

        self._assert_the_printed_move_command_works(self.tmp / "my repo")

    # --- the git isolation of the CR12 test (Phase 220 correction)

    def test_the_git_free_env_carries_no_git_variable_of_a_hook(self):
        polluted = {
            "GIT_DIR": "/nonexistent/decoy/.git",
            "GIT_INDEX_FILE": "/nonexistent/decoy/.git/index",
            "GIT_WORK_TREE": "/nonexistent/decoy",
            "GIT_PREFIX": "sub/",
            "GIT_AUTHOR_NAME": "somebody",
        }
        with mock.patch.dict(os.environ, polluted):
            env = _git_free_env()

        self.assertNotIn("GIT_DIR", env)
        self.assertNotIn("GIT_INDEX_FILE", env)
        self.assertEqual(
            {name: value for name, value in env.items() if name.startswith("GIT_")},
            {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull},
        )
        self.assertEqual(env["PATH"], os.environ["PATH"])

    def test_the_session_guard_removes_the_repository_variables_of_a_hook(self):
        required = {
            "GIT_DIR",
            "GIT_INDEX_FILE",
            "GIT_WORK_TREE",
            "GIT_PREFIX",
            "GIT_COMMON_DIR",
            "GIT_OBJECT_DIRECTORY",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES",
            "GIT_NAMESPACE",
        }
        self.assertLessEqual(required, set(conftest.HOOK_GIT_VARIABLES))
        # the import-time call already ran in this very process (main process or xdist worker)
        self.assertEqual([name for name in conftest.HOOK_GIT_VARIABLES if name in os.environ], [])

        with mock.patch.dict(os.environ, {name: "/nonexistent/decoy" for name in required}):
            removed = conftest.drop_hook_git_environment()

            self.assertEqual(set(removed), required)
            self.assertEqual([name for name in required if name in os.environ], [])

    def test_cr12_git_commands_never_reach_the_repository_a_hook_environment_points_at(self):
        # The reproduction of the incident, against a throwaway DECOY only: GIT_DIR/GIT_INDEX_FILE point
        # at a linked worktree of the decoy (the shape of this repository's own worktrees), exactly as a
        # commit hook exports them. The decoy must stay byte-identical; the temp repo gets the changes.
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        decoy = self.tmp / "decoy"
        decoy_worktree = self.tmp / "decoy-worktree"
        decoy.mkdir()
        _git_isolated(decoy, "init", "--quiet", ".")
        self._put(decoy / "tracked.txt", "tracked\n")
        _git_isolated(decoy, "add", "tracked.txt")
        _git_isolated(decoy, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "init")
        _git_isolated(decoy, "worktree", "add", "--quiet", "-b", "decoy-branch", str(decoy_worktree))
        git_dir = decoy / ".git" / "worktrees" / decoy_worktree.name
        self.assertTrue((git_dir / "index").is_file())

        def snapshot() -> dict[str, object]:
            return {
                "config": (decoy / ".git" / "config").read_bytes(),
                "main index": (decoy / ".git" / "index").read_bytes(),
                "worktree index": (git_dir / "index").read_bytes(),
                "main entries": _git_isolated(decoy, "--no-optional-locks", "ls-files", "-s"),
                "worktree entries": _git_isolated(decoy_worktree, "--no-optional-locks", "ls-files", "-s"),
                "main status": _git_isolated(decoy, "--no-optional-locks", "status", "--porcelain"),
                "worktree status": _git_isolated(decoy_worktree, "--no-optional-locks", "status", "--porcelain"),
                "refs": _git_isolated(decoy, "for-each-ref"),
            }

        before = snapshot()
        self.assertIn(b"bare = false", before["config"])
        repo = self.tmp / "my repo"
        hook_environment = {"GIT_DIR": str(git_dir), "GIT_INDEX_FILE": str(git_dir / "index")}
        with mock.patch.dict(os.environ, hook_environment):
            name = self._assert_the_printed_move_command_works(repo)
            # the control: this environment does redirect an unsanitized git call to the decoy (read-only)
            inherited = subprocess.run(
                ["git", "rev-parse", "--absolute-git-dir"], cwd=repo, capture_output=True, text=True, check=True
            )
            isolated = _git_isolated(repo, "rev-parse", "--absolute-git-dir")

        self.assertEqual(Path(inherited.stdout.strip()).resolve(), git_dir.resolve())
        self.assertEqual(Path(isolated.strip()).resolve(), (repo / ".git").resolve())
        self.assertEqual(snapshot(), before)
        self.assertEqual(_git_isolated(repo, "ls-files", "-z"), f"docs/req/en/de/{name}\0")
        self.assertNotIn("bare = true", (repo / ".git" / "config").read_text(encoding="utf-8"))

    def test_cr12_the_placeholder_target_of_a_file_without_a_uuid_is_quoted(self):
        repo = self.tmp / "repo"
        (repo / ".git").mkdir(parents=True)
        self._put(repo / "docs" / "req" / "en" / "foo.md", _healthy_whole_body_text("req"))
        self.enterContext(contextlib.chdir(repo))

        result = self._invoke("docs/req/en/foo.md")

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(
            "\n  move it: mkdir -p 'docs/req/en/<2-hex-shard>' && git mv docs/req/en/foo.md "
            "'docs/req/en/<2-hex-shard>/foo.md'\n",
            result.stdout,
        )

    # --- CR13, a documented limitation (Task 220.160)

    def test_cr13_a_relative_docs_root_is_resolved_against_the_working_directory(self):
        repo = self.tmp / "repo"
        (repo / ".git").mkdir(parents=True)
        (repo / "sub").mkdir()
        name = f"{self._DEADBEEF}-x.md"
        self._put(repo / "specdocs" / "req" / name, _healthy_whole_body_text("req"))
        cases = (
            # (working directory, SPECMGR_DOCS_DIR, the path as given, exit code, summary)
            (repo, "specdocs", f"specdocs/req/{name}", 2, "linted=0 failed=0 skipped=0 layout=1"),
            # the limitation, as the behavior is today: from another directory the relative root names
            # ``sub/specdocs``, the anchor is absent, and the misplaced file is linted by its parent name
            (repo / "sub", "specdocs", f"../specdocs/req/{name}", 0, "linted=1 failed=0 skipped=0 layout=0"),
            # an absolute value has no such dependence
            (
                repo / "sub",
                str(repo / "specdocs"),
                f"../specdocs/req/{name}",
                2,
                "linted=0 failed=0 skipped=0 layout=1",
            ),
        )
        for cwd, docs_dir, given, exit_code, summary in cases:
            with (
                self.subTest(cwd=cwd.name, docs_dir=docs_dir),
                contextlib.chdir(cwd),
                mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: docs_dir}),
            ):
                result = self._invoke(given)

                self.assertEqual(result.exit_code, exit_code, result.output)
                self.assertIn(f"summary: {summary}", result.stdout)


class TestLintShardedShapeIsRootNameIndependent(_LintTestBase):
    """feat-245 Phase 180 (Task 180.140, G2 = Option A): path mode recognises the sharded shape
    ``<domain>/<lang>/<2-hex>/<file>.md`` by SHAPE, under a ``SPECMGR_DOCS_DIR`` root of any name
    (``specdocs``) -- before the fix ``specdocs/req/en/ab/x.md`` was an unrecognized layout (exit 2,
    the parent-name rule saw the shard), and with ``--type`` a variant was canonical-parsed (a false
    failure, the D9 class Phase 160 fixed for the sweep only). The path-mode parse language is derived
    from the same position."""

    def _doc_id(self, doc_type: str) -> str:
        return whole_body_domain(doc_type).parse_text(read_packaged_text(doc_type, "example")).frontmatter.id

    def test_an_en_shard_file_under_an_unnamed_root_is_linted(self):
        doc_id = self._doc_id("req")
        path = self._write(f"specdocs/req/en/{doc_id[:2]}/{doc_id}-x.md", _healthy_whole_body_text("req"))

        result = self._invoke(str(path))

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_a_table_closed_variant_under_an_unnamed_root_parses_with_its_own_table(self):
        doc_id = self._doc_id("dec")
        path = self._write(f"specdocs/dec/de/{doc_id[:2]}/{doc_id}-x.md", _de_variant_text("dec"))
        for args in ((), ("--type", "dec")):
            with self.subTest(args=args):
                result = self._invoke(str(path), *args)

                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("summary: linted=1 failed=0 skipped=0 layout=0", result.stdout)

    def test_a_broken_variant_under_an_unnamed_root_still_fails(self):
        doc_id = self._doc_id("dec")
        broken = _de_variant_text("dec").replace("## Quelle", "## Völlig Falsch", 1)
        self.assertNotEqual(broken, _de_variant_text("dec"))
        path = self._write(f"specdocs/dec/de/{doc_id[:2]}/{doc_id}-x.md", broken)
        for args in ((), ("--type", "dec")):
            with self.subTest(args=args):
                result = self._invoke(str(path), *args)

                self.assertEqual(result.exit_code, 1, result.output)
                self.assertIn("summary: linted=1 failed=1 skipped=0 layout=0", result.stdout)


class TestLintImportSafeMirrorsMatchTheirSources(unittest.TestCase):
    """feat-245 Phase 180 (Task 180.210, S2): ``commands/lint.py``'s import-safe mirrors equal their
    sources (lazy import -- the sources sit behind the ``mcp`` extra), and the shard-dir pattern is
    derived from the same mirrored shard width the correct-path builder uses."""

    def test_mirrors_equal_their_sources(self):
        lint = importlib.import_module("biz.dfch.specmgr.commands.lint")
        from biz.dfch.specmgr.general.models.heading_table import DEFAULT_LANGUAGE  # noqa: PLC0415
        from biz.dfch.specmgr.general.tools._doc_paths import SHARD_DIGITS  # noqa: PLC0415
        from biz.dfch.specmgr.general.tools._path_safety import LANGUAGE_PATTERN  # noqa: PLC0415

        self.assertEqual(lint._LANG_DIR_PATTERN.pattern, LANGUAGE_PATTERN.pattern)  # pylint: disable=protected-access
        self.assertEqual(lint._SHARD_DIGITS, SHARD_DIGITS)  # pylint: disable=protected-access
        self.assertEqual(lint._DEFAULT_LANGUAGE, DEFAULT_LANGUAGE)  # pylint: disable=protected-access

    def test_the_two_shard_dir_patterns_accept_and_reject_the_same_samples(self):
        """feat-245 Phase 190 (Task 190.170, I1): ``lint.py``'s import-safe ``_SHARD_DIR_PATTERN`` and the read
        scan's own ``general/tools/_doc_paths._SHARD_DIR_PATTERN`` (both used with ``fullmatch``) agree on every
        sample, so the lint placement gate and the read scan cannot disagree on what a shard dir is."""
        lint = importlib.import_module("biz.dfch.specmgr.commands.lint")
        doc_paths = importlib.import_module("biz.dfch.specmgr.general.tools._doc_paths")
        lint_pattern = lint._SHARD_DIR_PATTERN  # pylint: disable=protected-access
        read_pattern = doc_paths._SHARD_DIR_PATTERN  # pylint: disable=protected-access
        expected = {"ab": True, "0f": True, "00": True, "AB": False, "zz": False, "a": False, "abc": False}
        for sample, accepted in expected.items():
            with self.subTest(sample=sample):
                self.assertEqual(lint_pattern.fullmatch(sample) is not None, accepted)
                self.assertEqual(read_pattern.fullmatch(sample) is not None, accepted)

    def test_the_shard_pattern_and_the_correct_path_derive_from_the_same_width(self):
        lint = importlib.import_module("biz.dfch.specmgr.commands.lint")

        width = lint._SHARD_DIGITS  # pylint: disable=protected-access
        pattern = lint._SHARD_DIR_PATTERN  # pylint: disable=protected-access
        self.assertIsNotNone(pattern.fullmatch("a" * width))
        self.assertIsNone(pattern.fullmatch("a" * (width + 1)))
        self.assertIsNone(pattern.fullmatch("a" * (width - 1)))
        doc_id = "deadbeef-0000-0000-0000-000000000000"
        correct = lint._correct_sharded_path("req", (), f"{doc_id}-x.md", doc_id)  # pylint: disable=protected-access
        shard = correct.split("/")[3]
        self.assertEqual(shard, doc_id[:width])
        self.assertIsNotNone(pattern.fullmatch(shard))


if __name__ == "__main__":
    unittest.main()
