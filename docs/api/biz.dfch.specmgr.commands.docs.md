# `biz.dfch.specmgr.commands.docs`

``docs`` -- regenerate ``docs/api/`` and ``docs/GENERATED.md`` from the codebase.

Defaults to writing into the repo's ``docs/`` directory, so pre-commit hook
and CI backstop invocations (no ``--output``) produce byte-identical output
for an unchanged tree. Pass ``--output`` to write elsewhere instead (e.g. a
scratch directory) without touching the real ``docs/`` tree. Writes two
things under the chosen base directory:

* ``api/*.md`` -- one Markdown API reference per module (plus a
  ``api/README.md`` index); the default ``docs/api/`` is committed to the
  repo so it browses directly on GitHub without a build step. Stale pages
  (modules that no longer exist in the source tree) are pruned after the
  current pages are written: every flat ``api/*.md`` file whose name is
  neither the ``README.md`` index nor a page written in this run is
  deleted. Pruning is skipped entirely whenever the run cannot be trusted
  to have written the full current set (see ``_generate_api_docs``).
* ``GENERATED.md`` -- implemented-domain list, first-line module docstrings
  grouped by domain, and a test-file count; the machine-generated
  counterpart that ``AGENTS.md`` points to instead of embedding.

Run this after any structural change (new module, new domain, new test
file) and commit the result -- see ``AGENTS.md`` "Developer Commands".

## Functions

### `_collect_all_modules(package_name: str) -> tuple[list[str], bool]`

Recursively collect all module names in a package.

Args:
    package_name: Dotted name of the package to walk.

Returns:
    ``(modules, complete)`` -- the collected module names (always
    including ``package_name`` itself) and a flag that is ``True`` only
    when the package import and the ``pkgutil.walk_packages`` walk both
    ran to completion. When either fails, the walk is aborted at the
    point of failure, the returned list is then partial, and
    ``complete`` is ``False``.


### `_collect_module_docs_by_domain() -> dict[str, list[tuple[str, str]]]`

Collect first-line module docstrings, grouped by top-level domain package.


### `_count_test_files() -> int`

Count ``test_*.py`` files under ``tests/`` -- static, no subprocess.


### `_extract_module_docstring(file_path: pathlib.Path) -> str | None`

Extract the first docstring from a Python file.


### `_find_ruff() -> pathlib.Path | None`

Locate the ``ruff`` binary once per command run, or ``None`` when unavailable.

Prefers the current interpreter's own ``bin/`` directory (``Path(sys.executable).parent
/ "ruff"`` -- the uv-managed venv's ruff, the same binary ``uv run --frozen ruff``
drives), falling back to a bare ``ruff`` on ``PATH``. ``ruff`` lives in the ``test``
extra, so a published ``[cli]``/``[mcp]``-only install may not have it at all; the
caller degrades to unformatted output (with one warning) rather than failing.


### `_format_signature(func: Any) -> str`

Format a function signature, tolerating uninspectable callables.


### `_generate_api_docs(api_dir: pathlib.Path, package: str) -> tuple[int, int, list[pathlib.Path]]`

Write one Markdown file per module of ``package`` under ``api_dir``, plus a README index.

After the current pages are written, stale pages are pruned: every flat
``*.md`` file directly in ``api_dir`` whose name is neither the
``README.md`` index nor a filename written in this run is deleted.
Nested directories and files of any other type are never touched.
Pruning is skipped entirely (nothing is deleted, pruned count 0)
whenever the run cannot be trusted to have written the full current
set: zero pages written, any module failed to import mid-run, or
module collection was truncated before the walk completed.

Every written file is rendered verbatim: the single in-place
``ruff format`` over the run's written paths happens once, after all
writes, in the caller (see ``docs`` and
``_ruff_format_written_markdown``).

Args:
    api_dir: Directory to write the module pages and index into.
    package: Dotted name of the package to document.

Returns:
    ``(written, pruned, written_paths)`` -- the number of module files
    written, the number of stale pages pruned, and the list of every
    markdown path written in this run (the per-module pages plus the
    ``README.md`` index when it was written), in write order.


### `_generate_module_markdown(module_name: str) -> str | None`

Generate Markdown documentation for a single module, or ``None`` if unimportable.


### `_get_classes(module: Any) -> list[tuple[str, typing.Any]]`

Get all classes defined (not merely imported) in a module.

A member whose name contains ``[`` is skipped: a Python identifier cannot
contain ``[``, so such a name is never a source-level binding, only a
global injected at runtime -- pydantic's parametrized-generic copies such
as ``PagedResult[UcSummary]``, which pydantic stores in the generic's own
module on some Python versions and not on others (feat-338-python-3-14,
D2, REQ-007). An explicitly named alias such as ``IntPage =
PagedResult[int]`` is a real binding and stays listed.


### `_get_functions(module: Any) -> list[tuple[str, typing.Any]]`

Get all functions defined (not merely imported) in a module.

Names in ``_EXCLUDED_FUNCTION_NAMES`` (the PEP 649 ``__annotate__``) are skipped.


### `_get_module_doc(module: Any) -> str`

Extract module docstring.


### `_list_domain_packages() -> dict[str, list[str]]`

List domain packages and their subpackages (``models/``).


### `_pruning_was_skipped(module_count: int) -> bool`

Report whether the run that just wrote ``module_count`` pages must have skipped pruning.

``_generate_api_docs`` returns only ``(written, pruned, written_paths)``, so the
skip state is re-derived here instead: the run was untrustworthy when module
collection was truncated, or when fewer pages were written than modules
were collected (a per-module import failure). Both checks are cheap --
every import has already been cached in ``sys.modules`` by the run
itself. A healthy run with nothing to prune passes both checks.


### `_ruff_format_written_markdown(ruff: pathlib.Path | None, paths: list[pathlib.Path]) -> None`

Run ONE in-place ``ruff format`` over the markdown paths the run wrote (embedded code blocks only).

``ruff format <paths...>`` reformats the fenced code blocks inside each file while
leaving the prose byte-identical, so the generated ``docs/`` tree is ``ruff format
--check``-clean without the pre-commit ``ruff-format`` hook and the ``specmgr docs``
byte-identity check being mutually exclusive on the same file (first hit: a docstring
embedded in ``biz.dfch.specmgr.server.md`` carries an Example block ruff would
reformat). A missing ``ruff`` (``None`` -- the ``test`` extra is not installed) or an
empty path list skips the call entirely (the caller's one "ruff not found" warning
already fired); a non-zero ruff exit (unexpected for well-formed markdown) degrades
to one warning naming ``ruff``, the exit code, and the first line of ruff's stderr
(a deterministic ``(no stderr)`` fallback when ruff printed nothing) -- the command
still succeeds and the files remain as ``ruff`` left them (``ruff`` processes each
file independently, so successfully-formatted files stay formatted); and a resolved
ruff that cannot be executed (an ``OSError`` from the subprocess call -- e.g. the
binary vanished between resolution and invocation, or is not executable) degrades
the same way: one warning naming ``ruff``, the command still succeeds, and the
files remain as written. The command never fails on ruff.


### `_stable_signature_str(func: Any) -> str | None`

Render ``func``'s signature as a string, stable across repeated runs and Python versions.

``str(inspect.signature(func))`` already includes the surrounding
parentheses. Three things make this otherwise non-reproducible, breaking
the pre-commit hook / CI drift check for ``docs/api/*.md``:

* Parameters annotated via ``Annotated[T, typer.Option(...)]`` (as every
  Typer command uses) render that metadata's default ``repr()``, which
  embeds the object's memory address -- different on every run.
* A type's qualified name can include a private submodule that varies by
  Python version (see ``_PRIVATE_SUBMODULE_RE`` above).
* Absolute paths in default ``Path`` parameters vary by checkout location
  (e.g. ``/home/user/...`` vs ``/home/runner/...`` in CI), so they are
  normalized to just the final path component (see ``_ABSOLUTE_PATH_RE``).


### `docs(output: Annotated[pathlib.Path | None, <typer.models.OptionInfo object>] = None) -> None`

Regenerate ``api/`` and ``GENERATED.md`` from the codebase.

Defaults to the repo's ``docs/`` directory so the pre-commit hook and CI
backstop (both run with no ``--output``) produce reproducible output for
an unchanged tree. Pass ``--output`` to write elsewhere instead, without
touching the real ``docs/`` tree. After the current pages are written,
stale ``api/*.md`` pages are pruned; the pruning count is echoed only
when non-zero, and a warning is echoed whenever pruning was skipped
because the run was untrustworthy (see ``_generate_api_docs``). Run this
after any structural change and commit the result (see ``AGENTS.md``).

Every rendered markdown document (the per-module ``api/*.md`` pages, the
``api/README.md`` index, and ``GENERATED.md``) is ruff-formatted after
the run has written all of them: one in-place ``ruff format <paths...>``
call over the written paths (embedded fenced code blocks only -- the
prose stays byte-identical), so docstrings that embed code ruff would
reformat (first hit: an mcp-SDK ``Example`` block pulled into
``biz.dfch.specmgr.server.md``) no longer make the pre-commit
``ruff-format`` hook and this command's byte-identity check mutually
exclusive. This joins the existing ``_stable_signature_str``
normalizations that already make the output reproducible over raw
source. The ``ruff`` binary is resolved once per run (``_find_ruff``:
the current interpreter's ``bin/`` first, then ``PATH``); when it is
unavailable -- ``ruff`` lives in the ``test`` extra, so a published
``[cli]``/``[mcp]``-only install lacks it -- one warning is emitted and
the call is skipped (the files stay as written), so the command never
fails on this (the ``similarity`` extra's availability-decided-at-call-time
precedent); when the single call exits non-zero (unexpected for
well-formed markdown), one warning names ``ruff`` and the exit code,
the command still succeeds, and the files remain as ``ruff`` left them
(``ruff`` processes each file independently, so successfully-formatted
files stay formatted).


### `generate_generated_md() -> str`

Generate the full contents of ``docs/GENERATED.md``.


### `generate_module_reference() -> str`

Generate the 'Module Reference' section from first-line docstrings.

