---
classification: null
created: '2026-12-25T12:03:21.292+01:00'
id: feat-331-line-endings
status: review
type: feat
updated: '2026-12-26T14:11:46.853+01:00'
version: 1.0.0
---

# Feature: Writers Produce LF Line Endings on Every Platform (Issue #331)

## Plan

### Overview

On Windows, specmgr 0.40.0 writes documents with CRLF line endings, even when the input has LF. The writers call `Path.write_text(text, encoding="utf-8")` without `newline=`, so Python translates every `\n` to `os.linesep` (`\r\n` on Windows). Git stores LF, so the working copy shows "CRLF will be replaced by LF" warnings, and under WSL 2 the files can show as modified.

There is a second source of CR: text that reaches a writer without a universal-newline read. The `content` of `create_<d>`, `update` and `create_svg`, and `edit`'s `new_str`, may carry `\r\n` or a lone `\r`; `validate` accepts such a body, and the writers store it byte for byte (on Windows a submitted `\r\n` becomes `\r\r\n`, which every later read returns as two line breaks). Generated text can carry CR too: the diagram title override (`specmgr diagram refs --title`, `get_reference_diagram(title=...)`) is emitted as given, and the PlantUML label helpers pass a CR in it through, which breaks the emitted PlantUML line. An svg root `title` such as `<title>A&#13;B</title>` does not: the svg parser whitespace-normalizes the root title, so `&#13;` arrives as a space.

The survey of `src/` finds 26 `write_text(` call sites in 23 files and no other text-write form (no `open(..., "w")`, `Path.open("w")`, `io.open`, `os.fdopen`, `codecs.open`, `json.dump`, `print(file=...)`, `TextIOWrapper` or `mkstemp`; the only `open` is a read in `commands/docs.py`; the only `tempfile` users, `plantuml/backends.py` and `plantuml/url.py`, call `NamedTemporaryFile` without a mode, which is binary). Every path argument at the 26 sites is a `Path`:

- 14 per-domain writers, one site each: `{dec,feat,gol,prb,qa,req,rsk,set,sop,sysrs,tsk,txt,uc,vcr}/tools/_write.py` (`feat`'s also serves `set_feat_id` through `write_feat_file`).
- `svg/tools/_write.py` (1, the temporary file of `write_svg_file`).
- `general/tools/mdformat.py` (1, the `mdformat` MCP tool).
- `commands/docs.py` (3), `commands/diagram.py` (2), and one each in `commands/{coverage_badge,harness_bundle,mcp_docs,mdformat,schema}.py`.

This feature makes every file that specmgr writes contain LF line endings only, on every platform and for every input, through one shared, stdlib-only helper that encodes the text before it touches the file and writes bytes; it makes the PlantUML label helpers keep a CR from breaking a single-line emission; and it adds an AST guard, a lint that fails on the common text-write forms, so that a new `write_text` or text-mode `open` in `src/` is caught.

### Requirements

- REQ-001: Every file that specmgr writes from text (MCP tools and CLI commands) contains LF line endings only, on every platform, whatever `os.linesep` is and whatever line endings the text carries, whether submitted or generated: the helper replaces every `\r\n` and every lone `\r` with `\n` before it writes.

- REQ-002: The policy is "always LF": a file that has CRLF line endings on disk is written with LF the next time specmgr writes it; specmgr does not detect or keep the existing line ending. A path that writes nothing does not count as a write: the `mdformat` MCP tool and the `specmgr mdformat` command write only when the formatted text differs from the text read (read with universal newlines), so an already formatted CRLF file stays CRLF.

- REQ-003: All text writes in `src/` go through one shared helper, `write_text_lf(path, text)`, in the new top-level private module `biz.dfch.specmgr._textio`. It normalizes the line endings (REQ-001), encodes the whole text as UTF-8 and only then writes it with `Path.write_bytes`, so no newline translation layer is involved and an encoding failure (for example a lone surrogate, which `validate` accepts) raises `UnicodeEncodeError` before the target file is opened, leaving an existing file unchanged. (`Path.write_text` truncates the file first and then raises, so an `update` with such a body empties the stored document today.) The module imports the standard library only (no `biz.dfch.specmgr.*`, no third-party import), so it is importable in a `[cli]`-only install (the `_envregistry` precedent).

- REQ-004: A test scans the Python modules under `src/` (AST, names resolved through the module's imports) as a lint for the text-write forms that a contributor would plausibly type, and fails with one `<path>:<line>: <problem>; write text through biz.dfch.specmgr._textio.write_text_lf` line per finding. The rules in force: (a) any call of an attribute named `write_text`; (b) a call of `open`, `builtins.open`, `io.open`, `codecs.open`, `os.fdopen`, `gzip.open`, `bz2.open` or `lzma.open` whose mode (the second positional argument or `mode=`) is a text write mode, or is present but not a string literal; (c) a call of any other `.open(...)` attribute with the same mode rule, the mode being the first positional argument or `mode=` (the `Path.open` signature), and for a receiver that an import binds also the second positional argument when the first is a literal that is not a mode; `os.open`, `tarfile.open`, `webbrowser.open`, `shelve.open`, `dbm.open` and `wave.open` pass when an import of that module binds the receiver or the name; (d) a call of `tempfile.NamedTemporaryFile`, `tempfile.TemporaryFile` or `tempfile.SpooledTemporaryFile` whose mode is present and is not a binary string literal; (e) `print(...)` with a `file=` keyword other than `sys.stdout` or `sys.stderr`; (f) any call of `io.TextIOWrapper` or `_io.TextIOWrapper`. A string literal is a mode only when it is non-empty and every character is one of `rwxabt+U`; a mode that is not a literal fails closed; a dotted name matches only when an import binds its root name; `write_bytes` and binary modes pass; no module is exempt. The module docstring of `tests/test_text_write_guard.py` is the authoritative statement of these rules, with their argument positions and examples. Contract: the guard is a lint, not a proof of REQ-003. Whether every text write goes through the helper is a property of the bytes that reach the disk, and a scan of names cannot decide it; the helper's byte tests (ACC-002) and the end-to-end byte tests (ACC-004) prove the behaviour. A form that the rules do not name is outside the contract, is no defect of the guard and is no review finding; the guard gets a new rule only when such a form is found in `src/`. Examples outside the contract, not flagged: `path.write_bytes(text.encode("utf-8"))`, `os.open` without `os.O_BINARY` (on Windows a descriptor in the text mode of the C runtime), `tempfile.mkstemp(text=True)`, a function of another package that writes the text file itself (`frontmatter.dump(post, path)`), `logging.FileHandler`, and rebinding or indirection (`o = open; o(p, "w")`, `getattr(p, "write_text")(t)`). Restated 2026-12-26 (Phase 160): this text replaces the original requirement and its dated amendments of Phases 130, 140, 150 and 155; their history is in Updates and Decisions Made.

- REQ-005: The change is byte-neutral for text without CR, whatever its source: every file written from such text is byte-identical to what 0.40.0 writes on Linux, so every existing golden, fixture and drift check passes unchanged. The only change on Linux is deliberate: text that carries `\r\n` or a lone `\r` is now written with `\n` (REQ-001), and PlantUML labels escape a CR (REQ-008). Amended 2026-12-25 (Phase 130): routing the UC renderer's single-line emissions through `_single_line` (REQ-008) also changes the output for text with an LF and no CR: a soft-wrapped primary or secondary actor paragraph or `Related Use Cases` bullet, whose newline the actor and participant declarations, the edge labels and the unresolvable-reference note used to emit raw (breaking the PlantUML line, against the frozen UC rulebook §2.4), now renders as the two-character `\n`. A diagram committed from such a UC changes, and `specmgr diagram uc --check` reports it until it is regenerated; `CHANGELOG.md` records this.

- REQ-006: The svg writer keeps its temporary-file-then-`os.replace` atomic write; only the write of the temporary file goes through the helper.

- REQ-007: The rule is documented where contributors look first: AGENTS.md and `.specmgr/conventions.md` say that text is written only through `write_text_lf` and binary data through `write_bytes`, that stderr output uses `typer.echo(err=True)`, `print(file=sys.stderr)` or `sys.stderr.write(...)`, and that `plantuml/` stays import-free and therefore writes binary only. (Amended 2026-12-26, Phase 170: `sys.stderr.write(...)` is named too, since `commands/mcp.py` uses it.)

- REQ-008: Wherever the PlantUML renderers emit content on a single PlantUML line, a CR cannot break the line: the `_single_line` helpers in `general/models/reference_graph.py` and `uc/models/v2/renderer.py` first turn `\r\n` and a lone `\r` into `\n` and then emit every `\n` as the two-character `\n` escape. Every single-line emission of the UC renderer whose input can carry CR or LF goes through `_single_line`, as UC rulebook §2.4 already requires for declaration labels, usecase titles and edge labels. The two frozen rulebooks (`specmgr://uc/plantuml` §2.4, `specmgr://reference-graph` §5.1) record the CR rule as a dated amendment note.

### Acceptance Criteria

- [x] ACC-001: `biz.dfch.specmgr._textio` exists with `write_text_lf`, and a test pins its import graph to the standard library, reusing `_import_roots` from `tests/test_envregistry.py` (moved to a shared test helper if needed) rather than a third copy of that logic.

- [x] ACC-002: Unit tests compare the bytes on disk with the expected bytes for LF, CRLF, lone CR and mixed input, for text with and without a final line break, for an empty text and for non-ASCII text: the result is the UTF-8 encoding of the text with every `\r\n` and lone `\r` replaced by `\n`. A text with a lone surrogate raises `UnicodeEncodeError`, and an existing target file keeps its bytes. Since the helper writes bytes, the result does not depend on the platform, and the tests need no patching.

- [x] ACC-003: All 26 sites call the helper, and the REQ-004 guard passes over `src/` without exceptions, the two `plantuml/` `NamedTemporaryFile(prefix=..., suffix=..., delete=False)` calls included. The guard's scanner function is tested on synthetic source strings (the `test_import_roots_flags_non_stdlib_and_resolves_relative_imports` precedent), without changing `src/`: one flagged case per rule of REQ-004, with the fix text in the message (mode as positional argument and as keyword, a non-literal mode, aliased imports, a bare `NamedTemporaryFile` imported from `tempfile`), and passing cases for `write_bytes`, binary modes, a read-mode and a mode-less `open`, a mode-less `NamedTemporaryFile`, `print(file=sys.stderr)` and `_textio.py` itself, which the guard scans without an exemption (amended 2026-12-25, Phase 140).

- [x] ACC-004: End-to-end tests check the bytes on disk (`read_bytes()`), not a read surface, which normalizes anyway: (a) `create_txt` and `update` with content that carries `\r\n` and a lone `\r`, `update` of a document stored with CRLF, and `edit` with a `new_str` that carries `\r\n` each leave LF only, and the document still parses; (b) `update` with a body holding a lone surrogate fails, and the stored file keeps its bytes; (c) `create_svg` with CRLF content leaves LF only; (d) the `mdformat` MCP tool and the `specmgr mdformat` command write a CRLF file that is not yet formatted with LF, and leave an already formatted CRLF file byte-unchanged, the tool reporting `changed` false and the command exiting 0; (e) one CLI generator (`specmgr schema` or `specmgr docs` into a temporary directory) writes LF only.

- [x] ACC-005: The svg test of ACC-004 also checks REQ-006: no temporary file is left in the directory after a successful write, and when the write of the temporary file fails (the helper patched to raise), the old file is unchanged and no temporary file is left.

- [x] ACC-006: The full test suite, the `specmgr docs`/`mcp-docs`/`schema`/`harness-bundle` drift checks and `specmgr lint --all` pass on Linux, with no golden or fixture re-recorded except the rulebook pins of the REQ-008 amendment notes, if the rulebook tests pin those texts.

- [x] ACC-007: AGENTS.md (a short paragraph next to the `_envregistry` one) and `.specmgr/conventions.md` (a "Writing files" rule) say what REQ-007 asks, and `CHANGELOG.md` `[Unreleased]` records the fix under "Fixed" with a reference to issue #331, naming the lone-surrogate data loss and the PlantUML CR escape too.

- [x] ACC-008: Unit tests of both `_single_line` helpers cover `\r\n`, a lone `\r` and `\n` (each becomes the two-character `\n`), and an end-to-end test renders the reference diagram of a source document with `specmgr diagram refs <type> <id> --title $'T\r1\r\n2'`: the written file has no CR byte, its `@startuml` line is `@startuml T\n1\n2` on one line, `specmgr diagram refs ... --check` reports no diff right after the write, and `specmgr plantuml-check` (structure-only) passes on it. A test checks every single-line emission of the UC renderer that Task 115.110 routes through `_single_line` with a CR and an LF in its input.

### Scope

#### Included

- The new top-level private module `biz.dfch.specmgr._textio` with `write_text_lf`, with the SPDX header and docstrings.

- Moving the 26 text-write sites in `src/` (see the Overview) to the helper; `set_feat_id` is covered through `write_feat_file`.

- The CR escape of the two `_single_line` helpers, routing the UC renderer's single-line emissions through `_single_line` where their input can carry CR or LF, and the dated amendment notes in the two rulebooks (REQ-008).

- The AST guard test, the helper tests and the end-to-end tests of the acceptance criteria.

- Updating the svg writer's module docstring, which currently says its temporary file is written with `write_text(text, encoding="utf-8")` "so line endings are handled identically".

- AGENTS.md, `.specmgr/conventions.md` and `CHANGELOG.md` (REQ-007, ACC-007), and the regenerated `docs/api/` and `docs/GENERATED.md` in every phase that changes `src/` or adds a test file.

#### Explicitly Out Of Scope

- Keeping or detecting the existing line ending of a file (REQ-002 decides "always LF").

- The read side: reads keep `Path.read_text()` with universal newlines, which already reads CRLF as LF. Validation is unchanged too: `validate` and the content checks of the write tools still accept text with CR, which the write then normalizes, and still accept a lone surrogate, which the write now rejects without damage.

- Console and stream output: `typer.echo`/`print` to stdout or stderr (for example `specmgr mdformat --dry-run` and `specmgr plantuml-encode`) and the MCP stdio transport. On Windows `sys.stdout` translates line endings too, but these are not files that specmgr writes.

- `tests/` and `evals/`: the guard scans `src/` only, and the text writes without `newline=` in `evals/` (for example `evals/agent-test/agent_test/environment.py` and `evals/c4-skills/c4_skills/runner.py`) are not changed. `scripts/` has no text writes.

- Other PlantUML escapes: only CR is added to the single-line escaping; other control characters in labels are not handled.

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
    data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    path.write_bytes(data)
```

The order matters: the text is encoded before the file is opened. `Path.write_text` opens (and truncates) the file first and encodes while writing, so a lone surrogate, which `validate` accepts in a body sent as JSON `"\ud800"`, empties the stored document today. A later refactor to `open(..., "w", newline="\n")` would bring that back; ACC-002 and ACC-004 pin the order.

Why normalize CR, not only stop the translation: every read surface already returns `\n` only (the universal-newline `read_text` of `DocCache` and the svg reader, and `str.splitlines()` in the range-mode splice), so the tools see no difference. What changes is the bytes on disk: they no longer depend on how the text arrived, git sees no CRLF, and on Windows a submitted `\r\n` no longer becomes `\r\r\n`, which every read returns as two line breaks.

Consequences of the normalization, all harmless:

- `DocCache`: no writer fills the cache with the text it was given; every writer reads the file back from disk (`read_<d>(path)`, the universal-newline `read_text` in `general/tools/_doc_cache.py`), so the cache always sees the normalized bytes. There is no extra miss.
- Markdown: CommonMark reads `\r\n`, `\r` and `\n` as the same line ending, so the parse of the written file equals the parse of the validated text.
- svg: rule `attribute-line-break` rejects a literal CR inside attribute values only; a CR in character data or between elements is accepted, which is why `_lines.line_breaks` counts `CRLF`, `CR` and `LF` as one line break each. After normalization, line numbers in the stored file can differ from those of the validated composed text, but the XML meaning is unchanged, since XML normalizes line endings when it parses. A file read from disk has no CR and is written unchanged.
- Frontmatter values: a CR inside a frontmatter value (for example a `classification` set with `set_classification`) is never written raw, since PyYAML's `safe_dump` emits such a string double-quoted with `\r` escaped (checked: `classification: "tab\tand\r\nbreaks"` holds no CR byte), so the normalization cannot change a value. The existing svg round-trip test of a `classification` with `\r\n` (`tests/svg/tools/test_set_status_classification_svg.py`) must stay green unchanged and pins this.
- `edit`: the feat-159 CRLF pin (`tests/general/tools/test_edit.py`, at the `_match_and_replace` unit level) stays valid; reads already give LF, and after this feature the bytes on disk agree with them.

PlantUML labels (REQ-008): `_single_line` today escapes only `\n` (`general/models/reference_graph.py`, `uc/models/v2/renderer.py`), so a CR in the diagram title override (`specmgr diagram refs --title`, `get_reference_diagram(title=...)`), which is emitted as given, breaks the `@startuml` line (an svg root `title` cannot bring one in: the svg parser whitespace-normalizes it, so `&#13;` arrives as a space). Today `specmgr diagram refs --check` reports a permanent diff for such a file, because it compares a universal-newline read with the raw render. Without REQ-008 the helper would turn that raw CR into an LF in the middle of the line, which breaks it just as well. The fix normalizes CR to `\n` inside `_single_line` before the existing `\n` escape, so the rendered text has no CR and the write needs no normalization. The UC renderer emits several single-line contexts through `_sanitize` only (usecase and actor declarations, edge labels, `alt` conditions, `@startuml` titles), although UC rulebook §2.4 requires single-line escaping for declaration labels, usecase titles and edge labels; Task 115.110 checks which of these inputs can carry CR or LF and routes those through `_single_line`. Escaping is applied before truncation, as today.

The module lives at the top level, not in `general/tools/`, for the same reason as `_envregistry.py`: `general/tools/__init__.py` imports every `@mcp.tool()` module (and so `mcp`), and the CLI commands must work in a `[cli]`-only install. `plantuml/` is import-free (no `biz.dfch.specmgr.*` import), so it can never call the helper; it writes binary only (its `NamedTemporaryFile` calls take no mode, so the default `w+b` applies), and the guard passes them.

The guard follows the `tests/models/md/test_render_cache.py` precedent (an AST scan of `src/` that resolves imports, so that only `_markdown._render` calls `mdformat.text`). A static scan cannot know whether a receiver is a `Path`, so it matches by name, argument position and mode (REQ-004) and fails closed on a mode that is present but not a literal.

Generated documentation: the new module gets its own `docs/api/biz.dfch.specmgr._textio.md` page, as `_envregistry` has; `docs/GENERATED.md` lists only modules inside the package directories, so there it is only the test-file count that changes, which the `specmgr-docs-test-count` hook checks. Docstring edits change `docs/api/`. The pre-commit hooks block a commit with stale generated files, so `specmgr docs` runs in every phase, before its commit.

### Related Decisions

- DEC 917cd16a-6509-4428-b196-a3f250b379ca (DEC): the svg domain, whose writer comment claims line endings are handled identically to the markdown writers (status still `draft`).

- DEC 3c744957-494c-4afe-8490-f28c867357d7 (DEC): results byte-identical to the reference engine; this feature stays byte-neutral for text without CR (REQ-005).

### Task List

#### Phase 100: Shared Helper and Guard Baseline

- [x] Task 100.100: Add `src/biz/dfch/specmgr/_textio.py` with `write_text_lf` (SPDX header, docstrings, type hints per `.specmgr/conventions.md`), encoding before writing.

- [x] Task 100.110: Add the helper byte tests, including the lone-surrogate case (ACC-002), and the import-graph pin (ACC-001), sharing `_import_roots` with `tests/test_envregistry.py`.

- [x] Task 100.120: Add the AST guard (REQ-004) with its synthetic-source scanner tests (ACC-003) and an explicit baseline of exactly the 26 known `write_text` sites, kept as a count per (path, stripped line text), so the suite stays green in this phase; the test also fails when a listed site no longer exists or appears more often than counted, so the baseline can only shrink. The two `plantuml/` `NamedTemporaryFile` calls pass the rule and are not in the baseline.

- [x] Task 100.130: Run `specmgr docs` (the new module's `docs/api/` page and the test-file count in `docs/GENERATED.md`) and the phase quality gate: ruff, vulture, pytest.

#### Phase 110: Migrate the Write Sites

- [x] Task 110.100: Move the 14 per-domain `_write.py` writers to the helper.

- [x] Task 110.110: Move `svg/tools/_write.write_svg_file` to the helper, keep the atomic replace, update its module docstring.

- [x] Task 110.120: Move the `general/tools/mdformat.py` MCP tool to the helper.

- [x] Task 110.130: Move the CLI commands to the helper: `commands/docs.py` (3 sites), `commands/diagram.py` (2), and `commands/{coverage_badge,harness_bundle,mcp_docs,mdformat,schema}.py` (1 each).

- [x] Task 110.140: Empty the guard's baseline and remove it, so the guard runs without exceptions (ACC-003).

- [x] Task 110.150: Run `specmgr docs` and the phase quality gate: ruff, vulture, pytest.

#### Phase 115: CR in PlantUML Labels

- [x] Task 115.100: Make both `_single_line` helpers turn `\r\n` and a lone `\r` into `\n` before the existing `\n` escape, and update their docstrings (REQ-008).

- [x] Task 115.110: Check every single-line emission of the UC renderer that uses `_sanitize` only (the `@startuml` titles, participant, actor and usecase declarations, edge labels, the unresolved-reference note, `alt` conditions); route those whose input can carry CR or LF through `_single_line`, and record the result per emission in Decisions Made.

- [x] Task 115.120: Add a dated amendment note on the CR rule to UC rulebook §2.4 (`uc/data/uc_plantuml.md`) and reference-graph rulebook §5.1 (`general/data/general_reference_graph.md`); update the rulebook tests if they pin those texts.

- [x] Task 115.130: Add the label tests of ACC-008, run `specmgr docs` and the phase quality gate: ruff, vulture, pytest, and the existing UC and reference-graph golden tests unchanged.

#### Phase 120: End-to-End Tests and Documentation

- [x] Task 120.100: Add the end-to-end tests that read the bytes on disk (ACC-004), including the lone-surrogate `update`, the `edit` CRLF case and the formatted-CRLF no-write case, and the svg atomic-write test (ACC-005).

- [x] Task 120.110: Update AGENTS.md, `.specmgr/conventions.md` and `CHANGELOG.md` `[Unreleased]` (ACC-007).

- [x] Task 120.120: Run `specmgr docs` and the full quality gate: ruff, vulture, pytest, the `mcp-docs`/`schema`/`harness-bundle` drift checks and `specmgr lint --all` (ACC-006).

#### Phase 130: Post-Review Fixes

- [x] Task 130.100: Record the UC LF-escape output change (D1): CHANGELOG `[Unreleased]` entry and a REQ-005 amendment.

- [x] Task 130.110: Route the five heading-sourced UC emissions through `_single_line` and reword the UC rulebook §2.4 amendment note (D2).

- [x] Task 130.120: Correct REQ-004 (d)'s `SpooledTemporaryFile` mode position and the accepted false-positive wording (D3).

- [x] Task 130.130: Create the feature folder in `write_feat_file` only after the text is encoded, with a `create_feat` lone-surrogate test whose retry with the same id succeeds; align the CHANGELOG and AGENTS.md wording (G1).

- [x] Task 130.140: Run `specmgr docs` and the full quality gate.

#### Phase 140: Guard Hardening

- [x] Task 140.100: Flag `io.TextIOWrapper` and `builtins.open` in the guard, and list `logging.FileHandler` as a known limit (G2).

- [x] Task 140.110: Treat a literal that is not a mode as no mode in rule (c) (I1).

- [x] Task 140.120: Remove the `_textio.py` exemption from the guard (I2).

- [x] Task 140.130: Rename `test_textio_module_exists_and_is_exempt` and type `import_roots`'s node as `ast.AST` (S1, S2).

- [x] Task 140.140: Amend REQ-004, update AGENTS.md, run `specmgr docs` and the full quality gate.

#### Phase 150: Guard Soundness for Module-Level open

- [x] Task 150.100: Resolve `gzip.open`, `bz2.open` and `lzma.open` like `open` with the mode as the second argument, with flagged and passing tests (E1).

- [x] Task 150.110: List the static-scan limits, correct the `ValueError` justification and mark the superseded REQ-004 sentences (G1, D1, D2).

- [x] Task 150.120: Use `_textio.ENCODING` for the pre-check in `write_feat_file` (S1).

- [x] Task 150.130: Run `specmgr docs` and the full quality gate.

#### Phase 155: Import-Bound Binary-Only Receivers

- [x] Task 155.100: Apply the binary-only `open` exemption only when the receiver name is bound by an import of that module, with tests for local variables of the same name.

- [x] Task 155.105: Apply rule (b) to a dotted callable only when its root name is bound by an import; otherwise fall back to rule (c), with tests for local variables named like each rule (b) module.

- [x] Task 155.110: List the mode-like file name edge and the `gzip` `"w"` false positive as known limits.

- [x] Task 155.120: Run `specmgr docs` and the full quality gate.

#### Phase 160: Guard Contract and Documentation of Shipped Behaviour

- [x] Task 160.100: Restate REQ-004 once as the contract of a lint (the rules in force, what is outside the contract) and state the same contract in the guard's module docstring, `_textio.py`, AGENTS.md, `.specmgr/conventions.md` and `CHANGELOG.md`, without a change to the guard's code (S4, D3).

- [x] Task 160.110: Correct the statement that `os.open` never gives a text handle, in the guard's docstring and comment and in AGENTS.md.

- [x] Task 160.120: Qualify the "persisted byte-for-byte" claim in the 14 `create_<d>` tool docstrings, the 14 markdown writer docstrings and AGENTS.md (D1).

- [x] Task 160.130: Limit the encode-before-directory rule in AGENTS.md to a directory whose leftover changes a later call (D2).

- [x] Task 160.140: Add the feat-331 upgrade notes to `CHANGELOG.md` (I3).

- [x] Task 160.150: Run `specmgr docs` and the full quality gate.

#### Phase 170: Remaining Review Findings

- [x] Task 170.100: Derive the schema file count of the end-to-end test from the registered generators (S3).

- [x] Task 170.110: Name `sys.stderr.write(...)` in the stderr rule of AGENTS.md, `.specmgr/conventions.md` and REQ-007 (D5).

- [x] Task 170.120: Name the CR rule in the label rules of the reference-graph module docstring and in the `render_uc_diagram` docstring (I2).

- [x] Task 170.130: Run `specmgr docs` and the full quality gate.

## Progress

### Current Status

**As of 2026-12-26**: Remaining review findings done (Phase 170), ready to merge: the end-to-end test derives its schema file count, the stderr rule names `sys.stderr.write(...)`, and two PlantUML docstrings name the CR rule. Phase 160 before it: guard contract and documentation of shipped behaviour. The text-write guard is a lint for the common text-write forms, not a proof of REQ-003: REQ-004 is restated once with that contract, a form outside its rules is no defect and no review finding, and the guard's code is unchanged. The claims about shipped behaviour are corrected (the `create_<d>` and writer docstrings, AGENTS.md, the `CHANGELOG.md` upgrade notes). Phases 100, 110, 115, 120, 130, 140, 150, 155, 160 and 170 done. Before Phase 160: the binary-only `open` exemption and every dotted name of rules (b), (d) and (f) now need an import of that module, so a local variable named like the module (`tarfile = Path("x")`, `gzip = Path("x")`) is read as `Path.open`, and the import-then-rebinding case (module-wide import map), the mode-like file name edge and the conservative `gzip.open("x.gz", "w")` flag are listed as known limits (REQ-004 Phase 155 amendment). In Phase 150 the guard resolves `gzip.open`, `bz2.open` and `lzma.open` like `open` (mode second), reads the second argument of an imported module's `.open("file", mode)`, passes the binary-only standard-library `open` functions, and names rebinding and indirection as known limits; REQ-004 is amended (Phase 150) and its superseded Phase 130 wording is marked; `write_feat_file` takes its pre-check encoding from `_textio.ENCODING`. In Phase 140 the AST guard also flags `io.TextIOWrapper` and resolves `builtins.open` like `open`, a literal that is not a mode no longer counts as one, and `_textio.py` is scanned without an exemption; REQ-004 is amended to match. Earlier phases: the UC LF-escape output change is recorded in REQ-005 and `CHANGELOG.md`, every UC single-line context goes through `_single_line`, `create_feat` leaves no folder behind when the text cannot be encoded, every text write in `src/` goes through `write_text_lf` (AST guard without exceptions), both `_single_line` helpers escape CR, the end-to-end byte tests (`tests/test_line_endings_e2e.py`) and the documentation (AGENTS.md, `.specmgr/conventions.md`, `CHANGELOG.md`) are in place, and the full gate is green. ACC-001 to ACC-008 are met.

### Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-26T13:11:46.846Z - Phase 170 done: remaining review findings

Three findings of the fifth review that Phase 160 did not take are fixed, since each is a real defect of a test or of the documentation and is cheap to correct. S3: `tests/test_line_endings_e2e.py` compares the number of schema files with `len(commands.schema._GENERATORS)` instead of the literal 15, so a new domain no longer breaks a line-ending test. D5: the stderr rule in AGENTS.md and `.specmgr/conventions.md` names `sys.stderr.write(...)` next to `typer.echo(err=True)` and `print(file=sys.stderr)`, and REQ-007 is amended to match. The rule is widened and `commands/mcp.py` is not changed: its tests mock `sys.stderr.write`, and the form is console output like the other two. I2: the label rules in the module docstring of `general/models/reference_graph.py` say that a `\r\n` pair and a lone `\r` count as a newline, and the `render_uc_diagram` docstring in `uc/models/v2/renderer.py` says that the title is single-line escaped. Findings that stay closed: G1, G2 and S2 (forms outside the guard's contract) and S1 (the guard's code is not changed). I1 (a CLI test of `specmgr diagram uc --check` for a soft-wrapped use case) is not added: the renderer tests cover the output change, and the `--check` tests cover the comparison. I4 (an atomic replace in the helper) is out of scope and is recorded as follow-up issue #342. No behaviour changed: in `src/` only the two docstrings differ. Gate green: ruff format/check, vulture, license headers, `specmgr docs` (the two `docs/api/` pages), `mcp-docs` without diff, full pytest, `specmgr lint` of this README.

#### 2026-12-26T11:27:31.995Z - Phase 160 done: guard contract and documentation of shipped behaviour

A fifth review (2026-12-26) found no defect in shipped behaviour and again found forms that pass the guard, and a root-cause analysis of the review rounds gave the reason (see Decisions Made): REQ-004 asked a scan of names for a proof that it cannot give. This phase changes the claim, not the guard's code. REQ-004 is restated once: the rules in force, the contract of a lint, and examples of forms outside the contract; its dated amendments of Phases 130 to 155 are removed from the requirement (2816 characters, before 5939), and their history stays in Updates and Decisions Made. The same contract is in the module docstring of `tests/test_text_write_guard.py` (now the authoritative statement of the rules, which settles D3), in `_textio.py`, AGENTS.md, `.specmgr/conventions.md` and `CHANGELOG.md`; the Overview no longer says that no text write can bypass the helper. The statement that `os.open` never gives a text handle is corrected in the guard's docstring and comment and in AGENTS.md: it gives no text handle of Python's `io` layer, and on Windows a descriptor opened without `os.O_BINARY` is in the text mode of the C runtime; the guard does not read the flags, and the case is listed as outside the contract. The guard's docstring also lists `path.write_bytes(text.encode("utf-8"))`, `tempfile.mkstemp(text=True)` and `frontmatter.dump(post, path)` as outside the contract, moves the `gzip.open("x.gz", "w")` false positive out of the not-flagged list, and the comment of the second `test_unimported_dotted_names_are_not_resolved` now describes its assertions (D4). D1: the 14 `create_<d>` tool docstrings say that `content` is persisted as submitted with LF line endings only, the 14 markdown writer docstrings say that the written body may differ by trailing whitespace and line endings only, and the two AGENTS.md sentences on `dec` and `sop` writes name the LF exception. The module, parser and `_io` docstrings that use "byte-for-byte" for "not rendered back out from a parsed model" are unchanged. D2: the AGENTS.md rule on encoding before a directory is created is limited to a directory whose leftover changes a later call. I3: `CHANGELOG.md` "Upgrade notes" has a feat-331 block (a CRLF document becomes LF on its next write, submitted CR is stored as LF, a UC diagram from a soft-wrapped use case fails `--check` until regenerated). Review findings not taken: G1, G2 and S2 (forms outside the guard's contract), S1 (a redundant operand in the guard), S3 (the hard-coded domain count in the end-to-end test), D5 (the stderr rule and the `sys.stderr.write` in `commands/mcp.py`), I1 and I2 (a CLI test and two docstrings of the PlantUML renderers), I4 (an atomic replace in the helper, out of scope). No behaviour changed: in `src/` only docstrings changed (`git diff --stat -- src/`: the 14 `create_<d>.py`, the 14 markdown `_write.py` and `_textio.py`), and in `tests/test_text_write_guard.py` only the docstring and comments. Gate green: ruff format/check, vulture, license headers, `specmgr docs` (29 `docs/api/` pages of the edited docstrings), `mcp-docs` and `schema` without diff, full pytest (8475 passed, 18 skipped, as before), `specmgr lint` of this README.

#### 2026-12-26T09:38:38.379Z - Phase 155 done: import-bound binary-only receivers

`tests/test_text_write_guard.py` matched the Phase 150 binary-only list (`os.open`, `tarfile.open`, `webbrowser.open`, `shelve.open`, `dbm.open`, `wave.open`) by the receiver's spelling, so `tarfile = Path("x"); tarfile.open("w")` (and the same for `webbrowser`, `os`) passed. The new `_import_resolved_name` resolves a name only when an import binds its root name, and the exemption uses it; a receiver without a matching import falls back to rule (c) (the `Path.open` reading), and `C.tarfile.open("w")` stays flagged. New tests: flagged, a local variable named like each of the six modules, an unimported `tarfile.open("w")` and `C.tarfile.open("w")`; passing, `import tarfile as t; t.open("x.tar", "w")`, `from tarfile import open as topen`, `from os import open; open("p", "w")` and `import shelve, dbm, wave` calls (the existing Phase 150 cases pass unchanged). Task 155.105 (owner-approved extension): rule (b), (d) and (f) had the same spelling match, so `gzip = Path("x"); gzip.open("w")` (and the same for `io`, `codecs`, `bz2`, `lzma`, `builtins`) gave no finding, since rule (b) read the mode at index 1. The new `_callable_name` resolves a bare name through the imports or as itself (the builtin `open` and `print` need no import) and a dotted name only through `_import_resolved_name`; rules (b), (d), (f) and the binary-only list match it. New tests: flagged, a local `Path` named each of `gzip`, `bz2`, `lzma`, `io`, `codecs`, `builtins`, `os`, `tempfile` with `.open("w")`, and an unimported `gzip.open("w")`/`io.open("w")`; passing, `io.TextIOWrapper(h)` without an import (a name no import binds cannot be the standard-library wrapper). `from io import open`, `import io as x; x.open`, `from gzip import open as g`, `from tempfile import NamedTemporaryFile as N`, `import tempfile; tempfile.NamedTemporaryFile("w")` and every existing synthetic test behave as before. Known limits pinned by tests and listed in the module docstring, AGENTS.md and a REQ-004 Phase 155 amendment: an import-bound name rebound later still resolves through the import (`import os` then `os = Path("x")`, passes), also inside a function body, since the import map is module-wide, a file literally named like a read mode (`fsspec.open("r", "w")`, passes), and the conservative `gzip.open("x.gz", "w")` flag (write `"wb"`). `.specmgr/conventions.md` does not state the binary-only rule and is unchanged. No production code changed (`git diff --stat -- src/` empty). Gate green: ruff format/check, vulture, license headers, `specmgr docs` (no change), full pytest (8475 passed, 18 skipped; the guard over `src/` has no finding), `specmgr lint` of this README.

#### 2026-12-26T09:03:50.136Z - Phase 150 done: guard soundness for module-level open

E1: `tests/test_text_write_guard.py` adds `gzip.open`, `bz2.open` and `lzma.open` to the rule (b) callables with the mode at index 1, resolved through imports and aliases (`import gzip as g`, `from gzip import open as gz_open`, `from lzma import open`); before, rule (c) read `"out.gz"` as the mode, found no mode and let `gzip.open("out.gz", "wt")` pass. Under rule (c), when the receiver is a name an import binds and the first argument is a non-mode literal, the second argument is checked as the mode too (for example `fsspec.open("x.txt", "w")`); `os.open`, `tarfile.open`, `webbrowser.open`, `shelve.open`, `dbm.open` and `wave.open` pass whatever their arguments (see Decisions Made). New tests: flagged `gzip.open("out.gz", "wt")`, `lzma.open("x.xz", "at")`, `bz2.open(p, "wt")` (naming the text-write mode), `gzip.open("x.gz", mode="wt")`, `"xt"`, a non-literal mode, the aliased forms and an imported module's second argument; passing `gzip.open("x.gz", "wb")`, `gzip.open("x.gz")`, `bz2.open(p, "rb")`, `"rt"`, the six binary-only functions and their alias, and an imported module's read or mode-less call. G1: the module docstring, AGENTS.md and a REQ-004 Phase 150 amendment list rebinding and indirection (`o = open`, `wt = Path.write_text`, `getattr(p, "write_text")`, `functools.partial(open, mode="w")`) as known limits next to `logging.FileHandler`, and a test pins them as not flagged. D1: the Phase 130 sentence of REQ-004 is marked superseded by the Phase 140 amendment, and a new Decisions Made entry supersedes the Phase 100 note on rule (c)'s false positives. D2: the docstring, AGENTS.md and REQ-004 give the reason per rule: the rule (b)/(d) callables raise `ValueError` for an invalid mode, while under rule (c) a non-mode first argument is a file name or URL and the call counts as a read. `.specmgr/conventions.md` names the compression modules. S1: `feat/tools/_write.write_feat_file` pre-checks with `text.encode(ENCODING)` (imported from `..._textio`), behaviour unchanged. Skipped as optional polish: I1 (tightening the `PropertyMock` assertion) and I2 (inlining `_sanitize`). Gate green: ruff format/check, vulture, license headers, `specmgr docs` (no change), full pytest (8467 passed, 18 skipped), `git diff --stat -- src/` only `feat/tools/_write.py`, `specmgr lint` of this README.

#### 2026-12-25T22:11:41.859Z - Phase 140 done: guard hardening

G2: `tests/test_text_write_guard.py` gets rule (f), which flags every call that resolves to `io.TextIOWrapper` or `_io.TextIOWrapper` (aliases included) whatever its arguments, and adds `builtins.open` to the rule (b) callables, so `builtins.open(p, "w")` and `from builtins import open as o` are flagged and `builtins.open(p, "rb")` or without a mode passes (before, rule (c) flagged every `builtins.open` by its non-literal first argument). `logging.FileHandler` is not flagged; the module docstring and AGENTS.md name it as a known limit, and a test pins that. I1: a string literal is a mode only when it is non-empty and every character is one of `rwxabt+U`; any other literal is no mode under rules (b), (c) and (d) (see Decisions Made), and a non-literal mode still fails closed. I2: the `_textio.py` path exemption is removed; a synthetic `_textio.py` source with `open(p, "w", newline="\n")` is flagged, and the real `_textio.py` gives no finding. S1: `test_textio_module_exists_and_is_exempt` is now `test_textio_module_is_scanned_and_writes_bytes`. S2: `tests/_import_graph.import_roots` takes `node: ast.AST` (the `Any` import is gone). REQ-004 has a dated Phase 140 amendment and no longer names the exemption; ACC-003 says `_textio.py` passes without one. AGENTS.md and `.specmgr/conventions.md` (which also named the exemption) are updated. Review findings not taken here: I3 is skipped, since the guard proves the routing structurally and the helper's byte tests prove the output; I4 and a structured result for the lone-surrogate `UnicodeEncodeError` are deferred to separate GitHub issues (#339 for I4, #340 for the lone-surrogate result). No production code changed (`git diff --stat -- src/` empty). Gate green: ruff format/check, vulture, license headers, `specmgr docs` (no change), full pytest (8272 passed, 18 skipped), `specmgr lint` of this README.

#### 2026-12-25T14:17:03.467Z - Phase 130 done: post-review fixes

D1: `CHANGELOG.md` `[Unreleased]` (the feat-331 Fixed entry) records that the UC renderers now apply the frozen §2.4 escape to soft-wrapped text too, so a diagram committed from such a UC changes and `specmgr diagram uc --check` reports it; REQ-005 is amended to name this LF change. D2: the two `@startuml` titles, the two usecase declarations and the `alt` condition in `uc/models/v2/renderer.py` go through `_single_line`; the UC rulebook §2.4 amendment note now says every single-line context uses it (no frozen text changed); `TestHeadingSourcedSingleLineEmissions` in `tests/uc/models/v2/test_renderer.py` checks the five sites with CR and LF input (heading text patched on the model class, since a parsed heading holds neither; the `alt` regex lets only a CR through), and fails with the former `_sanitize` routing. D3: REQ-004 (d) names the `SpooledTemporaryFile(max_size, mode)` position and the accepted false positives describe rule (c)'s first-argument reading. G1: `feat/tools/_write.write_feat_file` encodes the composed text before it creates `<base>/<id>/`; `TestCreateFeatUnencodableBody` checks that `create_feat` with a lone surrogate raises `UnicodeEncodeError`, leaves no folder and that a retry with the same id succeeds (fails before the fix). `set_feat_id` and the generic `update`/`edit`/`set_status`/`set_classification` feat adapters write into an existing folder and behave as before. The 14 sharded domains create their shard (and language) directory in `sharded_doc_path`/`sharded_variant_path` before the write; an EN create gets a fresh uuid and a variant create guards by an id scan of the files, so the empty shard directory left by a failed create is harmless (feat-245 Phase 180) and is not changed. `AGENTS.md` and `CHANGELOG.md` say that a failed write leaves an existing file unchanged and, for a create, no new document. Gate green: ruff format/check, vulture, license headers, `specmgr docs` (only `docs/api/biz.dfch.specmgr.feat.tools._write.md`), `mcp-docs`/`schema`/`harness-bundle` without diff, full pytest (8266 passed, 18 skipped; nothing under `tests/fixtures/` changed), `specmgr lint` of this README.

#### 2026-12-25T13:53:40.372Z - Phase 120 done: end-to-end byte tests and documentation

Added `tests/test_line_endings_e2e.py` (15 tests, every check on `read_bytes()`): `create_txt`, whole-body and range `update`, `update` of a document stored with CRLF (both modes) and `edit` with `\r\n`/lone `\r` leave LF only and the document parses (ACC-004 a); `update` with a lone surrogate raises `UnicodeEncodeError` and the stored bytes are unchanged (b); `create_svg` and `update(type="svg")` with CRLF content leave LF only and no temporary file, and with `_write.write_text_lf` patched to write a partial temporary file and raise `OSError`, the old file is unchanged and no temporary file is left (c, ACC-005); the `mdformat` tool and `specmgr mdformat` write an unformatted CRLF file with LF and leave a formatted CRLF file byte-unchanged (`False`, exit 0; a test pins that the input really is formatted) (d); `specmgr schema --output-dir <tmp>` writes LF only (e). With the old `write_text` behaviour restored in `_textio.py`, 6 of the 15 tests fail (the CR-carrying create/update/edit cases, the lone surrogate and both svg CRLF cases); the others pass either way, since their text reaches the writer as LF (a universal-newline read, the range splice) or is checked for no write at all. Documentation: an AGENTS.md paragraph after the `_envregistry` one plus a CR note at `get_reference_diagram`, a "Writing Files" section in `.specmgr/conventions.md`, and a "Fixed" entry in `CHANGELOG.md` `[Unreleased]`. Gate green: ruff format/check, vulture, license headers, `reuse lint`, `specmgr docs` (only the test-file count, 582 to 583), `mcp-docs`/`schema`/`harness-bundle` without diff, full pytest (8261 passed, 18 skipped; nothing under `tests/fixtures/` changed), `specmgr lint --all` (linted=210, failed=0). Finding: the lone-surrogate `update` reaches the caller as a raised `UnicodeEncodeError` (over MCP an `is_error` result with the codec message), not as a `ValidateResult`; production code is unchanged.

#### 2026-12-25T13:21:47.732Z - Phase 115 done: ACC-008 end-to-end test on the title override

Added `test_cr_in_the_title_override_stays_on_the_startuml_line` to `TestDiagramRefsPlantumlCheck` in `tests/commands/test_diagram_refs.py` (the 2-node-cycle req registry in isolated `SPECMGR_DOCS_DIR`/`SPECMGR_FEAT_DIR`, every `SPECMGR_PLANTUML_*` unset). `specmgr diagram refs req <id> --title $'T\r1\r\n2'` writes a file with no CR byte whose first line is `@startuml T\n1\n2`; `--check` right after exits 0 `(unchanged)`, and `specmgr plantuml-check` exits 0 at the structure-only floor. With the pre-fix `_single_line` the test fails. ACC-008, the Overview and the "PlantUML labels (REQ-008)" Design Notes paragraph now name the title override as the CR source, since the svg parser whitespace-normalizes an svg root `title`. Gate green: ruff format/check, vulture, license headers, `specmgr docs` (no further change), full pytest; nothing under `tests/fixtures/` changed.

#### 2026-12-25T13:17:20.847Z - Phase 115 partly done: CR escape, ACC-008 end-to-end case blocked

Both `_single_line` helpers (`general/models/reference_graph.py`, `uc/models/v2/renderer.py`) now turn `\r\n` and a lone `\r` into `\n` before the existing `\n` escape, and their docstrings say so. The UC renderer routes the actor and participant declarations, the three package edge kinds and the unresolvable-reference note through `_single_line`. The `@startuml` titles, usecase declarations and `alt` conditions keep `_sanitize` (see Decisions Made). There is a dated amendment note in UC rulebook §2.4 and reference-graph rulebook §5.1. No rulebook test pins those texts. Tests added: `_single_line` unit tests for both helpers (`\r\n`, lone `\r`, `\n`), a reference-graph render with a CR in the title and a label, and UC emission tests with CR and LF (the helper-level emissions, the package edge and note with a patched label walk, a parsed soft-wrapped document). Gate green: ruff format/check, vulture, license headers, full pytest (8245 passed, 18 skipped). The UC and reference-graph goldens are unchanged, with nothing under `tests/fixtures/` modified. `specmgr docs` changed only the two `docs/api/` pages, and `mcp-docs` and `harness-bundle` produced no diff. Task 115.130 is open: an svg root `title` of `A&#13;B` renders as `A B`, because the svg parser whitespace-normalizes the title, so the ACC-008 end-to-end case cannot hold `A\nB`. Before the fix, `specmgr diagram refs ... --title $'T\r1'` reproduces the broken `@startuml` line and the permanent `--check` diff, and after the fix it passes.

#### 2026-12-25T12:59:12.186Z - Phase 110 done: write sites migrated

Moved the 26 `write_text` sites to `write_text_lf` (relative imports `from ..._textio`/`from .._textio`, as the call sites import `_envregistry`): the 14 per-domain `_write.py` writers (docstring note on LF added), `svg/tools/_write.write_svg_file` (temporary file plus `os.replace` and the `finally` unlink unchanged; module docstring updated), the `mdformat` MCP tool and the `specmgr mdformat` command (write-only-when-changed kept; docstrings say a formatted CRLF file is not written), and `commands/{docs,diagram,coverage_badge,harness_bundle,mcp_docs,schema}.py`. `grep -rn "write_text(" src/` finds nothing. Removed `_BASELINE`, `_KNOWN_SITE_COUNT` and `test_baseline_lists_the_known_sites` from `tests/test_text_write_guard.py` (the guard now requires zero findings) and the temporary `write_text_lf` entry from `whitelist.py`. No existing test patched `Path.write_text` at a migrated site. `specmgr docs` changed only the `docs/api/` pages of the edited docstrings; `mcp-docs`, `schema` and `harness-bundle` produced no diff. Gate green: ruff format/check, vulture, full pytest (8237 passed, 18 skipped; one fewer test, the removed baseline test).

#### 2026-12-25T12:43:26.120Z - Phase 100 done: shared helper and guard baseline

Added `src/biz/dfch/specmgr/_textio.py` (`write_text_lf`: normalize CR, encode, then `write_bytes`). Moved `_import_roots` from `tests/test_envregistry.py` to the shared `tests/_import_graph.py` (`import_roots(node, package)`, `non_stdlib_imports(path, package)`), which `tests/test_envregistry.py` and the new `tests/test_textio.py` (ACC-001, ACC-002) use. Added `tests/test_text_write_guard.py`: the REQ-004 scanner, its synthetic-source tests (ACC-003) and the baseline of the 26 `write_text` sites, counted per (path, stripped line text); the scan finds exactly these 26 sites, and the two `plantuml/` `NamedTemporaryFile` calls and the read `open` in `commands/docs.py` pass. `write_text_lf` has no caller in `src/` yet, so `whitelist.py` lists it until Phase 110. `specmgr docs` regenerated `docs/api/` (new `_textio` page) and `docs/GENERATED.md` (test files 580 to 582). Gate green: ruff format/check, vulture, license headers, full pytest (8238 passed, 18 skipped).

#### 2026-12-25 11:57:16.129Z - Revised after second refinement review

Applied the findings of the focused second review. The guard's `tempfile` rule now passes a call without a mode (the default `w+b`), so the two `plantuml/` calls do not fail it (E1). REQ-004 names the argument position of the mode per callable, requires import alias resolution and exempts `print` to stdout/stderr (G3, I1). The baseline counts lines per file (I2). REQ-003, ACC-002 and ACC-004 pin that the helper encodes before it opens the file, which also fixes today's data loss on a lone surrogate (G1). ACC-004 checks the bytes on disk, adds the `edit` CRLF case and the formatted-CRLF no-write case (G2, I3). The cache and `edit` notes are corrected (D1, D2), REQ-005 covers generated text (D3), and the `GENERATED.md` claim is corrected (D4). New REQ-008, ACC-008 and Phase 115 escape a CR in PlantUML labels, by owner decision.

#### 2026-12-25 11:48:32.631Z - Revised after refinement review

Applied the findings of the `feat-refiner` review. The site count is corrected from 27 to 26 (the 27th was a docstring line) and listed per file. REQ-001 now normalizes CR in submitted MCP text too, with REQ-005 limited to text without CR. The helper writes bytes, and its tests are byte comparisons instead of the `_pyio`/`os.linesep` patch. REQ-004 names the guard's patterns and diagnostic, and Task 100.120 fixes the guard timing with a baseline allowlist. New ACC-005 covers the svg atomic write and new REQ-007/ACC-007 the documentation rule. The mdformat no-op path, console output, `tests/`, `evals/` and the DEC 917cd16a status are scoped out, and `specmgr docs` now runs in every phase.

#### 2026-12-25 11:02:49.986Z - Created

Feature plan created from GitHub issue #331. Owner decisions: always write LF (no line-ending preservation), fix all write sites including the CLI generators, and route every text write through one shared helper guarded by an AST scan test.

### Decisions Made

<!-- Newest entry first -- prepend new entries directly below this comment. -->

#### 2026-12-26T11:27:31.995Z - The text-write guard is a lint, not a proof; a review round without a behaviour finding ends the loop

Root cause of the review rounds (Phases 130, 140, 150, 155 and a fifth review on 2026-12-26). No round found a defect in `write_text_lf` or in the migration of the 26 sites. After Phase 130 the rounds changed two lines of `src/` (a constant in `feat/tools/_write.py`), while the guard grew from 396 to 728 lines and REQ-004 from 772 to 5939 characters. First cause: REQ-004 asked a scan of names to prove that no text write can bypass the helper. That is a property of the bytes that reach the disk, and a scan of names cannot decide it, so every form the rules did not name was a valid finding and the set of such forms has no end. Each fix added rules and exemptions, and the next round found gaps in them (the binary-only list of Phase 150, then its spelling match in Phase 155). The fifth review found four more such forms (`from smart_open import open`, `frontmatter.dump(post, path)`, the `sys.stderr` spelling match, an unimported `gzip.open("x.gz", "wt")`), and eight further forms outside the known limits pass the scan, `path.write_bytes(text.encode())` and `os.open` without `os.O_BINARY` among them. The only text-write form that `src/` ever held is `.write_text(`, at all 26 sites. Second cause: during refinement the plan grew from the one concern of issue #331 (no newline translation) to four (CR normalization of submitted text, encoding before the file is opened, the PlantUML label escape), and every finding outside the guard came from the three additions (the `create_feat` folder, the UC output change against REQ-005, issues #339 and #340). Decision: the guard keeps its code and gets the contract that REQ-004 now states. It is a lint for the text-write forms a contributor would plausibly type; a form outside its rules is no defect of the guard and no review finding; the guard gets a new rule only when such a form is found in `src/`; the byte tests of the helper and the end-to-end byte tests are the proof of behaviour. Stop rule for the review of this feature: a round with no finding in shipped behaviour (the bytes a tool or command writes, or what a tool returns) ends the loop, and a finding on the guard's coverage does not reopen it. This supersedes the last sentence of the 2026-12-25 11:02:49.986Z entry ("an AST scan test keeps new code from writing text any other way"). It also corrects the 2026-12-26T09:03:50.136Z entry: `os.open` returns a file descriptor and no text handle of Python's `io` layer, but on Windows a descriptor opened without `os.O_BINARY` is in the text mode of the C runtime (the Python documentation of `os.open` says that on Windows `O_BINARY` is needed to open a file in binary mode), so "never give a text handle" does not hold for it there; the guard does not read the flags, and the case is outside the contract.

#### 2026-12-26T09:38:38.379Z - Dotted guard names only through an import; an import wins over a later rebinding

The Phase 150 binary-only exemption (`os.open`, `tarfile.open`, `webbrowser.open`, `shelve.open`, `dbm.open`, `wave.open`) applies only when an import of that module binds the receiver's root name or the bare name (`import tarfile`, `import tarfile as t`, `from os import open`, `from tarfile import open as topen`), through the same `_import_aliases` map that rules (b) and (f) use. A receiver name with no matching import (a local `tarfile = Path("x")`, an unimported `tarfile`) or an attribute chain whose root is not such an import (`C.tarfile.open`) falls back to rule (c), the `Path.open` reading. A name bound by an import and rebound later in the same module (`import os` then `os = Path("x")`) keeps the import reading and passes, and the import map is module-wide, so a rebinding inside a function or class body is not seen either: static flow and scope analysis are out of scope, and rebinding is already a listed limit class. Extended by Task 155.105 (owner-approved): the same requirement holds for every dotted name of rules (b), (d) and (f) (`io.open`, `codecs.open`, `os.fdopen`, `builtins.open`, `gzip.open`, `bz2.open`, `lzma.open`, the three `tempfile` callables, `io.TextIOWrapper`/`_io.TextIOWrapper`), through one `_callable_name`; a bare name still resolves through the imports or as itself, so the builtin `open` needs no import. An unimported dotted `.open` falls back to rule (c); an unimported `io.TextIOWrapper(...)` is no finding, since a name no import binds cannot be the standard-library wrapper.

#### 2026-12-26T09:03:50.136Z - Module-level open functions: mode second, binary-only list, second argument of imported modules (E1)

`gzip.open`, `bz2.open` and `lzma.open` are rule (b) callables with the mode at index 1: their text modes wrap a newline-translating `TextIOWrapper`, and their binary default lets a mode-less call pass. Beyond the minimum, two further rules keep the scan sound without noise. First, the standard-library module-level `open` functions that never give a text handle (`os.open` a file descriptor, `tarfile.open`, `shelve.open`, `dbm.open`, `wave.open` binary formats, `webbrowser.open` a browser) pass whatever their arguments; before, rule (c) flagged them by a non-literal first argument, and the second-argument check below would have flagged `tarfile.open("x.tar", "w")` and `webbrowser.open("http://x", 2)`. `aifc` and `sunau` (binary, removed in 3.13) are not listed; a call of theirs stays under rule (c) and fails closed on a non-literal first argument. Second, for any other `.open(...)` whose receiver is a name an import binds (possibly a module, for example `fsspec`) and whose first argument is a literal that is not a mode, the second positional argument is checked as the mode too, so `fsspec.open("x.txt", "w")` is flagged; a receiver that is a local variable or a call (`zipfile.ZipFile(p).open("data.txt", "w")`, which writes binary) keeps the `Path.open` reading. A receiver bound by a `from` import that is an object, not a module, may give a false positive here; none exists in `src/`.

#### 2026-12-26T09:03:50.136Z - Rule (c) false positives (supersedes the 2026-12-25T12:43:26.120Z note)

Supersedes the last sentence of the 2026-12-25T12:43:26.120Z entry ("Guard mode positions follow the real signatures"), which says rule (c) flags `os.open(path, flags)` and `webbrowser.open(url)` by their non-literal first argument: since Phase 150 these resolve to the binary-only list and pass, and since Phase 140 a literal first argument that is not a mode (`"data.txt"`, a URL) is no mode. The REQ-004 Phase 130 sentence that says a literal first argument is flagged "whenever ... a literal holding `w`, `a`, `x` or `+` without `b`" is marked superseded in place: only a mode literal holding these characters is flagged. The rest of that entry (the `SpooledTemporaryFile` mode position, `*args`/`**kwargs` failing closed) still holds.

#### 2026-12-25T22:11:41.859Z - A literal is a mode only when it holds mode characters only (I1)

The guard classifies a string literal as a mode only when it is non-empty and every character is one of `rwxabt+U`, the characters `open` accepts; any other literal (`"data.txt"`, `"x.tar"`, `"http://x"`, `""`) is treated as no mode. The test applies to rules (b), (c) and (d) alike. For rule (c) it removes the false positive on `zipfile`'s `.open("data.txt")` and `webbrowser.open("http://x")`. For rules (b) and (d) it cannot let a real text write slip: every text-write mode holds only these characters, so it stays a mode and keeps its rule, and a call that passes another literal where `open`, `os.fdopen`, `codecs.open` or a `tempfile` callable expects the mode raises `ValueError` before anything is written. A mode that is present but not a string literal (a name, a conditional, `*args`, `**kwargs`) still fails closed, so `archive.open(name)` stays flagged.

#### 2026-12-25T14:17:03.467Z - write_feat_file encodes before it creates the folder (G1)

`write_feat_file` composes the text, calls `text.encode("utf-8")` as a pre-check and only then creates `<base>/<id>/` and calls `write_text_lf`. A lone surrogate therefore raises `UnicodeEncodeError` before anything exists on disk, so `create_feat` leaves no empty folder that would make a corrected retry with the same id fail with `FileExistsError`. The text is encoded twice; that cost is negligible next to the parse, and it keeps `write_text_lf` the only text writer (the AST guard) and its signature unchanged, rather than adding a directory option to the shared helper or removing the folder again after a failure. The sharded domains keep creating the shard directory first: a leftover empty shard directory never blocks a retry.

#### 2026-12-25T14:17:03.467Z - Every UC single-line context goes through _single_line (supersedes the Task 115.110 table)

Supersedes the per-emission result of the 2026-12-25T13:17:20.847Z entry: the `@startuml` titles (usecase diagram and sequence skeleton), the usecase declarations (usecase diagram and package) and the `alt` condition now go through `_single_line` as well, so no single-line emission uses `_sanitize` alone. Their heading input holds no CR or LF, so the output is unchanged (no golden changed); the reason is consistency with the frozen §2.4 bullet, which lists usecase titles among the single-line contexts, and the reworded §2.4 amendment note, which no longer says that these contexts keep quote sanitisation only.

#### 2026-12-25T13:21:47.732Z - ACC-008 end-to-end case uses the title override

Owner decision: the ACC-008 end-to-end test renders a reference diagram with a CR in the `--title` override instead of an svg whose root `title` is `A&#13;B`. The svg parser whitespace-normalizes the root title (`svg/models/v1/_text.normalize_text`), so `&#13;` reaches the renderer as a space and that case could never hold `A\nB`. The title override is emitted as given, is a real way for a CR to reach `_single_line`, and before the fix it produced the broken `@startuml` line and the permanent `--check` diff. This corrects the svg premise of the 2026-12-25 11:57:16.129Z entry.

#### 2026-12-25T13:17:20.847Z - UC single-line emissions routed by input (Task 115.110)

mdformat decodes `&#10;` to a space and `&#13;` to a raw CR, and a raw CR fails the parser's mdformat precondition. So a parseable UC document never brings a CR to the renderer, and an LF arrives only through a paragraph or a list item (a soft wrap), never through a heading. Result per emission:

- `@startuml` title (usecase diagram and sequence skeleton): `_sanitize` kept. The input is the H1, a single-line heading.
- usecase declaration (usecase diagram and package): `_sanitize` kept. The input is the H1.
- participant declaration (sequence skeleton): routed through `_single_line`. The label comes from the primary actor paragraph or a secondary actor list item, both of which can carry an LF.
- actor declaration (usecase diagram and package): routed. Same input as the participant declaration.
- edge labels (superordinate, extend, include): routed. The label comes from a `Related Use Cases` list item.
- unresolvable-reference note: routed. Same input as the edge labels.
- `alt` condition: `_sanitize` kept. The input is the `### Extension Na.` heading.

Routing is byte-neutral for text without CR or LF, so the goldens are unchanged.

#### 2026-12-25T12:43:26.120Z - Guard mode positions follow the real signatures

REQ-004 (d) names the first positional argument as the mode of all three `tempfile` callables, but `SpooledTemporaryFile(max_size=0, mode="w+b", ...)` takes the mode second. The guard uses the real signature (index 1 for `SpooledTemporaryFile`), so `SpooledTemporaryFile(1024)`, which writes binary, passes, and `SpooledTemporaryFile(0, "w+")` is flagged. A `*args` at or before the mode position, or a `**kwargs` without `mode=`, may carry the mode, so the guard treats it as a present, non-literal mode and fails closed. Rule (c) applies to every `.open(...)` attribute not resolved to a rule (b) callable, so `os.open(path, flags)` and `webbrowser.open(url)` are flagged by their non-literal first argument (the accepted false positives of REQ-004; none exist in `src/`).

#### 2026-12-25 11:57:16.129Z - Escape CR in PlantUML labels within this feature

Owner decision: the CR that an svg root `title` can carry (`&#13;`) is handled here rather than as a follow-up. The `_single_line` helpers of both renderers turn CR into the `\n` escape, so the rendered text has no CR and the single-line PlantUML emissions stay intact; without this, the write normalization would turn a raw CR in a label into a line break in the middle of the line.

#### 2026-12-25 11:48:32.631Z - Normalize CR and write bytes

The helper replaces `\r\n` and a lone `\r` with `\n` and writes the UTF-8 bytes with `write_bytes`. Text submitted over MCP is never read through a universal-newline read, so stopping the newline translation alone would still store CRLF bodies; normalizing makes the result independent of how the text arrived. Writing bytes removes the translation layer, so the behaviour is the same on every platform and the tests are plain byte comparisons. This changes bytes on Linux only for text that carries CR (REQ-005).

#### 2026-12-25 11:02:49.986Z - Always LF through one shared helper

The writers always write LF, rather than keep the line ending a file already has: git stores LF, every read already normalizes to LF, and a deterministic output needs no byte-level read before each write. All text writes go through one stdlib-only helper, and an AST scan test keeps new code from writing text any other way.

### Related PRs / Commits

- [Issue #331](https://github.com/dfch/biz.dfch.SpecMgr/issues/331): Writers produce CRLF line endings on Windows (missing newline= in write_text).

- [PR #336](https://github.com/dfch/biz.dfch.SpecMgr/pull/336): the implementation.

- [Issue #339](https://github.com/dfch/biz.dfch.SpecMgr/issues/339): follow-up, reference-graph label truncation can cut an escape sequence in half (review item I4).

- [Issue #340](https://github.com/dfch/biz.dfch.SpecMgr/issues/340): follow-up, reject a lone surrogate with a structured validation result.

- [Issue #342](https://github.com/dfch/biz.dfch.SpecMgr/issues/342): follow-up, `write_text_lf` is not atomic, so a failed write can leave a truncated document (review item I4).

- `525ec71b`: docs(feat-331): plan LF line endings for every writer (issue #331).

### More Information

`.gitattributes` currently has one rule only: `tests/fixtures/svg/** -text`, so git never converts the line endings of the svg fixtures, which are compared byte for byte. This feature does not change it. The svg fixtures are read by the tests, not written by specmgr, so the helper does not touch them.
