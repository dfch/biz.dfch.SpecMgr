# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""AST guard: every text write in ``src/`` goes through ``_textio.write_text_lf`` (feat-331-line-endings, REQ-004).

The scan follows the ``tests/models/md/test_render_cache.py`` precedent (an AST
scan of ``src/`` that resolves imports). A static scan cannot know whether a
receiver is a ``Path``, so it matches by name, argument position and mode, and
fails closed on a mode that is present but not a string literal. It reports,
one ``<path>:<line>: <problem>; write text through
biz.dfch.specmgr._textio.write_text_lf`` line per finding:

* (a) any call of an attribute named ``write_text``;
* (b) a call of ``open``, ``io.open``, ``codecs.open`` or ``os.fdopen`` whose
  mode (the second positional argument or ``mode=``) is a text write mode or
  is present but not a string literal; a call without a mode is a read;
* (c) a call of any other ``.open(...)`` attribute with the same mode rule, the
  mode being the first positional argument or ``mode=`` (``Path.open``);
* (d) a call of ``tempfile.NamedTemporaryFile``/``TemporaryFile``/
  ``SpooledTemporaryFile`` whose mode is present and not a binary string
  literal; a call without a mode uses the binary default ``w+b``. The mode is
  ``mode=`` or the positional argument of the real signature: the first for
  ``NamedTemporaryFile``/``TemporaryFile``, the second (after ``max_size``)
  for ``SpooledTemporaryFile``;
* (e) ``print(...)`` with a ``file=`` keyword other than ``sys.stdout`` or
  ``sys.stderr``.

Names are resolved through the module's imports (``import io as x``,
``from tempfile import NamedTemporaryFile as y``, ``from io import open``).
``_textio.py`` is exempt by its path. ``write_bytes`` and binary modes pass.

Until Phase 110 migrates them, the 26 known ``write_text`` sites are an
explicit baseline, counted per (path, stripped line text). The guard fails on
any finding the baseline does not cover, on a listed site that appears more
often than counted, and on a listed site that no longer appears as often as
counted, so the baseline can only shrink.
"""

from __future__ import annotations

import ast
import unittest
from collections import Counter
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_DIR = _REPO_ROOT / "src"

#: The repo-relative path of the helper module, exempt from the guard.
_TEXTIO_PATH = "src/biz/dfch/specmgr/_textio.py"

#: The fix that every finding names.
_FIX = "write text through biz.dfch.specmgr._textio.write_text_lf"

#: The attribute whose every call is a text write (rule a).
_WRITE_TEXT = "write_text"

#: The attribute name of rule (c).
_OPEN = "open"

#: The keyword that carries the mode of every callable the guard checks.
_MODE_KEYWORD = "mode"

#: The keyword of ``print`` that names its target stream (rule e).
_FILE_KEYWORD = "file"

#: The builtin ``print`` (rule e).
_PRINT = "print"

#: The callables of rule (b), resolved, with the index of their positional mode argument.
_OPEN_FUNCTIONS: dict[str, int] = {"open": 1, "io.open": 1, "codecs.open": 1, "os.fdopen": 1}

#: The positional mode index of rule (c) (``Path.open(mode="r", ...)``).
_ATTRIBUTE_OPEN_MODE_INDEX = 0

#: The ``tempfile`` callables of rule (d), resolved, with the index of their positional mode argument.
_TEMPFILE_FUNCTIONS: dict[str, int] = {
    "tempfile.NamedTemporaryFile": 0,
    "tempfile.TemporaryFile": 0,
    "tempfile.SpooledTemporaryFile": 1,
}

#: The ``file=`` targets of ``print`` that are console output, resolved (rule e).
_CONSOLE_STREAMS = frozenset({"sys.stdout", "sys.stderr"})

#: The mode characters that make an ``open`` mode a write.
_WRITE_MODE_CHARACTERS = frozenset("wax+")

#: The mode character that makes a mode binary.
_BINARY_MODE_CHARACTER = "b"

#: The ``write_text`` sites that Phase 110 migrates, as ``(repo-relative path, stripped line text) -> count``.
#: Phase 110 empties and removes this baseline (Task 110.140).
_BASELINE: dict[tuple[str, str], int] = {
    **{
        (f"src/biz/dfch/specmgr/{domain}/tools/_write.py", 'path.write_text(text, encoding="utf-8")'): 1
        for domain in (
            "dec",
            "feat",
            "gol",
            "prb",
            "qa",
            "req",
            "rsk",
            "set",
            "sop",
            "sysrs",
            "tsk",
            "txt",
            "uc",
            "vcr",
        )
    },
    ("src/biz/dfch/specmgr/svg/tools/_write.py", 'temporary.write_text(text, encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/general/tools/mdformat.py", 'file_path.write_text(formatted_text, encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/docs.py", 'page_path.write_text(markdown, encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/docs.py", 'index_path.write_text(index_markdown, encoding="utf-8")'): 1,
    (
        "src/biz/dfch/specmgr/commands/docs.py",
        'generated_md_path.write_text(generate_generated_md(), encoding="utf-8")',
    ): 1,
    ("src/biz/dfch/specmgr/commands/diagram.py", 'path.write_text(artifacts[name], encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/diagram.py", 'path.write_text(diagram_text, encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/coverage_badge.py", 'output_path.write_text(svg_content, encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/harness_bundle.py", 'output_path.write_text(text, encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/mcp_docs.py", 'output_path.write_text(generate_mcp_docs(), encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/mdformat.py", 'path.write_text(formatted_text, encoding="utf-8")'): 1,
    ("src/biz/dfch/specmgr/commands/schema.py", 'output_path.write_text(new_content, encoding="utf-8")'): 1,
}

#: The number of known ``write_text`` sites the plan's survey found (the Overview of feat-331).
_KNOWN_SITE_COUNT = 26


def _import_aliases(tree: ast.Module) -> dict[str, str]:
    """Every name the module's imports bind, mapped to the dotted name it stands for.

    ``import io as x`` binds ``x -> io``, ``import os.path`` binds ``os -> os``,
    ``from tempfile import NamedTemporaryFile as y`` binds
    ``y -> tempfile.NamedTemporaryFile``. Relative imports bind nothing the
    guard checks and are skipped.
    """
    result: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname is None:
                    root = alias.name.split(".")[0]
                    result[root] = root
                else:
                    result[alias.asname] = alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module is not None:
            for alias in node.names:
                result[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return result


def _qualified_name(node: ast.expr, aliases: dict[str, str]) -> str | None:
    """The dotted name ``node`` stands for, resolved through ``aliases`` (``None`` when it is no name chain)."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(aliases.get(node.id, node.id))
    result = ".".join(reversed(parts))
    return result


def _mode_argument(call: ast.Call, index: int) -> ast.expr | None:
    """The mode argument of ``call``: ``mode=``, else the positional argument at ``index``, else ``None``.

    A ``*args`` at or before ``index`` or a ``**kwargs`` may hold the mode, so
    it is returned as the (non-literal) mode, and the guard fails closed.
    """
    for keyword in call.keywords:
        if keyword.arg == _MODE_KEYWORD:
            return keyword.value
    for position, argument in enumerate(call.args):
        if isinstance(argument, ast.Starred) or position == index:
            return argument
    for keyword in call.keywords:
        if keyword.arg is None:
            return keyword.value
    return None


def _string_literal(node: ast.expr) -> str | None:
    """The value of ``node`` when it is a string literal, else ``None``."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _open_mode_problem(mode: ast.expr | None) -> str | None:
    """The problem with an ``open``-style mode (``None`` when the call reads or writes binary)."""
    if mode is None:
        return None
    value = _string_literal(mode)
    if value is None:
        return "mode is not a string literal"
    if _BINARY_MODE_CHARACTER not in value and _WRITE_MODE_CHARACTERS & set(value):
        return f"text write mode {value!r}"
    return None


def _tempfile_mode_problem(mode: ast.expr | None) -> str | None:
    """The problem with a ``tempfile`` mode (``None`` when absent, the binary default, or binary)."""
    if mode is None:
        return None
    value = _string_literal(mode)
    if value is None:
        return "mode is not a string literal"
    if _BINARY_MODE_CHARACTER not in value:
        return f"text mode {value!r}"
    return None


def _call_problem(call: ast.Call, aliases: dict[str, str]) -> str | None:
    """The problem with ``call`` under rules (a) to (e) of REQ-004, ``None`` when it passes."""
    function = call.func
    if isinstance(function, ast.Attribute) and function.attr == _WRITE_TEXT:
        return f"call of {_WRITE_TEXT}()"
    name = _qualified_name(function, aliases)
    if name in _OPEN_FUNCTIONS:
        problem = _open_mode_problem(_mode_argument(call, _OPEN_FUNCTIONS[name]))
        return None if problem is None else f"call of {name}() with {problem}"
    if name in _TEMPFILE_FUNCTIONS:
        problem = _tempfile_mode_problem(_mode_argument(call, _TEMPFILE_FUNCTIONS[name]))
        return None if problem is None else f"call of {name}() with {problem}"
    if isinstance(function, ast.Attribute) and function.attr == _OPEN:
        problem = _open_mode_problem(_mode_argument(call, _ATTRIBUTE_OPEN_MODE_INDEX))
        return None if problem is None else f"call of .{_OPEN}() with {problem}"
    if name == _PRINT:
        for keyword in call.keywords:
            if keyword.arg == _FILE_KEYWORD and _qualified_name(keyword.value, aliases) not in _CONSOLE_STREAMS:
                return f"call of {_PRINT}() with a {_FILE_KEYWORD}= other than sys.stdout or sys.stderr"
    return None


def scan_text_writes(source: str, path: str) -> list[tuple[int, str]]:
    """Every text write in ``source`` (the module at repo-relative ``path``), as ``(line, diagnostic)``.

    Each diagnostic reads ``<path>:<line>: <problem>; write text through
    biz.dfch.specmgr._textio.write_text_lf``. ``_textio.py`` itself is exempt.
    """
    if path == _TEXTIO_PATH:
        return []
    tree = ast.parse(source, filename=path)
    aliases = _import_aliases(tree)
    result = [
        (node.lineno, f"{path}:{node.lineno}: {problem}; {_FIX}")
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and (problem := _call_problem(node, aliases)) is not None
    ]
    result.sort()
    return result


def _scan(source: str, path: str = "src/biz/dfch/specmgr/example.py") -> list[str]:
    """The diagnostics of ``scan_text_writes`` for a synthetic ``source``."""
    result = [diagnostic for _, diagnostic in scan_text_writes(source, path)]
    return result


class TestScannerFlags(unittest.TestCase):
    """One flagged case per rule of REQ-004, each naming the fix (ACC-003)."""

    def assert_flagged(self, source: str, problem: str) -> None:
        """``source`` yields exactly one diagnostic, which contains ``problem`` and ends with the fix."""
        result = _scan(source)

        self.assertEqual(1, len(result), result)
        self.assertIn(problem, result[0])
        self.assertTrue(result[0].startswith("src/biz/dfch/specmgr/example.py:"), result[0])
        self.assertTrue(result[0].endswith(f"; {_FIX}"), result[0])

    def test_a_write_text_on_any_receiver(self) -> None:
        self.assert_flagged('path.write_text(text, encoding="utf-8")\n', "call of write_text()")
        self.assert_flagged("self.x.y.write_text(t)\n", "call of write_text()")
        self.assert_flagged("Path('a').write_text('x')\n", "call of write_text()")

    def test_a_reports_the_line(self) -> None:
        result = _scan("x = 1\n\npath.write_text(t)\n")

        self.assertEqual([f"src/biz/dfch/specmgr/example.py:3: call of write_text(); {_FIX}"], result)

    def test_b_builtin_open_mode_positional(self) -> None:
        self.assert_flagged('open(p, "w", encoding="utf-8")\n', "call of open() with text write mode 'w'")

    def test_b_builtin_open_mode_keyword(self) -> None:
        self.assert_flagged('open(p, mode="a")\n', "text write mode 'a'")

    def test_b_every_write_character(self) -> None:
        for mode in ("w", "a", "x", "r+", "wt", "at", "x+"):
            with self.subTest(mode):
                self.assert_flagged(f"open(p, {mode!r})\n", f"text write mode {mode!r}")

    def test_b_non_literal_mode_fails_closed(self) -> None:
        self.assert_flagged("open(p, mode)\n", "mode is not a string literal")
        self.assert_flagged("open(p, mode=m)\n", "mode is not a string literal")
        self.assert_flagged('open(p, "w" if a else "r")\n', "mode is not a string literal")

    def test_b_io_open_codecs_open_os_fdopen(self) -> None:
        self.assert_flagged('import io\nio.open(p, "w")\n', "call of io.open()")
        self.assert_flagged('import codecs\ncodecs.open(p, "w", "utf-8")\n', "call of codecs.open()")
        self.assert_flagged('import os\nos.fdopen(fd, "w")\n', "call of os.fdopen()")
        self.assert_flagged('import os\nos.fdopen(fd, mode="w+")\n', "call of os.fdopen()")

    def test_b_aliased_imports(self) -> None:
        self.assert_flagged('import io as x\nx.open(p, "w")\n', "call of io.open()")
        self.assert_flagged('from io import open\nopen(p, "w")\n', "call of io.open()")
        self.assert_flagged('from codecs import open as copen\ncopen(p, "w")\n', "call of codecs.open()")
        self.assert_flagged('from os import fdopen as f\nf(fd, mode="a")\n', "call of os.fdopen()")

    def test_c_attribute_open_mode_positional(self) -> None:
        self.assert_flagged('path.open("w", encoding="utf-8")\n', "call of .open() with text write mode 'w'")

    def test_c_attribute_open_mode_keyword(self) -> None:
        self.assert_flagged('path.open(mode="a")\n', "call of .open() with text write mode 'a'")

    def test_c_attribute_open_non_literal_mode_fails_closed(self) -> None:
        self.assert_flagged("path.open(mode)\n", "call of .open() with mode is not a string literal")
        self.assert_flagged("path.open(*arguments)\n", "mode is not a string literal")
        self.assert_flagged("path.open(**options)\n", "mode is not a string literal")

    def test_d_tempfile_text_modes(self) -> None:
        self.assert_flagged(
            'import tempfile\ntempfile.NamedTemporaryFile("w")\n',
            "call of tempfile.NamedTemporaryFile() with text mode",
        )
        self.assert_flagged(
            'import tempfile\ntempfile.TemporaryFile(mode="w+")\n', "call of tempfile.TemporaryFile() with text mode"
        )
        self.assert_flagged(
            'import tempfile\ntempfile.SpooledTemporaryFile(0, "w+")\n',
            "call of tempfile.SpooledTemporaryFile() with text mode",
        )
        self.assert_flagged("import tempfile\ntempfile.NamedTemporaryFile(mode=m)\n", "mode is not a string literal")

    def test_d_bare_and_aliased_tempfile_imports(self) -> None:
        self.assert_flagged(
            'from tempfile import NamedTemporaryFile\nNamedTemporaryFile(mode="w", delete=False)\n',
            "call of tempfile.NamedTemporaryFile()",
        )
        self.assert_flagged(
            'from tempfile import NamedTemporaryFile as y\ny("w+")\n', "call of tempfile.NamedTemporaryFile()"
        )
        self.assert_flagged('import tempfile as t\nt.TemporaryFile("w")\n', "call of tempfile.TemporaryFile()")

    def test_e_print_to_a_file(self) -> None:
        self.assert_flagged("print(text, file=handle)\n", "call of print() with a file=")
        self.assert_flagged("import sys\nprint(text, file=sys.__stdout__)\n", "call of print() with a file=")
        self.assert_flagged("print(text, file=stderr)\n", "call of print() with a file=")


class TestScannerPasses(unittest.TestCase):
    """The passing cases of ACC-003."""

    def assert_passes(self, source: str, path: str = "src/biz/dfch/specmgr/example.py") -> None:
        """``source`` yields no diagnostic."""
        self.assertEqual([], _scan(source, path))

    def test_write_bytes(self) -> None:
        self.assert_passes("path.write_bytes(data)\n")

    def test_binary_modes(self) -> None:
        for source in (
            'open(p, "wb")\n',
            'open(p, mode="ab")\n',
            'open(p, "r+b")\n',
            'path.open("wb")\n',
            'import io\nio.open(p, "xb")\n',
            'import os\nos.fdopen(fd, "wb")\n',
            'import tempfile\ntempfile.NamedTemporaryFile("w+b")\n',
            'import tempfile\ntempfile.TemporaryFile(mode="wb")\n',
            'import tempfile\ntempfile.SpooledTemporaryFile(1024, "w+b")\n',
        ):
            with self.subTest(source):
                self.assert_passes(source)

    def test_read_modes(self) -> None:
        for source in (
            'open(p, "r", encoding="utf-8")\n',
            'open(p, "rt")\n',
            'path.open("r")\n',
            "path.open(mode='rb')\n",
        ):
            with self.subTest(source):
                self.assert_passes(source)

    def test_mode_less_open(self) -> None:
        self.assert_passes("open(p)\n")
        self.assert_passes('open(p, encoding="utf-8")\n')
        self.assert_passes("path.open()\n")
        self.assert_passes("import io\nio.open(p)\n")

    def test_mode_less_tempfile(self) -> None:
        self.assert_passes('import tempfile\ntempfile.NamedTemporaryFile(prefix="p-", suffix=".svg", delete=False)\n')
        self.assert_passes("from tempfile import NamedTemporaryFile\nNamedTemporaryFile(delete=False)\n")
        self.assert_passes("import tempfile\ntempfile.SpooledTemporaryFile(1024)\n")
        self.assert_passes("import tempfile\ntempfile.mkdtemp()\n")

    def test_print_to_the_console(self) -> None:
        self.assert_passes("print(text)\n")
        self.assert_passes("import sys\nprint(text, file=sys.stderr)\n")
        self.assert_passes("import sys\nprint(text, file=sys.stdout)\n")
        self.assert_passes("from sys import stderr\nprint(text, file=stderr)\n")

    def test_textio_itself_is_exempt(self) -> None:
        self.assert_passes('path.write_text(text, encoding="utf-8")\n', _TEXTIO_PATH)

    def test_write_text_mentioned_in_a_string_or_comment(self) -> None:
        self.assert_passes('"""Calls path.write_text(text)."""\n# path.write_text(text)\nx = "write_text"\n')


def _src_findings() -> list[tuple[str, int, str, str]]:
    """Every finding over ``src/``, as ``(path, line, stripped line text, diagnostic)``."""
    result: list[tuple[str, int, str, str]] = []
    for module in sorted(_SRC_DIR.rglob("*.py")):
        path = module.relative_to(_REPO_ROOT).as_posix()
        source = module.read_text(encoding="utf-8")
        lines = source.splitlines()
        for line, diagnostic in scan_text_writes(source, path):
            result.append((path, line, lines[line - 1].strip(), diagnostic))
    return result


class TestSrcTextWrites(unittest.TestCase):
    """REQ-004 over ``src/``: no text write outside ``_textio`` beyond the shrinking Phase 100 baseline."""

    def test_baseline_lists_the_known_sites(self) -> None:
        self.assertEqual(_KNOWN_SITE_COUNT, sum(_BASELINE.values()))

    def test_no_text_write_outside_the_baseline(self) -> None:
        findings = _src_findings()
        counts = Counter((path, text) for path, _, text, _ in findings)

        unexpected = [
            diagnostic
            for path, _, text, diagnostic in findings
            if counts[(path, text)] > _BASELINE.get((path, text), 0)
        ]
        stale = [
            f"{path}: {text!r} listed {count} time(s), found {counts[(path, text)]}; shrink the baseline"
            for (path, text), count in _BASELINE.items()
            if counts[(path, text)] < count
        ]

        self.assertEqual([], unexpected, "text writes outside the baseline:\n" + "\n".join(unexpected))
        self.assertEqual([], stale, "baseline entries that no longer match:\n" + "\n".join(stale))

    def test_textio_module_exists_and_is_exempt(self) -> None:
        self.assertTrue((_REPO_ROOT / _TEXTIO_PATH).is_file())


if __name__ == "__main__":
    unittest.main()
