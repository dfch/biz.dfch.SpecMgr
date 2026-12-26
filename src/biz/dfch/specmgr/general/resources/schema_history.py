# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Resource template: specmgr://schema-history/{type} (feat-326-related-artifacts, Phase 110, REQ-015).

Serves the packaged schema history of one doc type, ``<domain>/data/<d>_schema_history.md``, verbatim as
raw markdown (``text/markdown``; the ``specmgr://reference-graph``/``specmgr://uc/plantuml`` passthrough
style): one ``## <version>`` entry per schema version, newest first, each with ``### What Changed``,
``### Sections Introduced``, ``### Existing Documents`` and ``### Conversion``. Every version error of the
frontmatter names this URI, so an agent reaches the history from the error; there is deliberately no tool
for it (owner decision 2026-12-23, DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2, which records why the resource
is enough although DEC 112b6498-078b-4a59-88b8-8ffb7a5041b3 moved the schemas to tools).

The data stays domain-first; this one generic template in ``general/resources/`` serves every type (the
``specmgr://i18n/headings/{language}`` precedent), so an error message can name one URI shape for all of
them. The file is resolved through each type's frontmatter class (its ``SCHEMA_HISTORY_FILE``), never
through a table of file names: :data:`_FRONTMATTER_BY_TYPE` maps each type of the shared domain registry
(``general/tools/_domains.py``) to its current ``<Type>Frontmatter`` class, with an import-time
full-coverage check (the ``general/tools/_status_fsm.py`` precedent). Before the text is returned the
history is loaded through :meth:`~biz.dfch.specmgr.models.md.MarkdownFrontmatter.accepted_versions`, so a
broken file or a version constant that is not the newest entry of its major fails here too, never silently.

An unknown ``type`` is an actionable ``ValueError`` before any file access (the i18n headings template
precedent); the MCP SDK hands the client only its generic "Error creating resource from template" text
with the URI.
"""

from __future__ import annotations

from ...dec.models.v1 import DecFrontmatter
from ...feat.models.v1 import FeatFrontmatter
from ...gol.models.v1 import GolFrontmatter
from ...models.md import MarkdownFrontmatter
from ...models.md.schema_history import schema_history_path
from ...prb.models.v1 import PrbFrontmatter
from ...qa.models.v2 import QaFrontmatter
from ...req.models.v1 import ReqFrontmatter
from ...rsk.models.v1 import RskFrontmatter
from ...server import mcp
from ...set.models.v1 import SetFrontmatter
from ...sop.models.v1 import SopFrontmatter
from ...svg.models.v1 import SvgFrontmatter
from ...sysrs.models.v1 import SysrsFrontmatter
from ...tsk.models.v1 import TskFrontmatter
from ...txt.models.v1 import TxtFrontmatter
from ...uc.models.v2 import UcFrontmatter
from ...vcr.models.v1 import VcrFrontmatter
from ..tools._domains import WHOLE_BODY_DOMAINS

#: The current frontmatter class of every doc type, keyed by its registry name. The history file is read from
#: the class (``SCHEMA_HISTORY_FILE``); the checks below keep the mapping and the registry in sync.
_FRONTMATTER_BY_TYPE: dict[str, type[MarkdownFrontmatter]] = {
    "req": ReqFrontmatter,
    "uc": UcFrontmatter,
    "tsk": TskFrontmatter,
    "qa": QaFrontmatter,
    "prb": PrbFrontmatter,
    "gol": GolFrontmatter,
    "rsk": RskFrontmatter,
    "dec": DecFrontmatter,
    "sop": SopFrontmatter,
    "feat": FeatFrontmatter,
    "vcr": VcrFrontmatter,
    "sysrs": SysrsFrontmatter,
    "txt": TxtFrontmatter,
    "set": SetFrontmatter,
    "svg": SvgFrontmatter,
}

# Program invariants (import-time): exactly the registry types, in registry order, each class is the one of its
# own type (its ``type`` default) and names a packaged history file.
assert tuple(_FRONTMATTER_BY_TYPE) == WHOLE_BODY_DOMAINS, (
    "_FRONTMATTER_BY_TYPE must list exactly the WHOLE_BODY_DOMAINS, in order"
)
for _name, _cls in _FRONTMATTER_BY_TYPE.items():
    assert _cls.model_fields["type"].default == _name, (_name, _cls)
    assert _cls.SCHEMA_HISTORY_FILE is not None, (_name, _cls)


def frontmatter_class(doc_type: str) -> type[MarkdownFrontmatter]:
    """Return the current frontmatter class of ``doc_type``, or raise ``ValueError`` for an unknown type.

    Parameters
    ----------
    doc_type:
        A doc type of the shared domain registry (``"req"``, ``"feat"``, ...).

    Returns
    -------
    type[MarkdownFrontmatter]
        The type's ``<Type>Frontmatter`` class.

    Raises
    ------
    ValueError
        ``doc_type`` is not a registry type (checked before any file access).
    """
    result = _FRONTMATTER_BY_TYPE.get(doc_type) if isinstance(doc_type, str) else None
    if result is None:
        raise ValueError(
            f"unknown document type {doc_type!r}: no schema history; use one of {', '.join(WHOLE_BODY_DOMAINS)}"
        )
    return result


@mcp.resource(
    "specmgr://schema-history/{type}",
    name="schema_history",
    title="Schema History of a Document Type",
    description=(
        "The schema history of one document type as raw markdown: one entry per schema version, newest first, "
        "each with what changed, the sections it introduced, whether existing documents must change, and the "
        "conversion steps (always: set only `version` to the current value and validate(full=True) first). The "
        "versions a type accepts on read are the entries of its current major. Every version error names this "
        "URI. An unknown type is an error."
    ),
    mime_type="text/markdown",
)
def schema_history(type: str) -> str:
    """Return the packaged schema history of ``type``, verbatim.

    Parameters
    ----------
    type:
        The doc type: one of the 15 types of the shared domain registry.

    Returns
    -------
    str
        The raw markdown of ``<domain>/data/<d>_schema_history.md``, exactly as packaged.

    Raises
    ------
    ValueError
        ``type`` is not a registry type (before any file access), or the packaged history is missing or breaks
        the format (the loader's error).
    RuntimeError
        The type's ``SCHEMA_VERSION`` is not the newest history entry of its major.
    """
    cls = frontmatter_class(type)
    cls.accepted_versions()  # loads and checks the history (format, constant equals newest entry)
    assert cls.SCHEMA_HISTORY_FILE is not None
    package, file_name = cls.SCHEMA_HISTORY_FILE
    result: str = schema_history_path(package, file_name).read_text(encoding="utf-8")
    return result
