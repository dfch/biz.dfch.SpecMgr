# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""``@mcp.tool()`` wrapper: adopt_svg (feat-275-svg Phase 120, REQ-013).

``adopt_svg`` is ``create_svg`` for a file: an agent cannot pass megabytes of SVG text as a tool
argument, so the tool reads the SVG file at ``path`` and stores its text under the rules of
``create_svg`` (REQ-012). The file at ``path`` is never changed or moved, unless it is the stored
file of the document itself. The source path is not confined, following ``parse_svg`` and every
other ``parse_<d>``, which read any path they are given.

With the ``id`` of an existing document the call imports the file again for that document
instead of creating one (a regenerated diagram, or a stored file that another tool damaged):

- the stored document parses: its frontmatter is kept (``updated`` bumped) and its body is
  replaced;
- the stored file does not parse (for example an optimizer removed the specmgr block): a fresh
  block with that ``id`` is written -- except when its block was written with a newer schema
  version (feat-326 REQ-014; a newer SpecMgr may have written it, so a fresh block would downgrade
  it): then nothing is written and the non-raising ``ValidateResult`` carries the version error
  (``written with a newer schema version``), recognised structurally (the
  ``SchemaVersionNewerError`` of the version validator), never by text;
- in both cases the document keeps its ``id``, its path and its file name, and ``path`` may be
  the stored file itself;
- when the incoming file has no root ``title`` and no ``title`` parameter is passed, the stored
  document's root ``title`` is inserted; only when the stored file gives no title either is the
  missing title a content failure that names the ``title`` parameter.

For EN an ``id`` that names no document is the domain's not-found error. For another language
the ``id`` names the EN source (a missing EN source is the feat-197 not-found error): the
variant is created when it does not exist yet (like ``create_svg``, so its title comes from the
file or the ``title`` parameter) and imported again when it does.

The tool needs no lock of its own: it takes the document lock of the target ``(id, language)``
like every write. A new EN document (no ``id``) gets a fresh id and takes no lock, like
``create_svg``.

The id and language are checked with the registry-aware ``validate_id``/``guard_language``
(``svg.tools._content``), before any file access. The source file's size is checked with
``stat()`` against the body and block limits together before the file is read into memory
(feat-275-svg Task 190.160): a larger file is the non-raising ``ValidateResult``, and nothing
is read.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from ...general.models import ValidateResult, ValidationErrorEntry
from ...general.tools._doc_paths import find_parse_failure, new_variant_path, sharded_doc_path, slugify
from ...general.tools._path_safety import DEFAULT_LANGUAGE, assert_within
from ...general.tools._timestamps import now_timestamp
from ...general.tools.validate import _CAUGHT_EXCEPTIONS, _MAX_VALIDATE_ERROR_CHARS
from ...models.md._errors import BODY_CHANNEL, wrap_tool_errors
from ...models.md._util import is_schema_version_newer
from ...models.md._markdown import snippet
from ...server import mcp
from ..models.v1 import AdoptSvgResult, SvgFrontmatter, SvgParseError, parse_svg
from ..models.v1._block import locate
from ..models.v1._precheck import check_raw_size
from ._cache import read_svg
from ._content import check_id, check_language, check_title_argument, prepare_body
from ._io import load_by_id
from ._lock import svg_lock, svg_lock_key
from ._paths import (
    SVG_SUFFIX,
    SVG_TYPE_NAME,
    SvgNotFoundError,
    ensure_svg_base_dir,
    find_en_source,
    find_svg_path,
    svg_base_dir,
)
from ._write import compose_document, write_svg_file

_TOOL = "adopt_svg"

#: The status of a fresh specmgr block (a new document, or a stored file that did not parse).
_CREATE_STATUS = "draft"


@mcp.tool(
    name="adopt_svg",
    title="Adopt svg",
    description=(
        "Store the SVG file at `path` as an svg document: `create_svg` for a file, for images too large to pass "
        "as text (pass an absolute path; the server's working directory may differ from yours). The file is read "
        "and stored under the rules of `create_svg`: a fresh specmgr block, one block inside the file discarded "
        "unread, the root `title` from the file or from `title` (inserted when the file has none). The file at "
        "`path` is never changed or moved, unless it is the stored file of the document itself. With the `id` of "
        "an existing document the call imports the file again for that document instead (a regenerated diagram, "
        "or a stored file another tool damaged, for example one whose specmgr block an optimizer removed -- "
        "`path` may then be the stored file itself): when the stored document parses, its frontmatter is kept "
        "(`updated` bumped) and its body replaced; when it does not, a fresh block with that `id` is written, "
        "except when the stored block was written with a newer schema version: then nothing is written and a "
        "non-raising `ValidateResult` (`valid=False`) carries the error `written with a newer schema version` "
        "(upgrade SpecMgr, or ask the user whether the version was raised by hand); "
        "either way the document keeps its id, path and file name; when the file has no root `title` and no "
        "`title` is passed, the stored document's title is carried over. For EN an `id` that names no document "
        "raises `SvgNotFoundError`. With a non-default `language` (a lowercase two-letter code, e.g. 'de') `id` "
        "is required and names the EN source (a missing EN source raises `SvgNotFoundError`): the variant is "
        "created when it does not exist yet and imported again when it does. Returns `AdoptSvgResult`: the "
        "stored document's frontmatter and its absolute path. A content-validation failure returns a "
        "non-raising `ValidateResult` (`valid=False`, a single message capped at 300 chars) and changes nothing "
        "(DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e). A `path` without the suffix `.svg`, a malformed `language` "
        "or one with no packaged heading-mapping table, a malformed `id`, a missing `id` for a non-default "
        "`language`, and a `title` that is blank or contains `]]>` or a character XML 1.0 does not allow are a "
        "`ValueError` raised before any file access; a missing or unreadable `path` raises the `OSError`-family "
        "error (`FileNotFoundError`, ...). The structure reference is the `get_svg_schema` tool (the generated "
        "JSON Schema); the `get_svg_template`/`get_svg_example` tools return the authoring template and a "
        "complete sample. The accepted input form and the security allowlist are in the `specmgr://svg/rules` "
        "resource."
    ),
)
def adopt_svg(
    path: str,
    title: str | None = None,
    id: str | None = None,  # pylint: disable=redefined-builtin
    language: str = DEFAULT_LANGUAGE,
) -> AdoptSvgResult | ValidateResult:
    """Store the SVG file at ``path`` as a new ``svg`` document, or import it again for document ``id``.

    Parameters
    ----------
    path:
        The SVG file to read: any readable path with the suffix ``.svg``.
    title:
        The artifact title, inserted as the root ``title`` element when the file has none.
    id:
        The id of the existing document to import the file again for (for a non-default
        ``language``: the shared id of the EN source, required).
    language:
        The language of the stored document (default ``"en"``).

    Returns
    -------
    AdoptSvgResult | ValidateResult
        The stored document's frontmatter and absolute path, or, on a content failure or a stored
        block written with a newer schema version (``written with a newer schema version``), the
        non-raising ``ValidateResult``; nothing is changed in that case.

    Raises
    ------
    ValueError
        A caller-usage error, before any file access (see the tool description).
    OSError
        ``path`` is missing (``FileNotFoundError``) or unreadable.
    SvgNotFoundError
        For EN, ``id`` names no document; for another language, the EN source does not exist.
    """
    source = Path(path)
    if source.suffix != SVG_SUFFIX:
        raise ValueError(
            f"path {path!r} does not have the suffix {SVG_SUFFIX!r}; adopt_svg reads an SVG file (`*{SVG_SUFFIX}`)"
        )
    check_language(language)
    if id is not None:
        check_id(id)
    elif language != DEFAULT_LANGUAGE:
        raise ValueError(
            f"id is required to adopt a {language!r} variant: pass the shared id of the existing EN source document "
            f"(a translation reuses its id; no fresh id is assigned)"
        )
    check_title_argument(title)

    try:
        with wrap_tool_errors(domain=SVG_TYPE_NAME, tool=_TOOL, channel=BODY_CHANNEL):
            check_raw_size(source.stat().st_size, "the file")
    except _CAUGHT_EXCEPTIONS as ex:
        result_too_large = _invalid(ex)
        return result_too_large
    content = source.read_text(encoding="utf-8")
    if id is None:
        result = _adopt_new(content, title)
        return result
    result = _adopt_for_id(content, title, id, language)
    return result


def _fresh_frontmatter(id_: str) -> SvgFrontmatter:
    """Return a fresh frontmatter with ``id_``: status ``draft``, ``created`` = ``updated`` = now."""
    now = now_timestamp()
    result = SvgFrontmatter(
        id=id_,
        type="svg",
        status=_CREATE_STATUS,
        created=now,
        updated=now,
    )
    return result


def _invalid(error: Exception) -> ValidateResult:
    """Return the non-raising content-failure result for ``error``."""
    message = snippet(str(error), max_chars=_MAX_VALIDATE_ERROR_CHARS)
    result = ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])
    return result


def _adopt_new(content: str, title: str | None) -> AdoptSvgResult | ValidateResult:
    """Store ``content`` as a new EN document with a fresh id (the ``create_svg`` case)."""
    new_frontmatter = _fresh_frontmatter(str(uuid.uuid4()))
    try:
        with wrap_tool_errors(domain=SVG_TYPE_NAME, tool=_TOOL, channel=BODY_CHANNEL):
            body, line_map = prepare_body(content, title)
            text, doc = compose_document(body, new_frontmatter, line_map=line_map)
    except _CAUGHT_EXCEPTIONS as ex:
        result_invalid = _invalid(ex)
        return result_invalid

    path = sharded_doc_path(ensure_svg_base_dir(), new_frontmatter.id, slugify(doc.title), suffix=SVG_SUFFIX)
    write_svg_file(path, text)
    read_svg(path)  # warm the cache with this write's own validated content
    result = AdoptSvgResult(frontmatter=new_frontmatter, path=str(path.resolve()))
    return result


def _adopt_for_id(content: str, title: str | None, id_: str, language: str) -> AdoptSvgResult | ValidateResult:
    """Import ``content`` again for document ``id_`` of ``language``, or create the ``language`` variant."""
    is_variant = language != DEFAULT_LANGUAGE
    with svg_lock(svg_lock_key(id_, language)):
        source_path = find_en_source(id_, language) if is_variant else None
        base_dir = svg_base_dir(language)
        stored_path, frontmatter_, fallback_title, newer = _stored_state(base_dir, id_, is_variant)
        if newer is not None:
            result_newer = _invalid(newer)
            return result_newer
        try:
            with wrap_tool_errors(domain=SVG_TYPE_NAME, tool=_TOOL, channel=BODY_CHANNEL):
                body, line_map = prepare_body(content, title, fallback_title=fallback_title)
                text, _doc = compose_document(body, frontmatter_, line_map=line_map)
        except _CAUGHT_EXCEPTIONS as ex:
            result_invalid = _invalid(ex)
            return result_invalid

        if stored_path is None:
            assert source_path is not None
            stored_path = new_variant_path(
                ensure_svg_base_dir(language),
                source_path,
                id_,
                language,
                SVG_TYPE_NAME,
                SVG_TYPE_NAME,
                find_svg_path,
                read_svg,
                suffix=SVG_SUFFIX,
            )
        write_svg_file(stored_path, text)
        read_svg(stored_path)  # warm the cache with this write's own validated content
    result = AdoptSvgResult(frontmatter=frontmatter_, path=str(stored_path.resolve()))
    return result


def _stored_state(
    base_dir: Path, id_: str, is_variant: bool
) -> tuple[Path | None, SvgFrontmatter, str | None, Exception | None]:
    """Return the stored file of ``id_``, the frontmatter to write, the fallback title and a newer-version error.

    Returns
    -------
    tuple[Path | None, SvgFrontmatter, str | None, Exception | None]
        ``(path, frontmatter, title, newer)``: for a stored document that parses, its path, its
        frontmatter with ``updated`` bumped and ``version`` set to the schema version (the version the write
        writes), its title and ``None``; for a stored file that does
        not parse, its path, a fresh frontmatter with ``id_``, the title it still gives (or
        ``None``) and, when its block was written with a newer schema version, that parse error
        (else ``None``); for a variant that does not exist yet, ``None``, a fresh frontmatter,
        ``None`` and ``None``.

    Raises
    ------
    SvgNotFoundError
        For EN, no file of ``id_`` exists at all.
    """
    try:
        path, doc = load_by_id(base_dir, id_)
    except SvgNotFoundError:
        failure = find_parse_failure(base_dir, id_, read_svg, suffix=SVG_SUFFIX)
        if failure is not None:
            failure_path = failure[0]
            assert_within(base_dir, failure_path)
            result_broken = (
                failure_path,
                _fresh_frontmatter(id_),
                _readable_title(failure_path),
                _newer_version_error(failure_path),
            )
            return result_broken
        if not is_variant:
            raise
        result_absent = (None, _fresh_frontmatter(id_), None, None)
        return result_absent
    assert_within(base_dir, path)
    # The returned frontmatter carries the version the write puts on disk, the type's schema version, not an older
    # accepted one the stored block may hold (feat-326 Phase 210, G1).
    frontmatter_ = doc.frontmatter.model_copy(
        update={"updated": now_timestamp(), "version": type(doc.frontmatter).SCHEMA_VERSION}
    )
    result = (path, frontmatter_, doc.title, None)
    return result


def _newer_version_error(path: Path) -> Exception | None:
    """Return the parse error of a stored file whose block was written with a newer schema version, else ``None``.

    feat-326 REQ-014: such a block may come from a newer SpecMgr, so ``adopt_svg`` must not replace it with a
    fresh one (that would downgrade the document). The file is parsed again here, uncached (a failure
    reconstructed by the read cache has no exception chain), and the newer case is recognised structurally by
    ``is_schema_version_newer`` (the ``SchemaVersionNewerError`` the version validator raises), never by text.
    A file that cannot be read gives ``None`` (the caller's other failure paths handle it).
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        result_unreadable = None
        return result_unreadable
    result: Exception | None = None
    try:
        with wrap_tool_errors(domain=SVG_TYPE_NAME, tool=_TOOL):
            parse_svg(text)
    except _CAUGHT_EXCEPTIONS as ex:
        if is_schema_version_newer(ex):
            result = ex
    return result


def _readable_title(path: Path) -> str | None:
    """Return the root ``title`` text a stored file that does not parse still gives, or ``None``.

    The file gives a title when it is well-formed far enough to locate its root ``title``
    element and that element is not empty (REQ-013). A file that is not valid UTF-8 gives no
    title, like any other unreadable one, so the ``title`` parameter is needed (feat-275-svg Task
    250.130, full review G7). The lookup before this call already raises the shared
    ``UnicodeDecodeError`` for a stored file that is not UTF-8 (the markdown domains' read path,
    issue #279), so this case is reached when the file is replaced between the two reads.
    """
    try:
        title = locate(path.read_text(encoding="utf-8")).title_text
    except (SvgParseError, UnicodeDecodeError):
        result_none = None
        return result_none
    result = title or None
    return result
