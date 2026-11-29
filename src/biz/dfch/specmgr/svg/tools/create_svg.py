# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""``@mcp.tool()`` wrapper: create_svg (feat-275-svg Phase 120, REQ-012).

``create_svg`` stores caller-supplied SVG text as a new ``svg`` document, like every
``create_<d>``: specmgr owns the frontmatter and writes a fresh specmgr block (status ``draft``,
``version`` ``1.0.0``, ``created`` = ``updated`` = now, no ``classification``). ``content`` is
the body: one block inside it is removed without being read (REQ-012), the root ``title`` comes
from the content or from the ``title`` parameter, and the composed text is validated in full
before anything is written (REQ-005). A content failure returns the non-raising
``ValidateResult`` and writes nothing (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e); caller-usage
errors raise ``ValueError`` before any file access.

**Language variants (feat-197-i18n).** The markdown domains' rules, unchanged: with
``language`` omitted/``"en"`` a fresh id is assigned and ``id`` must be omitted; with another
language ``id`` is the shared id of the existing EN source, the variant is written under the EN
source's exact file name into ``docs/svg/{language}/<id[:2]>/``, and an existing variant is never
overwritten (``FileExistsError``; ``adopt_svg`` imports a file again for an existing variant).

**Standalone until Phase 130.** ``svg`` is not in the domain registry yet, so the id and
language checks use the type-free primitives (``svg.tools._content``); the messages are the
markdown domains' ones.
"""

from __future__ import annotations

import uuid

from ...general.models import ValidateResult, ValidationErrorEntry
from ...general.tools._doc_paths import new_variant_path, sharded_doc_path, slugify
from ...general.tools._path_safety import DEFAULT_LANGUAGE
from ...general.tools._timestamps import now_timestamp
from ...general.tools.validate import _CAUGHT_EXCEPTIONS, _MAX_VALIDATE_ERROR_CHARS
from ...models.md import CURRENT_SCHEMA_VERSION
from ...models.md._errors import BODY_CHANNEL, wrap_tool_errors
from ...models.md._markdown import snippet
from ...server import mcp
from ..models.v1 import SvgFrontmatter
from ._cache import read_svg
from ._content import check_id_and_language, check_language, check_title_argument, prepare_body
from ._lock import svg_lock, svg_lock_key
from ._paths import SVG_SUFFIX, SVG_TYPE_NAME, ensure_svg_base_dir, find_en_source, find_svg_path
from ._write import compose_document, write_svg_file

#: The status every new document, and every new language variant, starts with (REQ-007).
_CREATE_STATUS = "draft"


@mcp.tool(
    name="create_svg",
    title="Create svg",
    description=(
        "Create a new svg document from SVG text: assigns a fresh id, writes a fresh specmgr frontmatter block "
        '(the `metadata` element with id="specmgr", status draft) as the first child of the root `svg` element, '
        "validates the complete file and writes it to docs/svg/en/<id[:2]>/<uuid>-<slug>.svg (the slug from the "
        "root `title`). `content` is the body (the SVG text); one specmgr block inside it is discarded unread, "
        'while two blocks, or id="specmgr" on another element, are a content failure. The root `title` element '
        "is the artifact title: when `content` has none, pass `title` and it is inserted (XML-escaped) as the "
        "first child of the root; `content` without a root `title` and without `title`, an empty root `title`, "
        "and a `title` for content that already has a root `title` are content failures. For a file on disk "
        "(for example a large diagram export) use `adopt_svg` with its path instead of passing its text. A "
        "content-validation failure returns a non-raising `ValidateResult` (`valid=False`, a single "
        "`errors[].message` capped at 300 chars as the generic `validate` tool caps it) instead of raising; "
        "nothing is written in that case (DEC f14f125e-eaad-4f4f-a6fd-3c931bed726e). The structure reference "
        "is the `get_svg_schema` tool (the generated JSON Schema); the `get_svg_template`/`get_svg_example` "
        "tools return the authoring template and a complete sample. The accepted input form and the security "
        "allowlist are in the `specmgr://svg/rules` resource. Returns the newly created document's frontmatter "
        "only; use `get_svg` to read it afterward. The optional `language` parameter (default 'en', "
        "feat-197-i18n) selects the language: omitted/'en' = a new document with a fresh id (`id` must then be "
        "omitted); a non-default ISO 639-1-shaped lowercase two-letter code (e.g. 'de') creates a TRANSLATION "
        "of an existing svg document: `id` -- the shared id of the existing EN source document -- is then "
        "required, the EN source must exist (else `SvgNotFoundError`), and the variant is written to "
        "docs/svg/{language}/<id[:2]>/ under the EN source's exact file name with status draft. An existing "
        "variant is never overwritten (`FileExistsError`; use `adopt_svg` with the id to import a file again). "
        "A malformed `language`, one with no packaged heading-mapping table, a missing `id` for a non-default "
        "language, an `id` for the default language, a malformed `id`, and a `title` that is blank or contains "
        "`]]>` or a character XML 1.0 does not allow are a `ValueError` raised before any file access."
    ),
)
def create_svg(
    content: str,
    title: str | None = None,
    id: str | None = None,  # pylint: disable=redefined-builtin
    language: str = DEFAULT_LANGUAGE,
) -> SvgFrontmatter | ValidateResult:
    """Create and write a new ``svg`` document from SVG text.

    Parameters
    ----------
    content:
        The SVG text: the body of the new document. One specmgr block inside it is removed
        without being read.
    title:
        The artifact title, inserted as the root ``title`` element when ``content`` has none;
        must be omitted when ``content`` has a root ``title``.
    id:
        The shared id of the existing EN source document; required for a non-default
        ``language``, forbidden for the default language.
    language:
        The language to create the document in (default ``"en"``).

    Returns
    -------
    SvgFrontmatter | ValidateResult
        The new document's frontmatter only, or, on a content failure, the non-raising
        ``ValidateResult`` (``valid=False``, one message capped at 300 characters); nothing is
        written in that case.

    Raises
    ------
    ValueError
        A caller-usage error, before any file access (see the tool description).
    SvgNotFoundError
        A non-default ``language`` was given and no EN source document with ``id`` exists.
    FileExistsError
        The variant of ``id`` in this ``language`` already exists.
    """
    check_language(language)
    check_id_and_language(id, language)
    check_title_argument(title)

    is_variant = language != DEFAULT_LANGUAGE
    new_id = id if is_variant else str(uuid.uuid4())
    assert new_id is not None
    now = now_timestamp()
    new_frontmatter = SvgFrontmatter(
        id=new_id,
        type="svg",
        status=_CREATE_STATUS,
        created=now,
        updated=now,
        version=CURRENT_SCHEMA_VERSION,
    )
    try:
        with wrap_tool_errors(domain=SVG_TYPE_NAME, tool="create_svg", channel=BODY_CHANNEL):
            body = prepare_body(content, title)
            text, doc = compose_document(body, new_frontmatter)
    except _CAUGHT_EXCEPTIONS as ex:
        message = snippet(str(ex), max_chars=_MAX_VALIDATE_ERROR_CHARS)
        return ValidateResult(valid=False, errors=[ValidationErrorEntry(message=message)])

    if is_variant:
        _write_variant(new_id, language, text)
        return new_frontmatter

    path = sharded_doc_path(ensure_svg_base_dir(), new_id, slugify(doc.title), suffix=SVG_SUFFIX)
    write_svg_file(path, text)
    read_svg(path)  # warm the cache with this write's own validated content
    return new_frontmatter


def _write_variant(id_: str, language: str, text: str) -> None:
    """Write the new ``language`` variant of the EN document ``id_`` (the markdown domains' variant branch).

    Runs under the variant's own per-language lock, so the existence guard and the write are
    atomic with respect to every other mutation of this variant.

    Raises
    ------
    SvgNotFoundError
        No EN source document with ``id_`` exists.
    FileExistsError
        The variant already exists, in any shard of the language directory.
    """
    assert language != DEFAULT_LANGUAGE, language

    with svg_lock(svg_lock_key(id_, language)):
        source_path = find_en_source(id_, language)
        path = new_variant_path(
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
        write_svg_file(path, text)
        read_svg(path)  # warm the variant's own cache entry (path-keyed; the EN entry is untouched)
