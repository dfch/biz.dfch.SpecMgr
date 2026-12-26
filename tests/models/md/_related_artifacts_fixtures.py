# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Test helpers: a packaged example or template without its feat-326 reference sections.

Since feat-326-related-artifacts Phase 160 the packaged examples and templates of the eight section types
show `## Related Artifacts` with `### Other Artifacts` (REQ-011). The model tests of Phases 140 and 150
insert their own section into a packaged document, so they start from the document without it.
"""

from __future__ import annotations

from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text

#: The four types whose existing `## Related Artifacts` gained `### Other Artifacts` (REQ-007).
OTHER_ARTIFACTS_HOLDERS: tuple[str, ...] = ("req", "gol", "dec", "sop")

#: The four types that gained an optional `## Related Artifacts` (REQ-008).
RELATED_ARTIFACTS_HOLDERS: tuple[str, ...] = ("rsk", "prb", "uc", "vcr")


def _cut(text: str, heading: str, ends: tuple[str, ...]) -> str:
    """``text`` without the section that starts at the line ``heading`` and ends before the first of ``ends``.

    Args:
        text: A full document text (frontmatter and body).
        heading: The heading line of the section, e.g. ``"### Other Artifacts"``.
        ends: The line prefixes that end the section (searched after the heading).

    Returns:
        The text without the section; ``text`` itself when it holds no such section.
    """
    anchor = f"\n{heading}\n"
    if anchor not in text:
        return text
    start = text.index(anchor) + 1
    stops = [text.find(f"\n{end}", start + len(heading)) for end in ends]
    stops = [stop + 1 for stop in stops if stop != -1]
    stop = min(stops) if stops else len(text)
    result = text[:start] + text[stop:]
    return result


def without_other_artifacts(text: str) -> str:
    """``text`` without its `### Other Artifacts` sub-section (the rest of `## Related Artifacts` stays)."""
    result = _cut(text, "### Other Artifacts", ("### ", "## "))
    return result


def without_related_artifacts(text: str) -> str:
    """``text`` without its `## Related Artifacts` section."""
    result = _cut(text, "## Related Artifacts", ("## ",))
    return result


def packaged_without_section(doc_type: str, kind: str = "example") -> str:
    """The packaged example or template of ``doc_type`` without its feat-326 reference section.

    Args:
        doc_type: One of the eight section types.
        kind: ``"example"`` or ``"template"``.

    Returns:
        The text without `### Other Artifacts` (`req`, `gol`, `dec`, `sop`) or without `## Related Artifacts`
        (`rsk`, `prb`, `uc`, `vcr`).
    """
    assert doc_type in OTHER_ARTIFACTS_HOLDERS + RELATED_ARTIFACTS_HOLDERS, doc_type
    text = read_packaged_text(doc_type, kind)
    if doc_type in OTHER_ARTIFACTS_HOLDERS:
        result = without_other_artifacts(text)
    else:
        result = without_related_artifacts(text)
    assert result != text, (doc_type, kind)
    return result
