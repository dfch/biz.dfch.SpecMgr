# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""AST lint for the common text-write forms in ``src/`` (feat-331-line-endings, REQ-004).

Contract: this scan is a lint for the text-write forms that a contributor
would plausibly type, rules (a) to (f) below (``write_text`` is the only form
that ``src/`` ever held). It does not prove that every text write goes through
``_textio.write_text_lf``: that is a property of the bytes that reach the
disk, and a scan of names cannot decide it. A form that the rules do not name
is outside the contract and is no defect of the guard; the list under "Outside
the contract" gives examples, is not complete and need not become complete.
The proof of behaviour is ``tests/test_textio.py`` (the bytes the helper
writes) and ``tests/test_line_endings_e2e.py`` (the bytes on disk after the
tools and commands). This docstring is the authoritative statement of the
rules; AGENTS.md and REQ-004 of the feature plan summarize it.

The scan follows the ``tests/models/md/test_render_cache.py`` precedent (an AST
scan of ``src/`` that resolves imports). A static scan cannot know whether a
receiver is a ``Path``, so it matches by name, argument position and mode, and
fails closed on a mode that is present but not a string literal. It reports,
one ``<path>:<line>: <problem>; write text through
biz.dfch.specmgr._textio.write_text_lf`` line per finding:

* (a) any call of an attribute named ``write_text``;
* (b) a call of ``open``, ``builtins.open``, ``io.open``, ``codecs.open``,
  ``os.fdopen``, ``gzip.open``, ``bz2.open`` or ``lzma.open`` whose mode (the
  second positional argument or ``mode=``) is a text write mode or is present
  but not a string literal; a call without a mode is a read (or, for the
  three compression modules, a binary read);
* (c) a call of any other ``.open(...)`` attribute with the same mode rule, the
  mode being the first positional argument or ``mode=`` (``Path.open``); when
  the receiver is a name an import binds (possibly a module, whose
  module-level ``open(file, mode)`` takes the mode second) and the first
  argument is a literal that is not a mode, the second positional argument is
  read as the mode too. ``os.open``, ``tarfile.open``, ``webbrowser.open``,
  ``shelve.open``, ``dbm.open`` and ``wave.open`` give no text handle of
  Python's ``io`` layer (``os.open`` a file descriptor, the others a binary
  format or a browser) and pass whatever their arguments, but only when the
  receiver (or the bare name)
  is bound by an import of that module (``import tarfile``,
  ``import tarfile as t``, ``from os import open``,
  ``from tarfile import open as topen``); a local variable that shares a
  module's name (``tarfile = Path("x")``) is read under rule (c), and so is an
  attribute chain such as ``C.tarfile.open``;
* (d) a call of ``tempfile.NamedTemporaryFile``/``TemporaryFile``/
  ``SpooledTemporaryFile`` whose mode is present and not a binary string
  literal; a call without a mode uses the binary default ``w+b``. The mode is
  ``mode=`` or the positional argument of the real signature: the first for
  ``NamedTemporaryFile``/``TemporaryFile``, the second (after ``max_size``)
  for ``SpooledTemporaryFile``;
* (e) ``print(...)`` with a ``file=`` keyword other than ``sys.stdout`` or
  ``sys.stderr``;
* (f) any call of ``io.TextIOWrapper`` (or ``_io.TextIOWrapper``), whatever its
  arguments: it is a newline-translation layer over a handle. A read-only use
  is conceivable, but the guard cannot tell it from a write by its arguments,
  so it fails closed.

A string literal is a mode only when it is non-empty and every character is
one of ``rwxabt+U`` (the characters ``open`` accepts). Any other literal is not
a mode and is treated as no mode, under rules (b), (c) and (d) alike; a real
text-write mode never holds another character. For the rule (b) and (d)
callables such a literal cannot hide a write: they raise ``ValueError`` for an
invalid mode before they write. Under rule (c) that reason does not hold: a
non-mode literal in the first position is read as a file name or URL (for
example ``"data.txt"`` in ``zipfile``'s ``.open(name)``), so the call is
treated as a read; the standard library's module-level ``open`` functions that
take the mode second are resolved under rule (b) instead, and for any other
receiver bound by an import the second argument is checked as well. A mode that
is present but not a string literal still fails closed.

Names are resolved through the module's imports (``import io as x``,
``from tempfile import NamedTemporaryFile as y``, ``from io import open``,
``from builtins import open as o``). A dotted callable of rules (b), (d) and
(f) and of the binary-only list matches only when an import binds its root
name; a local variable named like the module (``gzip = Path("x")``,
``tempfile = Path("x")``) is read under rule (c), and an unimported
``io.TextIOWrapper(...)`` is no rule (f) call. The bare builtin ``open``
needs no import. No module is exempt: ``_textio.py`` is
scanned like any other and passes because it writes bytes.
``write_bytes`` and binary modes pass.

Outside the contract, not flagged (examples; none of them exists in ``src/``):

* ``path.write_bytes(text.encode("utf-8"))`` writes no CRLF on any platform,
  but it skips the helper, so a ``\\r`` in the text reaches the disk.
* ``os.open`` returns a file descriptor, and the guard does not read its
  flags. On Windows a descriptor opened without ``os.O_BINARY`` is in the text
  mode of the C runtime (the Python documentation of ``os.open``: on Windows
  ``O_BINARY`` is needed to open a file in binary mode), so ``os.write`` to it
  translates every ``\\n``. The same holds for ``tempfile.mkstemp(text=True)``.
* A function of another package that takes a path and writes the text file
  itself, for example ``frontmatter.dump(post, path)`` (the writers call
  ``frontmatter.dumps`` and pass the text to the helper).
* ``logging.FileHandler`` (and its subclasses) opens a text-mode file, but it
  is not flagged; log files are not specmgr documents.
* Rebinding and indirection are not followed: ``o = open; o(p, "w")``,
  ``wt = Path.write_text; wt(p, t)``, ``getattr(p, "write_text")(t)`` and
  ``functools.partial(open, mode="w")(p)`` are not flagged.
* A module-level ``open`` reached through a receiver that no import binds (a
  module object passed as an argument, for example) is read under rule (c)
  with the first argument as the mode only.
* A name bound by an import and rebound later (``import os`` then
  ``os = Path("x")``) still resolves through the import, so ``os.open("w")``
  passes as the binary-only ``os.open``; the scan does not follow the flow of
  assignments. The import map is module-wide, so a rebinding inside a function
  or class body is not seen either.
* For a receiver bound by an import, rule (c) checks the second argument only
  when the first is a literal that is not a mode, so a file literally named
  like a read mode (``fsspec.open("r", "w")``) is read as a read and passes.

Flagged although harmless: ``gzip.open("x.gz", "w")`` (and the same for
``bz2``/``lzma``), since a plain ``"w"`` is binary for the three compression
modules; this is conservative, write ``"wb"``.

The guard runs over ``src/`` without exceptions (ACC-003): every finding
fails it.
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_DIR = _REPO_ROOT / "src"

#: The repo-relative path of the helper module, scanned like every other module.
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

#: The callables of rule (b), resolved, with the index of their positional mode argument. The module-level
#: ``gzip``/``bz2``/``lzma`` ``open(filename, mode="rb")`` take the mode second, like ``open``, and wrap a
#: ``TextIOWrapper`` for a text mode (``"wt"``, ``"at"``, ``"xt"``); their default mode is binary.
_OPEN_FUNCTIONS: dict[str, int] = {
    "open": 1,
    "builtins.open": 1,
    "io.open": 1,
    "codecs.open": 1,
    "os.fdopen": 1,
    "gzip.open": 1,
    "bz2.open": 1,
    "lzma.open": 1,
}

#: Module-level ``open`` functions of the standard library that give no text handle of Python's ``io`` layer,
#: resolved; they pass whatever their arguments (``os.open`` returns a file descriptor, whose flags the guard
#: does not read, see "Outside the contract" in the module docstring; the others open binary formats or a
#: browser). Without this list rule (c) would flag them by their first or second argument. The exemption
#: applies only when an import binds the receiver's root name (``_import_resolved_name``): a local variable
#: of the same name (``tarfile = Path("x")``) is read under rule (c).
_BINARY_OPEN_FUNCTIONS = frozenset(
    {"os.open", "tarfile.open", "webbrowser.open", "shelve.open", "dbm.open", "wave.open"}
)

#: The second positional mode index of rule (c) for a receiver bound by an import (a module-level
#: ``open(file, mode)`` whose first argument is a literal file name, for example ``fsspec.open("x", "w")``).
_MODULE_OPEN_MODE_INDEX = 1

#: The newline-translation layers of rule (f), resolved, flagged whatever their arguments.
_TEXT_WRAPPERS = frozenset({"io.TextIOWrapper", "_io.TextIOWrapper"})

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

#: The characters a mode literal may hold; a literal with any other character is not a mode.
_MODE_CHARACTERS = frozenset("rwxabt+U")

#: The mode characters that make an ``open`` mode a write.
_WRITE_MODE_CHARACTERS = frozenset("wax+")

#: The mode character that makes a mode binary.
_BINARY_MODE_CHARACTER = "b"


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


def _import_resolved_name(node: ast.expr, aliases: dict[str, str]) -> str | None:
    """The dotted name ``node`` stands for when an import binds its root name, else ``None``.

    ``import tarfile as t`` makes ``t.open`` stand for ``tarfile.open`` and
    ``from os import open`` makes ``open`` stand for ``os.open``; a local
    ``tarfile = Path("x")`` binds no import, so ``tarfile.open`` resolves to
    ``None`` here and is read under rule (c). A name bound by an import and
    rebound later in the same module still resolves through the import (a
    known limit: the scan does not follow rebinding).
    """
    root = node
    while isinstance(root, ast.Attribute):
        root = root.value
    if not isinstance(root, ast.Name) or root.id not in aliases:
        return None
    result = _qualified_name(node, aliases)
    return result


def _callable_name(node: ast.expr, aliases: dict[str, str]) -> str | None:
    """The dotted name the called ``node`` stands for, as rules (b), (d), (e) and (f) match it.

    A bare name resolves through the imports or stands for itself (the builtins
    ``open`` and ``print`` need no import). A dotted name resolves only when an
    import binds its root name (``_import_resolved_name``): a local
    ``gzip = Path("x")`` makes ``gzip.open`` no rule (b) callable, so it is read
    under rule (c), and an unimported ``io.TextIOWrapper(...)`` cannot be the
    standard-library wrapper and is no rule (f) call.
    """
    if isinstance(node, ast.Name):
        result = aliases.get(node.id, node.id)
    else:
        result = _import_resolved_name(node, aliases)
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


def _is_mode(value: str) -> bool:
    """Whether the literal ``value`` is a mode: non-empty, and every character one of ``rwxabt+U``.

    Any other literal (``"data.txt"``, ``"x.tar"``, ``"http://x"``, ``""``) is
    not a mode, and the rules treat it as no mode.
    """
    result = value != "" and set(value) <= _MODE_CHARACTERS
    return result


def _is_file_name_literal(node: ast.expr | None) -> bool:
    """Whether ``node`` is a string literal that is not a mode (a file name or URL in the mode position)."""
    value = None if node is None else _string_literal(node)
    result = value is not None and not _is_mode(value)
    return result


def _is_bound_by_import(node: ast.expr, aliases: dict[str, str]) -> bool:
    """Whether ``node`` is a name chain whose root name an import binds (``gzip``, ``x`` of ``import fsspec as x``).

    Such a receiver may be a module, whose module-level ``open(file, mode)``
    takes the mode second, so rule (c) also reads the second argument when the
    first is a literal file name.
    """
    while isinstance(node, ast.Attribute):
        node = node.value
    result = isinstance(node, ast.Name) and node.id in aliases
    return result


def _open_mode_problem(mode: ast.expr | None) -> str | None:
    """The problem with an ``open``-style mode (``None`` when the call reads, writes binary or has no mode)."""
    if mode is None:
        return None
    value = _string_literal(mode)
    if value is None:
        return "mode is not a string literal"
    if not _is_mode(value):
        return None
    if _BINARY_MODE_CHARACTER not in value and _WRITE_MODE_CHARACTERS & set(value):
        return f"text write mode {value!r}"
    return None


def _tempfile_mode_problem(mode: ast.expr | None) -> str | None:
    """The problem with a ``tempfile`` mode (``None`` when absent or not a mode, the binary default, or binary)."""
    if mode is None:
        return None
    value = _string_literal(mode)
    if value is None:
        return "mode is not a string literal"
    if not _is_mode(value):
        return None
    if _BINARY_MODE_CHARACTER not in value:
        return f"text mode {value!r}"
    return None


def _call_problem(call: ast.Call, aliases: dict[str, str]) -> str | None:
    """The problem with ``call`` under rules (a) to (f) of REQ-004, ``None`` when it passes."""
    function = call.func
    if isinstance(function, ast.Attribute) and function.attr == _WRITE_TEXT:
        return f"call of {_WRITE_TEXT}()"
    name = _callable_name(function, aliases)
    if name in _TEXT_WRAPPERS:
        return f"call of {name}(), a newline-translation layer"
    if name in _OPEN_FUNCTIONS:
        problem = _open_mode_problem(_mode_argument(call, _OPEN_FUNCTIONS[name]))
        return None if problem is None else f"call of {name}() with {problem}"
    if name in _TEMPFILE_FUNCTIONS:
        problem = _tempfile_mode_problem(_mode_argument(call, _TEMPFILE_FUNCTIONS[name]))
        return None if problem is None else f"call of {name}() with {problem}"
    if name in _BINARY_OPEN_FUNCTIONS:
        return None
    if isinstance(function, ast.Attribute) and function.attr == _OPEN:
        mode = _mode_argument(call, _ATTRIBUTE_OPEN_MODE_INDEX)
        problem = _open_mode_problem(mode)
        if problem is None and _is_file_name_literal(mode) and _is_bound_by_import(function.value, aliases):
            problem = _open_mode_problem(_mode_argument(call, _MODULE_OPEN_MODE_INDEX))
        label = f".{_OPEN}" if name is None or not _is_bound_by_import(function.value, aliases) else name
        return None if problem is None else f"call of {label}() with {problem}"
    if name == _PRINT:
        for keyword in call.keywords:
            if keyword.arg == _FILE_KEYWORD and _qualified_name(keyword.value, aliases) not in _CONSOLE_STREAMS:
                return f"call of {_PRINT}() with a {_FILE_KEYWORD}= other than sys.stdout or sys.stderr"
    return None


def scan_text_writes(source: str, path: str) -> list[tuple[int, str]]:
    """Every text write in ``source`` (the module at repo-relative ``path``), as ``(line, diagnostic)``.

    Each diagnostic reads ``<path>:<line>: <problem>; write text through
    biz.dfch.specmgr._textio.write_text_lf``. No path is exempt.
    """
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

    def test_b_builtins_open_resolves_like_open(self) -> None:
        self.assert_flagged(
            'import builtins\nbuiltins.open(p, "w")\n', "call of builtins.open() with text write mode 'w'"
        )
        self.assert_flagged('import builtins\nbuiltins.open(p, mode="a")\n', "call of builtins.open()")
        self.assert_flagged(
            'from builtins import open as o\no(p, "w")\n', "call of builtins.open() with text write mode"
        )
        self.assert_flagged("import builtins\nbuiltins.open(p, mode)\n", "mode is not a string literal")

    def test_b_compression_modules_mode_second(self) -> None:
        self.assert_flagged('import gzip\ngzip.open("out.gz", "wt")\n', "call of gzip.open() with text write mode 'wt'")
        self.assert_flagged('import lzma\nlzma.open("x.xz", "at")\n', "call of lzma.open() with text write mode 'at'")
        self.assert_flagged('import bz2\nbz2.open(p, "wt")\n', "call of bz2.open() with text write mode 'wt'")
        self.assert_flagged('import gzip\ngzip.open("x.gz", mode="wt")\n', "call of gzip.open() with text write mode")
        self.assert_flagged('import gzip\ngzip.open("x.gz", "xt")\n', "text write mode 'xt'")
        self.assert_flagged(
            "import gzip\ngzip.open(p, mode)\n", "call of gzip.open() with mode is not a string literal"
        )

    def test_b_compression_modules_aliased(self) -> None:
        self.assert_flagged('from gzip import open as gz_open\ngz_open("out.gz", "wt")\n', "call of gzip.open()")
        self.assert_flagged('import gzip as g\ng.open("out.gz", "wt")\n', "call of gzip.open()")
        self.assert_flagged('from lzma import open\nopen("x.xz", "at")\n', "call of lzma.open()")
        self.assert_flagged('import bz2 as b\nb.open(p, mode="w")\n', "call of bz2.open() with text write mode 'w'")

    def test_c_imported_module_open_reads_the_second_argument(self) -> None:
        self.assert_flagged(
            'import fsspec\nfsspec.open("x.txt", "w")\n', "call of fsspec.open() with text write mode 'w'"
        )
        self.assert_flagged('import fsspec as f\nf.open("x.txt", mode)\n', "call of fsspec.open() with mode is not")
        self.assert_flagged('from pkg import store\nstore.open("x.txt", "a")\n', "call of pkg.store.open()")

    def test_c_local_variable_named_like_a_binary_only_module(self) -> None:
        # The binary-only exemption needs an import of that module; a local variable of the same name is a
        # ``Path``-like receiver and is read under rule (c).
        for receiver in ("tarfile", "webbrowser", "os", "shelve", "dbm", "wave"):
            with self.subTest(receiver):
                self.assert_flagged(
                    f"from pathlib import Path\n{receiver} = Path('x')\n{receiver}.open('w')\n",
                    "call of .open() with text write mode 'w'",
                )
        self.assert_flagged("tarfile.open('w')\n", "call of .open() with text write mode 'w'")
        self.assert_flagged("import tarfile\nC.tarfile.open('w')\n", "call of .open() with text write mode 'w'")

    def test_c_local_variable_named_like_a_rule_b_or_d_module(self) -> None:
        # Rule (b) and (d) need an import of the module; a local variable of the same name is read under rule (c).
        for receiver in ("gzip", "bz2", "lzma", "io", "codecs", "builtins", "os", "tempfile"):
            with self.subTest(receiver):
                self.assert_flagged(
                    f"from pathlib import Path\n{receiver} = Path('x')\n{receiver}.open('w')\n",
                    "call of .open() with text write mode 'w'",
                )

    def test_unimported_dotted_names_are_not_resolved(self) -> None:
        # Without an import a dotted ``gzip.open(...)`` is read under rule (c), the ``Path.open`` signature: the
        # first argument is the mode.
        self.assert_flagged("gzip.open('w')\n", "call of .open() with text write mode 'w'")
        self.assert_flagged("io.open('w')\n", "call of .open() with text write mode 'w'")

    def test_gzip_plain_w_is_a_known_conservative_flag(self) -> None:
        # Known limit: a plain "w" is binary for gzip/bz2/lzma, but the guard flags it; write "wb".
        self.assert_flagged('import gzip\ngzip.open("x.gz", "w")\n', "call of gzip.open() with text write mode 'w'")

    def test_c_attribute_open_mode_positional(self) -> None:
        self.assert_flagged('path.open("w", encoding="utf-8")\n', "call of .open() with text write mode 'w'")

    def test_c_attribute_open_mode_keyword(self) -> None:
        self.assert_flagged('path.open(mode="a")\n', "call of .open() with text write mode 'a'")

    def test_c_attribute_open_non_literal_mode_fails_closed(self) -> None:
        self.assert_flagged("path.open(mode)\n", "call of .open() with mode is not a string literal")
        self.assert_flagged("path.open(*arguments)\n", "mode is not a string literal")
        self.assert_flagged("path.open(**options)\n", "mode is not a string literal")
        self.assert_flagged("archive.open(name)\n", "call of .open() with mode is not a string literal")

    def test_c_mode_literal_is_still_a_mode(self) -> None:
        self.assert_flagged('archive.open("w")\n', "call of .open() with text write mode 'w'")
        self.assert_flagged('archive.open("wU+")\n', "text write mode 'wU+'")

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

    def test_f_text_io_wrapper_whatever_its_arguments(self) -> None:
        self.assert_flagged(
            'import io\nio.TextIOWrapper(handle, encoding="utf-8", newline="\\n")\n',
            "call of io.TextIOWrapper(), a newline-translation layer",
        )
        self.assert_flagged("import io\nio.TextIOWrapper(handle)\n", "call of io.TextIOWrapper()")
        self.assert_flagged("import io as x\nx.TextIOWrapper(handle)\n", "call of io.TextIOWrapper()")
        self.assert_flagged("from io import TextIOWrapper as W\nW(handle)\n", "call of io.TextIOWrapper()")
        self.assert_flagged("from io import TextIOWrapper\nTextIOWrapper(sys.stdin.buffer)\n", "io.TextIOWrapper()")
        self.assert_flagged("import _io\n_io.TextIOWrapper(handle)\n", "call of _io.TextIOWrapper()")

    def test_textio_path_is_not_exempt(self) -> None:
        result = _scan('open(p, "w", encoding="utf-8", newline="\\n")\n', _TEXTIO_PATH)

        self.assertEqual([f"{_TEXTIO_PATH}:1: call of open() with text write mode 'w'; {_FIX}"], result)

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

    def test_builtins_open_read_and_binary(self) -> None:
        self.assert_passes('import builtins\nbuiltins.open(p, "rb")\n')
        self.assert_passes("import builtins\nbuiltins.open(p)\n")
        self.assert_passes('from builtins import open as o\no(p, "rb")\n')
        self.assert_passes("from builtins import open as o\no(p)\n")

    def test_literal_that_is_not_a_mode(self) -> None:
        for source in (
            'archive.open("data.txt")\n',
            'archive.open("x.tar")\n',
            'webbrowser.open("http://x")\n',
            'archive.open("")\n',
            'open(p, "data.txt")\n',
            'import tempfile\ntempfile.NamedTemporaryFile("data")\n',
        ):
            with self.subTest(source):
                self.assert_passes(source)

    def test_compression_modules_binary_and_mode_less(self) -> None:
        for source in (
            'import gzip\ngzip.open("x.gz", "wb")\n',
            'import gzip\ngzip.open("x.gz")\n',
            "import gzip\ngzip.open(p)\n",
            'import bz2\nbz2.open(p, "rb")\n',
            'import lzma\nlzma.open(p, mode="ab")\n',
            'import gzip\ngzip.open("x.gz", "rt")\n',
            'from gzip import open as gz_open\ngz_open(p, "wb")\n',
        ):
            with self.subTest(source):
                self.assert_passes(source)

    def test_binary_only_module_open_functions(self) -> None:
        for source in (
            "import os\nos.open(path, flags)\n",
            'import tarfile\ntarfile.open(name, "w:gz")\n',
            'import tarfile\ntarfile.open(name, "w")\n',
            'import webbrowser\nwebbrowser.open("http://x", 2)\n',
            "import webbrowser\nwebbrowser.open(url)\n",
            'import shelve\nshelve.open(name, "c")\n',
            'import dbm\ndbm.open(name, "n")\n',
            'import wave\nwave.open(name, "wb")\n',
            'from tarfile import open as t\nt(name, "w")\n',
            "import tarfile as t\nt.open('x.tar', 'w')\n",
            "from tarfile import open as topen\ntopen('x.tar', 'w')\n",
            "from os import open\nopen('p', 'w')\n",
            "import shelve, dbm, wave\nshelve.open('s', 'w')\ndbm.open('d', 'w')\nwave.open('w.wav', 'w')\n",
        ):
            with self.subTest(source):
                self.assert_passes(source)

    def test_imported_module_open_with_a_read_or_binary_second_argument(self) -> None:
        self.assert_passes('import fsspec\nfsspec.open("x.txt", "rb")\n')
        self.assert_passes('import fsspec\nfsspec.open("x.txt")\n')

    def test_rebinding_and_indirection_are_known_limits(self) -> None:
        # Not followed by design: the scan is name-based (module docstring, AGENTS.md, REQ-004).
        self.assert_passes('o = open\no(p, "w")\n')
        self.assert_passes("from pathlib import Path\nwt = Path.write_text\nwt(p, t)\n")
        self.assert_passes('getattr(p, "write_text")(t)\n')
        self.assert_passes('import functools\nfunctools.partial(open, mode="w")(p)\n')

    def test_import_then_rebinding_is_a_known_limit(self) -> None:
        # Not followed by design: an import-bound name rebound later still resolves through the import.
        self.assert_passes("import os\nfrom pathlib import Path\nos = Path('x')\nos.open('w')\n")

    def test_rebinding_in_a_function_is_a_known_limit(self) -> None:
        # Not followed by design: the import map is module-wide, so a rebinding in a function body is not seen.
        self.assert_passes("import os\nfrom pathlib import Path\n\ndef f():\n    os = Path('x')\n    os.open('w')\n")

    def test_unimported_text_io_wrapper_is_no_rule_f_call(self) -> None:
        # A name no import binds cannot be the standard-library wrapper.
        self.assert_passes("from pathlib import Path\nio = Path('x')\nio.TextIOWrapper(h)\n")
        self.assert_passes("io.TextIOWrapper(h)\n")

    def test_mode_like_file_name_is_a_known_limit(self) -> None:
        # Known limit: a first argument that reads as a mode is taken as the mode; the second is not checked.
        self.assert_passes('import fsspec\nfsspec.open("r", "w")\n')

    def test_logging_file_handler_is_a_known_limit(self) -> None:
        # Not flagged by design: log files are not specmgr documents (module docstring, AGENTS.md).
        self.assert_passes('import logging\nlogging.FileHandler("specmgr.log")\n')
        self.assert_passes('from logging import FileHandler\nFileHandler("specmgr.log", mode="w")\n')

    def test_write_text_mentioned_in_a_string_or_comment(self) -> None:
        self.assert_passes('"""Calls path.write_text(text)."""\n# path.write_text(text)\nx = "write_text"\n')


def _src_findings() -> list[str]:
    """Every finding over ``src/``, as its diagnostic line."""
    result: list[str] = []
    for module in sorted(_SRC_DIR.rglob("*.py")):
        path = module.relative_to(_REPO_ROOT).as_posix()
        source = module.read_text(encoding="utf-8")
        for _, diagnostic in scan_text_writes(source, path):
            result.append(diagnostic)
    return result


class TestSrcTextWrites(unittest.TestCase):
    """REQ-004 over ``src/``: no text write outside ``_textio``, without exceptions (ACC-003)."""

    def test_no_text_write_outside_textio(self) -> None:
        findings = _src_findings()

        self.assertEqual([], findings, "text writes outside _textio:\n" + "\n".join(findings))

    def test_textio_module_is_scanned_and_writes_bytes(self) -> None:
        textio = _REPO_ROOT / _TEXTIO_PATH

        self.assertTrue(textio.is_file())
        self.assertEqual([], scan_text_writes(textio.read_text(encoding="utf-8"), _TEXTIO_PATH))


if __name__ == "__main__":
    unittest.main()
