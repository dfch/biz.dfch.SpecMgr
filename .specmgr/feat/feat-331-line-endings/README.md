---
classification: null
created: '2026-12-25T12:03:21.292+01:00'
id: feat-331-line-endings
status: planning
type: feat
updated: '2026-12-25T12:49:52.910+01:00'
version: 1.0.0
---

# Feature: Writers Produce LF Line Endings on Every Platform (Issue #331)

## Plan

### Overview

On Windows, specmgr 0.40.0 writes documents with CRLF line endings, even when the input has LF. The writers call `Path.write_text(text, encoding="utf-8")` without `newline=`, so Python translates every `\n` to `os.linesep` (`\r\n` on Windows). Git stores LF, so the working copy shows "CRLF will be replaced by LF" warnings, and under WSL 2 the files can show as modified.

There is a second source of CR: text that reaches a writer over MCP is never read from a file, so it is not normalized by a universal-newline read. The `content` of `create_<d>`, `update` and `create_svg`, and `edit`'s `new_str`, may carry `\r\n` or a lone `\r`; `validate` accepts such a body, and the writers store it byte for byte. On Windows such a body becomes `\r\r\n` today.

The survey of `src/` finds 26 `write_text(` call sites in 23 files and no other text-write form (no `open(..., "w")`, `Path.open("w")`, `io.open`, `os.fdopen`, `codecs.open`, `json.dump`, `print(file=...)` or text-mode `tempfile`; the only `tempfile` users, `plantuml/backends.py` and `plantuml/url.py`, write binary):

- 14 per-domain writers, one site each: `{dec,feat,gol,prb,qa,req,rsk,set,sop,sysrs,tsk,txt,uc,vcr}/tools/_write.py` (`feat`'s also serves `set_feat_id` through `write_feat_file`).
- `svg/tools/_write.py` (1, the temporary file of `write_svg_file`).
- `general/tools/mdformat.py` (1, the `mdformat` MCP tool).
- `commands/docs.py` (3), `commands/diagram.py` (2), and one each in `commands/{coverage_badge,harness_bundle,mcp_docs,mdformat,schema}.py`.

This feature makes every file that specmgr writes contain LF line endings only, on every platform and for every input, through one shared, stdlib-only helper that encodes the text itself and writes bytes, and adds an AST guard so that no new text write can bypass it.

### Requirements

- REQ-001: Every file that specmgr writes from text (MCP tools and CLI commands) contains LF line endings only, on every platform, whatever `os.linesep` is and whatever line endings the submitted text carries: the helper replaces every `\r\n` and every lone `\r` with `\n` before it writes.

- REQ-002: The policy is "always LF": a file that has CRLF line endings on disk is written with LF the next time specmgr writes it; specmgr does not detect or keep the existing line ending. A path that writes nothing does not count as a write: the `mdformat` MCP tool and the `specmgr mdformat` command write only when the formatted text differs from the text read (read with universal newlines), so an already formatted CRLF file stays CRLF.

- REQ-003: All text writes in `src/` go through one shared helper, `write_text_lf(path, text)`, in the new top-level private module `biz.dfch.specmgr._textio`. It normalizes the line endings (REQ-001), encodes the text as UTF-8 and writes it with `Path.write_bytes`, so no newline translation layer is involved. The module imports the standard library only (no `biz.dfch.specmgr.*`, no third-party import), so it is importable in a `[cli]`-only install (the `_envregistry` precedent).

- REQ-004: A test scans the Python modules under `src/` (AST) and fails, with one `<path>:<line>: <problem>; write text through biz.dfch.specmgr._textio.write_text_lf` line per finding, on: any call of an attribute named `write_text`; a call of `open`, `io.open`, `codecs.open`, `os.fdopen` or any `.open(...)` attribute whose mode is a string literal containing `w`, `a`, `x` or `+` without `b`, or whose mode is not a string literal (fail closed; a call without a mode argument is a read and passes); a call of `tempfile.NamedTemporaryFile`, `tempfile.TemporaryFile` or `tempfile.SpooledTemporaryFile` whose mode is not a binary string literal; and `print(...)` with a `file=` keyword. `_textio.py` is exempt by its path. `write_bytes` and binary modes pass everywhere.

- REQ-005: The change is byte-neutral for text without CR: every file written from such text is byte-identical to what 0.40.0 writes on Linux, so every existing golden, fixture and drift check passes unchanged. The only change on Linux is deliberate: submitted text that carries `\r\n` or a lone `\r` is now written with `\n`.

- REQ-006: The svg writer keeps its temporary-file-then-`os.replace` atomic write; only the write of the temporary file goes through the helper.

- REQ-007: The rule is documented where contributors look first: AGENTS.md and `.specmgr/conventions.md` say that text is written only through `write_text_lf` and binary data through `write_bytes`, and that `plantuml/` stays import-free and therefore writes binary only.

### Acceptance Criteria

- [ ] ACC-001: `biz.dfch.specmgr._textio` exists with `write_text_lf`, and a test pins its import graph to the standard library, reusing `_import_roots` from `tests/test_envregistry.py` (moved to a shared test helper if needed) rather than a third copy of that logic.

- [ ] ACC-002: Unit tests compare the bytes on disk with the expected bytes for LF, CRLF, lone CR and mixed input, for text with and without a final line break, for an empty text and for non-ASCII text: the result is the UTF-8 encoding of the text with every `\r\n` and lone `\r` replaced by `\n`. Since the helper writes bytes, the result does not depend on the platform, and the tests need no patching.

- [ ] ACC-003: All 26 sites call the helper, and the REQ-004 guard passes over `src/`. The guard's scanner function is tested on synthetic source strings (the `test_import_roots_flags_non_stdlib_and_resolves_relative_imports` precedent), without changing `src/`: one case per pattern of REQ-004 is flagged, with the fix text in the message, and `write_bytes`, binary modes, a read-mode `open` and `_textio.py` itself pass.

- [ ] ACC-004: One end-to-end test per writer family checks that the file on disk has LF only: a domain writer (`create_txt` and `update` with content that carries `\r\n` and a lone `\r`; `update` of a document stored with CRLF), the svg writer (`create_svg` with CRLF content), the `mdformat` MCP tool and the `specmgr mdformat` command (a CRLF file that is not yet formatted), and one CLI generator (`specmgr schema` or `specmgr docs` into a temporary directory). After each write the document still parses, and `get_<d>(raw=True)` returns text without CR.

- [ ] ACC-005: The svg test of ACC-004 also checks REQ-006: no temporary file is left in the directory after a successful write, and when the write of the temporary file fails (the helper patched to raise), the old file is unchanged and no temporary file is left.

- [ ] ACC-006: The full test suite, the `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` drift checks and `specmgr lint --all` pass on Linux, with no golden or fixture re-recorded.

- [ ] ACC-007: AGENTS.md (a short paragraph next to the `_envregistry` one) and `.specmgr/conventions.md` (a "Writing files" rule) say what REQ-007 asks, and `CHANGELOG.md` `[Unreleased]` records the fix under "Fixed" with a reference to issue #331.

### Scope

#### Included

- The new top-level private module `biz.dfch.specmgr._textio` with `write_text_lf`, with the SPDX header and docstrings.

- Moving the 26 text-write sites in `src/` (see the Overview) to the helper; `set_feat_id` is covered through `write_feat_file`.

- The AST guard test, the helper tests and the end-to-end tests of the acceptance criteria.

- Updating the svg writer's module docstring, which currently says its temporary file is written with `write_text(text, encoding="utf-8")` "so line endings are handled identically".

- AGENTS.md, `.specmgr/conventions.md` and `CHANGELOG.md` (REQ-007, ACC-007), and the regenerated `docs/api/` and `docs/GENERATED.md` in every phase that changes `src/` or adds a test file.

#### Explicitly Out Of Scope

- Keeping or detecting the existing line ending of a file (REQ-002 decides "always LF").

- The read side: reads keep `Path.read_text()` with universal newlines, which already reads CRLF as LF. Validation is unchanged too: `validate` and the content checks of the write tools still accept text with CR, which the write then normalizes.

- Console and stream output: `typer.echo`/`print` to stdout or stderr (for example `specmgr mdformat --dry-run` and `specmgr plantuml-encode`) and the MCP stdio transport. On Windows `sys.stdout` translates line endings too, but these are not files that specmgr writes.

- `tests/` and `evals/`: the guard scans `src/` only, and the text writes without `newline=` in `evals/` (for example `evals/agent-test/agent_test/environment.py` and `evals/c4-skills/c4_skills/runner.py`) are not changed. `scripts/` has no text writes.

- A Windows CI job (the matrix stays Ubuntu-only); the byte-level helper tests and the guard cover the defect.

- Repository-wide `.gitattributes` line-ending rules (`* text=auto eol=lf`).

- Rewriting existing files on disk that already have CRLF; they become LF the next time specmgr writes them.

- The status of DEC 917cd16a (still `draft` although the svg domain has shipped); this feature only cites it.

### Design Notes

`Path.write_text(text, encoding=...)` opens the file in text mode with `newline=None`, which translates every `\n` written to `os.linesep`. The C `_io` implementation that `Path.open` uses fixes that separator when Python is built and never reads `os.linesep`, so patching `os.linesep` in a test proves nothing about the code that ships. Encoding the text and writing bytes removes the translation layer entirely, so the helper behaves the same on every platform by construction and its tests are plain byte comparisons on Linux.

Helper sketch:

```python
def write_text_lf(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` as UTF-8 with LF line endings only, on every platform."""
    result = text.replace("\r\n", "\n").replace("\r", "\n")
    path.write_bytes(result.encode("utf-8"))
```

Why normalize CR, not only stop the translation: a universal-newline read already gives `\n` only, but text submitted over MCP (`create_<d>`, `update`, `edit`, `create_svg`) is never read from a file, and `validate` accepts a body with `\r\n` (checked: `validate(type="txt", full=True)` returns `valid=True`, and the frontmatter serializer keeps the `\r\n`). Without the normalization such a file would get an LF frontmatter and a CRLF body, and `edit`'s byte-exact `old_str` match would depend on how the text was submitted.

Consequences of the normalization, all harmless:

- The `DocCache` entry that a write warms is keyed by a content hash. When the written bytes differ from the validated text (submitted CR only), the next read misses once and parses again; it never returns a stale result.
- Markdown: CommonMark reads `\r\n`, `\r` and `\n` as the same line ending, so the parse of the written file equals the parse of the validated text.
- svg: rule `attribute-line-break` rejects a literal CR inside attribute values only; a CR in character data or between elements is accepted, which is why `_lines.line_breaks` counts `CRLF`, `CR` and `LF` as one line break each. After normalization, line numbers in the stored file can differ from those of the validated composed text, but the XML meaning is unchanged, since XML normalizes line endings when it parses. A file read from disk has no CR and is written unchanged.
- Frontmatter values: a CR inside a frontmatter value (for example a `classification` set with `set_classification`) is never written raw, since PyYAML's `safe_dump` emits such a string double-quoted with `\r` escaped (checked: `classification: "tab\tand\r\nbreaks"` holds no CR byte), so the normalization cannot change a value. The existing svg round-trip test of a `classification` with `\r\n` (`tests/svg/tools/test_set_status_classification_svg.py`) must stay green unchanged and pins this.
- `edit`: the feat-159 CRLF pin (`tests/general/tools/test_edit.py`, at the `_match_and_replace` unit level) stays valid; after this feature, a body that specmgr wrote never holds CR, so an `old_str` with LF line endings matches it.

The module lives at the top level, not in `general/tools/`, for the same reason as `_envregistry.py`: `general/tools/__init__.py` imports every `@mcp.tool()` module (and so `mcp`), and the CLI commands must work in a `[cli]`-only install. `plantuml/` is import-free (no `biz.dfch.specmgr.*` import), so it can never call the helper; it writes binary only today, so the guard and the import-free pin do not conflict.

The guard follows the `tests/models/md/test_render_cache.py` precedent (an AST scan of `src/` so that only `_markdown._render` calls `mdformat.text`). A static scan cannot know whether a receiver is a `Path`, so it matches by name and mode (REQ-004) and fails closed on a mode that is not a literal.

Generated documentation: the new module gets its own `docs/api/biz.dfch.specmgr._textio.md` page and a `docs/GENERATED.md` entry (as `_envregistry` has), the new test files change the test-file count that the `specmgr-docs-test-count` hook checks, and docstring edits change `docs/api/`. The pre-commit hooks block a commit with stale generated files, so `specmgr docs` runs in every phase, before its commit.

### Related Decisions

- DEC 917cd16a-6509-4428-b196-a3f250b379ca (DEC): the svg domain, whose writer comment claims line endings are handled identically to the markdown writers (status still `draft`).

- DEC 3c744957-494c-4afe-8490-f28c867357d7 (DEC): results byte-identical to the reference engine; this feature stays byte-neutral for text without CR (REQ-005).

### Task List

#### Phase 100: Shared Helper and Guard Baseline

- [ ] Task 100.100: Add `src/biz/dfch/specmgr/_textio.py` with `write_text_lf` (SPDX header, docstrings, type hints per `.specmgr/conventions.md`).

- [ ] Task 100.110: Add the helper byte tests (ACC-002) and the import-graph pin (ACC-001), sharing `_import_roots` with `tests/test_envregistry.py`.

- [ ] Task 100.120: Add the AST guard (REQ-004) with its synthetic-source scanner tests (ACC-003) and an explicit baseline allowlist of exactly the 26 known sites (path and line content), so the suite stays green in this phase; the test also fails when a listed site no longer exists, so the baseline can only shrink.

- [ ] Task 100.130: Run `specmgr docs` (new module page, `GENERATED.md` entry and test-file count) and the phase quality gate: ruff, vulture, pytest.

#### Phase 110: Migrate the Write Sites

- [ ] Task 110.100: Move the 14 per-domain `_write.py` writers to the helper.

- [ ] Task 110.110: Move `svg/tools/_write.write_svg_file` to the helper, keep the atomic replace, update its module docstring.

- [ ] Task 110.120: Move the `general/tools/mdformat.py` MCP tool to the helper.

- [ ] Task 110.130: Move the CLI commands to the helper: `commands/docs.py` (3 sites), `commands/diagram.py` (2), and `commands/{coverage_badge,harness_bundle,mcp_docs,mdformat,schema}.py` (1 each).

- [ ] Task 110.140: Empty the guard's baseline allowlist and remove it, so the guard runs without exceptions (ACC-003).

- [ ] Task 110.150: Run `specmgr docs` and the phase quality gate: ruff, vulture, pytest.

#### Phase 120: End-to-End Tests and Documentation

- [ ] Task 120.100: Add the end-to-end LF tests per writer family (ACC-004) and the svg atomic-write test (ACC-005).

- [ ] Task 120.110: Update AGENTS.md, `.specmgr/conventions.md` and `CHANGELOG.md` `[Unreleased]` (ACC-007).

- [ ] Task 120.120: Run `specmgr docs` and the full quality gate: ruff, vulture, pytest, the `mcp-docs`/`schema`/`harness-bundle` drift checks and `specmgr lint --all` (ACC-006).

## Progress

### Current Status

**As of 2026-12-25**: Planning. The plan is drafted from GitHub issue #331 and a survey of the 26 text-write sites in `src/`, and revised after a refinement review; no implementation has started.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-25 11:48:32.631Z - Revised after refinement review

Applied the findings of the `feat-refiner` review. The site count is corrected from 27 to 26 (the 27th was a docstring line) and listed per file. REQ-001 now normalizes CR in submitted MCP text too, with REQ-005 limited to text without CR. The helper writes bytes, and its tests are byte comparisons instead of the `_pyio`/`os.linesep` patch. REQ-004 names the guard's patterns and diagnostic, and Task 100.120 fixes the guard timing with a baseline allowlist. New ACC-005 covers the svg atomic write and new REQ-007/ACC-007 the documentation rule. The mdformat no-op path, console output, `tests/`, `evals/` and the DEC 917cd16a status are scoped out, and `specmgr docs` now runs in every phase.

#### 2026-12-25 11:02:49.986Z - Created

Feature plan created from GitHub issue #331. Owner decisions: always write LF (no line-ending preservation), fix all write sites including the CLI generators, and route every text write through one shared helper guarded by an AST scan test.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-25 11:48:32.631Z - Normalize CR and write bytes

The helper replaces `\r\n` and a lone `\r` with `\n` and writes the UTF-8 bytes with `write_bytes`. Text submitted over MCP is never read through a universal-newline read, so stopping the newline translation alone would still store CRLF bodies; normalizing makes the result independent of how the text arrived. Writing bytes removes the translation layer, so the behaviour is the same on every platform and the tests are plain byte comparisons. This changes bytes on Linux only for submitted text that carries CR (REQ-005).

#### 2026-12-25 11:02:49.986Z - Always LF through one shared helper

The writers always write LF, rather than keep the line ending a file already has: git stores LF, every read already normalizes to LF, and a deterministic output needs no byte-level read before each write. All text writes go through one stdlib-only helper, and an AST scan test keeps new code from writing text any other way.

### Related PRs / Commits

- [Issue #331](https://github.com/dfch/biz.dfch.SpecMgr/issues/331): Writers produce CRLF line endings on Windows (missing newline= in write_text).

### More Information

`.gitattributes` currently has one rule only: `tests/fixtures/svg/** -text`, so git never converts the line endings of the svg fixtures, which are compared byte for byte. This feature does not change it. The svg fixtures are read by the tests, not written by specmgr, so the helper does not touch them.
