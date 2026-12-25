# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Question and Answer (QA) v2 models -- adjacent question/answer pairs, no per-question heading.

This package models a QA body where many question/answer pairs can appear
directly one after another inside a single ISO/IEC 25010:2023 characteristic
section -- see `.specmgr/feat/feat-14-qa-v2-adjacent-qa/README.md` for the
full design. As of feat-14 Phase 8, this is QA's only schema: the earlier
`qa/models/v1/` package (one `### {heading}` H3 per question/answer pair) has
been removed entirely now that every QA MCP tool/resource/prompt is
repointed at v2.

`question_answer.py`'s `QaAnswer`/`QaQuestionAnswer`, `body.py`'s
`General`/`Introduction`/`RawRequirements`/`MoreInformation`/
`ElicitationContext`/the 9 ISO/IEC 25010:2023 characteristic subclasses/`Qa`,
`frontmatter.py`'s `QaFrontmatter`, `summary.py`'s `QaSummary`,
`document.py`'s `QaDocument` (pairing `Qa` with `QaFrontmatter`), and
`parser.py`'s `parse_qa` -- the shared QA parsing entry point -- are all
implemented and exported here (`_QaCategory` stays private/un-exported).

**No `version`-based dispatch exists**: `QaFrontmatter.version` is the
per-type schema version (feat-307, DEC c9bd618f-8cf6-4edf-a759-fd81da4c4919,
amended by DEC e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2): `QaFrontmatter` accepts only the versions its schema
history lists for the major of its `SCHEMA_COMMENT_VERSION = "v2"` (today
`2.0.0`) and rejects every other value, so there is only one model to
dispatch to. `parse_qa` mirrors
`uc/models/v2/parser.py::parse_uc`'s unconditional-v2-parsing shape -- a
document shaped for the removed v1 body schema simply fails naturally with
whatever structural error `Qa.from_text`/`QaFrontmatter.model_validate`
raises on its own.
"""

from ._util import SCHEMA_COMMENT_VERSION
from .body import (
    Compatibility,
    ElicitationContext,
    Flexibility,
    FunctionalSuitability,
    General,
    InteractionCapability,
    Introduction,
    Maintainability,
    MoreInformation,
    PerformanceEfficiency,
    Qa,
    RawRequirements,
    Reliability,
    Safety,
    Security,
)
from .document import QaDocument
from .frontmatter import QaFrontmatter
from .parser import parse_qa, parse_qa_body
from .question_answer import QaAnswer, QaQuestionAnswer
from .summary import QaSummary

__all__ = [
    "SCHEMA_COMMENT_VERSION",
    "Compatibility",
    "ElicitationContext",
    "Flexibility",
    "FunctionalSuitability",
    "General",
    "InteractionCapability",
    "Introduction",
    "Maintainability",
    "MoreInformation",
    "PerformanceEfficiency",
    "Qa",
    "QaAnswer",
    "QaDocument",
    "QaFrontmatter",
    "QaQuestionAnswer",
    "QaSummary",
    "RawRequirements",
    "Reliability",
    "Safety",
    "Security",
    "parse_qa",
    "parse_qa_body",
]
