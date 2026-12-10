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

"""Generic, doc-type-agnostic base directory resolution, filename slugification,
and id -> path lookup (plan Task 3.10).

A single module shared across document domains (REQ now, UC later) instead
of a copy per domain: one root
env var (:data:`DOCS_DIR_ENV_VAR`, default :data:`DEFAULT_DOCS_ROOT`) holds
every doc type's own subdirectory (``{root}/{type_name}/``, e.g. ``docs/req/``
for ``type_name="req"``) -- the domain's own base directory
(:func:`doc_domain_base_dir`), under which every language keeps its own
sharded directory (the uniform layout, feat-245:
``docs/{type}/{language}/{id[:2]}/{id}-{slug}.md``, ``en`` included).


This module has no ``mcp``/file-write
dependency beyond read-only directory listing: :func:`doc_base_dir` never
creates the directory (a read-only tool shouldn't have that side effect),
only :func:`ensure_doc_base_dir` does.

**Cache-backed scan (feat-107-doc-cache Phase 3/4).** :func:`find_doc_path_by_id`
no longer re-parses a file's raw text unconditionally on every scan. Its
``read_fn`` parameter (formerly a text-taking ``parse_fn``) is expected to
be a domain's own content-hash-validated, cache-backed reader (e.g.
``req.tools._cache.read_req``) -- when a candidate file's on-disk content
hash is unchanged since the last time that path was read, ``read_fn``
returns the cached result without re-invoking the underlying parser
(DEC bfd76370-b59b-4d65-b550-a969f6c93c9d). Callers may also pass
``reconcile_fn`` (a domain's own cache-reconcile callable, e.g.
``req.tools._cache.reconcile_req_cache``), invoked once against the freshly
materialized live path listing *before* any per-file work, dropping any
cached entry for a file deleted outside specmgr's own tooling (REQ-005) --
this keeps orphan cleanup to a cheap set comparison rather than additional
file reads. The filesystem nonetheless remains the sole source of truth
(DEC 33c5ab08-ff58-4c73-8c32-23abaf3838e3): a cache entry is only ever a
memoization keyed by a validated content hash, so a stale entry is
structurally impossible -- it can only ever cost one extra parse, never an
incorrect result.

**Skip-on-parse-failure now also catches ``yaml.YAMLError`` (feat-107-doc-cache
Phase 6, REQ-010).** :func:`find_doc_path_by_id`'s per-file scan loop skips
a file that fails to parse so one broken file never blocks lookup of a
different, valid id. Before Phase 6 this only caught ``AssertionError``/
``ValueError``, which does not include ``yaml.YAMLError`` (not a
``ValueError`` subclass) -- even though every ``parse_<domain>`` genuinely
raises it unwrapped for malformed frontmatter YAML, and both ``DocCache``'s
own ``CACHEABLE_ERROR_TYPES`` and ``general.tools._listing.build_summaries``
already treated it as a normal, skippable failure. This was confirmed
pre-existing and unrelated to the cache mechanism itself (unchanged since
before Phase 3), but folded into this same remediation pass since it sits
in code this feature already touches and directly contradicts the cache's
own failure-handling contract.

**Skip-on-parse-failure now also catches ``FileNotFoundError`` (feat-107-doc-cache
Phase 8, REQ-014).** This scan iterates over a path list materialized at
one point in time (the directory-listing snapshot up front), but the
generic ``delete`` tool in ``general.tools`` only holds the *target*
document's own per-id lock, never a whole-domain lock, while ``get_*``/
``list_*`` intentionally take no lock at all (DEC
33c5ab08-ff58-4c73-8c32-23abaf3838e3) -- so a concurrent ``delete`` of *any
other* document in the same domain can remove a file between the scan's
directory listing and that file's own turn in the loop, raising
``FileNotFoundError`` out of ``read_fn``. Before Phase 8 this was not
caught here, even though it is the identical race class REQ-012 (Phase 6)
closed for ``feat`` alone, whose rename-based cache integration REQ-012
originally (and, per its own now-corrected text, incorrectly) claimed was
the only trigger for this class of bug -- the generic ``delete`` tool
triggers the exact same race for every one of the other domains. A file
vanishing mid-scan this way is now skipped exactly like any other
unparseable file, and the scan continues looking for the target id.

**Uniform sharded per-language layout (feat-245, Phase 100 -- refining DEC
38efdb66 item 1).** Every document of a UUID whole-body domain lives in a
shard subdirectory of its language's own directory, the shard named by the
first :data:`SHARD_DIGITS` characters of the document's uuid:
``docs/{type}/{language}/{id[:2]}/{id}-{slug}.md`` -- for every language,
English included. The flat-EN location DEC 38efdb66 item 1 reserved
(``docs/{type}/<type>-<id>-<slug>.md``) is retired: sharding already moves
every English file, so the compatibility argument is void --
:func:`doc_base_dir`/:func:`ensure_doc_base_dir` resolve every language
(``None`` (omitted) or the default language EN
(:data:`~biz.dfch.specmgr.general.models.heading_table.DEFAULT_LANGUAGE`)
included, no flat special case) to ``docs/{type}/{language}/``, so an
omitted language targets the ``en/`` directory. File names carry no
``{type}-`` prefix: the prefix-less ``<uuid>-<slug>.md`` convention
:func:`sharded_doc_path` builds (DEC's existing naming extended to every
sharded domain, REQ-002). The read path is shard-only (REQ-003, the hard
cut-over): :func:`iter_doc_paths` yields a language directory's sharded
listing (``<base>/*/*.md``, sorted by relative path), so a file directly
under ``docs/{type}/`` (missing language dir) or directly under
``docs/{type}/{language}/`` (missing shard dir) is invisible to every
``list_<d>``/``get_<d>``/id-resolution consumer;
:func:`find_doc_path_by_id`/:func:`find_parse_failure` scan the shard
derived from the id (:func:`shard_token`) first and fall back to the
language's full sharded listing, so a document whose placement disagrees
with its id still resolves (the filesystem remains the sole source of
truth, DEC 33c5ab08-ff58-4c73-8c32-23abaf3838e3). The EN-only consumers
(each domain's own scan via the omitted-language base directory, plus
``list_references``, ``find_related``/``find_similar_text``,
``get_reference_diagram(_all)``) are re-rooted at the ``en/`` directory by
that same omitted-language resolution -- ``None`` maps to ``en/``, never
the domain root -- so they never see a variant file by directory layout
alone (REQ-013/ACC-014, DEC 38efdb66 item 8, re-stated for the uniform
layout). :func:`language_for_doc_path` recovers the language a given
document path is encoded by: the path's first subdirectory under the
domain's own base directory (:func:`doc_domain_base_dir`), a shape-
validated two-letter name (``"en"`` included); any other position -- a
flat file, a non-shape-validated first subdirectory, a path outside the
base -- parses canonical. :func:`iter_doc_paths_all_languages` yields the
domain-wide live listing -- the union of the sharded listings of ``en/``
plus every shape-valid ``{language}/`` subdirectory -- that a domain's
reconcile-on-scan needs once a single language's scan no longer covers the
whole domain. Languages and shards sit at different path levels, so no
directory ever plays two roles: the two-letter code that is also a valid
two-hex shard name (``"de"``) needs no disambiguation (the shard/language
collision the uniform layout kills). Only a shard directory named by
exactly :data:`SHARD_DIGITS` lowercase-hex characters is read (feat-245
Phase 180, D4): a file in a non-hex directory is as invisible as a flat
one. An EMPTY shard or language directory -- e.g. the one the generic
``delete`` tool leaves behind after removing its last document -- is
expected and harmless (feat-245 Phase 180, I2; documented, not pruned):
git does not track empty directories, every read path here treats it as
no files, and pruning would race a concurrent ``create_<d>`` of a
different id in the same shard (the locks are per id, not per shard).

**A per-domain file suffix (feat-275, Task 110.100).** The write-path
helpers (:func:`sharded_doc_path`, :func:`sharded_variant_path`,
:func:`new_variant_path`, :func:`assert_variant_absent`), the listings
(:func:`iter_doc_paths`, :func:`iter_doc_paths_all_languages`) and the id
resolution (:func:`find_doc_path_by_id`, :func:`find_parse_failure`) take a
keyword-only ``suffix`` (default :data:`DEFAULT_DOC_SUFFIX`, ``.md``), so a
domain whose documents are not markdown (``svg``) uses the same sharded
layout with its own suffix. Every markdown call site keeps the default,
whose behavior is unchanged; the per-domain value is stated once, in the
registry (``general.tools._domains.WholeBodyDomain.suffix``).

**A companion :func:`find_parse_failure` surfaces the parse-failure a skipped id
encodes (feat-150-mcp-lifecycle-commands Phase 1a, DEC
9080b37c-82b3-4f63-81f1-79641d0bf14c).** :func:`find_doc_path_by_id`'s
skip-on-parse-failure behavior above is deliberate and unchanged -- but it
means ``get_<d>`` on a document whose own file is broken raised only the
generic not-found error, with no parse cause/path/line, and that generic
error was being discarded client-side anyway (the DEC 519d1206
``isError: true`` truncation chain). :func:`find_parse_failure` recovers
exactly that case: it scans for the single file whose stem encodes the id
(``f"{id_}-"`` prefix), attempts the domain's own cache-backed reader on it,
and returns ``(path, str(exc))`` when that read raises a parse error, so
``get_<d>`` can return a non-raising
:class:`~biz.dfch.specmgr.general.models.ParseFailureResult` whose ``error``
text is byte-identical to the domain's ``list_<d>`` failed-row ``error``
(both are ``str()`` of the same exception from the same reader -- identical field
path and cause, including the trailing pydantic documentation line --
feat-162-doc-cache-exception-footer, GitHub issue #162, fixed ``DocCache``'s
exception reconstruction to preserve that footer on a warm re-raise). It returns
``None`` otherwise (no name match, a vanished file, or a name-matching file
that parses cleanly), leaving the caller to re-raise its original not-found
error unchanged. It does not alter :func:`find_doc_path_by_id`'s documented
skip behavior; of the generic id-resolving tools, only ``delete``,
``validate``, and ``list_references`` keep raising exactly as before on a
broken target -- ``update``/``edit``/``set_status``/
``set_classification`` now return the non-raising
:class:`~biz.dfch.specmgr.general.models.ParseFailureResult` via this probe
on their own ``XNotFoundError`` catch (feat-170-update-edit-parse-failure,
GitHub issue #170, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f, case 4 of the
DEC 519d1206-4d2a-4500-9046-6db635209996 workaround chain).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import TypeVar

import yaml
from pydantic import ValidationError

from ... import _envregistry
from ._path_safety import DEFAULT_LANGUAGE, LANGUAGE_PATTERN, assert_language

__all__ = [
    "DEFAULT_DOCS_ROOT",
    "DEFAULT_DOC_SUFFIX",
    "DOCS_DIR_ENV_VAR",
    "DocNotFoundError",
    "SHARD_DIGITS",
    "assert_variant_absent",
    "doc_base_dir",
    "doc_domain_base_dir",
    "ensure_doc_base_dir",
    "find_doc_path_by_id",
    "find_parse_failure",
    "iter_doc_paths",
    "iter_doc_paths_all_languages",
    "iter_language_dirs",
    "language_for_doc_path",
    "new_variant_path",
    "sharded_doc_path",
    "sharded_variant_path",
    "shard_token",
    "slugify",
]

#: Environment variable that overrides the shared documents root directory.
DOCS_DIR_ENV_VAR = "SPECMGR_DOCS_DIR"

#: The registry record for :data:`DOCS_DIR_ENV_VAR` (feat-208, Phase 110;
#: migrated to the registry accessor in Phase 120): the central env-var
#: registry is the single authority for the variable's default and for its
#: set-but-empty-falls-back-to-default read semantics (:func:`_docs_root`
#: resolves ``Path(_envregistry.get_with_default(DOCS_DIR_ENV_VAR))`` -- an
#: unset or empty value falls back to the record's default).
_docs_dir_var = _envregistry.register(
    DOCS_DIR_ENV_VAR,
    default="docs",
    description=(
        "Shared base directory root for the document-type domains that do not have their own dedicated "
        "directory environment variable (req, uc, tsk, qa, prb, gol, rsk, dec, sop, vcr, sysrs, txt, set, svg). "
        "Each domain's own subdirectory is appended automatically, e.g. docs/req; every such domain "
        "directory holds per-language sharded subdirectories, English included (docs/req/en/<id[:2]>/..., "
        "the shard named by the id's first two hex digits), and the base resolved for an omitted "
        "language is docs/<type>/en/."
    ),
    owner="general",
    format="filepath",
    empty_falls_back_to_default=True,
)

#: Default documents root directory, relative to the current working
#: directory (derived from the registry record above -- the registry is the
#: single authority for the default; feat-208, Phase 110). The assert
#: narrows the type for static checkers only (the record was registered
#: with the non-None default literally above -- a program invariant,
#: conventions Rule 2, mirroring ``_envregistry.get_with_default``'s own
#: narrowing).
assert _docs_dir_var.default is not None, (
    f"{DOCS_DIR_ENV_VAR!r} is registered with a non-None default above; the derived constant cannot be None"
)
DEFAULT_DOCS_ROOT = Path(_docs_dir_var.default)

#: Anything that isn't a lowercase ASCII letter or digit, run-collapsed.
_NON_ALNUM_RUN_PATTERN = re.compile(r"[^a-z0-9]+")

#: Maximum length of a slugified title.
_SLUG_MAX_LENGTH = 60

#: Fallback slug used when a title has no alphanumeric characters at all.
_FALLBACK_SLUG = "doc"

#: The number of leading id characters a document's shard directory is named
#: by (feat-245, REQ-001): two lowercase-hex digits -- 256 shard directories
#: bound any directory to ~N/256 files. The count is a fixed constant (no
#: env var): no two-hex string can equal a domain name (every two-character
#: domain name contains a non-hex letter: ``u`` or ``q``), whereas a
#: three-digit prefix could (``dec`` is three pure-hex characters, producing
#: ``docs/dec/dec/`` and confusing layout inference).
SHARD_DIGITS = 2

#: A shard directory name: exactly :data:`SHARD_DIGITS` lowercase-hex
#: characters (feat-245 Phase 180, D4) -- derived from the constant, never a
#: literal, so the read scan and the lint placement gate cannot disagree on
#: the shard shape.
_SHARD_DIR_PATTERN = re.compile(rf"[0-9a-f]{{{SHARD_DIGITS}}}")

#: The default document file suffix (feat-275, Task 110.100): every markdown
#: domain's documents are ``<uuid>-<slug>.md``. Every path helper below takes
#: a keyword-only ``suffix`` parameter defaulting to it, so a domain whose
#: documents carry another suffix (``.svg``, feat-275) reuses the same sharded
#: layout, listing, id lookup and parse-failure probe; every markdown call site
#: keeps the default. The per-domain value is stated once, in the registry
#: (``general.tools._domains.WholeBodyDomain.suffix``).
DEFAULT_DOC_SUFFIX = ".md"

#: The accepted shape of a document file suffix (:func:`_assert_suffix`): a
#: leading dot and one or more ASCII letters or digits -- a single path
#: component's own final suffix (what ``Path.suffix`` returns), so no path
#: separator, no second dot and no glob metacharacter can reach a ``glob``
#: pattern or a file name built from it.
_SUFFIX_PATTERN = re.compile(r"\.[A-Za-z0-9]+")

#: Parsed-document type returned by a caller-supplied ``parse_fn``.
_DocT = TypeVar("_DocT")


class DocNotFoundError(LookupError):
    """No document file found matching the given id, under a given base directory."""


def _assert_suffix(suffix: str) -> None:
    """Assert that ``suffix`` is a document file suffix of the accepted shape (feat-275, Task 110.100).

    A program invariant (conventions Rule 2): the suffix is a registry
    constant (``WholeBodyDomain.suffix``), never caller input, so a wrong
    value is a programming error. Accepted: a leading dot followed by one or
    more ASCII letters or digits (:data:`_SUFFIX_PATTERN`, e.g. ``".md"``,
    ``".svg"``) -- no path separator, no second dot, no glob metacharacter.

    Parameters
    ----------
    suffix:
        The document file suffix to check.
    """
    assert isinstance(suffix, str), type(suffix)
    assert suffix.startswith("."), suffix
    assert "/" not in suffix and "\\" not in suffix, suffix
    assert _SUFFIX_PATTERN.fullmatch(suffix) is not None, suffix


def _docs_root() -> Path:
    """Return the configured documents root directory, without creating it.

    Reads :data:`DOCS_DIR_ENV_VAR` through the central env-var registry's
    ``get_with_default`` accessor, falling back to the record's default
    (the derived :data:`DEFAULT_DOCS_ROOT`) when the variable is unset or
    set-but-empty (feat-208, Phase 120).
    """
    result = Path(_envregistry.get_with_default(DOCS_DIR_ENV_VAR))
    return result


def doc_domain_base_dir(type_name: str) -> Path:
    """Return the domain's own base directory (``{docs root}/{type_name}``, e.g. ``docs/req``), without creating it.

    The parent of every per-language directory (feat-245, the uniform
    sharded layout): ``docs/{type_name}/{language}/`` for every language --
    the ``en/`` directory the omitted language of :func:`doc_base_dir`
    targets, plus one directory per other language. This is the position
    :func:`language_for_doc_path` derives the effective language from (the
    document path's first subdirectory under this directory) and
    :func:`iter_language_dirs` discovers over (every shape-valid two-letter
    subdirectory of it is a language location, ``en/`` included). Reads
    :data:`DOCS_DIR_ENV_VAR` through the central env-var registry's
    ``get_with_default`` accessor, falling back to the record's default
    (the derived :data:`DEFAULT_DOCS_ROOT`) when the variable is unset or
    set-but-empty. Never creates the directory.

    Parameters
    ----------
    type_name:
        The document type's subdirectory name, e.g. ``"req"``.

    Returns
    -------
    Path
        The resolved domain base directory for ``type_name`` documents.
    """
    assert isinstance(type_name, str), type(type_name)
    assert type_name.strip()

    result = _docs_root() / type_name
    return result


def doc_base_dir(type_name: str, language: str | None = None) -> Path:
    """Return the base directory for ``type_name`` documents, in the given language, without creating it.

    Resolves the language's own directory under the domain base
    (:func:`doc_domain_base_dir`): ``docs/{type_name}/{language}/`` --
    **every language, ``en`` included, no flat special case** (feat-245,
    the uniform sharded layout, refining DEC 38efdb66 item 1, whose
    flat-EN location is retired). ``None`` (omitted) therefore resolves to
    the ``en/`` directory -- the EN-only call sites (every domain's own
    ``iter_<d>_paths()``/``find_<d>_path()`` scans, ``config_info()``, and
    the EN-only consumers ``list_references``, ``find_related``/
    ``find_similar_text``, ``get_reference_diagram(_all)``) pass no
    language and are re-rooted at ``en/`` by construction, never seeing a
    variant file (REQ-003/REQ-005; the invariant holds only because
    ``None`` maps to ``en/`` rather than raising or returning the domain
    root). Any non-None value is shape-guarded by
    :func:`_path_safety.assert_language` first (a caller-supplied payload
    like ``"../../etc"`` never reaches the path join) -- the guard runs on
    the resolved value, so the defaulted ``"en"`` passes through the same
    single code path. Read-only tools/resources use this so merely reading
    never has the side effect of creating the directory -- see
    :func:`ensure_doc_base_dir` for the write path.

    Parameters
    ----------
    type_name:
        The document type's subdirectory name, e.g. ``"req"``.
    language:
        The document language to resolve. ``None`` (the default) or
        :data:`DEFAULT_LANGUAGE` (``"en"``) resolve to the ``en/``
        directory; any other shape-validated code (e.g. ``"de"``) resolves
        to that code's own directory under the domain base.

    Returns
    -------
    Path
        The resolved base directory for ``type_name`` documents (in the
        given language).
    """
    assert isinstance(type_name, str), type(type_name)
    assert type_name.strip()

    if language is None:
        language = DEFAULT_LANGUAGE
    assert_language(language)
    result = doc_domain_base_dir(type_name) / language
    return result


def ensure_doc_base_dir(type_name: str, language: str | None = None) -> Path:
    """Return the base directory for ``type_name`` documents, in the given language, creating it if missing.

    Only a doc type's ``create_*`` tool should call this -- every other
    tool/resource uses the read-only :func:`doc_base_dir` instead. The
    optional ``language`` parameter selects the same per-language
    ``docs/{type_name}/{language}/`` resolution as :func:`doc_base_dir`
    (feat-245: every language, ``en`` included; the omitted language
    targets the ``en/`` directory) before the directory is created.

    Parameters
    ----------
    type_name:
        The document type's subdirectory name, e.g. ``"req"``.
    language:
        The document language to resolve -- see :func:`doc_base_dir`.

    Returns
    -------
    Path
        The resolved, now-guaranteed-to-exist base directory for
        ``type_name`` documents (in the given language).
    """
    assert isinstance(type_name, str), type(type_name)
    assert type_name.strip()

    result = doc_base_dir(type_name, language)
    result.mkdir(parents=True, exist_ok=True)
    return result


def slugify(title: str) -> str:
    """Derive a filename-safe slug from a document title.

    Lowercases
    ``title``, collapses every run of non-``[a-z0-9]`` characters into a
    single ``-``, strips leading/trailing ``-``, truncates to
    :data:`_SLUG_MAX_LENGTH` characters (stripping a trailing ``-`` again in
    case the truncation lands mid-run), and falls back to
    :data:`_FALLBACK_SLUG` if the result would otherwise be empty (e.g. a
    title with no alphanumeric characters at all).

    Parameters
    ----------
    title:
        The document title to slugify.

    Returns
    -------
    str
        The filename-safe slug.
    """
    assert isinstance(title, str), type(title)

    slug = _NON_ALNUM_RUN_PATTERN.sub("-", title.lower()).strip("-")
    slug = slug[:_SLUG_MAX_LENGTH].strip("-")
    result = slug or _FALLBACK_SLUG
    return result


def shard_token(id_: str) -> str:
    """Return the shard directory name for ``id_``: its first :data:`SHARD_DIGITS` characters.

    The shard a document of id ``id_`` is placed in (feat-245, REQ-001):
    ``id_[:SHARD_DIGITS]`` -- e.g. ``"de"`` for ``"deadbeef-..."`` -- the
    two-hex prefix of the uuid that names the directory
    ``docs/{type}/{language}/{shard}/``. In every sharded domain ``id_`` is
    a canonical lowercase-hex uuid, so the token is a valid shard name by
    construction; no further validation runs here (id shape is guarded at
    the tool boundary, :func:`_path_safety.assert_uuid`).

    Parameters
    ----------
    id_:
        The document id whose shard to derive.

    Returns
    -------
    str
        The shard directory name (the id's first :data:`SHARD_DIGITS`
        characters).
    """
    assert isinstance(id_, str), type(id_)
    assert id_.strip()

    result = id_[:SHARD_DIGITS]
    return result


def sharded_doc_path(base_dir: Path, id_: str, slug: str, *, suffix: str = DEFAULT_DOC_SUFFIX) -> Path:
    """Return the sharded document path ``base_dir/{shard}/{id_}-{slug}{suffix}``, creating the shard directory.

    The single shared write-path layout helper every ``create_<d>`` tool
    builds its target over (feat-245, REQ-001/REQ-002/REQ-005):
    ``base_dir`` is the language's own directory (``doc_base_dir(type,
    language)`` -- ``docs/{type}/{language}/``, ``en`` included), the shard
    subdirectory is named by :func:`shard_token` (the id's first
    :data:`SHARD_DIGITS` characters), and the file name is ``{id_}-{slug}{suffix}``
    (``.md`` by default; feat-275 Task 110.100 added ``suffix``)
    -- **no** ``{type}-`` prefix (the prefix-less naming convention, REQ-002).
    Creates the shard directory (and the language directory, if missing) so
    the caller can write the file directly; the returned path itself is not
    created.

    Parameters
    ----------
    base_dir:
        The language's own base directory, e.g. ``docs/req/en``.
    id_:
        The document's uuid (the shard is derived from it, and it leads the
        file name).
    slug:
        The title slug the file name ends with (``slugify``'s output), before
        the suffix.
    suffix:
        The document file suffix (:data:`DEFAULT_DOC_SUFFIX` by default; the
        domain's ``WholeBodyDomain.suffix``).

    Returns
    -------
    Path
        ``base_dir / shard_token(id_) / f"{id_}-{slug}{suffix}"``.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(id_, str), type(id_)
    assert id_.strip()
    assert isinstance(slug, str), type(slug)
    assert slug.strip()
    _assert_suffix(suffix)

    shard_dir = base_dir / shard_token(id_)
    shard_dir.mkdir(parents=True, exist_ok=True)
    result = shard_dir / f"{id_}-{slug}{suffix}"
    return result


def sharded_variant_path(base_dir: Path, source_path: Path, id_: str, *, suffix: str = DEFAULT_DOC_SUFFIX) -> Path:
    """Return a language variant's sharded path ``base_dir/{shard}/{source_path.name}``, creating the shard directory.

    The single shared write-path helper of every ``create_<d>`` tool's
    *variant* branch (feat-245 Phase 180, E3 -- amending REQ-005's
    single-helper wording: :func:`sharded_doc_path` builds a fresh EN
    document's name, this helper places a variant): DEC 38efdb66 item 2 makes
    the EN source's basename the single filename authority for a variant, so
    the variant's file name is ``source_path.name`` **verbatim** -- never
    rebuilt from a slug. Rebuilding (``removeprefix(f"{id_}-")`` +
    :func:`sharded_doc_path`) would turn an EN source not named
    ``<id>-<slug>.md`` (a legacy type-prefixed ``<type>-<id>-<slug>.md`` file
    moved into its shard without renaming, or a hand-named file) into a
    different, doubled ``<id>-<type>-<id>-<slug>.md`` name. ``base_dir`` is
    the variant language's own directory (``doc_base_dir(type, language)``),
    the shard is :func:`shard_token` of ``id_`` (the variant is placed in its
    id's own shard even when the EN source sits in a wrong shard). Creates
    the shard directory (and the language directory, if missing); the
    returned path itself is not created.

    Parameters
    ----------
    base_dir:
        The variant language's own base directory, e.g. ``docs/req/de``.
    source_path:
        The resolved path of the EN source document (its basename is reused).
    id_:
        The shared document id (the shard is derived from it).
    suffix:
        The document file suffix the EN source's basename must end with
        (:data:`DEFAULT_DOC_SUFFIX` by default; the domain's
        ``WholeBodyDomain.suffix`` -- feat-275 Task 110.100).

    Returns
    -------
    Path
        ``base_dir / shard_token(id_) / source_path.name``.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(source_path, Path), type(source_path)
    _assert_suffix(suffix)
    assert source_path.name.endswith(suffix), source_path
    assert isinstance(id_, str), type(id_)
    assert id_.strip()

    result = _variant_target_path(base_dir, source_path, id_)
    result.parent.mkdir(parents=True, exist_ok=True)
    return result


def _variant_target_path(base_dir: Path, source_path: Path, id_: str) -> Path:
    """Return ``base_dir/{shard}/{source_path.name}`` WITHOUT creating any directory (feat-245 Phase 220, CR14).

    The pure half of :func:`sharded_variant_path`: the variant-exists guard
    of :func:`new_variant_path` runs against this path before any directory
    is created, so a rejected create leaves no empty shard directory behind.

    Parameters
    ----------
    base_dir:
        The variant language's own base directory, e.g. ``docs/req/de``.
    source_path:
        The resolved path of the EN source document (its basename is reused).
    id_:
        The shared document id (the shard is derived from it).

    Returns
    -------
    Path
        ``base_dir / shard_token(id_) / source_path.name``.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(source_path, Path), type(source_path)
    assert isinstance(id_, str), type(id_)

    result = base_dir / shard_token(id_) / source_path.name
    return result


def new_variant_path(
    base_dir: Path,
    source_path: Path,
    id_: str,
    language: str,
    type_name: str,
    label: str,
    find_path_fn: Callable[[Path, str], Path],
    read_fn: Callable[[Path], _DocT],
    *,
    suffix: str = DEFAULT_DOC_SUFFIX,
) -> Path:
    """Return the path a NEW language variant is written to: guard first, then create the shard directory.

    The one call of every ``create_<d>`` tool's *variant* branch (feat-245
    Phase 220, CR14). The order is the point: :func:`assert_variant_absent`
    runs against the target path computed without creating a directory
    (:func:`_variant_target_path`), and :func:`sharded_variant_path` creates
    the shard directory only after the guard passed -- a rejected create
    (the variant exists, in any shard) writes nothing and creates nothing.
    Must be called under the variant's own per-language lock.

    Parameters
    ----------
    base_dir:
        The variant language's own base directory, e.g. ``docs/req/de``.
    source_path:
        The resolved path of the EN source document (its basename is reused).
    id_:
        The shared document id.
    language:
        The variant's language code (named in the error message).
    type_name:
        The domain's registered type name (named in the repair pointer of
        the parse-failure message).
    label:
        The document noun of the error message (the domain name, or
        ``decision`` for ``dec``).
    find_path_fn:
        The domain's ``find_<d>_path(base_dir, id_)``.
    read_fn:
        The domain's cache-backed ``read_<d>``.
    suffix:
        The domain's document file suffix (:data:`DEFAULT_DOC_SUFFIX` by
        default; feat-275 Task 110.100): the EN source's basename must end
        with it, and the guard's parse-failure probe lists files of it.

    Returns
    -------
    Path
        ``base_dir / shard_token(id_) / source_path.name``; its shard
        directory exists, the path itself is not created.

    Raises
    ------
    FileExistsError
        The variant already exists (see :func:`assert_variant_absent`); no
        directory was created.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(source_path, Path), type(source_path)
    assert isinstance(id_, str), type(id_)
    assert id_.strip()

    _assert_suffix(suffix)
    assert source_path.name.endswith(suffix), source_path

    target_path = _variant_target_path(base_dir, source_path, id_)
    assert_variant_absent(base_dir, id_, language, type_name, label, target_path, find_path_fn, read_fn, suffix=suffix)
    result = sharded_variant_path(base_dir, source_path, id_, suffix=suffix)
    return result


def assert_variant_absent(
    base_dir: Path,
    id_: str,
    language: str,
    type_name: str,
    label: str,
    target_path: Path,
    find_path_fn: Callable[[Path, str], Path],
    read_fn: Callable[[Path], _DocT],
    *,
    suffix: str = DEFAULT_DOC_SUFFIX,
) -> None:
    """Raise ``FileExistsError`` when the ``language`` variant of document ``id_`` already exists, in ANY shard.

    The single shared variant-exists guard of every ``create_<d>`` tool's
    *variant* branch (feat-245 Phase 210, CR2). The guard is by **id**, not
    by the computed target path: every read path resolves a document whose
    placement disagrees with its id through the full sharded-listing
    fallback (REQ-004), so a variant sitting in another shard than
    ``id_[:2]`` exists for ``get_<d>``/``list_<d>`` -- and a guard on the
    computed ``<language>/<id[:2]>/<EN file name>`` path alone would write a
    second file with the same id and language beside it. Three conditions
    count as "exists", checked in this order:

    1. ``find_path_fn(base_dir, id_)`` resolves (the domain's own
       cache-backed ``find_<d>_path`` -- the same id lookup ``get_<d>``
       uses, shard-narrowed first, full listing as the fallback);
    2. :func:`find_parse_failure` reports an existing-but-unparseable
       variant whose file name carries ``id_``;
    3. ``target_path`` itself exists (a file at the computed path that
       neither lookup attributes to ``id_`` -- it is never overwritten).

    Must be called under the variant's own per-language lock, so the guard
    and the following write are atomic with respect to every other mutation
    of this variant.

    Parameters
    ----------
    base_dir:
        The variant language's own base directory, e.g. ``docs/req/de``.
    id_:
        The shared document id.
    language:
        The variant's language code (named in the error message).
    type_name:
        The domain's registered type name (the ``/repair`` pointer of the
        parse-failure message).
    label:
        The document noun of the error message (the domain name, or
        ``decision`` for ``dec``).
    target_path:
        The computed path the variant would be written to.
    find_path_fn:
        The domain's ``find_<d>_path(base_dir, id_)``; raises a
        ``LookupError`` subclass when no parseable document has ``id_``.
    read_fn:
        The domain's cache-backed ``read_<d>`` (for :func:`find_parse_failure`).
    suffix:
        The domain's document file suffix (:data:`DEFAULT_DOC_SUFFIX` by
        default; feat-275 Task 110.100), passed to :func:`find_parse_failure`.

    Raises
    ------
    FileExistsError
        The variant already exists; the message names the path of the file
        that exists. For conditions 1 and 3 it points to the generic
        ``update``/``edit`` tools; for condition 2 (the existing variant
        fails to parse, so those tools would only return a
        ``ParseFailureResult``) it says so and points to the repair flow
        instead (feat-245 Phase 220, CR15).
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(id_, str), type(id_)
    assert id_.strip()
    assert isinstance(language, str), type(language)
    assert isinstance(type_name, str), type(type_name)
    assert type_name.strip()
    assert isinstance(label, str), type(label)
    assert label.strip()
    assert isinstance(target_path, Path), type(target_path)
    _assert_suffix(suffix)

    existing: Path | None = None
    try:
        existing = find_path_fn(base_dir, id_)
    except LookupError:
        parse_failure = find_parse_failure(base_dir, id_, read_fn, suffix=suffix)
        if parse_failure is not None:
            raise FileExistsError(
                f"the {language!r} variant of {label} {id_!r} already exists at {parse_failure[0]} but fails to "
                f"parse; repair that file with the repair flow (`/repair {type_name} {id_}`) -- a second create "
                f"is not needed, and the generic `update`/`edit` tools cannot change a document that fails to parse"
            ) from None
    if existing is None and target_path.exists():
        existing = target_path
    if existing is not None:
        raise FileExistsError(
            f"the {language!r} variant of {label} {id_!r} already exists at {existing}; use the generic "
            f"`update`/`edit` tools with language={language!r} to change it"
        )


def iter_doc_paths(base_dir: Path, *, suffix: str = DEFAULT_DOC_SUFFIX) -> Iterator[Path]:
    """Yield the sharded listing of ``base_dir``: every ``*{suffix}`` file in a two-hex shard directory below it.

    The per-language scan primitive (feat-245, REQ-003): called with a
    language's own base directory (``docs/{type}/{language}/`` -- ``en``
    included), it yields ``<base>/<2-hex>/*.md`` sorted by relative path,
    i.e. by (shard directory, file name) -- which for the prefix-less
    ``<uuid>-<slug>.md`` file names equals the lexicographic file-name
    order, so ``list_<d>`` result order and ``ref`` values stay stable
    except the intended prefix removal (REQ-008). Only a shard directory
    whose name is exactly :data:`SHARD_DIGITS` lowercase-hex characters is
    listed (feat-245 Phase 180, D4 -- the pattern is derived from
    :data:`SHARD_DIGITS`, the same shape the ``specmgr lint`` placement gate
    accepts). Files directly under ``base_dir`` (missing shard dir), files
    in a non-hex directory (e.g. ``zz/``, ``Notes/``), and any deeper
    nesting (deeper than one shard level) are excluded -- the shard-only
    read is the hard cut-over: a misplaced file is invisible to every
    ``list_<d>``/``get_<d>``/id-resolution/``find_parse_failure``/
    ``list_languages``/similarity-corpus consumer (all of them list through
    this function), and the ``specmgr lint`` layout-violation gate
    (feat-245 Phase 120) is what catches it. Yields nothing (rather than
    raising) if ``base_dir`` does not exist.

    The EN-only consumers (each domain's own scan via the omitted-language
    base directory, plus ``list_references``, ``find_related``/
    ``find_similar_text``, and ``get_reference_diagram(_all)``) are
    re-rooted at the ``en/`` directory (ACC-008): their ``base_dir``
    argument is the ``en/`` directory itself, so this same shard-only
    listing never yields a variant file -- by directory layout, with no
    glob-shape argument needed (REQ-013/ACC-014, DEC 38efdb66 item 8,
    re-stated for the uniform layout).

    The file suffix is ``.md`` by default; ``suffix`` (feat-275 Task
    110.100) lists another domain's documents (``.svg``) with the same
    shard-only rules, and never a file of another suffix.

    Parameters
    ----------
    base_dir:
        The language's own base directory to scan for its sharded
        ``*{suffix}`` listing, e.g. ``docs/req/en``.
    suffix:
        The document file suffix to list (:data:`DEFAULT_DOC_SUFFIX` by
        default; the domain's ``WholeBodyDomain.suffix``).

    Returns
    -------
    Iterator[Path]
        An iterator over the matching paths, sorted by relative path.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    _assert_suffix(suffix)

    if not base_dir.exists():
        return iter(())
    paths = sorted(
        (path for path in base_dir.glob(f"*/*{suffix}") if _SHARD_DIR_PATTERN.fullmatch(path.parent.name)),
        key=lambda path: path.relative_to(base_dir),
    )
    result = iter(paths)
    return result


def language_for_doc_path(base_dir: Path, doc_path: Path) -> str | None:
    """Return the language a document path is encoded by, from its position under the domain base ``base_dir``.

    The inverse of :func:`doc_base_dir`'s own language resolution
    (feat-245, refining DEC 38efdb66 items 1/5): in the uniform sharded
    layout the language is encoded by directory location only, and it is
    the document path's **first subdirectory under the domain's own base
    directory** (:func:`doc_domain_base_dir`, e.g. ``docs/dec``) --
    ``docs/dec/de/{shard}/x.md`` maps to ``"de"``, and
    ``docs/dec/en/{shard}/x.md`` maps to ``"en"`` (``"en"`` then resolves
    to the canonical parse with no heading-mapping table, exactly like
    ``None`` does -- the shared table resolver treats the two identically,
    so ``en`` is a normal language directory, not a special case). The
    first subdirectory must fullmatch the language-code shape
    (:data:`LANGUAGE_PATTERN`); every other
    position maps to ``None`` -- a document directly under the domain base
    (a missing language dir), a first subdirectory that is not a shape-
    valid two-letter code (``"Notes"``, ``"de-DE"``, a shard-shaped
    ``"00"``), or a path outside ``base_dir`` entirely: it is not a
    language location, so the document parses canonical-only and the
    placement gate (feat-245 Phase 120) catches it. Note the shard level
    (``{shard}``, two lowercase-hex characters) is never inspected: a
    shape-valid two-letter first subdirectory is a language by its
    position, and a shard that looks like one (``"de"``) sits one level
    deeper, where no language is derived from it. Both paths are
    ``.resolve()``d before comparison (the ``DocCache`` REQ-009
    normalization discipline), so relative and absolute spellings of the
    same location agree.

    Parameters
    ----------
    base_dir:
        The domain's own base directory, e.g. ``docs/dec``
        (:func:`doc_domain_base_dir`).
    doc_path:
        The on-disk document path to classify.

    Returns
    -------
    str | None
        The shape-validated two-letter code of the document's first
        subdirectory under the domain base (``"en"`` for the default
        language's own directory included), or ``None`` for every other
        position (canonical parse).
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(doc_path, Path), type(doc_path)

    base = base_dir.resolve()
    doc = doc_path.resolve()
    if not doc.is_relative_to(base):
        result = None
        return result
    parts = doc.relative_to(base).parts
    if len(parts) < 2:
        result = None
        return result
    first = parts[0]
    if LANGUAGE_PATTERN.fullmatch(first):
        result = first
        return result
    result = None
    return result


def iter_doc_paths_all_languages(base_dir: Path, *, suffix: str = DEFAULT_DOC_SUFFIX) -> Iterator[Path]:
    """Yield the domain-wide live ``*{suffix}`` listing: the sharded listing of every language directory.

    The reconcile-on-scan counterpart of the uniform sharded layout
    (feat-245, refining DEC 38efdb66 item 9): a domain's documents live in
    one ``{language}`` subdirectory per language (``en/`` included), so a
    scan of one language directory no longer covers the whole domain, and a
    domain's cache-reconcile call must be handed the union -- the sharded
    listing of ``en/`` plus the sharded listing of every other shape-valid
    ``{language}/`` subdirectory of ``base_dir`` (the domain's own base
    directory, :func:`doc_domain_base_dir`) -- or a scan of one language
    would evict the other languages' cached entries. Yields the union
    sorted by path, and nothing (rather than raising) if ``base_dir`` does
    not exist. Shard-only at the language level, like :func:`iter_doc_paths`:
    a flat file (missing language dir) and any deeper nesting are never
    part of any domain's live listing (no tool ever scans them, so no cache
    entry for them can exist).

    Parameters
    ----------
    base_dir:
        The domain's own base directory, e.g. ``docs/dec``
        (:func:`doc_domain_base_dir`).
    suffix:
        The document file suffix to list (:data:`DEFAULT_DOC_SUFFIX` by
        default; feat-275 Task 110.100), passed to every
        :func:`iter_doc_paths` call.

    Returns
    -------
    Iterator[Path]
        An iterator over the matching, sorted paths.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    _assert_suffix(suffix)

    if not base_dir.exists():
        return iter(())
    paths = list(iter_doc_paths(base_dir / DEFAULT_LANGUAGE, suffix=suffix))
    for language, sub in iter_language_dirs(base_dir):
        if language != DEFAULT_LANGUAGE:
            paths.extend(iter_doc_paths(sub, suffix=suffix))
    result = iter(sorted(paths))
    return result


def iter_language_dirs(base_dir: Path) -> Iterator[tuple[str, Path]]:
    """Yield ``(language, directory)`` for every shape-valid ``{language}`` subdirectory of ``base_dir``, sorted.

    The directory-level discovery primitive of the language layout (feat-197-i18n Phase 140,
    DEC 38efdb66 items 1/7; unchanged by feat-245's uniform sharded layout -- in it, the
    shape-valid subdirectories of the domain's own base directory are exactly the language
    directories, ``en/`` included, the shards sitting one level deeper): a direct subdirectory
    of the domain's base directory whose name fullmatches the language-code shape (``^[a-z]{2}$``,
    :data:`~biz.dfch.specmgr.general.tools._path_safety.LANGUAGE_PATTERN`) is a language location;
    every other entry -- a plain file, a shape-invalid directory name (``"Notes"``, ``"de-DE"``,
    a shard-shaped ``"00"``), anything deeper -- is not and is skipped. It never inspects the
    directory's contents (a language directory may be empty, hold non-``.md`` assets, or hold
    documents of other ids) and never descends. Yields nothing (rather than raising) if
    ``base_dir`` does not exist. :func:`iter_doc_paths_all_languages` is built on it, and the
    language-listing tool (``list_languages``) probes each yielded directory for one id.

    Parameters
    ----------
    base_dir:
        The domain's own base directory, e.g. ``docs/dec``.

    Returns
    -------
    Iterator[tuple[str, Path]]
        An iterator over ``(language code, subdirectory path)`` pairs, sorted by language code.
    """
    assert isinstance(base_dir, Path), type(base_dir)

    if not base_dir.exists():
        return iter(())
    pairs = [
        (sub.name, sub) for sub in sorted(base_dir.iterdir()) if sub.is_dir() and LANGUAGE_PATTERN.fullmatch(sub.name)
    ]
    result = iter(pairs)
    return result


def find_doc_path_by_id(
    base_dir: Path,
    id_: str,
    read_fn: Callable[[Path], _DocT],
    get_id_fn: Callable[[_DocT], str | None],
    reconcile_fn: Callable[[Iterable[Path]], None] | None = None,
    *,
    suffix: str = DEFAULT_DOC_SUFFIX,
) -> Path:
    """Resolve an ``id`` to its on-disk file path, for any doc type.

    ``base_dir`` is one language's own directory (``docs/{type}/{language}/``
    -- the ``en/`` directory for English, feat-245's uniform sharded
    layout). The scan is shard-narrowed (REQ-004): it materializes the
    language's full sharded listing (``<base_dir>/*/*.md``, sorted by
    relative path -- :func:`iter_doc_paths`) up front, reconciles a cache
    against that same materialized listing (via ``reconcile_fn``, if given)
    before doing any per-file work (the reconcile semantics, unchanged),
    then reads the files of the shard derived from ``id_``
    (:func:`shard_token`) first and only falls back to the listing's
    remaining shards if the target is not among them -- a document whose
    placement disagrees with its id is still found, so the filesystem
    remains the sole source of truth (DEC
    33c5ab08-ff58-4c73-8c32-23abaf3838e3). On a correctly placed document
    the cold per-id cost drops from O(N-domain) parses to O(N/256). Each
    path is read via ``read_fn`` and compared ``get_id_fn(parsed)`` against
    ``id_``. A file that fails to parse
    (``AssertionError`` or ``ValueError``, which ``pydantic.ValidationError``
    and every parser-specific error in this codebase -- subclass;
    ``yaml.YAMLError``, raised unwrapped
    for malformed frontmatter YAML by every ``parse_<domain>`` function,
    Phase 6, REQ-010; or ``FileNotFoundError``, raised by ``read_fn`` when
    a file vanishes between this function's own directory-listing
    snapshot and its own turn in the per-file scan loop -- e.g. a
    concurrent ``delete`` tool call racing this lock-free scan, Phase 8,
    REQ-014) is silently skipped -- one broken (or vanished) file must not
    prevent lookup of a different, valid id. (Before Phase 6,
    ``yaml.YAMLError`` was not caught here -- it is not a ``ValueError``
    subclass -- even though ``DocCache``'s own ``CACHEABLE_ERROR_TYPES``
    and ``general.tools._listing.build_summaries`` (the ``list_*`` read
    callback) both already treated it as a normal, skippable failure;
    before Phase 8, ``FileNotFoundError`` was likewise not caught here,
    even though it is the identical delete/scan race class REQ-012 (Phase 6)
    closed for ``feat`` alone -- see this module's own docstring above for
    the full explanation.)

    Parameters
    ----------
    base_dir:
        The language's own directory to scan for its sharded ``*.md``
        listing (e.g. ``docs/req/en``).
    id_:
        The id to look up.
    read_fn:
        Reads and parses a file at the given path into a document object
        (e.g. a domain's own cache-backed ``read_<domain>``, such as
        ``req.tools._cache.read_req``). Unlike the retired ``parse_fn`` this
        replaces, ``read_fn`` takes a ``Path``, not text -- a cache-backed
        reader decides for itself whether to re-read/re-parse ``path`` or
        return an already-validated cached result.
    get_id_fn:
        Extracts the id (or ``None``) from a parsed document object (e.g.
        ``lambda doc: doc.frontmatter.id``).
    reconcile_fn:
        When given, called once with the full materialized live path
        listing before any per-file work, to drop any cache entry for a
        path no longer present on disk (e.g.
        ``req.tools._cache.reconcile_req_cache``, REQ-005). ``None`` (the
        default) skips reconciliation entirely -- e.g. for a domain that
        has not yet wired a cache through this function.
    suffix:
        The document file suffix of the listing (:data:`DEFAULT_DOC_SUFFIX`
        by default; feat-275 Task 110.100), passed to :func:`iter_doc_paths`.

    Returns
    -------
    Path
        The resolved file path.

    Raises
    ------
    DocNotFoundError
        If no file's parsed id matches ``id_``.
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(id_, str), type(id_)
    assert id_.strip()
    _assert_suffix(suffix)

    paths = list(iter_doc_paths(base_dir, suffix=suffix))
    if reconcile_fn is not None:
        reconcile_fn(paths)

    # The shard-narrowed fast path first (REQ-004), the remaining shards as
    # the full-listing fallback (a misplaced document still resolves).
    token = shard_token(id_)
    fast_paths = [path for path in paths if path.parent.name == token]
    rest_paths = [path for path in paths if path.parent.name != token]
    for path in [*fast_paths, *rest_paths]:
        try:
            doc = read_fn(path)
        except (AssertionError, ValueError, yaml.YAMLError, FileNotFoundError):
            continue
        if get_id_fn(doc) == id_:
            return path
    raise DocNotFoundError(
        f"no document found with id {id_!r} under {base_dir}. The id must be the bare document UUID, without "
        f"a domain prefix."
    )


def find_parse_failure(
    base_dir: Path,
    id_: str,
    read_fn: Callable[[Path], _DocT],
    *,
    suffix: str = DEFAULT_DOC_SUFFIX,
) -> tuple[Path, str] | None:
    """Resolve the parse-failure for an id whose on-disk file exists but is unparseable.

    Companion to :func:`find_doc_path_by_id` for the one case that function
    deliberately cannot surface: a file whose own stem encodes ``id_``
    (exactly one file can match, since names are unique) but whose content
    fails to parse. :func:`find_doc_path_by_id`
    silently skips such a file during its id scan (one broken file must not
    block lookup of a different, valid id), so ``get_<d>`` on a broken
    document would otherwise only raise the domain's generic not-found error,
    with no parse cause, path, or line. This function recovers exactly that
    case: it scans the language directory's sharded listing (
    :func:`iter_doc_paths` over ``base_dir``) for the single name-matching
    file -- a stem that carries ``id_`` as a hyphen-bounded token, i.e.
    ``f"-{id_}-" in stem`` (the legacy type-prefixed NAME
    ``<type>-<id>-<slug>.md`` -- the hard cut-over is about LOCATION, not
    name: such a file moved into its correct shard without renaming (the
    likely downstream migration) already resolves by id (content-based)
    and passes the shape-only placement gate, and this match is what makes
    ``get_<d>`` return the real ``ParseFailureResult`` for it when it is
    broken instead of a bare not-found -- feat-245 Phase 180, S3) or a
    ``f"{id_}-"`` prefix (the prefix-less ``<id>-<slug>.md`` form the
    sharded layout writes) -- shard-narrowed first (the name matches inside the shard
    derived from ``id_``) with the full listing as the fallback (a
    misplaced broken document still surfaces), attempts the domain's own
    cache-backed ``read_fn`` on it, and returns
    ``(path, str(exc))`` if that read raises a parse error
    (``AssertionError``/``pydantic.ValidationError``/``yaml.YAMLError`` --
    the same channels :func:`general.tools._listing.build_summaries` catches
    for the ``list_<d>`` failed row, so ``str(exc)`` here is byte-identical
    to that row's ``error`` field -- identical field path and cause,
    including the trailing pydantic documentation line, since
    feat-162-doc-cache-exception-footer (GitHub issue #162) fixed
    ``DocCache``'s exception reconstruction to preserve that footer on a
    warm re-raise). It returns ``None`` for every other
    outcome -- no name match, a name-matching file that vanishes mid-scan
    (``FileNotFoundError``), or a name-matching file that parses cleanly
    (a frontmatter-id mismatch, i.e. the file is not the requested document)
    -- so a caller can re-raise its original not-found error unchanged.

    feat-150-mcp-lifecycle-commands Phase 1a, DEC
    9080b37c-82b3-4f63-81f1-79641d0bf14c: the ``get_<d>`` tools call this on
    the domain's ``XNotFoundError`` and return a non-raising
    :class:`~biz.dfch.specmgr.general.models.ParseFailureResult` for a
    non-``None`` result. The four generic mutation tools
    (``update``/``edit``/``set_status``/``set_classification``) now call it
    the same way from their own per-domain adapters on the same catch
    (feat-170-update-edit-parse-failure, GitHub issue #170, DEC
    b8c9bfea-6dcf-4158-bfc5-4ec17abb842f -- case 4 of the DEC 519d1206
    chain), with the same ``read_fn``/``assert_within`` mirroring.

    Parameters
    ----------
    base_dir:
        The language's own directory to scan for its sharded ``*.md``
        listing (e.g. ``docs/req/en``).
    id_:
        The id whose on-disk file may exist but be unparseable.
    read_fn:
        The domain's own cache-backed reader (e.g. ``req.tools._cache.
        read_req``) -- the same callable the domain's ``list_<d>`` tool reads
        with, so the captured ``str(exc)`` matches its failed row.
    suffix:
        The document file suffix of the listing (:data:`DEFAULT_DOC_SUFFIX`
        by default; feat-275 Task 110.100), passed to :func:`iter_doc_paths`.

    Returns
    -------
    tuple[Path, str] | None
        ``(path, error_text)`` for the name-matching, unparseable file, or
        ``None`` if there is no parse failure to surface (no name match, a
        vanished file, or a name-matching file that parses cleanly).
    """
    assert isinstance(base_dir, Path), type(base_dir)
    assert isinstance(id_, str), type(id_)
    assert id_.strip()
    _assert_suffix(suffix)

    paths = list(iter_doc_paths(base_dir, suffix=suffix))
    token = shard_token(id_)
    name_matches = [path for path in paths if f"-{id_}-" in path.stem or path.stem.startswith(f"{id_}-")]
    fast_matches = [path for path in name_matches if path.parent.name == token]
    matches = fast_matches if fast_matches else name_matches
    if len(matches) != 1:
        result = None
        return result
    path = matches[0]
    try:
        read_fn(path)
    except (AssertionError, ValidationError, yaml.YAMLError) as ex:
        result = (path, str(ex))
        return result
    except FileNotFoundError:
        result = None
        return result
    result = None
    return result
