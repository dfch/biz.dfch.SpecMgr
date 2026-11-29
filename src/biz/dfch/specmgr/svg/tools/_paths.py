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

"""SVG (``svg``) base directory resolution and id -> path lookup (feat-275-svg Phase 120, REQ-002).

A thin, ``svg``-specific layer over the generic ``general.tools._doc_paths`` module, mirroring
``set.tools._paths`` function for function. The one difference is the file suffix: ``svg``
documents are ``.svg`` files, so every listing and lookup passes the keyword-only
``suffix=SVG_SUFFIX`` of the shared sharded-layout helpers (feat-275 Task 110.100).

Documents live sharded under the shared docs root as
``{docs root}/svg/{language}/{id[:2]}/{uuid}-{slug}.svg`` (the uniform per-language layout of
feat-245, ``en`` included). There is no ``SPECMGR_SVG_DIR`` env var and no ``_envregistry``
entry: ``svg`` delegates to the shared ``SPECMGR_DOCS_DIR``-rooted default exactly like
``set``. There is no other location and no drop zone: a ``.svg`` file outside the shard
positions is not listed and not found by id.

:func:`svg_base_dir` never creates the directory; only :func:`ensure_svg_base_dir` does, for
the write paths (``create_svg``, ``adopt_svg``).

**Cache-backed scan.** :func:`find_svg_path` scans through the content-hash-validated
per-domain cache (DEC bfd76370-b59b-4d65-b550-a969f6c93c9d): it passes ``._cache``'s
``read_svg`` as ``find_doc_path_by_id``'s ``read_fn`` and the domain-wide reconcile as its
``reconcile_fn``, exactly like ``set``. The lookup is content-based: the frontmatter ``id`` is
compared, never the file name (REQ-006).

The domain is not in the shared domain registry yet (``general.tools._domains``, Phase 130), so
nothing here reads the registry; the suffix is stated once, as :data:`SVG_SUFFIX`, and Phase 130
registers the same value as the registry's ``WholeBodyDomain.suffix``.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path

from ...general.tools._path_safety import DEFAULT_LANGUAGE
from ...general.tools._doc_paths import (
    DocNotFoundError,
    doc_base_dir,
    doc_domain_base_dir,
    ensure_doc_base_dir,
    find_doc_path_by_id,
    iter_doc_paths,
    iter_doc_paths_all_languages,
)
from ..models.v1 import SvgDocument
from ._cache import read_svg, reconcile_svg_cache

__all__ = [
    "SVG_SUFFIX",
    "SVG_TYPE_NAME",
    "SvgNotFoundError",
    "ensure_svg_base_dir",
    "find_en_source",
    "find_svg_path",
    "iter_all_svg_paths",
    "iter_svg_paths",
    "svg_base_dir",
]

#: The document type name, and the name of the domain's directory under the docs root.
SVG_TYPE_NAME = "svg"

#: The file suffix of every ``svg`` document (REQ-002).
SVG_SUFFIX = ".svg"


class SvgNotFoundError(LookupError):
    """No ``svg`` document file found matching the given id.

    A separate class from ``general.tools._doc_paths.DocNotFoundError``, not a subclass of it,
    the same relationship ``set.tools._paths.SetNotFoundError`` has to nothing generic.
    """


def svg_base_dir(language: str | None = None) -> Path:
    """Return the configured ``svg`` document base directory of ``language``, without creating it.

    Every language, ``None``/omitted or ``"en"`` included, resolves to ``docs/svg/{language}/``
    (the omitted language targets the ``en/`` directory), exactly as for every markdown domain
    (see :func:`general.tools._doc_paths.doc_base_dir`).

    Parameters
    ----------
    language:
        The document language to resolve.

    Returns
    -------
    Path
        The resolved ``svg`` document base directory.
    """
    result = doc_base_dir(SVG_TYPE_NAME, language)
    return result


def ensure_svg_base_dir(language: str | None = None) -> Path:
    """Return the configured ``svg`` document base directory of ``language``, creating it if missing.

    Only the write paths (``create_svg``, ``adopt_svg``) call this; every other tool uses the
    read-only :func:`svg_base_dir`.

    Parameters
    ----------
    language:
        The document language to resolve -- see :func:`svg_base_dir`.

    Returns
    -------
    Path
        The resolved, now-guaranteed-to-exist base directory.
    """
    result = ensure_doc_base_dir(SVG_TYPE_NAME, language)
    return result


def iter_svg_paths(language: str | None = None) -> Iterator[Path]:
    """Yield every ``svg`` document of ``language``: the sharded ``*.svg`` listing, sorted.

    Every ``*.svg`` file exactly one shard directory below the language directory; a flat
    file, a file in a non-hex directory and any deeper nesting are excluded (feat-245). Yields
    nothing if the directory does not exist.

    Parameters
    ----------
    language:
        The document language whose directory to scan -- see :func:`svg_base_dir`.

    Returns
    -------
    Iterator[Path]
        An iterator over the matching, sorted paths.
    """
    result = iter_doc_paths(svg_base_dir(language), suffix=SVG_SUFFIX)
    return result


def iter_all_svg_paths() -> Iterator[Path]:
    """Yield the domain-wide live ``*.svg`` listing: the sharded listing of every language directory.

    Returns
    -------
    Iterator[Path]
        ``en/`` first, then every shape-valid language directory (see
        :func:`general.tools._doc_paths.iter_doc_paths_all_languages`).
    """
    result = iter_doc_paths_all_languages(doc_domain_base_dir(SVG_TYPE_NAME), suffix=SVG_SUFFIX)
    return result


def _get_svg_id(doc: SvgDocument) -> str | None:
    """Extract the id from a parsed :class:`SvgDocument` (``find_doc_path_by_id``'s ``get_id_fn``)."""
    result: str | None = doc.frontmatter.id
    return result


def _reconcile_svg_scan(scan_paths: Iterable[Path]) -> None:  # pylint: disable=unused-argument
    """Reconcile the ``svg`` cache against the domain-wide live listing (the ``find_svg_path`` ``reconcile_fn``).

    A scan of one language directory does not cover the whole domain, so the cache is
    reconciled against the union of every language's listing, never against ``scan_paths``
    alone (which would evict the other languages' entries) -- the ``set`` shape.
    """
    reconcile_svg_cache(list(iter_all_svg_paths()))


def find_svg_path(base_dir: Path, id_: str) -> Path:
    """Resolve an ``id`` to its on-disk file path under ``base_dir``.

    Scans the sharded ``*.svg`` listing of ``base_dir`` (shard-narrowed first, the full listing
    as the fallback), reading each file through the cache-backed :func:`~._cache.read_svg` and
    comparing ``frontmatter.id`` with ``id_``. A file that fails to parse is skipped: one broken
    file must not prevent the lookup of a different, valid id.

    Parameters
    ----------
    base_dir:
        The language's own directory, e.g. ``docs/svg/en``.
    id_:
        The id to look up.

    Returns
    -------
    Path
        The resolved file path.

    Raises
    ------
    SvgNotFoundError
        No file's ``frontmatter.id`` matches ``id_``.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(id_, str), type(id_)
    assert id_.strip()

    try:
        result = find_doc_path_by_id(
            base_dir, id_, read_svg, _get_svg_id, reconcile_fn=_reconcile_svg_scan, suffix=SVG_SUFFIX
        )
    except DocNotFoundError as ex:
        raise SvgNotFoundError(
            f"no svg document found with id {id_!r}. The id must be the bare document "
            f"UUID, without a domain prefix (use '<uuid>', not 'svg-<uuid>')."
        ) from ex
    return result


def find_en_source(id_: str, language: str) -> Path:
    """Resolve the EN source document of a ``language`` variant (feat-197: a variant requires its EN source).

    Parameters
    ----------
    id_:
        The shared document id.
    language:
        The variant's (non-default) language, named in the message.

    Returns
    -------
    Path
        The path of the parseable EN document with ``id_``.

    Raises
    ------
    SvgNotFoundError
        No parseable EN document with ``id_`` exists (the markdown domains' wording).
    """
    assert isinstance(id_, str), type(id_)
    assert language != DEFAULT_LANGUAGE, language

    try:
        result = find_svg_path(svg_base_dir(), id_)
    except SvgNotFoundError as ex:
        raise SvgNotFoundError(
            f"cannot create the {language!r} variant of svg {id_!r}: "
            f"no (parseable) {DEFAULT_LANGUAGE!r} source document with this id exists. "
            f"A language variant requires its {DEFAULT_LANGUAGE!r} source "
            f"-- create the {DEFAULT_LANGUAGE!r} document first, and pass its id."
        ) from ex
    return result
