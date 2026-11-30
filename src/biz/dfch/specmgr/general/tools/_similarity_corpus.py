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

"""Candidate enumeration and source resolution for the similarity engine (feat-134, Phase 2, Task 2.1).

Built on top of the Phase 1 shared ``WHOLE_BODY_DOMAINS`` registry
(``general/tools/_domains.py``, REQ-012) and backing DEC
750842b2-aca4-4649-ba0c-855ec8e1f505's **corpus and registry**
sub-decision: the two Phase 3 similarity tools (``find_related``/
``find_similar_text``) and the background warmup (Phase 3, Task 3.7)
reach the document corpus exclusively through this module's primitives,
so the per-domain base-dir / path-iterator / parse / lookup adapters
stay in exactly one place.

**Candidate enumeration (REQ-006/REQ-012).** :func:`iter_candidate_paths`
yields every ``(domain name, on-disk path)`` candidate pair across the
target whole-body domains -- the full registry set (req, uc, tsk, qa,
prb, gol, rsk, dec, sop, feat, vcr, sysrs, txt, set, svg) by default, a
caller-supplied, order-preserving, de-duplicated subset otherwise --
the sharded domains via the shared ``iter_doc_paths`` and ``feat``'s
``<base>/<id>/README.md`` folder shape via its own bespoke
``iter_feat_paths`` (DEC 8cf940c5). Every target name is validated up
front via :func:`whole_body_domain` (a ``ValueError`` **before any
filesystem access** -- every unknown name rejected,
REQ-009/ACC-007), so the returned iterator itself is a plain lazy path
walk: a bad name never lets one domain's paths slip through before it
fires.

**Source resolution (REQ-009/ACC-015).** :func:`resolve_source` resolves
a ``find_related`` source ``type``/``id`` the way the generic
``delete``/``update``/``set_status`` tools do: the registry rejects an
unknown ``type`` and :func:`_path_safety.validate_id` rejects a
path-injection or wrong-format ``id`` -- both as ``ValueError`` before
any filesystem access -- then the domain's own ``load_by_id`` resolves
and parses the document (the domain's own ``XNotFoundError`` propagates
unchanged for a missing source -- id lookup skips unparseable files, so
an unparseable source is indistinguishable from a missing one by design,
the feature README's Decisions Made), and
:func:`_path_safety.assert_within` confines the resolved path to the
domain's own base directory (defense-in-depth, the same convention).

**Per-candidate parseability (REQ-009).** :func:`is_parseable` runs the
domain's own text parser (the registry's ``parse_text`` adapter --
added to :class:`WholeBodyDomain` by this phase, Task 2.1) over a
document's exact text: a document is unparseable when that parse raises
on **any** of the three parse-failure channels
(``AssertionError``/``pydantic.ValidationError``/``yaml.YAMLError`` --
``_listing.DEFAULT_ERROR_TYPES``), exactly the channel set
``list_<domain>``'s own failed entries use. :func:`candidate_similarity_text`
combines that decision with ``_similarity_text``'s domain-agnostic
extraction: the structured embedding input plus the validated result-row
``id``/``status``/title for a parseable document, or the
``FAILED_TO_PARSE_MARKER`` title/status with ``id = None`` and the full
raw text as the embedding input for an unparseable one (REQ-009). It is
the Phase 3 per-candidate entry point -- including inside the embedding
cache's ``embed_fn`` closures, where it is called on the exact
already-read file text and never re-reads the file itself (the cache's
own TOCTOU contract, DEC bfd76370).

**The ``svg`` domain (feat-275-svg Task 170.110, REQ-017).** An ``svg``
candidate is not markdown: :func:`candidate_similarity_text` handles it in
its own branch, before the markdown split, by running ``parse_svg`` and
composing the embedding text from the root ``title`` (the title), the
non-bookkeeping frontmatter fields and the root ``desc`` (the body) -- the
text set, never the raw image text, nested ``title`` elements or ``text``
labels. An ``svg`` file that fails to parse is the failed candidate whose
embedding text is the ``FAILED_TO_PARSE_MARKER`` only (never the raw file
text, which is image markup); :func:`svg_failed_similarity_text` builds it.

**Dependency-light.** Standard library + ``python-frontmatter`` (base
dependency) + the Phase 1/2 ``general.tools`` siblings only -- no
``fastembed``, no ``numpy``, no ``mcp``: importable on a base/
``mcp``-only install, where the Phase 3 tools register and return the
structured unavailable result (REQ-003) without ever touching the
corpus.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import frontmatter

from ...svg.models.v1 import parse_svg
from ._domains import integrated_domains, reject_pending_domain, whole_body_domain
from ._listing import DEFAULT_ERROR_TYPES, FAILED_TO_PARSE_MARKER
from ._path_safety import assert_within, validate_id
from ._similarity_text import (
    SimilarityText,
    compose_embedding_text,
    failed_similarity_text,
    first_h1,
)

#: The domains the similarity corpus covers: the registry minus the domains pending for the
#: ``similarity`` integration group (feat-275-svg Task 130.110). A pending domain's files never enter
#: the corpus (its similarity text extraction does not exist yet, so one such file would make
#: ``find_related``, ``find_similar_text`` and the startup warmup raise), and an explicit
#: ``target_types`` or source ``type`` naming it is rejected like an unknown name.
SIMILARITY_DOMAINS: tuple[str, ...] = integrated_domains("similarity")

__all__ = [
    "SVG_DOMAIN",
    "candidate_similarity_text",
    "is_parseable",
    "iter_candidate_paths",
    "resolve_source",
    "svg_failed_similarity_text",
]

#: The ``svg`` domain name: the one candidate domain whose text is not markdown (feat-275-svg Task
#: 170.110).
SVG_DOMAIN = "svg"


def iter_candidate_paths(target_types: Sequence[str] | None = None) -> Iterator[tuple[str, Path]]:
    """Yield every candidate ``(domain name, on-disk path)`` pair across the target domains (REQ-006).

    The default target set is the full :data:`SIMILARITY_DOMAINS`
    registry set (req, uc, tsk, qa, prb, gol, rsk, dec, sop, feat, vcr,
    sysrs, txt, set, svg); a
    caller-supplied ``target_types`` restricts the walk to that
    (order-preserving, de-duplicated) subset. Within each domain the
    paths come from the domain's own registry adapter -- the shared
    sharded ``iter_doc_paths`` (every domain other than ``feat``) or
    ``feat``'s own ``iter_feat_paths`` (``<base>/<id>/README.md``,
    folder-per-document, DEC 8cf940c5) -- in the adapter's own sorted
    order, so the enumeration is deterministic for a given on-disk
    state. The base directories resolve through the domains' own
    ``SPECMGR_*_DIR`` env vars / defaults at iteration time, and a
    missing base directory simply yields no paths for that domain (the
    adapters' own convention, like ``list_<domain>``).

    Args:
        target_types:
            The domain names to enumerate (each one of
            :data:`WHOLE_BODY_DOMAINS`), in the order to enumerate them
            in; ``None`` (the default) means the full registry set.

    Returns:
        A lazy iterator over ``(domain name, path)`` candidate pairs.

    Raises:
        ValueError:
            A ``target_types`` entry is not one of the whole-body
            domains -- raised up front, **before any
            filesystem access** (the path-safety convention,
            REQ-009/ACC-007/ACC-015), never mid-iteration.
    """
    assert target_types is None or (
        isinstance(target_types, Sequence) and not isinstance(target_types, (str, bytes))
    ), type(target_types)

    names = _validated_target_types(target_types)
    result = _iter_candidate_paths(names)
    return result


def _validated_target_types(target_types: Sequence[str] | None) -> tuple[str, ...]:
    """Validate and normalize a ``target_types`` input to an ordered, de-duplicated domain-name tuple.

    ``None`` means the full registry set (REQ-006's default). Every
    supplied name is checked via :func:`whole_body_domain` -- a
    ``ValueError`` for an unknown name raised
    before any filesystem access (REQ-009/ACC-007/ACC-015).
    """
    assert target_types is None or (
        isinstance(target_types, Sequence) and not isinstance(target_types, (str, bytes))
    ), type(target_types)

    if target_types is None:
        result = SIMILARITY_DOMAINS
        return result

    validated: list[str] = []
    for name in target_types:
        whole_body_domain(name)  # ValueError (unknown) before any filesystem access
        reject_pending_domain("similarity", name)  # ValueError (pending, feat-275 Task 130.110), same point
        if name not in validated:
            validated.append(name)
    result = tuple(validated)
    return result


def _iter_candidate_paths(names: tuple[str, ...]) -> Iterator[tuple[str, Path]]:
    """The actual lazy walk over the validated domain names (see :func:`iter_candidate_paths`)."""
    assert isinstance(names, tuple), type(names)

    for name in names:
        domain = whole_body_domain(name)
        base_dir = domain.base_dir()
        for path in domain.iter_paths(base_dir):
            yield name, path


def resolve_source(type_: str, id_: str) -> tuple[str, Path, Any]:
    """Resolve a ``find_related`` source ``type``/``id`` to its on-disk path and parsed document (REQ-009).

    The source-side counterpart of :func:`iter_candidate_paths`: the
    registry rejects an unknown ``type`` and
    :func:`_path_safety.validate_id` rejects a path-injection or
    wrong-format ``id`` -- both as ``ValueError`` **before any
    filesystem access** (the same convention the generic
    ``delete``/``update``/``set_status`` tools apply) -- then the
    domain's own ``load_by_id`` resolves the id under the domain's own
    base directory and parses the matching document, and
    :func:`_path_safety.assert_within` confines the resolved path to
    that base directory (defense-in-depth). A missing source raises the
    domain's own ``XNotFoundError`` -- propagated unchanged, the
    ``find_related`` contract (REQ-009/ACC-015; ``get_<d>``'s own
    behavior): id lookup skips unparseable files, so an unparseable
    source is indistinguishable from a missing one by design.

    Args:
        type_:
            The source's domain name: one of
            :data:`WHOLE_BODY_DOMAINS`).
        id_:
            The source's id: a canonical lowercase-hex UUID for every
            domain other than ``feat``, a ``feat-NNN-slug`` folder name
            for ``feat``.

    Returns:
        ``(type_, path, doc)`` -- the validated domain name, the
        resolved on-disk path (confined to the domain's own base
        directory), and the domain's own parsed document (the caller
        that only needs the path -- ``find_related``'s self-exclusion,
        Phase 3, Task 3.1 -- discards it, like the generic
        ``delete`` adapters).

    Raises:
        ValueError:
            ``type_`` is not one of the whole-body domains, or ``id_`` is a path-injection attempt (``/``,
            ``\\``, ``..``) or not in the domain's own format -- raised
            before any filesystem access.
        LookupError:
            The domain's own ``XNotFoundError`` (a ``LookupError``
            subclass, per domain): no document of ``type_`` has this
            ``id_`` -- propagated unchanged from the domain's own
            ``load_by_id``.
    """
    assert isinstance(type_, str), type(type_)
    assert isinstance(id_, str), type(id_)

    domain = whole_body_domain(type_)  # ValueError (unknown) before any filesystem access
    reject_pending_domain("similarity", type_)  # ValueError (pending, feat-275 Task 130.110), same point
    validate_id(type_, id_)  # ValueError (injection/wrong format) before any filesystem access
    base_dir = domain.base_dir()
    path, doc = domain.load_by_id(base_dir, id_)  # the domain's own XNotFoundError propagates unchanged
    assert_within(base_dir, path)  # defense-in-depth confinement
    result = (type_, path, doc)
    return result


def is_parseable(domain: str, text: str) -> bool:
    """Whether ``text`` parses as a valid document of ``domain`` (REQ-009's "any channel" decision).

    Runs the domain's own text parser (the registry's ``parse_text``
    adapter) over ``text`` and reports whether it raises on **any** of
    the three parse-failure channels -- structural
    ``AssertionError``, ``pydantic.ValidationError``, ``yaml.YAMLError``
    (malformed frontmatter) -- ``_listing.DEFAULT_ERROR_TYPES``, exactly
    the channel set ``list_<domain>``'s own failed entries use. Any
    other exception (a parser bug) propagates uncaught.

    :func:`candidate_similarity_text` deliberately inlines this same
    parseability decision (one parser run, not a second, separate one)
    instead of calling this function -- it is kept public and is the
    direct entry point the tests use.

    Args:
        domain:
            The domain name: one of :data:`WHOLE_BODY_DOMAINS`.
        text:
            The document's exact text (its on-disk file content, or a
            tool-submitted body for the source side).

    Returns:
        ``True`` when the parse succeeds, ``False`` on any of the three
        parse-failure channels.
    """
    assert isinstance(domain, str), type(domain)
    assert isinstance(text, str), type(text)

    parse_fn = whole_body_domain(domain).parse_text
    try:
        parse_fn(text)
    except DEFAULT_ERROR_TYPES:
        return False
    return True


def svg_failed_similarity_text() -> SimilarityText:
    """Build the failed ``svg`` candidate's :class:`SimilarityText` (feat-275-svg Task 170.110, REQ-017).

    The ``FAILED_TO_PARSE_MARKER`` title/status with ``id = None``, like every failed candidate,
    but the embedding text is the marker only: an ``svg`` file is image markup, and its raw text
    is never embedded (a markdown domain's failed candidate embeds its raw text,
    ``failed_similarity_text``).

    Returns:
        The marker :class:`SimilarityText` of a failed ``svg`` candidate.
    """
    result = failed_similarity_text(FAILED_TO_PARSE_MARKER)
    return result


def _svg_similarity_text(text: str) -> SimilarityText:
    """Build one ``svg`` candidate's :class:`SimilarityText` from its exact file text (REQ-017).

    ``parse_svg`` runs over ``text``; every failure in the three shared parse-failure channels
    (:data:`DEFAULT_ERROR_TYPES` -- every ``SvgParseError`` is an ``AssertionError``) is the failed
    ``svg`` candidate (:func:`svg_failed_similarity_text`), so no parse failure leaves this
    function. A parsed document's embedding text is :func:`compose_embedding_text` over the root
    ``title`` (the title), the frontmatter (its bookkeeping keys and ``None`` values filtered
    there) and the root ``desc`` (the body; empty when the image has none).
    """
    assert isinstance(text, str), type(text)

    try:
        doc = parse_svg(text)
    except DEFAULT_ERROR_TYPES:
        result = svg_failed_similarity_text()
        return result

    embedding_text = compose_embedding_text(doc.title, doc.frontmatter.model_dump(), doc.desc or "")
    result = SimilarityText(
        embedding_text=embedding_text,
        title=doc.title,
        id_=doc.frontmatter.id,
        status=doc.frontmatter.status,
    )
    return result


def candidate_similarity_text(domain: str, text: str) -> SimilarityText:
    """Build one candidate document's :class:`SimilarityText` (REQ-005/REQ-009).

    The Phase 3 per-candidate entry point: runs the domain's own text
    parser over ``text`` first (the REQ-009 "parse failure of any
    channel" decision -- :func:`is_parseable`'s own logic), then hands
    the text to ``_similarity_text``'s domain-agnostic extraction:

    - **Parseable** -- the structured embedding input (title +
      non-bookkeeping, non-``None`` frontmatter fields + raw
      frontmatter-stripped body, via ``python-frontmatter``) plus the
      validated result-row ``id``/``status`` (the domain's own defaults
      applied for a blank/absent key, exactly what ``list_<domain>``
      surfaces) and the first-H1 title.
    - **Unparseable** -- the :class:`SimilarityText` from
      ``_similarity_text.failed_similarity_text``: the full raw text as
      the embedding input, the ``FAILED_TO_PARSE_MARKER`` title/status,
      ``id = None`` (REQ-009).
    - **``svg``** (feat-275-svg Task 170.110, REQ-017) -- handled first, in its own branch:
      the text set (root ``title`` + non-bookkeeping frontmatter + root ``desc``) for a parsed
      image, the marker-only failed candidate for one that fails to parse.

    Purely a function of ``(domain, text)`` -- no file I/O of its own:
    called on the exact already-read file text inside the embedding
    cache's ``embed_fn`` closures (the demand path's one parse site since
    Phase 6 -- the cache stores the resulting ``SimilarityText`` with its
    vector, so a warm read serves the stored metadata instead of re-running
    this), where re-reading the file would break the cache's own
    hash-then-embed TOCTOU contract (DEC bfd76370); the tests call it
    directly.

    Args:
        domain:
            The candidate's domain name: one of
            :data:`WHOLE_BODY_DOMAINS`.
        text:
            The candidate's exact on-disk file content.

    Returns:
        The candidate's :class:`SimilarityText`.

    Raises:
        ValueError:
            ``domain`` is not one of the whole-body domains -- before any parsing work.
    """
    assert isinstance(domain, str), type(domain)
    assert isinstance(text, str), type(text)

    # feat-275-svg Task 170.110: an svg file is not markdown -- the frontmatter split and the
    # first-H1 assert below would raise for it outside the caught parse, so it branches off first.
    if domain == SVG_DOMAIN:
        result = _svg_similarity_text(text)
        return result

    parse_fn = whole_body_domain(domain).parse_text
    try:
        doc: Any = parse_fn(text)
    except DEFAULT_ERROR_TYPES:
        result = failed_similarity_text(text)
        return result

    post = frontmatter.loads(text)  # the YAML channel already succeeded inside the domain parse: cannot raise here
    body: str = post.content
    title = first_h1(body)
    assert title is not None, (
        "a parsed document's body always carries its own mandatory first H1 (ATX `# ...` or setext "
        "`Title` over a `===` underline -- the only two syntaxes markdown-it emits as an `h1` token)"
    )

    embedding_text = compose_embedding_text(title, doc.frontmatter.model_dump(), body)
    result = SimilarityText(
        embedding_text=embedding_text,
        title=title,
        id_=doc.frontmatter.id,
        status=doc.frontmatter.status,
    )
    return result
