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

"""Per-language document location for the read-only translation tools (feat-197-i18n Phase 140).

The shared, private, ``mcp``-free helper behind the ``list_languages`` and ``check_translation_drift`` tools: given a
document ``type``/``id`` it finds the on-disk document of one *language* (or of every language) without ever
touching the EN-only scans of the other generic tools (REQ-013) -- it resolves each language's own directory through
the domain's own ``<d>_base_dir(language)`` (DEC 38efdb66 item 1, refined by feat-245-shard-docs: every language, EN
included = the sharded ``docs/{type}/{language}/`` directory), reads through the domain's own cache-backed
``load_by_id``/``read_<d>`` (a variant is parsed through its language's heading table, derived from its path
position), and discovers the
language directories of a domain through the shared :func:`~biz.dfch.specmgr.general.tools._doc_paths.
iter_language_dirs`. Nothing here writes, creates, or invalidates anything.

**Per-domain adapters.** The fourteen i18n-eligible domains (:data:`~biz.dfch.specmgr.general.tools._language_guard.
LANGUAGE_AWARE_DOMAINS`) all expose the same three callables under the same names -- ``<d>.tools._paths.<d>_base_dir``,
``<d>.tools._io.load_by_id``, ``<d>.tools._cache.read_<d>`` -- so the adapter table is built by one loop instead of
42 hand-written imports; a domain that lacks one fails at import time, loudly. The fourth adapter field, the document
file suffix, is read from the domain registry (``WholeBodyDomain.suffix``: ``.md`` for every markdown domain, ``.svg``
for ``svg``, feat-275-svg Task 180.100), so a document of a domain with another suffix is located (and its parse
failure surfaced) exactly like a markdown document.

**Located, parseable or not.** :func:`locate` returns a :class:`Location` for a document that exists on disk: a
healthy one carries ``parseable=True``; a document that exists but fails to parse (a broken file, or a language whose
heading table is missing) is *still located* -- ``parseable=False`` with the parse-failure message, the string form of
the very exception the domain's cache-backed reader raises, so it is byte-identical to the domain's ``list_<d>``
failed-row ``error`` and to ``get_<d>``'s ``ParseFailureResult.error`` for the same file in the same language (DEC
9080b37c). A document that does not exist at all raises the domain's own ``XNotFoundError`` (a ``LookupError``).
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from ..models.language_list_result import LanguageEntry, LanguageListResult
from ._doc_paths import doc_domain_base_dir, find_parse_failure, iter_language_dirs
from ._domains import whole_body_domain
from ._language_guard import LANGUAGE_AWARE_DOMAINS
from ._path_safety import DEFAULT_LANGUAGE, assert_within

__all__ = ["Location", "list_language_variants", "locate"]


@dataclass(frozen=True)
class _DomainAdapter:
    """One domain's three language-aware callables plus its document file suffix (see the module docstring)."""

    base_dir: Callable[[str | None], Path]
    load_by_id: Callable[[Path, str], tuple[Path, object]]
    read: Callable[[Path], object]
    suffix: str


@dataclass(frozen=True)
class Location:
    """A language variant of a document that exists on disk.

    Attributes
    ----------
    language:
        The language code of the variant (``"en"`` for the default-language document in the ``en/`` sharded directory).
    path:
        The resolved on-disk path.
    parseable:
        ``True`` if the document parses in its language; ``False`` if it exists but fails to parse.
    error:
        ``None`` if ``parseable``, else the parse-failure message.
    """

    language: str
    path: Path
    parseable: bool
    error: str | None


def _build_adapters() -> dict[str, _DomainAdapter]:
    """Build the per-domain adapter table from the domains' own modules (one loop; a missing callable fails loudly)."""
    result: dict[str, _DomainAdapter] = {}
    for domain in LANGUAGE_AWARE_DOMAINS:
        paths = importlib.import_module(f"...{domain}.tools._paths", __package__)
        io = importlib.import_module(f"...{domain}.tools._io", __package__)
        cache = importlib.import_module(f"...{domain}.tools._cache", __package__)
        result[domain] = _DomainAdapter(
            base_dir=getattr(paths, f"{domain}_base_dir"),
            load_by_id=io.load_by_id,
            read=getattr(cache, f"read_{domain}"),
            suffix=whole_body_domain(domain).suffix,
        )
    return result


_ADAPTERS: dict[str, _DomainAdapter] = _build_adapters()


def _reader_reporting_table_errors(read: Callable[[Path], object]) -> Callable[[Path], object]:
    """Wrap a domain reader so a heading-table ``ValueError`` is reported as a parse failure, not propagated.

    ``find_parse_failure`` surfaces ``AssertionError``/``ValidationError``/``yaml.YAMLError`` as a parse failure; the
    heading-table loader's plain ``ValueError`` (a language directory whose language has no packaged table) would
    propagate out of it. For the read-only listing such a document *exists* and is merely unusable, so it is reported
    like any other unparseable document -- the ``ValueError``'s text becomes the failure message.
    """

    def wrapper(path: Path) -> object:
        try:
            result = read(path)
        except ValidationError:
            raise
        except ValueError as ex:
            raise AssertionError(str(ex)) from ex
        return result

    return wrapper


def locate(type_: str, id_: str, language: str) -> Location:
    """Locate the ``language`` variant of document ``id_`` of ``type_`` on disk, parseable or not.

    The caller has already validated ``type_`` (a language-aware domain), ``id_`` and ``language`` (shape, and for
    a non-default language the heading table) -- this function does no argument validation of its own beyond
    asserts, and reads nothing but the one language's directory.

    Parameters
    ----------
    type_:
        One of the fourteen i18n-eligible domains.
    id_:
        The document id (shared by every language variant).
    language:
        The language to locate; ``"en"`` = the ``en/`` sharded directory.

    Returns
    -------
    Location
        The located document; ``parseable=False`` (with ``error``) when it exists but fails to parse.

    Raises
    ------
    LookupError
        The domain's own ``XNotFoundError``: no document with this id exists in this language's directory.
    ValueError
        The resolved path lies outside the language's base directory (``assert_within``, defense in depth).
    """
    assert isinstance(type_, str), type(type_)
    assert type_ in _ADAPTERS, type_
    assert isinstance(id_, str), type(id_)
    assert isinstance(language, str), type(language)

    adapter = _ADAPTERS[type_]
    base_dir = adapter.base_dir(language)
    try:
        path, _document = adapter.load_by_id(base_dir, id_)
    except LookupError:
        failure = find_parse_failure(base_dir, id_, _reader_reporting_table_errors(adapter.read), suffix=adapter.suffix)
        if failure is None:
            raise
        failure_path, error = failure
        assert_within(base_dir, failure_path)
        result = Location(language, failure_path.resolve(), False, error)
        return result
    assert_within(base_dir, path)
    result = Location(language, path.resolve(), True, None)
    return result


def list_language_variants(type_: str, id_: str) -> LanguageListResult:
    """List every language the document ``id_`` of ``type_`` exists in (REQ-012, ACC-008).

    Probes the EN directory explicitly and then every OTHER shape-valid ``{language}`` subdirectory of the domain's
    base directory (:func:`~biz.dfch.specmgr.general.tools._doc_paths.iter_language_dirs` -- in feat-245's uniform
    sharded layout the loop also yields the ``en/`` directory itself, which is skipped because the explicit probe
    above already covered it, the same ``DEFAULT_LANGUAGE`` skip :func:`~biz.dfch.specmgr.general.tools._doc_paths.
    iter_doc_paths_all_languages` carries), each through :func:`locate`. ``"en"`` leads the result when the EN
    source exists and is never invented when it does not; the other languages follow sorted by code. A variant
    that exists but fails to parse is listed with ``parseable=False``. Only documents with the domain's own file
    suffix participate (the domains' own scans are ``*.md`` globs, ``*.svg`` for ``svg``), so a sibling asset of
    another suffix or a shape-invalid directory name is never reported.

    Parameters
    ----------
    type_:
        One of the fourteen i18n-eligible domains (already validated by the caller).
    id_:
        The document id (already validated by the caller).

    Returns
    -------
    LanguageListResult
        The languages found, in order, with one entry per language.

    Raises
    ------
    LookupError
        The domain's own ``XNotFoundError``: the document exists in no language at all (no EN source and no
        variant), with the message naming that fact.
    """
    assert isinstance(type_, str), type(type_)
    assert type_ in _ADAPTERS, type_
    assert isinstance(id_, str), type(id_)

    locations: list[Location] = []
    missing_en: LookupError | None = None
    try:
        locations.append(locate(type_, id_, DEFAULT_LANGUAGE))
    except LookupError as ex:
        missing_en = ex
    for language, _directory in iter_language_dirs(doc_domain_base_dir(type_)):
        if language == DEFAULT_LANGUAGE:
            continue  # the explicit probe above already covered EN (feat-245: `en/` is a language dir now)
        try:
            locations.append(locate(type_, id_, language))
        except LookupError:
            continue
    if not locations:
        assert missing_en is not None
        raise type(missing_en)(
            f"no {type_} document with id {id_!r} exists in any language (neither the {DEFAULT_LANGUAGE!r} source "
            f"nor a language variant was found)"
        ) from missing_en
    entries = [
        LanguageEntry(language=loc.language, path=str(loc.path), parseable=loc.parseable, error=loc.error)
        for loc in locations
    ]
    result = LanguageListResult(type=type_, id=id_, languages=[entry.language for entry in entries], entries=entries)
    return result
