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

"""Tests for the generic ``update`` ``@mcp.tool()`` wrapper (feat-22-consolidate-mutation-tools, Phase 2).

Parameterized over all whole-body document types; seeds a real,
persisted document per type in a temp ``SPECMGR_DOCS_DIR`` via the domain's
own ``create_<d>`` tool (mirroring the fixture strategy of the per-domain
``tests/<d>/tools/test_update_<d>.py`` files still on disk at this phase).
Covers feat-22's ACC-001 (whole-body mode) and ACC-002 (range mode) plus the
registration smoke test of Task 2.8.

Note on the per-type out-of-vocabulary field-value cases: ``req``, ``uc``,
``tsk``, ``gol``, ``rsk``, ``dec``, ``sop``, and ``vcr`` each have a genuine
field-level ``pydantic.ValidationError`` path in their body schema (closed
vocabularies or cross-field validators -- for ``dec``/``sop``/``vcr``, a
duplicated ``### Option``/``### Step``/``### AC-NNN`` number), while ``qa``
and ``prb`` have no *closed-vocabulary* field, so their out-of-vocabulary
input (an unrecognized section heading) fails structurally with
``AssertionError`` instead. ``qa`` additionally gained a genuine field-level
constraint in feat-156 (the bold question-number prefix on
``QaQuestionAnswer.question``), which its case data does not exercise through
this input -- the structurally-bad heading raises before any field validator
runs. Each type's case data flags which of the two its field-error input
raises.
"""

from __future__ import annotations

import asyncio
import importlib
import re
import tempfile
import textwrap
import unittest
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from unittest import mock

from biz.dfch.specmgr.dec.models.v1 import DecDocument, DecFrontmatter
from biz.dfch.specmgr.dec.tools._paths import DecNotFoundError, dec_base_dir
from biz.dfch.specmgr.dec.tools.create_dec import create_dec
from biz.dfch.specmgr.dec.tools.list_dec import list_dec
from biz.dfch.specmgr.feat.tools._paths import FEAT_DIR_ENV_VAR, FeatNotFoundError, feat_base_dir
from biz.dfch.specmgr.feat.tools.create_feat import create_feat
from biz.dfch.specmgr.feat.tools.list_feat import list_feat
from biz.dfch.specmgr.general.models import ParseFailureResult, UpdateResult, ValidateResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS

#: The shared domain-name source (feat-125-domain-lists Phase 4, REQ-008): the
#: whole-body document types the registration test's expected enum derives from.
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_DOMAINS
from biz.dfch.specmgr.general.tools._splice import body_text
from biz.dfch.specmgr.gol.models.v1 import GolDocument, GolFrontmatter
from biz.dfch.specmgr.gol.tools._paths import GolNotFoundError, gol_base_dir
from biz.dfch.specmgr.gol.tools.create_gol import create_gol
from biz.dfch.specmgr.gol.tools.list_gol import list_gol
from biz.dfch.specmgr.prb.models.v1 import PrbDocument, PrbFrontmatter
from biz.dfch.specmgr.prb.tools._paths import PrbNotFoundError, prb_base_dir
from biz.dfch.specmgr.prb.tools.create_prb import create_prb
from biz.dfch.specmgr.prb.tools.list_prb import list_prb
from biz.dfch.specmgr.qa.models.v2 import QaDocument, QaFrontmatter
from biz.dfch.specmgr.qa.tools._paths import QaNotFoundError, qa_base_dir
from biz.dfch.specmgr.qa.tools.create_qa import create_qa
from biz.dfch.specmgr.qa.tools.list_qa import list_qa
from biz.dfch.specmgr.req.models.v1 import ReqDocument, ReqFrontmatter
from biz.dfch.specmgr.req.tools._paths import ReqNotFoundError, req_base_dir
from biz.dfch.specmgr.req.tools.create_req import create_req
from biz.dfch.specmgr.req.tools.list_req import list_req
from biz.dfch.specmgr.rsk.models.v1 import RskDocument, RskFrontmatter
from biz.dfch.specmgr.rsk.tools._paths import RskNotFoundError, rsk_base_dir
from biz.dfch.specmgr.rsk.tools.create_rsk import create_rsk
from biz.dfch.specmgr.rsk.tools.list_rsk import list_rsk
from biz.dfch.specmgr.sop.models.v1 import SopDocument, SopFrontmatter
from biz.dfch.specmgr.sop.tools._paths import SopNotFoundError, sop_base_dir
from biz.dfch.specmgr.sop.tools.create_sop import create_sop
from biz.dfch.specmgr.sop.tools.list_sop import list_sop
from biz.dfch.specmgr.sysrs.models.v1 import SysrsDocument, SysrsFrontmatter
from biz.dfch.specmgr.sysrs.tools._paths import SysrsNotFoundError, sysrs_base_dir
from biz.dfch.specmgr.sysrs.tools.create_sysrs import create_sysrs
from biz.dfch.specmgr.sysrs.tools.list_sysrs import list_sysrs
from biz.dfch.specmgr.tsk.models.v1 import TskDocument, TskFrontmatter
from biz.dfch.specmgr.tsk.tools._paths import TskNotFoundError, tsk_base_dir
from biz.dfch.specmgr.tsk.tools.create_tsk import create_tsk
from biz.dfch.specmgr.tsk.tools.list_tsk import list_tsk
from biz.dfch.specmgr.txt.models.v1 import TxtDocument, TxtFrontmatter
from biz.dfch.specmgr.txt.tools._paths import TxtNotFoundError, txt_base_dir
from biz.dfch.specmgr.txt.tools.create_txt import create_txt
from biz.dfch.specmgr.txt.tools.list_txt import list_txt
from biz.dfch.specmgr.uc.models.v2 import UcDocument, UcFrontmatter
from biz.dfch.specmgr.uc.tools._paths import UcNotFoundError, uc_base_dir
from biz.dfch.specmgr.uc.tools.create_uc import create_uc
from biz.dfch.specmgr.uc.tools.list_uc import list_uc
from biz.dfch.specmgr.vcr.models.v1 import VcrDocument, VcrFrontmatter
from biz.dfch.specmgr.vcr.tools._paths import VcrNotFoundError, vcr_base_dir
from biz.dfch.specmgr.vcr.tools.create_vcr import create_vcr
from biz.dfch.specmgr.vcr.tools.list_vcr import list_vcr

update_module = importlib.import_module("biz.dfch.specmgr.general.tools.update")
update = update_module.update

#: The canonical date+time timestamp shape (feat-146) the ``updated`` bump must match:
#: `T`-separated (the machine-written canonical form), exactly three millisecond digits,
#: `Z` or a signed `±HH:mm` offset.
_DATE_TIME_TIMESTAMP = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}(?:Z|[+-]\d{2}:\d{2})"

_REQ_MINIMAL_BODY = textwrap.dedent(
    """\
    # Maximum Engine Temperature

    WHILE the engine is running, THE temperature must be a maximum of 80 °C.

    ## Description

    If the engine becomes too hot, the lifetime of the system decreases.

    ## Characteristics

    1. Safety
    1. Reliability

    ## Level

    SRS

    ## Source

    The International Safety Board Association (TISBA)
    """
)

_REQ_UPDATED_BODY = textwrap.dedent(
    """\
    # Maximum Engine Temperature

    WHILE the engine is running, THE temperature must be a maximum of 90 °C.

    ## Description

    Updated description text.

    ## Characteristics

    1. Safety

    ## Level

    SRS

    ## Source

    The International Safety Board Association (TISBA)
    """
)

_UC_MINIMAL_BODY = textwrap.dedent(
    """\
    # Buy Goods

    ## Characteristic Information

    ### Goal in Context

    Buyer issues request directly to our company.

    ### Scope

    Company (the system being designed as a black box)

    ### Level

    Summary

    ### Preconditions

    - We know Buyer

    ### Success End Condition

    - Buyer has goods

    ### Primary Actor

    Buyer.

    ### Trigger

    Purchase request comes in.

    ## Main Success Scenario

    1. Buyer calls in with a purchase request.
    2. Company creates order in system.
    """
)

_UC_UPDATED_BODY = textwrap.dedent(
    """\
    # Buy Goods

    ## Characteristic Information

    ### Goal in Context

    Buyer issues an updated request directly to our company.

    ### Scope

    Company (the system being designed as a black box)

    ### Level

    User Goal

    ### Preconditions

    - We know Buyer

    ### Success End Condition

    - Buyer has goods

    ### Primary Actor

    Buyer.

    ### Trigger

    Purchase request comes in.

    ## Main Success Scenario

    1. Buyer calls in with a purchase request.
    2. Company creates order in system.
    3. Company ships the order.
    """
)

_TSK_MINIMAL_BODY = textwrap.dedent(
    """\
    # Simple Task List

    - [ ] Do the first thing

    ## Recent Updates

    ### 2026-08-19 00:00:00.000Z - Kickoff

    Started the task list.
    """
)

_TSK_UPDATED_BODY = textwrap.dedent(
    """\
    # Simple Task List

    - [x] Do the first thing
    - [ ] Do a new second thing

    ## Recent Updates

    ### 2026-08-19 00:00:00.000Z - Kickoff

    Started the task list.

    ### 2026-08-19 00:00:00.000Z - Progress

    Finished the first item.
    """
)

_QA_MINIMAL_BODY = textwrap.dedent(
    """\
    # Some QA Title

    ## General

    ### Introduction

    Some intro text.

    ### Raw Requirements

    Some raw requirements text.

    ## Elicitation Context

    ## Functional Suitability

    ## Performance Efficiency

    ## Compatibility

    ## Interaction Capability

    ## Reliability

    ## Security

    ## Maintainability

    ## Flexibility

    ## Safety
    """
)

_QA_UPDATED_BODY = _QA_MINIMAL_BODY.replace("Some intro text.", "Updated intro text.")

_PRB_MINIMAL_BODY = textwrap.dedent(
    """\
    # Simple Problem Statement

    The current process is causing delays, for users because of missing automation.

    ## Current State

    ### Summary

    Something is wrong.

    ## Gap

    There is a gap.

    ## Future State

    It will be fixed.
    """
)

_PRB_UPDATED_BODY = textwrap.dedent(
    """\
    # Simple Problem Statement

    The current process is causing delays, for users because of missing automation.

    ## Current State

    ### Summary

    Something is very wrong indeed.

    ### What Is the Problem?

    Widgets keep disappearing.

    ## Gap

    There is a much bigger gap than we thought.

    ## Future State

    It will actually be fixed.
    """
)

_GOL_MINIMAL_BODY = textwrap.dedent(
    """\
    # Competitive Engines in Consumer Vehicles

    THE company shall provide engines that are competitive in power output and fuel consumption.

    ## Source

    The vehicle program's 2027 market analysis
    """
)

_GOL_UPDATED_BODY = textwrap.dedent(
    """\
    # Competitive Engines in Consumer Vehicles

    THE company shall provide engines that are competitive in power output, fuel consumption, and price.

    ## Description

    Updated description text.

    ## Source

    The vehicle program's 2027 market analysis
    """
)

_RSK_MINIMAL_BODY = textwrap.dedent(
    """\
    # Sample Risk

    ## Cause

    A root condition.

    ## Trigger

    An event that sets the risk in motion.

    ## Consequence

    A bounded consequence.

    ## Scope

    - Sample subsystem

    ## Initial Assessment

    ### Probability 4

    ### Impact 3

    ## Strategy

    reduce

    ## Mitigation

    Sample treatment measures.

    ## Residual Assessment

    ### Probability 2

    ### Impact 3

    ## Source

    The QA interview on 2026-09-17 that elicited this risk.
    """
)

_RSK_UPDATED_BODY = textwrap.dedent(
    """\
    # Sample Risk

    ## Cause

    A revised root condition.

    ## Trigger

    An event that sets the risk in motion.

    ## Consequence

    A bounded consequence.

    ## Scope

    - Sample subsystem

    ## Initial Assessment

    ### Probability 4

    ### Impact 3

    ## Strategy

    reduce

    ## Mitigation

    Revised treatment measures.

    ## Residual Assessment

    ### Probability 1

    ### Impact 2

    ## Source

    The revised QA interview that elicited this risk.
    """
)

_DEC_MINIMAL_BODY = textwrap.dedent(
    """\
    # Title of the Decision

    ## Context and Problem Statement

    Something is wrong with the status quo.

    ## Decision Outcome

    We chose the structured arrangement.

    ## Roles and Responsibilities

    ### Accountable

    The platform architecture lead.

    ### Responsible

    - The order service team.

    ## Source

    The customer dashboard latency incident review meeting.
    """
)

_DEC_UPDATED_BODY = textwrap.dedent(
    """\
    # Title of the Decision

    ## Context and Problem Statement

    Something is very wrong with the status quo.

    ## Decision Outcome

    We chose the revised arrangement.

    ## Roles and Responsibilities

    ### Accountable

    The platform architecture lead.

    ### Responsible

    - The order service team.

    ## Source

    The customer dashboard latency incident review meeting.
    """
)

_SOP_MINIMAL_BODY = textwrap.dedent(
    """\
    # New Employee IT Account Provisioning

    ## Purpose

    Provision accounts for new hires.

    ## Procedure

    ### Step 1: Submit request

    HR submits the request.
    """
)

_SOP_UPDATED_BODY = textwrap.dedent(
    """\
    # New Employee IT Account Provisioning

    ## Purpose

    Provision accounts for all new hires.

    ## Scope

    All new hires in the engineering organization.

    ## Procedure

    ### Step 1: Submit request

    HR submits the request.
    """
)

_VCR_MINIMAL_BODY = textwrap.dedent(
    """\
    # Sample Verification Case

    ## Verifies

    REQ 4f2a1b3c-8d5e-4a91-9c72-1e6f8a2b3c4d: Sample requirement title

    Confirms that the sample requirement is met.

    ## Coverage

    partial

    ## Acceptance Criteria

    ### AC-001 (Test): The sample criterion passes
    """
)

_VCR_UPDATED_BODY = textwrap.dedent(
    """\
    # Sample Verification Case

    ## Verifies

    REQ 4f2a1b3c-8d5e-4a91-9c72-1e6f8a2b3c4d: Sample requirement title

    Confirms that the sample requirement is fully met.

    ## Coverage

    full

    ## Acceptance Criteria

    ### AC-001 (Test): The sample criterion passes
    """
)

_SYSRS_GOL_ID = "0e15c5de-4ac9-4279-aa75-53249a3e43e4"
_SYSRS_REQ_ID = "a3f8c2d1-7b4e-4d9a-b6c0-91e5f2a8d734"

_SYSRS_MINIMAL_BODY = textwrap.dedent(
    f"""\
    # System Requirements Specification: Sample Document

    ## System Purpose

    Provision partner accounts.

    ## System Scope

    Onboarding only.

    ## Business Context and Goals

    ### Goals

    - GOL {_SYSRS_GOL_ID}: A goal

    ## System Overview

    ### System Context

    Context.

    ### System Functions

    Functions.

    ## Requirements

    ### Functional Suitability

    - REQ {_SYSRS_REQ_ID}: A requirement
    """
)

_SYSRS_UPDATED_BODY = _SYSRS_MINIMAL_BODY.replace("Onboarding only.", "Onboarding and renewals.")

#: A minimal, valid ``txt`` body (H1, opaque free-form body, one newest-first ``## Updates`` entry).
_TXT_MINIMAL_BODY = textwrap.dedent(
    """\
    # Meeting notes for the incident review

    Free-form notes body with a single paragraph.

    ## Updates

    <!-- Newest entry first -- prepend new entries directly below this comment. -->

    ### 2026-06-01 10:00:00.000Z - Initial note

    The initial note content.
    """
)

_TXT_UPDATED_BODY = textwrap.dedent(
    """\
    # Meeting notes for the incident review

    Free-form notes body, revised.

    ## Updates

    <!-- Newest entry first -- prepend new entries directly below this comment. -->

    ### 2026-07-01 10:00:00.000Z - Revised note

    The revised note content.
    """
)

#: A minimal, valid feat body (ACC-008's injection coverage: feat is the one whole-body domain
#: whose id shape differs from every other domain here, mirroring ``test_delete.py``'s own fixture).
_FEAT_MINIMAL_BODY = textwrap.dedent(
    """\
    # Feature: Example Widget

    ## Plan

    ### Overview

    Short description.

    ### Requirements

    - REQ-001: The widget must render within 200ms.

    ### Acceptance Criteria

    - [ ] ACC-001: Render time stays below 200ms.

    ### Scope

    #### Included

    - The widget component itself.

    #### Explicitly Out Of Scope

    - Mobile touch gestures.

    ### Task List

    #### Phase 100: Scaffolding

    - [x] Task 100.100: Create branch and package skeleton

    ## Progress

    ### Current Status

    **As of 2026-08-30**: free-form narrative.

    ### Updates

    #### 2026-08-30 16:47:59.981Z - Paused for review

    Free-form prose describing what happened in this update.
    """
)

_MALFORMED_BODY = "# Title\n\nJust a paragraph, no recognized sections.\n"


#: A fixed date+time timestamp (the 1..N ≡ whole-body equivalence test needs both calls
#: to bump ``updated`` to the identical value so the two resulting files compare byte-equal).
_FIXED_TIMESTAMP = "2026-08-27 12:00:00.123Z"

#: A well-formed but non-existent canonical UUID (feat-38-39-41-43-44 Phase 4: the id must be
#: well-formed to reach the domain's own not-found error past the new ``validate_id`` guard).
_MISSING_UUID = "00000000-0000-0000-0000-000000000000"

#: A well-formed but non-existent ``feat-NNN-slug`` folder name (``feat``'s own id shape).
_MISSING_FEAT_ID = "feat-999-does-not-exist"

#: The corrupted on-disk body every parse-failure case below seeds (the same corruption the
#: ``get_<d>`` parse-failure tests use: no H1 heading at all, so every domain's parser fails at
#: the markdown engine level, before any domain-specific section validation).
_BROKEN_BODY = "not a valid document, no headings at all\n"


def _broken_text(doc_type: str) -> str:
    """``_BROKEN_BODY`` behind a frontmatter block with the type's ``version`` (feat-307: mandatory on read),
    so the file fails on its body, not on a missing ``version`` key."""
    version = "2.0.0" if doc_type in ("uc", "qa") else "1.0.0"
    return f"---\nversion: {version}\n---\n\n{_BROKEN_BODY}"


#: The core parse defect ``_BROKEN_BODY`` produces in every domain's parse error text.
_CORE_DEFECT = "Token[0]: expected 'heading_open', got 'paragraph_open'."


@dataclass(frozen=True)
class _ParseFailureCase:
    """Per-domain test data for the parse-failure (Bug 1) coverage of the generic ``update`` tool.

    The 11 flat-file domains; ``feat`` carries the same coverage in its own separate case
    shape (folder + ``README.md``), mirroring this module's existing split of ``feat`` out
    of the flat-file ``_CASES`` loop.
    """

    doc_type: str
    create: Callable[[str], Any]
    not_found_error: type[Exception]
    #: The domain's own ``list_<d>`` tool -- the consistency reference for ``error`` text.
    list_fn: Callable[..., Any]
    minimal_body: str
    #: A valid whole-body (and range-fragment) replacement body for the domain.
    valid_content: str


_PARSE_FAILURE_CASES: list[_ParseFailureCase] = [
    _ParseFailureCase("req", create_req, ReqNotFoundError, list_req, _REQ_MINIMAL_BODY, _REQ_UPDATED_BODY),
    _ParseFailureCase("uc", create_uc, UcNotFoundError, list_uc, _UC_MINIMAL_BODY, _UC_UPDATED_BODY),
    _ParseFailureCase("tsk", create_tsk, TskNotFoundError, list_tsk, _TSK_MINIMAL_BODY, _TSK_UPDATED_BODY),
    _ParseFailureCase("qa", create_qa, QaNotFoundError, list_qa, _QA_MINIMAL_BODY, _QA_UPDATED_BODY),
    _ParseFailureCase("prb", create_prb, PrbNotFoundError, list_prb, _PRB_MINIMAL_BODY, _PRB_UPDATED_BODY),
    _ParseFailureCase("gol", create_gol, GolNotFoundError, list_gol, _GOL_MINIMAL_BODY, _GOL_UPDATED_BODY),
    _ParseFailureCase("rsk", create_rsk, RskNotFoundError, list_rsk, _RSK_MINIMAL_BODY, _RSK_UPDATED_BODY),
    _ParseFailureCase("dec", create_dec, DecNotFoundError, list_dec, _DEC_MINIMAL_BODY, _DEC_UPDATED_BODY),
    _ParseFailureCase("sop", create_sop, SopNotFoundError, list_sop, _SOP_MINIMAL_BODY, _SOP_UPDATED_BODY),
    _ParseFailureCase("vcr", create_vcr, VcrNotFoundError, list_vcr, _VCR_MINIMAL_BODY, _VCR_UPDATED_BODY),
    _ParseFailureCase("sysrs", create_sysrs, SysrsNotFoundError, list_sysrs, _SYSRS_MINIMAL_BODY, _SYSRS_UPDATED_BODY),
    _ParseFailureCase("txt", create_txt, TxtNotFoundError, list_txt, _TXT_MINIMAL_BODY, _TXT_UPDATED_BODY),
]


@dataclass(frozen=True)
class _Case:
    """Per-type test data for the whole-body document types."""

    doc_type: str
    create: Callable[[str], Any]
    not_found_error: type[Exception]
    #: The domain's own frontmatter class -- the type ``update``'s returned
    #: ``UpdateResult.frontmatter`` must be (feat-69, revised by feat-153 Phase 2:
    #: the wrapper itself is ``UpdateResult``, not this class).
    frontmatter_type: type
    #: The domain's own document (frontmatter+body wrapper) class -- what neither
    #: ``UpdateResult`` nor its ``frontmatter`` member may be (feat-69).
    document_type: type
    minimal_body: str
    updated_body: str
    #: A unique line of ``minimal_body``; replacing just that line keeps the document valid.
    middle_marker: str
    middle_replacement: str
    #: The fragment appended at ``offset = N+1`` (a valid trailing optional section).
    append_fragment: str
    #: The line from which ``offset`` (with ``limit`` omitted) replaces through end of body.
    eof_marker: str
    eof_fragment: str
    #: A valid optional trailing section appended to the seed for the empty-fragment
    #: deletion test (its lines, ``N_minimal+1..N``, are deleted).
    deletable_suffix: str
    #: The line to replace with ``field_error_fragment`` (or the fragment is appended
    #: at ``N+1`` when ``field_error_is_append``) to produce the domain's field-level
    #: failure.
    field_error_marker: str
    field_error_fragment: str
    field_error_is_append: bool
    #: Whether that field-level failure raises ``pydantic.ValidationError``
    #: (``req``/``uc``/``tsk``/``gol``/``rsk``) or structural ``AssertionError``
    #: (``qa``/``prb`` -- their body schemas have no field-level validation).
    field_error_is_validation: bool
    #: The section heading line that directly follows the blank line the
    #: ``limit = 0`` insert test targets (``offset = _line_no(lines, marker) -
    #: 1``); the inserted line joins the current section's text (or checklist),
    #: keeping the document valid.
    insert_marker: str
    #: The single line inserted by the ``limit = 0`` mid-body insert test.
    insert_line: str
    #: The second line of the size-changing replacement test's fragment: joined
    #: onto ``middle_replacement`` with a bare newline (no blank line) so the
    #: two-line fragment stays the same paragraph/field as the one
    #: ``middle_marker`` line it replaces, keeping the document valid -- 1 line
    #: replaced by 2, ACC-002's size-changing verification mode (feat-153
    #: Task 5.3).
    size_change_second_line: str


_CASES: list[_Case] = [
    _Case(
        doc_type="req",
        create=create_req,
        not_found_error=ReqNotFoundError,
        frontmatter_type=ReqFrontmatter,
        document_type=ReqDocument,
        minimal_body=_REQ_MINIMAL_BODY,
        updated_body=_REQ_UPDATED_BODY,
        middle_marker="If the engine becomes too hot, the lifetime of the system decreases.",
        middle_replacement="Updated description text.",
        append_fragment="\n## Notes\n\nA note.\n",
        eof_marker="## Level",
        eof_fragment="## Level\n\nSRS\n\n## Source\n\nThe TISBA.\n",
        deletable_suffix="\n## Notes\n\nA note.\n",
        field_error_marker="SRS",
        field_error_fragment="NOT-A-VALID-LEVEL",
        field_error_is_append=False,
        field_error_is_validation=True,
        insert_marker="## Characteristics",
        insert_line="Inserted description detail.",
        size_change_second_line="The updated limit applies to all operating modes.",
    ),
    _Case(
        doc_type="uc",
        create=create_uc,
        not_found_error=UcNotFoundError,
        frontmatter_type=UcFrontmatter,
        document_type=UcDocument,
        minimal_body=_UC_MINIMAL_BODY,
        updated_body=_UC_UPDATED_BODY,
        middle_marker="Buyer issues request directly to our company.",
        middle_replacement="Buyer issues an updated request directly to our company.",
        append_fragment="\n## Open Issues\n\n- Is the scope final?\n",
        eof_marker="## Main Success Scenario",
        eof_fragment=(
            "## Main Success Scenario\n\n"
            "1. Buyer calls in with a purchase request.\n"
            "2. Company creates order in system.\n"
            "3. Company ships the order.\n"
        ),
        deletable_suffix="\n## Open Issues\n\n- Is the scope final?\n",
        field_error_marker="## Extensions",
        field_error_fragment="## Extensions\n\n### Extension 99a. Out-of-range reference\n\n1. Not resolvable.\n",
        field_error_is_append=True,
        field_error_is_validation=True,
        insert_marker="### Scope",
        insert_line="Inserted goal context.",
        size_change_second_line="The goal context was revised accordingly.",
    ),
    _Case(
        doc_type="tsk",
        create=create_tsk,
        not_found_error=TskNotFoundError,
        frontmatter_type=TskFrontmatter,
        document_type=TskDocument,
        minimal_body=_TSK_MINIMAL_BODY,
        updated_body=_TSK_UPDATED_BODY,
        middle_marker="Started the task list.",
        middle_replacement="Started the task list with a kickoff note.",
        append_fragment="\n### 2026-08-19 00:00:00.000Z - Progress\n\nFinished the first item.\n",
        eof_marker="## Recent Updates",
        eof_fragment="## Recent Updates\n\n### 2026-08-19 00:00:00.000Z - Kickoff\n\nStarted the task list.\n",
        deletable_suffix="\n### 2026-08-19 00:00:00.000Z - Progress\n\nFinished the first item.\n",
        field_error_marker="- [ ] Do the first thing",
        field_error_fragment="- [z] Not a valid checkbox marker",
        field_error_is_append=False,
        field_error_is_validation=True,
        insert_marker="## Recent Updates",
        insert_line="- [ ] Inserted task.",
        size_change_second_line="The kickoff note was expanded in review.",
    ),
    _Case(
        doc_type="qa",
        create=create_qa,
        not_found_error=QaNotFoundError,
        frontmatter_type=QaFrontmatter,
        document_type=QaDocument,
        minimal_body=_QA_MINIMAL_BODY,
        updated_body=_QA_UPDATED_BODY,
        middle_marker="Some intro text.",
        middle_replacement="Updated intro text.",
        append_fragment="\n## More Information\n\nSome notes.\n",
        eof_marker="## Safety",
        eof_fragment="## Safety\n\nInterview notes here.\n",
        deletable_suffix="\n## More Information\n\nSome notes.\n",
        field_error_marker="## Functional Suitability",
        field_error_fragment="## Not A Category",
        field_error_is_append=False,
        field_error_is_validation=False,
        insert_marker="### Raw Requirements",
        insert_line="Inserted introduction detail.",
        size_change_second_line="The introduction was clarified in the follow-up interview.",
    ),
    _Case(
        doc_type="prb",
        create=create_prb,
        not_found_error=PrbNotFoundError,
        frontmatter_type=PrbFrontmatter,
        document_type=PrbDocument,
        minimal_body=_PRB_MINIMAL_BODY,
        updated_body=_PRB_UPDATED_BODY,
        middle_marker="Something is wrong.",
        middle_replacement="Something is very wrong indeed.",
        append_fragment="\n## More Information\n\nSome notes.\n",
        eof_marker="## Future State",
        eof_fragment="## Future State\n\nIt will actually be fixed.\n",
        deletable_suffix="\n## More Information\n\nSome notes.\n",
        field_error_marker="### Summary",
        field_error_fragment="### Not A Question",
        field_error_is_append=False,
        field_error_is_validation=False,
        insert_marker="## Gap",
        insert_line="Inserted summary detail.",
        size_change_second_line="The summary was expanded with the confirmed root cause.",
    ),
    _Case(
        doc_type="gol",
        create=create_gol,
        not_found_error=GolNotFoundError,
        frontmatter_type=GolFrontmatter,
        document_type=GolDocument,
        minimal_body=_GOL_MINIMAL_BODY,
        updated_body=_GOL_UPDATED_BODY,
        middle_marker="THE company shall provide engines that are competitive in power output and fuel consumption.",
        middle_replacement="THE company shall provide competitive engines in power output and fuel consumption.",
        append_fragment="\n## More Information\n\nSome notes.\n",
        eof_marker="## Source",
        eof_fragment="## Source\n\nThe 2028 market analysis.\n",
        deletable_suffix="\n## More Information\n\nSome notes.\n",
        field_error_marker="## Source",
        field_error_fragment="## Priority\n\n100\n\n## Source",
        field_error_is_append=False,
        field_error_is_validation=True,
        insert_marker="## Source",
        insert_line="Inserted statement detail.",
        size_change_second_line="The statement was tightened in the program review.",
    ),
    _Case(
        doc_type="rsk",
        create=create_rsk,
        not_found_error=RskNotFoundError,
        frontmatter_type=RskFrontmatter,
        document_type=RskDocument,
        minimal_body=_RSK_MINIMAL_BODY,
        updated_body=_RSK_UPDATED_BODY,
        middle_marker="A root condition.",
        middle_replacement="A revised root condition.",
        append_fragment="\n## More Information\n\nSome notes.\n",
        eof_marker="## Source",
        eof_fragment="## Source\n\nThe revised QA interview that elicited this risk.\n",
        deletable_suffix="\n## More Information\n\nSome notes.\n",
        field_error_marker="reduce",
        field_error_fragment="not-a-strategy",
        field_error_is_append=False,
        field_error_is_validation=True,
        insert_marker="## Trigger",
        insert_line="Inserted cause detail.",
        size_change_second_line="The cause description was revised with the new evidence.",
    ),
    _Case(
        doc_type="dec",
        create=create_dec,
        not_found_error=DecNotFoundError,
        frontmatter_type=DecFrontmatter,
        document_type=DecDocument,
        minimal_body=_DEC_MINIMAL_BODY,
        updated_body=_DEC_UPDATED_BODY,
        middle_marker="Something is wrong with the status quo.",
        middle_replacement="Something is very wrong with the status quo.",
        append_fragment="\n## More Information\n\nSome notes.\n",
        eof_marker="## Source",
        eof_fragment="## Source\n\nThe revised customer dashboard latency incident review meeting.\n",
        deletable_suffix="\n## More Information\n\nSome notes.\n",
        field_error_marker="## Decision Outcome",
        field_error_fragment=(
            "\n## Pros and Cons\n"
            "\n### Option 1: First option\n"
            "\nThe first option text.\n"
            "\n### Option 1: Duplicate option\n"
            "\nThe duplicate option text.\n"
        ),
        field_error_is_append=True,
        field_error_is_validation=True,
        insert_marker="## Decision Outcome",
        insert_line="Inserted context detail.",
        size_change_second_line="The context was clarified for the incident review.",
    ),
    _Case(
        doc_type="sop",
        create=create_sop,
        not_found_error=SopNotFoundError,
        frontmatter_type=SopFrontmatter,
        document_type=SopDocument,
        minimal_body=_SOP_MINIMAL_BODY,
        updated_body=_SOP_UPDATED_BODY,
        middle_marker="Provision accounts for new hires.",
        middle_replacement="Provision accounts for all new hires.",
        append_fragment="\n## More Information\n\nSome notes.\n",
        eof_marker="## Procedure",
        eof_fragment="## Procedure\n\n### Step 1: Submit request\n\nHR submits the revised request.\n",
        deletable_suffix="\n## More Information\n\nSome notes.\n",
        field_error_marker="### Step 1: Submit request",
        field_error_fragment=("\n### Step 1: Duplicate step\n\nDuplicate step text.\n"),
        field_error_is_append=True,
        field_error_is_validation=True,
        insert_marker="## Procedure",
        insert_line="Inserted purpose detail.",
        size_change_second_line="The purpose statement was expanded in revision.",
    ),
    _Case(
        doc_type="vcr",
        create=create_vcr,
        not_found_error=VcrNotFoundError,
        frontmatter_type=VcrFrontmatter,
        document_type=VcrDocument,
        minimal_body=_VCR_MINIMAL_BODY,
        updated_body=_VCR_UPDATED_BODY,
        middle_marker="Confirms that the sample requirement is met.",
        middle_replacement="Confirms that the sample requirement is thoroughly met.",
        append_fragment="\n## More Information\n\nAdditional verification context.\n",
        eof_marker="## Acceptance Criteria",
        eof_fragment="## Acceptance Criteria\n\n### AC-001 (Test): The sample criterion passes, revised\n",
        deletable_suffix="\n## More Information\n\nAdditional verification context.\n",
        field_error_marker="### AC-001 (Test): The sample criterion passes",
        field_error_fragment="\n### AC-001 (Analysis): Duplicate AC number\n",
        field_error_is_append=True,
        field_error_is_validation=True,
        insert_marker="## Coverage",
        insert_line="Inserted verification detail.",
        size_change_second_line="The verification notes were clarified.",
    ),
    _Case(
        doc_type="sysrs",
        create=create_sysrs,
        not_found_error=SysrsNotFoundError,
        frontmatter_type=SysrsFrontmatter,
        document_type=SysrsDocument,
        minimal_body=_SYSRS_MINIMAL_BODY,
        updated_body=_SYSRS_UPDATED_BODY,
        middle_marker="Onboarding only.",
        middle_replacement="Onboarding and renewals.",
        append_fragment="\n## References\n\n- ISO/IEC/IEEE 29148:2018, Systems and software engineering\n",
        eof_marker="## Requirements",
        eof_fragment=(
            f"## Requirements\n\n### Functional Suitability\n\n- REQ {_SYSRS_REQ_ID}: A revised requirement\n"
        ),
        deletable_suffix="\n## References\n\n- ISO/IEC/IEEE 29148:2018, Systems and software engineering\n",
        field_error_marker=f"- GOL {_SYSRS_GOL_ID}: A goal",
        field_error_fragment=f"- PRB {_SYSRS_GOL_ID}: A goal",
        field_error_is_append=False,
        field_error_is_validation=True,
        insert_marker="## System Scope",
        insert_line="Additional purpose detail.",
        size_change_second_line="The scope statement was refined in review.",
    ),
    _Case(
        doc_type="txt",
        create=create_txt,
        not_found_error=TxtNotFoundError,
        frontmatter_type=TxtFrontmatter,
        document_type=TxtDocument,
        minimal_body=_TXT_MINIMAL_BODY,
        updated_body=_TXT_UPDATED_BODY,
        middle_marker="Free-form notes body with a single paragraph.",
        middle_replacement="Free-form notes body, revised in place.",
        append_fragment="\nAdditional entry detail.\n",
        eof_marker="## Updates",
        eof_fragment=(
            "## Updates\n"
            "\n"
            "<!-- Newest entry first -- prepend new entries directly below this comment. -->\n"
            "\n"
            "### 2026-08-01 10:00:00.000Z - Replaced note\n"
            "\n"
            "The replaced note content.\n"
        ),
        deletable_suffix="\n### 2026-01-01 10:00:00.000Z - Older note\n\nThe older note content.\n",
        field_error_marker="## Updates",
        field_error_fragment="\n### 2026-12-01 10:00:00.000Z - Newer note\n\nThe newer note content.\n",
        field_error_is_append=True,
        field_error_is_validation=True,
        insert_marker="## Updates",
        insert_line="Inserted body detail.",
        size_change_second_line="The body paragraph was expanded in review.",
    ),
]


def _line_no(lines: list[str], marker: str) -> int:
    """Return the 1-based line number of the first line equal to ``marker``."""
    result = lines.index(marker) + 1
    return result


def _field_error_body(case: _Case, base_body: str) -> str:
    """Apply ``case``'s field-level failure to ``base_body`` (line replace or append)."""
    lines = base_body.splitlines()
    if case.field_error_is_append:
        new_lines = lines + case.field_error_fragment.splitlines()
    else:
        idx = lines.index(case.field_error_marker)
        new_lines = lines[:idx] + case.field_error_fragment.splitlines() + lines[idx + 1 :]
    result = "\n".join(new_lines) + "\n"
    return result


class TempDocsDirTestCase(unittest.TestCase):
    """Common fixture: a temp dir set as the docs root via SPECMGR_DOCS_DIR."""

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict("os.environ", {DOCS_DIR_ENV_VAR: str(self.docs_root)}))

    def _doc_path(self, case: _Case) -> Path:
        """The single on-disk document file seeded for ``case``."""
        matches = list((self.docs_root / case.doc_type).rglob("*.md"))
        self.assertEqual(len(matches), 1)
        result = matches[0]
        return result

    def _seed(self, case: _Case, body: str) -> Any:
        """Create a real, persisted document from ``body`` and return it."""
        result = case.create(body)
        return result


class TestUpdateWholeBody(TempDocsDirTestCase):
    """ACC-001: whole-body mode (no ``offset``/``limit``) across all whole-body document types."""

    def test_replaces_body_preserving_id_type_status_created_version(self) -> None:
        """Whole-body mode must replace the body but preserve every frontmatter field but ``updated``."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)

                result = update(id=created.id, type=case.doc_type, content=case.updated_body)

                # feat-153-off-by-n Phase 2 (REQ-003, DEC 19ff316b): the return is the
                # UpdateResult wrapper -- the feat-69 frontmatter-only contract moved
                # under result.frontmatter; whole-body mode carries snippet=None.
                self.assertIsInstance(result, UpdateResult)
                self.assertNotIsInstance(result, case.document_type)
                frontmatter = result.frontmatter
                self.assertIsInstance(frontmatter, case.frontmatter_type)
                self.assertNotIsInstance(frontmatter, case.document_type)
                self.assertFalse(hasattr(frontmatter, "body"))
                self.assertEqual(frontmatter.id, created.id)
                self.assertEqual(frontmatter.type, case.doc_type)
                self.assertEqual(frontmatter.status, created.status)
                self.assertEqual(frontmatter.created, created.created)
                self.assertEqual(frontmatter.version, created.version)
                self.assertNotEqual(frontmatter.updated, created.updated)
                self.assertIsNotNone(re.fullmatch(_DATE_TIME_TIMESTAMP, frontmatter.updated))
                self.assertIsNone(result.snippet)
                self.assertEqual(body_text(self._doc_path(case)), case.updated_body.rstrip("\n"))

    def test_status_not_settable_through_update_returns_validate_failure_and_leaves_file_byte_identical(self) -> None:
        """A YAML frontmatter block smuggled into ``content`` must fail validation with the non-raising
        ``ValidateResult(valid=False, ...)`` (feat-170 Phase 120, Bug 2), leaving the file byte-identical."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")
                smuggled = "---\nstatus: accepted\n---\n" + case.updated_body

                result = update(id=created.id, type=case.doc_type, content=smuggled)

                self.assertIsInstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                message = result.errors[0].message
                self.assertTrue(message)
                self.assertIn(f"{case.doc_type} update (body): ", message)
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_structural_failure_returns_validate_failure_and_leaves_file_byte_identical(self) -> None:
        """A structurally invalid whole body must return the non-raising ``ValidateResult(valid=False, ...)``
        (feat-170 Phase 120, Bug 2), leaving the file byte-identical."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")

                result = update(id=created.id, type=case.doc_type, content=_MALFORMED_BODY)

                self.assertIsInstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                message = result.errors[0].message
                self.assertTrue(message)
                self.assertIn(f"{case.doc_type} update (body): ", message)
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_field_validation_failure_returns_validate_failure_and_leaves_file_byte_identical(self) -> None:
        """An out-of-vocabulary field value must return the non-raising ``ValidateResult(valid=False, ...)``
        (feat-170 Phase 120, Bug 2), leaving the file byte-identical -- both the
        ``pydantic.ValidationError`` and the structural ``AssertionError`` channels funnel into the same
        returned shape (the per-type exception distinction disappears in the RETURN shape, though the
        message content still differs)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")

                result = update(
                    id=created.id,
                    type=case.doc_type,
                    content=_field_error_body(case, case.minimal_body),
                )

                self.assertIsInstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                message = result.errors[0].message
                self.assertTrue(message)
                self.assertIn(f"{case.doc_type} update (body): ", message)
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_raises_domain_not_found_for_unknown_id(self) -> None:
        """Whole-body mode must raise the domain's own not-found error for an unknown id."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                self._seed(case, case.minimal_body)

                with self.assertRaises(case.not_found_error):
                    update(id=_MISSING_UUID, type=case.doc_type, content=case.minimal_body)


#: Every snippet line's prefix: a 1-character marker (`-`/`+`/space) + one space +
#: the plain decimal line number + the exact `": "` separator (feat-153-off-by-n
#: Phase 2, REQ-002; DEC 19ff316b's Decision Outcome item 3).
_SNIPPET_LINE_PREFIX = r"^[-+ ] \d+: "


class TestUpdateRange(TempDocsDirTestCase):
    """ACC-002: range mode (``offset``/``limit``) across all whole-body document types."""

    def test_range_mode_returns_update_result_with_snippet(self) -> None:
        """A range-mode update must return the UpdateResult wrapper with a non-None snippet
        naming the dropped and inserted lines (feat-153-off-by-n Phase 2, REQ-002)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                lines = body_text(self._doc_path(case)).splitlines()
                k = _line_no(lines, case.middle_marker)

                result = update(id=created.id, type=case.doc_type, content=case.middle_replacement, offset=k, limit=1)

                self.assertIsInstance(result, UpdateResult)
                self.assertIsInstance(result.frontmatter, case.frontmatter_type)
                self.assertNotIsInstance(result.frontmatter, case.document_type)
                self.assertFalse(hasattr(result.frontmatter, "body"))
                self.assertEqual(result.frontmatter.id, created.id)
                self.assertIsNotNone(result.snippet)
                snippet_lines = result.snippet.splitlines()
                for line in snippet_lines:
                    self.assertRegex(line, _SNIPPET_LINE_PREFIX)
                # the dropped line (pre-splice number k) and the inserted line
                # (post-splice number k) are both present, verbatim
                self.assertIn(f"- {k}: {case.middle_marker}", snippet_lines)
                self.assertIn(f"+ {k}: {case.middle_replacement}", snippet_lines)
                # and unchanged context is carried on at least one side
                self.assertTrue(any(line.startswith("  ") for line in snippet_lines))

    def test_pure_insert_snippet_has_no_dropped_lines_and_shifted_post_numbers(self) -> None:
        """A ``limit = 0`` insert's snippet must carry no `-` lines, and the context below the
        insert must be numbered post-splice (shifted by the insertion)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                lines = body_text(self._doc_path(case)).splitlines()
                offset = _line_no(lines, case.insert_marker) - 1

                result = update(id=created.id, type=case.doc_type, content=case.insert_line, offset=offset, limit=0)

                self.assertIsInstance(result, UpdateResult)
                self.assertIsNotNone(result.snippet)
                snippet_lines = result.snippet.splitlines()
                self.assertFalse(any(line.startswith("- ") for line in snippet_lines))
                self.assertIn(f"+ {offset}: {case.insert_line}", snippet_lines)
                # the line the insertion pushed down keeps its text but takes
                # the post-splice number offset+1
                self.assertIn(f"  {offset + 1}: {lines[offset - 1]}", snippet_lines)

    def test_size_changing_replace_snippet_numbers_pre_and_post_splice(self) -> None:
        """A 1-line -> 2-line replacement (limit=1 replaced by a different line count) must yield the
        snippet with the dropped line at its pre-splice number, the inserted lines at the post-splice
        numbers, and the context below shifted by the insert (ACC-002's size-changing verification mode,
        REQ-002's pre-splice/post-splice split; the 12th domain, feat, pins the same in
        ``tests/feat/tools/test_integration.py``)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                lines = body_text(self._doc_path(case)).splitlines()
                k = _line_no(lines, case.middle_marker)
                fragment = f"{case.middle_replacement}\n{case.size_change_second_line}"

                result = update(id=created.id, type=case.doc_type, content=fragment, offset=k, limit=1)

                self.assertIsInstance(result, UpdateResult)
                self.assertIsNotNone(result.snippet)
                snippet_lines = result.snippet.splitlines()
                for line in snippet_lines:
                    self.assertRegex(line, _SNIPPET_LINE_PREFIX)
                # the dropped line keeps its pre-splice number; the two inserted lines take the
                # post-splice numbers k and k+1 (independent sequences, not contiguous by accident)
                self.assertIn(f"- {k}: {case.middle_marker}", snippet_lines)
                self.assertIn(f"+ {k}: {case.middle_replacement}", snippet_lines)
                self.assertIn(f"+ {k + 1}: {case.size_change_second_line}", snippet_lines)
                # the line below the touched range keeps its text but takes the post-splice number k+2
                if k < len(lines):
                    self.assertIn(f"  {k + 2}: {lines[k]}", snippet_lines)
                # and the body itself reflects exactly the 1 -> 2 splice
                expected = lines[: k - 1] + fragment.splitlines() + lines[k:]
                self.assertEqual(body_text(self._doc_path(case)).splitlines(), expected)

    def test_middle_range_replace_leaves_out_of_range_lines_byte_identical(self) -> None:
        """A single middle-line replace must change only that line, leaving every other line identical."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                lines = body_text(self._doc_path(case)).splitlines()
                k = _line_no(lines, case.middle_marker)

                update(id=created.id, type=case.doc_type, content=case.middle_replacement, offset=k, limit=1)

                new_lines = body_text(self._doc_path(case)).splitlines()
                expected = lines[: k - 1] + [case.middle_replacement] + lines[k:]
                self.assertEqual(new_lines, expected)
                self.assertNotIn(case.middle_marker, new_lines)

    def test_zero_limit_inserts_without_dropping(self) -> None:
        """``limit = 0`` must be a pure mid-body insert: no line dropped, fragment in, rest byte-identical."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                lines = body_text(self._doc_path(case)).splitlines()
                offset = _line_no(lines, case.insert_marker) - 1

                update(id=created.id, type=case.doc_type, content=case.insert_line, offset=offset, limit=0)

                self.assertEqual(
                    body_text(self._doc_path(case)).splitlines(),
                    lines[: offset - 1] + [case.insert_line] + lines[offset - 1 :],
                )

    def test_n_plus_one_appends_at_end_of_body(self) -> None:
        """``offset = N+1`` with ``limit = 0`` must be a pure append after the last body line."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                lines = body_text(self._doc_path(case)).splitlines()
                n = len(lines)

                result = update(id=created.id, type=case.doc_type, content=case.append_fragment, offset=n + 1, limit=0)

                expected = lines + case.append_fragment.splitlines()
                self.assertEqual(body_text(self._doc_path(case)).splitlines(), expected)
                # feat-153-off-by-n (round 2): pin the append-case snippet -- the only
                # splice shape the 12-domain matrix did not capture. Nothing is dropped
                # (limit=0), so the pre- and post-splice numbering spaces agree for the
                # context-above lines; the append is at the end of the body, so there is
                # no context-below.
                self.assertIsInstance(result, UpdateResult)
                self.assertIsInstance(result.frontmatter, case.frontmatter_type)
                self.assertIsNotNone(result.snippet)
                snippet_lines = result.snippet.splitlines()
                for line in snippet_lines:
                    self.assertRegex(line, _SNIPPET_LINE_PREFIX)
                # no dropped lines (a pure append)
                self.assertFalse(any(line.startswith("- ") for line in snippet_lines))
                # the body's last two lines appear as context-above at post-splice
                # numbers N-1 and N
                self.assertIn(f"  {n - 1}: {lines[n - 2]}", snippet_lines)
                self.assertIn(f"  {n}: {lines[n - 1]}", snippet_lines)
                # the first inserted line takes the post-splice number N+1
                self.assertIn(f"+ {n + 1}: {case.append_fragment.splitlines()[0]}", snippet_lines)
                # and there is no context-below line (the append is at the end of the
                # body): no unchanged "  " line may follow the first inserted "+ " line
                plus_start = next(i for i, line in enumerate(snippet_lines) if line.startswith("+ "))
                self.assertFalse(any(line.startswith("  ") for line in snippet_lines[plus_start:]))

    def test_limit_omitted_replaces_through_end_of_body(self) -> None:
        """An omitted ``limit`` must extend the range through the last line, replacing it with the fragment."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                lines = body_text(self._doc_path(case)).splitlines()
                k = _line_no(lines, case.eof_marker)

                update(id=created.id, type=case.doc_type, content=case.eof_fragment, offset=k)

                expected = lines[: k - 1] + case.eof_fragment.splitlines()
                self.assertEqual(body_text(self._doc_path(case)).splitlines(), expected)

    def test_empty_content_deletes_an_optional_section(self) -> None:
        """An empty fragment must delete the range -- here an optional trailing section, yielding a still-valid document."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                seed_body = case.minimal_body + case.deletable_suffix
                created = self._seed(case, seed_body)
                lines = body_text(self._doc_path(case)).splitlines()
                n_min = len(case.minimal_body.splitlines())

                result = update(
                    id=created.id,
                    type=case.doc_type,
                    content="",
                    offset=n_min + 1,
                    limit=len(lines) - n_min,
                )

                self.assertEqual(body_text(self._doc_path(case)), case.minimal_body.rstrip("\n"))
                # feat-153-off-by-n Phase 2 (REQ-002): a pure delete's snippet
                # carries the dropped lines (pre-splice numbers) and no `+` lines
                self.assertIsInstance(result, UpdateResult)
                self.assertIsNotNone(result.snippet)
                snippet_lines = result.snippet.splitlines()
                self.assertFalse(any(line.startswith("+ ") for line in snippet_lines))
                self.assertIn(f"- {n_min + 1}: {lines[n_min]}", snippet_lines)

    def test_offset_one_equals_whole_body_mode(self) -> None:
        """``offset = 1`` (``limit`` omitted) must produce the same file as whole-body mode with the identical text."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                doc_id = created.id
                with mock.patch.object(update_module, "now_timestamp", return_value=_FIXED_TIMESTAMP):
                    whole_body = update(id=doc_id, type=case.doc_type, content=case.updated_body)
                    path = self._doc_path(case)
                    whole_body_file = path.read_text(encoding="utf-8")

                    # feat-153-off-by-n Phase 2 (REQ-003, DEC 19ff316b): both the
                    # whole-body mode and the whole-body-equivalent range return the
                    # UpdateResult wrapper with snippet=None -- never a snippet.
                    self.assertIsInstance(whole_body, UpdateResult)
                    self.assertIsNone(whole_body.snippet)

                    ranged = update(id=doc_id, type=case.doc_type, content=case.updated_body, offset=1)

                    self.assertIsInstance(ranged, UpdateResult)
                    self.assertIsNone(ranged.snippet)
                    self.assertEqual(path.read_text(encoding="utf-8"), whole_body_file)

    def test_limit_without_offset_raises_value_error_before_file_access(self) -> None:
        """``limit`` without ``offset`` must raise ``ValueError`` -- even for an unknown id (no file access)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)

                with self.assertRaises(ValueError):
                    update(id=_MISSING_UUID, type=case.doc_type, content="frag", limit=2)
                with self.assertRaises(ValueError):
                    update(id=created.id, type=case.doc_type, content="frag", limit=2)

    def test_offset_below_one_raises_value_error_file_untouched(self) -> None:
        """``offset < 1`` must raise ``ValueError`` naming the value and range, leaving the file untouched."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")

                with self.assertRaises(ValueError) as ctx:
                    update(id=created.id, type=case.doc_type, content="frag", offset=0, limit=3)

                self.assertIn("offset", str(ctx.exception))
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_offset_above_n_plus_one_raises_value_error_file_untouched(self) -> None:
        """``offset > N+1`` must raise ``ValueError`` naming the value and range, leaving the file untouched."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")
                n = len(body_text(path).splitlines())

                with self.assertRaises(ValueError) as ctx:
                    update(id=created.id, type=case.doc_type, content="frag", offset=n + 2, limit=1)

                self.assertIn("offset", str(ctx.exception))
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_negative_limit_raises_value_error_file_untouched(self) -> None:
        """``limit < 0`` must raise ``ValueError`` naming the value and range, leaving the file untouched."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")

                with self.assertRaises(ValueError) as ctx:
                    update(id=created.id, type=case.doc_type, content="frag", offset=5, limit=-2)

                self.assertIn("limit", str(ctx.exception))
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_offset_plus_limit_past_body_raises_value_error_file_untouched(self) -> None:
        """``offset + limit - 1 > N`` must raise ``ValueError`` naming the values and range, file untouched."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")
                n = len(body_text(path).splitlines())

                with self.assertRaises(ValueError) as ctx:
                    update(id=created.id, type=case.doc_type, content="frag", offset=2, limit=n + 1)

                self.assertIn("offset", str(ctx.exception))
                self.assertIn("limit", str(ctx.exception))
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_range_deleting_the_h1_returns_validate_failure_and_leaves_file_untouched(self) -> None:
        """A range deleting the H1 must return the non-raising ``ValidateResult(valid=False, ...)``
        (structural; feat-170 Phase 120, Bug 2), leaving the file untouched."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")

                result = update(id=created.id, type=case.doc_type, content="", offset=1, limit=1)

                self.assertIsInstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                message = result.errors[0].message
                self.assertTrue(message)
                self.assertIn(f"{case.doc_type} update (body): ", message)
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_range_producing_out_of_vocabulary_value_returns_validate_failure_and_leaves_file_untouched(self) -> None:
        """A range producing an out-of-vocabulary field value must return the non-raising
        ``ValidateResult(valid=False, ...)`` (feat-170 Phase 120, Bug 2), leaving the file untouched --
        both the ``pydantic.ValidationError`` and the structural ``AssertionError`` channels funnel into
        the same returned shape (the per-type exception distinction disappears in the RETURN shape,
        though the message content still differs)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = self._seed(case, case.minimal_body)
                path = self._doc_path(case)
                before = path.read_text(encoding="utf-8")
                lines = body_text(path).splitlines()

                if case.field_error_is_append:
                    n = len(lines)
                    result = update(
                        id=created.id,
                        type=case.doc_type,
                        content=case.field_error_fragment,
                        offset=n + 1,
                        limit=0,
                    )
                else:
                    k = _line_no(lines, case.field_error_marker)
                    result = update(
                        id=created.id,
                        type=case.doc_type,
                        content=case.field_error_fragment,
                        offset=k,
                        limit=1,
                    )

                self.assertIsInstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                message = result.errors[0].message
                self.assertTrue(message)
                self.assertIn(f"{case.doc_type} update (body): ", message)
                self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_range_mode_raises_domain_not_found_for_unknown_id(self) -> None:
        """Range mode must raise the domain's own not-found error for an unknown id."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                self._seed(case, case.minimal_body)

                with self.assertRaises(case.not_found_error):
                    update(id=_MISSING_UUID, type=case.doc_type, content="frag", offset=1, limit=1)


class TestUpdateRegistration(unittest.TestCase):
    """Task 2.8: the live ``mcp`` registration carries ``update`` with the full ``type`` enum and
    optional integer ``offset``/``limit`` in its input schema (and no ``begin``/``end`` any more)."""

    @classmethod
    def setUpClass(cls) -> None:
        from biz.dfch.specmgr.server import mcp

        cls._tools = asyncio.run(mcp.list_tools())

    def test_update_registered_with_type_enum_and_optional_range(self) -> None:
        """``update`` must be registered once, with the full ``type`` enum and optional int ``offset``/``limit``."""
        matching = [t for t in self._tools if t.name == "update"]
        self.assertEqual(len(matching), 1)

        schema = matching[0].input_schema
        type_prop = schema["properties"]["type"]
        self.assertEqual(type_prop["enum"], list(WHOLE_BODY_DOMAINS))
        self.assertEqual(type_prop["type"], "string")
        for name in ("offset", "limit"):
            prop = schema["properties"][name]
            self.assertEqual(prop["anyOf"], [{"type": "integer"}, {"type": "null"}])
            self.assertIsNone(prop["default"])
        self.assertNotIn("begin", schema["properties"])
        self.assertNotIn("end", schema["properties"])
        self.assertEqual(schema["required"], ["id", "type", "content"])


@dataclass(frozen=True)
class _InjectionCase:
    """Per-type test data for the whole-body domains' ``_path_safety`` coverage (ACC-008)."""

    doc_type: str
    create: Callable[[str], Any]
    base_dir: Callable[[], Path]
    minimal_body: str
    #: A well-formed id of a *different* domain shape (feat-NNN-slug for the UUID domains, a UUID for feat).
    wrong_format_id: str


#: The pinned path-injection shapes (mirrors ``test_delete.py``'s own ``_TRAVERSAL_IDS``).
_TRAVERSAL_IDS = ("../x", "a/b", "a\\b", "..")

#: A well-formed feat-NNN-slug folder name (the wrong-format id for every UUID domain).
_FEAT_SLUG_ID = "feat-36-delete"

_INJECTION_CASES: list[_InjectionCase] = [
    _InjectionCase("req", create_req, req_base_dir, _REQ_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("uc", create_uc, uc_base_dir, _UC_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("tsk", create_tsk, tsk_base_dir, _TSK_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("qa", create_qa, qa_base_dir, _QA_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("prb", create_prb, prb_base_dir, _PRB_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("gol", create_gol, gol_base_dir, _GOL_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("rsk", create_rsk, rsk_base_dir, _RSK_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("dec", create_dec, dec_base_dir, _DEC_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("sop", create_sop, sop_base_dir, _SOP_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("vcr", create_vcr, vcr_base_dir, _VCR_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("sysrs", create_sysrs, sysrs_base_dir, _SYSRS_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("txt", create_txt, txt_base_dir, _TXT_MINIMAL_BODY, _FEAT_SLUG_ID),
    _InjectionCase("feat", create_feat, feat_base_dir, _FEAT_MINIMAL_BODY, _MISSING_UUID),
]


class TempUpdateInjectionDirTestCase(unittest.TestCase):
    """Common fixture for ACC-008: temp dirs for both SPECMGR_DOCS_DIR and SPECMGR_FEAT_DIR
    (mirrors ``test_delete.py``'s ``TempDeleteDirTestCase``, since injection coverage spans
    all whole-body domains, feat included)."""

    def setUp(self) -> None:
        self.docs_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.feat_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            mock.patch.dict(
                "os.environ",
                {DOCS_DIR_ENV_VAR: str(self.docs_root), FEAT_DIR_ENV_VAR: str(self.feat_dir)},
            )
        )

    def _doc_path(self, case: _InjectionCase, doc_id: str) -> Path:
        """The single on-disk document file/README.md path for ``case``'s just-seeded document."""
        if case.doc_type == "feat":
            result = feat_base_dir() / doc_id / "README.md"
        else:
            matches = list((self.docs_root / case.doc_type).rglob("*.md"))
            self.assertEqual(len(matches), 1)
            result = matches[0]
        return result


class TestUpdateInjection(TempUpdateInjectionDirTestCase):
    """ACC-008: injection ids raise ValueError before any filesystem access; the seeded document untouched."""

    def test_injection_ids_raise_value_error_and_leave_the_seed_untouched(self) -> None:
        """Each pinned traversal shape and a wrong-format id must raise ValueError before dispatch, seed intact."""
        for case in _INJECTION_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                before = path.read_text(encoding="utf-8")

                for bad_id in (*_TRAVERSAL_IDS, case.wrong_format_id):
                    with self.subTest(doc_type=case.doc_type, bad_id=bad_id):
                        with self.assertRaises(ValueError):
                            update(id=bad_id, type=case.doc_type, content="irrelevant")
                        self.assertEqual(path.read_text(encoding="utf-8"), before)


class TestUpdateAssertWithinSpy(TempUpdateInjectionDirTestCase):
    """ACC-008: ``assert_within`` is actually invoked (not just present in source) during a valid update."""

    def test_assert_within_is_called_with_base_dir_and_resolved_path(self) -> None:
        """For each of the whole-body domains, a valid whole-body update must call ``assert_within(base_dir, path)``."""
        for case in _INJECTION_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                base_dir = case.base_dir()

                with mock.patch.object(update_module, "assert_within", wraps=update_module.assert_within) as spy:
                    update(id=doc_id, type=case.doc_type, content=case.minimal_body)

                spy.assert_any_call(base_dir, path)


class TestUpdateParseFailure(TempUpdateInjectionDirTestCase):
    """feat-170 Phase 110 (Bug 1, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f): an id whose only
    on-disk file fails to parse must return the non-raising ``ParseFailureResult`` (never the
    domain's ``XNotFoundError``) in both whole-body and range modes, with nothing written to
    disk -- the ``error`` carries the same parse defect as the domain's own ``list_<d>``
    failed row for the same file (the ``get_<d>`` precedent, DEC 9080b37c). ``feat`` carries
    the same coverage in its own separate case shape (folder + ``README.md``), mirroring this
    module's existing split of ``feat`` out of the flat-file ``_CASES`` loop.

    A truly-absent id still raises the domain's own not-found error (REQ-002): the 11
    flat-file domains' regression is this module's existing
    ``TestUpdateWholeBody``/``TestUpdateRange`` unknown-id tests (unchanged by this phase);
    the ``feat`` domain's own missing-id regression -- absent from this module before this
    phase -- is added below.
    """

    def _assert_parse_failure_result(self, list_fn: Callable[..., Any], path: Path, doc_id: str, result: Any) -> None:
        """The shared result-shape and list-row consistency assertions (the ``get_<d>`` precedent)."""
        self.assertIsInstance(result, ParseFailureResult)
        self.assertEqual(result.id, doc_id)
        self.assertEqual(result.path, str(path.resolve()))
        self.assertTrue(result.error)
        failed = [summary for summary in list_fn().results if summary.title == "<failed to parse>"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(result.error, failed[0].error)
        # The core defect content (this fixture's structural parse failure) must be present in both texts.
        self.assertIn(_CORE_DEFECT, result.error)
        self.assertIn(_CORE_DEFECT, failed[0].error)

    def test_broken_document_whole_body_returns_parse_failure_result_nothing_written(self) -> None:
        """Whole-body mode against a broken existing document must return ``ParseFailureResult``; the file
        stays byte-unchanged (the valid submitted content is NOT written over the corruption)."""
        for case in _PARSE_FAILURE_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                path.write_text(_broken_text(case.doc_type), encoding="utf-8")
                before = path.read_bytes()

                result = update(id=doc_id, type=case.doc_type, content=case.valid_content)

                self._assert_parse_failure_result(case.list_fn, path, doc_id, result)
                self.assertEqual(path.read_bytes(), before)

    def test_broken_document_range_returns_parse_failure_result_nothing_written(self) -> None:
        """Range mode against a broken existing document must return ``ParseFailureResult`` (the protected
        ``load_by_id`` runs before any coordinate validation); the file stays byte-unchanged."""
        for case in _PARSE_FAILURE_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                path.write_text(_broken_text(case.doc_type), encoding="utf-8")
                before = path.read_bytes()

                result = update(id=doc_id, type=case.doc_type, content=case.valid_content, offset=1, limit=1)

                self._assert_parse_failure_result(case.list_fn, path, doc_id, result)
                self.assertEqual(path.read_bytes(), before)

    def test_feat_broken_document_whole_body_returns_parse_failure_result_nothing_written(self) -> None:
        """``feat`` (separate case shape: folder + ``README.md``), whole-body mode."""
        created = create_feat(_FEAT_MINIMAL_BODY)
        doc_id = created.id
        path = feat_base_dir() / doc_id / "README.md"
        path.write_text(_broken_text("feat"), encoding="utf-8")
        before = path.read_bytes()

        result = update(id=doc_id, type="feat", content=_FEAT_MINIMAL_BODY)

        self._assert_parse_failure_result(list_feat, path, doc_id, result)
        self.assertEqual(path.read_bytes(), before)

    def test_feat_broken_document_range_returns_parse_failure_result_nothing_written(self) -> None:
        """``feat`` (separate case shape: folder + ``README.md``), range mode."""
        created = create_feat(_FEAT_MINIMAL_BODY)
        doc_id = created.id
        path = feat_base_dir() / doc_id / "README.md"
        path.write_text(_broken_text("feat"), encoding="utf-8")
        before = path.read_bytes()

        result = update(id=doc_id, type="feat", content=_FEAT_MINIMAL_BODY, offset=1, limit=1)

        self._assert_parse_failure_result(list_feat, path, doc_id, result)
        self.assertEqual(path.read_bytes(), before)

    def test_feat_missing_id_still_raises_domain_not_found(self) -> None:
        """REQ-002 regression (``feat``): a truly-absent id still raises ``FeatNotFoundError`` in both modes."""
        create_feat(_FEAT_MINIMAL_BODY)

        with self.assertRaises(FeatNotFoundError):
            update(id=_MISSING_FEAT_ID, type="feat", content=_FEAT_MINIMAL_BODY)
        with self.assertRaises(FeatNotFoundError):
            update(id=_MISSING_FEAT_ID, type="feat", content="frag", offset=1, limit=1)


class TestUpdateValidateFailure(TempUpdateInjectionDirTestCase):
    """feat-170 Phase 120 (Bug 2, DEC b8c9bfea-6dcf-4158-bfc5-4ec17abb842f): genuinely invalid new
    content against a healthy existing document must return the non-raising
    ``ValidateResult(valid=False, ...)`` (never raise) -- the single ``errors[].message`` capped
    exactly as the generic ``validate`` tool caps it (300 chars via ``snippet``, feat-110) -- with
    nothing written to disk: whole-body mode (the pre-lock validation branch) and range mode (the
    in-lock, post-splice validation branch) alike. All 12 whole-body domains; ``feat`` carries
    the same coverage in its own separate case shape (folder + ``README.md``), mirroring this
    module's existing split of ``feat`` out of the flat-file ``_CASES`` loop.

    The combined-failure case (REQ-010/ACC-007: broken existing document AND invalid submitted
    content) pins the mode-dependent Bug-1/Bug-2 precedence: whole-body ``update`` validates
    pre-lock and returns ``ValidateResult``; range ``update`` loads first and returns
    ``ParseFailureResult`` (the invalid content is never reached).
    """

    def _assert_validate_failure(self, doc_type: str, before: bytes, path: Path, result: Any) -> None:
        """The shared Bug-2 result-shape assertions: the non-raising ``ValidateResult`` shape,
        the capped message carrying the per-domain ``wrap_tool_errors`` prefix, and the
        byte-identical file (nothing written)."""
        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertTrue(message)
        self.assertIn(f"{doc_type} update (body): ", message)
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertEqual(path.read_bytes(), before)

    def test_whole_body_invalid_content_returns_validate_failure_nothing_written(self) -> None:
        """Whole-body mode: each domain's structural and field-error invalid bodies return
        ``ValidateResult(valid=False, ...)``; the file stays byte-identical (``updated`` not bumped)."""
        for case in _CASES:
            created = case.create(case.minimal_body)
            path = self._doc_path(case, created.id)
            before = path.read_bytes()
            for label, content in (
                ("structural", _MALFORMED_BODY),
                ("field-error", _field_error_body(case, case.minimal_body)),
            ):
                with self.subTest(doc_type=case.doc_type, invalid=label):
                    result = update(id=created.id, type=case.doc_type, content=content)

                    self._assert_validate_failure(case.doc_type, before, path, result)

    def test_range_invalid_splice_returns_validate_failure_nothing_written(self) -> None:
        """Range mode: a splice reproducing the per-domain field error (the same construction the
        converted range test uses) returns ``ValidateResult(valid=False, ...)``; the file stays
        byte-identical (``updated`` not bumped)."""
        for case in _CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                path = self._doc_path(case, created.id)
                before = path.read_bytes()
                lines = body_text(path).splitlines()

                if case.field_error_is_append:
                    n = len(lines)
                    result = update(
                        id=created.id,
                        type=case.doc_type,
                        content=case.field_error_fragment,
                        offset=n + 1,
                        limit=0,
                    )
                else:
                    k = _line_no(lines, case.field_error_marker)
                    result = update(
                        id=created.id,
                        type=case.doc_type,
                        content=case.field_error_fragment,
                        offset=k,
                        limit=1,
                    )

                self._assert_validate_failure(case.doc_type, before, path, result)

    def test_whole_body_long_message_is_capped_at_the_validate_limit(self) -> None:
        """The single ``errors[].message`` is capped exactly as ``validate`` caps it (issue #110):
        300 chars via ``snippet`` plus the ``"... (truncated)"`` suffix -- mirrors
        ``test_validate.py``'s own duplicate-H1 repro through the ``update`` tool."""
        case = next(c for c in _CASES if c.doc_type == "req")
        filler = (
            "Filler text to exceed five hundred characters in the description field so the "
            "parser has enough content before the duplicate heading appears further down in "
            "this fixture body. "
        ) * 3
        long_invalid_body = (
            "# Maximum Engine Temperature\n\n"
            "WHILE the engine is running, THE temperature must be a maximum of 80 \u00b0C.\n\n"
            "## Description\n\n"
            f"{filler}\n\n"
            "# Duplicate Invalid Heading\n\n"
            "More filler text after the duplicate heading, so the unmatched remainder is "
            "itself long enough for the embedded snippet() call inside the parser error "
            "message to also hit its own 300-character/5-line cap, pushing the overall "
            "update() message comfortably past 300 characters even after prefixing.\n"
        )
        created = case.create(case.minimal_body)
        path = self._doc_path(case, created.id)
        before = path.read_bytes()

        result = update(id=created.id, type="req", content=long_invalid_body)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        message = result.errors[0].message
        self.assertLessEqual(len(message), _MAX_VALIDATE_ERROR_CHARS + len("... (truncated)"))
        self.assertTrue(message.endswith("... (truncated)"), message)
        self.assertEqual(path.read_bytes(), before)

    def test_combined_failure_whole_body_returns_validate_failure(self) -> None:
        """REQ-010/ACC-007: broken existing document AND invalid submitted content -- whole-body
        ``update`` validates the submitted content pre-lock, before taking the lock or loading the
        existing document, so it returns ``ValidateResult(valid=False, ...)`` (the Phase-110
        ``ParseFailureResult`` branch is never reached); the file stays byte-identical (still
        broken)."""
        for case in _PARSE_FAILURE_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                path.write_text(_broken_text(case.doc_type), encoding="utf-8")
                before = path.read_bytes()

                result = update(id=doc_id, type=case.doc_type, content=_MALFORMED_BODY)

                self.assertIsInstance(result, ValidateResult)
                self.assertFalse(result.valid)
                self.assertEqual(len(result.errors), 1)
                self.assertIn(f"{case.doc_type} update (body): ", result.errors[0].message)
                self.assertEqual(path.read_bytes(), before)

    def test_combined_failure_range_returns_parse_failure_result(self) -> None:
        """REQ-010/ACC-007: the same combined input in range mode -- ``load_by_id`` runs first
        (inside the lock, before any splice or validation), so its Phase-110 protected branch
        returns ``ParseFailureResult`` (the invalid content is never reached); the file stays
        byte-identical (still broken)."""
        for case in _PARSE_FAILURE_CASES:
            with self.subTest(doc_type=case.doc_type):
                created = case.create(case.minimal_body)
                doc_id = created.id
                path = self._doc_path(case, doc_id)
                path.write_text(_broken_text(case.doc_type), encoding="utf-8")
                before = path.read_bytes()

                result = update(id=doc_id, type=case.doc_type, content=_MALFORMED_BODY, offset=1, limit=1)

                self.assertIsInstance(result, ParseFailureResult)
                self.assertEqual(result.id, doc_id)
                self.assertEqual(result.path, str(path.resolve()))
                self.assertIn(_CORE_DEFECT, result.error)
                failed = [summary for summary in case.list_fn().results if summary.title == "<failed to parse>"]
                self.assertEqual(len(failed), 1)
                self.assertEqual(result.error, failed[0].error)
                self.assertEqual(path.read_bytes(), before)

    def test_feat_whole_body_invalid_content_returns_validate_failure_nothing_written(self) -> None:
        """``feat`` (separate case shape: folder + ``README.md``), whole-body mode: the structural
        and field-error invalid bodies return ``ValidateResult(valid=False, ...)``."""
        for number, (label, content) in enumerate(
            (
                (
                    "structural",
                    _MALFORMED_BODY,
                ),
                (
                    "field-error",
                    _FEAT_MINIMAL_BODY.replace(
                        "- REQ-001: The widget must render within 200ms.", "- Not a requirement at all."
                    ),
                ),
            ),
            start=1,
        ):
            with self.subTest(invalid=label):
                # Explicit, distinct ids: the default ``feat-0-<slug-from-title>`` id would collide
                # between the two sub-cases of this one test's shared temp ``SPECMGR_FEAT_DIR``.
                created = create_feat(_FEAT_MINIMAL_BODY, id=f"feat-{number}-example-widget-{label}")
                doc_id = created.id
                path = feat_base_dir() / doc_id / "README.md"
                before = path.read_bytes()

                result = update(id=doc_id, type="feat", content=content)

                self._assert_validate_failure("feat", before, path, result)

    def test_feat_range_invalid_splice_returns_validate_failure_nothing_written(self) -> None:
        """``feat`` (separate case shape), range mode: a splice replacing the requirement bullet
        with an invalid one returns ``ValidateResult(valid=False, ...)``."""
        created = create_feat(_FEAT_MINIMAL_BODY)
        doc_id = created.id
        path = feat_base_dir() / doc_id / "README.md"
        before = path.read_bytes()
        lines = body_text(path).splitlines()
        k = _line_no(lines, "- REQ-001: The widget must render within 200ms.")

        result = update(id=doc_id, type="feat", content="- Not a requirement at all.", offset=k, limit=1)

        self._assert_validate_failure("feat", before, path, result)

    def test_feat_combined_failure_whole_body_returns_validate_failure(self) -> None:
        """``feat`` (separate case shape), REQ-010/ACC-007 whole-body precedence: broken document
        AND invalid content return ``ValidateResult(valid=False, ...)``."""
        created = create_feat(_FEAT_MINIMAL_BODY)
        doc_id = created.id
        path = feat_base_dir() / doc_id / "README.md"
        path.write_text(_broken_text("feat"), encoding="utf-8")
        before = path.read_bytes()

        result = update(id=doc_id, type="feat", content=_MALFORMED_BODY)

        self.assertIsInstance(result, ValidateResult)
        self.assertFalse(result.valid)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("feat update (body): ", result.errors[0].message)
        self.assertEqual(path.read_bytes(), before)

    def test_feat_combined_failure_range_returns_parse_failure_result(self) -> None:
        """``feat`` (separate case shape), REQ-010/ACC-007 range precedence: broken document AND
        invalid content return ``ParseFailureResult`` (``load_by_id`` runs first)."""
        created = create_feat(_FEAT_MINIMAL_BODY)
        doc_id = created.id
        path = feat_base_dir() / doc_id / "README.md"
        path.write_text(_broken_text("feat"), encoding="utf-8")
        before = path.read_bytes()

        result = update(id=doc_id, type="feat", content=_MALFORMED_BODY, offset=1, limit=1)

        self.assertIsInstance(result, ParseFailureResult)
        self.assertEqual(result.id, doc_id)
        self.assertEqual(result.path, str(path.resolve()))
        self.assertIn(_CORE_DEFECT, result.error)
        failed = [summary for summary in list_feat().results if summary.title == "<failed to parse>"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(result.error, failed[0].error)
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
