# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared AST helpers that pin a module's import graph to the standard library.

Moved from `tests/test_envregistry.py` (feat-331-line-endings, Task 100.110,
ACC-001), with the package that relative imports resolve against made a
parameter, so the stdlib-only pins of `_envregistry` and `_textio` share one
implementation instead of two copies. The consumers are
`tests/test_envregistry.py` and `tests/test_textio.py`.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any


def import_roots(node: Any, package: str) -> list[str]:
    """Top-level package(s) of every module ``node`` imports (``[]`` when not an import node).

    Dotted imports resolve by their top-level package; relative imports
    resolve against ``package`` (the importing module's ``__package__``), so
    inside ``biz.dfch.specmgr`` they name the namespace root (``biz``) and
    fail a stdlib check.
    """
    if isinstance(node, ast.Import):
        return [alias.name.split(".")[0] for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        if node.level > 0:
            package_parts = package.split(".")
            base_parts = package_parts[: len(package_parts) - (node.level - 1)]
            if node.module is not None:
                base_parts = [*base_parts, *node.module.split(".")]
            return [base_parts[0]] if base_parts else []
        if node.module is None:
            return []
        return [node.module.split(".")[0]]
    return []


def non_stdlib_imports(source_path: Path, package: str) -> list[str]:
    """Every import of the module at ``source_path`` whose root is not a stdlib module, as ``line N: 'root'``."""
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    result = [
        f"line {node.lineno}: {root!r}"
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for root in import_roots(node, package)
        if root not in sys.stdlib_module_names
    ]
    return result
