# Specification: SpecMgr Coding Conventions

This document defines the general coding requirements and conventions used throughout the SpecMgr project.

## License Header

Every Python file starts with exactly these two lines, followed by a blank line (feat-322-license,
DEC a19d1390-b71d-41f3-99a9-3dce605f81b1):

```python
# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only
```

* A shebang line, if any, stays first; the two lines follow it.
* No GNU license notice ("This program is free software ...") and no `Copyright (C)` line.
* Empty `__init__.py` files get the two lines too.
* The year is the year of first publication; never bump it.
* Other files (markdown, specmgr documents, data, `.svg`, shell scripts) get no header; `REUSE.toml`
  declares their license and copyright.

`tests/test_license_headers.py` checks every tracked `.py` file.

## Python Version and Types

**Requirement:** Use Python 3.11+ and modern Python type notation.

- Python version: 3.11 and later
- Prefer built-in types over typing module aliases:
  - Use `str` instead of `Str`
  - Use `list` instead of `List`
  - Use `dict` instead of `Dict`
  - Use `bool` instead of `Bool`
  - Use `tuple` instead of `Tuple`
  - Use `set` instead of `Set`
  - Use `bytes` instead of `Bytes`
  - Use `int`, `float`, etc. directly over `Integer`, `Float`, etc.

**Example:**
```python
# ✓ Modern Python (3.11+)
def process_items(items: list[str], filter_enabled: bool = True) -> str | None:
    if filter_enabled:
        result = [item.upper() for item in items]
    else:
        result = items.copy()
    return result
```

## Assert Statements

**Rule 1:** Always use `assert` to validate all input parameters in public methods and functions.

**Rule 2:** Use assert statements for input parameter validation, preconditions, and program invariants only.

**Rule 3:** Do not use assert for user-controlled flow control; use it only for program invariants and input validation.

**Example:**
```python
def calculate_discount(value: str, price: float, discount_rate: float) -> float:

    assert isinstance(value, str), type(value)
    assert value.strip()
    assert isinstance(price, float), type(price)
    assert 0 <= price, price

    discount_rate = 0.05

    result = price * (1 - discount_rate)

    return result
```

**Best Practices:**
- Define numeric and string constants for thresholds, minimums, maximums, and standard states
- Place constants at module level with clear documentation
- Use constants in assert statements to make conditions self-documenting and maintainable

## Variable Naming Convention

**Requirement:** When a function or method returns a value, use the variable name "result" in the function body.

- Use `result: Type = value` pattern for return values
- Only use different variable names for special cases where the name is more descriptive
- Follow this convention consistently for all return value assignments

**Example:**

```python
def get_status() -> str:
    result = "active"
    return result


def calculate_total(items: list[str]) -> int:
    result = 0
    for item in items:
        result += len(item)
    return result
```

## Comparison Constants

**Requirement:** Use named constants for values used in comparisons (lvalue-side constants).

- When comparing variables against string literals or values used as a standard for comparison, define those values as constants
- This improves readability and makes it easier to update the comparison value later
- Apply this pattern to all equality checks (`==`, `!=`, `is`, `is not`), inequality checks (`<`, `>`, `<=`, `>=`), and membership checks (`in`, `not in`)

**Example:**
```python
# ✓ Use constant for comparison value
VALID_STATUS = "active"
user_status = "inactive"
if user_status == VALID_STATUS:
    print("Status is valid")

# ✓ Use constant for threshold comparison
MAX_RETRY_ATTEMPTS = 3
attempt = 5
if attempt >= MAX_RETRY_ATTEMPTS:
    raise RuntimeError("Max attempts exceeded")

# ✓ Use constant for membership checks
ALLOWED_FILE_EXT = {".md", ".txt", ".py"}
filename = "document.md"
if filename.endswith(tuple(ALLOWED_FILE_EXT)):
    print("File type is allowed")

# ✗ Avoid inline string values in comparisons
# if user_status == "active":  # Hard to maintain
#     print("Status is valid")
```

**Best Practices:**
- Place constants at the top of the module or in a dedicated configuration section
- Use `ALL_CAPS` naming convention for constants to distinguish them from variables
- Group related constants together for easy maintenance
- Document the purpose and allowed values of each constant

**Example Module-Level Constants:**
```python
# Constants for string comparisons
DEFAULT_ENCODING = "utf-8"
INDENTATION = "    "

# Constants for numeric comparisons
MIN_USER_ID = 1
MAX_BATCH_SIZE = 1000

# Constants for status checks
STATUS_ACTIVE = "active"
STATUS_INACTIVE = "inactive"
STATUS_PENDING = "pending"
```

## Type Hints

**Requirement:** Always use type hints for all function signatures, parameters, and variables.

- Type hints are mandatory for:
  - Function and method parameters
  - Return types
  - Variables that are assigned specific types in functions/methods
  - Variables outside functions when they are not inferred from context

**Example:**
```python
def load_config(filename: str) -> dict[str, str]:
    content: str = ""

    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()

    result: dict[str, str] = {}
    for line in content.split("\n"):
        if ":" in line:
            key, value = line.split(":", 1)
            result[key.strip()] = value.strip()

    return result
```

## Documentation Requirements

**Requirement:** Include docstrings for classes, their attributes, and method/function parameters/returns.

- Classes: Document purpose and behavior in class docstrings
- Attributes: Document class attributes using inline comments
- Functions/methods: Document parameters and return types
- Maintain formal, concise documentation; avoid obvious statements

**Example:**
```python
class DataProcessor:
    """Process and validate data entries.

    Attributes:
        max_items: Maximum number of items allowed per batch.
    """

    max_items: int = 100

    def __init__(self, max_items: int) -> None:
        """Initialize the processor.

        Args:
            max_items: Maximum batch size.
        """
        self.max_items = max_items

    def process(self, items: list[str]) -> str:
        """Process a batch of items.

        Args:
            items: List of items to process.

        Returns:
            Summary string of processed items.
        """
        assert len(items) > 0
        result = f"Processed {len(items)} items"
        return result
```

## Additional Best Practices

### Import Organization

```python
# Standard library imports
import os
from pathlib import Path

# Third-party imports
from pydantic import BaseModel

# Local imports
from biz.dfch.specmgr.models import VersionInfo
```

### Docstring Style

```python
def process_data(data: list[str]) -> str:
    """
    Process a list of strings and return a summary.

    Args:
        data: The list of strings to process.

    Returns:
        A summary string of the processed data.

    Example:
        >>> process_data(["hello", "world"])
        "Processed 2 items"
    """
    assert len(data) > 0, "Data list cannot be empty"
    result = "Processed items"
    return result
```

**Requirement:** Do not restate a generic tool's (or any cross-domain concept's) supported-domain
count as a cardinal number in prose -- neither as a word (`ten`/`eleven`/`twelve`/`thirteen`, ...)
nor as a digit (`10`/`11`/`12`/`13`, ...). Use an explicit domain list, or relational phrasing that
does not depend on a count staying in sync, instead.

- A hardcoded count silently goes stale every time a domain is added -- most recently `txt` --
  and no test or lint rule currently catches the mismatch.
- Prefer an explicit, already-accurate domain list (e.g. `req`/`uc`/`tsk`/`qa`/`prb`/`gol`/`rsk`/
  `dec`/`sop`/`feat`/`vcr`/`sysrs`/`txt`) over a count adjective in front of it.
- Prefer relational phrasing over a count when describing a set by contrast to another (e.g.
  "every domain except `feat`") rather than restating how many that leaves.

**Example:**
```python
# ✗ Before: a bare cardinal number that has to be hand-updated whenever a domain is added
"""Dispatches the generic update across the eleven whole-body domains."""

# ✓ After: an explicit, self-verifying domain list -- nothing to keep in sync by hand
"""Dispatches the generic update across req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt."""

# ✓ After: relational phrasing when contrasting against one excluded domain
"""Dispatches the generic update across every whole-body domain except `feat`."""
```

### Domain-List Constants

**Requirement:** The document-type domain names live in ONE place --
`src/biz/dfch/specmgr/general/tools/_domains.py`. Every `src/` and `tests/`
module that names a set of document types imports the shared names
(`WHOLE_BODY_DOMAINS`, `WHOLE_BODY_NO_FEAT_DOMAINS`, `UUID_DOMAINS`,
`ALL_DOMAINS`, `FEAT`) instead of hand-listing the set itself.
`WHOLE_BODY_DOMAINS` is the only hand-listed domain tuple in the repo; a new
domain registers its name there once (in canonical position), per DEC
c4efbde6-fd19-4aa8-8668-95316ed62dcc ("Single source of truth for the
document-type domain-name set", feat-125-domain-lists).

- The forbidden pattern is a hand-listed literal domain-name set in code --
  a tuple/list/frozenset, a `Literal[...]` annotation, or a dict-key set --
  that would have to be kept in sync with the shared source by hand.
- The allowed patterns are (1) importing the shared names, and (2) explicit
  prose domain lists in docstrings: the `specmgr docs` generator requires
  string literals, so docstring prose is the sanctioned exception (the
  Docstring Style rule above governs how that prose is written).
- A named local constant holding a domain-name set (e.g. a test file's own
  `_UUID_DOMAINS`) is the same drift vector as a hand-listed literal and must
  be imported from the shared source instead.

**Example:**
```python
# ✓ Import the shared source; guard a natural dispatch table against it
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS

assert set(_ADAPTERS) == set(WHOLE_BODY_DOMAINS), (
    "_ADAPTERS keys drifted from the shared general.tools._domains.WHOLE_BODY_DOMAINS source -- add or "
    "remove the domain in both places (feat-125-domain-lists, REQ-006)"
)

# ✗ A hand-listed literal domain-name set that silently drifts from the shared source
_UUID_DOMAINS = ("req", "uc", "tsk", "qa", "prb", "gol", "rsk", "dec", "sop", "vcr", "sysrs", "txt", "set")

# ✓ An explicit prose domain list in a docstring -- the sanctioned exception
"""Dispatches the generic update across req/uc/tsk/qa/prb/gol/rsk/dec/sop/feat/vcr/sysrs/txt."""
```

### Error Handling

```python
from pathlib import Path


def load_file(path: str) -> str:
    """Load content from a file.

    Args:
        path: Path to the file to load.

    Returns:
        File content as a string.

    Raises:
        FileNotFoundError: If the file doesn't exist.
        UnicodeDecodeError: If the file cannot be decoded.
    """
    file_path = Path(path)
    result = file_path.read_text(encoding="utf-8")
    return result
```

### Writing Files

Every file that code in `src/` writes from text must have LF line endings only, on every platform
(feat-331-line-endings, GitHub issue #331):

- Write text only through `biz.dfch.specmgr._textio.write_text_lf(path, text)`. It turns every
  `\r\n` and lone `\r` into `\n`, encodes the whole text as UTF-8 and then writes it with
  `Path.write_bytes`, so no newline translation applies and an encoding failure (a lone surrogate)
  raises `UnicodeEncodeError` before the file is opened, which leaves an existing file unchanged.
- Never call `Path.write_text`, a text-mode `open(..., "w")`/`Path.open("w")`, a text-mode
  `tempfile` file or `print(..., file=<file>)` in `src/`.
- Write binary data with `Path.write_bytes` (or a binary mode).
- Console output is not a file: write stderr output with `typer.echo(..., err=True)`,
  `print(..., file=sys.stderr)` or `sys.stderr.write(...)`.
- `plantuml/` stays import-free (no `biz.dfch.specmgr.*` import), so it cannot call the helper; it
  writes binary only (`NamedTemporaryFile` without a mode, the binary default `w+b`).

```python
from pathlib import Path

from biz.dfch.specmgr._textio import write_text_lf


# ✓ LF on every platform, nothing written if the text cannot be encoded
write_text_lf(Path("out.md"), text)

# ✗ CRLF on Windows, and the file is truncated before an encoding failure
# Path("out.md").write_text(text, encoding="utf-8")
```

`tests/test_text_write_guard.py` scans `src/` (AST) and fails on the common text-write forms, including
`io.TextIOWrapper` and the text modes of `gzip.open`/`bz2.open`/`lzma.open`; no module is exempt (`_textio.py`
passes because it writes bytes). The guard is a lint, not a proof: a scan of names cannot decide which bytes
reach the disk, so a form its rules do not name (for example `path.write_bytes(text.encode("utf-8"))`, or
`os.open` without `os.O_BINARY` on Windows) passes it and is still against this rule. The guard's module
docstring states the rules and the contract; do not extend the guard for a form that `src/` does not hold.

### Test Framework

**Requirement:** Use `unittest` for all test cases and follow a consistent structure.

-[ ] All tests must use the `unittest` framework, not `pytest`
-[ ] Tests must be in the `tests/` directory and have the same hierarchy as the source structure
-[ ] Test file names start with `test_`
-[ ] Test classes inherit from `unittest.TestCase`
-[ ] Test class names start with `Test`
-[ ] Test methods start with `test_`
-[ ] Use descriptive names that show what the test does and under what conditions
-[ ] Do not use docstrings for test methods
-[ ] Tests have one *subject under test*. The subject variable name is `sut`. 
-[ ] A test that runs git (or a shell command line that runs git) must run it with a sanitized environment (a copy of `os.environ` without any `GIT_*` variable; `_git_free_env`/`_run_isolated` in `tests/commands/test_lint.py`, `_clean_git_env` in `tests/test_release_sh.py`) and with `cwd` inside its own temporary repository: a git hook exports `GIT_DIR`/`GIT_INDEX_FILE`, and a git command that inherits them acts on the real repository. `tests/conftest.py` removes those variables as a second layer only.
-[ ] Tests have a clear *arrange*-*act*-*assert* (AAA) structure
-[ ] Place shared test fixtures in `fixtures` directory
-[ ] Avoid complex setup/teardown; prefer simple, isolated tests
-[ ] Use `setUp()` and `tearDown()` methods for test initialization and cleanup
-[ ] Mock external dependencies using `unittest.mock`

**Examples**:

```python
. <project-root>
+ src
    + project
      + domainA
        + moduleA1
          : class Calculator
+ tests
    + project
      + domainA
        + moduleA1
          - Test_Calculator.py
            : test_divide_by_zero_fails
            : test_divide_by_int_returns_float
            : test_add_int_and_float_succeeds
```

```python
# test_Calculator.py
class TestCalculator(unittest.TestCase):
    def test_add_int_float_succeeds() -> None:
        expected = 42.0
        addend: int = 5
        summand: float = 37.0

        sut = Calculator()

        result = sut.add(addend, summand)

        self.assertEqual(result, expected)

    def test_divide_by_zero_fails() -> None: ...
```

### Markdown Authoring (Line Wrapping)

**Requirement:** Never break a line inside an inline span (a backtick code span, `**bold**`/`_italic_`
emphasis, or a `[link](url)` label) when hand-wrapping markdown prose to a fixed column width.

- CommonMark normalizes a line ending inside an inline span to a single space during parsing --
  the break is not recoverable as a distinct token afterward.
- This repo's `mdformat` tool/MCP tool (`models/md/_markdown.py::format_text`) uses `mdformat`'s
  default `wrap: "keep"` option, which can only preserve line breaks that survive as real token
  boundaries between separate inline nodes. A break swallowed into a span's content silently
  merges with its neighboring line the next time the file is run through `mdformat`, producing a
  surprisingly large diff for what looks like a purely cosmetic operation.

**Example:**
```markdown
<!-- ✗ Before: line break lands inside the backtick code span -->
See the `## Operational
Concept and Scenarios` section for details.

<!-- After running mdformat: the break inside the span is collapsed to a single space -->
See the `## Operational Concept and Scenarios` section for details.
```

**Best Practices:**
- Prefer not hand-wrapping markdown prose at all -- one long logical line per paragraph is what
  most of this codebase's already-`mdformat`-clean domain body content does.
- If you do hard-wrap for editor readability, always break at a plain word boundary that falls
  outside of any inline span.

### Markdown Authoring (List Items Must Not Soft-Wrap)

**Requirement:** A structurally-checked list item -- one whose own domain model applies a
marker/pattern regex directly against `MarkdownListItem.text` (e.g. `tsk.TaskItem`,
`feat.RequirementItem`/`AcceptanceCriterionItem`/`FeatTaskItem`,
`rsk.ThresholdItem`/`StrategyItem`) -- must never soft-wrap (CommonMark lazy continuation)
across two physical source lines.

- **Authoring side:** keep such a bullet's text on a single physical line, however long, e.g.
  `- REQ-001: The widget must render within 200ms.`, never split across an indented continuation
  line the way a soft-wrapped paragraph would be.
- **Implementation side:** every such subclass's computed field must call
  `MarkdownListItem.single_line_text(self, *, expected: str) -> str`
  (`models/md/markdown_list_item.py`) before running its own regex against the text. This
  rejects a soft-wrapped bullet with an actionable `AssertionError` (field path, 1-based line, an
  explicit "soft-wrapped/lazy-continuation list items are not supported" cause, and a "join onto
  one physical line" fix hint) instead of silently mis-parsing it or failing the domain regex
  with a confusing, unrelated message.
- Free-form list items with no structural check of their own (e.g. `req`'s `## Tags`), and any
  subclass whose own regex already tolerates multiple physical lines via `re.DOTALL` (e.g.
  `rsk.QuadrantItem`/`MitigationItem`/`StatusItem`), must NOT call this guard -- they are meant
  to keep tolerating soft-wraps unchanged.

**Example:**
```markdown
<!-- ✓ Single physical line -->
- REQ-001: The widget must render within 200ms.

<!-- ✗ Soft-wrapped across two physical lines -- rejected by single_line_text() -->
- REQ-001: The widget must render within 200ms
  even under heavy load.
```

### UC Diagram Authoring (feat-185-uc-diagrams)

**Requirement:** Author UC documents and their PlantUML diagram files per the
frozen rulebook `specmgr://uc/plantuml` (content source
`src/biz/dfch/specmgr/uc/data/uc_plantuml.md`). Three points:

1. **Attribution authoring style** — write `Main Success Scenario` steps and
   extension items that **start with the participant's cleaned label**
   (e.g. `Company checks inventory for requested goods.` /
   `Buyer confirms order details and signs for order.`), so the sequence
   skeleton's longest-prefix pre-fill (rulebook §2.9.3) hits and leaves the
   agent the fewest `UNATTRIBUTED` markers to resolve. The pre-fill is
   **positional, not semantic** — the agent may still correct any pre-filled
   arrow the free text shows to be wrong in the
   `generate_uc_sequence_diagram` prompt flow.
2. **Diagram file layout** (rulebook §2.10, CWD-relative for the CLI) —
   `<project>/diagrams/uc/<id>.usecase.puml` + `package.puml` are
   **git-tracked and CLI-regenerable** (`specmgr diagram uc` / `--check`);
   `<id>.sequence.puml` is **git-tracked but agent-owned** — written by the
   prompt flow after attribution (possibly with corrected arrows); the CLI
   **never creates, overwrites, or diffs** it.
3. **The `' validated: structure-only` header** — agent path only, and only
   in the all-unset source state (rulebook §3.4): the sequence file is
   written with that comment as its **first line** (above `@startuml`) so
   the file's provenance is visible. Deterministic CLI output never carries
   it (checker-clean by construction).

### Frontmatter Schema Version (feat-326-related-artifacts)

**Requirement:** The frontmatter `version` is the schema version of the
document type (`<major>.<minor>.0`, no patch level), never a revision of a
document (DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, amending DEC
c9bd618f-8cf6-4edf-a759-fd81da4c4919). Four points:

1. **One source** — a `<Type>Frontmatter` declares `SCHEMA_VERSION` through
   `checked_schema_version` and names its packaged schema history
   (`SCHEMA_HISTORY_FILE`, `<domain>/data/<d>_schema_history.md`). The
   accepted versions on read and the JSON-schema `enum` are the history
   entries of the current major; a schema change adds a history entry
   (newest first, every `### Conversion` starting with the
   set-version-and-validate step) in the same change as the new constant.
2. **Never hand-bump `version`** — SpecMgr writes `SCHEMA_VERSION` on every
   write. A hand fix sets only the `version:` line, and only as a version
   error tells it.
3. **Branch on the signature, never on `field 'version'` alone** — every
   text that gives version or repair advice (prompt data, prompt
   descriptions and docstrings, OpenCode agents, commands and skills)
   handles `written with a newer schema version` by stopping and asking the
   user with the `question` tool (upgrade SpecMgr and touch nothing; a hand
   edit: set only the `version:` line; unsure: change nothing), and
   `not a version in the schema history` by following
   `specmgr://schema-history/<type>`. A body error about an unknown section
   may come from a newer SpecMgr: ask before removing a section, and never
   delete a reference section only to make `validate` pass.
4. **Recognise the newer case structurally in code** — catch the parse
   error and call `models.md._util.is_schema_version_newer` (it finds the
   `SchemaVersionNewerError` the version validator raises in the exception
   chain; a failure reconstructed by a read cache has no chain, so parse the
   text again); never match the message text. The texts themselves are
   frozen in the DEC.

## TODO

* Use "uv", do not use "pip"
* Use "setuptools", do not use "hatchling"

## Rationale

These conventions were chosen to:

1. **Simplicity:** Modern Python types are more intuitive than typing aliases
2. **Clarity:** Assert statements provide clear preconditions and invariants
3. **Consistency:** `result` variable name makes return values obvious
4. **Type Safety:** Mandatory type hints ensure code is self-documenting and catch type errors early
5. **Readability:** Followed conventions make the codebase easier to understand and maintain

## Changelog

- **2026-08-06:** Initial version created
- **2026-08-06:** Added Python 3.11+ type requirements
- **2026-08-06:** Added assert statement requirement
- **2026-08-06:** Added variable naming convention requirement
- **2026-08-06:** Added mandatory type hints requirement
- **2026-08-06:** Added documentation requirements with reference to AGENTS.md
- **2026-08-06:** Added test framework conventions
- **2026-08-06:** Added test file organization guidelines
- **2026-08-06:** Added test method naming conventions
- **2026-08-06:** Added test data and fixtures guidelines
- **2026-09-02:** Added markdown line-wrapping convention (avoid breaking inside inline spans)
- **2026-09-09:** Added markdown list-item soft-wrap convention (structurally-checked list items
  must stay on one physical line; call `MarkdownListItem.single_line_text()`)
- **2026-10-05:** Added UC diagram authoring convention (attribution authoring style, diagram
  file layout, structure-only header) — feat-185-uc-diagrams Phase 140
- **2026-12-23:** Added the two-line SPDX license header convention (AGPL-3.0-only) —
  feat-322-license
- **2026-12-24:** Added the frontmatter schema version convention (schema history,
  signature branches, structural newer-version detection) — feat-326-related-artifacts
- **2026-12-25:** Added the "Writing Files" convention (text only through `write_text_lf`, LF on
  every platform) — feat-331-line-endings
- **2026-12-26:** "Writing Files": the text-write guard is a lint for the common forms, not a
  proof — feat-331-line-endings Phase 160
